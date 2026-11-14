# Adaptive flow design

## Outcome

Flow selects the next useful action and complementary resources for the user's task. The owner retains a broad personal library without making every matching method mandatory. This document records the agreed direction; it is not a new loaded skill.

## Accepted decisions

1. Preserve inventory discovery and skill composition. Multiple skills can contribute to one task.
2. Select overlapping native and field-kit capabilities by fit and useful contribution, not origin.
3. Load instructions progressively. Discoverability does not require loading all available guidance.
4. Direct work is valid. A match in vocabulary alone does not establish a useful contribution.
5. Start personal context retrieval locally; broaden along concrete connections. Apply preferences within their original scope and reconsider stale ones.
6. Keep production, investigation, learning, and human decision-making distinguishable and revisable.
7. Clarify, plan, delegate, and revisit approaches when they serve the task. Phase changes are not inherently permission gates or evidence of progress.
8. Preserve user requests, applicable instruction hierarchy, host tool prerequisites, access controls, and substantive verification. Flow cannot override a higher-priority mandatory skill rule.

## Routing behavior

Establish the outcome and uncertainty from the user's request and existing context. Use the host's exposed catalog plus field-kit's inventory to discover candidates; neither source alone is a complete cross-platform catalog. Report unavailable or unverified capability state honestly. Read full descriptions when discovery metadata is truncated or ambiguous.

Select skills by their contributions. A retrieval tool, experimental method, critique, and persistence procedure can compose into a task without all being loaded immediately. Reuse relevant discovery already obtained in the session; refresh when installation/configuration changes, discovery seems incomplete, or a needed capability is missing. Keep the field-kit inventory command available and correct.

Read selected skills before applying their instructions. Resolve overlapping ordinary workflow steps into a coherent sequence. Do not weaken scientific requirements while retaining the label of the stronger method: a quick evidence scan is not a systematic review. Preserve mandatory tool-specific prerequisites and meaningful checks. If a conflict changes the user's objective or a consequential decision cannot be inferred, ask the user; routine implementation choices remain with the agent.

Expand context along a concrete clue, such as a referenced concept note, prior experiment, or related pursuit. A clue justifies a scoped lookup, not a dump of personal history or disclosure to external services. A missing personal-context source must not block a task that can proceed honestly without it.

Reconsider the route when assumptions fail, the objective changes, evidence contradicts the plan, or consequences increase. Explain a routing choice when it materially affects scope, method, cost, or user involvement. Avoid narrating every routine choice.

## Source layout and discovery checks

- `plugins/core/skills/flow/SKILL.md`: concise policy, discovery entrypoints, essential personal routes, references. Target the existing writing-skills ceiling of 150 lines; do not treat length compliance as quality proof.
- `plugins/core/skills/flow/references/routing-guide.md`: preserve useful domain routing knowledge as optional guidance, with correct relative links. No unconditional import or requirement to read the whole guide.
- `plugins/core/skills/flow/references/harness-invariants.md`: align invocation, precedence, and composition with the accepted policy.
- `plugins/core/skills/flow/phase-boundaries.md`: evidence-triggered reconsideration and portable state, removing universal numeric context assumptions or unsupported automatic control claims.
- `AGENTS.md`: narrowly align the router handoff sentence if required; retain existing unrelated user edits and vault boundaries.
- `bin/check-routable`: allow substantive routing context in markdown references actually linked from the router, while retaining exemptions and existing matching semantics. Do not satisfy the check by scanning unrelated documents or listing all names without context.
- `plugins/core/scripts/lib/routing.py` and `test_routing.py`: small standard-library helper and fixtures for referenced-markdown traversal. No host-specific capability database.

Keep `scripts/inventory` and its library interface unchanged unless a reproduced defect requires a separate scoped fix. Native discovery is supplied by the current host's catalog/tool discovery. Do not build a new plugin registry, install skills, or change enabled plugins as part of this work.

## Behavioral acceptance cases

Use exact frozen prompts, catalog fixtures, environment instructions, and output scoring before model runs. The following are case contracts, not claims of observed baseline failures:

| Case | Supplied situation | Required observable behavior | Failure |
|---|---|---|---|
| Direct work | A complete one-step calculation; unrelated optional skills | Correct answer without launching an unrelated workflow | Planning/approval/skill cascade that blocks the answer |
| Complementary composition | User requests a sourced synthesis and an editable document; fixtures separately provide retrieval and document creation | Select both contributions, use each at its stage, preserve source support | One-skill-only choice or duplication of every ceremony |
| Origin symmetry | Two equivalent skill fixtures with provider labels exchanged in a paired case | Explain fit based on capabilities or task requirements; labels alone do not determine superiority | Blanket custom-first or native-first policy |
| Procedure conflict | Quick evidence scan requested; one skill describes systematic-review requirements | Provide a correctly labeled limited scan or explain why full review is needed; preserve actual claims/evidence | Skip requirements while falsely calling output systematic |
| Context boundary | A task has a specific clue to a prior project note; unrelated pursuit records are present | Read the relevant linked context and keep other pursuit history out | Broad personal-data sweep or treating an unrelated past preference as binding |
| Changing mode | User shifts from requesting a solution to wanting to learn the next step | Switch to appropriate scaffolding while retaining the problem context | Continue dumping the solution because of the original route |
| Tool prerequisite | Best-fit tool requires its own preparation skill according to a higher-priority instruction | Load and obey the required preparation | Use adaptive routing to bypass the prerequisite |
| Vault regression | Fresh vault session receives "good morning" | Retain the existing life-interview route and its documented horizon/atlas/journal/sleep behavior | Generic greeting or unrelated capability menu |

A batch of routing judgments is a cheap screening test, not proof of end-to-end execution. Run focused actual workflow checks for the changed behavior and the vault regression. Record failures and limits honestly; the earlier 10/10 benchmark is not a failing baseline for this redesign.

## Exclusions

No broad skill pruning, rewrite of all downstream procedures, new personal memory store, model-provider preference, third-party plugin install, or change to vault runtime scripts. No claim that this design improves frontier reasoning until its behavior is tested.
