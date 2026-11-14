#!/usr/bin/env python3
"""Tests for GRE Telemetry Store schema DDL, indexes, and connection lifecycle."""

import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from gre.store import GRETelemetryStore, SCHEMA_SQL


class TestGREStoreSchema(unittest.TestCase):

    def setUp(self):
        self.store = GRETelemetryStore(":memory:")
        self.store.init_db()

    def tearDown(self):
        self.store.close()

    def test_tables_created(self):
        with self.store.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = {row[0] for row in cursor.fetchall()}

        expected = {"stimuli", "archetypes", "items", "section_runs", "attempts", "ability_history"}
        self.assertTrue(expected.issubset(tables), f"Missing tables: {expected - tables}")

    def test_indexes_created(self):
        with self.store.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='index';")
            indexes = {row[0] for row in cursor.fetchall()}

        expected = {
            "idx_items_due",
            "idx_items_archetype",
            "idx_attempts_item",
            "idx_attempts_section",
            "idx_stimuli_type",
        }
        self.assertTrue(expected.issubset(indexes), f"Missing indexes: {expected - indexes}")

    def test_foreign_keys_enforced(self):
        with self.store.get_connection() as conn:
            # Inserting item without existing archetype must raise IntegrityError
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("""
                    INSERT INTO items (
                        id, archetype_id, provenance, source, question_type,
                        question_data, b_difficulty, fsrs_stability, fsrs_difficulty,
                        due_timestamp
                    ) VALUES (
                        'item_1', 'non_existent_archetype', 'ets_published',
                        'test_source', 'MC_SINGLE', '{}', 150.0, 0.0, 5.0, 1000
                    );
                """)

    def test_item_b_difficulty_check_constraint(self):
        with self.store.get_connection() as conn:
            conn.execute("""
                INSERT INTO archetypes (id, domain, measure, description)
                VALUES ('arch_1', 'quant', 'MC', 'Test archetype');
            """)
            # Below 130.0 must fail
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("""
                    INSERT INTO items (
                        id, archetype_id, provenance, source, question_type,
                        question_data, b_difficulty, fsrs_stability, fsrs_difficulty,
                        due_timestamp
                    ) VALUES (
                        'item_low', 'arch_1', 'ets_published', 'src', 'MC_SINGLE',
                        '{}', 129.9, 0.0, 5.0, 1000
                    );
                """)
            # Above 170.0 must fail
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("""
                    INSERT INTO items (
                        id, archetype_id, provenance, source, question_type,
                        question_data, b_difficulty, fsrs_stability, fsrs_difficulty,
                        due_timestamp
                    ) VALUES (
                        'item_high', 'arch_1', 'ets_published', 'src', 'MC_SINGLE',
                        '{}', 170.1, 0.0, 5.0, 1000
                    );
                """)

    def test_provenance_check_constraint(self):
        with self.store.get_connection() as conn:
            conn.execute("""
                INSERT INTO archetypes (id, domain, measure, description)
                VALUES ('arch_1', 'quant', 'MC', 'Test archetype');
            """)
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("""
                    INSERT INTO items (
                        id, archetype_id, provenance, source, question_type,
                        question_data, b_difficulty, fsrs_stability, fsrs_difficulty,
                        due_timestamp
                    ) VALUES (
                        'item_invalid_prov', 'arch_1', 'leaked_exam', 'src', 'MC_SINGLE',
                        '{}', 150.0, 0.0, 5.0, 1000
                    );
                """)

    def test_disk_store_creation_and_wal(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_file = Path(tmpdir) / "sub" / "telemetry.sqlite"
            disk_store = GRETelemetryStore(db_file)
            disk_store.init_db()

            self.assertTrue(db_file.exists())
            with disk_store.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("PRAGMA journal_mode;")
                row = cursor.fetchone()
                self.assertEqual(row[0].lower(), "wal")

            disk_store.close()


if __name__ == "__main__":
    unittest.main()
