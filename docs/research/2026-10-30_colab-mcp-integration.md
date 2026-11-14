# Colab MCP Integration Receipt

Date: 2026-10-30

## Distribution and Architecture

- **Upstream Source**: [googlecolab/colab-mcp](https://github.com/googlecolab/colab-mcp) (Apache-2.0).
- **Package Details**: Version `1.0.1` (`FastMCP 2.14.5`, `mcp[cli]>=1.20.0`, requires Python `>=3.13`).
- **Local Runtime**: Managed via `/opt/homebrew/bin/uvx` (`uv 0.12.10`, running with Python `3.14.7` on macOS Apple Silicon).
- **Mechanism**:
  - The server runs as a local stdio process spawned by the client harness.
  - It exposes a bootstrap tool: `open_colab_browser_connection`.
  - When invoked, the server starts an authenticated loopback WebSocket server (allowed origins: `https://colab.research.google.com` and `https://colab.google.com`) and opens or attaches to the Colab tab in the user's browser.
  - Once attached, it issues `notifications/tools/list_changed` to dynamically expose notebook cell manipulation, inspection, and code execution tools.

## Harness Configuration

Added stdio server entries to all three active environments using `/opt/homebrew/bin/uvx git+https://github.com/googlecolab/colab-mcp`:

1. **Antigravity (`agy`) & Gemini CLI**:
   - Registered in `~/.gemini/config/mcp_config.json` under `mcpServers.colab-mcp`:
     ```json
     "colab-mcp": {
       "command": "/opt/homebrew/bin/uvx",
       "args": [
         "git+https://github.com/googlecolab/colab-mcp"
       ],
       "timeout": 30000
     }
     ```
   - `~/.gemini/antigravity/mcp_config.json` is a symlink to `~/.gemini/config/mcp_config.json`, inheriting the configuration.
   - Populated Antigravity's lazy tool schema registry at `~/.gemini/antigravity/mcp/colab-mcp/` with `open_colab_browser_connection.json` and `instructions.md`.

2. **Claude Code**:
   - Added global server entry in `~/.claude.json` under `mcpServers.colab-mcp`:
     ```json
     "colab-mcp": {
       "type": "stdio",
       "command": "/opt/homebrew/bin/uvx",
       "args": [
         "git+https://github.com/googlecolab/colab-mcp"
       ],
       "env": {}
     }
     ```
   - Added `colab-mcp` to `enabled_hints` in `bin/claude-profile` under `PROFILES["dev"]`.
   - Added project-level fallback in `field-kit/.mcp.json`.

3. **Codex**:
   - Configured in `~/.codex/config.toml`:
     ```toml
     [mcp_servers.colab-mcp]
     command = "/opt/homebrew/bin/uvx"
     args = ["git+https://github.com/googlecolab/colab-mcp"]
     startup_timeout_sec = 30
     ```
   - Verified that `plugins/core/scripts/lib/codex_install.py` (`bin/setup-codex`) preserves `[mcp_servers.colab-mcp]` without collision or drift.

## Backups

Backups of all configurations prior to modification were archived at:
- `~/.local/share/colab-mcp/backups/20261030-221421/`
  - `claude.json`
  - `codex_config.toml`
  - `gemini_mcp_config.json`
  - `field_kit_mcp.json`
  - `claude-profile`

## Verification

1. **Protocol Handshake**:
   - Executed JSON-RPC initialize request (`protocolVersion: 2024-11-05`) against `/opt/homebrew/bin/uvx git+https://github.com/googlecolab/colab-mcp`.
   - Received valid server response: `ColabMCP` version `2.14.5` with `tools.listChanged = true`.
   - Executed `tools/list` query: returned `open_colab_browser_connection`.

2. **Claude Code Verification**:
   - Ran `claude mcp list`:
     ```text
     colab-mcp: /opt/homebrew/bin/uvx git+https://github.com/googlecolab/colab-mcp - ✔ Connected
     ```

3. **Codex Verification**:
   - TOML parsing validated with `tomllib`.
   - `bin/setup-codex` dry run confirmed 0 planned changes or conflicts against `colab-mcp`.

4. **Antigravity Verification**:
   - Validated JSON structure of `~/.gemini/config/mcp_config.json` and its symlink `~/.gemini/antigravity/mcp_config.json`.
   - Verified schema registration in `~/.gemini/antigravity/mcp/colab-mcp/`.

5. **Field-Kit Core Suite**:
   - `bin/check-manifests`: 17 plugins resolve cleanly.
   - `bin/check-agent-rules`: 3 instruction files verified clean.
   - `bin/check-core`: 192 tests pass.

## Rollback Procedure

- **Antigravity**: Remove `colab-mcp` from `mcpServers` in `~/.gemini/config/mcp_config.json` and remove directory `~/.gemini/antigravity/mcp/colab-mcp/`.
- **Claude Code**: Remove `colab-mcp` from `mcpServers` in `~/.claude.json` and `.mcp.json`, and remove `"colab-mcp"` from `bin/claude-profile`.
- **Codex**: Remove `[mcp_servers.colab-mcp]` from `~/.codex/config.toml`.
- Alternatively, restore files from `~/.local/share/colab-mcp/backups/20261030-221421/`.
