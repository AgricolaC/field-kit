# Core Engineering Principles

Five enduring heuristics for engineering discipline, distilled from field-kit practice.

---

## 1. Fix Root Causes (`fix-root-causes`)
- **When it applies**: Debugging any defect, test failure, or unexpected behavior.
- **Rule**: Trace every symptom backwards to its root cause before modifying code. Ask why until the underlying invariant violation is exposed.
- **Trap to avoid**: Resist adding null-checks, defensive default assignments, or catch-and-ignore blocks that silence symptoms while leaving corrupted internal state intact.

---

## 2. Test Behavior, Not Implementation (`test-behavior-not-implementation`)
- **When it applies**: Writing unit, integration, or regression tests.
- **Rule**: Assert observable outputs, return values, state transitions, and public contracts at public module seams.
- **Trap to avoid**: Never assert private methods, internal variable states, or call counts on internal helper functions. Tests that mock internals break on legitimate refactorings and fail to prevent real bugs.

---

## 3. Model the Domain (`model-the-domain`)
- **When it applies**: Writing stateful logic, branching workflows, or data models.
- **Rule**: Encode domain invariants into structural types: state machines, tagged unions, branded types, or dispatch registries. Make illegal states unrepresentable.
- **Trap to avoid**: Scattered boolean flags (`isLoading`, `hasError`, `isSuccess`) that can be simultaneously true, and raw strings or unconstrained numbers representing domain concepts.

---

## 4. Boundary Discipline (`boundary-discipline`)
- **When it applies**: Wiring API endpoints, CLI inputs, storage loaders, or network boundaries.
- **Rule**: Parse and validate external, untrusted data strictly at system boundaries. Once validated, transform into strongly-typed internal domain models so internal logic remains pure and unpolluted by defensive validation checks.
- **Trap to avoid**: Passing unparsed `any` or raw JSON payloads deep into business logic layers.

---

## 5. Laziness Protocol (`laziness-protocol`)
- **When it applies**: Refactoring, planning diffs, or reviewing code changes.
- **Rule**: Bias toward deletion and the smallest structural change that completely solves the problem. Delete dead code, inline one-caller wrappers, and refuse speculative generalizations.
- **Trap to avoid**: Building abstract plugin frameworks, premature caching layers, or configurable option bags for hypothetical future requirements (YAGNI).
