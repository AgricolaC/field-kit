# Brand Strategy: Aesthetic Tokens (`StyleMatrix`)

Translates high-level brand positioning and visual identity into enforceable aesthetic constraints (`StyleMatrix`) for multimodal creative direction.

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

## 2. Invariant Rules & Affirmative Translation

1. **Review-Time Boundaries, Prompt-Time Affirmative Physics:** `negative_constraints` in `StyleMatrix` act as **art-director review and linter guardrails** (what fails critique). Do NOT paste negative-constraint phrases verbatim as negative prompt bans into DiT prompts (which causes semantic attention leakage). Instead, translate each forbidden quality into **affirmative physical physics** inside the 6-slot brief:
   - *Forbidden:* "CGI plasticity / 3D render sheen" -> *Affirmative brief:* "unretouched matte cotton weave and raw plaster grain on 35mm Kodak Portra 400."
   - *Forbidden:* "artificial rim lights / neon gradients" -> *Affirmative brief:* "single overcast window key light at 5200K with dark unlit resting shadows."
2. **Optics & Materiality Binding:** Every brand aesthetic constitution must explicitly declare medium, paper/surface texture, and lens optics so generations stay physically anchored across shots.
