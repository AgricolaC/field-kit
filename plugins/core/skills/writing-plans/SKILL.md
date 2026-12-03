---
name: writing-plans
description: "When requirements are settled and work needs a task plan with checkpoints."
---

# Writing Plans

Write an implementation plan that someone with no memory of this conversation can execute: you after a context reset, another session, or a worker. Name every file, interface and command. Small tasks, each with its own proof. Commit often.

**Save plans to:** `docs/plans/YYYY-MM-DD-<feature-name>.md` (user preferences override this). The file name without `.md` is the plan's slug.

## Scope and file structure

If the spec covers several independent subsystems, write one plan per subsystem, each producing working, testable software on its own.

Map the files to create or modify before defining tasks. Keep files focused on one responsibility, grouped by what changes together, following the codebase's conventions.

## Task granularity

A task is the smallest unit with its own proof and its own review. Fold setup into the task that needs it. Every task ends with a **Done** command: one command whose output shows the task is finished. A worker pastes that output; the coordinator reruns it.

Slice tasks vertically: each cuts a narrow but complete path through every layer it touches (schema, API, UI, tests) and can be verified on its own. Do any prefactoring first, as its own task. Name the tasks each one is blocked by; a task with no blockers can start at once, and the open, unblocked tasks are the frontier.

A wide refactor is the exception: one mechanical change, such as a rename or a retyped shared symbol, that breaks call sites across the codebase at once, so no vertical slice lands green. Sequence it as expand-contract. Expand: add the new form beside the old so nothing breaks. Migrate: move call sites in batches sized by blast radius (per package or directory), each batch its own task blocked by the expand. Contract: delete the old form in a task blocked by every batch. If even the batches cannot stay green alone, put them on one integration branch and end with an integrate-and-verify task that all of them block; only that task promises green.

Code tasks follow the test-first cycle: write the failing test, run it and see the expected failure, implement the minimum, run it and see it pass, commit. Research, ingestion and documentation tasks skip the cycle and keep the Done command, for example a script that validates the output files.

## Plan header

```markdown
# [Feature Name] Implementation Plan

> **Execution:** in place for small or tightly coupled plans; through `core:delegate` when separate review or parallel workers help. Coordinator owns tri-state checkboxes (`- [ ]` pending, `- [~]` in progress, `- [x]` done).

**Goal:** [one sentence]
**Architecture:** [two or three sentences]
**Tech stack:** [key technologies]
**Spec:** [path to the spec this plan implements]

## Global constraints

[Project-wide requirements copied from the spec: version floors, dependency bounds, naming rules.]
```

## Task structure

````markdown
### Task N: [Component Name]

- **Write scope**: `["exact/path/to/file.py", "exact/path/to/existing.py"]`
- **Role**: `impl` <!-- optional; set to coordinator if coordinator-owned -->
- **Blocked by**: `[1]` <!-- optional; omit or [] if unblocked -->
- **Done**: `pytest tests/path/test_file.py -q`

**Files:**
- Create: `exact/path/to/file.py`
- Modify: `exact/path/to/existing.py:123-145`
- Test: `tests/path/test_file.py`

**Interfaces:**
- Consumes: [exact signatures and types from earlier tasks]
- Produces: [exact signatures, types and behavior this task provides]

- [ ] **Step 1: Write the failing test.** Function called, inputs, exact assertion.
- [ ] **Step 2: Run it and see it fail.** `pytest tests/path/test_file.py::test_name -v`, with the expected failure.
- [ ] **Step 3: Implement the minimum** that satisfies the interface.
- [ ] **Step 4: Run it and see it pass.**
- [ ] **Step 5: Commit.** `git add <files> && git commit -m "feat: <task>" --trailer "Plan: <slug>" --trailer "Task: <N>"` (add `--trailer "Phase: <P>"` if phased; `fk-run bin fk-revert --plan <slug> [--task N]` reverts by trailer).
````

## Delegation block

When the plan will be delegated, end it with the team, as one fenced block opened with ```` ```json plan ````. `core:delegate` explains the fields; its `scripts/plan-file` turns the block into what the sub-agent gate reads.

```json
{"goal": "one sentence", "budget": {"spawns": 4}, "roles": [
  {"name": "impl", "agent": "implementer", "model": "<model>", "effort": "high",
   "write_scope": ["src/parser/"], "skills": ["craft:tdd"], "deliverable": "Tasks 1-3: diffs and Done output"},
  {"name": "review", "agent": "reviewer", "model": "<another model>", "max": 3,
   "write_scope": [], "deliverable": "findings per task diff"}]}
```

Each role's write scope is the union of its tasks' write scopes, and no two roles may overlap. Optionally include `"must_haves": {"artifacts": ["..."], "key_links": [{"from": "...", "to": "...", "pattern": "..."}]}` in the `json plan` block so `plan-file --close` verifies artifact existence, non-stub substance, and wiring.

## Self-review

Before finishing, check:
1. **Spec coverage.** Every requirement maps to a task.
2. **No placeholders.** No "TBD", "TODO", "implement later", or remaining `[NEEDS CLARIFICATION]` markers.
3. **Interface consistency.** Signatures, types and names match between the task that produces them and the tasks that use them.
4. **Every task has a Done command** that a stranger could run.

## Opt-in delta specs

In repositories that opt in with `docs/specs/domains/<domain>.md` (`### Requirement:` and `#### Scenario:` blocks), place proposed spec changes under `docs/specs/changes/<slug>/<domain>.md` using `## ADDED`, `## MODIFIED`, `## REMOVED`, or `## RENAMED` `Requirements`. `plan-file` automatically runs `fk-run core skills/writing-plans/scripts/delta-spec validate <slug>` on write and `delta-spec archive <slug>` on `--close`.

<!-- VENDORED: Adapted from `gemini-cli-extensions/conductor` @ 6e8f9a860bcd (2026-09-01, Apache-2.0) and `Fission-AI/OpenSpec` @ 7413e4142d8e (2026-12-03, MIT). -->
