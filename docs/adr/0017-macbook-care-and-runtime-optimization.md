# 0017 — MacBook Care and Runtime Optimization

**Status:** Accepted

## Context

The primary development machine running field-kit and daily vault workflows is an Apple Silicon M3 MacBook Pro (14-inch, identifier `Mac15,3`, 8 GB Unified Memory, 512 GB APFS SSD, macOS Darwin 25).

A comprehensive system diagnostic and adversarial review revealed three operational friction points:

1. **8 GB Memory Saturation & Swap Thrashing**: Physical RAM was fully saturated, driving **7.1 GB of swap allocation** onto the internal SSD across eight 1.0 GB swapfiles (`/System/Volumes/VM/swapfile*`), with 15.0 million swap-outs and 2.03 billion pages compressed. The root driver was unmanaged, long-running processes: Firefox Developer Edition (~3.6 GB across tabs), Headroom AI proxy (~3.0 GB uncollected cache over 8 days), Antigravity IDE (~1.5 GB), and Obsidian Helper (~1.0 GB). On Darwin APFS, Mach VM swapfiles expand dynamically under memory pressure but **never shrink until system reboot**.
2. **Battery Chemical Wear & Limiter Gaps**: The battery reached 577 cycles at **84.77% maximum capacity** (5,138 mAh / 6,075 mAh design capacity). AlDente Free was installed, but set to a 90% ceiling (above the 4.10V safe threshold) with Sailing Mode and Heat Protection locked behind a proprietary paid tier. Furthermore, an adversarial audit demonstrated that point-in-time CLI scripts cannot manage battery charge because powerd clears unmanaged SMC overrides on sleep/wake, and charging ramps require an event-driven loop.
3. **Background Stealth Wakes & Ephemeral Storage**: `~/Library/LaunchAgents/` held 5 non-essential game and cloud background pollers (Epic Games, Riot Client, Steam, Mega, Google Updater) causing DarkWakes and idle memory fragmentation. Concurrently, unpruned developer caches (pip wheels, npm cacache, unmounted DMGs) hoarded >38 GB of SSD space.

## Decision Drivers

- **Chemical Battery Longevity**: Arrest degradation below 80% capacity by maintaining an active 75%–80% state-of-charge sailing window and syncing the MagSafe LED, without paying a 140 MB Electron GUI memory penalty.
- **8 GB RAM Discipline**: Halt swap expansion by enforcing proactive memory ceilings across browsers, AI proxies, and daemons.
- **Security & Privilege Boundary (CWE-732)**: Strictly eliminate any `sudoers` rule pointing to user-writable working copies. Root services must be packaged in root-owned paths (`/opt/homebrew/bin/` or `/Library/LaunchDaemons/`).
- **Clean Seam Architecture (ADR-0013 & AGENTS.md)**: Preserve the Vault Contract. Host telemetry and hardware counters must never be written into Obsidian vault Markdown (`00_Life_Atlas.md` or `40_Journal/`).
- **Zero Drag (Field-Kit Invariant)**: Follow "State is allowed. Drag is not. Attention is the budget." Telemetry is ephemeral, exception-only, and non-blocking.

## Considered Options

### 1. Battery Management
| Option | Pros | Cons |
|---|---|---|
| **A (Adopt `batt` via Homebrew LaunchDaemon & Retire AlDente)** | Open-source (GPL-2.0), single Go binary (<5 MB RSS), official Homebrew core bottle, true sailing (75–80%), MagSafe LED sync, proper IOKit sleep/wake event handling. | Requires running a root LaunchDaemon. |
| **B (Upgrade to AlDente Pro)** | Turnkey GUI with sailing mode. | Closed-source, $30+ license, persistent 140 MB RAM overhead on an 8 GB machine. |
| **C (Native macOS 80% Limit Only)** | Zero third-party software, 0 MB RAM, kernel-native. | No sailing deadband (trickle-charges continuously at 80%), no MagSafe LED status sync. |

### 2. Memory Ceilings on 8 GB RAM
| Option | Pros | Cons |
|---|---|---|
| **A (Multi-Point Proactive Ceilings)** | Enables Firefox tab unloading, caps Headroom proxy memory growth, establishes a weekly/swap-triggered reboot cadence. | Requires configuring individual developer tools. |
| **B (Reactive / Unmanaged)** | Zero upfront setup. | System continuously swaps >7 GB, causing SSD write wear and interface micro-stutters. |

### 3. Background LaunchAgents
| Option | Pros | Cons |
|---|---|---|
| **A (Prune Non-Developer Game & Cloud Pollers)** | Eliminates phantom DarkWakes, saves CPU wake-ups, reversible via `LaunchAgents.disabled/`. | Games update upon interactive launch rather than in the background. |
| **B (Leave All Untouched)** | Background game updates remain automatic. | Continued background battery drain and idle memory allocation. |

### 4. Field-Kit Seam & Telemetry
| Option | Pros | Cons |
|---|---|---|
| **A (Ephemeral Terminal Warning in `bin/fk-today`, Clean Vault Seam)** | Zero noise by default; exception-only warning to `stderr` when swap > 4 GB; 0 bytes written to vault Markdown. | Warning only appears if `fk-today` is run in a terminal. |
| **B (Direct Metric Logging in Daily Notes)** | Telemetry permanently recorded in daily journal. | Violates ADR-0013 and the Vault Contract by polluting human prose with machine counters. |
| **C (Completely Decoupled)** | Zero connection between field-kit and host. | Operator receives no early warning of swap thrashing before performance degrades. |

---

## Decision

**Chosen: Option A across all four pillars.**

1. **Battery Subsystem**:
   - Install `batt` via Homebrew Core: `brew install batt`.
   - Start and register the root background daemon: `sudo brew services start batt`.
   - Configure upper limit: `batt limit 80`.
   - Configure 75%–80% Sailing Mode: `batt lower-limit-delta 5` (upper limit 80% minus 5% delta sets lower limit to 75%).
   - Enable MagSafe LED status sync: `batt magsafe-led enable`.
   - Fully uninstall AlDente Free (`brew uninstall --cask aldente`) to prevent dual-controller contention over SMC registers (`CHTE`, `ACLC`).
2. **Memory Ceilings**:
   - In Firefox Developer Edition, set `browser.tabs.unloadOnLowMemory = true` in `about:config`.
   - In Headroom AI proxy (`~/.headroom/deploy/default/run-headroom.sh`), configure memory bounded recycling to prevent the Python cache from exceeding 1.0 GB.
   - Trigger a weekly 60-second system reboot whenever `sysctl vm.swapusage` reports `used > 4000M` or uptime exceeds 14 days.
3. **LaunchAgent Hygiene**:
   - Move non-developer background game/cloud agents to `~/Library/LaunchAgents.disabled/` (`com.epicgames.launcher`, `com.riot.riotclient`, `com.valvesoftware.steamclean`, `mega.mac.megaupdater`).
4. **Clean Machine Seam**:
   - Embed an exception-only advisory in [`bin/fk-today`](../../bin/fk-today) on field-kit's side of the seam.
   - If and only if `swap_used > 4000M`, write a single advisory line to `stderr` before handing execution to `vault_cli.py today`.
   - Never write hardware telemetry, battery states, or swap counters into vault Markdown.

---

## Consequences

### Positive
- **Battery Preservation**: 75%–80% sailing stops high-voltage chemical stress (>4.10V/cell) and eliminates continuous trickle-charging.
- **Physical Memory Reclaimed**: Replaced AlDente's 140 MB GUI with a <5 MB Go daemon; reclaimed 2.7 GB from Headroom proxy; background tabs suspend automatically.
- **Sleep Integrity**: Eliminating background pollers stops phantom battery drain while closed in a bag.
- **Architectural Purity**: No root privilege escalation vectors (CWE-732); `plugins/core/` remains strictly focused on agent skills; the Obsidian Vault Contract is 100% respected.

### Negative
- Initial setup requires `brew install batt` and a one-time `sudo brew services start batt`.
- Disabling game updaters means games will patch when opened instead of silently overnight.

### Neutral
- If `batt` is ever uninstalled, Apple's native 80% charge limit in System Settings serves as a zero-software fallback.

---

## Premortem & Kill Criteria (Grilling Invariant #6)

- **Observable Failure Condition**: If `batt` causes sleep assertions (preventing system sleep), kernel panics, or MagSafe LED rapid cycling within 7 days.
- **Observable Abort Threshold**: Mac fails to sleep overnight (battery drain > 5% with lid closed) or `pmset -g assertions` flags `batt` leaking sleep assertions.
- **Kill Action**: Execute `sudo brew services stop batt && brew uninstall batt`, and immediately revert to macOS native 80% Limit in *System Settings → Battery*.
