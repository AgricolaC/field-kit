# Technical Investigation: Cannibalizing YC QM Agent Architecture

**Date:** 2026-09-08  
**Source Repository:** `https://github.com/yc-software/qm` (MIT License, released 2026-07-31)  
**Parent Ticket:** [`docs/tracker/harness/tickets/02-research-cannibalize-qm.md`](file:///Users/berkcalisir/dev/field-kit/docs/tracker/harness/tickets/02-research-cannibalize-qm.md)  
**Primary Source Anchor:** YC Paper Club (*"Why The Harness Matters More Than The Model"*, Sep 2026 [[`^block-102`](file:///private/tmp/yc_paper_club_harness.md#L240)-[`^block-131`](file:///private/tmp/yc_paper_club_harness.md#L298)])  

---

## 1. Summary of Findings

Y Combinator's QM (`github.com/yc-software/qm`) is a production-grade TypeScript agent harness designed for organizational multi-user, multi-agent deployment. It re-architects the agent runtime by pulling conversational state and execution traces completely out of sandbox containers into a centralized PostgreSQL store across five distinct authorization scopes (`personal`, `channel`, `team`, `group`, `org`).

To maximize durability against rapidly advancing frontier models, QM deliberately minimizes its tool surface to an **ultra-thin 3-tool contract** (`execute`, `storage`, `publish`), while adding harness-level runtime controls:
1. **Autonomous Provider Switching**: Intercepts safety refusals on security/vulnerability research and fails over to alternative models without dropping conversational state.
2. **The "Grind Tool" (Budget Floor Interceptor)**: Blocks premature surrender on hard tasks by enforcing minimum wall-clock and token investment floors before allowing an agent to exit or claim failure.

Under `meta:cannibalize`, `field-kit` should strictly reject QM's multi-tenant enterprise deployment infrastructure (Fastify, Slack Bolt, AWS ECS, Fly.io, Terraform) and extract four self-contained, zero-dependency algorithmic primitives:
- The **Grind Guard** execution floor interceptor (with anti-thrashing entropy checks).
- The **Decoupled Local SQLite Trace Schema** (sessions, turns, tool traces).
- The **Refusal-Adaptive Model Dispatcher**.
- The **Ultra-Thin 3-Tool Contract Specification**.

---

## 2. Primary Source Evidence

### 2.1 Scale, Structure, and Language Breakdown
- **Source**: [`/private/tmp/yc_paper_club_harness.md#L25-L43`](file:///private/tmp/yc_paper_club_harness.md#L25-L43) (`^block-102`–`^block-110`) & `github.com/yc-software/qm` codebase.
- **Language & Runtime**: 100% TypeScript running on Node.js.
- **Scale**: 342 source files (~74,000 LOC TypeScript) backed by 392 test suites (~90,000 LOC TypeScript), with a >1.2:1 test-to-code ratio.
- **Service Layer**: Fastify HTTP server, Slack Bolt SDK adapter, and a reactive Web UI written in Lit and bundled with Vite.
- **Background Engine**: `pg-boss` (PostgreSQL job queue) orchestrating crons, asynchronous task queues, and scheduled wakeups.
- **Deployment Model (`docs/deploy-directory.md`)**: Organizations do not fork the core source; `qm init` scaffolds a deployment repo pinning the `@yc-software/qm` npm package alongside `qm.config.jsonc`, `sandbox/` definitions, and `plugins/`.
- **Multiplayer Scopes**:
  1. `personal` (`user_id`)
  2. `channel` (`slack_channel_id`)
  3. `team` (`team_id`)
  4. `group` (`group_id`)
  5. `org` (`org_id`)
- **Analysis**: QM emerged from the operational failure of managing 50+ individual Hermes/OpenClaw VMs via SSH ("whack-a-mole"). It acts as a headless control plane and policy engine that treats execution environments as ephemeral worker nodes.

---

### 2.2 State Decoupling from the Execution Sandbox
- **Source**: [`/private/tmp/yc_paper_club_harness.md#L49-L57`](file:///private/tmp/yc_paper_club_harness.md#L49-L57) (`^block-114`–`^block-117`).
- **Database Substrate & Schema Patterns**:
  - **Lazy Idempotent DDL**: Initializes dynamically at startup using idempotent SQL (`CREATE TABLE IF NOT EXISTS`, conditional index generation) through a pooled client, avoiding fragile migration lock-in.
  - **Core Entities**:
    - `scopes`: Isolation partitions, security posture settings (`strict`, `auto`, `dangerous`), and credential inheritance.
    - `sessions`: Decouples cross-surface identity (Slack threads, Web UI conversations) from host machines.
    - `turns` & `messages`: Stores raw role turns, intermediate reasoning, tool calls, and serialized output.
    - `traces` & `audit_logs`: Every tool invocation is cryptographically attributed to the authorizing human, with start/end timestamps, wall-clock duration, token overhead, and exit status.
    - `memory_store`: Scoped key-value and semantic embeddings that persist across sandbox lifecycles.
  - **Dynamic Sandbox Allocation**: Compute environments (Docker / microVMs on Fly.io or AWS ECS) are provisioned on demand per scope. The agent dynamically requests lightweight microVMs for small scripts and escalates to high-memory/GPU nodes for heavy builds [[`^block-122`](file:///private/tmp/yc_paper_club_harness.md#L280)].
- **Analysis**: Decoupling state from compute makes the system crash-resilient. A hung process or container restart never destroys conversational context or trace history. Traces accumulate in Postgres as a durable evaluation asset for continuous prompt and harness refinement.

---

### 2.3 The Ultra-Thin 3-Tool Core
- **Source**: [`/private/tmp/yc_paper_club_harness.md#L70-L73`](file:///private/tmp/yc_paper_club_harness.md#L70-L73) (`^block-125`).
- **Implementation Anatomy of the 3 Tools**:
  1. **Remote Execution (`execute`)**:
     - Signature: `execute(command: string, timeout_seconds?: number, workdir?: string) -> { stdout: string, stderr: string, exit_code: number }`.
     - Executes within the scope's dedicated persistent container. Packages installed by the agent survive between turns, but access is purely through structured command dispatch.
  2. **Object Storage (`storage`)**:
     - Signature: `storage.read(key: string) -> bytes/string` and `storage.write(key: string, content: bytes/string) -> { uri: string, bytes_written: number }`.
     - Connects to S3/R2/local blob storage. Bypasses LLM context window limits by externalizing large dataset outputs, logs, and artifacts to storage references rather than dumping megabytes into message history.
  3. **Git-Backed Web App Publishing (`publish`)**:
     - Signature: `publish(app_name: string, directory: string, branch?: string) -> { preview_url: string, commit_sha: string }`.
     - Commits generated web assets to an internal branch and triggers a lightweight hosting pipeline, returning a live preview URL.
- **Analysis**: Most agent harnesses suffer from tool sprawl (exposing separate bespoke tools for reading files, writing files, searching grep, diffing, running tests, checking git). QM's insight is that modern frontier models only need POSIX execution, blob persistence, and a deployment target. Additional specialized tools (cron, memory KV, psql wrappers) are transitional scaffolding.

---

### 2.4 Dynamic Runtime Switching & Execution Budget Floors ("Grind Tool")
- **Source**: [`/private/tmp/yc_paper_club_harness.md#L67-L77`](file:///private/tmp/yc_paper_club_harness.md#L67-L77) (`^block-123`–`^block-127`).
- **Dynamic Runtime/Model Switching**:
  - Refusal Interceptor: When a frontier provider (Claude 3.7 Sonnet, GPT-4o) triggers an algorithmic safety refusal on sensitive code (exploit analysis, vulnerability reproduction, network auditing), the runtime intercepts the error payload (`error.type == 'refusal'` or status `400/blocked`).
  - The harness either allows the model itself to request a runtime migration (`switch_runtime(provider: "open-source" | "codex" | "deepseek")`) or automatically fails over across an ordered provider chain, preserving conversation history across model boundaries.
- **The Grind Tool (Execution Budget Floors)**:
  - SOTA models suffer from "premature surrender": when a test fails or a search query is empty, the model outputs *"I've investigated and this cannot be done."*
  - The Grind mechanism injects an **Execution Budget Floor** as a gatekeeper in the turn loop.
  - Contract: Each complex goal is configured with minimum bounds (e.g. `min_wall_clock_minutes: 120` or `min_tokens: 250_000`).
  - Guard Execution: When the agent emits a stop token or attempts a terminal completion before the budget floor is exhausted, the harness rejects the completion, feeding a system injection:
    ```
    [Harness Budget Guard]: Goal execution budget floor not satisfied (Elapsed: 22m / Target: 120m; Tokens: 42k / Target: 250k). 
    You are prohibited from terminating or declaring failure. You must formulate alternative hypotheses, explore unvisited code paths, author ablations, or verify edge cases.
    ```
  - This forces the agent to expend test-time compute, dramatically improving success rates on long-horizon reasoning and debugging tasks.

---

## 3. Modular Cannibalization Candidates for `field-kit` (per `meta:cannibalize`)

| Candidate Primitive | QM Source Concept | `field-kit` Destination | Framework Baggage Stripped | Implementation Strategy |
| :--- | :--- | :--- | :--- | :--- |
| **1. Grind Guard (Budget Floor Interceptor)** | Execution Budget Bounds (`^block-126-127`) | `plugins/rigor/` or `plugins/pstack/` | Slack event loops, Fastify request hooks, Redis/Postgres timer daemons | Pure function/class: tracks cumulative tokens and elapsed wall-clock time; intercepts terminal agent messages; injects fail-closed retry prompts when below floor. |
| **2. Decoupled State & Trace Schema** | Postgres Scoped Schema (`^block-114-117`) | `plugins/vault/` or `.field-kit/state.db` | AWS RDS Terraform modules, pooled Postgres connections, `pg-boss` queues | Standard SQLite schema with idempotent DDL (`CREATE TABLE IF NOT EXISTS`) managing `sessions`, `turns`, `tool_traces`, and `scopes`. Zero-dependency local persistence. |
| **3. Refusal-Adaptive Model Dispatcher** | Dynamic Runtime Switching (`^block-123-124`) | `plugins/core/` | Multi-cloud VPC routing, enterprise API key keychains | Pure TypeScript/Python error classifier: detects refusal patterns (`safety_refusal`, content filter codes); automatically shifts caller context to unmoderated or open-weight inference endpoints. |
| **4. Ultra-Thin 3-Tool Contract Specification** | Remote Exec, Object Storage, Web App Publish (`^block-125`) | `plugins/core/` (tool interfaces) | Docker daemon managers, remote container fleets, AWS S3 SDKs | Minimal JSON-schema tool contracts (`execute`, `storage`, `publish`) standardizing agent action space and preventing tool surface bloat. |

---

## 4. Constraints & Edge Cases

1. **Grind Loop Thrashing**: If an agent is genuinely blocked by an external environment failure (e.g. broken network socket or missing binary), an unconstrained execution floor will burn tokens in an unproductive loop. The Grind Guard must incorporate an *entropy check* or *max consecutive identical errors* threshold (e.g., 5 consecutive identical errors aborts the floor).
2. **Context Window Degradation across Provider Switching**: Transferring context from Claude to an open-source model (or vice versa) encounters tokenizer mismatch and differing system prompt sensibilities. The runtime switcher must normalize system instructions and strip proprietary tool invocation blocks during transit.
3. **Multiplayer Permission Leakage**: In shared channels, privileged data can bleed across contexts. When adopting QM's state decoupling, field-kit must enforce fail-closed scope isolation at the query layer.
