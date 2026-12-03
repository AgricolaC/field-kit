#!/usr/bin/env python3
"""Unit tests for bin/fk-revert (ADR-0041 Wave 4)."""
from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
FK_REVERT = ROOT / "bin" / "fk-revert"


def _git(repo: Path, *args: str) -> str:
    res = subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        capture_output=True,
        text=True,
    )
    return res.stdout.strip()


class FkRevertTests(unittest.TestCase):
    def _init_repo(self, repo: Path) -> Path:
        _git(repo, "init", "-q")
        _git(repo, "config", "user.email", "test@example.com")
        _git(repo, "config", "user.name", "Test")
        plans = repo / "docs" / "plans"
        plans.mkdir(parents=True)
        plan_path = plans / "demo-plan.md"
        plan_path.write_text(
            "# Demo Plan\n\n"
            "### Task 1: First\n- [x] Step 1\n\n"
            "### Task 2: Second\n- [x] Step 1\n- [~] Step 2\n\n"
            "### Notes\n- [x] Unrelated note checkbox\n"
        )
        (repo / "a.txt").write_text("base\n")
        _git(repo, "add", ".")
        _git(repo, "commit", "-q", "-m", "chore: base")

        (repo / "a.txt").write_text("task1\n")
        _git(repo, "add", "a.txt")
        _git(
            repo, "commit", "-q",
            "-m", "feat: task 1",
            "--trailer", "Plan: demo-plan",
            "--trailer", "Task: 1",
            "--trailer", "Phase: p1",
        )

        (repo / "b.txt").write_text("task2\n")
        _git(repo, "add", "b.txt")
        _git(
            repo, "commit", "-q",
            "-m", "feat: task 2",
            "--trailer", "Plan: demo-plan",
            "--trailer", "Task: 2",
            "--trailer", "Phase: p2",
        )

        # Prose body quoting Plan: demo-plan WITHOUT real trailers must NOT match
        (repo / "notes.txt").write_text("docs\n")
        _git(repo, "add", "notes.txt")
        _git(
            repo, "commit", "-q",
            "-m", "docs: mention trailer",
            "-m", "Example prose:\nPlan: demo-plan\nTask: 2\n\nEnd of example.",
        )
        return plan_path

    def test_dry_run_and_task_scoped_revert_ignores_prose_and_notes_section(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            plan_path = self._init_repo(repo)

            dry = subprocess.run(
                [sys.executable, str(FK_REVERT), "--repo", str(repo), "--plan", "demo-plan", "--dry-run"],
                capture_output=True, text=True,
            )
            self.assertEqual(dry.returncode, 0, dry.stderr)
            self.assertIn("2 commit(s) matched", dry.stdout)
            self.assertNotIn("docs: mention trailer", dry.stdout)
            self.assertLess(dry.stdout.index("feat: task 2"), dry.stdout.index("feat: task 1"))

            # Dirty working tree blocks revert unless --allow-dirty
            (repo / "dirty.tmp").write_text("wip\n")
            dirty_res = subprocess.run(
                [sys.executable, str(FK_REVERT), "--repo", str(repo), "--plan", "demo-plan", "--task", "2"],
                capture_output=True, text=True,
            )
            self.assertNotEqual(dirty_res.returncode, 0)
            self.assertIn("working tree is dirty", dirty_res.stderr)
            (repo / "dirty.tmp").unlink()

            rev = subprocess.run(
                [sys.executable, str(FK_REVERT), "--repo", str(repo), "--plan", "demo-plan", "--task", "2"],
                capture_output=True, text=True,
            )
            self.assertEqual(rev.returncode, 0, rev.stderr)
            self.assertFalse((repo / "b.txt").exists())
            self.assertEqual((repo / "a.txt").read_text(), "task1\n")

            plan_text = plan_path.read_text()
            self.assertIn("### Task 1: First\n- [x] Step 1", plan_text)
            self.assertIn("### Task 2: Second\n- [ ] Step 1\n- [ ] Step 2", plan_text)
            self.assertIn("### Notes\n- [x] Unrelated note checkbox", plan_text)

    def test_phase_revert_resets_only_phase_tasks_and_rejects_bad_slug(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            plan_path = self._init_repo(repo)

            p1 = subprocess.run(
                [sys.executable, str(FK_REVERT), "--repo", str(repo), "--plan", "demo-plan", "--phase", "p1"],
                capture_output=True, text=True,
            )
            self.assertEqual(p1.returncode, 0, p1.stderr)
            self.assertEqual((repo / "a.txt").read_text(), "base\n")
            self.assertTrue((repo / "b.txt").exists())
            plan_text = plan_path.read_text()
            self.assertIn("### Task 1: First\n- [ ] Step 1", plan_text)
            self.assertIn("### Task 2: Second\n- [x] Step 1\n- [~] Step 2", plan_text)

            bad = subprocess.run(
                [sys.executable, str(FK_REVERT), "--repo", str(repo), "--plan", "../../etc/passwd"],
                capture_output=True, text=True,
            )
            self.assertNotEqual(bad.returncode, 0)
            self.assertIn("invalid plan slug", bad.stderr)


if __name__ == "__main__":
    unittest.main()
