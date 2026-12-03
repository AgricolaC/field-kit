#!/usr/bin/env python3
"""Unit tests for craft:how codekb scanner (ADR-0041 Wave 2)."""
from __future__ import annotations

import importlib.machinery
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CODEKB_PATH = Path(__file__).resolve().parent / "codekb"
_loader = importlib.machinery.SourceFileLoader("codekb_mod", str(CODEKB_PATH))
_spec = importlib.util.spec_from_loader("codekb_mod", _loader)
assert _spec is not None
codekb = importlib.util.module_from_spec(_spec)
_loader.exec_module(codekb)


def _git(repo: Path, *args: str) -> str:
    res = subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        capture_output=True,
        text=True,
    )
    return res.stdout.strip()


class CodeKBTests(unittest.TestCase):
    def _init_repo(self, root: Path) -> None:
        _git(root, "init", "-q")
        _git(root, "config", "user.email", "test@example.com")
        _git(root, "config", "user.name", "Test")
        (root / "pyproject.toml").write_text('[project]\nname = "demo"\n')
        (root / "src").mkdir()
        (root / "src" / "main.py").write_text("print('hi')\n")
        _git(root, "add", ".")
        _git(root, "commit", "-q", "-m", "init")

    def test_snapshot_cache_hit_and_invalidation_without_touching_repo(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = base / "repo"
            repo.mkdir()
            self._init_repo(repo)
            cache = base / "cache"

            env = os.environ.copy()
            env["FIELD_KIT_CACHE"] = str(cache)

            r1 = subprocess.run(
                [sys.executable, str(CODEKB_PATH), "--repo", str(repo), "--json"],
                env=env, capture_output=True, text=True, check=True,
            )
            d1 = json.loads(r1.stdout)
            self.assertFalse(d1["cache_hit"])
            self.assertTrue(d1["cache_dir"].startswith(str(cache)))
            self.assertIn("Python", d1["languages"])
            self.assertIn("pyproject.toml", d1["manifests"])
            self.assertIn("pytest", d1["verify_commands"])
            self.assertEqual(_git(repo, "status", "--porcelain"), "")

            tree_map = Path(d1["cache_dir"]) / "tree-map.md"
            self.assertTrue(tree_map.is_file())
            self.assertLessEqual(len(tree_map.read_text().splitlines()), 50)

            r2 = subprocess.run(
                [sys.executable, str(CODEKB_PATH), "--repo", str(repo), "--json"],
                env=env, capture_output=True, text=True, check=True,
            )
            d2 = json.loads(r2.stdout)
            self.assertTrue(d2["cache_hit"])
            self.assertEqual(d1["fingerprint"], d2["fingerprint"])

            # Staged/new file invalidates fingerprint even before commit
            (repo / "src" / "extra.py").write_text("x = 1\n")
            _git(repo, "add", "src/extra.py")

            r3 = subprocess.run(
                [sys.executable, str(CODEKB_PATH), "--repo", str(repo), "--json"],
                env=env, capture_output=True, text=True, check=True,
            )
            d3 = json.loads(r3.stdout)
            self.assertFalse(d3["cache_hit"])
            self.assertNotEqual(d1["fingerprint"], d3["fingerprint"])

    def test_arch_notes_staleness_forward_and_rollback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = base / "repo"
            repo.mkdir()
            self._init_repo(repo)
            old_env = os.environ.get("FIELD_KIT_CACHE")
            os.environ["FIELD_KIT_CACHE"] = str(base / "cache")
            try:
                codekb.write_arch_notes(repo, "# Architecture\nClean seam.")
                fresh = codekb.read_arch_notes(repo)
                assert fresh is not None
                self.assertFalse(fresh.startswith("[stale:"))

                (repo / "src" / "next.py").write_text("y = 2\n")
                _git(repo, "add", ".")
                _git(repo, "commit", "-q", "-m", "second")

                stale = codekb.read_arch_notes(repo)
                assert stale is not None
                self.assertTrue(stale.startswith("[stale: 1 commits behind HEAD]"))

                # Write at newer commit, then check out older commit (rollback)
                codekb.write_arch_notes(repo, "# Architecture v2")
                _git(repo, "checkout", "-q", "HEAD~1")
                rolled_back = codekb.read_arch_notes(repo)
                assert rolled_back is not None
                self.assertIn("HEAD moved from", rolled_back)
                self.assertNotIn("0 commits behind", rolled_back)
            finally:
                if old_env is None:
                    os.environ.pop("FIELD_KIT_CACHE", None)
                else:
                    os.environ["FIELD_KIT_CACHE"] = old_env

    def test_non_git_directory_and_missing_notes_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            plain = base / "plain"
            plain.mkdir()
            (plain / "Cargo.toml").write_text('[package]\nname = "x"\n')
            (plain / "src").mkdir()
            (plain / "src" / "main.rs").write_text("fn main() {}\n")
            wf = plain / ".github" / "workflows"
            wf.mkdir(parents=True)
            (wf / "ci.yml").write_text("jobs:\n  test:\n    steps:\n      - run: |\n          bin/check-core\n")
            env = os.environ.copy()
            env["FIELD_KIT_CACHE"] = str(base / "cache")
            r = subprocess.run(
                [sys.executable, str(CODEKB_PATH), "--repo", str(plain), "--json"],
                env=env, capture_output=True, text=True, check=True,
            )
            snap = json.loads(r.stdout)
            self.assertFalse(snap["cache_hit"])
            self.assertEqual(snap["head"], "unknown")
            self.assertIn("Rust", snap["languages"])
            self.assertIn("cargo test", snap["verify_commands"])
            self.assertIn("bin/check-core", snap["verify_commands"])

            missing = subprocess.run(
                [sys.executable, str(CODEKB_PATH), "--repo", str(plain), "--write-notes", str(base / "nope.md")],
                env=env, capture_output=True, text=True,
            )
            self.assertEqual(missing.returncode, 1)
            self.assertIn("failed to write arch-notes", missing.stderr)


if __name__ == "__main__":
    unittest.main()
