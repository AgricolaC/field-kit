---
name: torch-geometric
description: "Deep learning on graphs and geometric data with PyTorch Geometric (PyG). Use for graph neural networks (GCN, GAT, GraphSAGE), node classification, link prediction, graph-level tasks, heterogeneous graphs, large graph scaling (NeighborLoader), and molecular/relational graph modeling."
disable-model-invocation: true
---

# PyTorch Geometric (PyG)

Geometric deep learning library extending PyTorch for graph neural networks (GNNs), message passing architectures, heterogeneous relational structures, and scalable neighborhood sampling.

---

## Field-kit invariants

**1. Retrieval contract before action.** Establish explicit bounds, schemas, and requirements before executing or querying. If a parameter or specification is underspecified, resolve it explicitly rather than assuming plausible defaults.

**2. Provenance output always.** Record complete execution trace, input sources, parameters, version stamps, and dependencies. Output results with auditable provenance metadata.

**3. Fail visible, not plausible.** Never mask errors, empty results, or partial failures with fabricated or plausible approximations. If a calculation, retrieval, or simulation encounters an edge condition or fails, surface the exact failure mode immediately.

---

## Operating Protocol

1. **Data Object Semantics**:
   - Store homogenous graphs in `torch_geometric.data.Data(x=..., edge_index=..., edge_attr=..., y=...)`.
   - `edge_index` must have shape `(2, num_edges)` and dtype `torch.long`.
   - Ensure graphs are undirected where appropriate via `to_undirected(edge_index)`.
2. **Heterogeneous Graphs**: When nodes or relations have distinct types, use `HeteroData` and wrap message passing layers in `to_hetero(model, metadata)`.
3. **Scaling Beyond GPU RAM**: Never attempt full-batch training on graphs with $> 100,000$ nodes. Use `NeighborLoader` with bounded sample sizes (e.g. `num_neighbors=[15, 10]`) for mini-batch training.
4. **Leak-Free Link Prediction**: Strictly split edges into training, validation, and test sets using `RandomLinkSplit`, ensuring negative edges are sampled dynamically per epoch without message leakage.

---

## Quick Reference Pattern

```python
import torch
import torch.nn.functional as F
from torch_geometric.nn import GCNConv
from torch_geometric.loader import NeighborLoader

# 1. Custom 2-layer Graph Convolutional Network
class GCN(torch.nn.Module):
    def __init__(self, in_channels, hidden_channels, out_channels):
        super().__init__()
        self.conv1 = GCNConv(in_channels, hidden_channels)
        self.conv2 = GCNConv(hidden_channels, out_channels)

    def forward(self, x, edge_index):
        x = self.conv1(x, edge_index)
        x = F.relu(x)
        x = F.dropout(x, p=0.5, training=self.training)
        x = self.conv2(x, edge_index)
        return x

# 2. Scalable Mini-Batch Neighborhood Loader
loader = NeighborLoader(
    data,
    num_neighbors=[15, 10], # sample 15 neighbors at 1-hop, 10 at 2-hop
    batch_size=128,
    input_nodes=data.train_mask
)
```

---

## Reference Guides

- [`references/message_passing.md`](references/message_passing.md) — Custom MessagePassing layers, aggregation schemes (sum, mean, max).
- [`references/heterogeneous.md`](references/heterogeneous.md) — HeteroData, bipartite graphs, relational GCNs, HGT.
- [`references/link_prediction.md`](references/link_prediction.md) — Edge splitting, negative sampling, cosine/MLP link scoring.
- [`references/scaling.md`](references/scaling.md) — NeighborLoader, ClusterGCN, GraphSAINT, multi-GPU scaling.
- [`references/explainability.md`](references/explainability.md) — GNNExplainer, Captum integration, edge importance masks.
- [`references/custom_datasets.md`](references/custom_datasets.md) — InMemoryDataset, Dataset, molecular SMILES graph conversion.

---

## Vault Integration

Downstream GNN architectures, node classification benchmarks, and graph embeddings feed into the Obsidian Vault:
- Distill structured findings and methodological insights using [`vault:ingest-deep`](../../../vault/skills/ingest-deep/SKILL.md) into `10_Literature/` or `20_Concepts/`.
- Synthesize permanent conceptual notes and atomic models via [`vault:learn`](../../../vault/skills/learn/SKILL.md) (smart-notes lens).
