# PRD — Unified Life Operating System & Master Router

**Feature**: Unified Life Operating System, Master Router & Local Horizon Engine  
**Target Path**: `docs/prd/unified-life-operating-system.md`  
**Status**: Draft for Operator Review  
**ADR Reference**: [ADR 0012 — Unified Life Operating System & Master Router](../adr/0012-unified-life-operating-system.md)  
**Research Reference**: [Research Investigation — Unified Life OS](../research/2026-09-14_unified-life-os-and-router-architecture.md)  

---

## 1. Problem Statement & Context

The human operator is a neurodivergent, technology-dependent software engineer and academic researcher managing multiple high-stakes life vectors:
- **Academic Horizons**: PoliTO exams, PhD pipeline milestones, GRE prep.
- **Technical Workbench**: `field-kit` development, local projects, agent skills.
- **Biogenic Maintenance**: Sleep architecture, physical vitality, oral health, nutrition.
- **Interpersonal Rhythms**: Family check-ins, loved ones' birthdays, social connections.
- **Administrative Drag**: Institutional paperwork, visa extensions, tax filings.

Currently, these vectors are isolated into fragmented directories (`30_Academic Operations/`, `60_Projects/`, `50_Personal/People/`), with no unified center of gravity (`40_Journal/` is empty). This structural blindness causes severe cognitive background leakage: executive function is drained by continuous "RAM refresh cycles" trying to prevent forgotten deadlines.

### The Socratic Grilling Outcome & Anti-Patterns Rejected
Through Socratic grilling grounded in empirical literature (Meadows 2008, Little 2007, Ryan & Deci 2017, Newport 2024), this architecture explicitly rejects three conventional productivity traps:
1. **The Parameter Micro-Logging Trap (Meadows / Newport)**: Manual stopwatch tracking of study blocks, logging calorie counts, or timing activities generates crippling administrative drag ($T_{\text{overhead}}$) and is Leverage Point #12 (lowest systemic leverage).
2. **The Surveillance & Defiance Trap (Ryan & Deci)**: Rigid streak counters, gamified scoreboards, and overdue shame badges shift the Perceived Locus of Causality (PLOC) to external control, inducing oppositional defiance, avoidance, and burnout.
3. **The Trivia Fragmentation Trap (Little)**: Managing life at Level 1 micro-tasks strips away meaning. Human action must be anchored at **Level 3 (Middle-Level Units / Personal Projects)**.

### Provenance Discipline
Per the operator audit, mathematical formulations from parametric recall (e.g., $SCI$ numeric cutoffs, overhead equations) are designated as **provisional operational hypotheses**. Physical source texts will be staged in `.scratch/ingest/sources/` to verify exact formulas via `book-to-skill` before mathematical bands are declared authoritative.

---

## 2. In Scope vs. Non-Goals

### In Scope
- **Master Router (`00_Life_Atlas.md`)**: A single unpartitioned Map of Content in the Obsidian Vault root enforcing Little's hard constraint of **3 to 5 active focal pursuits**.
- **Biogenic Bug-Fix Pursuits (`50_Personal/Me/<issue>/PURSUIT.md`)**: Structuring health, sleep, and lifestyle issues as engineering bug-fix campaigns with explicit diagnostic baselines, 2-week interventions, and stability exit criteria.
- **Local-First Horizon Engine (`plugins/vault/scripts/horizon.py`)**: A deterministic Python script scanning plain Markdown YAML frontmatter (`target-date`, `milestones`, `birthday`, `cadence`, `last-contact`) across the vault in $< 20\text{ms}$.
- **Authoritative Understory Projection**: Registering `horizon.py` in `plugins/vault/scripts/projection.py` (`EXPECTED_SYNC_FILES`) and synchronizing to `<vault>/.understory/scripts/` via `bin/sync-vault-scripts --write`.
- **Notification Integration**: Composing with [`plugins/vault/scripts/notification_manager.py`](file:///Users/berkcalisir/dev/field-kit/plugins/vault/scripts/notification_manager.py) to leverage its 7-day cooldown suppression, silent-by-default execution, and `.understory/notifications/` persistence.
- **Corpus Bootstrapping**: Scaffolding frontmatter fields in existing notes (`50_Personal/People/Sertan Akgul.md`, `60_Projects/sleep/PURSUIT.md`, `30_Academic Operations/PoliTO/PURSUIT.md`) so the scanner has live data on day one.
- **Ephemeral Daily Cockpit (`40_Journal/YYYY-MM-DD.md`)**: A single-day disposable scratchpad generated each morning.
- **Day-Boundary Bookend CLI (`fk today` and `fk debrief`)**: 
  - `fk today`: 60-second morning intake capturing a 1–5 vitality pulse, surfacing 14-day horizons, 1 social touchpoint, and max 2–3 focus deliverables.
  - `fk debrief`: 90-second evening interview extracting milestones, updating target `PURSUIT.md` files, and stamping `status: frozen`.
- **Repository Tracking Alignment**: Updating `.gitignore` to track `docs/adr/`, `docs/prd/`, `docs/specs/`, and `docs/research/` so architectural records are version-controlled.

### Non-Goals
- **No Cloud Calendar Sync**: Zero CalDAV, Apple EventKit, or Google Calendar API integrations. Output is 100% local Markdown and terminal CLI. (Optional `.ics` export can be added downstream).
- **No Manual Calorie / Stopwatch Logging**: Zero tables for counting macronutrients or running stopwatch Pomodoro timers.
- **No Rolling Backlog / Guilt Debt**: Unfinished tasks from yesterday never automatically snowball into today's note. Macro-commitments remain anchored in their respective `PURSUIT.md`.
- **No Complex Kanban Plugins**: No multi-column drag-and-drop state machines in Obsidian.
- **No Autonomous Life Mutations**: The AI never changes a health intervention or target deadline without explicit human approval during a debrief.

---

## 3. Domain Language & Invariants

Aligned with [`CONTEXT.md`](file:///Users/berkcalisir/dev/field-kit/CONTEXT.md):

* **Master Router**: The single, unpartitioned Map of Content (`00_Life_Atlas.md`) in the Obsidian Vault root that unifies biogenic, sociogenic, and idiogenic pursuits, enforces the 3–5 active project constraint, and tracks system compatibility ($SCI$). (*Avoid: Life dashboard, Notion workspace, master todo list*).
* **Biogenic Pursuit**: An active, hypothesis-driven engineering bug-fix campaign applied to a health, sleep, or vitality constraint with explicit stability exit criteria. (*Avoid: Habit tracker, lifestyle goal, self-improvement routine*).
* **Daily Cockpit**: An ephemeral, single-day Markdown scratchpad (`40_Journal/YYYY-MM-DD.md`) containing today's vitality pulse, 14-day horizon radar, max 1 social ping, and max 2–3 focus deliverables, sealed at the evening debrief. (*Avoid: Daily planner, bullet journal, rolling backlog*).
* **Horizon Engine**: A deterministic, zero-cloud script that scans local Markdown frontmatter (`target-date`, `milestones`, `birthday`, `cadence`) across the vault to project upcoming deadlines and social cadences in under 20 milliseconds. (*Avoid: Calendar sync, reminder daemon, scheduler*).
* **Day-Boundary Bookends**: The low-friction morning calibration (`fk today`) and evening closure (`fk debrief`) interviews that frame the daily cockpit, capture learnings, and update macro pursuits without guilt accumulation. (*Avoid: Standup, daily review, productivity ritual*).

### Non-Negotiable Invariants
1. **Invariant 1 (Hard Bandwidth Cap)**: Section I (Active Roster) of `00_Life_Atlas.md` must strictly contain **between 3 and 5 active focal commitments**. Any new initiative must enter Section II (The Holding Tank) until an active pursuit exits.
2. **Invariant 2 (Clean Projection Seam)**: `horizon.py` must never exist as an unprojected script in `plugins/vault/scripts/`. It must be registered in `EXPECTED_SYNC_FILES` in `projection.py`, tested in `test_understory_sync.py`, and verified via `bin/sync-vault-scripts --check`.
3. **Invariant 3 (Subtractive Day Boundary)**: Daily notes are ephemeral. At evening closure, notes receive `status: frozen`. If an evening debrief is skipped, the next morning's `fk today` gracefully absorbs the unclosed note without guilt prompts, red badges, or blocking execution.
4. **Invariant 4 (Local-First Ground Truth)**: All dates, milestones, and relationships are stored exclusively in human-readable Markdown frontmatter. The system operates 100% offline without network connectivity.
5. **Invariant 5 (Audit-Gated Provenance)**: Mathematical metrics derived from recalled literature must be labeled as working hypotheses until source texts are extracted through Stage 0 of `book-to-skill`.

---

## 4. Architectural Specifications & Data Contracts

### 4.1 Master Router: `00_Life_Atlas.md`
Located at the root of the Obsidian Vault:
```markdown
# 00 Life Atlas & Master Roster

## I. Active Focal Roster (Hard Cap: 3–5 Commitments)
| Category | Pursuit / Commitment | Target Date | Active Intervention / Focus |
|---|---|---|---|
| Biogenic (Health) | [[60_Projects/sleep/PURSUIT\|Sleep Architecture Stabilization]] | 2026-09-30 | Wind-down lock at 23:00; 08:30 wake-up anchor |
| Academic | [[30_Academic Operations/PoliTO/PURSUIT\|PoliTO Exam Sprint]] | 2026-10-12 | Master Distributed Systems Module 3 |
| Technical | [[60_Projects/field-kit/PURSUIT\|field-kit Workbench]] | Open | Daily Cockpit & Horizon Engine Integration |

## II. The Holding Tank (Queued / Frozen Pursuits)
- [[30_Academic Operations/GRE/PURSUIT|GRE Quant Prep]] (Frozen until PoliTO concludes)
- [[30_Academic Operations/PhD Pipeline/PURSUIT|PhD Application Dossier]] (Target: Nov 2026)
- [[30_Academic Operations/Language/PURSUIT|Italian Reading Fluency]] (Queued)

## III. Horizon Radar (Next 14 Days)
<!-- Automatically compiled via horizon.py -->
- **2026-09-20**: PoliTO Thesis Chapter 2 Draft
- **2026-09-28**: Visa Extension Document Submission

## IV. Social & Maintenance Anchors
- [[50_Personal/People/Sertan Akgul|Sertan Akgul]] (Cadence: 14d | Last contact: 2026-09-02)
- [[50_Personal/Me/Oral Health|Oral Health Cadence]] (Daily check anchor)
```

### 4.2 Biogenic Pursuit Schema: `50_Personal/Me/<issue>/PURSUIT.md`
```markdown
---
type: pursuit
domain: biogenic
status: active
target-date: 2026-09-30
milestones:
  - date: 2026-09-21
    event: "Week 1 Sleep Consistency Review"
---

# Pursuit: Sleep Architecture Stabilization

## 1. Diagnostic Baseline
- **Observed Bug**: Sleep onset delayed until 03:00 due to late screen stimulation; morning waking fragmentation.
- **Governing Reinforcing Loop**: Late cognitive arousal -> late sleep -> groggy morning -> delayed focus -> late work.

## 2. Active Engineering Intervention (2-Week Cycle)
- **Primary Rule**: Screens off / audio-only after 23:00.
- **Waking Anchor**: Light exposure within 15 minutes of 08:30.

## 3. Stability Exit Criteria (Definition of Done)
- [ ] 7 consecutive days with sleep onset before 00:30.
- [ ] Self-reported morning physical vitality >= 3.5 for 5 days.
*On achieving criteria, pursuit status moves to `stable` and transitions from Active Roster to Maintenance Anchor.*
```

### 4.3 People Frontmatter Schema: `50_Personal/People/<Name>.md`
```markdown
---
type: person
birthday: 11-04
cadence: 14d
last-contact: 2026-09-02
tags:
  - context/personal/network
---
```

### 4.4 Daily Cockpit Schema: `40_Journal/YYYY-MM-DD.md`
```markdown
---
type: daily-cockpit
date: YYYY-MM-DD
vitality-pulse:
  physical: 4
  mental: 3
status: active # changes to 'frozen' at debrief
---

# Daily Cockpit — YYYY-MM-DD

## 1. Biological Ground Truth
- **Waking Time**: 08:45
- **Vitality Rating**: 4/5 physical, 3/5 mental.

## 2. Hard Horizons & Outside World (Next 14 Days)
- [ ] 2026-09-20: PoliTO Thesis Chapter 2 Draft
- [ ] 2026-09-28: Visa Extension Document Submission

## 3. Ambient Tether (Social & Administrative)
- [ ] **Social**: Check in with [[50_Personal/People/Sertan Akgul|Sertan Akgul]] (12 days since last ping).
- [ ] **Bureaucratic**: Print passport photos for visa.

## 4. Focal Deliverables (Max 2–3)
- [ ] **PoliTO**: Complete derivation of consensus protocol bounds.
- [ ] **field-kit**: Wire `horizon.py` into `projection.py`.

## 5. Daily Scratchpad & Notes
<!-- Freeform notes, scratch thoughts, meeting notes during the day -->

## 6. Evening Debrief (Closed at 22:30)
<!-- Populated via fk debrief -->
- **Completed**: ...
- **Learnings & Impediments**: ...
- **Pursuits Updated**: ...
```

---

## 5. Implementation Phases & Checkable Requirements

### Phase 1: Repository Hygiene & Projection Manifest
- [ ] Update `.gitignore` to track `docs/adr/`, `docs/prd/`, `docs/specs/`, and `docs/research/` via explicit exclusion rules.
- [ ] Add `horizon.py` to `EXPECTED_SYNC_FILES` in `plugins/vault/scripts/projection.py`.
- [ ] Verify `bin/sync-vault-scripts --check` fails (proving test sensitivity before file creation).

### Phase 2: Local Horizon Engine (`horizon.py`)
- [ ] Implement `plugins/vault/scripts/horizon.py`:
  - Scans `30_Academic Operations/`, `50_Personal/`, and `60_Projects/` in `<vault>`.
  - Parses YAML frontmatter: `target-date`, `milestones`, `birthday`, `cadence`, `last-contact`.
  - Computes days remaining for hard deadlines (filtering $\le 14$ days).
  - Computes elapsed days since `last-contact` against `cadence`.
  - Emits JSON or Markdown digest in $< 20\text{ms}$.
  - Supports `--format json`, `--format markdown`, and `--dry-run`.
- [ ] Integrate with `notification_manager.py` to record digest outputs in `.understory/notifications/` with cooldown checks.
- [ ] Write unit tests in `plugins/vault/scripts/tests/test_horizon.py`.
- [ ] Run `bin/sync-vault-scripts --write` and verify exact SHA-256 parity in `.understory/scripts/`.

### Phase 3: Corpus Bootstrapping
- [ ] Add `birthday: 11-04`, `cadence: 14d`, `last-contact: 2026-09-02` frontmatter to `50_Personal/People/Sertan Akgul.md`.
- [ ] Add `PURSUIT.md` to `60_Projects/sleep/` with active sleep stabilization hypotheses and milestones.
- [ ] Add `target-date` and milestones frontmatter to `30_Academic Operations/PoliTO/PURSUIT.md`.
- [ ] Run `python3 plugins/vault/scripts/horizon.py --vault "/Users/berkcalisir/Documents/Obsidian Vault"` and assert live dates appear in output.

### Phase 4: Master Router & Cockpit CLI
- [ ] Scaffold `00_Life_Atlas.md` in the root of `/Users/berkcalisir/Documents/Obsidian Vault`.
- [ ] Implement `bin/fk-today` (or `vault_cli.py today`):
  - Prompts for physical/mental vitality (1–5) and waking time.
  - Queries `horizon.py` for deadlines and social pings.
  - Pulls active focal pursuits from `00_Life_Atlas.md`.
  - Generates `40_Journal/YYYY-MM-DD.md`.
- [ ] Implement `bin/fk-debrief` (or `vault_cli.py debrief`):
  - Conducts a 90-second conversational extraction of accomplishments and blockers.
  - Appends reflection to `40_Journal/YYYY-MM-DD.md` and sets `status: frozen`.
  - Updates target `PURSUIT.md` milestones.
  - If skipped on day $T$, ensures day $T+1$'s `fk today` absorbs previous state cleanly.

### Phase 5: Provenance Re-Ingestion (Upgrading Recalled Skills)
- [ ] Stage actual source files in `.scratch/ingest/sources/` for the 8 management/meta-learning books.
- [ ] Execute `python3 plugins/ingest/scripts/extract_media.py` for each source.
- [ ] Run Stage 2 REPL slicing and re-synthesize Topology C layers.
- [ ] Diff regenerated cheatsheets against current drafts to verify empirical $SCI$ thresholds and formulas.
- [ ] Update `reading-list.md` to `[x] Shelved: Topology C`.

---

## 6. Verification & Acceptance Criteria

1. **Deterministic Parity**:
   ```bash
   bin/sync-vault-scripts --check
   ```
   Must exit 0 with 0% drift across all projected files including `horizon.py`.
2. **Speed & Latency Gate**:
   ```bash
   python3 -m unittest plugins/vault/scripts/tests/test_horizon.py
   ```
   Must execute in $< 1.0\text{s}$ total suite time; single-vault scan $< 20\text{ms}$.
3. **Repository Integrity**:
   ```bash
   bin/check-manifests && bin/check-agent-rules
   ```
   Must exit 0 cleanly.
4. **End-to-End Operational Walkthrough**:
   - Run `fk today`: Generates `40_Journal/YYYY-MM-DD.md` populated with live Sertan Akgul social ping, sleep biogenic pursuit, and PoliTO deadlines.
   - Run `fk debrief`: Updates pursuit note and seals daily note to `status: frozen`.
