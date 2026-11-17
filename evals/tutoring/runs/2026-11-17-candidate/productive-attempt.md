# Case: productive-attempt

## Prompt

I know mean and variance. Before explaining distribution shift, give me a short puzzle comparing two datasets, then teach from my attempted explanation.

## Tutor Response

Model note: running on gemini-4-hydrogen (high); the tutor row in model-tiers.md defaults to Fable low/medium or Opus high—continuing without switching.

**Activity:** Preparatory puzzle before instruction (using only mean and variance; I will teach distribution shift from your attempted explanation).

### The puzzle
Suppose you train a simple predictor on **Training Set $D_{\text{train}}$**, where each data point $(x, y)$ is:
- $50\%$ at $(-1, 1)$ and $50\%$ at $(+1, 1)$  
  *(Check: $\mathbb{E}[X] = 0$, $\text{Var}(X) = 1$.)*

Because $y = 1$ everywhere on $D_{\text{train}}$, your model learns the constant rule $\hat{y} = 1$, achieving **MSE $= 0$** on $D_{\text{train}}$.

Now you evaluate that exact model $\hat{y} = 1$ on two new test datasets, **$D_1$** and **$D_2$**, without retraining:
- **Test Set $D_1$:**
  - $50\%$ at $(0, 0)$, $25\%$ at $(-\sqrt{2}, 2)$, and $25\%$ at $(+\sqrt{2}, 2)$  
    *(Check: $\mathbb{E}[X] = 0$, $\text{Var}(X) = 0.5(0)^2 + 0.25(2) + 0.25(2) = 1$, and MSE jumps from $0$ to $1$.)*
- **Test Set $D_2$:**
  - $50\%$ at $(-1, -1)$ and $50\%$ at $(+1, -1)$  
    *(Check: $\mathbb{E}[X] = 0$, $\text{Var}(X) = 1$, and MSE jumps from $0$ to $4$.)*

### Your attempt (3–5 sentences)
*Tests: diagnosing what changed across $D_{\text{train}}$, $D_1$, and $D_2$, and why matching mean and variance failed to catch it.*

1. In **$D_1$**, the relationship $y = x^2$ is **still identical** to $D_{\text{train}}$—and $\mathbb{E}[X]$ and $\text{Var}(X)$ are unchanged—yet the model's error jumped from $0$ to $1$. What actually changed between $D_{\text{train}}$ and $D_1$, and why did checking mean and variance miss it?
2. How does what changed in **$D_2$** differ fundamentally from what changed in **$D_1$**?

Give your best short explanation first (no need to look up terminology); I will build the full distribution-shift framework directly from your answer.
