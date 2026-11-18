"""study/ledger.py —— Mode ledger: capacity per container for a day (ADR-0028).

Capacity comes from the day's kind (campus, home, partner), plus commitments
that count toward a container, plus maintenance blocks, overridden by the
daily note, then scaled by calibration from confirmed evening actuals.
Retrieval actuals are computed from the study database with their sources so
the evening debrief can cite them. Pure functions of the vault, the database,
and a date.
"""

from __future__ import annotations

import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import frontmatter
from srs.db import SpacedRepetitionStore
from study.agenda import find_pursuits
from study.params import DEFAULT_PARAMS, StudyParams

MAX_ACTIVE_CARD_SECONDS = 300
# A mean latency is meant to describe recall speed, not how long the operator was
# away: one abandoned card at 15 min moves a 6.8 s median to a 35 s mean. Every
# latency that enters an average or median is capped here first.
MAX_AVERAGED_LATENCY_SECONDS = 60

CONTAINERS = ("deep", "build", "retrieval", "maintenance")
WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
ATLAS = "00_Life_Atlas.md"


def _fm(path: Path) -> Dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        return frontmatter.parse_note_header(path, max_bytes=None).frontmatter or {}
    except Exception:
        return {}


def daily_frontmatter(vault_root: Path, day: datetime.date) -> Dict[str, Any]:
    return _fm(Path(vault_root) / "40_Journal" / f"{day.isoformat()}.md")


def _num(value: Any) -> Optional[float]:
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if out >= 0 else None


def load_config(vault_root: Path, params: StudyParams = DEFAULT_PARAMS) -> Dict[str, Any]:
    """Day kinds, weekday defaults, and commitments: params defaults overridden
    by `day-kinds:`, `weekday-kinds:`, and `commitments:` in the Life Atlas."""
    fm = _fm(Path(vault_root) / ATLAS)
    kinds = {k: dict(v) for k, v in params.day_kind_defaults.items()}
    for name, mins in (fm.get("day-kinds") or {}).items():
        if isinstance(mins, dict):
            base = kinds.setdefault(str(name), {c: 0.0 for c in CONTAINERS})
            for c, v in mins.items():
                if c in CONTAINERS and _num(v) is not None:
                    base[c] = _num(v)
    weekday = dict(params.weekday_kind)
    for day, kind in (fm.get("weekday-kinds") or {}).items():
        if str(day).lower()[:3] in WEEKDAYS and str(kind) in kinds:
            weekday[str(day).lower()[:3]] = str(kind)
    commitments = [c for c in (fm.get("commitments") or []) if isinstance(c, dict)]
    return {"day_kinds": kinds, "weekday_kind": weekday, "commitments": commitments}


def normalize_counts(raw: Any) -> Dict[str, Optional[str]]:
    """`{deep: ECAI}`, `{presence}` (YAML: presence -> None), `[maintenance, presence]`,
    or `"deep"` -> {container: pursuit or None}."""
    if raw is None:
        return {}
    if isinstance(raw, str):
        return {raw.strip().lower(): None}
    if isinstance(raw, (list, tuple)):
        out: Dict[str, Optional[str]] = {}
        for x in raw:
            out.update(normalize_counts(x))
        return out
    if isinstance(raw, dict):
        return {str(k).strip().lower(): (str(v) if v not in (None, "") else None) for k, v in raw.items()}
    return {}


def _skipped(entry: Dict[str, Any], skip: Sequence[str]) -> bool:
    names = {str(s).strip().lower() for s in skip}
    return bool(entry.get("soft")) and ("soft" in names or str(entry.get("what", "")).strip().lower() in names)


def commitments_on(config: Dict[str, Any], day: datetime.date,
                   daily_fm: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Recurring commitments for this weekday plus the daily note's `events:`.
    Soft entries named in the daily note's `skip:` (or `skip: [soft]`) are
    returned with `skipped: True` and contribute nothing."""
    wd = WEEKDAYS[day.weekday()]
    skip = daily_fm.get("skip") or []
    if isinstance(skip, str):
        skip = [skip]
    out: List[Dict[str, Any]] = []
    for c in config["commitments"]:
        raw_days = c.get("days") or []
        if isinstance(raw_days, str):
            raw_days = [raw_days]
        days = [str(d).lower()[:3] for d in raw_days]
        if wd not in days:
            continue
        out.append(_commitment(c, skipped=_skipped(c, skip), source="atlas"))
    for e in daily_fm.get("events") or []:
        if isinstance(e, dict):
            out.append(_commitment(e, skipped=False, source="daily"))
    return out


def _commitment(raw: Dict[str, Any], skipped: bool, source: str) -> Dict[str, Any]:
    return {"what": str(raw.get("what", "commitment")), "at": str(raw.get("at", "")),
            "minutes": _num(raw.get("minutes")) or 0.0, "counts": normalize_counts(raw.get("counts")),
            "soft": bool(raw.get("soft")), "skipped": skipped, "source": source,
            "frees": str(raw.get("frees")).strip().lower() if raw.get("frees") else None}


def maintenance_blocks_on(vault_root: Path, day: datetime.date) -> List[Dict[str, Any]]:
    """Milestones with `block:` minutes dated `day`, from every active pursuit."""
    out: List[Dict[str, Any]] = []
    for p in find_pursuits(vault_root):
        for m in p["frontmatter"].get("milestones") or []:
            if not isinstance(m, dict) or m.get("block") is None:
                continue
            d = m.get("date")
            if isinstance(d, datetime.datetime):
                d = d.date()
            if isinstance(d, str):
                try:
                    d = datetime.date.fromisoformat(d[:10])
                except ValueError:
                    continue
            if d != day or m.get("done"):
                continue
            out.append({"what": str(m.get("event", "maintenance")), "minutes": _num(m.get("block")) or 0.0,
                        "online": bool(m.get("online")), "pursuit": p["pursuit_id"]})
    return out


def day_kind(config: Dict[str, Any], day: datetime.date, daily_fm: Dict[str, Any]) -> str:
    kind = str(daily_fm.get("day-kind") or "").strip().lower()
    return kind if kind in config["day_kinds"] else config["weekday_kind"][WEEKDAYS[day.weekday()]]


def planned_capacity(vault_root: Path, day: datetime.date, params: StudyParams = DEFAULT_PARAMS,
                     config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Uncalibrated capacity for `day` with every contribution itemised."""
    config = config or load_config(vault_root, params)
    daily = daily_frontmatter(vault_root, day)
    kind = day_kind(config, day, daily)
    containers = {c: float(config["day_kinds"][kind].get(c, 0.0)) for c in CONTAINERS}
    sources: List[str] = [f"day kind '{kind}' defaults"]
    fixed = 0.0
    commitments = commitments_on(config, day, daily)
    for c in commitments:
        if c["skipped"]:
            # A skipped soft block can free its time into a named container.
            if c["frees"] in CONTAINERS:
                containers[c["frees"]] += c["minutes"]
                sources.append(f"skipped '{c['what']}' frees {c['minutes']:g} into {c['frees']}")
            continue
        fixed += c["minutes"]
        work = [k for k in c["counts"] if k in CONTAINERS]
        for container in work:
            share = c["minutes"] / len(work)  # one block, split across the containers it counts toward
            containers[container] += share
            sources.append(f"commitment '{c['what']}' adds {share:g} to {container}")
    blocks = maintenance_blocks_on(vault_root, day)
    for b in blocks:
        if b["online"]:
            continue
        fixed += b["minutes"]
        containers["maintenance"] += b["minutes"]
        sources.append(f"maintenance block '{b['what']}' adds {b['minutes']:g}")
    # The operator's numbers replace the computed totals: the morning check-in
    # shows totals that already include commitments, so adding them again
    # would double count.
    overrides = daily.get("capacity") or {}
    overrides = overrides if isinstance(overrides, dict) else {}
    for c, v in overrides.items():
        if c in CONTAINERS and _num(v) is not None:
            containers[c] = _num(v)
            sources.append(f"daily note capacity.{c} = {_num(v):g} (replaces the computed total)")
    budget = _num(daily.get("study-budget"))
    if budget is not None and "retrieval" not in overrides:
        containers["retrieval"] = budget
        sources.append(f"daily note study-budget = {budget:g} (retrieval)")
    return {"date": day.isoformat(), "day_kind": kind, "containers": containers,
            "fixed_minutes": fixed, "commitments": commitments, "maintenance_blocks": blocks,
            "sources": sources}


def read_actuals(vault_root: Path, day: datetime.date) -> Dict[str, float]:
    raw = daily_frontmatter(vault_root, day).get("actuals") or {}
    return {c: _num(v) for c, v in raw.items() if c in CONTAINERS and _num(v) is not None} \
        if isinstance(raw, dict) else {}


def calibration(vault_root: Path, day: datetime.date, params: StudyParams = DEFAULT_PARAMS,
                config: Optional[Dict[str, Any]] = None) -> Dict[str, Dict[str, Any]]:
    """Per container: actual/planned over the confirmed days in the window
    before `day`. Fewer than `calibration_min_days` days gives ratio 1."""
    config = config or load_config(vault_root, params)
    lo, hi = params.calibration_clamp
    out: Dict[str, Dict[str, Any]] = {}
    sums = {c: [0.0, 0.0, 0] for c in CONTAINERS}
    for i in range(1, params.calibration_window_days + 1):
        d = day - datetime.timedelta(days=i)
        actual = read_actuals(vault_root, d)
        if not actual:
            continue
        planned = planned_capacity(vault_root, d, params, config)["containers"]
        for c, v in actual.items():
            if planned.get(c, 0) > 0:
                sums[c][0] += v
                sums[c][1] += planned[c]
                sums[c][2] += 1
    for c, (act, plan, n) in sums.items():
        ratio = act / plan if n >= params.calibration_min_days and plan > 0 else 1.0
        out[c] = {"ratio": round(min(hi, max(lo, ratio)), 3), "days": n}
    return out


def capacity(vault_root: Path, day: datetime.date, params: StudyParams = DEFAULT_PARAMS,
             config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Planned capacity scaled by calibration; both are returned."""
    config = config or load_config(vault_root, params)
    plan = planned_capacity(vault_root, day, params, config)
    cal = calibration(vault_root, day, params, config)
    plan["planned"] = dict(plan["containers"])
    plan["calibration"] = cal
    plan["containers"] = {c: round(v * cal[c]["ratio"], 1) for c, v in plan["planned"].items()}
    return plan


def forward_capacity(vault_root: Path, start: datetime.date, days: int,
                     params: StudyParams = DEFAULT_PARAMS) -> Dict[str, float]:
    """Mean calibrated minutes per container over `days` days from `start`."""
    config = load_config(vault_root, params)
    cal = calibration(vault_root, start, params, config)
    days = max(1, days)
    totals = {c: 0.0 for c in CONTAINERS}
    for i in range(days):
        planned = planned_capacity(vault_root, start + datetime.timedelta(days=i), params, config)
        for c in CONTAINERS:
            totals[c] += planned["containers"][c] * cal[c]["ratio"]
    return {c: round(v / days, 1) for c, v in totals.items()}


def latency_summary(latencies_ms: Sequence[float]) -> Dict[str, Any]:
    """Mean and median seconds over measured (> 0) latencies, each capped at 60 s."""
    cap = MAX_AVERAGED_LATENCY_SECONDS
    seconds = sorted(min(ms / 1000.0, cap) for ms in latencies_ms if ms and ms > 0)
    if not seconds:
        return {"mean_latency_s": None, "median_latency_s": None, "latency_samples": 0}
    mid = len(seconds) // 2
    median = seconds[mid] if len(seconds) % 2 else (seconds[mid - 1] + seconds[mid]) / 2
    return {"mean_latency_s": round(sum(seconds) / len(seconds), 2), "median_latency_s": round(median, 2),
            "latency_samples": len(seconds)}


def _merge_intervals(intervals):
    merged = []
    for a, b in sorted((a, b) for a, b in intervals if b > a):
        if merged and a <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    return merged


def _overlap(merged, a, b):
    return sum(max(0, min(b, y) - max(a, x)) for x, y in merged if x < b and y > a)


def practice_windows(conn, low: int, high: int) -> List[Dict[str, Any]]:
    """Timed practice windows ending in [low, high), oldest first.

    One window per FSRS review: its `study_activity` duration (prompt to rating)
    when the terminal review logged one, else its recall latency (prompt to
    reveal), the only time older reviews and agent grades carry. Relearn passes
    add windows of their own and never count as reviews. `latency_ms` is the
    recall latency, None for a relearn pass. Read-only on any schema version.
    """
    timed = _has_table(conn, "study_activity")
    duration = "COALESCE(a.duration_ms, MAX(COALESCE(r.review_latency_ms, 0), 0))" if timed else "MAX(COALESCE(r.review_latency_ms, 0), 0)"
    join = "LEFT JOIN study_activity a ON a.review_id = r.review_id" if timed else ""
    windows = [{"source": "review", "card_id": r[0], "kind": r[1], "deck": r[2], "ts": r[3], "latency_ms": r[4], "ms": r[5]}
               for r in conn.execute(f"""
        SELECT r.card_id, c.kind, c.deck, r.review_timestamp, MAX(COALESCE(r.review_latency_ms, 0), 0), {duration}
        FROM srs_reviews r JOIN srs_cards c USING(card_id) {join}
        WHERE r.review_timestamp >= ? AND r.review_timestamp < ?
    """, (low, high))]
    if timed:
        windows += [{"source": "relearn", "card_id": r[0], "kind": r[1], "deck": r[2], "ts": r[3], "latency_ms": None, "ms": r[4]}
                    for r in conn.execute("""
            SELECT a.card_id, c.kind, c.deck, a.ended_ts, a.duration_ms
            FROM study_activity a JOIN srs_cards c USING(card_id)
            WHERE a.kind = 'relearn' AND a.ended_ts >= ? AND a.ended_ts < ?
        """, (low, high))]
    return sorted(windows, key=lambda w: w["ts"])


def retrieval_actuals(store: SpacedRepetitionStore, start_ts: int, end_ts: int,
                      max_active_card_seconds: int = MAX_ACTIVE_CARD_SECONDS,
                      idle_intervals=None) -> Dict[str, Any]:
    """Retrieval minutes in [start_ts, end_ts) from timed practice windows
    (`practice_windows`), with the sources a debrief should cite.

    `idle_intervals` ((start_ts, end_ts) pairs of recorded HID idle/sleep, ADR-0037)
    are subtracted from each window [end - duration, end] BEFORE the per-window
    cap. Without them the cap alone bounds an abandoned card.
    """
    merged = _merge_intervals(idle_intervals) if idle_intervals else []
    groups: Dict[Any, List[float]] = {}
    subtracted = 0.0
    capped = relearn = 0
    with store.get_connection() as conn:
        windows = practice_windows(conn, start_ts, end_ts)
        sessions = [r[0] for r in conn.execute("""
            SELECT DISTINCT session_id FROM study_grades
            WHERE status = 'committed' AND created_ts >= ? AND created_ts < ?
            ORDER BY session_id
        """, (start_ts, end_ts)).fetchall()] if _has_table(conn, "study_grades") else []
    for w in windows:
        seconds = w["ms"] / 1000.0
        idle = min(seconds, _overlap(merged, w["ts"] - seconds, w["ts"])) if merged else 0.0
        active = seconds - idle
        subtracted += idle
        capped += active > max_active_card_seconds
        entry = groups.setdefault((w["kind"], w["deck"]), [0, 0.0])
        if w["source"] == "review":
            entry[0] += 1
        else:
            relearn += 1
        entry[1] += min(active, max_active_card_seconds)
    rows = sorted(({"kind": k, "deck": d, "n": v[0], "ms": v[1] * 1000.0} for (k, d), v in groups.items()),
                  key=lambda row: -row["n"])
    latencies = [w["latency_ms"] for w in windows if w["source"] == "review"]
    minutes = sum(r["ms"] for r in rows) / 60000.0
    window = (f"per-window practice time (prompt to rating from study_activity, else review_latency_ms; "
              f"relearn passes included)")
    return {**latency_summary(latencies),
            "minutes": round(minutes, 1), "effective_minutes": round(minutes, 1),
            "capped_reviews_count": int(capped), "reviews": int(sum(r["n"] for r in rows)),
            "relearn_passes": relearn,
            "idle_subtracted_seconds": int(round(subtracted)),
            "by_deck": [{"kind": r["kind"], "deck": r["deck"], "reviews": r["n"],
                         "minutes": round(r["ms"] / 60000.0, 1)} for r in rows],
            "sessions": sessions,
            "basis": (f"{window} minus recorded idle/sleep intervals, then capped at {max_active_card_seconds}s; raw latency preserved"
                      if idle_intervals else
                      f"{window}, capped at {max_active_card_seconds}s; raw latency preserved; idle time unknown when unsampled")}


def waking_day_study(vault_root: Path, day: datetime.date,
                     max_active_card_seconds: int = MAX_ACTIVE_CARD_SECONDS) -> Dict[str, Any]:
    """Reviews, items by kind and minutes for one Waking Day, read-only.

    A review or grade belongs to the Waking Day that owns its timestamp
    (pulse_store.waking_day), so work after midnight counts toward the day the
    operator is still living. Nothing is initialised, migrated or written.
    """
    import pulse_store

    kinds = ("card", "concept", "problem")
    out: Dict[str, Any] = {
        "date": day.isoformat(), "reviews": 0, "items": {k: 0 for k in kinds},
        "reviews_by_kind": {k: 0 for k in kinds}, "minutes": 0.0, "capped_reviews": 0,
        "grades": {"committed": 0, "pending": 0}, "sessions": [], "relearn_passes": 0, **latency_summary([]),
        "basis": (f"srs_reviews and relearn passes attributed by timestamp to their Waking Day; minutes sum each practice "
                  f"window (prompt to rating from study_activity, else review_latency_ms) capped at {max_active_card_seconds}s; "
                  f"mean and median recall latency cap each review at "
                  f"{MAX_AVERAGED_LATENCY_SECONDS}s and skip unmeasured (0) latencies; "
                  "grades from study_grades by created_ts"),
    }
    path = Path(vault_root) / ".understory" / "srs.sqlite"
    # A Waking Day starts on its date and may run up to the 30 h session cap past midnight.
    low = int(datetime.datetime.combine(day, datetime.time()).timestamp())
    high = int(datetime.datetime.combine(day + datetime.timedelta(days=1), datetime.time()).timestamp()) \
        + pulse_store.MAX_SESSION_SECONDS
    cap_ms = max_active_card_seconds * 1000
    with pulse_store.existing(path) as db, pulse_store.day_resolver(vault_root) as owner:
        if db is None:
            return out
        today = day.isoformat()
        tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if {"srs_reviews", "srs_cards"} <= tables:
            seen: Dict[str, set] = {k: set() for k in kinds}
            milliseconds = 0
            latencies: List[float] = []
            for w in practice_windows(db, low, high):
                if owner(w["ts"]) != today or w["kind"] not in kinds:
                    continue
                milliseconds += min(w["ms"], cap_ms)
                out["capped_reviews"] += w["ms"] > cap_ms
                if w["source"] == "relearn":
                    out["relearn_passes"] += 1
                    continue
                out["reviews"] += 1
                out["reviews_by_kind"][w["kind"]] += 1
                seen[w["kind"]].add(w["card_id"])
                latencies.append(w["latency_ms"])
            out["items"] = {k: len(v) for k, v in seen.items()}
            out["minutes"] = round(milliseconds / 60000.0, 1)
            out.update(latency_summary(latencies))
        if "study_grades" in tables:
            sessions = set()
            for r in db.execute("""
                SELECT session_id, status, created_ts FROM study_grades
                WHERE status IN ('committed', 'pending') AND created_ts >= ? AND created_ts < ?
            """, (low, high)):
                if owner(r["created_ts"]) == today:
                    out["grades"][r["status"]] += 1
                    sessions.add(r["session_id"])
            out["sessions"] = sorted(sessions)
    return out


def _has_table(conn, name: str) -> bool:
    return conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone() is not None


def pursuit_draws(fm: Dict[str, Any]) -> Dict[str, float]:
    """`draws:` normalised to shares over containers; default all deep."""
    raw = fm.get("draws") or {}
    shares = {c: _num(v) for c, v in raw.items() if c in CONTAINERS and _num(v)} if isinstance(raw, dict) else {}
    total = sum(shares.values())
    return {c: v / total for c, v in shares.items()} if total > 0 else {"deep": 1.0}
