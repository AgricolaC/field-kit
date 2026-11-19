---
name: vault-search
description: Search vault semantically using local FastEmbed ONNX vectors and cosine similarity.
disable-model-invocation: true
---



# /vault-search -- Zero-API Local Semantic Search

Find notes and section excerpts in the Obsidian vault by meaning and conceptual similarity.

## Usage

Run the search CLI (pass `--vault "<vault_path>"` when invoking outside the vault root):

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" search "<natural language query>" --vault "<vault_path>" --top-k 5
```

Or for structured JSON output:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" search "<natural language query>" --vault "<vault_path>" --json
```

### Topological Graph Context Expansion

Augment semantic search results with multi-hop incoming backlinks and outgoing wikilink references for enhanced RAG context:

```bash
# Expand 1-hop neighborhood (default)
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" search "<query>" --vault "<vault_path>" --expand-graph

# Expand multi-hop neighborhood with custom depth
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" search "<query>" --vault "<vault_path>" --expand-graph --graph-depth 2 --json
```

When `--expand-graph` is enabled, each search hit includes:
- `incoming`: Notes that link directly to the hit.
- `outgoing`: Notes linked from the hit.

## How It Works

1. **Heading-Aware Chunking:** Matches exact section headings and line numbers.
2. **Incremental Indexing:** Stored in `.understory/vectors.sqlite`. Skips unchanged notes via SHA-256 hashes in <35ms.
3. **Zero API Cost:** Evaluates entirely on local CPU/Metal without external network calls.
