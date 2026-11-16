# Field-kit

Field-kit is the owner's portable collection of methods, references, and executable capabilities for work across agent environments.

## Language

**Inventory**: A discovered description of available skills and capabilities, with their source and availability limits. Field-kit's inventory and a host's exposed catalog describe different parts of this space.
_Avoid_: Treating a static installation listing as proof of runtime availability.

**Route**: A revisable choice of the next useful action and resources for the user's current objective.
_Avoid_: Mandatory lifecycle, fixed pipeline.

**Skill contribution**: The specific knowledge, operation, method, or boundary a skill adds to a task.
_Avoid_: Skill invocation as evidence of task quality.

**Composition**: A coherent use of complementary contributions from multiple skills or tools within one task.
_Avoid_: Concatenating all procedures without resolving duplication or conflict.

**Personal context**: Task-relevant knowledge, decisions, and preferences belonging to the owner, interpreted within their scope and time.
_Avoid_: Permanent instructions inferred from any past preference.

**Work mode**: The current purpose of assistance: producing a result, investigating uncertainty, supporting learning, or making a decision with the owner. Modes can overlap and change.
_Avoid_: Permanent session classification.

**Shelf inbox (`plugins/shelf`)**: The zero-cost holding inbox for un-integrated external mechanisms or experimental skills (`disable-model-invocation: true`, plugin disabled globally) awaiting a live session to reach for them.
_Avoid_: Using `shelf` as a demotion graveyard for broken skills, or placing curated per-project domain suites (`web`, `mobile`, `seo`, `studio`, `science-*`) into `shelf`.

**Harness parity**: Exact agreement between Claude frontmatter (`disable-model-invocation: true`) and Codex policy (`agents/openai.yaml` `allow_implicit_invocation: false`) on whether a skill enters the implicit startup catalog.
_Avoid_: Pseudo-keys such as `router-exempt:` that silence repo linters while still leaking descriptions into the runtime router.

**Clean seam**: Clear boundary between global/project execution context and private domain stores. Project codebases do not store personal pursuits or life tracking; vault operations route via `plugins/vault` to the Obsidian Vault (`~/Documents/Obsidian Vault`).
_Avoid_: Leaking private life atlas state or FSRS internal algorithms into general project instructions.

**Universal agent kernel**: The minimal machine-wide contract in `rules/global.md`, loaded in every harness through a symlink, defining inviolable invariants and routing principles.
_Avoid_: Loading domain-specific directories or narrative post-mortem lore into root instructions.

**Coordinator**: The session the user talks to. It writes plans and briefs, and does the synthesis.
_Avoid_: Orchestrator as a separate role; a coordinator that does the workers' reading itself.

**Worker**: A sub-agent that executes one brief and returns evidence or a diff, never conclusions.
_Avoid_: Worker summaries treated as findings.

**Reviewer**: A sub-agent that reviews work it did not write, on a different model from the author. A task reviewer is fresh for each diff; a project reviewer persists through its own review log.
_Avoid_: Calling a worker that runs tests a reviewer.

**Plan file**: The approved team (roles with agent type, model, effort, spawn limit, write scope and deliverable, plus a spawn budget) that `ask-subagent.sh` matches each spawn against. Written from a plan document by `core:delegate`'s `scripts/plan-file`.

**Board**: A plan's append-only log in `.sdd/<slug>/board.md`, where the coordinator and workers post findings, questions and handoffs.
_Avoid_: A plan stated only in chat.

**Blind pass**: The first half of a review, over files only, before the reviewer reads any coordination chat.
_Avoid_: Reading the chat first and calling the review independent.

**Spawn ledger**: The SQLite table in `$STATE/trace.sqlite` holding one deduplicated row per matched sub-agent spawn with its role, resolved model, last-request token counts, final context size, duration, tool-call count, status, and any null reason, reported per role by `bin/fk-trace`. The ledger does not hold a spawn's total token use, because the hook payload carries only the sub-agent's last API request.
_Avoid_: Treating a ledger row as total token spend or cost, or treating a null field as zero.
