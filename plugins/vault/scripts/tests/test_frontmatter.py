#!/usr/bin/env python3
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SCRIPTS_DIR))

from frontmatter import NoteHeader, parse_note_header, strip_frontmatter


class TestFrontmatter(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_parse_note_header_valid(self):
        content = """---
title: Machine Learning Systems
tags:
  - ml
  - systems
status: active
score: 42
---
# Main Content
Here is the note body.
"""
        hdr = parse_note_header(content)
        self.assertIsInstance(hdr, NoteHeader)
        self.assertEqual(hdr.frontmatter.get("title"), "Machine Learning Systems")
        self.assertEqual(hdr.frontmatter.get("tags"), ["ml", "systems"])
        self.assertEqual(hdr.frontmatter.get("status"), "active")
        self.assertEqual(hdr.frontmatter.get("score"), 42)
        self.assertIn("title: Machine Learning Systems", hdr.raw_frontmatter)
        self.assertGreater(hdr.body_offset, 0)
        self.assertEqual(content[hdr.body_offset:].strip(), "# Main Content\nHere is the note body.")

    def test_parse_note_header_no_frontmatter(self):
        content = "# Just a Title\nNo frontmatter in this document."
        hdr = parse_note_header(content)
        self.assertEqual(hdr.frontmatter, {})
        self.assertEqual(hdr.body_offset, 0)
        self.assertEqual(hdr.raw_frontmatter, "")

    def test_parse_note_header_unclosed(self):
        content = """---
title: Unclosed Frontmatter
tags:
  - unfinished
"""
        hdr = parse_note_header(content)
        self.assertEqual(hdr.frontmatter, {})
        self.assertEqual(hdr.body_offset, 0)
        self.assertEqual(hdr.raw_frontmatter, "")

    def test_parse_note_header_empty_frontmatter(self):
        content = """---
---
# Header After Empty Frontmatter
Body text
"""
        hdr = parse_note_header(content)
        self.assertEqual(hdr.frontmatter, {})
        self.assertGreater(hdr.body_offset, 0)
        self.assertEqual(content[hdr.body_offset:].strip(), "# Header After Empty Frontmatter\nBody text")

    def test_parse_note_header_alternative_delimiter(self):
        content = """---
title: Document Marker Test
...
Body text with three dots delimiter.
"""
        hdr = parse_note_header(content)
        self.assertEqual(hdr.frontmatter.get("title"), "Document Marker Test")
        self.assertGreater(hdr.body_offset, 0)
        self.assertEqual(content[hdr.body_offset:].strip(), "Body text with three dots delimiter.")

    def test_parse_note_header_from_file_path(self):
        note_p = self.tmp_dir / "StreamTest.md"
        note_p.write_text("""---
title: Streamed File
category: test
---
Large body begins here.
""" + ("Extra content\n" * 500), encoding="utf-8")

        hdr = parse_note_header(note_p, max_bytes=4096)
        self.assertEqual(hdr.frontmatter.get("title"), "Streamed File")
        self.assertEqual(hdr.frontmatter.get("category"), "test")
        self.assertGreater(hdr.body_offset, 0)

        with self.assertRaises(FileNotFoundError):
            parse_note_header(self.tmp_dir / "NonExistent.md")

    def test_parse_note_header_fallback_malformed_yaml(self):
        # YAML syntax error that fails PyYAML but handled by lightweight fallback
        content = """---
title: Unquoted: Colon: Value
tags:
  - first_item
  - second_item
status: draft
# comment line
---
Body text.
"""
        hdr = parse_note_header(content)
        self.assertEqual(hdr.frontmatter.get("title"), "Unquoted: Colon: Value")
        self.assertEqual(hdr.frontmatter.get("status"), "draft")
        self.assertIn("first_item", hdr.frontmatter.get("tags", []))
        self.assertGreater(hdr.body_offset, 0)

    def test_parse_note_header_nested_list_of_mappings(self):
        sample = """---
type: pursuit
target-date: 2026-09-30
milestones:
  - date: 2026-09-21
    event: "Week 1 Review"
---
# Pursuit Title
"""
        fm = parse_note_header(sample).frontmatter
        self.assertEqual(fm.get("type"), "pursuit")
        self.assertEqual(str(fm.get("target-date")), "2026-09-30")
        self.assertEqual(fm["milestones"][0]["event"], "Week 1 Review")
        self.assertEqual(parse_note_header("# Just title\nNo frontmatter").frontmatter, {})

    def test_strip_frontmatter(self):
        sample = """---
title: Strip Test
status: active
---
# Body Title
Body paragraph.
"""
        stripped = strip_frontmatter(sample)
        self.assertNotIn("title: Strip Test", stripped)
        self.assertIn("# Body Title", stripped)
        self.assertEqual(stripped.strip(), "# Body Title\nBody paragraph.")

        no_fm = "# Heading\nParagraph"
        self.assertEqual(strip_frontmatter(no_fm), no_fm)

        unclosed = "---\ntitle: Unclosed\nBody"
        self.assertEqual(strip_frontmatter(unclosed), unclosed)

        with_hr = """---
title: With HR
---
# Section 1

---

# Section 2
"""
        stripped_hr = strip_frontmatter(with_hr)
        self.assertNotIn("title: With HR", stripped_hr)
        self.assertIn("---", stripped_hr)
        self.assertIn("# Section 1", stripped_hr)
        self.assertIn("# Section 2", stripped_hr)

        self.assertEqual(strip_frontmatter(""), "")


if __name__ == "__main__":
    unittest.main()
