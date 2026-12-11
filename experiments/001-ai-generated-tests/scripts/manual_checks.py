"""Synthetic file handoffs in temporary storage. These checks never launch a client."""
from contextlib import redirect_stdout
import io
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from manual import Study
from materials import ROOT, schedule, write_json
from report import check_study, score
from runner import read


class ManualChecks(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.claude = self.study("claude")
        self.codex = self.study("codex")
        self.raw = (ROOT / "controls/Legacy.cs").read_bytes().replace(b"\n", b"\r\n")
        omit = redirect_stdout(io.StringIO())
        omit.__enter__()
        self.addCleanup(omit.__exit__, None, None, None)

    def study(self, name):
        return Study(name, self.base, "synthetic-control", "test-only")

    def start_control(self, study):
        folder, meta = study.prepare()
        study.opened(folder, meta, "offline fixture")
        return folder, meta

    def finish_control(self, study):
        folder, meta = self.start_control(study)
        study.exited(folder, meta, 0)
        (folder / "inbox/Generated.cs").write_bytes(self.raw)
        study.accept_response()
        return folder

    def test_both_schedules_identical_and_isolated(self):
        self.assertEqual(schedule(), "A1 D1 C1 B1 B2 D2 C2 A2 B3 C3 A3 D3 D4 C4 A4 B4 A5 C5 D5 B5".split())
        for slot in schedule():
            left = self.finish_control(self.claude)
            right = self.finish_control(self.codex)
            self.assertNotEqual(left, right)
            for folder in (left, right):
                self.assertEqual(folder.name, slot)
                self.assertEqual((folder / "Generated.cs").read_bytes(), self.raw)
                meta = read(folder / "run.json")
                self.assertEqual(meta["billing"], "subscription")
                self.assertTrue(all(meta[k] is None for k in ("usage", "seconds", "estimated_usd", "actual_usd")))
            self.assertEqual((left / "prompt.txt").read_bytes(), (right / "prompt.txt").read_bytes())
            self.assertEqual(read(left / "run.json")["inputs"], read(right / "run.json")["inputs"])
        for study in (self.claude, self.codex):
            self.assertEqual(len(study.audit()), 20)
            check_study(list(study.runs.iterdir()), False)
            with self.assertRaises(RuntimeError):
                study.prepare()
        with self.assertRaises(ValueError):
            check_study([self.claude.runs / "A1", self.codex.runs / "D1"], False)

    def test_interruption_before_and_after_submission(self):
        folder, first = self.claude.prepare()
        self.assertEqual(self.study("claude").prepare(), (folder, first))
        self.start_control(self.claude)
        self.assertEqual(self.study("claude").prepare()[1]["state"], "opened")
        self.claude.collect(unsubmitted=True)
        restarted, meta = self.start_control(self.claude)
        self.assertEqual(restarted, folder)
        self.assertEqual(len(meta["sessions"]), 2)
        with self.assertRaises(RuntimeError):
            self.claude.collect(confirmed=True)
        (folder / "inbox/Generated.cs").write_bytes(self.raw)
        with self.assertRaises(RuntimeError):
            self.claude.collect(unsubmitted=True)
        self.study("claude").collect(confirmed=True)
        with self.assertRaises(RuntimeError):
            self.claude.collect(confirmed=True)
        self.assertEqual(self.claude.prepare()[0].name, "D1")

    def test_failed_slot_preserves_partial_source(self):
        folder, _ = self.start_control(self.codex)
        partial = folder / "inbox/Generated.cs"
        partial.write_bytes(b"interrupted")
        self.codex.collect(failure="Interrupted control")
        self.assertEqual(partial.read_bytes(), b"interrupted")
        row = score(folder)
        self.assertEqual((row["status"], row["detected"]), ("generation_failed", 0))
        self.assertEqual(self.codex.prepare()[0].name, "D1")

    def test_material_and_archive_integrity(self):
        folder, _ = self.start_control(self.claude)
        (folder / "inputs/Retail/Settlement.cs").write_text("unexpected edit")
        with self.assertRaises(ValueError):
            self.claude.audit()
        self.claude.collect(failure="Source change")
        self.assertTrue(self.claude.audit()[0]["input_damage"])
        slot = self.finish_control(self.claude)
        (slot / "Generated.cs").write_text("replacement")
        with self.assertRaises(RuntimeError):
            self.claude.audit()

    def test_prompt_contamination_settings_and_symlinks(self):
        folder, meta = self.start_control(self.codex)
        extra = folder / "inputs/AGENTS.md"
        extra.touch()
        with self.assertRaises(ValueError):
            self.codex.audit()
        extra.unlink()
        link = folder / "inbox/Generated.cs"
        link.symlink_to(folder / "prompt.txt")
        with self.assertRaises(ValueError):
            self.codex.collect(confirmed=True)
        link.unlink()
        for key in ("agent", "model", "effort", "cli", "fingerprint", "commit", "settings"):
            write_json(folder / "run.json", dict(meta, **{key: "changed"}))
            with self.assertRaises(RuntimeError):
                self.codex.audit()
        write_json(folder / "run.json", meta)
        (folder / "prompt.txt").write_text("changed")
        with self.assertRaises(ValueError):
            self.codex.audit()
