#!/usr/bin/env python3
"""
test_retrieval.py —— Tests for read-only evidence retrieval seam.

Covers:
- Lexical vs semantic candidates
- Single source read validation (stale, missing, ok)
- Renamed sources / duplicate stems ambiguity
- Symlink and path traversal confinement
- Empty source handling
- Unavailable embeddings graceful fallback
- Exact line spans accuracy
- Unsupported questions
- Query immutability (no schema initialization/migration/reindexing)
- Links strictly contextual neighbors, not evidence
- Ranking scores separated from confidence
"""

import os
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS_DIR))

from semantic_engine import SemanticEngine
from retrieval import (
    retrieve_evidence,
    retrieve_exact,
    retrieve_semantic,
    validate_source_excerpt,
    is_safe_vault_path,
    Outcome,
    EvidenceItem,
    RetrievalResult,
)


class TestEvidenceRetrieval(unittest.TestCase):
    def test_invalid_query_controls_are_rejected(self):
        for options in ({'top_k': 0}, {'top_k': -1}, {'method': 'guess'}):
            with self.assertRaises(ValueError):
                retrieve_evidence(self.vault_dir, 'cell', **options)

    def test_source_hash_is_over_exact_bytes(self):
        import hashlib
        source = b'# Source\r\nA raw-byte phrase.\r\n'
        (self.vault_dir / 'crlf.md').write_bytes(source)
        result = retrieve_exact(self.vault_dir, 'raw-byte phrase')[0]
        self.assertEqual(result.source_hash, hashlib.sha256(source).hexdigest())

    def test_existing_engine_is_enforced_read_only(self):
        import sqlite3
        with sqlite3.connect(self.db_path) as connection:
            connection.execute('CREATE TABLE sentinel (value TEXT)')
        engine = SemanticEngine.open_existing(str(self.db_path))
        with engine._get_connection() as connection:
            with self.assertRaises(sqlite3.OperationalError):
                connection.execute("INSERT INTO sentinel VALUES ('mutation')")

    def test_failed_source_validation_withholds_old_excerpt(self):
        from unittest.mock import patch
        from semantic_engine import SemanticHit
        hit = SemanticHit(doc_path='missing.md', header_path='Old', score=0.9,
                          excerpt='Old unverified secret.', line_start=1, line_end=1, content_hash='old')
        self.db_path.touch()
        with patch('semantic_engine.FASTEMBED_AVAILABLE', True), patch.object(SemanticEngine, 'open_existing') as opened:
            opened.return_value.search.return_value = [hit]
            items = retrieve_semantic(self.vault_dir, 'secret')
        self.assertEqual(items[0].outcome, 'missing')
        self.assertEqual(items[0].excerpt, '')

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.vault_dir = Path(self.temp_dir.name) / "vault"
        self.vault_dir.mkdir()
        self.understory_dir = self.vault_dir / ".understory"
        self.understory_dir.mkdir()
        self.db_path = self.understory_dir / "vectors.sqlite"

        # Create sample notes
        self.note1 = self.vault_dir / "cell_biology.md"
        self.note1.write_text("""---
tags: [biology, science]
---
# Cell Biology

## Organelles
Mitochondria is the powerhouse of the cell.
It generates most of the chemical energy needed by the cell.
See also [[Metabolism]].

## Nucleus
The nucleus contains the genetic material DNA.
""", encoding="utf-8")

        self.note2 = self.vault_dir / "energy_systems.md"
        self.note2.write_text("""---
tags: [biochemistry]
---
# Energy Systems

## Respiration
Adenosine triphosphate synthesis occurs via chemiosmotic coupling across membranes.
Aerobic reactions drive oxidative phosphorylation.
""", encoding="utf-8")

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_exact_retrieval_without_embedding_dependencies(self):
        """Exact-text retrieval must work without embedding dependencies or vectors.sqlite."""
        self.assertFalse(self.db_path.exists(), "vectors.sqlite should not exist yet")

        results = retrieve_exact(self.vault_dir, query="powerhouse of the cell")
        self.assertEqual(len(results), 1)
        item = results[0]
        self.assertEqual(item.source_path, "cell_biology.md")
        self.assertEqual(item.outcome, Outcome.OK.value)
        self.assertEqual(item.method, "exact")
        self.assertIn("Mitochondria is the powerhouse of the cell.", item.excerpt)
        self.assertEqual(item.heading, "Cell Biology > Organelles")
        self.assertEqual(item.line_start, 7)
        self.assertGreaterEqual(item.line_end, 6)

        # Database must still not exist
        self.assertFalse(self.db_path.exists(), "Query must not create vectors.sqlite")

    def test_queries_do_not_initialize_or_migrate_schema(self):
        """Queries must never initialize or migrate schemas or silently reindex."""
        self.assertFalse(self.db_path.exists())

        res = retrieve_evidence(self.vault_dir, query="anything", method="auto")
        self.assertFalse(self.db_path.exists(), "Auto retrieval must not create DB if absent")

        res_sem = retrieve_evidence(self.vault_dir, query="anything", method="semantic")
        self.assertEqual(res_sem.outcome, Outcome.UNSUPPORTED.value)
        self.assertFalse(self.db_path.exists(), "Semantic retrieval must not create DB if absent")

    def test_lexical_vs_semantic_candidates(self):
        """Lexical finds exact keyword; semantic finds conceptual synonym."""
        # Index vault with SemanticEngine
        engine = SemanticEngine(db_path=str(self.db_path))
        engine.index_vault(vault_root=str(self.vault_dir))

        # Query exact keyword
        res_exact = retrieve_evidence(self.vault_dir, query="powerhouse of the cell", method="exact")
        self.assertEqual(res_exact.outcome, Outcome.OK.value)
        self.assertEqual(len(res_exact.items), 1)
        self.assertEqual(res_exact.items[0].source_path, "cell_biology.md")
        self.assertEqual(res_exact.items[0].method, "exact")

        # Query conceptual synonym without literal keyword overlap
        res_sem = retrieve_evidence(self.vault_dir, query="ATP generation and oxidative phosphorylation", method="semantic")
        self.assertEqual(res_sem.outcome, Outcome.OK.value)
        self.assertTrue(any(i.source_path == "energy_systems.md" for i in res_sem.items))
        self.assertEqual(res_sem.items[0].method, "semantic")

    def test_single_read_validation_stale_source(self):
        """Detect stale index when disk source changes after indexing."""
        engine = SemanticEngine(db_path=str(self.db_path))
        engine.index_vault(vault_root=str(self.vault_dir))

        # Modify note on disk without re-indexing
        self.note1.write_text("""# Completely Rewritten Note
All old content has been wiped out.
""", encoding="utf-8")

        res = retrieve_evidence(self.vault_dir, query="powerhouse of the cell", method="semantic")
        # Should detect stale hash/content
        stale_items = [i for i in res.items if i.outcome == Outcome.STALE.value]
        self.assertGreater(len(stale_items), 0)
        self.assertIn("cell_biology.md", stale_items[0].source_path)

    def test_single_read_validation_missing_source(self):
        """Detect missing source when indexed file is deleted from disk."""
        engine = SemanticEngine(db_path=str(self.db_path))
        engine.index_vault(vault_root=str(self.vault_dir))

        # Delete note from disk
        self.note1.unlink()

        res = retrieve_evidence(self.vault_dir, query="powerhouse of the cell", method="semantic")
        missing_items = [i for i in res.items if i.outcome == Outcome.MISSING.value]
        self.assertGreater(len(missing_items), 0)
        self.assertEqual(missing_items[0].source_path, "cell_biology.md")

    def test_duplicate_stems_ambiguity(self):
        """Duplicate note stems in different folders produce ambiguous outcome when resolving."""
        sub1 = self.vault_dir / "track_a"
        sub1.mkdir()
        sub2 = self.vault_dir / "track_b"
        sub2.mkdir()

        (sub1 / "protocol.md").write_text("# Track A Protocol\nFirst protocol.", encoding="utf-8")
        (sub2 / "protocol.md").write_text("# Track B Protocol\nSecond protocol.", encoding="utf-8")

        res = retrieve_evidence(self.vault_dir, query="protocol", method="exact")
        # Both match equally and have duplicate stems
        self.assertEqual(res.outcome, Outcome.AMBIGUOUS.value)
        paths = {i.source_path for i in res.items}
        self.assertIn("track_a/protocol.md", paths)
        self.assertIn("track_b/protocol.md", paths)

    def test_symlink_and_traversal_confinement(self):
        """Symlinks pointing outside vault or path traversals must be confined and rejected."""
        outside_file = Path(self.temp_dir.name) / "outside_secret.md"
        outside_file.write_text("# Secret\nSecret external data.", encoding="utf-8")

        symlink_in_vault = self.vault_dir / "external_link.md"
        try:
            symlink_in_vault.symlink_to(outside_file)
        except OSError:
            self.skipTest("Symlinks not supported on this platform")

        # Confinement check
        self.assertFalse(is_safe_vault_path(self.vault_dir, symlink_in_vault))
        self.assertFalse(is_safe_vault_path(self.vault_dir, "../outside_secret.md"))
        self.assertFalse(is_safe_vault_path(self.vault_dir, "../../etc/passwd"))

        # Excerpt validation on unsafe path
        outcome, _, _, _, _, details = validate_source_excerpt(self.vault_dir, "external_link.md")
        self.assertEqual(outcome, Outcome.UNSUPPORTED)
        self.assertIn("escapes vault boundary", details)

    def test_empty_sources_handling(self):
        """Empty or whitespace-only files are handled cleanly without error."""
        empty_note = self.vault_dir / "empty.md"
        empty_note.write_text("   \n\n  ", encoding="utf-8")

        outcome, _, _, _, _, details = validate_source_excerpt(self.vault_dir, "empty.md")
        self.assertEqual(outcome, Outcome.UNSUPPORTED)
        self.assertIn("empty", details.lower())

        # Exact search does not crash or match empty notes
        results = retrieve_exact(self.vault_dir, query="test")
        self.assertNotIn("empty.md", [r.source_path for r in results])

    def test_unavailable_embeddings_graceful_fallback(self):
        """When embeddings are unavailable or missing, semantic returns unsupported without crashing."""
        from unittest.mock import patch

        res = retrieve_evidence(self.vault_dir, query="test query", method="semantic")
        self.assertEqual(res.outcome, Outcome.UNSUPPORTED.value)

        # Auto method gracefully falls back to exact search
        res_auto = retrieve_evidence(self.vault_dir, query="powerhouse of the cell", method="auto")
        self.assertEqual(res_auto.outcome, Outcome.OK.value)
        self.assertEqual(res_auto.items[0].method, "exact")

    def test_exact_line_spans_accuracy(self):
        """Line spans 1-indexed accurately bound the exact matched section."""
        results = retrieve_exact(self.vault_dir, query="genetic material DNA")
        self.assertEqual(len(results), 1)
        item = results[0]
        self.assertEqual(item.source_path, "cell_biology.md")
        self.assertEqual(item.heading, "Cell Biology > Nucleus")

        lines = self.note1.read_text(encoding="utf-8").splitlines()
        extracted = "\n".join(lines[item.line_start - 1 : item.line_end]).strip()
        self.assertEqual(extracted, item.excerpt)
        self.assertIn("The nucleus contains the genetic material DNA.", extracted)

    def test_unsupported_questions(self):
        """Empty query or query with no evidence returns unsupported."""
        res_empty = retrieve_evidence(self.vault_dir, query="", method="auto")
        self.assertEqual(res_empty.outcome, Outcome.UNSUPPORTED.value)

        res_none = retrieve_evidence(self.vault_dir, query="nonexistent quantum flux antigravity widget", method="exact")
        self.assertEqual(res_none.outcome, Outcome.UNSUPPORTED.value)

    def test_links_strictly_contextual_neighbors_not_evidence(self):
        """Links are contextual neighbors only, never evidence for unstated claims."""
        res = retrieve_evidence(self.vault_dir, query="powerhouse of the cell", method="exact")
        self.assertEqual(res.outcome, Outcome.OK.value)
        item = res.items[0]
        self.assertIn("Metabolism", item.contextual_neighbors)
        # Contextual neighbors must not be injected into items as evidence
        self.assertNotIn("Metabolism.md", [i.source_path for i in res.items])

    def test_ranking_scores_separated_from_confidence(self):
        """Ranking score is reported as ranking_score, not truth confidence."""
        engine = SemanticEngine(db_path=str(self.db_path))
        engine.index_vault(vault_root=str(self.vault_dir))

        res = retrieve_evidence(self.vault_dir, query="mitochondria energy production", method="semantic")
        self.assertEqual(res.outcome, Outcome.OK.value)
        item = res.items[0]
        self.assertIsNotNone(item.ranking_score)
        self.assertIsInstance(item.ranking_score, float)
        # Validation outcome is independent of ranking score value
        self.assertEqual(item.outcome, Outcome.OK.value)


if __name__ == "__main__":
    unittest.main()
