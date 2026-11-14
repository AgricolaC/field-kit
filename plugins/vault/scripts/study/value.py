"""study/value.py —— Lookahead retrievability scoring and readiness curves."""

from __future__ import annotations

import datetime
from typing import Any, Dict, List, Optional, Sequence

from srs.fsrs import FSRS, Card, Rating, State
from study.agenda import checkpoint_horizon, effective_weight, item_in_scope
from study.params import DEFAULT_PARAMS, StudyParams
from study.types import EVERGREEN_LABEL, Agenda, Item, ScoreTerm, ScoredItem

__all__ = [
    "date_to_ts",
    "is_new",
    "to_fsrs_card",
    "recall_at",
    "expected_recall_after_review",
    "score_item",
    "score_items",
    "readiness",
]


def date_to_ts(d: datetime.date, params: StudyParams = DEFAULT_PARAMS) -> int:
    """Convert date d to epoch seconds at params.horizon_hour_utc:00 UTC."""
    dt = datetime.datetime(
        d.year, d.month, d.day, params.horizon_hour_utc, 0, 0, tzinfo=datetime.timezone.utc
    )
    return int(dt.timestamp())


def is_new(item: Item) -> bool:
    """True if the item has never been reviewed."""
    return item.state == 0 or item.last_review_ts is None


def to_fsrs_card(item: Item) -> Card:
    """Convert an Item dataclass to an FSRS Card entity."""
    due = datetime.datetime.fromtimestamp(item.due_ts, tz=datetime.timezone.utc)
    last_review = (
        datetime.datetime.fromtimestamp(item.last_review_ts, tz=datetime.timezone.utc)
        if item.last_review_ts is not None
        else None
    )
    state = State.from_int(item.state)
    return Card(
        card_id=item.card_id,
        due=due,
        stability=item.stability,
        difficulty=item.difficulty,
        elapsed_days=0.0,
        scheduled_days=0,
        reps=item.reps,
        lapses=item.lapses,
        state=state,
        last_review=last_review,
    )


def recall_at(item: Item, when_ts: int, fsrs: Optional[FSRS] = None) -> float:
    """Predicted recall at when_ts with no reviews between last_review and when_ts."""
    if is_new(item):
        return 0.0
    if fsrs is None:
        fsrs = FSRS()
    t_days = max(0.0, (when_ts - item.last_review_ts) / 86400.0)  # type: ignore[operator]
    return fsrs.power_forgetting_curve(t_days, item.stability)


def expected_recall_after_review(
    item: Item,
    now_ts: int,
    horizon_ts: int,
    params: StudyParams = DEFAULT_PARAMS,
    fsrs: Optional[FSRS] = None,
) -> float:
    """Expected recall at horizon_ts if the item is reviewed at now_ts."""
    if fsrs is None:
        fsrs = FSRS()

    if is_new(item):
        p_fail = params.p_new_fail
    else:
        p_fail = 1.0 - recall_at(item, now_ts, fsrs)
    p_fail = max(0.0, min(1.0, p_fail))
    p_success = 1.0 - p_fail

    p_hard = p_success * params.success_split[0]
    p_good = p_success * params.success_split[1]
    p_easy = p_success * params.success_split[2]

    card = to_fsrs_card(item)
    now_dt = datetime.datetime.fromtimestamp(now_ts, tz=datetime.timezone.utc)
    branches = fsrs.repeat(card, now_dt)

    weights = {
        Rating.AGAIN: p_fail,
        Rating.HARD: p_hard,
        Rating.GOOD: p_good,
        Rating.EASY: p_easy,
    }

    t_days = max(0.0, (horizon_ts - now_ts) / 86400.0)
    expected = 0.0
    for r, prob in weights.items():
        updated_card = branches[r].card
        r_recall = fsrs.power_forgetting_curve(t_days, updated_card.stability)
        expected += prob * r_recall

    return expected


def score_item(
    item: Item,
    agenda: Agenda,
    now_ts: int,
    params: StudyParams = DEFAULT_PARAMS,
    fsrs: Optional[FSRS] = None,
) -> ScoredItem:
    """Compute ScoredItem with checkpoint terms, evergreen term, and score."""
    if fsrs is None:
        fsrs = FSRS()

    now_dt = datetime.datetime.fromtimestamp(now_ts, tz=datetime.timezone.utc)
    today = now_dt.date()

    terms: List[ScoreTerm] = []

    # Checkpoint terms: one per checkpoint whose covers contain the item and whose horizon is not None
    for cp in agenda.checkpoints:
        if not item_in_scope(item, cp.covers):
            continue
        horizon_date = checkpoint_horizon(cp, today)
        if horizon_date is None:
            continue

        horizon_ts = max(now_ts, date_to_ts(horizon_date, params))
        weight = effective_weight(agenda, cp)
        r_without = recall_at(item, horizon_ts, fsrs)
        r_with = expected_recall_after_review(item, now_ts, horizon_ts, params, fsrs)
        gain = r_with - r_without
        days = max(0.0, (horizon_ts - now_ts) / 86400.0)
        contribution = weight * params.time_discount(days) * gain

        terms.append(
            ScoreTerm(
                label=cp.event,
                pursuit_id=cp.pursuit_id,
                horizon=horizon_date,
                weight=weight,
                recall_without=r_without,
                recall_with=r_with,
                gain=gain,
                contribution=contribution,
            )
        )

    # Evergreen term: always one
    eg_horizon_date = today + datetime.timedelta(days=int(params.evergreen_horizon_days))
    eg_horizon_ts = date_to_ts(eg_horizon_date, params)
    eg_weight = params.evergreen_weight
    eg_r_without = recall_at(item, eg_horizon_ts, fsrs)
    eg_r_with = expected_recall_after_review(item, now_ts, eg_horizon_ts, params, fsrs)
    eg_gain = eg_r_with - eg_r_without
    eg_days = max(0.0, (eg_horizon_ts - now_ts) / 86400.0)
    eg_contribution = eg_weight * params.time_discount(eg_days) * eg_gain

    terms.append(
        ScoreTerm(
            label=EVERGREEN_LABEL,
            pursuit_id="",
            horizon=eg_horizon_date,
            weight=eg_weight,
            recall_without=eg_r_without,
            recall_with=eg_r_with,
            gain=eg_gain,
            contribution=eg_contribution,
        )
    )

    cost = params.cost(item.kind)
    total_contribution = sum(t.contribution for t in terms)
    score = total_contribution / cost
    recall_now = recall_at(item, now_ts, fsrs)

    return ScoredItem(
        item=item,
        score=score,
        cost_minutes=cost,
        recall_now=recall_now,
        terms=tuple(terms),
    )


def score_items(
    items: Sequence[Item],
    agenda: Agenda,
    now_ts: int,
    params: StudyParams = DEFAULT_PARAMS,
    fsrs: Optional[FSRS] = None,
) -> List[ScoredItem]:
    """Score all non-suspended items, sorted by (-score, card_id)."""
    if fsrs is None:
        fsrs = FSRS()

    active_items = [it for it in items if it.state != -1]
    scored = [score_item(it, agenda, now_ts, params, fsrs) for it in active_items]
    scored.sort(key=lambda s: (-s.score, s.item.card_id))
    return scored


def readiness(
    items: Sequence[Item],
    covers: Sequence[str],
    dates: Sequence[datetime.date],
    params: StudyParams = DEFAULT_PARAMS,
    fsrs: Optional[FSRS] = None,
) -> List[Dict[str, Any]]:
    """Calculate mean predicted recall across in-scope non-suspended items for dates."""
    if fsrs is None:
        fsrs = FSRS()

    in_scope = [it for it in items if it.state != -1 and item_in_scope(it, covers)]
    results: List[Dict[str, Any]] = []

    for d in dates:
        d_iso = d.isoformat()
        if not in_scope:
            results.append({"date": d_iso, "mean_recall": 0.0, "items": 0})
        else:
            when_ts = date_to_ts(d, params)
            recalls = [recall_at(it, when_ts, fsrs) for it in in_scope]
            mean_recall = sum(recalls) / len(recalls)
            results.append({"date": d_iso, "mean_recall": mean_recall, "items": len(in_scope)})

    return results
