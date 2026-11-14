#!/usr/bin/env python3
"""
retrieval.py —— Deterministic Read-Only Evidence Retrieval Seam for Obsidian Vaults.

Architectural guarantees:
1. Read-only queries: Queries must never initialize, migrate schemas, or silently reindex.
2. Single-read validation: Every evidence excerpt is validated against a single current read of disk source.
3. Ranking scores != confidence: Ranking similarity scores are exposed as ranking_score, not truth confidence.
4. Embedding-free exact retrieval: Exact-text retrieval works 100% offline with zero embedding dependencies.
5. Links as contextual neighbors only: Wikilinks are recorded strictly as contextual neighbors, never as evidence for unstated claims.
6. Symlink & traversal confinement: Paths escaping the vault root boundary are strictly rejected.
7. Explicit outcomes: ok, unsupported, stale, missing, ambiguous.
"""

from dataclasses import dataclass, field
from enum import Enum
import hashlib
import os
from pathlib import Path
import re
from typing import List, Dict, Optional, Tuple, Set, Union

from note_adapter import extract_wikilinks


class Outcome(str, Enum):
    OK = "ok"
    UNSUPPORTED = "unsupported"
    STALE = "stale"
    MISSING = "missing"
    AMBIGUOUS = "ambiguous"


class RetrievalMethod(str, Enum):
    EXACT = "exact"
    SEMANTIC = "semantic"
    HYBRID = "hybrid"
    AUTO = "auto"


@dataclass
class EvidenceItem:
    """A validated evidence unit grounded in a single current source read."""
    source_path: str                  # Vault-relative normalized path (e.g., 'notes/foo.md')
    source_hash: str                  # SHA-256 hex digest of current file content on disk
    heading: str                      # Heading hierarchy breadcrumb (e.g., 'Concept > Mechanism' or 'Root')
    excerpt: str                      # Verified text excerpt matching current disk lines
    line_start: int                   # 1-indexed start line in source file
    line_end: int                     # 1-indexed end line in source file
    method: str                       # 'exact' | 'semantic' | 'hybrid'
    outcome: str                      # Outcome enum value ('ok', 'stale', 'missing', 'ambiguous', 'unsupported')
    ranking_score: Optional[float] = None  # Similarity/ranking score (ranking score is NOT truth confidence)
    contextual_neighbors: List[str] = field(default_factory=list)  # Strictly contextual neighbors, never evidence
    details: Optional[str] = None     # Explanation for stale/missing/ambiguous/unsupported state


@dataclass
class RetrievalResult:
    """The aggregate result of an evidence retrieval query."""
    query: str
    outcome: str                      # High-level outcome ('ok', 'unsupported', 'missing', 'stale', 'ambiguous')
    items: List[EvidenceItem] = field(default_factory=list)
    contextual_neighbors: List[str] = field(default_factory=list)  # Union of contextual neighbors
    unsupported_reason: Optional[str] = None
    limitations: List[str] = field(default_factory=list)


def is_safe_vault_path(vault_root: Union[str, Path], candidate: Union[str, Path]) -> bool:
    """
    Enforces strict symlink and path traversal confinement within vault_root.
    Rejects any path resolving outside vault_root.
    """
    root = Path(vault_root).resolve()
    try:
        cand_p = Path(candidate)
        if cand_p.is_absolute():
            resolved = cand_p.resolve()
        else:
            resolved = (root / cand_p).resolve()

        resolved.relative_to(root)
        return True
    except (ValueError, RuntimeError, Exception):
        return False


def validate_source_excerpt(
    vault_root: Union[str, Path],
    rel_path: str,
    expected_hash: Optional[str] = None,
    line_start: Optional[int] = None,
    line_end: Optional[int] = None,
    expected_excerpt: Optional[str] = None,
) -> Tuple[Outcome, Optional[str], Optional[str], int, int, Optional[str]]:
    """
    Validates evidence against a single current source read from disk.
    Returns:
        (outcome, current_hash, validated_excerpt, validated_line_start, validated_line_end, details)
    """
    root = Path(vault_root).resolve()

    # 1. Confinement check
    if not is_safe_vault_path(root, rel_path):
        return (
            Outcome.UNSUPPORTED,
            None,
            None,
            0,
            0,
            f"Path traversal or symlink escapes vault boundary: {rel_path}",
        )

    file_path = (root / rel_path).resolve()

    # 2. Existence check
    if not file_path.is_file():
        return (
            Outcome.MISSING,
            None,
            None,
            0,
            0,
            f"Source file does not exist on disk: {rel_path}",
        )

    # 3. Single disk read
    try:
        source_bytes = file_path.read_bytes()
        content = source_bytes.decode('utf-8')
    except Exception as e:
        return (
            Outcome.MISSING,
            None,
            None,
            0,
            0,
            f"Failed to read source file {rel_path}: {e}",
        )

    current_hash = hashlib.sha256(source_bytes).hexdigest()

    # 4. Empty file check
    if not content.strip():
        return (
            Outcome.UNSUPPORTED,
            current_hash,
            "",
            0,
            0,
            f"Source file is empty: {rel_path}",
        )

    lines = content.replace("\r\n", "\n").removesuffix("\n").split("\n")

    # 5. Stale content hash check
    if expected_hash and current_hash != expected_hash:
        return (
            Outcome.STALE,
            current_hash,
            None,
            line_start or 1,
            line_end or len(lines),
            f"Source content hash changed (expected {expected_hash[:8]}, current {current_hash[:8]})",
        )

    # 6. Line span and excerpt verification
    if line_start is not None and line_end is not None:
        if 1 <= line_start <= line_end <= len(lines):
            actual_chunk = "\n".join(lines[line_start - 1 : line_end]).strip()
            if expected_excerpt is not None:
                exp_clean = expected_excerpt.strip()
                if expected_hash and exp_clean.endswith("..."):
                    stem_exp = exp_clean[:-3].strip()
                    if stem_exp in actual_chunk:
                        return (Outcome.OK, current_hash, actual_chunk, line_start, line_end, None)
                elif exp_clean == actual_chunk or (expected_hash and exp_clean in actual_chunk):
                    return (Outcome.OK, current_hash, actual_chunk, line_start, line_end, None)
                return (
                    Outcome.STALE,
                    current_hash,
                    None,
                    line_start,
                    line_end,
                    f"Excerpt text mismatch at lines {line_start}-{line_end}",
                )
            return (Outcome.OK, current_hash, actual_chunk, line_start, line_end, None)
        else:
            return (
                Outcome.STALE,
                current_hash,
                None,
                line_start,
                line_end,
                f"Line range {line_start}-{line_end} exceeds current file length ({len(lines)} lines)",
            )

    # Default to entire non-empty body if line span not specified
    body = '\n'.join(lines).strip()
    if expected_excerpt is not None and expected_excerpt.strip() != body:
        return (Outcome.STALE, current_hash, None, 1, len(lines), 'Excerpt text mismatch against current body')
    return (Outcome.OK, current_hash, body, 1, len(lines), None)


def _parse_markdown_sections(content: str) -> List[Tuple[str, str, int, int]]:
    """
    Parses markdown content into sections delimited by headers.
    Returns list of (header_path, section_text, line_start, line_end)
    where line_start and line_end strictly bound the non-empty excerpt.
    """
    lines = content.replace("\r\n", "\n").removesuffix("\n").split("\n")
    sections: List[Tuple[str, str, int, int]] = []
    current_headers: List[str] = []
    current_lines: List[Tuple[int, str]] = []

    start_idx = 0
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() in ("---", "..."):
                start_idx = i + 1
                break

    def flush_section():
        if not current_lines:
            return
        non_empty = [item for item in current_lines if item[1].strip()]
        if not non_empty:
            return
        l_start = non_empty[0][0]
        l_end = non_empty[-1][0]
        sec_text = "\n".join(lines[l_start - 1 : l_end]).strip()
        h_path = " > ".join(current_headers) if current_headers else "Root"
        sections.append((h_path, sec_text, l_start, l_end))

    fence_marker = None
    for line_num, line in enumerate(lines[start_idx:], start=start_idx + 1):
        fence = re.match(r'^ {0,3}(`{3,}|~{3,})', line)
        if fence:
            marker = fence.group(1)
            if fence_marker is None:
                fence_marker = marker
            elif marker[0] == fence_marker[0] and len(marker) >= len(fence_marker) and not line[fence.end():].strip():
                fence_marker = None
            current_lines.append((line_num, line))
            continue
        header_match = re.match(r"^(#{1,6})\s+(.*)$", line) if fence_marker is None else None
        if header_match:
            flush_section()
            current_lines = []
            level = len(header_match.group(1))
            title = header_match.group(2).strip()
            while len(current_headers) >= level:
                current_headers.pop()
            current_headers.append(title)
        else:
            current_lines.append((line_num, line))

    flush_section()

    if not sections and content.strip():
        non_empty = [(i + 1, line) for i, line in enumerate(lines[start_idx:], start=start_idx) if line.strip()]
        if non_empty:
            l_start = non_empty[0][0]
            l_end = non_empty[-1][0]
            sec_text = "\n".join(lines[l_start - 1 : l_end]).strip()
            sections.append(("Root", sec_text, l_start, l_end))

    return sections


def retrieve_exact(
    vault_root: Union[str, Path],
    query: str,
    top_k: int = 5,
) -> List[EvidenceItem]:
    """
    Exact-text evidence retrieval without embedding dependencies.
    Pure standard library, zero external models, zero vectors.sqlite dependency.
    """
    root = Path(vault_root).resolve()
    query_str = query.strip()
    if not query_str:
        return []

    ignored_dirs = {".obsidian", ".understory", ".vault-operator", ".agents", ".claude", ".git", ".scratch", ".trash", "node_modules"}

    query_lower = query_str.lower()
    items: List[EvidenceItem] = []

    # Map stem -> list of relative paths to detect duplicate stems
    stem_map: Dict[str, List[str]] = {}

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in ignored_dirs and not d.startswith("."))
        for f in sorted(filenames):
            if f.endswith(".md"):
                p = Path(dirpath) / f
                if is_safe_vault_path(root, p):
                    rel = str(p.relative_to(root)).replace("\\", "/")
                    stem = p.stem.lower()
                    stem_map.setdefault(stem, []).append(rel)

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in ignored_dirs and not d.startswith("."))

        for f in sorted(filenames):
            if not f.endswith(".md"):
                continue
            abs_p = Path(dirpath) / f
            if not is_safe_vault_path(root, abs_p):
                continue

            rel_file = str(abs_p.relative_to(root)).replace("\\", "/")

            try:
                source_bytes = abs_p.read_bytes()
                content = source_bytes.decode('utf-8')
            except Exception:
                continue

            if not content.strip():
                continue

            content_hash = hashlib.sha256(source_bytes).hexdigest()
            sections = _parse_markdown_sections(content)

            for h_path, sec_text, l_start, l_end in sections:
                if query_lower in sec_text.lower():
                    # Extract wikilinks strictly as contextual neighbors
                    links = extract_wikilinks(sec_text, rel_file)
                    neighbors = sorted(list({l.target_stem for l in links}))

                    # Check for duplicate stem ambiguity
                    f_stem = abs_p.stem.lower()
                    matching_stems = stem_map.get(f_stem, [])
                    is_ambiguous = len(matching_stems) > 1 and (
                        query_lower == f_stem
                    )

                    item_outcome = Outcome.AMBIGUOUS.value if is_ambiguous else Outcome.OK.value
                    details = f"Duplicate stem collision: {matching_stems}" if is_ambiguous else None

                    items.append(EvidenceItem(
                        source_path=rel_file,
                        source_hash=content_hash,
                        heading=h_path,
                        excerpt=sec_text,
                        line_start=l_start,
                        line_end=l_end,
                        method=RetrievalMethod.EXACT.value,
                        outcome=item_outcome,
                        ranking_score=1.0,
                        contextual_neighbors=neighbors,
                        details=details,
                    ))

                    if len(items) >= top_k:
                        return items

    return items


def retrieve_semantic(
    vault_root: Union[str, Path],
    query: str,
    top_k: int = 5,
    db_path: Optional[Union[str, Path]] = None,
    min_score: float = 0.25,
) -> List[EvidenceItem]:
    """
    Semantic vector retrieval with single-read excerpt validation against disk source.
    Queries must never initialize/migrate schema or silently reindex.
    """
    root = Path(vault_root).resolve()
    query_str = query.strip()
    if not query_str:
        return []

    target_db = Path(db_path).resolve() if db_path else (root / ".understory" / "vectors.sqlite")
    if not target_db.is_file():
        return []

    try:
        from semantic_engine import SemanticEngine, FASTEMBED_AVAILABLE
    except ImportError as error:
        raise RuntimeError(f"Semantic dependency unavailable: {error}") from error
    if not FASTEMBED_AVAILABLE:
        raise RuntimeError("fastembed dependency unavailable")

    engine = SemanticEngine.open_existing(str(target_db))
    if engine is None:
        return []

    try:
        hits = engine.search(query=query_str, top_k=top_k, min_score=min_score)
    except Exception as error:
        raise RuntimeError(f"Semantic search unavailable: {error}") from error

    items: List[EvidenceItem] = []

    for hit in hits:
        outcome, current_hash, validated_excerpt, val_start, val_end, details = validate_source_excerpt(
            vault_root=root,
            rel_path=hit.doc_path,
            expected_hash=hit.content_hash if hit.content_hash else None,
            line_start=hit.line_start,
            line_end=hit.line_end if hit.line_end else None,
            expected_excerpt=hit.excerpt,
        )

        # Contextual neighbors are strictly neighbors, never evidence
        neighbors: List[str] = []
        if validated_excerpt:
            links = extract_wikilinks(validated_excerpt, hit.doc_path)
            neighbors = sorted(list({l.target_stem for l in links}))

        items.append(EvidenceItem(
            source_path=hit.doc_path,
            source_hash=current_hash or "",
            heading=hit.header_path,
            excerpt=validated_excerpt if outcome == Outcome.OK else '',
            line_start=val_start or hit.line_start,
            line_end=val_end or hit.line_end or hit.line_start,
            method=RetrievalMethod.SEMANTIC.value,
            outcome=outcome.value,
            ranking_score=float(hit.score),
            contextual_neighbors=neighbors,
            details=details,
        ))

    return items


def retrieve_evidence(
    vault_root: Union[str, Path],
    query: str,
    method: str = "auto",
    top_k: int = 5,
    db_path: Optional[Union[str, Path]] = None,
    min_score: float = 0.25,
) -> RetrievalResult:
    """
    Read-only evidence retrieval seam.

    Returns source path, source hash, heading, excerpt, exact line span,
    method, and explicit outcomes: ok, unsupported, stale, missing, ambiguous.
    """
    if not isinstance(top_k, int) or isinstance(top_k, bool) or not 1 <= top_k <= 100:
        raise ValueError('top_k must be an integer from 1 to 100')
    if method not in {member.value for member in RetrievalMethod}:
        raise ValueError('Unknown retrieval method')
    root = Path(vault_root).resolve()
    query_str = query.strip()

    if not query_str:
        return RetrievalResult(
            query=query,
            outcome=Outcome.UNSUPPORTED.value,
            items=[],
            unsupported_reason="Query is empty or whitespace",
        )

    method_norm = method.lower().strip()

    limitations = []
    exact_items = retrieve_exact(root, query_str, top_k) if method_norm != 'semantic' else []
    semantic_items = []
    if method_norm != 'exact':
        target_db = Path(db_path).resolve() if db_path else root / '.understory' / 'vectors.sqlite'
        if not is_safe_vault_path(root, target_db):
            limitations.append('Semantic index is outside the vault boundary')
        elif not target_db.is_file():
            limitations.append('Semantic index unavailable: database does not exist')
        else:
            try:
                semantic_items = retrieve_semantic(root, query_str, top_k, target_db, min_score)
            except (ImportError, RuntimeError, OSError) as error:
                limitations.append(str(error))

    combined_items = []
    seen_spans = set()
    for item in exact_items + semantic_items:
        key = (item.source_path, item.line_start)
        if key not in seen_spans:
            seen_spans.add(key)
            combined_items.append(item)
    combined_items = combined_items[:top_k]
    outcomes = {item.outcome for item in combined_items}
    outcome = next((value for value in ('ok', 'ambiguous', 'stale', 'missing', 'unsupported')
                    if value in outcomes), 'unsupported')
    if outcomes - {'ok'}:
        limitations.append('Some candidates were withheld or unresolved; inspect item outcomes')
    reason = None
    if not combined_items:
        reason = '; '.join(limitations) if limitations else 'No evidence found matching query'
    return RetrievalResult(
        query=query_str, outcome=outcome, items=combined_items,
        contextual_neighbors=sorted({neighbor for item in combined_items for neighbor in item.contextual_neighbors}),
        unsupported_reason=reason, limitations=limitations,
    )
