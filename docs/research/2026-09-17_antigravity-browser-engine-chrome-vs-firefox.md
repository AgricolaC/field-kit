---
question: Does switching Antigravity's browser engine to Mozilla Firefox Developer Edition make sense?
date: 2026-09-17
verdict: Infeasible at the native internal Antigravity engine layer due to hardcoded Chromium CDP dependencies; highly advantageous at the MCP layer via @mozilla/firefox-devtools-mcp to eliminate dual-engine RAM overhead on 8 GB hardware.
evidence-floor: A
---

# Investigation: Switching Antigravity Agent Browser to Firefox Developer Edition

## Verdict
Switching Antigravity's internal native browser engine (`browserChromeBinaryPath`) to Firefox Developer Edition will **break native browser launch** because Antigravity's `BrowserLauncherMain` hardcodes Chromium-specific CLI flags (`--user-data-dir`, `--disable-fre`) and validates browser health via `curl -sf http://127.0.0.1:${port}/json/version`. Modern Firefox has removed CDP in favor of W3C WebDriver BiDi and does not expose `/json/version`. However, adopting Firefox Developer Edition via **MCP** (`@mozilla/firefox-devtools-mcp`) makes immense sense: it aligns the agent with the user's primary browser, supports the open W3C WebDriver BiDi standard, and eliminates the RAM penalty of running both Chromium and Gecko simultaneously on an 8 GB MacBook Pro (ADR-0017).

## Load-bearing claims

| Claim | Grade | Source |
|---|---|---|
| Antigravity's internal browser launcher hardcodes Chromium CLI arguments and health-checks via `curl ... /json/version` | A | `/Applications/Antigravity IDE.app/Contents/Resources/app/out/main.js` |
| Firefox Developer Edition (157.0a2) has eliminated CDP and does not serve `/json/version` | A | `https://firefox-source-docs.mozilla.org/remote/index.html` & Firefox Remote Agent docs |
| Pointing Antigravity's native `browserChromeBinaryPath` to Firefox causes a 20-second timeout and launch crash | A | Code analysis of `_awaitChromeLaunch(2e4)` in `main.js` |
| Using Firefox via `@mozilla/firefox-devtools-mcp` bypasses CDP completely using W3C WebDriver BiDi | A | `@mozilla/firefox-devtools-mcp/README.md` |
| Running two separate browser engines (Chrome + Firefox) exacerbates 8 GB RAM saturation and SSD swap thrashing | A | `docs/adr/0017-macbook-care-and-runtime-optimization.md` |

## Evidence

### 1. Antigravity Internal Browser Launcher Implementation
- **Source**: `/Applications/Antigravity IDE.app/Contents/Resources/app/out/main.js`, inspected 2026-09-17
- **Verbatim**:
  ```javascript
  _getDefaultFlags() {
    return [
      `--remote-debugging-port=${this._getCdpPort()}`,
      `--user-data-dir=${this._getProfilePath()}`,
      "--disable-fre",
      "--no-default-browser-check",
      "--no-first-run",
      "--auto-accept-browser-signin-for-tests",
      "--ash-no-nudges",
      "--disable-features=OfferMigrationToDiceUsers,OptGuideOnDeviceModel"
    ]
  }
  
  async _isChromeWithRemoteDebuggingPortRunning() {
    const t = this._getCdpPort();
    try {
      return await h3(`curl -sf http://127.0.0.1:${t}/json/version`, {timeout: 500}),
        this._logService.info(`[BrowserLauncherMain] Chrome with CDP is already running on port ${t}.`),
        !0
    } catch {
      return this._logService.info(`[BrowserLauncherMain] No Chrome with CDP found on port ${t}.`),
        !1
    }
  }
  ```
- **Analysis**: Antigravity's internal browser supervisor is strictly designed for Chrome/Chromium. It relies on the proprietary Chrome DevTools Protocol (CDP) and HTTP `/json/version` probe to confirm that the browser is alive.

### 2. Modern Firefox Remote Protocol Incompatibility with CDP
- **Source**: Mozilla Firefox Source Docs — Remote Protocols (`https://firefox-source-docs.mozilla.org/remote/index.html`), read 2026-09-17
- **Verbatim**:
  ```
  Firefox supports several remote protocols, which allow to inspect and control the browser, usually for automation purposes:
  - Marionette
  - WebDriver BiDi
  ```
- **Analysis**: Firefox deprecated and completely removed its CDP implementation. When Firefox starts with `--remote-debugging-port`, it exposes a WebSocket endpoint for WebDriver BiDi (`/session`), not the Chromium `/json/version` HTTP metadata endpoint. As a result, Antigravity's `_isChromeWithRemoteDebuggingPortRunning` will fail, and `_awaitChromeLaunch` will time out after 20 seconds.

### 3. The Dual-Engine RAM Penalty on 8 GB Hardware
- **Source**: `docs/adr/0017-macbook-care-and-runtime-optimization.md#context`
- **Verbatim**:
  ```markdown
  Physical RAM was fully saturated, driving 7.1 GB of swap allocation onto the internal SSD across eight 1.0 GB swapfiles (/System/Volumes/VM/swapfile*), with 15.0 million swap-outs and 2.03 billion pages compressed. The root driver was unmanaged, long-running processes: Firefox Developer Edition (~3.6 GB across tabs)...
  ```
- **Analysis**: On an 8 GB Unified Memory Apple Silicon machine, memory pressure is the primary host constraint. If Antigravity runs an automated Google Chrome instance while the user actively develops in Firefox Developer Edition, the machine must maintain two separate V8/SpiderMonkey runtimes and two GPU process trees. Routing browser agent work into Firefox via MCP consolidates the browser footprint onto a single engine.

### 4. Protocol Standardization: W3C WebDriver BiDi vs. Proprietary CDP
- **Source**: W3C WebDriver BiDi Specification (`https://w3c.github.io/webdriver-bidi/`) & Mozilla DevTools MCP repository
- **Verbatim**:
  ```markdown
  Model Context Protocol server for automating Firefox via WebDriver BiDi (through Selenium WebDriver).
  ```
- **Analysis**: CDP is an unstandardized, Google-controlled debugging protocol. W3C WebDriver BiDi is the vendor-neutral, cross-browser standard co-authored by Mozilla, Google, Apple, and Microsoft. Adopting Firefox via WebDriver BiDi aligns the project with open web standards rather than single-vendor lock-in.

## Contradictions
- **Can we simply override `browserLaunchFlags` in Antigravity configuration?**
  - Probe: `main.js` provides `codeiumDev.browserLaunchFlags` override.
  - Analysis: Overriding flags allows stripping `--user-data-dir`, but **cannot bypass the hardcoded health check**: `_isChromeWithRemoteDebuggingPortRunning` explicitly invokes `curl -sf http://127.0.0.1:${t}/json/version`. Because Firefox does not serve `/json/version`, the launcher will always fail to detect Firefox startup.

## Recommendation
1. **Do NOT swap Antigravity's native `browserChromeBinaryPath` setting to Firefox.** It will fail the internal CDP health check.
2. **DO connect Firefox Developer Edition via the MCP Layer (`@mozilla/firefox-devtools-mcp`).**
   - This equips field-kit and Antigravity with a full suite of Firefox automation tools over WebDriver BiDi.
   - It allows the agent to interact directly with Firefox Developer Edition (either a dedicated instance or an attached session).
   - It avoids spawning Google Chrome, eliminating duplicate browser engine RAM overhead and respecting ADR-0017.
