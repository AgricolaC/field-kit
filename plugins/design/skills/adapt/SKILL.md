---
name: adapt
description: Design responsive layouts, mobile touch ergonomics, safe-area insets, and adaptive screen flows.
disable-model-invocation: true
---

<!--
Derived from design:adapt, design:adapt,
and https://github.com/pbakaus/impeccable (commit 831cabee8b4bc1a2b66e5ae22003e9a19b57d464)
License: Apache-2.0 / MIT
Adapted for field-kit by Antigravity
-->

# Adaptive & Mobile Design

Engineering responsive, tactile mobile interactions for web, PWA, and hybrid applications. Enforces touch ergonomics, multi-touch handling, gesture physics, safe-area insets, and adaptive layout transitions.

---

## 1. Touch Ergonomics & Hitboxes

- **Minimum Touch Hitbox:** $44 \times 44\text{px}$ (iOS HIG) or $48 \times 48\text{px}$ (Android Material).
- **Hit Target Expansion:** If visual glyphs or indicators are smaller than $44\text{px}$, expand the hit area with pseudo-elements:
  ```css
  .touch-target-expand {
    position: relative;
  }
  .touch-target-expand::after {
    content: '';
    position: absolute;
    inset: -10px;
  }
  ```
- **Touch Action Hygiene:** Prevent unwanted double-tap zoom or gesture hijacking on custom interactive surfaces:
  ```css
  .gesture-surface {
    touch-action: pan-y pinch-zoom;
    -webkit-tap-highlight-color: transparent;
    user-select: none;
  }
  ```

---

## 2. Safe Areas & Viewport Bounds

Always configure `viewport-fit=cover` to account for dynamic islands, device notches, and home indicators:

```html
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
```

Apply standard safe-area environment variables:
```css
:root {
  --sat: env(safe-area-inset-top, 0px);
  --sab: env(safe-area-inset-bottom, 0px);
  --sal: env(safe-area-inset-left, 0px);
  --sar: env(safe-area-inset-right, 0px);
}

.bottom-nav {
  padding-bottom: max(16px, var(--sab));
}
```

*Note on Mobile Viewports:* Never use `h-screen` or `100vh` on mobile, which causes jumping when browser chrome appears/disappears. Use `min-h-[100dvh]` or `100svh`.

---

## 3. Adaptive Layouts & Structural Collapse

- **Structural Collapse over Fluid Shrinkage:** Above `md:` viewports, asymmetric grids, Bento boxes, or multi-column layouts apply. Below `768px`, collapse to a full-width vertical stack (`grid-cols-1`, `gap-6`, `px-4`) rather than squeezing columns.
- **Rotation / Offset Reset:** Remove negative margins and slight rotation angles (`-2deg`/`3deg`) on mobile to prevent accidental touch collisions.
- **Horizontal Scroll Carousels:** For dense card groups on small screens, convert vertical stacks to smooth horizontal scrolling lists with snap alignment:
  ```css
  .mobile-carousel {
    display: flex;
    overflow-x: auto;
    scroll-snap-type: x mandatory;
    -webkit-overflow-scrolling: touch;
  }
  .mobile-carousel > * {
    scroll-snap-align: start;
    flex-shrink: 0;
  }
  ```

---

## 4. Mobile App Workflows & Sleek API Integration

When generating or iterating on complete mobile application flows via the Sleek API:
- Requires `SLEEK_API_KEY` in environment.
- Base URL: `https://sleek.design/api/v1`
- Use bearer auth: `Authorization: Bearer $SLEEK_API_KEY`.
- Generates rendered mobile screen components and UI design assets.
