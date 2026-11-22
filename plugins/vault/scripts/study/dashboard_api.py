"""study/dashboard_api.py —— Read-only view builders and explicit mutations for the Study Dashboard.

All FSRS, agenda, Waking Day, and ADR-0044 practice-window math stays in Python.
Read functions never mutate srs.sqlite (in particular, radar never writes radar_log
and overview never creates or commits sessions). Telemetry crosses telemetry_port only.
"""

from __future__ import annotations

import argparse
import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

import study_cli
import telemetry_port
import vault_config
from study import agenda as ag
from study import compose as cp
from study import ledger
from study import radar
from study import sessions as ss
from study import store as st
from study import value as vl
from study.types import to_jsonable

RELEARN_MAX_PASSES = study_cli.RELEARN_MAX_PASSES


class ConflictError(study_cli.CommandError):
    """Raised when a mutation conflicts with already-committed state (HTTP 409)."""


def _ctx(vault: Path, now_ts: int, seed: int = 0) -> study_cli.Context:
    ns = argparse.Namespace(vault=str(vault), now=str(int(now_ts)), seed=seed)
    return study_cli.Context(ns)


def _match_pursuit(vault: Path, pursuit_key: str) -> Optional[Dict[str, Any]]:
    key = pursuit_key.strip().lower()
    if not key or key == "all":
        return None
    hubs = ag.find_pursuits(vault) + ag.find_interests(vault)
    return next(
        (h for h in hubs if key == h["pursuit_id"].lower() or key in h["keys"]),
        None,
    )


def _pursuit_list(ctx: study_cli.Context, agenda) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for hub in ag.find_pursuits(ctx.vault) + ag.find_interests(ctx.vault):
        pid = hub["pursuit_id"]
        fm = hub["frontmatter"]
        try:
            base_weight = float(fm.get("study-weight", 1.0))
        except (TypeError, ValueError):
            base_weight = 1.0
        rows.append({
            "pursuit_id": pid,
            "sector": hub.get("sector", "need"),
            "path": hub["path"],
            "study_weight": base_weight,
            "weekly": agenda.weekly_weights.get(pid, 1.0),
            "tilt": agenda.tilt.get(pid, 1.0),
            "target_date": str(fm.get("target-date")) if fm.get("target-date") else None,
        })
    return rows


def _session_detail(ctx: study_cli.Context, session_id: str) -> Dict[str, Any]:
    session = ss.load_session(ctx.store, session_id)
    if session is None:
        raise study_cli.CommandError(f"unknown session {session_id!r}")
    graded = ss.graded_card_ids(ctx.store, session_id)
    grade_rows = ss.list_grades(ctx.store, session_id)
    latest_grade_by_card: Dict[str, Dict[str, Any]] = {}
    for g in grade_rows:
        if g.status in ("pending", "committed"):
            latest_grade_by_card[g.card_id] = {
                "grade_id": g.grade_id,
                "rating": g.rating,
                "rating_name": study_cli.RATING_NAMES[g.rating],
                "grader": g.grader,
                "status": g.status,
                "rationale": g.rationale,
                "latency_ms": g.latency_ms,
                "review_id": g.review_id,
            }

    ids = [s["card_id"] for b in session["plan"]["bundles"] for s in b["slots"]]
    rows = ctx.rows(ids)
    bundles = []
    open_cards = 0
    total_cards = 0
    open_for_agent = 0
    agent_bundles = []

    for b in session["plan"]["bundles"]:
        slots = []
        bundle_open_agent = 0
        for s in b["slots"]:
            cid = s["card_id"]
            row = rows.get(cid, {})
            status = graded.get(cid, "open")
            kind = row.get("kind")
            if kind == "card":
                total_cards += 1
                if status == "open":
                    open_cards += 1
            elif status == "open":
                open_for_agent += 1
                bundle_open_agent += 1
            slots.append({
                "role": s["role"],
                "card_id": cid,
                "kind": kind,
                "deck": row.get("deck"),
                "doc_path": row.get("doc_path"),
                "question": row.get("question"),
                "answer": row.get("answer"),
                "new": row.get("reps", 0) == 0,
                "reps": row.get("reps", 0),
                "lapses": row.get("lapses", 0),
                "status": status,
                "grade": latest_grade_by_card.get(cid),
            })
        b_obj = {
            "bundle_id": b["bundle_id"],
            "kind": b["kind"],
            "label": b.get("label", ""),
            "est_minutes": b.get("est_minutes", 0.0),
            "slots": slots,
        }
        bundles.append(b_obj)
        if bundle_open_agent > 0:
            agent_bundles.append({
                "bundle_id": b["bundle_id"],
                "kind": b["kind"],
                "label": b.get("label", ""),
                "open_items": bundle_open_agent,
                "slots": [
                    {"card_id": sl["card_id"], "kind": sl["kind"], "doc_path": sl["doc_path"], "question": sl["question"]}
                    for sl in slots if sl["status"] == "open" and sl["kind"] != "card"
                ],
            })

    recent_grades = [
        {
            "grade_id": g.grade_id,
            "card_id": g.card_id,
            "question": (rows.get(g.card_id, {}).get("question") or "").splitlines()[0][:90] if rows.get(g.card_id) else "",
            "rating": g.rating,
            "rating_name": study_cli.RATING_NAMES[g.rating],
            "status": g.status,
            "grader": g.grader,
            "latency_ms": g.latency_ms,
        }
        for g in grade_rows
        if g.status in ("pending", "committed")
    ]

    return {
        "session_id": session_id,
        "mode": session["mode"],
        "ended": session["ended_ts"] is not None,
        "deadline_ts": session["deadline_ts"],
        "bundles": bundles,
        "open_cards": open_cards,
        "total_cards": total_cards,
        "open_for_agent": open_for_agent,
        "agent_bundles": agent_bundles,
        "handoff_command": f"vault:learn (session {session_id})",
        "recent_grades": recent_grades,
        "relearn_max_passes": RELEARN_MAX_PASSES,
    }


def _scope_ids_for_pursuit(items, agenda, pursuit_id: str) -> Optional[set]:
    ids = set()
    matched = False
    for c in agenda.checkpoints:
        if c.pursuit_id.lower() == pursuit_id.lower():
            matched = True
            ids.update(it.card_id for it in items if ag.item_in_scope(it, c.covers))
    return ids if matched else None


def get_overview(
    vault: Path,
    now_ts: int,
    *,
    pursuit: Optional[str] = None,
    seed: int = 0,
) -> Dict[str, Any]:
    """Strictly read-only tactical overview (zero study_radar_log or session writes)."""
    ctx = _ctx(vault, now_ts, seed=seed)
    index = ag.build_note_index(ctx.vault)
    items = st.load_items(ctx.store)
    agenda = ag.load_agenda(ctx.vault, ctx.today, ctx.params)
    scored = vl.score_items(items, agenda, ctx.now_ts, ctx.params)
    budget = ctx.day_budget(None)
    preview_plan = ctx.auto_plan(items, agenda, scored, budget, seed)
    preview_payload = study_cli.plan_payload(ctx, preview_plan, agenda)

    # Pure feasibility + weak_points (explicitly NO radar.log_radar call)
    feas = radar.feasibility(agenda, items, ctx.vault, ctx.today, ctx.params, index=index)
    weak = radar.weak_points(ctx.store, items, ctx.vault, ctx.now_ts, ctx.params)
    checkpoints = feas["checkpoints"]
    total = feas["total"]
    containers = feas.get("containers", {})

    active_pursuit: Optional[str] = None
    if pursuit and pursuit.strip().lower() != "all":
        match = _match_pursuit(ctx.vault, pursuit)
        target_pid = match["pursuit_id"] if match else pursuit.strip()
        active_pursuit = target_pid
        checkpoints = [c for c in checkpoints if c["pursuit_id"].lower() == target_pid.lower()]
        total, containers = radar.summarize(checkpoints, feas["capacity"], ctx.params)

        # Filter weak concepts to pursuit's covered items (including card-linked concepts & interests)
        scope_ids = _scope_ids_for_pursuit(items, agenda, target_pid)
        if scope_ids is not None:
            concept_paths = set()
            for it in items:
                if it.card_id in scope_ids:
                    if it.doc_path:
                        concept_paths.add(it.doc_path)
                    concept_paths.update(it.concepts)
            weak = {
                "concepts": [c for c in weak["concepts"] if c.get("concept") in concept_paths],
                "domains": weak["domains"],
                "suspects": [s for s in weak["suspects"] if s.get("concept") in concept_paths],
            }

    # Attach sample card_id for weak concepts so UI can open `why` drawer directly
    concept_card_map: Dict[str, str] = {}
    for it in items:
        if it.doc_path and it.kind == "concept":
            concept_card_map[it.doc_path] = it.card_id
        elif it.doc_path and it.doc_path not in concept_card_map:
            concept_card_map[it.doc_path] = it.card_id

    for c in weak["concepts"]:
        c["card_id"] = concept_card_map.get(c.get("concept", ""))
    for s in weak["suspects"]:
        s["card_id"] = concept_card_map.get(s.get("concept", ""))

    # Active open auto session (read-only lookup)
    start, end = study_cli.waking_day_bounds(ctx.today, ctx.now_ts)
    open_sid = ss.find_open_session(ctx.store, "auto", start, end)
    today_session = _session_detail(ctx, open_sid) if open_sid else None

    age = ctx.weights_age_days()
    day_study = ledger.waking_day_study(ctx.vault, ctx.today)
    budget_exhausted = (today_session is None) and (budget.remaining <= 0) and (not ctx.params.force_budget)

    return {
        "today": ctx.today.isoformat(),
        "now_ts": ctx.now_ts,
        "active_pursuit": active_pursuit,
        "day_shape": {
            "profile": ctx.shape["profile"],
            "load": ctx.shape["load"],
            "no_new_items": ctx.shape["no_new_items"],
        },
        "study_output": ctx.intent()["output"],
        "budget": {
            "minutes": round(budget.minutes, 2),
            "source": budget.source,
            "explicit": budget.explicit,
            "done_minutes": round(budget.done_minutes, 2),
            "remaining": round(budget.remaining, 2),
            "unit": budget.unit,
            "exhausted": budget_exhausted,
        },
        "day_study": day_study,
        "sizing": preview_payload["sizing"],
        "plan_preview": {
            "counts": preview_payload["counts"],
            "est_minutes": preview_payload["est_minutes"],
            "notes": preview_payload["notes"],
        },
        "weights_age_days": None if age is None else round(age, 1),
        "weights_stale": age is None or age > ctx.params.weights_reconfirm_days,
        "warnings": list(agenda.warnings),
        "pursuits": _pursuit_list(ctx, agenda),
        "radar": {
            "checkpoints": checkpoints,
            "total": total,
            "containers": containers,
            "available": feas["available"],
        },
        "weak_points": weak,
        "today_session": today_session,
        "sort_deck": ctx.config["study"]["sort-deck"],
        "telemetry_available": telemetry_port.activity_available(ctx.vault),
        "relearn_max_passes": RELEARN_MAX_PASSES,
    }


def get_readiness(
    vault: Path,
    now_ts: int,
    *,
    pursuit: str,
    days: Optional[int] = None,
) -> Dict[str, Any]:
    """Predicted daily recall trajectory per checkpoint for one pursuit."""
    ctx = _ctx(vault, now_ts)
    items = st.load_items(ctx.store)
    agenda = ag.load_agenda(ctx.vault, ctx.today, ctx.params)
    match = _match_pursuit(ctx.vault, pursuit)
    if match is None:
        raise study_cli.CommandError(f"unknown pursuit {pursuit!r}")

    out = []
    for c in agenda.checkpoints:
        if c.pursuit_id != match["pursuit_id"]:
            continue
        start = ctx.today
        if days is not None:
            span = max(0, min(int(days), 90))
            dates = [start + datetime.timedelta(days=i) for i in range(span + 1)]
        else:
            end = c.end or c.start
            span = max(0, min((end - start).days, 60))
            dates = [start + datetime.timedelta(days=i) for i in range(span + 1)]
        out.append({
            "event": c.event,
            "start": c.start.isoformat(),
            "end": c.end.isoformat() if c.end else None,
            "readiness": vl.readiness(items, c.covers, dates, ctx.params),
        })
    return {
        "pursuit_id": match["pursuit_id"],
        "target_recall": ctx.params.target_recall,
        "checkpoints": out,
        "warnings": list(agenda.warnings),
    }


def get_telemetry(vault: Path, now_ts: int, *, days: int = 7) -> Dict[str, Any]:
    """Read-only per-day retrieval and container actuals for the trailing `days` window."""
    ctx = _ctx(vault, now_ts)
    n = max(1, min(int(days), 30))
    tel_installed = telemetry_port.available()
    has_activity = telemetry_port.activity_available(ctx.vault)

    limitations: List[str] = []
    if not tel_installed:
        limitations.append("Personal telemetry engine is not installed; showing SRS retrieval and confirmed journal actuals only.")
    elif not has_activity:
        limitations.append("activity.sqlite not found; showing SRS retrieval and confirmed journal actuals only.")

    date_objs = [ctx.today - datetime.timedelta(days=offset) for offset in range(n - 1, -1, -1)]
    date_isos = [d.isoformat() for d in date_objs]
    span_map = (
        telemetry_port.container_actuals_window(ctx.vault, date_isos, as_of=ctx.now_ts)
        if has_activity
        else {}
    )

    rows: List[Dict[str, Any]] = []
    for d, d_iso in zip(date_objs, date_isos):
        study_day = ledger.waking_day_study(ctx.vault, d)
        confirmed = ledger.read_actuals(ctx.vault, d)
        rows.append({
            "date": d_iso,
            "retrieval_minutes": study_day["minutes"],
            "reviews": study_day["reviews"],
            "items_by_kind": study_day["items"],
            "confirmed_actuals": confirmed,
            "span_actuals": span_map.get(d_iso),
        })

    return {
        "today": ctx.today.isoformat(),
        "telemetry_available": has_activity,
        "days": rows,
        "limitations": limitations,
    }


def get_why(
    vault: Path,
    now_ts: int,
    *,
    item: Optional[str] = None,
    grade: Optional[int] = None,
) -> Dict[str, Any]:
    ctx = _ctx(vault, now_ts)
    if grade is not None:
        g = ss.get_grade(ctx.store, int(grade))
        if g is None:
            raise study_cli.CommandError(f"unknown grade {grade}")
        out = to_jsonable(g)
        out["rating_name"] = study_cli.RATING_NAMES[g.rating]
        return out
    if not item:
        raise study_cli.CommandError("pass item or grade")
    return study_cli.why_item(ctx, item)


def get_session(vault: Path, now_ts: int, *, session_id: Optional[str] = None) -> Dict[str, Any]:
    ctx = _ctx(vault, now_ts)
    if session_id:
        return _session_detail(ctx, session_id)
    start, end = study_cli.waking_day_bounds(ctx.today, ctx.now_ts)
    sid = ss.find_open_session(ctx.store, "auto", start, end)
    if sid is None:
        return {"session_id": None, "open": False}
    return _session_detail(ctx, sid)


def get_applets(vault: Path) -> Dict[str, Any]:
    cfg = vault_config.load(vault)
    vault_resolved = Path(vault).resolve()
    items = []
    for entry in cfg["dashboard"]["applets"]:
        rel = entry["path"]
        target = (vault_resolved / rel).resolve()
        safe = target.is_relative_to(vault_resolved) and target.is_file()
        items.append({
            "id": entry["id"],
            "title": entry["title"],
            "path": rel,
            "pursuit": entry.get("pursuit"),
            "mode": entry.get("mode", "iframe"),
            "exists": safe,
            "url": f"/applets/{entry['id']}",
        })
    return {"applets": items}


# ── Explicit state-mutating actions ─────────────────────────────────────────

def start_session(
    vault: Path,
    now_ts: int,
    *,
    mode: str = "auto",
    force: Optional[bool] = None,
    minutes: Optional[float] = None,
    deck: Optional[str] = None,
    limit: Optional[int] = None,
    seed: int = 0,
) -> Dict[str, Any]:
    ctx = _ctx(vault, now_ts, seed=seed)
    if mode not in ("auto", "sort"):
        raise study_cli.CommandError(f"dashboard start_session supports 'auto' or 'sort', got {mode!r}")

    if mode == "auto":
        start, end = study_cli.waking_day_bounds(ctx.today, ctx.now_ts)
        existing = ss.find_open_session(ctx.store, "auto", start, end)
        if existing and not force and minutes is None:
            return _session_detail(ctx, existing)
        ss.commit_stale(ctx.store, ctx.now_ts, ctx.params.auto_commit_after_hours)
        items, agenda, scored = ctx.scored()
        budget = ctx.day_budget(minutes)
        use_force = ctx.params.force_budget if force is None else bool(force)
        if budget.remaining <= 0 and not use_force:
            raise study_cli.CommandError("daily budget exhausted (use force to override)")
        plan = ctx.auto_plan(items, agenda, scored, budget, seed, force=force)
        if not plan.bundles:
            raise study_cli.CommandError("nothing due to study today")
        ss.save_session(ctx.store, plan)
        return _session_detail(ctx, plan.session_id)

    # Sort pass
    items = st.load_items(ctx.store)
    sized, sizing = ctx.sized(None)
    target_deck = ctx.sort_deck(deck)
    plan = cp.compose_sort(
        items, target_deck, limit, ctx.now_ts, seed, ctx.params,
        minutes=None if limit is not None else sized, sizing=sizing,
    )
    if not plan.bundles:
        raise study_cli.CommandError(f"no new cards in decks starting with {target_deck!r}")
    ss.save_session(ctx.store, plan)
    return _session_detail(ctx, plan.session_id)


def submit_review_answer(
    vault: Path,
    now_ts: int,
    *,
    session_id: str,
    card_id: str,
    rating: int,
    latency_ms: int,
    active_ms: Optional[int] = None,
    rubric: str = "review",
) -> Dict[str, Any]:
    if rubric not in ("review", "sort"):
        raise study_cli.CommandError(f"invalid rubric {rubric!r}")
    if isinstance(rating, bool) or not isinstance(rating, int) or rating not in (1, 2, 3, 4):
        raise study_cli.CommandError("rating must be an integer 1..4")
    lat = max(0, int(latency_ms))
    act = max(lat, int(active_ms)) if active_ms is not None else lat

    ctx = _ctx(vault, now_ts)
    sess = ss.load_session(ctx.store, session_id)
    if sess is None:
        raise study_cli.CommandError(f"unknown session {session_id!r}")
    if sess["ended_ts"] is not None:
        raise ConflictError(f"session {session_id!r} has already ended")
    graded = ss.graded_card_ids(ctx.store, session_id)
    if graded.get(card_id) == "committed":
        raise ConflictError(f"card {card_id!r} already committed in session {session_id!r}")

    rationale = "dashboard review" if rubric == "review" else "dashboard sort"
    grade_id = ss.record_grade(
        ctx.store,
        session_id=session_id,
        card_id=card_id,
        grader="self",
        rating=rating,
        rationale=rationale,
        rubric=rubric,
        latency_ms=lat,
        now_ts=ctx.now_ts,
        commit=True,
    )
    if rubric == "review":
        ss.record_activity(
            ctx.store,
            session_id=session_id,
            card_id=card_id,
            kind="review",
            ended_ts=ctx.now_ts,
            duration_ms=act,
            grade_id=grade_id,
        )
    grade = ss.get_grade(ctx.store, grade_id)
    return {
        "grade_id": grade_id,
        "card_id": card_id,
        "rating": rating,
        "rating_name": study_cli.RATING_NAMES[rating],
        "status": grade.status if grade else "committed",
        "review_id": grade.review_id if grade else None,
        "day": ledger.waking_day_study(ctx.vault, ctx.today),
    }


def submit_relearn(
    vault: Path,
    now_ts: int,
    *,
    session_id: str,
    card_id: str,
    duration_ms: int,
    outcome: str,
) -> Dict[str, Any]:
    if outcome not in ("got", "again"):
        raise study_cli.CommandError("outcome must be 'got' or 'again'")
    ctx = _ctx(vault, now_ts)
    if ss.load_session(ctx.store, session_id) is None:
        raise study_cli.CommandError(f"unknown session {session_id!r}")
    dur = max(0, int(duration_ms))
    act_id = ss.record_activity(
        ctx.store,
        session_id=session_id,
        card_id=card_id,
        kind="relearn",
        ended_ts=ctx.now_ts,
        duration_ms=dur,
        outcome=outcome,
    )
    return {"recorded": True, "activity_id": act_id, "outcome": outcome}


def finish_session(
    vault: Path,
    now_ts: int,
    *,
    session_id: str,
    end: Optional[bool] = None,
) -> Dict[str, Any]:
    ctx = _ctx(vault, now_ts)
    detail = _session_detail(ctx, session_id)
    should_end = end if end is not None else (detail["open_cards"] == 0 and detail["open_for_agent"] == 0)
    results = ss.commit_session(ctx.store, session_id, ctx.now_ts, end=should_end)
    return {
        "session_id": session_id,
        "ended": should_end,
        "committed_extra": len(results),
        "open_cards": detail["open_cards"],
        "open_for_agent": detail["open_for_agent"],
        "day": ledger.waking_day_study(ctx.vault, ctx.today),
    }


def override_grade(
    vault: Path,
    now_ts: int,
    *,
    grade_id: int,
    rating: int,
    note: str = "",
) -> Dict[str, Any]:
    if isinstance(rating, bool) or not isinstance(rating, int) or rating not in (1, 2, 3, 4):
        raise study_cli.CommandError("rating must be an integer 1..4")
    ctx = _ctx(vault, now_ts)
    new_id = ss.override_grade(ctx.store, int(grade_id), rating, note, ctx.now_ts)
    g = ss.get_grade(ctx.store, new_id)
    return {
        "grade_id": new_id,
        "supersedes": int(grade_id),
        "rating": rating,
        "rating_name": study_cli.RATING_NAMES[rating],
        "status": g.status if g else "pending",
    }


def confirm_weights(vault: Path, now_ts: int) -> Dict[str, Any]:
    ctx = _ctx(vault, now_ts)
    ctx.write_meta(study_cli.WEIGHTS_KEY, str(ctx.now_ts))
    return {"confirmed_at": ctx.now_ts, "weights_age_days": 0.0, "weights_stale": False}


def run_sync(vault: Path, now_ts: int) -> Dict[str, Any]:
    ctx = _ctx(vault, now_ts)
    return st.sync_all(ctx.store, ctx.vault, ctx.now_ts)


def emit_pomodoro_event(
    vault: Path,
    now_ts: int,
    *,
    kind: str,
    timer_id: str,
    pursuit: Optional[str] = None,
    planned_minutes: Optional[int] = None,
) -> Dict[str, Any]:
    if kind not in ("hard_work_start", "done"):
        raise study_cli.CommandError("kind must be 'hard_work_start' or 'done'")
    if not isinstance(timer_id, str) or not timer_id.strip():
        raise study_cli.CommandError("timer_id is required")
    payload: Dict[str, Any] = {"origin": "study_dashboard"}
    if pursuit:
        payload["pursuit"] = pursuit
    if planned_minutes is not None:
        payload["planned_minutes"] = int(planned_minutes)
    res = telemetry_port.record_point(
        vault,
        int(now_ts),
        kind,
        source="dashboard",
        payload=payload,
        external_key=f"dashboard:pomo:{timer_id.strip()}:{kind}",
    )
    return {"kind": kind, **res}
