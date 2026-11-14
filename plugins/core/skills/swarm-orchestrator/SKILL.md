---
name: swarm-orchestrator
description: Orchestrate sequential review pipelines or parallel worktree swarms with fail-closed write scopes.
disable-model-invocation: true
---

# Swarm Orchestrator

Execute multi-agent software engineering workflows under two deterministic operational topologies: sequential task-and-review loops for coupled tasks, and concurrent git worktree swarms for independent tasks.

---

## Orchestration Invariants

1. **Human Plan Approval Gate**: Sub-agents MUST NEVER be spawned without explicit user confirmation. Before dispatching any sub-agents, the main agent must formulate and present a clear **Sub-Agent Usage Plan** (specifying: objective/rationale, role definitions, target models, write scopes, and deliverable contracts). The user must be given the opportunity to modify, approve, or reject the plan directly before execution begins. If rejected or modified, execute sequentially in the main thread or per user revisions.
2. **Topology Selection Discipline**: Choose **Topology 1** (Sequential Review Pipeline) when tasks share files, have tight data coupling, or require immediate per-task human checkpoints. Choose **Topology 2** (Concurrent Worktree Swarm) when tasks have completely disjoint write scopes and can be partitioned into independent DAG tiers.
3. **Fail-Closed Write Scopes**: Every task brief must declare an explicit `Write Scope: [path1, path2]`. Any task with missing, vague, or wildcard write scopes must be serialized safely or rejected.
4. **Role-Tailored Context Briefs**: Never paste the entire plan or codebase into a subagent prompt. Generate a brief under 1,000 tokens containing only the task's prompt, requirements, and exact files touched (use `scripts/task-brief`).
5. **Independent Adversarial Review**: An implementer subagent must NEVER review its own work or spawn its own reviewer. The orchestrator dispatches a fresh reviewer subagent with an isolated context against the net diff (via `scripts/review-package`).
6. **Implementer Continuity vs. Reviewer Freshness**: Never spawn a new subagent to remediate implementation or verification failures when the original implementer is available. The implementer retains warm context, architectural intent, and working-tree state; routing fixes to a fresh agent severs context, causes diff explosion, and duplicates exploration. Resume the original implementer subagent (via thread messaging or harness continuation) for bounded remediation ($K \le 2$). Conversely, code reviews and re-reviews must ALWAYS be dispatched to an independent, fresh reviewer.
7. **Preserve-Then-Integrate**: In concurrent swarms, workers commit to dedicated task branches. Integrate each task into the checked-out integration branch with `scripts/integrate-task`; it fast-forwards when ancestry permits and otherwise creates a real merge commit. If a conflict occurs, stop and leave the integration worktree and task branch intact for resolution.
8. **Model Choice**: Follow the model choice rules in [`plugins/core/skills/flow/references/harness-invariants.md`](../flow/references/harness-invariants.md#model-choice).

---

## Topology 1: Sequential Review Pipeline (Coupled Tasks)

Absorbed from Subagent-Driven Development. Use when tasks build incrementally on top of each other in the current working directory. Tasks proceed through a strict implementer-reviewer-remediation loop.

Full workflow diagram and step-by-step procedures: [`references/workflow-topologies.md`](references/workflow-topologies.md#topology-1-sequential-review-pipeline-coupled-tasks).

### Execution Summary
1. **Sub-Agent Plan Approval Gate**: Formulate plan and await human approval before dispatch.
2. **Workspace & Brief**: Initialize `.sdd/<plan-slug>/` with `scripts/sdd-workspace` and extract brief with `scripts/task-brief`.
3. **Dispatch Implementer**: Implement behavior test-first using [`implementer-prompt.md`](implementer-prompt.md).
4. **Dispatch Reviewer**: Package net diff with `scripts/review-package` and dispatch fresh reviewer using [`task-reviewer-prompt.md`](task-reviewer-prompt.md).
5. **Remediation**: Resume original implementer for fixes ($K \le 2$); verify with [`re-review-prompt.md`](re-review-prompt.md).

---

## Topology 2: Concurrent Worktree Swarm (Independent DAG Tasks)

Absorbed from ADR-0019 Swarm Architecture. Use when tasks execute in parallel without file collisions across disjoint write scopes.

Full workflow diagram and 4-phase lifecycle: [`references/workflow-topologies.md`](references/workflow-topologies.md#topology-2-concurrent-worktree-swarm-independent-dag-tasks).

### 4-Phase Lifecycle Summary
1. **Compile, Partition & Plan Approval Gate**: Build dependency DAG, group into disjoint write-scope tiers, and secure human approval.
2. **Worktree Provisioning**: Create isolated worktrees via `bin/worktree-new <branch>` with task brief.
3. **Subagent Execution**: Dispatch task-scoped subagents for test-first implementation and local commits.
4. **Integration & Teardown**: Integrate via `scripts/integrate-task`, audit conflicts, and cleanup with `bin/finish-branch`.

---

## Prompt & Script Artifacts

- [`references/workflow-topologies.md`](references/workflow-topologies.md) — Detailed workflow topologies, diagrams, and execution steps.
- [`scripts/sdd-workspace`](scripts/sdd-workspace) — Resolves `.sdd/<plan-slug>/` working directory.
- [`scripts/task-brief`](scripts/task-brief) — Extracts single task Markdown heading into a brief file.
- [`scripts/review-package`](scripts/review-package) — Generates consolidated diff and log between `$BASE` and `$HEAD`.
- [`scripts/integrate-task`](scripts/integrate-task) — Safely integrates a task ref into the checked-out integration branch, preserving conflicts for explicit resolution.
- [`implementer-prompt.md`](implementer-prompt.md) — Implementer subagent instruction template.
- [`task-reviewer-prompt.md`](task-reviewer-prompt.md) — Independent adversarial code reviewer template.
- [`re-review-prompt.md`](re-review-prompt.md) — Targeted remediation review template.
