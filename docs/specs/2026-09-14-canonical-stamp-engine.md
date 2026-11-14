# Spec: Canonical Stamp Engine Unification

**Status:** approved (post-grill)  
**Date:** 2026-09-14  
**Surface:** `plugins/factory/stamp`, `bin/stamp.sh`, `bin/field-kit`  
**ADR:** [ADR-0008: Canonical Project Stamp Engine](../adr/0008-canonical-stamp-engine.md)

---

## 1. Problem & Motivation

Field-kit is founded on the Stamp: a zero-sync project generator. This operation was duplicated across `plugins/factory/stamp` (55 lines) and `bin/stamp.sh` (87 lines). 

Maintaining duplicate implementations violated the single-source-of-truth invariant:
1. `bin/stamp.sh` implemented its own non-empty directory check, template path discovery, file permissions handling, born date stamp, and completion messaging.
2. Changes or corrections made in one script (e.g. the hazard fix in `learnings.md:14` preventing keyword drops under proxy compression) risked leaving the other script vulnerable or out of sync.
3. Instruction drift: `bin/stamp.sh` emitted next-step instructions that `plugins/factory/stamp` lacked.

## 2. Invariants

1. **Fail closed on non-empty directory.** The stamp never overwrites an existing non-empty directory.
2. **Copy, never compose.** Template files are copied byte-for-byte as written.
3. **Stamp and let go.** No record is kept of what was stamped; no version check, no callback, no telemetry.
4. **Offline and local-first.** The core stamp script (`plugins/factory/stamp`) requires zero network access and resolves its template relative to itself.
5. **Executable verification gate.** Stamped projects produce an executable `check.sh` that initially fails (red), proving the check ran.

## 3. Public Seam & Architecture

The architecture establishes a strict delegation hierarchy:

```
[Local User CLI]
   bin/field-kit new <dir> ──────┐
                                 │
[Remote User Curl]               ▼
   curl ... | bin/stamp.sh ──► plugins/factory/stamp  <── (The Canonical Engine)
                                 │
                                 ├─► checks target directory
                                 ├─► copies template/
                                 ├─► sets execute bits on check.sh & guard
                                 ├─► writes .field-kit-born
                                 └─► initializes git repo
```

### Script Specifications

1. **`plugins/factory/stamp` (Canonical Core)**:
   - CLI invocation: `stamp [new] <target_directory>`
   - Accepts both `new <dir>` and direct `<dir>` arguments for ergonomic consistency.
   - Embeds the authoritative next-step guidance:
     ```
     Next step:
       cd <target> && claude
       Tell the agent: "Let's add a feature"
     ```
   - Emits consistent banner: born date, check command, guard status.

2. **`bin/field-kit`**:
   - 5-line local convenience shim:
     ```sh
     #!/bin/sh
     exec "$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd -P)/plugins/factory/stamp" "$@"
     ```

3. **`bin/stamp.sh` (Thin Remote Bootstrapper)**:
   - If local checkout exists (`plugins/factory/stamp` present):
     `exec "$here/../plugins/factory/stamp" "$@"`
   - If running standalone (remote curl stream):
     - Creates ephemeral temp directory via `mktemp -d`.
     - Traps `EXIT HUP INT TERM` for clean deletion.
     - Downloads and unpacks tarball from `github.com/AgricolaC/field-kit`.
     - Executes the unpacked `plugins/factory/stamp "$@"`.

## 4. Verification Plan

- **Local Verification**:
  ```bash
  rm -rf /tmp/test-stamped-local
  bin/field-kit new /tmp/test-stamped-local
  test -f /tmp/test-stamped-local/.field-kit-born
  test -x /tmp/test-stamped-local/check.sh
  test -x /tmp/test-stamped-local/.agent-guard/deny-dangerous.sh
  ! /tmp/test-stamped-local/check.sh  # Must fail on empty project
  ```
- **Remote / Bootstrapper Verification**:
  ```bash
  rm -rf /tmp/test-stamped-remote
  bin/stamp.sh new /tmp/test-stamped-remote
  test -f /tmp/test-stamped-remote/.field-kit-born
  ```
- **CI Manifest & Template Check**:
  ```bash
  bin/check-template
  ```
