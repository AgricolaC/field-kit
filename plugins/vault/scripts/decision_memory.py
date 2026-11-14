#!/usr/bin/env python3
"""decision_memory.py —— Read-only projection of explicit decision documents.

Grounded in ADR-0035 evidence boundaries:
- Pure read-only projection of explicitly authored decision documents (e.g. ADRs).
- Returns decision text, source path, content hash, and exact line spans.
- Distinguishes authored status: proposed, accepted, superseded, unresolved.
- Preserves broken/conflicting supersession, missing targets, ambiguous targets,
  and cycles as unresolved.
- Strictly adheres to path confinement within the vault root.
- No invented expiry dates, confidence scores, or validity dates.
- No new database, no vector models, no background writes or automatic rewrites.
"""
from __future__ import annotations

import hashlib
import os
import sys
import re
from dataclasses import asdict, dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple, Union

try:
    from frontmatter import parse_note_header
except ImportError:
    # Standard library fallback if imported in isolation
    SCRIPTS_DIR = Path(__file__).resolve().parent
    if str(SCRIPTS_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPTS_DIR))
    from frontmatter import parse_note_header


class DecisionStatus(str, Enum):
    PROPOSED = "proposed"
    ACCEPTED = "accepted"
    SUPERSEDED = "superseded"
    UNRESOLVED = "unresolved"
    UNKNOWN = "unknown"


class PathConfinementError(Exception):
    """Raised when an accessed path escapes the authorized vault root."""
    pass


@dataclass(frozen=True)
class SourceValidationResult:
    """Validation result comparing projected evidence with current canonical source."""
    is_valid: bool
    current_hash: Optional[str] = None
    reason: Optional[str] = None


@dataclass
class DecisionDocument:
    """Read-only projection of an explicitly authored decision document."""
    decision_id: str
    doc_path: str
    title: str
    content_hash: str
    status: DecisionStatus
    raw_status: Optional[str]
    decision_text: str
    decision_span: Tuple[int, int]  # (start_line, end_line) 1-indexed
    rationale: Optional[str] = None
    rationale_span: Optional[Tuple[int, int]] = None
    scope: Optional[str] = None
    scope_span: Optional[Tuple[int, int]] = None
    supersedes: List[str] = field(default_factory=list)
    superseded_by: List[str] = field(default_factory=list)
    unresolved_reasons: List[str] = field(default_factory=list)
    authored_status: Optional[DecisionStatus] = None
    authored_superseded_by: List[str] = field(default_factory=list)
    derived_superseded_by: List[str] = field(default_factory=list)

    def validate_source(self, vault_root: Union[str, Path]) -> SourceValidationResult:
        """Point-in-time validation of current source file on disk against recorded hash."""
        root = Path(vault_root).resolve()
        target = (root / self.doc_path).resolve()

        if not _is_confined(target, root):
            return SourceValidationResult(
                is_valid=False,
                reason=f"Path confinement violation: {target} outside {root}"
            )

        if not target.is_file():
            return SourceValidationResult(
                is_valid=False,
                reason=f"Source file missing or deleted: {self.doc_path}"
            )

        try:
            current_bytes = target.read_bytes()
            current_hash = hashlib.sha256(current_bytes).hexdigest()
            if current_hash != self.content_hash:
                return SourceValidationResult(
                    is_valid=False,
                    current_hash=current_hash,
                    reason=f"Content hash mismatch (projected: {self.content_hash[:8]}, current: {current_hash[:8]})"
                )
            return SourceValidationResult(is_valid=True, current_hash=current_hash)
        except Exception as e:
            return SourceValidationResult(is_valid=False, reason=f"Read error: {e}")


def _is_confined(path: Path, root: Path) -> bool:
    """Verifies that path is safely contained within root without directory traversal."""
    try:
        resolved_path = path.resolve()
        resolved_root = root.resolve()
        return resolved_path == resolved_root or resolved_root in resolved_path.parents
    except Exception:
        return False


def _clean_ref(ref: Any) -> str:
    """Strips wiki-link syntax, markdown links, quotes, or file extensions from references."""
    s = str(ref).strip().strip('"').strip("'")
    if s.casefold() in ('none', 'null', 'n/a', ''):
        return ''
    if s.startswith('./'):
        s = s[2:]
    if s.startswith("[[") and "]]" in s:
        inner = s[2:s.index("]]")].split("|")[0].strip()
        s = inner
    m = re.match(r"^\[.*?\]\((.*?)\)$", s)
    if m:
        s = m.group(1).strip()
    s = re.sub(r"\s+\(.*\)$", "", s).strip()
    number = re.fullmatch(r"ADR[\s-]?(\d{4})", s, re.IGNORECASE)
    if number:
        s = number.group(1)
    if s.endswith(".md"):
        s = s[:-3]
    return s.strip()


def parse_decision_document(
    file_path: Union[str, Path],
    vault_root: Union[str, Path],
) -> DecisionDocument:
    """Parses a markdown decision document with exact line spans, status, and hashes."""
    root = Path(vault_root).resolve()
    target = Path(file_path).resolve()

    if not _is_confined(target, root):
        raise PathConfinementError(f"Path {target} is outside authorized vault root {root}")

    if not target.is_file():
        raise FileNotFoundError(f"Decision file not found: {target}")

    content_bytes = target.read_bytes()
    content_hash = hashlib.sha256(content_bytes).hexdigest()
    content_text = content_bytes.decode("utf-8", errors="replace")

    rel_path = str(target.relative_to(root)).replace(os.sep, "/")
    doc_stem = target.stem

    source_lines = content_text.replace("\r\n", "\n").removesuffix("\n").split("\n")
    lines = list(source_lines)
    fence_marker = None
    for line_index, source_line in enumerate(lines):
        fence_match = re.match(r'^\s{0,3}(`{3,}|~{3,})', source_line)
        if fence_match:
            marker = fence_match.group(1)
            if fence_marker is None:
                fence_marker = marker
            elif marker[0] == fence_marker[0] and len(marker) >= len(fence_marker) and not source_line[fence_match.end():].strip():
                fence_marker = None
            lines[line_index] = ''
        elif fence_marker is not None:
            lines[line_index] = ''
    total_lines = len(lines)

    # 1. Title Extraction
    title = doc_stem
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("# "):
            title = stripped[2:].strip()
            break

    # 2. Extract Sections & Line Spans
    sections: Dict[str, Tuple[int, int, str]] = {}
    current_sec_name: Optional[str] = None
    current_sec_start: int = 0
    current_sec_lines: List[str] = []

    header_re = re.compile(r"^(#{1,2})\s+(.+)$")

    for idx, line in enumerate(lines, start=1):
        m = header_re.match(line.strip())
        if m:
            if current_sec_name is not None:
                end_line = idx - 1
                while end_line > current_sec_start and not source_lines[end_line - 1].strip():
                    end_line -= 1
                sections[current_sec_name] = (
                    current_sec_start,
                    max(current_sec_start, end_line),
                    "\n".join(current_sec_lines).strip()
                )
            sec_title = m.group(2).strip().lower()
            current_sec_name = sec_title
            current_sec_start = idx
            current_sec_lines = []
        else:
            if current_sec_name is not None:
                current_sec_lines.append(source_lines[idx - 1])

    if current_sec_name is not None:
        end_line = total_lines
        while end_line > current_sec_start and not source_lines[end_line - 1].strip():
            end_line -= 1
        sections[current_sec_name] = (
            current_sec_start,
            max(current_sec_start, end_line),
            "\n".join(current_sec_lines).strip()
        )

    # Decision section
    decision_text = ""
    decision_span = (1, total_lines)
    for name, (start, end, sec_text) in sections.items():
        if name in ('decision', 'decisions'):
            decision_text = sec_text
            decision_span = (start, end)
            break

    # Rationale section (Context, Rationale, Decision Drivers, Motivation, Background)
    rationale = None
    rationale_span = None
    for name, (start, end, sec_text) in sections.items():
        if name in ("context", "rationale", "decision drivers", "motivation", "background"):
            rationale = sec_text
            rationale_span = (start, end)
            break

    # Scope section (only if explicitly stated)
    scope = None
    scope_span = None
    for name, (start, end, sec_text) in sections.items():
        if name == "scope" or name.startswith("scope"):
            scope = sec_text
            scope_span = (start, end)
            break

    # 3. Status Extraction & Supersession references
    raw_status = None
    supersedes: List[str] = []
    superseded_by: List[str] = []
    unresolved_reasons: List[str] = []

    # Check YAML frontmatter first if present
    try:
        hdr = parse_note_header(content_text)
        fm = hdr.frontmatter if hdr and isinstance(hdr.frontmatter, dict) else {}
        if "status" in fm:
            raw_status = str(fm["status"]).strip()
        if "scope" in fm and scope is None:
            scope = str(fm["scope"]).strip()
        if "supersedes" in fm:
            fm_sup = fm["supersedes"]
            if isinstance(fm_sup, list):
                for item in fm_sup:
                    ref = _clean_ref(item)
                    if ref and ref not in supersedes:
                        supersedes.append(ref)
            elif isinstance(fm_sup, str):
                for item in fm_sup.split(","):
                    ref = _clean_ref(item)
                    if ref and ref not in supersedes:
                        supersedes.append(ref)
        if "superseded_by" in fm:
            fm_by = fm["superseded_by"]
            if isinstance(fm_by, list):
                for item in fm_by:
                    ref = _clean_ref(item)
                    if ref and ref not in superseded_by:
                        superseded_by.append(ref)
            elif isinstance(fm_by, str):
                for item in fm_by.split(","):
                    ref = _clean_ref(item)
                    if ref and ref not in superseded_by:
                        superseded_by.append(ref)
    except Exception:
        pass

    status_re = re.compile(r"^\*{0,2}Status:\*{0,2}\s*(.+)$", re.IGNORECASE)
    supersedes_re = re.compile(r"^\*{0,2}Supersedes:\*{0,2}\s*(.+)$", re.IGNORECASE)
    superseded_by_re = re.compile(r"^\*{0,2}Superseded\s+by:\*{0,2}\s*(.+)$", re.IGNORECASE)
    scope_line_re = re.compile(r"^\*{0,2}Scope:\*{0,2}\s*(.+)$", re.IGNORECASE)

    if 'status' in sections and raw_status is None:
        raw_status = sections['status'][2].strip()
    authored_statuses = [raw_status] if raw_status else []
    for idx, line in enumerate(lines, start=1):
        sline = line.strip()

        m_status = status_re.match(sline)
        if m_status:
            authored_statuses.append(m_status.group(1).strip())
        if m_status and raw_status is None:
            raw_status = m_status.group(1).strip()

        m_sup = supersedes_re.match(sline)
        if m_sup:
            for item in m_sup.group(1).split(","):
                ref = _clean_ref(item)
                if ref and ref not in supersedes:
                    supersedes.append(ref)

        m_by = superseded_by_re.match(sline)
        if m_by:
            for item in m_by.group(1).split(","):
                ref = _clean_ref(item)
                if ref and ref not in superseded_by:
                    superseded_by.append(ref)

        if scope is None:
            m_scope = scope_line_re.match(sline)
            if m_scope:
                scope = m_scope.group(1).strip()
                scope_span = (idx, idx)

    # Check for supersession mentions inside status line (e.g. "Superseded by [[0011-foo]]")
    if raw_status:
        m_sup = re.search(r"\(supersedes\s+([^)]*)\)", raw_status, re.IGNORECASE)
        if m_sup:
            for item in m_sup.group(1).split(','):
                ref = _clean_ref(item)
                if ref and ref not in supersedes:
                    supersedes.append(ref)
        m_sb = re.search(r"superseded\s+by\s+(.+)$", raw_status, re.IGNORECASE)
        if m_sb:
            for item in m_sb.group(1).split(","):
                ref = _clean_ref(item)
                if ref and ref not in superseded_by:
                    superseded_by.append(ref)

    # 4. Determine Authored Status
    if raw_status is None:
        status = DecisionStatus.UNRESOLVED
        unresolved_reasons.append("Missing explicit authored status")
    else:
        norm_status = raw_status.lower()
        if re.match(r'^accepted\b', norm_status):
            status = DecisionStatus.ACCEPTED
        elif re.match(r'^proposed\b', norm_status):
            status = DecisionStatus.PROPOSED
        elif re.match(r'^superseded\b', norm_status):
            status = DecisionStatus.SUPERSEDED
        elif re.match(r'^unresolved\b', norm_status):
            status = DecisionStatus.UNRESOLVED
        else:
            status = DecisionStatus.UNRESOLVED
            unresolved_reasons.append(f"Unknown or malformed status: '{raw_status}'")

    if len({value.casefold() for value in authored_statuses}) > 1:
        status = DecisionStatus.UNRESOLVED
        unresolved_reasons.append(f'Conflicting authored statuses: {authored_statuses}')

    if not decision_text:
        status = DecisionStatus.UNRESOLVED
        unresolved_reasons.append("Missing explicit decision section or text")

    authored_status = status
    if status == DecisionStatus.SUPERSEDED and not superseded_by:
        status = DecisionStatus.UNRESOLVED
        unresolved_reasons.append('Superseded status has no explicit successor reference')
    decision_headers = [line for line in lines if re.match(r'^#{1,2}\s+decisions?\s*$', line.strip(), re.IGNORECASE)]
    if len(decision_headers) > 1:
        status = DecisionStatus.UNRESOLVED
        unresolved_reasons.append('Multiple explicit decision sections; no unique decision text')
        decision_text = ''

    return DecisionDocument(
        decision_id=doc_stem,
        doc_path=rel_path,
        title=title,
        content_hash=content_hash,
        status=status,
        raw_status=raw_status,
        decision_text=decision_text,
        decision_span=decision_span,
        rationale=rationale,
        rationale_span=rationale_span,
        scope=scope,
        scope_span=scope_span,
        supersedes=supersedes,
        superseded_by=superseded_by,
        unresolved_reasons=unresolved_reasons,
        authored_status=authored_status,
        authored_superseded_by=list(superseded_by),
    )


class DecisionMemory:
    """In-memory read-only projection of explicit decision documents across the vault."""

    def __init__(self, vault_root: Union[str, Path], documents: Sequence[DecisionDocument]):
        self.vault_root = Path(vault_root).resolve()
        self._all_documents: List[DecisionDocument] = list(documents)
        self._docs_by_path: Dict[str, DecisionDocument] = {doc.doc_path: doc for doc in documents}
        self._stems_to_docs: Dict[str, List[DecisionDocument]] = {}
        self._numbers_to_docs: Dict[str, List[DecisionDocument]] = {}
        self.source_issues: List[Dict[str, str]] = []

        for doc in documents:
            self._stems_to_docs.setdefault(doc.decision_id, []).append(doc)

            # Map 4-digit prefix if present (e.g. 0001 -> 0001-test)
            m_num = re.match(r"^(\d{4})", doc.decision_id)
            if m_num:
                num = m_num.group(1)
                self._numbers_to_docs.setdefault(num, []).append(doc)
                self._numbers_to_docs.setdefault(f"ADR-{num}", []).append(doc)

        self._resolve_supersession_graph()

    @classmethod
    def from_vault(
        cls,
        vault_root: Union[str, Path],
        paths: Optional[Sequence[Union[str, Path]]] = None,
    ) -> DecisionMemory:
        """Loads and projects explicit decision documents from authorized vault paths."""
        root = Path(vault_root).resolve()
        if not root.is_dir():
            raise FileNotFoundError(f"Vault root not found: {root}")

        parsed_docs: List[DecisionDocument] = []

        if paths is not None:
            candidate_files = [Path(p).resolve() for p in paths]
        else:
            candidate_files = []
            for dirpath, dirnames, filenames in os.walk(root):
                dirnames[:] = [d for d in dirnames if not d.startswith(".") and d not in (
                    "40_Journal", "20_Concepts", "50_Personal", "node_modules", "tmp"
                )]
                p_dir = Path(dirpath)
                if "adr" in p_dir.name.lower() or "decisions" in p_dir.name.lower():
                    for f in filenames:
                        if f.endswith(".md"):
                            candidate_files.append(p_dir / f)

        source_issues = []
        for fpath in candidate_files:
            try:
                doc = parse_decision_document(fpath, root)
                parsed_docs.append(doc)
            except (OSError, UnicodeError, PathConfinementError) as error:
                source_issues.append({'path': str(fpath), 'reason': str(error)})

        memory = cls(vault_root=root, documents=parsed_docs)
        memory.source_issues.extend(source_issues)
        return memory

    def _resolve_target(self, target_ref: str) -> Tuple[Optional[DecisionDocument], Optional[str]]:
        """Resolves target reference unambiguously.
        
        Duplicate stems or ambiguous numbers NEVER silently select a document.
        Returns (document, None) on clean resolution.
        Returns (None, error_reason) on missing or ambiguous target.
        """
        clean = _clean_ref(target_ref)

        # 1. Exact path match
        path_key = clean + '.md'
        if path_key in self._docs_by_path:
            return self._docs_by_path[path_key], None
        if '/' in clean or '\\' in clean:
            return None, f"Missing explicit target path: '{target_ref}'"

        target_name = Path(clean).name

        # 2. Check stem matches
        stem_matches = self._stems_to_docs.get(target_name, [])
        if len(stem_matches) > 1:
            matching_paths = [d.doc_path for d in stem_matches]
            return None, f"Ambiguous supersession target '{target_name}': matches multiple files: {matching_paths}"
        elif len(stem_matches) == 1:
            return stem_matches[0], None

        # 3. Check number matches (e.g. 0001, ADR-0001)
        num_matches = self._numbers_to_docs.get(target_name, [])
        if len(num_matches) > 1:
            matching_paths = [d.doc_path for d in num_matches]
            return None, f"Ambiguous supersession target '{target_name}': matches multiple files: {matching_paths}"
        elif len(num_matches) == 1:
            return num_matches[0], None

        # 4. Missing target
        return None, f"Missing supersession target: '{target_ref}'"

    def _resolve_supersession_graph(self) -> None:
        """Resolves supersession references, detects cycles, ambiguity, and conflicts."""
        supersedes_map: Dict[str, Set[str]] = {}
        superseded_by_map: Dict[str, Set[str]] = {}

        for doc in self._all_documents:
            doc_key = doc.doc_path
            valid_targets: List[str] = []

            for target_ref in list(doc.supersedes):
                target_doc, error = self._resolve_target(target_ref)
                if error:
                    doc.status = DecisionStatus.UNRESOLVED
                    if error not in doc.unresolved_reasons:
                        doc.unresolved_reasons.append(error)
                elif target_doc:
                    if doc.status == DecisionStatus.PROPOSED:
                        # Proposed decisions cannot supersede accepted ones
                        pass
                    else:
                        valid_targets.append(target_doc.decision_id)
                        supersedes_map.setdefault(doc_key, set()).add(target_doc.doc_path)
                        superseded_by_map.setdefault(target_doc.doc_path, set()).add(doc_key)

            for by_ref in list(doc.superseded_by):
                by_doc, error = self._resolve_target(by_ref)
                if error:
                    doc.status = DecisionStatus.UNRESOLVED
                    if error not in doc.unresolved_reasons:
                        doc.unresolved_reasons.append(error)
                elif by_doc:
                    superseded_by_map.setdefault(doc_key, set()).add(by_doc.doc_path)
                    supersedes_map.setdefault(by_doc.doc_path, set()).add(doc_key)

        # Cycle Detection across path keys
        visited: Set[str] = set()
        rec_stack: Set[str] = set()
        cycle_paths: Set[str] = set()

        def dfs(node: str, path: List[str]):
            visited.add(node)
            rec_stack.add(node)
            path.append(node)

            for neighbor in supersedes_map.get(node, ()):
                if neighbor not in visited:
                    dfs(neighbor, path)
                elif neighbor in rec_stack:
                    cycle_start_idx = path.index(neighbor)
                    cycle = path[cycle_start_idx:] + [neighbor]
                    for cp in cycle:
                        cycle_paths.add(cp)
                    cycle_names = [self._docs_by_path[cp].decision_id for cp in cycle if cp in self._docs_by_path]
                    cycle_str = " -> ".join(cycle_names)
                    for cp in cycle:
                        if cp in self._docs_by_path:
                            d = self._docs_by_path[cp]
                            d.status = DecisionStatus.UNRESOLVED
                            reason = f"Supersession cycle detected: {cycle_str}"
                            if reason not in d.unresolved_reasons:
                                d.unresolved_reasons.append(reason)

            rec_stack.remove(node)
            path.pop()

        for node in list(self._docs_by_path.keys()):
            if node not in visited:
                dfs(node, [])

        # Conflicting Supersession
        for target_path, claimers in superseded_by_map.items():
            accepted_claimers = [
                cp for cp in claimers
                if cp in self._docs_by_path
                and self._docs_by_path[cp].status == DecisionStatus.ACCEPTED
                and cp not in cycle_paths
            ]
            if len(accepted_claimers) > 1:
                is_conflicting = False
                for i in range(len(accepted_claimers)):
                    for j in range(i + 1, len(accepted_claimers)):
                        c1, c2 = accepted_claimers[i], accepted_claimers[j]
                        if c2 not in supersedes_map.get(c1, ()) and c1 not in supersedes_map.get(c2, ()):
                            is_conflicting = True
                            break
                if is_conflicting:
                    claimant_names = [self._docs_by_path[cp].decision_id for cp in accepted_claimers]
                    target_name = self._docs_by_path[target_path].decision_id if target_path in self._docs_by_path else target_path
                    for cp in accepted_claimers:
                        d = self._docs_by_path[cp]
                        d.status = DecisionStatus.UNRESOLVED
                        d.unresolved_reasons.append(
                            f"Conflicting supersession: multiple documents claim to supersede '{target_name}': {claimant_names}"
                        )
                    if target_path in self._docs_by_path:
                        target_d = self._docs_by_path[target_path]
                        target_d.status = DecisionStatus.UNRESOLVED
                        target_d.unresolved_reasons.append(
                            f"Conflicting supersession claimants: {claimant_names}"
                        )

        eligible_claimants = {
            path for path, document in self._docs_by_path.items()
            if document.status == DecisionStatus.ACCEPTED and path not in cycle_paths
        }
        # Apply valid supersession
        for doc_path, doc in self._docs_by_path.items():
            if doc_path in cycle_paths or doc.status == DecisionStatus.UNRESOLVED:
                continue

            claimants = [
                cp for cp in superseded_by_map.get(doc_path, ())
                if cp in eligible_claimants
            ]
            if claimants:
                doc.status = DecisionStatus.SUPERSEDED
                for cp in claimants:
                    c_id = self._docs_by_path[cp].decision_id
                    doc.derived_superseded_by.append(c_id)
                    if c_id not in doc.superseded_by:
                        doc.superseded_by.append(c_id)

    def get_decision(self, identifier: str) -> Optional[DecisionDocument]:
        """Retrieves a projected decision document by ID, path, or number.
        
        Returns None if not found or if ambiguous.
        """
        doc, _ = self._resolve_target(identifier)
        if not all(document.validate_source(self.vault_root).is_valid for document in self._all_documents):
            return None
        return doc

    def find_decisions(
        self,
        query: Optional[str] = None,
        status: Optional[DecisionStatus] = None,
    ) -> List[DecisionDocument]:
        """Finds decisions matching optional keyword query and/or status."""
        results: List[DecisionDocument] = []
        if not all(document.validate_source(self.vault_root).is_valid for document in self._all_documents):
            return results
        q = query.lower().strip() if query else None

        for doc in self._all_documents:
            if status is not None and doc.status != status:
                continue

            if q:
                match = (
                    q in doc.title.lower()
                    or q in doc.decision_id.lower()
                    or q in doc.decision_text.lower()
                    or (doc.rationale and q in doc.rationale.lower())
                    or (doc.scope and q in doc.scope.lower())
                )
                if not match:
                    continue

            results.append(doc)

        return results


def query_decisions(vault_root, query=None, status=None, limit=20):
    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 100:
        raise ValueError('limit must be an integer from 1 to 100')
    selected_status = DecisionStatus(status) if status else None
    root = Path(vault_root).resolve()
    paths = sorted((root / 'docs' / 'adr').glob('*.md'))
    memory = DecisionMemory.from_vault(root, paths)
    documents = memory.find_decisions(query, selected_status)
    for document in memory._all_documents:
        validation = document.validate_source(root)
        if not validation.is_valid:
            memory.source_issues.append({'path': document.doc_path, 'reason': validation.reason})
    return {
        'status': 'warn' if memory.source_issues else 'pass', 'query': query, 'count': len(documents),
        'source_issues': memory.source_issues,
        'decisions': [asdict(document) for document in documents[:limit]],
        'limitations': ['Explicit docs/adr documents only; documentary status does not resolve unstated conflicts.'],
    }
