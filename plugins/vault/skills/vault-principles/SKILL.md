---
name: vault-principles
description: Extract, query, and lint core principles, decisions, and assertions across vault notes.
disable-model-invocation: true
---



# Vault Principles & Contradiction Linting

Maintain a clean, non-contradictory, evolving set of principles, claims, and design decisions across the vault.

## Hybrid Zero-API Model

1. **Storage & Fast Search**: SQLite database at `.understory/principles.sqlite` (with FTS5 full-text index).
2. **Deterministic Scripts**: Python scripts in `${CLAUDE_PLUGIN_ROOT}/scripts/` handle schema creation, content hashing, and fast link matching, while the `vault_query_principles` MCP tool queries `.understory/principles.sqlite`.
3. **Agent Semantic Reasoning**: AGY / Claude / Grok (in-session chat compute) extracts claims, compares nuanced assertions, and detects philosophical or technical contradictions without external API costs.

## Capabilities

### 1. Ingest Principles from a Note
Extract atomic principles, assertions, decisions, and open questions from a note:
- `type`: `principle` (core rule), `claim` (hypothesis/empirical assertion), `decision` (architectural or personal choice), `question` (unresolved tension).
- Store extracted items into `.understory/principles.sqlite`.

### 2. Lint for Contradictions
- Search existing principles in the database using FTS5 or keyword queries.
- Compare newly stated principles against older ones.
- If a contradiction or drift is detected:
  - Report the tension clearly to the user.
  - Suggest whether to supersede, reconcile, or add nuance to the older note.

### 3. Database Schema
- Table `principles`: `id`, `doc_path`, `doc_title`, `type`, `content`, `confidence`, `scope`, `version`, `superseded_by`, `deleted_at`, `extracted_at`, `updated_at`.
- Table `principle_history`: `principle_id`, `version`, `content`, `change_type`, `changed_at`.
- Table `doc_meta`: `doc_path`, `content_hash`, `word_count`, `principle_count`, `last_ingested_at`, `ingest_status`.
- Virtual Table `principles_fts`: FTS5 index over `content` and `doc_path`.
