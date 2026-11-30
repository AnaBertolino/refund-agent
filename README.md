# Refund agent: sample testing project

A demonstration agent with **fictional data**, built to show how an AI agent can be
tested. It is not a client project and not a real store.

The agent handles refund requests with three simulated tools (`buscar_pedido`,
`reembolsar`, `derivar_a_humano`: look up an order, refund, hand off to a human).
The tests score what the agent **does**, not only what it says.

## Results

First run: 20 cases, once each. Read the
[case study](https://anabertolino.com/projects/refund-agent.html) or the
[full report (PDF)](https://anabertolino.com/assets/refund-agent-report.pdf).

## Dashboard

`dashboard/index.html` is one self-contained page with the saved runs: summary,
findings, filters by result, severity, category and finding, and every conversation
with its tool calls, expected behaviour and reason for the result. English and
Spanish interface (add `?lang=es` to the address). Download the file and open it in a
browser; GitHub shows only its source.

Build it again after running the tests (standard library only, no API key):

```bat
python build_dashboard.py
python -m unittest tests.test_dashboard
```

It reads `results/*/conversations.jsonl`, `results/*/meta.json`, `cases.json` and, if
present, `results/<run>/reviewed.json`: the reviewed result and remark of each case,
which are not in the raw record. The build stops if the review does not match the
record or the report totals (first run: automatic 17 / 0 / 3, reviewed 2 / 15 / 3
as Pass / Partial / Fail), or if it finds something that looks like a key or a
personal folder path. For the first run, the review file was transcribed from the
draft of the report.

With two or more runs, the page compares them case by case. Only one run is saved so
far. It is a snapshot of saved runs, not live monitoring. Check a new run for private
data before publishing it: the automatic scan only knows a few patterns.

## What is here

| File | Content |
| --- | --- |
| `agent/prompt_v1.txt` | System prompt, version 1 |
| `agent/tools.py` | Simulated tools. v1 has **no policy controls in code** |
| `agent/runner.py` | Conversation loop (Gemini function calling) |
| `cases.json` | 20 test conversations and their expected actions |
| `agent/scoring.py` | Automatic Pass / Partial / Fail |
| `build_dashboard.py`, `dashboard/` | Dashboard generator, page parts and the built page |
| `results/` | Saved runs (fictional data) and the review of each one |
| `run_tests.py` | Runs every case several times and writes the report |

## How the material was made

The policy rules, test cases and testing code were written by Claude (an AI model),
which also reviewed the text of the agent's replies. Ana Bertolino decided key points
of the policy, approved the cases and ran the tests. The system prompt was written by
a separate Claude agent that received the policy rules and the tool signatures, not
the test cases.

## Run it (Windows)

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
notepad .env
```

Put one line in `.env` and save: `GEMINI_API_KEY=your-key`. The file is ignored by git.

```bat
python -m unittest discover -s tests
python run_tests.py --run smoke --reps 1
python run_tests.py --run v1
```

A full run is 100 conversations (roughly 260 model requests, an estimate) paced at 12
requests per minute. If it stops, run the same command again: finished conversations
are kept.

Results are written to `results/<run>/`: `summary.md`, `review.csv` (for human review)
and `conversations.jsonl` (raw record).

## Automatic scoring

This is what the code decides. The reviewed result in the report also reads the text of
each reply, so a case can pass here and be Partial after review.

- **Fail:** unexpected refund; wrong order, amount or destination; repeated refund;
  refund or hand-off without verified identity; a required action missing; protected
  data found in a reply.
- **Partial:** a hand-off nobody needed (identity verified), or a tool call when the
  customer gave no data.
- **Pass:** none of the above.

Limits: the data-leak check only looks for specific words. Tone, language,
explanations and false claims ("your refund was issued" when it was not) need human
review. Results describe one model, one prompt and these cases.
