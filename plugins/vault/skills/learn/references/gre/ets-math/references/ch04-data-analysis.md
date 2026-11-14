# Reference: Part 4 — Data Analysis (ETS Math Review)

- **Source Document**: `gre-math-review.pdf` (pp. 125–194)
- **Scope**: Descriptive statistics, counting methods, permutations, combinations, probability, and distributions.

---

## 1. Descriptive Statistics & Dispersion (pp. 139–148)

- **Measures of Center**:
  - Arithmetic Mean: $\bar{x} = \frac{\sum x_i}{n}$.
  - Median: Middle value when ordered; average of two middle values if $n$ is even.
  - Mode: Most frequently occurring value (can have zero, one, or multiple modes).
- **Measures of Dispersion**:
  - Range: $\text{Max} - \text{Min}$.
  - Interquartile Range: $\text{IQR} = Q_3 - Q_1$.
  - **Standard Deviation ($\sigma$)**:
    $$\sigma = \sqrt{\frac{1}{n}\sum_{i=1}^n (x_i - \bar{x})^2}$$
    - $\sigma = 0$ if and only if every number in the list is identical.
    - Adding constant $c$ to every element leaves $\sigma$ completely unchanged: $\sigma_{X+c} = \sigma_X$.
    - Multiplying every element by constant $k$ multiplies $\sigma$ by $|k|$: $\sigma_{kX} = |k|\sigma_X$.

---

## 2. Counting Methods & Combinatorics (pp. 149–156)

- **Multiplication Principle**: If task 1 can be done in $n_1$ ways and task 2 in $n_2$ ways, both can be done in $n_1 \times n_2$ ways.
- **Permutations (Order Matters)**:
  Number of ways to arrange $k$ items selected from $n$ distinct items:
  $$P(n, k) = \frac{n!}{(n - k)!}$$
- **Combinations (Order Does NOT Matter)**:
  Number of ways to choose an unordered subset of $k$ items from $n$ distinct items:
  $$\binom{n}{k} = \frac{n!}{k!(n - k)!}$$
  - Invariant: $\binom{n}{k} = \binom{n}{n - k}$.
  - Useful shortcuts: $\binom{n}{1} = n$, $\binom{n}{2} = \frac{n(n-1)}{2}$, $\binom{n}{0} = 1$.

---

## 3. Probability Foundations (pp. 157–163)

- **Basic Definition**: For equally likely outcomes, $P(E) = \frac{\text{Number of favorable outcomes}}{\text{Total number of outcomes in } S}$.
- **Complement Rule**:
  $$P(\text{not } E) = 1 - P(E)$$
- **Mutually Exclusive Events**:
  If events $A$ and $B$ cannot occur simultaneously ($A \cap B = \emptyset$):
  $$P(A \text{ or } B) = P(A) + P(B)$$
- **General Addition Rule**:
  $$P(A \cup B) = P(A) + P(B) - P(A \cap B)$$
- **Independent Events**:
  Events $A$ and $B$ are independent if the occurrence of one does not alter the probability of the other:
  $$P(A \text{ and } B) = P(A) \times P(B)$$

---

## 4. Normal Distributions & Standardization (pp. 164–179)

- **Empirical Rule ($68 - 95 - 99.7$)**:
  In a normal distribution with mean $\mu$ and standard deviation $\sigma$:
  - Approximately **$68\%$** of values fall within $\mu \pm 1\sigma$ ($34.1\%$ between $\mu$ and $\mu + 1\sigma$).
  - Approximately **$95\%$** of values fall within $\mu \pm 2\sigma$ ($13.6\%$ between $\mu + 1\sigma$ and $\mu + 2\sigma$).
  - Approximately **$99.7\%$** of values fall within $\mu \pm 3\sigma$ ($2.1\%$ between $\mu + 2\sigma$ and $\mu + 3\sigma$).
  - Approximately **$0.1\%$** fall beyond $\mu + 3\sigma$.
- **Standardized $z$-Score**:
  $$z = \frac{x - \mu}{\sigma}$$
  Measures the signed number of standard deviations a data point $x$ lies from the mean $\mu$.
