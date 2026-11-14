# 0026 — Adaptive capability routing

**Status:** Implemented and verified — 2026-10-14

## Context

The owner wants stronger research, synthesis, tool use, orchestration, and useful disagreement while retaining field-kit's horizontal personal curation. The current flow skill contains a long routing map, requires invocation at a 1% applicability threshold, and references additional mandatory invocation rules. Its inventory reports field-kit, while the host exposes other skills and tools separately.

A small synthetic benchmark yielded 10/10 for both field-kit and direct native work. The field-kit arm processed 106,568 input tokens versus 39,982, including cached input. This is evidence of overhead on one easy task, not evidence that the library or its other workflows lack value. The report is saved in the vault's .understory/experiments/2026-10-13-field-kit-pilot/report.md.

The owner explicitly chose (A) follow concrete connections from the task into wider personal context and (A) choose overlapping skills by best fit regardless of origin.

## Decision Drivers

- Preserve personal ownership, breadth, discoverability, and complementary skill composition.
- Keep user objectives and judgment ahead of procedural compliance.
- Consider native and custom capabilities together without assuming equal runtime availability.
- Prevent past preferences from silently becoming universal instructions.
- Preserve explicit requests, instruction precedence, tool prerequisites, permissions, and substantive verification.

## Considered Options

| Option | Benefit | Cost |
|---|---|---|
| Field-kit-first mandatory process routing | Consistent use of curated methods | Can duplicate host capabilities and impose irrelevant procedures |
| Native-first routing with field-kit as fallback | Simple platform-oriented default | Gives origin an advantage unrelated to the owner's task |
| Fit-based routing with progressive composition | Allows complementary capabilities and direct work | Requires judgment and outcome-based evaluation |

## Decision

**Chosen: fit-based routing with progressive composition.** Flow chooses a revisable next action from the user's objective, current evidence, local context, and available capabilities. No provider or skill collection gets automatic preference. Direct reasoning or tools alone are valid when appropriate.

Preserve inventory discovery, distinguish its field-kit coverage from the host catalog, and load selected skill instructions when their contribution becomes useful. Retain task-specific procedures where warranted. Resolve duplicated ordinary workflow steps without overriding instruction hierarchy, explicit user requirements, tool contracts, or permissions.

Personal retrieval starts with the current task and project. Expand when an identifiable topic, source, decision, or project link suggests useful context. Routine broad vault searches are not the default.

## Consequences

**Positive:** Keeps the library's breadth while making invocation and composition proportionate to the task; native capabilities and field-kit can cooperate.

**Negative:** A shorter router can under-route or miss valuable connections. Regression cases must include explicit-only vault workflows and genuinely useful multi-skill combinations.

**Neutral:** No skill deletion or global plugin reconfiguration is authorized by this design. The library remains available. Static checks can establish discoverability, not decision quality.

**Abort condition:** Do not activate a candidate that loses required tool prerequisites, invents unavailable capabilities, exposes private context externally without authorization, or breaks the existing vault morning route. Fix the candidate or retain the current router; do not conceal these regressions with aggregate scores.

Implementation evidence and limits are recorded in [the review](../reviews/2026-10-14-adaptive-flow.md). No behavioral baseline failure or general reasoning improvement was demonstrated.

See [design](../specs/2026-10-14-adaptive-flow.md) and [implementation plan](../plans/2026-10-14-adaptive-flow.md).
