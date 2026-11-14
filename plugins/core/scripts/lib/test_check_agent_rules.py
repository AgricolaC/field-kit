"""bin/check-agent-rules is imported by path, the same way test_understory_sync
imports bin/sync-vault-scripts, so the tests exercise the real script."""
import importlib.machinery
import importlib.util
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[4]


def load_script():
    bin_path = REPO_ROOT / "bin" / "check-agent-rules"
    loader = importlib.machinery.SourceFileLoader("check_agent_rules", str(bin_path))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


class ImportStateTest(unittest.TestCase):
    def setUp(self):
        self.mod = load_script()

    def test_bare_import_is_import(self):
        self.assertEqual(self.mod.import_state("@AGENTS.md\n"), "import")

    def test_import_below_prose_is_import(self):
        self.assertEqual(self.mod.import_state("Intro.\n\n@AGENTS.md\n\n## Claude\n"), "import")

    def test_prose_mention_is_prose(self):
        self.assertEqual(self.mod.import_state("See AGENTS.md.\n"), "prose")

    def test_mention_inside_code_span_is_not_an_import(self):
        self.assertEqual(self.mod.import_state("Keep `@AGENTS.md` literal.\n"), "prose")

    def test_mention_inside_fence_is_not_an_import(self):
        text = "```\n@AGENTS.md\n```\nRead AGENTS.md first.\n"
        self.assertEqual(self.mod.import_state(text), "prose")

    def test_no_mention_is_none(self):
        self.assertEqual(self.mod.import_state("Use two-space indent.\n"), "none")


class PointerCheckTest(unittest.TestCase):
    def setUp(self):
        self.mod = load_script()
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "AGENTS.md").write_text("# repo\n")

    def tearDown(self):
        self.tmp.cleanup()

    def test_prose_pointer_fails(self):
        (self.root / "CLAUDE.md").write_text("See AGENTS.md.\n")
        self.assertEqual(self.mod.check_pointer(self.root / "CLAUDE.md"), 1)

    def test_import_pointer_passes(self):
        (self.root / "CLAUDE.md").write_text("@AGENTS.md\n")
        self.assertEqual(self.mod.check_pointer(self.root / "CLAUDE.md"), 0)

    def test_claude_md_without_agents_md_sibling_passes(self):
        (self.root / "AGENTS.md").unlink()
        (self.root / "CLAUDE.md").write_text("See AGENTS.md.\n")
        self.assertEqual(self.mod.check_pointer(self.root / "CLAUDE.md"), 0)

    def test_missing_claude_md_passes(self):
        self.assertEqual(self.mod.check_pointer(self.root / "CLAUDE.md"), 0)


if __name__ == "__main__":
    unittest.main()
