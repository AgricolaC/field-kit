---
question: "What mechanisms, algorithms, architectures, or protocols from codex-obsidian, knowledge-manager, DeepPaperNote, and silica-core are worth cannibalizing into field-kit's vault plugin, and what must be rejected?"
date: 2026-09-29
verdict: "Cannibalize silica-core's zero-dependency BM25 engine (lexical search with coverage/terms_absent) and fast-path regex link filter into vault runtime; cannibalize DeepPaperNote's stdlib Zotero local API/storage resolver into vault ingest; cannibalize knowledge-manager's pre-mutation git snapshot tags and conflict marker linting; REJECT codex-obsidian as a runtime replacement, keeping only its official CLI reference and macOS IPC environment sanitizer."
evidence-floor: "A"
---

# Investigation: Cannibalization Candidates for field-kit Vault

## Verdict

Out of the four reference repositories investigated (`greg-asher/codex-obsidian`, `treylom/knowledge-manager`, `917Dhj/DeepPaperNote`, and `kiycoh/silica-core`), two yield immediate, high-value algorithmic kernels that comply with ADR-0001 (ruthless de-frameworking, zero external dependencies) and ADR-0013 (vault runtime boundary):

1. **`silica-core` (Primary Harvest)**: Provides a pure-Python, zero-dependency in-memory BM25 lexical search engine with negative-signal metrics (`terms_absent`, `coverage`), accented text folding, and soft-hyphen repair, alongside an AST fast-path regex scan that skips parsing on link-free files (measured 58% speedup). This directly closes the lexical retrieval gap in `vault:vault-search` (currently dense-only via FastEmbed) and optimizes `note_adapter.py`.
2. **`DeepPaperNote` (Secondary Harvest)**: Provides a stdlib-only local Zotero API and attachment resolver (`_zotero_local.py` and `locate_zotero_attachment.py`) that queries `http://127.0.0.1:23119/api` and `~/Zotero/storage/` offline without API keys. This equips `vault_cli.py ingest` and academic pursuit skills (`vault:pursuit-onboard`, `vault:ingest-deep`) with seamless Zotero resolution.
3. **`knowledge-manager` (Tertiary Harvest)**: Provides operational safety patterns rather than code: automatic git snapshot tags (`vault-pre-mutation-<timestamp>`) before batch mutations and merge conflict marker detection (`<<<<<<< `) in `lint.py`.
4. **`codex-obsidian` (Reference Only)**: Exclusively wraps the new official desktop `obsidian` CLI. It is rejected as a runtime foundation because field-kit's vault scripts must remain headless and standalone per ADR-0010/ADR-0013, but its macOS Electron IPC environment sanitizer (`unset __CFBundleIdentifier ...`) and CLI command playbook are valuable operational references.

---

## Load-Bearing Claims

| Claim | Grade | Source |
|---|---|---|
| 1. `silica-core`'s BM25 lexical engine (`lexical.py`) is stdlib-only and provides negative-signal metrics (`coverage`, `terms_absent`) absent in field-kit's vector-only search. | A | [`.scratch/vendor/silica-core/silica_core/kernel/recall/lexical.py#L24-L120`](file:///Users/berkcalisir/dev/field-kit/.scratch/vendor/silica-core/silica_core/kernel/recall/lexical.py#L24-L120) |
| 2. `silica-core`'s `_LINK_MARKER_RE` fast path and non-MD extension filter (`ast.py`) accelerate link scanning and prevent attachment false positives. | A | [`.scratch/vendor/silica-core/silica_core/kernel/link/ast.py#L20-L95`](file:///Users/berkcalisir/dev/field-kit/.scratch/vendor/silica-core/silica_core/kernel/link/ast.py#L20-L95) |
| 3. `DeepPaperNote`'s Zotero integration (`_zotero_local.py`, `locate_zotero_attachment.py`) is 100% Python stdlib and resolves local Zotero PDFs without cloud credentials. | A | [`.scratch/vendor/DeepPaperNote/skills/deeppapernote/scripts/_zotero_local.py#L1-L45`](file:///Users/berkcalisir/dev/field-kit/.scratch/vendor/DeepPaperNote/skills/deeppapernote/scripts/_zotero_local.py#L1-L45) |
| 4. Replacing field-kit's vault runtime with `codex-obsidian`'s official desktop CLI would violate ADR-0010 and ADR-0013 standalone headless guarantees. | A | [field-kit `docs/adr/0013-vault-runtime-boundary.md#L37-L45`](file:///Users/berkcalisir/dev/field-kit/docs/adr/0013-vault-runtime-boundary.md#L37-L45) |
| 5. `knowledge-manager`'s pre-mutation git snapshot tags protect vault state against batch corruption during multi-file restructuring. | B | [`.scratch/vendor/knowledge-manager/skills/km-archive-reorganization.md#L10-L65`](file:///Users/berkcalisir/dev/field-kit/.scratch/vendor/knowledge-manager/skills/km-archive-reorganization.md#L10-L65) |

---

## Detailed Evidence & Anatomization

### 1. `silica-core` (`kiycoh/silica-core`)

#### Evidence: Pure Stdlib BM25 with Negative Signals
- **Source**: `.scratch/vendor/silica-core/silica_core/kernel/recall/lexical.py` (Commit `506e42a`, read 2026-09-29)
- **Verbatim**:
  ```python
  # SPDX-License-Identifier: MIT
  # Copyright (C) 2026 Alessandro Carosia
  _BM25_K1 = 1.5
  _BM25_B = 0.75
  
  # Function words only, the size of NLTK's lists (179 English, ~150 Italian):
  # articles, pronouns, prepositions, conjunctions, auxiliaries, a few adverbs...
  STOPWORDS = frozenset("""...""".split())
  
  def _fold(word: str) -> str:
      """Drop combining marks: `références` and `references` become one term."""
      return "".join(c for c in unicodedata.normalize("NFD", word)
                     if not unicodedata.combining(c))
  ```
- **Analysis**:
  - Field-kit's `semantic_engine.py` currently relies strictly on dense vector embeddings (`BAAI/bge-small-en-v1.5` via FastEmbed ONNX) stored in SQLite-vec.
  - Dense vector retrieval suffers from two critical failure modes:
    1. It cannot reliably locate exact code symbols, API method names, or unique identifiers that lack semantic word associations.
    2. It always returns top-$k$ nearest neighbors with arbitrary similarity scores, even when the query terms are completely absent from the vault.
  - `silica-core` implements an in-memory postings list BM25 engine with:
    - `coverage`: the fraction of the query's total IDF mass that matched terms account for.
    - `terms_absent`: explicit list of query tokens that exist nowhere in the vault.
    - Bilingual stopword curation (English + Italian) that avoids dropping domain-critical terms like `state` or `system`.
    - Soft-break handling (`\ufffe` line-break hyphen artifacts from PDF text layers).
  - This module is pure Python standard library (`math`, `re`, `unicodedata`, `threading`), requiring zero third-party dependencies, making it an ideal candidate to graft into `plugins/vault/scripts/lexical_engine.py` or hybridize within `semantic_engine.py`.

#### Evidence: Link Extraction Fast-Path & Attachment Filter
- **Source**: `.scratch/vendor/silica-core/silica_core/kernel/link/ast.py`
- **Verbatim**:
  ```python
  NON_MD_EXTENSIONS = (
      '.png', '.jpg', '.jpeg', '.pdf', '.webp', '.svg', '.gif', '.bmp',
      '.tif', '.tiff', '.avif', '.mp4', '.mov', '.avi', '.mkv',
      '.zip', '.html', '.css', '.ipynb', '.csv', '.tsv', '.parquet',
  )
  _LINK_MARKER_RE = re.compile(
      r"\[\["
      r"|ADR-\d{4}\b"
      r"|\]\((?!https?://|mailto:)"
      r"|\[[^\]\n]*\]:"
      r"|\\\["
      r"|&(?:#0*91|#[xX]0*5[bB]|lbrack|lsqb);"
      r"|<[A-Za-z][A-Za-z0-9+.\-]{1,31}:(?<!<http:)(?<!<https:)(?<!<mailto:)"
  )
  ```
- **Analysis**:
  - Field-kit's `note_adapter.py:extract_wikilinks` runs line-by-line regex over every document. In large vaults, notes without links still undergo regex line scanning.
  - `_LINK_MARKER_RE` checks the full string once; if false, it immediately exits without parsing. In benchmarks cited in `silica-core`, this dropped 58% of link extraction wall-clock time.
  - Furthermore, `NON_MD_EXTENSIONS` ensures non-markdown attachments are classified as file assets rather than phantom unresolved markdown notes.

---

### 2. `DeepPaperNote` (`917Dhj/DeepPaperNote`)

#### Evidence: Zero-Dependency Local Zotero Attachment Resolver
- **Source**: `.scratch/vendor/DeepPaperNote/skills/deeppapernote/scripts/_zotero_local.py` & `locate_zotero_attachment.py` (Commit `2c6a012`, read 2026-09-29)
- **Verbatim**:
  ```python
  ZOTERO_LOCAL_BASE_URL = "http://127.0.0.1:23119/api"
  ZOTERO_API_VERSION = "3"
  DEFAULT_STORAGE_ROOTS = [
      "~/Zotero/storage",
      "~/Library/Application Support/Zotero/storage",
  ]
  ```
- **Analysis**:
  - Academic pursuits in field-kit (`vault:pursuit-onboard`, `vault:pursuit-decompose`, `vault:ingest-deep`) frequently reference literature stored in the operator's local Zotero library.
  - Currently, ingesting a paper requires the user to manually locate the PDF on disk or supply a public arXiv/web URL.
  - `_zotero_local.py` communicates directly with the Zotero desktop client running on `localhost:23119` using standard `urllib.request`. `locate_zotero_attachment.py` scans standard macOS/Linux Zotero storage directories to map attachment keys directly to local PDF paths.
  - Adapting this into a compact, stdlib helper (`plugins/vault/scripts/zotero_adapter.py`) would allow `vault_cli.py ingest` to accept `zotero://` links or search local Zotero collections directly.

#### Evidence: "Preview and Wait" Concept Extraction Protocol
- **Source**: `.scratch/vendor/DeepPaperNote/skills/paper-glossary/SKILL.md`
- **Verbatim**:
  ```markdown
  ## Preview And Wait (Default)
  1. Run deterministic proposal from the effective body.
  2. Present every retained term from that reviewed artifact as a numbered Markdown list...
  3. State: No glossary notes or article Markdown have been written before selection. End the response and wait.
  ```
- **Analysis**:
  - Aligns with field-kit's cardinal rule: **"Propose before you mutate."**
  - Adapting this protocol into `vault:ahrens-smart-notes` ensures newly identified terminology is presented as an interactive candidate shortlist before permanent notes are generated in `20_Concepts/`.

---

### 3. `knowledge-manager` (`treylom/knowledge-manager`)

#### Evidence: Git Snapshot Rollback Tag Before Bulk Mutations
- **Source**: `.scratch/vendor/knowledge-manager/skills/km-archive-reorganization.md`
- **Analysis**:
  - Before applying multi-note refactorings or automated fixes, `km` generates a pre-mutation git tag: `km-reform-pre-<timestamp>`, stashes dirty changes, and provides a one-line deterministic rollback command (`git reset --hard km-reform-pre-<timestamp>`).
  - This pattern eliminates anxiety during destructive or batch vault operations.
  - Recommendation: Implement `create_pre_mutation_snapshot(vault_path)` in `vault_cli.py` before executing `vault_cli.py lint --fix`.

#### Evidence: Merge Conflict Marker Audit
- **Source**: `.scratch/vendor/knowledge-manager/skills/km-archive-reorganization.md`
- **Analysis**:
  - Scans for unresolved git merge conflicts (`<<<<<<< `) inside vault markdown notes.
  - Adding this as an issue type to `plugins/vault/scripts/lint.py` (`merge_conflict_marker`) will alert the user immediately during `vault_cli.py lint` if sync tools (e.g. Obsidian Sync or Git) produced unmerged conflict blocks.

---

### 4. `codex-obsidian` (`greg-asher/codex-obsidian`)

#### Evidence: Obsidian Desktop CLI & macOS Sandbox IPC Hazard
- **Source**: `.scratch/vendor/codex-obsidian/skills/obsidian-official-cli/SKILL.md`
- **Verbatim**:
  ```bash
  script -q /dev/null /usr/local/bin/zsh -ilc 'unset __CFBundleIdentifier LaunchInstanceID XPC_SERVICE_NAME CODEX_CI CODEX_SANDBOX CODEX_SHELL; export TERM=xterm-256color; obsidian ...'
  ```
- **Analysis**:
  - Obsidian Desktop v1.12.4+ / v1.13+ introduced an official desktop CLI (`obsidian ...`).
  - When invoked from within macOS Electron/desktop IDEs (Antigravity, Cursor, Codex), child processes inherit AppKit bundle identifiers and XPC service variables that cause immediate IPC registration crashes when communicating with the running Obsidian app.
  - The `script -q /dev/null ... unset` wrapper completely resolves this crash.
  - **Rejection of CLI as core runtime**:
    - Per ADR-0010 and ADR-0013, field-kit's vault scripts must remain self-contained and runnable in CI (`bin/check-vault`) or on headless machines without Obsidian installed.
    - However, having this launcher wrapper and command reference available in `plugins/vault/references/obsidian-cli.md` enables optional GUI controls (e.g. `workspace:load`, `open note in new tab`, triggering Obsidian sync) without polluting the core Python runtime.

---

## What Must Be Explicitly Rejected

1. **Wholesale replacement of `plugins/vault/scripts/` with `obsidian` CLI (`codex-obsidian`)**:
   - **Reason**: Breaks headless CI (`bin/check-vault`), breaks standalone vault portability (ADR-0010, ADR-0013), and requires Obsidian Desktop to be open.
2. **GraphRAG / Tofugraph (`knowledge-manager`)**:
   - **Reason**: Requires Docker, external binaries, and heavy configuration. Violates ADR-0001 (zero ambient maintenance tax, no external daemons).
3. **PyMuPDF / fitz dependency (`DeepPaperNote`)**:
   - **Reason**: AGPL licensing risks and heavy C-extensions. Field-kit already uses local system utilities (`pdftotext`, `pandoc`) or pure Python.
4. **Sidecar files (`.deeppapernote.json` across vault directories)**:
   - **Reason**: Violates the Vault Contract ("Keep the machine seam clean"). Machine metadata belongs strictly in `.understory/`.

---

## Cannibalization Action Plan

```mermaid
flowchart TD
    subgraph S1["silica-core"]
        BM25["In-Memory BM25 Engine\n(coverage, terms_absent)"]
        LinkFastPath["_LINK_MARKER_RE\n& NON_MD_EXTENSIONS"]
    end

    subgraph S2["DeepPaperNote"]
        ZoteroLocal["_zotero_local.py\n(Stdlib HTTP to 127.0.0.1:23119)"]
        ZoteroStorage["locate_zotero_attachment.py\n(Local PDF resolver)"]
    end

    subgraph S3["knowledge-manager"]
        GitTag["Pre-Mutation Git Tag\n(Snapshot Rollback)"]
        ConflictLint["Merge Conflict Marker\nDetection"]
    end

    subgraph FK["field-kit Vault Plugin"]
        LE["plugins/vault/scripts/lexical_engine.py\n(Hybrid BM25 + Dense Search)"]
        NA["plugins/vault/scripts/note_adapter.py\n(Fast-path link extraction)"]
        ZA["plugins/vault/scripts/zotero_adapter.py\n(Zotero Local Attachment Bridge)"]
        LINT["plugins/vault/scripts/lint.py\n(Conflict markers + Pre-fix Git tag)"]
    end

    BM25 --> LE
    LinkFastPath --> NA
    ZoteroLocal --> ZA
    ZoteroStorage --> ZA
    GitTag --> LINT
    ConflictLint --> LINT
```

### Proposed Phased Implementation

1. **Phase 1: Zero-Dependency BM25 Lexical Engine**
   - Extract and de-framework `silica_core/kernel/recall/lexical.py` into `plugins/vault/scripts/lexical_engine.py`.
   - Expose lexical search with `coverage` and `terms_absent` via `vault_cli.py search --lexical` and hybridize in `semantic_engine.py`.
   - Add comprehensive tests in `plugins/vault/scripts/tests/test_lexical_engine.py`.

2. **Phase 2: Link Extraction Fast-Path Optimization**
   - Graft `_LINK_MARKER_RE` and `NON_MD_EXTENSIONS` into `plugins/vault/scripts/note_adapter.py`.
   - Verify zero regressions across `bin/check-vault` and `bin/sync-vault-scripts --check`.

3. **Phase 3: Local Zotero Ingest Adapter**
   - Extract and de-framework `_zotero_local.py` and `locate_zotero_attachment.py` into `plugins/vault/scripts/zotero_adapter.py`.
   - Wire into `plugins/vault/scripts/vault_staging.py` so `vault_cli.py ingest zotero://...` resolves the local PDF automatically.

4. **Phase 4: Safety & Conflict Guards in Lint**
   - Add merge conflict marker scanning (`<<<<<<< `) to `plugins/vault/scripts/lint.py`.
   - Add automated git snapshot tag creation prior to executing `lint --fix`.
