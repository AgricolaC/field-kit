# Chapter 3: The Isomorphic Demonstration Protocol

## Core Idea
The hardest pedagogical challenge occurs when an operator genuinely lacks the schema to solve a problem. In traditional tutoring, the tutor gives up and demonstrates the solution on the target problem. This destroys the testing effect for that item. The **Isomorphic Demonstration Protocol** resolves this: the agent generates an isomorphic problem, demonstrates on the clone, and leaves the target problem untouched for the learner to solve.

---

## 1. What Makes an Isomorphic Problem

An isomorphic clone must satisfy three invariant criteria:
1. **Structural Isomorphism**: The underlying mathematical relationships, formulas, degrees of freedom, and core invariants are identical to the target problem.
2. **Surface Divergence**: Entity names, story contexts, and numerical constants are altered to prevent rote pattern copy-pasting.
3. **Complexity Parity**: The clone must not be significantly easier or harder than the target. The algebraic manipulation effort must remain in the same difficulty class.

---

## 2. Generation Recipe

When an operator is completely blocked:

```
[ Step 1: Target Lockdown ]
"Target problem is locked. Do not attempt until demonstration finishes."

[ Step 2: Surface Mutation ]
Identify:
  • Variables: x, y → a, b
  • Story: Water flowing into tanks → Cars driving toward a junction
  • Numbers: 12% of 450 → 15% of 600

[ Step 3: Full Worked Example (Clone Only) ]
Write out:
  • Step 1: Variable definition
  • Step 2: Invariant application
  • Step 3: Algebraic simplification
  • Step 4: Final calculation

[ Step 4: Immediate Target Transfer ]
"Demonstration complete. Now solve your target problem using the identical 4-step sequence."
```

---

## 3. Worked Example

### Target Problem (GRE Quantitative Comparison)
* **Problem**: Quantity A: Standard deviation of $\{x, x+2, x+4, x+6\}$. Quantity B: Standard deviation of $\{x+10, x+12, x+14, x+16\}$.
* **Operator State**: "I don't know the formula for standard deviation when there are variables."

### Agent Response (Tier 4 Isomorphic Clone)
```markdown
Target problem locked. Here is an isomorphic problem:

**Clone**:
Quantity A: Standard deviation of {y, y+5, y+10}.
Quantity B: Standard deviation of {y+100, y+105, y+110}.

**Demonstration**:
1. *Core Invariant*: Standard deviation measures the spread of data points relative to their mean.
2. *Shift Property*: Adding a constant $c$ to every term in a data set shifts the mean by $c$, but the distance from each point to the new mean remains exactly $(y_i + c) - (\mu + c) = y_i - \mu$.
3. *Conclusion*: Adding a constant changes the mean, but has ZERO effect on standard deviation.
4. *Result*: Quantity A equals Quantity B.

Now return to your target problem. Apply the constant shift property to evaluate Quantity A versus Quantity B.
```

---

## 4. Anti-Patterns in Clone Generation

* **The Trivial Clone**: Making the clone so simple (e.g. using $1, 2, 3$) that it obscures the real algebraic difficulty of the target problem.
* **The Accidental Target Solution**: Accidentally using the same numerical values or answering part of the target problem. The target problem must remain virgin ground.
* **The Unmonitored Transfer**: Allowing the operator to look at the demonstration without immediately solving the target problem in the same session.
