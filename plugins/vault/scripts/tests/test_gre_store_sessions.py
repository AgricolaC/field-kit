#!/usr/bin/env python3
"""Tests for GRE Telemetry Store section runs and ability history telemetry."""

import json
import sqlite3
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from gre.store import GRETelemetryStore


class TestGREStoreSessions(unittest.TestCase):

    def setUp(self):
        self.store = GRETelemetryStore(":memory:")
        self.store.init_db()
        self.store.create_archetype("quant:qc:arithmetic", "quant", "QC", "Quant arithmetic")
        self.store.create_item(
            id="item_q1",
            archetype_id="quant:qc:arithmetic",
            provenance="ets_published",
            source="official_quant",
            question_type="QC",
            question_data={"stem": "Stem", "answer": "A"},
            b_difficulty=150.0,
            due_timestamp=1000
        )

    def tearDown(self):
        self.store.close()

    def test_record_section_run_and_query(self):
        resp_vector = [
            {"item_id": "item_q1", "b_i": 150.0, "u_i": 1, "latency": 45.2}
        ]
        self.store.record_section_run(
            id="run_quant_1",
            timestamp=1700000000,
            domain="quant",
            s1_raw=10,
            s2_routed_pool="hard",
            s2_raw=14,
            estimated_theta=167.5,
            scaled_score=168,
            response_vector=resp_vector
        )

        run = self.store.get_section_run("run_quant_1")
        self.assertIsNotNone(run)
        self.assertEqual(run["domain"], "quant")
        self.assertEqual(run["s1_raw"], 10)
        self.assertEqual(run["s2_routed_pool"], "hard")
        self.assertEqual(run["s2_raw"], 14)
        self.assertEqual(run["total_raw"], 24)
        self.assertAlmostEqual(run["estimated_theta"], 167.5)
        self.assertEqual(run["scaled_score"], 168)
        self.assertEqual(len(run["response_vector"]), 1)
        self.assertEqual(run["response_vector"][0]["item_id"], "item_q1")

    def test_section_run_validation(self):
        # Invalid domain
        with self.assertRaises(sqlite3.IntegrityError):
            self.store.record_section_run(
                id="run_inv",
                timestamp=1000,
                domain="analytical_writing",  # invalid
                s1_raw=10,
                s2_routed_pool="hard",
                s2_raw=12,
                estimated_theta=160.0,
                scaled_score=160,
                response_vector=[]
            )

        # S1 raw out of range (> 12)
        with self.assertRaises(sqlite3.IntegrityError):
            self.store.record_section_run(
                id="run_inv2",
                timestamp=1000,
                domain="quant",
                s1_raw=13,  # max 12
                s2_routed_pool="hard",
                s2_raw=12,
                estimated_theta=160.0,
                scaled_score=160,
                response_vector=[]
            )

    def test_record_ability_and_progression(self):
        self.store.record_ability(
            domain="quant",
            theta=152.0,
            standard_error=3.5,
            source_event="diagnostic_sprint",
            timestamp=1000
        )
        self.store.record_ability(
            domain="quant",
            theta=159.0,
            standard_error=2.8,
            source_event="mock_exam",
            timestamp=2000
        )
        self.store.record_ability(
            domain="verbal",
            theta=162.0,
            standard_error=3.1,
            source_event="mock_exam",
            timestamp=2500
        )

        quant_history = self.store.get_ability_history(domain="quant")
        self.assertEqual(len(quant_history), 2)
        self.assertAlmostEqual(quant_history[0]["theta"], 152.0)
        self.assertAlmostEqual(quant_history[1]["theta"], 159.0)

        latest_quant = self.store.get_latest_ability("quant")
        self.assertIsNotNone(latest_quant)
        self.assertAlmostEqual(latest_quant["theta"], 159.0)

    def test_cascade_set_null_on_section_run_deletion(self):
        self.store.record_section_run(
            id="run_to_delete",
            timestamp=1000,
            domain="quant",
            s1_raw=8,
            s2_routed_pool="medium",
            s2_raw=10,
            estimated_theta=155.0,
            scaled_score=155,
            response_vector=[]
        )
        # Link attempt to section run
        attempt = self.store.record_attempt(
            item_id="item_q1",
            latency_seconds=40.0,
            result=1,
            scaffold_tier=0,
            section_run_id="run_to_delete",
            timestamp=1000
        )
        self.assertEqual(attempt.section_run_id, "run_to_delete")

        # Link ability to section run
        ability_id = self.store.record_ability(
            domain="quant",
            theta=155.0,
            standard_error=3.0,
            source_event="mock_exam",
            section_run_id="run_to_delete",
            timestamp=1000
        )

        # Delete section run
        with self.store.get_connection() as conn:
            conn.execute("DELETE FROM section_runs WHERE id = 'run_to_delete';")

        # Attempt and ability must still exist with section_run_id set to None
        attempts = self.store.get_attempts_for_item("item_q1")
        self.assertIsNone(attempts[0]["section_run_id"])

        history = self.store.get_ability_history(domain="quant")
        self.assertIsNone(history[0]["section_run_id"])


if __name__ == "__main__":
    unittest.main()
