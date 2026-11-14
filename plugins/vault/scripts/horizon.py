#!/usr/bin/env python3
"""
horizon.py —— Deterministic Local-First Horizon Engine.

Scans Markdown frontmatter across an Obsidian vault to project:
1. Target dates & deadlines (<= N days, default 14).
2. Milestones on active pursuits.
3. Social contact cadences & birthdays.

Zero cloud dependencies, runs in < 20ms across hundreds of notes.
Can output JSON or Markdown, and optionally writes to .understory/notifications/.
"""

import argparse
import datetime
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# Ensure script directory is on sys.path for local sibling imports
SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from frontmatter import parse_note_header
import vault_root


def parse_date(val: Any) -> Optional[datetime.date]:
    """Attempts to parse a date object or ISO string."""
    if isinstance(val, datetime.date):
        return val
    if isinstance(val, datetime.datetime):
        return val.date()
    if isinstance(val, str):
        val = val.strip().strip('"').strip("'")
        try:
            return datetime.date.fromisoformat(val[:10])
        except (ValueError, TypeError):
            pass
    return None


def parse_cadence(val: Any) -> Optional[int]:
    """Parses a cadence string like '14d', '7d', '30d' or integer days."""
    if isinstance(val, int):
        return val
    if isinstance(val, str):
        val = val.strip().lower()
        m = re.match(r"^(\d+)\s*d?$", val)
        if m:
            return int(m.group(1))
    return None


def parse_birthday_md(val: Any) -> Optional[Tuple[int, int]]:
    """Extracts (month, day) from 'MM-DD' or 'YYYY-MM-DD'."""
    if isinstance(val, (datetime.date, datetime.datetime)):
        return (val.month, val.day)
    if isinstance(val, str):
        val = val.strip().strip('"').strip("'")
        parts = val.split("-")
        try:
            if len(parts) == 2:
                return (int(parts[0]), int(parts[1]))
            elif len(parts) == 3:
                return (int(parts[1]), int(parts[2]))
        except ValueError:
            pass
    return None


def extract_title(content: str, fallback: str) -> str:
    """Extracts the first H1 title from content or falls back to file stem."""
    for line in content.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return fallback


def compute_horizon_regime(days_remaining: Optional[int]) -> str:
    """Computes the 4-branch horizon regime from remaining days to deadline.
    Salvaged from the retired Pursuit Drill (ADR-0011 Amendment 3).
    """
    if days_remaining is None:
        return "open"
    if days_remaining <= 0:
        return "expired"
    if days_remaining <= 14:
        return "sprint"
    return "campaign"



def scan_horizon(
    vault_path: Path,
    days: int = 14,
    reference_date: Optional[datetime.date] = None,
    scan_all: bool = False,
) -> Dict[str, Any]:
    """Scans the vault for upcoming deadlines, milestones, and social cadences."""
    start_time = time.perf_counter()
    ref_date = reference_date or datetime.date.today()

    target_subdirs = ["30_Academic Operations", "50_Personal", "60_Projects"]
    files_to_scan: List[Path] = []

    # Check if target subdirs exist; if none exist (e.g. test fixture), scan non-hidden dirs
    has_subdirs = any((vault_path / sd).is_dir() for sd in target_subdirs)

    if not scan_all and has_subdirs:
        # Scan targeted directories
        for sd in target_subdirs:
            p = vault_path / sd
            if p.is_dir():
                for root, dirs, files in os.walk(p):
                    # Skip hidden subdirectories
                    dirs[:] = [d for d in dirs if not d.startswith(".")]
                    for f in files:
                        if f.endswith(".md") and not f.startswith("."):
                            files_to_scan.append(Path(root) / f)
        # Also include any root markdown files (e.g. 00_Life_Atlas.md)
        for f in vault_path.glob("*.md"):
            if f.is_file() and not f.name.startswith("."):
                files_to_scan.append(f)
    else:
        # Scan entire vault excluding hidden & noisy directories
        ignored = {".understory", ".obsidian", ".trash", ".git", "node_modules", ".superpowers"}
        for root, dirs, files in os.walk(vault_path):
            dirs[:] = [d for d in dirs if d not in ignored and not d.startswith(".")]
            for f in files:
                if f.endswith(".md") and not f.startswith("."):
                    files_to_scan.append(Path(root) / f)

    deadlines: List[Dict[str, Any]] = []
    milestones: List[Dict[str, Any]] = []
    birthdays: List[Dict[str, Any]] = []
    social_pings: List[Dict[str, Any]] = []

    for file_path in files_to_scan:
        try:
            # Read first 4KB to capture frontmatter quickly
            with open(file_path, "r", encoding="utf-8", errors="ignore") as fp:
                head = fp.read(4096)
        except OSError:
            continue

        fm = parse_note_header(head).frontmatter
        if not fm:
            continue

        try:
            rel_path = file_path.relative_to(vault_path).as_posix()
        except ValueError:
            rel_path = file_path.name

        note_title = fm.get("title") or extract_title(head, file_path.stem)
        status = str(fm.get("status", "active")).lower()

        # `sitting-status` describes only the pursuit's target-date (the sitting).
        # Dated milestones (e.g. purchasing the exam seat) stay real commitments.
        hard = str(fm.get("sitting-status", "")).strip().lower() not in ("aspirational", "unbooked")

        # 1. Target Date / Deadline
        raw_target = fm.get("target-date") or fm.get("target_date") or fm.get("deadline") or fm.get("due")
        target_dt = parse_date(raw_target)
        if hard and target_dt and status not in ("stable", "archived", "done", "completed"):
            days_rem = (target_dt - ref_date).days
            if days_rem <= days:
                deadlines.append({
                    "title": note_title,
                    "rel_path": rel_path,
                    "target_date": target_dt.isoformat(),
                    "days_remaining": days_rem,
                    "is_overdue": days_rem < 0,
                    "status": status,
                    "domain": fm.get("domain", "general"),
                    "regime": compute_horizon_regime(days_rem),
                })

        # 2. Milestones
        raw_milestones = fm.get("milestones")
        if status not in ("stable", "archived", "done", "completed") and isinstance(raw_milestones, list):
            for m in raw_milestones:
                if isinstance(m, dict):
                    m_date = parse_date(m.get("date") or m.get("target"))
                    m_event = m.get("event") or m.get("title") or m.get("name") or "Milestone"
                    m_done = m.get("done", False) or m.get("status") in ("done", "completed")
                    if m_date and not m_done:
                        days_rem = (m_date - ref_date).days
                        if days_rem <= days:
                            milestones.append({
                                "title": note_title,
                                "rel_path": rel_path,
                                "event": m_event,
                                "date": m_date.isoformat(),
                                "days_remaining": days_rem,
                                "is_overdue": days_rem < 0,
                                "aspirational_target": not hard,
                                "domain": fm.get("domain", "general"),
                            })

        # 3. Birthdays
        raw_bday = fm.get("birthday")
        bday_tuple = parse_birthday_md(raw_bday)
        if bday_tuple:
            m, d = bday_tuple
            try:
                b_this_year = datetime.date(ref_date.year, m, d)
            except ValueError:
                # E.g. Feb 29 on non-leap year
                b_this_year = datetime.date(ref_date.year, m, min(d, 28))

            if b_this_year < ref_date:
                try:
                    b_next = datetime.date(ref_date.year + 1, m, d)
                except ValueError:
                    b_next = datetime.date(ref_date.year + 1, m, min(d, 28))
            else:
                b_next = b_this_year

            days_to_bday = (b_next - ref_date).days
            if days_to_bday <= days:
                birthdays.append({
                    "name": note_title,
                    "rel_path": rel_path,
                    "date": f"{m:02d}-{d:02d}",
                    "next_date": b_next.isoformat(),
                    "days_remaining": days_to_bday,
                })

        # 4. Social Cadence & Last Contact
        raw_cadence = fm.get("cadence")
        cadence_days = parse_cadence(raw_cadence)
        raw_last = fm.get("last-contact") or fm.get("last_contact")
        last_dt = parse_date(raw_last)

        if cadence_days and last_dt:
            elapsed_days = (ref_date - last_dt).days
            days_until_due = cadence_days - elapsed_days
            is_overdue = days_until_due <= 0
            # Include if overdue or approaching within horizon
            if is_overdue or days_until_due <= days:
                social_pings.append({
                    "name": note_title,
                    "rel_path": rel_path,
                    "last_contact": last_dt.isoformat(),
                    "cadence_days": cadence_days,
                    "elapsed_days": elapsed_days,
                    "days_remaining": days_until_due,
                    "is_overdue": is_overdue,
                    "overdue_days": max(0, -days_until_due),
                })

    # Sort results for presentation
    deadlines.sort(key=lambda x: x["days_remaining"])
    milestones.sort(key=lambda x: x["days_remaining"])
    birthdays.sort(key=lambda x: x["days_remaining"])
    # Sort social pings: overdue first by largest overdue days, then approaching
    social_pings.sort(key=lambda x: (not x["is_overdue"], x["days_remaining"]))

    duration_ms = (time.perf_counter() - start_time) * 1000

    return {
        "reference_date": ref_date.isoformat(),
        "horizon_days": days,
        "scanned_files": len(files_to_scan),
        "duration_ms": round(duration_ms, 2),
        "deadlines": deadlines,
        "milestones": milestones,
        "birthdays": birthdays,
        "social_pings": social_pings,
    }


def format_markdown(data: Dict[str, Any]) -> str:
    """Renders the horizon scan data as GitHub Flavored Markdown."""
    ref_date = data["reference_date"]
    days = data["horizon_days"]
    lines = [
        f"# Horizon Radar — {ref_date} (Next {days} Days)",
        f"> Scanned {data['scanned_files']} files in {data['duration_ms']:.1f}ms.\n",
    ]

    # Section 1: Deadlines & Milestones
    all_events: List[Tuple[int, str]] = []

    for d in data["deadlines"]:
        link = f"[[{d['rel_path']}|{d['title']}]]"
        regime_label = f" [{d.get('regime')}]" if d.get("regime") else ""
        if d["is_overdue"]:
            text = f"- [ ] 🔴 **{d['target_date']}** ({abs(d['days_remaining'])}d OVERDUE): {link} — Target Deadline{regime_label}"
        elif d["days_remaining"] == 0:
            text = f"- [ ] ⚠️ **TODAY**: {link} — Target Deadline{regime_label}"
        else:
            text = f"- [ ] **{d['target_date']}** (in {d['days_remaining']}d): {link} — Target Deadline{regime_label}"
        all_events.append((d["days_remaining"], text))

    for m in data["milestones"]:
        link = f"[[{m['rel_path']}|{m['title']}]]"
        if m["is_overdue"]:
            text = f"- [ ] 🔴 **{m['date']}** ({abs(m['days_remaining'])}d OVERDUE): {link} — {m['event']}"
        elif m["days_remaining"] == 0:
            text = f"- [ ] ⚠️ **TODAY**: {link} — {m['event']}"
        else:
            text = f"- [ ] **{m['date']}** (in {m['days_remaining']}d): {link} — {m['event']}"
        all_events.append((m["days_remaining"], text))

    all_events.sort(key=lambda x: x[0])

    lines.append("## 1. Deadlines & Milestones")
    if all_events:
        lines.extend(text for _, text in all_events)
    else:
        lines.append("*No hard deadlines or milestones within this horizon.*")
    lines.append("")

    # Section 2: Ambient Social Pings & Birthdays
    lines.append("## 2. Ambient Social Pings & Birthdays")
    social_items: List[str] = []

    for b in data["birthdays"]:
        link = f"[[{b['rel_path']}|{b['name']}]]"
        if b["days_remaining"] == 0:
            social_items.append(f"- [ ] 🎂 **TODAY is {link}'s Birthday!**")
        else:
            social_items.append(f"- [ ] 🎂 **{b['next_date']}** (in {b['days_remaining']}d): {link}'s Birthday ({b['date']})")

    for s in data["social_pings"]:
        link = f"[[{s['rel_path']}|{s['name']}]]"
        if s["is_overdue"]:
            social_items.append(
                f"- [ ] 🔴 **Check in with {link}**: {s['elapsed_days']} days since contact "
                f"(cadence: {s['cadence_days']}d, {s['overdue_days']}d overdue)"
            )
        elif s["days_remaining"] == 0:
            social_items.append(
                f"- [ ] ⚠️ **Check in with {link}**: Due today ({s['cadence_days']}d cadence)"
            )
        else:
            social_items.append(
                f"- [ ] **{link}**: {s['elapsed_days']} days since contact "
                f"(cadence: {s['cadence_days']}d, due in {s['days_remaining']}d)"
            )

    if social_items:
        lines.extend(social_items)
    else:
        lines.append("*All relationships and social rhythms currently within cadence.*")
    lines.append("")

    return "\n".join(lines)


def write_notification(vault_path: Path, content: str, ref_date: str) -> Path:
    """Writes the markdown digest to .understory/notifications/horizon-YYYY-MM-DD.md."""
    ndir = vault_path / ".understory" / "notifications"
    ndir.mkdir(parents=True, exist_ok=True)
    out_file = ndir / f"horizon-{ref_date}.md"
    out_file.write_text(content, encoding="utf-8")
    return out_file


def main() -> int:
    parser = argparse.ArgumentParser(description="Deterministic Local-First Horizon Engine")
    parser.add_argument("--vault", type=str, default=None, help="Path to Obsidian vault root")
    parser.add_argument("--days", type=int, default=14, help="Horizon window in days (default: 14)")
    parser.add_argument("--today", type=str, default=None, help="Override reference date (YYYY-MM-DD)")
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown", help="Output format")
    parser.add_argument("--notify", action="store_true", help="Save digest to .understory/notifications/")
    parser.add_argument("--all", action="store_true", help="Scan all non-hidden vault directories")
    parser.add_argument("--quiet", action="store_true", help="Suppress stdout output")

    args = parser.parse_args()

    v_path = vault_root.require(args.vault, fallback_to_global=True)
    if not v_path.exists():
        print(f"Error: Vault path not found: {v_path}", file=sys.stderr)
        return 1

    ref_date = parse_date(args.today) if args.today else datetime.date.today()

    data = scan_horizon(v_path, days=args.days, reference_date=ref_date, scan_all=args.all)

    if args.format == "json":
        output_str = json.dumps(data, indent=2, ensure_ascii=False)
    else:
        output_str = format_markdown(data)

    if args.notify:
        notif_file = write_notification(v_path, output_str, data["reference_date"])
        if not args.quiet:
            print(f"Saved notification: {notif_file}")

    if not args.quiet:
        print(output_str)

    return 0


if __name__ == "__main__":
    sys.exit(main())
