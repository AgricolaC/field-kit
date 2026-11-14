---
name: seaborn
description: "Statistical data visualization in Python. Use for creating statistical graphics with automatic aggregation, error band calculation, distribution visualization, regression modeling, categorical data display, and multi-plot grids. Best for exploratory analysis, statistical insight, and polished publication figures with minimal boilerplate."
disable-model-invocation: true
---

# Seaborn

Statistical visualization framework built on Matplotlib, providing declarative dataset-oriented plotting, automatic error band estimation, multi-plot faceting (`FacetGrid`), and modern `seaborn.objects` grammar.

---

## Field-kit invariants

**1. Retrieval contract before action.** Establish explicit bounds, schemas, and requirements before executing or querying. If a parameter or specification is underspecified, resolve it explicitly rather than assuming plausible defaults.

**2. Provenance output always.** Record complete execution trace, input sources, parameters, version stamps, and dependencies. Output results with auditable provenance metadata.

**3. Fail visible, not plausible.** Never mask errors, empty results, or partial failures with fabricated or plausible approximations. If a calculation, retrieval, or simulation encounters an edge condition or fails, surface the exact failure mode immediately.

---

## Operating Protocol

1. **Figure-Level vs Axes-Level Selection**:
   - *Axes-level* (`sns.scatterplot`, `sns.lineplot`, `sns.histplot`): Accept an `ax=` argument; integrate into existing Matplotlib multi-panel subplots.
   - *Figure-level* (`sns.relplot`, `sns.catplot`, `sns.displot`): Manage their own multi-facet Grid (`FacetGrid`); cannot be placed into an existing `ax`.
2. **Error Bar Rigor**: Seaborn defaults to 95% bootstrap confidence intervals (`errorbar="ci"`). When sample sizes are small or error bars represent standard deviation, explicitly declare `errorbar="sd"` or `errorbar=("pi", 90)`.
3. **Palette & Theming**: Use `sns.set_theme(style="ticks", palette="colorblind")`. Avoid default high-saturation palettes in publications.
4. **Modern `seaborn.objects` (so)**: For complex composable layers, prefer the grammar of graphics interface (`so.Plot(...)`).

---

## Quick Reference Pattern

```python
import seaborn as sns
import matplotlib.pyplot as plt

# 1. Configure clean journal-ready theme
sns.set_theme(style="ticks", font_scale=0.9, rc={"figure.dpi": 300})

# 2. Axes-level plot integrating with existing Matplotlib subplots
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.0, 3.0), constrained_layout=True)

# Panel A: Categorical distribution with raw points overlaid
sns.boxplot(data=df, x="group", y="measurement", color="white", ax=ax1, width=0.4)
sns.stripplot(data=df, x="group", y="measurement", color="black", alpha=0.5, size=4, jitter=0.2, ax=ax1)
sns.despine(ax=ax1)

# Panel B: Relational time-series with explicit standard deviation band
sns.lineplot(data=df, x="timepoint", y="response", hue="treatment", errorbar="sd", ax=ax2)
sns.despine(ax=ax2)

fig.savefig("statistical_summary.pdf")
plt.close(fig)
```

---

## Reference Guides

- [`references/objects_interface.md`](references/objects_interface.md) — The modern `seaborn.objects` grammar of graphics API.
- [`references/plotting_functions.md`](references/plotting_functions.md) — Comprehensive guide to relational, categorical, and distribution plots.
- [`references/palettes_and_theming.md`](references/palettes_and_theming.md) — Colorblind themes, continuous colormaps, style presets.
- [`references/grids_and_levels.md`](references/grids_and_levels.md) — Controlling `FacetGrid`, `PairGrid`, and `JointGrid`.
- [`references/patterns_and_troubleshooting.md`](references/patterns_and_troubleshooting.md) — Common layout glitches, legend placement, and Pandas integration.

---

## Vault Integration

Downstream statistical plots, exploratory distributions, and regression models feed into the Obsidian Vault:
- Distill structured findings and methodological insights using [`vault:ingest-deep`](../../../vault/skills/ingest-deep/SKILL.md) into `10_Literature/` or `20_Concepts/`.
- Synthesize permanent conceptual notes and atomic models via [`vault:learn`](../../../vault/skills/learn/SKILL.md) (smart-notes lens).
