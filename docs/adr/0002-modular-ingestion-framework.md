# 0002 — Modular Ingestion Framework

**Status:** Accepted

## Context

Multiple skills across `field-kit` (`vault:ingest-deep`, `vault:media-transcript`, `book-to-skill`) deal with converting raw media (PDFs, EPUB, DOCX, video, audio) into agent-usable knowledge. Without a unified pipeline, each skill attempts to vendor its own format parsers, creating code bloat, competing dependencies, and inconsistent intermediate formats.

## Decision Drivers

- Decouple format extraction (mechanical, zero-token) from knowledge synthesis (semantic, agent-guided).
- Reusable pipeline across Obsidian vault notes, agent skills, and architecture specs.
- Local-first, zero-API spend extraction using proven system tools.

## Considered Options

| Option | Pros | Cons |
|---|---|---|
| **Option A (Dedicated plugin: `plugins/ingest`)** | Clean domain boundaries; separates raw media extraction from specific downstream tools. | Introduces a new plugin to maintain. |
| **Option B (Expand `plugins/vault`)** | Reuses existing `vault_cli.py` infrastructure. | Conflates Obsidian vault mechanics with general skill/spec extraction. |
| **Option C (Ad-hoc extraction per skill)** | No central coordination needed. | Massive duplication of parser libraries and inconsistent output formats. |

## Decision

**Chosen: Option A** — Create a dedicated `plugins/ingest` plugin. It implements a two-phase architecture:
1. **Mechanical Extraction**: A CLI extraction ladder using system tools (`pandoc`, `pdftotext`, `yt-dlp`, `whisper.cpp`) producing Staged Markdown with semantic blocks in `.scratch/ingest/<stem>/`.
2. **Semantic Transformation**: Specialized transform skills (e.g. `book-to-skill`, `vault:ingest-deep`) that read the staged Markdown and synthesize target deliverables.

`book-to-skill` operates as a two-stage interactive transformer: Stage 1 extracts frameworks, principles, and anti-patterns for review; Stage 2 generates the modular skill.

## Consequences

**Positive:**
- Zero parser bloat inside individual skills.
- Standardized intermediate Markdown enables inspection, progressive disclosure, and modular transformers.

**Negative:**
- Requires system tools (`pandoc`, `poppler`, etc.) installed on host for specific non-text formats.
