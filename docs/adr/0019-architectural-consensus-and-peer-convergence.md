# 0019 — Architectural Consensus & Peer Convergence

**Status:** Accepted
**Date:** 2026-09-28

## Context

On 2026-09-28, an architectural survey analyzed external open-source repositories sharing design vectors with field-kit (`docs/research/2026-09-28_similar-repositories-and-projects-to-field-kit.md`). Four primary peer systems were interrogated:
1. `jonhill90/agent-dotfiles`: Machine-wide coding agent harness coupled to an Obsidian durable memory vault via `$AGENT_MEMORY_VAULT`.
2. `obra/superpowers`: Ancestral skill framework providing task decomposition and TDD discipline.
3. `poteto/pstack`: Verification as infrastructure, strict engineering playbooks, and multi-agent review.
4. `tonone-ai/tonone`: Enterprise swarm orchestration with 449 skills and an Apex orchestrator using XS-XXL depth and cost rituals.

The investigation assessed four design frontiers where peer implementations suggested potential convergence or required definitive boundary enforcement.

## Decision Drivers

- **Zero-Coupling Sovereignty**: Stamped projects must remain independent forks per ADR-0008. No ongoing sync daemons or telemetry.
- **De-Frameworking Standard**: Adhere to ADR-0001. Reject heavy npm runtime dependencies, foreign transformer engines, and daemon architectures.
- **Vault Runtime Boundary**: Respect ADR-0013. The vault projection must remain self-contained, deterministic, and auditable.
- **Cognitive Ergonomics & Zero Administrative Drag**: Eliminate interactive questionnaires, manual cost menus, and form-filling rituals ($T_{\text{overhead}}$) per ADR-0012.

## Considered Options

| Option | Pros | Cons |
|--------|------|------|
| **Option A: Targeted Pragmatic Convergence** (`$AGENT_MEMORY_VAULT` + SQLite-vec + Read-Only Diff-Stamp + Programmatic Tiers) | Adopts cross-tool environment standards; eliminates npm dependencies with local SQLite-vec; adds read-only drift inspection without coupling; preserves zero-drag autonomous execution. | Requires selective grafting and ongoing boundary enforcement across peer patterns. |
| **Option B: Monolithic Swarm / Full External Sync Adoption** | Fully unifies multi-agent architectures with external swarm engines; enables continuous bi-directional dotfile synchronization. | Violates ADR-0001 (npm runtime bloat), ADR-0008 (forces coupling on stamped forks), and ADR-0012 (imposes interactive cost/depth questionnaires). |
| **Option C: Status Quo Isolation without Peer Insights** | Zero risk of code drift; avoids introducing any new CLI subcommands or environment lookups. | Misses ergonomic interoperability with `$AGENT_MEMORY_VAULT`; leaves operators without an advisory template drift inspection tool. |

## Decision

**Chosen: Option A** — Execute targeted, pragmatic convergence with peer conventions by adopting `$AGENT_MEMORY_VAULT`, standardizing on in-process SQLite-vec, introducing advisory `diff-stamp` inspection, and enforcing programmatic model tier routing without manual cost rituals.

### 1. Selective Graft of `$AGENT_MEMORY_VAULT` into `vault_root.py`

`jonhill90/agent-dotfiles` established `$AGENT_MEMORY_VAULT` as an environment convention across harnesses for locating durable Obsidian memory. 

**Decision:**
- Adopt `$AGENT_MEMORY_VAULT` in `plugins/vault/scripts/vault_root.py` as an accepted environment variable in `ENV_VARS`.
- Reject cross-harness symlink managers (`sync.py` / `ai-dotfiles-manager`). Field-kit relies on its native local marketplace (`.claude-plugin/marketplace.json`) and hash-verified script projections (`plugins/vault/scripts/projection.py`), avoiding fragile multi-IDE symlink webs.

### 2. SQLite-vec as the Sole Local Vector Standard

Peer systems fragment across embedding runtimes. `aio-advisor` imports `@huggingface/transformers`; `private-journal-mcp` pulls `@xenova/transformers`; `khoj` runs a heavy Python daemon.

**Decision:**
- Formalize SQLite-vec and `fastembed` as the single local vector store standard for field-kit.
- Reject foreign `@huggingface/transformers` npm packages and background vector daemons.
- All semantic indexing must execute in-process via local embedded SQLite extensions. This honors ADR-0001 (zero external framework bloat) and ADR-0013 (self-contained vault runtime).

### 3. Reaffirmation of ADR-0008 Zero-Coupling with Advisory `diff-stamp`

Peer dotfile propagators (`saqibameen/agent-dotfiles`) enforce continuous bi-directional synchronization across stamped targets.

**Decision:**
- Reaffirm ADR-0008: stamped projects are forks from the moment of birth ("stamp and let go").
- Provide `plugins/factory/stamp diff-stamp <dir>` (aliased as `diff`) strictly as an advisory, read-only inspection utility.
- `diff-stamp` inspects the target directory against the canonical template, reports file drift or missing template assets, and ignores project-created source files, `.git`, and `.field-kit-born`.
- It exits 0 on parity, exits 1 on drift, and never mutates stamped files.

### 4. Swarm Model Tier Governance with Operator Consent & Graceful Fallback

`tonone-ai/tonone` orchestrates swarms through an Apex coordinator requiring users to select from six depth and cost tiers (XS through XXL) via interactive questionnaires on every dispatch. Conversely, completely rigid programmatic tiering (hardcoding unavailable frontier models like Opus or specific vendor strings) fails in single-provider environments (e.g. Gemini-only setups) and risks unapproved token billing.

**Decision:**
- Enforce **semantic capability tiers** (`light`, `standard`, `frontier`) in `plugins/core/skills/swarm-orchestrator/SKILL.md` (Invariant 6) with `inherit` (parent session model) as the default.
- In single-provider environments (e.g. Gemini-only), tiers map directly to local model capacity or effort/thinking levels (e.g. Flash 3.8 at varying effort levels) rather than external vendor APIs.
- **Operator Consent Gate**: In sub-agent heavy sessions or whenever escalating beyond the session's active model, the orchestrator presents the proposed task-to-model mapping to the operator as a single pre-dispatch confirmation before provisioning worktrees. Never silently spawn unapproved paid or frontier tiers.
- **Graceful Fallback**: If an assigned model tier is unauthorized, rate-limited, or unavailable, the orchestrator logs a warning and falls back immediately to `inherit` (the parent session's active model) without stalling the swarm.
- **Administrative Drag Prohibition**: Multi-step bureaucratic form-filling rituals remain banned; consent is batched as a single confirmation during compilation.

## Consequences

**Positive:**
- Interoperability: Tools exporting `$AGENT_MEMORY_VAULT` discover the local Obsidian vault automatically without custom configuration.
- Stability: Vector operations remain local, fast, and embedded within SQLite without npm dependency churn or background daemons.
- Auditability: Maintainers can verify whether a stamped project has drifted from the upstream template without risking accidental overwrites.
- Autonomy with Consent: Swarms dispatch smoothly with sensible defaults (`inherit`), but prompt before launching heavy or expensive tiers, preventing billing surprises and auth failures.
- Resilience: Swarms gracefully fall back to the active session model if an assigned tier fails, preventing execution stalls.

**Negative:**
- Stamped projects do not receive automatic security updates for template guards; developers must run `diff-stamp` manually if they wish to inspect upstream improvements.
- Embedding model choices are constrained to runtimes supported by local SQLite-vec and `fastembed`.
- Sub-agent heavy swarms require a single interactive confirmation round prior to execution.

**Neutral:**
- Existing vault projection hashes and FSRS store mechanics remain unchanged.
