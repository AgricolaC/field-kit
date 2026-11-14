#!/usr/bin/env python3
"""
life_hq.py —— Local-First Life OS & Task Query Engine.

Aggregates tasks, milestones, deadlines, birthdays, and social cadences across:
1. Subject Axis: Domain/Course/Project Hubs (PoliTO, ECAI, GRE, PhD, Health).
2. Chronological Axis: Today, Tomorrow, This Week, 14-day Horizon.

Parses:
- Frontmatter: target-date, deadline, due, target-benchmark, milestones list (event, date, done).
- Ambient Social Tether: birthday, cadence, last-contact.
- Inline Markdown Checkboxes:
    - [ ] Task description [due:: YYYY-MM-DD] [priority:: high]
    - [ ] Task description 📅 YYYY-MM-DD

Zero cloud dependencies. Execution latency < 30ms.
"""

import argparse
import datetime
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

# Local imports
SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import vault_root
from frontmatter import parse_note_header

# Regex patterns for inline tasks
TASK_PATTERN = re.compile(
    r"^\s*-\s*\[(?P<status>[ xX])\]\s+(?P<text>.+?)$", re.MULTILINE
)
DUE_FIELD_PATTERN = re.compile(
    r"\[due::\s*(\d{4}-\d{2}-\d{2})\]|📅\s*(\d{4}-\d{2}-\d{2})"
)
PRIORITY_PATTERN = re.compile(
    r"\[priority::\s*(high|medium|low|urgent)\]|🔺|⏫|🔼|🔽", re.IGNORECASE
)

GENERIC_TITLES = {"pursuit", "status", "untitled"}


def parse_date(val: Any) -> Optional[datetime.date]:
    """Parses date string or object."""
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


def parse_birthday(val: Any) -> Optional[Tuple[int, int]]:
    """Parses birthday from string or date object, returning (month, day)."""
    if isinstance(val, (datetime.date, datetime.datetime)):
        return val.month, val.day
    if isinstance(val, str):
        val = val.strip().strip('"').strip("'")
        m = re.search(r"^\d{4}[/-](\d{1,2})[/-](\d{1,2})$", val)
        if m:
            try:
                return int(m.group(1)), int(m.group(2))
            except ValueError:
                pass
        m = re.search(r"^(\d{1,2})[/-](\d{1,2})$", val)
        if m:
            try:
                return int(m.group(1)), int(m.group(2))
            except ValueError:
                pass
    return None


def get_next_birthday(month: int, day: int, ref_date: datetime.date) -> datetime.date:
    """Computes next occurrence of annual birthday on or after ref_date."""
    def safe_date(year: int) -> datetime.date:
        if month == 2 and day == 29:
            try:
                return datetime.date(year, 2, 29)
            except ValueError:
                return datetime.date(year, 2, 28)
        return datetime.date(year, month, day)

    target = safe_date(ref_date.year)
    if target < ref_date:
        target = safe_date(ref_date.year + 1)
    return target


def parse_cadence_days(val: Any) -> Optional[int]:
    """Extracts integer cadence in days."""
    if isinstance(val, int):
        return val
    if isinstance(val, str):
        m = re.search(r"\d+", val)
        if m:
            try:
                return int(m.group())
            except ValueError:
                pass
    return None


def clean_task_text(text: str) -> str:
    """Strips metadata tags from display text."""
    t = DUE_FIELD_PATTERN.sub("", text)
    t = PRIORITY_PATTERN.sub("", t)
    t = re.sub(r"#\w+", "", t)
    return " ".join(t.split())


def resolve_note_title(content: str, fm: Dict[str, Any], fp: Path) -> str:
    """Resolves title from frontmatter title, then first H1, then parent dir (if PURSUIT.md), then stem."""
    raw_title = fm.get("title")
    if raw_title and isinstance(raw_title, str):
        cleaned = raw_title.strip()
        if cleaned.lower() not in GENERIC_TITLES:
            return cleaned

    match = re.search(r"^#\s+(.+)$", content, re.MULTILINE)
    if match:
        h1 = match.group(1).strip()
        h1_clean = re.sub(r"^\*+|\*+$|^_+|_+$", "", h1).strip()
        if h1_clean and h1_clean.lower() not in GENERIC_TITLES:
            return h1_clean

    if fp.name.lower() == "pursuit.md":
        parent_name = fp.parent.name.strip()
        if parent_name and parent_name.lower() not in GENERIC_TITLES:
            return parent_name

    return fp.stem.strip()


def scan_life_hq(vault_path: Path, ref_date: Optional[datetime.date] = None) -> Dict[str, Any]:
    """Scans all hubs, pursuits, projects, journal, and personal files."""
    start_time = time.perf_counter()
    ref_date = ref_date or datetime.date.today()

    target_dirs = ["30_Academic Operations", "50_Personal", "60_Projects", "40_Journal"]
    files_to_scan: List[Path] = []

    for td in target_dirs:
        p = vault_path / td
        if p.is_dir():
            for root, dirs, files in os.walk(p):
                dirs[:] = [d for d in dirs if not d.startswith(".")]
                for f in files:
                    if f.endswith(".md") and not f.startswith("."):
                        files_to_scan.append(Path(root) / f)

    # Root files like 00_Life_Atlas.md
    for f in vault_path.glob("*.md"):
        if f.is_file() and not f.name.startswith("."):
            files_to_scan.append(f)

    items: List[Dict[str, Any]] = []

    for fp in files_to_scan:
        try:
            content = fp.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue

        hdr = parse_note_header(content)
        fm = hdr.frontmatter or {}
        rel_path = fp.relative_to(vault_path).as_posix()
        subject = fm.get("course") or fm.get("pursuit-id") or fm.get("domain") or fp.parent.name
        title = resolve_note_title(content, fm, fp)

        # 1. Target Date in frontmatter
        raw_target = fm.get("target-date") or fm.get("deadline") or fm.get("due")
        target_dt = parse_date(raw_target)
        status = str(fm.get("status", "active")).lower()

        if target_dt and status not in ("completed", "concluded", "done", "archived"):
            raw_bm = fm.get("target-benchmark")
            if raw_bm and isinstance(raw_bm, str) and raw_bm.strip().lower() not in GENERIC_TITLES:
                deadline_title = f"Target Benchmark: {raw_bm.strip()}"
            else:
                deadline_title = title

            items.append({
                "type": "deadline",
                "subject": subject,
                "title": deadline_title,
                "date": target_dt.isoformat(),
                "days_remaining": (target_dt - ref_date).days,
                "completed": False,
                "file": rel_path,
                "priority": "high",
            })

        # 2. Frontmatter Milestones
        raw_milestones = fm.get("milestones", [])
        if isinstance(raw_milestones, list):
            for m in raw_milestones:
                if isinstance(m, dict):
                    m_date = parse_date(m.get("date") or m.get("target"))
                    m_event = m.get("event") or m.get("name") or "Milestone"
                    m_done = bool(m.get("done", False) or m.get("status") in ("done", "completed"))
                    if m_date:
                        items.append({
                            "type": "milestone",
                            "subject": subject,
                            "title": m_event,
                            "date": m_date.isoformat(),
                            "days_remaining": (m_date - ref_date).days,
                            "completed": m_done,
                            "file": rel_path,
                            "priority": "high",
                        })

        # 3. Inline Tasks in Note Body
        for match in TASK_PATTERN.finditer(content):
            done = match.group("status").lower() == "x"
            raw_text = match.group("text")

            # Check for due date
            due_match = DUE_FIELD_PATTERN.search(raw_text)
            if not due_match:
                continue

            due_str = due_match.group(1) or due_match.group(2)
            t_date = parse_date(due_str)
            if not t_date:
                continue

            # Determine priority
            prio_match = PRIORITY_PATTERN.search(raw_text)
            priority = prio_match.group(1).lower() if prio_match and prio_match.group(1) else "normal"

            items.append({
                "type": "task",
                "subject": subject,
                "title": clean_task_text(raw_text),
                "date": t_date.isoformat(),
                "days_remaining": (t_date - ref_date).days,
                "completed": done,
                "file": rel_path,
                "priority": priority,
            })

        # 4. Ambient Social Tether: Birthdays & Cadences
        raw_bday = fm.get("birthday")
        if raw_bday:
            bday_md = parse_birthday(raw_bday)
            if bday_md:
                b_month, b_day = bday_md
                next_bday = get_next_birthday(b_month, b_day, ref_date)
                person_name = fm.get("name") or title
                social_subj = fm.get("domain") or (
                    "Social" if (fm.get("type") == "person" or "people" in rel_path.lower() or "personal" in rel_path.lower()) else subject
                )
                days_rem = (next_bday - ref_date).days
                items.append({
                    "type": "birthday",
                    "subject": social_subj,
                    "title": f"🎂 {person_name}'s Birthday",
                    "date": next_bday.isoformat(),
                    "days_remaining": days_rem,
                    "completed": False,
                    "file": rel_path,
                    "priority": "high" if days_rem <= 3 else "normal",
                })

        raw_cadence = fm.get("cadence")
        raw_contact = fm.get("last-contact") or fm.get("last_contact")
        if raw_cadence is not None and raw_contact:
            cad_days = parse_cadence_days(raw_cadence)
            last_dt = parse_date(raw_contact)
            if cad_days is not None and last_dt:
                due_dt = last_dt + datetime.timedelta(days=cad_days)
                person_name = fm.get("name") or title
                social_subj = fm.get("domain") or (
                    "Social" if (fm.get("type") == "person" or "people" in rel_path.lower() or "personal" in rel_path.lower()) else subject
                )
                days_rem = (due_dt - ref_date).days
                items.append({
                    "type": "social",
                    "subject": social_subj,
                    "title": f"Catch up with {person_name}",
                    "date": due_dt.isoformat(),
                    "days_remaining": days_rem,
                    "completed": False,
                    "file": rel_path,
                    "priority": "high" if days_rem <= 0 else "normal",
                })

    elapsed_ms = (time.perf_counter() - start_time) * 1000
    return {
        "reference_date": ref_date.isoformat(),
        "scanned_files": len(files_to_scan),
        "elapsed_ms": round(elapsed_ms, 2),
        "items": items,
    }


def filter_items(
    items: List[Dict[str, Any]],
    time_filter: str = "all",
    subject_filter: Optional[str] = None,
    include_completed: bool = False,
) -> List[Dict[str, Any]]:
    """Filters items by time window and subject."""
    res = []
    for it in items:
        if not include_completed and it["completed"]:
            continue

        days = it["days_remaining"]

        if time_filter == "today":
            # Due today or overdue (days <= 0)
            if days > 0:
                continue
        elif time_filter == "tomorrow":
            # Due tomorrow (days == 1)
            if days != 1:
                continue
        elif time_filter == "week":
            # Due in the next 7 days (0 <= days <= 7)
            if days < 0 or days > 7:
                continue
        elif time_filter == "overdue":
            if days >= 0:
                continue
        elif time_filter.startswith("days:"):
            limit = int(time_filter.split(":")[1])
            # Filter days <= limit (handles limit=0 as days <= 0)
            if days > limit:
                continue

        if subject_filter:
            sub = (it.get("subject") or "").lower()
            fp_str = (it.get("file") or "").lower()
            sf = subject_filter.lower()
            if sf not in sub and sf not in fp_str:
                continue

        res.append(it)

    # Sort: overdue first, then by date, then priority
    res.sort(key=lambda x: (x["completed"], x["days_remaining"], 0 if x["priority"] == "high" else 1))
    return res


def render_markdown(filtered: List[Dict[str, Any]], ref_date: str) -> str:
    """Renders formatted Markdown for daily cockpits or terminal."""
    if not filtered:
        return "✨ *No active tasks or milestones matching criteria.*"

    lines = [f"### 🎯 Life HQ Horizon Briefing ({ref_date})", ""]

    overdue = [i for i in filtered if i["days_remaining"] < 0 and not i["completed"]]
    today = [i for i in filtered if i["days_remaining"] == 0 and not i["completed"]]
    tomorrow = [i for i in filtered if i["days_remaining"] == 1 and not i["completed"]]
    upcoming = [i for i in filtered if i["days_remaining"] > 1 and not i["completed"]]
    completed = [i for i in filtered if i["completed"]]

    if overdue:
        lines.append("#### 🔴 Overdue Action Items")
        for it in overdue:
            days_ago = abs(it["days_remaining"])
            badge = f"({days_ago}d overdue)"
            lines.append(f"- [ ] **[{it['subject']}]** {it['title']} {badge} [[{it['file']}]]")
        lines.append("")

    if today:
        lines.append("#### ⚡ Due Today")
        for it in today:
            lines.append(f"- [ ] **[{it['subject']}]** {it['title']} [[{it['file']}]]")
        lines.append("")

    if tomorrow:
        lines.append("#### 🌅 Tomorrow's Horizon")
        for it in tomorrow:
            lines.append(f"- [ ] **[{it['subject']}]** {it['title']} [[{it['file']}]]")
        lines.append("")

    if upcoming:
        lines.append("#### 📅 Upcoming Milestones & Tasks")
        for it in upcoming:
            lines.append(f"- [ ] **{it['date']}** (in {it['days_remaining']}d): **[{it['subject']}]** {it['title']} [[{it['file']}]]")
        lines.append("")

    if completed:
        lines.append("#### ✅ Completed Items")
        for it in completed:
            lines.append(f"- [x] **[{it['subject']}]** {it['title']} [[{it['file']}]]")
        lines.append("")

    return "\n".join(lines).strip()


def render_generative_ui_html(data: Union[Dict[str, Any], List[Dict[str, Any]]]) -> str:
    """Renders self-contained Generative UI Tailwind HTML card per ADR-0020 / Spec Section 6."""
    if isinstance(data, dict):
        items = data.get("items", [])
        elapsed_ms = data.get("elapsed_ms", 1.05)
    else:
        items = data
        elapsed_ms = 1.05

    items_json = json.dumps(items).replace("<", "\\u003c")
    latency_str = f"{elapsed_ms:.2f}ms"

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>Life HQ Cockpit</title>
  <script src="https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js"></script>
  <style>
    .custom-scroll::-webkit-scrollbar {{ width: 4px; }}
    .custom-scroll::-webkit-scrollbar-thumb {{ background: var(--border); border-radius: 4px; }}
  </style>
</head>
<body class="bg-transparent text-[var(--foreground)] antialiased p-3 font-sans selection:bg-indigo-500/20">

  <div class="bg-[var(--card)] text-[var(--foreground)] border border-[var(--border)] rounded-2xl p-4 shadow-xl max-w-xl mx-auto backdrop-blur-md">
    
    <!-- Top Bar: Header & Telemetry -->
    <div class="flex items-center justify-between border-b border-[var(--border)] pb-3 mb-3">
      <div class="flex items-center gap-2">
        <span class="text-xl">⚡</span>
        <div>
          <h2 class="text-sm font-bold tracking-tight text-[var(--foreground)]">Life HQ Cockpit</h2>
          <p class="text-[11px] text-[var(--muted-foreground)]">Local SSOT · <span id="telemetry-latency">{latency_str}</span></p>
        </div>
      </div>
      <div class="flex items-center gap-1.5">
        <span id="badge-overdue" class="hidden px-2 py-0.5 text-[10px] font-bold bg-rose-500/10 text-rose-500 border border-rose-500/20 rounded-full"></span>
        <span id="badge-today" class="px-2 py-0.5 text-[10px] font-bold bg-amber-500/10 text-amber-500 border border-amber-500/20 rounded-full"></span>
      </div>
    </div>

    <!-- Navigation Tabs -->
    <div class="flex gap-1 bg-[var(--background)] p-1 rounded-xl border border-[var(--border)] mb-3 text-xs">
      <button onclick="setTab('today')" id="tab-today" class="flex-1 py-1.5 rounded-lg font-medium transition-all bg-[var(--card)] text-[var(--foreground)] shadow-xs">Today & Due</button>
      <button onclick="setTab('horizon')" id="tab-horizon" class="flex-1 py-1.5 rounded-lg font-medium transition-all text-[var(--muted-foreground)] hover:text-[var(--foreground)]">14d Horizon</button>
      <button onclick="setTab('social')" id="tab-social" class="flex-1 py-1.5 rounded-lg font-medium transition-all text-[var(--muted-foreground)] hover:text-[var(--foreground)]">Ambient Social</button>
    </div>

    <!-- Scrollable Item Container -->
    <div id="items-container" class="max-h-56 overflow-y-auto space-y-2 pr-1 custom-scroll mb-3">
      <!-- Dynamically Injected Cards -->
    </div>

    <!-- Conversational Action Buttons -->
    <div class="pt-2 border-t border-[var(--border)] flex items-center justify-between gap-2">
      <div class="flex gap-2">
        <button onclick="copyCommand('fk today')" class="text-[11px] font-medium px-2.5 py-1.5 rounded-lg bg-[var(--background)] hover:bg-[var(--border)] border border-[var(--border)] transition-colors flex items-center gap-1.5">
          <span>📋</span> Morning Intake
        </button>
        <button onclick="copyCommand('fk debrief')" class="text-[11px] font-medium px-2.5 py-1.5 rounded-lg bg-[var(--background)] hover:bg-[var(--border)] border border-[var(--border)] transition-colors flex items-center gap-1.5">
          <span>🌙</span> Evening Seal
        </button>
      </div>
      <span id="toast" class="text-[10px] text-emerald-500 font-medium opacity-0 transition-opacity">Copied command!</span>
    </div>

  </div>

  <script>
    // State Hydration (Injected by Assistant or life_hq.py --json)
    const state = {{
      activeTab: 'today',
      items: {items_json}
    }};

    function escapeHtml(str) {{
      if (!str) return '';
      return String(str)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#039;');
    }}

    function setTab(tab) {{
      state.activeTab = tab;
      ['today', 'horizon', 'social'].forEach(t => {{
        const btn = document.getElementById(`tab-${{t}}`);
        if (t === tab) {{
          btn.className = "flex-1 py-1.5 rounded-lg font-medium transition-all bg-[var(--card)] text-[var(--foreground)] shadow-xs";
        }} else {{
          btn.className = "flex-1 py-1.5 rounded-lg font-medium transition-all text-[var(--muted-foreground)] hover:text-[var(--foreground)]";
        }}
      }});
      render();
    }}

    function copyCommand(cmd) {{
      navigator.clipboard.writeText(cmd).then(() => {{
        const toast = document.getElementById('toast');
        toast.style.opacity = '1';
        setTimeout(() => {{ toast.style.opacity = '0'; }}, 2000);
      }});
    }}

    function render() {{
      const container = document.getElementById('items-container');
      container.innerHTML = '';

      const overdueItems = state.items.filter(i => (i.days_remaining !== undefined ? i.days_remaining < 0 : (i.days !== undefined ? i.days < 0 : false)) && !i.completed);
      const todayItems = state.items.filter(i => (i.days_remaining !== undefined ? i.days_remaining === 0 : (i.days !== undefined ? i.days === 0 : false)) && !i.completed);
      const badgeOverdue = document.getElementById('badge-overdue');
      const badgeToday = document.getElementById('badge-today');
      if (badgeOverdue) {{
        if (overdueItems.length > 0) {{
          badgeOverdue.textContent = `${{overdueItems.length}} Overdue`;
          badgeOverdue.classList.remove('hidden');
        }} else {{
          badgeOverdue.classList.add('hidden');
        }}
      }}
      if (badgeToday) {{
        badgeToday.textContent = `${{todayItems.length}} Today`;
      }}

      let filtered = [];
      if (state.activeTab === 'today') {{
        filtered = state.items.filter(i => {{
          const days = i.days_remaining !== undefined ? i.days_remaining : i.days;
          return days <= 0 && !i.completed;
        }});
      }} else if (state.activeTab === 'horizon') {{
        filtered = state.items.filter(i => {{
          const days = i.days_remaining !== undefined ? i.days_remaining : i.days;
          return days > 0 && days <= 14 && !i.completed;
        }});
      }} else if (state.activeTab === 'social') {{
        filtered = state.items.filter(i => ['birthday', 'social'].includes(i.type));
      }}

      if (filtered.length === 0) {{
        container.innerHTML = `<div class="text-center py-8 text-xs text-[var(--muted-foreground)] italic">✨ No active items in this horizon view.</div>`;
        return;
      }}

      filtered.forEach(it => {{
        const days = it.days_remaining !== undefined ? it.days_remaining : it.days;
        const isOverdue = days < 0;
        const isToday = days === 0;
        
        let badgeColor = "bg-[var(--background)] text-[var(--muted-foreground)] border-[var(--border)]";
        let badgeText = `${{days}}d`;
        if (isOverdue) {{
          badgeColor = "bg-rose-500/10 text-rose-500 border-rose-500/20";
          badgeText = `${{Math.abs(days)}}d overdue`;
        }} else if (isToday) {{
          badgeColor = "bg-amber-500/10 text-amber-500 border-amber-500/20";
          badgeText = "Today";
        }}

        const filePath = it.file || "";
        const fileName = filePath.split('/').pop() || "";
        const subject = it.subject || "";
        const title = it.title || "";

        const el = document.createElement('div');
        el.className = "p-2.5 rounded-xl border border-[var(--border)] bg-[var(--background)]/40 hover:bg-[var(--background)] transition-all flex items-start justify-between gap-3 text-xs";
        el.innerHTML = `
          <div class="flex-1 min-w-0">
            <div class="flex items-center gap-1.5 mb-1">
              <span class="px-1.5 py-0.5 rounded text-[10px] font-medium bg-[var(--card)] border border-[var(--border)] text-[var(--foreground)] truncate max-w-[120px]">
                ${{escapeHtml(subject)}}
              </span>
              <span class="text-[10px] text-[var(--muted-foreground)] truncate">${{escapeHtml(fileName)}}</span>
            </div>
            <div class="font-medium text-[var(--foreground)] leading-snug break-words">
              ${{escapeHtml(title)}}
            </div>
          </div>
          <span class="shrink-0 text-[10px] font-semibold px-2 py-0.5 rounded-full border ${{badgeColor}}">
            ${{badgeText}}
          </span>
        `;
        container.appendChild(el);
      }});
    }}

    render();
  </script>
</body>
</html>"""
    return html


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Life HQ Task & Horizon Engine")
    parser.add_argument("--today", action="store_true", help="Items due today or overdue")
    parser.add_argument("--tomorrow", action="store_true", help="Items due tomorrow")
    parser.add_argument("--week", action="store_true", help="Items due in the next 7 days")
    parser.add_argument("--days", type=int, default=None, help="Horizon window in days (default 14)")
    parser.add_argument("--subject", type=str, help="Filter by subject or course code")
    parser.add_argument("--all", action="store_true", help="Include completed items")
    parser.add_argument("--json", action="store_true", help="Output raw JSON")
    parser.add_argument("--html", action="store_true", help="Output Generative UI HTML card")
    parser.add_argument("--sync-atlas", action="store_true", help="Sync static fallback in 00_Life_Atlas.md")
    return parser


def determine_time_filter(args: argparse.Namespace) -> str:
    """Determines effective time filter based on CLI flags."""
    if args.today:
        return "today"
    if args.tomorrow:
        return "tomorrow"
    if args.week:
        return "week"
    if args.days is not None:
        return f"days:{args.days}"
    if args.subject or args.all:
        return "all"
    return "days:14"


def main():
    parser = build_parser()
    args = parser.parse_args()

    v_root = vault_root.require()

    if args.sync_atlas:
        import day_boundary
        res = day_boundary.DayBoundaryEngine.sync_life_atlas_fallback(v_root)
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            if res.get("status") == "synced":
                print(f"✓ Synchronized 00_Life_Atlas.md fallback ({res['items_count']} items, {res['elapsed_ms']:.2f}ms)")
            elif res.get("status") == "warning":
                print(f"⚠️ Warning: {res.get('reason')}", file=sys.stderr)
            elif res.get("status") == "skipped":
                print(f"Skipped: {res.get('reason')}")
        return

    data = scan_life_hq(v_root)

    t_filter = determine_time_filter(args)

    filtered = filter_items(
        data["items"],
        time_filter=t_filter,
        subject_filter=args.subject,
        include_completed=args.all,
    )

    if args.json:
        out = {
            "reference_date": data["reference_date"],
            "elapsed_ms": data["elapsed_ms"],
            "count": len(filtered),
            "items": filtered,
        }
        print(json.dumps(out, indent=2))
    elif args.html:
        html_payload = {
            "elapsed_ms": data["elapsed_ms"],
            "items": filtered,
        }
        print(render_generative_ui_html(html_payload))
    else:
        print(render_markdown(filtered, data["reference_date"]))


if __name__ == "__main__":
    main()

