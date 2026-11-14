# 0003 — Deterministic Agent Rule & Link Detector in bin/

**Status:** Accepted

## Context

`claude-md-doctor` demonstrated high community value by auditing dead references, dead paths, and instruction bloat in `CLAUDE.md` and `AGENTS.md`. However, vendoring its entire 11-script suite on `shelf` introduces dead weight. `field-kit` already maintains deterministic linting scripts in `bin/` (e.g. `bin/check-manifests`).

## Decision Drivers

- Fast, deterministic CI and local verification without running full agent checkups.
- Preventing dead links and broken relative file paths in agent configuration files.
- Zero-token verification before committing.

## Considered Options

| Option | Pros | Cons |
|---|---|---|
| **Option A (Extract as detector rule in `bin/check-agent-rules`)** | Fast, deterministic, runs in CI, zero LLM cost, enforces field-kit invariants directly. | Requires maintaining a custom Python script. |
| **Option B (Vendor full `claude-md-doctor` on `shelf`)** | Has HTML reporting and backtesting. | 11 scripts, tightly coupled to Claude Code session cache paths, heavy maintenance. |
| **Option C (Manual review)** | No code needed. | Error-prone; dead paths easily slip in unnoticed. |

## Decision

**Chosen: Option A** — Extract the core link-checking and path-validation algorithms from `claude-md-doctor` into a standalone Python stdlib script: `bin/check-agent-rules`. Discard the remaining vendored scripts from `plugins/shelf/skills/claude-md-doctor`.

## Consequences

**Positive:**
- Immediate detection of broken file links and missing scripts in `AGENTS.md` and `CLAUDE.md`.
- Runs automatically alongside `bin/check-manifests`.
- Zero third-party dependencies.
