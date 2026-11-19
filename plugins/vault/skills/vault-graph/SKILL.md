---
name: vault-graph
description: Analyze vault graph topology, community clusters, and god nodes.
disable-model-invocation: true
---


# Vault Graph & Network Topology Analysis

Analyze note graph structures, cluster formations, and structural knowledge gaps across an Obsidian vault using co-located vector embeddings and wikilink graph topology from `.understory/vectors.sqlite`.

**Reads:** `.understory/vectors.sqlite` (chunks and wikilinks).
**Produces:** `.understory/community_clusters.json`, `.understory/god_nodes.json`, and `.understory/knowledge_graph.json`.

## Execution

Ensure the vault index is up to date before running graph analysis:
```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" index --vault "<vault_path>"
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" graph --vault "<vault_path>" --json
```

Omit `--json` for human-readable terminal output.

### Interactive D3.js Visualization Export

Export a self-contained HTML interactive force-directed graph to explore in any browser (loads D3 v7 from CDN at `https://d3js.org/d3.v7.min.js`):

```bash
# Export to default (.understory/knowledge_graph.html)
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" graph --vault "<vault_path>" --html

# Export to a custom path
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" graph --vault "<vault_path>" --html path/to/graph.html
```

Features:
- **Force Simulation**: Drag nodes, zoom, and pan across the complete vault topology.
- **Search & Filter**: Real-time fuzzy query filtering with dynamic node/edge dimming.
- **Degree Badges & Side Drawer**: Click any node to reveal in-degree, out-degree, total degree, community cluster membership, and a clickable connection table.
- **Deterministic Pastel Palette**: Cluster and node colors generated deterministically via SHA-1 hashing.

## Capabilities & Analysis Output

### 1. Community Cluster Detection
- Identifies organic modular clusters based on Wikilink co-occurrence and shared latent semantic similarity.
- Written to `.understory/community_clusters.json`.
- Review high-coherence clusters to identify topic boundaries for new Map of Content (MOC) index notes.

### 2. God-Node & Bottleneck Identification
- Detects hub notes with high betweenness centrality across disparate topic communities.
- Written to `.understory/god_nodes.json`.
- Notes with disproportionate cross-community centrality are prime candidates for decomposition into atomic mechanism cards.

### 3. Unexpected Link Discovery
- Identifies pairs of notes with high semantic cosine similarity (> 0.6) that lack a direct Wikilink.
- Listed in `.understory/god_nodes.json` under `surprising_connections`.
- Propose meaningful cross-domain bridge links to connect related insights.

## Failure Modes
- **Vectors missing (< 2 notes):** Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" index --vault "<vault_path>"` first.
- **NetworkX missing:** The engine falls back to pure Python connected components automatically.
