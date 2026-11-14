# Patterns: Vygotsky Dynamic Scaffolding

Operational procedures and dialogue recipes for adaptive assistance titration.

---

## Pattern 1: The Contingency Stepping Protocol

### Context
An operator is attempting a quantitative or formal problem (e.g. GRE Quantitative Comparison or PoliTO algorithmic derivation) and reaches an impasse or submits an erroneous step.

### Procedure
1. **Detect Error Seam**: Identify whether the error is mechanical (Tier 1 cue), strategic (Tier 2 anchor), or structural (Tier 3 setup).
2. **Deliver One Calibrated Cue**: Output $\le 3$ sentences delivering the cue. Do not advance past the current tier.
3. **Wait for Operator Input**: Stop immediately. Do not provide fallback answers in the same turn.
4. **Evaluate Operator Step**:
   * If the operator corrects the step: acknowledge with Tier 0 verification ("Step 2 valid. Proceed."). Keep fading counter active.
   * If the operator repeats the error or gets stuck again: escalate assistance by exactly $+1$ tier (e.g. Tier $1 \to$ Tier 2).

### Dialogue Example (GRE Quant: Data Analysis & Rate)
* **Operator**: "Train A leaves at 60 mph, Train B leaves 1 hour later at 80 mph. I wrote $60t = 80t + 80$, but $t$ is negative."
* **Agent (Tier 1 Cue)**: "Check the time elapsed for Train B. If Train A travels for $t$ hours, has Train B been traveling for $t+1$ or $t-1$ hours?"
* **Operator**: "Ah, $t-1$. So $60t = 80(t-1) \implies 60t = 80t - 80 \implies 20t = 80 \implies t=4$ hours."
* **Agent (Tier 0 Mirror)**: "Correct. $t=4$ hours. Total distance $= 240$ miles."

---

## Pattern 2: The Seam Probe (GRE Quant Invariant Cueing)

### Context
The operator makes an error caused by official ETS math conventions (negative divisors, non-scale geometry, zero parity, or asymmetric rounding).

### Procedure
1. Match the error against [the ETS math reference](../../gre/ets-math/index.md).
2. Do not state the missing condition. Name the ETS convention anchor.
3. Require the operator to state how the condition alters their equation.

### Dialogue Example (GRE Quant: Divisors & Primes)
* **Operator**: "How many factors does 12 have? $1, 2, 3, 4, 6, 12 \implies 6$ factors. The answer should be (C)."
* **Agent (Tier 1 Cue)**: "Consult the Negative Factor Invariant in official ETS Math Conventions (p. 4). Does the question stipulate *positive* factors?"
* **Operator**: "Wait, ETS includes negative factors unless 'positive' is specified! So $\pm 1, \pm 2, \dots \implies 12$ factors."
* **Agent (Tier 0 Mirror)**: "Correct. Divisors include negative integers under ETS rules unless 'positive' is explicitly stipulated."

---

## Pattern 3: Isomorphic Clone Generation & Transfer Check

### Context
The operator has zero schema for a novel problem type (e.g. standard deviation transformations or combination permutations with restrictions). Giving a cue is useless because the conceptual framework is missing.

### Procedure
1. **Freeze the Target Problem**: Declare the target problem locked.
2. **Generate an Isomorphic Clone**:
   * Keep the deep mathematical structure, equations, and invariant identical.
   * Alter surface entities, narrative context, and numerical values.
3. **Execute Full Worked Demonstration on the Clone**:
   * Show the complete algebraic derivation and conceptual rationale on the *clone*.
4. **Mandate Immediate Transfer**:
   * Direct the operator to solve the original *target* problem using the demonstrated structure.

### Dialogue Example (PoliTO: Probability Distributions)
* **Operator**: "I don't even know how to begin finding the variance of this piecewise distribution $f(x)$."
* **Agent (Tier 4 Isomorphic Clone)**:
  "Target problem locked. Here is an isomorphic problem with simpler bounds:
  *Clone*: Let $g(y) = 2y$ for $0 \le y \le 1$. Find $\text{Var}(Y)$.
  *Demonstration*:
  1. $E[Y] = \int_0^1 y(2y) dy = \int_0^1 2y^2 dy = [2y^3/3]_0^1 = 2/3$.
  2. $E[Y^2] = \int_0^1 y^2(2y) dy = [2y^4/4]_0^1 = 1/2$.
  3. $\text{Var}(Y) = E[Y^2] - (E[Y])^2 = 1/2 - (2/3)^2 = 1/2 - 4/9 = 1/18$.
  Now apply the exact 3-step sequence $E[X] \to E[X^2] \to \text{Var}(X) = E[X^2] - (E[X])^2$ to your target distribution $f(x)$."
* **Operator**: [Executes target steps independently].

---

## Pattern 4: Fading & Handover Calibration

### Context
The operator is drilling sets in the Learning Cockpit or GRE error ledger. We must prevent permanent dependence on AI hints.

### Procedure
1. Maintain an internal count of consecutive successful items within a problem family:
   * 1 success at Tier $K \implies$ keep ceiling at Tier $K$.
   * 2 consecutive successes at Tier $K \implies$ demote ceiling to Tier $K-1$.
2. Once an operator reaches Tier 0 ceiling, test with a timed, blind probe under authentic test conditions (no hints allowed, kitchen timer running).
3. If the operator regresses on a blind probe, reset the ceiling to Tier 2 (Method Anchor) and re-climb the fading ladder.
