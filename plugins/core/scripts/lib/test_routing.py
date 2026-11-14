"""Behavioral contracts for loading flow's referenced markdown corpus."""
import tempfile
import unittest
from pathlib import Path

from routing import load_routing_corpus


class LoadRoutingCorpusTests(unittest.TestCase):
    def test_collects_reachable_local_markdown_once_and_excludes_other_targets(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "repo"
            root.mkdir()
            entry = root / "plugins/core/skills/flow/SKILL.md"
            entry.parent.mkdir(parents=True)
            entry.write_text(
                "ENTRY_SENTINEL\n"
                "[guide](references/guide.md#overview)\n"
                "[angle](<references/nested guide.md#details>)\n"
                "[external](https://example.com/external.md)\n"
                "[missing](references/missing.md)\n"
                "[nonmarkdown](references/ignored.txt)\n"
                "[traversal](../../../../../traversal.md)\n"
            )
            guide = entry.parent / "references/guide.md"
            guide.parent.mkdir()
            guide.write_text(
                "GUIDE_SENTINEL\n"
                "[back](../SKILL.md#top)\n"
                "[nested](<nested guide.md#details>)\n"
            )
            (guide.parent / "nested guide.md").write_text("NESTED_SENTINEL\n")
            (guide.parent / "ignored.txt").write_text("NONMARKDOWN_SENTINEL\n")
            (root / "unlinked.md").write_text("UNLINKED_SENTINEL\n")
            (root.parent / "traversal.md").write_text("TRAVERSAL_SENTINEL\n")

            corpus = load_routing_corpus(entry, root)

        for included in ("ENTRY_SENTINEL", "GUIDE_SENTINEL", "NESTED_SENTINEL"):
            with self.subTest(included=included):
                self.assertIn(included, corpus)
                self.assertEqual(corpus.count(included), 1)
        for excluded in (
            "NONMARKDOWN_SENTINEL",
            "UNLINKED_SENTINEL",
            "TRAVERSAL_SENTINEL",
        ):
            with self.subTest(excluded=excluded):
                self.assertNotIn(excluded, corpus)

    def test_ignores_non_markdown_external_and_missing_links(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            entry = root / "SKILL.md"
            entry.write_text(
                "ENTRY\n"
                "[external](https://example.com/remote.md)\n"
                "[mailto](mailto:a@example.com)\n"
                "[missing](missing.md)\n"
                "[text](notes.txt)\n"
            )
            (root / "notes.txt").write_text("TEXT_FILE_SENTINEL\n")

            corpus = load_routing_corpus(entry, root)

        self.assertIn("ENTRY", corpus)
        self.assertNotIn("TEXT_FILE_SENTINEL", corpus)
        self.assertNotIn("EXTERNAL_SENTINEL", corpus)
        self.assertNotIn("MISSING_SENTINEL", corpus)

    def test_malformed_external_link_does_not_abort_discovery(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            entry = root / "SKILL.md"
            entry.write_text("ENTRY\n[malformed](http://[bad]/file.md)\n")

            corpus = load_routing_corpus(entry, root)

        self.assertIn("ENTRY", corpus)

    def test_symlink_escape_fixture_is_supported_or_skipped(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "repo"
            root.mkdir()
            entry = root / "SKILL.md"
            entry.write_text("ENTRY\n[escape](escape.md)\n")
            outside = Path(directory) / "outside.md"
            outside.write_text("SYMLINK_ESCAPE_SENTINEL\n")
            try:
                (root / "escape.md").symlink_to(outside)
            except (OSError, NotImplementedError) as error:
                self.skipTest(f"symlink fixtures are unsupported: {error}")

            corpus = load_routing_corpus(entry, root)

        self.assertNotIn("SYMLINK_ESCAPE_SENTINEL", corpus)


if __name__ == "__main__":
    unittest.main()
