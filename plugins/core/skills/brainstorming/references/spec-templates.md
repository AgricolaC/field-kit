# Specification Templates & Preconditions

Synthesize conversational context, domain alignment, and codebase research into checkable specifications.

## Preconditions & Intent Alignment

1. **Validation Gate:** If this work required a prototype spike ([`craft:prototype`](../../../../craft/skills/prototype/SKILL.md)), do not write a spec unless the spike concluded with a clear **GO** verdict.
2. **Intent & Glossary First:** Ensure domain concepts use canonical terms in `CONTEXT.md` (and document anti-synonyms). If an architectural decision was settled during alignment, record it as an ADR in `docs/adr/`.
3. **Seam Placement:** Identify the highest viable testing seam across the codebase. Minimize new seams; prefer placing contracts at existing module interfaces.

---

## Format 1: Product Requirements Document (PRD)

Use for user-facing capabilities, new product surfaces, or workflows with multi-role user journeys. Default target: `docs/prd/<feature-slug>.md`.

```markdown
# PRD: <Feature Name>

## 1. Problem Statement & Motivation
- **Problem:** Clear description of user pain points and friction.
- **Why Now:** Impact, strategic alignment, and expected leverage.

## 2. Personas & User Stories
Numbered list of exhaustive user stories:
1. As a <user/actor>, I want <capability>, so that <concrete benefit>.
2. ...

## 3. Scope & Boundaries
- **In Scope:** Explicit list of core flows and behaviors.
- **Non-Goals (Out of Scope):** Explicit behaviors intentionally excluded to prevent scope creep.

## 4. Functional Contracts & Acceptance Criteria
Checkable requirements using Markdown checkboxes (`- [ ]`):
- [ ] Primary flow succeeds and returns expected schema.
- [ ] Edge cases handled with structured errors rather than unhandled crashes.
- [ ] State persists across restarts or reconnections.

## 5. Domain Glossary & Anti-Synonyms
Canonical domain vocabulary mapped to `CONTEXT.md`:
- **<Canonical Term>**: Definition. _Avoid_: <confusing synonyms>.

## 6. Architectural Dependencies & ADRs
- Settled decisions: Reference `docs/adr/00XX-<decision>.md`.
```

---

## Format 2: Technical Architecture Spec

Use for internal subsystems, engine modules, infrastructure changes, refactorings, or issue tracker items. Default target: `docs/specs/<feature-slug>.md` or `docs/tracker/` (see [`core:to-tickets`](../../to-tickets/SKILL.md)).

```markdown
# Tech Spec: <Subsystem / Feature Name>

## 1. Problem Statement
The technical problem or limitation, described from the maintainer and caller perspective.

## 2. Proposed Architecture & Seams
- Highest seam where the behavior is exercised.
- New or modified module interfaces (types, invariants, error modes).
- Data schemas and migrations.
- If a prototype produced a state machine, reducer, or schema snippet, inline the refined decision-rich code.

## 3. Implementation Decisions
- Modules to create or modify.
- Encapsulated internal logic (what stays private behind the seam).
- Avoid premature file paths that may churn; describe interface contracts.

## 4. Testing Strategy
- Observable contract tests crossing the public seam.
- Avoid testing internal implementation details.
- Pinning or characterization tests for legacy code paths touched.

## 5. Out of Scope
Explicitly out-of-scope technical considerations or deferred optimizations.

## 6. Operational & Rollout Notes
Migration steps, feature flags, or telemetry additions.
```

---

## Publication & Publishing

- Default to local Markdown files (`docs/prd/`, `docs/specs/`, or `docs/tracker/`).
- If publishing to a ticket tracker, apply the `ready-for-agent` label for direct handoff to [`core:writing-plans`](../../writing-plans/SKILL.md) or [`core:to-tickets`](../../to-tickets/SKILL.md).
