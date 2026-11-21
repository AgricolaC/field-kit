---
name: codebase-design
description: Design deep module interfaces, find deepening opportunities, and place seams.
---

# Codebase Design

Design **deep modules** _(John Ousterhout, A Philosophy of Software Design)_: substantial behavior behind a small interface, placed at a clean seam, testable through that interface. Use this language and these principles whenever code is designed, refactored, or audited. The goal is leverage for callers, locality for maintainers, and testability for everyone.

---

## Hard Invariant

> [!CAUTION]
> **Mode 2 Mandatory Mechanical Gate:**
> When auditing an existing codebase for architectural refactoring (Mode 2), you MUST generate the single-file HTML visual report (loads Tailwind CSS and Mermaid.js from CDNs) in `<tmpdir>/architecture-review-<timestamp>.html` (per [`references/HTML-REPORT.md`](references/HTML-REPORT.md)) and record the Deletion Test evaluation for every candidate BEFORE proposing structural refactorings or code mutations. Proposing refactors without the visual report and Deletion Test is strictly prohibited.

---

## Operational Modes

### Mode 1: Design-It-Twice (New Module Interfaces)

Use when designing new module boundaries, greenfield subsystems, or major interface replacements:
1. **Frame the Problem Space & Propose Plan:** Write a clear explanation of caller requirements, constraints, and dependency classifications (see [`DEEPENING.md`](DEEPENING.md)). Propose a **Sub-Agent Exploration Plan** outlining candidate agents, design tensions, and target models.
2. **Human Approval Gate:** Present the plan to the user to modify, approve, or reject. Never spawn subagents without prior confirmation. If rejected, explore candidate designs sequentially within the main agent thread.
3. **Dispatch Parallel Designs (upon approval):** If approved, dispatch parallel exploration subagents (per [`DESIGN-IT-TWICE.md`](DESIGN-IT-TWICE.md)), each optimizing for a distinct design tension:
   - Minimalist: 1–3 entry points, maximal leverage per method.
   - Flexible: Extension points, pluggable behaviors.
   - Caller-Centric: Optimize for the 90% common case, make defaults trivial.
   - Ports & Adapters: Clean isolation of network, storage, or external dependencies.
4. **Compare & Recommend:** Contrast the designs on **depth** (leverage per interface unit), **locality** (where change concentrates), and **seam placement**. Recommend a decisive, opinionated choice or unified hybrid.

---

### Mode 2: Deepening-Audit (Existing Codebases)

Use when surveying existing codebases, reducing technical debt, or identifying structural friction:

#### 1. Scope & Hotspot Analysis
- Do not scan blindly. Walk git history (`git log --oneline -n 100`) to identify high-churn files and modules that repeatedly change together.
- Read `CONTEXT.md` for domain terminology and `docs/adr/` for settled architectural decisions. Focus exploration on active friction areas.

#### 2. Candidate Evaluation & The Deletion Test
Evaluate candidate modules under the **Deletion Test**:
- *If we deleted this module, where would complexity go?*
  - **Vanishes:** The module was an unnecessary pass-through or shallow indirection. Delete or inline it.
  - **Scatters across callers:** The module represents a genuine domain concept, but callers are leaking or handling its state. Deepen the seam!

#### 3. Mandatory HTML Visual Report
Generate a visual report to OS temporary storage (`$TMPDIR` or `/tmp`):
- Path: `<tmpdir>/architecture-review-<timestamp>.html`
- Render as a single-file HTML report per [`references/HTML-REPORT.md`](references/HTML-REPORT.md) (loads Tailwind/Mermaid from CDN when online, or uses inline CSS/SVG when strict offline viewing is required).
- Every candidate card must include:
  - **Files involved**
  - **Problem description** (in terms of shallowness, seam leakage, or lack of locality)
  - **Proposed deepened module and interface**
  - **Side-by-side Before/After diagrams** (Mermaid or visual cards)
  - **Recommendation strength** (`Strong`, `Worth exploring`, `Speculative`)
- Open the report for the operator (`open`, `xdg-open`, or `start`) and output its absolute file URI.
- **Do not propose structural changes in chat until this report exists.**

#### 4. The 5-Step Deepening Recipe
Once the operator selects a candidate from the report:
1. **Apply the Deletion Test:** Prove whether complexity concentrates.
2. **Simplify the Surface Area:** Reduce public methods, collapse configuration parameter bags, and accept dependencies at the seam.
3. **Pull Complexity Inside:** Encapsulate internal caching, error retries, validation, format conversions, and state machines behind the private implementation.
4. **Establish the Test Surface at the Seam:**
   - Callers and tests cross the same seam. Never test private implementation details directly.
   - **Untested Legacy Seams (Michael Feathers):**
     - *Characterization Tests (Pinning Tests):* Pin existing behavior before changing code.
     - *Sprout Method / Sprout Class:* Place new behavior into a tested isolated method/class before calling it from legacy code.
     - *Wrap Method / Wrap Class:* Wrap legacy procedures with pre/post hooks rather than mutating fragile internals.
5. **Replace-Don't-Layer Verification:** Delete legacy pass-through calls and obsolete shallow unit tests. Run full project test verification.

---

## Architecture Glossary

Use these terms strictly and consistently:

- **Module**: Anything with an interface and an implementation (function, class, package, or subsystem). *Avoid:* component, service, unit.
- **Interface**: Everything a caller must know to use the module correctly (types, methods, invariants, ordering, error modes, configuration). *Avoid:* API, signature.
- **Implementation**: The body of code inside the module, hidden behind the interface.
- **Depth**: Leverage at the interface. High depth = significant capability and invariant enforcement behind a small, simple interface. Shallow = interface complexity matches implementation complexity.
- **Seam** *(Michael Feathers)*: The location where a module's interface lives; a place where behavior can be altered without editing the call site.
- **Adapter**: A concrete realization that satisfies an interface at a seam.
- **Leverage**: Capability obtained per unit of interface learned.
- **Locality**: Maintenance advantage where logic, errors, and changes concentrate in one place rather than leaking across callers.

---

## When to Scrap the Architecture

Repeated structural friction indicates a fundamentally flawed foundation. Recognize the signals:
1. **Shallow proliferation:** Interface complexity grows as fast as implementation code.
2. **Seam leakage:** Callers must manage sequencing, locks, or hidden caches to use the module.
3. **Repeated workaround shapes:** Identical conversion shims or type casts appear across multiple call sites.
4. **Type escape hatches:** Pervasive use of `any`, forced casts, or nullable fields that are never null in practice.
5. **Defensive copies and locks:** Introducing synchronization or defensive cloning because ownership boundaries are blurred.

When these signals recur, discard the module interface. Move the seam, reground on domain data structures, and execute **Mode 1: Design-It-Twice**.

---

## References

- [`DESIGN-IT-TWICE.md`](DESIGN-IT-TWICE.md) — Parallel subagent prompt templates and interface comparison heuristics.
- [`DEEPENING.md`](DEEPENING.md) — Dependency classification (In-process, Local-substitutable, Ports & Adapters, True external).
- [`references/HTML-REPORT.md`](references/HTML-REPORT.md) — Visual report HTML scaffold, Tailwind styling, and Mermaid diagram patterns.
- [`references/typescript.md`](references/typescript.md) — TypeScript type-level rigor: discriminated unions, exhaustive matching, and branded domain primitives.
