"""study/repair.py —— Restamp committed reviews with their answer time and replay FSRS.

Before the fix, `commit_session` stamped every review with the commit time, so a
session committed days after grading stretched FSRS elapsed time and pushed due
dates late. This finds committed grades whose review is stamped more than a
threshold away from the grade's `created_ts`, replays each affected card's whole
review history through the same `fsrs_transition` the live engine uses with the
corrected times, and reports old versus new stability, difficulty and due.

A card is only replayed when replaying its history with the recorded timestamps
reproduces the recorded numbers and the card's current state. Otherwise it is
skipped with the reason; nothing is guessed. Dry run unless `apply`.
"""

from __future__ import annotations

import contextlib
import datetime
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from srs.db import fsrs_transition
from srs.fsrs import FSRS

THRESHOLD_SECONDS = 600
REPLAY_TOLERANCE = 1e-6


def _close(a: float, b: float) -> bool:
    return abs(a - b) <= REPLAY_TOLERANCE * max(1.0, abs(a), abs(b))


def _iso(ts: Optional[int]) -> Optional[str]:
    return None if ts is None else datetime.datetime.fromtimestamp(ts).astimezone().isoformat(timespec="minutes")


def _replay(card: sqlite3.Row, reviews: List[Dict[str, Any]], times: List[int]) -> List[Dict[str, Any]]:
    """Run `reviews` (in the given order) at `times` from the card's first recorded state."""
    engine = FSRS()
    first = reviews[0]
    state = {"card_id": card["card_id"], "state": 0, "difficulty": first["old_difficulty"],
             "stability": first["old_stability"], "last_review_timestamp": None,
             "due_timestamp": card["created_at"], "reps": 0, "lapses": 0}
    steps = []
    for review, now_ts in zip(reviews, times):
        step = fsrs_transition(state, review["rating"], now_ts, engine)
        updated = step["card"]
        steps.append({"review_id": review["review_id"], "review_timestamp": now_ts, "rating": review["rating"],
                      "elapsed_days": step["elapsed_days"], "scheduled_days": updated.scheduled_days,
                      "old_stability": state["stability"], "new_stability": updated.stability,
                      "old_difficulty": state["difficulty"], "new_difficulty": updated.difficulty})
        state = {"card_id": state["card_id"], "state": updated.state.value, "difficulty": updated.difficulty,
                 "stability": updated.stability, "last_review_timestamp": max(state["last_review_timestamp"] or 0, now_ts),
                 "due_timestamp": step["due_timestamp"], "reps": updated.reps, "lapses": updated.lapses}
    steps.append(state)  # the card's end state rides last
    return steps


def _skip_reason(card: sqlite3.Row, reviews: List[Dict[str, Any]]) -> Optional[str]:
    """None when replaying the recorded timestamps reproduces the recorded history."""
    if not reviews:
        return "no reviews"
    recorded = _replay(card, reviews, [r["review_timestamp"] for r in reviews])
    for index, (step, review) in enumerate(zip(recorded, reviews), 1):
        for key in ("new_stability", "new_difficulty", "scheduled_days", "elapsed_days"):
            if not _close(step[key], review[key]):
                return f"replay does not reproduce review {index} ({key}: recorded {review[key]!r}, replayed {step[key]!r})"
    end = recorded[-1]
    if card["reps"] != len(reviews):
        return f"replay: card has {card['reps']} reps but {len(reviews)} recorded reviews"
    for key in ("state", "reps", "lapses"):
        if card[key] != end[key]:
            return f"replay ends with {key}={end[key]!r}, card has {card[key]!r}"
    for key in ("stability", "difficulty"):
        if not _close(card[key], end[key]):
            return f"replay ends with {key}={end[key]!r}, card has {card[key]!r}"
    return None


def plan(conn: sqlite3.Connection, threshold: int = THRESHOLD_SECONDS) -> Dict[str, Any]:
    conn.row_factory = sqlite3.Row
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    report: Dict[str, Any] = {"threshold_seconds": threshold, "affected_reviews": 0, "cards": [], "skipped": [], "_writes": []}
    if not {"study_grades", "srs_reviews", "srs_cards"} <= tables:
        return report
    affected = conn.execute("""
        SELECT g.card_id FROM study_grades g JOIN srs_reviews r ON r.review_id = g.review_id
        WHERE g.status = 'committed' AND ABS(r.review_timestamp - g.created_ts) > ?
    """, (threshold,)).fetchall()
    report["affected_reviews"] = len(affected)
    answer_time = {r["review_id"]: r["created_ts"] for r in conn.execute(
        "SELECT review_id, created_ts FROM study_grades WHERE status = 'committed' AND review_id IS NOT NULL")}
    for card_id in sorted({r["card_id"] for r in affected}):
        card = conn.execute("SELECT * FROM srs_cards WHERE card_id = ?", (card_id,)).fetchone()
        reviews = [dict(r) for r in conn.execute("SELECT * FROM srs_reviews WHERE card_id = ? ORDER BY review_id", (card_id,))]
        reason = None if card is not None else "card no longer exists"
        reason = reason or _skip_reason(card, reviews)
        if reason:
            report["skipped"].append({"card_id": card_id, "reason": reason})
            continue
        ordered = sorted(reviews, key=lambda r: (answer_time.get(r["review_id"], r["review_timestamp"]), r["review_id"]))
        steps = _replay(card, ordered, [answer_time.get(r["review_id"], r["review_timestamp"]) for r in ordered])
        end = steps.pop()
        by_id = {r["review_id"]: r for r in reviews}
        changed = [s for s in steps if any(not _close(float(s[k]), float(by_id[s["review_id"]][k]))
                                           for k in ("review_timestamp", "elapsed_days", "scheduled_days", "new_stability",
                                                     "old_stability", "new_difficulty", "old_difficulty"))]
        report["cards"].append({
            "card_id": card_id, "deck": card["deck"], "kind": card["kind"],
            "question": (card["question"] or "").strip().splitlines()[0][:80] if (card["question"] or "").strip() else "",
            "reviews": len(reviews), "reviews_changed": len(changed),
            "old": {"stability": card["stability"], "difficulty": card["difficulty"], "due": _iso(card["due_timestamp"])},
            "new": {"stability": end["stability"], "difficulty": end["difficulty"], "due": _iso(end["due_timestamp"])},
            "due_shift_days": round((end["due_timestamp"] - card["due_timestamp"]) / 86400.0, 2),
        })
        report["_writes"].append((card_id, steps, end))
    return report


def write_history(conn: sqlite3.Connection, card_id: str, steps: List[Dict[str, Any]], end: Dict[str, Any]) -> None:
    """Persist a replayed history: every review row, then the card's end state."""
    for s in steps:
        conn.execute("""UPDATE srs_reviews SET rating=?, review_timestamp=?, elapsed_days=?, scheduled_days=?,
                        old_stability=?, new_stability=?, old_difficulty=?, new_difficulty=? WHERE review_id=?""",
                     (s["rating"], s["review_timestamp"], s["elapsed_days"], s["scheduled_days"], s["old_stability"],
                      s["new_stability"], s["old_difficulty"], s["new_difficulty"], s["review_id"]))
    conn.execute("""UPDATE srs_cards SET state=?, difficulty=?, stability=?, due_timestamp=?,
                    last_review_timestamp=?, reps=?, lapses=? WHERE card_id=?""",
                 (end["state"], end["difficulty"], end["stability"], end["due_timestamp"],
                  end["last_review_timestamp"], end["reps"], end["lapses"], card_id))


def restate_review(conn: sqlite3.Connection, review_id: int, rating: int) -> None:
    """Change one review's rating and replay its card's whole history.

    A corrected rating changes every later stability and due date, so the card is
    replayed through the same `fsrs_transition` the live engine uses; no second
    review is added. Refuses (ValueError) when the recorded history does not
    replay, rather than writing a guess.
    """
    conn.row_factory = sqlite3.Row
    target = conn.execute("SELECT card_id FROM srs_reviews WHERE review_id = ?", (review_id,)).fetchone()
    if target is None:
        raise ValueError(f"review {review_id} not found")
    card = conn.execute("SELECT * FROM srs_cards WHERE card_id = ?", (target["card_id"],)).fetchone()
    reviews = [dict(r) for r in conn.execute("SELECT * FROM srs_reviews WHERE card_id = ? ORDER BY review_id", (target["card_id"],))]
    reason = _skip_reason(card, reviews)
    if reason:
        raise ValueError(f"cannot replay {target['card_id']} with a corrected rating: {reason}")
    corrected = [dict(r, rating=rating) if r["review_id"] == review_id else r for r in reviews]
    ordered = sorted(corrected, key=lambda r: (r["review_timestamp"], r["review_id"]))
    steps = _replay(card, ordered, [r["review_timestamp"] for r in ordered])
    end = steps.pop()
    write_history(conn, target["card_id"], steps, end)


def public(report: Dict[str, Any]) -> Dict[str, Any]:
    return {k: v for k, v in report.items() if not k.startswith("_")}


def backup(db_path: Path) -> Path:
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    target_dir = Path(db_path).parent / "backups"
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / f"srs-pre-repair-{stamp}.sqlite"
    with contextlib.closing(sqlite3.connect(db_path)) as source, contextlib.closing(sqlite3.connect(target)) as copy:
        source.backup(copy)
    target.chmod(0o600)
    return target


def run(db_path: Path, *, apply: bool = False, threshold: int = THRESHOLD_SECONDS) -> Dict[str, Any]:
    db_path = Path(db_path)
    if not apply:
        with contextlib.closing(sqlite3.connect(db_path.resolve().as_uri() + "?mode=ro", uri=True)) as conn:
            return {"dry_run": True, **public(plan(conn, threshold))}
    snapshot = backup(db_path)
    with contextlib.closing(sqlite3.connect(db_path, timeout=30)) as conn:
        conn.row_factory = sqlite3.Row
        conn.execute("BEGIN IMMEDIATE")
        try:
            report = plan(conn, threshold)  # planned inside the write lock: no review can slip in between
            for card_id, steps, end in report["_writes"]:
                write_history(conn, card_id, steps, end)
            conn.commit()
        except Exception:
            conn.rollback()
            raise
    return {"dry_run": False, "backup": str(snapshot), **public(report)}
