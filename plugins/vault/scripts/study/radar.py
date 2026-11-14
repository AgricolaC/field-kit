"""study/radar.py —— Feasibility first, weak points second.

Pure, deterministic functions powering the study radar feature (spec 2026-11-03).
Answers whether the operator can reach each checkpoint at the current pace,
what new material remains to be learned, and where weaknesses cluster.
"""

from __future__ import annotations

import copy
import datetime
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple, Union

import frontmatter
from srs.db import SpacedRepetitionStore
from srs.fsrs import FSRS, Rating
from study.agenda import (
    Agenda,
    Checkpoint,
    NoteIndex,
    build_note_index,
    checkpoint_horizon,
    item_in_scope,
)
from study import ledger
from study.params import DEFAULT_PARAMS, StudyParams
from study.types import Item
from study.value import date_to_ts, is_new, readiness, to_fsrs_card

__all__ = [
    "parse_syllabus",
    "simulate_review_load",
    "available_budget",
    "feasibility",
    "weak_points",
    "log_radar",
]


def parse_syllabus(
    pursuit_frontmatter: Dict[str, Any],
    index: NoteIndex,
) -> List[Dict[str, Any]]:
    """Parse syllabus from PURSUIT.md frontmatter.

    Returns a list of dicts:
      {"topic": str, "note": Optional[str], "hours": Optional[float]}
    A string entry resolves through NoteIndex; resolved means covered, unresolved means a gap.
    A dict entry is covered when its note resolves.
    """
    raw = pursuit_frontmatter.get("syllabus")
    if not isinstance(raw, list):
        return []

    entries: List[Dict[str, Any]] = []
    for entry in raw:
        if isinstance(entry, str):
            s = entry.strip()
            topic = s
            if topic.startswith("[[") and topic.endswith("]]"):
                topic = topic[2:-2].strip()
            if "|" in topic:
                topic = topic.split("|", 1)[0].strip()
            if "#" in topic:
                topic = topic.split("#", 1)[0].strip()
            resolved = index.resolve(s)
            entries.append({
                "topic": topic,
                "note": resolved,
                "hours": None,
            })
        elif isinstance(entry, dict):
            topic = str(entry.get("topic", "")).strip()
            raw_note = entry.get("note")
            resolved = index.resolve(str(raw_note)) if raw_note else None
            hours = None
            if "hours" in entry and entry["hours"] is not None:
                try:
                    hours = float(entry["hours"])
                except (ValueError, TypeError):
                    hours = None
            entries.append({
                "topic": topic,
                "note": resolved,
                "hours": hours,
            })
    return entries


def simulate_review_load(
    items: Sequence[Item],
    horizon_ts: int,
    now_ts: int,
    params: StudyParams = DEFAULT_PARAMS,
    fsrs: Optional[FSRS] = None,
) -> Dict[str, Any]:
    """Deterministic simulation of review load to bring items to target_recall.

    Returns:
      {"minutes_per_day": float, "busiest_day": str, "busiest_minutes": float, "reviews": int}
    """
    if fsrs is None:
        fsrs = FSRS(desired_retention=params.target_recall)
    elif fsrs.desired_retention != params.target_recall:
        fsrs = copy.deepcopy(fsrs)
        fsrs.desired_retention = params.target_recall

    now_dt = datetime.datetime.fromtimestamp(now_ts, tz=datetime.timezone.utc)
    today = now_dt.date()
    horizon_dt = datetime.datetime.fromtimestamp(horizon_ts, tz=datetime.timezone.utc)
    horizon_date = horizon_dt.date()

    raw_days = (horizon_date - today).days
    if raw_days <= 0:
        sim_days = 1
        end_date = today + datetime.timedelta(days=1)
    else:
        sim_days = min(raw_days, params.radar_sim_max_days)
        end_date = today + datetime.timedelta(days=sim_days)

    minutes_by_day: Dict[datetime.date, float] = {
        today + datetime.timedelta(days=d): 0.0 for d in range(sim_days)
    }
    total_reviews = 0
    total_minutes = 0.0

    for item in items:
        if item.state == -1:
            continue
        cost = params.cost(item.kind)
        card = to_fsrs_card(item)

        if is_new(item):
            rev_date = today
        else:
            last_rev_dt = (
                datetime.datetime.fromtimestamp(item.last_review_ts, tz=datetime.timezone.utc)
                if item.last_review_ts is not None
                else now_dt
            )
            interval = fsrs.next_interval(item.stability, params.target_recall)
            due_date = last_rev_dt.date() + datetime.timedelta(days=interval)
            rev_date = max(today, due_date)

        while rev_date < end_date:
            minutes_by_day[rev_date] += cost
            total_minutes += cost
            total_reviews += 1

            rev_dt = datetime.datetime(
                rev_date.year, rev_date.month, rev_date.day,
                params.horizon_hour_utc, 0, 0, tzinfo=datetime.timezone.utc
            )
            res = fsrs.repeat(card, rev_dt)
            card = res[Rating.GOOD].card
            interval = card.scheduled_days
            if interval <= 0:
                interval = 1
            rev_date = rev_date + datetime.timedelta(days=interval)

    sorted_dates = sorted(minutes_by_day.keys())
    busiest_date = max(sorted_dates, key=lambda d: minutes_by_day[d]) if sorted_dates else today
    busiest_minutes = minutes_by_day.get(busiest_date, 0.0)
    minutes_per_day = total_minutes / sim_days if sim_days > 0 else 0.0

    return {
        "minutes_per_day": minutes_per_day,
        "busiest_day": busiest_date.isoformat(),
        "busiest_minutes": busiest_minutes,
        "reviews": total_reviews,
    }


def available_budget(
    vault_root: Path,
    ref_date: datetime.date,
    params: StudyParams = DEFAULT_PARAMS,
) -> float:
    """Mean study-budget over the last budget_window_days daily notes.

    Missing or invalid days count as params.default_budget_minutes.
    """
    vault_root = Path(vault_root)
    window = params.budget_window_days
    if window <= 0:
        return params.default_budget_minutes

    daily_budgets: List[float] = []
    for i in range(window):
        d = ref_date - datetime.timedelta(days=i)
        note_path = vault_root / "40_Journal" / f"{d.isoformat()}.md"
        val: Optional[float] = None
        if note_path.is_file():
            try:
                hdr = frontmatter.parse_note_header(note_path, max_bytes=None)
                fm = hdr.frontmatter or {}
                raw_budget = fm.get("study-budget")
                if raw_budget not in (None, ""):
                    val = float(raw_budget)
                    if val <= 0:
                        val = None
            except Exception:
                val = None
        if val is None:
            val = params.default_budget_minutes
        daily_budgets.append(val)

    return sum(daily_budgets) / len(daily_budgets)


def feasibility(
    agenda: Agenda,
    items: Sequence[Item],
    vault_root: Path,
    now_ts_or_ref_date: Union[int, datetime.date],
    params: StudyParams = DEFAULT_PARAMS,
    fsrs: Optional[FSRS] = None,
    index: Optional[NoteIndex] = None,
) -> Dict[str, Any]:
    """Produce per-checkpoint feasibility rows and total line."""
    vault_root = Path(vault_root)
    if isinstance(now_ts_or_ref_date, datetime.date):
        today = now_ts_or_ref_date
        now_ts = date_to_ts(today, params)
    else:
        now_ts = int(now_ts_or_ref_date)
        today = datetime.datetime.fromtimestamp(now_ts).date()  # local day, as the CLI uses

    if index is None:
        index = build_note_index(vault_root)

    # Each demand is compared with its own container (ADR-0028): review load
    # with Retrieval, new material with the container the pursuit draws on.
    capacity = ledger.forward_capacity(vault_root, today, params.radar_capacity_days, params)
    available = capacity["retrieval"]

    def _status(required: float, cap: float) -> str:
        if required <= cap * params.green_ratio:
            return "green"
        if required > cap * params.red_ratio:
            return "red"
        return "yellow"

    pursuit_fm_cache: Dict[str, Dict[str, Any]] = {}

    def get_pursuit_fm(p_path: str) -> Dict[str, Any]:
        if p_path not in pursuit_fm_cache:
            fp = vault_root / p_path
            if fp.is_file():
                try:
                    pursuit_fm_cache[p_path] = (
                        frontmatter.parse_note_header(fp, max_bytes=None).frontmatter or {}
                    )
                except Exception:
                    pursuit_fm_cache[p_path] = {}
            else:
                pursuit_fm_cache[p_path] = {}
        return pursuit_fm_cache[p_path]

    rows: List[Dict[str, Any]] = []
    counted_ids: Set[str] = set()

    # Pursuit targets first, so milestones only add items outside their scope.
    for cp in sorted(agenda.checkpoints, key=lambda c: (not c.implicit, c.start, c.pursuit_id, c.event)):
        if cp.sector == "love":
            continue
        horizon_date = checkpoint_horizon(cp, today)
        if horizon_date is None:
            continue
        horizon_ts = max(now_ts, date_to_ts(horizon_date, params))

        cp_items = [it for it in items if it.state != -1 and item_in_scope(it, cp.covers)]
        fm = get_pursuit_fm(cp.pursuit_path)
        syllabus = parse_syllabus(fm, index)
        if not cp_items and not syllabus:
            continue  # nothing to study here (e.g. a bureaucracy pursuit): no row
        r_list = readiness(items, cp.covers, [horizon_date], params, fsrs)
        readiness_val = r_list[0]["mean_recall"] if r_list else 0.0

        sim_res = simulate_review_load(cp_items, horizon_ts, now_ts, params, fsrs)
        review_min = sim_res["minutes_per_day"]
        # Totals count each item once: a milestone whose items also sit in its
        # pursuit's target scope adds no extra review load.
        novel = [it for it in cp_items if it.card_id not in counted_ids]
        counted_ids.update(it.card_id for it in novel)
        novel_review = (review_min if len(novel) == len(cp_items) else
                        simulate_review_load(novel, horizon_ts, now_ts, params, fsrs)["minutes_per_day"])

        # Syllabus & gap material
        # A syllabus belongs to the pursuit, so its gaps count once, against the
        # pursuit's own target date, never again against each milestone.
        gap_entries = [e for e in syllabus if e["note"] is None] if cp.implicit else []
        total_gap_hours = sum(
            (e["hours"] if e["hours"] is not None else params.hours_per_gap_topic)
            for e in gap_entries
        )
        days = max(1, (horizon_date - today).days)
        new_material_min = (total_gap_hours * 60.0) / days

        # New material is learning work: split it over the non-retrieval
        # containers the pursuit draws on, in proportion to its shares.
        draws = {c: v for c, v in ledger.pursuit_draws(fm).items() if c != "retrieval"} or {"deep": 1.0}
        share_total = sum(draws.values())
        new_split = {c: v / share_total for c, v in draws.items()}
        new_container = max(new_split, key=lambda c: (new_split[c], c == "deep"))
        required = review_min + new_material_min
        order = {"green": 0, "yellow": 1, "red": 2}
        status = max([_status(review_min, capacity["retrieval"])] +
                     [_status(new_material_min * f, capacity[c]) for c, f in new_split.items() if new_material_min],
                     key=order.get)

        rows.append({
            "pursuit_id": cp.pursuit_id,
            "event": cp.event,
            "date": horizon_date.isoformat(),
            "readiness": readiness_val,
            "review_min_per_day": review_min,
            "busiest_day": sim_res["busiest_day"],
            "busiest_minutes": sim_res["busiest_minutes"],
            "reviews": sim_res["reviews"],
            "new_material_min_per_day": new_material_min,
            "gap_topics": len(gap_entries),
            "required_min_per_day": required,
            "available_min_per_day": available,
            "status": status,
            "new_material_container": new_container,
            "new_material_split": new_split,
            "review_min_novel": novel_review,
            "new_material_available": capacity[new_container],
            "items": len(cp_items),
        })

    rows.sort(key=lambda r: (r["date"], r["pursuit_id"], r["event"]))
    total_row, containers = summarize(rows, capacity, params)
    tot_status = total_row["status"]
    return {
        "checkpoints": rows,
        "rows": rows,
        "containers": containers,
        "total": total_row,
        "capacity": capacity,
        "available": available,
    }


def weak_points(
    store: SpacedRepetitionStore,
    items: Sequence[Item],
    vault_root: Path,
    now_ts: int,
    params: StudyParams = DEFAULT_PARAMS,
) -> Dict[str, Any]:
    """Compute weak concepts, weak domains, and prerequisite suspects."""
    vault_root = Path(vault_root)
    window_start = now_ts - int(params.weak_window_days * 86400)

    item_map: Dict[str, Item] = {it.card_id: it for it in items}

    with store.get_connection() as conn:
        cols = [
            r["name"] if hasattr(r, "keys") else r[1]
            for r in conn.execute("PRAGMA table_info(study_grades)").fetchall()
        ]
        if not cols:
            grade_rows = []
        else:
            query = """
                SELECT grade_id, session_id, card_id, grader, rating, verdict_json, status, created_ts
                FROM study_grades
                WHERE created_ts >= ? AND status != 'superseded'
                ORDER BY created_ts ASC, grade_id ASC
            """
            grade_rows = conn.execute(query, (window_start,)).fetchall()

    concept_stats: Dict[str, Dict[str, Any]] = {}
    domain_stats: Dict[str, Dict[str, Any]] = {}

    def get_domain(concept_path: str) -> str:
        norm = concept_path.replace("\\", "/").lstrip("/")
        if norm.startswith("20_Concepts/"):
            under = Path(norm).relative_to("20_Concepts")
            if len(under.parts) > 1:
                return under.parts[0]
        return "General"

    for it in items:
        for c in it.concepts:
            if c not in concept_stats:
                concept_stats[c] = {
                    "concept": c,
                    "lapses": 0,
                    "grades": 0,
                    "again_count": 0,
                    "error_classes": {},
                    "bug_types": {},
                }
            concept_stats[c]["lapses"] += it.lapses

            dom = get_domain(c)
            if dom not in domain_stats:
                domain_stats[dom] = {
                    "domain": dom,
                    "lapses": 0,
                    "grades": 0,
                    "again_count": 0,
                    "error_classes": {},
                    "bug_types": {},
                }
            domain_stats[dom]["lapses"] += it.lapses

    latest_grade_per_card: Dict[str, Any] = {}

    for g in grade_rows:
        cid = g["card_id"]
        latest_grade_per_card[cid] = g

        rating = g["rating"]
        v_json = g["verdict_json"]
        v_obj = json.loads(v_json) if v_json else {}

        err_class = v_obj.get("error_class")
        bug_type = v_obj.get("bug_type")

        it = item_map.get(cid)
        concepts = it.concepts if it else ()

        for c in concepts:
            c_entry = concept_stats.setdefault(c, {
                "concept": c,
                "lapses": 0,
                "grades": 0,
                "again_count": 0,
                "error_classes": {},
                "bug_types": {},
            })
            c_entry["grades"] += 1
            if rating == 1:
                c_entry["again_count"] += 1
            if err_class:
                c_entry["error_classes"][err_class] = c_entry["error_classes"].get(err_class, 0) + 1
            if bug_type is not None:
                bt_key = str(bug_type)
                c_entry["bug_types"][bt_key] = c_entry["bug_types"].get(bt_key, 0) + 1

            dom = get_domain(c)
            d_entry = domain_stats.setdefault(dom, {
                "domain": dom,
                "lapses": 0,
                "grades": 0,
                "again_count": 0,
                "error_classes": {},
                "bug_types": {},
            })
            d_entry["grades"] += 1
            if rating == 1:
                d_entry["again_count"] += 1
            if err_class:
                d_entry["error_classes"][err_class] = d_entry["error_classes"].get(err_class, 0) + 1
            if bug_type is not None:
                bt_key = str(bug_type)
                d_entry["bug_types"][bt_key] = d_entry["bug_types"].get(bt_key, 0) + 1

    concepts_list: List[Dict[str, Any]] = []
    for c, data in concept_stats.items():
        g_count = data["grades"]
        again_count = data["again_count"]
        rate = (again_count / g_count) if g_count > 0 else 0.0
        concepts_list.append({
            "concept": c,
            "lapses": data["lapses"],
            "again_rate": rate,
            "grades": g_count,
            "again_count": again_count,
            "error_classes": data["error_classes"],
            "bug_types": data["bug_types"],
        })
    # No lapses and no graded failures is absence of evidence, not weakness.
    concepts_list = [c for c in concepts_list if c["lapses"] > 0 or c["again_rate"] > 0 or c.get("error_classes")]
    concepts_list.sort(key=lambda x: (-x["again_rate"], -x["lapses"], -x["grades"], x["concept"]))

    domains_list: List[Dict[str, Any]] = []
    for dom, data in domain_stats.items():
        g_count = data["grades"]
        again_count = data["again_count"]
        rate = (again_count / g_count) if g_count > 0 else 0.0
        domains_list.append({
            "domain": dom,
            "lapses": data["lapses"],
            "again_rate": rate,
            "grades": g_count,
            "again_count": again_count,
            "error_classes": data["error_classes"],
            "bug_types": data["bug_types"],
        })
    domains_list = [d for d in domains_list if d["lapses"] > 0 or d["again_rate"] > 0 or d.get("error_classes")]
    domains_list.sort(key=lambda x: (-x["again_rate"], -x["lapses"], -x["grades"], x["domain"]))

    index = build_note_index(vault_root)
    wikilink_regex = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")

    note_links_cache: Dict[str, Set[str]] = {}

    def get_note_outlinks(rel_path: str) -> Set[str]:
        if rel_path not in note_links_cache:
            fp = vault_root / rel_path
            out: Set[str] = set()
            if fp.is_file():
                try:
                    text = fp.read_text(encoding="utf-8")
                    for m in wikilink_regex.findall(text):
                        resolved = index.resolve(m)
                        if resolved and resolved != rel_path:
                            out.add(resolved)
                except Exception:
                    pass
            note_links_cache[rel_path] = out
        return note_links_cache[rel_path]

    suspect_counts: Dict[str, int] = {}
    for cid, g in latest_grade_per_card.items():
        v_json = g["verdict_json"]
        v_obj = json.loads(v_json) if v_json else {}
        result = v_obj.get("result")
        is_failure = (result in ("wrong", "partial")) or (result is None and g["rating"] in (1, 2))
        if not is_failure:
            continue

        it = item_map.get(cid)
        if not it or not it.concepts:
            continue

        card_suspects: Set[str] = set()
        for c in it.concepts:
            outlinks = get_note_outlinks(c)
            for target in outlinks:
                norm = target.replace("\\", "/").lstrip("/")
                if norm.startswith("20_Concepts/"):
                    card_suspects.add(target)

        for s in card_suspects:
            suspect_counts[s] = suspect_counts.get(s, 0) + 1

    suspects_list: List[Dict[str, Any]] = [
        {"concept": c, "count": count}
        for c, count in suspect_counts.items()
    ]
    suspects_list.sort(key=lambda x: (-x["count"], x["concept"]))

    return {
        "concepts": concepts_list,
        "domains": domains_list,
        "suspects": suspects_list,
    }


def log_radar(
    store: SpacedRepetitionStore,
    day: Union[str, datetime.date],
    rows: Sequence[Dict[str, Any]],
) -> None:
    """Upsert per-checkpoint radar status into study_radar_log table."""
    day_str = day.isoformat() if isinstance(day, (datetime.date, datetime.datetime)) else str(day)
    with store.get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS study_radar_log (
                day TEXT NOT NULL,
                pursuit_id TEXT NOT NULL,
                event TEXT NOT NULL,
                status TEXT NOT NULL,
                PRIMARY KEY (day, pursuit_id, event)
            );
        """)
        for r in rows:
            if r.get("event") == "total" or r.get("pursuit_id") == "total":
                continue
            conn.execute("""
                INSERT INTO study_radar_log (day, pursuit_id, event, status)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(day, pursuit_id, event) DO UPDATE SET status = excluded.status;
            """, (day_str, r["pursuit_id"], r["event"], r["status"]))
        conn.commit()


def summarize(rows: Sequence[Dict[str, Any]], capacity: Dict[str, float],
              params: StudyParams = DEFAULT_PARAMS) -> Tuple[Dict[str, Any], Dict[str, Dict[str, Any]]]:
    """Total row and per-container demand vs capacity for a set of rows.
    Review counts each item once (`review_min_novel`); new material is split
    by each row's `new_material_split`."""
    def status(required: float, cap: float) -> str:
        if not required:
            return "green"
        if required <= cap * params.green_ratio:
            return "green"
        return "red" if required > cap * params.red_ratio else "yellow"
    demand = {c: 0.0 for c in ledger.CONTAINERS}
    demand["retrieval"] = sum(r.get("review_min_novel", r["review_min_per_day"]) for r in rows)
    for r in rows:
        for c, f in r.get("new_material_split", {r.get("new_material_container", "deep"): 1.0}).items():
            demand[c] += r["new_material_min_per_day"] * f
    containers = {c: {"demand": round(demand[c], 1), "capacity": capacity[c], "status": status(demand[c], capacity[c])}
                  for c in ledger.CONTAINERS}
    order = {"green": 0, "yellow": 1, "red": 2}
    tot_new = sum(r["new_material_min_per_day"] for r in rows)
    total = {"event": "total", "pursuit_id": "total", "review_min_per_day": round(demand["retrieval"], 1),
             "new_material_min_per_day": tot_new, "required_min_per_day": demand["retrieval"] + tot_new,
             "available_min_per_day": capacity["retrieval"],
             "status": max((v["status"] for v in containers.values()), key=order.get)}
    return total, containers
