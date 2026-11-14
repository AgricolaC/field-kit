---
name: tdd
description: "When implementing features or bugfixes test-first with red-green cycles."
---

# Test-Driven Development (TDD)

Write the failing test first. Watch it fail. Write minimal code to pass. Refactor cleanly.

**Core Principle:** If you did not watch the test fail against real code, you have not proven the test can catch the break.

**Precondition Invariant:** Every line of production code requires a prior failing test demonstrating the absence of the capability.
Never retain code written before watching its corresponding test fail against real execution.

---

## The Red-Green-Refactor State Machine

### 1. RED — Write Failing Test
Write one minimal test asserting desired behavior at the public seam.

```typescript
// ✅ Good: Clear name, exercises public interface, asserts observable outcome
test('retries failed operations up to 3 times', async () => {
  let attempts = 0;
  const operation = () => {
    attempts++;
    if (attempts < 3) throw new Error('transient network error');
    return 'success';
  };

  const result = await retryOperation(operation, { maxAttempts: 3 });

  expect(result).toBe('success');
  expect(attempts).toBe(3);
});
```

### 2. Verify RED — Watch It Fail
Run the test runner and verify:
- Test runner exits non-zero.
- Failure message matches the missing feature or bug condition (not a syntax/import error).
- If the test passes immediately, it is tautological. Delete the test and rewrite.

### 3. GREEN — Minimal Implementation
Write the simplest code required to pass the failing test:
- Enforce YAGNI.
- Do NOT add speculative parameters or unsolicited abstractions.

### 4. Verify GREEN — Watch It Pass
Run the full test suite and verify:
- The new test passes.
- All existing regression tests remain green (exit code 0).
- Zero console warnings or unhandled rejections.

### 5. REFACTOR — Clean Up Under Green Bar
Clean up names, eliminate structural duplication, extract helpers, deepen interfaces:
- Keep tests strictly green throughout.
- Do NOT add new behavior or modify contracts during refactoring.

---

## Progressive Disclosure

- [references/test-discipline.md](references/test-discipline.md) — Test resilience invariants, boundary-only mocking, production code hygiene, and the mutation check.
