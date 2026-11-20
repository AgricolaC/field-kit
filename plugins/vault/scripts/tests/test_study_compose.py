#!/usr/bin/env python3
"""test_study_compose.py —— Unit tests for session composition.

Tests auto, request, exam, and sort session composition, meaning-group
parsing, vocab extraction, slot matching, and deterministic tie-breaking.
Consumes only study.types and study.params.
"""

import hashlib
import sys
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from study.params import DEFAULT_PARAMS, StudyParams
from study.types import Bundle, Item, ScoreTerm, ScoredItem, SessionPlan, Slot

try:
    import study.compose as compose
except ImportError:
    compose = None


def owner_params():
    """The GRE slots as the owner's vault loads them: migrated into vault_config.json."""
    import tempfile
    import vault_config
    with tempfile.TemporaryDirectory() as vault:
        vault_config.migrate_owner_defaults(vault, dry_run=False)
        return vault_config.study_params(vault_config.load(vault), DEFAULT_PARAMS)


OWNER_PARAMS = owner_params()


def make_item(
    card_id: str,
    kind: str = "card",
    doc_path: str = "30_Academic Operations/GRE/Vocab.md",
    deck: str = "Theory::GRE-Vocab::Tier1",
    question: str = "Define GRE vocabulary word: **abound**",
    state: int = 0,
    stability: float = 0.0,
    difficulty: float = 5.0,
    last_review_ts: int = None,
    due_ts: int = 1_000_000,
    reps: int = 0,
    lapses: int = 0,
    concepts: tuple = (),
) -> Item:
    return Item(
        card_id=card_id,
        kind=kind,
        doc_path=doc_path,
        deck=deck,
        question=question,
        state=state,
        stability=stability,
        difficulty=difficulty,
        last_review_ts=last_review_ts,
        due_ts=due_ts,
        reps=reps,
        lapses=lapses,
        concepts=concepts,
    )


def make_scored(
    item: Item,
    score: float = 1.0,
    recall_now: float = 0.5,
    cost_minutes: float = None,
) -> ScoredItem:
    if cost_minutes is None:
        cost_minutes = DEFAULT_PARAMS.cost(item.kind)
    return ScoredItem(
        item=item,
        score=score,
        cost_minutes=cost_minutes,
        recall_now=recall_now,
        terms=(),
    )


class TestVocabWord(unittest.TestCase):
    def test_vocab_word_extraction(self):
        self.assertIsNotNone(compose, "study.compose module not implemented")
        self.assertEqual(
            compose.vocab_word("Define GRE vocabulary word: **abound**"),
            "abound",
        )
        self.assertEqual(
            compose.vocab_word("Define GRE vocabulary word: ** Laud **"),
            "laud",
        )
        self.assertIsNone(compose.vocab_word("Question without bold words"))
        self.assertIsNone(compose.vocab_word("Empty bold: ****"))


class TestMeaningGroups(unittest.TestCase):
    def test_parse_meaning_groups(self):
        self.assertIsNotNone(compose, "study.compose module not implemented")
        md = """---
type: resource
tags: [gre, vocab]
---
Lines before heading are ignored.
- ignore, me

## praise
- [[laud]], **extol**
acclaim, commend

## abundance
* teem, swarm
- abound

## duplicate_test
- laud, teem, copious
"""
        groups = compose.parse_meaning_groups(md)
        self.assertEqual(groups["laud"], "praise")
        self.assertEqual(groups["extol"], "praise")
        self.assertEqual(groups["acclaim"], "praise")
        self.assertEqual(groups["commend"], "praise")
        self.assertEqual(groups["teem"], "abundance")
        self.assertEqual(groups["swarm"], "abundance")
        self.assertEqual(groups["abound"], "abundance")
        # First label wins on duplicates
        self.assertEqual(groups["laud"], "praise")
        self.assertEqual(groups["teem"], "abundance")
        self.assertEqual(groups["copious"], "duplicate_test")
        self.assertNotIn("ignore", groups)


class TestMatchesSlot(unittest.TestCase):
    def test_matches_slot(self):
        self.assertIsNotNone(compose, "study.compose module not implemented")
        v_item = make_item("c1", kind="card", deck="Theory::GRE-Vocab::Tier1")
        q_item = make_item("c2", kind="card", deck="Theory::GRE-Quant::Invariants", question="x^2 = 9")
        c_item = make_item("c3", kind="concept", doc_path="20_Concepts/Statistics/MLE.md", deck="Concept::Statistics", question="Maximum Likelihood Estimation")
        p_item = make_item("c4", kind="problem", doc_path="30_Academic Operations/MSM/Exam.md", deck="Problem::MSM", question="Derive MLE")

        self.assertTrue(compose.matches_slot(v_item, "gre-vocab", params=OWNER_PARAMS))
        self.assertTrue(compose.matches_slot(v_item, "gre-verbal", params=OWNER_PARAMS))
        self.assertFalse(compose.matches_slot(q_item, "gre-vocab", params=OWNER_PARAMS))
        self.assertTrue(compose.matches_slot(q_item, "gre-quant", params=OWNER_PARAMS))
        self.assertTrue(compose.matches_slot(c_item, "concept"))
        self.assertFalse(compose.matches_slot(c_item, "problem"))
        self.assertTrue(compose.matches_slot(p_item, "problem"))

        # ScoredItem input also works
        scored_v = make_scored(v_item)
        self.assertTrue(compose.matches_slot(scored_v, "gre-vocab", params=OWNER_PARAMS))

        # pursuit scope
        scopes = {"pursuit:gre": {"c1", "c2"}}
        self.assertTrue(compose.matches_slot(v_item, "pursuit:gre", scopes=scopes))
        self.assertFalse(compose.matches_slot(c_item, "pursuit:gre", scopes=scopes))
        self.assertFalse(compose.matches_slot(v_item, "pursuit:unknown", scopes=scopes))

        # unknown slot raises ValueError
        with self.assertRaises(ValueError):
            compose.matches_slot(v_item, "nonexistent-slot")


class TestComposeAuto(unittest.TestCase):
    def test_compose_auto_determinism_and_budget(self):
        self.assertIsNotNone(compose, "study.compose module not implemented")
        items = [
            make_scored(make_item(f"v{i}", deck="Theory::GRE-Vocab::Tier1", question=f"word **w{i}**"), score=10.0 - i)
            for i in range(20)
        ]
        budget = 4 * DEFAULT_PARAMS.cost("card")  # 4 cards fit at 0.75 min/card (3.0 min)
        plan1 = compose.compose_auto(items, budget_minutes=budget, now_ts=1000, seed=42)
        plan2 = compose.compose_auto(items, budget_minutes=budget, now_ts=1000, seed=42)
        self.assertEqual(plan1, plan2)
        self.assertEqual(plan1.session_id, plan2.session_id)
        self.assertLessEqual(sum(b.est_minutes for b in plan1.bundles), budget)
        self.assertEqual(len(plan1.card_ids()), 4)

    def test_compose_auto_takes_a_strict_prefix_and_stops_at_the_first_misfit(self):
        self.assertIsNotNone(compose, "study.compose module not implemented")
        # Budget 3.25 min. c1 (concept, 3.0) fits; c2 (3.0) does not. The card behind it
        # is lower in the order, so it is dropped with the rest of the tail rather than
        # jumping ahead of c2.
        c1 = make_scored(make_item("c1", kind="concept", question="Concept 1"), score=10.0)
        c2 = make_scored(make_item("c2", kind="concept", question="Concept 2"), score=9.0)
        card1 = make_scored(make_item("card1", kind="card", question="Define **card1**"), score=8.0)

        plan = compose.compose_auto([c1, c2, card1], budget_minutes=3.25, now_ts=1000, seed=1)
        self.assertEqual(plan.card_ids(), ("c1",))

    def test_compose_auto_non_positive_excluded(self):
        self.assertIsNotNone(compose, "study.compose module not implemented")
        items = [
            make_scored(make_item("pos", question="**pos**"), score=1.5),
            make_scored(make_item("zero", question="**zero**"), score=0.0),
            make_scored(make_item("neg", question="**neg**"), score=-1.0),
        ]
        plan = compose.compose_auto(items, budget_minutes=10.0, now_ts=1000, seed=1)
        self.assertEqual(plan.card_ids(), ("pos",))

    def test_compose_auto_new_card_caps_and_new_today(self):
        self.assertIsNotNone(compose, "study.compose module not implemented")
        concepts = [
            make_scored(
                make_item(f"c{i}", kind="concept", doc_path=f"20_Concepts/Concept{i}.md", state=0),
                score=10.0 - i,
            )
            for i in range(10)
        ]
        params = DEFAULT_PARAMS
        plan = compose.compose_auto(concepts, budget_minutes=100.0, now_ts=1000, seed=1, params=params)
        # Capped at default 5
        self.assertEqual(len(plan.card_ids()), 5)

        # With new_today offset
        plan_offset = compose.compose_auto(
            concepts, budget_minutes=100.0, now_ts=1000, seed=1, params=params, new_today={"concept": 3}
        )
        self.assertEqual(len(plan_offset.card_ids()), 2)

    def test_compose_auto_groups_and_round_robin_streams(self):
        self.assertIsNotNone(compose, "study.compose module not implemented")
        vocab_items = [
            make_scored(make_item("v1", deck="Theory::GRE-Vocab::Tier1", question="Word: **laud**"), score=10.0),
            make_scored(make_item("v2", deck="Theory::GRE-Vocab::Tier1", question="Word: **extol**"), score=9.0),
            make_scored(make_item("v3", deck="Theory::GRE-Vocab::Tier1", question="Word: **abound**"), score=8.0),
            make_scored(make_item("v4", deck="Theory::GRE-Vocab::Tier1", question="Word: **teem**"), score=7.0),
        ]
        quant_items = [
            make_scored(make_item("q1", deck="Theory::GRE-Quant::Invariants", question="Quant 1"), score=9.5),
            make_scored(make_item("q2", deck="Theory::GRE-Quant::Invariants", question="Quant 2"), score=6.0),
        ]
        groups = {
            "laud": "praise",
            "extol": "praise",
            "abound": "abundance",
            "teem": "abundance",
        }
        all_scored = vocab_items + quant_items
        plan = compose.compose_auto(all_scored, budget_minutes=10.0, now_ts=1000, seed=7, groups=groups)
        
        praise_bundle = next((b for b in plan.bundles if b.label == "praise"), None)
        self.assertIsNotNone(praise_bundle)
        self.assertEqual(praise_bundle.kind, "group")
        self.assertEqual(set(s.card_id for s in praise_bundle.slots), {"v1", "v2"})
        for s in praise_bundle.slots:
            self.assertEqual(s.role, "member")

        quant_bundles = [b for b in plan.bundles if b.slots[0].card_id in {"q1", "q2"}]
        self.assertTrue(all(b.kind == "single" and b.slots[0].role == "anchor" for b in quant_bundles))

        self.assertEqual(len(plan.bundles), 4)
        decks = [plan.scored[b.slots[0].card_id].item.deck for b in plan.bundles]
        self.assertEqual(decks, [
            "Theory::GRE-Vocab::Tier1",
            "Theory::GRE-Quant::Invariants",
            "Theory::GRE-Vocab::Tier1",
            "Theory::GRE-Quant::Invariants",
        ])

    def test_compose_auto_group_max_size_chunking(self):
        self.assertIsNotNone(compose, "study.compose module not implemented")
        # 8 vocab cards in the same group with group_max_size = 6
        items = [
            make_scored(make_item(f"v{i}", deck="Theory::GRE-Vocab::Tier1", question=f"Word: **word{i}**"), score=20.0 - i)
            for i in range(8)
        ]
        groups = {f"word{i}": "supergroup" for i in range(8)}
        plan = compose.compose_auto(items, budget_minutes=10.0, now_ts=1000, seed=1, groups=groups)
        group_bundles = [b for b in plan.bundles if b.label == "supergroup"]
        self.assertEqual(len(group_bundles), 2)
        self.assertEqual(len(group_bundles[0].slots), 6)
        self.assertEqual(len(group_bundles[1].slots), 2)


class TestComposeRequest(unittest.TestCase):
    def test_compose_request_nested_and_short_slot(self):
        self.assertIsNotNone(compose, "study.compose module not implemented")
        anchor = make_scored(make_item("anchor1", kind="concept", question="Anchor Concept"), score=5.0)
        q1 = make_scored(make_item("q1", deck="Theory::GRE-Quant::Invariants", question="Quant 1"), score=8.0)
        q2 = make_scored(make_item("q2", deck="Theory::GRE-Quant::Invariants", question="Quant 2"), score=7.0)
        v1 = make_scored(make_item("v1", deck="Theory::GRE-Vocab::Tier1", question="Define **word1**"), score=9.0)

        scored = [anchor, q1, q2, v1]
        plan = compose.compose_request(
            scored=scored,
            anchor_id="anchor1",
            slot_names=["gre-quant", "gre-verbal"],
            per_slot=1,
            rounds=2,
            now_ts=1000,
            seed=42,
            params=OWNER_PARAMS,
        )
        self.assertEqual(plan.mode, "request")
        self.assertEqual(len(plan.bundles), 2)
        b1, b2 = plan.bundles
        self.assertEqual(b1.kind, "nested")
        self.assertEqual(b2.kind, "nested")
        self.assertEqual(b1.slots[0].card_id, "anchor1")
        self.assertEqual(b2.slots[0].card_id, "anchor1")
        self.assertEqual(b1.slots[0].role, "anchor")

        b1_cids = [s.card_id for s in b1.slots[1:]]
        self.assertEqual(b1_cids, ["q1", "v1"])

        b2_roles = [s.role for s in b2.slots]
        self.assertIn("gre-quant", b2_roles)
        self.assertTrue(any("slot gre-verbal: only 0 of 1 items available" in n for n in plan.notes))

        # Unknown anchor raises ValueError
        with self.assertRaises(ValueError):
            compose.compose_request(scored, "nonexistent_anchor", ["gre-quant"], 1, 1, 1000, 42, params=OWNER_PARAMS)

    def test_compose_request_fill_same_meaning_group_first(self):
        self.assertIsNotNone(compose, "study.compose module not implemented")
        anchor = make_scored(make_item("anchor", kind="concept"), score=1.0)
        # 5 vocab cards
        # v1: score 10.0, word 'laud', group 'praise'
        # v2: score 9.0, word 'copious', group 'abundance'
        # v3: score 8.0, word 'extol', group 'praise'
        # v4: score 7.0, word 'acclaim', group 'praise'
        # v5: score 6.0, word 'plenty', group 'abundance'
        v1 = make_scored(make_item("v1", question="Define **laud**"), score=10.0)
        v2 = make_scored(make_item("v2", question="Define **copious**"), score=9.0)
        v3 = make_scored(make_item("v3", question="Define **extol**"), score=8.0)
        v4 = make_scored(make_item("v4", question="Define **acclaim**"), score=7.0)
        v5 = make_scored(make_item("v5", question="Define **plenty**"), score=6.0)

        groups = {
            "laud": "praise",
            "copious": "abundance",
            "extol": "praise",
            "acclaim": "praise",
            "plenty": "abundance",
        }
        scored = [anchor, v1, v2, v3, v4, v5]
        # Request 1 round with per_slot=3 for 'gre-vocab'
        plan = compose.compose_request(
            scored=scored,
            anchor_id="anchor",
            slot_names=["gre-vocab"],
            per_slot=3,
            rounds=1,
            now_ts=1000,
            seed=42,
            params=OWNER_PARAMS,
            groups=groups,
        )
        b = plan.bundles[0]
        picked_cids = [s.card_id for s in b.slots if s.role == "gre-vocab"]
        # Pick 1 is v1 (score 10, praise). Picks 2 and 3 should fill from 'praise' first: v3 and v4,
        # despite v2 having higher score (9.0 > 8.0).
        self.assertEqual(picked_cids, ["v1", "v3", "v4"])


class TestComposeExam(unittest.TestCase):
    def test_compose_exam(self):
        self.assertIsNotNone(compose, "study.compose module not implemented")
        c1_item1 = make_scored(
            make_item("c1_1", concepts=("20_Concepts/StratumA.md",)),
            recall_now=0.2,
        )
        c1_item2 = make_scored(
            make_item("c1_2", concepts=("20_Concepts/StratumA.md",)),
            recall_now=0.8,
        )
        c2_item1 = make_scored(
            make_item("c2_1", concepts=("20_Concepts/StratumB.md",)),
            recall_now=0.4,
        )
        suspended_item = make_scored(
            make_item("c2_susp", state=-1, concepts=("20_Concepts/StratumB.md",)),
            recall_now=0.1,
        )
        out_of_scope = make_scored(
            make_item("out", concepts=("20_Concepts/StratumC.md",)),
            recall_now=0.05,
        )
        all_scored = [c1_item1, c1_item2, c2_item1, suspended_item, out_of_scope]
        scope_ids = {"c1_1", "c1_2", "c2_1", "c2_susp"}

        plan = compose.compose_exam(all_scored, scope_ids, minutes=20.0, now_ts=1000, seed=123)
        self.assertEqual(plan.mode, "exam")
        self.assertEqual(plan.deadline_ts, 1000 + 1200)
        cids = plan.card_ids()
        self.assertNotIn("c2_susp", cids)
        self.assertNotIn("out", cids)
        self.assertEqual(cids, ("c1_1", "c2_1", "c1_2"))
        self.assertTrue(all(b.kind == "single" for b in plan.bundles))

    def test_compose_exam_stratum_fallback_to_doc_path(self):
        self.assertIsNotNone(compose, "study.compose module not implemented")
        # Without concepts, stratum falls back to doc_path
        item1 = make_scored(make_item("i1", doc_path="20_Concepts/Note1.md", concepts=()), recall_now=0.3)
        item2 = make_scored(make_item("i2", doc_path="20_Concepts/Note2.md", concepts=()), recall_now=0.1)
        plan = compose.compose_exam([item1, item2], scope_ids={"i1", "i2"}, minutes=10.0, now_ts=1000, seed=1)
        # Note2 has lower recall (0.1 < 0.3) so stratum Note2 is first
        self.assertEqual(plan.card_ids(), ("i2", "i1"))


class TestComposeSort(unittest.TestCase):
    def test_compose_sort(self):
        self.assertIsNotNone(compose, "study.compose module not implemented")
        items = [
            make_item("v1", deck="Theory::GRE-Vocab::Tier1", state=0),
            make_item("v2", deck="Theory::GRE-Vocab::Tier1", state=0),
            make_item("v3", deck="Theory::GRE-Vocab::Tier2", state=0),
            make_item("v_rev", deck="Theory::GRE-Vocab::Tier1", state=1),
            make_item("q1", deck="Theory::GRE-Quant::Invariants", state=0),
        ]
        plan = compose.compose_sort(items, deck_prefix="Theory::GRE-Vocab", limit=2, now_ts=5000, seed=99)
        self.assertEqual(plan.mode, "sort")
        self.assertEqual(len(plan.bundles), 2)
        self.assertEqual(plan.scored, {})
        self.assertTrue(all(b.kind == "single" for b in plan.bundles))
        cids = plan.card_ids()
        self.assertTrue(all(cid in {"v1", "v2", "v3"} for cid in cids))

    def test_compose_sort_unlimited(self):
        self.assertIsNotNone(compose, "study.compose module not implemented")
        items = [
            make_item("v1", deck="Theory::GRE-Vocab::Tier1", state=0),
            make_item("v2", deck="Theory::GRE-Vocab::Tier1", state=0),
        ]
        plan = compose.compose_sort(items, deck_prefix="Theory::GRE-Vocab", limit=None, now_ts=5000, seed=99)
        self.assertEqual(len(plan.card_ids()), 2)


class TestLoveSectorReserve(unittest.TestCase):
    """ADR 0026: auto plans reserve a share of the budget for the love sector."""

    def build(self):
        due = [make_scored(make_item(f"d{i:03d}", state=2, reps=2, last_review_ts=1, due_ts=10), recall_now=0.1 + i / 1000)
               for i in range(200)]
        love = [make_scored(make_item(f"l{i}", kind="concept", deck="Concept::Game Design", question=f"L{i}", state=0),
                            score=0.01)
                for i in range(6)]
        return due + love, {"love": frozenset(s.item.card_id for s in love)}

    def test_love_items_get_their_share_though_value_order_would_starve_them(self):
        items, sectors = self.build()
        plan = compose.compose_auto(items, 40.0, 1000, 0, sectors=sectors)
        love = [c for c in plan.card_ids() if c.startswith("l")]
        self.assertEqual(len(love), 2)  # 15% of 40 min = 6 min = 2 love concepts at 3 min
        self.assertLessEqual(sum(b.est_minutes for b in plan.bundles), 40.0 + 1e-9)

    def test_reserved_love_items_come_before_other_new_items_but_after_due_review(self):
        items, sectors = self.build()
        other_new = [make_scored(make_item(f"n{i}", state=0, question=f"Define **n{i}**"), score=5.0) for i in range(30)]
        # 200 due cards take 150 min at 0.75/card; budget 180 leaves room for reserved love + other_new
        plan = compose.compose_auto(items + other_new, 180.0, 1000, 0, sectors=sectors)
        ids = list(plan.card_ids())
        love_at = [ids.index(c) for c in ids if c.startswith("l")]
        last_due = max(i for i, c in enumerate(ids) if c.startswith("d"))
        first_new = min(i for i, c in enumerate(ids) if c.startswith("n"))
        self.assertTrue(all(last_due < i < first_new for i in love_at), (love_at, last_due, first_new))

    def test_no_love_items_means_the_share_is_released(self):
        items, _ = self.build()
        budget = 60 * DEFAULT_PARAMS.cost("card")  # 45.0 min: exact multiple of card cost
        plan = compose.compose_auto(items, budget, 1000, 0, sectors={})
        self.assertAlmostEqual(sum(b.est_minutes for b in plan.bundles), budget)


class TestPlanFloor(unittest.TestCase):
    def test_floor_items_extends_a_plan_that_the_minutes_would_cut_short(self):
        items = [make_scored(make_item(f"d{i:03d}", state=2, reps=2, last_review_ts=1, due_ts=10), recall_now=i / 1000) for i in range(70)]
        budget = 8 * DEFAULT_PARAMS.cost("card")  # 6.0 min: cuts the 70-item list to 8 cards
        short = compose.compose_auto(items, budget, 1000, 0)
        floored = compose.compose_auto(items, budget, 1000, 0, floor_items=20)
        self.assertEqual((len(short.card_ids()), len(floored.card_ids())), (8, 20))
        self.assertEqual(floored.card_ids()[:8], short.card_ids())  # a longer prefix of the same order

    def test_floor_is_bounded_by_what_is_plannable(self):
        items = [make_scored(make_item(f"d{i}", state=2, reps=2, last_review_ts=1, due_ts=10)) for i in range(5)]
        self.assertEqual(len(compose.compose_auto(items, 0.25, 1000, 0, floor_items=20).card_ids()), 5)

    def test_sort_and_request_fit_honour_the_floor(self):
        cards = [make_item(f"w{i}", question=f"Define **w{i}**") for i in range(100)]
        sort = compose.compose_sort(cards, "Theory::GRE-Vocab", None, 1000, 1, minutes=1.0, floor_items=20)
        self.assertEqual(len(sort.bundles), 20)

    def test_fit_to_minutes_keeps_a_floor_for_stated_free_plans_and_none_when_the_operator_stated_a_budget(self):
        bundles = tuple(Bundle(bundle_id=f"b{i:02d}", kind="nested", slots=(Slot("anchor", f"a{i}"), Slot("x", f"x{i}")), est_minutes=1.0)
                        for i in range(30))
        plan = SessionPlan("s", "request", 1000, 1, 30.0, None, bundles)
        floored = compose.fit_to_minutes(plan, 3.0, sizing={"floor_items": 20})
        stated = compose.fit_to_minutes(plan, 3.0, sizing={"floor_items": 0})
        self.assertEqual((len(floored.bundles), len(stated.bundles)), (10, 3))  # 10 bundles x 2 items = one block


if __name__ == "__main__":
    unittest.main()
