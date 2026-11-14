#!/usr/bin/env python3
"""
test_srs_store.py —— Behavioral verification for SpacedRepetitionStore.
Tests in-memory SQLite state encapsulation, card parsing, idempotent syncing,
FSRS review logging, DSR stability updates, leech detection, and memory telemetry.
"""

import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
for _p in (SCRIPTS_DIR, SCRIPTS_DIR / "srs"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from srs.db import (
    SpacedRepetitionStore,
    SRS_BLOCK_REGEX,
    CARD_REGEX,
    extract_cards_from_markdown,
    parse_markdown_for_cards,
    compute_card_id,
    compute_content_hash,
)


SAMPLE_MARKDOWN = """
# Linear Maps

Some introduction text.

<!-- srs-begin: Theory::Linear-Algebra -->
### Card 1
**Q:** What is the rank-nullity theorem for a linear map $T: V \\to W$?
**A:** $\\dim(V) = \\dim(\\ker(T)) + \\dim(\\text{im}(T))$

### Card 2
**Q:** What is an isomorphism?
**A:** A bijective linear map.
<!-- srs-end -->

Some middle text.

<!-- srs-begin -->
**Q:** What is the kernel of a linear transformation $T: V \\to W$?
**A:** $\\ker(T) = \\{v \\in V \\mid T(v) = 0\\}$
<!-- srs-end -->
"""


class TestSpacedRepetitionStore(unittest.TestCase):
    def setUp(self):
        self.store = SpacedRepetitionStore(db_path=":memory:")
        self.store.init_db()

    def tearDown(self):
        self.store.close()

    def test_init_db_creates_required_tables_and_indices(self):
        with self.store.get_connection() as conn:
            tables = [
                r[0] for r in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            ]
            self.assertIn("srs_cards", tables)
            self.assertIn("srs_reviews", tables)
            self.assertIn("srs_sync_meta", tables)

            indices = [
                r[0] for r in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='index'"
                ).fetchall()
            ]
            self.assertIn("idx_srs_due", indices)
            self.assertIn("idx_srs_deck", indices)
            self.assertIn("idx_reviews_card", indices)

    def test_extract_cards_from_markdown(self):
        cards = extract_cards_from_markdown(
            SAMPLE_MARKDOWN,
            source_path="20_Concepts/Linear Maps.md",
            source_title="Linear Maps"
        )
        self.assertEqual(len(cards), 3)

        # Card 1 has explicit deck
        c1 = cards[0]
        self.assertEqual(c1["deck"], "Theory::Linear-Algebra")
        self.assertIn("rank-nullity", c1["question"])
        self.assertIn("dim(V)", c1["answer"])
        self.assertEqual(c1["source"], "20_Concepts/Linear Maps.md")
        self.assertEqual(c1["source_title"], "Linear Maps")

        # Card 3 has default deck
        c3 = cards[2]
        self.assertEqual(c3["deck"], "Theory::General")
        self.assertIn("kernel of a linear transformation", c3["question"])

    def test_parse_markdown_for_cards_from_directory(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            concepts = tmp_path / "20_Concepts"
            concepts.mkdir()
            md_file = concepts / "Linear Maps.md"
            md_file.write_text(SAMPLE_MARKDOWN, encoding="utf-8")

            cards = parse_markdown_for_cards(concepts, vault_root=tmp_path)
            self.assertEqual(len(cards), 3)
            self.assertEqual(cards[0]["source"], "20_Concepts/Linear Maps.md")

    def test_sync_vault_cards_idempotency_and_update(self):
        cards = extract_cards_from_markdown(
            SAMPLE_MARKDOWN,
            source_path="20_Concepts/Linear Maps.md",
            source_title="Linear Maps"
        )
        # First sync: all 3 inserted
        ins, upd, unc = self.store.sync_vault_cards(cards)
        self.assertEqual((ins, upd, unc), (3, 0, 0))

        # Second sync with same cards: 0 inserted, 0 updated, 3 unchanged
        ins2, upd2, unc2 = self.store.sync_vault_cards(cards)
        self.assertEqual((ins2, upd2, unc2), (0, 0, 3))

        # Modify one card's answer
        cards_modified = [dict(c) for c in cards]
        cards_modified[0]["answer"] = "Updated answer for rank nullity"
        ins3, upd3, unc3 = self.store.sync_vault_cards(cards_modified)
        self.assertEqual((ins3, upd3, unc3), (0, 1, 2))

        # Verify updated answer in store
        c1_id = compute_card_id(cards[0]["source"], cards[0]["question"])
        with self.store.get_connection() as conn:
            row = conn.execute("SELECT answer FROM srs_cards WHERE card_id = ?", (c1_id,)).fetchone()
            self.assertEqual(row["answer"], "Updated answer for rank nullity")

    def test_sync_vault_cards_from_directory_path(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            md_file = tmp_path / "Note.md"
            md_file.write_text(SAMPLE_MARKDOWN, encoding="utf-8")

            # Passing directory path directly to sync_vault_cards
            ins, upd, unc = self.store.sync_vault_cards(tmp_path)
            self.assertEqual(ins, 3)

    def test_get_due_cards_and_filtering(self):
        cards = extract_cards_from_markdown(
            SAMPLE_MARKDOWN,
            source_path="20_Concepts/Linear Maps.md",
            source_title="Linear Maps"
        )
        self.store.sync_vault_cards(cards)

        # Newly synced cards have due_timestamp = now, so they are due
        due = self.store.get_due_cards()
        self.assertEqual(len(due), 3)

        # Deck filtering
        due_la = self.store.get_due_cards(deck="Linear-Algebra")
        self.assertEqual(len(due_la), 2)

        due_gen = self.store.get_due_cards(deck="General")
        self.assertEqual(len(due_gen), 1)

        # Limit
        due_limited = self.store.get_due_cards(limit=1)
        self.assertEqual(len(due_limited), 1)

    def test_get_random_cards(self):
        cards = extract_cards_from_markdown(
            SAMPLE_MARKDOWN,
            source_path="20_Concepts/Linear Maps.md",
            source_title="Linear Maps"
        )
        self.store.sync_vault_cards(cards)

        random_cards = self.store.get_random_cards(limit=2)
        self.assertEqual(len(random_cards), 2)

        random_filtered = self.store.get_random_cards(limit=10, deck="General")
        self.assertEqual(len(random_filtered), 1)

    def test_record_review_and_dsr_updates(self):
        cards = extract_cards_from_markdown(
            SAMPLE_MARKDOWN,
            source_path="20_Concepts/Linear Maps.md",
            source_title="Linear Maps"
        )
        self.store.sync_vault_cards(cards)
        c1_id = compute_card_id(cards[0]["source"], cards[0]["question"])

        # Record Good review (rating=3)
        res = self.store.record_review(c1_id, rating=3, latency_ms=1500)
        self.assertEqual(res["card_id"], c1_id)
        self.assertEqual(res["rating"], "GOOD")
        self.assertIn("review_id", res)
        self.assertIsNotNone(res["review_id"])
        self.assertGreater(res["new_stability"], 0.0)
        self.assertGreater(res["scheduled_days"], 0)

        # Check card state in DB
        with self.store.get_connection() as conn:
            card_row = conn.execute("SELECT * FROM srs_cards WHERE card_id = ?", (c1_id,)).fetchone()
            self.assertEqual(card_row["reps"], 1)
            self.assertEqual(card_row["lapses"], 0)
            self.assertIsNotNone(card_row["last_review_timestamp"])

            # Check review log in DB
            review_row = conn.execute("SELECT * FROM srs_reviews WHERE card_id = ?", (c1_id,)).fetchone()
            self.assertEqual(review_row["rating"], 3)
            self.assertEqual(review_row["review_latency_ms"], 1500)

        # Record Again review (rating=1)
        res_fail = self.store.record_review(c1_id, rating=1, latency_ms=3000)
        self.assertEqual(res_fail["rating"], "AGAIN")
        with self.store.get_connection() as conn:
            card_row = conn.execute("SELECT * FROM srs_cards WHERE card_id = ?", (c1_id,)).fetchone()
            self.assertEqual(card_row["reps"], 2)
            self.assertEqual(card_row["lapses"], 1)

    def test_get_leeches(self):
        cards = extract_cards_from_markdown(
            SAMPLE_MARKDOWN,
            source_path="20_Concepts/Linear Maps.md",
            source_title="Linear Maps"
        )
        self.store.sync_vault_cards(cards)
        c1_id = compute_card_id(cards[0]["source"], cards[0]["question"])
        c2_id = compute_card_id(cards[1]["source"], cards[1]["question"])

        # Manually set lapses for leech testing
        with self.store.get_connection() as conn:
            conn.execute("UPDATE srs_cards SET lapses = 4 WHERE card_id = ?", (c1_id,))
            conn.execute("UPDATE srs_cards SET lapses = 2 WHERE card_id = ?", (c2_id,))
            conn.commit()

        leeches_default = self.store.get_leeches(min_lapses=3)
        self.assertEqual(len(leeches_default), 1)
        self.assertEqual(leeches_default[0]["card_id"], c1_id)

        leeches_2 = self.store.get_leeches(min_lapses=2)
        self.assertEqual(len(leeches_2), 2)
        self.assertEqual(leeches_2[0]["card_id"], c1_id)  # lapses=4 sorted first

    def test_get_memory_stats(self):
        cards = extract_cards_from_markdown(
            SAMPLE_MARKDOWN,
            source_path="20_Concepts/Linear Maps.md",
            source_title="Linear Maps"
        )
        self.store.sync_vault_cards(cards)

        stats = self.store.get_memory_stats()
        self.assertEqual(stats["total_cards"], 3)
        self.assertEqual(stats["due_today"], 3)
        self.assertEqual(stats["total_reviews"], 0)
        self.assertIn("decks", stats)
        deck_names = {d["deck"] for d in stats["decks"]}
        self.assertIn("Theory::Linear-Algebra", deck_names)
        self.assertIn("Theory::General", deck_names)


if __name__ == "__main__":
    unittest.main()
