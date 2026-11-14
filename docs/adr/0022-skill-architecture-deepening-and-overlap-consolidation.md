# 0022 — Skill Architecture Deepening & Overlap Consolidation

**Status:** Accepted  
**Date:** 2026-09-30  
**Decision Drivers:** Attention budget optimization, elimination of active router collisions, enforcement of John Ousterhout's Deep Module Principle, and progressive disclosure hygiene.

---

## Context

Following the initial decomposition and upstream imports (`obra/superpowers`, `poteto/pstack`, `davidondrej/skills`), field-kit accumulated 14 plugins and 131 skills. An architectural inventory and telemetry audit revealed widespread shallow module sprawl, un-curated personal stubs, duplicate cross-plugin implementations, and active routing collisions:

1. **Defect Investigation vs. Execution Collision:** Both `core:systematic-debugging` (318 lines, 11 files) and `craft:bug-fix` (44 lines) were configured as always-on (routed) skills, competing for the exact same defect prompts and enforcing parallel variants of the root-cause reproduction loop.
2. **Local SEO Duplicate Suites:** `plugins/web/skills/local-seo` contained a 194-line monolith outlining 6 audit dimensions that were subsequently decomposed into three separate skills in `plugins/seo/` (`local-entity`, `schema-graph`, `technical-audit`).
3. **Triplicate Skill Authoring Guidance:** Three separate skills (`meta:writing-skills`, `meta:effective-agent-skills`, `core:writing-for-agents`) and one shelved observer (`shelf:task-observer`) offered overlapping, cross-referencing advice on authoring skills and agent context.
4. **Subagent Execution Evolution Sprawl:** Three evolutionary layers coexisted in `plugins/core`: primitive parallel dispatch (`dispatching-parallel-agents`), sequential task-and-review loops (`subagent-driven-development`), and concurrent worktree swarm orchestration (`swarm-orchestrator`, ADR-0019).
5. **Separation of Architectural Theory and Playbook:** `craft:codebase-design` (Ousterhout deep module vocabulary) and `craft:improve-codebase-architecture` (the 5-step deepening recipe and visual report) were split across two skills, leading agents to read design theory while skipping the deepening scan and visual report.
6. **Ideation & Discovery Stubs:** `plugins/ondrej` contained single-author micro-stubs (`read-all-adrs`, `before-building`) and hardcoded external paths (`~/code/ideas/VIDEO-IDEAS.md` in `save-idea`), while `core:prd-writer` and `core:to-spec` fragmented product and technical specification authoring.
7. **Context Ergonomics Lifecycle Ambiguity:** In-session cognitive shaping (`action-first`), retroactive compaction (`compress`), diagnostic reconciliation (`wait-what`), and session boundary serialization (`handoff`) lacked distinct operational seams.
8. **Spaced Repetition Syntax Drift:** `vault:formulate-srs` (Modality 3) and `polyglow:wyner-sentence-mining` independently formulated flashcards for language acquisition.

---

## Decision Drivers

1. **Attention Budget Maximization:** Every character in always-on routed descriptions must earn its keep. Competing descriptions dilute intent and waste prompt tokens across every session.
2. **Deep Modules Over Micro-Skill Sprawl:** In accordance with John Ousterhout's *A Philosophy of Software Design*, prefer deep skills (concise interface hiding rich playbooks and references) over shallow skills that force the operator or router to navigate fragmented micro-steps.
3. **Single Script & Skill Home:** Eliminate duplicate representations across plugins. Each operational capability must have exactly one authoritative home.
4. **Mechanical Gating Over Advisory Prose:** Critical execution steps (such as architectural deepening scans and visual reports) must be mechanically enforced through operational modes rather than advisory prose that agents can skip.

---

## Decisions Across the 9 Branches

### 1. Unified Defect Repair in `craft:bug-fix` (Branch 1: Chosen 1A)
- Consolidate all defect investigation and correction under [`craft:bug-fix`](../../plugins/craft/skills/bug-fix/SKILL.md) as the single routed skill.
- Absorb `core:systematic-debugging`'s diagnostic tools (`find-polluter.sh`) and deep reference playbooks (`root-cause-tracing.md`, `condition-based-waiting.md`, `defense-in-depth.md`, secret redaction) into `plugins/craft/skills/bug-fix/references/` and `plugins/craft/skills/bug-fix/scripts/`.
- Phase 1 of `craft:bug-fix` mandates escalating to the deep diagnostic playbooks when a bug resists deterministic reproduction.
- Delete `plugins/core/skills/systematic-debugging/` and remove it from `core:flow`.

### 2. Purge Duplicate SEO Monolith (Branch 2: Chosen Option B)
- Delete `plugins/web/skills/local-seo/` entirely.
- Consolidate `plugins/seo/` as the sole home for local search optimization, with `seo:local-entity` serving as the primary on-ramp housing `schema-graph` and `technical-audit` as internal execution playbooks.

### 3. Unified Skill Craft & Authoring Suite in `meta:writing-skills` (Branch 3: Chosen 2A)
- Establish [`meta:writing-skills`](../../plugins/meta/skills/writing-skills/SKILL.md) as the deep, authoritative skill for creating, editing, and verifying skills and agent context.
- Absorb structural directory schemas, YAML frontmatter rules, and progressive disclosure topologies (A, B, C) from `meta:effective-agent-skills` into `plugins/meta/skills/writing-skills/references/skill-anatomy.md`.
- Absorb context economics, invocation rules, and router skill patterns from `core:writing-for-agents` into `plugins/meta/skills/writing-skills/references/context-economics.md`.
- Absorb lightweight friction-harvesting heuristics from `shelf:task-observer` into `plugins/meta/skills/writing-skills/playbooks/harvesting.md`.
- Delete `plugins/meta/skills/effective-agent-skills/` and `plugins/core/skills/writing-for-agents/`.

### 4. Preserve Shelved Diagramming (Branch 4: Untouched)
- Retain `shelf:archify` and `shelf:diagram-design` untouched in `plugins/shelf/` until explicitly unshelved by an active pursuit.

### 5. Unified Subagent Orchestrator with Dual Topologies (Branch 5: Chosen 3A)
- Unify multi-agent execution under [`core:swarm-orchestrator`](../../plugins/core/skills/swarm-orchestrator/SKILL.md) (or `core:subagent-orchestrator`) as a single deep skill.
- Support two explicit execution topologies:
  - **Topology 1 (Sequential In-Place Review Loop):** Absorbs `core:subagent-driven-development`'s implementer subagents, task-reviewer subagents, and workspace scripts (`review-package`, `task-brief`, `task-reviewer-prompt.md`) for tightly coupled tasks.
  - **Topology 2 (Concurrent Worktree Swarm):** Implements ADR-0019 DAG scheduling, isolated git worktrees, fail-closed write scopes, and lock-free fast-forward integration for independent tasks.
- Delete `plugins/core/skills/dispatching-parallel-agents/` and `plugins/core/skills/subagent-driven-development/`.

### 6. Mechanically Gated Architecture Deepening in `craft:codebase-design` (Branch 6: Chosen Option B Gated)
- Absorb `craft:improve-codebase-architecture` into [`craft:codebase-design`](../../plugins/craft/skills/codebase-design/SKILL.md).
- Enforce two explicit operational modes:
  - `Mode 1: Design-It-Twice` (new module boundary design with competing interface shapes).
  - `Mode 2: Deepening-Audit` (codebase scanning, commit hotspot analysis via `git log`, Deletion Test evaluation, and mandatory HTML report generation in `<tmpdir>/architecture-review-<timestamp>.html`).
- Add an explicit mechanical gate prohibiting structural refactoring proposals without generating the visual report and applying the Deletion Test.
- Delete `plugins/craft/skills/improve-codebase-architecture/`.

### 7. Ideation Pruning & Unified Specification Authoring (Branch 7: Chosen Option B)
- Delete `plugins/ondrej/skills/read-all-adrs/`.
- Fold `ondrej:before-building` into `core:brainstorming` as the "Rapid Gut Calibration" heuristic.
- Generalize `ondrej:save-idea` to append ideas to project-local notes or vault ledgers rather than hardcoding `~/code/ideas/`.
- Unify `core:prd-writer` and `core:to-spec` into a deep specification module ([`core:spec-authoring`](../../plugins/core/skills/to-spec/SKILL.md)) with dual output templates (Product PRD vs. Technical Spec).

### 8. Clarified Context Ergonomics Seam (Branch 8: Deepened Continuum)
- Retain [`core:handoff`](../../plugins/core/skills/handoff/SKILL.md) strictly as the **Cross-Session Serialization Boundary**.
- Retain [`core:wait-what`](../../plugins/core/skills/wait-what/SKILL.md) as the **Reality-Check Diagnostic Brake** (Simplified Technical English, git truth reconciliation).
- Fold `ondrej:compress` into [`core:action-first`](../../plugins/core/skills/action-first/SKILL.md) as an explicit `/compress` sub-mode for retroactive output compaction, unifying all in-session output ergonomics under one deep skill.
- Delete `plugins/ondrej/skills/compress/`.

### 9. Strict Separation of SRS Mechanics and Strategy (Branch 9: Chosen Option B)
- Reaffirm [`vault:formulate-srs`](../../plugins/vault/skills/formulate-srs/SKILL.md) as the sole mechanical flashcard syntax and synchronization engine across all modalities (mathematical proofs, algorithms, biology, language).
- Retain [`polyglow:wyner-sentence-mining`](../../plugins/polyglow/skills/wyner-sentence-mining/SKILL.md) strictly as the pedagogical strategy for language acquisition (1T invariant, audio discrimination, immersion ratios), explicitly delegating flashcard syntax and note embedding to `vault:formulate-srs`.

---

## Consequences

### Positive
- **Attention Budget Reclaimed:** Eliminates ~1,850 characters of redundant, fragmented router descriptions and shallow micro-skills.
- **Zero Routing Ambiguity:** Eliminates the collision between `core:systematic-debugging` and `craft:bug-fix`, providing a deterministic path for defect resolution.
- **Deeper, More Reliable Execution:** Modules like `craft:codebase-design` and `core:swarm-orchestrator` gain battle-tested execution playbooks (visual HTML reports, adversarial subagent review loops) protected by explicit gates.
- **Elimination of Host Contamination:** Cleans hardcoded paths (`~/code/ideas`) and micro-stubs, preserving repo sovereignty.

### Negative / Trade-Offs
- The number of standalone named skills decreases, requiring operators and router on-ramps to invoke sub-playbooks via deep skill parameters (e.g. `craft:codebase-design Mode 2`).
- Existing external documentation citing deprecated skills (`systematic-debugging`, `subagent-driven-development`) must be updated to reference their unified deep successors.

### Neutral
- Verification gates (`bin/check-manifests`, `bin/check-agent-rules`, `bin/check-routable`, `bin/check-reachable`, `bin/check-core`) remain mandatory and pass at 100% parity across all phases.
