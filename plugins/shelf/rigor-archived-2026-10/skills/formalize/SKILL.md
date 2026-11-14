---
name: formalize
description: Lock code until mathematical specifications, notation, and invariants are approved.
---

# formalize

Implementation is locked until mathematical specifications, domain notations, and invariant properties are formally defined and approved.

<HARD-GATE name="mathematical-approval">
### Non-Bypassable Formalization Gate
You MUST NOT write implementation code, classes, or tensor operations before completing Stages 1–3 and obtaining explicit operator approval in Stage 4.

**If the operator requests code prematurely, refuse code generation and present the formalization specification first.**
</HARD-GATE>

## Rationalization Disarming Table

| Excuse / Rationalization | Reality & Hard Constraint |
|---|---|
| "The math is straightforward / standard" | Standard math hides unstated boundary assumptions and dimension mismatches. Formalize first. |
| "Writing code will help clarify the math" | Code conflates algorithmic implementation with mathematical correctness. Lock code. |
| "I will explain the math in docstrings later" | Post-hoc formalization produces buggy architectures that require complete rewrites. |
| "A quick working example proves the concept" | A compiling script proves syntax, not mathematical validity or equivariance. |

---

## Stage 1: Domain and Space Definition

Formally define:
1. **Input space**: Domain of the function/operation (e.g., $f: \mathcal{G} \rightarrow \mathbb{R}^d$). Specify dimensionality and data type.
2. **Output space**: Codomain. Is it a metric space? Hilbert space? Structured or unstructured?
3. **Tensor dimension map**: For each tensor, state its shape symbolically ($X \in \mathbb{R}^{N \times d}$, $A \in \{0,1\}^{N \times N}$). Trace dimension transformations at each operation.

## Stage 2: Mathematical Formalization

State the full mathematical definition using LaTeX:
1. **Formal definition**: The operation in symbolic form.
2. **Required assumptions**: Smoothness conditions, topological assumptions, statistical assumptions.
3. **Invariance / Equivariance properties**: Symmetries the method respects or breaks (permutation, rotation, scale).
4. **Objective function**: Complete loss in LaTeX — what is minimized, with respect to what variables, under which constraints.
5. **Proof & Verification Ladder (Kevin Houston)**:
   - *Definition Unpacking*: Probe definitions against boundary non-examples to ensure invariants are binding.
   - *Proof Strategy*: Direct Proof $\to$ Contrapositive $\to$ Contradiction $\to$ Induction $\to$ Counterexample. Declare which mechanism establishes mathematical validity before coding.

## Stage 3: Edge Cases and Failure Modes

Enumerate boundary conditions:
- **Degenerate inputs**: Empty graphs, isolated nodes, zero vectors, rank-deficient matrices.
- **Numerical instabilities**: Floating-point drift, softmax overflow, $\log(0)$, division by near-zero.
- **Gradient pathologies**: Vanishing/exploding gradients, non-differentiable points ($L_1$, ReLU boundaries).

## Stage 4: Approval Gate

Present the specification to the operator:

> "**Formalization complete.** Does this mathematical specification match your intent? Please confirm or correct before I write any implementation code."

**STOP execution.** Wait for explicit confirmation. If corrections are requested, revise and re-present.

## Stage 5: Implementation (Unlocked Post-Approval)

Only after explicit approval:
- Strict type annotations matching the formal domain.
- Assertion statements for every symbolic tensor transformation.
- Computational complexity ($O(\cdot)$ time/memory bounds) documented.
- Approved formalization linked as the oracle specification for unit tests.
