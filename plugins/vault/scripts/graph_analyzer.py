#!/usr/bin/env python3
"""
graph_analyzer —— L4 Graph Analysis Module (100% Offline).

Constructs similarity and wikilink graph topology from cached embeddings in vectors.sqlite:
  - Community clustering (networkx greedy_modularity -> pure Python connected components fallback)
  - God-node detection (high cross-community centrality hubs)
  - Surprising connection discovery (high latent similarity without direct wikilink)
Zero remote API calls, zero LLM tokens.

Outputs:
  .understory/community_clusters.json
  .understory/god_nodes.json
  .understory/knowledge_graph.json

Usage:
    python graph_analyzer.py --vault "<VAULT_ROOT>"
"""
import argparse
import json
import re
import sqlite3
import sys
import time
from collections import Counter, defaultdict, deque
from pathlib import Path

import graphify_common as gc
import vault_root
from graphify_common import fuzzy_match_stem

config = None

# Dependency detection (graceful fallback chain)

try:
    import numpy as np
    HAS_NUMPY = True
except ImportError:
    HAS_NUMPY = False

try:
    import networkx as nx
    HAS_NETWORKX = True
except ImportError:
    HAS_NETWORKX = False

def _cfg(key: str, default):
    if config is None:
        return default
    return config.get(key, default)


def _sim_threshold() -> float:
    return float(_cfg("graph.sim_threshold", 0.5))


def _top_k_neighbors() -> int:
    return int(_cfg("graph.top_k_neighbors", 15))


def _min_community_size() -> int:
    return int(_cfg("graph.min_community_size", 3))


def _surprise_threshold() -> float:
    return float(_cfg("graph.surprise_threshold", 0.6))


def _god_node_min_communities() -> int:
    return int(_cfg("graph.god_node_min_communities", 3))


def _mention_scan_time() -> int:
    return int(_cfg("graph.mention_scan_time", 20))


def _max_edges_per_type() -> int:
    return int(_cfg("graph.max_edges_per_type", 5000))


def _graph_params() -> dict:
    return {
        "sim_threshold": _sim_threshold(),
        "top_k": _top_k_neighbors(),
        "min_community_size": _min_community_size(),
    }


# ───────────────────────────────────────────
# Similarity graph construction
# ───────────────────────────────────────────

def build_similarity_graph(emb_map: dict, threshold: float | None = None,
                           top_k: int | None = None):
    """
    Returns (paths, edges).
      paths: [rel_path, ...] node order
      edges: [(i, j, weight), ...] i<j, sparsified (top_k nearest neighbors per node >= threshold)
    Uses numpy batch cosine similarity; falls back to pure Python if numpy unavailable.
    """
    paths = list(emb_map.keys())
    n = len(paths)
    edges = []
    if threshold is None:
        threshold = _sim_threshold()
    if top_k is None:
        top_k = _top_k_neighbors()
    if n < 2:
        return paths, edges

    if HAS_NUMPY:
        X = np.array([emb_map[p]["embedding"] for p in paths], dtype=np.float32)
        norms = np.linalg.norm(X, axis=1, keepdims=True)
        norms[norms == 0] = 1e-10
        Xn = X / norms
        edge_set = {}
        # Block-wise similarity computation to bound memory
        block = 512
        for start in range(0, n, block):
            end = min(start + block, n)
            sims = Xn[start:end] @ Xn.T  # (b, n)
            for local_i in range(end - start):
                i = start + local_i
                row = sims[local_i]
                row[i] = -1.0  # Exclude self
                # top_k nearest neighbors
                if n - 1 > top_k:
                    idx = np.argpartition(row, -top_k)[-top_k:]
                else:
                    idx = np.arange(n)
                for j in idx:
                    j = int(j)
                    if j == i:
                        continue
                    w = float(row[j])
                    if w < threshold:
                        continue
                    a, b = (i, j) if i < j else (j, i)
                    # Retain maximum undirected weight
                    if edge_set.get((a, b), -1) < w:
                        edge_set[(a, b)] = w
        edges = [(a, b, w) for (a, b), w in edge_set.items()]
    else:
        # Pure Python fallback
        vecs = [emb_map[p]["embedding"] for p in paths]
        for i in range(n):
            sims = []
            for j in range(n):
                if i == j:
                    continue
                w = gc.cosine_similarity(vecs[i], vecs[j])
                if w >= threshold:
                    sims.append((w, j))
            sims.sort(reverse=True)
            for w, j in sims[:top_k]:
                a, b = (i, j) if i < j else (j, i)
                edges.append((a, b, w))
        # Deduplicate
        ded = {}
        for a, b, w in edges:
            if ded.get((a, b), -1) < w:
                ded[(a, b)] = w
        edges = [(a, b, w) for (a, b), w in ded.items()]
    return paths, edges


# ───────────────────────────────────────────
# Community detection
# ───────────────────────────────────────────

def _connected_components(n: int, edges) -> list[set]:
    """Pure Python connected components fallback."""
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b, _ in edges:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb
    groups = defaultdict(set)
    for i in range(n):
        groups[find(i)].add(i)
    return list(groups.values())


def detect_communities(paths, edges, emb_map):
    """
    Returns (communities, node2comm, unclustered, algo).
      communities: [{"id","name","docs","size","coherence"}]
      node2comm: {node_idx: comm_id}
    """
    n = len(paths)
    raw_groups = []
    algo = "none"
    if HAS_NETWORKX and edges:
        G = nx.Graph()
        G.add_nodes_from(range(n))
        for a, b, w in edges:
            G.add_edge(a, b, weight=w)
        try:
            from networkx.algorithms.community import greedy_modularity_communities
            comms = greedy_modularity_communities(G, weight="weight")
            raw_groups = [set(c) for c in comms]
            algo = "greedy_modularity"
        except Exception:
            raw_groups = _connected_components(n, edges)
            algo = "connected_components"
    else:
        raw_groups = _connected_components(n, edges)
        algo = "connected_components"

    # Filter small communities
    communities = []
    node2comm = {}
    cid = 0
    unclustered = []
    min_size = _min_community_size()
    for g in sorted(raw_groups, key=len, reverse=True):
        if len(g) < min_size:
            unclustered.extend(g)
            continue
        docs = [paths[i] for i in g]
        communities.append({
            "id": cid,
            "name": name_community(docs),
            "docs": docs,
            "size": len(docs),
            "coherence": round(_coherence(list(g), emb_map, paths), 4),
        })
        for i in g:
            node2comm[i] = cid
        cid += 1
    return communities, node2comm, unclustered, algo


def _coherence(indices, emb_map, paths) -> float:
    """Average intra-community similarity estimation (sampled for performance)."""
    if len(indices) < 2:
        return 0.0
    vecs = [emb_map[paths[i]]["embedding"] for i in indices[:30]]
    total, cnt = 0.0, 0
    for a in range(len(vecs)):
        for b in range(a + 1, len(vecs)):
            total += gc.cosine_similarity(vecs[a], vecs[b])
            cnt += 1
    return total / cnt if cnt else 0.0


# Stop words for community naming
_NAME_STOP = {
    "the", "a", "an", "and", "or", "but", "of", "for", "with", "in", "on", "at",
    "by", "to", "from", "is", "was", "are", "were", "note", "doc", "md", "draft",
    "final", "untitled", "summary", "analysis", "report"
}


def name_community(docs: list[str]) -> str:
    """Names community: prefers common parent folder, then title keywords, fallback to count."""
    # 1. Common parent folder
    folders = [Path(d).parent.name for d in docs if Path(d).parent.name]
    if folders:
        fc = Counter(folders).most_common(1)[0]
        if fc[1] >= max(2, len(docs) * 0.5):
            return fc[0]
    # 2. Frequent title keywords
    words = []
    for d in docs:
        stem = Path(d).stem
        words += [w.lower() for w in re.findall(r"[A-Za-z0-9_-]{3,}", stem)]
    words = [w for w in words if w not in _NAME_STOP and not w.isdigit()]
    if words:
        common = [w for w, c in Counter(words).most_common(3) if c >= 2]
        if common:
            return "-".join(common[:2])
    # 3. Fallback
    if folders:
        return Counter(folders).most_common(1)[0][0]
    return f"cluster-{len(docs)}-notes"



# ───────────────────────────────────────────
# God nodes and surprising connections
# ───────────────────────────────────────────

def find_god_nodes(paths, edges, emb_map, node2comm):
    """Identifies cross-community centrality hubs and surprising latent connections."""
    n = len(paths)
    adj = defaultdict(list)
    for a, b, w in edges:
        adj[a].append((b, w))
        adj[b].append((a, w))

    god_nodes = []
    # Centrality: networkx approximate betweenness (k sampled), else degree fallback
    centrality = {}
    if HAS_NETWORKX and edges:
        G = nx.Graph()
        G.add_nodes_from(range(n))
        for a, b, w in edges:
            G.add_edge(a, b, weight=w)
        try:
            k = min(200, n) if n > 0 else None
            centrality = nx.betweenness_centrality(G, k=k, weight="weight", seed=42)
        except Exception:
            centrality = {i: len(adj[i]) / max(1, n) for i in range(n)}
    else:
        centrality = {i: len(adj[i]) / max(1, n) for i in range(n)}

    # Candidates: top 10% centrality
    ranked = sorted(centrality.items(), key=lambda x: x[1], reverse=True)
    top_cut = max(1, int(len(ranked) * 0.1))
    for i, cval in ranked[:top_cut]:
        neigh_comms = set()
        for j, _ in adj[i]:
            if j in node2comm:
                neigh_comms.add(node2comm[j])
        if len(neigh_comms) >= _god_node_min_communities():
            god_nodes.append({
                "path": paths[i],
                "title": Path(paths[i]).stem,
                "centrality": round(float(cval), 4),
                "connects_communities": sorted(neigh_comms),
                "community": node2comm.get(i),
            })
    god_nodes.sort(key=lambda x: x["centrality"], reverse=True)

    # Surprising connections: cross-community pairs with high similarity
    surprising = []
    seen = set()
    surprise_threshold = _surprise_threshold()
    for a, b, w in edges:
        ca, cb = node2comm.get(a), node2comm.get(b)
        if ca is None or cb is None or ca == cb:
            continue
        if w < surprise_threshold:
            continue
        key = (min(a, b), max(a, b))
        if key in seen:
            continue
        seen.add(key)
        surprising.append({
            "doc_a": paths[a], "doc_b": paths[b],
            "similarity": round(float(w), 4),
            "community_a": ca, "community_b": cb,
        })
    surprising.sort(key=lambda x: x["similarity"], reverse=True)
    return god_nodes[:30], surprising[:50]


# ───────────────────────────────────────────
# Multi-type edge extraction
# ───────────────────────────────────────────

WIKILINK_RE = re.compile(r'\[\[([^\]|\n]+)(?:\|[^\]|\n]+)?\]\]')


def _resolve_wikilink(vault_path: Path, target_raw: str) -> str | None:
    """Resolves wikilink target document path."""
    target_raw = target_raw.strip()
    if "/" in target_raw or "\\" in target_raw:
        candidate = vault_path / target_raw

        if candidate.suffix != ".md":
            candidate = candidate.with_suffix(".md")
        if candidate.exists():
            return str(candidate.relative_to(vault_path)).replace("\\", "/")
        return None

    target_stem = target_raw
    matches = []
    all_files = []
    for md_file in vault_path.rglob("*.md"):
        all_files.append(md_file)
        if md_file.stem == target_stem:
            rel = str(md_file.relative_to(vault_path)).replace("\\", "/")
            matches.append(rel)
    if matches:
        return min(matches, key=len)

    # Fallback to normalized / singularized stem matching
    candidates = [f.stem for f in all_files]
    matched_stem = fuzzy_match_stem(target_stem, candidates)
    if matched_stem:
        fallback_matches = [
            str(f.relative_to(vault_path)).replace("\\", "/")
            for f in all_files
            if f.stem == matched_stem
        ]
        if fallback_matches:
            return min(fallback_matches, key=len)

    return None


def extract_mention_edges(vault_path: Path) -> list[dict]:
    """Extracts wikilink mention edges. Prefers cached SQLite links, falls back to disk scan."""
    cached_links = gc.load_cached_links(vault_path)
    if cached_links:
        edges = []
        seen = set()
        for source_path, target_stem in cached_links:
            target_doc = _resolve_wikilink(vault_path, target_stem)
            if not target_doc or target_doc == source_path:
                continue
            key = (source_path, target_doc)
            if key in seen:
                continue
            seen.add(key)
            edges.append({"from": source_path, "to": target_doc, "type": "mentions", "weight": 1.0})
        return edges

    edges = []
    seen = set()
    start_time = time.time()
    files = gc.list_vault_markdown(vault_path)

    for md_file in files:
        if time.time() - start_time > _mention_scan_time():
            break
        rel_from = str(md_file.relative_to(vault_path)).replace("\\", "/")
        try:
            content = md_file.read_text(encoding="utf-8")
        except Exception:
            continue
        for match in WIKILINK_RE.finditer(content):
            target_raw = match.group(1).strip()
            target_doc = _resolve_wikilink(vault_path, target_raw)
            if not target_doc or target_doc == rel_from:
                continue
            key = (rel_from, target_doc)
            if key in seen:
                continue
            seen.add(key)
            edges.append({"from": rel_from, "to": target_doc, "type": "mentions", "weight": 1.0})
    return edges



def extract_supersede_edges(conn) -> list[dict]:
    """Supersedes edges from the principles table.

    An uninitialised principles store means no principles have been extracted
    yet, which is an absence of edges — not a failure of graph analysis.
    """
    has_principles = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='principles'").fetchone()
    if not has_principles:
        return []
    cur = conn.execute("""
        SELECT old.doc_path, new.doc_path
        FROM principles old
        JOIN principles new ON old.superseded_by = new.id
        WHERE old.deleted_at IS NOT NULL
    """)
    edges = []
    seen = set()
    for old_doc, new_doc in cur.fetchall():
        key = (new_doc, old_doc)
        if key in seen:
            continue
        seen.add(key)
        edges.append({"from": new_doc, "to": old_doc, "type": "supersedes", "weight": 1.0})
    return edges


def extract_contradiction_edges(vault_path: Path) -> list[dict]:
    """Offline pipeline returns empty contradiction edges (contradiction detection is an in-session agent capability)."""
    return []


# ───────────────────────────────────────────
# Edge merge and enhanced analysis
# ───────────────────────────────────────────

def build_multi_type_edges(vault_path: Path, paths, sim_edges, conn=None) -> tuple[list[dict], dict]:
    """Builds multi-type edge graph."""
    all_edges = []
    stats = {}

    # 1. similar edges
    sim_converted = [{"from": paths[i], "to": paths[j], "type": "similar", "weight": w}
                     for i, j, w in sim_edges]
    max_edges = _max_edges_per_type()
    if len(sim_converted) > max_edges:
        sim_converted.sort(key=lambda x: x["weight"], reverse=True)
        sim_converted = sim_converted[:max_edges]
    all_edges.extend(sim_converted)
    stats["similar"] = len(sim_converted)

    # 2. mentions edges
    mention_edges = extract_mention_edges(vault_path)
    all_edges.extend(mention_edges)
    stats["mentions"] = len(mention_edges)

    # 3. supersedes edges
    should_close = False
    if conn is None:
        db_path = gc.get_principles_db(vault_path)
        if db_path.exists():
            conn = sqlite3.connect(str(db_path))
            should_close = True
    if conn:
        try:
            supersede_edges = extract_supersede_edges(conn)
            all_edges.extend(supersede_edges)
            stats["supersedes"] = len(supersede_edges)
        finally:
            if should_close:
                conn.close()
    else:
        stats["supersedes"] = 0

    # 4. contradicts edges
    contra_edges = extract_contradiction_edges(vault_path)
    all_edges.extend(contra_edges)
    stats["contradicts"] = len(contra_edges)

    return all_edges, stats


def _split_by_contradictions(docs: list[str], contra_edges: list[dict]) -> tuple[list[str], list[str]]:
    """BFS 2-coloring split for conflicting communities."""
    adj = defaultdict(list)
    for e in contra_edges:
        adj[e["from"]].append(e["to"])
        adj[e["to"]].append(e["from"])


    color = {}
    for start in docs:
        if start in color:
            continue
        queue = deque([start])
        color[start] = 0
        while queue:
            node = queue.popleft()
            for neighbor in adj.get(node, []):
                if neighbor not in color:
                    color[neighbor] = 1 - color[node]
                    queue.append(neighbor)

    group_a = [d for d in docs if color.get(d, 0) == 0]
    group_b = [d for d in docs if color.get(d, 0) == 1]

    if not group_a and docs:
        group_a = [docs[0]]
        group_b = [d for d in docs if d != docs[0]]
    if not group_b and docs:
        group_b = [docs[-1]]
        group_a = [d for d in docs if d != docs[-1]]
    return group_a, group_b


def _coherence_for_docs(docs: list[str], emb_map: dict, path2idx: dict) -> float:
    """Intra-community average similarity (sampled estimate)."""
    valid_docs = [d for d in docs if d in emb_map]
    if len(valid_docs) < 2:
        return 0.0
    vecs = [emb_map[d]["embedding"] for d in valid_docs[:30]]
    total, cnt = 0.0, 0
    for a in range(len(vecs)):
        for b in range(a + 1, len(vecs)):
            total += gc.cosine_similarity(vecs[a], vecs[b])
            cnt += 1
    return total / cnt if cnt else 0.0



def detect_communities_enhanced(paths, sim_edges, contra_edges, emb_map):
    """Enhanced community detection: similar base clustering + contradicts separation."""
    base_communities, node2comm, unclustered, algo = detect_communities(paths, sim_edges, emb_map)

    if not contra_edges:
        return base_communities, node2comm, unclustered, algo

    path2idx = {p: i for i, p in enumerate(paths)}
    final_communities = []
    final_node2comm = {}
    cid = 0

    for comm in base_communities:
        comm_docs = set(comm["docs"])
        internal_contra = [e for e in contra_edges
                          if e["from"] in comm_docs and e["to"] in comm_docs]
        if not internal_contra:
            comm["id"] = cid
            final_communities.append(comm)
            for d in comm["docs"]:
                final_node2comm[d] = cid
            cid += 1
            continue

        group_a, group_b = _split_by_contradictions(comm["docs"], internal_contra)
        for group, suffix in [(group_a, "-a"), (group_b, "-b")]:
            if len(group) < _min_community_size():
                unclustered.extend(group)
                continue
            sub_comm = {
                "id": cid,
                "name": f"{comm['name']}{suffix}",
                "docs": group,
                "size": len(group),
                "coherence": round(_coherence_for_docs(group, emb_map, path2idx), 4),
                "split_from": comm["id"],
                "split_reason": f"internal contradictions: {len(internal_contra)}",
            }
            final_communities.append(sub_comm)
            for d in group:
                final_node2comm[d] = cid
            cid += 1

    return final_communities, final_node2comm, unclustered, f"{algo}+contra_split"


def find_god_nodes_enhanced(paths, sim_edges, mention_edges, contra_edges, node2comm):
    """Enhanced God Node: 0.4*similar + 0.4*mentions + 0.2*cross_community."""
    n = len(paths)
    path2idx = {p: i for i, p in enumerate(paths)}

    # 1. similar centrality
    sim_centrality = {}
    if HAS_NETWORKX and sim_edges:
        G = nx.Graph()
        G.add_nodes_from(range(n))
        for a, b, w in sim_edges:
            G.add_edge(a, b, weight=w)
        try:
            k = min(200, n) if n > 0 else None
            sim_centrality = nx.betweenness_centrality(G, k=k, weight="weight", seed=42)
        except Exception:
            sim_centrality = {i: 0.0 for i in range(n)}
    else:
        sim_centrality = {i: 0.0 for i in range(n)}

    # 2. mentions in-degree (normalized)
    mentions_indegree = defaultdict(int)
    for e in mention_edges:
        if e["to"] in path2idx:
            mentions_indegree[path2idx[e["to"]]] += 1
    max_mentions = max(mentions_indegree.values()) if mentions_indegree else 1

    # 3. Adjacency list (similar + contradicts)
    adj = defaultdict(list)
    for a, b, w in sim_edges:
        adj[a].append((b, w))
        adj[b].append((a, w))
    for e in contra_edges:
        if e["from"] in path2idx and e["to"] in path2idx:
            adj[path2idx[e["from"]]].append((path2idx[e["to"]], 1.0))
            adj[path2idx[e["to"]]].append((path2idx[e["from"]], 1.0))

    # Composite scoring
    scores = {}
    for i in range(n):
        sim_score = sim_centrality.get(i, 0.0)
        mention_score = mentions_indegree.get(i, 0) / max_mentions

        neigh_comms = set()
        for j, _ in adj.get(i, []):
            if j in node2comm:
                neigh_comms.add(node2comm[j])
        cross_score = len(neigh_comms) / max(1, len(set(node2comm.values())))

        scores[i] = 0.4 * sim_score + 0.4 * min(mention_score, 1.0) + 0.2 * cross_score

    ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    top_cut = max(1, int(len(ranked) * 0.1))

    god_nodes = []
    for i, score in ranked[:top_cut]:
        neigh_comms = set()
        for j, _ in adj.get(i, []):
            if j in node2comm:
                neigh_comms.add(node2comm[j])
        if len(neigh_comms) >= _god_node_min_communities():
            sim_score = sim_centrality.get(i, 0.0)
            god_nodes.append({
                "path": paths[i],
                "title": Path(paths[i]).stem,
                "score": round(float(score), 4),
                "centrality": round(float(sim_score), 4),
                "mentions_in": mentions_indegree.get(i, 0),
                "connects_communities": sorted(neigh_comms),
                "community": node2comm.get(i),
            })

    god_nodes.sort(key=lambda x: x["score"], reverse=True)
    return god_nodes[:30]


def analyze_enhanced(vault_path: Path, emb_map, paths, sim_edges, communities, node2comm):
    """Main entrypoint for enhanced graph analysis. Outputs knowledge_graph.json, etc."""
    vault_path = Path(vault_path)
    logger = gc.setup_logger("graph_enhanced", vault_path)
    gdir = gc.get_graphify_dir(vault_path)
    db_path = gc.get_principles_db(vault_path)

    conn = sqlite3.connect(str(db_path)) if db_path.exists() else None
    try:
        all_edges, stats = build_multi_type_edges(vault_path, paths, sim_edges, conn)
    finally:
        if conn:
            conn.close()

    mention_edges = [e for e in all_edges if e["type"] == "mentions"]
    contra_edges = [e for e in all_edges if e["type"] == "contradicts"]

    # Enhanced communities
    enhanced_communities, enhanced_node2comm, unclustered, algo = \
        detect_communities_enhanced(paths, sim_edges, contra_edges, emb_map)

    # Enhanced God Nodes
    god_nodes = find_god_nodes_enhanced(paths, sim_edges, mention_edges, contra_edges, enhanced_node2comm)

    # knowledge_graph.json
    kg_out = {
        "status": "ok",
        "generated_at": gc.now_iso(),
        "nodes": list(set(e["from"] for e in all_edges) | set(e["to"] for e in all_edges)),
        "edges": all_edges,
        "stats": stats,
    }
    gc.atomic_write_text(gdir / "knowledge_graph.json",
                         json.dumps(kg_out, ensure_ascii=False, indent=2))

    # edge_stats.json
    edge_stats = {
        "status": "ok",
        "generated_at": gc.now_iso(),
        "stats": stats,
        "total_edges": len(all_edges),
        "total_nodes": len(kg_out["nodes"]),
    }
    gc.atomic_write_text(gdir / "edge_stats.json",
                         json.dumps(edge_stats, ensure_ascii=False, indent=2))

    # Enhanced community_clusters.json
    clusters_out = {
        "status": "ok",
        "generated_at": gc.now_iso(),
        "algorithm": algo,
        "params": _graph_params(),
        "node_count": len(paths),
        "edge_count": len(all_edges),
        "community_count": len(enhanced_communities),
        "communities": enhanced_communities,
        "unclustered": unclustered,
        "edge_stats": stats,
    }
    gc.atomic_write_text(gdir / "community_clusters.json",
                         json.dumps(clusters_out, ensure_ascii=False, indent=2))

    # Enhanced god_nodes.json
    god_out = {
        "status": "ok",
        "generated_at": gc.now_iso(),
        "god_nodes": god_nodes,
    }
    gc.atomic_write_text(gdir / "god_nodes.json",
                         json.dumps(god_out, ensure_ascii=False, indent=2))

    logger.info(f"enhanced analysis: nodes={len(kg_out['nodes'])}, edges={len(all_edges)}, "
                f"communities={len(enhanced_communities)}, god_nodes={len(god_nodes)}")
    return {
        "status": "ok",
        "nodes": len(kg_out["nodes"]),
        "edges": len(all_edges),
        "communities": len(enhanced_communities),
        "god_nodes": len(god_nodes),
        "edge_stats": stats,
        "enhanced_communities": enhanced_communities,
        "enhanced_node2comm": enhanced_node2comm,
        "unclustered": unclustered,
        "algo": algo,
        "god_nodes_data": god_nodes,
    }


def analyze(vault_path: Path) -> dict:
    vault_path = Path(vault_path)
    logger = gc.setup_logger("graph", vault_path)
    gdir = gc.get_graphify_dir(vault_path)

    gaps = gc.store_gaps(vault_path)
    if gaps:
        logger.warning(
            "vector store predates %s — run `vault_cli.py index --force`; "
            "analysis continues with those edges absent", ", ".join(gaps))

    emb_map = gc.load_cached_embeddings(vault_path)
    logger.info(f"loaded {len(emb_map)} cached embeddings (numpy={HAS_NUMPY}, networkx={HAS_NETWORKX})")
    if len(emb_map) < 2:
        out = {"status": "error", "message": "Insufficient cached vectors (<2) for graph analysis"}
        logger.error(out["message"])
        return out

    paths, edges = build_similarity_graph(emb_map)
    logger.info(f"graph built: {len(paths)} nodes, {len(edges)} edges")

    communities, node2comm, unclustered, algo = detect_communities(paths, edges, emb_map)
    logger.info(f"communities: {len(communities)} (algo={algo}), unclustered={len(unclustered)}")

    god_nodes, surprising = find_god_nodes(paths, edges, emb_map, node2comm)
    logger.info(f"god_nodes={len(god_nodes)}, surprising_connections={len(surprising)}")

    # Enhanced analysis (non-blocking fallback)
    enhanced = None
    try:
        enhanced = analyze_enhanced(vault_path, emb_map, paths, edges, communities, node2comm)
        logger.info(f"enhanced analysis: {enhanced.get('edges', 0)} edges, "
                    f"{enhanced.get('communities', 0)} communities")
    except Exception as e:
        logger.warning(f"enhanced analysis failed: {e}")

    # Use enhanced data if available, fallback to basic
    if enhanced:
        out_communities = enhanced["enhanced_communities"]
        out_unclustered = enhanced["unclustered"]
        out_algo = enhanced["algo"]
        out_god_nodes = enhanced["god_nodes_data"]
        out_edge_count = enhanced["edges"]
    else:
        out_communities = communities
        out_unclustered = [paths[i] for i in unclustered]
        out_algo = algo
        out_god_nodes = god_nodes
        out_edge_count = len(edges)

    clusters_out = {
        "status": "ok",
        "generated_at": gc.now_iso(),
        "algorithm": out_algo,
        "params": _graph_params(),
        "node_count": len(paths),
        "edge_count": out_edge_count,
        "community_count": len(out_communities),
        "communities": out_communities,
        "unclustered": out_unclustered,
    }
    if enhanced:
        clusters_out["edge_stats"] = enhanced["edge_stats"]

    god_out = {
        "status": "ok",
        "generated_at": gc.now_iso(),
        "god_nodes": out_god_nodes,
        "surprising_connections": surprising,
    }

    gc.atomic_write_text(gdir / "community_clusters.json",
                         json.dumps(clusters_out, ensure_ascii=False, indent=2))
    gc.atomic_write_text(gdir / "god_nodes.json",
                         json.dumps(god_out, ensure_ascii=False, indent=2))
    gc.rotate_logs(vault_path)
    logger.info("graph analysis written")
    result = {"status": "ok", "communities": len(out_communities),
              "god_nodes": len(out_god_nodes), "surprising": len(surprising),
              "algorithm": out_algo}
    if gaps:
        result["store_gaps"] = list(gaps)
    return result


def main():
    parser = argparse.ArgumentParser(description="Graph analysis on cached embeddings")
    parser.add_argument("--vault", help="Path to vault root")
    args = parser.parse_args()
    vault = vault_root.require(args.vault)
    print(json.dumps(analyze(vault), ensure_ascii=False))


if __name__ == "__main__":
    main()

