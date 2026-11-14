# GRE Quant Judgment Cheatsheet: ETS Axiomatic Invariants

A direct reasoning aid derived from official ETS specifications (`gre-math-conventions.pdf` and `gre-math-review.pdf`). Use when verifying solutions, evaluating Quantitative Comparison cases, or detecting phrasing traps.

---

## 1. Decision Rules & Core Invariants

- **Negative Factor Invariant**: When a question refers to "factors" or "divisors" without the adjective "positive", **always test negative integers**.  
  *Rule*: If $rs = t$, then $-r$ and $-s$ are valid factors. $-7$ is a factor of $35$; $8$ is a factor of $-40$ (Conventions p. 4).
- **Asymmetric Halfway Rounding**:
  - Positive numbers halfway between options round **up** to the greater integer ($23.5 \to 24$).
  - Negative numbers halfway between options round **down** to the lesser integer ($-36.5 \to -37$) (Conventions p. 4).
- **Positive Difference Invariant**: The phrase "difference between quantity $A$ and quantity $B$" strictly denotes $|A - B| \ge 0$, regardless of presentation order (Conventions p. 17).
- **Real-World Variable Positivity**: In real-life scenarios (e.g., Jane sells $x$ rugs for $y$ profit), all count and monetary variables are strictly positive ($x > 0, y > 0$) unless explicitly noted (Conventions p. 17).
- **Convexity of Unshown Closed Figures**: When a polygon or closed figure is described in text but not shown, it is axiomatically assumed to enclose a **convex region** (no self-intersecting or star-shaped polygons) (Conventions p. 8).
- **Straight Lines Are Straight**: Even though geometric diagrams are **not drawn to scale**, any line shown as straight is guaranteed to be straight ($180^\circ$), and the relative linear order of points along a line is guaranteed true (Conventions p. 9).

---

## 2. Decision Tree: Quantitative Comparison (QC) Execution

```
[Given: Quantity A and Quantity B with variable constraints]
  │
  ├── 1. Can both quantities be simplified symmetrically via valid operations?
  │      ├── Add/Subtract the exact same expression from both sides.
  │      └── Multiply/Divide by a KNOWN POSITIVE value only.
  │          (NEVER multiply/divide by a variable unless its sign is guaranteed > 0).
  │
  ├── 2. Direct Algebraic Invariant established?
  │      ├── Quantity A > Quantity B for all domain values -> Choose (A)
  │      ├── Quantity B > Quantity A for all domain values -> Choose (B)
  │      └── Quantity A == Quantity B for all domain values -> Choose (C)
  │
  └── 3. Uncertainty or Multiple Degrees of Freedom? Run FROZEN Case Testing:
         ├── Case 1: Standard positive integer (e.g., x = 2) -> Record outcome (e.g. A > B)
         ├── Case 2: Boundary / Zero (x = 0, if allowed)
         ├── Case 3: Fractions / Decimals between 0 and 1 (x = 1/2)
         ├── Case 4: Negatives (x = -1, x = -2)
         └── Case 5: Extremes (x = 1000)
             │
             └── As soon as TWO distinct relationship outcomes occur (e.g. Case 1 gives A > B, Case 3 gives A < B):
                 └── STOP IMMEDIATELY. Select (D): Relationship cannot be determined.
```

---

## 3. Trade-Off Matrix: Problem-Solving Modalities

| Modality | When to Use | Advantages | Hazards / Failure Modes |
| :--- | :--- | :--- | :--- |
| **Algebraic Reduction** | When expressions share common terms or polynomials | Produces 100% rigorous proof of relationship | Sign errors when multiplying by unknown variables |
| **FROZEN Case Testing** | When variables are constrained only by inequalities (e.g., $x \neq 1$) | Rapidly disproves false equivalences; fast trigger for (D) | Forgetting negative fractions or testing only positive integers |
| **Backsolving (from choices)** | Discrete numerical MCQs with simple integers | Bypasses complex equation setup | Inefficient if starting from choice (A) when answer is (E) |
| **Visual Estimation (Charts)** | Data Interpretation bar/line/pie graphs | Saves calculation time when choices are widely spaced | Confusing percentage change with absolute difference |

---

## 4. Numerical Thresholds & Axiomatic Defaults

- **Standard Real Domain**: Zero imaginary numbers ($i = \sqrt{-1}$ does not exist on the GRE).
- **Base 10 Representation**: Numbers are standard base 10; commas group thousands ($1,000$).
- **One Billion**: Axiomatically defined as $1,000,000,000 = 10^9$ (NOT $10^{12}$).
- **$\pi$ Approximation**: Ratio of circle circumference to diameter $\approx 3.14$ or $22/7$.
- **Triangle Angle Sum**: Euclidean plane assumption strictly holds: $\sum \text{angles} = 180^\circ$.
- **Polygon Angle Sum**: For an $n$-sided polygon, the sum of interior angles is $(n - 2) \times 180^\circ$.
- **Gross Profit**: Sales revenue minus cost of production/acquisition (Conventions p. 17).

---

## 5. Early Warning Tells & Trap Smells

| Trap Smell | Description | Preventive Antidote |
| :--- | :--- | :--- |
| *"x is an integer"* | Mind assumes $x > 0$. | Explicitly test $x = 0$ and $x = -1$. |
| *"Divisible by d"* | Mind assumes $d$ is positive. | Remember $-d$ also divides the number. |
| *"x / y"* | Mind ignores the zero-denominator check. | Check whether $y = 0$ is excluded by the stem. |
| *"Figure ABCD is shown"* | Eye measures an acute angle as $\approx 60^\circ$. | Treat angle as arbitrary in $(0^\circ, 180^\circ)$ unless marked with a right-angle square. |
| *"Difference in sales"* | Evaluating $A - B$ which is negative. | Take the absolute value $|A - B|$. |
| *"Percentage increase"* | Calculating $\frac{\text{New} - \text{Old}}{\text{New}}$. | Formula is strictly $\frac{\text{New} - \text{Old}}{\text{Old}} \times 100\%$. |
