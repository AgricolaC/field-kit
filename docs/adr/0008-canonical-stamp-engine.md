# 0008 — Canonical Project Stamp Engine

**Status:** Accepted

## Context

`AGENTS.md` establishes that field-kit's primary core invariant is the project stamp:
> "Three things make the stamp: `plugins/factory/stamp`, the template it copies, and `factory:interview`... Break any of those and nothing gets stamped."

However, the repository maintained two parallel implementations of the stamp:
1. `plugins/factory/stamp` (55 lines): The offline script invoked locally via `bin/field-kit new <dir>`.
2. `bin/stamp.sh` (87 lines): A standalone script written to support remote curling (`curl -fsSL ... | sh -s my-project`).

Rather than invoking `plugins/factory/stamp`, `bin/stamp.sh` duplicated ~45 lines of critical shell logic: directory checks, template copying, permission flags, born date files, git repository initialization, and the terminal output banner. Over time, subtle behavioral drift occurred:
- `bin/stamp.sh` accepted both `stamp.sh <dir>` and `stamp.sh new <dir>`, while `plugins/factory/stamp` strictly required `new`.
- `bin/stamp.sh` added extra next-step instructions ("Tell the agent: Let's add a feature") that were omitted from `plugins/factory/stamp`.

## Decision Drivers

- Maintain a single authoritative implementation of field-kit's most critical mechanism.
- Eliminate behavioral and instructional drift between local CLI usage and remote curl installation.
- Protect fail-closed invariants: never write into non-empty directories, stamp and let go, no callbacks or telemetry.
- Zero network dependencies inside the core stamp script.

## Considered Options

| Option | Pros | Cons |
|---|---|---|
| **Option A (Canonical engine in factory + thin transport bootstrapper)** | `plugins/factory/stamp` is the single source of truth; `bin/stamp.sh` unpacks archive if remote and delegates directly. | Remote execution requires downloading the tarball before running the stamp. |
| **Option B (Monolithic script in `bin/stamp.sh`)** | Single file for remote curl without extracting full repo. | Moves the core stamp mechanism out of `plugins/factory`, violating plugin self-containment when installed as a Claude plugin. |
| **Option C (Status quo with synchronization CI check)** | No code refactoring needed. | Retains two copies of shell code; high risk of future drift (e.g. hazard from `learnings.md:14`). |

## Decision

**Chosen: Option A** — `plugins/factory/stamp` is designated as the sole authoritative implementation of the stamp engine. `bin/field-kit` continues to delegate to it. `bin/stamp.sh` is refactored into a thin bootstrapper:
- If a local checkout is detected, it delegates immediately: `exec "$here/../plugins/factory/stamp" "$@"`.
- If executed remotely via `curl`, it downloads the repository tarball into an ephemeral temporary directory and executes the packaged `plugins/factory/stamp`.

## Consequences

**Positive:**
- Locality: all template copying, validation, directory guards, and born stamps live in exactly one script.
- Zero drift: remote and local stamping are guaranteed to execute identical code and emit identical output.
- `AGENTS.md` and `learnings.md` invariants are preserved without duplicate surface area.

**Negative:**
- Remote curl execution creates an ephemeral temporary directory to unpack the factory plugin before running.

**Neutral:**
- The end-user command line experience (`bin/field-kit new <dir>` and `curl ... | sh -s <dir>`) remains unchanged.
