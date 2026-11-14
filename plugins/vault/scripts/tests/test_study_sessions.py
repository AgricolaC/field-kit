#!/usr/bin/env python3
"""tests/test_study_sessions.py —— Tests for study sessions and grades."""

import os
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
for _p in (SCRIPTS_DIR, SCRIPTS_DIR / "srs", SCRIPTS_DIR / "study"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from srs.db import SpacedRepetitionStore
from study.store import ensure_study_schema
from study.types import Bundle, SessionPlan, Slot, Verdict, Grade
from study.sessions import (
    save_session,
    load_session,
    record_grade,
    override_grade,
    commit_session,
    commit_stale,
    get_grade,
    list_grades,
    new_cards_introduced,
)


class TestStudySessions(unittest.TestCase):
    def test_unexpected_value_error_after_review_rolls_back(self):
        from unittest.mock import patch
        save_session(self.store, self.sample_plan)
        record_grade(self.store, session_id='sess1', card_id='c1', grader='self', rating=3, now_ts=1_000_100)
        original = self.store.record_review
        def fail_after_write(*args, **kwargs):
            original(*args, **kwargs)
            raise ValueError('injected failure after insertion')
        with patch.object(self.store, 'record_review', side_effect=fail_after_write):
            with self.assertRaises(ValueError):
                commit_session(self.store, 'sess1', now_ts=1_000_200)
        with self.store.get_connection() as connection:
            self.assertEqual(connection.execute('SELECT COUNT(*) FROM srs_reviews').fetchone()[0], 0)
            self.assertEqual(connection.execute('SELECT status FROM study_grades').fetchone()[0], 'pending')

    def test_review_inside_transaction_does_not_initialize_another_connection(self):
        from unittest.mock import patch
        with self.store.get_connection() as connection:
            connection.execute('BEGIN IMMEDIATE')
            with patch.object(self.store, 'init_db', side_effect=AssertionError('unexpected initialization')):
                self.store.record_review('c1', 3, now_ts=1_000_200, conn=connection)
            connection.rollback()

    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory(dir="/tmp")
        self.vault_root = Path(self.tmp_dir.name)
        self.db_path = self.vault_root / ".understory" / "srs.sqlite"
        self.store = SpacedRepetitionStore(db_path=self.db_path, vault_root=self.vault_root)
        ensure_study_schema(self.store)

        # Seed sample cards directly into srs_cards
        with self.store.get_connection() as conn:
            conn.execute("""
                INSERT INTO srs_cards (
                    card_id, doc_path, header_path, deck, modality, question, answer,
                    content_hash, difficulty, stability, retrievability, due_timestamp,
                    last_review_timestamp, reps, lapses, state, created_at, updated_at, kind
                ) VALUES
                ('c1', 'note1.md', '', 'Theory::GRE', 'card', 'Q1', 'A1', 'h1', 5.0, 0.0, 1.0, 1000, NULL, 0, 0, 0, 1000, 1000, 'card'),
                ('c2', 'note2.md', '', 'Theory::Concept', 'concept', 'Q2', '', 'h2', 5.0, 0.0, 1.0, 1000, NULL, 0, 0, 0, 1000, 1000, 'concept')
            """)
            conn.commit()

        self.sample_plan = SessionPlan(
            session_id="sess1",
            mode="auto",
            created_ts=1_000_000,
            seed=42,
            budget_minutes=15.0,
            deadline_ts=None,
            bundles=(
                Bundle(
                    bundle_id="b01",
                    kind="single",
                    slots=(Slot(role="anchor", card_id="c1"),),
                    est_minutes=0.25,
                ),
                Bundle(
                    bundle_id="b02",
                    kind="single",
                    slots=(Slot(role="anchor", card_id="c2"),),
                    est_minutes=3.0,
                ),
            ),
        )

    def tearDown(self):
        self.store.close()
        self.tmp_dir.cleanup()

    def test_save_load_session_round_trip(self):
        save_session(self.store, self.sample_plan)
        loaded = load_session(self.store, "sess1")
        self.assertIsNotNone(loaded)
        self.assertEqual(loaded["session_id"], "sess1")
        self.assertEqual(loaded["mode"], "auto")
        self.assertEqual(loaded["seed"], 42)
        self.assertEqual(loaded["created_ts"], 1_000_000)
        self.assertIsNone(loaded["deadline_ts"])
        self.assertIsNone(loaded["ended_ts"])
        self.assertEqual(loaded["plan"]["session_id"], "sess1")

    def test_save_duplicate_session_raises(self):
        save_session(self.store, self.sample_plan)
        with self.assertRaises(ValueError):
            save_session(self.store, self.sample_plan)

    def test_record_grade_agent_without_verdict_or_rationale_raises(self):
        save_session(self.store, self.sample_plan)
        verdict = Verdict(result="correct", hints_used=0, latency_s=2.5)

        # Agent grader with verdict=None
        with self.assertRaises(ValueError):
            record_grade(
                self.store,
                session_id="sess1",
                card_id="c1",
                grader="agent",
                rating=3,
                verdict=None,
                rationale="valid rationale",
                now_ts=1_000_100,
            )

        # Agent grader with empty rationale
        with self.assertRaises(ValueError):
            record_grade(
                self.store,
                session_id="sess1",
                card_id="c1",
                grader="agent",
                rating=3,
                verdict=verdict,
                rationale="",
                now_ts=1_000_100,
            )

    def test_record_grade_card_not_in_plan_raises(self):
        save_session(self.store, self.sample_plan)
        with self.assertRaises(ValueError):
            record_grade(
                self.store,
                session_id="sess1",
                card_id="unknown_card",
                grader="self",
                rating=3,
                now_ts=1_000_100,
            )

    def test_regrading_supersedes_previous_pending(self):
        save_session(self.store, self.sample_plan)
        g1_id = record_grade(
            self.store,
            session_id="sess1",
            card_id="c1",
            grader="self",
            rating=2,
            now_ts=1_000_100,
        )
        g2_id = record_grade(
            self.store,
            session_id="sess1",
            card_id="c1",
            grader="self",
            rating=3,
            now_ts=1_000_200,
        )

        g1 = get_grade(self.store, g1_id)
        g2 = get_grade(self.store, g2_id)
        self.assertEqual(g1.status, "superseded")
        self.assertEqual(g2.status, "pending")
        self.assertEqual(g2.rating, 3)

    def test_override_then_commit_applies_override_rating(self):
        save_session(self.store, self.sample_plan)
        verdict = Verdict(result="correct", hints_used=1, latency_s=5.0)
        g_id = record_grade(
            self.store,
            session_id="sess1",
            card_id="c1",
            grader="agent",
            rating=2,
            verdict=verdict,
            rationale="agent rating 2",
            now_ts=1_000_100,
        )

        override_id = override_grade(
            self.store,
            grade_id=g_id,
            rating=4,
            note="operator was fast",
            now_ts=1_000_200,
        )

        g_orig = get_grade(self.store, g_id)
        g_over = get_grade(self.store, override_id)
        self.assertEqual(g_orig.status, "superseded")
        self.assertEqual(g_over.status, "pending")
        self.assertEqual(g_over.grader, "self")
        self.assertEqual(g_over.rationale, f"override of #{g_id}: operator was fast")
        self.assertEqual(g_over.rubric, "override")

        commit_res = commit_session(self.store, "sess1", now_ts=1_000_300)
        self.assertEqual(len(commit_res), 1)
        self.assertEqual(commit_res[0]["rating"], "EASY")  # rating 4 = EASY

        g_over_committed = get_grade(self.store, override_id)
        self.assertEqual(g_over_committed.status, "committed")
        self.assertIsNotNone(g_over_committed.review_id)

    def test_commit_writes_exactly_one_srs_reviews_row_per_card_and_stores_review_id(self):
        save_session(self.store, self.sample_plan)
        g1 = record_grade(
            self.store,
            session_id="sess1",
            card_id="c1",
            grader="self",
            rating=3,
            now_ts=1_000_100,
        )
        commit_res = commit_session(self.store, "sess1", now_ts=1_000_500)
        self.assertEqual(len(commit_res), 1)
        self.assertEqual(commit_res[0]["grade_id"], g1)

        with self.store.get_connection() as conn:
            revs = conn.execute("SELECT * FROM srs_reviews WHERE card_id = 'c1'").fetchall()
            self.assertEqual(len(revs), 1)
            # Stamped with the answer time (grade created_ts), not the commit time.
            self.assertEqual(revs[0]["review_timestamp"], 1_000_100)

            sess = conn.execute("SELECT ended_ts FROM study_sessions WHERE session_id = 'sess1'").fetchone()
            self.assertEqual(sess["ended_ts"], 1_000_500)

        # Committing ended session with no pending grades returns []
        empty_res = commit_session(self.store, "sess1", now_ts=1_000_600)
        self.assertEqual(empty_res, [])

    def test_override_after_commit_replays_the_review_instead_of_stacking_one(self):
        save_session(self.store, self.sample_plan)
        g1 = record_grade(
            self.store,
            session_id="sess1",
            card_id="c1",
            grader="self",
            rating=3,
            now_ts=1_000_100,
        )
        commit_session(self.store, "sess1", now_ts=1_000_200)

        new_id = override_grade(self.store, grade_id=g1, rating=4, note="too late", now_ts=1_000_300)
        self.assertEqual(get_grade(self.store, g1).status, "superseded")
        self.assertEqual(get_grade(self.store, new_id).status, "committed")
        with self.store.get_connection() as conn:
            rows = conn.execute("SELECT rating, review_timestamp FROM srs_reviews WHERE card_id = 'c1'").fetchall()
        self.assertEqual([(r["rating"], r["review_timestamp"]) for r in rows], [(4, 1_000_100)])
        with self.assertRaises(ValueError):  # a superseded grade cannot be overridden again
            override_grade(self.store, grade_id=g1, rating=2, note="again", now_ts=1_000_400)

    def test_commit_stale_commits_only_old_sessions(self):
        p1 = SessionPlan("sess_old", "auto", 100, 1, 10.0, None, (Bundle("b1", "single", (Slot("anchor", "c1"),), 1.0),))
        p2 = SessionPlan("sess_new", "auto", 100, 2, 10.0, None, (Bundle("b2", "single", (Slot("anchor", "c2"),), 1.0),))
        save_session(self.store, p1)
        save_session(self.store, p2)

        now_ts = 100_000
        # p1 grade created 13 hours ago
        record_grade(self.store, session_id="sess_old", card_id="c1", grader="self", rating=3, now_ts=now_ts - 13 * 3600)
        # p2 grade created 1 hour ago
        record_grade(self.store, session_id="sess_new", card_id="c2", grader="self", rating=3, now_ts=now_ts - 1 * 3600)

        committed_ids = commit_stale(self.store, now_ts=now_ts, max_age_hours=12)
        self.assertEqual(committed_ids, ["sess_old"])

        sess_old = load_session(self.store, "sess_old")
        sess_new = load_session(self.store, "sess_new")
        self.assertIsNotNone(sess_old["ended_ts"])
        self.assertIsNone(sess_new["ended_ts"])

    def test_new_cards_introduced_counts_by_kind(self):
        # Insert a 3rd card
        with self.store.get_connection() as conn:
            conn.execute("""
                INSERT INTO srs_cards (
                    card_id, doc_path, header_path, deck, modality, question, answer,
                    content_hash, difficulty, stability, retrievability, due_timestamp,
                    last_review_timestamp, reps, lapses, state, created_at, updated_at, kind
                ) VALUES
                ('c3', 'note3.md', '', 'Theory::GRE', 'card', 'Q3', 'A3', 'h3', 5.0, 0.0, 1.0, 1000, NULL, 0, 0, 0, 1000, 1000, 'card')
            """)
            # c1: first review at 100, second review at 500
            conn.execute("INSERT INTO srs_reviews (card_id, rating, review_timestamp, elapsed_days, scheduled_days, old_stability, new_stability, old_difficulty, new_difficulty) VALUES ('c1', 3, 100, 0, 1, 0, 1, 5, 5)")
            conn.execute("INSERT INTO srs_reviews (card_id, rating, review_timestamp, elapsed_days, scheduled_days, old_stability, new_stability, old_difficulty, new_difficulty) VALUES ('c1', 3, 500, 0, 1, 0, 1, 5, 5)")
            # c2 (concept): first review at 200
            conn.execute("INSERT INTO srs_reviews (card_id, rating, review_timestamp, elapsed_days, scheduled_days, old_stability, new_stability, old_difficulty, new_difficulty) VALUES ('c2', 3, 200, 0, 1, 0, 1, 5, 5)")
            # c3 (card): first review at 800
            conn.execute("INSERT INTO srs_reviews (card_id, rating, review_timestamp, elapsed_days, scheduled_days, old_stability, new_stability, old_difficulty, new_difficulty) VALUES ('c3', 3, 800, 0, 1, 0, 1, 5, 5)")
            conn.commit()

        counts1 = new_cards_introduced(self.store, start_ts=0, end_ts=300)
        self.assertEqual(counts1["card"], 1)
        self.assertEqual(counts1["concept"], 1)
        self.assertEqual(counts1["problem"], 0)

        counts2 = new_cards_introduced(self.store, start_ts=300, end_ts=1000)
        self.assertEqual(counts2["card"], 1)  # only c3
        self.assertEqual(counts2["concept"], 0)
        self.assertEqual(counts2["problem"], 0)

    def test_suspended_card_marks_grade_superseded_and_skipped(self):
        save_session(self.store, self.sample_plan)
        g_id = record_grade(
            self.store,
            session_id="sess1",
            card_id="c1",
            grader="self",
            rating=3,
            now_ts=1_000_100,
        )
        self.store.suspend_card("c1")

        commit_res = commit_session(self.store, "sess1", now_ts=1_000_200)
        self.assertEqual(len(commit_res), 1)
        self.assertEqual(commit_res[0], {"grade_id": g_id, "card_id": "c1", "skipped": "suspended"})

        g = get_grade(self.store, g_id)
        self.assertEqual(g.status, "superseded")

    def test_crash_window_reproduction_atomic_commit_prevents_duplicate_reviews(self):
        save_session(self.store, self.sample_plan)
        g1 = record_grade(
            self.store,
            session_id="sess1",
            card_id="c1",
            grader="self",
            rating=3,
            now_ts=1_000_100,
        )

        original_get_conn = self.store.get_connection
        first_call = True
        import contextlib

        class ConnProxy:
            def __init__(self, target):
                self._target = target
            def execute(self, sql, *args, **kwargs):
                nonlocal first_call
                if first_call and "UPDATE study_grades SET status = 'committed'" in str(sql):
                    first_call = False
                    raise RuntimeError("Simulated crash between record_review and grade commit")
                return self._target.execute(sql, *args, **kwargs)
            def __enter__(self):
                return self
            def __exit__(self, exc_type, exc_val, exc_tb):
                return self._target.__exit__(exc_type, exc_val, exc_tb)
            def __getattr__(self, name):
                return getattr(self._target, name)

        @contextlib.contextmanager
        def faulty_conn():
            with original_get_conn() as conn:
                yield ConnProxy(conn)

        self.store.get_connection = faulty_conn

        with self.assertRaises(RuntimeError):
            commit_session(self.store, "sess1", now_ts=1_000_200)

        self.store.get_connection = original_get_conn

        commit_res = commit_session(self.store, "sess1", now_ts=1_000_300)
        self.assertEqual(len(commit_res), 1)

        with self.store.get_connection() as conn:
            revs = conn.execute("SELECT * FROM srs_reviews WHERE card_id = 'c1'").fetchall()
            self.assertEqual(len(revs), 1, f"Expected exactly 1 review after retry, got {len(revs)}")
            card = conn.execute("SELECT reps, stability FROM srs_cards WHERE card_id = 'c1'").fetchone()
            self.assertEqual(card["reps"], 1, f"Expected reps=1, got {card['reps']}")

    def test_grade_review_id_is_exact_inserted_id_not_max_review_id(self):
        save_session(self.store, self.sample_plan)
        g1 = record_grade(
            self.store,
            session_id="sess1",
            card_id="c1",
            grader="self",
            rating=3,
            now_ts=1_000_100,
        )

        commit_res = commit_session(self.store, "sess1", now_ts=1_000_200)
        self.assertEqual(len(commit_res), 1)
        expected_rev_id = commit_res[0]["review_id"]

        # A subsequent direct terminal review occurs
        terminal_res = self.store.record_review("c1", rating=4, latency_ms=500, now_ts=1_000_250)
        terminal_rev_id = terminal_res["review_id"]
        self.assertGreater(terminal_rev_id, expected_rev_id)

        # Verify that the committed grade preserved its exact review_id
        g1_committed = get_grade(self.store, g1)
        self.assertEqual(g1_committed.review_id, expected_rev_id)
        self.assertNotEqual(g1_committed.review_id, terminal_rev_id)

    def test_concurrent_session_commits_safe_and_idempotent(self):
        save_session(self.store, self.sample_plan)
        g1 = record_grade(
            self.store,
            session_id="sess1",
            card_id="c1",
            grader="self",
            rating=3,
            now_ts=1_000_100,
        )

        import threading
        results_thread1 = []
        results_thread2 = []
        barrier = threading.Barrier(2)

        def worker(target_list):
            barrier.wait()
            res = commit_session(self.store, "sess1", now_ts=1_000_200)
            target_list.extend(res)

        t1 = threading.Thread(target=worker, args=(results_thread1,))
        t2 = threading.Thread(target=worker, args=(results_thread2,))
        t1.start()
        t2.start()
        t1.join()
        t2.join()

        # Exactly one thread commits the pending grade, the other returns []
        total_committed = len(results_thread1) + len(results_thread2)
        self.assertEqual(total_committed, 1)

        with self.store.get_connection() as conn:
            revs = conn.execute("SELECT * FROM srs_reviews WHERE card_id = 'c1'").fetchall()
            self.assertEqual(len(revs), 1, "Exactly 1 review should be in srs_reviews")




if __name__ == "__main__":
    unittest.main()


class TestPartialCommitAndLookup(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        root = Path(self._tmp.name)
        self.store = SpacedRepetitionStore(db_path=root / ".understory" / "srs.sqlite", vault_root=root)
        ensure_study_schema(self.store)
        cards = [{"card_id": cid, "source": "x.md", "question": f"Q {cid}", "answer": "A"}
                 for cid in ("a", "b")]
        self.store.sync_vault_cards(cards)
        bundles = tuple(Bundle(f"b{i}", "single", (Slot("anchor", cid),), 0.25)
                        for i, cid in enumerate(("a", "b")))
        self.plan = SessionPlan("s1", "auto", 1_000, 0, 0.5, None, bundles)
        save_session(self.store, self.plan)

    def tearDown(self):
        self.store.close()
        self._tmp.cleanup()

    def test_partial_commit_keeps_the_session_open(self):
        from study.sessions import find_open_session, graded_card_ids
        record_grade(self.store, session_id="s1", card_id="a", grader="self", rating=3, now_ts=1_100)
        commit_session(self.store, "s1", 1_200, end=False)
        self.assertEqual(find_open_session(self.store, "auto", 0, 2_000), "s1")
        self.assertEqual(graded_card_ids(self.store, "s1"), {"a": "committed"})
        record_grade(self.store, session_id="s1", card_id="b", grader="self", rating=2, now_ts=1_300)
        commit_session(self.store, "s1", 1_400)
        self.assertIsNone(find_open_session(self.store, "auto", 0, 2_000))
        self.assertEqual(graded_card_ids(self.store, "s1"), {"a": "committed", "b": "committed"})

    def test_find_open_session_respects_the_window(self):
        from study.sessions import find_open_session
        self.assertIsNone(find_open_session(self.store, "auto", 2_000, 3_000))
        self.assertIsNone(find_open_session(self.store, "exam", 0, 2_000))
