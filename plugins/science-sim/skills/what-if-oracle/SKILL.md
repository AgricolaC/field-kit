---
name: what-if-oracle
description: "Run structured What-If scenario analysis with 4–6 branch possibility exploration (best, likely, worst, wild card, contrarian, second-order). Use when the user asks speculative what-if questions about uncertain futures, strategic forks, contingency planning, or stress-testing a decision before committing."
disable-model-invocation: true
---

# What-If Oracle

Structured possibility-space explorer mapping uncertain futures across 4–6 distinct scenario branches with explicit conditional trigger states, probability intervals, and second-order impact graphs.

---

## Field-kit invariants

**1. Retrieval contract before action.** Establish explicit bounds, schemas, and requirements before executing or querying. If a parameter or specification is underspecified, resolve it explicitly rather than assuming plausible defaults.

**2. Provenance output always.** Record complete execution trace, input sources, parameters, version stamps, and dependencies. Output results with auditable provenance metadata.

**3. Fail visible, not plausible.** Never mask errors, empty results, or partial failures with fabricated or plausible approximations. If a calculation, retrieval, or simulation encounters an edge condition or fails, surface the exact failure mode immediately.

---

## Operating Protocol

1. **Sharpen the Conditional Fork**: Decompose the question into three elements: Current state ($1$), unexpressed state ($0$), and the precise conditional trigger ($\text{IF}$). Reject vague questions until bounds are specified.
2. **Mandatory 4–6 Branch Topology**: Always evaluate across the full possibility space:
   - **Branch 1: Most Likely** (highest probability trajectory)
   - **Branch 2: Best Case** (maximum upside, ideal execution)
   - **Branch 3: Worst Case** (systemic breakdown, catastrophic failure mode)
   - **Branch 4: Wild Card** (low probability, high asymmetry shock)
   - **Branch 5: Contrarian / Inverse** (the consensus premise is fundamentally false)
   - **Branch 6: Second-Order Cascade** (ripple effects across suppliers, competitors, downstream systems)
3. **Calibrated Probabilities**: Assign subjective probability bounds totaling $\approx 100\%$ with explicit sensitivity conditions.
4. **Actionable Hedge Matrix**: Terminate the analysis with concrete, pre-committed trigger thresholds and defensive hedges.

---

## Quick Execution Template

```markdown
### 1. The Conditional Fork (0 · IF · 1)
- **Current Baseline (1)**: [Status quo state and active constraints]
- **The Trigger (IF)**: [Precise perturbation, decision, or event]
- **Potential State (0)**: [Unexpressed state space]

### 2. Multi-Branch Scenario Matrix
| Branch | Likelihood | Key Driver / Mechanism | Critical Risk / Blocker |
|---|---|---|---|
| 1. Most Likely | 45% | Gradual market adoption with margin compression | Customer churn |
| 2. Best Case | 20% | Network effect tipping point | Capacity saturation |
| 3. Worst Case | 15% | Regulatory ban or critical security defect | Legal exposure |
| 4. Wild Card | 10% | Foundation model commodity shift | Zero pricing power |
| 5. Contrarian | 10% | Demand drops because users prefer manual tooling | False market fit |

### 3. Actionable Hedges & Triggers
- **Warning Indicator**: [Observable metric that confirms Branch 3 is manifesting]
- **Pre-committed Action**: [Immediate contingency execution if indicator trips]
```

---

## Reference Guides

- [`references/scenario-templates.md`](references/scenario-templates.md) — Pre-configured framing templates for architecture migrations, startup bets, resource allocation, and crisis response.

---

## Vault Integration

Downstream scenario matrices, strategic branch models, and contingency triggers feed into the Obsidian Vault:
- Distill structured findings and methodological insights using [`vault:ingest-deep`](../../../vault/skills/ingest-deep/SKILL.md) into `10_Literature/` or `20_Concepts/`.
- Synthesize permanent conceptual notes and atomic models via [`vault:learn`](../../../vault/skills/learn/SKILL.md) (smart-notes lens).
