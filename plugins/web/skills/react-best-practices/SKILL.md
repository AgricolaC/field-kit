---
name: react-best-practices
description: "Quality review checklist for TSX components covering performance, hooks, and clean composition."
---

# React Best Practices & Performance Optimization

Comprehensive performance optimization guide for React and Next.js applications, covering 64 rules across 8 impact categories.

---

## When to Apply

Reference these guidelines when:
- Writing new React components or Next.js App Router pages
- Implementing asynchronous data fetching (client or server-side)
- Reviewing code for re-render bottlenecks or hydration errors
- Optimizing bundle size and import trees

---

## Rule Categories by Priority

| Priority | Category | Impact | Prefix | Focus |
| :---: | :--- | :---: | :---: | :--- |
| **1** | **Eliminating Waterfalls** | CRITICAL | `async-` | Parallelizing fetches with `Promise.all`, streaming Suspense boundaries. |
| **2** | **Bundle Size Optimization** | CRITICAL | `bundle-` | Direct component imports (banning barrel files), dynamic code splitting. |
| **3** | **Server-Side Performance** | HIGH | `server-` | `React.cache()` request deduplication, minimizing RSC prop serialization. |
| **4** | **Client-Side Data Fetching** | MEDIUM-HIGH | `client-` | SWR/TanStack query deduplication, passive scroll listeners. |
| **5** | **Re-render Optimization** | MEDIUM | `rerender-` | Primitive effect dependencies, derived state without effects, deferred values. |
| **6** | **Rendering Performance** | MEDIUM | `rendering-` | Content-visibility on lists, hoist static JSX, ternary over `&&` conditionals. |
| **7** | **JavaScript Performance** | LOW-MEDIUM | `js-` | Map/Set lookups, loop hoisting, `toSorted()` immutability. |
| **8** | **Advanced Patterns** | LOW | `advanced-` | `useLatest` callback refs, app-level single init. |

---

## Core Rule Index

### 1. Eliminating Waterfalls (CRITICAL)
- `async-defer-await` — Move await calls into conditional branches where actually consumed.
- `async-parallel` — Use `Promise.all()` for independent data fetches.
- `async-suspense-boundaries` — Wrap streaming server components in Suspense with localized skeletons.

### 2. Bundle Size Optimization (CRITICAL)
- `bundle-barrel-imports` — Import directly from specific component paths to enable aggressive tree-shaking.
- `bundle-dynamic-imports` — Use `next/dynamic` or `React.lazy` for heavy modals, charts, and rich text editors.
- `bundle-defer-third-party` — Defer tracking, analytics, and non-critical SDKs until after hydration.

### 3. Server-Side Performance (HIGH)
- `server-auth-actions` — Always verify authentication and permissions inside Server Actions.
- `server-cache-react` — Wrap per-request fetchers in `React.cache()` for automatic deduplication.
- `server-serialization` — Strip database models down to client-consumed fields before crossing the RSC boundary.

### 4. Re-render Optimization (MEDIUM)
- `rerender-derived-state` — Compute values synchronously during render instead of syncing in `useEffect`.
- `rerender-dependencies` — Pass primitive values into hook dependency arrays instead of raw objects.
- `rerender-functional-setstate` — Use `setState(prev => ...)` to avoid closing over stale state in callbacks.

### 5. Rendering Performance (MEDIUM)
- `rendering-conditional-render` — Use ternary `condition ? <Component /> : null` instead of `condition && <Component />` to prevent zero leaks.
- `rendering-content-visibility` — Apply `content-visibility: auto` on off-screen list items.
