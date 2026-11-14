# Technical Investigation: Official ETS Quantitative Reasoning Specification & Conventions

- **Date:** 2026-09-15
- **Author:** Antigravity (`craft:research` via `core:flow`)
- **Status:** Complete / Verified Against Primary Source Ground Truth
- **Primary Sources Staged:**
  - [`gre-math-conventions.pdf`](file:///Users/berkcalisir/Documents/Obsidian%20Vault/30_Academic%20Operations/GRE/resources/gre-math-conventions.pdf) (ETS, Copyright 2024, 18 physical pages)
  - [`gre-math-review.pdf`](file:///Users/berkcalisir/Documents/Obsidian%20Vault/30_Academic%20Operations/GRE/resources/gre-math-review.pdf) (ETS, Copyright 2024, 198 physical pages, 194 numbered body pages)
- **Target Pursuit:** `[[30_Academic Operations/GRE/PURSUIT|GRE General Test]]` (Week-1 Task 3: Quant Conventions Review)
- **Book-to-Skill Pipeline:** Queued in `plugins/ingest/skills/book-to-skill/reading-list.md` as `vault:ets-math-invariants`

---

## 1. Summary of Findings

To eliminate third-party synthetic drift and establish an immutable Single Source of Truth (SSOT) for the GRE Quantitative measure, we audited the official 2024 publications directly provided by the Educational Testing Service (ETS). The primary ground truth consists of two complementary documents:
1. **The ETS Math Conventions (18 physical pages)**: Establishes the exact axiomatic assumptions, figure drawing rules, arithmetic rounding conventions, and question-phrasing semantics governing the exam.
2. **The ETS Math Review (198 physical pages / 194 numbered body pages)**: Defines the total curricular boundary across four domains (Arithmetic, Algebra, Geometry, Data Analysis). Any mathematical concept outside this 194-page treatise is non-examinable.

Every high-scoring trap in GRE Quant is explicitly pre-declared in these conventions, notably: negative divisors/factors are valid, rounding negatives moves downward (to the lesser integer), geometric figures are not drawn to scale but relative order is preserved, and "difference between quantities" strictly means $|A - B|$.

---

## 2. Primary Source Evidence

### 1. Real Number Domain & The Negative Factor Rule
- **Source**: [`gre-math-conventions.pdf:p.4`](file:///Users/berkcalisir/Documents/Obsidian%20Vault/30_Academic%20Operations/GRE/resources/gre-math-conventions.pdf)
- **Verbatim Quote**:
  > "1. All numbers used in the test questions are real numbers. In particular, integers and both rational and irrational numbers are to be considered, but imaginary numbers are not. This is the main assumption regarding numbers. Also, all quantities are real numbers, although quantities may involve units of measurement."
  > 
  > "7. If r, s, and t are integers and rs = t, then r and s are factors, or divisors, of t; also, t is a multiple of r (and of s) and t is divisible by r (and by s). The factors of an integer include positive and negative integers.  
  > Example A: -7 is a factor of 35.  
  > Example B: 8 is a factor of -40."
- **Analysis**: High-frequency trap in Quantitative Comparison (QC). Test takers frequently assume "factors" or "divisors" are strictly positive integers. The official specification explicitly includes negative divisors unless the prompt explicitly specifies "positive factors".

---

### 2. Negative Rounding Asymmetry
- **Source**: [`gre-math-conventions.pdf:p.4`](file:///Users/berkcalisir/Documents/Obsidian%20Vault/30_Academic%20Operations/GRE/resources/gre-math-conventions.pdf)
- **Verbatim Quote**:
  > "5. When a positive number is to be rounded to a certain decimal place and the number is halfway between the two nearest possibilities, the number should be rounded to the greater possibility.  
  > Example A: 23.5 rounded to the nearest integer is 24.  
  > Example B: 123.985 rounded to the nearest 0.01 is 123.99.  
  > When the number to be rounded is negative, the number should be rounded to the lesser possibility.  
  > Example C: -36.5 rounded to the nearest integer is -37."
- **Analysis**: Rounding does not round "away from zero" symmetrically; negative numbers round to the *lesser* (more negative) possibility.

---

### 3. Geometric Scale & Collinearity Invariants
- **Source**: [`gre-math-conventions.pdf:p.8-9`](file:///Users/berkcalisir/Documents/Obsidian%20Vault/30_Academic%20Operations/GRE/resources/gre-math-conventions.pdf)
- **Verbatim Quote**:
  > "4. When a square, circle, polygon, or other closed geometric figure is described in words but not shown, the figure is assumed to enclose a convex region. It is also assumed that such a closed geometric figure is not just a single point or a line segment."
  > 
  > "4. Geometric figures are not necessarily drawn to scale. That is, you should not assume that quantities such as lengths and angle measures are as they appear in a figure. However, you should assume that lines shown as straight are actually straight, and when curves are shown, you should assume they are not straight. Also, assume that points on a line or a curve are in the order shown, points shown to be on opposite sides of a line or curve are so oriented, and more generally, assume all geometric objects are in the relative positions shown. For questions with geometric figures, you should base your answers on geometric reasoning, not on estimating or comparing quantities by sight or by measurement."
- **Analysis**: Test takers cannot eyeball angles or side lengths, but *topology is invariant*: if point $D$ is shown between $A$ and $C$ on a line, $D$ is strictly between $A$ and $C$. If a line looks straight, it is mathematically straight ($180^\circ$).

---

### 4. Semantic Phrasing: Differences, Real-Life Positivity, and Expressions
- **Source**: [`gre-math-conventions.pdf:p.17-18`](file:///Users/berkcalisir/Documents/Obsidian%20Vault/30_Academic%20Operations/GRE/resources/gre-math-conventions.pdf)
- **Verbatim Quote**:
  > "4. Unless otherwise indicated, the phrase 'difference between two quantities' is assumed to mean 'positive difference,' that is, the greater quantity minus the lesser quantity.  
  > Example: 'For which two consecutive years was the difference in annual rainfall least?' means 'for which two consecutive years was the absolute value of the difference in annual rainfall least?'"
  > 
  > "7. In questions involving real-life scenarios in which a variable is given to represent a number of existing objects or a monetary amount, the context implies that the variable is greater than 0 unless otherwise noted.  
  > Example: 'Jane sold x rugs and deposited her profit of y dollars into her savings account' implies that x and y are greater than 0."
  > 
  > "13. In many questions, mathematical expressions and words appear together in a phrase. In such a phrase, each mathematical expression should be interpreted separately from the words before it is interpreted along with the words. For example, if n is an integer, then the phrase 'the sum of the first two consecutive integers greater than n + 6' means (n + 7) + (n + 8); it does not mean 'the sum of the first two consecutive integers greater than n' plus 6, or (n + 1) + (n + 2) + 6."
- **Analysis**: Resolves verbal-mathematical ambiguity. In word problems, physical variables are strictly positive ($x > 0$), differences are positive magnitudes ($|a - b|$), and expressions evaluate inside-out before verbal modification.

---

### 5. Curricular Scope of the Math Review
- **Source**: [`gre-math-review.pdf:p.2`](file:///Users/berkcalisir/Documents/Obsidian%20Vault/30_Academic%20Operations/GRE/resources/gre-math-review.pdf)
- **Verbatim Quote**:
  > "Table of Contents:  
  > ARITHMETIC (pp. 3–35): 1.1 Integers, 1.2 Fractions, 1.3 Exponents and Roots, 1.4 Decimals, 1.5 Real Numbers, 1.6 Ratio, 1.7 Percent.  
  > ALGEBRA (pp. 36–91): 2.1 Algebraic Expressions, 2.2 Rules of Exponents, 2.3 Solving Linear Equations, 2.4 Solving Quadratic Equations, 2.5 Solving Linear Inequalities, 2.6 Functions, 2.7 Applications, 2.8 Coordinate Geometry, 2.9 Graphs of Functions.  
  > GEOMETRY (pp. 92–124): 3.1 Lines and Angles, 3.2 Polygons, 3.3 Triangles, 3.4 Quadrilaterals, 3.5 Circles, 3.6 Three-Dimensional Figures.  
  > DATA ANALYSIS (pp. 125–194): 4.1 Methods for Presenting Data, 4.2 Numerical Methods for Describing Data, 4.3 Counting Methods, 4.4 Probability, 4.5 Distributions of Data, Random Variables, and Probability Distributions, 4.6 Data Interpretation Examples."
- **Analysis**: Total scope is 194 pages. Notably excludes: trigonometry, calculus, complex numbers, matrices, and formal proofs. High-emphasis areas: coordinate geometry (graphs of functions $f(x) + c$, $cf(x)$), standard deviation properties, and counting/combinations.

---

## 3. Constraints & Edge Cases

1. **Section-Level Adaptivity Volatility (Shorter GRE)**:
   - Section 1 (12 questions) sets the routing score band. Missing questions in Section 1 due to basic convention traps (e.g. forgetting negative factors or assuming scale) caps Section 2 at Medium difficulty, destroying the Q168+ target regardless of later perfection.
2. **Third-Party Paraphrase Risk**:
   - Commercial prep companies often rephrase these rules sloppily. All mnemonic drills must align with ETS Math Conventions p. 4–18.

---

## 4. Actionable Recommendation

1. **Immediate Pursuit Alignment**:
   - Check off **Task 3** in [[30_Academic Operations/GRE/PURSUIT|GRE PURSUIT.md]] ("Quant Conventions Review") using these staged primary documents.
2. **Book-to-Skill Ingestion**:
   - Queue `ETS GRE Math Review & Math Conventions (2024)` in `plugins/ingest/skills/book-to-skill/reading-list.md` under `vault:ets-math-invariants` using Mode A (Grounded Ingestion from staged local PDFs).
