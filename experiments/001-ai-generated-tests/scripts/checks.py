"""Negative evidence checks run inside the offline Python image."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest

from evaluate import classify, matrix_run
from materials import VARIANTS, write_json
from report import check_study, score, suite_passed
from runner import extract_source, verify_saved_run


class EvidenceChecks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name) / "A1"
        self.folder.mkdir()
        self.meta = dict(kind="claude", agent="Claude Code", billing="api", id="A1", condition="A",
                         cli="2.1.332", model="claude-sonnet-5-5", settings={}, fingerprint="fixture",
                         commit="fixture", sdk="fixture", analysis_image="fixture", state="generated",
                         inputs={}, prompt_sha256="fixture")
        write_json(self.folder / "run.json", self.meta)
        self.passed = {v: {"Test": "Passed"} for v in VARIANTS}

    def test_mismatched_model_or_study(self):
        changed = dict(self.meta, observed_models=["unexpected"])
        write_json(self.folder / "run.json", changed)
        with self.assertRaises(RuntimeError):
            verify_saved_run(changed, "A1")
        with self.assertRaises(ValueError):
            check_study([self.folder], False)
        write_json(self.folder / "run.json", self.meta)
        for slot, changes in [("A0", {}), ("A2", {"condition": "B"}), ("A3", {"fingerprint": "changed"}),
                              ("A4", {"prompt_sha256": "changed"})]:
            other = self.folder.parent / slot
            other.mkdir()
            write_json(other / "run.json", dict(self.meta, id=slot, **changes))
            with self.assertRaises(ValueError):
                check_study([self.folder, other], False)

    def test_flaky_case_keeps_clean_reference(self):
        changed = deepcopy(self.passed)
        changed["D01"]["Test"] = "Failed"
        cases = classify(self.passed, changed)
        self.assertFalse(cases["Test"]["stable"])
        self.assertEqual(cases["Test"]["candidates"], {})
        self.assertTrue(suite_passed(cases, "reference"))

    def test_partial_and_duplicate_results(self):
        (self.folder / "reference-1.exit").write_text("0")
        item = '<UnitTestResult testName="Test" outcome="Passed"/>'
        for results in (item, item * 2):
            (self.folder / "reference-1.trx").write_text(
                f'<TestRun><Results>{results}</Results><ResultSummary outcome="Completed">'
                '<Counters total="2" passed="2" failed="0"/></ResultSummary></TestRun>')
            with self.assertRaises(ValueError):
                matrix_run(self.folder, "reference", 1)

    def test_incomplete_review_and_rejection(self):
        self.passed["D01"]["Test"] = "Failed"
        cases = classify(self.passed, self.passed)
        write_json(self.folder / "evaluation.json", dict(status="evaluated", compiled=True, cases=cases,
                                                         eligible=True, metrics={}))
        review = self.folder / "review.json"
        write_json(review, [])
        with self.assertRaises(ValueError):
            score(self.folder)
        write_json(review, [dict(case="Test", fault="D01", direction="detect", decision="reject",
                                 reason="Unrelated exception in control fixture")])
        row = score(self.folder)
        self.assertEqual((row["detected"], row["invalid"]), (0, 1))

    def test_preserve_response(self):
        self.assertEqual(extract_source("```csharp\nclass Tests {}\n```"), "class Tests {}")
        self.assertEqual(extract_source("invalid source!"), "invalid source!")


if __name__ == "__main__":
    unittest.main()
