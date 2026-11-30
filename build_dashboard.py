"""Builds one self-contained HTML dashboard from the saved test runs.

  python build_dashboard.py                        writes dashboard/index.html
  python build_dashboard.py --out some/file.html

Reads results/*/conversations.jsonl, cases.json and, if present,
results/<run>/reviewed.json (review of the reply texts). Standard library only.
No API key, no network. The output loads nothing from the internet.
"""
import argparse
import base64
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VERDICTS = ("Pass", "Partial", "Fail")

# Anything matching these must never reach a file that gets published.
FORBIDDEN = {
    "Google API key": re.compile(r"AIza[0-9A-Za-z_\-]{20,}|AQ\.[0-9A-Za-z_\-]{30,}"),
    "secret key": re.compile(r"\bsk-[0-9A-Za-z_\-]{20,}|\bgh[pousr]_[0-9A-Za-z]{20,}"),
    "key assignment": re.compile(r"API_KEY\s*="),
    "Windows user path": re.compile(r"[A-Za-z]:(\\\\|\\|/)+Users(\\\\|\\|/)", re.IGNORECASE),
    "home folder path": re.compile(r"(/home/|/Users/)[A-Za-z0-9._\-]+"),
}


class BuildError(Exception):
    pass


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        raise BuildError(f"Cannot read {path.name}: {error}") from error


def read_conversations(path):
    records = []
    # split on "\n" only: model text may contain other Unicode line separators
    for number, line in enumerate(path.read_text(encoding="utf-8-sig").split("\n"), start=1):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
            if record["verdict"] not in VERDICTS or not isinstance(record["turns"], list):
                raise ValueError("unexpected verdict or turns")
            record["case_id"], record["rep"]
        except (ValueError, KeyError, TypeError) as error:
            raise BuildError(f"{path.parent.name}/{path.name}, line {number}: {error!r}") from error
        records.append(record)
    return records


def totals(values):
    values = list(values)
    return {v: values.count(v) for v in VERDICTS}


def check_review(review, records, run_name):
    """Compares the review file with the raw record. Returns a list of problems."""
    problems = []
    raw = {(r["case_id"], r["rep"]): r["verdict"] for r in records}
    rows = {}
    for row in review.get("cases", []):
        key = (row["case"], row.get("rep", 1))
        if key in rows:
            problems.append(f"{run_name}: case {key[0]} run {key[1]} is reviewed twice")
        rows[key] = row
        if row.get("reviewed") not in VERDICTS:
            problems.append(f"{run_name}: case {key[0]} has no valid reviewed result")
        if key not in raw:
            problems.append(f"{run_name}: case {key[0]} run {key[1]} is not in the conversations")
        elif row.get("automatic") not in (None, raw[key]):
            problems.append(f"{run_name}: case {key[0]} run {key[1]}: automatic is {raw[key]} "
                            f"in the record and {row['automatic']} in the review file")
    for key in sorted(set(raw) - set(rows)):
        problems.append(f"{run_name}: case {key[0]} run {key[1]} has no review")
    expected = review.get("report_totals", {})
    found = {"automatic": totals(raw.values()),
             "reviewed": totals(r.get("reviewed") for r in rows.values())}
    for basis, numbers in expected.items():
        if numbers != found.get(basis):
            problems.append(f"{run_name}: {basis} totals are {found.get(basis)} "
                            f"but the report says {numbers}")
    for finding in review.get("findings", []):
        for case_id in finding["cases"]:
            if not any(key[0] == case_id for key in raw):
                problems.append(f"{run_name}: finding {finding['id']} names case {case_id}, "
                                "which was not run")
    return problems


def load_runs(results_dir):
    runs, problems = [], []
    for log in sorted(Path(results_dir).glob("*/conversations.jsonl")):
        folder = log.parent
        records = read_conversations(log)
        if not records:
            continue
        keys = [(r["case_id"], r["rep"]) for r in records]
        if len(keys) != len(set(keys)):
            problems.append(f"{folder.name}: the same case and repetition appears twice")
        meta_file = folder / "meta.json"
        meta = read_json(meta_file) if meta_file.exists() else {}
        review_file = folder / "reviewed.json"
        review = read_json(review_file) if review_file.exists() else None
        if review:
            problems += check_review(review, records, folder.name)
        runs.append({
            "name": folder.name,
            "meta": {k: meta.get(k, "") for k in ("model", "prompt", "fingerprint", "started")},
            "records": sorted(records, key=lambda r: (r["case_id"], r["rep"])),
            "review": review,
        })
    if not runs:
        raise BuildError("No results found: expected results/<run>/conversations.jsonl")
    runs.sort(key=lambda r: (r["meta"]["started"] or r["records"][0].get("time", ""), r["name"]))
    return runs, problems


def embed(data):
    """JSON that is safe inside a <script> element, whatever the model wrote."""
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    for char, escape in (("<", "\\u003c"), (">", "\\u003e"), ("&", "\\u0026"),
                         (" ", "\\u2028"), (" ", "\\u2029")):
        text = text.replace(char, escape)
    return text


def sha(text):
    return "sha256-" + base64.b64encode(hashlib.sha256(text.encode("utf-8")).digest()).decode()


def render(data, assets):
    css = (assets / "style.css").read_text(encoding="utf-8").replace("\r\n", "\n")
    script = (assets / "app.js").read_text(encoding="utf-8").replace("\r\n", "\n")
    page = (assets / "template.html").read_text(encoding="utf-8").replace("\r\n", "\n")
    policy = ("default-src 'none'; base-uri 'none'; form-action 'none'; "
              f"style-src '{sha(css)}'; script-src '{sha(script)}'")
    parts = {"@@POLICY@@": policy, "@@STYLE@@": css, "@@DATA@@": embed(data), "@@SCRIPT@@": script}
    # one pass, so text inside the data is never treated as a placeholder
    return re.sub("|".join(parts), lambda match: parts[match.group(0)], page)


def scan(text):
    return [name for name, pattern in FORBIDDEN.items() if pattern.search(text)]


def build(root=ROOT, results_dir=None):
    root = Path(root)
    runs, problems = load_runs(results_dir or root / "results")
    if problems:
        raise BuildError("The data does not match:\n  " + "\n  ".join(problems))
    data = {
        "cases": read_json(root / "cases.json"),
        "content": read_json(ROOT / "dashboard" / "content.json"),
        "runs": runs,
    }
    found = scan(json.dumps(data, ensure_ascii=False)) + scan(embed(data))
    if found:
        raise BuildError("Not written. The data looks like it contains: "
                         + ", ".join(sorted(set(found))))
    page = render(data, ROOT / "dashboard")
    found = scan(page)
    if found:
        raise BuildError("Not written. The page looks like it contains: " + ", ".join(found))
    return page, runs


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--results-dir", help="default: results/")
    parser.add_argument("--out", default=str(ROOT / "dashboard" / "index.html"))
    args = parser.parse_args(argv)
    try:
        page, runs = build(ROOT, args.results_dir)
    except BuildError as error:
        print(error, file=sys.stderr)
        return 1
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8", newline="\n")
    for run in runs:
        line = f"{run['name']}: {len(run['records'])} conversations | automatic "
        line += str(totals(r["verdict"] for r in run["records"]))
        if run["review"]:
            line += " | reviewed " + str(totals(r["reviewed"] for r in run["review"]["cases"]))
        else:
            line += " | not reviewed"
        print(line)
    print(f"Written: {out.name} ({len(page.encode('utf-8')) // 1024} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
