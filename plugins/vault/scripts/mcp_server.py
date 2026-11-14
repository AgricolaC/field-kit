#!/usr/bin/env python3
"""mcp_server.py —— Zero-Dependency Resident Stdio MCP Server for Obsidian Vaults.

Exposes high-speed, local knowledge operations over the Model Context Protocol:
- vault_search: Sub-20ms semantic search via resident ONNX / sqlite-vec engine.
- vault_get_concept: Fetch canonical concept note markdown from 20_Concepts/.
- vault_query_principles: Fast FTS5 search across .understory/principles.sqlite.
- vault_health_summary: Quick summary of open ledger issues from .understory/conflicts.json.

Zero external dependencies outside Python standard library for the protocol loop.
"""
import json
import os
import re
import sqlite3
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import vault_root
from note_adapter import VaultNote
from lint import Issue, _build_summary

# Protocol Constants
PROTOCOL_VERSION = "2024-11-05"
SERVER_NAME = "field-kit-vault"
SERVER_VERSION = "1.0.0"


class VaultMcpService:
    """Core domain service for vault MCP operations with resident caching."""

    def __init__(self, vault_path: Optional[Path] = None):
        self.vault_path = vault_path or vault_root.require(fallback_to_global=True)
        self.understory = self.vault_path / ".understory"
        self._semantic_engine = None

    def _get_semantic_engine(self):
        if self._semantic_engine is None:
            db_path = self.understory / "vectors.sqlite"
            if not db_path.exists():
                return None
            try:
                from semantic_engine import SemanticEngine
                self._semantic_engine = SemanticEngine(db_path=str(db_path))
            except Exception as e:
                sys.stderr.write(f"Warning: Failed to initialize SemanticEngine: {e}\n")
                return None
        return self._semantic_engine

    def search(self, query: str, top_k: int = 5) -> Dict[str, Any]:
        """Perform semantic search over notes using resident vectors."""
        engine = self._get_semantic_engine()
        if not engine:
            return {
                "error": f"Vectors database not found or uninitialized at {self.understory / 'vectors.sqlite'}. Run 'vault_cli.py index' first."
            }
        try:
            hits = engine.search(query, top_k=top_k)
            results = []
            for hit in hits:
                results.append({
                    "doc_path": hit.doc_path,
                    "header": hit.header_path,
                    "score": round(float(hit.score), 4),
                    "line": hit.line_start,
                    "excerpt": hit.excerpt.strip(),
                })
            return {"query": query, "count": len(results), "results": results}
        except Exception as e:
            return {"error": f"Search failed: {str(e)}"}

    def get_concept(self, title: str) -> Dict[str, Any]:
        """Retrieve canonical concept note markdown and metadata."""
        if not title or any(c in title for c in ("*", "?", "[", "]", "\0")):
            return {"error": f"Invalid concept title '{title}': wildcards and control characters forbidden."}

        stem = Path(title).stem.strip()
        if not stem or stem.startswith("."):
            return {"error": f"Invalid concept title '{title}'."}
        target_name = f"{stem}.md"

        # Search priority: 20_Concepts, then recursive exact filename search
        concepts_dir = self.vault_path / "20_Concepts"
        candidate = concepts_dir / target_name
        if not candidate.is_file():
            found = [p for p in concepts_dir.rglob("*.md") if p.name == target_name]
            if found:
                candidate = found[0]
            else:
                all_found = [
                    p for p in self.vault_path.rglob("*.md")
                    if p.name == target_name and ".trash" not in p.parts and ".obsidian" not in p.parts
                ]
                candidate = all_found[0] if all_found else None

        if not candidate or not candidate.is_file():
            return {"error": f"Concept note '{title}' not found in vault."}

        try:
            note = VaultNote.load(candidate)
            content = candidate.read_text(encoding="utf-8")
        except Exception as e:
            return {"error": f"Failed to read note {candidate}: {e}"}

        links = [l.target_stem for l in note.extract_links() if not l.target_stem.startswith("#")]
        rel_path = str(candidate.relative_to(self.vault_path))
        return {
            "title": stem,
            "path": rel_path,
            "bytes": len(content.encode("utf-8")),
            "links": links,
            "content": content,
        }

    def query_principles(self, query: str, top_k: int = 5) -> Dict[str, Any]:
        """Search principles.sqlite via FTS5 with LIKE fallback."""
        db_path = self.understory / "principles.sqlite"
        if not db_path.exists():
            return {"error": f"Principles database not found at {db_path}."}

        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        conn.row_factory = sqlite3.Row
        results = []

        try:
            # 1. Try FTS5 trigram match
            cursor = conn.cursor()
            try:
                clean_query = re.sub(r"[^\w\s]", "", query).strip()
                if clean_query:
                    cursor.execute("""
                        SELECT p.id, p.doc_title, p.doc_path, p.type, p.content, p.scope
                        FROM principles p
                        JOIN principles_fts fts ON p.id = fts.rowid
                        WHERE principles_fts MATCH ? AND p.deleted_at IS NULL
                        ORDER BY rank
                        LIMIT ?
                    """, (clean_query, top_k))
                    for row in cursor.fetchall():
                        results.append(dict(row))
            except sqlite3.OperationalError:
                # FTS syntax or index failure; fall back to LIKE
                pass

            # 2. Fallback to substring search if FTS returned nothing, escaping wildcards
            if not results:
                escaped_query = (
                    query.strip()
                    .replace("\\", "\\\\")
                    .replace("%", "\\%")
                    .replace("_", "\\_")
                )
                like_term = f"%{escaped_query}%"
                cursor.execute("""
                    SELECT id, doc_title, doc_path, type, content, scope
                    FROM principles
                    WHERE deleted_at IS NULL AND (content LIKE ? ESCAPE '\\' OR doc_title LIKE ? ESCAPE '\\')
                    LIMIT ?
                """, (like_term, like_term, top_k))
                for row in cursor.fetchall():
                    results.append(dict(row))

            return {"query": query, "count": len(results), "principles": results}
        except Exception as e:
            return {"error": f"Query failed: {str(e)}"}
        finally:
            conn.close()

    def query_decisions(self, query=None, status=None, limit=20):
        from decision_memory import query_decisions
        return query_decisions(self.vault_path, query, status, limit)

    def retrieve_evidence(self, query, method='exact', top_k=5):
        from dataclasses import asdict
        from retrieval import retrieve_evidence
        return asdict(retrieve_evidence(self.vault_path, query, method=method, top_k=top_k))

    def study_feedback(self, session_id=None, card_id=None, concept_path=None):
        from study.feedback import read_feedback
        return read_feedback(self.vault_path, session_id, card_id, concept_path)

    def health_summary(self) -> Dict[str, Any]:
        """Read .understory/conflicts.json and report summary."""
        conflicts_file = self.understory / "conflicts.json"
        if not conflicts_file.exists():
            return {"status": "clean", "total_issues": 0, "issues": []}

        try:
            raw_text = conflicts_file.read_text(encoding="utf-8")
            data = json.loads(raw_text)
            raw_issues = data if isinstance(data, list) else data.get("issues", [])

            issues: List[Issue] = []
            for item in raw_issues:
                if isinstance(item, dict):
                    d = dict(item)
                    if "id" not in d:
                        d["id"] = f"issue-{len(issues)+1}"
                    if "severity" in d and isinstance(d["severity"], str):
                        d["severity"] = d["severity"].lower()
                    issues.append(Issue.from_dict(d))
                elif isinstance(item, Issue):
                    issues.append(item)

            summary = _build_summary(issues)
            by_severity = {
                "high": summary.high,
                "medium": summary.medium,
                "low": summary.low,
            }

            total_issues = len(issues)
            return {
                "status": "issues_found" if total_issues > 0 else "clean",
                "total_issues": total_issues,
                "severity": by_severity,
                "issues": [i.to_dict() for i in issues[:5]],
            }
        except Exception as e:
            return {"error": f"Failed to read conflicts.json: {e}"}


TOOLS_DEFINITIONS = [
    {
        'name': 'vault_retrieve_evidence',
        'description': 'Read current-source-validated passages with hashes, exact spans and explicit uncertainty. Exact text needs no embeddings; semantic uses cached local models only.',
        'inputSchema': {'type': 'object', 'properties': {
            'query': {'type': 'string'},
            'method': {'type': 'string', 'enum': ['exact', 'semantic', 'auto', 'hybrid'], 'default': 'exact'},
            'top_k': {'type': 'integer', 'minimum': 1, 'maximum': 100, 'default': 5},
        }, 'required': ['query']},
    },
    {
        'name': 'vault_study_feedback',
        'description': 'Read committed attempt evidence, hypotheses and suggested exercises separately; choose at most one filter. No grades committed or schedules changed.',
        'inputSchema': {'type': 'object', 'properties': {
            'session_id': {'type': 'string'}, 'card_id': {'type': 'string'}, 'concept_path': {'type': 'string'},
        }},
    },
    {
        'name': 'vault_query_decisions',
        'description': 'Read explicit ADR decisions with source hashes, spans and documentary status; no inferred acceptance.',
        'inputSchema': {'type': 'object', 'properties': {
            'query': {'type': 'string'},
            'status': {'type': 'string', 'enum': ['accepted', 'proposed', 'superseded', 'unresolved']},
            'limit': {'type': 'integer', 'minimum': 1, 'maximum': 100, 'default': 20},
        }},
    },
    {
        "name": "vault_search",
        "description": "Search the Obsidian vault semantically using local ONNX embeddings and cosine similarity for sub-20ms note retrieval.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Natural language question, concept, or search phrase"
                },
                "top_k": {
                    "type": "integer",
                    "description": "Number of ranked chunks to return (default: 5)",
                    "default": 5
                }
            },
            "required": ["query"]
        }
    },
    {
        "name": "vault_get_concept",
        "description": "Retrieve the full Markdown content and outgoing wikilinks of a canonical concept note from 20_Concepts/.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "title": {
                    "type": "string",
                    "description": "Title or filename of the concept note (e.g. 'FSRS-5 Algorithm')"
                }
            },
            "required": ["title"]
        }
    },
    {
        "name": "vault_query_principles",
        "description": "Query distilled architectural principles, invariant rules, and decisions from .understory/principles.sqlite.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Keyword or phrase to search principles for"
                },
                "top_k": {
                    "type": "integer",
                    "description": "Maximum number of principles to return (default: 5)",
                    "default": 5
                }
            },
            "required": ["query"]
        }
    },
    {
        "name": "vault_health_summary",
        "description": "Get current vault health status, including dead links, orphan counts, and active conflicts from .understory/conflicts.json.",
        "inputSchema": {
            "type": "object",
            "properties": {}
        }
    }
]


def handle_jsonrpc(service: VaultMcpService, request: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Process a single JSON-RPC 2.0 request or notification."""
    req_id = request.get("id")
    method = request.get("method")
    params = request.get("params", {})

    # Handle notifications (no id)
    if req_id is None:
        return None

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {
                    "tools": {}
                },
                "serverInfo": {
                    "name": SERVER_NAME,
                    "version": SERVER_VERSION
                }
            }
        }

    elif method == "tools/list":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "tools": TOOLS_DEFINITIONS
            }
        }

    elif method == "tools/call":
        tool_name = params.get("name")
        args = params.get("arguments", {})

        try:
            if tool_name == "vault_search":
                try:
                    top_k = int(args.get("top_k", 5))
                except (ValueError, TypeError):
                    top_k = 5
                res = service.search(str(args.get("query", "")), top_k=top_k)
            elif tool_name == "vault_get_concept":
                res = service.get_concept(str(args.get("title", "")))
            elif tool_name == "vault_query_principles":
                try:
                    top_k = int(args.get("top_k", 5))
                except (ValueError, TypeError):
                    top_k = 5
                res = service.query_principles(str(args.get("query", "")), top_k=top_k)
            elif tool_name == 'vault_retrieve_evidence':
                res = service.retrieve_evidence(args.get('query', ''), args.get('method', 'exact'), args.get('top_k', 5))
            elif tool_name == 'vault_study_feedback':
                res = service.study_feedback(args.get('session_id'), args.get('card_id'), args.get('concept_path'))
            elif tool_name == 'vault_query_decisions':
                res = service.query_decisions(args.get('query'), args.get('status'), args.get('limit', 20))
            elif tool_name == "vault_health_summary":
                res = service.health_summary()
            else:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {
                        "code": -32601,
                        "message": f"Method not found: unknown tool '{tool_name}'"
                    }
                }
        except Exception as e:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps({"error": f"Tool execution failed: {e}"})}],
                    "isError": True
                }
            }

        is_error = isinstance(res, dict) and "error" in res
        result_payload = {
            "content": [
                {
                    "type": "text",
                    "text": json.dumps(res, indent=2)
                }
            ]
        }
        if is_error:
            result_payload["isError"] = True

        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": result_payload
        }

    elif method == "ping":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {}
        }

    else:
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {
                "code": -32601,
                "message": f"Method not found: '{method}'"
            }
        }


def run_stdio_server(vault_path: Optional[Path] = None, stdin=None, stdout=None) -> None:
    """Run standard I/O JSON-RPC loop."""
    in_stream = stdin or sys.stdin
    out_stream = stdout or sys.stdout

    service = VaultMcpService(vault_path=vault_path)

    for line in in_stream:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError as e:
            err_resp = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": f"Parse error: {e}"}
            }
            out_stream.write(json.dumps(err_resp) + "\n")
            out_stream.flush()
            continue

        try:
            resp = handle_jsonrpc(service, req)
        except Exception as e:
            resp = {
                "jsonrpc": "2.0",
                "id": req.get("id"),
                "error": {"code": -32603, "message": f"Internal server error: {e}"}
            }
        if resp is not None:
            out_stream.write(json.dumps(resp) + "\n")
            out_stream.flush()


def main() -> None:
    run_stdio_server()


if __name__ == "__main__":
    main()
