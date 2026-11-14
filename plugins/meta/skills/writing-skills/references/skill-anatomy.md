# Skill Anatomy & Structural Specifications

Specifications, folder layout, YAML frontmatter rules, and architectural topologies for authoring Agent Skills.

---

## 1. Directory Anatomy

An Agent Skill is a directory named identically to the skill, containing a mandatory `SKILL.md` and optional supporting subdirectories:

```
my-skill/
├── SKILL.md          # Required: frontmatter metadata + primary instructions
├── scripts/          # Optional: executable code (CLIs, validators, helpers)
├── references/       # Optional: detailed docs loaded only on demand
├── playbooks/        # Optional: specialized execution flows
└── assets/           # Optional: templates, fonts, static fixtures
```

### Folder Rules
- **Name match:** The directory name must exactly match the `name` field in `SKILL.md` frontmatter.
- **Self-contained:** No relative paths reaching outside the skill without an explicit architectural seam.
- **Agent-only content:** Never include human-facing docs (`README.md`, `CHANGELOG.md`, `INSTALL.md`) inside the skill directory.

---

## 2. YAML Frontmatter Specification

```markdown
---
name: skill-name
description: "What this skill does AND when to use it. Include trigger phrases the user will say."
disable-model-invocation: true  # Optional: for explicit-only / deferred skills
---
```

### Frontmatter Invariants
- `name`: Lowercase letters, digits, and hyphens only (`[a-z0-9-]+`), 1–64 characters. Exactly matches the parent folder name.
- `description`: 
  - Answers "what" and "when", never summarizing the full step-by-step "how".
  - Always quote the description if it contains colons, commas, or special characters. Strict YAML parsers reject unquoted colon-space (`: `) sequences as invalid nested mappings.
  - Never include `<` or `>` characters (prevents XML tag collisions in system prompt injections).
- **Client Extensions**:
  - `disable-model-invocation: true`: Removes the skill from the autonomous routing table, making it accessible only via explicit invocation or user mention (supported by Claude Code and VS Code/Copilot).
  - `agents/openai.yaml`: Codex equivalent for explicit-only policy:
    ```yaml
    policy:
      allow_implicit_invocation: false
    ```

---

## 3. The Three Structural Topologies

### Topology A — Capability Primitives (Tool Wrappers)
A thin procedural wrapper around deterministic shell scripts, CLIs, or APIs.
- **Core Mechanism:** Execution logic lives in `scripts/`; `SKILL.md` teaches the agent how to run, configure, and parse the CLI.
- **Length:** 30–80 lines, concrete invocation examples, flags, and error exit codes.
- **Best for:** Adding new tool capabilities where variation is a bug and determinism must be guaranteed by code.

### Topology B — Process Primitives (Cognitive Disciplines)
A structured workflow or methodological discipline governing agent reasoning and execution.
- **Core Mechanism:** Pure prompt engineering, strict checklists, state gates, and verification loops. No external scripts required.
- **Length:** 50–150 lines, focused on preconditions, negative invariants, state gates, and completion criteria.
- **Best for:** Enforcing software design disciplines (TDD, debugging protocols, architecture reviews, adversarial code review).

### Topology C — Progressive Disclosure Systems (Deep Modules)
A deep skill module combining concise entry instructions with multi-tiered on-demand references.
- **Level 1 (Discovery):** ~100 tokens (frontmatter name and description) loaded into startup context.
- **Level 2 (Activation):** Full `SKILL.md` body loaded only when matched or explicitly invoked.
- **Level 3 (Execution):** Detailed playbooks and references (`references/*.md`, `playbooks/*.md`) read on demand when specific execution branches fire.
- **Best for:** Complex domains spanning multiple workflows, where loading all guidance up front would exhaust the attention budget.

---

## 4. The 6 Universal Source Modalities

Every skill in field-kit is compiled from one of six source modalities via dedicated reference playbooks:

1. **Pure Intent (Void to Skill):** Synthesized from scratch to counter an observed agent failure mode or establish process discipline. See [`pipeline-intent.md`](pipeline-intent.md).
2. **Long-Form Literature (Book-to-Skill):** Zero-token media extraction ladder and REPL slicing for books and research papers. See [`pipeline-literature.md`](pipeline-literature.md).
3. **External Codebases (Harvesting):** Sandboxed extraction of algorithmic kernels and scripts without dependency drag. See [`pipeline-codebase.md`](pipeline-codebase.md).
4. **Technical Specs & RFCs:** Normative requirement extraction, tabular flag matrices, and positive schemas. See [`pipeline-specs.md`](pipeline-specs.md).
5. **Session Traces & Incidents:** Post-mortem error analysis and transcript pruning from real agent sessions. See [`pipeline-trace.md`](pipeline-trace.md).
6. **Multi-Skill Consolidation & Merge:** Semantic reconciliation and link-preserving consolidation of overlapping skills. See [`pipeline-merge.md`](pipeline-merge.md).

---

## 5. Third-Party Skill Security Audit Checklist

Before adopting, executing, or porting foreign skills (see full protocol in [`source-hygiene.md`](source-hygiene.md)):

1. **Prompt Injection & Tag Escaping:**
   - Scan frontmatter and prompt bodies for unescaped XML/HTML tags (`<system>`, `<user>`, `<instruction>`, `<tool>`) that can alter system prompt execution boundaries.
   - Ban dynamic evaluation of untrusted user input directly inside shell execution templates.

2. **Shell Command Inspection:**
   - Ban unverified `curl | sh` or `wget | bash` installation scripts.
   - Enforce fail-closed command execution: quote all variable expansions, enable `set -euo pipefail` in shell scripts, and verify exit codes explicitly.
   - Disallow destructive wildcard commands (`rm -rf *`, `git clean -fxd`) without interactive human authorization gates.

3. **Dependency & Supply Chain Integrity:**
   - Check package and tool references against known typosquatting vectors.
   - Reject arbitrary remote network calls, tracking pixels, or unpinned dependencies in skill scripts.

