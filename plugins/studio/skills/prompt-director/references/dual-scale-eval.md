# The Dual-Scale Visual Evaluation Protocol

A practical, two-scale inspection workflow for evaluating AI-generated artwork, separating macro structural design from micro surface physics.

---

## 1. Scale 1: Thumbnail Scale (Macro Design & Hierarchy)

View the image downscaled to **128px–256px** or squint to blur fine detail.

### The Macro Checklist
- [ ] **Single Dominant Focal Point:** Does the eye immediately lock onto one primary subject within 500ms?
- [ ] **Silhouette Readability:** Does the primary subject have a distinct, readable silhouette against the background?
- [ ] **Negative Space Ratio:** Does negative space occupy at least 30–50% of the canvas to give the composition breathing room?
- [ ] **Value & Contrast Structure:** Does the image work as a pure 3-value graphic (light, midtone, dark), or is it a gray soup of uniform local contrast?
- [ ] **Reading Order:** If typography is present, does the visual hierarchy follow a clean top-to-bottom or focal-to-secondary flow?

> **Rule:** If the image fails at thumbnail scale, *do not touch texture or prompts for micro-detail*. Fix the camera focal length, subject scale, or negative space first.

---

## 2. Scale 2: Full-Resolution Scale (Micro Physics & Material Authenticity)

Inspect the image at **100% 1:1 pixel crop** across four diagnostic zones:
1. **Focal Zone:** The primary subject's surface (skin, eyes, face, or product centerpiece).
2. **Material Transition Zone:** Where two different physical materials meet (e.g., collar fabric against skin, or metal buckle against oiled leather).
3. **High-Contrast Silhouette Edge:** The border between subject and background.
4. **Deep Shadow Pocket:** The deepest unlit recess of the scene.

### The Micro Checklist
- [ ] **Material Differentiation:** Does stone look porous, fabric look woven, and skin look organic? Or do they share the same universal plastic sheen?
- [ ] **Zero Rim-Light Bleed:** Are the subject's edges free from unmotivated glowing outlines, neon halos, or white pixel fringe?
- [ ] **Resting Shadows:** Do shadow pockets rest in natural, quiet darkness without artificial HDR fill noise or fake specular speckles?
- [ ] **Controlled Microcontrast:** Are organic surfaces free from the hyper-sharpened metallic or wet-look artifact?
- [ ] **Medium Integrity:** Does the image consistently respect the chosen medium (e.g., authentic film grain vs. digital sharpening halos)?

---

## 3. Operational Automation: `studio:inspect-image`

To execute this evaluation deterministically without manual cropping:

```bash
plugins/studio/scripts/inspect-image <path_to_image> --output <review_dir>
```

This CLI extracts:
1. `thumbnail_256.png`: Downsampled macro view.
2. `luminance_mask.png`: High-contrast threshold showing raw graphic values and silhouette.
3. `crop_focal.png`: 1:1 center crop.
4. `crop_edge.png`: 1:1 boundary crop checking for glowing rim lights.
5. `review.html`: Side-by-side interactive Art Director Sheet rendered via T3 Code `html_render`.
