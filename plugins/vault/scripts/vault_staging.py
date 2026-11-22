#!/usr/bin/env python3
"""vault_staging.py —— Unified Obsidian Note Staging Seam.

Consolidates multi-modal source extraction from bin.lib.extract_media
into standardized Obsidian Staged Ingest notes in 00_Inbox/staging/ with vector indexing.
"""
import hashlib
import json
import os
import re
import shutil
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

ROOT = Path(__file__).resolve().parent.parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bin.lib.extract_media import (
    ExtractedPage,
    ExtractionResult,
    extract_media,
    is_transcript_file,
)

from vault_root import find as find_vault_root
from frontmatter import strip_frontmatter
from note_adapter import VaultNote
from provenance import ProvenanceMetadata
from semantic_engine import SemanticEngine

SUPPORTED_EXTENSIONS = {
    ".pdf", ".txt", ".md", ".markdown", ".text",
    ".html", ".htm", ".rst", ".vtt", ".srt",
    ".epub", ".docx", ".rtf",
}


def is_supported_ingest_file(path: Path) -> bool:
    if not path.is_file():
        return False
    suf = path.suffix.lower()
    if suf in SUPPORTED_EXTENSIONS:
        return True
    if suf == ".json":
        return is_transcript_file(path)
    return False


@dataclass(frozen=True)
class StagedVaultNote:
    target_path: Path
    title: str
    source_file: str
    indexed: bool
    source_type: str = "text"
    metadata: dict = field(default_factory=dict)
    attachments: list[str] = field(default_factory=list)
    note: Optional[VaultNote] = None


def stage_note_in_vault(
    source_path: Union[str, Path],
    vault_root: Optional[Union[str, Path]] = None,
    output_dir: Optional[Union[str, Path]] = None,
    auto_index: bool = True,
    attachments_dir: Optional[Union[str, Path]] = None,
    char_threshold: int = 200,
    technical_pdf: bool = False,
    provenance: Optional[ProvenanceMetadata] = None,
    title: Optional[str] = None,
    force: bool = False,
    **options,
) -> StagedVaultNote:
    """Delegate extraction to bin.lib.extract_media, then construct and index staged VaultNote."""
    source = Path(source_path).resolve()
    if not source.exists():
        raise FileNotFoundError(f"Source path not found: {source}")

    vroot = Path(vault_root).resolve() if vault_root else find_vault_root(source)

    if output_dir:
        out_dir = Path(output_dir).resolve()
    elif vroot:
        out_dir = vroot / "00_Inbox" / "staging"
    else:
        out_dir = source.parent / "staging"
    out_dir.mkdir(parents=True, exist_ok=True)

    if attachments_dir:
        att_dir = Path(attachments_dir).resolve()
    else:
        att_dir = out_dir / "attachments"
    att_dir.mkdir(parents=True, exist_ok=True)

    source_sha256 = hashlib.sha256(source.read_bytes()).hexdigest()
    extraction_mode = "technical" if technical_pdf else "text"
    target_file = out_dir / f"{source.stem}.staged.md"

    if not force and target_file.is_file():
        try:
            existing = VaultNote.load(target_file)
            if (
                existing.get_property("source-sha256") == source_sha256
                and existing.get_property("extraction-mode") == extraction_mode
            ):
                suffix = source.suffix.lower()
                if suffix == ".pdf":
                    existing_type = "pdf"
                elif is_transcript_file(source) or suffix in [".vtt", ".srt"]:
                    existing_type = "transcript"
                else:
                    existing_type = "text"
                existing_meta = {**(existing.frontmatter or {}), "deduplicated": True}
                existing_indexed = bool(
                    auto_index and vroot and (
                        (vroot / ".understory" / "vectors.sqlite").exists()
                        or (vroot / ".understory").is_dir()
                    )
                )
                return StagedVaultNote(
                    target_path=target_file,
                    title=str(existing.get_property("title") or source.stem),
                    source_file=f"[[{source.name}]]",
                    indexed=existing_indexed,
                    source_type=existing_type,
                    metadata=existing_meta,
                    attachments=[],
                    note=existing,
                )
        except Exception:
            pass

    scratch_dir = out_dir / ".scratch_ingest"
    scratch_dir.mkdir(parents=True, exist_ok=True)

    threshold = int(options.get("threshold", char_threshold))
    dpi = int(options.get("dpi", 200))
    force_ocr = bool(options.get("force_ocr", False))

    extraction = extract_media(
        source_path=source,
        out_dir=scratch_dir,
        char_threshold=threshold,
        technical_pdf=technical_pdf,
        dpi=dpi,
        force_ocr=force_ocr,
    )

    rel_attachments: list[str] = []
    for att in extraction.attachments:
        dest = att_dir / att.name
        if att.resolve() != dest.resolve():
            shutil.copy2(att, dest)
        rel_attachments.append(att.name)

    suffix = source.suffix.lower()
    if suffix == ".pdf":
        source_type = "pdf"
    elif is_transcript_file(source) or suffix in [".vtt", ".srt"]:
        source_type = "transcript"
    else:
        source_type = "text"

    # Determine title
    if title:
        note_title = title
    elif source_type == "text":
        raw_text = source.read_text(encoding="utf-8", errors="replace")
        h1_match = re.search(r"^#\s+(.+)$", raw_text, re.MULTILINE)
        note_title = h1_match.group(1).strip() if h1_match else source.stem
    else:
        note_title = source.stem

    now_iso = time.strftime("%Y-%m-%dT%H:%M:%S")

    # Build Obsidian note body and metadata
    if source_type == "text":
        raw_text = source.read_text(encoding="utf-8", errors="replace")
        body_lines = [
            f"# 📄 Staged Text: {note_title}",
            "",
            "> [!info] **Extraction Summary**",
            f"> - **Source:** `{source.name}` ({len(raw_text)} chars)",
            f"> - **Type:** Text / Webclip",
            f"> - **Ingested:** {now_iso}",
            "",
            "---",
            "",
            raw_text.strip(),
        ]
        meta_dict = {
            "char-count": len(raw_text),
            "original-extension": suffix,
        }
    elif source_type == "transcript":
        extracted_content = extraction.staged_markdown_path.read_text(encoding="utf-8", errors="replace")
        body_only = strip_frontmatter(extracted_content)
        body_lines = [
            f"# 🎙️ Staged Transcript: {note_title}",
            "",
            "> [!info] **Transcript Summary**",
            f"> - **Source:** `{source.name}`",
            f"> - **Source Type:** ASR Transcript",
            f"> - **Ingested:** {now_iso}",
            "",
            "## Transcript",
            "",
            body_only.strip(),
        ]
        meta_dict = {
            "transcript-type": suffix.lstrip("."),
        }
    else:
        # PDF
        body_lines = [
            f"# 📄 Staged Ingest: {note_title}",
            "",
            "> [!info] **Extraction Summary**",
            f"> - **Source:** `{source.name}` ({extraction.total_pages} pages)",
            f"> - **Pass 1 (Digital / 0 Tokens):** {extraction.digital_pages} pages",
            f"> - **Pass 2 (Scanned / Visual):** {extraction.scanned_pages} pages",
            f"> - **Ingested:** {now_iso}",
            "",
            "---",
            "",
        ]
        for p in extraction.pages:
            if p.image_rel_path is None:
                body_lines.extend([
                    f"## 📑 Page {p.page_number} [Digital — {p.char_count} chars]",
                    "",
                    p.text or "",
                    "",
                    "---",
                    "",
                ])
            else:
                img_name = Path(p.image_rel_path).name
                chunk_lines = [
                    f"## 🖼️ Page {p.page_number} [Scanned / Visual — {p.char_count} chars]",
                    "",
                    f"> [!warning] Scanned or visual page (< {threshold} chars).",
                    "",
                    f"![[ {img_name} ]]",
                ]
                if p.text:
                    chunk_lines.extend(["", p.text])
                chunk_lines.extend(["", "---", ""])
                body_lines.extend(chunk_lines)
        meta_dict = {
            "total-pages": extraction.total_pages,
            "digital-pages": extraction.digital_pages,
            "scanned-pages": extraction.scanned_pages,
            "char-threshold": threshold,
            "extraction-policy": "zero-token-dual-pass",
        }

    full_metadata = {
        "type": "staged-ingest",
        "source-file": f"[[{source.name}]]",
        "source-path": str(source),
        "source-sha256": source_sha256,
        "extraction-mode": extraction_mode,
        "status": "staged",
        **meta_dict,
    }

    note = VaultNote.create(
        file_path=target_file,
        body="\n".join(body_lines),
        title=note_title,
        tags=["staged-ingest", source_type],
        metadata=full_metadata,
        provenance=provenance,
        auto_index=auto_index,
        vault_root=vroot,
    )

    indexed = False
    if auto_index and vroot:
        db_path = vroot / ".understory" / "vectors.sqlite"
        if db_path.exists() or (vroot / ".understory").is_dir():
            indexed = True

    shutil.rmtree(scratch_dir, ignore_errors=True)

    return StagedVaultNote(
        target_path=target_file,
        title=note_title,
        source_file=f"[[{source.name}]]",
        indexed=indexed,
        source_type=source_type,
        metadata=full_metadata,
        attachments=rel_attachments,
        note=note,
    )
