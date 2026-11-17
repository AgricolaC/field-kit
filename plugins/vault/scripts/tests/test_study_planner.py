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
    """Evidence is in the unit plans are built in: the planner's estimate minutes of items graded."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.store = SpacedRepetitionStore(self.root / '.understory' / 'srs.sqlite', vault_root=self.root)
        ensure_study_schema(self.store)
        with self.store.get_connection() as db:
            for card_id, kind in (('card', 'card'), ('concept', 'concept'), ('problem', 'problem')):
                db.execute("INSERT INTO srs_cards(card_id,doc_path,header_path,deck,modality,question,answer,content_hash,difficulty,stability,retrievability,"
                           "due_timestamp,last_review_timestamp,reps,lapses,state,created_at,updated_at,kind) VALUES(?,'n.md','','d','card','Q','A','h',5,0,1,0,NULL,0,0,0,0,0,?)",
                           (card_id, kind))
            db.commit()

    def session(self, name, when, *, cards=0, concepts=0, problems=0, latency_ms=0, status='committed'):
        """A session with that many graded items; latency is deliberately unrelated to the plan unit."""
        with self.store.get_connection() as db:
            db.execute("INSERT INTO study_sessions(session_id,mode,seed,plan_json,created_ts) VALUES(?,?,?,?,?)", (name, 'auto', 0, '{}', when))
            i = 0
            for card_id, n in (('card', cards), ('concept', concepts), ('problem', problems)):
                for _ in range(n):
                    cursor = db.execute("INSERT INTO srs_reviews(card_id,rating,review_timestamp,elapsed_days,scheduled_days,review_latency_ms,old_stability,new_stability,old_difficulty,new_difficulty)"
                                        " VALUES(?,3,?,0,1,?,1,1,5,5)", (card_id, when + i, latency_ms))
                    db.execute("INSERT INTO study_grades(session_id,card_id,grader,rating,rationale,status,review_id,created_ts) VALUES(?,?,?,?,?,?,?,?)",
                               (name, card_id, 'self', 3, 'r', status, cursor.lastrowid if status == 'committed' else None, when + i))
                    i += 1
            db.commit()

    def minutes(self):
        with self.store.get_connection() as db:
            return planner.recent_session_minutes(db)

    def test_a_session_is_measured_in_planner_estimate_minutes_of_the_items_graded(self):
        self.session('mixed', NOW, cards=8, concepts=2, problems=1)
        expected = 8 * DEFAULT_PARAMS.cost('card') + 2 * DEFAULT_PARAMS.cost('concept') + 1 * DEFAULT_PARAMS.cost('problem')
        self.assertEqual(self.minutes(), [expected])

    def test_answer_latency_does_not_change_the_measure(self):
        self.session('slow', NOW, cards=83, latency_ms=900_000)   # every answer left open for 15 minutes
        self.session('fast', NOW + 1, cards=83, latency_ms=100)
        card_cost = DEFAULT_PARAMS.cost('card')
        self.assertEqual(self.minutes(), [83 * card_cost, 83 * card_cost])

    def test_live_shape_median_matches_a_56_item_session_not_a_35_item_one(self):
        for name, n, when in (('904d', 83, 1), ('0c1b', 30, 2), ('3670', 110, 3), ('6049', 4, 4)):
            self.session(name, NOW + when, cards=n)
        card_cost = DEFAULT_PARAMS.cost('card')
        expected = [n * card_cost for n in (4, 30, 83, 110)]
        self.assertEqual(sorted(self.minutes()), expected)
        minutes, basis = planner.size_minutes(45.0, self.minutes())
        self.assertEqual(minutes, statistics.median(expected))
        self.assertEqual(round(minutes / card_cost), 56)

    def test_median_of_the_last_five_sessions_with_a_committed_grade(self):
        for i, n in enumerate([160, 4, 8, 12, 16, 20]):  # the oldest (160 cards) falls outside the last five
            self.session(f's{i}', NOW + i * 1000, cards=n)
        self.session('pending-only', NOW + 9000, cards=360, status='pending')  # no committed grade: not evidence
        card_cost = DEFAULT_PARAMS.cost('card')
        expected = [n * card_cost for n in (4, 8, 12, 16, 20)]
        self.assertEqual(sorted(self.minutes()), expected)
        minutes, basis = planner.size_minutes(45.0, self.minutes())
        self.assertEqual((minutes, basis['sessions']), (12 * card_cost, 5))

    def test_a_superseded_grade_is_not_counted_twice(self):
        self.session('s', NOW, cards=4)
        with self.store.get_connection() as db:
            db.execute("UPDATE study_grades SET status='superseded' WHERE grade_id=1")
            db.commit()
        self.assertEqual(self.minutes(), [3 * DEFAULT_PARAMS.cost('card')])

    def test_plan_is_the_smaller_of_budget_and_evidence(self):
        for i, n in enumerate([20, 32, 40]):  # median 32 cards * 0.75 = 24.0 min (< 45.0, > 10.0)
            self.session(f's{i}', NOW + i, cards=n)
        evidence = 32 * DEFAULT_PARAMS.cost('card')
        self.assertEqual(planner.size_minutes(45.0, self.minutes())[0], evidence)
        self.assertEqual(planner.size_minutes(10.0, self.minutes())[0], 10)
        self.assertEqual(planner.size_minutes(None, self.minutes())[0], evidence)  # sort has no requested budget

    def test_fewer_than_three_sessions_use_thirty_minutes(self):
        self.session('a', NOW, cards=8)
        self.session('b', NOW + 1, cards=12)
        minutes, basis = planner.size_minutes(45.0, self.minutes())
        self.assertEqual((minutes, basis['evidence_minutes'], basis['sessions']), (30.0, 30.0, 2))
        self.assertEqual(planner.size_minutes(20.0, self.minutes())[0], 20.0)
        self.assertEqual(planner.size_minutes(45.0, [])[0], 30.0)

    def test_the_floor_is_recorded_only_when_the_budget_was_not_stated_by_the_operator(self):
        self.assertEqual(planner.size_minutes(45.0, [])[1]['floor_items'], 20)
        self.assertEqual(planner.size_minutes(None, [])[1]['floor_items'], 20)
        self.assertEqual(planner.size_minutes(45.0, [], floor=False)[1]['floor_items'], 0)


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
        budget = 4 * DEFAULT_PARAMS.cost('card')  # 4 cards x 0.75 min = 3.0 min
        small = self.ranked(items, cps, budget=budget)
        big = self.ranked(items, cps, budget=1000.0)
        self.assertEqual(self.ids(small), self.ids(big)[:len(self.ids(small))])
        self.assertEqual(len(self.ids(small)), 4)  # 4 cards x 0.75 min

    def test_new_item_cap_skips_the_excess_and_planning_continues(self):
        items = [new(f'k{i}', 'free/k.md', kind='concept', score=10.0 - i) for i in range(8)] + [new('card-new', 'free/c.md', score=0.5)]
        plan = compose.compose_auto(items, 60.0, NOW, 1, DEFAULT_PARAMS, agenda=agenda())
        self.assertEqual(sorted(self.ids(plan)), sorted(['k0', 'k1', 'k2', 'k3', 'k4', 'card-new']))  # 5 new concepts a day, as before
        done_today = compose.compose_auto(items, 60.0, NOW, 1, DEFAULT_PARAMS, new_today={'concept': 5}, agenda=agenda())
        self.assertEqual(self.ids(done_today), ['card-new'])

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
        budget = 50 * DEFAULT_PARAMS.cost('card')  # 37.5 min at 0.75 min/card
        plan = compose.compose_sort(items, 'Theory::GRE-Vocab', None, NOW, 3, DEFAULT_PARAMS, minutes=budget)
        self.assertEqual(len(plan.bundles), 50)  # 37.5 min / 0.75
        self.assertEqual([b.items for b in plan.blocks], [20, 20, 10])
        self.assertLessEqual(sum(b.est_minutes for b in plan.bundles), budget + 1e-9)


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
        """`sessions` sessions, each of `minutes_each` estimate minutes of graded cards (`DEFAULT_PARAMS.cost('card')` min a card)."""
        graded = int(round(minutes_each / DEFAULT_PARAMS.cost('card')))
        with self.case.db() as db:
            card = db.execute("SELECT card_id FROM srs_cards WHERE kind='card' LIMIT 1").fetchone()[0]
            for i in range(sessions):
                name = f'hist{i}'
                db.execute("INSERT INTO study_sessions(session_id,mode,seed,plan_json,created_ts) VALUES(?,?,?,?,?)", (name, 'auto', 0, '{}', self.base.NOW - 5000 + i))
                for j in range(graded):
                    cur = db.execute("INSERT INTO srs_reviews(card_id,rating,review_timestamp,elapsed_days,scheduled_days,review_latency_ms,old_stability,new_stability,old_difficulty,new_difficulty)"
                                     " VALUES(?,3,?,0,1,1000,1,1,5,5)", (card, self.base.NOW - 5000 + i))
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
        card_cost = DEFAULT_PARAMS.cost('card')
        self.history(card_cost)  # three sessions of one card each
        _, auto = self.run_cli('compose', '--mode', 'auto')  # default budget: evidence and the one-block floor apply
        self.assertEqual((auto['sizing']['minutes'], auto['sizing']['floor_items']), (card_cost, 20))
        _, sort = self.run_cli('compose', '--mode', 'sort', '--deck', 'Theory::GRE-Vocab')
        self.assertEqual((sort['sizing']['minutes'], sort['sizing']['requested']), (card_cost, None))
        self.assertEqual(len(sort['bundles']), 3)  # all three new vocab cards: fewer than a block are plannable
        _, stated = self.run_cli('compose', '--mode', 'auto', '--minutes', '10')
        self.assertEqual((stated['sizing']['minutes'], stated['sizing']['floor_items']), (card_cost, 0))  # operator-stated: no floor
        self.assertEqual(len(stated['bundles']), 1)
        _, request = self.run_cli('compose', '--mode', 'request', '--anchor', 'MLE', '--slots', 'gre-quant', '--rounds', '3')
        self.assertEqual(request['sizing']['minutes'], card_cost)

    def test_default_budget_plan_gets_a_whole_block_when_enough_is_plannable(self):
        with self.case.db() as db:  # a pile of due cards, on the schedule the tests' vault does not have
            for i in range(60):
                db.execute("INSERT INTO srs_cards(card_id,doc_path,header_path,deck,modality,question,answer,content_hash,difficulty,stability,retrievability,"
                           "due_timestamp,last_review_timestamp,reps,lapses,state,created_at,updated_at,kind) VALUES(?,'30_Academic Operations/GRE/Vocab.md','','Theory::GRE-Vocab::Tier1','card',?,'A',?,5,3,0.5,?,?,2,0,2,0,0,'card')",
                           (f'due{i}', f'Q{i}', f'h{i}', self.base.NOW - 1000, self.base.NOW - 86400 * 5))
            db.commit()
        self.history(DEFAULT_PARAMS.cost('card'))
        _, plan = self.run_cli('compose', '--mode', 'auto')
        self.assertEqual(sum(len(b['slots']) for b in plan['bundles']), 20)
        self.assertEqual([k['items'] for k in plan['blocks']], [20])

    def test_exam_minutes_and_deadline_follow_the_evidence(self):
        evidence = 8 * DEFAULT_PARAMS.cost('card')  # 6.0 min (8 cards at 0.75 min)
        self.history(evidence)
        code, exam = self.run_cli('compose', '--mode', 'exam', '--pursuit', 'MSM', '--minutes', '20')
        self.assertEqual(code, 0, exam)
        self.assertEqual((exam['sizing']['minutes'], exam['deadline_ts']), (evidence, self.base.NOW + int(evidence * 60)))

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
