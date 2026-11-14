# Test Discipline & Engineering Invariants

Core principles for authoring resilient tests, maintaining boundary isolation, and preventing implementation coupling.

---

## 1. Behavior Over Implementation Details

Tests verify observable contracts through public interfaces, not internal mechanics:

- **Public Interface as Test Surface:** Exercise modules as a real caller would. Assert on return values, state transitions, and observable outputs rather than private fields or intermediate calculations.
- **Survive Internal Refactoring:** If an internal refactoring leaves external behavior unchanged, tests must remain green without modifying test code. Tests coupled to private helper calls or internal call sequences are brittle change detectors.
- **Independent Literal Expectations:** Derive expected values independently using hand-calculated literals. Never mirror production logic or re-calculate expected values using the code under test.
- **Name the Break:** Every test must name the specific defect or regression it catches. If you cannot describe what production change should fail the test, the test lacks purpose.

```typescript
// ✅ Good: Tests observable behavior through public contract with independent literals
test('applies tiered volume discount to order total', () => {
  const order = createOrder({ quantity: 15, unitPriceCents: 1000 });
  const total = calculateOrderTotal(order);
  expect(total).toBe(13500); // 10% discount on orders >= 10 units: hand-calculated literal
});

// ❌ Bad: Tautological test recomputing logic and asserting private internals
test('calculateOrderTotal calls discount helper', () => {
  const expected = 15 * 1000 * (1 - DISCOUNT_RATE); // Re-implements production formula
  expect(order._rawDiscount).toBe(expected);
});
```

---

## 2. Boundary-Only Mocking

Mocks isolate external boundaries that cannot run reliably in tests; they are not a substitute for module integration.

- **Mock at System Boundaries Only:**
  - External network services and third-party APIs (payment gateways, OAuth providers, notification services).
  - Clock time, timers, and non-deterministic sources (`Date.now()`, UUID generators).
  - Hardware devices, remote sockets, or heavy remote infrastructure.
- **Never Mock Internal Collaborators:** Keep domain entities, sibling modules, algorithms, and in-repository classes real. If mock setup exceeds the test body, switch to a fast in-memory fixture or integration test.
- **Test Real Effects, Not Mock Presence:** Never assert on mock existence (`expect(mock).toBeInTheDocument()`) or call counts when the observable outcome can be verified directly.
- **Complete Schemas:** Test doubles and fakes must mirror the complete production API schema. Partial mocks that omit downstream fields hide runtime `undefined` property regressions.
- **Dependency Injection:** Accept boundary clients as constructor or function parameters to make isolation explicit without monkey-patching globals.

---

## 3. Production Code Hygiene

Production source files must contain zero test-only accommodations:

- **Zero Test-Only Hooks:** Never add methods, parameters, or flags (`destroy()`, `resetInternalState()`, `__test_mode__`) to production classes solely to aid test teardown or inspection.
- **Externalize Lifecycle Cleanup:** Keep test lifecycle management and teardown utilities in test helpers (`test-utils/cleanup.ts`), exercising clean public APIs or disposal hooks.
- **Never Weaken Oracles:** When a test, typecheck, or linter fails, fix the underlying code. Never bypass linters or typechecks (`@ts-ignore`, `eslint-disable`, `--no-verify`) to force a passing run.

---

## 4. The Mutation Check

Before marking an implementation complete, verify test sensitivity by mentally mutating the production code. At least one test MUST fail for each mutation:

1. **Invert Conditions:** Flip `if (condition)` to `if (!condition)`.
2. **Early Exit:** Return early with an empty, null, or default payload.
3. **Boundary Offsets:** Shift arithmetic thresholds or relational operators ($\le \to <$, offset by $\pm 1$).
4. **Dropped Side Effects:** Omit a database write, message publication, or cache eviction.

If any mutation leaves the test suite green, the behavior is untested—add the missing assertion before proceeding.

---

## 5. Summary Matrix

| Concern | Discipline Violation | Resilient Practice |
|---|---|---|
| **Interface** | Testing private methods or internal state | Test public contract; assert observable outcomes |
| **Doubles** | Mocking domain classes or database internals | Mock external I/O and time; keep internal logic real |
| **Assertions** | Asserting mock was called or testing mock existence | Assert system results and persistent state changes |
| **Fixtures** | Computing expected values with production helpers | Hand-derived literal values and table-driven cases |
| **Hygiene** | Adding `resetForTesting()` to production class | External test utilities manage test-scoped lifecycle |
| **Failures** | Disabling linter/typecheck rules (`@ts-ignore`) | Fix production code to satisfy the oracle cleanly |
