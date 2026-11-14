#!/usr/bin/env python3
"""
test_srs_suspension.py —— Tests for card suspension and resumption in SpacedRepetitionStore.
Verifies suspend_card, unsuspend_card, get_suspended_cards, and that get_due_cards
strictly excludes cards with state = -1 per ADR-0024.
"""

import sys
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
for _p in (SCRIPTS_DIR, SCRIPTS_DIR / "srs"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from srs.db import SpacedRepetitionStore, State


class TestSRSSuspension(unittest.TestCase):
    def setUp(self):
        self.store = SpacedRepetitionStore(db_path=":memory:")
        self.store.init_db()

        self.cards = [
            {
                "id": "card_alpha",
                "card_id": "card_alpha",
                "source": "20_Concepts/Alpha.md",
                "source_title": "Alpha",
                "deck": "Math::Algebra",
                "question": "Alpha Q?",
                "answer": "Alpha A",
            },
            {
                "id": "card_beta",
                "card_id": "card_beta",
                "source": "20_Concepts/Beta.md",
                "source_title": "Beta",
                "deck": "Math::Analysis",
                "question": "Beta Q?",
                "answer": "Beta A",
            },
        ]
        self.store.sync_vault_cards(self.cards)

    def tearDown(self):
        self.store.close()

    def test_state_enum_and_from_int(self):
        self.assertEqual(State.SUSPENDED, -1)
        self.assertEqual(State.SUSPENDED.value, -1)
        self.assertEqual(State.from_int(-1), State.SUSPENDED)
        self.assertEqual(State.from_int("SUSPENDED"), State.SUSPENDED)
        self.assertEqual(State.from_int("suspended"), State.SUSPENDED)
        self.assertEqual(State.from_int(0), State.NEW)
        self.assertEqual(State.from_int(1), State.LEARNING)
        self.assertEqual(State.from_int(2), State.REVIEW)
        self.assertEqual(State.from_int(3), State.RELEARNING)
        with self.assertRaises(ValueError):
            State.from_int(99)
        with self.assertRaises(ValueError):
            State.from_int("INVALID")

    def test_suspend_card_sets_state_negative_one(self):
        # Initial check: card is due and not suspended
        due = self.store.get_due_cards()
        self.assertEqual(len(due), 2)

        # Suspend card_alpha
        res = self.store.suspend_card("card_alpha")
        self.assertTrue(res)

        # In DB, state should be -1
        with self.store.get_connection() as conn:
            row = conn.execute("SELECT state FROM srs_cards WHERE card_id = ?", ("card_alpha",)).fetchone()
            self.assertEqual(row["state"], State.SUSPENDED.value)

    def test_suspend_nonexistent_card_returns_false(self):
        self.assertFalse(self.store.suspend_card("nonexistent_id"))

    def test_get_due_cards_excludes_suspended(self):
        # Both cards are due initially
        due = self.store.get_due_cards()
        self.assertEqual(len(due), 2)

        # Suspend card_alpha
        self.store.suspend_card("card_alpha")

        # get_due_cards should now only contain card_beta
        due_after = self.store.get_due_cards()
        self.assertEqual(len(due_after), 1)
        self.assertEqual(due_after[0]["card_id"], "card_beta")

    def test_get_suspended_cards_lists_suspended_cards(self):
        self.store.suspend_card("card_alpha")
        suspended = self.store.get_suspended_cards()
        self.assertEqual(len(suspended), 1)
        self.assertEqual(suspended[0]["card_id"], "card_alpha")

        # Deck filtering on suspended cards
        suspended_algebra = self.store.get_suspended_cards(deck="Algebra")
        self.assertEqual(len(suspended_algebra), 1)

        suspended_analysis = self.store.get_suspended_cards(deck="Analysis")
        self.assertEqual(len(suspended_analysis), 0)

    def test_unsuspend_card_restores_to_active(self):
        self.store.suspend_card("card_alpha")
        self.assertEqual(len(self.store.get_due_cards()), 1)

        # Unsuspend card_alpha
        res = self.store.unsuspend_card("card_alpha")
        self.assertTrue(res)

        # Check DB state >= 0
        with self.store.get_connection() as conn:
            row = conn.execute("SELECT state FROM srs_cards WHERE card_id = ?", ("card_alpha",)).fetchone()
            self.assertGreaterEqual(row["state"], 0)

        # Now get_due_cards includes card_alpha again
        due_restored = self.store.get_due_cards()
        self.assertEqual(len(due_restored), 2)
        card_ids = {c["card_id"] for c in due_restored}
        self.assertIn("card_alpha", card_ids)
        self.assertIn("card_beta", card_ids)

    def test_unsuspend_active_card_returns_false_and_no_mutation(self):
        # card_alpha is active (state = 0)
        res = self.store.unsuspend_card("card_alpha")
        self.assertFalse(res)
        with self.store.get_connection() as conn:
            row = conn.execute("SELECT state FROM srs_cards WHERE card_id = ?", ("card_alpha",)).fetchone()
            self.assertEqual(row["state"], State.NEW.value)

    def test_unsuspend_card_with_target_state(self):
        self.store.suspend_card("card_alpha")
        res = self.store.unsuspend_card("card_alpha", target_state=State.REVIEW)
        self.assertTrue(res)
        with self.store.get_connection() as conn:
            row = conn.execute("SELECT state FROM srs_cards WHERE card_id = ?", ("card_alpha",)).fetchone()
            self.assertEqual(row["state"], State.REVIEW.value)

    def test_unsuspend_card_target_state_none_heuristics(self):
        # Case 1: reps == 0 -> State.NEW (0)
        self.store.suspend_card("card_alpha")
        self.store.unsuspend_card("card_alpha", target_state=None)
        with self.store.get_connection() as conn:
            row = conn.execute("SELECT state FROM srs_cards WHERE card_id = ?", ("card_alpha",)).fetchone()
            self.assertEqual(row["state"], State.NEW.value)

        # Case 2: reps > 0 and lapses < 3 -> State.REVIEW (2)
        with self.store.get_connection() as conn:
            conn.execute("UPDATE srs_cards SET reps = 5, lapses = 1 WHERE card_id = ?", ("card_alpha",))
            conn.commit()
        self.store.suspend_card("card_alpha")
        self.store.unsuspend_card("card_alpha", target_state=None)
        with self.store.get_connection() as conn:
            row = conn.execute("SELECT state FROM srs_cards WHERE card_id = ?", ("card_alpha",)).fetchone()
            self.assertEqual(row["state"], State.REVIEW.value)

        # Case 3: reps > 0 and lapses >= 3 -> State.RELEARNING (3)
        with self.store.get_connection() as conn:
            conn.execute("UPDATE srs_cards SET reps = 5, lapses = 3 WHERE card_id = ?", ("card_alpha",))
            conn.commit()
        self.store.suspend_card("card_alpha")
        self.store.unsuspend_card("card_alpha", target_state=None)
        with self.store.get_connection() as conn:
            row = conn.execute("SELECT state FROM srs_cards WHERE card_id = ?", ("card_alpha",)).fetchone()
            self.assertEqual(row["state"], State.RELEARNING.value)

    def test_unsuspend_nonexistent_card_returns_false(self):
        self.assertFalse(self.store.unsuspend_card("nonexistent_id"))

    def test_record_review_on_suspended_card_raises_value_error(self):
        self.store.suspend_card("card_alpha")
        with self.assertRaises(ValueError) as ctx:
            self.store.record_review("card_alpha", 3)
        self.assertEqual(str(ctx.exception), "Cannot record review for suspended card card_alpha. Unsuspend first.")

    def test_get_random_cards_filters_suspended(self):
        self.store.suspend_card("card_alpha")
        # include_suspended=False by default
        random_cards = self.store.get_random_cards(limit=10)
        self.assertEqual(len(random_cards), 1)
        self.assertEqual(random_cards[0]["card_id"], "card_beta")

        # include_suspended=True includes card_alpha
        all_random = self.store.get_random_cards(limit=10, include_suspended=True)
        self.assertEqual(len(all_random), 2)
        card_ids = {c["card_id"] for c in all_random}
        self.assertEqual(card_ids, {"card_alpha", "card_beta"})


if __name__ == "__main__":
    unittest.main()
