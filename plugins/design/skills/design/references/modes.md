<!--
Derived from https://github.com/pbakaus/impeccable (commit 831cabee8b4bc1a2b66e5ae22003e9a19b57d464)
Original Author: Paul Bakaus <paul.bakaus@gmail.com> | License: Apache-2.0
Adapted for field-kit by Antigravity
-->

# Surface Modes

Choose the mode **per surface, not per product**. A single application contains multiple distinct surfaces: an onboarding welcome screen is Persuade; the main workspace is Operate; documentation is Read; an interactive demo is Experience.

## 1. Persuade
- **Surfaces:** Landing pages, marketing sites, hero sections, conversion surfaces, onboarding welcome screens.
- **Priority:** Point of view, authentic visual character, emotional engagement, conversion clarity.
- **Calibration (from `references/FINDINGS.md`):**
  - Median display size: 49px (ratio 4.0 over body).
  - Regular weight (400) beats bold 3:1 on award-level sites.
  - Authentic display faces: distinctiveness is the convention, not generic font stacks.
  - Motion: 1–4 authored moments with exponential ease-out.

## 2. Operate
- **Surfaces:** Application interfaces, admin dashboards, data tables, settings, tooling, editors.
- **Priority:** Earned familiarity, high density, clarity of state, ergonomic keyboard and pointer navigation.
- **Rules:**
  - Standard sans-serif family carrying headings, controls, body, and tabular numbers.
  - Fixed rem scale (not fluid clamp typography). Tighter ratio (1.125–1.2).
  - Full interactive state matrices: default, hover, focus-visible, active, disabled, loading (skeleton), empty, error.
  - Accent colors reserved strictly for primary actions and active selections.

## 3. Read
- **Surfaces:** Technical documentation, knowledge bases, long-form articles, policy pages.
- **Priority:** Maximum legibility, effortless scanning, cognitive flow, scannable hierarchies.
- **Rules:**
  - Prose line length strictly bounded to 65–75ch.
  - High-contrast body text ($\ge 4.5:1$).
  - Clear heading elevation and predictable anchor navigation.
  - Quiet transitions; no gratuitous animation that distracts reading focus.

## 4. Experience
- **Surfaces:** Creative showcases, interactive playgrounds, portfolio highlights, 3D/canvas environments.
- **Priority:** Immersion, craft expression, tactile responsiveness, sensory feedback.
- **Rules:**
  - Uses [`references/animate.md`](animate.md) for spring dynamics and purposeful motion (use `studio:openfilm` for bespoke motion-video renders).
  - High-framerate interaction loops with graceful fallbacks.
  - Accompanied by subtle micro-interactions via [`references/delight.md`](delight.md).
