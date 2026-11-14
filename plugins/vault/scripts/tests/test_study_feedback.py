#!/usr/bin/env python3
"""tests/test_study_feedback.py —— Tests for study feedback engine."""

import os
import sys
import tempfile
import unittest
from pathlib import Path

tempfile.tempdir = "/tmp"

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
for _p in (SCRIPTS_DIR, SCRIPTS_DIR / "srs", SCRIPTS_DIR / "study"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from srs.db import SpacedRepetitionStore
from study.store import ensure_study_schema
from study.types import Bundle, SessionPlan, Slot, Verdict, Grade
from study.sessions import save_session, record_grade, override_grade, commit_session
from study.feedback import (
    Observation,
    Hypothesis,
    SuggestedExercise,
    FeedbackReport,
    generate_session_feedback,
    generate_card_feedback,
    generate_concept_feedback,
)


class TestStudyFeedback(unittest.TestCase):
    def test_feedback_never_initializes_schema(self):
        from unittest.mock import patch
        with patch.object(self.store, 'get_connection', side_effect=AssertionError('read used a writable store connection')):
            generate_session_feedback(self.store, 'sess_fb')

    def test_hard_correct_answer_is_not_a_mistake(self):
        record_grade(self.store, session_id='sess_fb', card_id='c1', grader='agent', rating=2,
                     verdict=Verdict(result='correct', hints_used=0, latency_s=30),
                     rationale='Correct but effortful', now_ts=1_000_100)
        commit_session(self.store, 'sess_fb', now_ts=1_000_200)
        report = generate_session_feedback(self.store, 'sess_fb')
        self.assertFalse(any('mistake' in observation.kind for observation in report.observations))

    def test_mismatched_review_card_is_not_evidence(self):
        grade_id = record_grade(self.store, session_id='sess_fb', card_id='c1', grader='self', rating=1, now_ts=1_000_100)
        commit_session(self.store, 'sess_fb', now_ts=1_000_200)
        with self.store.get_connection() as conn:
            conn.execute("UPDATE srs_reviews SET card_id = 'c2' WHERE review_id = (SELECT review_id FROM study_grades WHERE grade_id = ?)", (grade_id,))
            conn.commit()
        self.assertEqual(generate_session_feedback(self.store, 'sess_fb').total_committed_attempts, 0)

    def test_feedback_keeps_requested_nonprimary_concept(self):
        with self.store.get_connection() as connection:
            connection.execute("INSERT INTO study_item_concepts VALUES ('c1', '20_Concepts/Z Related.md', 'frontmatter')")
            connection.commit()
        record_grade(self.store, session_id='sess_fb', card_id='c1', grader='self', rating=1, now_ts=1_000_100)
        commit_session(self.store, 'sess_fb', now_ts=1_000_200)
        report = generate_concept_feedback(self.store, '20_Concepts/Z Related.md')
        self.assertTrue(all(observation.concept == '20_Concepts/Z Related.md' for observation in report.observations))

    def test_malformed_verdict_is_visible_not_a_diagnosis(self):
        record_grade(self.store, session_id='sess_fb', card_id='c1', grader='self', rating=1, now_ts=1_000_100)
        commit_session(self.store, 'sess_fb', now_ts=1_000_200)
        with self.store.get_connection() as connection:
            connection.execute("UPDATE study_grades SET verdict_json = '{broken'")
            connection.commit()
        report = generate_session_feedback(self.store, 'sess_fb')
        self.assertTrue(any('malformed' in limitation.lower() for limitation in report.limitations))


    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory(dir="/tmp")
        self.vault_root = Path(self.tmp_dir.name)
        self.db_path = self.vault_root / ".understory" / "srs.sqlite"
        self.store = SpacedRepetitionStore(db_path=self.db_path, vault_root=self.vault_root)
        ensure_study_schema(self.store)

        with self.store.get_connection() as conn:
            conn.execute("""
                INSERT INTO srs_cards (
                    card_id, doc_path, header_path, deck, modality, question, answer,
                    content_hash, difficulty, stability, retrievability, due_timestamp,
                    last_review_timestamp, reps, lapses, state, created_at, updated_at, kind
                ) VALUES
                ('c1', '20_Concepts/Rank Nullity.md', '', 'Theory::Linear-Algebra', 'card', 'Q1', 'A1', 'h1', 5.0, 0.0, 1.0, 1000, NULL, 0, 0, 0, 1000, 1000, 'card'),
                ('c2', '20_Concepts/Linear Maps.md', '', 'Theory::Linear-Algebra', 'card', 'Q2', 'A2', 'h2', 5.0, 0.0, 1.0, 1000, NULL, 0, 0, 0, 1000, 1000, 'card'),
                ('c3', '20_Concepts/Eigenvalues.md', '', 'Theory::Linear-Algebra', 'card', 'Q3', 'A3', 'h3', 5.0, 0.0, 1.0, 1000, NULL, 0, 0, 0, 1000, 1000, 'card'),
                ('c_nogap', 'notes/misc.md', '', 'General', 'card', 'Q4', 'A4', 'h4', 5.0, 0.0, 1.0, 1000, NULL, 0, 0, 0, 1000, 1000, 'card')
            """)
            conn.execute("""
                INSERT INTO study_item_concepts (card_id, concept_path, source) VALUES
                ('c1', '20_Concepts/Rank Nullity.md', 'frontmatter'),
                ('c2', '20_Concepts/Linear Maps.md', 'frontmatter'),
                ('c3', '20_Concepts/Linear Maps.md', 'frontmatter')
            """)
            conn.commit()

        self.plan = SessionPlan(
            session_id="sess_fb",
            mode="auto",
            created_ts=1_000_000,
            seed=42,
            budget_minutes=15.0,
            deadline_ts=None,
            bundles=(
                Bundle("b1", "single", (Slot("anchor", "c1"),), 1.0),
                Bundle("b2", "single", (Slot("anchor", "c2"),), 1.0),
                Bundle("b3", "single", (Slot("anchor", "c3"),), 1.0),
                Bundle("b4", "single", (Slot("anchor", "c_nogap"),), 1.0),
            ),
        )
        save_session(self.store, self.plan)

    def tearDown(self):
        self.store.close()
        self.tmp_dir.cleanup()

    def test_empty_history(self):
        report = generate_session_feedback(self.store, "sess_fb")
        self.assertEqual(report.total_committed_attempts, 0)
        self.assertEqual(len(report.observations), 0)
        self.assertEqual(len(report.hypotheses), 0)
        self.assertEqual(len(report.suggested_exercises), 0)
        self.assertTrue(any("No committed attempts" in lim for lim in report.limitations))

    def test_pending_and_superseded_attempts_ignored(self):
        # Record grade on c1
        g1 = record_grade(
            self.store,
            session_id="sess_fb",
            card_id="c1",
            grader="self",
            rating=1,
            now_ts=1_000_100,
        )
        # Override g1 before commit: g1 becomes superseded, new pending override created
        g1_override = override_grade(self.store, grade_id=g1, rating=3, note="re-evaluated", now_ts=1_000_200)

        # Commit only g1_override (keep session open)
        commit_session(self.store, "sess_fb", now_ts=1_000_300, end=False)

        # Record pending grade on c2 without committing
        g2 = record_grade(
            self.store,
            session_id="sess_fb",
            card_id="c2",
            grader="self",
            rating=1,
            now_ts=1_000_350,
        )

        report = generate_session_feedback(self.store, "sess_fb")
        # Only g1_override is committed! g1 is superseded, g2 is pending.
        self.assertEqual(report.total_committed_attempts, 1)
        for obs in report.observations:
            self.assertNotEqual(obs.grade_id, g1, "Superseded grade must not be included")
            self.assertNotEqual(obs.grade_id, g2, "Pending grade must not be included")
            self.assertEqual(obs.grade_id, g1_override)

    def test_repeated_mistakes_vs_one_off(self):
        # c2 and c3 both map to '20_Concepts/Linear Maps.md'
        # Record failures on both c2 and c3 -> repeated mistake on concept
        v_fail = Verdict(result="wrong", hints_used=0, latency_s=8.0, error_class="concept")
        record_grade(
            self.store,
            session_id="sess_fb",
            card_id="c2",
            grader="agent",
            rating=1,
            verdict=v_fail,
            rationale="wrong definition of linear map",
            now_ts=1_000_100,
        )
        record_grade(
            self.store,
            session_id="sess_fb",
            card_id="c3",
            grader="agent",
            rating=1,
            verdict=v_fail,
            rationale="confused image with kernel",
            now_ts=1_000_150,
        )
        # Record single isolated failure on c1 (maps to '20_Concepts/Rank Nullity.md')
        record_grade(
            self.store,
            session_id="sess_fb",
            card_id="c1",
            grader="agent",
            rating=2,
            verdict=Verdict(result="partial", hints_used=0, latency_s=4.0, error_class="execution", bug_type=2),
            rationale="arithmetic slip on dimension count",
            now_ts=1_000_200,
        )
        commit_session(self.store, "sess_fb", now_ts=1_000_300)

        report = generate_session_feedback(self.store, "sess_fb")
        self.assertEqual(report.total_committed_attempts, 3)

        repeated_obs = [o for o in report.observations if o.kind == "repeated_mistake"]
        one_off_obs = [o for o in report.observations if o.kind == "one_off_mistake"]

        self.assertTrue(len(repeated_obs) >= 1)
        self.assertEqual(repeated_obs[0].concept, "20_Concepts/Linear Maps.md")

        self.assertTrue(len(one_off_obs) >= 1)
        self.assertEqual(one_off_obs[0].concept, "20_Concepts/Rank Nullity.md")

        # Hypotheses separate repeated confusion from isolated slip
        hyp_summaries = [h.summary.lower() for h in report.hypotheses]
        self.assertTrue(any("repeated" in s or "systematic" in s or "linear maps" in s for s in hyp_summaries))

        # Suggested exercises reference valid grade_ids and review_ids
        for ex in report.suggested_exercises:
            self.assertTrue(len(ex.referenced_grade_ids) > 0)
            self.assertTrue(len(ex.referenced_review_ids) > 0)

    def test_hints_observation_and_exercise(self):
        v_hint = Verdict(result="correct", hints_used=2, latency_s=12.0)
        record_grade(
            self.store,
            session_id="sess_fb",
            card_id="c1",
            grader="agent",
            rating=3,
            verdict=v_hint,
            rationale="needed strike-2 hint before finding dim(V)",
            now_ts=1_000_100,
        )
        commit_session(self.store, "sess_fb", now_ts=1_000_200)

        report = generate_session_feedback(self.store, "sess_fb")
        hint_obs = [o for o in report.observations if o.kind == "hint_usage"]
        self.assertEqual(len(hint_obs), 1)
        self.assertEqual(hint_obs[0].details.get("hints_used"), 2)

        # Scaffolding hypothesis generated
        scaffold_hyp = [h for h in report.hypotheses if "scaffolding" in h.summary.lower() or "hint" in h.summary.lower()]
        self.assertEqual(len(scaffold_hyp), 1)

        # Suggested unprompted retrieval drill
        drill_ex = [e for e in report.suggested_exercises if "unprompted" in e.target_issue.lower() or "hint" in e.target_issue.lower()]
        self.assertEqual(len(drill_ex), 1)

    def test_absent_rubric_and_error_fields_not_diagnosed(self):
        # Grade without error_class, bug_type, or rubric
        record_grade(
            self.store,
            session_id="sess_fb",
            card_id="c1",
            grader="self",
            rating=1,
            verdict=Verdict(result="wrong", hints_used=0, latency_s=5.0, error_class=None, bug_type=None),
            rationale="",
            rubric="",
            now_ts=1_000_100,
        )
        commit_session(self.store, "sess_fb", now_ts=1_000_200)

        report = generate_session_feedback(self.store, "sess_fb")
        # Missing labels must not be diagnosed as concept or execution error
        for h in report.hypotheses:
            self.assertNotIn("concept bug", h.summary.lower())
            self.assertNotIn("execution bug", h.summary.lower())

        self.assertTrue(any("unlabeled" in lim.lower() or "missing error" in lim.lower() for lim in report.limitations))

    def test_source_gaps(self):
        # c_nogap has no concept links in study_item_concepts
        record_grade(
            self.store,
            session_id="sess_fb",
            card_id="c_nogap",
            grader="self",
            rating=3,
            now_ts=1_000_100,
        )
        commit_session(self.store, "sess_fb", now_ts=1_000_200)

        report = generate_session_feedback(self.store, "sess_fb")
        self.assertEqual(report.total_committed_attempts, 1)
        obs = report.observations[0]
        self.assertIsNone(obs.concept)
        self.assertTrue(any("c_nogap" in lim and "concept" in lim for lim in report.limitations))

    def test_concept_and_card_feedback(self):
        v = Verdict(result="wrong", hints_used=0, latency_s=4.0, error_class="concept")
        record_grade(
            self.store,
            session_id="sess_fb",
            card_id="c1",
            grader="agent",
            rating=1,
            verdict=v,
            rationale="forgot dimension formula",
            now_ts=1_000_100,
        )
        commit_session(self.store, "sess_fb", now_ts=1_000_200)

        card_report = generate_card_feedback(self.store, "c1")
        self.assertEqual(card_report.total_committed_attempts, 1)
        self.assertEqual(card_report.observations[0].card_id, "c1")

        concept_report = generate_concept_feedback(self.store, "20_Concepts/Rank Nullity.md")
        self.assertEqual(concept_report.total_committed_attempts, 1)
        self.assertEqual(concept_report.observations[0].concept, "20_Concepts/Rank Nullity.md")

    def test_read_only_invariance(self):
        record_grade(
            self.store,
            session_id="sess_fb",
            card_id="c1",
            grader="self",
            rating=3,
            now_ts=1_000_100,
        )
        commit_session(self.store, "sess_fb", now_ts=1_000_200)

        def get_db_counts():
            with self.store.get_connection() as conn:
                grades = conn.execute("SELECT COUNT(*) FROM study_grades").fetchone()[0]
                reviews = conn.execute("SELECT COUNT(*) FROM srs_reviews").fetchone()[0]
                cards = conn.execute("SELECT COUNT(*) FROM srs_cards").fetchone()[0]
                sessions = conn.execute("SELECT COUNT(*) FROM study_sessions").fetchone()[0]
                return (grades, reviews, cards, sessions)

        before = get_db_counts()
        generate_session_feedback(self.store, "sess_fb")
        generate_card_feedback(self.store, "c1")
        generate_concept_feedback(self.store, "20_Concepts/Rank Nullity.md")
        after = get_db_counts()

        self.assertEqual(before, after, "Feedback generation must be strictly read-only")


if __name__ == "__main__":
    unittest.main()
