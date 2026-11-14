---
name: sympy
description: "Symbolic mathematics in Python using SymPy. Use for algebraic manipulation, equation solving, calculus (limits, derivatives, integrals, series), linear algebra with symbolic matrices, differential equations (ODEs, PDEs), discrete math, physics mechanics, and code generation (C, Fortran, NumPy/SciPy lambdify)."
disable-model-invocation: true
---

# SymPy

Symbolic mathematics library for analytical derivations, exact algebraic simplification, symbolic calculus, differential equations, matrix eigensystems, and numerical compilation (`lambdify`).

---

## Field-kit invariants

**1. Retrieval contract before action.** Establish explicit bounds, schemas, and requirements before executing or querying. If a parameter or specification is underspecified, resolve it explicitly rather than assuming plausible defaults.

**2. Provenance output always.** Record complete execution trace, input sources, parameters, version stamps, and dependencies. Output results with auditable provenance metadata.

**3. Fail visible, not plausible.** Never mask errors, empty results, or partial failures with fabricated or plausible approximations. If a calculation, retrieval, or simulation encounters an edge condition or fails, surface the exact failure mode immediately.

---

## Operating Protocol

1. **Explicit Symbol Assumptions**: Always declare physical/mathematical domain assumptions on symbols (`real=True`, `positive=True`, `integer=True`). Unconstrained symbols prevent simplifications ($\sqrt{x^2} \ne x$ without `positive=True`).
2. **Rational vs Float Discipline**: Never write `1/2 * x` in Python (which evaluates eagerly to floating point `0.5*x`). Use `sp.Rational(1, 2) * x` or `sp.S(1)/2 * x` to preserve exact symbolic rational fractions.
3. **Targeted Simplification**: Prefer targeted functions (`sp.factor`, `sp.expand`, `sp.trigsimp`, `sp.collect`) over the expensive and unpredictable generic `sp.simplify()`.
4. **Symbolic-to-Numeric Boundary**: For high-performance array evaluation, compile symbolic expressions to C or vectorized NumPy/SciPy functions using `sp.lambdify(..., modules=['numpy', 'scipy'])`.

---

## Quick Reference Pattern

```python
import sympy as sp

# 1. Declare symbols with explicit constraints
x, y = sp.symbols("x y", real=True, positive=True)
f = sp.Function("f")

# 2. Exact calculus and ordinary differential equation (ODE)
ode = sp.Eq(sp.Derivative(f(x), x, 2) - 4 * f(x), 0)
sol = sp.dsolve(ode, f(x))
print(f"ODE General Solution: {sol}")

# 3. Exact integration and Taylor series
integral_res = sp.integrate(sp.exp(-x) * sp.sin(x), (x, 0, sp.oo))
series_res = sp.series(sp.cos(x), x, 0, 6)
print(f"Definite Integral: {integral_res}, Series: {series_res}")

# 4. Fast numeric compilation for NumPy arrays
numeric_func = sp.lambdify(x, sp.sin(x) / x, modules="numpy")
```

---

## Reference Guides

- [`references/core-capabilities.md`](references/core-capabilities.md) — Symbols, assumptions, algebraic manipulation, solving equations.
- [`references/matrices-linear-algebra.md`](references/matrices-linear-algebra.md) — Symbolic matrices, determinants, eigenvalues, null spaces, diagonalization.
- [`references/physics-mechanics.md`](references/physics-mechanics.md) — Classical mechanics, Lagrangian and Hamiltonian equations of motion.
- [`references/code-generation-printing.md`](references/code-generation-printing.md) — Compiling expressions with `lambdify`, exporting to C/Rust/Fortran/LaTeX.
- [`references/advanced-topics.md`](references/advanced-topics.md) — Pattern matching, custom rewrites, performance optimization.

---

## Vault Integration

Downstream analytical proofs, mathematical derivations, and symbolic models feed into the Obsidian Vault:
- Distill structured findings and methodological insights using [`vault:ingest-deep`](../../../vault/skills/ingest-deep/SKILL.md) into `10_Literature/` or `20_Concepts/`.
- Synthesize permanent conceptual notes and atomic models via [`vault:learn`](../../../vault/skills/learn/SKILL.md) (smart-notes lens).
