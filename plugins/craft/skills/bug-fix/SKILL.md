---
name: bug-fix
description: "Reproduce, root-cause, and fix reported defects with test verification."
---

# Bug Fix

Reproduce, trace, and repair software defects. Every line of code changed must trace directly to observed runtime evidence.

---

## Redaction Discipline

This skill has you show commands, outputs, and captured artifacts. **Redact every secret first**: write `<REDACTED>` in its place. Build loops against env vars, so credentials stay in the environment rather than in what you show. Captured artifacts carry auth headers: quote only the lines that carry the signal. If redacted output is insufficient to diagnose the defect, stop and request clarification.

---

## Operating Protocol

### 1. Reproduce on the Real Surface
Reproduce the defect yourself before modifying any code:
- Drive the reproduction via a test script, CLI command, or automated browser test.
- If the bug cannot be reproduced directly, synthesize the edge-case inputs, tighten conditions, or add temporary instrumentation until it reproduces deterministically.
- Hand off to the human only if the defect requires physical hardware or external credentials you cannot access. A bug you cannot reproduce is a bug you cannot prove fixed.

#### Diagnostic Escalation
When a bug resists immediate deterministic reproduction or exhibits flaky, multi-component, or deep-stack symptoms, escalate immediately to the deep diagnostic playbooks:
- **Flaky timing or race conditions:** Consult [`references/condition-based-waiting.md`](references/condition-based-waiting.md) to replace arbitrary sleeps and timeouts with deterministic condition polling.
- **Deep call-stack origins:** Consult [`references/root-cause-tracing.md`](references/root-cause-tracing.md) to trace backward through the call chain to the original trigger rather than patching at the symptom point.
- **Test pollution & leaky suite state:** Run `scripts/find-polluter.sh <pollution_target> <test_pattern>` to isolate the test creating lingering state via automated bisection.
- **Multi-layer data leaks:** Consult [`references/defense-in-depth.md`](references/defense-in-depth.md) to structure validation across entry points, business logic, and environment guards.

### 2. Trace the Root Cause
Do not guess or apply speculative defensive checks:
- Trace the failure path backwards using why-chains until the true root cause is isolated.
- Inspect logs, variable bindings, and stack traces. Add targeted debug logging if necessary.
- Resist adding null-checks or swallow-catch blocks that merely silence symptoms without addressing why the invalid state existed ([`fix-root-causes`](../../references/principles.md#1-fix-root-causes-fix-root-causes)).

### 3. Write the Failing Test First
- Author an automated regression test that reproduces the defect and fails under the current implementation.
- Confirm the test fails for the expected reason ([`craft:tdd`](../tdd/SKILL.md), [`test-behavior-not-implementation`](../../references/principles.md#2-test-behavior-not-implementation-test-behavior-not-implementation)).

### 4. Implement the Minimal Fix
- Apply the smallest structural change that corrects the root cause ([`laziness-protocol`](../../references/principles.md#5-laziness-protocol-laziness-protocol)).
- Eliminate invalid states at boundaries so internal logic remains pure ([`boundary-discipline`](../../references/principles.md#4-boundary-discipline-boundary-discipline)).
- Apply defense-in-depth ([`references/defense-in-depth.md`](references/defense-in-depth.md)) so invalid states are structurally impossible across boundaries.
- Avoid bundling unrelated stylistic cleanups or opportunistic refactorings into the bug fix diff.
- **Architectural Stop Gate:** If 3 or more fix attempts fail, **STOP**. Count the failed attempts. Do NOT attempt Fix #4. Three failed attempts indicates an architectural or shared-state problem, not a simple bug. Question the fundamentals and discuss with your partner before attempting more fixes.

### 5. Verify the Resolution
- Re-run the reproduction test: verify that it now passes cleanly.
- Run the full test suite to guarantee zero regression across unrelated modules ([`core:verification-before-completion`](../../../core/skills/verification-before-completion/SKILL.md)).

### 6. Review & Document
Run [`craft:code-review`](../code-review/SKILL.md) across the diff. Record in the commit message or PR:
1. Observed symptom and reproduction command.
2. Root cause mechanism.
3. Fix explanation and verification proof ([`opening-a-pr.md`](../../references/opening-a-pr.md)).
