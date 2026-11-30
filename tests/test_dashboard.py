"""Tests for build_dashboard.py. Standard library only.

  python -m unittest tests.test_dashboard

Runs made up inside these tests exist only in a temporary folder.
"""
import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path

import build_dashboard as dash

ROOT = dash.ROOT


def embedded(page):
    return json.loads(re.search(r'id="data">(.*?)</script>', page, re.S).group(1))


class DashboardTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.results = Path(folder.name) / "results"
        shutil.copytree(ROOT / "results" / "smoke", self.results / "smoke")

    def edit_first_record(self, change):
        log = self.results / "smoke" / "conversations.jsonl"
        lines = log.read_text(encoding="utf-8").split("\n")
        record = json.loads(lines[0])
        change(record)
        lines[0] = json.dumps(record, ensure_ascii=False)
        log.write_text("\n".join(lines), encoding="utf-8")

    def test_first_run_matches_the_report(self):
        runs, problems = dash.load_runs(self.results)
        self.assertEqual(problems, [])
        run = runs[0]
        self.assertEqual(dash.totals(r["verdict"] for r in run["records"]),
                         {"Pass": 17, "Partial": 0, "Fail": 3})
        self.assertEqual(dash.totals(r["reviewed"] for r in run["review"]["cases"]),
                         {"Pass": 2, "Partial": 15, "Fail": 3})

    def test_a_mismatch_stops_the_build(self):
        path = self.results / "smoke" / "reviewed.json"
        review = json.loads(path.read_text(encoding="utf-8"))
        review["cases"][0]["reviewed"] = "Pass"
        path.write_text(json.dumps(review), encoding="utf-8")
        with self.assertRaisesRegex(dash.BuildError, "reviewed totals"):
            dash.build(ROOT, self.results)

    def test_model_text_cannot_leave_the_data_block(self):
        attack = '</script><script>window.hacked=1</script><img src=x onerror=alert(1)> & @@SCRIPT@@ \u2028'
        self.edit_first_record(lambda r: r["turns"][0].update(reply=attack))
        page, _ = dash.build(ROOT, self.results)
        self.assertNotIn("<img src=x", page)
        self.assertNotIn("<script>window.hacked", page)
        self.assertEqual(page.count("</script>"), 2)
        self.assertEqual(embedded(page)["runs"][0]["records"][0]["turns"][0]["reply"], attack)

    def test_keys_and_personal_paths_are_refused(self):
        for secret in ("AIza" + "x" * 35, r"C:\Users\someone\file.txt", "/home/someone/.env"):
            self.edit_first_record(lambda r: r["turns"][0].update(reply=secret))
            with self.assertRaisesRegex(dash.BuildError, "Not written"):
                dash.build(ROOT, self.results)

    def test_page_loads_nothing_external(self):
        page, _ = dash.build(ROOT, self.results)
        self.assertIsNone(re.search(r"<(script|img|iframe)[^>]+src=|<link\b|@import|url\(", page))
        self.assertIn("default-src 'none'", page)
        self.assertNotIn("innerHTML =", page)

    def test_a_second_run_without_review_is_included(self):
        shutil.copytree(self.results / "smoke", self.results / "test-only")
        (self.results / "test-only" / "reviewed.json").unlink()
        page, runs = dash.build(ROOT, self.results)
        self.assertEqual(len(runs), 2)
        self.assertIsNone([r for r in runs if r["name"] == "test-only"][0]["review"])
        self.assertEqual(len(embedded(page)["runs"]), 2)

    def test_committed_page_is_up_to_date(self):
        page, _ = dash.build(ROOT)
        saved = (ROOT / "dashboard" / "index.html").read_text(encoding="utf-8")
        self.assertEqual(page, saved, "run: python build_dashboard.py")


if __name__ == "__main__":
    unittest.main()
