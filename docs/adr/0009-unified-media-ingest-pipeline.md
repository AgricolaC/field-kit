# 0009 — Unified Media Ingest Pipeline & Obsidian Staging Seam

**Status:** Accepted

## Context

ADR-0002 established `plugins/ingest` as the dedicated home for mechanical, zero-token media extraction, explicitly rejecting the expansion of `plugins/vault` to avoid conflating Obsidian vault mechanics with general knowledge extraction. Despite this decision, `plugins/vault/scripts/` retained two overlapping ingestion scripts:
1. `vault_ingest.py` (375 lines): A standalone CLI engine with custom poppler (`pdftotext` / `pdftoppm`) dual-pass rasterization.
2. `ingest_adapter.py` (357 lines): A hypothetical polymorphic adapter hierarchy (`BaseIngestAdapter`, `PdfIngestAdapter`, `TextIngestAdapter`, `MediaTranscriptAdapter`) wrapped in an `IngestPipeline` registry with a hardcoded singleton list.

This created competing PDF parsers across plugins, orphaned ~375 lines of code in `vault_ingest.py` that no automated workflow invoked, and violated ADR-0002.

## Decision Drivers

- Enforce ADR-0002: format extraction (PDFs, media, docs) belongs exclusively in `plugins/ingest`.
- Elegant adaptation: adapt Obsidian-specific ingestion needs (zero-token dual-pass rasterization, page image anchors, and `.staged.md` frontmatter conventions) into the central ingest plugin without breaking Obsidian workflows.
- High locality in `plugins/vault`: vault scripts should focus purely on note creation, inbox placement (`00_Inbox/staging`), wikilink attachment, and vector indexing.
- Delete orphaned CLI engines and eliminate hypothetical polymorphic registries.

## Considered Options

| Option | Pros | Cons |
|---|---|---|
| **Option A (Adapt dual-pass into `plugins/ingest` + clean vault note consumer)** | Zero duplicate parsers; restores ADR-0002 integrity; retires 375-line orphaned CLI; centralizes all media extraction tools. | Requires updating `extract_media.py` to support dual-pass rasterization output. |
| **Option B (Leave `vault_ingest.py` inside vault)** | No changes needed to `plugins/ingest`. | Directly violates ADR-0002; preserves competing format parsers and dead CLI code. |
| **Option C (Move all Obsidian staging into `plugins/ingest`)** | Single plugin handles everything. | Conflates Obsidian vault conventions (wikilinks, inbox folders) with general agent ingestion. |

## Decision

**Chosen: Option A** — Adapt zero-token dual-pass PDF rasterization and asset staging directly into `plugins/ingest/scripts/extract_media.py`. Retire `vault_ingest.py` and the hypothetical `IngestPipeline` registry in `ingest_adapter.py`. `plugins/vault/scripts/` retains a single deep note-staging seam (`vault_staging.py`) that delegates mechanical extraction to `plugins/ingest` and applies Obsidian-specific frontmatter, page attachment links, and vector indexing.

## Consequences

**Positive:**
- Locality: all format parsers (`poppler`, `pandoc`, `whisper.cpp`, `yt-dlp`, `docling`) reside in `plugins/ingest`.
- Clean seam: `plugins/vault` consumes staged Markdown and emits Obsidian notes without knowing how formats are parsed.
- Deletes ~400 lines of redundant and orphaned code across `vault_ingest.py` and `ingest_adapter.py`.
- Re-aligns codebase architecture with ADR-0002.

**Negative:**
- `extract_media.py` expands to absorb dual-pass threshold rasterization for scanned/diagram pages.

**Neutral:**
- The resulting `.staged.md` note structure and `vault_cli.py ingest` command line contract remain unchanged.
