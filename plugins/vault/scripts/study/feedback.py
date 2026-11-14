"""study/feedback.py —— Read-only performance analysis grounded in committed grades."""

from __future__ import annotations

import dataclasses
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from srs.db import SpacedRepetitionStore
from study.types import Grade, Verdict


@dataclass(frozen=True)
class Observation:
    """An empirical fact directly observed in committed study grades and reviews."""
    kind: str                   # 'repeated_mistake', 'one_off_mistake', 'hint_usage', 'unclassified_error', 'successful_recall'
    summary: str
    card_id: Optional[str]
    grade_id: Optional[int]
    review_id: Optional[int]
    concept: Optional[str]
    details: Dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Hypothesis:
    """A tentative explanation grounded strictly in observed patterns, not counts."""
    summary: str
    concept: Optional[str]
    card_id: Optional[str]
    grade_ids: Tuple[int, ...]
    review_ids: Tuple[int, ...]
    basis: str
    confidence: Optional[float] = None


@dataclass(frozen=True)
class SuggestedExercise:
    """Targeted remedial or maintenance exercise tied to observed attempts."""
    exercise_type: str          # 'concept_drill', 'targeted_review', 'unprompted_retrieval', etc.
    concept: Optional[str]
    card_id: Optional[str]
    rationale: str
    target_issue: str
    referenced_grade_ids: Tuple[int, ...]
    referenced_review_ids: Tuple[int, ...]


@dataclass(frozen=True)
class FeedbackReport:
    """Structured synthesis separating observations, hypotheses, and exercises."""
    total_committed_attempts: int
    observations: Tuple[Observation, ...]
    hypotheses: Tuple[Hypothesis, ...]
    suggested_exercises: Tuple[SuggestedExercise, ...]
    limitations: Tuple[str, ...]
    session_id: Optional[str] = None
    card_id: Optional[str] = None
    concept_path: Optional[str] = None


def _load_concept_map(conn) -> Dict[str, List[str]]:
    rows = conn.execute(
        "SELECT card_id, concept_path FROM study_item_concepts ORDER BY card_id, concept_path"
    ).fetchall()
    concept_map: Dict[str, List[str]] = {}
    for row in rows:
        concept_map.setdefault(row['card_id'], []).append(row['concept_path'])
    return concept_map


def _fetch_committed_grades_and_reviews(
    store: SpacedRepetitionStore,
    session_id: Optional[str] = None,
    card_id: Optional[str] = None,
    concept_path: Optional[str] = None,
) -> Tuple[List[Dict[str, Any]], Dict[str, List[str]]]:
    conditions = ["g.status = 'committed'", "g.review_id IS NOT NULL",
                  'r.card_id = g.card_id', 'r.rating = g.rating',
                  "(SELECT COUNT(*) FROM study_grades other WHERE other.review_id = g.review_id AND other.status = 'committed') = 1"]
    params: List[Any] = []

    if session_id is not None:
        conditions.append("g.session_id = ?")
        params.append(session_id)

    if card_id is not None:
        conditions.append("g.card_id = ?")
        params.append(card_id)

    if concept_path is not None:
        conditions.append('''(EXISTS (SELECT 1 FROM study_item_concepts mapping
                             WHERE mapping.card_id = g.card_id AND mapping.concept_path = ?)
                             OR EXISTS (SELECT 1 FROM srs_cards item
                             WHERE item.card_id = g.card_id AND item.doc_path = ?))''')
        params.extend([concept_path, concept_path])

    query = f"""
        SELECT g.grade_id, g.session_id, g.card_id, g.grader, g.rating,
               g.verdict_json, g.rationale, g.rubric, g.confidence,
               g.latency_ms, g.status, g.review_id, g.created_ts,
               r.rating as rev_rating, r.elapsed_days, r.scheduled_days,
               r.new_stability, r.new_difficulty, r.review_latency_ms
        FROM study_grades g
        JOIN srs_reviews r ON g.review_id = r.review_id
        WHERE {" AND ".join(conditions)}
        ORDER BY g.created_ts ASC, g.grade_id ASC
    """

    database = Path(getattr(store, 'db_path', store)).resolve()
    with closing(sqlite3.connect(database.as_uri() + '?mode=ro', uri=True)) as conn:
        conn.row_factory = sqlite3.Row
        conn.execute('PRAGMA query_only=ON')
        conn.execute('BEGIN')
        concept_map = _load_concept_map(conn)
        rows = conn.execute(query, params).fetchall()
        return [dict(r) for r in rows], concept_map


def _synthesize_feedback(
    rows: List[Dict[str, Any]],
    concept_map: Dict[str, List[str]],
    session_id: Optional[str] = None,
    card_id: Optional[str] = None,
    concept_path: Optional[str] = None,
) -> FeedbackReport:
    total = len(rows)
    limitations: List[str] = ['Only committed, unique, card/rating-matched grade-review associations are included; pending, dangling or inconsistent associations and direct reviews without grades are excluded.',
                               'Concept mappings describe current stored references, not validated source content or historical attribution. Counts do not establish mastery or a causal diagnosis.']

    if total == 0:
        limitations.append("No committed attempts found; no performance claims can be evaluated.")
        return FeedbackReport(
            total_committed_attempts=0,
            observations=(),
            hypotheses=(),
            suggested_exercises=(),
            limitations=tuple(limitations),
            session_id=session_id,
            card_id=card_id,
            concept_path=concept_path,
        )

    if total < 5:
        limitations.append(f"Small sample size: {total} committed attempt(s) observed. Patterns are provisional.")

    observations: List[Observation] = []
    hypotheses: List[Hypothesis] = []
    exercises: List[SuggestedExercise] = []

    # Track source gaps and unclassified errors
    unmapped_cards: Set[str] = set()
    unclassified_count = 0

    # Group attempts by concept (or card if no concept)
    # key -> list of rows
    concept_attempts: Dict[str, List[Dict[str, Any]]] = {}
    card_attempts: Dict[str, List[Dict[str, Any]]] = {}

    for r in rows:
        cid = r["card_id"]
        gid = r["grade_id"]
        revid = r["review_id"]
        rating = r["rating"]

        verdict: Optional[Verdict] = None
        if r.get("verdict_json"):
            try:
                verdict = Verdict(**json.loads(r['verdict_json']))
                if (verdict.result not in ('correct', 'partial', 'wrong')
                        or type(verdict.hints_used) is not int or not 0 <= verdict.hints_used <= 3
                        or not isinstance(verdict.latency_s, (int, float))
                        or (verdict.error_class is not None and not isinstance(verdict.error_class, str))
                        or (verdict.bug_type is not None and (type(verdict.bug_type) is not int or not 1 <= verdict.bug_type <= 5))):
                    raise ValueError('Invalid verdict fields')
            except (ValueError, TypeError):
                limitations.append(f'Malformed verdict for grade {gid}; only its recorded rating is available.')
                r['verdict_json'] = None
                verdict = None

        if verdict and verdict.result == 'correct' and rating == 1:
            limitations.append(f'Contradictory correct verdict and Again rating for grade {gid}; not successful recall evidence.')
            observations.append(Observation(kind='contradictory_assessment', summary='Correct verdict conflicts with recorded Again rating',
                                            card_id=cid, grade_id=gid, review_id=revid, concept=None,
                                            details={'rating': rating, 'verdict_result': verdict.result}))
            r['verdict_json'] = None
            verdict = None

        cpaths = concept_map.get(cid, [])
        primary_concept = concept_path if concept_path in cpaths else cpaths[0] if len(cpaths) == 1 else None

        if primary_concept is None:
            unmapped_cards.add(cid)

        c_key = primary_concept if primary_concept else f"card:{cid}"
        concept_attempts.setdefault(c_key, []).append(r)
        card_attempts.setdefault(cid, []).append(r)

        # Check for hints
        if verdict is not None and verdict.hints_used > 0:
            observations.append(
                Observation(
                    kind="hint_usage",
                    summary=f"Required {verdict.hints_used} hint(s) on {primary_concept or cid}",
                    card_id=cid,
                    grade_id=gid,
                    review_id=revid,
                    concept=primary_concept,
                    details={"hints_used": verdict.hints_used, "latency_s": verdict.latency_s},
                )
            )
            hypotheses.append(
                Hypothesis(
                    summary=f"Hint use on {primary_concept or cid} may warrant an unprompted retry; dependency is not established",
                    concept=primary_concept,
                    card_id=cid,
                    grade_ids=(gid,),
                    review_ids=(revid,),
                    basis=f"Attempt required {verdict.hints_used} hints",
                )
            )
            exercises.append(
                SuggestedExercise(
                    exercise_type="unprompted_retrieval",
                    concept=primary_concept,
                    card_id=cid,
                    rationale=f"Address hint scaffolding by practicing independent retrieval without prompts for {primary_concept or cid}",
                    target_issue="Hint scaffolding dependency; build unprompted cue independence",
                    referenced_grade_ids=(gid,),
                    referenced_review_ids=(revid,),
                )
            )

        # Check for error fields absence
        is_error = (verdict.result in ('wrong', 'partial')) if verdict else rating == 1
        if is_error:
            has_error_class = verdict is not None and verdict.error_class is not None
            has_bug_type = verdict is not None and verdict.bug_type is not None
            has_rubric = bool(r.get("rubric"))

            if not has_error_class and not has_bug_type and not has_rubric:
                unclassified_count += 1
                observations.append(
                    Observation(
                        kind="unclassified_error",
                        summary=f"Unclassified error on {primary_concept or cid} (rating={rating}, absent error_class/bug_type/rubric)",
                        card_id=cid,
                        grade_id=gid,
                        review_id=revid,
                        concept=primary_concept,
                        details={"rating": rating, "verdict": verdict.result if verdict else None},
                    )
                )
        else:
            if verdict is None or verdict.hints_used == 0:
                observations.append(
                    Observation(
                        kind="successful_recall" if verdict else "recorded_rating",
                        summary=f"Recorded {'correct verdict' if verdict else 'rating only'} on {primary_concept or cid} (rating={rating})",
                        card_id=cid,
                        grade_id=gid,
                        review_id=revid,
                        concept=primary_concept,
                        details={"rating": rating, "latency_ms": r.get("latency_ms", 0)},
                    )
                )

    # Analyze error frequency across concepts (repeated vs one-off)
    for c_key, c_rows in concept_attempts.items():
        err_rows = [
            r for r in c_rows
            if (json.loads(r['verdict_json']).get('result') in ('wrong', 'partial')
                if r.get('verdict_json') else r['rating'] == 1)
        ]
        if not err_rows:
            continue

        c_name = c_key if not c_key.startswith("card:") else None
        target_cid = c_rows[0]["card_id"] if c_key.startswith("card:") else None
        err_gids = tuple(r["grade_id"] for r in err_rows)
        err_revids = tuple(r["review_id"] for r in err_rows)

        # Check if error classes are labeled
        labeled_classes = []
        for r in err_rows:
            if r.get("verdict_json"):
                ec = json.loads(r["verdict_json"]).get("error_class")
                if ec:
                    labeled_classes.append(ec)

        if len(err_rows) >= 2:
            observations.append(
                Observation(
                    kind="repeated_mistake",
                    summary=f"Repeated mistakes on {c_name or target_cid}: {len(err_rows)} errors observed",
                    card_id=target_cid,
                    grade_id=err_gids[0],
                    review_id=err_revids[0],
                    concept=c_name,
                    details={"error_count": len(err_rows), "grade_ids": list(err_gids)},
                )
            )
            class_desc = f" (classified: {', '.join(set(labeled_classes))})" if labeled_classes else " (unlabeled)"
            hypotheses.append(
                Hypothesis(
                    summary=f"Repeated recorded errors on {c_name or target_cid}{class_desc}; a shared mechanism is not established",
                    concept=c_name,
                    card_id=target_cid,
                    grade_ids=err_gids,
                    review_ids=err_revids,
                    basis=f"{len(err_rows)} errors observed across attempts",
                )
            )
            exercises.append(
                SuggestedExercise(
                    exercise_type="concept_drill",
                    concept=c_name,
                    card_id=target_cid,
                    rationale=f"Target repeated errors on {c_name or target_cid} with focused conceptual and procedural drills",
                    target_issue=f"Repeated mistake pattern on {c_name or target_cid}",
                    referenced_grade_ids=err_gids,
                    referenced_review_ids=err_revids,
                )
            )
        else:
            # Single error = one-off
            single_r = err_rows[0]
            observations.append(
                Observation(
                    kind="one_off_mistake",
                    summary=f"Single recorded error on {c_name or single_r['card_id']}",
                    card_id=single_r["card_id"],
                    grade_id=single_r["grade_id"],
                    review_id=single_r["review_id"],
                    concept=c_name,
                    details={"rating": single_r["rating"]},
                )
            )
            class_desc = f" ({labeled_classes[0]})" if labeled_classes else " (unlabeled)"
            hypotheses.append(
                Hypothesis(
                    summary=f"Cause of the single recorded error on {c_name or single_r['card_id']}{class_desc} remains unknown",
                    concept=c_name,
                    card_id=single_r["card_id"],
                    grade_ids=err_gids,
                    review_ids=err_revids,
                    basis="Single isolated error observed",
                )
            )
            exercises.append(
                SuggestedExercise(
                    exercise_type="targeted_review",
                    concept=c_name,
                    card_id=single_r["card_id"],
                    rationale=f"Light verification review on {c_name or single_r['card_id']} to confirm stability after isolated slip",
                    target_issue=f"Isolated mistake on {c_name or single_r['card_id']}",
                    referenced_grade_ids=err_gids,
                    referenced_review_ids=err_revids,
                )
            )

    # Document limitations
    if unmapped_cards:
        for u_cid in sorted(unmapped_cards):
            limitations.append(
                f"Card {u_cid} has no mapped concept link in study_item_concepts; concept-level attribution is unavailable."
            )

    if unclassified_count > 0:
        limitations.append(
            f"Unlabeled error attempts: {unclassified_count} attempt(s) lack error_class/bug_type/rubric labels; cognitive diagnoses are withheld."
        )

    return FeedbackReport(
        total_committed_attempts=total,
        observations=tuple(observations),
        hypotheses=tuple(hypotheses),
        suggested_exercises=tuple(exercises),
        limitations=tuple(limitations),
        session_id=session_id,
        card_id=card_id,
        concept_path=concept_path,
    )


def generate_session_feedback(store: SpacedRepetitionStore, session_id: str) -> FeedbackReport:
    """Analyze committed grades in a session. Read-only."""
    rows, concept_map = _fetch_committed_grades_and_reviews(store, session_id=session_id)
    return _synthesize_feedback(rows, concept_map, session_id=session_id)


def generate_card_feedback(store: SpacedRepetitionStore, card_id: str) -> FeedbackReport:
    """Analyze committed history for a single card. Read-only."""
    rows, concept_map = _fetch_committed_grades_and_reviews(store, card_id=card_id)
    return _synthesize_feedback(rows, concept_map, card_id=card_id)


def generate_concept_feedback(store: SpacedRepetitionStore, concept_path: str) -> FeedbackReport:
    """Analyze committed history for cards linked to a concept. Read-only."""
    rows, concept_map = _fetch_committed_grades_and_reviews(store, concept_path=concept_path)
    return _synthesize_feedback(rows, concept_map, concept_path=concept_path)


def read_feedback(vault_root, session_id=None, card_id=None, concept_path=None):
    if sum(value is not None for value in (session_id, card_id, concept_path)) > 1:
        raise ValueError('Choose at most one session, card or concept filter')
    root = Path(vault_root).resolve()
    database = (root / '.understory' / 'srs.sqlite').resolve()
    if not database.is_relative_to(root) or not database.is_file():
        return {'status': 'unknown', 'limitations': ['Study store missing or outside vault; no database created.']}
    try:
        rows, concept_map = _fetch_committed_grades_and_reviews(database, session_id, card_id, concept_path)
        report = _synthesize_feedback(rows, concept_map, session_id, card_id, concept_path)
        return dict(dataclasses.asdict(report), status='pass')
    except (sqlite3.Error, OSError) as error:
        return {'status': 'unknown', 'limitations': [f'Study data unavailable or unsupported: {error}. No schema changes attempted.']}
