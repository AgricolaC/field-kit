#!/usr/bin/env python3
"""End-to-end integration tests for GRE Telemetry Store, Smart Sprints, and Projection Parity."""

import datetime
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from gre import (
    GRETelemetryStore,
    AttemptRecord,
    seed_taxonomy,
    score_section,
)
from projection import EXPECTED_SYNC_FILES


class TestGREStoreIntegration(unittest.TestCase):

    def setUp(self):
        self.store = GRETelemetryStore(":memory:")
        self.store.init_db()

    def tearDown(self):
        self.store.close()

    def test_taxonomy_seeding(self):
        count = seed_taxonomy(self.store)
        self.assertGreaterEqual(count, 10)

        quant_archs = self.store.list_archetypes(domain="quant")
        verbal_archs = self.store.list_archetypes(domain="verbal")
        self.assertGreaterEqual(len(quant_archs), 5)
        self.assertGreaterEqual(len(verbal_archs), 5)

    def test_smart_sprint_targets_lapsed_archetypes_and_quarantines_excluded(self):
        seed_taxonomy(self.store)

        # Create 2 items under quant:qc:algebra
        self.store.create_item(
            id="item_alg_1",
            archetype_id="quant:qc:algebra",
            provenance="ets_published",
            source="gre-math-review.pdf",
            question_type="QC",
            question_data={"stem": "Stem", "answer": "A"},
            b_difficulty=150.0,
            due_timestamp=1000
        )
        self.store.create_item(
            id="item_alg_2",
            archetype_id="quant:qc:algebra",
            provenance="ets_published",
            source="gre-math-review.pdf",
            question_type="QC",
            question_data={"stem": "Stem 2", "answer": "B"},
            b_difficulty=152.0,
            due_timestamp=1000
        )

        # Create 1 item under quant:qc:geometry
        self.store.create_item(
            id="item_geom_1",
            archetype_id="quant:qc:geometry",
            provenance="ets_published",
            source="gre-math-review.pdf",
            question_type="QC",
            question_data={"stem": "Geom", "answer": "C"},
            b_difficulty=150.0,
            due_timestamp=1000
        )

        # Create 1 EXCLUDED item under quant:qc:algebra (should be quarantined!)
        self.store.create_item(
            id="item_alg_excluded",
            archetype_id="quant:qc:algebra",
            provenance="excluded",
            source="Authentic_2025_Sitting.md",
            question_type="QC",
            question_data={"stem": "Recall", "answer": "D"},
            b_difficulty=155.0,
            due_timestamp=500
        )

        # Simulate 2 lapses on item_alg_1 (quant:qc:algebra)
        self.store.record_attempt("item_alg_1", latency_seconds=60.0, result=0, scaffold_tier=0, timestamp=1000)
        self.store.record_attempt("item_alg_1", latency_seconds=60.0, result=0, scaffold_tier=0, timestamp=2000)

        # Request a smart sprint of 2 items
        sprint_items = self.store.get_smart_sprint_items(count=2, domain="quant", now_timestamp=5000)
        self.assertEqual(len(sprint_items), 2)

        sprint_ids = [it["id"] for it in sprint_items]
        # Most lapsed archetype is quant:qc:algebra
        self.assertIn("item_alg_1", sprint_ids)
        # Excluded recall must NEVER be served
        self.assertNotIn("item_alg_excluded", sprint_ids)

    def test_full_cycle_engine_and_store(self):
        seed_taxonomy(self.store)

        # 1. Score mock section with pure facade
        sec_result = score_section(10, 14)
        self.assertEqual(sec_result.route, "hard")
        self.assertEqual(sec_result.total_raw, 24)

        # 2. Record section run in store
        self.store.record_section_run(
            id="mock_run_1",
            timestamp=1700000000,
            domain="quant",
            s1_raw=10,
            s2_routed_pool=sec_result.route,
            s2_raw=14,
            estimated_theta=sec_result.theta,
            scaled_score=sec_result.scaled_score,
            response_vector=[]
        )

        # 3. Record ability estimate
        self.store.record_ability(
            domain="quant",
            theta=sec_result.theta,
            standard_error=sec_result.standard_error,
            source_event="mock_exam",
            section_run_id="mock_run_1",
            timestamp=1700000000
        )

        # 4. Verify telemetry
        run = self.store.get_section_run("mock_run_1")
        self.assertEqual(run["scaled_score"], sec_result.scaled_score)

        ability = self.store.get_latest_ability("quant")
        self.assertAlmostEqual(ability["theta"], sec_result.theta)
        self.assertAlmostEqual(ability["standard_error"], sec_result.standard_error)

    def test_projection_manifest_registers_gre_package(self):
        expected_gre_files = {
            "gre/__init__.py",
            "gre/rasch.py",
            "gre/equating.py",
            "gre/rating.py",
            "gre/scheduling.py",
            "gre/store.py",
            "gre/seed.py",
            "gre_engine.py",
        }
        self.assertTrue(expected_gre_files.issubset(EXPECTED_SYNC_FILES))


if __name__ == "__main__":
    unittest.main()
