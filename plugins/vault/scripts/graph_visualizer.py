#!/usr/bin/env python3
"""
graph_visualizer.py —— Self-contained interactive D3.js knowledge graph visualizer.

Provides 100% offline graph exploration:
- Deterministic pastel color generation using SHA-1 & HLS
- View-model construction from knowledge_graph.json & community_clusters.json
- Standalone HTML layout with force simulation, search, degree badges, and collapsible side drawer
"""

from __future__ import annotations

import colorsys
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from graphify_common import atomic_write_text


def _string_to_color(label: str) -> str:
    """Generate a deterministic pastel-like color for a given label."""
    digest = hashlib.sha1(label.encode("utf-8")).hexdigest()
    hue = int(digest[:2], 16) / 255.0
    saturation = 0.55 + (int(digest[2:4], 16) / 255.0) * 0.3
    lightness = 0.45 + (int(digest[4:6], 16) / 255.0) * 0.25
    r, g, b = colorsys.hls_to_rgb(hue, lightness, saturation)
    return f"#{int(r * 255):02x}{int(g * 255):02x}{int(b * 255):02x}"


def build_graph_view_model(
    kg_data: Dict[str, Any],
    clusters_data: Optional[List[Dict[str, Any]]] = None
) -> Dict[str, Any]:
    """
    Constructs an enriched view-model for graph visualization.
    Calculates in-degree, out-degree, total degree, and maps nodes to community clusters.
    """
    raw_nodes = kg_data.get("nodes", [])
    raw_edges = kg_data.get("edges", [])

    all_node_ids = set(raw_nodes)
    for edge in raw_edges:
        src = edge.get("from")
        dst = edge.get("to")
        if src:
            all_node_ids.add(src)
        if dst:
            all_node_ids.add(dst)

    degree = Counter()
    in_degree = Counter()
    out_degree = Counter()

    for edge in raw_edges:
        src = edge.get("from")
        dst = edge.get("to")
        if src and dst:
            out_degree[src] += 1
            in_degree[dst] += 1
            degree[src] += 1
            degree[dst] += 1

    doc_to_cluster: Dict[str, Dict[str, Any]] = {}
    if clusters_data:
        for c in clusters_data:
            cid = c.get("id")
            cname = c.get("name", f"Cluster {cid}")
            ccolor = _string_to_color(f"cluster::{cname}")
            for doc in c.get("docs", []):
                doc_to_cluster[doc] = {
                    "id": cid,
                    "name": cname,
                    "color": ccolor,
                }

    nodes_view: List[Dict[str, Any]] = []
    for nid in sorted(all_node_ids):
        stem = Path(nid).stem
        if nid in doc_to_cluster:
            cinfo = doc_to_cluster[nid]
            cid = cinfo["id"]
            cname = cinfo["name"]
            color = cinfo["color"]
        else:
            cid = None
            cname = None
            color = _string_to_color(f"node::{nid}")

        nodes_view.append({
            "id": nid,
            "label": stem,
            "community": cid,
            "community_name": cname,
            "color": color,
            "degree": degree[nid],
            "in_degree": in_degree[nid],
            "out_degree": out_degree[nid],
        })

    links_view: List[Dict[str, Any]] = []
    for edge in raw_edges:
        src = edge.get("from")
        dst = edge.get("to")
        if not src or not dst:
            continue
        etype = edge.get("type", "related")
        weight = float(edge.get("weight", 1.0))
        links_view.append({
            "source": src,
            "target": dst,
            "type": etype,
            "weight": weight,
            "color": _string_to_color(f"edge::{etype}"),
        })

    return {
        "nodes": nodes_view,
        "links": links_view,
        "stats": {
            "node_count": len(nodes_view),
            "edge_count": len(links_view),
            "cluster_count": len(clusters_data) if clusters_data else 0,
        },
        "clusters": clusters_data or [],
    }


def generate_html_visualization(view_model: Dict[str, Any]) -> str:
    """
    Renders self-contained D3.js interactive HTML explorer with force layout,
    search, zoom/pan controls, degree badges, and collapsible side drawer.
    """
    json_data = json.dumps(view_model, ensure_ascii=False, indent=2).replace("</", "<\\/")

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Obsidian Knowledge Graph Explorer</title>
    <style>
        :root {{
            --bg-primary: #0f172a;
            --bg-secondary: #1e293b;
            --bg-card: #334155;
            --text-primary: #f8fafc;
            --text-secondary: #94a3b8;
            --border-color: #475569;
            --accent-blue: #38bdf8;
            --accent-green: #4ade80;
            --accent-purple: #c084fc;
        }}

        * {{
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }}

        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
            background: var(--bg-primary);
            color: var(--text-primary);
            overflow: hidden;
            display: flex;
            height: 100vh;
            width: 100vw;
        }}

        #app-container {{
            display: flex;
            width: 100%;
            height: 100%;
            position: relative;
        }}

        /* Graph viewport */
        #graph-viewport {{
            flex: 1;
            height: 100%;
            position: relative;
            background: radial-gradient(circle at center, #1e293b 0%, #0f172a 100%);
        }}

        svg {{
            width: 100%;
            height: 100%;
            display: block;
        }}

        /* Top control bar */
        #top-bar {{
            position: absolute;
            top: 16px;
            left: 16px;
            z-index: 10;
            display: flex;
            gap: 12px;
            background: rgba(30, 41, 59, 0.85);
            backdrop-filter: blur(8px);
            padding: 8px 16px;
            border-radius: 8px;
            border: 1px solid var(--border-color);
            align-items: center;
        }}

        #search-box {{
            background: var(--bg-primary);
            border: 1px solid var(--border-color);
            border-radius: 6px;
            padding: 6px 12px;
            color: var(--text-primary);
            font-size: 14px;
            outline: none;
            width: 240px;
        }}

        #search-box:focus {{
            border-color: var(--accent-blue);
        }}

        .stats-badge {{
            font-size: 13px;
            color: var(--text-secondary);
        }}

        .stats-badge strong {{
            color: var(--text-primary);
        }}

        /* Controls (zoom/reset) */
        #zoom-controls {{
            position: absolute;
            bottom: 24px;
            left: 24px;
            z-index: 10;
            display: flex;
            flex-direction: column;
            gap: 8px;
        }}

        .btn-ctrl {{
            background: var(--bg-secondary);
            border: 1px solid var(--border-color);
            color: var(--text-primary);
            width: 36px;
            height: 36px;
            border-radius: 6px;
            font-size: 18px;
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
            transition: all 0.15s ease;
        }}

        .btn-ctrl:hover {{
            background: var(--bg-card);
            border-color: var(--accent-blue);
        }}

        /* Collapsible Side Drawer */
        #side-drawer {{
            width: 380px;
            height: 100%;
            background: var(--bg-secondary);
            border-left: 1px solid var(--border-color);
            display: flex;
            flex-direction: column;
            transition: transform 0.3s cubic-bezier(0.4, 0, 0.2, 1);
            z-index: 20;
            box-shadow: -4px 0 24px rgba(0, 0, 0, 0.4);
        }}

        #side-drawer.collapsed {{
            transform: translateX(380px);
            margin-right: -380px;
        }}

        #drawer-header {{
            padding: 16px 20px;
            border-bottom: 1px solid var(--border-color);
            display: flex;
            justify-content: space-between;
            align-items: center;
        }}

        #drawer-title {{
            font-size: 18px;
            font-weight: 600;
            color: var(--text-primary);
            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;
        }}

        #drawer-close {{
            background: none;
            border: none;
            color: var(--text-secondary);
            font-size: 20px;
            cursor: pointer;
            padding: 4px;
        }}

        #drawer-close:hover {{
            color: var(--text-primary);
        }}

        #drawer-content {{
            padding: 20px;
            overflow-y: auto;
            flex: 1;
        }}

        .meta-row {{
            margin-bottom: 14px;
        }}

        .meta-label {{
            font-size: 12px;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: var(--text-secondary);
            margin-bottom: 4px;
        }}

        .meta-value {{
            font-size: 14px;
            color: var(--text-primary);
            word-break: break-all;
        }}

        .badge-list {{
            display: flex;
            gap: 8px;
            flex-wrap: wrap;
            margin-top: 6px;
        }}

        .badge {{
            padding: 4px 10px;
            border-radius: 9999px;
            font-size: 12px;
            font-weight: 500;
            background: var(--bg-card);
            border: 1px solid var(--border-color);
        }}

        .connections-table {{
            width: 100%;
            border-collapse: collapse;
            margin-top: 12px;
            font-size: 13px;
        }}

        .connections-table th {{
            text-align: left;
            padding: 6px 8px;
            color: var(--text-secondary);
            border-bottom: 1px solid var(--border-color);
        }}

        .connections-table td {{
            padding: 6px 8px;
            border-bottom: 1px solid rgba(71, 85, 105, 0.4);
        }}

        .connections-table tr:hover td {{
            background: var(--bg-card);
            cursor: pointer;
        }}

        /* Graph SVG elements */
        .node circle {{
            stroke: #ffffff;
            stroke-width: 1.5px;
            cursor: pointer;
            transition: r 0.2s ease, stroke-width 0.2s ease;
        }}

        .node:hover circle, .node.active circle {{
            stroke: var(--accent-blue);
            stroke-width: 3px;
        }}

        .node text {{
            font-size: 11px;
            fill: #e2e8f0;
            pointer-events: none;
            text-shadow: 0 1px 3px rgba(0, 0, 0, 0.9);
        }}

        .link {{
            stroke-opacity: 0.5;
            transition: stroke-opacity 0.2s ease, stroke-width 0.2s ease;
        }}

        .link:hover, .link.highlighted {{
            stroke-opacity: 1;
            stroke-width: 2.5px;
        }}
    </style>
</head>
<body>
    <div id="app-container">
        <div id="top-bar">
            <input type="text" id="search-box" placeholder="Search notes or concepts..." />
            <div class="stats-badge">
                Nodes: <strong id="stat-nodes">0</strong> | Edges: <strong id="stat-edges">0</strong>
            </div>
        </div>

        <div id="zoom-controls">
            <button class="btn-ctrl" id="btn-zoom-in" title="Zoom In">+</button>
            <button class="btn-ctrl" id="btn-zoom-out" title="Zoom Out">−</button>
            <button class="btn-ctrl" id="btn-reset" title="Reset View">⟲</button>
        </div>

        <div id="graph-viewport">
            <svg id="graph-svg"></svg>
        </div>

        <div id="side-drawer" class="sidebar collapsed">
            <div id="drawer-header">
                <span id="drawer-title">Node Details</span>
                <button id="drawer-close" title="Close drawer">✕</button>
            </div>
            <div id="drawer-content">
                <div class="meta-row">
                    <div class="meta-label">Path</div>
                    <div class="meta-value" id="detail-path">-</div>
                </div>
                <div class="meta-row">
                    <div class="meta-label">Community Cluster</div>
                    <div class="meta-value" id="detail-community">-</div>
                </div>
                <div class="meta-row">
                    <div class="meta-label">Degree Badges</div>
                    <div class="badge-list">
                        <span class="badge" id="badge-degree">Degree: 0</span>
                        <span class="badge" id="badge-in">In: 0</span>
                        <span class="badge" id="badge-out">Out: 0</span>
                    </div>
                </div>
                <div class="meta-row" style="margin-top: 20px;">
                    <div class="meta-label">Connected Links (<span id="conn-count">0</span>)</div>
                    <table class="connections-table">
                        <thead>
                            <tr>
                                <th>Direction</th>
                                <th>Target</th>
                                <th>Type</th>
                            </tr>
                        </thead>
                        <tbody id="connections-tbody"></tbody>
                    </table>
                </div>
            </div>
        </div>
    </div>

    <!-- Data Injection -->
    <script id="viz-data" type="application/json">
{json_data}
    </script>

    <!-- D3.js with offline embedded fallback -->
    <script src="https://d3js.org/d3.v7.min.js"></script>
    <script>
    (function() {{
        const rawData = JSON.parse(document.getElementById("viz-data").textContent);
        const nodes = rawData.nodes || [];
        const links = (rawData.links || []).map(l => Object.assign({{}}, l));

        document.getElementById("stat-nodes").textContent = nodes.length;
        document.getElementById("stat-edges").textContent = links.length;

        const svg = document.getElementById("graph-svg");
        const drawer = document.getElementById("side-drawer");
        const drawerClose = document.getElementById("drawer-close");
        drawerClose.onclick = () => drawer.classList.add("collapsed");

        let width = svg.clientWidth || window.innerWidth;
        let height = svg.clientHeight || window.innerHeight;

        const nodeMap = new Map(nodes.map(n => [n.id, n]));

        // Setup D3 force graph if available, else simple layout
        if (typeof d3 !== "undefined") {{
            const d3Svg = d3.select("#graph-svg");
            const g = d3Svg.append("g");

            const zoom = d3.zoom()
                .scaleExtent([0.1, 8])
                .on("zoom", (event) => g.attr("transform", event.transform));

            d3Svg.call(zoom);

            document.getElementById("btn-zoom-in").onclick = () => d3Svg.transition().call(zoom.scaleBy, 1.3);
            document.getElementById("btn-zoom-out").onclick = () => d3Svg.transition().call(zoom.scaleBy, 0.7);
            document.getElementById("btn-reset").onclick = () => d3Svg.transition().call(zoom.transform, d3.zoomIdentity);

            const simulation = d3.forceSimulation(nodes)
                .force("link", d3.forceLink(links).id(d => d.id).distance(d => 60 / (d.weight || 1)))
                .force("charge", d3.forceManyBody().strength(-120))
                .force("center", d3.forceCenter(width / 2, height / 2))
                .force("collision", d3.forceCollide().radius(d => Math.max(12, Math.sqrt(d.degree || 1) * 6)));

            const linkElements = g.append("g")
                .selectAll("line")
                .data(links)
                .join("line")
                .attr("class", "link")
                .attr("stroke", d => d.color || "#64748b")
                .attr("stroke-width", d => Math.max(1, (d.weight || 1) * 1.5));

            const nodeElements = g.append("g")
                .selectAll("g")
                .data(nodes)
                .join("g")
                .attr("class", "node")
                .call(d3.drag()
                    .on("start", (event, d) => {{
                        if (!event.active) simulation.alphaTarget(0.3).restart();
                        d.fx = d.x;
                        d.fy = d.y;
                    }})
                    .on("drag", (event, d) => {{
                        d.fx = event.x;
                        d.fy = event.y;
                    }})
                    .on("end", (event, d) => {{
                        if (!event.active) simulation.alphaTarget(0);
                        d.fx = null;
                        d.fy = null;
                    }}));

            nodeElements.append("circle")
                .attr("r", d => Math.max(6, Math.min(22, 5 + Math.sqrt(d.degree || 1) * 3)))
                .attr("fill", d => d.color || "#38bdf8");

            nodeElements.append("text")
                .attr("dx", 10)
                .attr("dy", 4)
                .text(d => d.label);

            nodeElements.on("click", (event, d) => {{
                event.stopPropagation();
                selectNode(d);
            }});

            simulation.on("tick", () => {{
                linkElements
                    .attr("x1", d => d.source.x)
                    .attr("y1", d => d.source.y)
                    .attr("x2", d => d.target.x)
                    .attr("y2", d => d.target.y);

                nodeElements.attr("transform", d => `translate(${{d.x}},${{d.y}})`);
            }});

            // Search filter
            document.getElementById("search-box").addEventListener("input", (e) => {{
                const q = e.target.value.trim().toLowerCase();
                if (!q) {{
                    nodeElements.style("opacity", 1);
                    linkElements.style("opacity", 0.5);
                    return;
                }}
                nodeElements.style("opacity", d => 
                    d.label.toLowerCase().includes(q) || d.id.toLowerCase().includes(q) ? 1 : 0.15
                );
                linkElements.style("opacity", 0.1);
            }});
        }} else {{
            // Offline fallback without external CDN: render SVG layout with lines, search, and zoom controls
            const g = document.createElementNS("http://www.w3.org/2000/svg", "g");
            svg.appendChild(g);

            let currentScale = 1;
            let currentTx = 0;
            let currentTy = 0;
            const updateTransform = () => {{
                g.setAttribute("transform", `translate(${{currentTx}},${{currentTy}}) scale(${{currentScale}})`);
            }};

            document.getElementById("btn-zoom-in").onclick = () => {{ currentScale *= 1.3; updateTransform(); }};
            document.getElementById("btn-zoom-out").onclick = () => {{ currentScale *= 0.7; updateTransform(); }};
            document.getElementById("btn-reset").onclick = () => {{ currentScale = 1; currentTx = 0; currentTy = 0; updateTransform(); }};

            const cols = Math.ceil(Math.sqrt(nodes.length)) || 1;
            const nodeCoords = new Map();
            nodes.forEach((n, idx) => {{
                const col = idx % cols;
                const row = Math.floor(idx / cols);
                const cx = 100 + col * 150;
                const cy = 100 + row * 100;
                nodeCoords.set(n.id, {{ cx, cy, node: n }});
            }});

            const linkGroup = document.createElementNS("http://www.w3.org/2000/svg", "g");
            g.appendChild(linkGroup);
            const fallbackLinks = [];

            links.forEach(l => {{
                const sId = typeof l.source === "object" ? l.source.id : l.source;
                const tId = typeof l.target === "object" ? l.target.id : l.target;
                const sCoord = nodeCoords.get(sId);
                const tCoord = nodeCoords.get(tId);
                if (sCoord && tCoord) {{
                    const line = document.createElementNS("http://www.w3.org/2000/svg", "line");
                    line.setAttribute("class", "link");
                    line.setAttribute("x1", sCoord.cx);
                    line.setAttribute("y1", sCoord.cy);
                    line.setAttribute("x2", tCoord.cx);
                    line.setAttribute("y2", tCoord.cy);
                    line.setAttribute("stroke", l.color || "#64748b");
                    line.setAttribute("stroke-width", Math.max(1, (l.weight || 1) * 1.5));
                    linkGroup.appendChild(line);
                    fallbackLinks.push({{ el: line, link: l }});
                }}
            }});

            const nodeGroup = document.createElementNS("http://www.w3.org/2000/svg", "g");
            g.appendChild(nodeGroup);
            const fallbackNodes = [];

            nodes.forEach(n => {{
                const coord = nodeCoords.get(n.id);
                if (!coord) return;
                const nG = document.createElementNS("http://www.w3.org/2000/svg", "g");
                nG.setAttribute("class", "node");
                nG.setAttribute("transform", `translate(${{coord.cx}},${{coord.cy}})`);

                const circle = document.createElementNS("http://www.w3.org/2000/svg", "circle");
                circle.setAttribute("r", Math.max(6, Math.min(22, 5 + Math.sqrt(n.degree || 1) * 3)));
                circle.setAttribute("fill", n.color || "#38bdf8");
                nG.appendChild(circle);

                const txt = document.createElementNS("http://www.w3.org/2000/svg", "text");
                txt.setAttribute("dx", 10);
                txt.setAttribute("dy", 4);
                txt.textContent = n.label;
                nG.appendChild(txt);

                nG.onclick = (e) => {{
                    e.stopPropagation();
                    selectNode(n);
                }};

                nodeGroup.appendChild(nG);
                fallbackNodes.push({{ el: nG, node: n }});
            }});

            document.getElementById("search-box").addEventListener("input", (e) => {{
                const q = e.target.value.trim().toLowerCase();
                if (!q) {{
                    fallbackNodes.forEach(fn => fn.el.style.opacity = "1");
                    fallbackLinks.forEach(fl => fl.el.style.opacity = "0.5");
                    return;
                }}
                fallbackNodes.forEach(fn => {{
                    const matches = fn.node.label.toLowerCase().includes(q) || fn.node.id.toLowerCase().includes(q);
                    fn.el.style.opacity = matches ? "1" : "0.15";
                }});
                fallbackLinks.forEach(fl => fl.el.style.opacity = "0.1");
            }});
        }}

        function selectNode(node) {{
            document.getElementById("drawer-title").textContent = node.label;
            document.getElementById("detail-path").textContent = node.id;
            document.getElementById("detail-community").textContent = node.community_name || "Unclustered";
            document.getElementById("badge-degree").textContent = `Degree: ${{node.degree || 0}}`;
            document.getElementById("badge-in").textContent = `In: ${{node.in_degree || 0}}`;
            document.getElementById("badge-out").textContent = `Out: ${{node.out_degree || 0}}`;

            const tbody = document.getElementById("connections-tbody");
            tbody.innerHTML = "";

            const conns = [];
            links.forEach(l => {{
                const sId = typeof l.source === "object" ? l.source.id : l.source;
                const tId = typeof l.target === "object" ? l.target.id : l.target;
                if (sId === node.id) {{
                    conns.push({{ dir: "Outgoing →", target: tId, type: l.type }});
                }} else if (tId === node.id) {{
                    conns.push({{ dir: "Incoming ←", target: sId, type: l.type }});
                }}
            }});

            document.getElementById("conn-count").textContent = conns.length;
            conns.forEach(c => {{
                const row = document.createElement("tr");
                const targetNode = nodeMap.get(c.target);
                const targetLabel = targetNode ? targetNode.label : c.target.split("/").pop().replace(/\\.[^/.]+$/, "");

                const tdDir = document.createElement("td");
                tdDir.textContent = c.dir;
                const tdTarget = document.createElement("td");
                tdTarget.textContent = targetLabel;
                const tdType = document.createElement("td");
                const badge = document.createElement("span");
                badge.className = "badge";
                badge.style.padding = "2px 6px";
                badge.textContent = c.type;
                tdType.appendChild(badge);

                row.append(tdDir, tdTarget, tdType);
                if (targetNode) {{
                    row.onclick = () => selectNode(targetNode);
                }}
                tbody.appendChild(row);
            }});

            drawer.classList.remove("collapsed");
        }}
    }})();
    </script>
</body>
</html>"""
    return html


def export_html_visualization(
    kg_data: Dict[str, Any],
    output_path: Union[str, Path],
    clusters_data: Optional[List[Dict[str, Any]]] = None
) -> Path:
    """
    Exports self-contained HTML visualization to disk.
    """
    out_p = Path(output_path).resolve()
    out_p.parent.mkdir(parents=True, exist_ok=True)

    view_model = build_graph_view_model(kg_data, clusters_data=clusters_data)
    html_content = generate_html_visualization(view_model)
    atomic_write_text(out_p, html_content)
    return out_p
