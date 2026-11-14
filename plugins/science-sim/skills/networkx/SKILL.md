---
name: networkx
description: "Network analysis and graph theory in Python. Use for creating, manipulating, and studying the structure, dynamics, and functions of complex networks. Best for network algorithms, centrality metrics, community detection, shortest paths, and graph generators. For large graphs (>100k nodes) consider graph-tool or igraph; for GNNs use torch-geometric."
disable-model-invocation: true
---

# NetworkX

Graph theory and network analysis toolkit for constructing, querying, and analyzing complex relational topologies, centrality metrics, flow networks, and community structures.

---

## Field-kit invariants

**1. Retrieval contract before action.** Establish explicit bounds, schemas, and requirements before executing or querying. If a parameter or specification is underspecified, resolve it explicitly rather than assuming plausible defaults.

**2. Provenance output always.** Record complete execution trace, input sources, parameters, version stamps, and dependencies. Output results with auditable provenance metadata.

**3. Fail visible, not plausible.** Never mask errors, empty results, or partial failures with fabricated or plausible approximations. If a calculation, retrieval, or simulation encounters an edge condition or fails, surface the exact failure mode immediately.

---

## Operating Protocol

1. **Graph Type Selection**: Choose strictly between `Graph` (undirected), `DiGraph` (directed), `MultiGraph` (parallel edges), and `MultiDiGraph`.
2. **Scale Bounds**: NetworkX is pure Python; memory scales as $\mathcal{O}(|V| + |E|)$. For graphs with $> 100,000$ nodes or $> 1,000,000$ edges, benchmark memory or delegate to `igraph` or `graph-tool`.
3. **Deterministic Seeds**: For synthetic topology generators (Erdős–Rényi, Barabási–Albert, Watts–Strogatz), always provide an explicit PRNG seed (`seed=...`).
4. **Graph Persistence**: Store and exchange graphs using standard formats (GraphML, GEXF, or adjacency matrices), never raw unversioned pickle files.

---

## Quick Reference Pattern

```python
import networkx as nx

# 1. Instantiate directed network with node/edge attributes
G = nx.DiGraph()
G.add_nodes_from([("A", {"type": "source"}), ("B", {"type": "sink"})])
G.add_edge("A", "B", weight=2.5, capacity=10.0)

# 2. Compute structural and centrality metrics
degree_cent = nx.degree_centrality(G)
pagerank_scores = nx.pagerank(G, alpha=0.85, weight="weight")
shortest_path = nx.shortest_path(G, source="A", target="B", weight="weight")

# 3. Community detection (convert to undirected if required)
communities = list(nx.community.greedy_modularity_communities(G.to_undirected()))

# 4. Serialize with standard schema
nx.write_graphml(G, "network.graphml")
```

---

## Reference Guides

- [`references/graph-basics.md`](references/graph-basics.md) — Graph types, node/edge attributes, subgraphs, views, and iteration.
- [`references/algorithms.md`](references/algorithms.md) — Shortest paths, centralities, flows, clustering, and connectivity algorithms.
- [`references/generators.md`](references/generators.md) — Synthetic network generators (random, scale-free, small-world, lattices).
- [`references/io.md`](references/io.md) — GraphML, GEXF, edge lists, adjacency matrices, and pandas integration.
- [`references/visualization.md`](references/visualization.md) — Matplotlib drawing, layout engines (spring, circular, Kamada-Kawai).

---

## Vault Integration

Downstream network metrics, topology characteristics, and graph structures feed into the Obsidian Vault:
- Distill structured findings and methodological insights using [`vault:ingest-deep`](../../../vault/skills/ingest-deep/SKILL.md) into `10_Literature/` or `20_Concepts/`.
- Synthesize permanent conceptual notes and atomic models via [`vault:learn`](../../../vault/skills/learn/SKILL.md) (smart-notes lens).
