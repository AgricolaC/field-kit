"""study/ledger.py —— Mode ledger: capacity per container for a day (ADR-0028, ADR-0041).

Capacity resolves a day's shape from `day-profile:` x `day-load:` (with weekday
defaults and the 120-minute study minimum floor, or legacy `day-kind:` when
authored), plus commitments that count toward a container, plus maintenance
blocks, overridden by `capacity:` in the daily note, then scaled by calibration
from confirmed evening actuals. Retrieval actuals are computed from the study
database with their sources so the evening debrief can cite them. Pure
functions of the vault, the database, and a date.
"""

from __future__ import annotations

import contextlib
import datetime
import math
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import frontmatter
import telemetry_port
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
    if isinstance(value, bool):
        return None
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if math.isfinite(out) and out >= 0 else None


def _validate_mode_target(raw_mt: Any, deep_modes: Sequence[str]) -> Tuple[Optional[Dict[str, Any]], bool]:
    """Return (validated_mode_target, is_valid)."""
    if raw_mt is None:
        return None, True
    if not isinstance(raw_mt, dict):
        return None, False
    raw_modes = raw_mt.get("modes")
    if not isinstance(raw_modes, (list, tuple)) or not raw_modes:
        return None, False
    valid_modes = set(deep_modes)
    modes_list: List[str] = []
    for m in raw_modes:
        if not isinstance(m, str):
            return None, False
        norm = m.strip().lower()
        if norm not in valid_modes:
            return None, False
        modes_list.append(norm)
    raw_share = raw_mt.get("min_share")
    if isinstance(raw_share, (bool, str)) or not isinstance(raw_share, (int, float)):
        return None, False
    min_share = float(raw_share)
    if not (math.isfinite(min_share) and 0.0 <= min_share <= 1.0):
        return None, False
    return {"modes": tuple(modes_list), "min_share": min_share}, True


def load_config(vault_root: Path, params: StudyParams = DEFAULT_PARAMS) -> Dict[str, Any]:
    """Day profiles/loads, legacy day kinds, weekday defaults, and commitments:
    params defaults overridden by `day-profiles:`, `day-loads:`, `weekday-profiles:`,
    `weekday-loads:`, `day-kinds:`, `weekday-kinds:`, and `commitments:` in the Life Atlas."""
    fm = _fm(Path(vault_root) / ATLAS)
    warnings: List[str] = []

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

    profiles: Dict[str, Dict[str, Any]] = {
        name: {
            "shares": dict(spec["shares"]),
            "no_new_items": bool(spec.get("no_new_items", False)),
            "mode_target": dict(spec["mode_target"]) if isinstance(spec.get("mode_target"), dict) else None,
        }
        for name, spec in params.day_profiles.items()
    }
    raw_profiles = fm.get("day-profiles")
    if isinstance(raw_profiles, dict):
        for name, raw in raw_profiles.items():
            pname = str(name).strip().lower()
            if not isinstance(raw, dict):
                warnings.append(f"ignored day-profiles.{pname}: expected mapping")
                continue
            if "shares" in raw:
                raw_shares = raw.get("shares")
                if not isinstance(raw_shares, dict):
                    warnings.append(f"ignored day-profiles.{pname}: invalid shares")
                    continue
                extra_keys = set(raw_shares) - set(CONTAINERS)
            else:
                raw_shares = {k: v for k, v in raw.items() if k not in ("no_new_items", "mode_target")}
                extra_keys = set(raw_shares) - set(CONTAINERS)
            if extra_keys or not raw_shares:
                warnings.append(f"ignored day-profiles.{pname}: unknown or empty container shares")
                continue
            parsed_shares: Dict[str, float] = {}
            bad_val = False
            for c in CONTAINERS:
                if c in raw_shares:
                    v = _num(raw_shares[c])
                    if v is None:
                        bad_val = True
                        break
                    parsed_shares[c] = v
                else:
                    parsed_shares[c] = 0.0
            if bad_val or abs(sum(parsed_shares.values()) - 1.0) > 1e-4:
                warnings.append(f"ignored day-profiles.{pname}: shares do not sum to 1.0")
                continue
            existing = profiles.get(pname, {})
            if "no_new_items" in raw:
                if isinstance(raw["no_new_items"], bool):
                    no_new = raw["no_new_items"]
                else:
                    warnings.append(f"ignored day-profiles.{pname}.no_new_items: expected boolean")
                    no_new = bool(existing.get("no_new_items", False))
            else:
                no_new = bool(existing.get("no_new_items", False))

            if "mode_target" in raw:
                mt_val, mt_ok = _validate_mode_target(raw["mode_target"], params.deep_modes)
                if not mt_ok:
                    warnings.append(f"ignored day-profiles.{pname}.mode_target: invalid target specification")
                    existing_mt = existing.get("mode_target")
                    mode_target = dict(existing_mt) if isinstance(existing_mt, dict) else None
                else:
                    mode_target = mt_val
            else:
                existing_mt = existing.get("mode_target")
                mode_target = dict(existing_mt) if isinstance(existing_mt, dict) else None

            profiles[pname] = {
                "shares": parsed_shares,
                "no_new_items": no_new,
                "mode_target": mode_target,
            }

    loads: Dict[str, float] = {str(k).lower(): float(v) for k, v in params.day_loads.items()}
    raw_loads = fm.get("day-loads")
    if isinstance(raw_loads, dict):
        for name, raw_val in raw_loads.items():
            lname = str(name).strip().lower()
            val = _num(raw_val)
            if val is None or not math.isfinite(val) or val <= 0:
                warnings.append(f"ignored day-loads.{lname}: must be finite and > 0")
                continue
            loads[lname] = val

    weekday_profile = {wd: params.default_profile for wd in WEEKDAYS}
    raw_wd_profiles = fm.get("weekday-profiles")
    if isinstance(raw_wd_profiles, dict):
        for d, prof in raw_wd_profiles.items():
            wd = str(d).strip().lower()[:3]
            p = str(prof).strip().lower()
            if wd in WEEKDAYS and p in profiles:
                weekday_profile[wd] = p
            else:
                warnings.append(f"ignored weekday-profiles.{d}: unknown day or profile {prof!r}")

    weekday_load = {wd: params.default_load for wd in WEEKDAYS}
    raw_wd_loads = fm.get("weekday-loads")
    if isinstance(raw_wd_loads, dict):
        for d, ld in raw_wd_loads.items():
            wd = str(d).strip().lower()[:3]
            l_name = str(ld).strip().lower()
            if wd in WEEKDAYS and l_name in loads:
                weekday_load[wd] = l_name
            else:
                warnings.append(f"ignored weekday-loads.{d}: unknown day or load {ld!r}")

    commitments = [c for c in (fm.get("commitments") or []) if isinstance(c, dict)]
    return {
        "day_kinds": kinds,
        "weekday_kind": weekday,
        "day_profiles": profiles,
        "day_loads": loads,
        "weekday_profile": weekday_profile,
        "weekday_load": weekday_load,
        "study_floor_minutes": float(params.study_floor_minutes),
        "commitments": commitments,
        "warnings": warnings,
    }


def normalize_counts(raw: Any) -> Dict[str, Optional[str]]:
    """`{deep: <pursuit>}`, `{presence}` (YAML: presence -> None), `[maintenance, presence]`,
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


def shape_minutes(config: Dict[str, Any], profile: str, load: str) -> Dict[str, float]:
    """Compute container minutes from profile shares * load W, enforcing the study
    minimum floor proportionally on deep + retrieval and deducting from build
    first, then maintenance.

    Rounding invariant: each container is rounded to 0.1 min (`round(..., 1)`)
    and the largest non-zero container is adjusted by `round(W - sum(rounded), 1)`
    so `sum(out.values()) == round(W, 1)` (equal to `W` whenever `W` is a
    0.1-minute multiple).
    """
    W = float(config["day_loads"][load])
    shares = config["day_profiles"][profile]["shares"]
    mins = {c: float(shares.get(c, 0.0)) * W for c in CONTAINERS}
    floor = min(W, float(config.get("study_floor_minutes", 120.0)))
    study_total = mins["deep"] + mins["retrieval"]
    if study_total < floor - 1e-9:
        need = floor - study_total
        if study_total > 0:
            mins["deep"] += need * (mins["deep"] / study_total)
            mins["retrieval"] += need * (mins["retrieval"] / study_total)
        else:
            mins["deep"] += need
        deduct_build = min(mins["build"], need)
        mins["build"] -= deduct_build
        rem = need - deduct_build
        deduct_maint = min(mins["maintenance"], rem)
        mins["maintenance"] -= deduct_maint
    rounded = {c: round(mins[c], 1) for c in CONTAINERS}
    delta = round(W - sum(rounded.values()), 1)
    if delta != 0.0:
        target = max((c for c in CONTAINERS if rounded[c] > 0), key=lambda c: rounded[c], default="deep")
        rounded[target] = round(rounded[target] + delta, 1)
    return rounded


def _day_kind(config: Dict[str, Any], daily_fm: Dict[str, Any]) -> Optional[str]:
    kind = str(daily_fm.get("day-kind") or "").strip().lower()
    return kind if kind in config["day_kinds"] else None


def day_shape(
    vault_root: Path,
    day: datetime.date,
    params: StudyParams = DEFAULT_PARAMS,
    *,
    config: Optional[Dict[str, Any]] = None,
    daily_fm: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Resolve `day`'s container shape:
      (a) daily note `day-profile:` and/or `day-load:` (missing/unknown field falls back to weekday default),
      (b) else legacy `day-kind:` if it names a configured day kind,
      (c) else weekday `weekday-profiles:` / `weekday-loads:` (defaulting to study / cruise).
    """
    config = config or load_config(vault_root, params)
    daily = daily_fm if daily_fm is not None else daily_frontmatter(vault_root, day)
    wd = WEEKDAYS[day.weekday()]
    raw_profile = daily.get("day-profile")
    raw_load = daily.get("day-load")
    has_profile = raw_profile not in (None, "")
    has_load = raw_load not in (None, "")
    cfg_warnings = config.get("warnings") or []
    warn_suffix = f" ({'; '.join(cfg_warnings)})" if cfg_warnings else ""

    if has_profile or has_load:
        wd_prof = config["weekday_profile"][wd]
        wd_load = config["weekday_load"][wd]
        if has_profile:
            p_cand = str(raw_profile).strip().lower()
            if p_cand in config["day_profiles"]:
                profile = p_cand
                p_note = f"daily day-profile '{profile}'"
            else:
                profile = wd_prof
                p_note = f"unknown day-profile '{p_cand}' -> fallback '{profile}'"
        else:
            profile = wd_prof
            p_note = f"weekday default profile '{profile}'"

        if has_load:
            l_cand = str(raw_load).strip().lower()
            if l_cand in config["day_loads"]:
                load = l_cand
                l_note = f"daily day-load '{load}'"
            else:
                load = wd_load
                l_note = f"unknown day-load '{l_cand}' -> fallback '{load}'"
        else:
            load = wd_load
            l_note = f"weekday default load '{load}'"

        spec = config["day_profiles"][profile]
        return {
            "profile": profile,
            "load": load,
            "legacy_kind": None,
            "minutes": shape_minutes(config, profile, load),
            "no_new_items": bool(spec.get("no_new_items", False)),
            "mode_target": spec.get("mode_target"),
            "source": f"{p_note}, {l_note}{warn_suffix}",
        }

    legacy = _day_kind(config, daily)
    if legacy is not None:
        return {
            "profile": None,
            "load": None,
            "legacy_kind": legacy,
            "minutes": {c: float(config["day_kinds"][legacy].get(c, 0.0)) for c in CONTAINERS},
            "no_new_items": False,
            "mode_target": None,
            "source": f"legacy day-kind '{legacy}'{warn_suffix}",
        }

    profile = config["weekday_profile"][wd]
    load = config["weekday_load"][wd]
    spec = config["day_profiles"][profile]
    raw_kind = str(daily.get("day-kind") or "").strip().lower()
    kind_note = f"unknown day-kind '{raw_kind}' -> fallback " if raw_kind else ""
    return {
        "profile": profile,
        "load": load,
        "legacy_kind": None,
        "minutes": shape_minutes(config, profile, load),
        "no_new_items": bool(spec.get("no_new_items", False)),
        "mode_target": spec.get("mode_target"),
        "source": f"{kind_note}weekday ({wd}) '{profile}' x '{load}'{warn_suffix}",
    }


def planned_capacity(vault_root: Path, day: datetime.date, params: StudyParams = DEFAULT_PARAMS,
                     config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Uncalibrated capacity for `day` with every contribution itemised."""
    config = config or load_config(vault_root, params)
    daily = daily_frontmatter(vault_root, day)
    shape = day_shape(vault_root, day, params, config=config, daily_fm=daily)
    containers = dict(shape["minutes"])
    sources: List[str] = [shape["source"]]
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
    return {"date": day.isoformat(), "day_kind": shape["legacy_kind"],
            "profile": shape["profile"], "load": shape["load"],
            "containers": containers,
            "fixed_minutes": fixed, "commitments": commitments, "maintenance_blocks": blocks,
            "sources": sources}


def read_actuals(vault_root: Path, day: datetime.date) -> Dict[str, float]:
    raw = daily_frontmatter(vault_root, day).get("actuals") or {}
    return {c: _num(v) for c, v in raw.items() if c in CONTAINERS and _num(v) is not None} \
        if isinstance(raw, dict) else {}


def read_deep_modes(
    vault_root: Path,
    day: datetime.date,
    params: StudyParams = DEFAULT_PARAMS,
) -> Dict[str, Optional[float]]:
    """Read confirmed `actuals.deep-modes` alongside `unlabelled` Deep minutes.

    Returns all-None when confirmed `actuals.deep` or `actuals.deep-modes` is absent.
    """
    empty: Dict[str, Optional[float]] = {**{m: None for m in params.deep_modes}, "unlabelled": None}
    raw = daily_frontmatter(vault_root, day).get("actuals") or {}
    if not isinstance(raw, dict):
        return empty
    deep = _num(raw.get("deep"))
    raw_modes = raw.get("deep-modes")
    if deep is None or not isinstance(raw_modes, dict):
        return empty
    if not any(_num(raw_modes.get(m)) is not None for m in params.deep_modes):
        return empty
    out: Dict[str, Optional[float]] = {}
    labelled_total = 0.0
    for m in params.deep_modes:
        val = _num(raw_modes.get(m))
        v = val if val is not None else 0.0
        out[m] = v
        labelled_total += v
    out["unlabelled"] = round(max(0.0, deep - labelled_total), 1)
    return out


def mode_share(
    modes: Dict[str, Optional[float]],
    target_modes: Sequence[str],
    params: StudyParams = DEFAULT_PARAMS,
) -> Optional[float]:
    """Share of labelled Deep minutes spent in `target_modes`, or None if unlabelled."""
    if not isinstance(modes, dict):
        return None
    labelled_total = sum(
        val for m in params.deep_modes
        if (val := _num(modes.get(m))) is not None
    )
    if labelled_total <= 0:
        return None
    target_sum = sum(
        val for m in target_modes
        if m in params.deep_modes and (val := _num(modes.get(m))) is not None
    )
    return target_sum / labelled_total


def generation_ratio(
    modes: Dict[str, Optional[float]],
    params: StudyParams = DEFAULT_PARAMS,
) -> Optional[float]:
    """Fraction of labelled Deep minutes spent in Generate or Solve."""
    return mode_share(modes, ("generate", "solve"), params)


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
    (telemetry_port.day_resolver), so work after midnight counts toward the day the
    operator is still living. Nothing is initialised, migrated or written.
    """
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
        + telemetry_port.MAX_SESSION_SECONDS
    cap_ms = max_active_card_seconds * 1000
    with _read_only(path) as db, telemetry_port.day_resolver(vault_root) as owner:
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


@contextlib.contextmanager
def _read_only(path: Path):
    """Open an existing store read-only; missing stays missing (as pulse_store.existing)."""
    path = Path(path)
    if not path.is_file():
        yield None
        return
    db = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    try:
        yield db
    finally:
        db.close()


def _has_table(conn, name: str) -> bool:
    return conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone() is not None


def pursuit_draws(fm: Dict[str, Any]) -> Dict[str, float]:
    """`draws:` normalised to shares over containers; default all deep."""
    raw = fm.get("draws") or {}
    shares = {c: _num(v) for c, v in raw.items() if c in CONTAINERS and _num(v)} if isinstance(raw, dict) else {}
    total = sum(shares.values())
    return {c: v / total for c, v in shares.items()} if total > 0 else {"deep": 1.0}
