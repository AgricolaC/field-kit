#!/usr/bin/env python3
"""
vault_cli.py —— Command line interface for the zero-API vault engine.

Every command returns a Result: the data it produced, plus how to say it to a
person. One renderer decides between the two. Commands do not print, do not
resolve the vault root themselves, and can be called directly in a test.
"""

import argparse
import json
import re
import sys
import time
from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Callable, Optional, Sequence

SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS_DIR))

import horizon
import vault_root
from day_boundary import DayBoundaryEngine, DayBoundaryError
from note_adapter import VaultNote, ProvenanceMetadata
from semantic_engine import SemanticEngine
from vault_staging import is_supported_ingest_file, stage_note_in_vault


# ───────────────────────────────────────────
# Command results
# ───────────────────────────────────────────

@dataclass(frozen=True)
class Result:
    """What a command produced, and how to say it out loud."""
    data: dict
    lines: Sequence[str] = field(default_factory=tuple)
    exit_code: int = 0


def emit(result: Result, as_json: bool) -> int:
    if as_json:
        print(json.dumps(result.data, indent=2, ensure_ascii=False))
    elif result.lines:
        print("\n".join(result.lines))
    return result.exit_code


class CommandError(Exception):
    """A command could not run. Reported on stderr with a non-zero exit."""


# ───────────────────────────────────────────
# Shared resolution
# ───────────────────────────────────────────

def resolve_vault(explicit: Optional[str]) -> Path:
    if explicit:
        return Path(explicit).expanduser().resolve()
    resolved = vault_root.from_env() or vault_root.find() or vault_root.global_default()
    if resolved is None:
        raise CommandError(
            "No Obsidian vault root (.obsidian or .understory) detected. "
            "Please pass --vault /path/to/vault")
    return resolved


def _store(vault: Path) -> SemanticEngine:
    return SemanticEngine(db_path=str(vault / ".understory" / "vectors.sqlite"))


def _timed(fn):
    start = time.time()
    value = fn()
    return value, int((time.time() - start) * 1000)


# ───────────────────────────────────────────
# Commands
# ───────────────────────────────────────────

def _enable_background_qos() -> None:
    """Pin heavy indexing threads to macOS Efficiency cores (equivalent to taskpolicy -b)."""
    if sys.platform != "darwin":
        return
    try:
        import ctypes
        lib = ctypes.CDLL("/usr/lib/system/libsystem_pthread.dylib")
        lib.pthread_set_qos_class_self_np(0x09, 0)  # QOS_CLASS_BACKGROUND
    except Exception:
        pass


def cmd_index(args) -> Result:
    if not getattr(args, "foreground", False):
        _enable_background_qos()
    vault = resolve_vault(args.vault)
    engine = _store(vault)
    summary, ms = _timed(
        lambda: engine.index_vault(vault_root=str(vault), incremental=not args.force))
    summary["duration_ms"] = ms

    lines = [f"✓ Vault indexed in {ms}ms:",
             f"  - Indexed files: {summary['indexed_files']}",
             f"  - Skipped (unchanged): {summary['skipped_files']}",
             f"  - Total chunks in DB: {summary['total_chunks']}"]
    if "total_links" in summary:
        lines.append(f"  - Total wikilinks in DB: {summary['total_links']}")
    return Result(summary, lines)


def cmd_graph(args) -> Result:
    vault = resolve_vault(args.vault)
    from graph_analyzer import analyze
    res, ms = _timed(lambda: analyze(vault))
    res["duration_ms"] = ms

    if res.get("status") != "ok":
        return Result(res, [f"\n🌐 Vault Graph Analysis ({ms}ms)\n",
                            f"Error: {res.get('message', 'Unknown error')}"])
    lines = [f"\n🌐 Vault Graph Analysis ({ms}ms)\n",
             f"• Algorithm: {res.get('algorithm')}",
             f"• Community Clusters: {res.get('communities')}",
             f"• God Nodes (Hubs): {res.get('god_nodes')}",
             f"• Surprising Connections: {res.get('surprising')}",
             f"• Output files written to: {vault / '.understory'}\n"]
    if res.get("store_gaps"):
        lines.insert(1, f"⚠ Vector store predates: {', '.join(res['store_gaps'])} "
                        f"— run `vault_cli.py index --force`\n")

    if getattr(args, "html", None):
        html_arg = args.html
        if html_arg == "default" or html_arg is True:
            html_path = vault / ".understory" / "knowledge_graph.html"
        else:
            html_path = Path(html_arg)
            if not html_path.is_absolute():
                html_path = (vault / html_path).resolve()

        from graph_visualizer import export_html_visualization
        kg_file = vault / ".understory" / "knowledge_graph.json"
        clusters_file = vault / ".understory" / "community_clusters.json"

        kg_data = {}
        if kg_file.exists():
            try:
                kg_data = json.loads(kg_file.read_text(encoding="utf-8"))
            except Exception:
                pass

        clusters_data = None
        if clusters_file.exists():
            try:
                c_json = json.loads(clusters_file.read_text(encoding="utf-8"))
                clusters_data = c_json.get("communities")
            except Exception:
                pass

        exported_p = export_html_visualization(kg_data, html_path, clusters_data=clusters_data)
        res["html_export"] = str(exported_p)
        lines.append(f"• Interactive HTML Graph: {exported_p}\n")

    return Result(res, lines)


def cmd_lint(args) -> Result:
    vault = resolve_vault(args.vault)
    from lint import lint_vault
    report, ms = _timed(lambda: lint_vault(vault, auto_fix=args.fix, single_doc=args.doc))
    data = report.to_dict()
    data["duration_ms"] = ms
    s = report.summary
    lines = [f"\n🔎 Vault Knowledge Lint ({ms}ms)\n",
             f"• Open Conflicts: {s.open_total} (High: {s.high}, "
             f"Medium: {s.medium}, Low: {s.low})",
             f"• Resolved: {s.resolved} | Auto-fixed: {s.auto_fixed}",
             f"• Report saved: {vault / '.understory' / 'conflicts.json'}\n"]
    return Result(data, lines)


def _load_cluster_map(vault_root: Optional[Path]) -> dict[str, str]:
    if not vault_root:
        return {}
    clusters_path = Path(vault_root) / ".understory" / "community_clusters.json"
    if not clusters_path.is_file():
        return {}
    try:
        data = json.loads(clusters_path.read_text(encoding="utf-8"))
        mapping: dict[str, str] = {}
        for comm in data.get("communities", []):
            name = comm.get("name", "")
            if not name:
                continue
            for doc in comm.get("docs", []):
                mapping[doc] = name
                mapping[Path(doc).stem] = name
                if doc.endswith(".md"):
                    mapping[doc[:-3]] = name
        return mapping
    except Exception:
        return {}


def cmd_search(args) -> Result:
    vault = resolve_vault(args.vault)
    engine = _store(vault)
    if not args.no_auto_index:
        engine.index_vault(vault_root=str(vault), incremental=True)

    cluster_map = _load_cluster_map(vault)

    hits, ms = _timed(
        lambda: engine.search(query=args.query, top_k=args.top_k, min_score=args.min_score))
    data = {
        "query": args.query,
        "duration_ms": ms,
        "hits": [{"doc_path": h.doc_path, "header_path": h.header_path, "score": h.score,
                  "line_start": h.line_start, "excerpt": h.excerpt} for h in hits],
    }

    if getattr(args, "expand_graph", False):
        graph_ctx = engine.expand_subgraph_context([h.doc_path for h in hits], depth=getattr(args, "graph_depth", 1))
        data["graph_context"] = graph_ctx
        for h_dict in data["hits"]:
            h_dict["graph_context"] = graph_ctx.get(h_dict["doc_path"], {"incoming": [], "outgoing": []})

    lines = [f'\n🔍 Semantic Search for: "{args.query}" ({ms}ms)\n']
    if not hits:
        lines.append("No matching notes found above threshold.")
    for i, h in enumerate(hits, 1):
        cluster_name = cluster_map.get(h.doc_path) or cluster_map.get(Path(h.doc_path).stem)
        cluster_badge = f" [Cluster: {cluster_name}]" if cluster_name else ""
        lines.append(f"{i}. [[{h.doc_path}]] (Relevance: {int(h.score * 100)}%){cluster_badge}")
        if h.header_path != "Root":
            lines.append(f"   Section: {h.header_path} (Line {h.line_start})")
        lines.append(f'   "{h.excerpt}"')
        if getattr(args, "expand_graph", False):
            ctx = data["graph_context"].get(h.doc_path, {"incoming": [], "outgoing": []})
            in_links = ", ".join(f"[[{s}]]" for s in ctx.get("incoming", [])) if ctx.get("incoming") else "None"
            out_links = ", ".join(f"[[{s}]]" for s in ctx.get("outgoing", [])) if ctx.get("outgoing") else "None"
            lines.append(f"   Incoming backlinks: {in_links}")
            lines.append(f"   Outgoing references: {out_links}")
        lines.append("")
    return Result(data, lines)


def _provenance_from(args) -> Optional[ProvenanceMetadata]:
    if not (getattr(args, "agent", None) and getattr(args, "session", None)):
        return None
    return ProvenanceMetadata(
        agent_harness=args.agent,
        session_id=args.session,
        created_at=time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        session_note=getattr(args, "session_note", "") or getattr(args, "note", "") or "",
        prompt_summary=getattr(args, "summary", "") or "",
    )


def _csv(value: Optional[str]) -> list:
    return [v.strip() for v in value.split(",") if v.strip()] if value else []


def cmd_note_create(args) -> Result:
    vault = resolve_vault(args.vault)
    tags, aliases = _csv(args.tags), _csv(args.aliases)
    prov = _provenance_from(args)
    note = VaultNote.create(
        file_path=Path(args.file).resolve(), body=args.body or "", title=args.title,
        tags=tags, aliases=aliases, provenance=prov,
        auto_index=not args.no_index, vault_root=vault)

    data = {"status": "ok", "path": str(note.path), "title": note.get_property("title"),
            "tags": note.get_property("tags", []), "has_provenance": note.provenance is not None}
    lines = [f"✓ Created note: {note.path.name}"]
    if tags:
        lines.append(f"  Tags: {tags}")
    if prov:
        lines.append(f"  Provenance: {prov.agent_harness} ({prov.session_id[:8]}...)")
    return Result(data, lines)


def cmd_note_read(args) -> Result:
    target = Path(args.file).resolve()
    if not target.is_file():
        raise CommandError(f"File not found: {target}")
    note = VaultNote.load(target)
    data = {"path": str(note.path), "frontmatter": note.frontmatter, "body": note.body,
            "provenance": asdict(note.provenance) if note.provenance else None}

    lines = [f"\n📄 Note: {note.path.name}\n"]
    if note.frontmatter:
        lines.append("Frontmatter:")
        lines += [f"  {k}: {v}" for k, v in note.frontmatter.items()]
    lines.append("\nBody:")
    lines.append(note.body[:500] + ("..." if len(note.body) > 500 else ""))
    return Result(data, lines)


def cmd_note_set(args) -> Result:
    target = Path(args.file).resolve()
    if not target.is_file():
        raise CommandError(f"File not found: {target}")
    vault = resolve_vault(args.vault)
    note = VaultNote.load(target)
    try:
        val = json.loads(args.val)
    except Exception:
        val = args.val
    note.set_property(args.key, val)
    note.save(auto_index=not args.no_index, vault_root=vault)
    return Result({"status": "ok", "path": str(note.path), "key": args.key, "val": val},
                  [f"✓ Updated {note.path.name}: {args.key} = {val}"])


def cmd_note_links(args) -> Result:
    target = Path(args.file).resolve()
    if not target.is_file():
        raise CommandError(f"File not found: {target}")
    vault = resolve_vault(args.vault)
    note = VaultNote.load(target)
    links = note.extract_links()
    broken = note.validate_links(vault_root=vault)

    data = {"path": str(note.path), "total_links": len(links),
            "links": [{"target": l.target_stem, "line": l.line_num, "raw": l.raw_link}
                      for l in links],
            "broken_links": broken}
    lines = [f"\n🔗 Wikilinks in {note.path.name} ({len(links)} total):\n"]
    lines += [f"  Line {l.line_num}: [[{l.target_stem}]] "
              f"({'❌ BROKEN' if l.target_stem in broken else '✓ valid'})" for l in links]
    return Result(data, lines)


def cmd_provenance(args) -> Result:
    target = Path(args.file).resolve()
    if not target.exists():
        raise CommandError(f"Target file does not exist: {target}")
    meta = _provenance_from(args)
    try:
        note = VaultNote.load(target)
    except Exception as err:
        raise CommandError(f"Failed to load note {target}: {err}") from err
    if not note.attach_provenance(meta):
        raise CommandError(f"Failed to attach provenance to {target}")
    return Result(
        {"status": "ok", "path": str(target), "agent": args.agent, "session": args.session},
        [f"✓ Attached provenance to {target.name} "
         f"(harness: {args.agent}, session: {args.session[:8]}...)"])


def cmd_ingest(args) -> Result:
    source = Path(args.input).resolve()
    if not source.exists():
        raise CommandError(f"Input path not found: {source}")

    if args.output_dir:
        out_dir = Path(args.output_dir).resolve()
        vault = Path(args.vault).resolve() if args.vault else None
        if not args.no_index and vault is None:
            vault = resolve_vault(None)
    else:
        vault = resolve_vault(args.vault)
        out_dir = vault / "00_Inbox" / "staging"

    att_dir = Path(args.attachments_dir).resolve() if args.attachments_dir else out_dir / "attachments"
    prov = _provenance_from(args)

    if source.is_file():
        targets = [source]
    else:
        targets = [f for f in sorted(source.iterdir())
                   if f.is_file() and is_supported_ingest_file(f)]
        if not targets:
            return Result({"total_files": 0, "duration_ms": 0, "results": []},
                          [f"No supported files found in directory: {source}"])

    options = {"threshold": args.threshold, "dpi": args.dpi,
               "force_ocr": args.force_ocr,
               "technical_pdf": getattr(args, "mode", "text") == "technical",
               "force": getattr(args, "force", False)}

    results = []
    start_all = time.time()
    for target in targets:
        t0 = time.time()
        try:
            staged = stage_note_in_vault(
                source_path=target, vault_root=vault, output_dir=out_dir,
                attachments_dir=att_dir, provenance=prov,
                auto_index=not args.no_index, **options)
            results.append({"status": "ok", "source": str(target), "type": staged.source_type,
                            "staged_note": str(staged.target_path), "title": staged.title,
                            "duration_ms": int((time.time() - t0) * 1000),
                            "metadata": staged.metadata, "attachments": staged.attachments})
        except Exception as e:
            results.append({"status": "error", "source": str(target), "error": str(e)})

    total_ms = int((time.time() - start_all) * 1000)
    data = {"total_files": len(results), "duration_ms": total_ms, "results": results}

    lines = [f"\n✓ Ingest Completed: Processed {len(results)} file(s) in {total_ms}ms\n"]
    for r in results:
        if r.get("status") == "ok":
            lines.append(f"• File: {Path(r['source']).name} ({r['type']})")
            lines.append(f"  Staged Note: {r['staged_note']}")
            if r["type"] == "pdf":
                m = r.get("metadata", {})
                lines.append(f"  Pages: {m.get('total-pages', 0)} total | "
                             f"{m.get('digital-pages', 0)} digital | "
                             f"{m.get('scanned-pages', 0)} scanned")
            lines.append(f"  Duration: {r['duration_ms']} ms\n")
        else:
            lines.append(f"✗ File: {Path(r['source']).name}: {r.get('error')}\n")
    return Result(data, lines)


def cmd_today(args: argparse.Namespace) -> Result:
    vault = resolve_vault(getattr(args, "vault", None))
    res = DayBoundaryEngine.scaffold_today(
        vault=vault,
        target_date=getattr(args, "date", None),
        vitality_physical=getattr(args, "vitality_physical", 4.0),
        vitality_mental=getattr(args, "vitality_mental", 3.0),
        waking=getattr(args, "waking", "08:30") or "08:30",
        force=getattr(args, "force", False),
    )
    lines = res.pop("lines", [])
    return Result(data=res, lines=lines)


def cmd_debrief(args: argparse.Namespace) -> Result:
    vault = resolve_vault(getattr(args, "vault", None))
    try:
        res = DayBoundaryEngine.seal_debrief(
            vault=vault,
            target_date=getattr(args, "date", None),
            completed=getattr(args, "completed", "") or "",
            learnings=getattr(args, "learnings", "") or "",
            pursuit=getattr(args, "pursuit", None),
            milestone=getattr(args, "milestone", None),
        )
    except DayBoundaryError as e:
        raise CommandError(str(e)) from e
    lines = res.pop("lines", [])
    return Result(data=res, lines=lines)


# ───────────────────────────────────────────
# Parser
# ───────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Zero-API Vault Semantic Search & Provenance CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("index", help="Index or update vault semantic vector store")
    p.add_argument("--vault", help="Path to vault root (default: auto-detect)")
    p.add_argument("--force", action="store_true", help="Force re-indexing of all files")
    p.add_argument("--foreground", action="store_true", help="Run on performance cores instead of background Efficiency cores")
    p.add_argument("--json", action="store_true", help="Output JSON format")
    p.set_defaults(func=cmd_index)

    p = sub.add_parser("graph", help="Analyze vault topology, community clusters, and god nodes")
    p.add_argument("--vault", help="Path to vault root (default: auto-detect)")
    p.add_argument("--html", nargs="?", const="default", default=None,
                   help="Export interactive D3 HTML graph (optional output path, default: .understory/knowledge_graph.html)")
    p.add_argument("--json", action="store_true", help="Output JSON format")
    p.set_defaults(func=cmd_graph)

    p = sub.add_parser("lint", help="Lint vault for knowledge conflicts, broken links, and orphans")
    p.add_argument("--vault", help="Path to vault root (default: auto-detect)")
    p.add_argument("--fix", action="store_true", help="Auto-clean broken links")
    p.add_argument("--doc", help="Incremental lint for a single document")
    p.add_argument("--json", action="store_true", help="Output JSON format")
    p.set_defaults(func=cmd_lint)

    p_note = sub.add_parser("note", help="Manage vault notes, frontmatter, and links")
    note_sub = p_note.add_subparsers(dest="note_command", required=True)

    p = note_sub.add_parser("create", help="Create or overwrite note with frontmatter & provenance")
    p.add_argument("file", help="Path to markdown note to create")
    p.add_argument("--title", help="Note title (defaults to filename stem)")
    p.add_argument("--tags", help="Comma-separated tags (e.g. 'ml,optimization')")
    p.add_argument("--aliases", help="Comma-separated aliases")
    p.add_argument("--body", default="", help="Note markdown body content")
    p.add_argument("--agent", help="Provenance harness ID (agy | claude-code | codex | grok)")
    p.add_argument("--session", help="Provenance session UUID")
    p.add_argument("--session-note", help="Wikilink to companion session log note")
    p.add_argument("--summary", help="1-sentence task or prompt intent")
    p.add_argument("--vault", help="Path to vault root")
    p.add_argument("--no-index", action="store_true", help="Skip immediate auto-indexing")
    p.add_argument("--json", action="store_true", help="Output JSON format")
    p.set_defaults(func=cmd_note_create)

    p = note_sub.add_parser("read", help="Read note frontmatter and body")
    p.add_argument("file", help="Path to markdown note")
    p.add_argument("--json", action="store_true", help="Output JSON format")
    p.set_defaults(func=cmd_note_read)

    p = note_sub.add_parser("set", help="Set frontmatter property on an existing note")
    p.add_argument("file", help="Path to markdown note")
    p.add_argument("--key", required=True, help="Frontmatter property key")
    p.add_argument("--val", required=True, help="Property value (string or JSON)")
    p.add_argument("--vault", help="Path to vault root")
    p.add_argument("--no-index", action="store_true", help="Skip immediate auto-indexing")
    p.add_argument("--json", action="store_true", help="Output JSON format")
    p.set_defaults(func=cmd_note_set)

    p = note_sub.add_parser("links", help="Inspect and validate wikilinks in a note")
    p.add_argument("file", help="Path to markdown note")
    p.add_argument("--vault", help="Path to vault root")
    p.add_argument("--json", action="store_true", help="Output JSON format")
    p.set_defaults(func=cmd_note_links)

    p = sub.add_parser("search", help="Query vault semantically")
    p.add_argument("query", help="Natural language search query")
    p.add_argument("--vault", help="Path to vault root (default: auto-detect)")
    p.add_argument("--top-k", type=int, default=5, help="Max results to return (default: 5)")
    p.add_argument("--min-score", type=float, default=0.25,
                   help="Minimum similarity score (default: 0.25)")
    p.add_argument("--no-auto-index", action="store_true",
                   help="Skip automatic incremental indexing")
    p.add_argument("--expand-graph", action="store_true",
                   help="Expand topological subgraph neighborhood (incoming backlinks & outgoing references)")
    p.add_argument("--graph-depth", type=int, default=1,
                   help="Depth for subgraph expansion (default: 1)")
    p.add_argument("--json", action="store_true", help="Output JSON format")
    p.set_defaults(func=cmd_search)

    p = sub.add_parser("provenance", help="Attach session provenance to a note")
    p.add_argument("file", help="Path to markdown file")
    p.add_argument("--agent", required=True, help="Harness ID (agy | claude-code | codex | grok)")
    p.add_argument("--session", required=True, help="Session UUID")
    p.add_argument("--note", help="Wikilink to companion session log note")
    p.add_argument("--summary", help="1-sentence task or prompt intent")
    p.add_argument("--json", action="store_true", help="Output JSON format")
    p.set_defaults(func=cmd_provenance)

    p = sub.add_parser("ingest", help="Multi-modal zero-token ingestion (PDF, text, webclips, transcripts)")
    p.add_argument("input", help="Path to input file or directory")
    p.add_argument("-o", "--output-dir", help="Directory where .staged.md is written")
    p.add_argument("--attachments-dir", help="Directory where rasterized page images are saved")
    p.add_argument("-t", "--threshold", type=int, default=50,
                   help="Char count threshold for digital pass (default: 50)")
    p.add_argument("--dpi", type=int, default=200,
                   help="DPI resolution for rasterization (default: 200)")
    p.add_argument("--force-ocr", action="store_true", help="Force rasterization on all pages")
    p.add_argument("--mode", choices=["text", "technical"], default="text",
                   help="PDF extraction mode (text or technical)")
    p.add_argument("--force", action="store_true",
                   help="Re-extract even if an identical source hash is already staged")
    p.add_argument("--agent", help="Provenance harness ID (agy | claude-code | codex | grok)")
    p.add_argument("--session", help="Provenance session UUID")
    p.add_argument("--session-note", help="Wikilink to companion session log note")
    p.add_argument("--summary", help="1-sentence task or prompt intent")
    p.add_argument("--vault", help="Path to Obsidian vault root (auto-detected if omitted)")
    p.add_argument("--no-index", action="store_true", help="Skip immediate auto-indexing")
    p.add_argument("--json", action="store_true", help="Output execution summary as JSON")
    p.set_defaults(func=cmd_ingest)
    p = sub.add_parser("today", help="Morning intake: generate Daily Cockpit 40_Journal/YYYY-MM-DD.md")
    p.add_argument("--vault", help="Path to vault root (default: auto-detect)")
    p.add_argument("--date", help="Override date (YYYY-MM-DD)")
    p.add_argument("--vitality-physical", type=float, default=4.0, help="Physical vitality rating 1-5 (default: 4.0)")
    p.add_argument("--vitality-mental", type=float, default=3.0, help="Mental vitality rating 1-5 (default: 3.0)")
    p.add_argument("--waking", default="08:30", help="Waking time (default: 08:30)")
    p.add_argument("--force", action="store_true", help="Overwrite today's cockpit if already exists")
    p.add_argument("--json", action="store_true", help="Output JSON format")
    p.set_defaults(func=cmd_today)

    p = sub.add_parser("debrief", help="Evening closure: extract accomplishments and seal Daily Cockpit to frozen")
    p.add_argument("--vault", help="Path to vault root (default: auto-detect)")
    p.add_argument("--date", help="Override date (YYYY-MM-DD)")
    p.add_argument("--completed", default="", help="Summary of completed deliverables")
    p.add_argument("--learnings", default="", help="Learnings, blockers, or friction notes")
    p.add_argument("--pursuit", help="Path or name of pursuit to update")
    p.add_argument("--milestone", help="Milestone text to mark completed in pursuit")
    p.add_argument("--json", action="store_true", help="Output JSON format")
    p.set_defaults(func=cmd_debrief)

    return parser


def main() -> int:
    args = build_parser().parse_args()
    try:
        result = args.func(args)
    except CommandError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    return emit(result, getattr(args, "json", False))


if __name__ == "__main__":
    sys.exit(main())
