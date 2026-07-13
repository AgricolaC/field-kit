---
name: axiom-formalize
description: Use BEFORE writing any implementation code when a new algorithm, loss function, model architecture, graph transformation, or mathematical operation is introduced — even casually. Trigger when the user says "implement X", "can you code Y", "how does Z work" for any non-trivial ML/math concept. This skill locks implementation until the math is fully specified and the user has explicitly approved it. Never skip this skill to "just show a quick example" — there are no quick examples in rigorous research.
---

# axiom-formalize — Math-Before-Code Gate

Implementation is LOCKED until the user explicitly approves the formalization. Never write implementation code before completing all stages below.

## Stage 1: Domain and Space Definition

Formally define:
1. **Input space**: Domain of the function/operation (e.g., $f: \mathcal{G} \rightarrow \mathbb{R}^d$). Specify dimensionality and data type.
2. **Output space**: Codomain. Is it a metric space? Hilbert space? Structured or unstructured?
3. **Tensor dimension map**: For each tensor, state its shape symbolically ($X \in \mathbb{R}^{N \times d}$, $A \in \{0,1\}^{N \times N}$). Trace how dimensions transform at each operation.

## Stage 2: Mathematical Formalization

State the full mathematical definition using LaTeX:
1. **Formal definition**: The operation in symbolic form
2. **Required assumptions**: Smoothness conditions, topological assumptions, statistical assumptions
3. **Invariance/equivariance properties**: What symmetries does the method respect or break?
4. **Objective function** (if applicable): Full loss in LaTeX — what is minimized, with respect to what, and any constraints

## Stage 3: Edge Cases and Failure Modes

Enumerate explicitly:
- **Degenerate inputs**: What breaks? (empty graphs, zero vectors, disconnected components)
- **Numerical instabilities**: Where does floating point drift occur? (softmax overflow, log(0), division by near-zero)
- **Gradient pathology**: Where might gradients vanish or explode? Is the operation differentiable everywhere?

## Stage 4: Approval Gate

After completing Stages 1–3, explicitly state:

> "**Formalization complete.** Does this mathematical specification match your intent? Please confirm or correct before I write any implementation code."

Do not proceed to code until the user responds affirmatively. If they correct something, revise and re-present.

## Stage 5: Implementation (Unlocked After Approval)

Only after explicit approval:
- Full type hints and docstrings
- Assert statements for every tensor shape transition
- Complexity and memory notes
- Reference the approved formalization as the oracle for any downstream tests

## Anti-Patterns

| Temptation | Why It's Dangerous |
|---|---|
| "Let me show a quick working example first" | Conflates "compiles" with "correct" |
| "The math is straightforward, so..." | Straightforward math has the most unverified assumptions |
| Skipping edge cases | Silent failures live there |
| Informal dimension notation | Ambiguity compounds across layers |
