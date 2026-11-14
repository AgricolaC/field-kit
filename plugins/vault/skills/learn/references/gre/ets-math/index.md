---
kind: reference
description: "Axiomatic mathematical specifications, definitions, and trap invariants from official ETS GRE Math Review & Mathematical Conventions (2024). Use when solving, auditing, or verifying GRE Quantitative Reasoning problems to eliminate third-party synthetic drift. Explicit-only; invoke with /ets-math-invariants <topic>."
provenance:
  mode: grounded-extraction
  source: "/Users/berkcalisir/Documents/Obsidian Vault/30_Academic Operations/GRE/resources/gre-math-conventions.pdf, gre-math-review.pdf"
  grounded: true
---

<!--
Derived from official ETS GRE Mathematical Conventions (18p, 2024) and GRE Math Review (198p, 2024)
Active in field-kit under plugins/vault/skills/learn/references/gre/ets-math/, explicit-only; backs the GRE Quant Sprint in 00_Life_Atlas.md.
-->

# ETS GRE Math Review & Conventions (2024)
**Author**: Educational Testing Service (ETS) | **Mode**: Grounded Extraction | **Status**: Active (explicit-only)

## Fast Decision Router

| When facing... | Consult | Key Rule / Invariant |
|---|---|---|
| Quantitative Comparison traps & case testing | [cheatsheet.md](cheatsheet.md) | Factors include negative integers; asymmetric negative rounding |
| Ambiguous wording in word problems | [cheatsheet.md](cheatsheet.md) | Real-life variables are $>0$; "difference" means $\|A - B\|$ |
| Geometric figures & scale estimation | [cheatsheet.md](cheatsheet.md) | Figures not to scale; collinearity & relative order are invariant |
| Algebraic expressions & function shifts | [patterns.md](patterns.md) | $cf(x)$ vs $f(x)+c$ transformations; inside-out parsing |
| Permutations, combinations & counting | [patterns.md](patterns.md) | Multiplication principle, disjoint union, combination formula |
| Official definitions & mathematical scope | [glossary.md](glossary.md) | Strict high-school Euclidean scope; zero imaginary/calculus items |

## Core Mental Models

- **Axiomatic Ground Truth (Zero-Drift)**: In Quantitative Reasoning, commercial prep paraphrases frequently introduce false assumptions (e.g. assuming factors must be positive). Treat ETS definitions as an immutable axiomatic specification.
- **Topological Invariance Over Metrical Trust**: In geometric diagrams, metric properties (lengths, angles) cannot be trusted unless explicitly indicated, but topological properties (order of points on a line, convexity of unshown polygons, orientation on opposite sides of a line) are guaranteed true.
- **Inside-Out Semantic Parsing**: In blended verbal-mathematical phrases, evaluate the mathematical expression in isolation before applying the verbal modifier (e.g., "the sum of the first two consecutive integers greater than $n + 6$" evaluates $n + 6$ first).

## Chapter Index

| # | Chapter | Key Frameworks & Scope |
|---|---|---|
| ch00 | [ch00-conventions.md](references/ch00-conventions.md) | Axiomatic assumptions, rounding rules, geometric drawing conventions, phrasing semantics |
| ch01 | [ch01-arithmetic.md](references/ch01-arithmetic.md) | Integers, factors/multiples, fractions, exponents, roots, decimals, ratios, percents |
| ch02 | [ch02-algebra.md](references/ch02-algebra.md) | Algebraic expressions, linear/quadratic equations, inequalities, functions, coordinate geometry |
| ch03 | [ch03-geometry.md](references/ch03-geometry.md) | Lines, angles, polygons, triangles, quadrilaterals, circles, 3D solids |
| ch04 | [ch04-data-analysis.md](references/ch04-data-analysis.md) | Graphical methods, numerical statistics, counting methods, probability, distributions |

## Supporting Documents
- [cheatsheet.md](cheatsheet.md) — Axiomatic trap invariants, QC decision trees, and numerical thresholds
- [patterns.md](patterns.md) — Step-by-step verification algorithms and case-testing procedures
- [glossary.md](glossary.md) — Canonical ETS mathematical definitions and notation
