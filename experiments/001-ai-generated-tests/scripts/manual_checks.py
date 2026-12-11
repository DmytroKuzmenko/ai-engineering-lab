"""Synthetic file handoffs in temporary storage. These checks never launch a client."""
import io
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from manual import Study
from materials import ROOT, digest, schedule, write_json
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
        self.enterContext(patch("manual.sys.stdout")).isatty.return_value = True
        self.stdin = self.enterContext(patch("manual.sys.stdin"))
        self.stdin.isatty.return_value = True
        self.stdin.buffer = io.BytesIO()
        self.answer = self.enterContext(patch("builtins.input", return_value="complete"))

    def study(self, name):
        return Study(name, self.base, "synthetic-control", "test-only")

    def start_control(self, study):
        folder, meta = study.prepare()
        study.opened(folder, meta, "offline fixture")
        return folder, meta

    def finish_control(self, study):
        folder, meta = self.start_control(study)
        study.exited(folder, meta, 0)
        (folder / "inbox/response.txt").write_bytes(self.raw)
        study.collect(confirmed=True)
        return folder

    def test_both_schedules_identical_and_isolated(self):
        self.assertEqual(schedule(), "A1 D1 C1 B1 B2 D2 C2 A2 B3 C3 A3 D3 D4 C4 A4 B4 A5 C5 D5 B5".split())
        for slot in schedule():
            left = self.finish_control(self.claude)
            right = self.finish_control(self.codex)
            self.assertNotEqual(left, right)
            for folder in (left, right):
                self.assertEqual(folder.name, slot)
                self.assertEqual((folder / "inbox/response.txt").read_bytes(), self.raw)
                self.assertEqual((folder / "Generated.cs").read_bytes(), self.raw)
                meta = read(folder / "run.json")
                self.assertEqual(meta["response_sha256"], meta["source_sha256"])
                self.assertEqual(meta["transfer_status"], "complete")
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
            self.claude.collect()
        (folder / "inbox/response.txt").write_bytes(self.raw)
        with self.assertRaises(RuntimeError):
            self.claude.collect(unsubmitted=True)
        self.study("claude").collect(confirmed=True)
        with self.assertRaises(RuntimeError):
            self.claude.collect(confirmed=True)
        self.assertEqual(self.claude.prepare()[0].name, "D1")

    def test_fenced_noncompiling_reply_and_separate_hashes(self):
        folder, _ = self.start_control(self.claude)
        broken = (ROOT / "controls/Broken.cs").read_bytes()
        reply = b"```csharp\r\n" + broken + b"\r\n```\r\n"
        self.stdin.buffer = io.BytesIO(reply)
        self.claude.collect(confirmed=True)
        original = folder / "inbox/response.txt"
        self.assertEqual(original.read_bytes(), reply)
        self.assertEqual((folder / "Generated.cs").read_bytes(), broken)
        meta = self.claude.audit()[0]
        self.assertEqual(meta["response_sha256"], digest(reply))
        self.assertEqual(meta["source_sha256"], digest(broken))
        original.write_bytes(broken)
        with self.assertRaises(RuntimeError):
            self.claude.audit()

    def test_preserve_prose_around_code(self):
        folder, _ = self.start_control(self.claude)
        reply = b"Here is the file.\n```cs\n" + self.raw + b"\n```"
        self.stdin.buffer = io.BytesIO(reply)
        self.claude.collect(confirmed=True)
        self.assertEqual((folder / "Generated.cs").read_bytes(), reply)

    def test_no_code_preserves_the_complete_reply(self):
        self.answer.return_value = "no-code"
        for reply in (b"I cannot provide this.", b"Consider testing the boundary.", b""):
            folder, _ = self.start_control(self.claude)
            self.stdin.buffer = io.BytesIO(reply)
            self.claude.collect(confirmed=True)
            meta = self.claude.audit()[-1]
            self.assertEqual((folder / "inbox/response.txt").read_bytes(), reply)
            self.assertEqual(meta["response_sha256"], digest(reply))
            self.assertIsNone(meta["source_sha256"])
            self.assertFalse((folder / "Generated.cs").exists())
            self.assertEqual(score(folder)["status"], "generation_failed")

    def test_interrupted_transfer_requires_complete_original_and_confirmation(self):
        folder, _ = self.start_control(self.claude)
        original = folder / "inbox/response.txt"
        with patch.object(self.stdin.buffer, "read1", side_effect=[self.raw[:20], KeyboardInterrupt]):
            with self.assertRaises(KeyboardInterrupt):
                self.claude.collect(confirmed=True)
        self.assertEqual(original.read_bytes(), self.raw[:20])
        original.rename(folder / "partial.txt")
        with self.assertRaises(RuntimeError):
            self.study("claude").collect(unsubmitted=True)
        self.stdin.isatty.return_value = False
        self.stdin.buffer = io.BytesIO(self.raw)
        self.claude.collect(confirmed=True)
        self.answer.assert_not_called()
        self.assertEqual(self.claude.audit()[0]["state"], "opened")
        self.stdin.isatty.return_value = True
        self.answer.return_value = ""
        self.claude.collect(confirmed=True)
        self.assertFalse((folder / "Generated.cs").exists())
        self.assertEqual(self.claude.prepare()[0], folder)
        self.answer.return_value = "complete"
        self.study("claude").collect(confirmed=True)
        self.assertEqual((folder / "Generated.cs").read_bytes(), self.raw)
        self.assertEqual(len(self.claude.audit()[0]["sessions"]), 1)

    def test_reply_must_match_the_confirmed_bytes(self):
        folder, _ = self.start_control(self.claude)
        original = folder / "inbox/response.txt"
        original.write_bytes(self.raw)

        def change_reply(prompt):
            original.write_bytes(b"changed")
            return "complete"

        self.answer.side_effect = change_reply
        with self.assertRaises(RuntimeError):
            self.claude.collect(confirmed=True)
        self.assertFalse((folder / "Generated.cs").exists())
        self.assertEqual(self.claude.audit()[0]["state"], "opened")

    def test_failed_slot_preserves_partial_reply(self):
        folder, _ = self.start_control(self.codex)
        partial = folder / "inbox/response.txt"
        partial.write_bytes(b"interrupted")
        self.answer.return_value = "partial"
        self.codex.collect(failure="Interrupted control")
        self.assertEqual(partial.read_bytes(), b"interrupted")
        self.assertEqual(self.codex.audit()[0]["transfer_status"], "partial")
        row = score(folder)
        self.assertEqual((row["status"], row["detected"]), ("generation_failed", 0))
        self.assertEqual(self.codex.prepare()[0].name, "D1")

    def test_material_and_archive_integrity(self):
        folder, _ = self.start_control(self.claude)
        (folder / "inputs/Retail/Settlement.cs").write_text("unexpected edit")
        with self.assertRaises(ValueError):
            self.claude.audit()
        self.answer.return_value = "missing"
        self.claude.collect(failure="Source change")
        self.assertTrue(self.claude.audit()[0]["input_damage"])
        self.assertEqual(self.claude.audit()[0]["transfer_status"], "missing")
        self.answer.return_value = "complete"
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
        link = folder / "inbox/response.txt"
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
