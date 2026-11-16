"""check-prose: the mechanical half of craft:unslop."""
import subprocess
import tempfile
import unittest
from pathlib import Path

import prose_check as pc


def levels(findings):
    return [(f.line, f.level) for f in findings]


class CheckTextTest(unittest.TestCase):
    def test_dashes_and_curly_quotes_fail(self):
        text = "One — two.\nPages 1–3.\nIt’s fine.\n“Quoted”\n"
        self.assertEqual(levels(pc.check_text("a.md", text)), [(1, "error"), (2, "error"), (3, "error"), (4, "error")])

    def test_code_is_skipped(self):
        text = "Use `a — b` here.\n```\nx = “y” — z\n```\nplain\n"
        self.assertEqual(pc.check_text("a.md", text), [])

    def test_nested_fences_close_on_the_outer_fence(self):
        text = "````markdown\n```\ninner \u2014 code\n````\nafter \u2014 prose\n"
        self.assertEqual(levels(pc.check_text("a.md", text)), [(5, "error")])

    def test_emoji_fails_only_in_headings(self):
        text = "## \U0001F680 Launch\nShip it \U0001F680\n"
        self.assertEqual(levels(pc.check_text("a.md", text)), [(1, "error")])

    def test_tells_warn(self):
        found = pc.check_text("a.md", "We leverage a robust tapestry.\nAn underscored point.\n")
        self.assertEqual(levels(found), [(1, "warn"), (1, "warn"), (1, "warn")])

    def test_parentheses_and_hyphens_pass(self):
        self.assertEqual(pc.check_text("a.md", "A short aside (like this) is fine, and so is a well-known word.\n"), [])

    def test_only_lines_limits_scope(self):
        text = "old — line\nnew — line\n"
        self.assertEqual(levels(pc.check_text("a.md", text, {2})), [(2, "error")])


class AddedLinesTest(unittest.TestCase):
    def test_only_lines_added_since_base_are_checked(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            git = lambda *a: subprocess.run(["git", "-C", tmp, *a], check=True, capture_output=True)
            git("init", "-q", "-b", "main")
            git("config", "user.email", "t@example.com")
            git("config", "user.name", "t")
            (repo / "doc.md").write_text("legacy — dash\n")
            git("add", ".")
            git("commit", "-qm", "base")
            git("checkout", "-qb", "feature")
            (repo / "doc.md").write_text("legacy — dash\nnew line\nanother — one\n")
            (repo / "code.py").write_text("x = 1\n")
            (repo / "new.md").write_text("fresh\nfile\n")
            added = pc.added_lines("main", repo)
            self.assertEqual(added, {"doc.md": {2, 3}, "new.md": {1, 2}})


if __name__ == "__main__":
    unittest.main()
