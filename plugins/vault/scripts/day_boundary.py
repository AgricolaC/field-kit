#!/usr/bin/env python3
"""
day_boundary.py —— Three-Phase Day-Boundary Cockpit Engine for the Obsidian Vault.

Provides the DayBoundaryEngine module encapsulating:
- Phase 1: Morning intake (scaffold_today) with biometrics, nutrition, spatial logistics,
  mid-day target, hard horizons from horizon.py, and oral hygiene nudges.
- Phase 2: Mid-day pulse calibration (midday_pulse) auditing morning deliverables,
  energy check, and afternoon focus mode adjustment.
- Phase 3: Shutdown debrief & narrative recall (seal_debrief) recording narrative recall,
  evaluating validated baseline scores, capturing sovereign 1-10 effort telemetry,
  and automatically triggering telemetry_sync.py.

Stdlib-only per ADR-0001 / ADR-0013 / ADR-0021.
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import horizon

try:
    import telemetry_sync
except ImportError:
    telemetry_sync = None  # type: ignore


class DayBoundaryError(Exception):
    """Base exception for DayBoundaryEngine errors."""


class CockpitNotFoundError(DayBoundaryError, FileNotFoundError):
    """Raised when Daily Cockpit note does not exist."""


class DayBoundaryEngine:
    """Engine for three-phase day-boundary cockpit operations."""

    def __init__(self, vault: Optional[Union[str, Path]] = None) -> None:
        self.vault = Path(vault).resolve() if vault else None

    @staticmethod
    def parse_life_atlas_roster(vault: Path) -> List[str]:
        """Extract active focal roster entries from 00_Life_Atlas.md table."""
        atlas_file = vault / "00_Life_Atlas.md"
        roster_lines: List[str] = []
        if atlas_file.exists():
            text = atlas_file.read_text(encoding="utf-8")
            in_section_1 = False
            for line in text.splitlines():
                if "## I. Active Focal Roster" in line or "## I." in line:
                    in_section_1 = True
                    continue
                if in_section_1 and line.startswith("## "):
                    break
                if (
                    in_section_1
                    and line.strip().startswith("|")
                    and not line.strip().startswith("|---")
                    and "Category" not in line
                ):
                    parts = [
                        p.replace(r"\|", "|").strip()
                        for p in re.split(r"(?<!\\)\|", line)
                        if p.strip()
                    ]
                    if len(parts) >= 2 and not all(set(p) <= set("-:") for p in parts):
                        # Heal wikilinks split by unescaped pipes
                        if len(parts) >= 3 and parts[1].count("[[") > parts[1].count("]]") and "]]" in parts[2]:
                            parts[1] = f"{parts[1]}|{parts[2]}"
                            parts.pop(2)
                        cat = parts[0].strip("* ")
                        focus = ""
                        if len(parts) >= 7 and parts[6]:
                            focus = f" — {parts[6]}"
                        elif len(parts) in (4, 5) and parts[3]:
                            focus = f" — {parts[3]}"
                        roster_lines.append(f"- **{cat}**: {parts[1]}{focus}")

        if not roster_lines:
            roster_lines.append(
                "- **Biogenic (Health)**: [[60_Projects/sleep/PURSUIT|Sleep Architecture Stabilization]]"
            )
            roster_lines.append(
                "- **Academic**: [[30_Academic Operations/PoliTO/PURSUIT|PoliTO Exam Sprint]]"
            )
            roster_lines.append(
                "- **Technical**: [[60_Projects/field-kit/PURSUIT|field-kit Workbench]]"
            )
        return roster_lines

    @classmethod
    def sync_life_atlas_fallback(
        cls, vault: Optional[Union[str, Path]] = None, ref_date: Optional[Union[date, datetime]] = None
    ) -> Dict[str, Any]:
        """
        Synchronizes the static markdown fallback in 00_Life_Atlas.md between
        <!-- LIFE_HQ_START --> and <!-- LIFE_HQ_END --> using life_hq.py data.
        """
        vault_path = Path(vault).resolve() if vault else None
        if vault_path is None:
            raise DayBoundaryError("Vault path must be provided to sync_life_atlas_fallback")

        atlas_file = vault_path / "00_Life_Atlas.md"
        if not atlas_file.exists():
            return {"status": "skipped", "reason": "00_Life_Atlas.md not found"}

        if isinstance(ref_date, datetime):
            ref_dt = ref_date.date()
        else:
            ref_dt = ref_date or date.today()
        today_iso = ref_dt.isoformat()

        # Query life_hq engine
        try:
            import life_hq
            hq_data = life_hq.scan_life_hq(vault_path, ref_date=ref_dt)
            filtered = life_hq.filter_items(hq_data["items"], time_filter="days:14", include_completed=False)
            rendered_md = life_hq.render_markdown(filtered, today_iso)
        except Exception:
            return {"status": "skipped", "reason": "life_hq module unavailable"}

        callout_lines = [
            f"> [!note]- 📋 Headless Horizon Snapshot (Updated: {today_iso})",
            "> *Static fallback generated by day_boundary.py / life_hq.py for non-Dataview viewers.*",
            ">",
        ]
        for line in rendered_md.splitlines():
            callout_lines.append(f"> {line}" if line.strip() else ">")

        fallback_block = "\n" + "\n".join(callout_lines) + "\n"

        content = atlas_file.read_text(encoding="utf-8")
        start_tag = "<!-- LIFE_HQ_START -->"
        end_tag = "<!-- LIFE_HQ_END -->"

        start_idx = content.find(start_tag)
        end_idx = content.find(end_tag)

        if (
            start_idx == -1
            or end_idx == -1
            or end_idx <= start_idx
            or content.count(start_tag) != 1
            or content.count(end_tag) != 1
        ):
            return {
                "status": "warning",
                "reason": "Boundary markers <!-- LIFE_HQ_START --> or <!-- LIFE_HQ_END --> missing, inverted, or duplicate",
            }

        new_content = (
            content[: start_idx + len(start_tag)]
            + fallback_block
            + content[end_idx:]
        )

        atlas_file.write_text(new_content, encoding="utf-8")
        return {
            "status": "synced",
            "date": today_iso,
            "items_count": len(filtered),
            "elapsed_ms": hq_data["elapsed_ms"],
        }

    @staticmethod
    def update_pursuit_milestone(
        vault: Path, pursuit_arg: str, milestone_arg: str
    ) -> Optional[str]:
        """Locate pursuit and mark specified milestone as completed."""
        if not (pursuit_arg and milestone_arg):
            return None

        p_path = vault / pursuit_arg
        if p_path.is_dir():
            if (p_path / "PURSUIT.md").is_file():
                p_path = p_path / "PURSUIT.md"
            elif (p_path / f"{p_path.name}.md").is_file():
                p_path = p_path / f"{p_path.name}.md"

        if not p_path.exists():
            matches = [m for m in vault.rglob(f"*{pursuit_arg}*") if m.is_file()]
            if not matches:
                dir_matches = [m for m in vault.rglob(f"*{pursuit_arg}*") if m.is_dir()]
                for d in dir_matches:
                    if (d / "PURSUIT.md").is_file():
                        matches.append(d / "PURSUIT.md")
                        break
            if matches:
                p_path = matches[0]

        if not (p_path.exists() and p_path.is_file()):
            return None

        p_text = p_path.read_text(encoding="utf-8")
        if milestone_arg not in p_text:
            return None

        # 1. Check for markdown task checkbox: - [ ] ... <milestone>
        if re.search(rf"- \[ \]\s+.*?{re.escape(milestone_arg)}", p_text):
            p_text = re.sub(
                rf"- \[ \]\s+(.*?{re.escape(milestone_arg)})", r"- [x] \1", p_text
            )
            p_path.write_text(p_text, encoding="utf-8")
            return str(p_path.relative_to(vault))

        # 2. Check for yaml event block: event: "..."
        if re.search(rf'event:\s*["\']?{re.escape(milestone_arg)}["\']?', p_text):
            pattern = rf'(event:\s*["\']?{re.escape(milestone_arg)}["\']?)'
            p_text = re.sub(pattern, r"\1\n    done: true", p_text, count=1)
            p_path.write_text(p_text, encoding="utf-8")
            return str(p_path.relative_to(vault))

        return None

    @classmethod
    def scaffold_today(
        cls,
        vault: Optional[Union[str, Path]] = None,
        target_date: Optional[Union[str, date, datetime]] = None,
        vitality_physical: float = 4.0,
        vitality_mental: float = 3.0,
        waking: str = "08:30",
        wake_time: Optional[str] = None,
        sleep_time: Optional[str] = None,
        sleep_duration_hours: Optional[float] = None,
        sleep_quality: Optional[int] = None,
        nutrition_plan: Optional[str] = None,
        transit_whereabouts: Optional[str] = None,
        midday_target: Optional[str] = None,
        force: bool = False,
    ) -> Dict[str, Any]:
        """
        Phase 1: Morning intake. Scaffolds Daily Cockpit 40_Journal/YYYY-MM-DD.md
        with biometrics, habits, hard horizons, and three-phase operational zones.
        """
        vault_path = Path(vault).resolve() if vault else None
        if vault_path is None:
            raise DayBoundaryError("Vault path must be provided to scaffold_today")

        from operator_profile import load_profile, scaffold_daily
        if load_profile(vault_path) is not None:
            return scaffold_daily(vault_path, target_date, wake_time=wake_time, sleep_time=sleep_time,
                                  sleep_duration_hours=sleep_duration_hours, sleep_quality=sleep_quality,
                                  nutrition_plan=nutrition_plan, transit_whereabouts=transit_whereabouts,
                                  midday_target=midday_target)
        if (vault_path / '.understory/release.json').exists():
            raise ValueError('Önce kullanıcı profilini kurulum görüşmesinde oluşturun.')

        if isinstance(target_date, (date, datetime)):
            today_dt = target_date if isinstance(target_date, date) else target_date.date()
        elif target_date:
            today_dt = horizon.parse_date(str(target_date)) or date.today()
        else:
            today_dt = date.today()

        date_str = today_dt.isoformat()
        journal_dir = vault_path / "40_Journal"
        journal_dir.mkdir(parents=True, exist_ok=True)
        cockpit_file = journal_dir / f"{date_str}.md"

        if cockpit_file.exists() and not force:
            lines = [
                f"Daily Cockpit for {date_str} already exists: {cockpit_file.relative_to(vault_path)}",
                "Use --force to overwrite or edit the note directly.",
            ]
            return {
                "path": str(cockpit_file),
                "date": date_str,
                "status": "existing",
                "created": False,
                "combined_events": 0,
                "lines": lines,
            }

        phys = float(vitality_physical)
        ment = float(vitality_mental)
        final_wake = str(wake_time or waking or "08:30")
        sleep_time_str = f'"{sleep_time}"' if sleep_time else '""'
        sleep_dur_str = str(sleep_duration_hours) if sleep_duration_hours is not None else ""
        sleep_qual_str = str(sleep_quality) if sleep_quality is not None else ""

        # Query horizons
        horizon_data = horizon.scan_horizon(vault_path, days=14, reference_date=today_dt)
        deadlines = horizon_data.get("deadlines", [])
        milestones = horizon_data.get("milestones", [])
        birthdays = horizon_data.get("birthdays", [])
        social = horizon_data.get("social_pings", [])

        horizon_lines: List[str] = []
        combined_events: List[Tuple[int, str]] = []

        for d in deadlines:
            link = f"[[{d['rel_path']}|{d['title']}]]"
            regime_label = f" [{d.get('regime')}]" if d.get("regime") else ""
            if d["is_overdue"]:
                combined_events.append(
                    (
                        d["days_remaining"],
                        f"- [ ] 🔴 **{d['target_date']}** ({abs(d['days_remaining'])}d OVERDUE): {link} — Target Deadline{regime_label}",
                    )
                )
            elif d["days_remaining"] == 0:
                combined_events.append(
                    (0, f"- [ ] ⚠️ **TODAY**: {link} — Target Deadline{regime_label}")
                )
            else:
                combined_events.append(
                    (
                        d["days_remaining"],
                        f"- [ ] **{d['target_date']}** (in {d['days_remaining']}d): {link} — Target Deadline{regime_label}",
                    )
                )

        for m in milestones:
            link = f"[[{m['rel_path']}|{m['title']}]]"
            if m["is_overdue"]:
                combined_events.append(
                    (
                        m["days_remaining"],
                        f"- [ ] 🔴 **{m['date']}** ({abs(m['days_remaining'])}d OVERDUE): {link} — {m['event']}",
                    )
                )
            elif m["days_remaining"] == 0:
                combined_events.append((0, f"- [ ] ⚠️ **TODAY**: {link} — {m['event']}"))
            else:
                combined_events.append(
                    (
                        m["days_remaining"],
                        f"- [ ] **{m['date']}** (in {m['days_remaining']}d): {link} — {m['event']}",
                    )
                )

        combined_events.sort(key=lambda x: x[0])
        if combined_events:
            horizon_lines.extend(text for _, text in combined_events)
        else:
            horizon_lines.append("*No hard deadlines or milestones in the next 14 days.*")

        social_lines: List[str] = []
        for b in birthdays:
            link = f"[[{b['rel_path']}|{b['name']}]]"
            if b["days_remaining"] == 0:
                social_lines.append(f"- [ ] 🎂 **TODAY is {link}'s Birthday!**")
            else:
                social_lines.append(
                    f"- [ ] 🎂 **{b['next_date']}** (in {b['days_remaining']}d): {link}'s Birthday ({b['date']})"
                )

        for s in social[:2]:
            link = f"[[{s['rel_path']}|{s['name']}]]"
            if s["is_overdue"]:
                social_lines.append(
                    f"- [ ] 🔴 **Check in with {link}**: {s['elapsed_days']}d since contact ({s['overdue_days']}d overdue)"
                )
            elif s["days_remaining"] == 0:
                social_lines.append(
                    f"- [ ] ⚠️ **Check in with {link}**: Due today ({s['cadence_days']}d cadence)"
                )
            else:
                social_lines.append(
                    f"- [ ] **{link}**: {s['elapsed_days']}d since contact (due in {s['days_remaining']}d)"
                )

        if not social_lines:
            social_lines.append("*All relationships and social rhythms currently within cadence.*")

        roster_lines = cls.parse_life_atlas_roster(vault_path)

        nutrition_val = nutrition_plan or "Clean whole-food breakfast planned."
        transit_val = transit_whereabouts or "Home desk focus block."
        target_val = midday_target or "Morning core focus sprint."

        content = f"""---
type: daily-cockpit
date: {date_str}
vitality-pulse:
  physical: {phys}
  mental: {ment}
status: active

# Biogenic Ground Truth (ADR 0021)
biometrics:
  wake-time: "{final_wake}"
  sleep-time: {sleep_time_str}
  sleep-duration-hours: {sleep_dur_str}
  sleep-quality: {sleep_qual_str}

# 🏛️ Tier 1: Invariant Meta-Habit Tetrad + Oral Health (ADR 0013, ADR 0021)
habits:
  sleep-anchor: false       # Wake anchor held; circadian walkback respected
  deep-focus: false         # >= 3h uninterrupted theoretical / quant sprint
  physical-movement: false  # Run, conditioning, or campus foot transit
  concept-synthesis: false  # Permanent concept card created/refined in 20_Concepts/
  oral-hygiene: false       # Morning & evening dental care

# ⚡ Tier 2: Active Pursuit Sprints (From 00_Life_Atlas.md)
pursuit-sprints:
  polito-drills: false
  gre-quant-set: false
  phd-faculty-action: false

# Catholic Effort Telemetry (1 to 10 scale + qualitative proof)
effort-telemetry:
  vitality:
    score: 
    proof: ""
  intellectual-depth:
    score: 
    proof: ""
  strategic-agency:
    score: 
    proof: ""
  character-integrity:
    score: 
    proof: ""
  relational-presence:
    score: 
    proof: ""
  attentional-slack:
    score: 
    proof: ""
---

# Daily Cockpit — {date_str}

## 1. Morning Intake & Somatic Ground Truth
<!-- ## 1. Biological Ground Truth -->
- **Waking Time**: {final_wake}
- **Vitality Rating**: {phys}/5 physical, {ment}/5 mental.
- **Nutrition Plan**: {nutrition_val}
- **Transit & Whereabouts (Next 2h)**: {transit_val}
- **Mid-Day Focus Target**: {target_val}
- **Somatic Health & Dental**: [ ] Morning oral hygiene, hydration, posture floor checked.

### Hard Horizons & Outside World (Next 14 Days)
""" + "\n".join(horizon_lines) + f"""

### Ambient Tether (Social & Administrative)
""" + "\n".join(social_lines) + f"""

### Active Focal Pursuits (From Life Atlas)
""" + "\n".join(roster_lines) + f"""

## 2. Mid-Day Pulse Calibration
- **Deliverables So Far**: 
- **Context & Energy Check**: 
- **Afternoon Mode Adjustment**: 

## 3. Daily Narrative & Operational Recall
<!-- Conversational recall: study accomplishments, exercise, nutrition, relational presence, and operational friction. -->
- 

## 4. Catholic Effort Telemetry
<!-- Sovereign 1-10 scores and qualitative proof lines calibrated with agent baseline inference. -->
- **Vitality**: 
- **Intellectual Depth**: 
- **Strategic Agency**: 
- **Character Integrity**: 
- **Relational Presence**: 
- **Attentional Slack**: 
- **Tomorrow Scoping**: Wake anchor target & primary sprint priority.

## 5. Daily Deliverables & Focus (Max 2–3)
- [ ] {target_val}
- [ ] 

## 6. Daily Scratchpad & Notes
<!-- Freeform capture during the day -->

## 7. Evening Debrief
<!-- Populated via fk debrief or seal_debrief -->
- Status: Active
"""

        cockpit_file.write_text(content, encoding="utf-8")

        fallback_res = cls.sync_life_atlas_fallback(vault_path, ref_date=today_dt)

        lines = [
            f"✓ Scaffolding Daily Cockpit: 40_Journal/{date_str}.md",
            f"  Wake: {final_wake} | Vitality: {phys}/5 phys, {ment}/5 ment",
            f"  Surfaced {len(combined_events)} upcoming horizons, {len(social_lines)} social touchpoints.",
            "  Somatic Reminder: Remember morning dental hygiene, hydration, and posture floor.",
        ]
        if fallback_res.get("status") == "synced":
            lines.append(
                f"  Synced 00_Life_Atlas.md fallback ({fallback_res['items_count']} items in {fallback_res['elapsed_ms']:.2f}ms)."
            )

        return {
            "path": str(cockpit_file),
            "date": date_str,
            "status": "active",
            "created": True,
            "combined_events": len(combined_events),
            "lines": lines,
            "fallback_sync": fallback_res,
        }

    @classmethod
    def midday_pulse(
        cls,
        vault: Optional[Union[str, Path]] = None,
        target_date: Optional[Union[str, date, datetime]] = None,
        deliverables_done: str = "",
        energy_check: str = "",
        afternoon_mode: str = "",
    ) -> Dict[str, Any]:
        """
        Phase 2: Mid-day pulse calibration. Audits morning deliverables and calibrates afternoon mode.
        """
        vault_path = Path(vault).resolve() if vault else None
        if vault_path is None:
            raise DayBoundaryError("Vault path must be provided to midday_pulse")

        from operator_profile import load_profile, update_daily
        if load_profile(vault_path) is not None:
            return update_daily(vault_path, target_date, mode='pulse', completed=deliverables_done,
                                energy_check=energy_check, afternoon_mode=afternoon_mode)

        if isinstance(target_date, (date, datetime)):
            today_dt = target_date if isinstance(target_date, date) else target_date.date()
        elif target_date:
            today_dt = horizon.parse_date(str(target_date)) or date.today()
        else:
            today_dt = date.today()

        date_str = today_dt.isoformat()
        cockpit_file = vault_path / "40_Journal" / f"{date_str}.md"
        if not cockpit_file.exists():
            raise CockpitNotFoundError(f"No Daily Cockpit found for {date_str} at {cockpit_file}")

        content = cockpit_file.read_text(encoding="utf-8")
        done_val = deliverables_done or "Morning target reviewed."
        energy_val = energy_check or "Focus steady, hydration checked."
        mode_val = afternoon_mode or "Proceeding with planned sprint."

        pulse_block = f"""## 2. Mid-Day Pulse Calibration
- **Deliverables So Far**: {done_val}
- **Context & Energy Check**: {energy_val}
- **Afternoon Mode Adjustment**: {mode_val}
"""

        if "## 2. Mid-Day Pulse Calibration" in content:
            # Replace until next section
            pattern = r"##\s+2\.\s+Mid-Day Pulse Calibration[^\n]*\n.*?(?=\n##|\Z)"
            new_content = re.sub(pattern, lambda m: pulse_block.rstrip(), content, flags=re.DOTALL)
        else:
            # Insert before section 3 or at bottom
            if "## 3. Daily Narrative" in content:
                idx = content.find("## 3. Daily Narrative")
                new_content = content[:idx] + pulse_block + "\n" + content[idx:]
            else:
                new_content = content + "\n\n" + pulse_block

        cockpit_file.write_text(new_content, encoding="utf-8")

        lines = [
            f"✓ Mid-Day Pulse calibrated: 40_Journal/{date_str}.md",
            f"  Deliverables So Far: {done_val}",
            f"  Energy Check: {energy_val}",
            f"  Afternoon Mode: {mode_val}",
        ]

        return {
            "path": str(cockpit_file),
            "status": "updated",
            "date": date_str,
            "lines": lines,
        }

    @classmethod
    def seal_debrief(
        cls,
        vault: Optional[Union[str, Path]] = None,
        target_date: Optional[Union[str, date, datetime]] = None,
        completed: str = "",
        learnings: str = "",
        pursuit: Optional[str] = None,
        milestone: Optional[str] = None,
        recall_text: Optional[str] = None,
        scores: Optional[Dict[str, int]] = None,
        proofs: Optional[Dict[str, str]] = None,
        tomorrow_wake: Optional[str] = None,
        tomorrow_goal: Optional[str] = None,
        auto_sync: bool = True,
    ) -> Dict[str, Any]:
        """
        Phase 3: Evening closure debrief & narrative recall.
        Updates status to frozen, captures narrative recall, updates effort telemetry,
        and automatically syncs with telemetry.sqlite.
        """
        vault_path = Path(vault).resolve() if vault else None
        if vault_path is None:
            raise DayBoundaryError("Vault path must be provided to seal_debrief")

        from operator_profile import load_profile, update_daily
        if load_profile(vault_path) is not None:
            if pursuit or milestone:
                raise ValueError('Hedef aşamasını ilgili PURSUIT.md dosyasında açık bir değişiklikle işaretleyin.')
            return update_daily(vault_path, target_date, mode='debrief', completed=completed,
                                learnings=learnings, recall_text=recall_text, scores=scores,
                                proofs=proofs, tomorrow_goal=tomorrow_goal, auto_sync=auto_sync)

        if isinstance(target_date, (date, datetime)):
            today_dt = target_date if isinstance(target_date, date) else target_date.date()
        elif target_date:
            today_dt = horizon.parse_date(str(target_date)) or date.today()
        else:
            today_dt = date.today()

        date_str = today_dt.isoformat()
        cockpit_file = vault_path / "40_Journal" / f"{date_str}.md"
        if not cockpit_file.exists():
            raise CockpitNotFoundError(f"No Daily Cockpit found for {date_str} at {cockpit_file}")

        content = cockpit_file.read_text(encoding="utf-8")
        new_content = re.sub(r"status:\s*active", "status: frozen", content)

        completed_str = completed or "Deliverables reviewed."
        learnings_str = learnings or "No blockers reported."
        now_time = datetime.now().strftime("%H:%M")

        # 1. Update Narrative Recall if provided
        if recall_text:
            clean_recall = recall_text.strip()
            recall_block = f"""## 3. Daily Narrative & Operational Recall
{clean_recall}
"""
            if "## 3. Daily Narrative & Operational Recall" in new_content or "## 3. Daily Narrative" in new_content:
                pattern = r"##\s+3\.\s+Daily Narrative[^\n]*\n.*?(?=\n##|\Z)"
                new_content = re.sub(pattern, lambda m, b=recall_block.rstrip(): b, new_content, flags=re.DOTALL)
            else:
                new_content += "\n\n" + recall_block

        # 2. Update Effort Telemetry in frontmatter and body if provided
        if scores or proofs:
            scores_map = scores or {}
            proofs_map = proofs or {}

            # Update frontmatter effort-telemetry block if present
            for dim in ("vitality", "intellectual-depth", "strategic-agency", "character-integrity", "relational-presence", "attentional-slack"):
                dim_score = scores_map.get(dim)
                dim_proof = proofs_map.get(dim)

                if dim_score is not None:
                    # Update score under dim
                    pattern = rf"({re.escape(dim)}:\s*\n(?:[ \t]{{4,}}[^\n]+\n)*?[ \t]+score:)[^\n]*"
                    new_content = re.sub(pattern, lambda m, s=dim_score: f"{m.group(1)} {s}", new_content)

                if dim_proof:
                    clean_p = dim_proof.replace('"', '\\"')
                    pattern = rf'({re.escape(dim)}:\s*\n(?:[ \t]{{4,}}[^\n]+\n)*?[ \t]+proof:)[^\n]*'
                    new_content = re.sub(pattern, lambda m, p=clean_p: f'{m.group(1)} "{p}"', new_content)

            # Update Section 4 Catholic Effort Telemetry in body
            telemetry_lines = [
                "## 4. Catholic Effort Telemetry",
                f"- **Vitality**: {scores_map.get('vitality', '')} — {proofs_map.get('vitality', '')}",
                f"- **Intellectual Depth**: {scores_map.get('intellectual-depth', '')} — {proofs_map.get('intellectual-depth', '')}",
                f"- **Strategic Agency**: {scores_map.get('strategic-agency', '')} — {proofs_map.get('strategic-agency', '')}",
                f"- **Character Integrity**: {scores_map.get('character-integrity', '')} — {proofs_map.get('character-integrity', '')}",
                f"- **Relational Presence**: {scores_map.get('relational-presence', '')} — {proofs_map.get('relational-presence', '')}",
                f"- **Attentional Slack**: {scores_map.get('attentional-slack', '')} — {proofs_map.get('attentional-slack', '')}",
            ]
            if tomorrow_wake or tomorrow_goal:
                telemetry_lines.append(
                    f"- **Tomorrow Scoping**: Wake anchor {tomorrow_wake or '07:30'} & primary sprint: {tomorrow_goal or 'focus'}."
                )

            body_telemetry_block = "\n".join(telemetry_lines) + "\n"
            if "## 4. Catholic Effort Telemetry" in new_content:
                pattern = r"##\s+4\.\s+Catholic Effort Telemetry[^\n]*\n.*?(?=\n##|\Z)"
                new_content = re.sub(pattern, lambda m, b=body_telemetry_block.rstrip(): b, new_content, flags=re.DOTALL)

        # 3. Update Section 7 Evening Debrief
        debrief_block = f"""## 7. Evening Debrief (Sealed at {now_time})
- **Completed**: {completed_str}
- **Learnings & Impediments**: {learnings_str}
- **Status**: Frozen
"""
        if "## 7. Evening Debrief" in new_content:
            pattern = r"##\s+7\.\s+Evening Debrief[^\n]*\n.*?(?=\n##|\Z)"
            new_content = re.sub(pattern, lambda m, b=debrief_block.rstrip(): b, new_content, flags=re.DOTALL)
        else:
            new_content += "\n\n" + debrief_block

        cockpit_file.write_text(new_content, encoding="utf-8")

        pursuit_updated = None
        if pursuit and milestone:
            pursuit_updated = cls.update_pursuit_milestone(vault_path, pursuit, milestone)

        # 4. Automatic telemetry sync
        sync_result = None
        if auto_sync and telemetry_sync is not None:
            try:
                sync_result = telemetry_sync.sync_vault(vault_path)
            except Exception as e:
                sync_result = {"error": str(e)}

        lines = [
            f"✓ Evening Debrief sealed: 40_Journal/{date_str}.md",
            f"  Status: frozen (Sealed at {now_time})",
            f"  Completed: {completed_str}",
            "  Somatic Reminder: Remember evening oral hygiene (brush & floss) and wind-down.",
        ]
        if pursuit_updated:
            lines.append(f"  Updated milestone in {pursuit_updated}")
        if sync_result and "notes_synced" in sync_result:
            lines.append(f"  Synced telemetry: {sync_result['notes_synced']} notes to telemetry.sqlite")

        return {
            "path": str(cockpit_file),
            "status": "frozen",
            "date": date_str,
            "pursuit_updated": pursuit_updated,
            "sync_result": sync_result,
            "lines": lines,
        }


def main() -> None:
    parser = argparse.ArgumentParser(description="Day-Boundary Cockpit Engine")
    sub = parser.add_subparsers(dest="command", required=True)

    # Intake
    p_intake = sub.add_parser("intake", help="Morning intake: scaffold daily cockpit")
    p_intake.add_argument("--date", help="Target date YYYY-MM-DD")
    p_intake.add_argument("--wake", help="Waking time (HH:MM)")
    p_intake.add_argument("--sleep-duration", type=float, help="Sleep duration in hours")
    p_intake.add_argument("--sleep-quality", type=int, help="Sleep quality (1-100)")
    p_intake.add_argument("--nutrition", help="Morning nutrition plan")
    p_intake.add_argument("--transit", help="Transit/whereabouts in next 2h")
    p_intake.add_argument("--target", help="Mid-day focus deliverable target")
    p_intake.add_argument("--force", action="store_true", help="Force overwrite existing note")
    p_intake.add_argument("--interactive", action="store_true", help="Interactive morning intake dialogue")
    p_intake.add_argument("--vault", help="Vault root path")

    # Pulse
    p_pulse = sub.add_parser("pulse", help="Mid-day pulse calibration")
    p_pulse.add_argument("--date", help="Target date YYYY-MM-DD")
    p_pulse.add_argument("--done", help="Deliverables completed so far")
    p_pulse.add_argument("--energy", help="Context & energy check")
    p_pulse.add_argument("--mode", help="Afternoon mode adjustment")
    p_pulse.add_argument("--interactive", action="store_true", help="Interactive mid-day pulse dialogue")
    p_pulse.add_argument("--vault", help="Vault root path")

    # Debrief
    p_debrief = sub.add_parser("debrief", help="Evening shutdown debrief & narrative recall")
    p_debrief.add_argument("--date", help="Target date YYYY-MM-DD")
    p_debrief.add_argument("--completed", help="Completed deliverables summary")
    p_debrief.add_argument("--learnings", help="Learnings & impediments")
    p_debrief.add_argument("--pursuit", help="Pursuit path for milestone completion")
    p_debrief.add_argument("--milestone", help="Milestone title to toggle done")
    p_debrief.add_argument("--interactive", action="store_true", help="Interactive conversational recall dialogue")
    p_debrief.add_argument("--vault", help="Vault root path")

    args = parser.parse_args()

    # Detect vault
    vault_p: Optional[Path] = None
    if args.vault:
        vault_p = Path(args.vault).resolve()
    else:
        try:
            import vault_root
            vault_p = vault_root.require(fallback_to_global=True)
        except Exception:
            cur = Path.cwd()
            for p in [cur] + list(cur.parents):
                if (p / ".obsidian").is_dir():
                    vault_p = p
                    break
            if not vault_p:
                vault_p = cur

    if args.command == "intake":
        wake = args.wake or "08:30"
        dur = args.sleep_duration
        qual = args.sleep_quality
        nut = args.nutrition
        trn = args.transit
        tgt = args.target

        if args.interactive:
            print("─── Phase 1: Morning Intake & Somatic Ground Truth ───")
            w_in = input(f"Waking time [{wake}]: ").strip()
            if w_in:
                wake = w_in
            d_in = input("Sleep duration in hours (e.g. 7.5): ").strip()
            if d_in:
                try:
                    dur = float(d_in)
                except ValueError:
                    pass
            q_in = input("Sleep quality (1-100): ").strip()
            if q_in:
                try:
                    qual = int(q_in)
                except ValueError:
                    pass
            nut = input("What are you going to eat this morning? ").strip()
            trn = input("Anywhere to be in the next couple of hours? ").strip()
            tgt = input("What do you plan to get done by mid-day? ").strip()
            print("Nudge: Remember morning oral hygiene, hydration, and posture floor.")

        res = DayBoundaryEngine.scaffold_today(
            vault=vault_p,
            target_date=args.date,
            wake_time=wake,
            sleep_duration_hours=dur,
            sleep_quality=qual,
            nutrition_plan=nut,
            transit_whereabouts=trn,
            midday_target=tgt,
            force=args.force,
        )
        for line in res.get("lines", []):
            print(line)

    elif args.command == "pulse":
        done = args.done or ""
        energy = args.energy or ""
        mode = args.mode or ""

        if args.interactive:
            print("─── Phase 2: Mid-Day Pulse Calibration ───")
            done = input("What have you done so far? ").strip()
            energy = input("Energy and cognitive fatigue check: ").strip()
            mode = input("Afternoon mode adjustment: ").strip()

        res = DayBoundaryEngine.midday_pulse(
            vault=vault_p,
            target_date=args.date,
            deliverables_done=done,
            energy_check=energy,
            afternoon_mode=mode,
        )
        for line in res.get("lines", []):
            print(line)

    elif args.command == "debrief":
        comp = args.completed or ""
        learn = args.learnings or ""
        recall_bullets = []
        scores: Dict[str, int] = {}
        proofs: Dict[str, str] = {}
        wake_target = ""
        sprint_goal = ""

        if args.interactive:
            print("─── Phase 3: Shutdown Debrief & Narrative Recall ───")
            print("Recall your day across operational dimensions:")
            q1 = input("• Intellectual wrestling (derivations / problem sets / proofs): ").strip()
            if q1:
                recall_bullets.append(f"- Intellectual: {q1}")
            q2 = input("• Movement & nutrition (exercise, run, whole food floor): ").strip()
            if q2:
                recall_bullets.append(f"- Biogenic: {q2}")
            q3 = input("• Relational & Strategic (connections, in-person friction confronted): ").strip()
            if q3:
                recall_bullets.append(f"- Relational/Agency: {q3}")
            q4 = input("• Rest & habits (offline buffer, oral hygiene completed?): ").strip()
            if q4:
                recall_bullets.append(f"- Rest/Habits: {q4}")

            full_recall = "\n".join(recall_bullets)

            # Inferred baseline proposal
            target_d = args.date or date.today().isoformat()
            cockpit_f = vault_p / "40_Journal" / f"{target_d}.md"
            if cockpit_f.exists() and telemetry_sync:
                content_preview = cockpit_f.read_text(encoding="utf-8")
                if full_recall:
                    content_preview += f"\n\n## 3. Daily Narrative & Operational Recall\n{full_recall}\n"
                inferred = telemetry_sync.infer_baselines_from_content(content_preview, target_date=target_d)

                print("\n─── Suggested Catholic Effort Baselines ───")
                for dim, item in inferred.items():
                    print(f"• {dim.replace('-', ' ').title():<20} Suggested: {item['score']}/10 | \"{item['proof']}\"")
                    user_s = input(f"  Confirm/tweak score [{item['score']}]: ").strip()
                    try:
                        scores[dim] = int(user_s) if user_s else item["score"]
                    except ValueError:
                        scores[dim] = item["score"]
                    user_p = input(f"  Confirm/tweak proof [{item['proof']}]: ").strip()
                    proofs[dim] = user_p if user_p else item["proof"]

            comp = input("\nOverall deliverables completed today: ").strip() or comp
            learn = input("Learnings, impediments, or blockers: ").strip() or learn
            wake_target = input("Tomorrow's wake anchor target (e.g. 07:30): ").strip()
            sprint_goal = input("Tomorrow's primary sprint goal: ").strip()

        res = DayBoundaryEngine.seal_debrief(
            vault=vault_p,
            target_date=args.date,
            completed=comp,
            learnings=learn,
            pursuit=args.pursuit,
            milestone=args.milestone,
            recall_text="\n".join(recall_bullets) if recall_bullets else None,
            scores=scores if scores else None,
            proofs=proofs if proofs else None,
            tomorrow_wake=wake_target if wake_target else None,
            tomorrow_goal=sprint_goal if sprint_goal else None,
            auto_sync=True,
        )
        for line in res.get("lines", []):
            print(line)


if __name__ == "__main__":
    main()
