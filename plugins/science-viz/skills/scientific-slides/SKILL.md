---
name: scientific-slides
description: "Create professional LaTeX Beamer presentations for scientific talks, conference presentations, and academic defenses. Includes slide structure, visual design, custom themes, figure integration, animation overlays, and presentation best practices."
disable-model-invocation: true
---

# Scientific Slides

LaTeX Beamer presentation framework for conference talks, dissertation defenses, and research seminars, combining clean slide architecture with AI-assisted slide illustration and automated rendering validation.

---

## Field-kit invariants

**1. Retrieval contract before action.** Establish explicit bounds, schemas, and requirements before executing or querying. If a parameter or specification is underspecified, resolve it explicitly rather than assuming plausible defaults.

**2. Provenance output always.** Record complete execution trace, input sources, parameters, version stamps, and dependencies. Output results with auditable provenance metadata.

**3. Fail visible, not plausible.** Never mask errors, empty results, or partial failures with fabricated or plausible approximations. If a calculation, retrieval, or simulation encounters an edge condition or fails, surface the exact failure mode immediately.

---

## Operating Protocol

1. **One Idea Per Slide**: Eliminate walls of text. Maximum 1 primary claim, 1 supporting visual/table, and $\le 30$ words of body prose per slide.
2. **Standard Presentation Topology**:
   - Title / Hook (1 slide)
   - Motivation & Problem Statement (2–3 slides)
   - Core Hypothesis & Architecture (2–3 slides)
   - Methodology & Experimental Setup (2–3 slides)
   - Primary Results & Ablations (3–5 slides)
   - Discussion & Limitations (1–2 slides)
   - Conclusion & Open Questions (1 slide)
3. **16:9 Widescreen Default**: Always compile Beamer with `\documentclass[aspectratio=169]{beamer}` for modern projectors and screens.
4. **Automated Validation**: Run `validate_presentation.py` to audit overflow, missing figure files, and bad overlay syntax before presentation.

---

## Bundled CLI Tool Suite (`scripts/`; run from your project directory)

| Stage | Command | Action |
|---|---|---|
| **Validate Slides** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/scientific-slides/scripts/validate_presentation.py" slides.tex` | Lints Beamer syntax, frame overfull boxes, and missing assets |
| **Combine Slide Images** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/scientific-slides/scripts/slides_to_pdf.py" frames/slide-001.png frames/slide-002.png -o slides.pdf` | Combines slide images into a single PDF presentation |
| **Export Frames** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/scientific-slides/scripts/pdf_to_images.py" slides.pdf frames/slide --format png` | Renders individual slide frames to PNG for visual inspection |
| **AI Illustration** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/scientific-slides/scripts/generate_slide_image_ai.py" "Title slide visual for CRISPR talk" --output slide_bg.png` | Generates thematic visual background or mechanism icon |

---

## Reference Guides

- [`references/beamer_guide.md`](references/beamer_guide.md) — Comprehensive guide to LaTeX Beamer themes, blocks, columns, and overlays.
- [`references/presentation_structure.md`](references/presentation_structure.md) — Narrative arcs for 10-min conference, 45-min seminar, and defense talks.
- [`references/slide_design_principles.md`](references/slide_design_principles.md) — Typography, whitespace, visual weight, and contrast standards.
- [`references/data_visualization_slides.md`](references/data_visualization_slides.md) — Optimizing Matplotlib charts specifically for slide projection.
- [`references/visual_review_workflow.md`](references/visual_review_workflow.md) — Automated visual regression review of rendered presentation decks.
- [`references/common_pitfalls.md`](references/common_pitfalls.md) — Overfull hbox errors, fragile frames with verbatim code, broken overlays.

---

## Vault Integration

Downstream talk outlines, slide visual assets, and presentation summaries feed into the Obsidian Vault:
- Distill structured findings and methodological insights using [`vault:ingest-deep`](../../../vault/skills/ingest-deep/SKILL.md) into `10_Literature/` or `20_Concepts/`.
- Synthesize permanent conceptual notes and atomic models via [`vault:learn`](../../../vault/skills/learn/SKILL.md) (smart-notes lens).
