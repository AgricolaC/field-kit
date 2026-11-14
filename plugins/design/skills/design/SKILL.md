---
name: design
description: "When designing or critiquing user interfaces, visual hierarchy, typography, and motion."
---

<!--
Derived from https://github.com/pbakaus/impeccable (commit 831cabee8b4bc1a2b66e5ae22003e9a19b57d464)
and https://github.com/BarryThrill/design-measure (commit 58a6a5f4414c944ad971b22a934ea88b9b206580)
Original Authors: Paul Bakaus <paul.bakaus@gmail.com>, Barry Aljawari <barry.aljawari@gmail.com>
Licenses: Apache-2.0 / MIT
Adapted for field-kit by Antigravity
-->

# Design

Craft leads and supplies execution; measured reality calibrates what "ambitious" points at.

A design system is neither a rigid template nor an ungrounded gallery stereotype. Award-winning digital craft is quieter, more restrained, and more distinctive than generic gallery clones.

---

## Measured Calibration (Ground Truth)

Before setting scale, rhythm, or type, calibrate against empirical measurements from 350 award sites (see [`references/FINDINGS.md`](references/FINDINGS.md)):

| Metric | Measured Ceiling | Daily Cliché | Calibration Rule |
|---|---|---|---|
| **Display Size** | **49px** median | 80px | The heading speaks for itself; scale without shouting <!-- rule:skill-typo-scale-calibrated --> |
| **Display:Body Ratio** | **4.0** | 5.6 | Avoid inflated hierarchy leaps <!-- rule:skill-typo-ratio-calibrated --> |
| **Display Weight** | **400** (Regular beats Bold 3:1) | 700 / 900 Black | Elegance comes from posture and face, not blunt boldness <!-- rule:skill-typo-weight-calibrated --> |
| **Transitions** | $\le$ **4** distinct durations | 5+ | One authored moment; avoid scattered micro-durations <!-- rule:skill-motion-durations-calibrated --> |
| **Font Distinctiveness**| 211 faces across 231 sites (198 unique) | Geist, Clash Display, PP Editorial | Choose fonts authentic to the subject; avoid generic font stacks <!-- rule:skill-ban-system-display-face --> |

*Note on aesthetics:* Taste is not gameable. Do not invent an artificial "aesthetic score". Run headless measurement tools in `scripts/` to verify concrete properties (states, contrast, type, motion).

---

## Surface Modes

Select the mode **per surface, not per product** (detailed in [`references/modes.md`](references/modes.md)):

1. **Persuade:** Landing pages, marketing surfaces, hero sections, onboarding welcomes. High craft, emotional resonance, measured restraint, authentic character.
2. **Operate:** Applications, admin consoles, editors, data tables. High information density, keyboard navigation, full state matrices (default, hover, focus-visible, active, disabled, loading skeleton, empty, error).
3. **Read:** Documentation, technical guides, knowledge bases. Bound line length to 65–75ch, contrast $\ge$ 4.5:1, scannable hierarchies.
4. **Experience:** Interactive playgrounds, portfolio highlights, 3D worlds. Immersive spatial dynamics powered by canvas or shaders.

---

## Craft Floor & Bans

Full rules in [`references/craft-floor.md`](references/craft-floor.md). Core invariants:

- **Banned Clichés:**
  - **No Eyebrow Kickers:** Do not precede headings with tiny uppercase badges or pill tags (`<!-- rule:skill-ban-eyebrow-on-every-section -->`). Let headings carry their own weight.
  - **No Lazy Card Grids:** Avoid identical 3-column card grids of icon + title + body (`<!-- rule:skill-ban-identical-card-grids -->`).
  - **No Nested Cards:** Never nest a card inside another card (`<!-- rule:skill-layout-cards-lazy -->`).
  - **No Gradient Text:** Replace gradient text with authentic typographic contrast (`<!-- rule:skill-ban-gradient-text -->`).
  - **No Arbitrary Glassmorphism:** Glass and backdrop-blur are functional layers, not default wallpaper (`<!-- rule:skill-ban-glassmorphism-default -->`).
  - **No Side-Stripe Borders:** No colored vertical borders on cards or callouts (`<!-- rule:skill-ban-side-stripe-borders -->`).
- **Required Verification:**
  - **Color Contrast:** Text $\ge$ 4.5:1, large text $\ge$ 3:1 (`<!-- rule:skill-color-verify-contrast -->`).
  - **Interactive States:** Every button and control must implement hover, focus-visible, and active states (`<!-- rule:skill-floor-shipping -->`).
  - **Browser Surfaces:** Theme scrollbars, focus rings, and selection to match the palette (`<!-- rule:skill-craft-browser-surfaces -->`).

---

## Command Playbooks

When a task requires specialized execution, invoke explicit command playbooks:

- [`animate`](../animate/SKILL.md): Motion choreography, spring physics, and fluid transitions (`/design:animate`).
- [`overdrive`](../overdrive/SKILL.md): Canvas, shaders, Three.js, and WebGL rendering (`/design:overdrive`).
- [`extract`](../extract/SKILL.md): Design system token and component extraction (`/design:extract`).
- [`delight`](../delight/SKILL.md): UI sound design and micro-haptics (`/design:delight`).
- [`audit`](../audit/SKILL.md): Heuristic evaluation, accessibility, and visual audits (`/design:audit`).
- [`adapt`](../adapt/SKILL.md): Mobile viewports, touch ergonomics, and responsive layout (`/design:adapt`).
- [`agent-browser`](../agent-browser/SKILL.md): Headless Chrome CDP automation for live visual verification (`/design:agent-browser`).

---

## Verification & Measurement Tools

Headless validation tools in `scripts/`:
```bash
# Verify interactive states (hover, focus-visible, active)
node plugins/design/skills/design/scripts/check-states.mjs <url>

# Measure typography scales against 49px / 4.0 ratio ceiling
node plugins/design/skills/design/scripts/measure-type.mjs --urls <url>

# Measure transition durations and easing curves
node plugins/design/skills/design/scripts/measure-motion.mjs --urls <url>

# Capture motion contact sheets
node plugins/design/skills/design/scripts/capture-motion.mjs --urls <url> --out /tmp/motion
```
