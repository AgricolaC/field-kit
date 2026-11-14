#!/usr/bin/env python3
"""Tests for GRE Telemetry Store catalog CRUD and AC#6 provenance isolation."""

import json
import sqlite3
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from gre.store import GRETelemetryStore


class TestGREStoreCatalog(unittest.TestCase):

    def setUp(self):
        self.store = GRETelemetryStore(":memory:")
        self.store.init_db()

    def tearDown(self):
        self.store.close()

    def test_archetype_crud(self):
        self.store.create_archetype(
            id="quant:qc:algebra",
            domain="quant",
            measure="QC",
            description="Algebraic quantitative comparison"
        )
        arch = self.store.get_archetype("quant:qc:algebra")
        self.assertIsNotNone(arch)
        self.assertEqual(arch["domain"], "quant")
        self.assertEqual(arch["measure"], "QC")

        # Duplicate ID should raise IntegrityError
        with self.assertRaises(sqlite3.IntegrityError):
            self.store.create_archetype("quant:qc:algebra", "quant", "QC", "dup")

        # List archetypes with domain filter
        self.store.create_archetype("verbal:tc:1blank", "verbal", "TC", "1-blank TC")
        quant_archetypes = self.store.list_archetypes(domain="quant")
        self.assertEqual(len(quant_archetypes), 1)
        self.assertEqual(quant_archetypes[0]["id"], "quant:qc:algebra")

    def test_stimulus_crud_and_cascade(self):
        self.store.create_stimulus(
            id="rc_passage_1",
            type="rc_passage",
            provenance="ets_published",
            body="Passage text...",
            figure_asset=None,
            source="official_verbal:p12"
        )
        stim = self.store.get_stimulus("rc_passage_1")
        self.assertIsNotNone(stim)
        self.assertEqual(stim["type"], "rc_passage")

        # Create archetype and item referencing stimulus
        self.store.create_archetype("verbal:rc:main_idea", "verbal", "RC", "RC Main Idea")
        self.store.create_item(
            id="item_rc_1",
            archetype_id="verbal:rc:main_idea",
            provenance="ets_published",
            source="official_verbal:p12",
            question_type="RC_SINGLE",
            question_data={"stem": "What is main idea?", "choices": ["A", "B"], "answer": "A"},
            b_difficulty=150.0,
            stimulus_id="rc_passage_1",
            due_timestamp=1000
        )
        item = self.store.get_item("item_rc_1")
        self.assertEqual(item["stimulus_id"], "rc_passage_1")

        # Deleting stimulus sets stimulus_id to NULL
        with self.store.get_connection() as conn:
            conn.execute("DELETE FROM stimuli WHERE id = 'rc_passage_1';")

        item_after = self.store.get_item("item_rc_1")
        self.assertIsNone(item_after["stimulus_id"])

    def test_ac6_item_sourcing_isolation(self):
        """AC#6: All drill and mock queries enforce WHERE provenance != 'excluded'."""
        self.store.create_archetype("quant:numeric:roots", "quant", "Numeric", "Square roots")

        # Item 1: legitimate official item
        self.store.create_item(
            id="q_official",
            archetype_id="quant:numeric:roots",
            provenance="ets_published",
            source="gre-math-review.pdf:p10",
            question_type="NUMERIC",
            question_data={"stem": "Find root of 16", "answer": "4"},
            b_difficulty=145.0,
            due_timestamp=500
        )

        # Item 2: derived item
        self.store.create_item(
            id="q_derived",
            archetype_id="quant:numeric:roots",
            provenance="derived",
            source="synthetic_root_variation",
            question_type="NUMERIC",
            question_data={"stem": "Find root of 25", "answer": "5"},
            b_difficulty=148.0,
            due_timestamp=600
        )

        # Item 3: excluded recall item (Authentic 2025 sitting / unverified recall)
        self.store.create_item(
            id="q_excluded_recall",
            archetype_id="quant:numeric:roots",
            provenance="excluded",
            source="Authentic_2025_Sitting.md",
            question_type="NUMERIC",
            question_data={"stem": "Leaked memory question", "answer": "42"},
            b_difficulty=155.0,
            due_timestamp=100  # overdue!
        )

        # 1. Verify that the excluded item exists in the DB
        raw_item = self.store.get_item("q_excluded_recall")
        self.assertIsNotNone(raw_item)
        self.assertEqual(raw_item["provenance"], "excluded")

        # 2. Query candidates: must return official and derived, NEVER excluded
        candidates = self.store.get_candidate_items(domain="quant")
        candidate_ids = [c["id"] for c in candidates]
        self.assertIn("q_official", candidate_ids)
        self.assertIn("q_derived", candidate_ids)
        self.assertNotIn("q_excluded_recall", candidate_ids)

        # 3. Query due items: q_excluded_recall is most overdue (due 100), but MUST be quarantined
        due_items = self.store.get_due_items(domain="quant", before_timestamp=1000)
        due_ids = [d["id"] for d in due_items]
        self.assertIn("q_official", due_ids)
        self.assertIn("q_derived", due_ids)
        self.assertNotIn("q_excluded_recall", due_ids)


if __name__ == "__main__":
    unittest.main()
