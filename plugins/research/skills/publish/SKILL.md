---
name: publish
description: "Publication-ready figures and venue formatting: accessible colorblind-safe palettes, journal style presets, deterministic figure export auditing, LaTeX manuscript templates (Nature, Cell, IEEE, ACM, NeurIPS, ICML, ICLR, CVPR, Elsevier, PLOS), and PDF compliance validation."
disable-model-invocation: true
---

# publish

Publication figure engineering and academic venue formatting hub combining accessible visualization, deterministic export verification, and venue-specific LaTeX manuscript scaffolding.

---

## Invariants

1. **Venue contract before formatting.** Lock target venue, submission phase (review vs. camera-ready), column width (single ~89 mm, 1.5-col 120 to 140 mm, double ~180 mm; max height 225 mm), and page limits before editing figures or LaTeX.
2. **Accessibility & legibility non-negotiable.** Audit every palette for contrast and grayscale/colorblind distinguishability (`palette_audit.py`); never rely on red/green alone. Enforce >= 5 pt minimum font, 7 to 8 pt axis labels, and 8 to 10 pt bold uppercase panel labels (`A`, `B`, `C`).
3. **Resolution & vector integrity.** Export vector (`pdf`, `eps`, `svg`) for line art; raster (`tiff`, `png`) at >= 300 DPI (photos), >= 600 DPI (combination), >= 1000 DPI (bitmap line art). Verify physical dimensions and DPI on the exported file.
4. **Double-blind discipline.** For blind conferences (NeurIPS, ICML, ICLR, CVPR), strip author names, affiliations, identifying repo URLs, and PDF metadata leaks before submission.
5. **Fail visible, not plausible.** Bundled presets are dated snapshots, not publisher certifications; verify final rules against the venue's current author instructions.

---

## Verified CLI Tool Suite (`scripts/`)

Run any script with `--help` for full options.

### Venue Templates & PDF Validation
```bash
# Query bundled templates and official requirement notes (--list-all lists all 9 bundled templates)
python3 "${CLAUDE_PLUGIN_ROOT}/skills/publish/scripts/query_template.py" --venue neurips --requirements

# Customize a bundled LaTeX template from assets/
python3 "${CLAUDE_PLUGIN_ROOT}/skills/publish/scripts/customize_template.py" --template nature_article.tex --output paper/main.tex --title "Study Title"

# Audit PDF page count, embedded fonts, and metadata (presets: cvpr-2026, iclr-2026, icml-2026, neurips-2026, nih-r01, nsf-standard)
python3 "${CLAUDE_PLUGIN_ROOT}/skills/publish/scripts/validate_format.py" --file paper/main.pdf --venue neurips-2026 --check all
```

### Publication Figures, Palettes & Export Verification
```bash
# Audit palette WCAG contrast & grayscale separation (--list-palettes: okabe_ito, tol_bright, wong, ...)
python3 "${CLAUDE_PLUGIN_ROOT}/skills/publish/scripts/palette_audit.py" --palette okabe_ito --role graphical

# Inspect or write deterministic Matplotlib style presets (default, nature, science, cell, minimal, presentation)
python3 "${CLAUDE_PLUGIN_ROOT}/skills/publish/scripts/style_presets.py" --list
python3 "${CLAUDE_PLUGIN_ROOT}/skills/publish/scripts/style_presets.py" --write nature nature.mplstyle --palette okabe_ito

# Render a deterministic style preview (line, bar, heatmap, raw observations)
python3 "${CLAUDE_PLUGIN_ROOT}/skills/publish/scripts/style_preview.py" --output preview --style nature --palette okabe_ito --formats pdf,png

# Plan export against publisher profile snapshots & screen a local figure (--list lists publishers)
python3 "${CLAUDE_PLUGIN_ROOT}/skills/publish/scripts/export_plan.py" --publisher nature --figure-type combination --input fig1.pdf

# Inspect local raster/vector metadata (DPI, mode, dimensions, alpha, byte limits)
python3 "${CLAUDE_PLUGIN_ROOT}/skills/publish/scripts/image_metadata.py" fig1.png --min-dpi 300 --target-width-mm 89

# Run deterministic Matplotlib export smoke-test (or import helpers from figure_export.py)
python3 "${CLAUDE_PLUGIN_ROOT}/skills/publish/scripts/figure_export.py" --demo fig_smoke --style nature --formats pdf,png --dpi 300 --manifest
```

---

## Reference & Asset Dispatch

### Visualization & Figure Standards (`references/` & `assets/`)
- [`references/journal_requirements.md`](references/journal_requirements.md): Column widths, fonts, color spaces, and DPI specs (Nature, Science, Cell, IEEE, PNAS).
- [`references/color_palettes.md`](references/color_palettes.md): Okabe-Ito, Tol, and ColorBrewer palettes (`assets/color_palettes.py`, `assets/*.mplstyle`, `assets/publisher_profiles.json`).
- [`references/publication_guidelines.md`](references/publication_guidelines.md): Multi-panel composition, SD vs. SEM vs. CI error bars, and data density.
- [`references/matplotlib_examples.md`](references/matplotlib_examples.md): Reusable Matplotlib layouts (grids, broken axes, insets).
- [`references/sources.md`](references/sources.md): Primary publisher and accessibility standard citations.

### Venue Formatting & Style Guides (`references/` & `assets/{journals,grants,posters,examples}/`)
- [`references/nature_science_style.md`](references/nature_science_style.md): Nature & Science word limits, bold opening paragraph, Methods.
- [`references/cell_press_style.md`](references/cell_press_style.md): Structured summary, STAR Methods, Key Resources Table.
- [`references/ml_conference_style.md`](references/ml_conference_style.md): NeurIPS, ICML, ICLR, CVPR checklists and anonymization.
- [`references/cs_conference_style.md`](references/cs_conference_style.md): IEEE and ACM two-column templates and CCS concepts.
- [`references/medical_journal_styles.md`](references/medical_journal_styles.md): ICMJE, Lancet, NEJM, trial registration, CONSORT.
- [`references/journals_formatting.md`](references/journals_formatting.md) & [`references/conferences_formatting.md`](references/conferences_formatting.md): Elsevier, Springer, PLOS, PNAS, conference formatting.
- [`references/grants_requirements.md`](references/grants_requirements.md) & [`references/posters_guidelines.md`](references/posters_guidelines.md): NIH/NSF grant and academic poster layouts.
- [`references/venue_writing_styles.md`](references/venue_writing_styles.md) & [`references/reviewer_expectations.md`](references/reviewer_expectations.md): Venue tone and referee screening criteria.

---

## Downstream Handoffs

- Pre-submission critique: [`research:peer-review`](../peer-review/SKILL.md)
- Bibliography validation: [`research:literature-review`](../literature-review/SKILL.md)
- Knowledge ingestion & synthesis: [`vault:ingest`](../../../vault/skills/ingest/SKILL.md), [`vault:learn`](../../../vault/skills/learn/SKILL.md)
