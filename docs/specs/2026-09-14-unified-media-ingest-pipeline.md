# Spec: Unified Media Ingest Pipeline & Obsidian Staging Seam

**Status:** approved (post-grill)  
**Date:** 2026-09-14  
**Surface:** `plugins/ingest/scripts/extract_media.py`, `plugins/vault/scripts/vault_staging.py`, `plugins/vault/scripts/vault_cli.py`  
**ADR:** [ADR-0009: Unified Media Ingest Pipeline & Obsidian Staging Seam](../adr/0009-unified-media-ingest-pipeline.md)

---

## 1. Problem & Motivation

ADR-0002 established a two-phase architecture:
1. **Mechanical Extraction**: Local-first CLI extractor ladder in `plugins/ingest`.
2. **Semantic Transformation**: Specialized transform skills in downstream plugins.

However, `plugins/vault/scripts/` retained two independent parser scripts:
- `vault_ingest.py` (375 lines): Standalone CLI engine with its own `argparse`, `pdftotext`, and `pdftoppm` dual-pass rasterization.
- `ingest_adapter.py` (357 lines): Abstract `BaseIngestAdapter` with three implementations and an `IngestPipeline` singleton registry.

This resulted in:
1. Competing PDF parsers across `plugins/vault` and `plugins/ingest`.
2. ~375 lines of dead CLI code in `vault_ingest.py` that no automated skill invoked.
3. Leaking format-specific poppler tool verification into vault scripts.

## 2. Invariants

1. **Format extraction is zero-token and centralized.** `plugins/ingest/scripts/extract_media.py` is the single authoritative module that checks binaries and invokes `pdftotext`, `pdftoppm`, `pandoc`, `yt-dlp`, and `whisper.cpp`.
2. **Dual-pass rasterization is preserved.** Technical/scanned PDFs with pages below the character threshold (< 200 characters) are rasterized to PNG images and referenced in the staged output.
3. **Staged Markdown is the seam.** `extract_media.py` emits normalized Markdown with semantic block and page anchors into `.scratch/ingest/<stem>/`.
4. **Obsidian specifics stay in Vault.** Setting YAML frontmatter (`type: staged-ingest`), formatting wikilinks (`[[source.pdf]]`), saving to `00_Inbox/staging/`, and triggering vector indexing remain the exclusive responsibility of `plugins/vault`.

## 3. Public Seams & Architecture

```
[Raw Media: PDF / EPUB / Video / Audio]
              │
              ▼
   plugins/ingest/scripts/extract_media.py  <── Phase 1: Mechanical Extraction Ladder
              │
              ├─► Pass 1: Local digital extraction (pdftotext -layout)
              ├─► Pass 2: Rasterize visual pages (pdftoppm) if chars < threshold
              └─► Emits: .scratch/ingest/<stem>/extracted.md + images/
              │
              ▼ (Staged Markdown Seam)
   plugins/vault/scripts/vault_staging.py   <── Phase 2: Obsidian Staging Seam
              │
              ├─► Wraps into VaultNote with frontmatter & wikilinks
              ├─► Saves to <vault>/00_Inbox/staging/<stem>.staged.md
              └─► Updates .understory/vectors.sqlite (Incremental Index)
```

### Seam 1: Ingest Extractor Interface (`plugins/ingest/scripts/extract_media.py`)

```python
@dataclass(frozen=True)
class ExtractedPage:
    page_number: int
    char_count: int
    text: str
    image_rel_path: Optional[str] = None

@dataclass(frozen=True)
class ExtractionResult:
    source_path: Path
    staged_markdown_path: Path
    total_pages: int
    digital_pages: int
    scanned_pages: int
    attachments: list[Path]

def extract_media(
    source_path: Union[str, Path],
    out_dir: Optional[Union[str, Path]] = None,
    char_threshold: int = 200,
    technical_pdf: bool = False,
) -> ExtractionResult:
    """Execute prioritized zero-token extraction ladder producing Staged Markdown."""
    ...
```

### Seam 2: Vault Note Staging Interface (`plugins/vault/scripts/vault_staging.py`)

```python
@dataclass(frozen=True)
class StagedVaultNote:
    target_path: Path
    title: str
    source_file: str
    indexed: bool

def stage_note_in_vault(
    source_path: Union[str, Path],
    vault_root: Optional[Union[str, Path]] = None,
    output_dir: Optional[Union[str, Path]] = None,
    auto_index: bool = True,
) -> StagedVaultNote:
    """Delegate extraction to plugins/ingest, then construct and index staged VaultNote."""
    ...
```

## 4. Implementation Details

- **Delete `vault_ingest.py`**: The 375-line orphaned CLI engine is deleted. Its dual-pass logic (`pdftoppm` rasterization for pages below character threshold) is integrated cleanly into `plugins/ingest/scripts/extract_media.py`.
- **Simplify `ingest_adapter.py`**: The class-based `BaseIngestAdapter` and `IngestPipeline` registry are deleted and replaced by the single function `stage_note_in_vault()` in `vault_staging.py`.
- **`vault_cli.py ingest`**: Updated to call `stage_note_in_vault()`. Retains exact existing CLI arguments and terminal output lines.

## 5. Verification Plan

- **Extraction Ladder Verification**:
  ```bash
  python3 plugins/ingest/scripts/tests/test_extract_media.py
  ```
  Assert that digital PDFs extract text, visual pages generate rasterized images, and unsupported formats fail closed.
- **Vault Note Staging Verification**:
  ```bash
  python3 -m unittest plugins/vault/scripts/tests/test_vault_engine.py
  bin/check-vault
  ```
- **CLI Invariant Check**:
  ```bash
  python3 plugins/vault/scripts/vault_cli.py ingest sample.pdf --vault /path/to/test-vault --json
  ```
  Assert exit code 0 and verify note created in `00_Inbox/staging/sample.staged.md`.
