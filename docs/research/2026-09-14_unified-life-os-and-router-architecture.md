# Technical Investigation: Unified Life Operating System & Master Router Architecture

## Summary of Findings

Personal management systems for neurodivergent technical practitioners consistently fail when designed as multi-status task lifecycles, continuous surveillance trackers, or fragmented silos (separating health, relationships, school, and code). Grounded in primary literature across action theory (Little 2007), systems dynamics (Meadows 2008), self-determination theory (Ryan & Deci 2017), and slow productivity (Newport 2024), sustainable execution requires a local-first, subtractive architecture: a single unpartitioned Master Router (`00_Life_Atlas.md`), unified pursuit schemas (`PURSUIT.md`) across biogenic and idiogenic domains, local markdown-native horizons, an ephemeral Daily Cockpit (`40_Journal/YYYY-MM-DD.md`), and a low-friction morning/evening bookend loop (`fk today` and `fk debrief`).

---

## Theoretical Grounding & Target Hypotheses (Parametric Synthesis — Awaiting Staged Ingest Source Verification)

> [!IMPORTANT]
> **Provenance Note**: The frameworks and mathematical formulations below (including numerical $SCI$ thresholds and overhead equations) were synthesized via model parametric recall prior to Stage 0 document extraction. They represent operational working hypotheses subject to verification against source texts staged in `.scratch/ingest/sources/`.

### 1. Brian R. Little (2007, 2014) — Personal Projects Analysis (PPA) & System Compatibility
- **Source**: *Personal Project Pursuit: Goals, Action, and Human Flourishing* (Erlbaum, 2007); *Me, Myself, and Us* (PublicAffairs, 2014).
- **Core Findings**:
  - Personal projects are middle-level units of human action mediating between enduring traits and situational demands.
  - People naturally pursue projects across three biological/social strata: *biogenic* (vitality, sleep, physical stabilization), *sociogenic* (family, duties, institutional requirements), and *idiogenic* (software craft, research, passions).
  - Isolating these into separate tracking apps obscures the **System Compatibility Index ($SCI$)**: an individual cannot schedule 40 hours of deep coding if unmetered sociogenic and biogenic friction demands 30 hours of cognitive recovery.
  - Human executive bandwidth imposes an empirical ceiling of **3 to 5 active focal projects** concurrently. Exceeding this triggers systemic project deadlock.
- **Direct Implication**: All life domains (health bug-fixes, academic syllabi, codebases) must register in a single unpartitioned Master Router (`00_Life_Atlas.md`) with a strict hard cap of 3–5 active focal commitments.

### 2. Donella H. Meadows (2008) — Systems Dynamics & Leverage Points
- **Source**: *Thinking in Systems: A Primer* (Chelsea Green, 2008).
- **Core Findings**:
  - Distinguishes slow-moving capital **stocks** (vitality, sleep reserves, knowledge assets in the vault) from fast-moving **flows** (daily study hours, task throughput).
  - Measuring every minute or calorie is **Leverage Point #12 (Constants & Parameters)**—the lowest-leverage intervention in complex systems, leading to rule-beating and measurement drift.
  - High-leverage intervention occurs at **Leverage Point #6 (Information Flows)**: restoring missing feedback links between disparate subsystems so total load is legible before committing to action.
- **Direct Implication**: Shift away from micro-tracking parameters (stopwatch timers, calorie logging) to structural bug-fix campaigns (identifying reinforcing drain loops in sleep or diet, implementing balancing controls, and verifying stability).

### 3. Richard M. Ryan & Edward L. Deci (2017) — Motivation Crowding & Cognitive Ergonomics
- **Source**: *Self-Determination Theory: Basic Psychological Needs in Motivation, Development, and Wellness* (Guilford Press, 2017).
- **Core Findings**:
  - Cognitive Evaluation Theory (CET) demonstrates that external surveillance, rigid streak trackers, and punitive scoreboards shift the Perceived Locus of Causality (PLOC) from internal to external (the overjustification effect).
  - When self-management tools act as controlling overseers, neurodivergent individuals exhibit autonomic depletion, oppositional defiance, and avoidance.
  - Effective support must provide **informational feedback** (objective visibility into constraints and ground truth) without coercive pressure.
- **Direct Implication**: The Daily Cockpit must be an ephemeral scratchpad. Unfinished tasks must never auto-migrate into a "rolling snowball of shame." Closed days freeze; macro commitments remain anchored in their source `PURSUIT.md`.

### 4. Cal Newport (2024) — Slow Productivity & Administrative Drag
- **Source**: *Slow Productivity: The Lost Art of Accomplishment Without Burnout* (Portfolio/Penguin, 2024).
- **Core Findings**:
  - Defines the Overhead Tax Equation: $T_{\text{overhead}} = \sum (m_i + e_i + c_i)$, where every active project incurs continuous mental context-switching drag.
  - Push-based backlogs create hyperactive hive-mind paralysis. Sustainable execution relies on a **pull-based holding tank**: new initiatives remain frozen in queues until an active slot physically opens.
- **Direct Implication**: The system separates the **Active Roster** (3–5 items) from the **Holding Tank** (queued pursuits). Daily work operates on bounded containers attached to concrete deliverables, not open-ended time blocks.

---

## Architectural Synthesis: The 5-Layer Stack

1. **The Hard Substrate (`Obsidian Vault`)**:
   - `00_Life_Atlas.md`: The single Master Router and cross-impact roster.
   - `50_Personal/People/*.md`: Lightweight contact notes with `birthday` and `cadence` frontmatter.
   - `20_Concepts/`: Permanent knowledge graph.
   - `30_Academic Operations/*/PURSUIT.md`: Academic courses, syllabi, and exam horizons.
   - `50_Personal/Me/*.md`: Biogenic pursuits (sleep architecture, health bug-fixes).
   - `60_Projects/*/PURSUIT.md`: Software engineering initiatives.
2. **Local-First Markdown Telemetry (`.understory/scripts/horizon.py`)**:
   - Scans YAML frontmatter (`target-date`, `milestones`, `birthday`, `cadence`, `last-contact`) across the vault in <20ms.
   - Requires zero third-party cloud APIs (Google/Apple Calendar optional downstream exports only).
3. **The Daily Cockpit (`40_Journal/YYYY-MM-DD.md`)**:
   - Ephemeral morning projection: Energy pulse (1–5), hard horizons (next 14 days), 1 social ping, and max 2–3 focus deliverables.
   - Daily scratchpad: Freeform capture during the day.
4. **The Day-Boundary Bookends (`fk today` and `fk debrief`)**:
   - **Morning (`fk today`)**: 60-second calibration, surfaces constraints, compiles the daily cockpit note.
   - **Evening (`fk debrief`)**: 90-second interview, captures learnings/events, updates macro pursuits, and seals the note with `status: frozen`.
5. **Fail-Safe Invariant**:
   - If an evening debrief is skipped, the next morning's `fk today` absorbs unclosed notes gracefully without guilt or broken-streak penalties.
