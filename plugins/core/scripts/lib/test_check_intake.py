"""bin/check-intake is imported by path, as test_check_agent_rules does, and run
against throwaway git repos so the tests exercise the real base comparison."""
import importlib.machinery
import importlib.util
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[4]


def load_script():
    bin_path = REPO_ROOT / "bin" / "check-intake"
    loader = importlib.machinery.SourceFileLoader("check_intake", str(bin_path))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def git(root: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@t", *args],
        check=True, capture_output=True,
    )


def skill(root: Path, rel: str, body: str = "body\n", source: bool = False) -> Path:
    folder = root / rel
    folder.mkdir(parents=True, exist_ok=True)
    front = "---\nname: x\ndescription: y\n" + ("source: https://example.org/repo\n" if source else "") + "---\n"
    (folder / "SKILL.md").write_text(front + body)
    return folder


class IntakeTest(unittest.TestCase):
    def setUp(self):
        self.mod = load_script()
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        git(self.root, "init", "-q", "-b", "master")
        skill(self.root, "plugins/core/skills/flow")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "base")

    def tearDown(self):
        self.tmp.cleanup()

    def errors(self):
        return self.mod.check(self.root, None)

    def test_unchanged_tree_passes(self):
        self.assertEqual(self.errors(), [])

    def test_new_skill_outside_shelf_fails(self):
        skill(self.root, "plugins/core/skills/new-thing")
        errs = self.errors()
        self.assertEqual(len(errs), 1)
        self.assertIn("plugins/core/skills/new-thing: new since master", errs[0])

    def test_promotion_record_admits_skill(self):
        skill(self.root, "plugins/core/skills/new-thing")
        ledger = self.root / "plugins/shelf/PROMOTED.md"
        ledger.parent.mkdir(parents=True)
        ledger.write_text("# Promotions\n\n- 2026-11-03 plugins/core/skills/new-thing — owner approved\n")
        self.assertEqual(self.errors(), [])

    def test_plugin_record_covers_its_skills(self):
        skill(self.root, "plugins/fresh/skills/a")
        skill(self.root, "plugins/fresh/skills/b")
        ledger = self.root / "plugins/shelf/PROMOTED.md"
        ledger.parent.mkdir(parents=True)
        ledger.write_text("- 2026-11-03 plugins/fresh — owner approved\n")
        self.assertEqual(self.errors(), [])

    def test_malformed_ledger_line_fails(self):
        ledger = self.root / "plugins/shelf/PROMOTED.md"
        ledger.parent.mkdir(parents=True)
        ledger.write_text("- yesterday core/skills/x\n")
        self.assertIn("malformed entry", self.errors()[0])

    def test_shelf_skill_with_source_passes(self):
        skill(self.root, "plugins/shelf/skills/idea", source=True)
        self.assertEqual(self.errors(), [])

    def test_shelf_skill_with_provenance_file_passes(self):
        folder = skill(self.root, "plugins/shelf/skills/idea")
        (folder / "PROVENANCE.md").write_text("from https://example.org\n")
        self.assertEqual(self.errors(), [])

    def test_shelf_skill_without_origin_fails(self):
        skill(self.root, "plugins/shelf/skills/idea")
        self.assertIn("names no origin", self.errors()[0])

    def test_shelf_skill_over_line_cap_fails(self):
        skill(self.root, "plugins/shelf/skills/idea", body="x\n" * 200, source=True)
        self.assertIn("lines; the shelf cap is 150", self.errors()[0])

    def test_shelf_skill_over_size_cap_fails(self):
        folder = skill(self.root, "plugins/shelf/skills/idea", source=True)
        (folder / "blob.bin").write_bytes(b"0" * (600 * 1024))
        self.assertIn("KiB; the shelf cap", self.errors()[0])

    def test_unresolvable_base_fails_visibly(self):
        errs = self.mod.check(self.root, "no-such-ref")
        self.assertEqual(len(errs), 1)
        self.assertIn("cannot resolve base ref no-such-ref", errs[0])


if __name__ == "__main__":
    unittest.main()
