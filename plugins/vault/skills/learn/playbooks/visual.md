# Playbook: Visual intuition

Generate publication-quality scientific visuals that build spatial intuition, following Grant Sanderson's pedagogical principles. Every diagram answers a motivating question, shows the misconception first, then resolves it with the geometric invariant.

**Composition:** Produces visual assets for `decompose.md` Section 4 (Visual Evidence) and any vault note that needs a figure.

## Modalities

### Track 1: Static Vector Graphics (Default)
Python matplotlib with the vault's dark-mode theme. Zero external dependencies. Generates 300-DPI PNG/SVG in `<note-dir>/attachments/`.

**CLI tool available** — run `render_3b1b.py --help` for built-in diagram types:
```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/learn/scripts/render_3b1b.py" decision-boundary -o attachments/svm_3b1b.png
python3 "${CLAUDE_PLUGIN_ROOT}/skills/learn/scripts/render_3b1b.py" loss-landscape -o attachments/optim_3b1b.png
python3 "${CLAUDE_PLUGIN_ROOT}/skills/learn/scripts/render_3b1b.py" function-plot --expr "np.sin(x)/x" -o attachments/sinc.png
```

For custom plots, import the theme as a library:
```python
from theme import CYAN, AMBER, VIOLET, GREEN, RED, apply_theme, save, halo
```

### Track 2: Manim CE Animation (On-Demand)
Full animated explainers rendered as MP4. Requires `pip install manim` + FFmpeg.

Before writing any scene, read `../references/visual/manim-guardrails.md` for crash-prevention rules.

Render workflow: low quality for iteration, high quality for final output:
```bash
manim -pql scene.py SceneName    # iterate
manim -qh scene.py SceneName     # final
```

## Before Rendering: The 3-Step Design Pass

Every diagram must pass this cognitive check before any code is written:

1. **Motivating Question** — What single question does this diagram answer?
2. **Misconception First** — If `study_cli.py radar` lists this concept as weak or a recent verdict shows the misconception, depict the flawed intuition first.
3. **Invariant Resolution** — Render the correct geometric object with strict color constancy.

Full checklist: `../references/visual/rules/pedagogy-checklist.md`

## Validation Loop

1. Render at low quality or preview.
2. Check: Does the diagram answer the motivating question? Is every label legible? Do colors match their semantic roles?
3. Fix any issues.
4. Render at full quality (300 DPI / `-qh`).

## Rules & References

- [`rules/color-palette.md`](../references/visual/rules/color-palette.md) — Design principles governing the theme (WCAG contrast, semantic permanence, OKLCH spacing). Hex values live in `scripts/theme.py`.
- [`rules/pedagogy-checklist.md`](../references/visual/rules/pedagogy-checklist.md) — Grant Sanderson's 6-point intuition verification battery.
- [`rules/domain-patterns.md`](../references/visual/rules/domain-patterns.md) — 28 reusable diagram archetypes across ML, linear algebra, calculus, probability, and algorithms.
- [`references/manim-guardrails.md`](../references/visual/manim-guardrails.md) — Crash-prevention rules for Manim CE scenes.

## Failure Modes

- **No matplotlib installed:** Should not happen (ships with Python). If missing: `pip install matplotlib`.
- **Manim not installed:** Report to user, offer Track 1 as fallback or run `pip install manim`.
- **Label illegibility:** Always apply `halo()` path effects. Never use colored text on dark canvas — accent colors are for geometry only.
- **Palette drift:** Never hardcode hex values. Always import from `../scripts/theme.py`.
