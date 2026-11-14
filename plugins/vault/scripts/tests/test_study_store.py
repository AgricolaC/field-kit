#!/usr/bin/env python3
"""tests/test_study_store.py —— Tests for study item registry and store guards."""

import os
import sys
import tempfile
import unittest
from pathlib import Path

tempfile.tempdir = "/tmp"

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
for _p in (SCRIPTS_DIR, SCRIPTS_DIR / "srs", SCRIPTS_DIR / "study"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from srs.db import SpacedRepetitionStore, compute_card_id
from study.store import (
    ensure_study_schema,
    concept_card_id,
    problem_card_id,
    is_concept_note,
    sync_concept_items,
    sync_problem_items,
    sync_item_concepts,
    sync_all,
    load_items,
    PROBLEM_BLOCK_REGEX,
)


class TestStudyStore(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory(dir="/tmp")
        self.vault_root = Path(self.tmp_dir.name)
        self.db_path = self.vault_root / ".understory" / "srs.sqlite"
        self.store = SpacedRepetitionStore(db_path=self.db_path, vault_root=self.vault_root)

    def tearDown(self):
        self.store.close()
        self.tmp_dir.cleanup()

    def test_ensure_study_schema_idempotency(self):
        # Twice raises nothing
        ensure_study_schema(self.store)
        ensure_study_schema(self.store)

        with self.store.get_connection() as conn:
            # kind column exists exactly once in srs_cards
            cols = [r["name"] for r in conn.execute("PRAGMA table_info(srs_cards)").fetchall()]
            self.assertEqual(cols.count("kind"), 1)

            # verify tables
            tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
            self.assertIn("study_item_concepts", tables)
            self.assertIn("study_sessions", tables)
            self.assertIn("study_grades", tables)

            # verify indexes
            indices = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='index'").fetchall()]
            self.assertIn("idx_study_grades_session", indices)
            self.assertIn("idx_item_concepts_concept", indices)

    def _setup_sample_vault(self):
        concepts_dir = self.vault_root / "20_Concepts" / "Statistics"
        concepts_dir.mkdir(parents=True, exist_ok=True)
        lin_dir = self.vault_root / "20_Concepts" / "Linear_Algebra"
        lin_dir.mkdir(parents=True, exist_ok=True)
        ops_dir = self.vault_root / "30_Academic Operations" / "X"
        ops_dir.mkdir(parents=True, exist_ok=True)

        # 1. 20_Concepts/Statistics/MLE.md (title in frontmatter)
        mle_file = concepts_dir / "MLE.md"
        mle_file.write_text(
            "---\ntitle: Maximum Likelihood Estimation\n---\n"
            "# MLE\n"
            "Concept body for MLE.\n"
            "<!-- srs-begin: Theory::Statistics -->\n"
            "**Q:** What is the MLE estimator?\n"
            "**A:** Argmax of likelihood.\n"
            "<!-- srs-end -->\n",
            encoding="utf-8"
        )

        # 2. 20_Concepts/00_Concepts Atlas.md (atlas, excluded from concepts)
        atlas_file = self.vault_root / "20_Concepts" / "00_Concepts Atlas.md"
        atlas_file.write_text(
            "---\ntype: atlas\n---\n# Atlas\nAtlas content.\n",
            encoding="utf-8"
        )

        # 3. Second concept note holding no cards
        rank_file = lin_dir / "Rank_Nullity.md"
        rank_file.write_text(
            "# Rank-Nullity Theorem\nDimension formula.\n",
            encoding="utf-8"
        )

        # 4. 30_Academic Operations/X/Notes.md
        # holding one srs-begin card with [[MLE]] in its answer, one srs-problem-begin block,
        # and frontmatter concepts: ["[[MLE]]"]
        notes_file = ops_dir / "Notes.md"
        notes_file.write_text(
            "---\nconcepts: [\"[[MLE]]\"]\n---\n"
            "# Notes\n"
            "<!-- srs-begin: Theory::GRE-Quant -->\n"
            "**Q:** GRE question?\n"
            "**A:** Solved via [[MLE]].\n"
            "<!-- srs-end -->\n\n"
            "<!-- srs-problem-begin: Problem::GRE -->\n"
            "**Q:** Problem question?\n"
            "**A:** Worked solution.\n"
            "<!-- srs-problem-end -->\n",
            encoding="utf-8"
        )

    def test_sync_all_counts_and_idempotency(self):
        self._setup_sample_vault()
        now_ts = 1_000_000

        res1 = sync_all(self.store, self.vault_root, now_ts)
        self.assertEqual(res1["concepts"]["inserted"], 2)
        self.assertEqual(res1["cards"]["inserted"], 2)
        self.assertEqual(res1["problems"]["inserted"], 1)

        # Second sync reports all unchanged
        res2 = sync_all(self.store, self.vault_root, now_ts + 100)
        self.assertEqual(res2["concepts"]["unchanged"], 2)
        self.assertEqual(res2["concepts"]["inserted"], 0)
        self.assertEqual(res2["concepts"]["updated"], 0)
        self.assertEqual(res2["cards"]["unchanged"], 2)
        self.assertEqual(res2["cards"]["inserted"], 0)
        self.assertEqual(res2["cards"]["updated"], 0)
        self.assertEqual(res2["problems"]["unchanged"], 1)
        self.assertEqual(res2["problems"]["inserted"], 0)
        self.assertEqual(res2["problems"]["updated"], 0)

    def test_editing_concept_note_preserves_fsrs_state(self):
        self._setup_sample_vault()
        sync_all(self.store, self.vault_root, 1_000_000)

        mle_cid = concept_card_id("20_Concepts/Statistics/MLE.md")
        self.store.record_review(mle_cid, rating=3, latency_ms=1000, now_ts=1_000_100)

        with self.store.get_connection() as conn:
            card_before = conn.execute("SELECT stability, reps FROM srs_cards WHERE card_id = ?", (mle_cid,)).fetchone()
            self.assertGreater(card_before["stability"], 0.0)
            self.assertEqual(card_before["reps"], 1)

        # Edit MLE.md body
        mle_file = self.vault_root / "20_Concepts" / "Statistics" / "MLE.md"
        content = mle_file.read_text(encoding="utf-8") + "\nAppended extra concept text."
        mle_file.write_text(content, encoding="utf-8")

        res = sync_all(self.store, self.vault_root, 1_000_200)
        self.assertEqual(res["concepts"]["updated"], 1)

        with self.store.get_connection() as conn:
            card_after = conn.execute("SELECT stability, reps FROM srs_cards WHERE card_id = ?", (mle_cid,)).fetchone()
            self.assertEqual(card_after["stability"], card_before["stability"])
            self.assertEqual(card_after["reps"], card_before["reps"])

    def test_pinning_concept_survives_sync_all_vault_prune(self):
        self._setup_sample_vault()
        sync_all(self.store, self.vault_root, 1_000_000)

        mle_cid = concept_card_id("20_Concepts/Statistics/MLE.md")
        self.store.record_review(mle_cid, rating=3, latency_ms=1000, now_ts=1_000_100)

        # Pinning: store.sync_all_vault(prune_orphans=True) leaves concept row and reviews intact
        self.store.sync_all_vault(prune_orphans=True)

        with self.store.get_connection() as conn:
            card_row = conn.execute("SELECT * FROM srs_cards WHERE card_id = ?", (mle_cid,)).fetchone()
            self.assertIsNotNone(card_row)
            self.assertEqual(card_row["kind"], "concept")
            reviews = conn.execute("SELECT * FROM srs_reviews WHERE card_id = ?", (mle_cid,)).fetchall()
            self.assertEqual(len(reviews), 1)

    def test_get_due_cards_returns_only_cards(self):
        self._setup_sample_vault()
        sync_all(self.store, self.vault_root, 1_000_000)

        due = self.store.get_due_cards()
        self.assertEqual(len(due), 2)
        for c in due:
            self.assertEqual(c["kind"], "card")

        rand = self.store.get_random_cards()
        for c in rand:
            self.assertEqual(c["kind"], "card")

    def test_load_items_and_concept_links(self):
        self._setup_sample_vault()
        sync_all(self.store, self.vault_root, 1_000_000)

        items = load_items(self.store)
        self.assertEqual(len(items), 5)  # 2 concepts, 2 cards, 1 problem

        # GRE card from Notes.md
        card_items = [i for i in items if i.kind == "card" and i.doc_path == "30_Academic Operations/X/Notes.md"]
        self.assertEqual(len(card_items), 1)
        self.assertEqual(card_items[0].concepts, ("20_Concepts/Statistics/MLE.md",))

        # Concept item links to itself
        mle_items = [i for i in items if i.kind == "concept" and i.doc_path == "20_Concepts/Statistics/MLE.md"]
        self.assertEqual(len(mle_items), 1)
        self.assertEqual(mle_items[0].concepts, ("20_Concepts/Statistics/MLE.md",))

    def test_delete_concept_note_prunes(self):
        self._setup_sample_vault()
        sync_all(self.store, self.vault_root, 1_000_000)

        rank_file = self.vault_root / "20_Concepts" / "Linear_Algebra" / "Rank_Nullity.md"
        rank_cid = concept_card_id("20_Concepts/Linear_Algebra/Rank_Nullity.md")
        self.store.record_review(rank_cid, rating=3, latency_ms=500, now_ts=1_000_100)
        rank_file.unlink()

        res = sync_all(self.store, self.vault_root, 1_000_200)
        self.assertEqual(res["concepts"]["pruned"], 1)

        with self.store.get_connection() as conn:
            row = conn.execute("SELECT * FROM srs_cards WHERE card_id = ?", (rank_cid,)).fetchone()
            self.assertIsNone(row)
            revs = conn.execute("SELECT * FROM srs_reviews WHERE card_id = ?", (rank_cid,)).fetchall()
            self.assertEqual(len(revs), 0)
            links = conn.execute("SELECT * FROM study_item_concepts WHERE card_id = ? OR concept_path = ?",
                                 (rank_cid, "20_Concepts/Linear_Algebra/Rank_Nullity.md")).fetchall()
            self.assertEqual(len(links), 0)

    def test_renamed_concept_note_keeps_state_and_reviews(self):
        self._setup_sample_vault()
        sync_all(self.store, self.vault_root, 1_000_000)
        old_rel = "20_Concepts/Linear_Algebra/Rank_Nullity.md"
        new_rel = "20_Concepts/Linear_Algebra/Rank-Nullity Theorem.md"
        old_cid, new_cid = concept_card_id(old_rel), concept_card_id(new_rel)
        self.store.record_review(old_cid, rating=3, latency_ms=500, now_ts=1_000_100)
        (self.vault_root / old_rel).rename(self.vault_root / new_rel)

        res = sync_all(self.store, self.vault_root, 1_000_200)
        self.assertEqual((res["concepts"]["renamed"], res["concepts"]["pruned"]), (1, 0))
        with self.store.get_connection() as conn:
            self.assertIsNone(conn.execute("SELECT 1 FROM srs_cards WHERE card_id = ?", (old_cid,)).fetchone())
            row = conn.execute("SELECT doc_path, reps FROM srs_cards WHERE card_id = ?", (new_cid,)).fetchone()
            self.assertEqual((row["doc_path"], row["reps"]), (new_rel, 1))
            revs = conn.execute("SELECT COUNT(*) FROM srs_reviews WHERE card_id = ?", (new_cid,)).fetchone()[0]
            self.assertEqual(revs, 1)
            link = conn.execute("SELECT concept_path FROM study_item_concepts WHERE card_id = ? AND source = 'home'",
                                (new_cid,)).fetchone()
            self.assertEqual(link[0], new_rel)

    def test_empty_concept_scan_never_prunes(self):
        self._setup_sample_vault()
        sync_all(self.store, self.vault_root, 1_000_000)
        mle_cid = concept_card_id("20_Concepts/Statistics/MLE.md")
        self.store.record_review(mle_cid, rating=3, latency_ms=500, now_ts=1_000_100)
        hidden = self.vault_root / "20_Concepts.moved"
        (self.vault_root / "20_Concepts").rename(hidden)

        res = sync_concept_items(self.store, self.vault_root, 1_000_200)
        self.assertEqual(res["pruned"], 0)
        with self.store.get_connection() as conn:
            revs = conn.execute("SELECT COUNT(*) FROM srs_reviews WHERE card_id = ?", (mle_cid,)).fetchone()[0]
        self.assertEqual(revs, 1)

    def test_record_review_with_now_ts(self):
        self._setup_sample_vault()
        sync_all(self.store, self.vault_root, 1_000_000)

        mle_cid = concept_card_id("20_Concepts/Statistics/MLE.md")
        self.store.record_review(mle_cid, rating=3, latency_ms=1200, now_ts=1_800_000_000)

        with self.store.get_connection() as conn:
            card = conn.execute("SELECT last_review_timestamp FROM srs_cards WHERE card_id = ?", (mle_cid,)).fetchone()
            self.assertEqual(card["last_review_timestamp"], 1_800_000_000)

            rev = conn.execute("SELECT review_timestamp FROM srs_reviews WHERE card_id = ?", (mle_cid,)).fetchone()
            self.assertEqual(rev["review_timestamp"], 1_800_000_000)


if __name__ == "__main__":
    unittest.main()
