# Reference: Part 1 — Arithmetic (ETS Math Review)

- **Source Document**: `gre-math-review.pdf` (pp. 3–35)
- **Scope**: Integers, fractions, exponents, roots, decimals, real numbers, ratios, and percentages.

---

## 1. Integers & Number Properties (pp. 3–7)

- **The Division Algorithm with Remainder**:
  $$n = qd + r \quad \text{where } 0 \le r < d$$
  where $n$ is dividend, $d$ is divisor, $q$ is quotient, and $r$ is remainder.
  - *Trap*: If $n < d$ (e.g. $5$ divided by $7$), quotient $q = 0$ and remainder $r = 5$.
- **Prime Numbers**:
  - Primes are integers $p > 1$ divisible only by $1$ and $p$.
  - First primes: $2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, \dots$
  - **Invariants**: $1$ is **not prime**. $2$ is the **only even prime**.
- **Even / Odd Parity Rules**:
  - $\text{Even} \pm \text{Even} = \text{Even}$
  - $\text{Odd} \pm \text{Odd} = \text{Even}$
  - $\text{Even} \pm \text{Odd} = \text{Odd}$
  - $\text{Even} \times \text{Any Integer} = \text{Even}$
  - $\text{Odd} \times \text{Odd} = \text{Odd}$

---

## 2. Exponents & Roots (pp. 11–13)

- **Principal Square Root Invariant**:
  - The radical symbol $\sqrt{x}$ strictly denotes the **non-negative square root** of $x$.
  - If $x^2 = 16$, then $x = \pm 4$.
  - However, $\sqrt{16} = 4$ strictly (never $-4$).
- **Rules of Exponents**:
  - $a^m a^n = a^{m+n}$
  - $\frac{a^m}{a^n} = a^{m-n}$
  - $(a^m)^n = a^{mn}$
  - $(ab)^m = a^m b^m$
  - $a^{-m} = \frac{1}{a^m}$ for $a \neq 0$
  - $a^0 = 1$ for $a \neq 0$ ($0^0$ is undefined on the GRE).

---

## 3. Percent & Percent Change (pp. 21–25)

- **Percent Change Formula**:
  $$\text{Percent Change} = \frac{\text{New Value} - \text{Base (Old) Value}}{\text{Base (Old) Value}} \times 100\%$$
  - *Trap*: Always divide by the original (base) value, never the resulting value.
- **Successive Percent Changes**:
  - A $20\%$ increase followed by a $20\%$ decrease does NOT return to original:
    $$\text{Multiplier} = 1.20 \times 0.80 = 0.96 \implies 4\% \text{ net decrease}.$$
- **Simple vs. Compound Interest**:
  - Simple: $V = P(1 + rt)$
  - Compound (compounded $n$ times per year): $V = P\left(1 + \frac{r}{n}\right)^{nt}$
