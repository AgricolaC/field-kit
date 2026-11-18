"""sessions.py —— Persistence, grading, and commitment for study sessions."""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional, Sequence

from srs.db import SpacedRepetitionStore
from srs.fsrs import State
from study import repair
from study.store import ensure_study_schema
from study.types import (
    GRADERS,
    KINDS,
    Grade,
    SessionPlan,
    Verdict,
    to_json,
)


def save_session(store: SpacedRepetitionStore, plan: SessionPlan) -> None:
    ensure_study_schema(store)
    plan_json = to_json(plan)
    with store.get_connection() as conn:
        existing = conn.execute(
            "SELECT session_id FROM study_sessions WHERE session_id = ?",
            (plan.session_id,)
        ).fetchone()
        if existing is not None:
            raise ValueError(f"Session {plan.session_id} already exists")

        conn.execute("""
            INSERT INTO study_sessions (
                session_id, mode, seed, plan_json, created_ts, deadline_ts, ended_ts
            ) VALUES (?, ?, ?, ?, ?, ?, NULL)
        """, (
            plan.session_id, plan.mode, plan.seed, plan_json, plan.created_ts, plan.deadline_ts
        ))
        conn.commit()


def load_session(store: SpacedRepetitionStore, session_id: str) -> Optional[Dict[str, Any]]:
    ensure_study_schema(store)
    with store.get_connection() as conn:
        row = conn.execute("""
            SELECT session_id, mode, seed, plan_json, created_ts, deadline_ts, ended_ts
            FROM study_sessions
            WHERE session_id = ?
        """, (session_id,)).fetchone()
        if row is None:
            return None

        plan_dict = json.loads(row["plan_json"])
        return {
            "session_id": row["session_id"],
            "mode": row["mode"],
            "seed": row["seed"],
            "created_ts": row["created_ts"],
            "deadline_ts": row["deadline_ts"],
            "ended_ts": row["ended_ts"],
            "plan": plan_dict,
        }


def record_grade(
    store: SpacedRepetitionStore,
    *,
    session_id: str,
    card_id: str,
    grader: str,
    rating: int,
    verdict: Optional[Verdict] = None,
    rationale: str = "",
    rubric: str = "",
    confidence: Optional[float] = None,
    latency_ms: int = 0,
    now_ts: int,
    commit: bool = False,
) -> int:
    """Record a grade. With `commit=True` it is applied to FSRS in the same
    transaction, stamped `now_ts` (the answer time), so stopping a session
    early loses nothing that was answered."""
    ensure_study_schema(store)
    if grader not in GRADERS:
        raise ValueError(f"Invalid grader {grader!r}, must be one of {GRADERS}")
    if rating not in (1, 2, 3, 4):
        raise ValueError(f"Rating {rating} must be in 1..4")
    if grader == "agent":
        if verdict is None:
            raise ValueError("Agent grader requires a verdict")
        if not rationale or not rationale.strip():
            raise ValueError("Agent grader requires non-empty rationale")

    with store.get_connection() as conn:
        sess = conn.execute(
            "SELECT session_id, plan_json, ended_ts FROM study_sessions WHERE session_id = ?",
            (session_id,)
        ).fetchone()
        if sess is None:
            raise ValueError(f"Unknown session {session_id}")
        if sess["ended_ts"] is not None:
            raise ValueError(f"Session {session_id} has already ended")

        plan_dict = json.loads(sess["plan_json"])
        slot_card_ids = [
            slot["card_id"]
            for b in plan_dict.get("bundles", [])
            for slot in b.get("slots", [])
        ]
        if card_id not in slot_card_ids:
            raise ValueError(f"Card {card_id} is not in session plan")

        conn.execute("""
            UPDATE study_grades
            SET status = 'superseded'
            WHERE session_id = ? AND card_id = ? AND status = 'pending'
        """, (session_id, card_id))

        v_json = to_json(verdict) if verdict is not None else None
        cursor = conn.execute("""
            INSERT INTO study_grades (
                session_id, card_id, grader, rating, verdict_json, rationale,
                rubric, confidence, latency_ms, status, review_id, created_ts
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', NULL, ?)
        """, (
            session_id, card_id, grader, rating, v_json, rationale,
            rubric, confidence, latency_ms, now_ts
        ))
        grade_id = cursor.lastrowid
        if commit:
            try:
                _commit_row(store, conn, conn.execute("SELECT * FROM study_grades WHERE grade_id = ?", (grade_id,)).fetchone())
            except Exception:
                conn.rollback()
                raise
        conn.commit()
        return grade_id


def record_activity(
    store: SpacedRepetitionStore,
    *,
    session_id: str,
    card_id: str,
    kind: str,
    ended_ts: int,
    duration_ms: int,
    grade_id: Optional[int] = None,
    outcome: Optional[str] = None,
) -> int:
    """Log one timed practice window. A `review` window names the committed
    grade it timed; a `relearn` window stands alone and touches no FSRS state."""
    ensure_study_schema(store)
    with store.get_connection() as conn:
        review_id = None
        if kind == "review":
            row = conn.execute("SELECT review_id FROM study_grades WHERE grade_id = ? AND status = 'committed'",
                               (grade_id,)).fetchone()
            if row is None or row["review_id"] is None:
                raise ValueError(f"grade #{grade_id} has no committed review to time")
            review_id = row["review_id"]
        cursor = conn.execute("""
            INSERT INTO study_activity (session_id, card_id, kind, review_id, ended_ts, duration_ms, outcome)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (session_id, card_id, kind, review_id, ended_ts, max(int(duration_ms), 0), outcome))
        conn.commit()
        return cursor.lastrowid


def override_grade(
    store: SpacedRepetitionStore,
    grade_id: int,
    rating: int,
    note: str,
    now_ts: int,
) -> int:
    ensure_study_schema(store)
    if rating not in (1, 2, 3, 4):
        raise ValueError(f"Rating {rating} must be in 1..4")

    # `now_ts` is when the override was made. The review keeps the original
    # answer's time: an override changes the rating, not when the answer happened.
    with store.get_connection() as conn:
        row = conn.execute("SELECT * FROM study_grades WHERE grade_id = ?", (grade_id,)).fetchone()
        if row is None:
            raise ValueError(f"Grade #{grade_id} not found")
        if row["status"] not in ("pending", "committed"):
            raise ValueError(f"grade is not pending (status: {row['status']})")
        committed = row["status"] == "committed"
        try:
            conn.execute("UPDATE study_grades SET status = 'superseded' WHERE grade_id = ?", (grade_id,))
            rationale = f"override of #{grade_id}: {note}"
            cursor = conn.execute("""
                INSERT INTO study_grades (
                    session_id, card_id, grader, rating, verdict_json, rationale,
                    rubric, confidence, latency_ms, status, review_id, created_ts
                ) VALUES (?, ?, 'self', ?, NULL, ?, 'override', NULL, ?, ?, ?, ?)
            """, (row["session_id"], row["card_id"], rating, rationale, row["latency_ms"],
                  "committed" if committed else "pending", row["review_id"] if committed else None, row["created_ts"]))
            new_id = cursor.lastrowid
            if committed:
                # The review already moved the card. Correct it in place and replay the
                # card's history; a second review would count the answer twice.
                repair.restate_review(conn, row["review_id"], rating)
            conn.commit()
            return new_id
        except Exception:
            conn.rollback()
            raise


def _commit_row(store: SpacedRepetitionStore, conn, r) -> Optional[Dict[str, Any]]:
    """Apply one pending grade to FSRS at its answer time (`created_ts`).

    Returns the review result, a `skipped` record for a suspended or missing
    card, or None when the grade is no longer pending.
    """
    gid = r["grade_id"]
    cid = r["card_id"]
    g_check = conn.execute("SELECT status FROM study_grades WHERE grade_id = ?", (gid,)).fetchone()
    if g_check is None or g_check["status"] != "pending":
        return None
    card = conn.execute('SELECT state FROM srs_cards WHERE card_id = ?', (cid,)).fetchone()
    if card is None or card['state'] == State.SUSPENDED.value:
        conn.execute("UPDATE study_grades SET status = 'superseded' WHERE grade_id = ? AND status = 'pending'", (gid,))
        reason = 'suspended' if card is not None else f'Card {cid} not found in srs store'
        return {"grade_id": gid, "card_id": cid, "skipped": reason}
    res = store.record_review(cid, r["rating"], latency_ms=r["latency_ms"], now_ts=r["created_ts"], conn=conn)
    conn.execute("UPDATE study_grades SET status = 'committed', review_id = ? WHERE grade_id = ? AND status = 'pending'",
                 (res['review_id'], gid))
    return dict(res, grade_id=gid)


def commit_session(
    store: SpacedRepetitionStore,
    session_id: str,
    now_ts: int,
    end: bool = True,
) -> List[Dict[str, Any]]:
    """Apply pending grades to FSRS. `end=False` keeps the session open, so the
    terminal review can commit cards while the agent continues with concepts.

    Each review is stamped with its grade's `created_ts`, the moment the answer
    was graded, not `now_ts` (the commit). FSRS elapsed time and the next due
    date are computed from the answer; committing days later cannot stretch them.
    `now_ts` only ends the session."""
    ensure_study_schema(store)
    with store.get_connection() as conn:
        if not conn.in_transaction:
            conn.execute("BEGIN IMMEDIATE")
        try:
            sess = conn.execute(
                "SELECT session_id, ended_ts FROM study_sessions WHERE session_id = ?",
                (session_id,)
            ).fetchone()
            if sess is None:
                raise ValueError(f"Unknown session {session_id}")

            pending_rows = conn.execute("""
                SELECT * FROM study_grades
                WHERE session_id = ? AND status = 'pending'
                ORDER BY grade_id ASC
            """, (session_id,)).fetchall()

            if sess["ended_ts"] is not None and not pending_rows:
                conn.commit()
                return []

            results: List[Dict[str, Any]] = []

            for r in pending_rows:
                result = _commit_row(store, conn, r)
                if result is not None:
                    results.append(result)

            if end:
                conn.execute(
                    "UPDATE study_sessions SET ended_ts = ? WHERE session_id = ?",
                    (now_ts, session_id)
                )

            conn.commit()
            return results
        except Exception:
            conn.rollback()
            raise


def find_open_session(
    store: SpacedRepetitionStore,
    mode: str,
    start_ts: int,
    end_ts: int,
) -> Optional[str]:
    """The newest unended session of `mode` created in [start_ts, end_ts)."""
    ensure_study_schema(store)
    with store.get_connection() as conn:
        row = conn.execute("""
            SELECT session_id FROM study_sessions
            WHERE mode = ? AND ended_ts IS NULL AND created_ts >= ? AND created_ts < ?
            ORDER BY created_ts DESC, session_id DESC LIMIT 1
        """, (mode, start_ts, end_ts)).fetchone()
    return row["session_id"] if row else None


def graded_card_ids(store: SpacedRepetitionStore, session_id: str) -> Dict[str, str]:
    """card_id -> status of its live grade (pending or committed) in a session."""
    ensure_study_schema(store)
    with store.get_connection() as conn:
        rows = conn.execute("""
            SELECT card_id, status FROM study_grades
            WHERE session_id = ? AND status IN ('pending', 'committed')
            ORDER BY grade_id
        """, (session_id,)).fetchall()
    return {r["card_id"]: r["status"] for r in rows}


def commit_stale(
    store: SpacedRepetitionStore,
    now_ts: int,
    max_age_hours: float,
) -> List[str]:
    ensure_study_schema(store)
    cutoff_ts = now_ts - int(max_age_hours * 3600)
    with store.get_connection() as conn:
        rows = conn.execute("""
            SELECT s.session_id, MAX(g.created_ts) as newest_ts
            FROM study_sessions s
            JOIN study_grades g ON s.session_id = g.session_id
            WHERE s.ended_ts IS NULL AND g.status = 'pending'
            GROUP BY s.session_id
            HAVING newest_ts <= ?
            ORDER BY s.created_ts ASC
        """, (cutoff_ts,)).fetchall()
        session_ids = [r["session_id"] for r in rows]

    for sid in session_ids:
        commit_session(store, sid, now_ts)

    return session_ids


def get_grade(store: SpacedRepetitionStore, grade_id: int) -> Optional[Grade]:
    ensure_study_schema(store)
    with store.get_connection() as conn:
        row = conn.execute("SELECT * FROM study_grades WHERE grade_id = ?", (grade_id,)).fetchone()
        if row is None:
            return None

        v = None
        if row["verdict_json"]:
            v = Verdict(**json.loads(row["verdict_json"]))

        return Grade(
            grade_id=row["grade_id"],
            session_id=row["session_id"],
            card_id=row["card_id"],
            grader=row["grader"],
            rating=row["rating"],
            verdict=v,
            rationale=row["rationale"],
            rubric=row["rubric"],
            confidence=row["confidence"],
            latency_ms=row["latency_ms"],
            status=row["status"],
            review_id=row["review_id"],
            created_ts=row["created_ts"],
        )


def list_grades(store: SpacedRepetitionStore, session_id: str) -> List[Grade]:
    ensure_study_schema(store)
    with store.get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM study_grades WHERE session_id = ? ORDER BY grade_id ASC",
            (session_id,)
        ).fetchall()
        grades: List[Grade] = []
        for row in rows:
            v = None
            if row["verdict_json"]:
                v = Verdict(**json.loads(row["verdict_json"]))
            grades.append(
                Grade(
                    grade_id=row["grade_id"],
                    session_id=row["session_id"],
                    card_id=row["card_id"],
                    grader=row["grader"],
                    rating=row["rating"],
                    verdict=v,
                    rationale=row["rationale"],
                    rubric=row["rubric"],
                    confidence=row["confidence"],
                    latency_ms=row["latency_ms"],
                    status=row["status"],
                    review_id=row["review_id"],
                    created_ts=row["created_ts"],
                )
            )
        return grades


def new_cards_introduced(
    store: SpacedRepetitionStore,
    start_ts: int,
    end_ts: int,
) -> Dict[str, int]:
    ensure_study_schema(store)
    counts = {k: 0 for k in KINDS}
    with store.get_connection() as conn:
        rows = conn.execute("""
            SELECT c.kind, COUNT(*) as cnt
            FROM srs_cards c
            JOIN (
                SELECT card_id, MIN(review_timestamp) as first_rev
                FROM srs_reviews
                GROUP BY card_id
            ) r ON c.card_id = r.card_id
            WHERE r.first_rev >= ? AND r.first_rev < ?
            GROUP BY c.kind
        """, (start_ts, end_ts)).fetchall()
        for r in rows:
            counts[r["kind"]] = r["cnt"]
    return counts
