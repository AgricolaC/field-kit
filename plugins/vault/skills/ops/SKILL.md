---
name: ops
description: "Operate, inspect, and repair an Obsidian vault via MCP tools and vault_cli.py: health linting, semantic search, graph topology, principles, decisions, and evidence retrieval."
disable-model-invocation: true
---

# Vault Operations Hub

Unified operational toolkit for inspecting, searching, analyzing, and maintaining an Obsidian vault. Combines the 7 read-only `field-kit-vault` MCP tools with deterministic CLI commands in `${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py`.

## Dispatch Table

| Task | MCP Tool (preferred for reads) | CLI / Reference |
|---|---|---|
| Health triage, dead links, orphans, expired claims | `vault_health_summary` | [`references/health.md`](references/health.md) |
| Semantic note search & graph-expanded RAG | `vault_search`, `vault_get_concept`, `vault_retrieve_evidence` | [`references/search.md`](references/search.md) |
| Community clusters, god nodes, link discovery, D3 export | — | [`references/graph.md`](references/graph.md) |
| Distilled principles, ADR decisions, contradiction linting | `vault_query_principles`, `vault_query_decisions` | [`references/principles.md`](references/principles.md) |
| Read committed study attempt feedback | `vault_study_feedback` | Read-only MCP tool (never mutates FSRS state) |

---

## 1. Real MCP Tool Catalog (`field-kit-vault`)

Defined in `plugins/vault/scripts/mcp_server.py`. Prefer these over ad-hoc file greps whenever the MCP server is connected:

| Tool | Arguments | What It Returns |
|---|---|---|
| `vault_retrieve_evidence` | `query` (req), `method` (`exact\|semantic\|auto\|hybrid`, default `exact`), `top_k` (`1..100`, default `5`) | Source-validated passages with hashes, exact spans, and uncertainty (`exact` needs no embeddings; `semantic` uses cached local models only) |
| `vault_study_feedback` | At most one of `session_id`, `card_id`, `concept_path` | Committed study attempt evidence, hypotheses, and suggested exercises (read-only; no grades committed) |
| `vault_query_decisions` | `query?`, `status` (`accepted\|proposed\|superseded\|unresolved`)?, `limit` (`1..100`, default `20`) | Explicit ADR decisions with source hashes, spans, and documentary status |
| `vault_search` | `query` (req), `top_k` (default `5`) | Ranked semantic chunks via local ONNX embeddings and cosine similarity |
| `vault_get_concept` | `title` (req) | Full Markdown content and outgoing wikilinks of a canonical concept note in `20_Concepts/` |
| `vault_query_principles` | `query` (req), `top_k` (default `5`) | Distilled principles, invariants, and decisions from `.understory/principles.sqlite` |
| `vault_health_summary` | *(none)* | Current vault health summary (dead links, orphan counts, active conflicts from `.understory/conflicts.json`) |

---

## 2. Deterministic CLI Reference (`vault_cli.py`)

Always pass `--vault "<vault_path>"` when invoking outside the vault root so commands never depend on `cwd`:

```bash
CLI="${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py"

# Index or refresh vectors (.understory/vectors.sqlite)
python3 "$CLI" index --vault "<vault_path>" --json

# Lint vault for dead_link, orphan_page, expired_claim, duplicate_principle
python3 "$CLI" lint --vault "<vault_path>" --json

# Auto-strip confirmed broken wikilinks to non-existent notes
python3 "$CLI" lint --vault "<vault_path>" --fix

# Semantic search with optional multi-hop wikilink graph expansion
python3 "$CLI" search "<query>" --vault "<vault_path>" --top-k 5 --expand-graph --graph-depth 1 --json

# Graph topology analysis (communities, god nodes, surprising connections)
python3 "$CLI" graph --vault "<vault_path>" --json
```

---

## 3. Operational Invariants

1. **Always Pass `--vault`:** Never assume `cwd` is the vault root; pass `--vault "<vault_path>"` explicitly on every CLI invocation.
2. **Scoped Repair Boundary:** `vault_cli.py lint --fix` deterministically removes broken wikilinks whose target files do not exist. Linking orphans, merging duplicates, or editing note prose ALWAYS requires operator confirmation.
3. **Offline Compute vs. Optional HTML Viewer:** Indexing, linting, search (once local ONNX model weights are cached), and graph JSON analysis run locally without paid APIs. The optional `graph --html` export loads D3.js from CDN in the browser — never claim the HTML viewer works without network access.
4. **Refresh Index After Edits:** After repairing links or creating hub notes, run `vault_cli.py index --vault "<vault_path>"` so `.understory/vectors.sqlite` stays synchronized.
