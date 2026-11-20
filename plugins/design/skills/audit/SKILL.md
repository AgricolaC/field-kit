---
name: audit
description: Run systematic technical quality audits across accessibility (WCAG AA), performance, theming, Web Interface Guidelines, and technical SEO metadata.
---

<!--
Derived from https://github.com/pbakaus/impeccable (commit 831cabee8b4bc1a2b66e5ae22003e9a19b57d464)
and design:audit
License: Apache-2.0 / MIT
Adapted for field-kit by Antigravity
-->

# Design & Interface Audit

Run systematic, verifiable technical quality checks on frontend surfaces. This is an objective code and DOM audit, not a subjective critique. Document issues with exact file and line references.

## 1. Five-Dimension Diagnostic Scan

### A. Accessibility (A11y & WCAG AA)
- **Contrast Ratios:** Text < 4.5:1 (normal) or < 3:1 (large text $\ge$ 18pt / 24px). Placeholder text < 4.5:1.
- **Keyboard Navigation:** Tab stops in logical reading order; interactive controls focusable with visible, themed focus indicators (`:focus-visible`). No keyboard traps.
- **Semantic Structure:** Headings form a strict tree (`h1` -> `h2` -> `h3`). Form fields explicitly linked to `<label>` tags with matching `id`/`for`.
- **ARIA & Landmarks:** Meaningful `aria-label` or `aria-labelledby` on icon-only buttons. Landmark elements (`<main>`, `<nav>`, `<header>`, `<footer>`).
- **Reduced Motion:** Respect `@media (prefers-reduced-motion: reduce)` with functional, non-disorienting fallbacks.

### B. Performance & Rendering
- **Animation Safety:** Animate only composite properties (`transform`, `opacity`). Never animate `width`, `height`, `margin`, `padding`, or `top`/`left`.
- **Heavy Filters:** Avoid unbounded `backdrop-filter: blur(...)` or stacked blurred shadows across multiple nested layers.
- **Image Optimization:** Explicit `width` and `height` attributes to prevent Cumulative Layout Shift (CLS). `loading="lazy"` on below-the-fold assets.

### C. Theming & Design Tokens
- **Hard-Coded Values:** Flag arbitrary hex/rgb colors outside designated token variables or Tailwind utility config.
- **Dark Mode Invariance:** Test contrast parity in both light and dark modes. Check for illegible dark-on-dark text or inverted borders.
- **Elevation Consistency:** Shadows and borders derived from shared elevation tokens, avoiding arbitrary ad-hoc shadows.

### D. Responsive & Touch Ergonomics
- **Touch Targets:** Minimum $44 \times 44\text{px}$ touch targets for all mobile interactive controls.
- **Viewport Bounds:** No horizontal overflow (`overflow-x: hidden` bands). Text wrap handled gracefully without truncating essential controls.
- **Dynamic Viewports:** Use `min-h-[100dvh]` or `100svh` instead of `100vh` on mobile to avoid Safari toolbar jumping.

### E. Web Interface Guidelines Compliance
- Review against upstream Web Interface Guidelines:
  - Immediate tactile feedback on button press (`:active`).
  - Loading states using skeletons instead of blank spinners.
  - Empty states guiding the user toward recovery.

### F. Technical SEO & Metadata
- For public web apps, load [`references/seo-technical.md`](references/seo-technical.md) to audit `metadataBase`, canonical URLs, dynamic `sitemap` / `robots`, OpenGraph cards, and anti-doorway routing hygiene.

---

## 2. Audit Output Format

Report all findings in compact `file:line` format:

```markdown
### Summary
- Accessibility: [Score 0-4]
- Performance: [Score 0-4]
- Theming: [Score 0-4]
- Responsiveness: [Score 0-4]

### Findings
- `path/to/Component.tsx:42`: Contrast ratio 2.8:1 on secondary text (fails WCAG AA 4.5:1)
- `path/to/Button.tsx:18`: Missing `:focus-visible` styling; outline removed without replacement
- `path/to/Hero.tsx:105`: Animating layout property `height` during expand/collapse; use grid or transform
```
