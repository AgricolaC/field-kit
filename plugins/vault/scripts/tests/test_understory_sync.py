#!/usr/bin/env python3
"""
test_understory_sync.py —— Asserts SHA-256 parity between field-kit and .understory/scripts.
Prevents script drift between the authoritative field-kit SSOT and the vault runtime projection.
Supports portable execution via VAULT_ROOT environment variable and verifies set-equality.
"""

import hashlib
import importlib.machinery
import importlib.util
import os
import sys
import tempfile
import unittest
from pathlib import Path

FIELD_KIT_SCRIPTS = Path(__file__).resolve().parent.parent
if str(FIELD_KIT_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(FIELD_KIT_SCRIPTS))

from projection import EXPECTED_SYNC_FILES
import vault_root

REPO_ROOT = FIELD_KIT_SCRIPTS.parent.parent.parent


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load_sync_module():
    """Import bin/sync-vault-scripts by path so tests exercise the real
    writer instead of re-implementing its projection logic."""
    bin_path = REPO_ROOT / "bin" / "sync-vault-scripts"
    loader = importlib.machinery.SourceFileLoader("sync_vault_scripts", str(bin_path))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def get_understory_scripts_dir() -> tuple[Path, bool]:
    """Returns (path, was_explicitly_configured)."""
    env_val = os.environ.get("VAULT_ROOT") or os.environ.get("OBSIDIAN_VAULT_PATH")
    if env_val:
        return Path(env_val).expanduser().resolve() / ".understory" / "scripts", True
    cwd = Path.cwd()
    if (cwd / ".understory" / "scripts").exists():
        return (cwd / ".understory" / "scripts").resolve(), False
    global_v = vault_root.global_default()
    if global_v:
        return (global_v / ".understory" / "scripts").resolve(), False
    return (cwd / ".understory" / "scripts").resolve(), False


class TestUnderstorySync(unittest.TestCase):
    def test_synced_files_exist_and_match(self):
        scripts_dir, explicit = get_understory_scripts_dir()
        if not scripts_dir.exists():
            if explicit:
                self.fail(f"Configured VAULT_ROOT path does not exist: {scripts_dir}")
            else:
                self.skipTest(f"Vault understory scripts dir not found at {scripts_dir}")

        # 1. Assert set equality: detect any unexpected leftovers or missing files in .understory/scripts/
        live_files = set()
        for p in scripts_dir.rglob("*"):
            if p.is_file() and "__pycache__" not in p.parts and not p.name.startswith("."):
                live_files.add(p.relative_to(scripts_dir).as_posix())

        extra = live_files - EXPECTED_SYNC_FILES
        missing = EXPECTED_SYNC_FILES - live_files
        self.assertEqual(extra, set(), f"Unexpected extraneous files in .understory/scripts: {extra}")
        self.assertEqual(missing, set(), f"Missing expected files in .understory/scripts: {missing}")

        # 2. Assert exact SHA-256 digest parity with field-kit SSOT
        mismatches = []
        for rel in sorted(EXPECTED_SYNC_FILES):
            fk_file = FIELD_KIT_SCRIPTS / rel
            vault_file = scripts_dir / rel

            if not fk_file.exists():
                mismatches.append(f"Missing in field-kit SSOT: {rel}")
                continue

            h1 = sha256_file(fk_file)
            h2 = sha256_file(vault_file)
            if h1 != h2:
                mismatches.append(f"Hash mismatch for {rel}: field-kit={h1[:8]} vs understory={h2[:8]}")

        self.assertEqual(mismatches, [], "Script parity violation between field-kit and .understory/scripts")


class TestSyncMechanism(unittest.TestCase):
    """Exercises bin/sync-vault-scripts against a throwaway vault, so the
    projection mechanism is enforced even where no real vault is present.
    TestUnderstorySync always skips in that case (CI has none checked out),
    which left the gate vacuous there.
    """

    @classmethod
    def setUpClass(cls):
        cls.sync = load_sync_module()

    def test_write_mode_reproduces_ssot_byte_for_byte(self):
        with tempfile.TemporaryDirectory() as tmp:
            vault_path = Path(tmp)
            self.assertEqual(self.sync.run_sync(vault_path, write=True), 0)

            scripts_dir = vault_path / ".understory" / "scripts"
            for rel in sorted(EXPECTED_SYNC_FILES):
                fk_hash = sha256_file(FIELD_KIT_SCRIPTS / rel)
                vault_hash = sha256_file(scripts_dir / rel)
                self.assertEqual(fk_hash, vault_hash, f"sync did not reproduce {rel}")

    def test_check_mode_detects_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            vault_path = Path(tmp)
            scripts_dir = vault_path / ".understory" / "scripts"
            for rel in sorted(EXPECTED_SYNC_FILES):
                dst = scripts_dir / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes((FIELD_KIT_SCRIPTS / rel).read_bytes())
            (scripts_dir / "vault_root.py").write_text("# drift\n", encoding="utf-8")

            self.assertEqual(self.sync.run_sync(vault_path, write=False), 1)

    def test_check_mode_passes_when_synced(self):
        with tempfile.TemporaryDirectory() as tmp:
            vault_path = Path(tmp)
            self.assertEqual(self.sync.run_sync(vault_path, write=True), 0)
            self.assertEqual(self.sync.run_sync(vault_path, write=False), 0)

    def test_projection_is_import_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            vault_path = Path(tmp)
            self.assertEqual(self.sync.run_sync(vault_path, write=True), 0)
            scripts_dir = vault_path / ".understory" / "scripts"
            self.assertEqual(self.sync.check_import_closure(scripts_dir), [])

            (scripts_dir / "frontmatter.py").unlink()
            broken = self.sync.check_import_closure(scripts_dir)
            self.assertTrue(
                any(f.startswith("horizon.py: ") and "frontmatter" in f for f in broken),
                broken,
            )


if __name__ == "__main__":
    unittest.main()
