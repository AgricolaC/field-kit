#!/usr/bin/env python3
"""
note_adapter.py —— Deep Document Module for Obsidian Vault Notes.

Encapsulates complete note lifecycle:
- Structured frontmatter manipulation with curated key order
- Provenance stamping & session traceability
- Wikilink extraction & integrity validation
- Single-pass atomic disk writes (.tmp -> replace)
- Automatic incremental index synchronization (.understory/vectors.sqlite)
"""

import os
import re
import time
from dataclasses import dataclass, asdict
from pathlib import Path

from vault_root import find as find_vault_root
from typing import Optional, List, Dict, Any, Union

import yaml

from frontmatter import parse_note_header
from graphify_common import (
    singularize_token,
    normalize_stem,
    fuzzy_match_stem,
)



@dataclass
class NoteLink:
    source_path: str
    target_stem: str
    raw_link: str
    line_num: int


WIKILINK_RE = re.compile(r"\[\[([^\[\]\n\r]+)\]\]")


def extract_wikilinks(content: str, source_path: str) -> List[NoteLink]:
    """
    Extracts all wikilinks from content.
    Returns list of NoteLink objects with normalized target stem.
    Supports pipe aliases (|), heading anchors (#), and block refs (^).
    """
    links: List[NoteLink] = []
    for line_num, line in enumerate(content.splitlines(), start=1):
        for match in WIKILINK_RE.finditer(line):
            raw = match.group(1).strip()
            target_part = raw.split("|", 1)[0].strip()
            target_clean = re.split(r"[#\^]", target_part)[0].strip()
            if target_clean:
                links.append(NoteLink(
                    source_path=source_path,
                    target_stem=target_clean,
                    raw_link=raw,
                    line_num=line_num
                ))
    return links


@dataclass
class ProvenanceMetadata:
    agent_harness: str        # 'agy' | 'claude-code' | 'codex' | 'grok'
    session_id: str           # Unique conversation / session UUID
    created_at: str           # ISO-8601 timestamp (e.g. '2026-08-23T05:20:00+02:00')
    session_note: str = ""    # Optional Wikilink to session note (e.g. '[[2026-08-23_DSML_Session]]')
    prompt_summary: str = ""  # 1-sentence prompt or task intent


class CleanDumper(yaml.SafeDumper):
    """Clean YAML dumper that formats scalars and collections elegantly for Obsidian frontmatter."""
    pass


def _represent_multiline_str(dumper, data):
    if "\n" in data:
        return dumper.represent_scalar("tag:yaml.org,2002:str", data, style="|")
    return dumper.represent_scalar("tag:yaml.org,2002:str", data)


CleanDumper.add_representer(str, _represent_multiline_str)


class VaultNote:
    """
    Deep document model for Obsidian vault markdown notes.
    """
    KEY_ORDER = ["title", "aliases", "tags", "created", "updated", "status", "provenance"]

    def __init__(self, path: Union[str, Path], frontmatter: Optional[Dict[str, Any]] = None, body: str = ""):
        self.path = Path(path).resolve()
        self.frontmatter: Dict[str, Any] = frontmatter if frontmatter is not None else {}
        self.body: str = body.strip()

    @classmethod
    def load(cls, file_path: Union[str, Path]) -> "VaultNote":
        """Loads and parses an existing markdown file."""
        p = Path(file_path).resolve()
        if not p.is_file():
            raise FileNotFoundError(f"Note does not exist: {p}")

        content = p.read_text(encoding="utf-8")
        hdr = parse_note_header(content)
        body = content[hdr.body_offset:].strip()
        return cls(path=p, frontmatter=hdr.frontmatter, body=body)

    @classmethod
    def create(
        cls,
        file_path: Union[str, Path],
        body: str,
        title: Optional[str] = None,
        tags: Optional[List[str]] = None,
        aliases: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        provenance: Optional[ProvenanceMetadata] = None,
        auto_index: bool = True,
        vault_root: Optional[Path] = None,
    ) -> "VaultNote":
        """
        Factory method to construct, format, and atomically write a new note in a single pass.
        """
        p = Path(file_path).resolve()
        fm: Dict[str, Any] = {}

        if title:
            fm["title"] = str(title)
        elif not fm.get("title"):
            fm["title"] = p.stem

        if aliases:
            fm["aliases"] = list(aliases)
        if tags:
            fm["tags"] = list(tags)

        if metadata:
            for k, v in metadata.items():
                if k not in fm:
                    fm[k] = v

        note = cls(path=p, frontmatter=fm, body=body)
        if provenance:
            note.provenance = provenance
        note.save(auto_index=auto_index, vault_root=vault_root)
        return note

    def attach_provenance(
        self,
        meta: ProvenanceMetadata,
        auto_index: bool = True,
        vault_root: Optional[Path] = None,
    ) -> bool:
        """
        Attaches or updates provenance metadata and atomically saves to disk.
        """
        try:
            self.provenance = meta
            return self.save(auto_index=auto_index, vault_root=vault_root)
        except Exception:
            return False

    @property
    def provenance(self) -> Optional[ProvenanceMetadata]:
        prov = self.frontmatter.get("provenance")
        if not isinstance(prov, dict):
            return None
        agent = str(prov.get("agent", "")).strip()
        session_id = str(prov.get("session_id", "")).strip()
        if not agent or not session_id:
            return None
        return ProvenanceMetadata(
            agent_harness=agent,
            session_id=session_id,
            created_at=str(prov.get("created_at", "")),
            session_note=str(prov.get("session_note", "")),
            prompt_summary=str(prov.get("prompt_summary", "")),
        )

    @provenance.setter
    def provenance(self, meta: Optional[ProvenanceMetadata]) -> None:
        if meta is None:
            self.frontmatter.pop("provenance", None)
            return
        prov_dict: Dict[str, Any] = {
            "agent": str(meta.agent_harness),
            "session_id": str(meta.session_id),
            "created_at": str(meta.created_at),
        }
        if meta.session_note:
            prov_dict["session_note"] = str(meta.session_note)
        if meta.prompt_summary:
            prov_dict["prompt_summary"] = str(meta.prompt_summary).strip()
        self.frontmatter["provenance"] = prov_dict

    def set_property(self, key: str, val: Any) -> None:
        self.frontmatter[key] = val

    def get_property(self, key: str, default: Any = None) -> Any:
        return self.frontmatter.get(key, default)

    def extract_links(self) -> List[NoteLink]:
        """Extracts all explicit [[wikilinks]] from the body."""
        return extract_wikilinks(self.body, self.path.name)

    def validate_links(self, vault_root: Optional[Path] = None) -> List[str]:
        """
        Validates all wikilinks in the note against existing notes in the vault.
        Returns a list of missing note stems.
        """
        vroot = vault_root or find_vault_root(self.path.parent)
        if not vroot:
            return []

        all_stems = {f.stem for f in vroot.rglob("*.md") if f.is_file()}
        broken = []
        for link in self.extract_links():
            if link.target_stem not in all_stems:
                broken.append(link.target_stem)
        return sorted(list(set(broken)))

    def serialize_frontmatter(self) -> str:
        """Emits ordered, clean YAML string without outer document markers."""
        if not self.frontmatter:
            return ""

        # Order keys
        ordered: Dict[str, Any] = {}
        for k in self.KEY_ORDER:
            if k in self.frontmatter:
                ordered[k] = self.frontmatter[k]
        for k, v in sorted(self.frontmatter.items()):
            if k not in ordered:
                ordered[k] = v

        dumped = yaml.dump(ordered, Dumper=CleanDumper, sort_keys=False, allow_unicode=True, width=1000).strip()
        return dumped

    def to_markdown(self) -> str:
        """Renders complete note markdown with frontmatter."""
        fm_str = self.serialize_frontmatter()
        if fm_str:
            return f"---\n{fm_str}\n---\n\n{self.body}\n"
        return f"{self.body}\n"

    def save(self, auto_index: bool = True, vault_root: Optional[Path] = None) -> bool:
        """
        Atomically saves the note to disk.
        If auto_index is True, updates .understory/vectors.sqlite immediately.
        """
        content = self.to_markdown()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = self.path.with_suffix(self.path.suffix + ".tmp")
        tmp_path.write_text(content, encoding="utf-8")
        os.replace(tmp_path, self.path)

        if auto_index:
            vroot = vault_root or find_vault_root(self.path.parent)
            if vroot:
                db_path = vroot / ".understory" / "vectors.sqlite"
                if db_path.exists() or (vroot / ".understory").is_dir():
                    try:
                        from semantic_engine import SemanticEngine
                        engine = SemanticEngine(db_path=str(db_path))
                        engine.index_file(vault_root=vroot, file_path=self.path, content=content)
                    except Exception:
                        pass
        return True
