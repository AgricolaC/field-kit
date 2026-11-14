"""Planner: size from evidence, value-first order, blocks recorded in plan_json."""
import datetime as dt
import json
import sqlite3
import statistics
import tempfile
import unittest
from pathlib import Path

from srs.db import SpacedRepetitionStore
from study import compose, planner
from study.params import DEFAULT_PARAMS
from study.sessions import record_grade, save_session
from study.store import ensure_study_schema
from study.types import Agenda, Checkpoint, Item, ScoredItem

from tests.test_study_compose import make_item, make_scored

NOW = 1_800_000_000
DAY = 86400
TODAY = dt.datetime.fromtimestamp(NOW, dt.timezone.utc).date()


def checkpoint(covers, days, event='Exam'):
    start = TODAY + dt.timedelta(days=days)
    return Checkpoint(pursuit_id='P', pursuit_path='P/PURSUIT.md', event=event, start=start, end=None,
                      covers=tuple(covers))


def agenda(*cps):
    return Agenda(ref_date=TODAY, checkpoints=tuple(cps))


def seen(card_id, doc, *, due=True, recall=0.5, kind='card', **kw):
    return make_scored(make_item(card_id, kind=kind, doc_path=doc, state=2, reps=3, stability=5.0,
                                 last_review_ts=NOW - 10 * DAY, due_ts=NOW - DAY if due else NOW + 5 * DAY, **kw),
                       recall_now=recall)


def new(card_id, doc, *, kind='card', score=1.0, **kw):
    return make_scored(make_item(card_id, kind=kind, doc_path=doc, state=0, reps=0, **kw), score=score, recall_now=0.0)


class SizingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.store = SpacedRepetitionStore(self.root / '.understory' / 'srs.sqlite', vault_root=self.root)
        ensure_study_schema(self.store)
        with self.store.get_connection() as db:
            db.execute("INSERT INTO srs_cards(card_id,doc_path,header_path,deck,modality,question,answer,content_hash,difficulty,stability,retrievability,"
                       "due_timestamp,last_review_timestamp,reps,lapses,state,created_at,updated_at,kind) VALUES('c','n.md','','d','card','Q','A','h',5,0,1,0,NULL,0,0,0,0,0,'card')")
            db.commit()

    def session(self, name, minutes, when, status='committed', grades=10):
        """A session whose committed reviews total `minutes` of latency."""
        with self.store.get_connection() as db:
            db.execute("INSERT INTO study_sessions(session_id,mode,seed,plan_json,created_ts) VALUES(?,?,?,?,?)", (name, 'auto', 0, '{}', when))
            for i in range(grades):
                cursor = db.execute("INSERT INTO srs_reviews(card_id,rating,review_timestamp,elapsed_days,scheduled_days,review_latency_ms,old_stability,new_stability,old_difficulty,new_difficulty)"
                                    " VALUES('c',3,?,0,1,?,1,1,5,5)", (when + i, int(minutes * 60000 / grades)))
                db.execute("INSERT INTO study_grades(session_id,card_id,grader,rating,rationale,status,review_id,created_ts) VALUES(?,?,?,?,?,?,?,?)",
                           (name, 'c', 'self', 3, 'r', status, cursor.lastrowid if status == 'committed' else None, when + i))
            db.commit()

    def minutes(self):
        with self.store.get_connection() as db:
            return planner.recent_session_minutes(db)

    def test_median_of_the_last_five_sessions_with_a_committed_grade(self):
        for i, m in enumerate([40, 1, 2, 3, 4, 5]):  # the oldest (40) falls outside the last five
            self.session(f's{i}', m, NOW + i * 1000)
        self.session('pending-only', 90, NOW + 9000, status='pending')  # no committed grade: not evidence
        self.assertEqual(sorted(round(m, 2) for m in self.minutes()), [1, 2, 3, 4, 5])
        minutes, basis = planner.size_minutes(45.0, self.minutes())
        self.assertEqual(minutes, statistics.median([1, 2, 3, 4, 5]))
        self.assertEqual(basis['sessions'], 5)

    def test_plan_is_the_smaller_of_budget_and_evidence(self):
        for i, m in enumerate([20, 25, 30]):
            self.session(f's{i}', m, NOW + i)
        self.assertEqual(planner.size_minutes(45.0, self.minutes())[0], 25)
        self.assertEqual(planner.size_minutes(10.0, self.minutes())[0], 10)
        self.assertEqual(planner.size_minutes(None, self.minutes())[0], 25)  # sort has no requested budget

    def test_fewer_than_three_sessions_use_thirty_minutes(self):
        self.session('a', 2, NOW)
        self.session('b', 3, NOW + 1)
        minutes, basis = planner.size_minutes(45.0, self.minutes())
        self.assertEqual((minutes, basis['evidence_minutes'], basis['sessions']), (30.0, 30.0, 2))
        self.assertEqual(planner.size_minutes(20.0, self.minutes())[0], 20.0)
        self.assertEqual(planner.size_minutes(45.0, [])[0], 30.0)

    def test_actual_minutes_use_the_same_300s_cap_as_the_day_command(self):
        self.session('abandoned', 20, NOW, grades=1)  # one review left open for 20 minutes
        (value,) = self.minutes()
        self.assertEqual(value, 5.0)


class OrderTests(unittest.TestCase):
    def ranked(self, items, cps, budget=1000.0, groups=None):
        return compose.compose_auto(items, budget, NOW, 1, DEFAULT_PARAMS, groups=groups, agenda=agenda(*cps))

    def ids(self, plan):
        return [s.card_id for b in plan.bundles for s in b.slots]

    def test_tiers_run_due_checkpoint_then_near_concepts_then_other_due_then_new(self):
        cps = [checkpoint(['exam'], 3), checkpoint(['later'], 10, 'Later'), checkpoint(['far'], 90, 'Far')]
        items = [
            new('n-plain', 'free/x.md', score=9.0),
            seen('c-other-due', 'free/y.md', recall=0.1),
            new('k-near', 'later/k.md', kind='concept'),
            new('p-far', 'far/p.md', kind='problem'),                 # checkpoint in 90 days: not tier b
            seen('a-later', 'later/a.md', recall=0.2),                 # due, checkpoint in 10 d
            seen('a-soon-low', 'exam/a.md', recall=0.3),               # due, checkpoint in 3 d
            seen('a-soon-lower', 'exam/b.md', recall=0.1),
            seen('not-due', 'exam/z.md', due=False),                   # seen but not due: not planned
        ]
        plan = self.ranked(items, cps)
        self.assertEqual(self.ids(plan), ['a-soon-lower', 'a-soon-low', 'a-later', 'k-near', 'c-other-due', 'n-plain', 'p-far'])
        reasons = plan.reasons
        self.assertTrue(reasons['a-soon-lower'].startswith('due, checkpoint Exam in 3d'))
        self.assertTrue(reasons['k-near'].startswith('concept under checkpoint Later in 10d'))
        self.assertTrue(reasons['c-other-due'].startswith('due, no checkpoint'))
        self.assertEqual(reasons['n-plain'], 'new')

    def test_seen_concepts_covered_within_21_days_come_after_due_checkpoint_items(self):
        cps = [checkpoint(['c'], 20)]
        items = [seen('concept-seen', 'c/k.md', due=False, kind='concept', recall=0.9),
                 seen('card-due', 'c/a.md', recall=0.8),
                 new('concept-new', 'c/n.md', kind='concept')]
        self.assertEqual(self.ids(self.ranked(items, cps)), ['card-due', 'concept-new', 'concept-seen'])

    def test_budget_takes_a_strict_prefix_so_the_tail_is_what_gets_dropped(self):
        cps = [checkpoint(['x'], 2)]
        items = [seen(f'due{i}', 'x/a.md', recall=i / 100) for i in range(10)] + [new('late-concept', 'free/c.md', kind='concept')]
        small = self.ranked(items, cps, budget=1.0)
        big = self.ranked(items, cps, budget=1000.0)
        self.assertEqual(self.ids(small), self.ids(big)[:len(self.ids(small))])
        self.assertEqual(len(self.ids(small)), 4)  # 4 cards x 0.25 min

    def test_no_new_item_cap_and_no_kind_reserve(self):
        items = [new(f'k{i}', 'free/k.md', kind='concept') for i in range(8)]
        self.assertEqual(len(self.ids(self.ranked(items, [], budget=24.0))), 8)  # old cap was 5 a day

    def test_blocks_of_about_twenty_items_are_recorded_in_the_plan(self):
        items = [seen(f'd{i:03d}', 'x/a.md', recall=i / 1000) for i in range(70)]
        plan = self.ranked(items, [checkpoint(['x'], 2)])
        blocks = plan.blocks
        self.assertEqual([b.items for b in blocks], [20, 20, 20, 10])
        flat = [bid for b in blocks for bid in b.bundle_ids]
        self.assertEqual(flat, [b.bundle_id for b in plan.bundles])
        self.assertAlmostEqual(sum(b.est_minutes for b in blocks), sum(b.est_minutes for b in plan.bundles))
        recorded = json.loads(planner_json(plan))
        self.assertEqual(len(recorded['blocks']), 4)
        self.assertEqual(recorded['blocks'][0]['items'], 20)
        self.assertIn('d000', recorded['reasons'])

    def test_vocab_groups_form_only_inside_one_tier(self):
        groups = {'laud': 'praise', 'extol': 'praise'}
        def vocab(card_id, word, **kw):
            return seen(card_id, 'x/a.md', question=f'Define **{word}**', **kw)
        items = [vocab('laud', 'laud', recall=0.1), new('extol-new', 'free/b.md', question='Define **extol**'), vocab('extol', 'extol', recall=0.2)]
        plan = self.ranked(items, [checkpoint(['x'], 2)], groups=groups)
        shapes = [[s.card_id for s in b.slots] for b in plan.bundles]
        self.assertEqual(shapes, [['laud', 'extol'], ['extol-new']])


def planner_json(plan):
    from study.types import to_json
    return to_json(plan)


class SortSizingTests(unittest.TestCase):
    def test_sort_plan_is_cut_to_the_sized_minutes_and_blocked(self):
        items = [make_item(f'w{i}', question=f'Define **w{i}**') for i in range(300)]
        plan = compose.compose_sort(items, 'Theory::GRE-Vocab', None, NOW, 3, DEFAULT_PARAMS, minutes=12.5)
        self.assertEqual(len(plan.bundles), 50)  # 12.5 min / 0.25
        self.assertEqual([b.items for b in plan.blocks], [20, 20, 10])
        self.assertLessEqual(sum(b.est_minutes for b in plan.bundles), 12.5 + 1e-9)


if __name__ == '__main__':
    unittest.main()


class PlannerCliTests(unittest.TestCase):
    """The same rules through study_cli, against a temporary vault."""

    def setUp(self):
        from tests import test_study_cli as base
        self.base = base
        self.case = base.StudyCliTest('run_cli')
        self.case.setUp()
        self.addCleanup(self.case.tearDown)
        self.run_cli = self.case.run_cli
        self.run_cli('sync')

    def history(self, minutes_each, sessions=3):
        """`sessions` sessions with committed grades of `minutes_each` minutes."""
        with self.case.db() as db:
            card = db.execute("SELECT card_id FROM srs_cards LIMIT 1").fetchone()[0]
            for i in range(sessions):
                name = f'hist{i}'
                db.execute("INSERT INTO study_sessions(session_id,mode,seed,plan_json,created_ts) VALUES(?,?,?,?,?)", (name, 'auto', 0, '{}', self.base.NOW - 5000 + i))
                cur = db.execute("INSERT INTO srs_reviews(card_id,rating,review_timestamp,elapsed_days,scheduled_days,review_latency_ms,old_stability,new_stability,old_difficulty,new_difficulty)"
                                 " VALUES(?,3,?,0,1,?,1,1,5,5)", (card, self.base.NOW - 5000 + i, int(minutes_each * 60000)))
                db.execute("INSERT INTO study_grades(session_id,card_id,grader,rating,rationale,status,review_id,created_ts) VALUES(?,?,'self',3,'r','committed',?,?)",
                           (name, card, cur.lastrowid, self.base.NOW - 5000 + i))
            db.commit()

    def test_auto_plan_is_sized_from_history_and_records_blocks_and_reasons(self):
        code, plan = self.run_cli('compose', '--mode', 'auto', '--minutes', '60')
        self.assertEqual(code, 0, plan)
        self.assertEqual((plan['sizing']['minutes'], plan['sizing']['sessions']), (30.0, 0))  # no history: 30 min, not the 60 asked
        self.assertIn('fewer than 3', plan['sizing']['basis'])
        self.assertTrue(plan['blocks'])
        with self.case.db() as db:
            stored = json.loads(db.execute("SELECT plan_json FROM study_sessions WHERE session_id=?", (plan['session_id'],)).fetchone()[0])
        self.assertEqual(stored['blocks'][0]['items'], sum(len(b['slots']) for b in plan['bundles']))
        self.assertTrue(all(stored['reasons'].values()))
        self.assertEqual(stored['sizing']['minutes'], 30.0)

    def test_every_mode_is_sized_sort_included(self):
        self.history(0.25)  # three sessions of a quarter minute each
        code, auto = self.run_cli('compose', '--mode', 'auto', '--minutes', '45')
        self.assertEqual(auto['sizing']['minutes'], 0.25)
        _, sort = self.run_cli('compose', '--mode', 'sort', '--deck', 'Theory::GRE-Vocab')
        self.assertEqual((sort['sizing']['minutes'], len(sort['bundles'])), (0.25, 1))  # 0.25 min = one card
        code, request = self.run_cli('compose', '--mode', 'request', '--anchor', 'MLE', '--slots', 'gre-quant', '--rounds', '3')
        self.assertEqual(request['sizing']['minutes'], 0.25)
        self.assertEqual(len(request['bundles']), 1)  # a plan keeps at least its first bundle

    def test_exam_minutes_and_deadline_follow_the_evidence(self):
        self.history(4)
        code, exam = self.run_cli('compose', '--mode', 'exam', '--pursuit', 'MSM', '--minutes', '20')
        self.assertEqual(code, 0, exam)
        self.assertEqual((exam['sizing']['minutes'], exam['deadline_ts']), (4.0, self.base.NOW + 240))

    def test_stopping_after_a_few_answers_keeps_those_reviews_and_the_rest_is_the_tail(self):
        code, plan = self.run_cli('compose', '--mode', 'auto', '--minutes', '10')
        first, second = [s['card_id'] for b in plan['bundles'] for s in b['slots']][:2]
        self.run_cli('grade', '--session', plan['session_id'], '--item', first, '--rating', '3')
        self.run_cli('grade', '--session', plan['session_id'], '--item', second, '--rating', '4')
        with self.case.db() as db:  # no commit command was run
            self.assertEqual(db.execute("SELECT COUNT(*) FROM srs_reviews").fetchone()[0], 2)
        _, session = self.run_cli('session', '--id', plan['session_id'])
        statuses = [sl['status'] for b in session['bundles'] for sl in b['slots']]
        self.assertEqual(statuses[:2], ['committed', 'committed'])
        self.assertTrue(all(s == 'open' for s in statuses[2:]))
