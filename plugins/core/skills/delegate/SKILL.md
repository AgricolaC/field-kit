---
name: delegate
description: "When splitting work across sub-agents: plan the team, brief the workers, review and integrate their results."
---

# Delegate

You are the coordinator. Execution and extraction workers return evidence and diffs; you decide, integrate and verify. Adversarial reviewers and reasoning roles bring independent judgment over the whole problem. Every spawn runs from a plan the user approved once (`rules/global.md`); the sub-agent gate enforces it.

## 1. Decide what to delegate

Spawning costs a fresh context: the brief, the skills and the files, read again from nothing. For each task ask three questions: how expensive a bug here would be, how large the task is, and whose context it shares.

| Task | Who does it |
|---|---|
| Very short, any risk | A script if it is mechanical, else you, inline. Never its own spawn. |
| Critical and short | You, or you write its interface and failing tests and a worker fills them in. |
| Critical and long | A strong worker, then an independent reviewer over the problem and diff. |
| Easy and long | One cheaper worker for all of them; tests and scripts check them. |
| Tasks touching the same files | The same worker, whatever their risk. |

Do the critical tasks first: they usually fix the interfaces the rest builds on. Model and effort per role follow [harness-invariants.md](../flow/references/harness-invariants.md#model-choice).

## 2. Write the plan

The plan document (`docs/plans/<slug>.md`, see `core:writing-plans`) carries one fenced block opened with ```` ```json plan ````:

```json
{"goal": "one sentence", "budget": {"spawns": 6}, "roles": [
  {"name": "impl", "agent": "implementer", "model": "<model>", "effort": "high", "max": 2,
   "write_scope": ["src/parser/"], "skills": ["craft:tdd"], "deliverable": "diff and Done output"},
  {"name": "review", "agent": "reviewer", "model": "<another model>", "max": 2,
   "write_scope": [], "deliverable": "findings with file:line"}]}
```

- `agent` is one of implementer, reviewer, researcher, ingester, scribe ([`agents/`](../../agents/)).
- `max` is the spawns allowed for that role (default 1); `budget.spawns` caps the whole plan.
- Write scopes of different roles must not overlap. Two workers on the same files are one role with a higher `max`.
- Starting shapes, not limits: **pair** (1 implementer and 1 reviewer, the default), **wide** (2 or 3 implementers with separate scopes and 1 reviewer), **council** (2 or 3 separate read-only reviewer roles on distinct model families in parallel over one diff, each role carrying one model with `max <= 2` and capped by `budget.spawns`), **research** (1 researcher and up to 3 ingesters), **ingest** (1 ingester).

<!--
# ---------------------------------------------------------------
# VENDORED: Adapted from `t3dotgg/tstack`; re-derive rather than patching blindly.
#   Source:    https://github.com/t3dotgg/tstack
#   Path:      skills/council/SKILL.md
#   Commit:    11e37a74d0a6868c121cd0910ab2b3bd9873b92a  (2026-11-11)
#   Author:    Theo Browne
#   License:   MIT
#   Adapted:   plugins/core/skills/delegate/SKILL.md: bounded council starting shape and cross-family review protocol
#   Deviation: 15 lines: replaced unbounded 1-10 score chasing with plan-gated distinct reviewer roles, budget.spawns/max caps, and [BLOCK]/[ADVISE] verdicts
# ---------------------------------------------------------------
-->

Then run `fk-run core skills/delegate/scripts/plan-file docs/plans/<slug>.md`. It validates the block with the gate's own rules, lints the task DAG (cycles, same-wave write-scope collisions, role-scope coverage, placeholders, and `[NEEDS CLARIFICATION]` markers, plus warn-only `Done`-runner checks), writes the gate's copy, and prints execution waves and `[plan:<slug>/<role>]` tags. Editing the plan later changes its hash, so the gate asks again.

## 3. Brief and spawn

Pick the matching brief in [brief-template.md](brief-template.md): execution brief for implementers, ingesters and source-mappers; judgment brief for reviewers and reasoning roles. Put the role's tag in the spawn input and pass its agent type, model and effort exactly as planned. The first spawn shows the user the whole plan; approving it covers the rest until a role reaches its `max`, the budget runs out, or 24 hours pass.

For judgment roles, pass the unedited user goal and raw artifacts (diff, specs, ADRs, plan). Do not write a narrowed review rubric or list of suspected flaws; when the coordinator is a lighter model than the sub-agent, pre-filtering what to inspect traps the stronger model inside the coordinator's blind spots.

Workers and you post findings, questions and handoffs to the plan's board: `fk-run core skills/delegate/scripts/board docs/plans/<slug>.md <role> <message>`. Read it before each checkpoint.

## 4. Run it

**In place, one task after another** (tasks that share files or build on each other):
1. `fk-run core skills/delegate/scripts/task-brief <plan.md> <N>` extracts task N into `.sdd/<slug>/`.
2. Record `BASE=$(git rev-parse HEAD)`, spawn the implementer.
3. `fk-run core skills/delegate/scripts/review-package <plan.md> "$BASE" "$(git rev-parse HEAD)"` packages the diff; spawn a fresh task reviewer on it.
4. Send findings back to the same implementer, not a new one: it keeps its context. Re-review only the fix diff. After two failed rounds, stop and bring it to the user.

**In parallel worktrees** (tasks with separate write scopes):
1. One worktree per task: `fk-run bin worktree-new <branch>`. Workers commit on their own branch.
2. Integrate each finished branch with `fk-run core skills/delegate/scripts/integrate-task <branch> --base <base-ref>`. On a conflict it stops and leaves both sides intact; read `git log --merge -p <file>` for both intents before resolving.
3. Clean up with `fk-run bin finish-branch`.

### Resume or respawn

A running agent is cheaper to message than a new one is to spawn: cached input costs 10 to 40 times less, and it does not reread files it holds. Messaging it is not a spawn, so the gate neither asks nor counts it.

| Resume the same agent when | Spawn a fresh one when |
|---|---|
| it follows up its own work: fixing findings, re-checking its own findings on the fix diff, answering a follow-up on the same sources | it is a new review round after substantial changes, or the review needs a blind pass |
| the follow-up comes within the cache window (minutes, up to an hour) | hours have passed and the cache is cold |
| its context is well under half full | its context is bloated; hand over through the board or review log instead |

A host rule can override this: T3 starts every new review or re-check as a new task unless the user says otherwise.

## 5. Review

- **Task reviewer**: fresh context for each diff, never the implementer itself.
- **Project reviewer**: persists through its own review log and runs a blind pass over files before reading any chat.
- **Bounded council** (high-stakes or security-sensitive diffs): plan 2 or 3 separate read-only reviewer roles on distinct model families and spawn them in parallel (in T3 Code via `orchestrator_capabilities` + `delegate_task`; elsewhere via the harness's subagent tools when multiple families are reachable). If the current harness cannot reach multiple model families (for example, single-provider Claude Code), report that limit instead of silently substituting models. Check each finding against the code as results arrive, do not edit files while another reviewer still inspects the same checkout, and never loop on arbitrary numeric scores: evaluate `[BLOCK]`/`[ADVISE]` findings via `craft:code-review` Lead Judgment within each role's `max` and the plan's `budget.spawns` cap.

Authorize every reviewer to inspect surrounding code and challenge the brief, plan, or problem framing, not only diff mechanics. Either way the reviewer is a different model from the author.

## 6. Verify and close

A worker's "done" is a claim. Before you report anything as done: read the diff, rerun each role's Done command yourself, and compare the output to the deliverable. Then close the plan with `fk-run core skills/delegate/scripts/plan-file docs/plans/<slug>.md --close`, which verifies any `must_haves` (`exists`, non-stub substance, `key_links` wiring) before marking the plan done. Use `--force-close --reason "<why>"` only when a gap is intentionally waived; it logs the override to `.sdd/<slug>/board.md`.
