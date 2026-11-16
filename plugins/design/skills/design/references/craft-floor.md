<!--
VENDORED: adapted from upstream; re-derive rather than patching blindly.
  Source:    https://github.com/pbakaus/impeccable
  Path:      skill/reference/craft-floor.md
  Commit:    831cabee8b4bc1a2b66e5ae22003e9a19b57d464  (2026-09-05)
  Author:    Paul Bakaus <paul.bakaus@gmail.com>
  License:   Apache-2.0
  Adapted:   plugins/design/skills/design/references/craft-floor.md: condensed into Verification Checklist and Refusals while keeping upstream rule tags
  Deviation: 73 lines: condensed prose and merged codex/gemini sections while keeping rule tags
-->

# Craft Floor

Mechanical baselines and refusals. The craft floor holds the mechanics; it never picks the direction. Spend the page on the committed world, not on category clichés.

## Verification Checklist

These are checks on the built result, not intentions.

- **Contrast:** Body and placeholder text $\ge$ 4.5:1, large text $\ge$ 3:1. On colored surfaces tint secondary text from hue or foreground; never dead gray. <!-- rule:skill-color-verify-contrast -->
- **Depth:** Shadows carry an offset and soft blur. Zero-offset colored halos are decoration. Declare elevation once: border or shadow, never a 1px border under a wide soft shadow (ghost card). <!-- rule:skill-color-no-glow-halo --> <!-- rule:skill-ban-codex-ghost-card -->
- **Spacing:** Tight groups, generous separation, more space above a heading than below it. Compute and verify token rhythm. <!-- rule:skill-layout-spacing-rhythm -->
- **Type Scale:** Body measure 65–75ch, tracking floor -0.04em (-0.02em to -0.03em reads cleaner). Obvious scale and weight steps. Calibrate display sizes against `references/FINDINGS.md` (49px median display, 4.0 display:body ratio) rather than inflated stereotypes. <!-- rule:skill-typo-floor --> <!-- rule:skill-ban-text-overflow -->
- **Motion:** One authored moment, not scattered transitions on every element. Exponential ease-out from an already-visible default. Transitions $\le$ 4 distinct durations per surface. <!-- rule:skill-motion-floor --> <!-- rule:skill-motion-materials-palette --> <!-- rule:skill-motion-no-section-fade -->
- **States:** Every interactive element defines hover, focus-visible, active, disabled, loading, and empty states. Keyboard focus ring themed from palette. <!-- rule:skill-floor-shipping -->
- **Browser Surfaces:** Themed text selection, custom scrollbars, focus rings, caret color, and tabular numbers (`font-variant-numeric: tabular-nums`). <!-- rule:skill-craft-browser-surfaces -->
- **Copy:** Interface copy uses the product's domain language. Controls name specific actions; errors name the root problem and recovery path. <!-- rule:skill-copy-design-material -->

## Refusals (Clichés to Ban)

These category defaults indicate unthinking habits. Delete or rewrite them:

- **Lazy Card Scaffolding:** Same-size cards of icon + heading + body as page structure. Nested cards are always wrong. <!-- rule:skill-ban-identical-card-grids --> <!-- rule:skill-layout-cards-lazy -->
- **Kickers / Eyebrows:** Small uppercase or pill tags immediately above headings. Delete the kicker and let the heading carry its own weight. <!-- rule:skill-ban-eyebrow-on-every-section -->
- **Hero-Metric Template:** Giant number + small label + supporting stat + accent pill. <!-- rule:skill-ban-hero-metric -->
- **Gradient Text:** Cheap substitute for typography. Create contrast through weight, scale, or color. <!-- rule:skill-ban-gradient-text -->
- **Gratuitous Glassmorphism:** Backdrop blur used as default decoration rather than intentional layering over high-contrast content. <!-- rule:skill-ban-glassmorphism-default -->
- **Side-Stripe Borders:** Colored `border-left` or `border-right` $>1\text{px}$ on cards, callouts, or alerts. <!-- rule:skill-ban-side-stripe-borders -->
- **Hard Block Shadows:** `box-shadow: 4px 4px 0` outside authentic neobrutalist designs. <!-- rule:skill-ban-hard-offset-shadow -->
- **Generic Grids & Codex Stripes:** `repeating-linear-gradient` stripes or arbitrary two-axis grid overlays without an underlying canvas, blueprint, or measurement tool. <!-- rule:skill-ban-codex-stripes --> <!-- rule:skill-ban-codex-grid-backgrounds -->
- **Generic Display Stacks:** Hardcoding Geist, Clash Display, or PP Editorial New as default "premium" fonts. Measured reality: 211 display families across 231 award sites, 198 appearing once. Use distinctive typography suited to the domain. <!-- rule:skill-ban-system-display-face -->
- **Hover Animations on Images:** Never animate an image on hover; provide feedback to the container or control. <!-- rule:skill-interaction-gemini-no-image-hover -->
