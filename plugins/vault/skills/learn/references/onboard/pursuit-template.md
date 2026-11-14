# PURSUIT.md Template

Read this template when stamping the pursuit contract in Phase 4 of `../../playbooks/onboard.md`.

```markdown
---
type: pursuit
pursuit-id: "<canonical-name>"
domain: "<academic-or-professional-domain>"
status: active
date-onboarded: "YYYY-MM-DD"
target-date: "YYYY-MM-DD"
target-benchmark: "<e.g. Grade >= 28/30>"
study-weight: 1
draws: {deep: 0.7, retrieval: 0.3}
covers: []        # concept notes or folders the exam spans
syllabus: []      # topics; entries without a note count as new material
milestones: []    # dated checkpoints; add covers: to make them study scope
---

# [Pursuit Name] — Operational Specification

## 1. Arena & Stakes
- **Objective:** Measurable success criterion.
- **Evaluation Date / Window:** YYYY-MM-DD.
- **CFU / Academic Weight:** X CFU.
- **Binary Success Condition:** Clear definition of completion.

## 2. Evaluation Physics & Scoring (Freeform Track Breakdown)

### Track A: [e.g. Written Exam and Standardized Formats]
- **Structure:**
- **Scoring & Penalties:**
- **Precision & Formatting:**

### Track B: [e.g. Offline Coding Lab / Empirical Benchmark]
- **Environment:** [e.g. Offline Python, no internet, strict execution timeout <= 150s].
- **Evaluation Metric:** [e.g. R2 score >= 0.85 on hidden evaluation set].
- **Anti-Failure Invariants:** [e.g. Deterministic random seed 42; self-contained single script].

### Track C: [e.g. Oral Viva Defense / Socratic Theory]
- **Format:** [e.g. 20 min blackboard derivation with professor or interviewer].
- **Interrogation Focus:** [e.g. First-principles proof reconstruction, edge-case sensitivity].

### Track D: [e.g. Homework / Long-Term Project]
->

### Track E: [e.g. Job Application & Technical Interview]

Note: A pursuit may have more than one track of examination. Add or remove tracks as needed.

## 3. Strategic Levers & Asymmetries (The "Exploits")
- **High-Yield Anchors:** Recurring problem patterns carrying disproportionate points.
- **Risk Frontiers:** Exact mathematical cutoff for guessing vs leaving blank.
- **Analytical Shortcuts:** Symmetry invariants, double-sum properties, matrix inversion shortcuts.

## 4. Single Sources of Truth (SSOT)
- **Authoritative References:** Primary textbook chapters, lecture slide decks, official docs.
- **Vault Concept Canon:** `[[20_Concepts/00_Concepts Atlas]]` and derived topic nodes in `20_Concepts/<Domain>/<Topic>/`.

## 5. Knowledge Schema & Artifact Topology
- **Applied Problem Units:** Path template (e.g. `Exam Problems/<Category>/<Index> - <Name>.md`).
- **Required Note Sections:** Fixed layout (Problem Statement, Evaluation Rubric, Solution Sketch, Inward Link to `20_Concepts/`).
- **Permanent Concept Targets:** Parent concept hubs in `20_Concepts/`.

## 6. Operational Retention & Telemetry
- **Permanent Concepts SSOT:** `[[20_Concepts/00_Concepts Atlas]]`
- **Active Spaced Repetition:** `.understory/srs.sqlite` (state and plans via `study_cli.py`; see `vault:learn`)
- **Triage Queue:** `.understory/leech_triage_queue.json`
```
