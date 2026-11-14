# Studio StyleMatrix Extraction

In multimodal production pipelines (such as `plugins/studio`), an aesthetic movement directly conditions downstream generative pipelines (`prompt-director`, `image-pipeline`, `video-pipeline`).

When extracting structured creative direction assets from a visual design philosophy, append a structured **StyleMatrix** block fenced in `yaml` to the philosophy `.md` file:

```yaml
style_matrix:
  movement: "Moebius Ligne Claire"
  palette_primary: ["#F4E8C1", "#5BB0BA"]     # Desert sand, turquoise wash
  palette_accent: ["#E76F51", "#9B5DE5"]      # Terracotta, lilac
  contrast_curve: "low-contrast, soft pastels, zero crushed blacks"
  medium: "1970s Franco-Belgian graphic novel illustration"
  paper_or_texture: "matte heavy cotton rag with subtle ink absorbency"
  linework_or_render: "uniform black ink ligne claire outlines, delicate cross-hatching"
  lens_optics: "wide-angle panoramic vista with crisp edge-to-edge sharpness"
  lighting_doctrine: "diffused pale daylight, zero specular highlights, soft atmospheric haze"
  negative_constraints:
    - "no plastic 3D CGI gloss"
    - "no digital gradients or airbrushed shading"
    - "no oversaturated neon primaries"
    - "no photorealistic lens blur or shallow depth of field"
```

This block matches the canonical `StyleMatrix` dataclass in `plugins/studio/scripts/lib/contracts.py` and binds negative constraints and visual tokens into downstream brief authoring.
