#!/usr/bin/env python3
"""study_cli.py —— Command surface for the study engine (spec §3.8).

The agent drives sessions through these commands; every command prints one
JSON object with `ok` under --json. `sort` is the one interactive command: it
reads single keypresses in a terminal, because a model turn per card is far
too slow for a sorting pass.
"""

from __future__ import annotations

import sys

if __name__ == "__main__":
    import modern_python
    modern_python.ensure(__file__)

import argparse
import math
import dataclasses
import datetime
import json
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

import telemetry_port
import vault_config
import vault_root
from srs.db import SpacedRepetitionStore
from study import agenda as ag
from study import compose as cp
from study import ledger
from study import planner
from study import rating as rt
from study import sessions as ss
from study import store as st
from study import radar
from study import value as vl
from study.params import DEFAULT_PARAMS, StudyParams
from study.types import MODES, SessionPlan, to_jsonable

RATING_NAMES = {1: "Again", 2: "Hard", 3: "Good", 4: "Easy"}
SORT_KEYS = {"k": 4, "j": 1}
WEIGHTS_KEY = "study.weights_confirmed_at"
RELEARN_MAX_PASSES = 3


class CommandError(Exception):
    pass


# ── context ──────────────────────────────────────────────────────────────────

def resolve_vault(explicit: Optional[str]) -> Path:
    if explicit:
        return Path(explicit).expanduser().resolve()
    resolved = vault_root.from_env() or vault_root.find() or vault_root.global_default()
    if resolved is None:
        raise CommandError("No vault root detected. Pass --vault /path/to/vault")
    return resolved


def parse_now(raw: Optional[str]) -> int:
    if raw is None:
        return int(time.time())
    raw = raw.strip()
    if raw.lstrip("-").isdigit():
        return int(raw)
    try:
        dt = datetime.datetime.fromisoformat(raw)
    except ValueError as exc:
        raise CommandError(f"--now must be epoch seconds or ISO date/datetime, got {raw!r}") from exc
    if dt.tzinfo is None and len(raw) == 10:
        dt = dt.replace(hour=9)  # a bare date means that morning, local time
    return int(dt.timestamp())


def local_date(now_ts: int) -> datetime.date:
    return datetime.datetime.fromtimestamp(now_ts).date()


def operational_date(vault: Path, now_ts: int) -> datetime.date:
    """Active Waking Day owning `now_ts` (falls back to calendar date without activity.sqlite)."""
    return datetime.date.fromisoformat(telemetry_port.waking_day(vault, now_ts))


def day_bounds(now_ts: int) -> Tuple[int, int]:
    return local_day_bounds(local_date(now_ts))


def local_day_bounds(d: datetime.date) -> Tuple[int, int]:
    """Local midnight to next local midnight (23 or 25 hours across DST)."""
    nxt = d + datetime.timedelta(days=1)
    return (int(datetime.datetime(d.year, d.month, d.day).timestamp()),
            int(datetime.datetime(nxt.year, nxt.month, nxt.day).timestamp()))


def waking_day_bounds(today: datetime.date, now_ts: int) -> Tuple[int, int]:
    """Bounds covering `today` and extending past midnight when `today` is an open Waking Day."""
    start, end = local_day_bounds(today)
    return start, max(end, now_ts + 1)


@dataclasses.dataclass(frozen=True)
class DayBudget:
    minutes: float
    source: str
    explicit: bool
    done_minutes: float
    remaining: float
    unit: str = "clock"


class Context:
    def __init__(self, args: argparse.Namespace, params: StudyParams = DEFAULT_PARAMS):
        self.vault = resolve_vault(getattr(args, "vault", None))
        self.config = vault_config.load(self.vault)
        params = vault_config.study_params(self.config, params)
        self.now_ts = parse_now(getattr(args, "now", None))
        self.today = operational_date(self.vault, self.now_ts)
        self.shape = ledger.day_shape(self.vault, self.today, params)
        self.params = (
            dataclasses.replace(params, max_new_per_day={k: 0 for k in params.max_new_per_day})
            if self.shape["no_new_items"]
            else params
        )
        self.store = SpacedRepetitionStore(vault_root=self.vault)
        st.ensure_study_schema(self.store)

    def scored(self):
        items = st.load_items(self.store)
        agenda = ag.load_agenda(self.vault, self.today, self.params)
        return items, agenda, vl.score_items(items, agenda, self.now_ts, self.params)

    def groups(self) -> Dict[str, str]:
        note = self.config["study"]["groups-note"]
        path = self.vault / note if note else None
        if path is None or not path.is_file():
            return {}
        return cp.parse_meaning_groups(path.read_text(encoding="utf-8"))

    def sort_deck(self, requested: Optional[str]) -> str:
        deck = requested or self.config["study"]["sort-deck"]
        if not deck:
            raise CommandError("pass --deck <deck prefix>, or set study.sort-deck in .understory/vault_config.json")
        return deck

    def new_today(self) -> Dict[str, int]:
        start, end = waking_day_bounds(self.today, self.now_ts)
        return ss.new_cards_introduced(self.store, start, end)

    def sized(self, budget: Optional[DayBudget], *, force: Optional[bool] = None,
              requested: Optional[float] = None) -> Tuple[float, Dict[str, Any]]:
        """Compute session target minutes from a `DayBudget` and recent committed sessions.

        `--minutes N` acts as a day-budget cap in `auto`/`plan`/`cockpit`/`review`
        (passed via `budget`, where `budget.remaining = max(0, N - done_minutes)`),
        whereas `request` passes `requested=budget.minutes` so `--minutes N` sizes
        that explicit request session directly.

        When `req <= 0` (`budget.remaining == 0` unless overridden):
        - `force=False`: returns `0.0` (`floor_items=0`).
        - `force=True` with `--minutes N` (`budget.source == "argument"`): sizes
          `budget.minutes` as a forced session.
        - `force=True` without `--minutes N`: bypasses the exhausted-day cap and
          falls back to the recent-session evidence median (`requested=None`).

        When `req > 0`: caps at `min(req, evidence)` unless `force=True`, which
        ignores `req` and uses the full evidence median.
        """
        with self.store.get_connection() as conn:
            recent = planner.recent_session_minutes(conn, self.params)
        use_force = self.params.force_budget if force is None else bool(force)
        if budget is None:
            minutes, sizing = planner.size_minutes(None, recent, self.params, floor=True, force=use_force)
            sizing.update({"day_budget": None, "done_minutes": None, "remaining": None, "budget_unit": "clock"})
            return minutes, sizing

        req = budget.remaining if requested is None else float(requested)
        if req <= 0.0:
            if not use_force:
                minutes, sizing = planner.size_minutes(0.0, recent, self.params, floor=False, force=False)
            elif budget.source == "argument":
                minutes, sizing = planner.size_minutes(budget.minutes, recent, self.params, floor=False, force=True)
            else:
                minutes, sizing = planner.size_minutes(None, recent, self.params, floor=not budget.explicit, force=False)
                sizing["forced"] = True
        else:
            minutes, sizing = planner.size_minutes(req, recent, self.params, floor=not budget.explicit, force=use_force)
        sizing.update({
            "day_budget": round(budget.minutes, 2),
            "done_minutes": round(budget.done_minutes, 2),
            "remaining": round(budget.remaining, 2),
            "budget_unit": budget.unit,
        })
        return minutes, sizing

    def intent(self) -> Dict[str, Any]:
        return ag.load_daily_intent(self.vault, self.today)

    def day_budget(self, explicit_minutes: Optional[float] = None) -> DayBudget:
        """Minutes for today: CLI argument -> daily note `study-budget:` ->
        uncalibrated planned Retrieval capacity -> default. Subtracts clock
        minutes already done in this Waking Day."""
        daily = ledger.daily_frontmatter(self.vault, self.today)
        if explicit_minutes is not None:
            minutes, source = float(explicit_minutes), "argument"
        else:
            raw_budget = daily.get("study-budget")
            try:
                parsed = float(raw_budget) if raw_budget is not None and not isinstance(raw_budget, bool) else None
            except (TypeError, ValueError):
                parsed = None
            if parsed is not None and math.isfinite(parsed) and parsed >= 0:
                minutes, source = parsed, "daily-note"
            elif (self.vault / ledger.ATLAS).is_file() or any(
                k in daily for k in ("day-profile", "day-load", "day-kind", "capacity")
            ):
                cap = ledger.planned_capacity(self.vault, self.today, self.params)
                minutes, source = float(cap["containers"]["retrieval"]), "capacity"
            else:
                minutes, source = float(self.params.default_budget_minutes), "default"
        done_minutes = float(ledger.waking_day_study(self.vault, self.today)["minutes"])
        remaining = max(0.0, round(minutes - done_minutes, 4))
        return DayBudget(
            minutes=minutes,
            source=source,
            explicit=source in ("argument", "daily-note"),
            done_minutes=done_minutes,
            remaining=remaining,
            unit="clock",
        )

    def sectors(self, items, agenda) -> Dict[str, frozenset]:
        out: Dict[str, frozenset] = {}
        for cpnt in agenda.checkpoints:
            if cpnt.sector == "need":
                continue
            ids = frozenset(i.card_id for i in items if ag.item_in_scope(i, cpnt.covers))
            out[cpnt.sector] = out.get(cpnt.sector, frozenset()) | ids
        return out

    def auto_plan(self, items, agenda, scored, budget: DayBudget, seed: int,
                  force: Optional[bool] = None) -> SessionPlan:
        minutes, sizing = self.sized(budget, force=force)
        return cp.compose_auto(scored, minutes, self.now_ts, seed, self.params,
                               groups=self.groups(), new_today=self.new_today(),
                               sectors=self.sectors(items, agenda), agenda=agenda, sizing=sizing)

    def read_meta(self, key: str) -> Optional[str]:
        with self.store.get_connection() as conn:
            row = conn.execute("SELECT value FROM srs_sync_meta WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else None

    def write_meta(self, key: str, value: str) -> None:
        with self.store.get_connection() as conn:
            conn.execute("INSERT OR REPLACE INTO srs_sync_meta (key, value, updated_at) VALUES (?, ?, ?)",
                         (key, value, self.now_ts))
            conn.commit()

    def weights_age_days(self) -> Optional[float]:
        raw = self.read_meta(WEIGHTS_KEY)
        return None if raw is None else max(0.0, (self.now_ts - int(raw)) / 86400.0)

    def scopes(self, items, agenda) -> Dict[str, frozenset]:
        """`pursuit:<key>` -> card ids inside any checkpoint of that pursuit."""
        by_pursuit: Dict[str, set] = {}
        for cpnt in agenda.checkpoints:
            ids = by_pursuit.setdefault(cpnt.pursuit_id, set())
            ids.update(i.card_id for i in items if ag.item_in_scope(i, cpnt.covers))
        scopes: Dict[str, frozenset] = {}
        for p in ag.find_pursuits(self.vault):
            ids = frozenset(by_pursuit.get(p["pursuit_id"], ()))
            for key in {p["pursuit_id"].lower(), *p["keys"]}:
                scopes[f"pursuit:{key}"] = ids
        return scopes

    def rows(self, card_ids: Sequence[str]) -> Dict[str, Dict[str, Any]]:
        if not card_ids:
            return {}
        marks = ",".join("?" for _ in card_ids)
        with self.store.get_connection() as conn:
            found = conn.execute(
                f"SELECT card_id, kind, deck, doc_path, question, answer, state, reps, lapses "
                f"FROM srs_cards WHERE card_id IN ({marks})", list(card_ids)).fetchall()
        return {r["card_id"]: dict(r) for r in found}


def resolve_pursuit_scope(ctx: Context, items, agenda, key: str) -> frozenset:
    scopes = ctx.scopes(items, agenda)
    scope = scopes.get(f"pursuit:{key.lower()}")
    if scope is None:
        known = sorted(k.split(":", 1)[1] for k in scopes)
        raise CommandError(f"unknown pursuit {key!r}; known: {', '.join(known)}")
    return scope


def resolve_anchor(ctx: Context, items, scored, anchor: str) -> str:
    ids = {s.item.card_id for s in scored}
    if anchor in ids:
        return anchor
    index = ag.build_note_index(ctx.vault)
    path = index.resolve(anchor)
    if path is None:
        raise CommandError(f"cannot resolve anchor {anchor!r} to an item or note")
    concept_id = st.concept_card_id(path)
    if concept_id in ids:
        return concept_id
    in_note = [s for s in scored if s.item.doc_path == path]
    if not in_note:
        raise CommandError(f"note {path!r} has no study items; run `study_cli.py sync` or add cards")
    return in_note[0].item.card_id


# ── payload helpers ──────────────────────────────────────────────────────

def plan_payload(ctx: Context, plan: SessionPlan, agenda=None) -> Dict[str, Any]:
    rows = ctx.rows(plan.card_ids())
    by_kind: Dict[str, int] = {}
    for row in rows.values():
        by_kind[row["kind"]] = by_kind.get(row["kind"], 0) + 1
    bundles = []
    for b in plan.bundles:
        slots = []
        for s in b.slots:
            row = rows.get(s.card_id, {})
            si = plan.scored.get(s.card_id)
            slots.append({
                "role": s.role,
                "card_id": s.card_id,
                "kind": row.get("kind"),
                "deck": row.get("deck"),
                "doc_path": row.get("doc_path"),
                "question": row.get("question"),
                "answer": row.get("answer"),
                "new": row.get("reps", 0) == 0,
                "reason": plan.reasons.get(s.card_id),
                "score": None if si is None else round(si.score, 6),
                "recall_now": None if si is None else round(si.recall_now, 4),
            })
        bundles.append({"bundle_id": b.bundle_id, "kind": b.kind, "label": b.label,
                        "est_minutes": round(b.est_minutes, 2), "slots": slots})
    payload = {
        "session_id": plan.session_id,
        "mode": plan.mode,
        "profile": ctx.shape["profile"],
        "load": ctx.shape["load"],
        "seed": plan.seed,
        "budget_minutes": round(plan.budget_minutes, 2),
        "est_minutes": round(sum(b.est_minutes for b in plan.bundles), 2),
        "deadline_ts": plan.deadline_ts,
        "counts": by_kind,
        "bundles": bundles,
        "blocks": [{"block_id": k.block_id, "bundle_ids": list(k.bundle_ids), "items": k.items,
                    "est_minutes": round(k.est_minutes, 2)} for k in plan.blocks],
        "sizing": plan.sizing,
        "notes": list(plan.notes),
    }
    if agenda is not None:
        payload["warnings"] = list(agenda.warnings)
    return payload


def why_item(ctx: Context, card_id: str) -> Dict[str, Any]:
    items, agenda, scored = ctx.scored()
    match = next((s for s in scored if s.item.card_id == card_id), None)
    if match is None:
        raise CommandError(f"no scored item {card_id!r} (unknown or suspended)")
    rank = next(i for i, s in enumerate(scored) if s.item.card_id == card_id) + 1
    out = to_jsonable(match)
    out["rank"] = rank
    out["of"] = len(scored)
    return out


# ── commands ─────────────────────────────────────────────────────────────

def cmd_sync(args) -> Dict[str, Any]:
    ctx = Context(args)
    return st.sync_all(ctx.store, ctx.vault, ctx.now_ts)


def cmd_plan(args) -> Dict[str, Any]:
    ctx = Context(args)
    committed = ss.commit_stale(ctx.store, ctx.now_ts, ctx.params.auto_commit_after_hours)
    items, agenda, scored = ctx.scored()
    budget = ctx.day_budget(args.minutes)
    force = getattr(args, "force", None)
    plan = ctx.auto_plan(items, agenda, scored, budget, args.seed, force=force)
    payload = plan_payload(ctx, plan, agenda)
    payload["auto_committed_sessions"] = committed
    payload["budget_source"] = budget.source
    payload["study_output"] = ctx.intent()["output"]
    payload["checkpoints"] = [
        {"pursuit_id": c.pursuit_id, "event": c.event, "start": c.start.isoformat(),
         "end": c.end.isoformat() if c.end else None,
         "weight": round(ag.effective_weight(agenda, c), 4), "sector": c.sector}
        for c in agenda.checkpoints
    ]
    return payload


def cmd_compose(args) -> Dict[str, Any]:
    """Compose and persist a study session (`auto`, `request`, `exam`, or `sort`).

    `--minutes N` sets a day-budget cap in `auto` and `exam` (from which clock
    minutes already logged today are subtracted to yield `remaining`), whereas in
    `request` `--minutes N` sizes the explicit request session directly. At
    `remaining == 0` (unless `sort`, or `request` with `--minutes N`), normal
    runs raise `"daily budget exhausted"`, while `--force` falls back to
    recent-session evidence (or `--minutes N` if supplied).
    """
    ctx = Context(args)
    committed = ss.commit_stale(ctx.store, ctx.now_ts, ctx.params.auto_commit_after_hours)
    items, agenda, scored = ctx.scored()
    budget = ctx.day_budget(args.minutes)
    force = getattr(args, "force", None)
    use_force = ctx.params.force_budget if force is None else bool(force)
    if args.mode == "sort":
        sized, sizing = ctx.sized(None, force=force)
    elif args.mode == "request":
        req_override = budget.minutes if args.minutes is not None else None
        sized, sizing = ctx.sized(budget, force=force, requested=req_override)
    else:
        sized, sizing = ctx.sized(budget, force=force)

    if args.mode != "sort" and budget.remaining <= 0 and not use_force and not (
        args.mode == "request" and args.minutes is not None
    ):
        raise CommandError("daily budget exhausted")

    if args.mode == "auto":
        plan = ctx.auto_plan(items, agenda, scored, budget, args.seed, force=force)
    elif args.mode == "request":
        if not args.anchor:
            raise CommandError("--anchor is required for --mode request")
        anchor_id = resolve_anchor(ctx, items, scored, args.anchor)
        slots = [s.strip() for s in (args.slots or "").split(",") if s.strip()]
        plan = cp.compose_request(scored, anchor_id, slots, args.per_slot, args.rounds,
                                  ctx.now_ts, args.seed, ctx.params,
                                  scopes=ctx.scopes(items, agenda), groups=ctx.groups())
        plan = cp.fit_to_minutes(plan, sized, ctx.params, sizing)
    elif args.mode == "exam":
        if not args.pursuit:
            raise CommandError("--pursuit is required for --mode exam")
        scope = resolve_pursuit_scope(ctx, items, agenda, args.pursuit)
        plan = cp.compose_exam(scored, scope, sized, ctx.now_ts, args.seed, ctx.params)
        plan = dataclasses.replace(plan, sizing=dict(sizing, floor_items=0))  # a timed exam keeps its clock
    else:
        plan = cp.compose_sort(items, ctx.sort_deck(args.deck), args.limit, ctx.now_ts, args.seed, ctx.params,
                               minutes=sized, sizing=sizing)
    if not plan.bundles:
        raise CommandError("nothing to study for this request")
    ss.save_session(ctx.store, plan)
    payload = plan_payload(ctx, plan, agenda)
    payload["auto_committed_sessions"] = committed
    payload["budget_source"] = budget.source
    return payload


def _bundle_share(plan: Dict[str, Any], card_id: str, total_s: float,
                  kinds: Dict[str, str], params: StudyParams) -> float:
    for b in plan.get("bundles", []):
        ids = [s["card_id"] for s in b["slots"]]
        if card_id in ids:
            parts = rt.split_latency(total_s, [kinds[i] for i in ids], params)
            return parts[ids.index(card_id)]
    raise CommandError(f"item {card_id!r} is not in this session")


def cmd_grade(args) -> Dict[str, Any]:
    ctx = Context(args)
    session = ss.load_session(ctx.store, args.session)
    if session is None:
        raise CommandError(f"unknown session {args.session!r}")
    row = ctx.rows([args.item]).get(args.item)
    if row is None:
        raise CommandError(f"unknown item {args.item!r}")
    if (args.verdict is None) == (args.rating is None):
        raise CommandError("pass exactly one of --verdict (agent) or --rating (self)")

    if args.verdict is not None:
        try:
            verdict = rt.verdict_from_dict(json.loads(args.verdict))
        except json.JSONDecodeError as exc:
            raise CommandError(f"--verdict is not valid JSON: {exc}") from exc
        if args.bundle_latency_s is not None:
            plan_ids = [s["card_id"] for b in session["plan"]["bundles"] for s in b["slots"]]
            kinds = {cid: r["kind"] for cid, r in ctx.rows(plan_ids).items()}
            share = _bundle_share(session["plan"], args.item, args.bundle_latency_s, kinds, ctx.params)
            verdict = dataclasses.replace(verdict, latency_s=share)
        rating = rt.derive_rating(verdict, row["kind"], ctx.params)
        grader, latency_s = "agent", verdict.latency_s
    else:
        verdict, rating, grader = None, args.rating, "self"
        latency_s = args.latency_s or 0.0

    grade_id = ss.record_grade(
        ctx.store, session_id=args.session, card_id=args.item, grader=grader,
        rating=rating, verdict=verdict, rationale=args.rationale or "",
        rubric=args.rubric or "", confidence=args.confidence,
        latency_ms=int(round(latency_s * 1000)), now_ts=ctx.now_ts, commit=True)
    grade = ss.get_grade(ctx.store, grade_id)
    return {"grade_id": grade_id, "card_id": args.item, "grader": grader,
            "rating": rating, "rating_name": RATING_NAMES[rating],
            "verdict": to_jsonable(verdict) if verdict else None, "status": grade.status,
            "review_id": grade.review_id}


def cmd_override(args) -> Dict[str, Any]:
    ctx = Context(args)
    new_id = ss.override_grade(ctx.store, args.grade, args.rating, args.note or "", ctx.now_ts)
    return {"grade_id": new_id, "supersedes": args.grade, "rating": args.rating,
            "rating_name": RATING_NAMES[args.rating], "status": ss.get_grade(ctx.store, new_id).status}


def cmd_commit(args) -> Dict[str, Any]:
    ctx = Context(args)
    if ss.load_session(ctx.store, args.session) is None:
        raise CommandError(f"unknown session {args.session!r}")
    results = ss.commit_session(ctx.store, args.session, ctx.now_ts)
    return {"session_id": args.session, "committed": results}


def cmd_why(args) -> Dict[str, Any]:
    ctx = Context(args)
    if args.grade is not None:
        grade = ss.get_grade(ctx.store, args.grade)
        if grade is None:
            raise CommandError(f"unknown grade {args.grade}")
        out = to_jsonable(grade)
        out["rating_name"] = RATING_NAMES[grade.rating]
        return out
    return why_item(ctx, args.item)


def cmd_readiness(args) -> Dict[str, Any]:
    ctx = Context(args)
    items = st.load_items(ctx.store)
    agenda = ag.load_agenda(ctx.vault, ctx.today, ctx.params)
    pursuits = ag.find_pursuits(ctx.vault)
    key = args.pursuit.lower()
    match = next((p for p in pursuits if key == p["pursuit_id"].lower() or key in p["keys"]), None)
    if match is None:
        raise CommandError(f"unknown pursuit {args.pursuit!r}")
    out = []
    for c in agenda.checkpoints:
        if c.pursuit_id != match["pursuit_id"]:
            continue
        start = datetime.date.fromisoformat(args.date_from) if args.date_from else ctx.today
        end = (datetime.date.fromisoformat(args.date_to) if args.date_to
               else (c.end or c.start))
        days = max(0, (end - start).days)
        dates = [start + datetime.timedelta(days=i) for i in range(days + 1)]
        out.append({"event": c.event, "start": c.start.isoformat(),
                    "end": c.end.isoformat() if c.end else None,
                    "readiness": vl.readiness(items, c.covers, dates, ctx.params)})
    return {"pursuit_id": match["pursuit_id"], "checkpoints": out,
            "warnings": list(agenda.warnings)}



def cmd_radar(args) -> Dict[str, Any]:
    ctx = Context(args)
    items = st.load_items(ctx.store)
    agenda = ag.load_agenda(ctx.vault, ctx.today, ctx.params)
    feas = radar.feasibility(agenda, items, ctx.vault, ctx.today, ctx.params)
    radar.log_radar(ctx.store, ctx.today, feas["checkpoints"])
    weak = radar.weak_points(ctx.store, items, ctx.vault, ctx.now_ts, ctx.params)
    checkpoints = feas["checkpoints"]
    total = feas["total"]
    if getattr(args, "pursuit", None):
        key = args.pursuit.lower()
        pursuits = ag.find_pursuits(ctx.vault)
        match = next((p for p in pursuits if key == p["pursuit_id"].lower() or key in p["keys"]), None)
        target_pid = match["pursuit_id"] if match else args.pursuit
        checkpoints = [c for c in checkpoints if c["pursuit_id"].lower() == target_pid.lower()]
        total, containers = radar.summarize(checkpoints, feas["capacity"], ctx.params)
        feas = dict(feas, containers=containers)
    return {
        "checkpoints": checkpoints,
        "total": total,
        "containers": feas.get("containers", {}),
        "available": feas["available"],
        "concepts": weak["concepts"],
        "domains": weak["domains"],
        "suspects": weak["suspects"],
    }

def cmd_ledger(args) -> Dict[str, Any]:
    ctx = Context(args)
    day = datetime.date.fromisoformat(args.date) if args.date else ctx.today
    cap = ledger.capacity(ctx.vault, day, ctx.params)
    cap["forward_14d"] = ledger.forward_capacity(ctx.vault, day, ctx.params.radar_capacity_days, ctx.params)
    return cap


def cmd_actuals(args) -> Dict[str, Any]:
    """Read span-derived actuals without initializing or migrating any store."""
    vault = resolve_vault(getattr(args, "vault", None))
    day = datetime.date.fromisoformat(args.date) if args.date else operational_date(vault, parse_now(getattr(args, "now", None)))
    evidence = telemetry_port.compile_evidence(vault, day.isoformat(), day.isoformat())
    return {"date": day.isoformat(), "actuals": evidence["actuals"],
            "retrieval": evidence["retrieval"], "confirmed": ledger.read_actuals(vault, day),
            "to_draft": ["deep", "build", "maintenance"], "limitations": evidence["limitations"],
            "truncated": evidence["truncated"],
            "instructions": "Draft from cited spans; inspect underlying stores when truncated. Confirm with operator before writing actuals. No morning capacity forecast."}


def cmd_day(args) -> Dict[str, Any]:
    """Study counts for one Waking Day from srs_reviews and study_grades (read-only)."""
    vault = resolve_vault(getattr(args, "vault", None))
    vault_config.load(vault)  # a malformed vault config fails here too, not only in commands that use it
    day = datetime.date.fromisoformat(args.date) if args.date else operational_date(vault, parse_now(getattr(args, "now", None)))
    return ledger.waking_day_study(vault, day)


def cmd_repair_review_times(args) -> Dict[str, Any]:
    """Restamp committed reviews with their grade's answer time and replay FSRS (dry run by default)."""
    from study import repair
    vault = resolve_vault(getattr(args, "vault", None))
    path = vault / ".understory" / "srs.sqlite"
    if not path.is_file():
        raise CommandError(f"No study store at {path}")
    return repair.run(path, apply=args.apply, threshold=args.threshold_seconds)


def cmd_cockpit(args) -> Dict[str, Any]:
    ctx = Context(args)
    items, agenda, scored = ctx.scored()
    budget = ctx.day_budget(args.minutes)
    plan = ctx.auto_plan(items, agenda, scored, budget, args.seed,
                         force=getattr(args, "force", None))
    payload = plan_payload(ctx, plan, agenda)
    counts = payload["counts"]
    parts = [f"{counts[k]} {k}{'s' if counts[k] != 1 else ''}"
             for k in ("concept", "problem", "card") if counts.get(k)]
    upcoming = [c for c in agenda.checkpoints if (c.start - ctx.today).days >= 0]
    nxt = f" · next checkpoint: {upcoming[0].event} ({upcoming[0].start.isoformat()})" if upcoming else ""
    body = " · ".join(parts) if parts else "nothing due"
    planned = payload["sizing"].get("minutes", budget.remaining)
    line = f"**Study** (~{payload['est_minutes']:.0f} of {planned:.0f} retrieval min): {body}{nxt}"
    if budget.source == "default":
        line += " · default budget"
    output = ctx.intent()["output"]
    if output:
        line += f" · output: {output}"
    age = ctx.weights_age_days()
    if age is None:
        line += " · weights never confirmed"
    elif age > ctx.params.weights_reconfirm_days:
        line += f" · weights confirmed {age:.0f} days ago"
    if agenda.warnings:
        line += f" · {len(agenda.warnings)} agenda warning(s)"
    # Optional checkpoint feasibility remains available; morning container
    # forecasts and capacity arithmetic are retired from the daily cockpit.
    feas = radar.feasibility(agenda, items, ctx.vault, ctx.today, ctx.params)
    for cp_row in feas["checkpoints"]:
        if cp_row["status"] == "red":
            line += f" · radar: {cp_row['pursuit_id']} red"
    return {"line": line, "counts": counts, "est_minutes": payload["est_minutes"],
            "budget_source": budget.source, "sizing": payload["sizing"],
            "study_output": output,
            "weights_age_days": None if age is None else round(age, 1)}


def cmd_weights(args) -> Dict[str, Any]:
    ctx = Context(args)
    agenda = ag.load_agenda(ctx.vault, ctx.today, ctx.params)
    rows = []
    for hub in ag.find_pursuits(ctx.vault) + ag.find_interests(ctx.vault):
        pid = hub["pursuit_id"]
        try:
            base = float(hub["frontmatter"].get("study-weight", 1.0))
        except (TypeError, ValueError):
            base = 1.0
        rows.append({"id": pid, "sector": hub.get("sector", "need"), "path": hub["path"],
                     "study_weight": base, "weekly": agenda.weekly_weights.get(pid, 1.0),
                     "tilt": agenda.tilt.get(pid, 1.0)})
    if args.confirm:
        ctx.write_meta(WEIGHTS_KEY, str(ctx.now_ts))
    age = ctx.weights_age_days()
    return {"weights": rows, "confirmed_days_ago": None if age is None else round(age, 1),
            "stale": age is None or age > ctx.params.weights_reconfirm_days}


def _today_session(ctx: Context, args) -> str:
    """The session id to work on: --session, else today's open auto session,
    else a new auto plan saved now."""
    if getattr(args, "session", None):
        if ss.load_session(ctx.store, args.session) is None:
            raise CommandError(f"unknown session {args.session!r}")
        return args.session
    start, end = waking_day_bounds(ctx.today, ctx.now_ts)
    sid = ss.find_open_session(ctx.store, "auto", start, end)
    if sid:
        return sid
    ss.commit_stale(ctx.store, ctx.now_ts, ctx.params.auto_commit_after_hours)
    items, agenda, scored = ctx.scored()
    budget = ctx.day_budget(getattr(args, "minutes", None))
    force = getattr(args, "force", None)
    use_force = ctx.params.force_budget if force is None else bool(force)
    if budget.remaining <= 0 and not use_force:
        raise CommandError("daily budget exhausted")
    plan = ctx.auto_plan(items, agenda, scored, budget, args.seed, force=force)
    if not plan.bundles:
        raise CommandError("nothing to study today")
    ss.save_session(ctx.store, plan)
    return plan.session_id


def cmd_session(args) -> Dict[str, Any]:
    ctx = Context(args)
    if args.id:
        sid = args.id
    else:
        start, end = waking_day_bounds(ctx.today, ctx.now_ts)
        sid = ss.find_open_session(ctx.store, "auto", start, end)
        if sid is None:
            raise CommandError("no open auto session today; run `study_cli.py review` or `compose --mode auto`")
    session = ss.load_session(ctx.store, sid)
    if session is None:
        raise CommandError(f"unknown session {sid!r}")
    graded = ss.graded_card_ids(ctx.store, sid)
    ids = [s["card_id"] for b in session["plan"]["bundles"] for s in b["slots"]]
    rows = ctx.rows(ids)
    bundles, open_for_agent = [], 0
    for b in session["plan"]["bundles"]:
        slots = []
        for s in b["slots"]:
            row = rows.get(s["card_id"], {})
            status = graded.get(s["card_id"], "open")
            if status == "open" and row.get("kind") != "card":
                open_for_agent += 1
            slots.append({"role": s["role"], "card_id": s["card_id"], "kind": row.get("kind"),
                          "deck": row.get("deck"), "doc_path": row.get("doc_path"),
                          "question": row.get("question"), "answer": row.get("answer"),
                          "status": status})
        bundles.append({"bundle_id": b["bundle_id"], "kind": b["kind"], "label": b.get("label", ""),
                        "slots": slots})
    return {"session_id": sid, "mode": session["mode"], "ended": session["ended_ts"] is not None,
            "deadline_ts": session["deadline_ts"], "bundles": bundles,
            "open_for_agent": open_for_agent,
            "open_cards": sum(1 for b in bundles for sl in b["slots"]
                              if sl["kind"] == "card" and sl["status"] == "open")}


# ── interactive card review ──────────────────────────────────────────────

REVEAL_KEYS = (" ", "\r", "\n", "")


def cmd_review(args) -> Dict[str, Any]:
    ctx = Context(args)
    sid = _today_session(ctx, args)
    session = ss.load_session(ctx.store, sid)
    bundles = session["plan"]["bundles"]
    rows = ctx.rows([s["card_id"] for b in bundles for s in b["slots"]])
    done = ss.graded_card_ids(ctx.store, sid)
    card_bundles = [b for b in bundles if all(rows.get(s["card_id"], {}).get("kind") == "card"
                                              for s in b["slots"])]
    queue = [s["card_id"] for b in card_bundles for s in b["slots"] if s["card_id"] not in done]
    for_agent = len(bundles) - len(card_bundles)
    out = sys.stderr
    print(f"Session {sid}: {len(queue)} cards to review, {for_agent} bundle(s) left for vault:learn.",
          file=out)
    print("Space or Enter shows the answer; then 1 again · 2 hard · 3 good · 4 easy. s skips, q quits.",
          file=out)
    tally = {name: 0 for name in RATING_NAMES.values()}
    skipped = 0
    missed: List[str] = []
    quit_early = False
    for n, cid in enumerate(queue, 1):
        row = rows[cid]
        print(f"\n[{n}/{len(queue)}] {row['deck']}\n{_excerpt(row['question'])}", file=out, flush=True)
        started = time.monotonic()
        key = _read_key()
        while key not in REVEAL_KEYS + ("q", "s"):
            key = _read_key()
        if key == "q":
            quit_early = True
            break
        if key == "s":
            skipped += 1
            continue
        latency_ms = int((time.monotonic() - started) * 1000)
        print(f"  → {_excerpt(row['answer'], 8)}", file=out, flush=True)
        key = _read_key()
        while key not in ("1", "2", "3", "4", "q"):
            key = _read_key()
        if key == "q":
            quit_early = True
            break
        # Recall latency ends at reveal; practice time runs on to the rating.
        active_ms = int((time.monotonic() - started) * 1000)
        rating = int(key)
        if rating == 1:
            missed.append(cid)
        answered_ts = ctx.now_ts if args.now else int(time.time())
        grade_id = ss.record_grade(ctx.store, session_id=sid, card_id=cid, grader="self", rating=rating,
                                   rationale="terminal review", rubric="review", latency_ms=latency_ms,
                                   now_ts=answered_ts, commit=True)
        ss.record_activity(ctx.store, session_id=sid, card_id=cid, kind="review", ended_ts=answered_ts,
                           duration_ms=active_ms, grade_id=grade_id)
        tally[RATING_NAMES[rating]] += 1
    log_relearn = lambda cid, ms, outcome: ss.record_activity(
        ctx.store, session_id=sid, card_id=cid, kind="relearn", ended_ts=ctx.now_ts if args.now else int(time.time()),
        duration_ms=ms, outcome=outcome)
    relearned = 0 if quit_early else _relearn(rows, missed, out, log_relearn)
    graded = ss.graded_card_ids(ctx.store, sid)
    cards_left = sum(1 for b in card_bundles for s in b["slots"] if s["card_id"] not in graded)
    finished = cards_left == 0 and for_agent == 0
    commit_ts = ctx.now_ts if args.now else int(time.time())
    results = ss.commit_session(ctx.store, sid, commit_ts, end=finished)
    hint = ("session complete" if finished else
            f"continue with vault:learn (session {sid})" if cards_left == 0 else
            f"{cards_left} card(s) left; run review again")
    answered = sum(tally.values())  # each answer was committed as it was given
    print(f"\nCommitted {answered + len(results)} reviews {tally}. Next: {hint}.", file=out)
    # Keep raw answer latency in the immutable review log; report bounded
    # Retrieval time at the CLI seam just as the wake evidence compiler does.
    start_ts, end_ts = day_bounds(commit_ts)
    effective = ledger.retrieval_actuals(ctx.store, start_ts, end_ts)
    return {"effective_minutes": effective["effective_minutes"],
            "capped_reviews_count": effective["capped_reviews_count"],
            "session_id": sid, "reviewed": tally, "skipped": skipped, "committed": answered + len(results),
            "relearned": relearned,
            "cards_left": cards_left, "bundles_for_agent": for_agent, "ended": finished}


def _relearn(rows: Dict[str, Dict[str, Any]], missed: List[str], out, log=None, max_passes: int = RELEARN_MAX_PASSES) -> int:
    """Successive relearning: each missed card comes back until the operator
    gets it (y) or after max_passes. Nothing here reaches FSRS; the first
    rating, the miss, is what gets committed. `log(card_id, ms, outcome)`
    records each finished pass as practice time."""
    if not missed:
        return 0
    print(f"\nRelearning {len(missed)} missed card(s). After the answer: y = got it, n = again.", file=out)
    queue = [(cid, 1) for cid in missed]
    done = 0
    while queue:
        cid, attempt = queue.pop(0)
        row = rows[cid]
        print(f"\n[relearn] {_excerpt(row['question'])}", file=out, flush=True)
        started = time.monotonic()
        key = _read_key()
        while key not in REVEAL_KEYS + ("q",):
            key = _read_key()
        if key == "q":
            break
        print(f"  → {_excerpt(row['answer'], 8)}", file=out, flush=True)
        key = _read_key()
        while key not in ("y", "n", "q"):
            key = _read_key()
        if key == "q":
            break
        if log is not None:
            log(cid, int((time.monotonic() - started) * 1000), "got" if key == "y" else "again")
        if key == "y":
            done += 1
        elif attempt < max_passes:
            queue.append((cid, attempt + 1))
    return done


_MATH_SYMBOLS = {
    r"\leftrightarrow": "↔",
    r"\implies": "⇒",
    r"\iff": "⇔",
    r"\to": "→",
    r"\times": "×",
    r"\cdot": "·",
    r"\ast": "*",
    r"\pm": "±",
    r"\ge": "≥",
    r"\le": "≤",
    r"\ne": "≠",
    r"\approx": "≈",
    r"\in": "∈",
    r"\subset": "⊂",
    r"\cap": "∩",
    r"\mid": "|",
    r"\forall": "∀",
    r"\exists": "∃",
    r"\infty": "∞",
    r"\sum": "Σ",
    r"\Pi": "Π",
    r"\lfloor": "⌊",
    r"\rfloor": "⌋",
    r"\mu": "μ",
    r"\sigma": "σ",
    r"\beta": "β",
    r"\gamma": "γ",
    r"\pi": "π",
    r"\circ": "°",
    r"\quad": " ",
}


def _take_brace_arg(s: str, pos: int) -> Optional[Tuple[str, int]]:
    while pos < len(s) and s[pos] == " ":
        pos += 1
    if pos >= len(s) or s[pos] != "{":
        return None
    depth = 0
    for i in range(pos, len(s)):
        if s[i] == "{":
            depth += 1
        elif s[i] == "}":
            depth -= 1
            if depth == 0:
                return s[pos + 1 : i], i + 1
    return None


def _sub_cmd(s: str, cmd: str, arity: int, fn) -> str:
    needle = "\\" + cmd
    out: List[str] = []
    i = 0
    while i < len(s):
        idx = s.find(needle, i)
        if idx == -1:
            out.append(s[i:])
            break
        after = idx + len(needle)
        if after < len(s) and s[after].isalpha():
            out.append(s[i:after])
            i = after
            continue
        args: List[str] = []
        cur = after
        ok = True
        for _ in range(arity):
            parsed = _take_brace_arg(s, cur)
            if parsed is None:
                ok = False
                break
            arg, cur = parsed
            args.append(arg)
        if not ok:
            out.append(s[i:after])
            i = after
            continue
        out.append(s[i:idx])
        out.append(fn(*args))
        i = cur
    return "".join(out)


def _format_math_expr(expr: str) -> str:
    s = expr.strip()
    s = s.replace(r"\%", "%").replace(r"\$", "$").replace(r"\|", "‖").replace(r"\ ", " ")
    s = re.sub(r"\^\s*\{\s*\\circ\s*\}|\^\s*\\circ\b", "°", s)
    for _ in range(4):
        prev = s
        s = _sub_cmd(s, "frac", 2, lambda a, b: f"({a})/({b})" if any(c in a + b for c in " +-*/") else f"{a}/{b}")
        s = _sub_cmd(s, "binom", 2, lambda n, k: f"C({n}, {k})")
        s = _sub_cmd(s, "sqrt", 1, lambda x: f"√({x})" if any(c in x for c in " +-*/") else f"√{x}")
        s = _sub_cmd(s, "underline", 1, lambda x: f"[{x.strip()}]")
        s = _sub_cmd(s, "hat", 1, lambda x: f"{x}\u0302" if len(x) == 1 else f"hat({x})")
        for wrap in ("text", "mathbf", "mathcal", "mathbb"):
            s = _sub_cmd(s, wrap, 1, lambda x: x)
        if s == prev:
            break
    s = s.replace(r"\quad", " ")
    for k in sorted(_MATH_SYMBOLS, key=len, reverse=True):
        s = re.sub(re.escape(k) + r"(?![a-z])", _MATH_SYMBOLS[k], s)
    s = re.sub(r"\\(max|min|log|arg|dim|ker)(?![A-Za-z])", r"\1", s)
    s = re.sub(r"([_^])\{([^{}]+)\}", r"\1\2", s)
    s = re.sub(r"\s{2,}", " ", s)
    return s.strip()


def _render_terminal_math(text: str) -> str:
    if not text or ("$" not in text and "\\" not in text):
        return text
    out = re.sub(r"\$\$(.+?)\$\$", lambda m: _format_math_expr(m.group(1)), text, flags=re.S)
    out = re.sub(r"(?<!\$)\$(?!\$)([^\n$]+?)(?<!\$)\$(?!\$)", lambda m: _format_math_expr(m.group(1)), out)
    return out


def _excerpt(text: str, max_lines: int = 6) -> str:
    cleaned = _render_terminal_math(text or "")
    lines = [ln.rstrip() for ln in cleaned.strip().splitlines() if ln.strip()]
    shown = "\n    ".join(lines[:max_lines])
    return shown + ("\n    …" if len(lines) > max_lines else "")


# ── interactive sort pass ────────────────────────────────────────────────

def _read_key() -> str:
    if not sys.stdin.isatty():
        line = sys.stdin.readline()
        return line.strip()[:1].lower() if line else "q"
    import termios
    import tty
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        ch = sys.stdin.read(1)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)
    return "q" if ch in ("\x03", "\x04") else ch.lower()


def _first_line(text: str, limit: int = 140) -> str:
    cleaned = _render_terminal_math(text or "")
    line = next((ln.strip() for ln in cleaned.splitlines() if ln.strip()), "")
    return line if len(line) <= limit else line[: limit - 1] + "…"


def cmd_sort(args) -> Dict[str, Any]:
    ctx = Context(args)
    items = st.load_items(ctx.store)
    sized, sizing = ctx.sized(None)
    deck = ctx.sort_deck(args.deck)
    plan = cp.compose_sort(items, deck, args.limit, ctx.now_ts, args.seed, ctx.params,
                           minutes=None if args.limit is not None else sized, sizing=sizing)
    if not plan.bundles:
        raise CommandError(f"no new cards in decks starting with {deck!r}")
    ss.save_session(ctx.store, plan)
    rows = ctx.rows(plan.card_ids())
    total = len(plan.bundles)
    out = sys.stderr
    print(f"Sorting {total} new cards. Space/Enter reveals meaning; k = know it, j = don't, s = skip, q = quit.", file=out)
    tally = {"known": 0, "unknown": 0, "skipped": 0}
    for n, bundle in enumerate(plan.bundles, 1):
        cid = bundle.slots[0].card_id
        row = rows[cid]
        word = cp.vocab_word(row["question"]) or _first_line(row["question"])
        print(f"\n[{n}/{total}] {word}", file=out, flush=True)
        started = time.monotonic()
        key = _read_key()
        while key not in REVEAL_KEYS + ("k", "j", "s", "q"):
            key = _read_key()
        revealed = False
        if key in REVEAL_KEYS:
            revealed = True
            print(f"  → {_excerpt(row['answer'], 8)}", file=out, flush=True)
            key = _read_key()
            while key not in ("k", "j", "s", "q"):
                key = _read_key()
        if key == "q":
            break
        if key == "s":
            tally["skipped"] += 1
            continue
        latency_ms = int((time.monotonic() - started) * 1000)
        rating = SORT_KEYS[key]
        now_ts = ctx.now_ts if args.now else int(time.time())
        ss.record_grade(ctx.store, session_id=plan.session_id, card_id=cid, grader="self",
                        rating=rating, rationale="sort pass", rubric="sort",
                        latency_ms=latency_ms, now_ts=now_ts, commit=True)
        tally["known" if rating == 4 else "unknown"] += 1
        status = "✓ known" if rating == 4 else "✗ learn"
        print(f"  {status}" if revealed else f"  {status} — {_first_line(row['answer'])}", file=out)
    commit_ts = ctx.now_ts if args.now else int(time.time())
    results = ss.commit_session(ctx.store, plan.session_id, commit_ts)  # closes the session
    committed = tally["known"] + tally["unknown"] + len(results)
    print(f"\nCommitted {committed} cards: {tally}", file=out)
    return {"session_id": plan.session_id, "tally": tally, "committed": committed}


def cmd_serve(args) -> Dict[str, Any]:
    import webbrowser
    import study_server

    vault = resolve_vault(getattr(args, "vault", None))
    fixed_now = parse_now(args.now) if getattr(args, "now", None) else None
    try:
        server, _ = study_server.create_server(
            vault,
            host=args.host,
            port=args.port,
            now_ts=fixed_now,
        )
    except OSError as exc:
        raise CommandError(f"could not bind study dashboard on {args.host}:{args.port or 'default'}: {exc}") from exc
    host, port = server.server_address[0], server.server_address[1]
    url = f"http://{host}:{port}/"
    print(f"Study Dashboard serving {vault} at {url} (Ctrl-C to stop)", file=sys.stderr, flush=True)
    if not args.no_open:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return {"url": url, "vault": str(vault), "stopped": True}


# ── parser ───────────────────────────────────────────────────────────────

COMMANDS = {
    "sync": cmd_sync, "plan": cmd_plan, "compose": cmd_compose, "grade": cmd_grade,
    "override": cmd_override, "commit": cmd_commit, "why": cmd_why,
    "readiness": cmd_readiness, "sort": cmd_sort, "cockpit": cmd_cockpit,
    "review": cmd_review, "session": cmd_session, "weights": cmd_weights, "radar": cmd_radar,
    "ledger": cmd_ledger, "actuals": cmd_actuals, "day": cmd_day,
    "repair-review-times": cmd_repair_review_times, "serve": cmd_serve,
}


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--vault", help="vault root (default: auto-detect)")
    common.add_argument("--now", help="epoch seconds or ISO date/datetime (default: now)")
    common.add_argument("--json", action="store_true", help="print one JSON object")
    common.add_argument("--seed", type=int, default=0, help="tie-break seed (default 0)")

    parser = argparse.ArgumentParser(prog="study_cli.py", description="Study engine commands")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("sync", parents=[common], help="sync concept/problem items and concept links")

    p = sub.add_parser("plan", parents=[common], help="today's auto plan (not saved)")
    p.add_argument("--minutes", type=float)
    p.add_argument("--force", action=argparse.BooleanOptionalAction, default=None,
                   help="bypass evidence sizing cap and use full budget (default from StudyParams.force_budget)")

    p = sub.add_parser("compose", parents=[common], help="create and save a session")
    p.add_argument("--mode", choices=[m for m in MODES], default="auto")
    p.add_argument("--minutes", type=float)
    p.add_argument("--force", action=argparse.BooleanOptionalAction, default=None,
                   help="bypass evidence sizing cap and use full budget (default from StudyParams.force_budget)")
    p.add_argument("--anchor", help="request mode: card id, note name, or note path")
    p.add_argument("--slots", help="request mode: comma list of slots, e.g. concept,<slot>,pursuit:<pursuit>")
    p.add_argument("--per-slot", type=int, default=1)
    p.add_argument("--rounds", type=int, default=1)
    p.add_argument("--pursuit", help="exam mode: pursuit id, alias, or folder name")
    p.add_argument("--deck", help="sort mode: deck prefix (default: study.sort-deck in vault config)")
    p.add_argument("--limit", type=int)

    p = sub.add_parser("grade", parents=[common], help="record a pending grade")
    p.add_argument("--session", required=True)
    p.add_argument("--item", required=True)
    p.add_argument("--verdict", help='agent verdict JSON: {"result": "correct", "hints_used": 0, "latency_s": 40}')
    p.add_argument("--rating", type=int, choices=[1, 2, 3, 4], help="self-grade")
    p.add_argument("--rationale")
    p.add_argument("--rubric")
    p.add_argument("--confidence", type=float)
    p.add_argument("--latency-s", type=float)
    p.add_argument("--bundle-latency-s", type=float,
                   help="total time for a nested bundle; split across its parts by cost")

    p = sub.add_parser("override", parents=[common], help="supersede a pending grade")
    p.add_argument("--grade", type=int, required=True)
    p.add_argument("--rating", type=int, choices=[1, 2, 3, 4], required=True)
    p.add_argument("--note")

    p = sub.add_parser("commit", parents=[common], help="apply pending grades to FSRS")
    p.add_argument("--session", required=True)

    p = sub.add_parser("why", parents=[common], help="score breakdown or grade rationale")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--item")
    g.add_argument("--grade", type=int)

    p = sub.add_parser("readiness", parents=[common], help="predicted recall per day")
    p.add_argument("--pursuit", required=True)
    p.add_argument("--from", dest="date_from")
    p.add_argument("--to", dest="date_to")

    p = sub.add_parser("sort", parents=[common], help="interactive sorting pass over new cards")
    p.add_argument("--deck", help="deck prefix (default: study.sort-deck in vault config)")
    p.add_argument("--limit", type=int)

    p = sub.add_parser("cockpit", parents=[common], help="one markdown line for the daily note")
    p.add_argument("--minutes", type=float)
    p.add_argument("--force", action=argparse.BooleanOptionalAction, default=None,
                   help="bypass evidence sizing cap and use full budget (default from StudyParams.force_budget)")

    p = sub.add_parser("ledger", parents=[common], help="capacity per container for a day (ADR-0028)")
    p.add_argument("--date")
    p = sub.add_parser("actuals", parents=[common], help="span-derived actuals for the wake debrief")
    p.add_argument("--date")
    p = sub.add_parser("day", parents=[common], help="reviews, items by kind and minutes for a Waking Day (read-only)")
    p.add_argument("--date", help="YYYY-MM-DD (default: today)")
    p = sub.add_parser("repair-review-times", parents=[common],
                       help="restamp reviews committed late with their answer time and replay FSRS (dry run unless --apply)")
    p.add_argument("--apply", action="store_true", help="write the corrected reviews and card states (takes a backup first)")
    p.add_argument("--threshold-seconds", type=int, default=600, help="only repair gaps larger than this (default 600)")
    p_radar = sub.add_parser("radar", parents=[common], help="feasibility and weak points radar")
    p_radar.add_argument("--pursuit", help="pursuit id or alias (optional)")

    p = sub.add_parser("review", parents=[common], help="interactive terminal review of today's cards")
    p.add_argument("--session", help="session id (default: today's open auto session, else a new one)")
    p.add_argument("--minutes", type=float)
    p.add_argument("--force", action=argparse.BooleanOptionalAction, default=None,
                   help="bypass evidence sizing cap and use full budget (default from StudyParams.force_budget)")

    p = sub.add_parser("session", parents=[common], help="a session with per-item grading status")
    p.add_argument("--id", help="session id (default: today's open auto session)")

    p = sub.add_parser("weights", parents=[common], help="show study weights; --confirm records a re-check")
    p.add_argument("--confirm", action="store_true")

    p = sub.add_parser("serve", parents=[common], help="start the local Study Dashboard web server (127.0.0.1)")
    p.add_argument("--host", default="127.0.0.1", help="loopback bind address (default 127.0.0.1)")
    p.add_argument("--port", type=int, help="TCP port (default from vault_config dashboard.port or 47321)")
    p.add_argument("--no-open", action="store_true", help="do not open a browser tab automatically")
    return parser


def render_text(command: str, payload: Dict[str, Any]) -> str:
    if command == "radar":
        lines = [f"{'Checkpoint':<30} {'Date':<12} {'Readiness':>9}  {'Review/day':>10}  {'New/day':>8}  {'(into)':<8} {'Status'}",
                 "-" * 92]
        for cp in payload.get("checkpoints", []):
            name = cp.get("event", "")
            name = name if len(name) <= 30 else name[:28] + ".."
            lines.append(f"{name:<30} {cp.get('date', ''):<12} {cp.get('readiness', 0.0) * 100:>8.1f}%  "
                         f"{cp.get('review_min_per_day', 0.0):>10.1f}  {cp.get('new_material_min_per_day', 0.0):>8.1f}  "
                         f"{cp.get('new_material_container', 'deep'):<8} {cp.get('status', '')}")
        tot = payload.get("total", {})
        if tot:
            lines.append("-" * 92)
            lines.append(f"{'Total':<30} {'':<12} {'':>9}  {tot.get('review_min_per_day', 0.0):>10.1f}  "
                         f"{tot.get('new_material_min_per_day', 0.0):>8.1f}  {'':<8} {tot.get('status', '')}")
        conts = payload.get("containers", {})
        if conts:
            lines.append("\nContainers (demand / capacity, min/day over the next 14 days):")
            for name, row in conts.items():
                lines.append(f"  {name:<12} {row['demand']:>6.1f} / {row['capacity']:>6.1f}  {row['status']}")
        concepts = payload.get("concepts", [])
        if concepts:
            lines.append("\nTop weak concepts:")
            for c in concepts[:5]:
                lines.append(f"  {c['concept']}: lapses={c['lapses']} again_rate={c['again_rate']*100:.1f}% errors={c.get('error_classes', {})}")
        domains = payload.get("domains", [])
        if domains:
            lines.append("\nTop weak domains:")
            for d in domains[:5]:
                lines.append(f"  {d['domain']}: lapses={d['lapses']} again_rate={d['again_rate']*100:.1f}% errors={d.get('error_classes', {})}")
        if not concepts and not domains:
            lines.append("\nWeak points: no signal yet (needs lapses or graded reviews).")
        suspects = payload.get("suspects", [])
        if suspects:
            lines.append("\nPrerequisite suspects:")
            for s in suspects[:5]:
                lines.append(f"  {s['concept']}: {s['count']} failure(s)")
        return "\n".join(lines)
    if command == "cockpit":
        return payload["line"]
    if command == "repair-review-times":
        lines = [("DRY RUN: nothing written. " if payload["dry_run"] else f"APPLIED (backup {payload.get('backup')}). ")
                 + f"{payload['affected_reviews']} review(s) stamped >{payload['threshold_seconds']}s from their grade; "
                 f"{len(payload['cards'])} card(s) replayed, {len(payload['skipped'])} skipped."]
        for c in payload["cards"]:
            lines.append(f"  {c['card_id']} {c['question']!r}: stability {c['old']['stability']:.2f} -> {c['new']['stability']:.2f}, "
                         f"difficulty {c['old']['difficulty']:.2f} -> {c['new']['difficulty']:.2f}, "
                         f"due {c['old']['due']} -> {c['new']['due']} ({c['due_shift_days']:+.1f}d)")
        for sk in payload["skipped"]:
            lines.append(f"  SKIPPED {sk['card_id']}: {sk['reason']}")
        if payload["dry_run"] and payload["cards"]:
            lines.append("Re-run with --apply to write.")
        return "\n".join(lines)
    if command == "day":
        items = payload["items"]
        kinds = ", ".join(f"{items[k]} {k}" for k in ("card", "concept", "problem"))
        n = payload["reviews"]
        return (f"{payload['date']}: {n} review{'s' if n != 1 else ''} ({kinds}), {payload['minutes']} min"
                f"; grades {payload['grades']['committed']} committed, {payload['grades']['pending']} pending")
    if command in ("plan", "compose"):
        lines = [f"{payload['mode']} session {payload['session_id']} — "
                 f"~{payload['est_minutes']} of {payload['budget_minutes']} min"]
        for b in payload["bundles"]:
            label = f" [{b['label']}]" if b["label"] else ""
            lines.append(f"  {b['bundle_id']} {b['kind']}{label} ~{b['est_minutes']} min")
            for s in b["slots"]:
                q = _first_line(s["question"] or "", 90)
                lines.append(f"    {s['role']:<10} {s['kind'] or '?':<8} {q}")
        lines += [f"  note: {n}" for n in payload.get("notes", [])]
        lines += [f"  warning: {w}" for w in payload.get("warnings", [])]
        return "\n".join(lines)
    return json.dumps(payload, indent=2, sort_keys=True, default=str)


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        payload = COMMANDS[args.command](args)
    except (CommandError, ValueError, telemetry_port.TelemetryUnavailable) as exc:
        if args.json:
            print(json.dumps({"ok": False, "error": str(exc)}))
        else:
            print(f"error: {exc}", file=sys.stderr)
        return 2 if isinstance(exc, telemetry_port.TelemetryUnavailable) else 1
    if args.json:
        print(json.dumps({"ok": True, **payload}, sort_keys=True, default=str))
    else:
        print(render_text(args.command, payload))
    return 0


if __name__ == "__main__":
    sys.exit(main())
