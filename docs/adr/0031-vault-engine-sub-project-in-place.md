# 0031: Vault Engine Is a Sub-Project in Place

**Status:** Superseded by [ADR-0037](0037-extract-understory-vault-engine.md) (2026-12-01; originally accepted 2026-11-03)

## Context

The architecture review of 2026-11-03 found that `plugins/vault/scripts` holds about 28k lines of Python (study engine, SRS/FSRS, GRE engine, ledger and radar, cockpit, MCP server). AGENTS.md said non-vault repositories hold only project-local code, which this contradicted. The review first proposed moving the engine into its own package or repository.

Three facts argued against that. ADR-0010 rejected symlinking and ADR-0013 chose a projected copy in `<vault>/.understory/scripts` on purpose, so the vault keeps working on a machine without field-kit; `bin/sync-vault-scripts --check` and a SessionStart hook guard the copy against drift. The engine imports nothing from field-kit's core libraries. And the 20 skill references call it through vault-relative CLI paths, so where its source lives is invisible to them. A second repository would add a second CI and cross-repo sync for one owner, which is drag.

## Decision

Keep the engine's source in field-kit and treat it as a declared sub-project:

1. `plugins/vault/pyproject.toml` declares it: name, Python floor (`>=3.10`, matching `modern_python.py`), the hard dependency `pyyaml`, and the optional `graph` and `semantic` extras. Nothing installs it.
2. `bin/check-vault` is its test gate. It reads the floor from that file and fails with the fix, not a traceback, when the interpreter is too old or `pyyaml` is missing.
3. The projection stays exactly as ADR-0013 defines it.
4. AGENTS.md states the seam: field-kit owns the engine's source; the vault owns its data and the projected copy.

## Consequences

- The scope rule in AGENTS.md is true again, with the engine named as its one exception.
- The interpreter floor has one written source. `modern_python.py` still carries its own constant; keep the two equal.
- Splitting the engine out later stays cheap, because it has no imports from field-kit core. Revisit if a second person or machine needs the engine without the rest of field-kit.
