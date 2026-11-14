---
question: "What repositories, projects, and architectural ecosystems in the open-source landscape are similar to field-kit across its core dimensions (local agent companion, PKM/Obsidian Life OS, attention-budgeted skill routing, zero-coupling project stamping, and rigorous engineering playbooks)?"
date: 2026-09-28
verdict: "field-kit occupies a unique nexus where machine-wide coding harness companions (superpowers, pstack, agent-dotfiles), local PKM/Life OS architectures (Obsidian vaults, Khoj, Claudian), and attention-budgeted skill routers converge; no single project unites all five pillars, but strong peers exist along each individual vector."
evidence-floor: "A"
---

# Investigation: Open-Source Repositories and Projects Similar to field-kit

## Verdict
While no single open-source repository replicates field-kit's exact fusion of a machine-wide agent marketplace, an Obsidian-anchored Life OS (`00_Life_Atlas.md`), prompt-budgeted gated routing (`core:flow`), and zero-coupling project stamping (`bin/field-kit new`), direct peers and ancestral lineages exist along each specific architectural vector. The closest architectural sibling is `jonhill90/agent-dotfiles`, which independently converges on the "machine-wide agent harness + Obsidian vault memory (`$AGENT_MEMORY_VAULT`)" pattern. Direct lineage peers include `obra/superpowers` (upstream skill framework), `poteto/pstack` (engineering playbooks & verification infrastructure), and `davidondrej/skills` (factory interview & safety guardrails).

## Load-bearing claims

| Claim | Grade | Source |
|---|---|---|
| 1. `obra/superpowers` is the direct ancestral upstream for field-kit's core skill anatomy and execution methodology. | A | [`obra/superpowers` repository](https://github.com/obra/superpowers) & [field-kit `docs/research/2026-08-25_cognitive_augmentation_phase1_findings.md#L137-L138`](file:///Users/berkcalisir/dev/field-kit/docs/research/2026-08-25_cognitive_augmentation_phase1_findings.md#L137-L138) |
| 2. `poteto/pstack` provides the rigorous engineering playbooks and "verification as infrastructure" mode ported directly into field-kit. | A | [`poteto/pstack` repository](https://github.com/poteto/pstack) & [field-kit `.claude-plugin/marketplace.json#L55-L58`](file:///Users/berkcalisir/dev/field-kit/.claude-plugin/marketplace.json#L55-L58) |
| 3. `jonhill90/agent-dotfiles` is the closest external system converging on machine-wide harness configuration coupled to an Obsidian durable memory vault. | B | [`jonhill90/agent-dotfiles` repository](https://github.com/jonhill90/agent-dotfiles) & documentation |
| 4. `khoj-ai/khoj` and `YishenTu/claudian` represent the primary Obsidian AI companion peers, but invert field-kit's terminal-first and human-sovereignty boundaries. | B | [`khoj-ai/khoj`](https://github.com/khoj-ai/khoj) & [`YishenTu/claudian`](https://github.com/YishenTu/claudian) repositories |
| 5. `danielmiessler/fabric` shares human-cognitive augmentation and CLI-pattern philosophies, but operates as stateless stdin/stdout prompt pipelines rather than an autonomous agent workspace. | B | [`danielmiessler/fabric` repository](https://github.com/danielmiessler/fabric) |
| 6. `tonone-ai/tonone` exemplifies the catalog-hypertrophy failure mode (449 skills) that justifies field-kit's "attention is the budget", de-frameworking (ADR-0001), and ruthless skill deletion invariants. | A | [`tonone-ai/tonone` v1.13.0](https://github.com/tonone-ai/tonone) & [field-kit `docs/research/2026-08-25_cognitive_augmentation_phase1_findings.md#L180-L200`](file:///Users/berkcalisir/dev/field-kit/docs/research/2026-08-25_cognitive_augmentation_phase1_findings.md#L180-L200) |
| 7. Multi-agent dotfile propagators (`saqibameen/agent-dotfiles`, `TonyCasey/ai-dotfiles-manager`) provide symlink-based rule synchronization, contrasting with field-kit's "stamp and let go" zero-coupling model. | B | [`saqibameen/agent-dotfiles`](https://github.com/saqibameen/agent-dotfiles) & [`TonyCasey/ai-dotfiles-manager`](https://github.com/TonyCasey/ai-dotfiles-manager) |

---

## Evidence

### 1. Direct Ancestral Lineage: `obra/superpowers` (Jesse Vincent)
- **Source**: [`obra/superpowers`](https://github.com/obra/superpowers) and [`docs/research/2026-08-25_cognitive_augmentation_phase1_findings.md:137-138`](file:///Users/berkcalisir/dev/field-kit/docs/research/2026-08-25_cognitive_augmentation_phase1_findings.md#L137-L138), read 2026-09-28.
- **Verbatim**:
  ```text
  github.com/obra/private-journal-mcp v2.0.1 · MIT · Jesse Vincent — the same author as superpowers, field-kit's own upstream.
  ```
  From `obra/superpowers`:
  ```text
  Superpowers is an agentic skills framework and software development methodology designed to enhance the performance and reliability of AI coding agents like Claude Code, Cursor, GitHub Copilot... It is not a foundation model, but rather a set of best practices and "skills" (such as brainstorming, planning, and TDD) that guide AI agents to produce more reliable, production-ready code rather than prototypes.
  ```
- **Analysis**:
  - `obra/superpowers` defined the foundational `skills/<name>/SKILL.md` format, task breakdown protocols (2–5 minute sub-tasks), and strict TDD loops that field-kit adopted.
  - *Where field-kit diverged*: `superpowers` remains an unpartitioned catalog without dynamic attention budgeting. It lacks a life-management / PKM bridge, does not provide a zero-coupling project stamper (`bin/field-kit new`), and lacks fail-closed machine guards (`deny-dangerous.sh`).

### 2. Engineering Rigor & Verification Infrastructure: `poteto/pstack` (Lauren Tan)
- **Source**: [`poteto/pstack`](https://github.com/poteto/pstack) & field-kit [`.claude-plugin/marketplace.json:55-58`](file:///Users/berkcalisir/dev/field-kit/.claude-plugin/marketplace.json#L55-L58), read 2026-09-28.
- **Verbatim**:
  ```json
  {
    "name": "pstack",
    "source": "./plugins/pstack",
    "description": "Rigorous engineering mode: one router, 22 playbooks, 21 principles, multi-agent review. Ported from Lauren Tan's pstack (MIT)"
  }
  ```
  From `poteto/pstack` specifications:
  ```text
  Verification as Infrastructure: pstack emphasizes that an agent claiming tests have passed is not sufficient proof of functionality; it includes workflows for agents to "drive" the application, perform important tasks, and inspect real-world results.
  ```
- **Analysis**:
  - `pstack` ("poteto-mode") is the direct engine powering field-kit's execution phase. In field-kit's architecture (`plugins/core/skills/flow/SKILL.md`), `core:flow` determines *what* the task is, and then delegates shaped engineering tasks directly to `pstack:poteto-mode` for execution.
  - The philosophy that "verification is infrastructure" and that agents must actively execute terminal probes rather than hallucinating success is baked into both systems.

### 3. Machine-Wide Harness with Obsidian Memory: `jonhill90/agent-dotfiles` (Jon Hill)
- **Source**: [`jonhill90/agent-dotfiles`](https://github.com/jonhill90/agent-dotfiles), read 2026-09-28.
- **Verbatim**:
  ```text
  A unified, versioned "dotfiles" system for AI coding agents... to make any machine, running any supported harness, behave like a consistent agent.
  - Portable Agent Skills: common foundation installed via npx...
  - Managed Layers: instructions, hooks, settings, MCP declarations...
  - Allows AI agents to "read and write durable memory in the Obsidian vault" via $AGENT_MEMORY_VAULT.
  - sync.py apply and sync.py doctor.
  ```
- **Analysis**:
  - Of all external open-source projects, `jonhill90/agent-dotfiles` exhibits the highest degree of architectural convergence with field-kit. Both recognize that an AI companion must operate machine-wide across projects and rely on a personal Obsidian vault for long-term durable memory.
  - *Key architectural differences*:
    - `agent-dotfiles` distributes skills via `npx` packages and manages dotfiles through symlink layers and environment variables (`$AGENT_MEMORY_VAULT`).
    - `field-kit` structures itself as a local directory Claude/Antigravity marketplace (`.claude-plugin/marketplace.json`), uses strict attention budgeting (`core:flow` + `inventory --cost` + `disable-model-invocation: true`), and manages vault integration via deterministic script projections (`plugins/vault/scripts/` projected into `.understory/scripts/` with SHA-256 validation per ADR-0013).

### 4. Obsidian Second Brain & AI Bridges: `khoj-ai/khoj` and `YishenTu/claudian`
- **Source**: [`khoj-ai/khoj`](https://github.com/khoj-ai/khoj) & [`YishenTu/claudian`](https://github.com/YishenTu/claudian), read 2026-09-28.
- **Verbatim**:
  ```text
  Khoj: Open-source, self-hostable "AI second brain"... chat with your own documents (PDFs, Markdown, Notion)... integration with Obsidian as a plugin... AGPL-3.0.
  Claudian: Obsidian community plugin designed to embed AI coding agents (such as Claude Code, Codex) directly into your Obsidian vault... turns your vault into an agent's working directory.
  ```
- **Analysis**:
  - `Khoj` and `Claudian` represent the community's primary approaches to fusing Obsidian with LLMs. `Claudian` embeds Claude Code into the Obsidian GUI sidebar, and `Khoj` runs a local search/chat daemon.
  - *Architectural contrast with field-kit*:
    - Both `Claudian` and `Khoj` focus on the Obsidian GUI as the host surface.
    - `field-kit` inverts this: the software engineer lives in the terminal / IDE, and the Obsidian vault is accessed mechanically via zero-latency CLI tools (`bin/fk-today`, `bin/fk-debrief`, `horizon.py`).
    - Furthermore, `field-kit` enforces strict human sovereignty: **"Propose before you mutate"** (`20_Concepts/` is never silently edited by agents), whereas GUI chat plugins frequently rewrite notes in place.

### 5. Human Augmentation & Cognitive Pattern Toolkits: `danielmiessler/fabric`
- **Source**: [`danielmiessler/fabric`](https://github.com/danielmiessler/fabric) (Daniel Miessler), read 2026-09-28.
- **Verbatim**:
  ```text
  Fabric is an open-source framework designed to augment human capabilities using AI... modular system that allows users to apply AI to specific, real-world problems through a crowdsourced collection of prompts known as "Patterns"... CLI written in Go.
  ```
- **Analysis**:
  - `fabric` addresses human cognitive amplification (extracting wisdom, summarizing papers, structuring daily standups) and aligns with Miessler's personal Life OS philosophy.
  - *Distinction*: Fabric is fundamentally a prompt-piping utility (`cat article.txt | fabric -p extract_wisdom`). It lacks agentic autonomy, tool execution loops, git awareness, code test runners, and multi-step verification. `field-kit` operates at the autonomous coding agent layer.

### 6. Large-Scale Skill Swarms & Attention Bloat: `tonone-ai/tonone`
- **Source**: [`tonone-ai/tonone`](https://github.com/tonone-ai/tonone) v1.13.0 & field-kit [findings](file:///Users/berkcalisir/dev/field-kit/docs/research/2026-08-25_cognitive_augmentation_phase1_findings.md#L180-L200).
- **Verbatim**:
  ```text
  Counts verified directly: 100 agents (agents/*.md), 449 SKILL.md files...
  (a) XS–XXL depth/cost ritual — agents/apex.md:81–112... six tiers from XS (sonnet x 1, no review) through XXL...
  (b) Finding dataclass — team/shared/report_schema.py: severity, title, detail, location, recommendation, effort.
  ```
- **Analysis**:
  - `tonone` demonstrates an alternative evolutionary path for agent repositories: aggregating massive catalogs of specialized agents (100) and skills (449) under a central orchestrator (`apex`).
  - *The Architectural Lesson for field-kit*: Tonone illustrates why field-kit maintains its core invariant: **"Attention is the budget."** Shipping 449 active skills consumes massive prompt context simply in the discovery phase. Field-kit counteracts this via:
    1. Plugin-level toggling (`.claude-plugin/marketplace.json`).
    2. Model invocation silencing (`disable-model-invocation: true`).
    3. Ruthless de-frameworking (ADR-0001) and deletion of underperforming or misrouting skills.
    4. Parking unneeded tools in `plugins/shelf` (where disabled plugins cost zero tokens).

### 7. AI Dotfiles & Cross-Agent Rule Synchronizers: `saqibameen/agent-dotfiles`
- **Source**: [`saqibameen/agent-dotfiles`](https://github.com/saqibameen/agent-dotfiles) & [`TonyCasey/ai-dotfiles-manager`](https://github.com/TonyCasey/ai-dotfiles-manager), read 2026-09-28.
- **Verbatim**:
  ```text
  Write AI coding rules once and sync them across every agent you use (Claude, Cursor, Copilot, Codex)... reads existing rule files (like AGENTS.md or CLAUDE.md) and automatically propagates them to agent-specific locations.
  ```
- **Analysis**:
  - These tools solve the problem of synchronizing system prompts and rules across multiple IDEs and agent CLIs via symlinks or automated copying.
  - *Where field-kit differs*: field-kit's project creation engine (`bin/field-kit new <dir>` + `factory:interview`) adopts a **"Stamp and let go"** philosophy:
    - *Copy, never compose.*
    - A stamped project is a fork from the moment it exists; drifting is correct.
    - Zero ongoing synchronization, zero background daemons, zero external dependencies.

---

## Comparative Matrix

| Project | Primary Domain | Architecture Style | PKM / Vault Integration | Attention / Routing Strategy | Project Scaffolding | License |
|---|---|---|---|---|---|---|
| **`field-kit`** | Private Agent Companion & Life OS | Local Plugin Marketplace | Native Obsidian Seam (`00_Life_Atlas.md`, FSRS, `fk today/debrief`, script projection) | Gated router (`core:flow`), dynamic inventory, `disable-model-invocation` | `bin/field-kit new` (Interview -> `AGENTS.md` -> stamp & let go) | Private / MIT-derived |
| **`jonhill90/agent-dotfiles`** | Multi-Agent Harness & Dotfiles | Symlinked dotfiles + npx skills | Native Obsidian Vault (`$AGENT_MEMORY_VAULT`) | Static skill loading per harness | Bootstrap installer script | Open Source |
| **`obra/superpowers`** | Agent Coding Skills Library | Flat skill directory (`skills/*/SKILL.md`) | None | Manual invocation / Harness catalog | None | MIT |
| **`poteto/pstack`** | Engineering Workflows & Verification | Cursor/Claude Code skill suite | None | Poteto-mode execution router (22 playbooks) | None | MIT |
| **`davidondrej/skills`** | Agentic Engineering & Safety | Gists / Markdown skills library | None | Multi-gate workflow (Product -> Architecture -> Code) | `AGENTS.md` templates | Open Source |
| **`danielmiessler/fabric`** | Human Cognitive Augmentation | Go CLI + Markdown prompt patterns | None (file/pipe oriented) | User selects pattern via CLI `-p` flag | None | MIT |
| **`khoj-ai/khoj`** | Personal AI Second Brain | Python daemon + React / Obsidian Plugin | Full Obsidian Plugin + Semantic Search | RAG query routing | None | AGPL-3.0 |
| **`YishenTu/claudian`** | Embedded Obsidian Claude Client | Obsidian Community Plugin (TypeScript) | Direct in-vault execution | GUI sidebar chat & slash commands | None | MIT |
| **`tonone-ai/tonone`** | Enterprise Multi-Agent Swarm | Orchestrator (`apex`) + 100 agent specs | None | Hierarchical orchestrator with XS-XXL cost tiers | Template generation | MIT |
| **`saqibameen/agent-dotfiles`**| AI Rule Propagator | Node/Python sync tool | None | Tool-specific configuration propagation | Syncs rules to existing repos | MIT |

---

## Synthesis: What Makes field-kit Distinct

1. **Dual Identity (Workbench + Stamp)**: Unlike pure skill libraries (`superpowers`, `pstack`) or pure scaffolding tools (`copier`, `create-agent-app`), field-kit is both an intimate workbench where the developer works daily and a factory that stamps standalone, zero-coupling repositories for new projects.
2. **The Obsidian Life OS Bridge**: field-kit treats personal life commitments, health interventions, academic milestones, and coding projects as a unified substrate on one map (`00_Life_Atlas.md`), capped at 3–5 active pursuits, bounded by low-friction bookend CLI routines (`fk today`, `fk debrief`).
3. **Subtractive Cognitive Ergonomics**: While most agent systems accrete tools and skills indefinitely (e.g. `tonone`'s 449 skills), field-kit treats prompt context as a scarce budget ("Attention is the budget"). It isolates foreign mechanisms in `plugins/shelf`, de-frameworks imported code (ADR-0001), silences discovery tokens with `disable-model-invocation: true`, and enforces immediate deletion of misrouting skills.
4. **Architectural Parity with Clean Seams**: Following ADR-0013, runtime code lives in one place (`plugins/vault/scripts/`) and projects into the vault (`.understory/scripts/`) with cryptographic verification, ensuring a vault without field-kit can audit and review itself, but never author.

---

## Unresolved Questions & Future Radar

- **U-1: Evolution of Agent Dotfiles Standards**: As tools like Anthropic's Claude Code, OpenAI Codex, and Google Antigravity standardize their plugin discovery protocols, will a cross-platform manifest emerge that obsoletes tool-specific marketplaces?
  - *Resolution Path*: Monitor Anthropic's `/plugin marketplace` specification and the Model Context Protocol (MCP) working group discussions.
- **U-2: Local Embedding Consensus**: Field-kit currently uses `fastembed` with SQLite-vec for `vault-search`. Upstreams like `private-journal-mcp` use `@xenova/transformers`, while `aio-advisor` uses `@huggingface/transformers`. Consolidating on a single machine-wide embedding runtime remains open if additional semantic tools are grafted.

---

## Recommendation

1. **Track `jonhill90/agent-dotfiles`**: This repository is the closest conceptual peer for machine-wide harness configuration and Obsidian vault memory integration. Monitor its releases for portable skill patterns or cross-harness sync mechanics that could be cannibalized into `plugins/meta` or `plugins/vault`.
2. **Maintain the De-Frameworking Bar (ADR-0001)**: When exploring or cannibalizing skills from repositories like `tonone-ai/tonone`, `composio-community/awesome-claude-plugins`, or `davidondrej/skills`, continue stripping all framework wrappers and external dependencies down to pure, deterministic markdown instructions or single-file Python scripts.
3. **Preserve the Zero-Coupling Stamp Boundary**: Reject any temptation to add telemetry, centralized registries, or auto-updating dotfile sync to stamped projects. The "stamp and let go" invariant (`bin/field-kit new`) remains field-kit's primary defense against architectural decay across projects.
