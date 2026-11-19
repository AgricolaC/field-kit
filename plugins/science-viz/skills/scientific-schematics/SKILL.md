---
name: scientific-schematics
description: "Generate publication-quality scientific diagrams, system architectures, biological pathways, and technical schematics using AI image generation or Python matplotlib/svgwrite. Includes prompt engineering for scientific concepts, visual style guidelines, iterative refinement workflows, and multi-panel figure assembly."
disable-model-invocation: true
---

# Scientific Schematics

Publication-grade scientific illustration and technical diagram generation pipeline using AI image synthesis (`generate_schematic_ai.py`), vector generation (`generate_schematic.py`), and multi-panel composition.

---

## Field-kit invariants

**1. Retrieval contract before action.** Establish explicit bounds, schemas, and requirements before executing or querying. If a parameter or specification is underspecified, resolve it explicitly rather than assuming plausible defaults.

**2. Provenance output always.** Record complete execution trace, input sources, parameters, version stamps, and dependencies. Output results with auditable provenance metadata.

**3. Fail visible, not plausible.** Never mask errors, empty results, or partial failures with fabricated or plausible approximations. If a calculation, retrieval, or simulation encounters an edge condition or fails, surface the exact failure mode immediately.

---

## Operating Protocol

1. **Schematic Classification**:
   - *Conceptual / Mechanism Overview*: Biological pathways, experimental setups, chemical processes, neural network architectures.
   - *System Architecture*: Software layers, data flow graphs, hardware interconnects.
2. **AI Prompt Engineering for Science**:
   - State domain explicitly (e.g. "cell biology schematic", "microfluidic device cross-section").
   - Specify style: "flat vector illustration, white background, clean lines, professional scientific journal style, Nature Biotechnology visual aesthetic".
   - Specify layout: "left-to-right process flow with 3 numbered stages (1: Ingestion, 2: Filtering, 3: Detection)".
   - Avoid generic art styles (no 3D photorealism, no dramatic lighting, no lens flare).
3. **Typography & Labeling**: Generate clean unlabelled background diagrams via AI, then overlay precise typography (Helvetica/Arial, $\ge 8$ pt) in vector software (Inkscape, Illustrator) or Matplotlib.

---

## Bundled CLI Tool Suite (`scripts/`; run from your project directory)

| Tool | Command | Description |
|---|---|---|
| **AI Schematic Generator** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/scientific-schematics/scripts/generate_schematic_ai.py" "Cell signaling pathway diagram" --output schematic.png` | Calls multimodal API to generate high-resolution scientific diagrams |
| **AI Schematic Wrapper** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/scientific-schematics/scripts/generate_schematic.py" "MAPK signaling pathway" --doc-type poster --output pathway.png` | Generates AI schematics with document-type quality thresholds |

---

## Reference Guides

- [`references/best_practices.md`](references/best_practices.md) — Visual hierarchy, color schemes, font scaling, resolution standards (300+ DPI).
- [`references/iterative_refinement.md`](references/iterative_refinement.md) — Prompt tuning workflows, inpainting, fixing artifacts, vector trace conversion.

---

## Vault Integration

Downstream mechanism diagrams, conceptual architectures, and visual assets feed into the Obsidian Vault:
- Distill structured findings and methodological insights using [`vault:ingest-deep`](../../../vault/skills/ingest-deep/SKILL.md) into `10_Literature/` or `20_Concepts/`.
- Synthesize permanent conceptual notes and atomic models via [`vault:learn`](../../../vault/skills/learn/SKILL.md) (smart-notes lens).
