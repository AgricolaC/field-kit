# 0012 — Unified Life Operating System & Master Router

**Status:** Accepted

## Context

The human operator is a neurodivergent, technology-dependent software engineer and academic researcher operating under high cognitive load. Responsibilities span academic deadlines (PoliTO, PhD pipeline), technical workbench development (`field-kit`), biogenic health anchors (sleep architecture, oral hygiene, physical maintenance), interpersonal relationships (family check-ins, birthdays), and bureaucratic commitments (visa filings, institutional administration).

Currently, these vectors are structurally segregated:
1. Academic pursuits live in `30_Academic Operations/` with `PURSUIT.md` schemas.
2. Technical software engineering lives in `dev/field-kit` and `60_Projects/`.
3. Interpersonal context lives in `50_Personal/People/`.
4. Daily execution lacks a center of gravity (`40_Journal/` is empty).
5. Biological capital (sleep, diet, vitality) is uncalibrated, tempting heavy micro-tracking that triggers severe administrative drag ($T_{\text{overhead}}$) and oppositional defiance (Deci & Ryan 2017).

Without an unpartitioned master roster, the System Compatibility Index ($SCI$, Little 2007) is invisible, causing chronic project hypertrophy and executive overload.

## Decision Drivers

- **Zero-Drag Cognitive Ergonomics**: Zero manual calorie counting, timer stopwatch logging, or granular parameter micro-tracking.
- **Subtractive Architecture**: Adherence to field-kit's invariant: *"Do not build a lifecycle. Anything with state and stage transitions accretes."*
- **Local-First Ground Truth**: 100% plain text Markdown and local SQLite/scripts; zero mandatory cloud dependencies (Apple/Google Calendar APIs).
- **Capped Focal Bandwidth**: Hard constraint of 3–5 active focal pursuits concurrently across all life domains.
- **Informational Scaffolding**: No punitive streaks, overdue badges, or coercive gamification.
- **Day-Boundary Anchoring**: Low-friction morning calibration (`fk today`) and evening closure (`fk debrief`).

## Considered Options

| Option | Pros | Cons |
|---|---|---|
| **Option A (The Unified Substrate: Master Router + Local Horizons + Ephemeral Cockpit)** | Solves directional asymmetry via single `00_Life_Atlas.md`; treats health issues as bug-fix pursuits; <20ms local horizon parsing; zero-guilt ephemeral daily notes; low-friction bookend interviews. | Requires maintaining `00_Life_Atlas.md` and CLI horizon extractor. |
| **Option B (Full External Calendar & Life App Sync)** | Leverages existing phone notification ecosystems (Apple Reminders, Google Calendar). | High setup friction; fragile CalDAV/cloud auth tokens; encourages reactive task management; disconnects life from Obsidian knowledge graph. |
| **Option C (Status Quo + Ad-Hoc Notes)** | Zero implementation effort now. | High background anxiety; continuous RAM refresh cycles; persistent working-memory leaks; repeated system abandonment. |

## Decision

**Chosen: Option A.** Implement the Unified Life Operating System across field-kit and Obsidian Vault:

1. **The Master Router (`00_Life_Atlas.md`)**:
   - Establish `00_Life_Atlas.md` in the root of the Obsidian Vault as the authoritative unpartitioned Map of Content.
   - Enforce a strict cap of **3–5 active focal commitments** in Section I (Active Roster).
   - Maintain Section II (The Holding Tank) for frozen/queued pursuits (GRE, language immersion).
   - Mirror Section III (Horizon Radar) for 14-day chronological external deadlines.
   - Anchor Section IV for interpersonal cadences and biogenic maintenance anchors.

2. **Unified Pursuit Schema (`PURSUIT.md`) for Health Bug-Fixes**:
   - Classify health and lifestyle issues as engineering bug-fix campaigns under `50_Personal/Me/<issue>/PURSUIT.md` (e.g. *Sleep Architecture Stabilization*).
   - Each pursuit defines: Diagnostic Baseline, Weekly Intervention, Stability Exit Criteria.
   - Once stable, the pursuit exits the active 3–5 roster and settles as a low-friction maintenance anchor.

3. **Markdown-Native Horizon Engine (`.understory/scripts/horizon.py`)**:
   - Implement zero-cloud, deterministic scanning of YAML frontmatter across the vault:
     - `target-date` & `milestones` in `30_Academic Operations/` and `60_Projects/`.
     - `birthday`, `cadence`, and `last-contact` in `50_Personal/People/`.
   - Projects chronological deadlines and overdue pings in <20ms.

4. **Ephemeral Daily Cockpit (`40_Journal/YYYY-MM-DD.md`)**:
   - Scaffolded by `fk today` (or `/today` in agent session).
   - Incorporates: 30-second Vitality Pulse (Physical 1–5, Mental 1–5), 14-day Horizon Radar, max 1 Social Ping, max 1 Bureaucratic Anchor, and max 2–3 Focus Deliverables.
   - Remains a disposable daily scratchpad; unfinished tasks do not automatically snowball.

5. **Day-Boundary Closure Protocol (`fk debrief`)**:
   - A 90-second evening interview extracting completed milestones, new dates, and learnings.
   - Updates target `PURSUIT.md` files and `00_Life_Atlas.md`.
   - Seals the day note with `status: frozen`.
   - If skipped, the next morning's `fk today` safely reconciles without guilt or penalizing the user.

## Consequences

**Positive:**
- Eliminates background working-memory leakage by anchoring all open loops in trusted, local Markdown files.
- Protects executive function from administrative drag by eliminating manual parameter tracking.
- Resolves cross-impact friction ($SCI$) by co-locating academic, technical, and personal obligations on one map.
- Preserves psychological autonomy and intrinsic motivation by replacing coercive metrics with informational feedback.
- 100% offline, private, and git-versioned.

**Negative:**
- Requires building and maintaining `.understory/scripts/horizon.py` and the CLI bookend wrapper.
- Requires operator discipline to open `fk today` once per day.

**Neutral:**
- Does not modify existing `20_Concepts/` or FSRS flashcard machinery.
- Cloud calendar exports remain possible downstream via future read-only `.ics` generation.
