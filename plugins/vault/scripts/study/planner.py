"""study/planner.py —— How many minutes to plan, and in what order.

Two rules, both derived from the study databases rather than from a budget the
operator would have to guess.

Sizing. A plan is the smaller of the requested budget and the median actual
minutes of the last few sessions that committed at least one grade, measured
the way `study_cli.py day` measures them (review latency capped per review).
With too little history the evidence is a fixed default.

Order. Strictly value-first, reusing the agenda's checkpoints and the value
module's recall model:
  1. due items already seen, under a checkpoint: nearest checkpoint, then lowest recall
  2. concepts and problems under a checkpoint within `near_checkpoint_days`
  3. the remaining due items already seen: lowest recall
  4. new items, by the existing score
Items that are seen but not yet due are not planned. There is no cap on new items:
the sized minutes are the only limit, so what a session does not reach is the
lowest-value tail.
"""

from __future__ import annotations

import datetime
import hashlib
import statistics
from typing import Any, Dict, List, NamedTuple, Optional, Sequence, Tuple

from study import agenda as ag
from study import value as vl
from study.ledger import MAX_ACTIVE_CARD_SECONDS
from study.params import DEFAULT_PARAMS, StudyParams
from study.types import Agenda, ScoredItem

__all__ = ["Ranked", "rank", "recent_session_minutes", "size_minutes"]

TIER_DUE_CHECKPOINT, TIER_NEAR_CONCEPT, TIER_DUE, TIER_NEW = 1, 2, 3, 4


class Ranked(NamedTuple):
    scored: ScoredItem
    tier: int
    reason: str


def _tiebreak(seed: int, card_id: str) -> str:
    return hashlib.sha256(f"{seed}:{card_id}".encode("utf-8")).hexdigest()


def nearest_checkpoint(item, agenda: Agenda, today: datetime.date) -> Optional[Tuple[int, str]]:
    """(days to horizon, event) of the closest upcoming checkpoint covering `item`."""
    best: Optional[Tuple[int, str]] = None
    for cp in agenda.checkpoints:
        if not ag.item_in_scope(item, cp.covers):
            continue
        horizon = ag.checkpoint_horizon(cp, today)
        if horizon is None:
            continue
        days = max(0, (horizon - today).days)
        if best is None or (days, cp.event) < best:
            best = (days, cp.event)
    return best


def rank(scored: Sequence[ScoredItem], agenda: Agenda, now_ts: int, seed: int,
         params: StudyParams = DEFAULT_PARAMS) -> List[Ranked]:
    """Every plannable item in value-first order, with the reason it sits there."""
    today = datetime.datetime.fromtimestamp(now_ts, datetime.timezone.utc).date()
    tiers: Dict[int, List[Tuple[tuple, Ranked]]] = {1: [], 2: [], 3: [], 4: []}
    for s in scored:
        item = s.item
        if item.state == -1:
            continue
        seen = not vl.is_new(item)
        due = item.due_ts <= now_ts
        near = nearest_checkpoint(item, agenda, today)
        tie = _tiebreak(seed, item.card_id)
        if seen and due and near is not None:
            reason = f"due, checkpoint {near[1]} in {near[0]}d, recall {s.recall_now:.2f}"
            tiers[1].append(((near[0], s.recall_now, tie), Ranked(s, 1, reason)))
        elif item.kind in ("concept", "problem") and near is not None and near[0] <= params.near_checkpoint_days:
            state = "new" if not seen else "seen"
            reason = f"{item.kind} under checkpoint {near[1]} in {near[0]}d ({state}, recall {s.recall_now:.2f})"
            tiers[2].append(((near[0], s.recall_now, tie), Ranked(s, 2, reason)))
        elif seen and due:
            tiers[3].append(((s.recall_now, tie), Ranked(s, 3, f"due, no checkpoint, recall {s.recall_now:.2f}")))
        elif not seen and s.score > 0:
            tiers[4].append((( -s.score, tie), Ranked(s, 4, "new")))
    out: List[Ranked] = []
    for tier in (1, 2, 3, 4):
        out.extend(r for _, r in sorted(tiers[tier], key=lambda pair: pair[0]))
    return out


def recent_session_minutes(conn, params: StudyParams = DEFAULT_PARAMS) -> List[float]:
    """Actual minutes of the most recent sessions with a committed grade, newest first.

    A session's minutes are the sum of its committed reviews' latencies, each
    capped at MAX_ACTIVE_CARD_SECONDS: the measure `study_cli.py day` reports.
    """
    cap_ms = MAX_ACTIVE_CARD_SECONDS * 1000
    rows = conn.execute("""
        SELECT g.session_id, MAX(g.created_ts) AS last_ts,
               COALESCE(SUM(MIN(MAX(COALESCE(r.review_latency_ms, 0), 0), ?)), 0) AS ms
        FROM study_grades g LEFT JOIN srs_reviews r ON r.review_id = g.review_id
        WHERE g.status = 'committed'
        GROUP BY g.session_id ORDER BY last_ts DESC, g.session_id LIMIT ?
    """, (cap_ms, params.sizing_sessions)).fetchall()
    return [r[2] / 60000.0 for r in rows]


def size_minutes(requested: Optional[float], session_minutes: Sequence[float],
                 params: StudyParams = DEFAULT_PARAMS) -> Tuple[float, Dict[str, Any]]:
    """Plan minutes and the evidence behind them. `requested` None means no budget (sort)."""
    n = len(session_minutes)
    if n < params.sizing_min_sessions:
        evidence = params.sizing_default_minutes
        basis = f"{n} session(s) with committed grades, fewer than {params.sizing_min_sessions}: default {evidence:g} min"
    else:
        evidence = float(statistics.median(session_minutes))
        basis = f"median actual minutes of the last {n} sessions with committed grades"
    minutes = evidence if requested is None else min(requested, evidence)
    return minutes, {"requested": requested, "evidence_minutes": round(evidence, 2), "sessions": n,
                     "minutes": round(minutes, 2), "basis": basis}
