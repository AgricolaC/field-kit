#!/usr/bin/env python3
import os
import sys
import tempfile
import unittest
from pathlib import Path

# Add scripts directory to path
SCRIPTS_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS_DIR))

from semantic_engine import SemanticEngine, DocumentChunk

class TestSemanticEngine(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.vault_dir = Path(self.temp_dir.name) / "vault"
        self.vault_dir.mkdir()
        self.db_path = Path(self.temp_dir.name) / "vectors.sqlite"

        # Create sample notes
        note1 = self.vault_dir / "backpropagation.md"
        note1.write_text("""---
tags: [deep-learning, optimization]
---
# Backpropagation and Gradient Descent

Backpropagation calculates the gradient of the loss function with respect to the weights of the neural network using the chain rule. 
Vanishing gradients occur when gradients become extremely small in deep networks.
""", encoding="utf-8")

        note2 = self.vault_dir / "dbscan_clustering.md"
        note2.write_text("""---
tags: [clustering, unsupervised]
---
# Density-Based Spatial Clustering of Applications with Noise (DBSCAN)

DBSCAN is an unsupervised clustering algorithm that groups points based on core distance and epsilon neighborhoods.
Points that do not have enough neighbors are categorized as noise.
""", encoding="utf-8")

        self.engine = SemanticEngine(db_path=str(self.db_path))

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_indexing_and_incremental_skip(self):
        summary = self.engine.index_vault(vault_root=str(self.vault_dir))
        self.assertEqual(summary["indexed_files"], 2)
        self.assertEqual(summary["skipped_files"], 0)
        self.assertGreaterEqual(summary["total_chunks"], 2)

        # Re-index without changes should skip all files
        summary2 = self.engine.index_vault(vault_root=str(self.vault_dir))
        self.assertEqual(summary2["indexed_files"], 0)
        self.assertEqual(summary2["skipped_files"], 2)

    def test_semantic_search_synonym_recall(self):
        self.engine.index_vault(vault_root=str(self.vault_dir))

        # Query concept without exact keyword overlap
        hits_dl = self.engine.search("how to train artificial models by reducing error", top_k=2)
        self.assertTrue(len(hits_dl) > 0)
        self.assertIn("backpropagation.md", hits_dl[0].doc_path)
        self.assertGreater(hits_dl[0].score, 0.5)

        # Query density clustering concept
        hits_cluster = self.engine.search("grouping spatial points by neighborhood density", top_k=2)
        self.assertTrue(len(hits_cluster) > 0)
        self.assertIn("dbscan_clustering.md", hits_cluster[0].doc_path)
        self.assertGreater(hits_cluster[0].score, 0.5)

    def test_chunking_with_yaml_frontmatter_and_sections(self):
        content = """---
type: concept
tags: [math]
---

# Main Heading
Section 1 text.

## Sub Heading
Section 2 text.
"""
        chunks = self.engine.chunk_markdown("math/concept.md", content)
        self.assertEqual(len(chunks), 2)
        self.assertEqual(chunks[0].header_path, "Main Heading")
        self.assertEqual(chunks[0].text, "Section 1 text.")
        self.assertEqual(chunks[1].header_path, "Main Heading > Sub Heading")
        self.assertEqual(chunks[1].text, "Section 2 text.")

    def test_reexported_wikilink_symbols(self):
        from semantic_engine import NoteLink, extract_wikilinks, WIKILINK_RE
        self.assertIsNotNone(NoteLink)
        self.assertIsNotNone(extract_wikilinks)
        self.assertIsNotNone(WIKILINK_RE)
        links = extract_wikilinks("Link to [[TestTarget#Anchor|Alias]]", "src.md")
        self.assertEqual(len(links), 1)
        self.assertEqual(links[0].target_stem, "TestTarget")
        self.assertEqual(links[0].raw_link, "TestTarget#Anchor|Alias")
        self.assertEqual(links[0].line_num, 1)

    def test_expand_subgraph_context(self):
        # Create notes with explicit link network
        (self.vault_dir / "NoteA.md").write_text("# Note A\nLinks to [[NoteB]] and [[NoteC]].\n", encoding="utf-8")
        (self.vault_dir / "NoteB.md").write_text("# Note B\nLinks to [[NoteD]].\n", encoding="utf-8")
        (self.vault_dir / "NoteC.md").write_text("# Note C\nLeaf note.\n", encoding="utf-8")
        (self.vault_dir / "NoteD.md").write_text("# Note D\nDeep leaf note.\n", encoding="utf-8")
        (self.vault_dir / "NoteE.md").write_text("# Note E\nBacklink to [[NoteA]].\n", encoding="utf-8")

        self.engine.index_vault(vault_root=str(self.vault_dir))

        # Depth 1 expansion
        ctx = self.engine.expand_subgraph_context(["NoteA.md"], depth=1)
        self.assertIn("NoteA.md", ctx)
        self.assertEqual(ctx["NoteA.md"]["outgoing"], ["NoteB", "NoteC"])
        self.assertEqual(ctx["NoteA.md"]["incoming"], ["NoteE"])

        # Depth 2 expansion (traverses NoteB -> NoteD)
        ctx_d2 = self.engine.expand_subgraph_context(["NoteA.md"], depth=2)
        self.assertIn("NoteA.md", ctx_d2)
        self.assertEqual(ctx_d2["NoteA.md"]["outgoing"], ["NoteB", "NoteC", "NoteD"])
        self.assertEqual(ctx_d2["NoteA.md"]["incoming"], ["NoteE"])

        # Non-positive depth gracefully defaults to depth 1
        ctx_d0 = self.engine.expand_subgraph_context(["NoteA.md"], depth=0)
        self.assertEqual(ctx_d0["NoteA.md"]["outgoing"], ["NoteB", "NoteC"])
        ctx_dneg = self.engine.expand_subgraph_context(["NoteA.md"], depth=-1)
        self.assertEqual(ctx_dneg["NoteA.md"]["outgoing"], ["NoteB", "NoteC"])


    def test_incomplete_embedding_batch_leaves_index_unchanged(self):
        from unittest.mock import patch, MagicMock
        import sqlite3
        self.engine.index_vault(vault_root=str(self.vault_dir))
        with sqlite3.connect(self.db_path) as connection:
            original = connection.execute('SELECT chunk_id, text FROM chunks ORDER BY chunk_id').fetchall()
        source = self.vault_dir / 'backpropagation.md'
        source.write_text('# Replacement\nDifferent evidence.\n')
        model = MagicMock()
        model.embed.return_value = []
        for update in (lambda: self.engine.index_vault(str(self.vault_dir)),
                       lambda: self.engine.index_file(self.vault_dir, source)):
            with patch.object(self.engine, '_get_model', return_value=model):
                with self.assertRaises(ValueError):
                    update()
            with sqlite3.connect(self.db_path) as connection:
                self.assertEqual(original, connection.execute('SELECT chunk_id, text FROM chunks ORDER BY chunk_id').fetchall())

    def test_embedding_failure_does_not_publish_partial_replacement(self):
        from unittest.mock import patch, MagicMock
        import sqlite3

        # Add a note that will become a tombstone
        tombstone_note = self.vault_dir / "tombstone.md"
        tombstone_note.write_text("# Tombstone\nTo be deleted.\n", encoding="utf-8")

        self.engine.index_vault(vault_root=str(self.vault_dir))
        with sqlite3.connect(str(self.db_path)) as conn:
            initial_chunks = conn.execute("SELECT chunk_id, text FROM chunks WHERE doc_path = 'backpropagation.md'").fetchall()

        self.assertGreater(len(initial_chunks), 0)

        # Remove tombstone note from disk so tombstones > 0
        tombstone_note.unlink()

        # Modify backpropagation.md so it is in files_to_remove
        note1 = self.vault_dir / "backpropagation.md"
        note1.write_text("# Backpropagation\nNew content.\n", encoding="utf-8")

        # Mock embedding model to fail during index_vault
        failing_model = MagicMock()
        failing_model.embed.side_effect = RuntimeError("Embedding failure during index_vault")

        with patch.object(self.engine, "_get_model", return_value=failing_model):
            with self.assertRaises(RuntimeError):
                self.engine.index_vault(vault_root=str(self.vault_dir))

        # Check DB state: backpropagation chunks must NOT be deleted/empty!
        with sqlite3.connect(str(self.db_path)) as conn:
            chunks_after = conn.execute("SELECT chunk_id, text FROM chunks WHERE doc_path = 'backpropagation.md'").fetchall()

        self.assertEqual(chunks_after, initial_chunks, "Old chunks should remain intact after embedding failure")


if __name__ == "__main__":
    unittest.main()
