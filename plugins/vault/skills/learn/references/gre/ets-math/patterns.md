# Patterns & Verification Procedures: ETS Math Invariants

Concrete algorithms and problem-solving techniques derived from the official ETS GRE specifications.

---

## 1. FROZEN Case Testing for Quantitative Comparison

- **Trigger**: A Quantitative Comparison problem containing one or more variables constrained only by general inequalities (e.g., $x > -2$, $xy > 0$, or $x \neq y$).
- **Mechanics / Procedure**:
  1. **$F$ractions ($0 < |x| < 1$)**: Test $x = 1/2$ and $x = -1/2$. (Crucial for powers: $(1/2)^2 = 1/4 < 1/2$, reversing standard integer scaling).
  2. **$R$epeated values**: In multi-variable problems ($x, y$), test $x = y$ unless explicitly forbidden by "$x \neq y$".
  3. **$O$ne & Negative One**: Test $x = 1$ and $x = -1$ (the unit boundaries where powers cycle or stay constant).
  4. **$Z$ero**: Test $x = 0$ (the multiplication annihilator and sign boundary).
  5. **$E$xtremes**: Test a large value like $x = 100$ or $x = 1000$ to check asymptotic divergence.
  6. **$N$egatives**: Test $x = -2$ to detect sign flips under odd powers or inequalities.
  7. **Early Termination Invariant**: As soon as any two test cases produce conflicting comparisons (e.g. Case 1 yields $A > B$, Case 2 yields $A = B$), immediately output **(D)** and terminate.
- **Trade-offs**: Fast, empirical disproof; cannot prove equivalence if only finite cases pass (use algebraic reduction to confirm A, B, or C).
- **Failure Modes**: Testing only $\{1, 2, 3\}$; failing to test negative fractions like $-1/2$.

---

## 2. Symmetrical QC Reduction (Algebraic Balancing)

- **Trigger**: Both Quantity A and Quantity B contain algebraic expressions or large shared arithmetic factors.
- **Mechanics / Procedure**:
  1. Set up the comparison as $A \stackrel{?}{\longleftrightarrow} B$.
  2. **Permissible Operations** (Preserve the unknown relational sign):
     - Add or subtract the exact same value/expression from both sides.
     - Multiply or divide both sides by a known, strictly positive constant ($c > 0$).
  3. **Prohibited Operations**:
     - Squaring both sides (unless both sides are guaranteed non-negative).
     - Multiplying or dividing by a variable of unknown sign (reverses inequality if negative).
  4. Continue reducing until one quantity is $0$ or a constant, and the other is a simple expression with known sign.
- **Trade-offs**: Yields mathematical certainty without guessing.
- **Failure Modes**: Multiplying across by $x$ when $x$ could be negative, causing an undetected sign inversion.

---

## 3. Inside-Out Semantic Parsing for Word Problems

- **Trigger**: Word problems combining mathematical operations with restrictive English phrases (e.g., "the sum of the first two consecutive integers greater than $n + 6$").
- **Mechanics / Procedure**:
  1. **Isolate the Base Expression**: Identify any mathematical expression embedded in the clause ($n + 6$). Evaluate this expression first (Conventions p. 18).
  2. **Apply Positional Succession**: Identify the requested items relative to the base:
     - The first integer greater than $n + 6$ is $(n + 6) + 1 = n + 7$.
     - The second integer greater than $n + 6$ is $(n + 6) + 2 = n + 8$.
  3. **Execute Outer Operation**: Apply the primary operator ("the sum of"):
     $$(n + 7) + (n + 8) = 2n + 15$$
  4. **Sanity Check**: Compare against the incorrect outside-in interpretation (e.g., $(n + 1) + (n + 2) + 6 = 2n + 9$).
- **Trade-offs**: Eliminates syntax ambiguity in complex word problems.

---

## 4. Non-Scale Topological Geometry Verification

- **Trigger**: A geometry problem presenting an unmeasured or generic polygon/line diagram.
- **Mechanics / Procedure**:
  1. **Classify Invariants vs. Metrical Illusions**:
     - *Valid Invariants*: Straight lines are $180^\circ$; points shown as collinear are on the same line; relative left-to-right or order-along-line is true; closed figures enclose convex areas.
     - *Invalid Assumptions*: Angle magnitude (acute vs. obtuse); segment equality; perpendicularity (unless marked with a right-angle box $\llcorner$).
  2. **Perturbation Test**: Mentally deform the figure while preserving the valid invariants.
     - Example: If triangle $ABC$ has point $D$ on $AC$, slide $D$ arbitrarily close to $A$ or arbitrarily close to $C$. Does the relationship hold under extreme deformation?
  3. If deformation alters the relationship between quantities, the answer is **(D)**.
- **Trade-offs**: Prevents visual bias from test illustrations.
- **Failure Modes**: Believing an angle is $90^\circ$ because it looks perpendicular on screen.

---

## 5. Statistical Shift & Invariance Mechanics

- **Trigger**: Questions asking for the mean, median, standard deviation, or range after modifying all data points in a list.
- **Mechanics / Procedure**:
  - Given data set $X = \{x_1, x_2, \dots, x_n\}$ with mean $\mu$, median $M$, range $R$, and standard deviation $\sigma$:
  1. **Constant Addition / Subtraction ($x_i' = x_i + c$)**:
     - $\mu' = \mu + c$
     - $M' = M + c$
     - $R' = R$ (Range is unchanged!)
     - $\sigma' = \sigma$ (Standard deviation is strictly invariant!)
  2. **Constant Multiplication ($x_i' = k \cdot x_i$ with $k > 0$)**:
     - $\mu' = k \mu$
     - $M' = k M$
     - $R' = k R$
     - $\sigma' = k \sigma$
- **Trade-offs**: Instant mental answers without recalculating sums of squares.

---

## 6. The Pólya-Mahajan Zero-Defect Execution Protocol

- **Trigger**: Facing an unfamiliar Quant problem under timed pressure (1:45 limit), or verifying an answer before confirming.
- **Mechanics / Procedure (George Pólya, *How to Solve It* & Sanjoy Mahajan, *Street-Fighting Mathematics*)**:
  1. **Understand (Pólya)**: Deconstruct into Unknowns, Given Data, and Conditions. State the exact target quantity in 5 words or fewer.
  2. **Sanity Bound (Mahajan)**: Before calculating, establish an order-of-magnitude estimate or dimensional limit (e.g. combined rate must be faster than the fastest single worker; area must scale with the square of linear dimension).
  3. **Devise & Execute**: Select either algebraic reduction, geometric perturbation, or FROZEN case testing. Never combine unverified intermediate steps.
  4. **Look Back (Zero-Defect Check)**:
     - *Extreme Cases (Mahajan)*: Check behavior at boundaries ($x \to 0$, $x \to 1$, $x \to \infty$, sign flips).
     - *Constraint Check*: Check parity (even/odd), integer divisibility, and domain restrictions ($x \neq 0$, integer vs real).
     - *Stem Verification*: Reread the exact final clause: did it ask for $x$, $2x$, $x/y$, or percentage *increase* vs percentage *of*?
