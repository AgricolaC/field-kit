# Vault Principles & Contradiction Linting

Maintain a clean, non-contradictory set of distilled principles, claims, and architectural decisions across the vault.

---

## 1. Storage, Scripts & MCP Interface

1. **SQLite Store:** `.understory/principles.sqlite` with FTS5 full-text index (`principles_fts`).
2. **Deterministic Scripts:** Located in `plugins/vault/scripts/` (`${CLAUDE_PLUGIN_ROOT}/scripts/`), handling schema creation, hashing, and link matching.
3. **MCP Read Tools:**
   - `vault_query_principles(query="...", top_k=5)` — query distilled principles and invariants from `.understory/principles.sqlite`.
   - `vault_query_decisions(query="...", status="accepted|proposed|superseded|unresolved", limit=20)` — query explicit ADR decisions with source hashes, spans, and documentary status.
4. **In-Session Reasoning:** Compare newly extracted claims against stored principles in-session with zero paid API calls.

---

## 2. Workflows

### Extract Atomic Items from a Note
Classify statements into four types before recording:
- `principle`: invariant rule or operating doctrine.
- `claim`: empirical assertion or hypothesis.
- `decision`: architectural or personal commitment.
- `question`: unresolved tension.

### Lint for Contradictions or Drift
1. Call `vault_query_principles` and `vault_query_decisions` for the topic under review.
2. Compare newly stated assertions against existing stored entries.
3. When a contradiction or drift appears:
   - Surface both statements with their exact source paths.
   - Ask the operator whether to supersede the older entry, narrow its scope, or reconcile both.

---

## 3. Database Schema (`.understory/principles.sqlite`)

- `principles`: `id`, `doc_path`, `doc_title`, `type`, `content`, `confidence`, `scope`, `version`, `superseded_by`, `deleted_at`, `extracted_at`, `updated_at`.
- `principle_history`: `principle_id`, `version`, `content`, `change_type`, `changed_at`.
- `doc_meta`: `doc_path`, `content_hash`, `word_count`, `principle_count`, `last_ingested_at`, `ingest_status`.
- `principles_fts`: FTS5 virtual table over `content` and `doc_path`.
