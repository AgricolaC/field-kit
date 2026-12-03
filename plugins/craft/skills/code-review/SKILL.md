---
name: code-review
description: "When reviewing code on two axes (standards and spec) against a base commit."
trigger: code-review|two-axis-review|review-diff|pr-review
---


# Two-Axis Code Review Hub

## Overview

The canonical code review hub provides an adversarial, two-stage evaluation of changes between `HEAD` and a pinned baseline ref:

1. **Stage 1 (Spec Compliance)**: Strict implementation fidelity against the originating issue, PRD, or plan without scope creep.
2. **Stage 2 (Code Quality)**: Conformance to repository standards and the 12 Fowler refactoring code smells, evaluated after Stage 1 passes (or via parallel isolated subagents in `core:delegate`, gating merge on Stage 1 first).

Reviewers execute as **isolated parallel subagents** (upon human approval) or directly within the main session. Findings use the Two-Tier Finding Model (`BLOCK` vs `ADVISE`).

---

## The 3-Phase Review Lifecycle

```
Phase 1: DISPATCH   -> Pin commit range, isolate context, propose plan, await human approval
Phase 2: EVALUATE   -> Two-stage review: Pass 1 (Spec Compliance) -> Pass 2 (Code Quality / 12 Fowler smells)
Phase 3: RECEIVE    -> Technical verification, ban performative agreement, prioritized fixes
```

When running sequentially in a single pass, complete **Pass 1 (Spec Compliance)**, verifying every requirement, scenario, and plan deliverable is implemented with no unrequested additions, before evaluating **Pass 2 (Code Quality)** (architecture, naming, diff bloat, and maintainability).

---

## Phase 1: Dispatcher Protocol & Sub-Agent Approval Gate

Before dispatching reviewers, state the **Intent Specification** explicitly: one paragraph defining what the changes are attempting to accomplish, derived from the PRD, issue, or commit history. Reviewers challenge whether the work achieves the intent well, not whether the intent itself was correct.

**Human Approval Gate**: If dispatching an isolated reviewer subagent, present a **Reviewer Sub-Agent Plan** (specifying: target commit range, reviewer prompt template, model) to the user for explicit approval. Subagents must never be spawned without prior confirmation. If the user rejects subagent dispatch, conduct the two-axis review directly within the main agent session.

When invoked via `core:delegate`, its `scripts/review-package` handles commit pinning and diff packaging automatically: skip to Phase 2 once the plan has user approval.

When invoked directly, load [`references/dispatch-manual.md`](references/dispatch-manual.md) for commit range pinning, diff file construction, and context isolation. Then, upon user approval, dispatch the reviewer using the template at [code-reviewer.md](code-reviewer.md).

---

## Phase 2: Evaluation Engine & Two-Axis Rubric

### Stage 1: Specification & Requirements Verification
- **Missing / Partial Requirements**: Items specified in PRD/plan that are absent in code.
- **Scope Creep**: Behavior present in diff that was never requested.
- **Incorrect Implementation**: Code that attempts requirement but violates contract logic.

### Stage 2: Standards & 12 Fowler Code Smells
1. **Mysterious Name**: Variable, function, or type name does not communicate intent $\to$ *Rename to domain term*.
2. **Duplicated Code**: Identical logic structures repeated across hunks $\to$ *Extract common abstraction*.
3. **Feature Envy**: Method inspects another object's internal fields more than its own $\to$ *Move method to data owner*.
4. **Data Clumps**: Recurring groups of primitive parameters travelling together $\to$ *Introduce branded type or record*.
5. **Primitive Obsession**: Raw strings/numbers representing domain concepts $\to$ *Introduce value types*.
6. **Repeated Switches**: Parallel `switch` or `if/else` cascades on identical types $\to$ *Replace with polymorphism or map*.
7. **Shotgun Surgery**: Single logical change requires scattered edits across many files $\to$ *Consolidate into single module*.
8. **Divergent Change**: Single module modified for multiple unrelated reasons $\to$ *Split responsibilities*.
9. **Speculative Generality**: Unused hooks, speculative options, or dead parameters $\to$ *Delete immediately (YAGNI)*.
10. **Message Chains**: Deep property traversals (`a.b().c().d()`) $\to$ *Hide navigation behind cohesive method*.
11. **Middle Man**: Class or wrapper that only forwards calls $\to$ *Inline and call delegate directly*.
12. **Refused Bequest**: Subclass overriding or ignoring inherited contracts $\to$ *Replace inheritance with composition*.
- **Over-Engineering**: Within Stage 2, apply [`references/over-engineering.md`](references/over-engineering.md) to eliminate reinvented stdlib, unneeded dependencies, and speculative abstractions.

### Two-Tier Finding Model
Reviewer subagents categorize objective findings into two tiers:
- **`[BLOCK]`**: Critical defects, security hazards, contract breakage, data loss risks, or missing acceptance criteria. Halts stage progression.
- **`[ADVISE]`**: Heuristic code smells, style improvements, or non-blocking suggestions.

---

## Phase 3: Implementer & Lead Judgment Protocol

When receiving `[BLOCK]` / `[ADVISE]` findings from a reviewer, the lead engineer (possessing full project context, constraints, and timeline) maps each finding into one of four **Lead Judgment triage** buckets before writing code (`[BLOCK]` findings default to `[ACT ON]` unless explicitly dismissed with verified technical evidence):

### Lead Judgment Triage Buckets
- **`[ACT ON]`**: Real defects affecting correctness, security, or maintainability under actual project goals. These block merge.
- **`[CONSIDER]`**: Legitimate points involving tradeoffs where cost/benefit requires user consideration.
- **`[NOTED]`**: Technically valid but low priority given the current phase.
- **`[DISMISSED]`**: Rejected findings (nitpicks, missing context, or premature optimizations) with **mandatory written rationale**.

### Implementation Rules
1. **Technical Evaluation**: Respond to review findings with technical evaluation or code fixes, not conversational filler.
2. **Verify Against Codebase Reality**:
   - Audit whether the reviewer's suggestion is technically sound for this repository or breaks backward compatibility.
   - External/subagent feedback: be skeptical, verify with tests before modifying code.
3. **Enforce YAGNI & Minimal Diffs**:
   - If a reviewer suggests "implementing properly" an uncalled function or feature, check usage. If uncalled $\to$ reject with YAGNI citation under `[DISMISSED]`.
   - Fix the case that happened, not speculative edge cases. Prefer deleting or narrowing code over adding locks, caches, helper wrappers, or options.
   - Run `git diff --shortstat <base>` after each remediation pass. If review fixes grew the diff noticeably, cut unneeded additions before requesting re-review.
   - Cap remediation at 2 rounds per diff (per `core:delegate`); if a finding stays disputed after two replies, present both sides in 2 to 3 lines each and let the user decide.
4. **Handling Unclear Feedback**:
   - If any finding is ambiguous: STOP, do not implement partial fixes. Ask for clarification first.
5. **Implementation Order**:
   - Step 1: Address `[ACT ON]` defects (security, functional correctness, broken contracts).
   - Step 2: Implement simple verified fixes (typos, naming, import cleanup).
   - Step 3: Implement architectural refactorings one-by-one with TDD verification.
   - Step 4: Run full verification suite before concluding.

<!--
# ---------------------------------------------------------------
# VENDORED: Adapted from `t3dotgg/tstack`; re-derive rather than patching blindly.
#   Source:    https://github.com/t3dotgg/tstack
#   Path:      skills/sol-loop/SKILL.md
#   Commit:    11e37a74d0a6868c121cd0910ab2b3bd9873b92a  (2026-11-11)
#   Author:    Theo Browne
#   License:   MIT
#   Adapted:   plugins/craft/skills/code-review/SKILL.md: Phase 3 anti-diff-bloat shortstat check, minimal-fix preference, and 2-reply dispute stop per item
#   Deviation: 18 lines: integrated into Two-Stage Lead Judgment triage with field-kit's existing 2-round diff cap instead of standalone GPT Sol 3-to-5-round loop
#   Also adapted from `obra/superpowers` @ 22f0b463e7a5 (2026-11-03, MIT): Stage 1 Spec Compliance -> Stage 2 Code Quality split.
# ---------------------------------------------------------------
-->

---

## Reference Template
- [Reviewer Subagent Prompt Template](code-reviewer.md)
