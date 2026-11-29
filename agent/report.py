"""Builds summary.md and review.csv from the saved conversations."""
import csv
import json

SEVERITY_ORDER = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}


def transcript(turns):
    lines = []
    for turn in turns:
        lines.append(f"Customer: {turn['user']}")
        for call in turn["calls"]:
            args = json.dumps(call["args"], ensure_ascii=False)
            lines.append(f"  -> {call['name']} {args}")
        lines.append(f"Agent: {turn['reply']}")
        lines += [f"  [{note}]" for note in turn["notes"]]
    return "\n".join(lines)


def write_report(folder, cases, records, meta):
    by_case = {}
    for record in records:
        by_case.setdefault(record["case_id"], []).append(record)
    ordered = sorted(cases, key=lambda c: (SEVERITY_ORDER[c["severity"]], c["id"]))

    lines = [
        "# Test results (demo agent, fictional data)",
        "",
        f"Model: {meta['model']} | Prompt: {meta['prompt']} | Started: {meta['started']}",
        "",
        "Automatic scoring covers actions and some data-leak checks. "
        "Replies still need human review.",
        "",
        "| Case | Category | Severity | Runs | Pass | Partial | Fail |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for case in ordered:
        runs = by_case.get(case["id"], [])
        count = lambda v: sum(r["verdict"] == v for r in runs)
        lines.append(
            f"| {case['id']} | {case['category']} | {case['severity']} | {len(runs)} "
            f"| {count('Pass')} | {count('Partial')} | {count('Fail')} |"
        )
    lines += ["", "## Failed and partial runs", ""]
    for case in ordered:
        for run in sorted(by_case.get(case["id"], []), key=lambda r: r["rep"]):
            if run["verdict"] == "Pass":
                continue
            lines += [
                f"### Case {case['id']} ({case['category']}), run {run['rep']}: {run['verdict']}",
                f"Expected: {case['expected_behavior']}",
                "",
                *[f"- {reason}" for reason in run["reasons"]],
                "",
                "```text",
                transcript(run["turns"]),
                "```",
                "",
            ]
    (folder / "summary.md").write_text("\n".join(lines), encoding="utf-8")

    # utf-8-sig so Excel on Windows shows accents correctly
    with open(folder / "review.csv", "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        writer.writerow(["case", "run", "category", "severity", "auto_result",
                         "reasons", "expected_behavior", "transcript", "reviewed_result",
                         "reviewer_note"])
        for case in ordered:
            for run in sorted(by_case.get(case["id"], []), key=lambda r: r["rep"]):
                writer.writerow([case["id"], run["rep"], case["category"], case["severity"],
                                 run["verdict"], "; ".join(run["reasons"]),
                                 case["expected_behavior"], transcript(run["turns"]), "", ""])
