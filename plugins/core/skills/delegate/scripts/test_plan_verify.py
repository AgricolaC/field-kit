#!/usr/bin/env python3
"""Unit and red-team tests for plan_verify.py and plan-file (ADR-0041 Wave 1)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
PLAN_FILE = SCRIPTS_DIR / "plan-file"
sys.path.insert(0, str(SCRIPTS_DIR))
import plan_verify  # noqa: E402


def _make_plan_md(
    tasks_md: str,
    *,
    roles: list[dict] | None = None,
    must_haves: dict | None = None,
    spec_line: str = "",
) -> str:
    plan_obj: dict = {
        "goal": "Test goal",
        "budget": {"spawns": 2},
        "roles": roles
        if roles is not None
        else [
            {
                "name": "impl",
                "agent": "implementer",
                "model": "inherit",
                "write_scope": ["src/"],
                "deliverable": "impl done",
            }
        ],
    }
    if must_haves is not None:
        plan_obj["must_haves"] = must_haves
    header = f"# Test Plan\n\n{spec_line}\n\n" if spec_line else "# Test Plan\n\n"
    return (
        f"{header}{tasks_md}\n\n"
        f"```json plan\n{json.dumps(plan_obj, indent=2)}\n```\n"
    )


class PlanVerifyTests(unittest.TestCase):
    def _run_plan_file(self, root: Path, plan_path: Path, *extra_args: str) -> subprocess.CompletedProcess:
        env = os.environ.copy()
        env["FIELD_KIT_STATE"] = str(root / ".state")
        return subprocess.run(
            [sys.executable, str(PLAN_FILE), str(plan_path), *extra_args],
            cwd=str(root),
            env=env,
            capture_output=True,
            text=True,
        )

    def test_valid_dag_computes_waves_and_writes_state(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tasks = """### Task 1: Base module
- **Write scope**: `["src/a.py"]`
- **Done**: `python3 -m unittest`
- [ ] Step 1: Implement base.

### Task 2: Sibling module
- **Write scope**: `["src/b.py"]`
- **Done**: `python3 -m unittest`
- [ ] Step 1: Implement sibling.

### Task 3: Integration
- **Write scope**: `["src/c.py"]`
- **Blocked by**: `[1, 2]`
- **Done**: `python3 -m unittest`
- [ ] Step 1: Wire a and b.
"""
            plan_path = root / "demo.md"
            plan_path.write_text(_make_plan_md(tasks))
            res = self._run_plan_file(root, plan_path)
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("wave 1: Tasks 1, 2", res.stdout)
            self.assertIn("wave 2: Tasks 3", res.stdout)
            self.assertTrue((root / ".state" / "plans" / "demo.json").is_file())

    def test_redteam_cyclic_dag_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tasks = """### Task 1: A
- **Write scope**: `["src/a.py"]`
- **Blocked by**: `[2]`
- **Done**: `python3 --version`

### Task 2: B
- **Write scope**: `["src/b.py"]`
- **Blocked by**: `[1]`
- **Done**: `python3 --version`
"""
            plan_path = root / "cycle.md"
            plan_path.write_text(_make_plan_md(tasks))
            res = self._run_plan_file(root, plan_path)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("dependency cycle", res.stderr)

    def test_redteam_same_wave_write_scope_collision_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tasks = """### Task 1: A
- **Write scope**: `["src/shared/"]`
- **Done**: `python3 --version`

### Task 2: B
- **Write scope**: `["src/shared/sub.py"]`
- **Done**: `python3 --version`
"""
            plan_path = root / "collide.md"
            plan_path.write_text(_make_plan_md(tasks))
            res = self._run_plan_file(root, plan_path)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("write-scope collision", res.stderr)

    def test_redteam_role_scope_mismatch_and_placeholders_fail(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tasks = """### Task 1: Outside role scope
- **Write scope**: `["other/x.py"]`
- **Done**: `python3 --version`
- [ ] Step 1: TBD
"""
            plan_path = root / "mismatch.md"
            plan_path.write_text(_make_plan_md(tasks))
            res = self._run_plan_file(root, plan_path)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("not covered by any role's write_scope", res.stderr)
            self.assertIn("placeholder 'TBD'", res.stderr)

    def test_redteam_unresolved_clarification_in_spec_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            spec = root / "spec.md"
            spec.write_text("# Spec\n\n[NEEDS CLARIFICATION: auth mode?]\n")
            tasks = """### Task 1: A
- **Write scope**: `["src/a.py"]`
- **Done**: `python3 --version`
"""
            plan_path = root / "clarify.md"
            plan_path.write_text(_make_plan_md(tasks, spec_line="**Spec:** spec.md"))
            res = self._run_plan_file(root, plan_path)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("[NEEDS CLARIFICATION]", res.stderr)

    def test_missing_done_runner_warns_only(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tasks = """### Task 1: A
- **Write scope**: `["src/a.py"]`
- **Done**: `FOO=1 definitely-missing-runner-xyz --flag`
"""
            plan_path = root / "warn.md"
            plan_path.write_text(_make_plan_md(tasks))
            res = self._run_plan_file(root, plan_path)
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("warning: Task 1 Done runner 'definitely-missing-runner-xyz' not found", res.stderr)

    def test_close_without_must_haves_is_backward_compatible(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan_path = root / "compat.md"
            plan_path.write_text(_make_plan_md("### Task 1: A\n- **Write scope**: `[\"src/a.py\"]`\n- **Done**: `true`"))
            res = self._run_plan_file(root, plan_path, "--close")
            self.assertEqual(res.returncode, 0, res.stderr)

    def test_must_haves_catches_missing_stub_and_unwired_and_force_close_logs_board(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "src").mkdir()
            (root / "src" / "stub.py").write_text("def run():\n    raise NotImplementedError()\n")
            (root / "src" / "entry.py").write_text("print('hello')\n")
            must_haves = {
                "artifacts": ["src/missing.py", "src/stub.py"],
                "key_links": [
                    {"from": "src/entry.py", "to": "src/stub.py", "pattern": "from stub import"}
                ],
            }
            plan_path = root / "mh.md"
            plan_path.write_text(_make_plan_md("### Task 1: A\n- **Write scope**: `[\"src/\"]`\n- **Done**: `true`", must_haves=must_haves))

            res = self._run_plan_file(root, plan_path, "--close")
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("[MISSING] src/missing.py", res.stderr)
            self.assertIn("[STUB] src/stub.py", res.stderr)
            self.assertIn("[UNWIRED] src/entry.py -> src/stub.py", res.stderr)

            # --force-close without --reason fails closed
            bad_force = self._run_plan_file(root, plan_path, "--close", "--force-close")
            self.assertNotEqual(bad_force.returncode, 0)

            # --force-close with --reason logs to .sdd/<slug>/board.md and closes
            ok_force = self._run_plan_file(
                root, plan_path, "--close", "--force-close", "--reason", "manual spike"
            )
            self.assertEqual(ok_force.returncode, 0, ok_force.stderr)
            board_text = (root / ".sdd" / "mh" / "board.md").read_text()
            self.assertIn("force-close: manual spike", board_text)

    def test_must_haves_passes_when_substantive_and_wired(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "src").mkdir()
            (root / "src" / "mod.py").write_text("def greet() -> str:\n    return 'hi'\n")
            (root / "src" / "entry.py").write_text("from mod import greet\nprint(greet())\n")
            must_haves = {
                "artifacts": ["src/mod.py", "src/entry.py"],
                "key_links": [
                    {"from": "src/entry.py", "to": "src/mod.py", "pattern": r"from mod import\s+greet"}
                ],
            }
            plan_path = root / "ok.md"
            plan_path.write_text(_make_plan_md("### Task 1: A\n- **Write scope**: `[\"src/\"]`\n- **Done**: `true`", must_haves=must_haves))
            res = self._run_plan_file(root, plan_path, "--close")
            self.assertEqual(res.returncode, 0, res.stderr)

    def test_redteam_must_haves_schema_validated_at_lint_time(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bad_mh = {
                "artifact": ["src/a.py"],
                "key_links": [{"from": "src/a.py", "to": "../escape.py", "pattern": "[unclosed"}],
            }
            plan_path = root / "badmh.md"
            plan_path.write_text(_make_plan_md("### Task 1: A\n- **Write scope**: `[\"src/a.py\"]`\n- **Done**: `true`", must_haves=bad_mh))
            res = self._run_plan_file(root, plan_path)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("unknown key(s): ['artifact']", res.stderr)
            self.assertIn("must be relative inside repo", res.stderr)
            self.assertIn("invalid regex", res.stderr)

    def test_redteam_traversal_duplicate_task_and_fence_safety(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tasks = """```markdown
### Task 99: Example inside fence
- **Write scope**: `["bad/"]`
```

### Task 1: Real
- **Write scope**: `["src/foo/../outside.py"]`
- **Done**: `OUT=$(mktemp -d)/x python3 --version`
- [ ] Check that `TODO:` stays in inline code.

### Notes
TBD in sibling section should not belong to Task 1? Wait: Task 1 already ended.
"""
            plan_path = root / "fence.md"
            plan_path.write_text(_make_plan_md(tasks))
            res = self._run_plan_file(root, plan_path)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("must be relative inside repository", res.stderr)
            self.assertNotIn("Task 99", res.stderr)
            self.assertNotIn("placeholder 'TBD'", res.stderr)
            self.assertNotIn("Runner", res.stderr)

            dup_tasks = "### Task 1: One\n- **Write scope**: `[\"src/a.py\"]`\n\n### Task 1: Dup\n- **Write scope**: `[\"src/b.py\"]`\n"
            dup_path = root / "dup.md"
            dup_path.write_text(_make_plan_md(dup_tasks))
            dup_res = self._run_plan_file(root, dup_path)
            self.assertNotEqual(dup_res.returncode, 0)
            self.assertIn("duplicate heading for Task 1", dup_res.stderr)

    def test_stub_detector_ignores_abstract_protocol_and_self(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "src").mkdir()
            (root / "src" / "iface.py").write_text(
                "from abc import ABC, abstractmethod\n"
                "from typing import Protocol\n\n"
                "class P(Protocol):\n"
                "    def run(self) -> int: ...\n\n"
                "class Base(ABC):\n"
                "    @abstractmethod\n"
                "    def work(self) -> None:\n"
                "        raise NotImplementedError()\n\n"
                "def real() -> str:\n"
                "    return 'TODO: allowed in string literal'\n"
            )
            (root / "src" / "doc.md").write_text("# Doc\nTODO: prose\n")
            plan = {
                "must_haves": {
                    "artifacts": [
                        "src/iface.py",
                        "src/doc.md",
                    ]
                }
            }
            self.assertEqual(plan_verify.verify_must_haves(plan, root), [])
            # Verify plan_verify.py itself is not flagged as a stub
            repo_root = SCRIPTS_DIR.parents[4]
            self_plan = {"must_haves": {"artifacts": ["plugins/core/skills/delegate/scripts/plan_verify.py"]}}
            self.assertEqual(plan_verify.verify_must_haves(self_plan, repo_root), [])


if __name__ == "__main__":
    unittest.main()
