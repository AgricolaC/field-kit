# Source Modality 3: External Codebase Harvesting

Operational protocol for extracting self-contained algorithmic mechanisms, tools, and scripts from external repositories into field-kit skills without upstream dependency drag.

---

## 1. Trigger & Scope

Use when:
- An external GitHub repository or package contains a high-utility mechanism (e.g., an AST parser, a media scraper, a math solver, or a CLI harness).
- The external mechanism should be absorbed directly into field-kit rather than added as a third-party package dependency.
- Explicitly delegates sandboxed repository extraction, de-frameworking, and grafting to [`meta:cannibalize`](../../cannibalize/SKILL.md).
- When auditing a foreign skill, plugin, or marketplace candidate before adoption, run [`meta:plugin-review`](../../plugin-review/SKILL.md).

---

## 2. Invariants for Codebase Harvesting

1. **Zero External Runtime Drag:** Extracted code must run on standard library or already installed workspace dependencies. Do not import heavy frameworks for trivial utilities.
2. **De-Frameworking Primacy:** Strip away plugin scaffolds, logging abstractions, telemetry trackers, and multi-tenant configs. Preserve only the mathematical or computational kernel.
3. **Deep Interface Seam:** Wrap the extracted logic in a minimal, deep interface (e.g., a single function or CLI binary with concise flags).
4. **Sandboxed Checkout:** Never clone foreign repos directly into tracked workspace trees; clone exclusively into `.scratch/vendor/<name>`.

---

## 3. The 4-Stage Harvesting Workflow

```
[External Repo] ──> Stage 1: Sandboxed Clone & Inspection (.scratch/vendor/<name>)
                         │
                         ▼
                    Stage 2: Kernel Extraction & De-Frameworking (meta:cannibalize)
                         │
                         ▼
                    Stage 3: Standalone Test Harness (`scripts/tests/`)
                         │
                         ▼
                    Stage 4: Topology Scaffolding & Placement
```

### Stage 1: Sandboxed Clone & Inspection
Clone shallow copy into `.scratch/vendor/<name>`:
```bash
mkdir -p .scratch/vendor
git clone --depth 1 https://github.com/owner/repo.git .scratch/vendor/<name>
```
If evaluating an external agent skill or plugin, audit it using [`meta:plugin-review`](../../plugin-review/SKILL.md):
```bash
python3 plugins/meta/skills/plugin-review/scripts/plugin_review.py .scratch/vendor/<name> --repo-root .
```
Locate the authoritative core module (the file that performs the actual computation or parsing).

### Stage 2: Kernel Extraction & De-Frameworking
Delegate sandboxed extraction and de-frameworking to [`meta:cannibalize`](../../cannibalize/SKILL.md):
1. Copy the target file into the new skill's `scripts/` directory:
   `plugins/shelf/skills/<slug>/scripts/<mechanism>.py`
2. Strip:
   - External configuration loaders (pydantic settings, yaml configs, env parsers).
   - Verbose logging frameworks (replace with standard `sys.stderr` or `logging`).
   - Unused helper classes, backward compatibility shims, and dead branches.
3. Ensure the script contains a runnable standalone entrypoint:
   ```python
   if __name__ == "__main__":
       sys.exit(main())
   ```

### Stage 3: Standalone Test Harness
Create an isolated unit test battery under `scripts/tests/test_<mechanism>.py`:
- Test happy paths and boundary failure modes.
- Verify tests pass cleanly without network calls:
   ```bash
   pytest plugins/shelf/skills/<slug>/scripts/tests/
   ```

### Stage 4: Topology Scaffolding & Placement
- If the mechanism is purely procedural (a CLI tool or converter): Scaffold as **Topology A** (`SKILL.md` $\le 80$ lines with exact invocation flags and examples).
- If the mechanism involves complex domain trade-offs: Scaffold as **Topology C** (`SKILL.md` $\le 150$ lines with `cheatsheet.md` and `references/`).
- Place in `plugins/shelf/` if speculative, or into the appropriate functional plugin (e.g., `craft/`, `web/`, `science-data/`) if actively needed.
- Delete the temporary clone from `.scratch/vendor/<name>`.
