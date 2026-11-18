"""A review is stamped with the answer time, not the commit time (scheduling correctness)."""
import contextlib
import io
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

import study_cli
from srs.db import SpacedRepetitionStore
from study import ledger
from study.sessions import commit_session, override_grade, record_activity, record_grade, save_session
from study.store import ensure_study_schema
from study.types import Bundle, SessionPlan, Slot

DAY = 86400
T0 = 1_800_000_000


def plan(session_id, *cards):
    return SessionPlan(session_id=session_id, mode='auto', created_ts=T0, seed=1, budget_minutes=15.0, deadline_ts=None,
                       bundles=tuple(Bundle(bundle_id=f'b{i}', kind='single', slots=(Slot(role='anchor', card_id=c),), est_minutes=0.25)
                                     for i, c in enumerate(cards)))


class ReviewTimeBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.vault = Path(self.tmp.name)
        self.store = SpacedRepetitionStore(self.vault / '.understory' / 'srs.sqlite', vault_root=self.vault)
        ensure_study_schema(self.store)
        with self.store.get_connection() as db:
            for card in ('c1', 'twin', 'c2'):
                db.execute("INSERT INTO srs_cards(card_id,doc_path,header_path,deck,modality,question,answer,content_hash,difficulty,stability,retrievability,"
                           "due_timestamp,last_review_timestamp,reps,lapses,state,created_at,updated_at,kind) VALUES(?,?,?,?,?,?,?,?,5,0,1,1000,NULL,0,0,0,1000,1000,'card')",
                           (card, 'n.md', '', 'd', 'card', 'Q', 'A', 'h'))
            db.commit()

    def rows(self, sql, *args):
        with self.store.get_connection() as db:
            return [dict(r) for r in db.execute(sql, args)]


class CommitTimeTests(ReviewTimeBase):
    def test_commit_days_after_grading_stamps_the_answer_time(self):
        save_session(self.store, plan('s1', 'c1'))
        record_grade(self.store, session_id='s1', card_id='c1', grader='self', rating=3, now_ts=T0 + 100)
        commit_session(self.store, 's1', T0 + 3 * DAY)
        review = self.rows('SELECT * FROM srs_reviews')[0]
        card = self.rows("SELECT * FROM srs_cards WHERE card_id='c1'")[0]
        self.assertEqual(review['review_timestamp'], T0 + 100)
        self.assertEqual(card['last_review_timestamp'], T0 + 100)
        self.assertEqual(card['due_timestamp'], T0 + 100 + int(review['scheduled_days']) * DAY)
        self.assertEqual(self.rows("SELECT ended_ts FROM study_sessions")[0]['ended_ts'], T0 + 3 * DAY)

    def test_elapsed_days_and_stability_match_a_review_made_at_answer_time(self):
        save_session(self.store, plan('s1', 'c1'))
        record_grade(self.store, session_id='s1', card_id='c1', grader='self', rating=3, now_ts=T0)
        commit_session(self.store, 's1', T0 + 10, end=False)
        record_grade(self.store, session_id='s1', card_id='c1', grader='self', rating=3, now_ts=T0 + 5 * DAY)
        commit_session(self.store, 's1', T0 + 8 * DAY)
        self.store.record_review('twin', 3, now_ts=T0)
        expected = self.store.record_review('twin', 3, now_ts=T0 + 5 * DAY)
        review = self.rows('SELECT * FROM srs_reviews WHERE card_id=? ORDER BY review_id', 'c1')[1]
        self.assertAlmostEqual(review['elapsed_days'], 5.0, places=6)
        self.assertAlmostEqual(review['new_stability'], expected['new_stability'], places=9)
        self.assertEqual(self.rows("SELECT due_timestamp FROM srs_cards WHERE card_id='c1'")[0]['due_timestamp'], expected['due_timestamp'])

    def test_override_keeps_the_original_answer_time(self):
        save_session(self.store, plan('s1', 'c1'))
        grade = record_grade(self.store, session_id='s1', card_id='c1', grader='self', rating=3, now_ts=T0 + 50)
        override_grade(self.store, grade, 2, 'too generous', now_ts=T0 + 2 * DAY)
        commit_session(self.store, 's1', T0 + 3 * DAY)
        self.assertEqual(self.rows('SELECT review_timestamp,rating FROM srs_reviews'), [{'review_timestamp': T0 + 50, 'rating': 2}])

    def test_older_answer_committed_late_never_moves_a_card_backwards(self):
        save_session(self.store, plan('old', 'c1'))
        save_session(self.store, plan('new', 'c1'))
        record_grade(self.store, session_id='old', card_id='c1', grader='self', rating=3, now_ts=T0)
        record_grade(self.store, session_id='new', card_id='c1', grader='self', rating=3, now_ts=T0 + 2 * DAY)
        commit_session(self.store, 'new', T0 + 2 * DAY + 5)
        commit_session(self.store, 'old', T0 + 3 * DAY)
        self.assertEqual(self.rows("SELECT last_review_timestamp FROM srs_cards WHERE card_id='c1'")[0]['last_review_timestamp'], T0 + 2 * DAY)


class LatencyMeanTests(ReviewTimeBase):
    def test_mean_latency_caps_each_review_at_60_seconds(self):
        self.assertEqual(ledger.MAX_AVERAGED_LATENCY_SECONDS, 60)
        for card, ms in (('c1', 5_000), ('c2', 7_000), ('twin', 3_000_000)):
            self.store.record_review(card, 3, latency_ms=ms, now_ts=T0)
        result = ledger.retrieval_actuals(self.store, T0 - 1, T0 + 1)
        self.assertAlmostEqual(result['mean_latency_s'], (5 + 7 + 60) / 3, places=2)
        self.assertEqual(result['median_latency_s'], 7.0)


class PracticeWindowTests(ReviewTimeBase):
    def timed_review(self):
        save_session(self.store, plan('s1', 'c1', 'c2'))
        grade = record_grade(self.store, session_id='s1', card_id='c1', grader='self', rating=1,
                             latency_ms=10_000, now_ts=T0 + 60, commit=True)
        record_activity(self.store, session_id='s1', card_id='c1', kind='review', ended_ts=T0 + 60,
                        duration_ms=60_000, grade_id=grade)
        record_activity(self.store, session_id='s1', card_id='c1', kind='relearn', ended_ts=T0 + 90,
                        duration_ms=30_000, outcome='got')
        self.store.record_review('c2', 3, latency_ms=20_000, now_ts=T0 + 200)  # untimed: latency is all it has

    def test_windows_replace_latency_add_relearn_and_keep_recall_latency(self):
        self.timed_review()
        result = ledger.retrieval_actuals(self.store, T0 - 1, T0 + 1000)
        self.assertEqual(result['effective_minutes'], 1.8)  # 60 + 30 + 20 s
        self.assertEqual((result['reviews'], result['relearn_passes']), (2, 1))
        self.assertEqual(result['median_latency_s'], 15.0)  # recall latency 10 s and 20 s, not the windows

    def test_idle_is_subtracted_from_the_whole_prompt_to_rating_window(self):
        self.timed_review()
        # Idle sits after reveal (T0+10) and before the rating: only the window sees it.
        result = ledger.retrieval_actuals(self.store, T0 - 1, T0 + 1000, idle_intervals=[(T0 + 20, T0 + 50)])
        self.assertEqual(result['idle_subtracted_seconds'], 30)
        self.assertEqual(result['effective_minutes'], 1.3)  # 30 + 30 + 20 s

    def test_waking_day_study_counts_the_same_windows_read_only(self):
        import datetime
        self.timed_review()
        day = datetime.date.fromtimestamp(T0)
        out = ledger.waking_day_study(self.vault, day)
        self.assertEqual((out['reviews'], out['relearn_passes'], out['minutes']), (2, 1, 1.8))

    def test_a_review_window_needs_a_committed_review(self):
        save_session(self.store, plan('s1', 'c1'))
        grade = record_grade(self.store, session_id='s1', card_id='c1', grader='self', rating=3, now_ts=T0)
        with self.assertRaises(ValueError):
            record_activity(self.store, session_id='s1', card_id='c1', kind='review', ended_ts=T0,
                            duration_ms=1000, grade_id=grade)


class RepairTests(ReviewTimeBase):
    def legacy_commit(self, session, card, rating, graded, committed):
        """What the old commit did: stamp the review with the commit time."""
        grade = record_grade(self.store, session_id=session, card_id=card, grader='self', rating=rating, now_ts=graded)
        review = self.store.record_review(card, rating, now_ts=committed)
        with self.store.get_connection() as db:
            db.execute("UPDATE study_grades SET status='committed',review_id=? WHERE grade_id=?", (review['review_id'], grade))
            db.commit()

    def broken_history(self):
        save_session(self.store, plan('s1', 'c1', 'c2'))
        self.store.record_review('c1', 3, now_ts=T0)
        self.store.record_review('twin', 3, now_ts=T0)
        self.legacy_commit('s1', 'c1', 3, T0 + 5 * DAY, T0 + 8 * DAY)
        self.store.record_review('twin', 3, now_ts=T0 + 5 * DAY)  # what c1 should look like

    def cli(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = study_cli.main(['repair-review-times', '--vault', str(self.vault), '--json', *argv])
        return code, json.loads(out.getvalue())

    def snapshot(self):
        return (self.rows('SELECT * FROM srs_reviews ORDER BY review_id'), self.rows('SELECT * FROM srs_cards ORDER BY card_id'))

    def test_dry_run_is_the_default_and_reports_old_versus_new(self):
        self.broken_history()
        before = self.snapshot()
        code, report = self.cli()
        self.assertEqual(code, 0)
        self.assertTrue(report['dry_run'])
        self.assertEqual(report['affected_reviews'], 1)
        (card,) = report['cards']
        self.assertEqual(card['card_id'], 'c1')
        self.assertEqual(set(card['old']), {'stability', 'difficulty', 'due'})
        self.assertEqual(set(card['new']), {'stability', 'difficulty', 'due'})
        self.assertNotEqual(card['old']['due'], card['new']['due'])
        self.assertEqual(self.snapshot(), before)

    def test_apply_replays_fsrs_from_corrected_times_and_backs_up_first(self):
        self.broken_history()
        code, report = self.cli('--apply')
        self.assertFalse(report['dry_run'])
        reviews = self.rows('SELECT * FROM srs_reviews WHERE card_id=? ORDER BY review_id', 'c1')
        twin = self.rows('SELECT * FROM srs_reviews WHERE card_id=? ORDER BY review_id', 'twin')
        self.assertEqual(reviews[1]['review_timestamp'], T0 + 5 * DAY)
        for key in ('elapsed_days', 'scheduled_days', 'old_stability', 'new_stability', 'old_difficulty', 'new_difficulty'):
            self.assertAlmostEqual(reviews[1][key], twin[1][key], places=9, msg=key)
        cards = {r['card_id']: r for r in self.rows('SELECT * FROM srs_cards')}
        for key in ('stability', 'difficulty', 'due_timestamp', 'last_review_timestamp', 'reps', 'lapses', 'state'):
            self.assertAlmostEqual(cards['c1'][key], cards['twin'][key], places=9, msg=key)
        self.assertEqual(len(list((self.vault / '.understory' / 'backups').glob('srs-pre-repair-*.sqlite'))), 1)
        again_code, again = self.cli('--apply')
        self.assertEqual(again['affected_reviews'], 0)

    def test_gaps_within_ten_minutes_are_left_alone(self):
        save_session(self.store, plan('s1', 'c1'))
        self.legacy_commit('s1', 'c1', 3, T0, T0 + 599)
        _, report = self.cli()
        self.assertEqual(report['affected_reviews'], 0)

    def test_card_whose_history_does_not_replay_is_skipped_not_guessed(self):
        self.broken_history()
        with self.store.get_connection() as db:
            db.execute("UPDATE srs_cards SET stability=stability*2 WHERE card_id='c1'")
            db.commit()
        before = self.snapshot()
        _, report = self.cli('--apply')
        self.assertEqual([s['card_id'] for s in report['skipped']], ['c1'])
        self.assertIn('replay', report['skipped'][0]['reason'])
        self.assertEqual(self.snapshot(), before)


if __name__ == '__main__':
    unittest.main()
