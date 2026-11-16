# 0033: Delegation teams, agent types and spawn budgets

**Status:** Proposed, 2026-11-16

## Context

ADR-0032 made sub-agents run from an approved plan file, approved once. Two gaps remained. Once a plan was approved, any role could be spawned any number of times for 24 hours, so the gate bounded who could be spawned but not how many. And every worker's standing instructions lived in the coordinator's head or in 476 lines of prompt templates in `swarm-orchestrator`, which broke its own rule of briefs under 1,000 tokens.

The user's real pattern is one chat coordinator, one implementer and one reviewer, occasionally two or three implementers for repo-wide work, and cheap workers for ingestion. The user wants the coordinator to assemble teams within approved limits rather than pick from fixed modes, and wants persistence and communication between agents without a coordinator above the coordinator.

## Decision

1. **Five agent types** live in `plugins/core/agents/`: implementer, reviewer, researcher, ingester, scribe. A type differs from another in what it may touch and what it must return. Model and effort are per role in the plan, not per type. Claude Code loads the files as agent types; Antigravity and T3 workers are pointed at them by path.
2. **Budgets, not fixed shapes.** A plan role has `max` spawns (default 1) and the plan has `budget.spawns`. The gate counts spawns per role after each one runs and asks once a limit would be passed. Shapes (pair, wide, research, ingest) are starting points in `core:delegate`, not enforced modes.
3. **The gate checks more of the plan:** effort when the role names one, agent type for Claude's `Agent` and `Task` spawns, non-overlapping write scopes between roles, and a `status` of `done` that ends the plan's approval.
4. **One source for the plan.** The plan document carries a `json plan` block; `core:delegate`'s `scripts/plan-file` validates it with the gate's own rules and writes the gate's copy.
5. **A board instead of a meta-coordinator.** Each plan has one append-only board in the main clone's `.sdd/<slug>/`, shared by all worktrees. Agents post there; the coordinator routes. Persistence comes from files (plan, board, review log), not from long-lived agents.
6. **Reviewer rule.** The reviewer is a different model from the author, with a fresh context. A different model family is a tiebreaker. This amends ADR-0032 decision 5.
7. `swarm-orchestrator` becomes `core:delegate`; `verification-before-completion` is deleted, its rule now the Done command in every brief and the coordinator rerunning it.

## Consequences

- Repeated spawns of a role need a `max` above 1 in the plan, or the user approves each extra one.
- A second coordinator layer is not built. Long autonomous runs are scheduled tasks, each still running from an approved plan.
- The gate still cannot see tokens, so spawn counts are its cost limit.
- Write scopes are shown and checked for overlap but not enforced on file writes. Agent tool lists enforce part of it: a reviewer has no Edit tool.
