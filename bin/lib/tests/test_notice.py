#!/usr/bin/env python3
"""test_notice.py — Tests for check-notice: NOTICE, the upstream license ledger and provenance lines agree.

Every fixture lives in a temp directory, so these tests never read the real tree.
"""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bin.lib.notice import check, main, notice_upstreams, parse_ledger, provenance_lines

NOTICE_FIXTURE = """field-kit
Copyright (c) Fixture Owner

This product includes software developed by third parties.

================================================================================
Apache License 2.0
================================================================================

gamma-skills
  Copyright (c) 2026 Gamma Author
  Source:   https://github.com/example/gamma-skills
  License:  Apache-2.0

  Vendored from `plugins/x/` into `plugins/y/`:

    references/a.md
      from agents/a.md
      MODIFIED: frontmatter stripped.

================================================================================
MIT License
================================================================================

alpha-skills
  Copyright (c) 2026 Alpha Author
  Source:   https://github.com/example/alpha-skills
  License:  MIT
"""

PROVENANCE_LINE = "> Grafted from K-Dense scientific-agent-skills `citation-management` v2.2. Stripped: footer."


def section(name, drop=(), extra=(), **values):
    """One ledger section in the format the plan's Task 1 defines."""
    fields = {
        "repo": f"https://github.com/example/{name}",
        "license": "MIT",
        "read_at": "2026-11-19",
        "copyright": '"Copyright (c) 2026 Example Author"',
        "requires": '"The above copyright notice shall be included in all copies"',
        "source": f"https://github.com/example/{name}/blob/main/LICENSE",
    }
    fields.update(values)
    lines = [f"## {name}"]
    lines += [f"- {key}: {value}" for key, value in fields.items() if key not in drop]
    if "files" not in drop:
        lines += ["- files:", "  - plugins/research/skills/alpha/SKILL.md:11"]
    lines += list(extra)
    return "\n".join(lines) + "\n"


def ledger(*sections):
    return "# Upstream licenses\n\nIntro prose names no upstream.\n\n" + "\n".join(sections)


class TreeTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def write(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path


class TestNoticeUpstreams(unittest.TestCase):
    def test_reads_only_upstream_headings(self):
        self.assertEqual(notice_upstreams(NOTICE_FIXTURE), {"gamma-skills", "alpha-skills"})


class TestProvenanceLines(TreeTestCase):
    def test_reports_path_line_and_upstream(self):
        self.write(
            "plugins/research/skills/cite/SKILL.md",
            "---\nname: cite\n---\n\n" + PROVENANCE_LINE + "\n",
        )
        self.assertEqual(
            provenance_lines(self.root),
            [(Path("plugins/research/skills/cite/SKILL.md"), 5, "K-Dense scientific-agent-skills")],
        )

    def test_reads_adapted_and_vendored_wording(self):
        self.write("plugins/core/skills/a/SKILL.md", "Adapted from ponytail.\n")
        self.write("plugins/core/skills/b/SKILL.md", "Vendored from alpha-skills (commit abc).\n")
        self.assertEqual(
            sorted(upstream for _, _, upstream in provenance_lines(self.root)),
            ["alpha-skills", "ponytail"],
        )

    def test_lowercase_wording_and_backticked_owner_repo(self):
        self.write("plugins/meta/skills/a/SKILL.md", "The schema is grafted from `tonone-ai/tonone` `team/x.py` (MIT).\n")
        self.write("plugins/meta/skills/b/x.py", "# shape grafted from tonone-ai/tonone `team/x.py`\n")
        self.assertEqual(
            [upstream for _, _, upstream in provenance_lines(self.root)],
            ["tonone-ai/tonone", "tonone-ai/tonone"],
        )

    def test_upstream_name_wrapped_onto_next_line(self):
        self.write("plugins/meta/skills/a/SKILL.md", "The schema is grafted from\n`tonone-ai/tonone` `team/x.py` (MIT).\n")
        ((_, line, upstream),) = provenance_lines(self.root)
        self.assertEqual((line, upstream), (1, "tonone-ai/tonone"))

    def test_ignores_other_wording_and_files_outside_plugins(self):
        self.write("plugins/core/skills/a/SKILL.md", "Derived from https://github.com/x/y\n")
        self.write("plugins/core/skills/c/SKILL.md", "This rule was adapted from the SVG convention.\n")
        self.write("docs/notes.md", PROVENANCE_LINE + "\n")
        self.assertEqual(provenance_lines(self.root), [])

    def test_line_naming_only_a_path_has_empty_upstream(self):
        self.write("plugins/core/skills/a/SKILL.md", "Vendored from `plugins/plugin-dev/`\n")
        ((_, _, upstream),) = provenance_lines(self.root)
        self.assertEqual(upstream, "")


class TestParseLedger(unittest.TestCase):
    def test_parses_fields_bullets_and_list_continuations(self):
        sections = parse_ledger(ledger(section("alpha-skills")))
        self.assertEqual(set(sections), {"alpha-skills"})
        self.assertEqual(sections["alpha-skills"]["license"], "MIT")
        self.assertEqual(sections["alpha-skills"]["repo"], "https://github.com/example/alpha-skills")
        self.assertEqual(sections["alpha-skills"]["files"], "plugins/research/skills/alpha/SKILL.md:11")

    def test_duplicate_section_is_an_error(self):
        with self.assertRaises(ValueError):
            parse_ledger(ledger(section("alpha-skills"), section("alpha-skills")))


class TestCheck(TreeTestCase):
    def notice(self, *names):
        blocks = "".join(f"\n{name}\n  Copyright (c) Someone\n" for name in names)
        self.write("NOTICE", "field-kit\n" + blocks)

    def ledger_path(self, text):
        return self.write("docs/research/upstream-licenses.md", text)

    def test_clean_tree_passes(self):
        self.notice("alpha-skills")
        path = self.ledger_path(ledger(section("alpha-skills")))
        self.write("plugins/research/skills/cite/SKILL.md", PROVENANCE_LINE.replace("K-Dense scientific-agent-skills", "alpha-skills") + "\n")
        self.assertEqual(check(self.root, path), [])
        self.assertEqual(check(self.root, path, ledger_only=True), [])

    def test_a_ledger_upstream_missing_from_notice_fails(self):
        self.notice("alpha-skills")
        text = ledger(section("alpha-skills"), section("beta-skills"))
        path = self.ledger_path(text)
        failures = check(self.root, path)
        line = text.splitlines().index("## beta-skills") + 1
        self.assertEqual(len(failures), 1)
        self.assertIn(f"docs/research/upstream-licenses.md:{line}:", failures[0])
        self.assertIn("beta-skills", failures[0])

    def test_b_provenance_upstream_missing_from_notice_fails(self):
        self.notice("alpha-skills")
        path = self.ledger_path(ledger(section("alpha-skills")))
        self.write("plugins/research/skills/cite/SKILL.md", "---\n---\n\n\n" + PROVENANCE_LINE + "\n")
        failures = check(self.root, path)
        self.assertEqual(len(failures), 1)
        self.assertTrue(failures[0].startswith("plugins/research/skills/cite/SKILL.md:5:"), failures[0])
        self.assertIn("K-Dense scientific-agent-skills", failures[0])

    def test_provenance_line_naming_no_upstream_fails(self):
        self.notice("alpha-skills")
        path = self.ledger_path(ledger(section("alpha-skills")))
        self.write("plugins/core/skills/a/SKILL.md", "Vendored from `plugins/plugin-dev/`\n")
        failures = check(self.root, path)
        self.assertEqual(len(failures), 1)
        self.assertIn("names no upstream", failures[0])

    def test_c_blocked_section_fails_unless_ledger_only(self):
        self.notice("alpha-skills")
        path = self.ledger_path(ledger(section("alpha-skills", status="BLOCKED: LICENSE grants no redistribution")))
        failures = check(self.root, path)
        self.assertEqual(len(failures), 1)
        self.assertIn("BLOCKED", failures[0])
        self.assertEqual(check(self.root, path, ledger_only=True), [])

    def test_ledger_only_reports_missing_field_without_reading_notice(self):
        path = self.ledger_path(ledger(section("alpha-skills", drop=("requires",))))
        failures = check(self.root, path, ledger_only=True)
        self.assertEqual(len(failures), 1)
        self.assertIn("requires", failures[0])

    def test_ledger_only_passes_without_notice_or_plugins(self):
        path = self.ledger_path(ledger(section("alpha-skills")))
        self.assertEqual(check(self.root, path, ledger_only=True), [])

    def test_license_must_be_an_spdx_expression(self):
        path = self.ledger_path(ledger(section("alpha-skills", license="All rights reserved")))
        failures = check(self.root, path, ledger_only=True)
        self.assertEqual(len(failures), 1)
        self.assertIn("license", failures[0])

    def test_missing_ledger_is_reported_and_provenance_still_checked(self):
        self.notice("alpha-skills")
        self.write("plugins/research/skills/cite/SKILL.md", PROVENANCE_LINE + "\n")
        failures = check(self.root, self.root / "docs/research/nope.md")
        self.assertEqual(len(failures), 2)
        self.assertIn("ledger not found", failures[0])
        self.assertIn("K-Dense scientific-agent-skills", failures[1])

    def test_ledger_without_sections_fails(self):
        path = self.ledger_path("# Upstream licenses\n\nNo upstream yet.\n")
        failures = check(self.root, path, ledger_only=True)
        self.assertEqual(len(failures), 1)
        self.assertIn("no upstream sections", failures[0])


class TestMain(TreeTestCase):
    def test_ledger_only_exit_codes(self):
        good = self.write("good.md", ledger(section("alpha-skills")))
        bad = self.write("bad.md", ledger(section("alpha-skills", drop=("source",))))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main(["--ledger", str(good), "--ledger-only"]), 0)
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main(["--ledger", str(bad), "--ledger-only"]), 1)


if __name__ == "__main__":
    unittest.main()
