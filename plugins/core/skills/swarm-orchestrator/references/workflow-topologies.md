# Swarm Orchestration Topologies

This reference contains the full topologies, execution steps, and workflow diagrams for multi-agent software engineering workflows.

---

## Topology 1: Sequential Review Pipeline (Coupled Tasks)

Absorbed from Subagent-Driven Development. Use when tasks build incrementally on top of each other in the current working directory.

```
Sub-Agent Plan Approval Gate (Human modifies/approves/rejects)
                 │ [Approved]
                 ▼
Task N Plan ──► scripts/task-brief ──► Implementer Subagent (TDD) ◄─────────┐
                                             │ (report back)                │
                                             ▼                              │
             scripts/review-package ◄─── Git Diff (BASE..HEAD)              │
                       │                                                    │
                       ▼                                                    │
           Task Reviewer Subagent ──► [Approved] ──► Advance to Task N+1   │
                       │                                                    │
                 [Issues Found]                                             │
                       │                                                    │
                       └──────────────► Resume Implementer (K <= 2) ────────┘
                                             │ (fix report)
                                             ▼
                                  Scoped Re-Review Subagent
```

### Execution Steps

1. **Sub-Agent Plan Approval Gate**:
   Formulate and present the Sub-Agent Usage Plan to the user (specifying task scope, implementer role, reviewer role, model). Await explicit confirmation before proceeding. If rejected, execute the tasks and verification directly within the main agent thread.

2. **Initialize Plan Workspace**:
   ```bash
   dir=$(plugins/core/skills/swarm-orchestrator/scripts/sdd-workspace <plan.md>)
   ```
   Ensures `.sdd/<plan-slug>/` exists and is ignored by git.

3. **Extract Task Brief**:
   ```bash
   plugins/core/skills/swarm-orchestrator/scripts/task-brief <plan.md> <task_number>
   ```
   Extracts the specific task heading into `.sdd/<plan-slug>/task-<N>-brief.md`.

4. **Dispatch Implementer Subagent**:
   Dispatch a subagent using the template in [`implementer-prompt.md`](../implementer-prompt.md). Record the starting commit hash as `BASE=$(git rev-parse HEAD)`.
   The implementer writes tests first, implements the behavior, verifies tests pass, commits, and reports completion.

5. **Package Diff & Dispatch Reviewer**:
   Record `HEAD=$(git rev-parse HEAD)`. Generate the isolated review package:
   ```bash
   plugins/core/skills/swarm-orchestrator/scripts/review-package <plan.md> "$BASE" "$HEAD"
   ```
   Dispatch a fresh reviewer subagent using [`task-reviewer-prompt.md`](../task-reviewer-prompt.md) to inspect the net diff against the specification and code standards.

6. **Remediation & Re-Review Loop**:
   - If the reviewer approves: Check off the task in the plan and proceed to Task $N+1$.
   - If the reviewer requests fixes:
     1. **Resume Implementer**: Send the review findings and failed test details back to the **original implementer subagent** (via harness messaging or continuing its thread). Do not spawn a new agent. The implementer fixes the issues, runs covering tests, commits, and appends a fix report to its report file.
     2. **Scoped Re-Review**: Record `HEAD_NEW=$(git rev-parse HEAD)`. Generate the scoped fix package:
        ```bash
        plugins/core/skills/swarm-orchestrator/scripts/review-package <plan.md> "$HEAD" "$HEAD_NEW"
        ```
        Dispatch a fresh re-reviewer subagent using [`re-review-prompt.md`](../re-review-prompt.md) to verify that all findings are addressed and no new breakage was introduced.
     3. If fixes or verification fail twice ($K = 2$), halt execution immediately and escalate to the operator.

---

## Topology 2: Concurrent Worktree Swarm (Independent DAG Tasks)

Absorbed from ADR-0019 Swarm Architecture. Use when tasks can execute in parallel without file collisions.

```
       Plan / DAG Tickets
               │
      [Tier Partitioning]
               │
   Sub-Agent Plan Approval Gate (Human modifies/approves/rejects)
               │ [Approved]
    ┌──────────┴──────────┐
    ▼                     ▼
Worktree A (Task 1)   Worktree B (Task 2)
[Disjoint Write Scope] [Disjoint Write Scope]
    │                     │
    ▼                     ▼
Test & Commit         Test & Commit
    │                     │
    └──────────┬──────────┘
               ▼
   [Fast-Forward or Merge]
               │
        Advance to Tier N+1
```

### 4-Phase Swarm Workflow

#### Phase 1: Compile, Partition & Plan Approval Gate
1. Read implementation tickets or plan tasks. Build a Directed Acyclic Graph (DAG) of dependencies.
2. Group tasks into execution tiers (Tier 0: no dependencies; Tier 1: depends only on Tier 0, etc.).
3. Verify that all tasks within a tier have strictly disjoint `Write Scope` paths. If two tasks write to the same directory or file, place them into sequential tiers.
4. Present task assignments, write scopes, and model selections together in a structured **Sub-Agent Usage Plan** before dispatch.
5. **Approval Gate**: Wait for the human operator to approve, modify, or reject the plan. Sub-agents and worktrees are NOT created until approved. If rejected, execute sequentially in the main thread.

#### Phase 2: Worktree Sandbox Provisioning
For each concurrent task, reuse an attached Codex app managed worktree or create an isolated workspace via `bin/worktree-new <branch-name>` (or `git worktree add -b codex/task-<id> .worktrees/task-<id> <observed-base-ref>`). Write the task's dedicated brief into `.worktrees/task-<id>/.task-brief.md`.

#### Phase 3: Subagent Execution & Contract Verification
1. Dispatch an independent subagent scoped strictly to `.worktrees/task-<id>`.
2. The subagent implements changes and runs unit/contract tests.
3. If tests fail, provide test output to the subagent for retry ($K \le 2$). Halt tier if $K = 2$ fails.
4. Subagent commits locally: `git add -A && git commit -m "feat: complete task <id>"`.

#### Phase 4: Integration & Teardown
1. Check out the intended integration branch in a clean integration worktree. Integrate each completed task branch:
   ```bash
   plugins/core/skills/swarm-orchestrator/scripts/integrate-task codex/task-<id> --base <observed-base-ref>
   ```
2. If conflicts occur, run Dual-Intent Auditing (`git log --merge -p <file>` on both branches) before resolving any merge conflict hunk. Never force-move branch pointers.
3. For branch completion and workspace cleanup, run `bin/finish-branch` (or `git worktree remove .worktrees/task-<id>`). Advance to the next tier once all tasks pass.
