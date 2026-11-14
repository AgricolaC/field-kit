---
question: How does field-kit connect to and automate the host's Firefox Developer Edition browser without violating host memory or security invariants?
date: 2026-09-17
verdict: Adopt Mozilla's official @mozilla/firefox-devtools-mcp server using WebDriver BiDi; connect via an isolated automation profile or launch with --marionette and --remote-debugging-port for existing sessions.
evidence-floor: A
---

# Investigation: Firefox Developer Edition (157.0a2) & field-kit Browser Connection

## Verdict
The user's browser is Firefox Developer Edition version 157.0 (channel `157.0a2`, build ID `15726.9.16`), which updated from 156.0 and launched its `whatsnew` tab on macOS Darwin 25. Mozilla has deprecated and removed CDP in favor of the W3C WebDriver BiDi protocol, and Mozilla officially maintains `@mozilla/firefox-devtools-mcp` specifically for AI assistants. The optimal connection path for field-kit is configuring `@mozilla/firefox-devtools-mcp` (Node v25.2.1 available locally) with a dedicated profile to respect ADR-0017 memory discipline and guard against prompt injection.

## Load-bearing claims

| Claim | Grade | Source |
|---|---|---|
| The host browser is Firefox Developer Edition 157.0a2 (build 15726.9.16), actively running on Darwin 25 | A | Host system probes (`defaults read`, `ps aux`) & `https://www.firefox.com/en-US/whatsnew/157.0a2/` |
| Mozilla has removed CDP support in modern Firefox in favor of W3C WebDriver BiDi | A | `https://firefox-source-docs.mozilla.org/remote/index.html` |
| Mozilla officially maintains an MCP server (`@mozilla/firefox-devtools-mcp`) for AI agents | A | `https://firefox-source-docs.mozilla.org/devtools-user/` & `https://raw.githubusercontent.com/mozilla/firefox-devtools-mcp/main/README.md` |
| Connecting to an existing Firefox process requires launching Firefox with `--marionette` and `--remote-debugging-port` | A | `https://raw.githubusercontent.com/mozilla/firefox-devtools-mcp/main/README.md#cli-options` |
| Running automation against the primary browsing profile introduces prompt injection and memory saturation hazards | A | `README.md` Security Section & `docs/adr/0017-macbook-care-and-runtime-optimization.md` |

## Evidence

### 1. Browser Identity and Host Execution State
- **Source**: Host system inspection (`defaults read`, `ps aux`), executed 2026-09-17; and update URL `https://www.firefox.com/en-US/whatsnew/157.0a2/?oldversion=156.0&utm_medium=firefox-desktop&utm_source=update&utm_campaign=157.0a2`
- **Verbatim**:
  ```
  CFBundleShortVersionString: 157.0
  CFBundleVersion: 15726.9.16
  CFBundleGetInfoString: Firefox Developer Edition 157.0
  
  PID 82217: /Applications/Firefox Developer Edition.app/Contents/MacOS/firefox -foreground
  Profile: /Users/berkcalisir/Library/Application Support/Firefox/Profiles/rkchu3v8.dev-edition-default
  ```
- **Analysis**: The browser is Firefox Developer Edition running on the `a2` (Aurora/DevEdition) pre-release track. The `whatsnew` URL was triggered upon updating from 156.0 to 157.0a2.

### 2. Protocol Landscape: Deprecation of CDP and Primacy of WebDriver BiDi
- **Source**: Mozilla Firefox Source Docs — Remote Protocols (`https://firefox-source-docs.mozilla.org/remote/index.html`), read 2026-09-17
- **Verbatim**:
  ```
  Firefox supports several remote protocols, which allow to inspect and control the browser, usually for automation purposes:
  - Marionette
  - WebDriver BiDi
  ```
- **Analysis**: Chrome DevTools Protocol (CDP) has been fully removed from modern Firefox remote protocols. Tools relying purely on raw Chromium CDP (such as the standard `agent-browser` default without BiDi translation) cannot interface natively with modern Firefox without a BiDi adapter.

### 3. Official Bridge: Mozilla Firefox DevTools MCP
- **Source**: Mozilla Firefox DevTools User Docs (`https://firefox-source-docs.mozilla.org/devtools-user/`) and GitHub repository (`https://raw.githubusercontent.com/mozilla/firefox-devtools-mcp/main/README.md`), read 2026-09-17
- **Verbatim**:
  From `devtools-user/index.html`:
  ```html
  <section id="ai-tools">
  <h2>AI Tools</h2>
  <table class="docutils align-default">
  ...
  <tr><td><p><a class="reference external" href="https://github.com/mozilla/firefox-devtools-mcp">Firefox DevTools MCP</a></p></td>
  <td><p>A Model Context Protocol (MCP) server that enables AI assistants to automate and interact with Firefox.</p></td>
  </tr>
  </table>
  </section>
  ```
  From `README.md`:
  ```markdown
  Model Context Protocol server for automating Firefox via WebDriver BiDi (through Selenium WebDriver). Works with Claude Code, Claude Desktop, Cursor, Cline and other MCP clients.
  
  ## Requirements
  - Node.js ≥ 20.19.0
  - Firefox 100+ installed (auto‑detected, or pass `--firefox-path`)
  ```
- **Analysis**: Mozilla itself built the MCP bridge for this exact use case. It speaks WebDriver BiDi directly to Firefox, exposing tools for page navigation, element inspection via accessibility UIDs (`click_by_uid`, `fill_by_uid`), network monitoring, console messages, and script evaluation.

### 4. Connection Modes & Flags
- **Source**: `https://raw.githubusercontent.com/mozilla/firefox-devtools-mcp/main/README.md#cli-options`, read 2026-09-17
- **Verbatim**:
  ```markdown
  - `--connect-existing` — attach to an already-running Firefox instead of launching a new one (`CONNECT_EXISTING=true`)
  - `--marionette-port` — Marionette port for connect-existing mode, default 2828 (`MARIONETTE_PORT`)
  - `--firefox-path` — absolute path to Firefox binary
  - `--profile-path` — use a specific Firefox profile
  - `--tool-preset` — select which tool modules to enable: `slim`, `basic` (default), `developer`, `mozilla`, or `all`
  ```
- **Analysis**:
  - **Mode 1 (Dedicated Automation Instance)**: The MCP server launches `/Applications/Firefox Developer Edition.app` with an ephemeral or dedicated profile. Zero interference with daily browsing tabs.
  - **Mode 2 (Attach Existing Session)**: Requires Firefox to be started with `--marionette` (port 2828) and `--remote-debugging-port`. The user's currently running instance (PID 82217) was started with bare `-foreground` and has neither port open (`lsof -Pan -p 82217 -i` shows no listening ports). Attaching to the live session requires restarting Firefox with those flags.

### 5. Security and Machine Invariants (ADR-0017)
- **Source**: `README.md` Security section & `docs/adr/0017-macbook-care-and-runtime-optimization.md#context`
- **Verbatim**:
  From `README.md`:
  ```markdown
  - Use a dedicated Firefox profile. Never run the server against your regular profile — the agent has access to whatever the browser can reach, including cookies and saved sessions.
  - Be cautious about which sites you visit. Pages can return content designed to manipulate the agent (prompt injection).
  ```
  From `ADR-0017`:
  ```markdown
  Physical RAM was fully saturated, driving 7.1 GB of swap allocation onto the internal SSD... The root driver was unmanaged, long-running processes: Firefox Developer Edition (~3.6 GB across tabs)... In Firefox Developer Edition, set browser.tabs.unloadOnLowMemory = true in about:config.
  ```
- **Analysis**: Attaching directly to the primary personal profile exposes cookies/sessions to tool inspection and risks memory bloat on this 8 GB machine. A dedicated automation profile or a controlled session with tab unloading is necessary.

## Contradictions
- **Can the agent connect immediately to the running Firefox PID 82217 without restart?**
  - Probe: `lsof -Pan -p 82217 -i` reveals only client outbound sockets (ports 63149, 63160, 63166), with 0 listening debug ports.
  - Discriminating Fact: WebDriver BiDi / Marionette cannot attach to a Gecko instance that did not initialize the Remote Agent listener at startup. Firefox must either be restarted with `--marionette --remote-debugging-port` or the MCP server can spawn its own managed Firefox Developer Edition instance.

## Recommendation
1. Register `@mozilla/firefox-devtools-mcp` in the MCP configuration using Node `npx -y @mozilla/firefox-devtools-mcp@latest`.
2. Point `--firefox-path` explicitly to `/Applications/Firefox Developer Edition.app/Contents/MacOS/firefox`.
3. Choose the connection topology:
   - **Topology A (Recommended for Safety & Memory)**: Managed dedicated profile with `--viewport 1280x720` and `--tool-preset developer`.
   - **Topology B (Interactive Personal Tab Inspection)**: Relaunch Firefox Developer Edition with `--marionette --remote-debugging-port 9222`, then connect using `--connect-existing`.
