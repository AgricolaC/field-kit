# 0015 — Cognitive Architecture Intake & Verification Invariants

**Status:** Accepted  
**Date:** 2026-09-15  
**Companion Research Doc:** [docs/research/2026-09-15_cognitive-psychology-meta-learning-and-agentic-skills.md](../research/2026-09-15_cognitive-psychology-meta-learning-and-agentic-skills.md)

---

## Context

A research review evaluated 10 candidate skills across cognitive psychology, meta-learning, and 2025–2026 agentic workflows. Concurrently, inventory telemetry (`plugins/core/skills/flow/scripts/inventory --cost`) was examined, showing:
* 14 plugins total, 163 skills machine-wide.
* 23 always-on (routed) skills across the enabled plugins (`pstack`: 8, `core`: 5, `meta`: 3, `craft`: 2, `factory`: 1, `ingest`: 1, `ondrej`: 1), projecting **3,093 characters** of description text total (~134 chars per skill).
* Every single one of these 23 always-on skills is protected and verified by `bin/check-routable`, proving that each has substantive routing criteria inside `plugins/core/skills/flow/SKILL.md`.

An earlier draft of this ADR proposed an aggressive "50% pruning pass" on these 23 skills. That premise was false: 23 skills at 134 chars each is not bloat—it is the validated, reachable routing surface that `core:flow` depends upon. Arbitrarily stripping routing from those skills breaks `bin/check-routable` and degrades flow navigation.

Furthermore, a candidate audit against existing skills revealed extensive duplication:
* `experiential-distillation` is already covered by `shelf:task-observer`, `pstack:reflect`, and `meta:cannibalize`.
* `worktree-tournament` is already covered by `pstack:arena` and `shelf:overnight-hillclimb`.
* `sweller-cognitive-load` is already covered by `core:action-first`, `core:writing-for-agents`, and `pstack:principle-minimize-reader-load`.
* `argyris-double-loop` is already covered by `pstack:principle-encode-lessons-in-structure` and the standing invariant in `AGENTS.md`.
* `klein-rpd` (singular evaluation) directly contradicts `pstack:principle-exhaust-the-design-space` ("build 2-3 competing prototypes... a second flavor of the first shape does not count"). Two installed skills giving contradictory orders is the definition of routing an agent wrong. (The CTA interview ladder belongs inside `core:grilling`, not as an independent skill).
* `friston-active-inference` relies on self-reported "85% confidence" prose thresholds, which violates the `AGENTS.md` ban on hand-maintained numbers.

Only two candidates survived red-team review:
1. **`pearl-causal-inference`**: Valid, but deferred until a flaky test surface is actively hit.
2. **`vygotsky-scaffolding`**: Active now. `00_Life_Atlas.md` has GRE Quant Sprint and PoliTO Exam Sprint running. The failure mode is acute and observable: the agent solves the problem, the operator's skill does not move, and the exam score plateaus.

---

## Decision Drivers

1. **Active Pursuit Reachability**: A skill must not be built into the shelf to be forgotten. If an active pursuit in `00_Life_Atlas.md` reaches for it right now, it belongs in an active plugin (with `disable-model-invocation: true`).
2. **No Duplication or Contradiction**: Never install a skill that duplicates existing playbooks (`pstack:arena`, `shelf:task-observer`, `core:action-first`) or contradicts settled principles (`pstack:principle-exhaust-the-design-space`).
3. **No False Pruning**: 23 routed skills at ~134 characters each is an efficient baseline. `bin/check-routable` is the gatekeeper of routing legitimacy.
4. **Disabled Plugin Reality**: A skill in `plugins/shelf/` cannot be invoked via `/slug` because `shelf` is disabled in marketplace settings. Shelved skills are inert storage, not instant slash commands.

---

## Decision

1. **Build `vygotsky-scaffolding` directly into `plugins/vault/skills/`**:
   * Configured as explicit-only (`disable-model-invocation: true`).
   * Placed in `plugins/vault/` because it directly backs the active GRE Quant Sprint and PoliTO Exam Sprint.
   * Focuses strictly on assistance titration (Dynamic Scaffolding, ZPD probing, fading cues) to stop the agent from doing the student's cognitive work.
2. **Drop Phase 2 (The Pruning Pass)**:
   * Retain the 23 routed skills validated by `bin/check-routable`.
   * Do not execute arbitrary deletions or explicit-only demotions on core routed skills.
3. **Adjudication of Other Candidates**:
   * **Deleted from build queue**: `experiential-distillation`, `worktree-tournament`, `sweller-cognitive-load`, `argyris-double-loop`, `klein-rpd`, `friston-active-inference`.
   * **Salvaged**: CTA interview ladder to be incorporated into `core:grilling` when grilling is next refactored.
   * **Deferred to trigger**: `pearl-causal-inference` to be ingested upon the next flaky test failure.
   * **Reading-list only**: Hofstadter (*Fluid Concepts*), Houston (*How to Think Like a Mathematician*).
4. **Verification Invariant**:
   * Any future skill addition, modification, or routing change must pass all four gates:
     ```bash
     bin/check-manifests && bin/check-agent-rules && bin/check-routable && bin/check-reachable
     ```
   * `check-reachable` was missing from this list on first writing, and its absence
     cost exactly what it was built to prevent. `check-routable` only asks whether an
     *always-on* skill is named by the router; it is silent on explicit-only skills,
     which is every skill this ADR adds. `vygotsky-scaffolding` shipped under Decision 1
     with `disable-model-invocation: true` and no mention in `core:flow`, so nothing
     could reach it — the precise failure Decision Driver 1 forbids. A skill built into
     an active plugin and named by no router is still built to be forgotten.

---

## Consequences

### Positive
* Eliminates cognitive atrophy in active academic pursuits by providing a concrete assistance titration protocol for GRE Quant and PoliTO exams.
* Avoids phantom maintenance on a "pruning pass" that would have broken `check-routable` and crippled `core:flow`.
* Prevents contradictory design principles (`klein-rpd` vs. `pstack:principle-exhaust-the-design-space`).

### Negative
* `pearl-causal-inference` remains unbuilt until a concrete flaky test reproduction emerges.

### Neutral
* Reading list reflects canonical monographs without speculative ungrounded entries.
