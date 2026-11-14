#!/usr/bin/env python3
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS_DIR))

import vault_root


class TestFind(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "vault"
        (self.root / ".obsidian").mkdir(parents=True)
        self.nested = self.root / "a" / "b"
        self.nested.mkdir(parents=True)

    def tearDown(self):
        self.tmp.cleanup()

    def test_finds_root_from_nested_directory(self):
        self.assertEqual(vault_root.find(self.nested), self.root.resolve())

    def test_finds_root_from_the_root_itself(self):
        self.assertEqual(vault_root.find(self.root), self.root.resolve())

    def test_understory_alone_marks_a_vault(self):
        other = Path(self.tmp.name) / "hidden"
        (other / ".understory").mkdir(parents=True)
        self.assertEqual(vault_root.find(other), other.resolve())

    def test_returns_none_outside_any_vault(self):
        outside = Path(tempfile.mkdtemp())
        try:
            self.assertIsNone(vault_root.find(outside))
        finally:
            outside.rmdir()


class TestRequire(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "vault"
        (self.root / ".obsidian").mkdir(parents=True)
        self._saved = {k: os.environ.pop(k, None) for k in vault_root.ENV_VARS}

    def tearDown(self):
        for k, v in self._saved.items():
            if v is not None:
                os.environ[k] = v
            else:
                os.environ.pop(k, None)
        self.tmp.cleanup()

    def test_explicit_path_wins_over_everything(self):
        os.environ["VAULT_ROOT"] = str(Path(self.tmp.name))
        self.assertEqual(vault_root.require(str(self.root)), self.root.resolve())

    def test_environment_used_when_no_explicit_path(self):
        os.environ["OBSIDIAN_VAULT_PATH"] = str(self.root)
        self.assertEqual(vault_root.require(start=Path(self.tmp.name)), self.root.resolve())

    def test_environment_agent_memory_vault_used(self):
        os.environ["AGENT_MEMORY_VAULT"] = str(self.root)
        self.assertEqual(vault_root.require(start=Path(self.tmp.name)), self.root.resolve())

    def test_environment_ignores_nonexistent_directory(self):
        nonexistent = Path(self.tmp.name) / "nonexistent-vault-dir"
        os.environ["AGENT_MEMORY_VAULT"] = str(nonexistent)
        self.assertEqual(vault_root.require(start=self.root), self.root.resolve())

    def test_environment_ignores_empty_or_whitespace(self):
        os.environ["AGENT_MEMORY_VAULT"] = "   \t\n  "
        self.assertEqual(vault_root.require(start=self.root), self.root.resolve())

    def test_falls_back_to_search_then_start_dir(self):
        outside = Path(tempfile.mkdtemp())
        try:
            self.assertEqual(vault_root.require(start=outside), outside.resolve())
        finally:
            outside.rmdir()

    def test_fallback_to_global_resolves_when_requested(self):
        outside = Path(tempfile.mkdtemp())
        try:
            resolved = vault_root.require(start=outside, fallback_to_global=True)
            expected = (vault_root.global_default() or outside).resolve()
            self.assertEqual(resolved, expected)
        finally:
            outside.rmdir()


class TestOneImplementation(unittest.TestCase):
    def test_no_other_module_defines_a_resolver(self):
        resolver = re.compile(r"^def (find|require|resolve|get)_?vault_(root|path)\b", re.MULTILINE)
        offenders = sorted(
            str(path.relative_to(SCRIPTS_DIR))
            for path in SCRIPTS_DIR.rglob("*.py")
            if path.name != "vault_root.py" and "tests" not in path.parts
            and resolver.search(path.read_text(encoding="utf-8"))
        )
        self.assertEqual(offenders, [])


if __name__ == "__main__":
    unittest.main()
