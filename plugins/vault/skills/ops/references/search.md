# Local Semantic Search & Evidence Retrieval

Query the Obsidian vault by meaning using local ONNX embeddings (`.understory/vectors.sqlite`) or exact source-validated evidence retrieval.

---

## 1. MCP Tools (Preferred)

- **Semantic chunks:** `vault_search(query="...", top_k=5)`
- **Exact or hybrid source-validated evidence (with hashes & spans):** `vault_retrieve_evidence(query="...", method="exact"|"semantic"|"auto"|"hybrid", top_k=5)`
- **Canonical concept note:** `vault_get_concept(title="FSRS-5 Algorithm")`

---

## 2. CLI Usage

Always pass `--vault "<vault_path>"` explicitly so search never depends on your working directory:

```bash
# Standard semantic search
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" search "<query>" --vault "<vault_path>" --top-k 5 --json

# Skip auto-indexing if the index is already current
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" search "<query>" --vault "<vault_path>" --no-auto-index --json

# Expand 1-hop or multi-hop wikilink graph neighborhood
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" search "<query>" --vault "<vault_path>" --expand-graph --graph-depth 2 --json
```

When `--expand-graph` is enabled, hits include `incoming` backlinks and `outgoing` wikilinks for multi-hop context.

---

## 3. Indexing & Model Cache Notes

1. **Heading-Aware Chunking:** Matches exact section headings and line offsets; unchanged notes are skipped via SHA-256 hashes.
2. **Local Execution & First-Run Cache:** Inference runs locally on CPU/Metal with zero paid API calls. When the local ONNX embedding model is already cached (or when running read-only via `vault_retrieve_evidence` / `local_files_only=True`), zero network calls occur; on a brand-new machine without cached weights, initial non-read-only indexing may fetch the local embedding model once.
3. **Zero-Embedding Fallback:** `vault_retrieve_evidence(..., method="exact")` works completely offline with no embedding model required.
