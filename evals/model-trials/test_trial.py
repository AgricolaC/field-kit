"""Tests for the model-trials harness. Run: python3 -m unittest evals/model-trials/test_trial.py"""
import contextlib
import importlib.machinery
import importlib.util
import io
import json
import os
import tempfile
import unittest
from pathlib import Path

_PATH = str(Path(__file__).with_name("trial"))
_LOADER = importlib.machinery.SourceFileLoader("trial", _PATH)
trial = importlib.util.module_from_spec(importlib.util.spec_from_loader("trial", _LOADER))
_LOADER.exec_module(trial)

ITEMS = {"items": [
    {"id": "g-planted", "task": "grading", "prompt": "1. a\n2. b"},
    {"id": "g-clean", "task": "grading", "prompt": "1. a\n2. b"},
    {"id": "s-planted", "task": "source-check", "prompt": "Source: x\n1. y"},
]}
KEYS = {"keys": {"g-planted": 2, "g-clean": 0, "s-planted": 1}}


class TrialTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.vault = Path(self.tmp.name)
        self.store = self.vault / trial.STORE
        self.store.mkdir(parents=True)
        (self.store / "items.json").write_text(json.dumps(ITEMS))
        (self.store / "keys.json").write_text(json.dumps(KEYS))

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = trial.main(["--vault", str(self.vault), *argv])
        return code, out.getvalue()

    def rows(self):
        return trial.read_log(self.store)

    def test_score_covers_every_outcome(self):
        self.assertEqual(trial.score(2, 2), "hit")
        self.assertEqual(trial.score(2, 0), "miss")
        self.assertEqual(trial.score(2, 3), "wrong-step")
        self.assertEqual(trial.score(0, 0), "clean-pass")
        self.assertEqual(trial.score(0, 1), "false-alarm")

    def test_next_prints_the_prompt_and_never_the_key(self):
        code, out = self.run_cli("next", "--task", "grading", "--model", "M", "--effort", "High")
        self.assertEqual(code, 0)
        self.assertIn("ITEM g-clean", out)
        self.assertIn("--model m --effort high", out)
        self.assertNotIn('"keys"', out)

    def test_next_is_read_only(self):
        self.run_cli("next", "--task", "grading", "--model", "m", "--effort", "high")
        self.assertEqual(self.rows(), [])

    def test_answer_records_the_outcome(self):
        code, out = self.run_cli("answer", "g-planted", "--pick", "2", "--model", "m", "--effort", "high", "--seconds", "41")
        self.assertEqual(code, 0)
        self.assertIn("hit", out)
        row = self.rows()[0]
        self.assertEqual((row["kind"], row["task"], row["outcome"], row["seconds"]), ("canary", "grading", "hit", 41.0))

    def test_one_canary_per_task_per_day_unless_forced(self):
        self.run_cli("answer", "g-planted", "--pick", "0", "--model", "m", "--effort", "high")
        _, out = self.run_cli("next", "--task", "grading", "--model", "m", "--effort", "high")
        self.assertIn("none due", out)
        _, other = self.run_cli("next", "--task", "source-check", "--model", "m", "--effort", "high")
        self.assertIn("ITEM s-planted", other)
        _, forced = self.run_cli("next", "--task", "grading", "--model", "m", "--effort", "high", "--force")
        self.assertIn("ITEM g-clean", forced)

    def test_next_prefers_the_item_this_model_has_seen_least(self):
        self.run_cli("answer", "g-clean", "--pick", "0", "--model", "m", "--effort", "high")
        _, out = self.run_cli("next", "--task", "grading", "--model", "m", "--effort", "high", "--force")
        self.assertIn("ITEM g-planted", out)
        _, other_model = self.run_cli("next", "--task", "grading", "--model", "n", "--effort", "high", "--force")
        self.assertIn("ITEM g-clean", other_model)

    def test_unknown_item_and_negative_pick_fail(self):
        for argv in (("answer", "nope", "--pick", "1"), ("answer", "g-clean", "--pick", "-1")):
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                self.run_cli(*argv, "--model", "m", "--effort", "high")
        self.assertEqual(self.rows(), [])

    def test_report_counts_canary_and_natural_separately(self):
        self.run_cli("answer", "g-planted", "--pick", "2", "--model", "m", "--effort", "high")
        self.run_cli("answer", "g-planted", "--pick", "0", "--model", "m", "--effort", "high")
        self.run_cli("answer", "g-clean", "--pick", "1", "--model", "m", "--effort", "high")
        self.run_cli("note", "--task", "grading", "--model", "m", "--effort", "high",
                     "--outcome", "checker-caught", "--checker", "c", "--detail", "sign")
        _, out = self.run_cli("report", "--json")
        cell = json.loads(out)["cells"][0]
        self.assertEqual((cell["planted"], cell["hit"], cell["miss"], cell["clean"], cell["false_alarm"]), (2, 1, 1, 1, 1))
        self.assertEqual(cell["natural"], {"checker-caught": 1})
        self.assertFalse(cell["enough"])
        _, text = self.run_cli("report")
        self.assertIn("fewer than 10 planted trials", text)

    def test_missing_vault_fails(self):
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            trial.main(["--vault", str(self.vault / "absent"), "report"])

    def test_next_recommends_submit(self):
        code, out = self.run_cli("next", "--task", "grading", "--model", "m", "--effort", "high")
        self.assertEqual(code, 0)
        self.assertIn("trial submit", out)

    def test_submit_and_grade_with_unreadable_keys(self):
        keys_path = self.store / "keys.json"
        os.chmod(keys_path, 0o000)
        try:
            # Verify keys.json is actually unreadable (skip chmod check only if running as root)
            unreadable = False
            try:
                keys_path.read_text()
            except PermissionError:
                unreadable = True

            if unreadable:
                err = io.StringIO()
                with self.assertRaises(SystemExit), contextlib.redirect_stderr(err):
                    self.run_cli("answer", "g-planted", "--pick", "2", "--model", "m", "--effort", "high")
                self.assertIn("trial submit", err.getvalue())

            # submit MUST succeed even with chmod 000 on keys.json (using --item / --answer flags)
            code, out = self.run_cli(
                "submit", "--item", "g-planted", "--answer", "2",
                "--model", "m", "--effort", "high",
            )
            self.assertEqual(code, 0)
            self.assertIn("submitted", out)
            # Also test positional + --pick form with --vault after subcommand
            out2 = io.StringIO()
            with contextlib.redirect_stdout(out2):
                code2 = trial.main([
                    "submit", "g-clean", "--pick", "1",
                    "--model", "m", "--effort", "high",
                    "--vault", str(self.vault),
                ])
            self.assertEqual(code2, 0)
            self.assertEqual(self.rows(), [])
            pending_lines = (self.store / "pending.jsonl").read_text().splitlines()
            self.assertEqual(len(pending_lines), 2)
        finally:
            os.chmod(keys_path, 0o600)

        # Operator runs grade (with --vault after subcommand)
        out_grade = io.StringIO()
        with contextlib.redirect_stdout(out_grade):
            code_g = trial.main(["grade", "--vault", str(self.vault)])
        self.assertEqual(code_g, 0)
        self.assertIn("graded: 2", out_grade.getvalue())
        rows = self.rows()
        self.assertEqual(len(rows), 2)
        self.assertEqual([(r["item"], r["outcome"]) for r in rows], [("g-planted", "hit"), ("g-clean", "false-alarm")])

        # Idempotent second grade does NOT duplicate rows
        _, out_grade2 = self.run_cli("grade")
        self.assertIn("0", out_grade2)
        self.assertEqual(len(self.rows()), 2)

        # Report reflects the graded rows
        _, rep_out = self.run_cli("report", "--json")
        cell = json.loads(rep_out)["cells"][0]
        self.assertEqual((cell["planted"], cell["hit"], cell["clean"], cell["false_alarm"]), (1, 1, 1, 1))

    def test_grade_skips_corrupt_pending_entries_without_halting(self):
        self.run_cli("submit", "g-planted", "--pick", "2", "--model", "m", "--effort", "high")
        with (self.store / "pending.jsonl").open("a", encoding="utf-8") as handle:
            handle.write("{corrupt json\n")
            handle.write(json.dumps({"item": "unknown-item", "pick": 1, "model": "m", "effort": "high"}) + "\n")
        # Include malformed JSON, missing/unknown item, and unhashable non-string submission_id (N3)
        with (self.store / "pending.jsonl").open("a", encoding="utf-8") as f:
            f.write('{"submission_id": ["x"], "item": "g1", "pick": 2}\n')
        err = io.StringIO()
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = trial.main(["grade", "--vault", str(self.vault)])
        self.assertEqual(code, 0)
        self.assertIn("graded: 1", out.getvalue())
        self.assertIn("skipped 3", out.getvalue())
        self.assertIn("skipping", err.getvalue())
        self.assertEqual(len(self.rows()), 1)
        remaining = [ln for ln in (self.store / "pending.jsonl").read_text().splitlines() if ln.strip()]
        self.assertEqual(len(remaining), 3)


if __name__ == "__main__":
    unittest.main()
