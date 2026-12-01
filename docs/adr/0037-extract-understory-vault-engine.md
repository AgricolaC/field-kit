# 0037: Extract Vault Engine into Standalone `understory` Repository

**Status:** accepted (2026-12-01; supersedes [ADR-0031](0031-vault-engine-sub-project-in-place.md))

field-kit will extract the Obsidian vault engine (`plugins/vault/scripts/`, `plugins/vault/template/`, `plugins/vault/pyproject.toml`, `bin/check-vault`, `bin/sync-vault-scripts`, `bin/fk-today`, and `bin/fk-debrief`) into a standalone installable Python repository at `~/dev/understory`. `field-kit/plugins/vault/` stays as a thin skill-and-hook adapter (the 4 vault hubs, fail-open `SessionStart` hooks, and `.mcp.json` invoking `understory-mcp`).

## Considered Options

- **Keep [ADR-0031](0031-vault-engine-sub-project-in-place.md) in place:** Rejected because the engine has grown from 28k LOC to ~82k LOC (478 files, 83 test suites, Telegram Pulse daemon, biometrics ingestion, GRE engine, HTTP study UI, ONNX vector search), dominating field-kit's CI, dependencies, and repo identity despite zero imports from field-kit core.
- **Move engine source directly into the Obsidian Vault (`.understory/`):** Rejected to keep software engineering history, CI, and packaging separate from personal notes.

## Consequences

- `~/dev/understory` is installed locally via `uv tool install -e ~/dev/understory`, exposing `understory`, `understory-mcp`, and `understory-sync` on `~/.local/bin` (`PATH`).
- `field-kit` drops the heavy Python ML test stack (`fastembed`, `numpy`, `networkx`, `sympy`, `pygments`) from `.github/workflows/verify.yml`.
- Vault projection (`<vault>/.understory/scripts`) remains intact and is now owned by `understory-sync`; `plugins/vault/hooks/vault-sync-check.sh` delegates fail-open to `understory-sync --check`.
- Migrating `mcp_server.py` from raw JSON-RPC to the official Python `mcp` SDK is deferred to `understory`'s own backlog.
- **Kill criterion:** If split-repo maintenance causes `>= 2` broken vault/MCP sync incidents within 30 days, or `understory-mcp` fails clean startup in Claude Code or Antigravity via `uv tool install -e`, collapse back to an isolated editable package (`packages/understory/`) inside `field-kit`.
