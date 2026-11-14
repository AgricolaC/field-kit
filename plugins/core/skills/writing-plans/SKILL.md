---
name: writing-plans
description: "When requirements are settled and work needs a task plan with checkpoints."
---

# Writing Plans

## Overview

Write comprehensive implementation plans that document everything needed for execution: files to touch, interfaces, testing contracts, and verification commands. Provide the plan as bite-sized, test-driven tasks with clear boundaries. DRY. YAGNI. TDD. Frequent commits.

**Context:** If working in an isolated worktree, provision it via `bin/worktree-new <branch-name>` at execution time.

**Save plans to:** `docs/plans/YYYY-MM-DD-<feature-name>.md` (user preferences override this default).

## Scope & File Structure

If the spec covers multiple independent subsystems, decompose into separate plans producing working, testable software on their own.

Map out files to create or modify before defining tasks. Keep files focused with single responsibilities. Group files that change together by domain responsibility, respecting existing codebase conventions.

## Task Granularity

A task is the smallest unit carrying its own test cycle and review gate. Fold setup and scaffolding into the deliverable that requires them. Each task ends with an independently verifiable deliverable following a 5-step TDD cycle:
1. Write failing test
2. Run test to verify failure
3. Implement minimal code
4. Run test to verify pass
5. Commit

## Plan Document Header

Every plan starts with this header:

```markdown
# [Feature Name] Implementation Plan

> **Execution:** Execute tasks directly in-place for small/coupled plans, or dispatch via [`core:swarm-orchestrator`](../swarm-orchestrator/SKILL.md) when multi-task review isolation or parallel worktrees add value (presenting a Sub-Agent Usage Plan for human approval before spawning). Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** [One sentence describing what this builds]
**Architecture:** [2-3 sentences about approach]
**Tech Stack:** [Key technologies/libraries]
**Spec:** [Path to the spec/design doc this plan implements]

## Global Constraints

[Verbatim project-wide requirements from spec: version floors, dependency bounds, naming conventions.]
---
```

## Task Structure

````markdown
### Task N: [Component Name]

- **Write Scope**: `["exact/path/to/file.py", "exact/path/to/existing.py"]`
- **Test Scope**: `["tests/exact/path/to/test.py"]`

**Files:**
- Create: `exact/path/to/file.py`
- Modify: `exact/path/to/existing.py:123-145`
- Test: `tests/exact/path/to/test.py`

**Interfaces:**
- Consumes: [Exact signatures and types required from earlier tasks]
- Produces: [Exact function signatures, parameter/return types, and behavior contracts produced]

- [ ] **Step 1: Write failing test**
  - Specify test case: function called, inputs, and exact assertion behavior (`assert result == expected`).
- [ ] **Step 2: Run test to verify failure**
  - Run: `pytest tests/path/test.py::test_name -v` (verify expected failure mode).
- [ ] **Step 3: Implement minimal code**
  - Implement function satisfying interface signature and contract without premature generalization.
- [ ] **Step 4: Run test to verify pass**
  - Run: `pytest tests/path/test.py::test_name -v` (confirm PASS).
- [ ] **Step 5: Commit**
  - `git add <files> && git commit -m "feat: <task description>"`
````

## Self-Review Checklist

Before finalizing, verify:
1. **Spec coverage:** Every requirement in the spec maps to a concrete task.
2. **No placeholders:** No "TBD", "TODO", "implement later", or vague hand-waving steps.
3. **Interface consistency:** Signatures, types, and module names match across consuming and producing tasks.

## Execution Handoff

After saving the plan:
- Execute tasks directly in-place for small/coupled plans.
- Dispatch via [`core:swarm-orchestrator`](../swarm-orchestrator/SKILL.md) when multi-task review isolation or parallel worktrees add value. **Sub-Agent Approval Gate**: If proposing sub-agent dispatch, present a structured Sub-Agent Usage Plan (roles, scopes, models, deliverables) to the user for explicit approval, modification, or rejection before any subagents are spawned. If rejected, execute all tasks directly in-place.
