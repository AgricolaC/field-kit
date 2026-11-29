"""study/dashboard_api.py —— Read-only view builders and explicit mutations for the Study Dashboard.

All FSRS, agenda, Waking Day, and ADR-0044 practice-window math stays in Python.
Read functions never mutate srs.sqlite (in particular, radar never writes radar_log
and overview never creates or commits sessions). Telemetry crosses telemetry_port only.
"""

from __future__ import annotations

import argparse
import datetime
import re
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

import frontmatter
import pursuit_horizon
import study_cli
import telemetry_port
import vault_config
from study import agenda as ag
from study import compose as cp
from study import ledger
from study import pursuit_ops
from study import radar
from study import sessions as ss
from study import store as st
from study import value as vl
from study.types import to_jsonable

RELEARN_MAX_PASSES = study_cli.RELEARN_MAX_PASSES
MATURITY_FRAGILE_DAYS = 7.0
MATURITY_CONSOLIDATED_DAYS = 21.0
_CHECKBOX_RE = re.compile(r"^\s*-\s*\[([ xX])\]\s+", re.MULTILINE)
_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
_TABLE_SEP_CELL_RE = re.compile(r"^:?-{2,}:?$")
_HABIT_TETRAD = ("sleep-anchor", "deep-focus", "physical-movement", "concept-synthesis")


def _split_md_table_row(line: str) -> List[str]:
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith(r"\|"):
        s = s[:-1]
    return [c.replace(r"\|", "|").strip() for c in re.split(r"(?<!\\)\|", s)]


def _parse_reading_register(vault: Path, folder_path: Path) -> Optional[Dict[str, Any]]:
    """Parse an optional Reading Register.md in a pursuit folder for assigned item statuses.

    Scans Markdown tables containing a `Status` column, ignoring sections whose heading
    marks them unassigned (e.g. 'not assigned' or 'candidate additions').
    """
    if not folder_path.is_dir():
        return None
    reg_path: Optional[Path] = None
    direct = folder_path / "Reading Register.md"
    if direct.is_file():
        reg_path = direct
    else:
        for fp in folder_path.iterdir():
            if fp.is_file() and fp.name.lower() == "reading register.md":
                reg_path = fp
                break
    if reg_path is None:
        return None

    try:
        text = reg_path.read_text(encoding="utf-8")
    except OSError:
        return None

    # Strip leading YAML frontmatter if present
    lines = text.splitlines()
    if lines and lines[0].strip() == "---":
        for idx in range(1, len(lines)):
            if lines[idx].strip() == "---":
                lines = lines[idx + 1 :]
                break

    counts = {"done": 0, "skimmed": 0, "unread": 0, "other": 0}
    excluded_section = False
    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]
        m_head = _HEADING_RE.match(line)
        if m_head:
            heading_text = m_head.group(2).lower()
            excluded_section = ("not assigned" in heading_text) or ("candidate additions" in heading_text)
            i += 1
            continue

        if excluded_section or "|" not in line or i + 1 >= n:
            i += 1
            continue

        sep_line = lines[i + 1]
        if "|" not in sep_line:
            i += 1
            continue
        header_cells = _split_md_table_row(line)
        sep_cells = _split_md_table_row(sep_line)
        if not sep_cells or not all(_TABLE_SEP_CELL_RE.match(c) for c in sep_cells):
            i += 1
            continue

        status_idx = next(
            (idx for idx, h in enumerate(header_cells) if h.strip("`*_ ").lower() == "status"),
            None,
        )
        i += 2
        if status_idx is None:
            while i < n and "|" in lines[i] and lines[i].strip() and not _HEADING_RE.match(lines[i]):
                i += 1
            continue

        while i < n and "|" in lines[i] and lines[i].strip() and not _HEADING_RE.match(lines[i]):
            row_cells = _split_md_table_row(lines[i])
            raw_val = row_cells[status_idx] if status_idx < len(row_cells) else ""
            val = raw_val.strip("`*_ ").lower()
            if val in ("4-field-done", "done", "reviewed"):
                counts["done"] += 1
            elif val in ("skimmed", "in-progress", "reading"):
                counts["skimmed"] += 1
            elif val in ("unread", "", "todo"):
                counts["unread"] += 1
            else:
                counts["other"] += 1
            i += 1

    total = sum(counts.values())
    if total == 0:
        return None
    try:
        rel_file = str(reg_path.relative_to(vault))
    except ValueError:
        rel_file = reg_path.name
    return {
        "file": rel_file,
        "total": total,
        "done": counts["done"],
        "skimmed": counts["skimmed"],
        "unread": counts["unread"],
        "other": counts["other"],
        "papers_reviewed": counts["done"],
        "touched": counts["done"] + counts["skimmed"],
    }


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
        raw_role = fm.get("seasonal-role")
        rows.append({
            "pursuit_id": pid,
            "sector": hub.get("sector", "need"),
            "seasonal_role": str(raw_role).strip().lower() if raw_role not in (None, "") else None,
            "parent_pursuit": bool(fm.get("parent-pursuit")),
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


def _classify_maturity(it) -> str:
    if it.state == 0 or it.reps == 0:
        return "unseen"
    if it.state in (1, 3) or it.stability < MATURITY_FRAGILE_DAYS:
        return "fragile"
    if it.stability < MATURITY_CONSOLIDATED_DAYS:
        return "maturing"
    return "consolidated"


def _parse_iso_date(raw: Any) -> Optional[datetime.date]:
    if isinstance(raw, datetime.datetime):
        return raw.date()
    if isinstance(raw, datetime.date):
        return raw
    if isinstance(raw, str):
        s = raw.strip().strip('"').strip("'")
        try:
            return datetime.date.fromisoformat(s[:10])
        except ValueError:
            return None
    return None


def _short_question(text: str, limit: int = 86) -> str:
    line = next((ln.strip() for ln in (text or "").splitlines() if ln.strip()), "")
    line = re.sub(r"\*\*([^*]+)\*\*", r"\1", line)
    return line if len(line) <= limit else line[: limit - 1] + "…"


def _struggling_cards(
    items,
    now_ts: int,
    *,
    scope_ids: Optional[set] = None,
    limit: int = 20,
) -> List[Dict[str, Any]]:
    """High-lapse cards/items directly from srs_cards (independent of 20_Concepts links)."""
    candidates = [
        it for it in items
        if it.state != -1 and it.lapses > 0 and (scope_ids is None or it.card_id in scope_ids)
    ]
    candidates.sort(key=lambda it: (-it.lapses, -it.difficulty, it.stability, it.card_id))
    out: List[Dict[str, Any]] = []
    for it in candidates[:limit]:
        out.append({
            "card_id": it.card_id,
            "kind": it.kind,
            "deck": it.deck,
            "doc_path": it.doc_path,
            "question": _short_question(it.question),
            "reps": it.reps,
            "lapses": it.lapses,
            "difficulty": round(float(it.difficulty), 2),
            "stability": round(float(it.stability), 2),
            "recall_now": round(float(vl.recall_at(it, now_ts)), 3),
        })
    return out


def _pursuit_progress(
    ctx: study_cli.Context,
    items,
    agenda,
    index,
    *,
    active_pursuit: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Multi-dimensional progress per active pursuit (exam/course, research/deliverable, biogenic)."""
    hubs = ag.find_pursuits(ctx.vault) + ag.find_interests(ctx.vault)
    if active_pursuit:
        hubs = [h for h in hubs if h["pursuit_id"].lower() == active_pursuit.lower()]

    cutoff_7d = ctx.now_ts - 7 * 86400
    out: List[Dict[str, Any]] = []

    for hub in hubs:
        pid = hub["pursuit_id"]
        fm = hub["frontmatter"] or {}
        path = ctx.vault / hub["path"]
        folder_path = ctx.vault / hub["folder"]

        # 1. Syllabus coverage
        syl_entries = radar.parse_syllabus(fm, index)
        syllabus = None
        if syl_entries:
            covered = sum(1 for e in syl_entries if e["note"] is not None)
            syllabus = {
                "total": len(syl_entries),
                "covered": covered,
                "gaps": len(syl_entries) - covered,
            }

        # 2. 4-stage Maturity funnel over items covered by this pursuit
        scope_ids = _scope_ids_for_pursuit(items, agenda, pid)
        covered_items = [it for it in items if scope_ids is not None and it.card_id in scope_ids and it.state != -1]
        maturity = None
        if covered_items:
            counts = {"unseen": 0, "fragile": 0, "maturing": 0, "consolidated": 0}
            by_kind = {"card": 0, "concept": 0, "problem": 0}
            tested_concepts = 0
            total_concepts = 0
            for it in covered_items:
                counts[_classify_maturity(it)] += 1
                if it.kind in by_kind:
                    by_kind[it.kind] += 1
                if it.kind == "concept":
                    total_concepts += 1
                    if it.reps > 0:
                        tested_concepts += 1
            maturity = {
                "total": len(covered_items),
                **counts,
                "by_kind": by_kind,
                "tested_concepts": tested_concepts,
                "total_concepts": total_concepts,
            }

        # 3. Milestones progress from PURSUIT.md frontmatter
        raw_ms = fm.get("milestones") if isinstance(fm.get("milestones"), list) else []
        ms_items = []
        done_ms = 0
        overdue_ms = 0
        next_ms = None
        for m in raw_ms:
            if not isinstance(m, dict):
                continue
            m_date = _parse_iso_date(m.get("date"))
            is_done = bool(m.get("done") is True)
            is_overdue = (not is_done) and (m_date is not None) and (m_date < ctx.today)
            if is_done:
                done_ms += 1
            elif is_overdue:
                overdue_ms += 1
            row = {
                "date": m_date.isoformat() if m_date else None,
                "event": str(m.get("event") or "").strip(),
                "done": is_done,
                "overdue": is_overdue,
            }
            ms_items.append(row)
            if not is_done and m_date is not None:
                if next_ms is None or m_date < _parse_iso_date(next_ms["date"]):
                    next_ms = row
        milestones = None
        if ms_items:
            milestones = {
                "total": len(ms_items),
                "done": done_ms,
                "open": len(ms_items) - done_ms,
                "overdue": overdue_ms,
                "next_event": next_ms["event"] if next_ms else None,
                "next_date": next_ms["date"] if next_ms else None,
            }

        # 4. Markdown action checkboxes in PURSUIT.md
        actions = None
        if path.is_file():
            try:
                body = path.read_text(encoding="utf-8")
                boxes = _CHECKBOX_RE.findall(body)
                if boxes:
                    actions = {
                        "total": len(boxes),
                        "done": sum(1 for b in boxes if b.lower() == "x"),
                    }
            except OSError:
                actions = None

        # 5. Optional Reading Register table (generic across any pursuit folder)
        reading_register = _parse_reading_register(ctx.vault, folder_path)

        # 6. Folder artifact cadence (non-recursive + direct subfolders excluding hidden dirs)
        notes_count = 0
        recent_7d = 0
        if folder_path.is_dir():
            for fp in folder_path.rglob("*.md"):
                if any(part.startswith(".") for part in fp.relative_to(folder_path).parts):
                    continue
                notes_count += 1
                try:
                    if int(fp.stat().st_mtime) >= cutoff_7d:
                        recent_7d += 1
                except OSError:
                    pass

        wake_target = fm.get("wake-step-target")
        primary_axis = fm.get("primary-telemetry-axis")
        if wake_target or primary_axis == "vitality":
            kind = "biogenic"
        elif maturity is not None or syllabus is not None:
            kind = "exam_course"
        else:
            kind = "deliverable"

        raw_role = fm.get("seasonal-role")
        out.append({
            "pursuit_id": pid,
            "sector": hub.get("sector", "need"),
            "seasonal_role": str(raw_role).strip().lower() if raw_role not in (None, "") else None,
            "parent_pursuit": bool(fm.get("parent-pursuit")),
            "kind": kind,
            "path": hub["path"],
            "domain": str(fm.get("domain") or ""),
            "target_date": str(fm.get("target-date") or fm.get("target-window") or "") or None,
            "target_benchmark": str(fm.get("target-benchmark") or "") or None,
            "wake_step_target": str(wake_target) if wake_target else None,
            "syllabus": syllabus,
            "maturity": maturity,
            "reading_register": reading_register,
            "milestones": milestones,
            "actions": actions,
            "artifacts": {"notes_count": notes_count, "recent_7d_edits": recent_7d},
        })
    return out


def _exam_ability_read_only(vault: Path) -> Dict[str, Any]:
    """Read optional .understory/gre_telemetry.sqlite read-only (zero gre/* imports) + simulation milestones."""
    db_path = Path(vault) / ".understory" / "gre_telemetry.sqlite"
    latest_by_domain: Dict[str, Dict[str, Any]] = {}
    section_runs_count = 0
    attempts_count = 0
    db_present = db_path.is_file()

    if db_present:
        try:
            conn = sqlite3.connect(db_path.resolve().as_uri() + "?mode=ro", uri=True)
            conn.row_factory = sqlite3.Row
            try:
                tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
                if "section_runs" in tables:
                    section_runs_count = int(conn.execute("SELECT COUNT(*) FROM section_runs").fetchone()[0])
                if "attempts" in tables:
                    attempts_count = int(conn.execute("SELECT COUNT(*) FROM attempts").fetchone()[0])
                if "ability_history" in tables:
                    cols = {r[1] for r in conn.execute("PRAGMA table_info(ability_history)").fetchall()}
                    if {"domain", "theta"}.issubset(cols):
                        order_col = "created_at" if "created_at" in cols else "rowid"
                        rows = conn.execute(f"SELECT * FROM ability_history ORDER BY {order_col} DESC, rowid DESC").fetchall()
                        for r in rows:
                            dom = str(r["domain"])
                            if dom not in latest_by_domain:
                                entry = {"domain": dom, "theta": round(float(r["theta"]), 3)}
                                if "se" in cols and r["se"] is not None:
                                    entry["se"] = round(float(r["se"]), 3)
                                if "scaled_score" in cols and r["scaled_score"] is not None:
                                    entry["scaled_score"] = int(r["scaled_score"])
                                latest_by_domain[dom] = entry
            finally:
                conn.close()
        except sqlite3.Error:
            db_present = False

    # Also gather recorded simulation/benchmark milestones from any active standardized-testing pursuit
    simulations: List[Dict[str, Any]] = []
    target_benchmark = None
    has_active_pursuit = False
    for hub in ag.find_pursuits(vault):
        fm = hub["frontmatter"] or {}
        dom = str(fm.get("domain") or "").lower()
        if "standardized-testing" not in dom and "gre" not in hub["pursuit_id"].lower():
            continue
        has_active_pursuit = True
        if fm.get("target-benchmark"):
            target_benchmark = str(fm["target-benchmark"])
        for m in fm.get("milestones") or []:
            if not isinstance(m, dict) or m.get("done") is not True:
                continue
            ev = str(m.get("event") or "")
            if any(tok in ev.lower() for tok in ("simulation", "practice test", "sitting", "mock", "score")):
                m_date = _parse_iso_date(m.get("date"))
                simulations.append({
                    "pursuit_id": hub["pursuit_id"],
                    "date": m_date.isoformat() if m_date else None,
                    "event": ev,
                })
    simulations.sort(key=lambda s: s["date"] or "", reverse=True)

    return {
        "active": has_active_pursuit,
        "db_present": db_present,
        "section_runs_count": section_runs_count,
        "attempts_count": attempts_count,
        "latest_by_domain": latest_by_domain if has_active_pursuit else {},
        "target_benchmark": target_benchmark,
        "simulations": simulations[:5],
    }


def _biogenic_and_generation_summary(vault: Path, date_objs: Sequence[datetime.date]) -> Dict[str, Any]:
    """Trailing-window Deep Mode generation ratio, Habit Tetrad adherence, and sleep/wake walkback."""
    mode_totals = {"absorb": 0.0, "generate": 0.0, "solve": 0.0}
    days_labelled = 0
    habit_counts = {h: {"done": 0, "logged": 0} for h in _HABIT_TETRAD}
    sleep_days: List[Dict[str, Any]] = []

    for d in date_objs:
        dm = ledger.read_deep_modes(vault, d) or {}
        day_vals = {
            k: float(dm[k])
            for k in mode_totals
            if dm.get(k) is not None and not isinstance(dm.get(k), bool)
        }
        if day_vals and sum(day_vals.values()) > 0:
            days_labelled += 1
            for k, v in day_vals.items():
                mode_totals[k] += v

        fm = ledger.daily_frontmatter(vault, d)
        habits = fm.get("habits") if isinstance(fm.get("habits"), dict) else {}
        for h in _HABIT_TETRAD:
            val = habits.get(h)
            if isinstance(val, bool):
                habit_counts[h]["logged"] += 1
                if val:
                    habit_counts[h]["done"] += 1

        bio = fm.get("biometrics") if isinstance(fm.get("biometrics"), dict) else {}
        wake_t = bio.get("wake-time")
        sleep_h = bio.get("sleep-duration-hours")
        try:
            sleep_h_val = round(float(sleep_h), 1) if sleep_h is not None and not isinstance(sleep_h, bool) else None
        except (TypeError, ValueError):
            sleep_h_val = None

        eff_val = None
        hr_min_val = None
        rmssd_val = None
        dip_val = None
        sri_val = None
        if telemetry_port.available():
            nm = telemetry_port.night_metrics(vault, d.isoformat())
            if nm:
                if wake_t in (None, "") and nm.get("wake_ts_ms") is not None:
                    wake_t = datetime.datetime.fromtimestamp(float(nm["wake_ts_ms"]) / 1000.0).strftime("%H:%M")
                if sleep_h_val is None and nm.get("total_sleep_min") is not None:
                    sleep_h_val = round(float(nm["total_sleep_min"]) / 60.0, 1)
                if nm.get("efficiency") is not None:
                    eff_val = round(float(nm["efficiency"]), 3)
                if nm.get("hr_min_bpm") is not None:
                    hr_min_val = round(float(nm["hr_min_bpm"]), 1)
                if nm.get("rmssd_ms") is not None:
                    rmssd_val = round(float(nm["rmssd_ms"]), 1)
                if nm.get("dip_pct") is not None:
                    dip_val = round(float(nm["dip_pct"]), 1)
                if nm.get("sri") is not None:
                    sri_val = round(float(nm["sri"]), 1)

        sleep_days.append({
            "date": d.isoformat(),
            "wake_time": str(wake_t).strip() if wake_t not in (None, "") else None,
            "sleep_hours": sleep_h_val,
            "efficiency": eff_val,
            "hr_min_bpm": hr_min_val,
            "rmssd_ms": rmssd_val,
            "dip_pct": dip_val,
            "sri": sri_val,
            "sleep_anchor": habits.get("sleep-anchor") if isinstance(habits.get("sleep-anchor"), bool) else None,
        })

    labelled_total = round(sum(mode_totals.values()), 1)
    gen_ratio = ledger.generation_ratio(mode_totals) if labelled_total > 0 else None

    wake_step_target = None
    for hub in ag.find_pursuits(vault):
        wt = (hub["frontmatter"] or {}).get("wake-step-target")
        if wt:
            wake_step_target = str(wt).strip()
            break

    valid_hours = [s["sleep_hours"] for s in sleep_days if s["sleep_hours"] is not None]
    avg_sleep_hours = round(sum(valid_hours) / len(valid_hours), 1) if valid_hours else None

    return {
        "deep_generation": {
            "absorb": round(mode_totals["absorb"], 1),
            "generate": round(mode_totals["generate"], 1),
            "solve": round(mode_totals["solve"], 1),
            "labelled_total": labelled_total,
            "days_labelled": days_labelled,
            "generation_ratio": None if gen_ratio is None else round(float(gen_ratio), 3),
        },
        "biogenic": {
            "wake_step_target": wake_step_target,
            "avg_sleep_hours": avg_sleep_hours,
            "habits": habit_counts,
            "sleep_days": sleep_days,
        },
    }


def _build_five_item_cockpit(
    ctx: study_cli.Context,
    budget: Any,
    preview_payload: Dict[str, Any],
    today_session: Optional[Dict[str, Any]],
    day_study: Dict[str, Any],
) -> Dict[str, Any]:
    """Build the 5-item Daily Cockpit payload (ADR-0048).

    1. study_output: today's single study output + card/concept/problem breakdown.
    2. hard_deadlines_14d: non-aspirational open deadlines within 14 days.
    3. broken_floors_3d: chassis floors explicitly broken for 3 consecutive trailing days.
    4. mode_budget: container budgets & actuals + ADR-0041 Study Minimum status.
    5. biogenic_readiness: wake/sleep vs target + 3-day HRV/RHR trend for load selection.
    """
    today = ctx.today
    today_iso = today.isoformat()

    # 1. Study output breakdown
    counts = dict(preview_payload.get("counts") or {})
    open_cards = today_session["open_cards"] if today_session else int(counts.get("card") or 0)
    open_for_agent = (
        today_session["open_for_agent"]
        if today_session
        else int(counts.get("concept") or 0) + int(counts.get("problem") or 0)
    )
    study_output = {
        "text": ctx.intent()["output"],
        "profile": ctx.shape["profile"],
        "load": ctx.shape["load"],
        "counts": counts,
        "est_minutes": round(float(preview_payload.get("est_minutes") or 0.0), 1),
        "done_minutes": round(float(budget.done_minutes), 1),
        "remaining_minutes": round(float(budget.remaining), 1),
        "open_cards": int(open_cards),
        "open_for_agent": int(open_for_agent),
        "session_open": today_session is not None,
    }

    # 2. External hard deadlines within 14 days (non-aspirational, active pursuits only, excluding internal habit/biogenic checks)
    collected = pursuit_horizon.collect(ctx.vault, today)
    detail_cache: Dict[str, Optional[Dict[str, Any]]] = {}
    deadlines_14d: List[Dict[str, Any]] = []
    for item in collected.get("items") or []:
        if item.get("done") or item.get("aspirational"):
            continue
        dom = str(item.get("domain") or "").lower()
        if "biogenic" in dom or "personal/relational" in dom:
            continue
        item_date = _parse_iso_date(item.get("date"))
        if item_date is None:
            continue
        days_until = (item_date - today).days
        if 0 <= days_until <= 14:
            rel_file = str(item.get("file") or "")
            kind = str(item.get("kind") or "milestone")
            title_str = str(item.get("title") or "")
            m_idx: Optional[int] = None
            m_note = ""
            file_sha: Optional[str] = None
            if kind == "milestone" and rel_file.endswith("PURSUIT.md"):
                if rel_file not in detail_cache:
                    try:
                        detail_cache[rel_file] = pursuit_ops.read_pursuit_detail(ctx.vault, rel_file)
                    except Exception:
                        detail_cache[rel_file] = None
                det = detail_cache.get(rel_file)
                if det:
                    file_sha = det["file_sha256"]
                    match_m = next(
                        (
                            m for m in det["milestones"]
                            if not m["done"] and m["date"] == item_date.isoformat() and m["event"] == title_str
                        ),
                        None,
                    )
                    if match_m is not None:
                        m_idx = match_m["index"]
                        m_note = match_m.get("note") or ""
            deadlines_14d.append({
                "date": item_date.isoformat(),
                "days_until": days_until,
                "pursuit_id": str(item.get("pursuit_id") or ""),
                "title": title_str,
                "kind": kind,
                "file": rel_file,
                "milestone_index": m_idx,
                "note": m_note,
                "file_sha256": file_sha,
                "vault_name": ctx.vault.name,
            })
    deadlines_14d.sort(key=lambda d: (d["days_until"], d["date"], d["title"]))
    deadlines_14d = deadlines_14d[:8]

    # 3. Any chassis floor broken for 3 consecutive trailing Waking Days
    trailing_3 = [today - datetime.timedelta(days=offset) for offset in (3, 2, 1)]
    trailing_fms = [ledger.daily_frontmatter(ctx.vault, d) for d in trailing_3]
    study_min_floor = float(ledger.load_config(ctx.vault, ctx.params).get("study_minimum", 120.0))

    def _floor_broken(floor_id: str, d: datetime.date, fm: Dict[str, Any]) -> bool:
        if not fm:
            return False
        habits = fm.get("habits") if isinstance(fm.get("habits"), dict) else {}
        if floor_id in ("sleep-anchor", "physical-movement", "attentional-slack", "zero-substances"):
            return habits.get(floor_id) is False
        if floor_id == "study-minimum":
            if habits.get("deep-focus") is False:
                return True
            act = ledger.read_actuals(ctx.vault, d)
            if act and ("deep" in act or "retrieval" in act):
                return (float(act.get("deep", 0.0)) + float(act.get("retrieval", 0.0))) < study_min_floor
            return False
        return False

    floor_defs = (
        ("sleep-anchor", "Sleep Anchor", "Missed wake-step-target window 3 days in a row"),
        ("physical-movement", "Physical Movement", "Missed movement/step floor 3 days in a row"),
        ("study-minimum", "Study Minimum", "Missed Deep + Retrieval floor 3 days in a row"),
        ("zero-substances", "Zero Substances", "Substance use logged 3 days in a row"),
        ("attentional-slack", "Attentional Slack", "Missed deliberate wind-down buffer 3 days in a row"),
    )
    broken_floors_3d: List[Dict[str, Any]] = []
    for fid, label, detail in floor_defs:
        if all(_floor_broken(fid, d, fm) for d, fm in zip(trailing_3, trailing_fms)):
            broken_floors_3d.append({
                "id": fid,
                "label": label,
                "streak_broken_days": 3,
                "dates": [d.isoformat() for d in trailing_3],
                "detail": detail,
            })

    # 4. Today's Mode Budget & Actuals
    cap = ledger.capacity(ctx.vault, today, ctx.params)
    planned_containers = cap.get("containers") or {}
    confirmed_today = ledger.read_actuals(ctx.vault, today)
    span_today: Dict[str, Any] = {}
    if telemetry_port.activity_available(ctx.vault):
        span_map = telemetry_port.container_actuals_window(ctx.vault, [today_iso], as_of=ctx.now_ts)
        span_today = (span_map.get(today_iso) or {}).get("containers") or {}

    containers_out: Dict[str, Dict[str, float]] = {}
    for c_name in ledger.CONTAINERS:
        b_min = round(float(planned_containers.get(c_name, 0.0)), 1)
        if c_name == "retrieval":
            a_min = round(float(confirmed_today.get("retrieval", day_study.get("minutes", 0.0))), 1)
        elif c_name in confirmed_today:
            a_min = round(float(confirmed_today[c_name]), 1)
        else:
            a_min = round(float(span_today.get(c_name, 0.0)), 1)
        containers_out[c_name] = {
            "budget": b_min,
            "actual": a_min,
            "remaining": round(max(0.0, b_min - a_min), 1),
        }
    total_budget = round(sum(v["budget"] for v in containers_out.values()), 1)
    study_actual = round(containers_out["deep"]["actual"] + containers_out["retrieval"]["actual"], 1)
    mode_budget = {
        "profile": ctx.shape["profile"],
        "load": ctx.shape["load"],
        "total_minutes": total_budget,
        "study_minimum": round(study_min_floor, 1),
        "study_actual": study_actual,
        "study_minimum_met": study_actual >= study_min_floor,
        "unverified_deep": round(float(span_today.get("unverified_deep", 0.0)), 1),
        "containers": containers_out,
    }

    # 5. Biogenic Readiness (wake/sleep vs target + 3-day HRV/RHR trend)
    wake_step_target = None
    for hub in ag.find_pursuits(ctx.vault):
        wt = (hub["frontmatter"] or {}).get("wake-step-target")
        if wt:
            wake_step_target = str(wt).strip()
            break

    today_fm = ledger.daily_frontmatter(ctx.vault, today)
    today_bio = today_fm.get("biometrics") if isinstance(today_fm.get("biometrics"), dict) else {}
    latest_wake = str(today_bio.get("wake-time")).strip() if today_bio.get("wake-time") not in (None, "") else None
    raw_sh = today_bio.get("sleep-duration-hours")
    try:
        latest_sleep_hours = round(float(raw_sh), 1) if raw_sh not in (None, "") and not isinstance(raw_sh, bool) else None
    except (TypeError, ValueError):
        latest_sleep_hours = None

    sleep_efficiency = None
    hr_min_3d: List[Dict[str, Any]] = []
    rmssd_3d: List[Dict[str, Any]] = []
    if telemetry_port.available():
        for offset in (2, 1, 0):
            d_iso = (today - datetime.timedelta(days=offset)).isoformat()
            nm = telemetry_port.night_metrics(ctx.vault, d_iso)
            if not nm:
                continue
            if offset == 0:
                if latest_wake is None and nm.get("wake_ts_ms") is not None:
                    latest_wake = datetime.datetime.fromtimestamp(float(nm["wake_ts_ms"]) / 1000.0).strftime("%H:%M")
                if latest_sleep_hours is None and nm.get("total_sleep_min") is not None:
                    latest_sleep_hours = round(float(nm["total_sleep_min"]) / 60.0, 1)
                if nm.get("efficiency") is not None:
                    sleep_efficiency = round(float(nm["efficiency"]), 3)
            if nm.get("hr_min_bpm") is not None:
                hr_min_3d.append({"date": d_iso, "bpm": round(float(nm["hr_min_bpm"]), 1)})
            if nm.get("rmssd_ms") is not None:
                rmssd_3d.append({"date": d_iso, "ms": round(float(nm["rmssd_ms"]), 1)})

    biogenic_readiness = {
        "wake_step_target": wake_step_target,
        "latest_wake_time": latest_wake,
        "latest_sleep_hours": latest_sleep_hours,
        "sleep_efficiency": sleep_efficiency,
        "hr_min_3d": hr_min_3d,
        "rmssd_3d": rmssd_3d,
        "suggested_load": None,
    }

    return {
        "study_output": study_output,
        "hard_deadlines_14d": deadlines_14d,
        "broken_floors_3d": broken_floors_3d,
        "mode_budget": mode_budget,
        "biogenic_readiness": biogenic_readiness,
    }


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

    # Attach started_items count to each checkpoint so UI never misleads with "0.0% · On track"
    cp_started: Dict[tuple, int] = {}
    for c_obj in agenda.checkpoints:
        started_n = sum(1 for it in items if it.state != -1 and it.reps > 0 and ag.item_in_scope(it, c_obj.covers))
        cp_started[(c_obj.pursuit_id, c_obj.event)] = started_n
    for cp_row in checkpoints:
        cp_row["started_items"] = cp_started.get((cp_row.get("pursuit_id"), cp_row.get("event")), 0)

    active_pursuit: Optional[str] = None
    active_scope_ids: Optional[set] = None
    if pursuit and pursuit.strip().lower() != "all":
        match = _match_pursuit(ctx.vault, pursuit)
        target_pid = match["pursuit_id"] if match else pursuit.strip()
        active_pursuit = target_pid
        checkpoints = [c for c in checkpoints if c["pursuit_id"].lower() == target_pid.lower()]
        total, containers = radar.summarize(checkpoints, feas["capacity"], ctx.params)

        # Filter weak concepts to pursuit's covered items (including card-linked concepts & interests)
        scope_ids = _scope_ids_for_pursuit(items, agenda, target_pid)
        active_scope_ids = scope_ids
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

    # Surface high-lapse cards/leeches directly from srs_cards (independent of 20_Concepts links)
    weak["leeches"] = _struggling_cards(items, ctx.now_ts, scope_ids=active_scope_ids, limit=25)

    pursuit_progress = _pursuit_progress(ctx, items, agenda, index, active_pursuit=active_pursuit)

    # Active open auto session (read-only lookup)
    start, end = study_cli.waking_day_bounds(ctx.today, ctx.now_ts)
    open_sid = ss.find_open_session(ctx.store, "auto", start, end)
    today_session = _session_detail(ctx, open_sid) if open_sid else None

    age = ctx.weights_age_days()
    day_study = ledger.waking_day_study(ctx.vault, ctx.today)
    budget_exhausted = (today_session is None) and (budget.remaining <= 0) and (not ctx.params.force_budget)
    cockpit = _build_five_item_cockpit(ctx, budget, preview_payload, today_session, day_study)

    return {
        "today": ctx.today.isoformat(),
        "now_ts": ctx.now_ts,
        "active_pursuit": active_pursuit,
        "cockpit": cockpit,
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
        "pursuit_progress": pursuit_progress,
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

    extra = _biogenic_and_generation_summary(ctx.vault, date_objs)
    exam_ability = _exam_ability_read_only(ctx.vault)

    return {
        "today": ctx.today.isoformat(),
        "telemetry_available": has_activity,
        "days": rows,
        "limitations": limitations,
        "deep_generation": extra["deep_generation"],
        "biogenic": extra["biogenic"],
        "exam_ability": exam_ability,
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
    active_ids = {h["pursuit_id"].lower() for h in ag.find_pursuits(vault_resolved)}
    items = []
    for entry in cfg["dashboard"]["applets"]:
        rel = entry["path"]
        target = (vault_resolved / rel).resolve()
        safe = target.is_relative_to(vault_resolved) and target.is_file()
        pursuit_name = entry.get("pursuit")
        is_paused = bool(pursuit_name and str(pursuit_name).strip().lower() not in active_ids)
        items.append({
            "id": entry["id"],
            "title": entry["title"],
            "path": rel,
            "pursuit": pursuit_name,
            "paused": is_paused,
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
