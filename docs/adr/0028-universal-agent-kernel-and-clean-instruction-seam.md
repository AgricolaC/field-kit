# 0028 — Universal Agent Kernel and Clean Instruction Seam

**Status:** Accepted

## Context

An adversarial review of `AGENTS.md` and comparison against frontier agent instruction architectures (Claude Code, OpenAI Codex, and Google Antigravity) exposed that `field-kit/AGENTS.md` (118 lines) had accumulated significant domain leakage and narrative lore while serving as the global instruction entrypoint injected across all machine sessions.

Specifically:
1. **Domain Leakage:** Root `AGENTS.md` carried internal Obsidian Vault paths (`00_Life_Atlas.md`, `20_Concepts/`, `srs.sqlite`), pursuit caps, and FSRS review state rules, injecting personal life-tracking metadata into every unrelated project session on the machine.
2. **Context Bloat:** Lines 52–74 statically enumerated 50 individual skill names across 5 research plugins (4 of which are disabled by default), paying a continuous global token tax for inactive capabilities already routed on-demand in `flow/references/routing-guide.md`.
3. **Instruction Inconsistencies:** The file asserted dogmatic mandatory routing (*"Start at `core:flow`. It is the one router"*), contradicting the fit-based adaptive capability routing established in ADR-0026, and commanded destructive unverified deletion (*"A skill is deleted the first time it routes you wrong"*), contradicting human approval and ADR-0027 consolidation practice.
4. **Harness Asymmetry:** The file detailed Claude Code and Codex mechanisms but omitted Google Antigravity, despite running under it as an active orchestrator.
5. **Narrative Lore:** Historical retrospective essays (such as the 1,800-line script rot incident and early stage bans) occupied prompt space without enforcing testable invariants.

## Decision Drivers

- **Zero Global Domain Leakage:** Personal life atlas and concept note rules belong strictly in the vault; non-vault repositories contain only project-local code and documentation.
- **Attention Budgeting & Invariant Density:** Eliminate narrative lore, historical post-mortems, and static rosters of inactive skills from the global prompt path.
- **Tri-Harness Co-Equality:** Explicitly represent Claude Code, Codex, and Antigravity.
- **Doctrinal Alignment:** Harmonize routing with ADR-0026 (adaptive routing) and skill lifecycle with ADR-0027 (controlled quarantine in `plugins/shelf`).
- **Pragmatic Deterministic Verification:** Enforce reasonable file size vitals in `bin/check-agent-rules` without brittle pedantic failure modes.

## Considered Options

| Option | Pros | Cons |
|--------|------|------|
| **A: Universal Lean Kernel with 4-Cluster Topology & Clean Seam** | Cuts size by 50%+, eliminates domain leakage, unifies all 3 harnesses, aligns with ADR-0026/0027, retains core invariants and two bars. | Requires updating `bin/check-agent-rules` and `CONTEXT.md`. |
| **B: Separate `KERNEL.md` file** | Separates machine global instructions from repo development. | Breaks standard harness discovery conventions that look for `AGENTS.md` or `CLAUDE.md`. |
| **C: Conservative In-Place Trim** | Retains all existing sections with minor line edits. | Preserves domain leakage and context bloat across machine sessions. |

## Decision

**Chosen: Option A — Universal Lean Kernel with 4-Cluster Topology and Clean Seam.**

1. **Decouple the Vault Seam:**
   - Establish the high-level boundary in `AGENTS.md`: The Obsidian Vault at `~/Documents/Obsidian Vault` (`plugins/vault`) is the personal companion for overarching pursuits, lifelong learning, and cross-project knowledge synthesis. Repositories hold project-local code and documentation.
   - Low-level vault rules remain strictly in the vault (`~/Documents/Obsidian Vault/AGENTS.md` and `.understory/AGENTS.md`).
2. **Compress Domain Topology:**
   - Replace the 23-line static roster of 50 research skills with a 4-cluster domain topology: *Engineering Substrate*, *Production Craft*, *Research & Computation*, and *Personal Knowledge*.
   - Retain the 3 universal research invariants (*Retrieval contract before action*, *Provenance output always*, *Fail visible, not plausible*); specific skill routes remain on-demand in `flow/references/routing-guide.md`.
3. **Reconcile Routing & Skill Quarantine:**
   - Align routing with ADR-0026: work with a settled shape proceeds using domain skills and plugins routed during exploration and/or standard `craft` playbooks.
   - Replace deletion hyperbole with fail-closed quarantine: broken or misrouting skills are quarantined to `plugins/shelf` or evaluated via `bin/check-evals`. Promoting or deleting skills requires human approval.
4. **Tri-Harness Parity:**
   - Explicitly define discovery across Claude Code (`plugins/<name>`), Codex (`.agents/skills/` via `bin/setup-codex` and `agents/openai.yaml`), and Antigravity (global config and native skill discovery).
5. **Pragmatic Verification in `bin/check-agent-rules`:**
   - Add an advisory warning if `AGENTS.md > 80 lines` and a hard exit failure if `> 120 lines`.

## Consequences

**Positive:**
- Cuts root `AGENTS.md` size from 118 lines (~1,450 tokens) to ~58 lines (~600 tokens), saving ~850 tokens on every session machine-wide.
- Completely prevents personal life-tracking metadata and FSRS review terms from polluting foreign coding projects.
- Resolves contradictions with ADR-0026 and ADR-0027.
- Gives agents complete high-level semantic awareness of all 17 plugins across 4 domains without paying continuous per-skill context penalties.

**Negative:**
- Agents in foreign projects no longer have ambient knowledge of internal vault note folder structures (`20_Concepts/`) unless `plugins/vault` is invoked.

**Neutral:**
- The two bars for adding to `AGENTS.md` referenced in `learnings.md` are preserved verbatim.
- Existing tests in `bin/check-agent-rules`, `bin/check-manifests`, and `bin/check-core` continue to pass.
