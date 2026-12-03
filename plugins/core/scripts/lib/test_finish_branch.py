#!/usr/bin/env python3
"""Unit tests for automatic plan-file --close wiring in bin/finish-branch."""
from __future__ import annotations

import importlib.machinery
import importlib.util
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
FINISH_BRANCH = ROOT / "bin" / "finish-branch"
PLAN_FILE = ROOT / "plugins" / "core" / "skills" / "delegate" / "scripts" / "plan-file"

_loader = importlib.machinery.SourceFileLoader("finish_branch_mod", str(FINISH_BRANCH))
_spec = importlib.util.spec_from_loader("finish_branch_mod", _loader)
assert _spec is not None
finish_branch = importlib.util.module_from_spec(_spec)
_loader.exec_module(finish_branch)


def _git(repo: Path, *args: str) -> str:
    res = subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        capture_output=True,
        text=True,
    )
    return res.stdout.strip()


class FinishBranchPlanCloseTests(unittest.TestCase):
    def _init_repo_with_plan(self, repo: Path, *, with_artifact: bool) -> Path:
        _git(repo, "init", "-q", "-b", "main")
        _git(repo, "config", "user.email", "test@example.com")
        _git(repo, "config", "user.name", "Test")
        (repo / "README.md").write_text("base\n")
        _git(repo, "add", "README.md")
        _git(repo, "commit", "-q", "-m", "chore: base")

        _git(repo, "checkout", "-q", "-b", "feat/demo")
        (repo / "docs" / "plans").mkdir(parents=True)
        plan_obj = {
            "goal": "Demo",
            "budget": {"spawns": 1},
            "roles": [{
                "name": "impl", "agent": "implementer", "model": "inherit",
                "write_scope": ["src/"], "deliverable": "done",
            }],
            "must_haves": {"artifacts": ["src/out.py"]},
        }
        plan_path = repo / "docs" / "plans" / "demo.md"
        plan_path.write_text(
            "# Demo\n\n### Task 1: Build\n- **Write scope**: `[\"src/out.py\"]`\n"
            "- **Done**: `true`\n\n"
            f"```json plan\n{json.dumps(plan_obj)}\n```\n"
        )
        if with_artifact:
            (repo / "src").mkdir()
            (repo / "src" / "out.py").write_text("def ok() -> int:\n    return 1\n")
        _git(repo, "add", ".")
        _git(
            repo, "commit", "-q",
            "-m", "feat: add demo",
            "--trailer", "Plan: demo",
            "--trailer", "Task: 1",
        )
        return plan_path

    def test_close_branch_plans_passes_when_must_haves_satisfied(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = base / "repo"
            repo.mkdir()
            self._init_repo_with_plan(repo, with_artifact=True)
            old = os.environ.get("FIELD_KIT_STATE")
            os.environ["FIELD_KIT_STATE"] = str(base / "state")
            try:
                ok = finish_branch.close_branch_plans(
                    str(repo), "main", plan_file_script=PLAN_FILE
                )
                self.assertTrue(ok)
                closed = json.loads((base / "state" / "plans" / "demo.json").read_text())
                self.assertEqual(closed["status"], "done")
            finally:
                if old is None:
                    os.environ.pop("FIELD_KIT_STATE", None)
                else:
                    os.environ["FIELD_KIT_STATE"] = old

    def test_close_branch_plans_blocks_when_must_haves_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = base / "repo"
            repo.mkdir()
            self._init_repo_with_plan(repo, with_artifact=False)
            old = os.environ.get("FIELD_KIT_STATE")
            os.environ["FIELD_KIT_STATE"] = str(base / "state")
            try:
                ok = finish_branch.close_branch_plans(
                    str(repo), "main", plan_file_script=PLAN_FILE
                )
                self.assertFalse(ok)
                self.assertFalse((base / "state" / "plans" / "demo.json").exists())
            finally:
                if old is None:
                    os.environ.pop("FIELD_KIT_STATE", None)
                else:
                    os.environ["FIELD_KIT_STATE"] = old


if __name__ == "__main__":
    unittest.main()
