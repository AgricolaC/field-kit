#!/usr/bin/env python3
"""
index_generator —— L5 Knowledge Index Generation.

Synthesizes principles.sqlite + community_clusters.json + conflicts.json + vault file tree
into .understory/index.md (an AI-readable knowledge map with [[wikilinks]]).

Usage:
    python index_generator.py --vault "<VAULT_ROOT>"
"""
import argparse
import json
import sqlite3
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import graphify_common as gc
import vault_root

SCOPE_LABEL = {
    "global": "🌍 Global Principles",
    "project": "📁 Project Principles",
    "personal": "👤 Personal Principles",
    "local": "📌 Local Principles"
}
SEV_ICON = {"high": "🔴 high", "medium": "🟡 medium", "low": "🟢 low"}


def _wikilink(rel_path: str) -> str:
    return f"[[{Path(rel_path).stem}]]"


def _load_json(path: Path):
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return None
    return None


def _load_knowledge_graph(vault_path: Path) -> tuple[list[dict], dict]:
    """Reads .understory/knowledge_graph.json"""
    gdir = gc.get_graphify_dir(vault_path)
    path = gdir / "knowledge_graph.json"
    if not path.exists():
        return [], {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data.get("edges", []), data.get("stats", {})
    except (json.JSONDecodeError, OSError):
        return [], {}


def _load_edge_stats(vault_path: Path) -> dict:
    """Reads .understory/edge_stats.json"""
    gdir = gc.get_graphify_dir(vault_path)
    path = gdir / "edge_stats.json"
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def _load_supersede_gaps(vault_path: Path) -> list[dict]:
    """Reads .understory/supersede_gaps.json"""
    gdir = gc.get_graphify_dir(vault_path)
    path = gdir / "supersede_gaps.json"
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data.get("gaps", [])
    except (json.JSONDecodeError, OSError):
        return []


def generate_index(vault_path: Path) -> dict:
    vault_path = Path(vault_path)
    logger = gc.setup_logger("index", vault_path)
    gdir = gc.get_graphify_dir(vault_path)
    db_path = gc.get_principles_db(vault_path)

    # ── Data Sources ──
    principles = []
    doc_count = 0
    if db_path.exists():
        conn = sqlite3.connect(str(db_path))
        try:
            cur = conn.cursor()
            cur.execute(
                "SELECT id, doc_path, type, content, confidence, scope, updated_at "
                "FROM principles WHERE deleted_at IS NULL ORDER BY confidence DESC"
            )
            for r in cur.fetchall():
                principles.append({"id": r[0], "doc_path": r[1], "type": r[2],
                                   "content": r[3], "confidence": r[4] or 0,
                                   "scope": r[5] or "local", "updated_at": r[6]})
            cur.execute("SELECT COUNT(*) FROM doc_meta")
            doc_count = cur.fetchone()[0]
        finally:
            conn.close()

    clusters = _load_json(gdir / "community_clusters.json") or {}
    communities = clusters.get("communities", [])
    god = _load_json(gdir / "god_nodes.json") or {}
    god_nodes = god.get("god_nodes", [])
    surprising = god.get("surprising_connections", [])
    conflicts = _load_json(gdir / "conflicts.json") or {}
    issues = [i for i in conflicts.get("issues", []) if i.get("status", "open") == "open"]

    vault_total = len(gc.list_vault_markdown(vault_path))
    lines = []
    lines.append("# Understory Knowledge Map (Index)\n")
    lines.append(f"> Auto-generated at: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append(f"> Extracted Principles in {doc_count} / {vault_total} vault notes | "
                 f"Principles: {len(principles)} | Communities: {len(communities)} | Active Conflicts: {len(issues)}\n")
    lines.append("---\n")

    # ── 1. Core Principles (Grouped by Scope) ──
    lines.append("## 1. Core Principles (Grouped by Scope)\n")
    by_scope = {"global": [], "project": [], "personal": [], "local": []}
    for p in principles:
        if p["type"] in ("principle", "decision"):
            by_scope.get(p["scope"], by_scope["local"]).append(p)
    for scope in ("global", "project", "personal"):
        items = by_scope[scope][:15]
        if not items:
            continue
        lines.append(f"### {SCOPE_LABEL[scope]}\n")
        for p in items:
            lines.append(f"- [P-{p['id']:03d}] {p['content']} → {_wikilink(p['doc_path'])}"
                         f" (confidence: {p['confidence']:.2f})")
        lines.append("")
    # Pending principles (low confidence)
    low_conf = [p for p in principles if p["type"] == "principle" and p["confidence"] < 0.7][:10]
    if low_conf:
        lines.append("### ⚠️ Pending Principles (Review Required)\n")
        for p in low_conf:
            lines.append(f"- [P-{p['id']:03d}] {p['content']} → {_wikilink(p['doc_path'])}"
                         f" (confidence: {p['confidence']:.2f})")
        lines.append("")
    lines.append("---\n")

    # ── 2. Recent Decisions (Reverse Chronological) ──
    lines.append("## 2. Recent Decisions (Reverse Chronological)\n")
    decisions = sorted([p for p in principles if p["type"] == "decision"],
                       key=lambda x: x["updated_at"] or "", reverse=True)[:15]
    if decisions:
        lines.append("| Date | Decision | Source | Scope |")
        lines.append("|------|----------|--------|-------|")
        for p in decisions:
            t = (p["updated_at"] or "")[:10]
            lines.append(f"| {t} | {p['content'][:50]} | {_wikilink(p['doc_path'])} | {p['scope']} |")
    else:
        lines.append("*(No decision records logged)*")
    lines.append("\n---\n")

    # ── 3. Knowledge Communities ──
    lines.append("## 3. Knowledge Communities (Clusters)\n")
    kg_edges, _ = _load_knowledge_graph(vault_path)
    mentions_in = defaultdict(list)
    mentions_out = defaultdict(list)
    superseded_by = {}
    contra_pairs = set()
    for e in kg_edges:
        if e["type"] == "mentions":
            mentions_in[e["to"]].append(e["from"])
            mentions_out[e["from"]].append(e["to"])
        elif e["type"] == "supersedes":
            superseded_by[e["to"]] = e["from"]
        elif e["type"] == "contradicts":
            contra_pairs.add(tuple(sorted([e["from"], e["to"]])))

    if communities:
        for c in communities[:20]:
            links = " | ".join(_wikilink(d) for d in c["docs"][:12])
            more = f" ...(total {c['size']} notes)" if c['size'] > 12 else ""
            lines.append(f"### Cluster-{c['id']}: {c['name']} ({c['size']} notes, coherence {c['coherence']})")
            lines.append(f"{links}{more}")

            comm_docs = set(c["docs"])
            incoming_mentions = []
            seen_mentions = set()
            for doc in c["docs"]:
                for from_doc in mentions_in.get(doc, []):
                    if from_doc not in comm_docs and from_doc not in seen_mentions:
                        seen_mentions.add(from_doc)
                        incoming_mentions.append(from_doc)
            if incoming_mentions:
                mention_links = " | ".join(_wikilink(d) for d in incoming_mentions[:5])
                lines.append(f"> 🔗 Referenced by: {mention_links}" + ("..." if len(incoming_mentions) > 5 else ""))

            outgoing_contra = []
            for doc in c["docs"]:
                for pair in contra_pairs:
                    if doc in pair:
                        other = pair[0] if pair[1] == doc else pair[1]
                        if other not in comm_docs:
                            outgoing_contra.append(other)
            if outgoing_contra:
                contra_links = " | ".join(_wikilink(d) for d in outgoing_contra[:3])
                lines.append(f"> ⚔️ Contradicts external: {contra_links}" + ("..." if len(outgoing_contra) > 3 else ""))

            evolved = []
            for doc in c["docs"]:
                if doc in superseded_by:
                    evolved.append((doc, superseded_by[doc]))
            if evolved:
                lines.append(f"> 🔄 Version Evolutions:")
                for old_doc, new_doc in evolved[:3]:
                    if old_doc == new_doc:
                        lines.append(f">   [[{Path(old_doc).stem}]] (internal principle updated)")
                    else:
                        lines.append(f">   [[{Path(old_doc).stem}]] → [[{Path(new_doc).stem}]]")

            if c.get("split_reason"):
                lines.append(f"> 📌 Split reason: {c['split_reason']}")

            lines.append("")
    else:
        lines.append("*(Graph analysis has not run yet)*\n")
    lines.append("---\n")

    # ── 4. God Nodes ──
    lines.append("## 4. God Nodes (Cross-Community Hubs)\n")
    if god_nodes:
        lines.append("| Document | Connects Clusters | Centrality | Mentions In | Composite Score |")
        lines.append("|----------|-------------------|------------|-------------|-----------------|")
        for n in god_nodes[:15]:
            comms = ", ".join(f"Cluster-{c}" for c in n["connects_communities"])
            centrality = n.get('centrality', n.get('score', '-'))
            lines.append(f"| {_wikilink(n['path'])} | {comms} | {centrality} | {n.get('mentions_in', 0)} | {n.get('score', '-')} |")
    else:
        lines.append("*(No cross-community hubs detected)*")
    lines.append("\n---\n")

    # ── 5. Surprising Latent Connections ──
    lines.append("## 5. Surprising Latent Connections\n")
    if surprising:
        for s in surprising[:15]:
            lines.append(f"- {_wikilink(s['doc_a'])} ↔ {_wikilink(s['doc_b'])}"
                         f" (similarity {s['similarity']}, Cluster-{s['community_a']} × Cluster-{s['community_b']})")
    else:
        lines.append("*(No surprising connections detected)*")
    lines.append("\n---\n")

    # ── 6. Active Conflicts ──
    lines.append("## 6. Active Conflicts (Requiring Attention)\n")
    if issues:
        from collections import Counter
        type_label = {
            "expired_claim": "Expired Plan / Claim",
            "orphan_page": "Orphan Page",
            "dead_link": "Broken Link",
            "duplicate_principle": "Duplicate Principle",
            "inconsistent_term": "Inconsistent Terminology",
        }
        n_high = sum(1 for i in issues if i.get("severity") == "high")
        n_med = sum(1 for i in issues if i.get("severity") == "medium")
        n_low = sum(1 for i in issues if i.get("severity") == "low")
        lines.append(f"> 🔴 {n_high} · 🟡 {n_med} · 🟢 {n_low} | Full board in `.understory/conflicts.md`\n")
        by_type = Counter(i["type"] for i in issues)
        sub_by_type: dict = {}
        for i in issues:
            sub_by_type.setdefault(i["type"], Counter())[i.get("subtype", "-")] += 1
        lines.append("| Type | Count | Subtype Distribution |")
        lines.append("|------|-------|----------------------|")
        for t, cnt in by_type.most_common():
            subs = ", ".join(f"{k}: {v}" for k, v in sub_by_type[t].items())
            lines.append(f"| {type_label.get(t, t)} | {cnt} | {subs} |")

        focus = [i for i in issues if i.get("severity") in ("high", "medium")]
        if focus:
            lines.append("\n### High & Medium Priority Issues\n")
            for it in sorted(focus, key=lambda x: 0 if x.get("severity") == "high" else 1)[:15]:
                docs = it.get("doc_a") or it.get("doc")
                docs_l = _wikilink(docs) if docs else (f"Term '{it.get('term', '')}'" if it.get("term") else "-")
                if it.get("doc_b"):
                    docs_l += f" ↔ {_wikilink(it['doc_b'])}"
                sev = SEV_ICON.get(it.get("severity"), it.get("severity", ""))
                lines.append(f"- {sev} {type_label.get(it.get('type'), it.get('type'))}: {docs_l} — {it.get('description', '')[:50]}")
    else:
        lines.append("*(No active conflicts)*")
    lines.append("\n---\n")

    # ── 7. Knowledge Network Statistics ──
    edge_stats = _load_edge_stats(vault_path)
    if edge_stats:
        lines.append("## 7. Knowledge Network Statistics\n")
        stats = edge_stats.get("stats", {})
        lines.append(f"> Nodes: {edge_stats.get('total_nodes', 0)} | Edges: {edge_stats.get('total_edges', 0)}\n")
        lines.append("| Edge Type | Count | Percentage |")
        lines.append("|-----------|-------|------------|")
        total = edge_stats.get("total_edges", 1)
        for etype, count in stats.items():
            pct = count / total * 100
            icon = {"similar": "🔗", "mentions": "📎", "supersedes": "🔄", "contradicts": "⚔️"}.get(etype, "•")
            lines.append(f"| {icon} {etype} | {count} | {pct:.1f}% |")
        lines.append("")
    lines.append("---\n")

    # ── 8. Knowledge Drift (Superseded Gaps) ──
    gaps = _load_supersede_gaps(vault_path)
    lines.append("## 8. Knowledge Drift (Superseded Gaps)\n")
    if gaps:
        lines.append(f"> Detected {len(gaps)} instances of knowledge drift\n")
        for g in gaps:
            lines.append(f"> 🔗 **[[{Path(g['superseded_doc']).stem}]]** was updated")
            lines.append(f">   but **[[{Path(g['stale_doc']).stem}]]** still cites old version")
            if g.get("old_content"):
                lines.append(f">   Old: `{g['old_content'][:50]}`")
            if g.get("new_content"):
                lines.append(f">   New: `{g['new_content'][:50]}`")
            lines.append("")
    else:
        lines.append("*(No knowledge drift detected)*\n")
    lines.append("---\n")

    # ── 9. Recent Changes ──
    lines.append("## 9. Recent Changes\n")
    recent = _recent_changed_docs(vault_path, limit=10)
    if recent:
        for rel, mtime, kind in recent:
            lines.append(f"- {mtime}: {kind} {_wikilink(rel)}")
    else:
        lines.append("*(None)*")
    lines.append("\n---\n")
    lines.append("*This file is automatically generated by index_generator.py. Do not edit manually.*")

    content = "\n".join(lines) + "\n"
    gc.atomic_write_text(gdir / "index.md", content)
    gc.rotate_logs(vault_path)
    logger.info(f"index.md generated: principles={len(principles)} communities={len(communities)} "
                f"god={len(god_nodes)} conflicts={len(issues)} gaps={len(gaps)}")
    return {"status": "ok", "principles": len(principles), "communities": len(communities),
            "god_nodes": len(god_nodes), "conflicts": len(issues), "gaps": len(gaps),
            "path": str(gdir / "index.md")}


def _recent_changed_docs(vault_path: Path, limit: int = 10):
    """Returns recently modified documents (rel, date, kind) distinguishing Created vs Updated."""
    files = gc.list_vault_markdown(vault_path)
    dated = []
    for f in files:
        try:
            st = f.stat()
            kind = "Created" if abs(st.st_mtime - st.st_ctime) < 60 else "Updated"
            dated.append((str(f.relative_to(vault_path)).replace("\\", "/"), st.st_mtime, kind))
        except OSError:
            continue
    dated.sort(key=lambda x: x[1], reverse=True)
    return [(rel, datetime.fromtimestamp(mt).strftime("%Y-%m-%d"), kind)
            for rel, mt, kind in dated[:limit]]


def main():
    parser = argparse.ArgumentParser(description="Generate AI knowledge index")
    parser.add_argument("--vault", help="Path to vault root")
    args = parser.parse_args()
    vault = vault_root.require(args.vault)
    print(json.dumps(generate_index(vault), ensure_ascii=False))


if __name__ == "__main__":
    main()
