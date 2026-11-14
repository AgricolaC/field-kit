---
name: animate
description: "Choreograph fluid animations, spring physics, layout transitions, and micro-interactions."
disable-model-invocation: true
---

# Design Engineering: Animation & Motion

Operational framework for choreographing fluid UI animations, spring physics, and interactive layout transitions.

---

## 1. The Animation Decision Framework

Before animating any UI element, classify invocation frequency:

| Frequency | Action | Example |
| :--- | :--- | :--- |
| **100+ times/day** | **No animation. Ever.** | Command palettes, keyboard shortcuts, modal close on Esc. |
| **Tens of times/day** | Minimal / under 150ms | Hover states, tab switches, list navigation. |
| **Occasional** | Standard 180–300ms | Dialogs, sheet drawers, notification toasts. |
| **Rare / First-time** | Delight / 300–500ms | Onboarding reveals, success celebrations. |

---

## 2. Motion Invariants

1. **Zero Keyboard Animation:** Never delay keyboard-initiated actions with transitions. The interface must respond instantaneously.
2. **Never Animate from `scale(0)`:** Real-world objects do not appear from a point. Scale from `scale(0.95)` with opacity fade.
3. **Ban `ease-in` for UI Entrances:** `ease-in` delays the initial motion and feels sluggish. Use punchy `ease-out` or springs.
4. **No `transition: all`:** Explicitly declare animated properties (`transform`, `opacity`) to avoid layout thrashing and paint bugs.
5. **Always Respect Reduced Motion:**
   ```css
   @media (prefers-reduced-motion: reduce) {
     *, *::before, *::after {
       animation-duration: 0.01ms !important;
       transition-duration: 0.01ms !important;
     }
   }
   ```
6. **Popovers Scale from Trigger:** Popovers and dropdowns must scale from their trigger anchor (`transform-origin: var(--radix-popover-content-transform-origin)`). Only viewport-centered modals scale from center.

---

## 3. Physics & Curve Tokens

### Easing Curves (Custom over Defaults)
```css
/* Punchy ease-out for dropdowns and popovers */
--ease-out: cubic-bezier(0.23, 1, 0.32, 1);

/* Natural ease-in-out for on-screen layout translation */
--ease-in-out: cubic-bezier(0.77, 0, 0.175, 1);

/* iOS drawer gesture curve */
--ease-drawer: cubic-bezier(0.32, 0.72, 0, 1);
```

### Spring Configurations (Motion / Framer Motion)
- **Interactive UI Elements (Responsive & Settled):**
  `{ type: "spring", duration: 0.4, bounce: 0.1 }`
- **Gestures & Drag-to-Dismiss (Momentum & Recovery):**
  `{ type: "spring", mass: 1, stiffness: 120, damping: 14 }`

### Tactile Feedback
- **Active Button Press:** `transform: scale(0.97)` with `120ms` ease-out transition.

---

## 4. Code Review Rubric

When auditing motion implementation, format findings in a single table:

| Before | After | Why |
| :--- | :--- | :--- |
| `transition: all 300ms` | `transition: transform 180ms var(--ease-out)` | Avoid animating unneeded properties; keep under 200ms. |
| `transform: scale(0)` | `transform: scale(0.95); opacity: 0` | Natural entrance without point-collapse illusion. |
| `transition: 250ms ease-in` | `transition: 180ms var(--ease-out)` | Eliminate entrance delay. |
