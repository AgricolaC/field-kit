"""Each grade commits to FSRS when it is recorded; overriding a committed grade replays, never stacks."""
import tempfile
import unittest
from pathlib import Path

from srs.db import SpacedRepetitionStore
from study.sessions import commit_session, get_grade, list_grades, override_grade, record_grade, save_session
from study.store import ensure_study_schema
from study.types import Bundle, SessionPlan, Slot

DAY = 86400
T0 = 1_800_000_000


def plan(session_id, *cards):
    return SessionPlan(session_id=session_id, mode='auto', created_ts=T0, seed=1, budget_minutes=15.0, deadline_ts=None,
                       bundles=tuple(Bundle(bundle_id=f'b{i}', kind='single', slots=(Slot(role='anchor', card_id=c),), est_minutes=0.25)
                                     for i, c in enumerate(cards)))


class PerAnswerCommitTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.store = SpacedRepetitionStore(root / '.understory' / 'srs.sqlite', vault_root=root)
        ensure_study_schema(self.store)
        with self.store.get_connection() as db:
            for card in ('c1', 'c2', 'twin'):
                db.execute("INSERT INTO srs_cards(card_id,doc_path,header_path,deck,modality,question,answer,content_hash,difficulty,stability,retrievability,"
                           "due_timestamp,last_review_timestamp,reps,lapses,state,created_at,updated_at,kind) VALUES(?,?,?,?,?,?,?,?,5,0,1,0,NULL,0,0,0,0,0,'card')",
                           (card, 'n.md', '', 'd', 'card', 'Q', 'A', 'h'))
            db.commit()
        save_session(self.store, plan('s1', 'c1', 'c2'))

    def rows(self, sql, *args):
        with self.store.get_connection() as db:
            return [dict(r) for r in db.execute(sql, args)]

    def grade(self, card, rating, when, **kw):
        return record_grade(self.store, session_id='s1', card_id=card, grader='self', rating=rating, now_ts=when, commit=True, **kw)

    def test_a_grade_is_committed_and_stamped_at_its_answer_time_before_the_session_ends(self):
        grade = self.grade('c1', 3, T0 + 40, latency_ms=8000)
        self.assertEqual(get_grade(self.store, grade).status, 'committed')
        (review,) = self.rows('SELECT * FROM srs_reviews')
        self.assertEqual((review['review_timestamp'], review['review_latency_ms']), (T0 + 40, 8000))
        self.assertEqual(get_grade(self.store, grade).review_id, review['review_id'])
        card = self.rows("SELECT due_timestamp,last_review_timestamp,reps FROM srs_cards WHERE card_id='c1'")[0]
        self.assertEqual((card['last_review_timestamp'], card['reps']), (T0 + 40, 1))
        self.assertIsNone(self.rows("SELECT ended_ts FROM study_sessions")[0]['ended_ts'])

    def test_stopping_early_loses_nothing_and_ending_only_closes_the_session(self):
        self.grade('c1', 3, T0 + 10)
        self.assertEqual(commit_session(self.store, 's1', T0 + 99), [])  # nothing pending left to apply
        self.assertEqual(self.rows('SELECT ended_ts FROM study_sessions')[0]['ended_ts'], T0 + 99)
        self.assertEqual(len(self.rows('SELECT * FROM srs_reviews')), 1)

    def test_a_pending_grade_recorded_without_commit_is_still_applied_at_its_answer_time_on_close(self):
        record_grade(self.store, session_id='s1', card_id='c2', grader='self', rating=3, now_ts=T0 + 5)
        commit_session(self.store, 's1', T0 + 3 * DAY)
        self.assertEqual(self.rows("SELECT review_timestamp FROM srs_reviews")[0]['review_timestamp'], T0 + 5)

    def twin_history(self, ratings_and_days):
        for rating, day in ratings_and_days:
            self.store.record_review('twin', rating, now_ts=T0 + day * DAY)
        return self.rows("SELECT * FROM srs_cards WHERE card_id='twin'")[0], self.rows("SELECT * FROM srs_reviews WHERE card_id='twin' ORDER BY review_id")

    def assert_same_state(self, card_id, twin_card, twin_reviews):
        card = self.rows('SELECT * FROM srs_cards WHERE card_id=?', card_id)[0]
        for key in ('stability', 'difficulty', 'due_timestamp', 'last_review_timestamp', 'reps', 'lapses', 'state'):
            self.assertAlmostEqual(card[key], twin_card[key], places=9, msg=key)
        reviews = self.rows('SELECT * FROM srs_reviews WHERE card_id=? ORDER BY review_id', card_id)
        self.assertEqual(len(reviews), len(twin_reviews))
        for mine, theirs in zip(reviews, twin_reviews):
            for key in ('rating', 'review_timestamp', 'elapsed_days', 'scheduled_days', 'old_stability', 'new_stability', 'old_difficulty', 'new_difficulty'):
                self.assertAlmostEqual(mine[key], theirs[key], places=9, msg=key)

    def test_overriding_a_committed_grade_replays_the_card_without_a_second_review(self):
        self.grade('c1', 3, T0)
        second = self.grade('c1', 3, T0 + 5 * DAY)
        corrected = override_grade(self.store, second, 1, 'I blanked', now_ts=T0 + 6 * DAY)
        self.assertEqual(len(self.rows("SELECT * FROM srs_reviews WHERE card_id='c1'")), 2)  # not stacked
        twin_card, twin_reviews = self.twin_history([(3, 0), (1, 5)])
        self.assert_same_state('c1', twin_card, twin_reviews)
        old, new = get_grade(self.store, second), get_grade(self.store, corrected)
        self.assertEqual((old.status, new.status), ('superseded', 'committed'))
        self.assertEqual(new.review_id, old.review_id)
        self.assertEqual((new.rating, new.created_ts, new.rubric), (1, T0 + 5 * DAY, 'override'))
        self.assertEqual([g.status for g in list_grades(self.store, 's1') if g.card_id == 'c1'], ['committed', 'superseded', 'committed'])

    def test_overriding_an_earlier_review_replays_everything_after_it(self):
        first = self.grade('c1', 3, T0)
        self.grade('c1', 3, T0 + 5 * DAY)
        override_grade(self.store, first, 4, 'easier than I scored', now_ts=T0 + 6 * DAY)
        twin_card, twin_reviews = self.twin_history([(4, 0), (3, 5)])
        self.assert_same_state('c1', twin_card, twin_reviews)

    def test_a_card_whose_history_does_not_replay_is_refused_and_left_alone(self):
        grade = self.grade('c1', 3, T0)
        with self.store.get_connection() as db:
            db.execute("UPDATE srs_cards SET stability=stability*3 WHERE card_id='c1'")
            db.commit()
        before = self.rows('SELECT * FROM srs_reviews')
        with self.assertRaises(ValueError):
            override_grade(self.store, grade, 1, 'x', now_ts=T0 + 10)
        self.assertEqual(self.rows('SELECT * FROM srs_reviews'), before)
        self.assertEqual(get_grade(self.store, grade).status, 'committed')

    def test_overriding_a_pending_grade_still_works_and_overriding_a_superseded_grade_does_not(self):
        pending = record_grade(self.store, session_id='s1', card_id='c2', grader='self', rating=3, now_ts=T0)
        new_id = override_grade(self.store, pending, 2, 'n', now_ts=T0 + 1)
        self.assertEqual((get_grade(self.store, pending).status, get_grade(self.store, new_id).status), ('superseded', 'pending'))
        with self.assertRaises(ValueError):
            override_grade(self.store, pending, 4, 'again', now_ts=T0 + 2)


if __name__ == '__main__':
    unittest.main()
