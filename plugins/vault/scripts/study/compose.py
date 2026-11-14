"""study/compose.py —— Composition of study sessions and bundles.

Produces deterministic session plans for auto, request, exam, and sort modes,
parses meaning groups, extracts vocabulary targets, and matches slot filters.
Consumes only study.types, study.params, and the standard library.
"""

from __future__ import annotations

import hashlib
import re
from collections import defaultdict
from typing import (
    Any,
    Container,
    Dict,
    Iterable,
    List,
    Mapping,
    Optional,
    Sequence,
    Tuple,
    Union,
)

from study.params import DEFAULT_PARAMS, StudyParams
from study.types import Bundle, Item, ScoredItem, SessionPlan, Slot


def _tiebreak(seed: int, card_id: str) -> str:
    """Deterministic tie-break token derived from seed and card_id."""
    return hashlib.sha256(f"{seed}:{card_id}".encode("utf-8")).hexdigest()


def vocab_word(question: str) -> Optional[str]:
    """Extract the first **bold** span, lowercased and stripped."""
    m = re.search(r"\*\*(.+?)\*\*", question)
    if not m:
        return None
    word = m.group(1).strip().lower()
    return word if word else None


def parse_meaning_groups(text: str) -> Dict[str, str]:
    """Parse meaning groups markdown into a word -> label map.

    Skips leading frontmatter. Groups start at '## label' headers. Lines before
    the first header are ignored. Member lines are bullets or comma-separated
    lists. Strips [[wikilinks]] and **bolding**. First label wins on duplicates.
    """
    lines = text.splitlines()
    i = 0
    if lines and lines[0].strip() == "---":
        i = 1
        while i < len(lines) and lines[i].strip() not in ("---", "..."):
            i += 1
        if i < len(lines):
            i += 1

    groups: Dict[str, str] = {}
    current_label: Optional[str] = None
    for line in lines[i:]:
        stripped = line.strip()
        if stripped.startswith("## "):
            current_label = stripped[3:].strip()
            continue
        if current_label is None or not stripped or stripped.startswith("#"):
            continue

        content = stripped
        if content.startswith("- ") or content.startswith("* "):
            content = content[2:].strip()
        elif content.startswith("-") or content.startswith("*"):
            content = content[1:].strip()

        content = content.replace("[[", "").replace("]]", "").replace("**", "")
        parts = [p.strip().lower() for p in content.split(",") if p.strip()]
        for w in parts:
            if w and w not in groups:
                groups[w] = current_label

    return groups


def matches_slot(
    item: Union[Item, ScoredItem],
    slot_name: str,
    params: StudyParams = DEFAULT_PARAMS,
    scopes: Optional[Mapping[str, Any]] = None,
) -> bool:
    """Check if an item matches a slot filter or pursuit scope."""
    actual_item = item.item if isinstance(item, ScoredItem) else item
    card_id = actual_item.card_id

    if slot_name.startswith("pursuit:"):
        if scopes is None:
            return False
        scope = scopes.get(slot_name)
        if scope is None and slot_name.lower() in scopes:
            scope = scopes.get(slot_name.lower())
        if scope is None:
            return False
        return card_id in scope

    if slot_name not in params.slot_filters:
        raise ValueError(f"unknown slot {slot_name!r}")

    for pattern in params.slot_filters[slot_name]:
        if pattern.startswith("deck:"):
            prefix = pattern[5:]
            if actual_item.deck.startswith(prefix):
                return True
        elif pattern.startswith("kind:"):
            expected_kind = pattern[5:]
            if actual_item.kind == expected_kind:
                return True
    return False


def make_session_id(mode: str, now_ts: int, seed: int, card_ids: Sequence[str]) -> str:
    """Hash session metadata into a 12-char hex session id."""
    raw = f"{mode}|{now_ts}|{seed}|{','.join(card_ids)}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]


def compose_auto(
    scored: Union[Sequence[ScoredItem], Mapping[str, ScoredItem]],
    budget_minutes: float,
    now_ts: int,
    seed: int,
    params: StudyParams = DEFAULT_PARAMS,
    groups: Optional[Mapping[str, str]] = None,
    new_today: Optional[Mapping[str, int]] = None,
    sectors: Optional[Mapping[str, Container[str]]] = None,
) -> SessionPlan:
    """Compose an auto-scheduled study session greedy by score within budget.

    `sectors` maps a sector name (e.g. "love") to the card ids inside it; each
    sector in `params.sector_share` gets that share of the budget reserved.
    """
    if isinstance(scored, Mapping):
        scored_list = list(scored.values())
    else:
        scored_list = list(scored)

    groups_map = groups or {}
    new_today_map = new_today or {}

    candidates = [s for s in scored_list if s.score > 0]
    candidates.sort(key=lambda s: (-s.score, _tiebreak(seed, s.item.card_id)))

    selected: List[ScoredItem] = []
    chosen: set = set()
    total_cost = 0.0
    new_counts: Dict[str, int] = defaultdict(int)

    def _take(pool: Iterable[ScoredItem], limit: float) -> float:
        nonlocal total_cost
        spent = 0.0
        for s in pool:
            if s.item.card_id in chosen:
                continue
            cost = params.cost(s.item.kind)
            if s.item.state == 0:
                kind = s.item.kind
                allowed = params.max_new_per_day.get(kind, 0) - new_today_map.get(kind, 0)
                if new_counts[kind] >= allowed:
                    continue
            if spent + cost > limit + 1e-9 or total_cost + cost > budget_minutes + 1e-9:
                continue
            selected.append(s)
            chosen.add(s.item.card_id)
            spent += cost
            total_cost += cost
            if s.item.state == 0:
                new_counts[s.item.kind] += 1
        return spent

    def _reserve(pred, share: float) -> None:
        # A reserve counts what earlier phases already picked for it, so a love
        # concept chosen first also counts toward the concept share.
        already = sum(params.cost(s.item.kind) for s in selected if pred(s))
        _take((s for s in candidates if pred(s)), share - already)

    # Reserved shares first (sectors, then kinds; best score first), then the
    # rest of the budget goes to the best remaining items of any kind. A share
    # with no candidates is simply released to the general pool.
    for sector in sorted(params.sector_share):
        members = (sectors or {}).get(sector)
        if members:
            _reserve(lambda s, m=members: s.item.card_id in m,
                     params.sector_share[sector] * budget_minutes)
    for kind in sorted(params.min_share):
        _reserve(lambda s, k=kind: s.item.kind == k, params.min_share[kind] * budget_minutes)
    _take(candidates, budget_minutes)
    selected.sort(key=lambda s: (-s.score, _tiebreak(seed, s.item.card_id)))

    selected_by_id = {s.item.card_id: s for s in selected}

    # Partition selected items into group bundles vs single bundles
    # For vocab cards in groups, group them by label while preserving score order
    group_buckets: Dict[str, List[ScoredItem]] = defaultdict(list)
    single_items: List[ScoredItem] = []

    for s in selected:
        word = vocab_word(s.item.question) if s.item.kind == "card" else None
        if word and word in groups_map:
            label = groups_map[word]
            group_buckets[label].append(s)
        else:
            single_items.append(s)

    bundles_raw: List[Bundle] = []
    # Create group bundles in chunks of params.group_max_size
    for label, items in group_buckets.items():
        chunk_size = params.group_max_size
        for idx in range(0, len(items), chunk_size):
            chunk = items[idx : idx + chunk_size]
            slots = tuple(Slot(role="member", card_id=item.item.card_id) for item in chunk)
            est = sum(params.cost(item.item.kind) for item in chunk)
            bundles_raw.append(Bundle(bundle_id="", kind="group", slots=slots, est_minutes=est, label=label))

    for s in single_items:
        slots = (Slot(role="anchor", card_id=s.item.card_id),)
        est = params.cost(s.item.kind)
        bundles_raw.append(Bundle(bundle_id="", kind="single", slots=slots, est_minutes=est, label=""))

    # Order bundles by round-robin over streams keyed by first slot item deck
    # Streams are ordered by their best bundle score; score order kept inside each stream
    streams: Dict[str, List[Bundle]] = defaultdict(list)
    for b in bundles_raw:
        deck = selected_by_id[b.slots[0].card_id].item.deck
        streams[deck].append(b)

    for deck, b_list in streams.items():
        b_list.sort(key=lambda b: (-selected_by_id[b.slots[0].card_id].score, _tiebreak(seed, b.slots[0].card_id)))

    # Order the stream keys by best score descending, then deck name
    ordered_decks = sorted(
        streams.keys(),
        key=lambda d: (-selected_by_id[streams[d][0].slots[0].card_id].score, d),
    )

    ordered_bundles: List[Bundle] = []
    stream_queues = [streams[d] for d in ordered_decks]
    max_len = max((len(q) for q in stream_queues), default=0)
    for step in range(max_len):
        for q in stream_queues:
            if step < len(q):
                ordered_bundles.append(q[step])

    final_bundles = [
        Bundle(
            bundle_id=f"b{idx:02d}",
            kind=b.kind,
            slots=b.slots,
            est_minutes=b.est_minutes,
            label=b.label,
        )
        for idx, b in enumerate(ordered_bundles, 1)
    ]

    card_ids = [s.card_id for b in final_bundles for s in b.slots]
    session_id = make_session_id("auto", now_ts, seed, card_ids)

    return SessionPlan(
        session_id=session_id,
        mode="auto",
        created_ts=now_ts,
        seed=seed,
        budget_minutes=float(budget_minutes),
        deadline_ts=None,
        bundles=tuple(final_bundles),
        scored=selected_by_id,
        notes=(),
    )


def compose_request(
    scored: Union[Sequence[ScoredItem], Mapping[str, ScoredItem]],
    anchor_id: str,
    slot_names: Sequence[str],
    per_slot: int,
    rounds: int,
    now_ts: int,
    seed: int,
    params: StudyParams = DEFAULT_PARAMS,
    scopes: Optional[Mapping[str, Any]] = None,
    groups: Optional[Mapping[str, str]] = None,
) -> SessionPlan:
    """Compose a request session of nested bundles around an anchor item."""
    if isinstance(scored, Mapping):
        scored_dict = dict(scored)
    else:
        scored_dict = {s.item.card_id: s for s in scored}

    if anchor_id not in scored_dict:
        raise ValueError(f"anchor {anchor_id!r} not in scored")

    anchor = scored_dict[anchor_id]
    groups_map = groups or {}
    used_card_ids = {anchor_id}
    notes: List[str] = []
    bundles: List[Bundle] = []

    for round_idx in range(1, rounds + 1):
        slots: List[Slot] = [Slot(role="anchor", card_id=anchor_id)]
        bundle_items: List[ScoredItem] = [anchor]

        for slot_name in slot_names:
            cands = [
                s
                for s in scored_dict.values()
                if s.item.card_id not in used_card_ids
                and matches_slot(s, slot_name, params=params, scopes=scopes)
            ]
            cands.sort(key=lambda s: (-s.score, _tiebreak(seed, s.item.card_id)))

            picked: List[ScoredItem] = []
            if per_slot > 0 and cands:
                first = cands[0]
                picked.append(first)
                if per_slot > 1 and len(cands) > 1:
                    rem = cands[1:]
                    w1 = vocab_word(first.item.question) if first.item.kind == "card" else None
                    grp = groups_map.get(w1) if (groups_map and w1) else None
                    if grp:
                        def _rem_key(s: ScoredItem):
                            sw = vocab_word(s.item.question) if s.item.kind == "card" else None
                            sgrp = groups_map.get(sw) if (groups_map and sw) else None
                            in_grp = 0 if (sgrp == grp) else 1
                            return (in_grp, -s.score, _tiebreak(seed, s.item.card_id))
                        rem.sort(key=_rem_key)
                    picked.extend(rem[: per_slot - 1])

            k = len(picked)
            if k < per_slot:
                notes.append(f"slot {slot_name}: only {k} of {per_slot} items available")

            for s in picked:
                used_card_ids.add(s.item.card_id)
                slots.append(Slot(role=slot_name, card_id=s.item.card_id))
                bundle_items.append(s)

        est = sum(params.cost(s.item.kind) for s in bundle_items)
        bundles.append(
            Bundle(
                bundle_id=f"b{round_idx:02d}",
                kind="nested",
                slots=tuple(slots),
                est_minutes=est,
                label="",
            )
        )

    all_card_ids = tuple(s.card_id for b in bundles for s in b.slots)
    session_id = make_session_id("request", now_ts, seed, all_card_ids)
    budget = sum(b.est_minutes for b in bundles)
    plan_scored = {cid: scored_dict[cid] for cid in all_card_ids if cid in scored_dict}

    return SessionPlan(
        session_id=session_id,
        mode="request",
        created_ts=now_ts,
        seed=seed,
        budget_minutes=budget,
        deadline_ts=None,
        bundles=tuple(bundles),
        scored=plan_scored,
        notes=tuple(notes),
    )


def compose_exam(
    scored: Union[Sequence[ScoredItem], Mapping[str, ScoredItem]],
    scope_ids: Container[str],
    minutes: float,
    now_ts: int,
    seed: int,
    params: StudyParams = DEFAULT_PARAMS,
) -> SessionPlan:
    """Compose an exam session sampled across strata with weakest recall first."""
    if isinstance(scored, Mapping):
        scored_list = list(scored.values())
    else:
        scored_list = list(scored)

    candidates = [
        s
        for s in scored_list
        if s.item.card_id in scope_ids and s.item.state != -1
    ]

    # Stratum is item.concepts[0] if present, else item.doc_path
    strata: Dict[str, List[ScoredItem]] = defaultdict(list)
    for s in candidates:
        stratum = s.item.concepts[0] if s.item.concepts else s.item.doc_path
        strata[stratum].append(s)

    for st_key, items in strata.items():
        items.sort(key=lambda s: (s.recall_now, _tiebreak(seed, s.item.card_id)))

    ordered_strata = sorted(
        strata.keys(),
        key=lambda k: (strata[k][0].recall_now, k),
    )

    strata_queues = [list(strata[k]) for k in ordered_strata]
    selected: List[ScoredItem] = []
    total_cost = 0.0

    while True:
        progress = False
        all_empty = True
        for q in strata_queues:
            if not q:
                continue
            all_empty = False
            # Find the first item in this stratum that fits
            while q:
                candidate = q.pop(0)
                cost = params.cost(candidate.item.kind)
                if total_cost + cost <= minutes + 1e-9:
                    selected.append(candidate)
                    total_cost += cost
                    progress = True
                    break
        if all_empty or not progress:
            break

    bundles = [
        Bundle(
            bundle_id=f"b{idx:02d}",
            kind="single",
            slots=(Slot(role="anchor", card_id=s.item.card_id),),
            est_minutes=params.cost(s.item.kind),
            label="",
        )
        for idx, s in enumerate(selected, 1)
    ]

    card_ids = [s.item.card_id for s in selected]
    session_id = make_session_id("exam", now_ts, seed, card_ids)
    plan_scored = {s.item.card_id: s for s in selected}

    return SessionPlan(
        session_id=session_id,
        mode="exam",
        created_ts=now_ts,
        seed=seed,
        budget_minutes=float(minutes),
        deadline_ts=now_ts + int(minutes * 60),
        bundles=tuple(bundles),
        scored=plan_scored,
        notes=(),
    )


def compose_sort(
    items: Sequence[Item],
    deck_prefix: Optional[str],
    limit: Optional[int],
    now_ts: int,
    seed: int,
    params: StudyParams = DEFAULT_PARAMS,
) -> SessionPlan:
    """Compose a fast sorting pass over new cards."""
    candidates = [
        it
        for it in items
        if it.kind == "card"
        and it.state == 0
        and (deck_prefix is None or it.deck.startswith(deck_prefix))
    ]
    candidates.sort(key=lambda it: _tiebreak(seed, it.card_id))

    if limit is not None:
        candidates = candidates[:limit]

    bundles = [
        Bundle(
            bundle_id=f"b{idx:02d}",
            kind="single",
            slots=(Slot(role="anchor", card_id=it.card_id),),
            est_minutes=params.cost(it.kind),
            label="",
        )
        for idx, it in enumerate(candidates, 1)
    ]

    card_ids = [it.card_id for it in candidates]
    session_id = make_session_id("sort", now_ts, seed, card_ids)
    budget = sum(b.est_minutes for b in bundles)

    return SessionPlan(
        session_id=session_id,
        mode="sort",
        created_ts=now_ts,
        seed=seed,
        budget_minutes=budget,
        deadline_ts=None,
        bundles=tuple(bundles),
        scored={},
        notes=(),
    )
