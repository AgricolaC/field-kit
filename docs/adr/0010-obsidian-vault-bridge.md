# 0010 — Obsidian Vault Bridge & Hybrid Runtime

**Status:** Accepted

## Context

Field-kit contains a comprehensive `vault` plugin (`plugins/vault`) with 15 specialized skills, semantic search, conflict detection, and graph analysis engines. However, the operational connection between `field-kit` and the user's primary Obsidian Vault (`/Users/berkcalisir/Documents/Obsidian Vault`) suffers from four critical seams:
1. **Stale Plugin Cache**: Claude Code in the vault workspace resolves `vault@field-kit` from `~/.claude/plugins/cache/field-kit/vault/1.0.0` (Aug 25 snapshot), missing `SessionStart` pursuit hooks, `vault_root.py`, and recent skills.
2. **Dual-Maintenance & Drift**: `plugins/vault/scripts/` is the intended SSOT, but `.understory/scripts/` is manually synchronized (only 13 files asserted by `test_understory_sync.py`), leaving out-of-sync copies such as `90_Meta/scripts/vault_ingest.py`. No automated CLI command exists to sync or audit parity.
3. **High Cold-Start Overhead**: Every semantic search (`vault:vault-search`) and lint check executes via cold subprocesses (`python3 vault_cli.py`), reloading FastEmbed ONNX models and SQLite connections from disk.
4. **Uni-directional Isolation**: Vault skills operate only when an agent is running inside the vault directory. Other engineering projects (e.g. web, mobile, rigor) cannot query vault concepts or principles.

## Decision Drivers

- Zero-latency development feedback: changes made in `dev/field-kit/plugins/vault` must immediately reflect in vault agent sessions without caching or manual reinstall.
- Deterministic SSOT projection: field-kit is the authoritative source for scripts and migrations; sync to `.understory/scripts/` must be idempotent, hash-verified, and 1-command executable.
- Sub-20ms query latency: resident in-memory model and SQLite connection for interactive search while preserving standalone CLI for headless batch runs.
- Bidirectional knowledge substrate: any field-kit session across repositories can resolve and query canonical vault concepts (`20_Concepts/`) and distilled principles (`.understory/principles.sqlite`).

## Considered Options

| Option | Pros | Cons |
|---|---|---|
| **Option A (Full Direct Dev Seam + SSOT Sync + Hybrid MCP)** | Instant live feedback; 0% script drift; <20ms semantic queries; cross-repo concept querying; preserves offline standalone vault durability. | Requires maintaining a lightweight stdio MCP daemon. |
| **Option B (Status Quo + Manual Sync Scripts)** | No new architecture; relies entirely on CLI subprocesses. | High query latency; frequent cache drift; scripts drift silently across folders. |
| **Option C (Hard Symlinking Vault to Field-Kit Root)** | Zero file duplication. | Breaks vault's self-contained standalone portability if opened on another machine without field-kit. |

## Decision

**Chosen: Option A** — 
1. **Direct Dev Linking**: Point `~/.claude/plugins/installed_plugins.json` for the vault workspace directly to `dev/field-kit/plugins/vault`.
2. **Authoritative SSOT Projection Engine**: Implement `bin/sync-vault-scripts` to project canonical runtime scripts and migrations from `plugins/vault/scripts/` into `.understory/scripts/`, retiring outdated files (e.g., in `90_Meta/scripts/`).
3. **Hybrid Runtime Daemon**: Build a zero-dependency Python stdlib JSON-RPC stdio MCP server (`plugins/vault/scripts/mcp_server.py`) exposing `vault_search`, `vault_get_concept`, and `vault_query_principles`, while maintaining `vault_cli.py` for headless batch operations.
4. **Bidirectional Knowledge Seam**: Standardize `vault_root.py` to allow cross-repo discovery via `OBSIDIAN_VAULT_PATH` or `~/Documents/Obsidian Vault`.

## Consequences

**Positive:**
- Zero cache drift between field-kit skills and vault execution.
- Automated single-command synchronization (`bin/sync-vault-scripts --write`) with strict CI verification (`test_understory_sync.py`).
- Sub-20ms semantic search and concept lookup via resident MCP server.
- Seamless retrieval of architecture principles and concepts across all field-kit projects.

**Negative:**
- MCP server adds an active daemon process during editor sessions.

**Neutral:**
- Standalone CLI commands (`python3 90_Meta/scripts/agent_grill.py`, `python3 .understory/scripts/lint.py`) remain 100% functional and backward-compatible.
