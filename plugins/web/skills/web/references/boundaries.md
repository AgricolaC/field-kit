# Trust Boundaries, Runtime Validation & Local-First Storage

Timeless invariants for client/server boundaries, schema validation at every I/O edge, and resilient offline/local-first persistence. Check the installed schema library version (e.g., Zod v3 vs v4, Valibot, ArkType) in `package.json` before writing library-specific syntax.

---

## 1. Client/Server Trust Boundaries

TypeScript types vanish at runtime. Treat every value crossing a process, network, or persistence boundary as `unknown` until validated:

- **Inbound server edges:** HTTP JSON bodies, query strings, route params, cookies, headers, Server Action arguments, webhook payloads, environment variables.
- **Outbound / client edges:** Third-party API responses, `localStorage`, `sessionStorage`, `IndexedDB`, `postMessage` frames, URL hashes.
- **Server-only isolation:** Keep authorization checks, database queries, private keys, and business invariants strictly on the server. Never ship server-only DTO fields (internal flags, password hashes, private tokens) across RSC/API serialization boundaries.

---

## 2. Runtime Schema Validation & Migrations

1. **Parse, Don't Cast:** Reject `as MyType` on untrusted data. Parse with `safeParse` / `parse` at the boundary and pass the narrowed domain type inward.
2. **Explicit Schema Versioning:** Every persisted client blob carries an integer `schemaVersion`.
3. **Pure Migration Chain + Safe Fallback:** Upgrade older versions deterministically (`v0 -> v1 -> v2`); if stored JSON is corrupted or fails validation, log a warning and fall back cleanly rather than crashing startup.

```ts
// Versioned boundary validation pattern (verify exact API for installed Zod/validator version)
export function loadVersionedState<T>(
  raw: string | null,
  migrate: (input: Record<string, unknown>) => unknown,
  parse: (input: unknown) => { success: true; data: T } | { success: false; error: unknown },
  fallback: () => T,
): T {
  if (!raw) return fallback();
  try {
    const json = JSON.parse(raw);
    if (typeof json !== 'object' || json === null) return fallback();
    const migrated = migrate(json as Record<string, unknown>);
    const result = parse(migrated);
    return result.success ? result.data : fallback();
  } catch {
    return fallback();
  }
}
```

---

## 3. Local-First Storage & Conflict Invariants

Choose the right browser store for the data shape:

| Store | Use For | Limits & Gotchas |
|---|---|---|
| `localStorage` | Small UI preferences (theme, layout flags) | Synchronous (blocks main thread), ~5 MB limit, strings only, never for secrets |
| `IndexedDB` | Structured records, offline mutation queues, cached blobs | Async transactions, versioned `onupgradeneeded` schema upgrades, subject to browser eviction unless persistent storage granted |
| In-memory reactive store | Fast UI reads synced to `localStorage`/`IndexedDB` | Must handle hydration mismatch cleanly in SSR apps |

### Offline & Sync Invariants
1. **Handle `QuotaExceededError`:** Catch storage write failures explicitly, surface degraded persistence to the user, and prune disposable caches rather than throwing uncaught errors.
2. **Idempotent Offline Outbox:** Queue offline mutations with client-generated UUIDs and monotonic timestamps/sequence numbers so reconnecting replays never duplicate server writes.
3. **Explicit Conflict Policy:** Choose and document a concrete conflict strategy before writing sync code (e.g., server-authoritative with optimistic rollback, per-field LWW with version vectors, or CRDTs for collaborative text/sets) — never silently overwrite newer remote edits on reconnect.
4. **Cross-Tab Coherence:** Listen to `storage` events (for `localStorage`) or `BroadcastChannel` (for `IndexedDB`) when multiple open tabs mutate shared state.
