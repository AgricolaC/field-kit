---
name: scientific-visualization
description: "Design publication-grade scientific figures with accessible palettes, journal style presets (Nature, Science, Cell, IEEE, PNAS), and deterministic export verification. Use when preparing multi-panel figures, auditing accessibility/colorblind safety, choosing plot families, or ensuring dpi and dimension compliance."
disable-model-invocation: true
---

# Scientific Visualization

Figure design, accessibility auditing, and export verification pipeline enforcing journal guidelines (Nature, Science, Cell, IEEE, PNAS), colorblind-safe palettes, and multi-panel composition.

---

## Field-kit invariants

**1. Retrieval contract before action.** Establish explicit bounds, schemas, and requirements before executing or querying. If a parameter or specification is underspecified, resolve it explicitly rather than assuming plausible defaults.

**2. Provenance output always.** Record complete execution trace, input sources, parameters, version stamps, and dependencies. Output results with auditable provenance metadata.

**3. Fail visible, not plausible.** Never mask errors, empty results, or partial failures with fabricated or plausible approximations. If a calculation, retrieval, or simulation encounters an edge condition or fails, surface the exact failure mode immediately.

---

## Operating Protocol

1. **Physical Layout Contract**: Determine target journal column constraints before coding (Single column: 89 mm / 3.5 in; 1.5 column: 120–140 mm; Double column: 180 mm / 7.0 in). Height must not exceed 225 mm.
2. **Colorblind Accessibility**: Every palette must be checked against protanopia, deuteranopia, and tritanopia simulation. Never encode distinct categories purely with red/green. Run `palette_audit.py`.
3. **Typography & Hierarchy**: Use standard sans-serif (Arial, Helvetica) matching journal guidelines. Panel labels: 8–10 pt bold uppercase (`A`, `B`, `C`). Axis labels: 7–8 pt. Tick labels: 6–7 pt. Minimum font size anywhere: 5 pt.
4. **Resolution Standards**: Vector (`pdf`, `eps`, `svg`) is required for line art and schematics. Raster (`tiff`, `png`) requires 300 DPI for photographs, 600 DPI for combination figures, 1000+ DPI for pure bitmap line art.

---

## Bundled CLI Tool Suite (`scripts/`; run from your project directory)

| Stage | Command | Action |
|---|---|---|
| **Audit Palettes** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/scientific-visualization/scripts/palette_audit.py" --palette viridis` | Tests color contrast ratio and colorblind distinguishability |
| **Preview Journal Style** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/scientific-visualization/scripts/style_preview.py" --style nature --output preview` | Renders reference test plot under specified journal style |
| **Inspect Image Export**| `python3 "${CLAUDE_PLUGIN_ROOT}/skills/scientific-visualization/scripts/image_metadata.py" fig.png` | Verifies DPI, color space (RGB vs CMYK), dimensions, and bit depth |
| **Export Smoke Test** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/scientific-visualization/scripts/figure_export.py" --demo figure_demo --formats pdf,png --style default` | Renders deterministic Matplotlib export smoke-test with font settings |

---

## Reference Guides

- [`references/journal_requirements.md`](references/journal_requirements.md) — Exact dimension, font, color, and format specifications for Nature, Science, Cell, IEEE, PNAS.
- [`references/color_palettes.md`](references/color_palettes.md) — Recommended qualitative, sequential, and diverging palettes (Okabe-Ito, ColorBrewer, Viridis).
- [`references/publication_guidelines.md`](references/publication_guidelines.md) — Panel layout, error bar standards (SD vs SEM vs CI), data density rules.
- [`references/matplotlib_examples.md`](references/matplotlib_examples.md) — Code templates for multi-panel grids, break axes, and inset plots.
- [`references/sources.md`](references/sources.md) — Primary visualization literature, Tufte principles, and accessibility standards.

---

## Vault Integration

Downstream publication figures, palette standards, and visual evidence summaries feed into the Obsidian Vault:
- Distill structured findings and methodological insights using [`vault:ingest-deep`](../../../vault/skills/ingest-deep/SKILL.md) into `10_Literature/` or `20_Concepts/`.
- Synthesize permanent conceptual notes and atomic models via [`vault:learn`](../../../vault/skills/learn/SKILL.md) (smart-notes lens).
