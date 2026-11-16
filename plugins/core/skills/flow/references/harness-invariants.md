# Harness invariants

Use this reference when a tool boundary, instruction conflict, or multi-skill
route affects the task. It describes constraints on route selection; it does
not require a process step for every request.

## Authority and applicability

- Follow the applicable instruction hierarchy. User requests and project
  instructions govern the task within higher-priority system and developer
  instructions; skill guidance does not override them.
- A selected skill may contain required steps. Read its instructions before
  applying it, and preserve its substantive method and safeguards.
- Resolve overlapping ordinary workflow steps into one useful sequence.
  Retaining a skill's label does not satisfy its evidence or procedure
  requirements.

## Capability discovery and tool contracts

- The host catalog and field-kit inventory cover different capability sets.
  Do not assume either is complete, and distinguish listed installation from
  verified runtime availability.
- Read the actual tool contract and perform its required preparation before
  tool use. Routing cannot bypass tool-specific prerequisites, permissions, or
  access controls.
- A scoped local lookup is not authorization to disclose personal context to an
  external service. Share only context the task authorizes and the service
  needs.

## Evidence and completion

- Describe the method actually used. Preserve distinctions such as quick scan
  versus systematic review, association versus causation, and observed result
  versus inference.
- Verify claims at the level the task requires. A routing judgment or a
  discoverability check does not establish that a tool workflow completed
  correctly.
- Report unavailable tools, missing sources, partial results, and material
  limitations plainly; do not imply work was performed when it was not.

## Subagent lifecycle and context continuity

- **Implementer thread continuity**: When verification or review uncovers defects in an implementer's work, route remediation findings back to the existing implementer subagent/thread rather than spawning a replacement agent. The implementer retains the working tree, mental model, and context of its changes. Spawning a fresh subagent for repair leads to context severance, duplicate codebase exploration, and diff explosion.
- **Reviewer isolation**: Code reviews, spec compliance audits, and re-reviews must be performed by an independent agent with fresh context (never self-reviewed or biased by implementer dialogue).

## Delegation plan

- Before the first spawn, write the plan with [`core:delegate`](../../delegate/SKILL.md): its `scripts/plan-file` turns the plan document's `json plan` block into the file the sub-agent gate matches against, and prints the tag for each role. The first spawn's permission prompt carries the whole plan, so the user approves it once.
- Each role's write scope is its own. Two workers writing the same path is the failure to design out, and the gate rejects plans where roles overlap.

## Model choice

- Use the model the user names for a role; otherwise take the role's default from [model-tiers.md](model-tiers.md).
- The host's live catalog is authoritative for availability.
- If a requested model or provider is unavailable, rate-limited, or rejects an option, stop and ask; never silently switch providers or lower effort.
- A reviewer is a different model from the author, with a fresh context. A different model family is a tiebreaker, not a requirement.

## Platform tool references

Consult a platform reference when the current harness requires it:

- Google Antigravity: [antigravity-tools.md](antigravity-tools.md)
- Pi / Codex CLI: [pi-tools.md](pi-tools.md) | [codex-tools.md](codex-tools.md)
- Gemini CLI: [gemini-tools.md](gemini-tools.md)
- Hermes Agent: [hermes-tools.md](hermes-tools.md)

These references describe tool interfaces. Use current exposed tool schemas
when they differ from saved examples.
