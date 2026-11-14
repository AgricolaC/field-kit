# Blender Lab MCP setup receipt

Date: 2026-10-25

## Distribution and installation

- First-party source: [Blender Lab MCP](https://www.blender.org/lab/mcp-server/), canonical repository `https://projects.blender.org/lab/blender_mcp`.
- Installed release: server and extension `v1.0.3`; extension manifest requires Blender `5.1.0+`. Local Blender is `5.4.0 Alpha`, build `93eeecf73c12` (2026-10-23).
- The official release API identified `mcp-1.0.3.zip` and `blender-1.0.3.mcpb`. The extension ZIP was inspected and installed with Blender's supported extension CLI into the `user_default` repository. The standalone MCP source was inspected at tag `v1.0.3`; no third-party implementation was used.
- Versioned installation directory: `~/.local/share/blender-lab/blender_mcp/1.0.3/`.
  - Server project and virtual environment: `~/.local/share/blender-lab/blender_mcp/1.0.3/source/blender_mcp/mcp/`.
  - Downloaded official extension package: `~/.local/share/blender-lab/blender_mcp/1.0.3/mcp-1.0.3.zip`.
  - Official source archive: `~/.local/share/blender-lab/blender_mcp/1.0.3/source-v1.0.3.zip`.
  - SHA-256 values are recorded in `~/.local/share/blender-lab/blender_mcp/1.0.3/SHA256SUMS`.
- Blender reports `mcp [installed]` in `user_default`; extension module `bl_ext.user_default.mcp` is enabled in saved preferences. Its default bridge host is `localhost` (IPv4 loopback) and port `9876`.

## Harness configuration

Added local stdio server entries to the existing Codex, Claude Code, and Gemini MCP configs. Each launches:

```text
/opt/homebrew/bin/uv --directory /Users/berkcalisir/.local/share/blender-lab/blender_mcp/1.0.3/source/blender_mcp/mcp run blender-mcp
```

- Codex: `~/.codex/config.toml`, table `[mcp_servers.blender]`.
- Claude Code: `~/.claude.json`, entry `mcpServers.blender`.
- Gemini/Antigravity: `~/.gemini/config/mcp_config.json`, entry `mcpServers.blender`. `~/.gemini/antigravity/mcp_config.json` is a symlink to that same file, so it was edited once.
- Existing unrelated MCP entries were retained. Backups of all three configs and Blender's existing user preferences are in `~/.local/share/blender-lab/backups/20261025-185719/` (permissions restricted; contents not copied into this repository).

## Verification

- `claude mcp list` reports `blender ... Connected`.
- A standalone MCP client initialized the server (`protocolVersion=2025-11-25`), received all 26 tools via `tools/list`, and called `get_objects_summary` plus a read-only Python probe. The isolated Blender process returned `5.4.0 Alpha`, startup scene `Scene`, and the default `Camera`, `Cube`, and `Light`.
- A separate disposable background Blender process bound only to `127.0.0.1:9876`. Through MCP, it created `MCP_Smoke_Cube`, saved `/var/folders/kk/clxttl7j5wvbs_fcnydk843r0000gn/T/blender-lab-mcp-smoke-mlehsmz7/MCP-Smoke.blend`, exported `MCP-Smoke.glb`, and rendered `preview.png`; all three files were nonempty. The test process was stopped, and no listener remained on port 9876.
- The user's GUI Blender stayed open on its untouched default `Untitled` scene throughout. No scene files were written in the repository.
- `bpy.app.online_access` is currently `False`. The official add-on refuses to start its listener unless Blender Online Access is enabled. That privacy setting was preserved; it was not changed. The test process used Blender's per-process `--online-mode` flag only, without changing the saved preference. No main-session listener is running.

## Restart and remaining activation step

### Recovery verification

The Luna task terminated with a harness sharing-feature error after writing this receipt. A replacement Antigravity task returned a quota-limit message without verification. The parent independently verified the server project and installed extension both declare `1.0.3`, the three selected harness entries point to the installed official server, the Antigravity path resolves to the Gemini config, the backup directory exists, and the three smoke artifacts are nonempty. A fresh offline stdio launch passed MCP initialize (`2025-11-25`) and `tools/list` (26 tools), including `get_objects_summary` and `execute_blender_code`. No listener was present on port 9876. The installed source confirms the online-access gate. These recovery checks do not independently repeat the earlier Blender scene/render/export round trip or prove GUI/harness runtime discovery.

Restart Codex, Claude Code, and Antigravity/Gemini to load their new stdio entries. Restart Blender to load the newly enabled extension into the already-running GUI session. Its listener will remain gated while Blender Online Access is off. To connect the GUI instance, enable Online Access in Blender preferences and start the add-on from its preferences panel (or allow its configured auto-start); confirm it is listening on loopback port `9876`. This changes Blender's global online-access behavior, so it was left to the user.

Codex was configured but its CLI executable was not available on the inspected login `PATH`; this T3-hosted Codex session therefore could not be restarted to verify discovery. Antigravity's config path and symlink were verified, but the Antigravity IDE was not running to test runtime discovery.

## Rollback

- Remove only `blender` from `mcp_servers` in `~/.codex/config.toml`, and remove only `mcpServers.blender` from `~/.claude.json` and `~/.gemini/config/mcp_config.json`.
- Uninstall the extension with Blender's extension CLI: `/Applications/Blender.app/Contents/MacOS/Blender --command extension remove mcp` (the installed `mcp` package is in `user_default`).
- After removing those entries and the extension, the versioned directory under `~/.local/share/blender-lab/blender_mcp/1.0.3/` can be removed. Keep the backup directory until rollback is complete.

## Provenance

- Official Lab landing page: `https://www.blender.org/lab/mcp-server/` (release link `v1.0.3`, retrieved 2026-10-25).
- Official release metadata: `https://projects.blender.org/api/v1/repos/lab/blender_mcp/releases/497035`.
- Official pinned source archive: `https://projects.blender.org/api/v1/repos/lab/blender_mcp/archive/v1.0.3.zip`.
- Official extension archive: `https://projects.blender.org/lab/blender_mcp/releases/download/v1.0.3/mcp-1.0.3.zip`.
