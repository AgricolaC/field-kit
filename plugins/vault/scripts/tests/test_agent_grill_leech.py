#!/usr/bin/env python3
"""
test_agent_grill_leech.py —— Tests for non-blocking asynchronous leech auto-suspension
in agent_grill.py per ADR-0024.
Verifies that when a card reaches 3+ lapses on rating 1:
- It is auto-suspended in SpacedRepetitionStore.
- It is logged to .understory/leech_triage_queue.json.
- A non-blocking alert is printed.
- No blocking interactive prompt or input() modal is triggered.
"""

import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
for _p in (SCRIPTS_DIR, SCRIPTS_DIR / "srs"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from srs.db import SpacedRepetitionStore, State
import agent_grill


class TestAgentGrillLeech(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.vault_path = Path(self.temp_dir.name)
        (self.vault_path / ".obsidian").mkdir(parents=True, exist_ok=True)
        (self.vault_path / ".understory").mkdir(parents=True, exist_ok=True)

        self.db_path = self.vault_path / ".understory" / "srs.sqlite"
        self.store = SpacedRepetitionStore(db_path=self.db_path, vault_root=self.vault_path)
        self.store.init_db()

        self.card = {
            "id": "card_leech_1",
            "card_id": "card_leech_1",
            "source": "20_Concepts/Difficult Concept.md",
            "doc_path": "20_Concepts/Difficult Concept.md",
            "source_title": "Difficult Concept",
            "deck": "Theory::Advanced",
            "question": "What is the subtle lemma?",
            "answer": "The subtle lemma statement.",
        }
        self.store.sync_vault_cards([self.card])

    def tearDown(self):
        self.store.close()
        self.temp_dir.cleanup()

    def test_auto_suspends_and_queues_on_three_lapses_non_blocking(self):
        # Seed card with 2 lapses so the next fail brings it to 3 lapses
        with self.store.get_connection() as conn:
            conn.execute("UPDATE srs_cards SET lapses = 2 WHERE card_id = ?", ("card_leech_1",))
            conn.commit()

        # Mock inputs:
        # 1. Enter (reveal answer)
        # 2. '1' (grade: Again/Fail)
        # Notice: NO input for triage choice! If an interactive prompt was invoked,
        # it would raise StopIteration / EOFError.
        inputs = ["", "1"]

        output_buf = io.StringIO()
        with patch("builtins.input", side_effect=inputs), \
             patch("sys.stdout", output_buf):
            agent_grill.run_fsrs_review(
                [self.card],
                store=self.store,
                max_count=1,
                is_practice=False,
                vault_path=self.vault_path
            )

        output_text = output_buf.getvalue()

        # 1. Non-blocking alert printed
        self.assertIn("[Leech Auto-Suspended]", output_text)
        self.assertIn("Concept lapsed 3+ times. Queued for asynchronous triage.", output_text)

        # 2. Card is suspended in DB (state == -1)
        with self.store.get_connection() as conn:
            row = conn.execute("SELECT state, lapses FROM srs_cards WHERE card_id = ?", ("card_leech_1",)).fetchone()
            self.assertEqual(row["state"], State.SUSPENDED.value)
            self.assertGreaterEqual(row["lapses"], 3)

        # 3. Queued to .understory/leech_triage_queue.json
        queue_file = self.vault_path / ".understory" / "leech_triage_queue.json"
        self.assertTrue(queue_file.exists())
        queue_data = json.loads(queue_file.read_text(encoding="utf-8"))
        self.assertEqual(len(queue_data), 1)
        self.assertEqual(queue_data[0]["card_id"], "card_leech_1")
        self.assertEqual(queue_data[0]["user_notes"], "Auto-suspended: 3+ lapses")

    def test_normal_review_does_not_suspend(self):
        # Card with 0 lapses graded Good (2)
        inputs = ["", "2"]
        output_buf = io.StringIO()
        with patch("builtins.input", side_effect=inputs), \
             patch("sys.stdout", output_buf):
            agent_grill.run_fsrs_review(
                [self.card],
                store=self.store,
                max_count=1,
                is_practice=False,
                vault_path=self.vault_path
            )

        with self.store.get_connection() as conn:
            row = conn.execute("SELECT state FROM srs_cards WHERE card_id = ?", ("card_leech_1",)).fetchone()
            self.assertGreaterEqual(row["state"], 0)

        queue_file = self.vault_path / ".understory" / "leech_triage_queue.json"
        self.assertFalse(queue_file.exists())

    def test_leeches_drill_can_unsuspend_card(self):
        # Set card as suspended with 3 lapses
        self.store.suspend_card("card_leech_1")
        with self.store.get_connection() as conn:
            conn.execute("UPDATE srs_cards SET lapses = 3 WHERE card_id = ?", ("card_leech_1",))
            conn.commit()

        # Inputs: Enter (reveal), 'y' (unsuspend)
        inputs = ["", "y"]
        output_buf = io.StringIO()
        with patch("builtins.input", side_effect=inputs), \
             patch("sys.stdout", output_buf):
            agent_grill.run_leeches_drill(store=self.store, min_lapses=2, count=5)

        output_text = output_buf.getvalue()
        self.assertIn("unsuspended", output_text)

        # Card should now be active
        with self.store.get_connection() as conn:
            row = conn.execute("SELECT state FROM srs_cards WHERE card_id = ?", ("card_leech_1",)).fetchone()
            self.assertGreaterEqual(row["state"], 0)

    def test_run_fsrs_review_displays_suspended_badge(self):
        card_copy = dict(self.card)
        card_copy["state"] = State.SUSPENDED.value
        inputs = ["", "2"]
        output_buf = io.StringIO()
        with patch("builtins.input", side_effect=inputs), \
             patch("sys.stdout", output_buf):
            agent_grill.run_fsrs_review(
                [card_copy],
                store=self.store,
                max_count=1,
                is_practice=True,
                vault_path=self.vault_path
            )

        output_text = output_buf.getvalue()
        self.assertIn("[SUSPENDED]", output_text)

    def test_corrupted_triage_queue_recovery_and_atomic_write(self):
        queue_file = self.vault_path / ".understory" / "leech_triage_queue.json"
        corrupted_content = "{corrupted json syntax..."
        queue_file.write_text(corrupted_content, encoding="utf-8")

        agent_grill.save_triage_flag(
            self.card,
            notes="Recovered after syntax corruption",
            vault_path=self.vault_path,
            lapses=4,
        )

        # The queue file should now contain valid JSON
        self.assertTrue(queue_file.exists())
        queue_data = json.loads(queue_file.read_text(encoding="utf-8"))
        self.assertIsInstance(queue_data, list)
        self.assertEqual(len(queue_data), 1)
        self.assertEqual(queue_data[0]["card_id"], "card_leech_1")
        self.assertEqual(queue_data[0]["lapses"], 4)

        # Corrupt backup file must exist and contain the original corrupted content
        corrupt_files = list((self.vault_path / ".understory").glob("leech_triage_queue.json.corrupt.*"))
        self.assertGreaterEqual(len(corrupt_files), 1)
        backup_content = corrupt_files[0].read_text(encoding="utf-8")
        self.assertEqual(backup_content, corrupted_content)

        # No leftover temporary files
        tmp_files = list((self.vault_path / ".understory").glob("*.tmp"))
        self.assertEqual(len(tmp_files), 0)

    def test_non_list_triage_queue_recovery(self):
        queue_file = self.vault_path / ".understory" / "leech_triage_queue.json"
        dict_content = json.dumps({"unexpected": "dictionary"})
        queue_file.write_text(dict_content, encoding="utf-8")

        agent_grill.save_triage_flag(
            self.card,
            notes="Recovered after non-list json",
            vault_path=self.vault_path,
            lapses=3,
        )

        # Should recover and write a fresh list
        queue_data = json.loads(queue_file.read_text(encoding="utf-8"))
        self.assertIsInstance(queue_data, list)
        self.assertEqual(len(queue_data), 1)

    def test_cli_unsuspend_card(self):
        self.store.suspend_card("card_leech_1")
        self.assertEqual(len(self.store.get_suspended_cards()), 1)

        output_buf = io.StringIO()
        cli_args = ["agent_grill.py", "--vault", str(self.vault_path), "--unsuspend", "card_leech_1"]
        with patch("sys.argv", cli_args), patch("sys.stdout", output_buf):
            agent_grill.main()

        output_text = output_buf.getvalue()
        self.assertIn("✓ Card card_leech_1 unsuspended.", output_text)
        self.assertEqual(len(self.store.get_suspended_cards()), 0)

        # Calling unsuspend on already active or nonexistent card reports not found
        output_buf2 = io.StringIO()
        with patch("sys.argv", cli_args), patch("sys.stdout", output_buf2):
            agent_grill.main()
        self.assertIn("✗ Card card_leech_1 not found.", output_buf2.getvalue())

    def test_cli_unsuspend_all(self):
        card2 = {
            "id": "card_leech_2",
            "card_id": "card_leech_2",
            "source": "20_Concepts/Concept2.md",
            "doc_path": "20_Concepts/Concept2.md",
            "source_title": "Concept 2",
            "deck": "Theory::Basics",
            "question": "What is card 2?",
            "answer": "Answer 2.",
        }
        self.store.sync_vault_cards([self.card, card2])
        self.store.suspend_card("card_leech_1")
        self.store.suspend_card("card_leech_2")
        self.assertEqual(len(self.store.get_suspended_cards()), 2)

        output_buf = io.StringIO()
        cli_args = ["agent_grill.py", "--vault", str(self.vault_path), "--unsuspend-all"]
        with patch("sys.argv", cli_args), patch("sys.stdout", output_buf):
            agent_grill.main()

        output_text = output_buf.getvalue()
        self.assertIn("✓ Unsuspended 2 card(s).", output_text)
        self.assertEqual(len(self.store.get_suspended_cards()), 0)


if __name__ == "__main__":
    unittest.main()
