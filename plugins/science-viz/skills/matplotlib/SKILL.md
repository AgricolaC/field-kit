---
name: matplotlib
description: "Create publication-quality static, animated, and interactive visualizations with Matplotlib. Use for scientific plotting, custom figure layouts, multi-panel publications, styling with style sheets, export to vector/raster formats, and fine-grained control over every plot element."
disable-model-invocation: true
---

# Matplotlib

Publication-grade scientific visualization library providing fine-grained control over multi-panel layouts, explicit object-oriented Figure/Axes semantics, vector export (PDF/SVG), and journal-compliant typography.

---

## Field-kit invariants

**1. Retrieval contract before action.** Establish explicit bounds, schemas, and requirements before executing or querying. If a parameter or specification is underspecified, resolve it explicitly rather than assuming plausible defaults.

**2. Provenance output always.** Record complete execution trace, input sources, parameters, version stamps, and dependencies. Output results with auditable provenance metadata.

**3. Fail visible, not plausible.** Never mask errors, empty results, or partial failures with fabricated or plausible approximations. If a calculation, retrieval, or simulation encounters an edge condition or fails, surface the exact failure mode immediately.

---

## Operating Protocol

1. **Object-Oriented API Always**: Never use global `plt.plot()` state machine commands. Always instantiate explicit figure and axes handles: `fig, ax = plt.subplots(...)`.
2. **Deterministic Dimensions & DPI**: Specify physical dimensions in inches matching target column widths (e.g. 3.5 in single-column, 7.0 in two-column). Use `dpi=300` for raster or export directly to `pdf`/`svg`.
3. **Colorblind-Safe Palettes**: Use perceptually uniform colormaps (`viridis`, `plasma`, `magma`, `cividis`). Avoid `jet` or rainbow maps. Check high-contrast lines with distinct markers and linestyles.
4. **Figure Hygiene**: Always explicitly close figures (`plt.close(fig)`) in automated scripts to prevent memory leaks across batch runs.

---

## Quick Reference Pattern

```python
import matplotlib.pyplot as plt
import numpy as np

# 1. Configure journal style & physical dimensions (single column = 3.5in)
plt.rcParams.update({
    "font.family": "sans-serif",
    "font.size": 8,
    "axes.labelsize": 9,
    "axes.titlesize": 9,
    "lines.linewidth": 1.2,
    "figure.dpi": 300
})

fig, ax = plt.subplots(figsize=(3.5, 2.5), constrained_layout=True)

# 2. Plot with explicit semantic handles
x = np.linspace(0, 10, 100)
ax.plot(x, np.sin(x), label="Observed", color="#1f77b4")
ax.plot(x, np.cos(x), label="Predicted", color="#ff7f0e", linestyle="--")

# 3. Label and clean spines
ax.set_xlabel("Time (s)")
ax.set_ylabel("Signal Amplitude (V)")
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.legend(frameon=False, loc="upper right")

# 4. Save vector output
fig.savefig("figure1.pdf")
plt.close(fig)
```

---

## Bundled CLI Tool Suite (`scripts/`)

- `scripts/style_configurator.py`: Configures journal-specific rcParams styles.
- `scripts/plot_template.py`: Generates starter templates for multi-panel publication figures.

---

## Reference Guides

- [`references/styling_guide.md`](references/styling_guide.md) — Typography, spine formatting, ticks, journal presets (Nature, IEEE, Science).
- [`references/plot_types.md`](references/plot_types.md) — Line plots, error bands, violin plots, heatmaps, vector fields, 3D plots.
- [`references/api_reference.md`](references/api_reference.md) — Figure, Axes, SubplotSpec, GridSpec, and Locator APIs.
- [`references/common_issues.md`](references/common_issues.md) — Layout clipping, font embedding in PDF/EPS, colorbar alignment.

---

## Vault Integration

Downstream figure artifacts, visualization scripts, and visual evidence summaries feed into the Obsidian Vault:
- Distill structured findings and methodological insights using [`vault:ingest-deep`](../../../vault/skills/ingest-deep/SKILL.md) into `10_Literature/` or `20_Concepts/`.
- Synthesize permanent conceptual notes and atomic models via [`vault:learn`](../../../vault/skills/learn/SKILL.md) (smart-notes lens).
