# Vault Graph & Network Topology Analysis

Analyze note graph structure, community clusters, high-centrality hub notes ("god nodes"), and surprising semantic bridges from `.understory/vectors.sqlite`.

**Reads:** `.understory/vectors.sqlite` (chunks and wikilinks).
**Produces:** `.understory/community_clusters.json`, `.understory/god_nodes.json`, `.understory/knowledge_graph.json`, and optional `.understory/knowledge_graph.html`.

---

## 1. Execution

Refresh the index and run graph analysis (pass `--vault "<vault_path>"` explicitly):

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" index --vault "<vault_path>" --json
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" graph --vault "<vault_path>" --json
```

Omit `--json` for human-readable terminal output.

### Optional Interactive D3.js HTML Viewer
```bash
# Default path (.understory/knowledge_graph.html)
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" graph --vault "<vault_path>" --html

# Custom output path
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" graph --vault "<vault_path>" --html path/to/graph.html
```

**Network note:** All graph computation and JSON outputs run 100% offline. The optional `--html` browser viewer embeds the graph data locally in HTML, but loads `https://d3js.org/d3.v7.min.js` from CDN when opened in a browser (so viewing `--html` requires browser network access to D3 CDN).

Viewer features: drag/zoom/pan force simulation, fuzzy search with dimming, node degree/community side drawer, deterministic cluster colors.

---

## 2. Analysis Outputs

1. **Community Clusters (`.understory/community_clusters.json`):** Modular clusters from wikilink co-occurrence and semantic similarity; useful for spotting candidate Map of Content (MOC) hubs.
2. **God Nodes & Bottlenecks (`.understory/god_nodes.json`):** Notes with disproportionate cross-community betweenness centrality; strong candidates for decomposition into atomic concepts.
3. **Surprising Connections (`surprising_connections` in `god_nodes.json`):** Note pairs with high semantic cosine similarity (`> 0.6`) and no direct wikilink; review before proposing bridge links.

---

## 3. Failure Modes

- **Vectors missing (`< 2` notes):** Run `vault_cli.py index --vault "<vault_path>"` first.
- **NetworkX unavailable:** The engine falls back to pure-Python connected components automatically.
