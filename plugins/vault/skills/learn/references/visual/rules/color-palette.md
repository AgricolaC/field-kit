# Visual Theme — Design Principles

> **Single source of truth:** All hex values live in `scripts/theme.py`. This file defines the *principles* those values satisfy. If a color changes, it must still satisfy every constraint below.

## Non-Negotiable Constraints

### 1. WCAG AAA Contrast (≥7:1)
All primary text must achieve ≥7:1 contrast ratio against the canvas background. Secondary text (axis ticks, legends) must achieve ≥4.5:1 (WCAG AA). No exceptions — legibility is not negotiable.

### 2. Semantic Permanence (Color Constancy)
A mathematical entity never changes color across diagrams, notes, or scenes. The viewer learns the mapping once and decodes every diagram without a legend:

| Role | Semantic | Example |
|---|---|---|
| **Cyan** | Positive / prediction / basis î | Class +1 data points, forward-pass arrows |
| **Amber** | Negative / penalty / basis ĵ | Class −1 data points, slack penalty ξ |
| **Violet** | Manifold / boundary / latent | Separating hyperplane, latent space axes |
| **Green** | Optimal / ground truth / zero error | Global minimum, Bayes risk R*, calibrated |
| **Red** | Error / barrier / misconception | Gradient vector, non-separable collision |

### 3. Perceptual Distinctness (≥30° OKLCH hue spacing)
Accent colors are spaced ≥30° apart in OKLCH hue space, ensuring they remain distinguishable under deuteranopia and protanopia. This is verified, not assumed.

## Typography Rules

1. **All math is pure white.** Never render formulas or annotations in colored text on dark canvas. Accent colors are for **geometry** (lines, regions, arrows), never for **text**.
2. **Black halo on every label.** Any text near grid lines, vectors, or data points carries a `path_effects.withStroke` halo to prevent stem dissolution.
3. **Sans-serif thick stems.** Use `dejavusans` mathtext — Computer Modern hairline serifs wash out on high-DPI dark backgrounds.
4. **Formula callouts in cards.** Important equations sit inside bordered card containers (`facecolor=CARD, edgecolor=accent`) for visual hierarchy.
5. **Secondary labels in silver.** Axis ticks and minor annotations use the dim text tone, never muted grey.

## Layout Contracts

### FULL_CENTER
Single focal diagram centered on canvas. Maximum negative space. Use for the first frame of any build-up sequence.

### SPLIT_SCREEN
Two panels side by side: left shows the misconception or failure case, right shows the correct invariant. Use for before/after or comparison visuals.

### BUILD_UP
Progressive density ramp: start sparse, add elements across narrative layers. Never present a finished crowded diagram all at once.

## Using the Theme

```python
# Import — never copy hex values
from theme import CYAN, AMBER, VIOLET, GREEN, RED, apply_theme, save, halo, badge

fig, ax = plt.subplots(figsize=(8, 6))
apply_theme(fig, ax)

# ... plot using semantic color names ...

save(fig, "attachments/my_visual_3b1b.png")
```
