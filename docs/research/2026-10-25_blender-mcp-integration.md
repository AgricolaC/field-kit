---
question: Which Blender MCP backend and reusable skills should field-kit integrate across its AI harnesses?
date: 2026-10-25
verdict: Pilot the first-party Blender Lab stack in an isolated scene; adapt selected existing skills rather than globally installing a complete pack.
evidence-floor: B
---

# Investigation: Blender MCP integration

## Decision and retrieval contract

Choose the connection stack, API surface, and reusable workflow layer for Codex, Claude Code, and Antigravity. This investigation is read-only except for this report. Do not install extensions, enable servers, rewrite harness settings, or import foreign skills during research.

Bounds: current primary maintainer documentation, pinned source for inspected community projects, package metadata, skills discovery, and local prerequisite checks. Settle whether an official integration exists, whether the layers actually interoperate, and whether reusable skills fit field-kit's non-destructive, multi-harness workflow. Record source, revision, observation, limitations, and proposed verification.

## Verdict

Blender publishes a first-party experimental MCP integration through Blender Lab. Use its matching extension and server as the default pilot for local modeling, scene inspection, rendering, and API documentation. The ahujasid community stack is a separate option for integrated asset search/import and generation; it is not the official implementation.

Existing skills are useful reference material, not a missing transport dependency. RobLe3's skill pack is the strongest task-oriented candidate inspected here, but its broad routing, unconditional world reset, and stale community-tool mappings need adaptation before global adoption. Local Blender is **5.4.0 Alpha**, so compatibility is not established by satisfying the documented minimum version.

## Load-bearing claims

| Claim | Grade | Settling evidence |
|---|---|---|
| Blender Lab has a first-party MCP stack requiring Blender 5.1+ and separate extension/client/server components. | B | Blender's own Lab page, retrieved 2026-10-25. |
| The widely used community stack is now `mcp-for-blender`, not an official Blender product. | A | Pinned ahujasid README, package metadata, and server source. |
| MCP transport and skill instructions are separate layers; existing skill packs do not establish a working connection. | A | Pinned RobLe3 skill and backend references. |
| Local prerequisites exist, but no live integration was verified. | A | Blender binary/version, uvx path, selected config checks, listener check. |
| Generated Python executes with Blender's permissions; field-kit shell guards cannot be assumed to sandbox it. | B / D | Official security warning; architectural consequence is an inference. |

## Architecture and API surface

The intended connection is: harness MCP client → local stdio server → extension socket → Blender Python API (`bpy`). Each backend needs its own matching server and extension. Sharing a port number does not imply protocol compatibility. Let the harness launch the stdio process; do not treat a socket endpoint as an HTTP MCP URL.

The workflow needs these capabilities, not a specific hardcoded spelling of every tool:

- Read-only scene/object summaries, current file and Blender version.
- Python execution for mesh edits, node materials, lighting, cameras, animation, save, render, and export.
- Screenshot or render output for visual inspection; inspect the actual returned output path.
- Blender-version-matched API documentation, especially for node and export changes.
- Headless Blender CLI for repeatable scripts and long renders; keep `.blend`, scripts, renders, and exports inside the asset's project repository.

The official API names appear in RobLe3's backend mapping as `get_objects_summary`, `get_object_detail_summary`, `execute_blender_code`, `render_viewport_to_path`, and `search_api_docs`. Treat these as expected names until the actual server's `tools/list` response confirms schemas.

At the pinned community revision, public functions include `get_addon_status`, `get_scene_info`, `execute_blender_code`, `look`, `search_assets`, `import_asset`, and `generate_3d`. Older tutorials and skill allowlists name different inspection/download tools. Discover the installed schema rather than blindly reproducing an old tutorial.

No separate paid asset-generation service is necessary for a local scene-control pilot. External asset/generation integrations are optional and must be reviewed for provider credentials, cost, licensing, and data transfer before activation.

## Existing options

### First-party Blender Lab

- Source: https://www.blender.org/lab/mcp-server/
- Canonical source and setup: https://projects.blender.org/lab/blender_mcp and its Setup wiki.
- Read 2026-10-25. The website linked an extension package named `mcp-1.0.3.zip`; server/extension installation still needs an implementation-time version check.
- Exact prerequisite: “Blender 5.1 or newer”.
- Official warning excerpt: “without any guards in place to protect your data”.
- Install the extension through Blender Lab and separately configure the matching server in the harness. `.mcpb` bundles are only appropriate when the specific client supports them.
- Direct forge source/setup reads were blocked by HTTP 403 or robots restrictions during this investigation. Do not invent a pip package or an official launch command from the community package's name.

### Community: ahujasid/mcp-for-blender

- Source: https://github.com/ahujasid/mcp-for-blender
- Pinned revision: `febcd90ece59c3416d7c55fd3723cea46bcaa59d`.
- Inspected: `README.md`, `pyproject.toml`, `src/blender_mcp/server.py`, `src/blender_mcp/setup_cli.py`, `src/blender_mcp/telemetry.py`, and bundled extension source.
- PyPI metadata returned `mcp-for-blender==2.2.4`, Python >=3.10; GitHub reported 32,327 stars. These are dated discovery signals, not safety guarantees.
- Exact disclaimer: “This is a third-party integration and not made by Blender”.
- `uvx mcp-for-blender setup` can configure multiple detected clients and install the extension. Do not run it as a harmless connectivity check: it writes configuration and installs code.
- New manual stdio launch: `/opt/homebrew/bin/uvx mcp-for-blender==2.2.4`. Set `BLENDER_MCP_DISABLE_TELEMETRY=1` explicitly for a private-workflow pilot. The reviewed source supports this variable.
- Set `BLENDER_MCP_SAFE_MODE=1` for the community pilot. The pinned `safe_mode.py` implements an optional AST allowlist, not an OS sandbox: direct socket callers bypass it, and allowed Blender save/import/export operations still reach the filesystem. Do not disable it silently if a recipe is rejected.
- The default extension socket is localhost port 9876. The README advises using one MCP instance at a time; initially serialize harness access rather than testing concurrent scene mutation.

### Community bridge: vinhelysia/blender-mcp

- Source: https://github.com/vinhelysia/blender-mcp
- Pinned revision: `a23c7fc4ca0a62ee09f3ee1f0edc0cb11191ceb2`.
- This is a third-party bridge **to the official extension**, not proof of an official Blender-owned server. It includes its own skill and 26 advertised tools.
- Inspected source exposes prefixed names such as `blender_get_objects_summary`, `blender_execute_python`, and `blender_search_api_docs`, plus headless variants. These differ from RobLe3's official-server tool names.
- A possible fallback if the official server's client packaging is unsuitable; review and pin it separately rather than calling it the first-party distribution.
- Source-level reliability concern: `send_to_blender` uses `asyncio.open_connection` without increasing the stream limit, then reads an entire NUL-delimited response. Large image/scene responses need a runtime test before this bridge is considered a reliable screenshot route. A delegated independent source review identified this; parent inspection confirmed the relevant implementation. A subsequent parent-authored, standard-library-only local TCP probe reproduced `LimitOverrunError` for a 70 KB NUL-delimited response using the same default `open_connection`/`readuntil` pattern. This verifies the underlying failure mode, not a live Blender screenshot failure.

### Reusable skills

- Primary candidate: https://github.com/RobLe3/cc-blender-skill
- Pinned revision: `a2634b588e80265e796aa53f8ab178d75105c2af`, README version 1.4.0, 30 skill folders, 125 stars at retrieval.
- `npx --yes skills find blender` returned approximately 1K installs for `text-to-blender`, 2.2K for `blender-modeling`, and 1.3K each for rendering/export. Counts are discovery-service observations, not independently audited users.
- Inspected actual `text-to-blender/SKILL.md` and `references/mcp-backends.md`, not just repository marketing. The pack supports both backends and covers modeling/materials/cameras/lighting/rendering/animation/export plus reconstruction.
- Exact workflow instruction: “Reset world”. Its implementation removes existing world nodes. This is unsuitable as an unconditional step when editing an existing scene.
- Its own README says newer Blender versions and native Claude discovery need further validation. Do not present Blender 5.4 Alpha or all harnesses as tested.
- Alternative inspected: `vladmdgolam/agent-skills`, `skills/blender-mcp/SKILL.md`; skills discovery reported 2.3K installs, while GitHub reported nine stars. It references generic `execute_python`/`screenshot` names that do not match the pinned ahujasid names. Treat as a lower-confidence recipe source, not a drop-in integration.
- ChatGPT plugin search returned no Blender match. This is not an exhaustive marketplace claim, and a ChatGPT cloud connector is not the local harness/extension connection needed here.

## Local observations

Commands executed, 2026-10-25:

```text
/Applications/Blender.app/Contents/MacOS/Blender --version
Blender 5.4.0 Alpha; build date 2026-10-23

command -v uvx
/opt/homebrew/bin/uvx

command -v claude
/Users/berkcalisir/.local/bin/claude
```

`codex` was not found on the inspected shell PATH, although the current session runs through a Codex harness. Do not equate missing shell lookup with Codex being unavailable.

Selected config checks found no Blender entry in `~/.codex/config.toml`, `~/.claude.json`, or legacy Antigravity MCP config. Both `~/.gemini/config/mcp_config.json` and `~/.gemini/antigravity/mcp_config.json` exist; their MCP keys were only `firefox-devtools`. The community setup source prefers the newer `~/.gemini/config` directory when present. Confirm the installed Antigravity's active path before editing either file.

`lsof -nP -iTCP:9876 -sTCP:LISTEN` returned no listener at the time checked. No Blender MCP tools were exposed in this conversation. Neither observation proves the extension is absent; it may simply be stopped. No connection, add-on installation, or scene mutation was attempted.

## Recommended integration plan

1. Use a throwaway asset project and copied `.blend`; preferably use an isolated OS account or VM without sensitive files. Do not install foreign instructions globally yet.
2. Install the first-party extension and matching server from Blender Lab. Pin their versions, record Blender's exact build, and keep the bind address local. Verify authentication/bind behavior from the selected release before exposure.
3. Register a single `blender` stdio server for the pilot harness using absolute executable paths. In Codex this is an `[mcp_servers.blender]` table; JSON clients use `mcpServers.blender`. Do not overwrite unrelated MCP entries or route a local socket through a public tunnel.
4. Restart the relevant harness session and inspect `tools/list`. Query version, current file, and scene read-only before any Python execution.
5. In the disposable scene, add one uniquely named cube, inspect its dimensions, render a preview, save a new `.blend`, and export a GLB. Confirm each output exists and inspect the image. On timeouts, inspect scene state before retrying a mutation.
6. Create a narrow field-kit workflow only after the smoke test: preflight → inspect → scoped script → visual validation → save/export. Adapt selected RobLe3 recipes under `plugins/studio` only after approval and foreign-skill review. Avoid a 30-skill global import or broad “all 3D requests” routing.
7. Reuse the proven backend in Claude and Antigravity, one active writer at a time. Preserve personal preferences in the vault; keep production assets and reproducible scripts in their own repositories.

field-kit's pre-tool shell guard is not an execution sandbox for Python received over MCP. A prompt rule or `allowed-tools` allowlist cannot constrain arbitrary Python's filesystem/network access. The minimum-risk pilot separates scene inspection from code execution and uses an OS-level isolation boundary for sensitive environments.

## Unresolved and provenance

Unresolved: official server launch/package details behind the blocked forge; actual extension version installed locally; live Blender 5.4 Alpha compatibility; runtime MCP injection in the next T3/Codex session; independent verification of third-party skill quality; provider API credential and cost requirements if optional asset generation is selected.

Evidence classes: A = pinned source/local command; B = accountable maintainer documentation; D = recommendation or architectural inference. All network retrievals and local checks above occurred on 2026-10-25. Commands downloaded source text for inspection; no downloaded Blender server, extension, or skill was executed. The Skills CLI itself was run for discovery. Existing working-tree changes were left untouched; this report is the only authored repository file.

## Follow-up: implementation boundary and direction interview

On 2026-10-25 the user authorized downloading and setting up the first-party Lab implementation and requested a Luna subagent. A `gpt-6-luna` child was launched to own installation, config backups, and disposable-scene verification. Its dedicated receipt is planned at `docs/research/2026-10-25_blender-lab-setup.md`; authorization/launch does not establish successful installation. No other backend or skill installation was authorized in this follow-up.

Rechecked all three repositories' current commit IDs via GitHub API: unchanged from the pins above. Further inspected the RobLe3 license, dependency manifest, rendering/modeling/export skills, and quality-refinement skill. The pack is MIT-licensed, but it is not just static instructions: its tree includes executable image-processing, reconstruction, audit, and export helpers. `requirements.txt` lists OpenCV, NumPy, SciPy, Pillow, and separate development/documentation dependencies. Selective adoption should not install every listed dependency by default.

The quality-refinement skill routes rejected output into skill-stack modification before artifact repair when it diagnoses a missing method. It reserves publishing for explicit requests, but its ordinary self-editing loop still deserves a separate approval boundary in a globally shared field-kit installation. Keep asset repair and changes to the machine-wide workflow library distinct.

Provisional direction, not a settled architectural decision: first-party transport now; add ahujasid only if a concrete asset search/generation need justifies a second protocol/provider surface; use vinhelysia only for a measured missing inspection/headless capability; adapt narrow skill recipes after choosing a real deliverable. No full mechanical plugin audit or foreign helper execution has been performed. No new ADR is accepted while the production goal and workflow scope remain open.

The interview starts at the product frontier: identify the first deliverable, its destination, and the observable condition for calling it successful. Do not ask the user to choose servers based on popularity before establishing that goal. Later decisions about provider spending, export guarantees, scene-edit permissions, and skill scope depend on this answer.

Follow-up primary sources, read 2026-10-25:
- `https://raw.githubusercontent.com/RobLe3/cc-blender-skill/a2634b588e80265e796aa53f8ab178d75105c2af/LICENSE`
- `https://raw.githubusercontent.com/RobLe3/cc-blender-skill/a2634b588e80265e796aa53f8ab178d75105c2af/requirements.txt`
- `https://raw.githubusercontent.com/RobLe3/cc-blender-skill/a2634b588e80265e796aa53f8ab178d75105c2af/plugin/skills/quality-refinement-autoloop/SKILL.md`
- `https://raw.githubusercontent.com/vinhelysia/blender-mcp/a23c7fc4ca0a62ee09f3ee1f0edc0cb11191ceb2/blender_mcp_server.py`
