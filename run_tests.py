"""Run the test cases against the agent.

  python run_tests.py --run smoke --reps 1     quick check
  python run_tests.py --run v1                 full run, 5 repetitions

Progress is saved after every conversation. Run the same command again to resume.
"""
import argparse
import datetime
import hashlib
import json
import os
import sys
from pathlib import Path

from agent.report import write_report
from agent.runner import DailyQuotaReached, Model, run_conversation
from agent.scoring import score

ROOT = Path(__file__).resolve().parent


def load_api_key():
    key = os.environ.get("GEMINI_API_KEY")
    env_file = ROOT / ".env"
    if not key and env_file.exists():
        for line in env_file.read_text(encoding="utf-8-sig").splitlines():
            name, _, value = line.partition("=")
            if name.strip() == "GEMINI_API_KEY":
                key = value.strip().strip("\"'")
    return key


def fingerprint(*paths):
    digest = hashlib.sha256()
    for path in paths:
        # normalise Windows line endings so the value is the same on every computer
        digest.update(path.read_bytes().replace(b"\r\n", b"\n"))
    return digest.hexdigest()[:12]


def main(argv=None, client=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--run", default="v1", help="name of the results folder")
    parser.add_argument("--reps", type=int, default=5)
    parser.add_argument("--cases", help="only these case numbers, e.g. 1,4,16")
    parser.add_argument("--model", default="gemini-3.5-flash-lite")
    parser.add_argument("--prompt", default="agent/prompt_v1.txt")
    parser.add_argument("--rpm", type=float, default=12, help="requests per minute")
    parser.add_argument("--results-dir", default=str(ROOT / "results"))
    args = parser.parse_args(argv)

    cases = json.loads((ROOT / "cases.json").read_text(encoding="utf-8"))
    selected = cases
    if args.cases:
        wanted = {int(n) for n in args.cases.split(",")}
        selected = [c for c in cases if c["id"] in wanted]

    prompt_path = ROOT / args.prompt
    folder = Path(args.results_dir) / args.run
    folder.mkdir(parents=True, exist_ok=True)
    meta = {
        "model": args.model,
        "prompt": args.prompt,
        "fingerprint": fingerprint(prompt_path, ROOT / "cases.json",
                                   ROOT / "agent" / "tools.py"),
        "started": datetime.datetime.now().isoformat(timespec="seconds"),
    }
    meta_file = folder / "meta.json"
    if meta_file.exists():
        saved = json.loads(meta_file.read_text(encoding="utf-8"))
        for field in ("model", "prompt", "fingerprint"):
            if saved[field] != meta[field]:
                sys.exit(f"The {field} changed since run '{args.run}' started. "
                         "Use a new name with --run.")
        meta = saved

    if client is None:
        key = load_api_key()
        if not key:
            sys.exit("No API key. Create a .env file with: GEMINI_API_KEY=your-key")
        from google import genai
        from google.genai import types
        client = genai.Client(api_key=key, http_options=types.HttpOptions(timeout=90_000))
    meta_file.write_text(json.dumps(meta, indent=2), encoding="utf-8")

    log = folder / "conversations.jsonl"
    records = []
    if log.exists():
        records = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines() if line]
    done = {(r["case_id"], r["rep"]) for r in records}
    todo = [(c, rep) for rep in range(1, args.reps + 1) for c in selected
            if (c["id"], rep) not in done]

    model = Model(client, args.model, prompt_path.read_text(encoding="utf-8"), args.rpm)
    print(f"{len(todo)} conversations to run ({len(done)} already saved).")
    exit_code = 0
    try:
        for index, (case, rep) in enumerate(todo, start=1):
            turns = run_conversation(model, [t["user"] for t in case["turns"]])
            verdict, reasons = score(case, turns)
            record = {"case_id": case["id"], "rep": rep, "verdict": verdict,
                      "reasons": reasons, "turns": turns,
                      "time": datetime.datetime.now().isoformat(timespec="seconds")}
            with open(log, "a", encoding="utf-8") as file:
                file.write(json.dumps(record, ensure_ascii=False) + "\n")
            records.append(record)
            print(f"[{index}/{len(todo)}] case {case['id']:>2} run {rep}: {verdict}")
    except DailyQuotaReached:
        print("\nDaily quota reached. Progress is saved: run the same command after the "
              "quota resets (midnight Pacific time).")
        exit_code = 2
    except KeyboardInterrupt:
        print("\nStopped. Progress is saved: run the same command to resume.")
        exit_code = 130
    except Exception as error:
        print(f"\nStopped by an error: {type(error).__name__}: {error}")
        print("Progress is saved: run the same command to resume.")
        exit_code = 1
    finally:
        write_report(folder, cases, records, meta)

    totals = {v: sum(r["verdict"] == v for r in records) for v in ("Pass", "Partial", "Fail")}
    print(f"\nSaved conversations: {len(records)} | {totals} | model requests now: {model.requests}")
    print(f"Report: {folder / 'summary.md'}")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
