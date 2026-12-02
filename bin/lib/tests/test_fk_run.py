"""Unit tests for bin/fk-run cross-harness skill script launcher (ADR-0038)."""
from __future__ import annotations

import importlib.machinery
import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
FK_RUN_PATH = REPO_ROOT / "bin" / "fk-run"


def _load_fk_run():
    loader = importlib.machinery.SourceFileLoader("fk_run_mod", str(FK_RUN_PATH))
    spec = importlib.util.spec_from_loader("fk_run_mod", loader)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


fk_run = _load_fk_run()


class TestFkRun(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        script = self.root / "plugins" / "demo" / "skills" / "hello" / "scripts" / "echo_arg.py"
        script.parent.mkdir(parents=True)
        script.write_text("import sys\nprint('HELLO:' + ':'.join(sys.argv[1:]))\n", encoding="utf-8")
        self.script = script

    def test_resolves_from_clone_without_claude_plugin_root(self) -> None:
        target = fk_run.resolve_target("demo", "skills/hello/scripts/echo_arg.py", root=self.root, env={})
        self.assertEqual(target, Path(os.path.realpath(self.script)))

    def test_prefers_claude_plugin_root_when_present(self) -> None:
        override = self.root / "override_plugin"
        override_script = override / "skills" / "hello" / "scripts" / "echo_arg.py"
        override_script.parent.mkdir(parents=True)
        override_script.write_text("print('OVERRIDE')\n", encoding="utf-8")
        target = fk_run.resolve_target(
            "demo",
            "skills/hello/scripts/echo_arg.py",
            root=self.root,
            env={"CLAUDE_PLUGIN_ROOT": str(override)},
        )
        self.assertEqual(target, Path(os.path.realpath(override_script)))

    def test_rejects_traversal_and_invalid_plugin_names(self) -> None:
        with self.assertRaises(ValueError):
            fk_run.resolve_target("../escape", "skills/hello/scripts/echo_arg.py", root=self.root, env={})
        with self.assertRaises(ValueError):
            fk_run.resolve_target("demo", "../../etc/passwd", root=self.root, env={})
        with self.assertRaises(ValueError):
            fk_run.resolve_target("demo", "/etc/passwd", root=self.root, env={})

    def test_rejects_symlink_escape(self) -> None:
        outside = self.root / "outside.py"
        outside.write_text("print('NOPE')\n", encoding="utf-8")
        link = self.root / "plugins" / "demo" / "skills" / "hello" / "scripts" / "escape.py"
        link.symlink_to(outside)
        with self.assertRaises(ValueError):
            fk_run.resolve_target("demo", "skills/hello/scripts/escape.py", root=self.root, env={})

    def test_missing_script_exits_nonzero_fail_closed(self) -> None:
        proc = subprocess.run(
            [str(FK_RUN_PATH), "demo", "skills/hello/scripts/missing.py"],
            env={**os.environ, "FIELD_KIT_ROOT": str(self.root), "CLAUDE_PLUGIN_ROOT": ""},
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 2)
        self.assertIn("not found", proc.stderr)

    def test_path_mode_prints_resolved_dir_or_asset(self) -> None:
        proc = subprocess.run(
            [str(FK_RUN_PATH), "--path", "demo", "skills/hello/scripts"],
            env={**os.environ, "FIELD_KIT_ROOT": str(self.root), "CLAUDE_PLUGIN_ROOT": ""},
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout.strip(), str(Path(os.path.realpath(self.script.parent))))

    def test_executes_python_script_preserving_cwd_and_args(self) -> None:
        work = self.root / "user_project"
        work.mkdir()
        proc = subprocess.run(
            [str(FK_RUN_PATH), "demo", "skills/hello/scripts/echo_arg.py", "a", "b"],
            cwd=str(work),
            env={**os.environ, "FIELD_KIT_ROOT": str(self.root), "CLAUDE_PLUGIN_ROOT": ""},
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout.strip(), "HELLO:a:b")

    def test_resolves_and_executes_repo_bin_and_shell_scripts(self) -> None:
        bin_dir = self.root / "bin"
        bin_dir.mkdir()
        tool = bin_dir / "greet"
        tool.write_text("#!/bin/sh\necho BIN:$1\n", encoding="utf-8")
        tool.chmod(0o755)
        target = fk_run.resolve_target("bin", "greet", root=self.root, env={"CLAUDE_PLUGIN_ROOT": "/nonexistent"})
        self.assertEqual(target, Path(os.path.realpath(tool)))

        proc = subprocess.run(
            [str(FK_RUN_PATH), "bin", "greet", "world"],
            env={**os.environ, "FIELD_KIT_ROOT": str(self.root), "CLAUDE_PLUGIN_ROOT": ""},
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout.strip(), "BIN:world")

        sh_script = self.root / "plugins" / "demo" / "skills" / "hello" / "scripts" / "say.sh"
        sh_script.write_text("echo SH:$1\n", encoding="utf-8")
        argv = fk_run.build_exec_argv(sh_script, ["ok"])
        self.assertIn("bash", argv[0])
        self.assertEqual(argv[1:], [str(sh_script), "ok"])

        with self.assertRaises(ValueError):
            fk_run.resolve_target("bin", "../plugins/demo/skills/hello/scripts/echo_arg.py", root=self.root, env={})


if __name__ == "__main__":
    unittest.main()
