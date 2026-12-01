# Two-tier containment: Tier A host boundaries and Tier B Apple container microVMs

**Status:** accepted (2026-12-01)

field-kit enforces a two-tier local containment model on macOS 26 (`arm64`) rather than relying solely on host regex denylists or always-on heavy container daemons.

- **Tier A (trusted personal repos & macOS-native builds):** Claude Code's native Seatbelt sandbox (`harness/claude/sandbox-settings.json`, applied via `bin/setup-claude-sandbox --apply`) paired with `bin/fk-sandbox` and `plugins/core/hooks/write_scope_guard.py`. `excludedCommands` is empty (`docker` is no longer exempted), credential paths (`~/.ssh`, `~/.config/gh`, `~/.git-credentials`, `~/.netrc`, `~/.aws`, `~/.kube`, `~/.gnupg`, `~/.npmrc`, `~/.pypirc`, `~/.docker/config.json`, `~/Library/Keychains`) are blocked everywhere, sensitive macOS `~/Library` personal/session stores (browser profiles, Cookies, Safari, Mail, Messages, Containers, Group Containers) are blocked while preserving `~/Library/Caches` for dev tools, and `~/Documents/Obsidian Vault` is denied to direct file/search tools whenever `cwd` sits outside the vault (forcing scoped access through the `field-kit-vault` MCP server). `~/Desktop` and `~/Downloads` stay readable for ad-hoc files.
- **Tier B (untrusted repos, third-party PRs, autonomous runs, and Tier 3 evals):** `bin/fk-box` launches ephemeral Linux microVMs via Apple's native `container` CLI (`Virtualization.framework`, Apache-2.0) mounting only the target workspace (`$PWD` → `/workspace`) with zero `$HOME` mount, no Docker socket, and explicit network policy (`--no-net` by default).

## Considered Options

- **Blanket-denying all of `~/Library` in Tier A:** Rejected because macOS dev toolchains (`uv`, `pip`, `brew`, Playwright) read `~/Library/Caches`; explicit subpath denies close credential and session stores without daily false positives.
- **OrbStack or Docker Desktop for Tier B:** Rejected as primary runtime because Apple's `container` CLI provides true per-session Linux microVMs with zero always-on daemon bloat on macOS 26 `arm64`.

## Consequences

- **Kill criterion (Tier B):** If Apple's `container` CLI hits bind-mount, networking, or agent-CLI blockers during smoke testing or daily use, swap `bin/fk-box`'s runtime backend to OrbStack while preserving its CLI contract.
- **Kill criterion (Tier A):** If any non-browser app under `~/Library/Application Support` holds credentials that agents should not read, add that exact subpath rather than blanket-blocking `~/Library`.
