"""study/compose.py —— Composition of study sessions and bundles.

Produces deterministic session plans for auto, request, exam, and sort modes,
parses meaning groups, extracts vocabulary targets, and matches slot filters.
Consumes study.types, study.params, study.planner, and the standard library.
"""

from __future__ import annotations

import dataclasses
import datetime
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
from study import planner
from study.types import Agenda, Block, Bundle, Item, ScoredItem, SessionPlan, Slot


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


def make_blocks(bundles: Sequence[Bundle], block_items: int) -> Tuple[Block, ...]:
    """Cut `bundles`, in order, into blocks of at least `block_items` items (the last may be shorter).

    A bundle is never split, so a block can run a few items over. Stopping a
    session at a block boundary leaves a plan prefix done and only the tail undone.
    """
    blocks: List[Block] = []
    ids: List[str] = []
    items, est = 0, 0.0
    for b in bundles:
        ids.append(b.bundle_id)
        items += len(b.slots)
        est += b.est_minutes
        if items >= block_items:
            blocks.append(Block(f"k{len(blocks) + 1:02d}", tuple(ids), items, est))
            ids, items, est = [], 0, 0.0
    if ids:
        blocks.append(Block(f"k{len(blocks) + 1:02d}", tuple(ids), items, est))
    return tuple(blocks)


def with_blocks(plan: SessionPlan, params: StudyParams) -> SessionPlan:
    return dataclasses.replace(plan, blocks=make_blocks(plan.bundles, params.block_items))


def fit_to_minutes(plan: SessionPlan, minutes: float, params: StudyParams = DEFAULT_PARAMS,
                   sizing: Optional[Mapping[str, Any]] = None) -> SessionPlan:
    """Keep the longest prefix of `plan.bundles` that fits `minutes`.

    Always at least one bundle, and at least `sizing["floor_items"]` items when the
    plan has that many.
    """
    floor_items = int((sizing or plan.sizing or {}).get("floor_items", 0))
    kept: List[Bundle] = []
    total = 0.0
    items = 0
    for b in plan.bundles:
        if kept and items >= floor_items and total + b.est_minutes > minutes + 1e-9:
            break
        kept.append(b)
        total += b.est_minutes
        items += len(b.slots)
    card_ids = [s.card_id for b in kept for s in b.slots]
    return with_blocks(dataclasses.replace(
        plan, bundles=tuple(kept), budget_minutes=float(minutes),
        session_id=make_session_id(plan.mode, plan.created_ts, plan.seed, card_ids),
        scored={cid: v for cid, v in plan.scored.items() if cid in set(card_ids)},
        reasons={cid: v for cid, v in plan.reasons.items() if cid in set(card_ids)},
        sizing=dict(sizing or plan.sizing)), params)


def compose_auto(
    scored: Union[Sequence[ScoredItem], Mapping[str, ScoredItem]],
    budget_minutes: float,
    now_ts: int,
    seed: int,
    params: StudyParams = DEFAULT_PARAMS,
    groups: Optional[Mapping[str, str]] = None,
    new_today: Optional[Mapping[str, int]] = None,
    sectors: Optional[Mapping[str, Container[str]]] = None,
    agenda: Optional[Agenda] = None,
    sizing: Optional[Mapping[str, Any]] = None,
    floor_items: int = 0,
) -> SessionPlan:
    """Compose a value-first session (see study.planner) cut to `budget_minutes`.

    The plan is the longest prefix of the ranked items that fits the budget (at
    least `floor_items` items when that many are plannable), grouped into
    meaning-group bundles within a tier, then delivered as blocks of about
    `params.block_items` items. Two rules from before still hold: new items obey
    `params.max_new_per_day` (an excess is skipped, planning continues), and each
    sector in `params.sector_share` reserves that share of the budget (ADR 0026).
    The reserved sector's items that are new sit right after the due review and
    ahead of other new items.
    """
    scored_list = list(scored.values()) if isinstance(scored, Mapping) else list(scored)
    groups_map = groups or {}
    new_today_map = new_today or {}
    agenda = agenda or Agenda(ref_date=datetime.datetime.fromtimestamp(now_ts, datetime.timezone.utc).date(), checkpoints=())
    ranked = planner.rank(scored_list, agenda, now_ts, seed, params)
    position = {r.scored.item.card_id: i for i, r in enumerate(ranked)}
    floor_items = max(int(floor_items), int((sizing or {}).get("floor_items", 0)))

    chosen: Dict[str, planner.Ranked] = {}
    new_counts: Dict[str, int] = defaultdict(int)
    total = 0.0

    def allowed(r: planner.Ranked) -> bool:
        item = r.scored.item
        if item.state != 0:
            return True
        cap = params.max_new_per_day.get(item.kind, 0) - new_today_map.get(item.kind, 0)
        return new_counts[item.kind] < cap

    def add(r: planner.Ranked) -> float:
        item = r.scored.item
        chosen[item.card_id] = r
        if item.state == 0:
            new_counts[item.kind] += 1
        return params.cost(item.kind)

    # Reserved sector shares first, best-ranked first; items that do not fit are skipped.
    reserved_ids: set = set()
    for sector in sorted(params.sector_share):
        members = (sectors or {}).get(sector)
        if not members:
            continue  # a share with no candidates is released to the general pool
        limit = params.sector_share[sector] * budget_minutes
        spent = sum(params.cost(r.scored.item.kind) for r in chosen.values() if r.scored.item.card_id in members)
        for r in ranked:
            cid = r.scored.item.card_id
            if cid not in members or cid in chosen or not allowed(r):
                continue
            cost = params.cost(r.scored.item.kind)
            if spent + cost > limit + 1e-9 or total + cost > budget_minutes + 1e-9:
                continue
            total += add(r)
            spent += cost
            reserved_ids.add(cid)

    # The rest is a strict prefix of the order (a misfit ends it), then the floor.
    for r in ranked:
        cid = r.scored.item.card_id
        if cid in chosen or not allowed(r):
            continue
        cost = params.cost(r.scored.item.kind)
        if len(chosen) >= floor_items and total + cost > budget_minutes + 1e-9:
            break
        total += add(r)

    def order(r: planner.Ranked):
        cid = r.scored.item.card_id
        return (r.tier, 0 if (cid in reserved_ids and r.tier == planner.TIER_NEW) else 1, position[cid])

    selected = sorted(chosen.values(), key=order)

    # Group vocab cards that share a meaning label, but only inside one tier, so
    # a group never pulls a lower-value card ahead of higher-value ones.
    bundles_raw: List[Dict[str, Any]] = []
    open_groups: Dict[Tuple[int, str], Dict[str, Any]] = {}
    for r in selected:
        item = r.scored.item
        word = vocab_word(item.question) if item.kind == "card" else None
        label = groups_map.get(word) if word else None
        slot_cost = params.cost(item.kind)
        if label is not None:
            open_bundle = open_groups.get((r.tier, label))
            if open_bundle is not None and len(open_bundle["ids"]) < params.group_max_size:
                open_bundle["ids"].append(item.card_id)
                open_bundle["est"] += slot_cost
                continue
            bundle = {"kind": "group", "label": label, "ids": [item.card_id], "est": slot_cost}
            open_groups[(r.tier, label)] = bundle
        else:
            bundle = {"kind": "single", "label": "", "ids": [item.card_id], "est": slot_cost}
        bundles_raw.append(bundle)

    final_bundles = [
        Bundle(
            bundle_id=f"b{idx:02d}",
            kind=b["kind"],
            slots=tuple(Slot(role="member" if b["kind"] == "group" else "anchor", card_id=cid) for cid in b["ids"]),
            est_minutes=b["est"],
            label=b["label"],
        )
        for idx, b in enumerate(bundles_raw, 1)
    ]
    card_ids = [s.card_id for b in final_bundles for s in b.slots]
    reasons = {r.scored.item.card_id: (r.reason + ("; reserved love share" if r.scored.item.card_id in reserved_ids else ""))
               for r in selected}
    plan = SessionPlan(
        session_id=make_session_id("auto", now_ts, seed, card_ids),
        mode="auto",
        created_ts=now_ts,
        seed=seed,
        budget_minutes=float(budget_minutes),
        deadline_ts=None,
        bundles=tuple(final_bundles),
        scored={r.scored.item.card_id: r.scored for r in selected},
        notes=(),
        reasons=reasons,
        sizing=dict(sizing or {}),
    )
    return with_blocks(plan, params)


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

    return with_blocks(SessionPlan(
        session_id=session_id,
        mode="request",
        created_ts=now_ts,
        seed=seed,
        budget_minutes=budget,
        deadline_ts=None,
        bundles=tuple(bundles),
        scored=plan_scored,
        notes=tuple(notes),
    ), params)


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

    return with_blocks(SessionPlan(
        session_id=session_id,
        mode="exam",
        created_ts=now_ts,
        seed=seed,
        budget_minutes=float(minutes),
        deadline_ts=now_ts + int(minutes * 60),
        bundles=tuple(bundles),
        scored=plan_scored,
        notes=(),
    ), params)


def compose_sort(
    items: Sequence[Item],
    deck_prefix: Optional[str],
    limit: Optional[int],
    now_ts: int,
    seed: int,
    params: StudyParams = DEFAULT_PARAMS,
    minutes: Optional[float] = None,
    sizing: Optional[Mapping[str, Any]] = None,
    floor_items: int = 0,
) -> SessionPlan:
    """Compose a fast sorting pass over new cards, cut to `minutes` when given
    (but never below `floor_items` cards when that many exist)."""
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
    if minutes is not None:
        kept, total = [], 0.0
        floor_items = max(int(floor_items), int((sizing or {}).get("floor_items", 0)))
        for it in candidates:
            cost = params.cost(it.kind)
            if len(kept) >= max(floor_items, 1) and total + cost > minutes + 1e-9:
                break
            kept.append(it)
            total += cost
        candidates = kept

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

    return with_blocks(SessionPlan(
        session_id=session_id,
        mode="sort",
        created_ts=now_ts,
        seed=seed,
        budget_minutes=budget,
        deadline_ts=None,
        bundles=tuple(bundles),
        scored={},
        notes=(),
        reasons={it.card_id: "new (sort pass)" for it in candidates},
        sizing=dict(sizing or {}),
    ), params)
