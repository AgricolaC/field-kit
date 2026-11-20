---
name: web
description: "Live-docs-first web engineering hub for React, Next.js, TypeScript, and Vercel stacks plus timeless security, payment, and client/server trust-boundary invariants."
disable-model-invocation: true
---

# Web Architecture & Invariant Hub

Framework APIs shift faster than static skill snapshots. **Never code against memorized or vendored Next.js, React, Vercel, or Zod versions.** Inspect the repo's exact installed versions first, read live primary docs, and enforce timeless security, payment, and data-boundary invariants.

---

## 1. Live-Docs-First Protocol (Mandatory Before Writing Framework Code)

1. **Pin Installed Versions First:** Read `package.json` and the active lockfile (`package-lock.json`, `pnpm-lock.yaml`, `yarn.lock`, `bun.lock`) to record exact major/minor versions of `next`, `react`, `react-dom`, `typescript`, `zod`, `stripe`, and deployment SDKs.
2. **Inspect Local Installed Truth:** Check `node_modules/<pkg>/package.json`, `.d.ts` type definitions, and shipped `docs/` or `README.md` before guessing exports, hook signatures, or App Router conventions (`app/` vs `src/app/`, async `params`/`cookies`/`headers`, caching defaults).
3. **Consult Live Official Docs / `llms.txt`:** When local types do not settle behavior (migration changes, middleware/proxy semantics, caching directives, SDK webhooks), fetch the official current documentation or `llms.txt` (e.g., `nextjs.org/docs`, `react.dev`, `vercel.com/docs`, `zod.dev`, `docs.stripe.com`) matched to the pinned major version.
4. **Verify Against Project Tooling:** Run the repo's own typecheck, lint, and test commands after edits (`npm run typecheck`, `tsc --noEmit`, `next build`, etc.). Never assume a framework pattern compiles without running the project's checker.

---

## 2. Timeless Invariant Lenses

Load only the lens relevant to the surface you are building or reviewing:

| Surface / Risk | Load Reference | Invariants Covered |
|---|---|---|
| Browser, auth, headers, XSS/CSRF/SSRF | [`references/security.md`](references/security.md) | CSP, XSS sanitization, CSRF & cookie flags, SSRF egress guards, clickjacking, security headers |
| Checkout, subscriptions, IAP, webhooks | [`references/payments.md`](references/payments.md) | Zero raw PAN/CVV PCI boundary, idempotency keys, HMAC webhook verification + replay guards, server-side receipts |
| Client/server I/O, schemas, offline state | [`references/boundaries.md`](references/boundaries.md) | Trust-boundary validation at every I/O edge, schema versioning/migrations, local-first storage quotas & conflict handling |

---

## 3. Universal Web Invariants

1. **Zero Secret Leakage to Client Bundles:** Never import server secrets, database clients, or private API keys into client components or expose them via public env prefixes (`NEXT_PUBLIC_*`, `VITE_*`).
2. **Validate Every Untrusted Edge:** Request bodies, URL params, webhooks, third-party API responses, and browser storage (`localStorage`, `IndexedDB`) are untrusted until parsed by an explicit runtime schema.
3. **Fail Closed on Auth & Money:** Verify authentication, authorization, and payment settlement on the server before mutating state or unlocking entitlements. Never trust client-supplied prices, roles, or completion flags.
4. **No Parallel Stale Snapshots:** Do not vendor upstream framework docs into skills or repo prompts; always link to live official docs or installed package types.
