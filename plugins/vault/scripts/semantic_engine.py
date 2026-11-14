#!/usr/bin/env python3
"""
semantic_engine.py —— Zero-API Local Vector Search Engine for Obsidian Vaults.

Utilizes FastEmbed ONNX local embeddings (BAAI/bge-small-en-v1.5) and SQLite-vec
vector indexing for sub-15ms semantic note retrieval with zero API cost.
"""

import hashlib
import os
import re
import sqlite3
import time
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import List, Dict, Optional, Tuple, Any, Union


try:
    import numpy as np
except ImportError:
    np = None

try:
    import sqlite_vec
    SQLITE_VEC_AVAILABLE = True
except ImportError:
    SQLITE_VEC_AVAILABLE = False

try:
    from fastembed import TextEmbedding
    FASTEMBED_AVAILABLE = True
except ImportError:
    FASTEMBED_AVAILABLE = False

VECTOR_DIM = 384
DEFAULT_MODEL = "BAAI/bge-small-en-v1.5"

@dataclass
class DocumentChunk:
    doc_path: str
    chunk_id: str
    text: str
    header_path: str
    content_hash: str
    line_start: int
    line_end: int

@dataclass
class SemanticHit:
    doc_path: str
    header_path: str
    score: float
    excerpt: str
    line_start: int
    line_end: int = 0
    content_hash: str = ""

@dataclass(frozen=True)
class VaultTopology:
    """Everything graph analysis needs from the store, read in one pass.

    `missing` names store features this database predates (e.g. "note_links"),
    so a stale schema is reported rather than silently read as empty.
    """
    nodes: List[str]
    links: List[Tuple[str, str]]
    centroids: Dict[str, Any]
    emb_map: Dict[str, Dict[str, Any]]
    missing: Tuple[str, ...] = ()


# Re-export NoteLink, extract_wikilinks, WIKILINK_RE from note_adapter for backward compatibility
from note_adapter import NoteLink, extract_wikilinks, WIKILINK_RE


class SemanticEngine:
    def __init__(self, db_path: str, model_name: str = DEFAULT_MODEL, init_schema: bool = True):
        self.db_path = str(Path(db_path).resolve())
        self.model_name = model_name
        self._model: Optional[Any] = None
        self._read_only = not init_schema
        if init_schema:
            os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
            self._init_db()

    @classmethod
    def open_existing(cls, db_path: str) -> Optional["SemanticEngine"]:
        """Open a store for reading without creating or migrating it. None if absent."""
        if not Path(db_path).exists():
            return None
        return cls(db_path=db_path, init_schema=False)

    def _get_model(self) -> Any:
        if np is None:
            raise RuntimeError("Semantic search requires optional numpy and fastembed dependencies")
        if self._model is None:
            if not FASTEMBED_AVAILABLE:
                raise RuntimeError("fastembed package is required. Install package via package manager (e.g. uv add fastembed)")
            self._model = TextEmbedding(model_name=self.model_name, local_files_only=self._read_only)
        return self._model

    @contextmanager
    def _get_connection(self):
        if self._read_only:
            conn = sqlite3.connect(Path(self.db_path).as_uri() + '?mode=ro', uri=True)
            conn.execute('PRAGMA query_only=ON')
        else:
            conn = sqlite3.connect(self.db_path)
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA synchronous=NORMAL")
        if SQLITE_VEC_AVAILABLE:
            try:
                conn.enable_load_extension(True)
                sqlite_vec.load(conn)
                conn.enable_load_extension(False)
            except Exception:
                pass
        try:
            yield conn
        finally:
            conn.close()


    def _init_db(self):
        with self._get_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS chunks (
                    chunk_id TEXT PRIMARY KEY,
                    doc_path TEXT NOT NULL,
                    header_path TEXT NOT NULL,
                    content_hash TEXT NOT NULL,
                    text TEXT NOT NULL,
                    line_start INTEGER,
                    line_end INTEGER,
                    vector_blob BLOB,
                    updated_at INTEGER
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_chunks_doc_path ON chunks(doc_path)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_chunks_hash ON chunks(content_hash)")

            conn.execute("""
                CREATE TABLE IF NOT EXISTS note_links (
                    source_path TEXT NOT NULL,
                    target_stem TEXT NOT NULL,
                    raw_link TEXT NOT NULL,
                    line_num INTEGER,
                    updated_at INTEGER,
                    PRIMARY KEY (source_path, target_stem, line_num)
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_links_target ON note_links(target_stem)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_links_source ON note_links(source_path)")

            if SQLITE_VEC_AVAILABLE:
                try:
                    conn.execute(f"""
                        CREATE VIRTUAL TABLE IF NOT EXISTS vec_chunks USING vec0(
                            chunk_id text primary key,
                            embedding float[{VECTOR_DIM}] distance_metric=cosine
                        )
                    """)
                except Exception:
                    pass
            conn.commit()

    @staticmethod
    def _hash_text(text: str) -> str:
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    def chunk_markdown(self, rel_path: str, content: str) -> List[DocumentChunk]:
        """
        Splits markdown document into semantic sections delimited by headers,
        accurately skipping YAML frontmatter.
        """
        lines = content.replace("\r\n", "\n").removesuffix("\n").split("\n")
        chunks: List[DocumentChunk] = []
        current_headers: List[str] = []
        current_chunk_lines: List[str] = []
        
        doc_hash = self._hash_text(content)
        chunk_idx = 0

        # Skip YAML frontmatter if present
        start_idx = 0
        if lines and lines[0].strip() == "---":
            for i in range(1, len(lines)):
                if lines[i].strip() in ("---", "..."):
                    start_idx = i + 1
                    break

        chunk_start_line = start_idx + 1

        fence_marker = None
        for line_num, line in enumerate(lines[start_idx:], start=start_idx + 1):
            fence = re.match(r'^ {0,3}(`{3,}|~{3,})', line)
            if fence:
                marker = fence.group(1)
                if fence_marker is None:
                    fence_marker = marker
                elif marker[0] == fence_marker[0] and len(marker) >= len(fence_marker) and not line[fence.end():].strip():
                    fence_marker = None
                current_chunk_lines.append(line)
                continue
            header_match = re.match(r"^(#{1,6})\s+(.*)$", line) if fence_marker is None else None
            if header_match:
                level = len(header_match.group(1))
                title = header_match.group(2).strip()

                if current_chunk_lines:
                    chunk_text = "\n".join(current_chunk_lines).strip()
                    if chunk_text:
                        h_path = " > ".join(current_headers) if current_headers else "Root"
                        cid = f"{rel_path}#{chunk_idx}"
                        chunks.append(DocumentChunk(
                            doc_path=rel_path,
                            chunk_id=cid,
                            text=chunk_text,
                            header_path=h_path,
                            content_hash=doc_hash,
                            line_start=chunk_start_line,
                            line_end=line_num - 1
                        ))
                        chunk_idx += 1
                    current_chunk_lines = []

                # Adjust header hierarchy stack
                while len(current_headers) >= level:
                    current_headers.pop()
                current_headers.append(title)
                chunk_start_line = line_num
            else:
                current_chunk_lines.append(line)

        # Flush final chunk
        if current_chunk_lines:
            chunk_text = "\n".join(current_chunk_lines).strip()
            if chunk_text:
                h_path = " > ".join(current_headers) if current_headers else "Root"
                cid = f"{rel_path}#{chunk_idx}"
                chunks.append(DocumentChunk(
                    doc_path=rel_path,
                    chunk_id=cid,
                    text=chunk_text,
                    header_path=h_path,
                    content_hash=doc_hash,
                    line_start=chunk_start_line,
                    line_end=len(lines)
                ))

        # If document had no sections, store entire body
        if not chunks and content.strip():
            body_lines = lines[start_idx:]
            body_text = "\n".join(body_lines).strip()
            if body_text:
                chunks.append(DocumentChunk(
                    doc_path=rel_path,
                    chunk_id=f"{rel_path}#0",
                    text=body_text,
                    header_path="Root",
                    content_hash=doc_hash,
                    line_start=start_idx + 1,
                    line_end=len(lines)
                ))

        return chunks

    def index_vault(self, vault_root: str, incremental: bool = True) -> Dict[str, int]:
        root = Path(vault_root).resolve()
        summary = {"indexed_files": 0, "skipped_files": 0, "total_chunks": 0, "pruned_tombstones": 0}

        ignored_dirs = {".obsidian", ".understory", ".vault-operator", ".agents", ".claude", ".git", "node_modules"}

        with self._get_connection() as conn:
            existing_hashes = dict(conn.execute("SELECT doc_path, content_hash FROM chunks GROUP BY doc_path").fetchall())

            all_new_chunks: List[DocumentChunk] = []
            all_new_links: List[NoteLink] = []
            files_to_remove = set()

            for dirpath, dirnames, filenames in os.walk(root):
                dirnames[:] = [d for d in dirnames if d not in ignored_dirs and not d.startswith(".")]

                for f in filenames:
                    if f.endswith(".md"):
                        abs_file = Path(dirpath) / f
                        rel_file = str(abs_file.relative_to(root))

                        if not abs_file.resolve().is_relative_to(root):
                            continue

                        try:
                            content = abs_file.read_bytes().decode("utf-8")
                        except Exception:
                            continue

                        cur_hash = self._hash_text(content)

                        if incremental and existing_hashes.get(rel_file) == cur_hash:
                            summary["skipped_files"] += 1
                            continue

                        files_to_remove.add(rel_file)
                        chunks = self.chunk_markdown(rel_file, content)
                        all_new_chunks.extend(chunks)
                        links = extract_wikilinks(content, rel_file)
                        all_new_links.extend(links)
                        summary["indexed_files"] += 1

            # Pre-compute embeddings before touching DB so embedding failure leaves existing index intact
            computed_embeddings = []
            if all_new_chunks:
                model = self._get_model()
                texts = [c.text for c in all_new_chunks]
                computed_embeddings = list(model.embed(texts, batch_size=64))
                if len(computed_embeddings) != len(all_new_chunks):
                    raise ValueError('Incomplete embedding batch; index unchanged')

            if files_to_remove:
                for rf in files_to_remove:
                    # Remove from vec_chunks if sqlite-vec is active
                    if SQLITE_VEC_AVAILABLE:
                        try:
                            old_chunk_ids = [r[0] for r in conn.execute("SELECT chunk_id FROM chunks WHERE doc_path = ?", (rf,)).fetchall()]
                            for cid in old_chunk_ids:
                                conn.execute("DELETE FROM vec_chunks WHERE chunk_id = ?", (cid,))
                        except Exception:
                            pass
                    conn.execute("DELETE FROM chunks WHERE doc_path = ?", (rf,))
                    conn.execute("DELETE FROM note_links WHERE source_path = ?", (rf,))

            # Tombstone cleanup: purge documents and chunks where doc_path no longer exists on disk
            stored_docs = [r[0] for r in conn.execute("SELECT DISTINCT doc_path FROM chunks").fetchall()]
            tombstones = {d for d in stored_docs if not (root / d).is_file()}
            try:
                nl_sources = [r[0] for r in conn.execute("SELECT DISTINCT source_path FROM note_links").fetchall()]
                tombstones.update(d for d in nl_sources if not (root / d).is_file())
            except Exception:
                pass

            if tombstones:
                for td in tombstones:
                    if SQLITE_VEC_AVAILABLE:
                        try:
                            old_chunk_ids = [r[0] for r in conn.execute("SELECT chunk_id FROM chunks WHERE doc_path = ?", (td,)).fetchall()]
                            for cid in old_chunk_ids:
                                conn.execute("DELETE FROM vec_chunks WHERE chunk_id = ?", (cid,))
                        except Exception:
                            pass
                    conn.execute("DELETE FROM chunks WHERE doc_path = ?", (td,))
                    conn.execute("DELETE FROM note_links WHERE source_path = ?", (td,))
                summary["pruned_tombstones"] = len(tombstones)

            now = int(time.time())

            if all_new_links:
                for link in all_new_links:
                    conn.execute("""
                        INSERT OR REPLACE INTO note_links 
                        (source_path, target_stem, raw_link, line_num, updated_at)
                        VALUES (?, ?, ?, ?, ?)
                    """, (link.source_path, link.target_stem, link.raw_link, link.line_num, now))

            if all_new_chunks:
                for chunk, emb in zip(all_new_chunks, computed_embeddings):
                    emb_arr = np.array(emb, dtype=np.float32)
                    # Normalize embedding for cosine distance
                    norm = np.linalg.norm(emb_arr)
                    if norm > 0:
                        emb_arr = emb_arr / norm
                    
                    vector_blob = emb_arr.tobytes()

                    conn.execute("""
                        INSERT OR REPLACE INTO chunks 
                        (chunk_id, doc_path, header_path, content_hash, text, line_start, line_end, vector_blob, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        chunk.chunk_id,
                        chunk.doc_path,
                        chunk.header_path,
                        chunk.content_hash,
                        chunk.text,
                        chunk.line_start,
                        chunk.line_end,
                        vector_blob,
                        now
                    ))

                    if SQLITE_VEC_AVAILABLE:
                        try:
                            conn.execute('DELETE FROM vec_chunks WHERE chunk_id = ?', (chunk.chunk_id,))
                            conn.execute("""
                                INSERT INTO vec_chunks (chunk_id, embedding)
                                VALUES (?, ?)
                            """, (chunk.chunk_id, emb_arr))
                        except Exception:
                            pass

            if SQLITE_VEC_AVAILABLE and conn.execute(
                "SELECT 1 FROM sqlite_master WHERE name='vec_chunks'"
            ).fetchone():
                valid_ids = {row[0] for row in conn.execute('SELECT chunk_id FROM chunks')}
                vector_ids = {row[0] for row in conn.execute('SELECT chunk_id FROM vec_chunks')}
                orphan_ids = vector_ids - valid_ids
                for chunk_id in orphan_ids:
                    conn.execute('DELETE FROM vec_chunks WHERE chunk_id = ?', (chunk_id,))
                summary['pruned_orphan_vectors'] = len(orphan_ids)

            conn.commit()
            summary["total_chunks"] = conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
            summary["total_links"] = conn.execute("SELECT COUNT(*) FROM note_links").fetchone()[0]

        return summary

    def index_file(self, vault_root: Union[str, Path], file_path: Union[str, Path], content: Optional[str] = None) -> bool:
        """
        Incrementally indexes or re-indexes a single note file in chunks and note_links.
        """
        root = Path(vault_root).resolve()
        abs_p = Path(file_path).resolve()
        try:
            rel_file = str(abs_p.relative_to(root)).replace("\\", "/")
        except ValueError:
            rel_file = abs_p.name

        if content is None:
            if not abs_p.is_file():
                return False
            try:
                content = abs_p.read_bytes().decode("utf-8")
            except Exception:
                return False

        chunks = self.chunk_markdown(rel_file, content)
        links = extract_wikilinks(content, rel_file)

        # Pre-compute embeddings before opening DB connection so embedding failure leaves existing index intact
        computed_embeddings = []
        if chunks:
            model = self._get_model()
            texts = [c.text for c in chunks]
            computed_embeddings = list(model.embed(texts, batch_size=64))
            if len(computed_embeddings) != len(chunks):
                raise ValueError('Incomplete embedding batch; index unchanged')

        now = int(time.time())
        with self._get_connection() as conn:
            # Delete old entries
            if SQLITE_VEC_AVAILABLE:
                try:
                    old_ids = [r[0] for r in conn.execute("SELECT chunk_id FROM chunks WHERE doc_path = ?", (rel_file,)).fetchall()]
                    for cid in old_ids:
                        conn.execute("DELETE FROM vec_chunks WHERE chunk_id = ?", (cid,))
                except Exception:
                    pass
            conn.execute("DELETE FROM chunks WHERE doc_path = ?", (rel_file,))
            conn.execute("DELETE FROM note_links WHERE source_path = ?", (rel_file,))

            # Insert links
            for link in links:
                conn.execute("""
                    INSERT OR REPLACE INTO note_links (source_path, target_stem, raw_link, line_num, updated_at)
                    VALUES (?, ?, ?, ?, ?)
                """, (link.source_path, link.target_stem, link.raw_link, link.line_num, now))

            # Insert chunks & vectors
            if chunks:
                for chunk, emb in zip(chunks, computed_embeddings):
                    emb_arr = np.array(emb, dtype=np.float32)
                    norm = np.linalg.norm(emb_arr)
                    if norm > 0:
                        emb_arr = emb_arr / norm
                    vector_blob = emb_arr.tobytes()

                    conn.execute("""
                        INSERT OR REPLACE INTO chunks 
                        (chunk_id, doc_path, header_path, content_hash, text, line_start, line_end, vector_blob, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        chunk.chunk_id,
                        chunk.doc_path,
                        chunk.header_path,
                        chunk.content_hash,
                        chunk.text,
                        chunk.line_start,
                        chunk.line_end,
                        vector_blob,
                        now
                    ))

                    if SQLITE_VEC_AVAILABLE:
                        try:
                            conn.execute('DELETE FROM vec_chunks WHERE chunk_id = ?', (chunk.chunk_id,))
                            conn.execute("""
                                INSERT INTO vec_chunks (chunk_id, embedding)
                                VALUES (?, ?)
                            """, (chunk.chunk_id, emb_arr))
                        except Exception:
                            pass

            conn.commit()
        return True


    EXPECTED_TABLES = ("chunks", "note_links")

    def _absent_tables(self, conn) -> Tuple[str, ...]:
        present = {r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        return tuple(t for t in self.EXPECTED_TABLES if t not in present)

    def topology(self) -> VaultTopology:
        """Read the store once and return nodes, links, and document centroids.

        This is the only place chunk vectors are averaged into a document
        centroid. Callers that need embeddings ask here rather than reading
        vectors.sqlite themselves.
        """
        with self._get_connection() as conn:
            missing = self._absent_tables(conn)

            if "chunks" in missing:
                return VaultTopology([], [], {}, {}, missing)

            docs = [r[0] for r in conn.execute("SELECT DISTINCT doc_path FROM chunks").fetchall()]

            links: List[Tuple[str, str]] = []
            if "note_links" not in missing:
                links = [(r[0], r[1]) for r in conn.execute(
                    "SELECT source_path, target_stem FROM note_links").fetchall()]

            chunk_rows = conn.execute(
                "SELECT doc_path, updated_at, vector_blob FROM chunks "
                "WHERE vector_blob IS NOT NULL").fetchall()

        doc_vecs: Dict[str, List[np.ndarray]] = {}
        doc_mtimes: Dict[str, int] = {}
        for doc_path, mtime, blob in chunk_rows:
            doc_vecs.setdefault(doc_path, []).append(np.frombuffer(blob, dtype=np.float32))
            doc_mtimes[doc_path] = max(doc_mtimes.get(doc_path, 0), mtime or 0)

        centroids: Dict[str, np.ndarray] = {}
        emb_map: Dict[str, Dict[str, Any]] = {}
        for doc_path, arrs in doc_vecs.items():
            mean_v = np.mean(arrs, axis=0)
            norm = np.linalg.norm(mean_v)
            norm_v = mean_v / norm if norm > 0 else mean_v
            centroids[doc_path] = norm_v
            emb_map[doc_path] = {
                "title": Path(doc_path).stem,
                "embedding": norm_v.tolist(),
                "mtime": doc_mtimes.get(doc_path, 0),
            }

        return VaultTopology(docs, links, centroids, emb_map, missing)


    def search(self, query: str, top_k: int = 5, min_score: float = 0.25) -> List[SemanticHit]:
        """
        Executes zero-API local neural vector search using FastEmbed ONNX and SQLite-vec.
        """
        query_str = query.strip()
        if not query_str:
            return []

        model = self._get_model()
        query_emb = list(model.embed([query_str]))[0]
        q_arr = np.array(query_emb, dtype=np.float32)
        q_norm = np.linalg.norm(q_arr)
        if q_norm > 0:
            q_arr = q_arr / q_norm

        hits: List[SemanticHit] = []
        seen_docs = set()

        with self._get_connection() as conn:
            use_sqlite_vec = False
            if SQLITE_VEC_AVAILABLE:
                try:
                    # Check if vec_chunks has rows
                    v_count = conn.execute("SELECT count(*) FROM vec_chunks").fetchone()[0]
                    if v_count > 0:
                        use_sqlite_vec = True
                except Exception:
                    use_sqlite_vec = False

            if use_sqlite_vec:
                # Query nearest neighbors via sqlite-vec MATCH with k constraint
                rows = conn.execute(f"""
                    SELECT 
                        c.doc_path, 
                        c.header_path, 
                        c.text, 
                        c.line_start,
                        c.line_end,
                        c.content_hash,
                        v.distance
                    FROM vec_chunks v
                    JOIN chunks c ON c.chunk_id = v.chunk_id
                    WHERE v.embedding MATCH ? AND k = ?
                    ORDER BY v.distance ASC
                """, (q_arr, top_k * 4)).fetchall()

                for r in rows:
                    doc_path, header_path, text, line_start, line_end, content_hash, distance = r
                    # For cosine distance, similarity = 1.0 - distance
                    sim = float(1.0 - distance)
                    if sim < min_score:
                        continue

                    if doc_path in seen_docs:
                        continue
                    seen_docs.add(doc_path)

                    excerpt = text[:200].strip() + ("..." if len(text) > 200 else "")
                    hits.append(SemanticHit(
                        doc_path=doc_path,
                        header_path=header_path,
                        score=round(sim, 4),
                        excerpt=excerpt,
                        line_start=line_start,
                        line_end=line_end or line_start,
                        content_hash=content_hash or ""
                    ))

                    if len(hits) >= top_k:
                        break
            else:
                # Fallback: Compute vector cosine similarity using persisted vector_blobs
                rows = conn.execute("SELECT doc_path, header_path, text, line_start, line_end, content_hash, vector_blob FROM chunks WHERE vector_blob IS NOT NULL").fetchall()
                if not rows:
                    return []

                doc_paths = [r[0] for r in rows]
                header_paths = [r[1] for r in rows]
                texts = [r[2] for r in rows]
                line_starts = [r[3] for r in rows]
                line_ends = [r[4] for r in rows]
                content_hashes = [r[5] for r in rows]
                blobs = [r[6] for r in rows]

                # Convert blobs to numpy matrix
                vectors = np.vstack([np.frombuffer(b, dtype=np.float32) for b in blobs])
                scores = np.dot(vectors, q_arr).flatten()

                top_indices = np.argsort(scores)[::-1]

                for idx in top_indices:
                    sim = float(scores[idx])
                    if sim < min_score:
                        break

                    doc = doc_paths[idx]
                    if doc in seen_docs:
                        continue
                    seen_docs.add(doc)

                    excerpt = texts[idx][:200].strip() + ("..." if len(texts[idx]) > 200 else "")
                    hits.append(SemanticHit(
                        doc_path=doc,
                        header_path=header_paths[idx],
                        score=round(sim, 4),
                        excerpt=excerpt,
                        line_start=line_starts[idx],
                        line_end=line_ends[idx] or line_starts[idx],
                        content_hash=content_hashes[idx] or ""
                    ))

                    if len(hits) >= top_k:
                        break

        return hits

    def expand_subgraph_context(self, doc_paths: Union[str, List[str]], depth: int = 1) -> Dict[str, Dict[str, List[str]]]:
        """
        Traverses incoming backlinks and outgoing wikilink references in note_links
        up to the specified depth (default 1).
        Returns a dict mapping doc_path to {"incoming": [stems], "outgoing": [stems]}.
        """
        if isinstance(doc_paths, str):
            doc_paths = [doc_paths]

        depth = max(1, depth)

        results: Dict[str, Dict[str, List[str]]] = {}

        with self._get_connection() as conn:
            # Verify note_links table exists
            table_check = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='note_links'").fetchone()
            if not table_check:
                for dp in doc_paths:
                    results[dp] = {"incoming": [], "outgoing": []}
                return results

            for doc_path in doc_paths:
                root_stem = Path(doc_path).stem

                # 1. Outgoing traversal
                visited_outgoing = set()
                hop1_targets = set()
                rows = conn.execute(
                    "SELECT DISTINCT target_stem FROM note_links WHERE source_path = ? OR source_path LIKE ? OR source_path = ?",
                    (doc_path, f"%/{doc_path}", f"{root_stem}.md")
                ).fetchall()
                for r in rows:
                    tgt = r[0]
                    if tgt != root_stem:
                        hop1_targets.add(tgt)

                visited_outgoing.update(hop1_targets)
                frontier = set(hop1_targets)

                for _ in range(1, depth):
                    if not frontier:
                        break
                    next_frontier = set()
                    for s in frontier:
                        f_rows = conn.execute(
                            "SELECT DISTINCT target_stem FROM note_links WHERE source_path = ? OR source_path LIKE ?",
                            (f"{s}.md", f"%/{s}.md")
                        ).fetchall()
                        for r in f_rows:
                            tgt = r[0]
                            if tgt != root_stem and tgt not in visited_outgoing:
                                visited_outgoing.add(tgt)
                                next_frontier.add(tgt)
                    frontier = next_frontier

                # 2. Incoming traversal
                visited_incoming = set()
                frontier = {root_stem}

                for _ in range(depth):
                    if not frontier:
                        break
                    next_frontier = set()
                    for s in frontier:
                        in_rows = conn.execute(
                            "SELECT DISTINCT source_path FROM note_links WHERE target_stem = ? COLLATE NOCASE",
                            (s,)
                        ).fetchall()
                        for r in in_rows:
                            src_stem = Path(r[0]).stem
                            if src_stem != root_stem and src_stem not in visited_incoming:
                                visited_incoming.add(src_stem)
                                next_frontier.add(src_stem)
                    frontier = next_frontier

                results[doc_path] = {
                    "incoming": sorted(list(visited_incoming)),
                    "outgoing": sorted(list(visited_outgoing)),
                }

        return results
