---
name: brand-strategy
description: "Brand positioning, semiotics, consumer persona profiling, and aesthetic token constraints."
disable-model-invocation: true
---

# Brand Strategy: Aesthetic Tokens

Translates high-level brand positioning and visual identity into enforceable aesthetic constraints (`StyleMatrix`) for multimodal workflows.

---

## 1. Aesthetic Constitution Schema (`StyleMatrix`)

Ground creative briefs in concrete technical tokens matching `plugins/studio/scripts/lib/contracts.py`:

```yaml
movement: "Tactile Neo-Brutalist Architectural Editorial"
palette_primary: ["#1A1A1A", "#F4F1EA"]
palette_accent: ["#E63946", "#457B9D"]
contrast_curve: "Crushed deep blacks with unclipped soft matte highlights"
medium: "35mm analog film photograph, Kodak Portra 400"
paper_or_texture: "Fine grain photographic stock, matte archival finish"
linework_or_render: "Zero digital antialiasing smoothing; visible physical texture"
lens_optics: "Leica 35mm Summicron f/2, natural peripheral falloff"
lighting_doctrine: "Low-angle directional golden-hour raking light"
negative_constraints:
  - "No CGI plasticity or 3D render sheen"
  - "No oversaturated neon gradients"
  - "No artificial volumetric God rays"
```

---

## 2. Invariant Rules

1. **Negative Boundaries First:** Enforce explicit negative constraints to block default diffusion cliches.
2. **Optics & Materiality Binding:** Every brand aesthetic must explicitly declare medium and lens optics.
