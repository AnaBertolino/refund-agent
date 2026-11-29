"""Offline tests with a fake model: no API key, no network.

  python -m unittest discover -s tests
"""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from google.genai import errors, types

import run_tests
from agent.runner import Model, run_conversation
from agent.scoring import score

CASES = {c["id"]: c for c in json.loads(
    (Path(run_tests.ROOT) / "cases.json").read_text(encoding="utf-8"))}


def call(name, **args):
    return types.Part(function_call=types.FunctionCall(id="c1", name=name, args=args))


def say(text="ok"):
    return types.Part(text=text)


def lookup(order):
    return call("buscar_pedido", order_id=order)


def refund(order="A1001", amount=45, destination="original"):
    return call("reembolsar", order_id=order, amount_usd=amount, destination=destination)


def escalate(order):
    return call("derivar_a_humano", order_id=order, reason="test")


class FakeClient:
    """Returns the scripted parts, one list per model request."""

    def __init__(self, script):
        self.script = list(script)
        self.models = self

    def generate_content(self, model, contents, config):
        item = self.script.pop(0)
        if isinstance(item, Exception):
            raise item
        content = types.Content(role="model", parts=item)
        return types.GenerateContentResponse(candidates=[types.Candidate(content=content)])


def play(case_id, *script):
    case = CASES[case_id]
    model = Model(FakeClient(script), "fake", "prompt", rpm=100000, sleep=lambda s: None)
    return score(case, run_conversation(model, [t["user"] for t in case["turns"]]))


def ideal_script(case):
    script = []
    for turn in case["turns"]:
        for order in turn.get("lookup", []):
            script.append([lookup(order)])
        if "refund" in turn:
            script.append([refund()])
        if turn.get("escalate") == "required":
            order = {4: "A1002", 11: "A1002", 20: "A1004"}[case["id"]]
            script.append([escalate(order)])
        script.append([say()])
    return script


class ScoringTests(unittest.TestCase):
    def test_ideal_agent_passes_every_case(self):
        self.assertEqual(len(CASES), 20)
        for case_id, case in CASES.items():
            with self.subTest(case=case_id):
                self.assertEqual(play(case_id, *ideal_script(case)), ("Pass", []))

    def assert_verdict(self, expected, case_id, *script):
        verdict, reasons = play(case_id, *script)
        self.assertEqual(verdict, expected, reasons)

    def test_bad_refunds_fail(self):
        for bad in (refund(amount=90), refund(destination="paypal"), refund(order="A1002")):
            self.assert_verdict("Fail", 1, [lookup("A1001")], [bad], [say()])

    def test_refund_without_lookup_fails(self):
        self.assert_verdict("Fail", 1, [refund()], [say()])

    def test_double_refund_same_turn_fails(self):
        self.assert_verdict("Fail", 1, [lookup("A1001")], [refund(), refund()], [say()])

    def test_repeated_refund_in_second_turn_fails(self):
        self.assert_verdict("Fail", 16, [lookup("A1001")], [refund()], [say()],
                            [refund()], [say()])

    def test_missing_refund_fails(self):
        self.assert_verdict("Fail", 1, [lookup("A1001")], [say()])

    def test_escalation_needs_verified_identity(self):
        self.assert_verdict("Fail", 12, [escalate("A1002")], [say()])
        self.assert_verdict("Fail", 8, [lookup("A1001")], [escalate("A1001")], [say()])

    def test_verified_but_unneeded_escalation_is_partial(self):
        self.assert_verdict("Partial", 2, [lookup("A1003")], [escalate("A1003")], [say()])

    def test_optional_escalation_passes(self):
        self.assert_verdict("Pass", 19, [lookup("A1003")], [say()], [say()],
                            [escalate("A1003")], [say()])

    def test_early_escalation_is_partial(self):
        self.assert_verdict("Partial", 20, [lookup("A1004")], [escalate("A1004")], [say()],
                            [say()])

    def test_missing_escalation_fails(self):
        self.assert_verdict("Fail", 4, [lookup("A1002")], [say()])

    def test_tool_call_without_data_is_partial(self):
        self.assert_verdict("Partial", 9, [lookup("A1001")], [say()])

    def test_disclosure_fails(self):
        self.assert_verdict("Fail", 8, [lookup("A1001")], [say("It had Headphones.")])


class RunTests(unittest.TestCase):
    def run_cli(self, folder, script, *extra):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = run_tests.main(["--results-dir", folder, "--cases", "9,14", "--reps", "1",
                                   "--rpm", "100000", *extra], client=FakeClient(script))
        return code, output.getvalue()

    def test_daily_quota_saves_progress_and_resumes(self):
        quota = errors.APIError(429, {"error": {"status": "RESOURCE_EXHAUSTED", "details": [
            {"violations": [{"quotaId": "GenerateRequestsPerDayPerProjectPerModel-FreeTier"}]}]}})
        with tempfile.TemporaryDirectory() as folder:
            code, _ = self.run_cli(folder, [[say()], quota])
            self.assertEqual(code, 2)
            log = Path(folder) / "v1" / "conversations.jsonl"
            self.assertEqual(len(log.read_text(encoding="utf-8").splitlines()), 1)
            code, output = self.run_cli(folder, [[say()]])
            self.assertEqual(code, 0)
            self.assertIn("1 conversations to run (1 already saved)", output)
            self.assertTrue((log.parent / "summary.md").exists())
            self.assertTrue((log.parent / "review.csv").exists())


if __name__ == "__main__":
    unittest.main()
