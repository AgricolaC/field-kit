# Technical investigation: apify/mcpc architecture and compatibility

## Summary of findings

`mcpc` (developed by Apify, Apache-2.0) is a universal CLI client and session manager for the Model Context Protocol (MCP). It replaces prompt-time MCP function injection with command-line invocation via a single shell tool (`Bash()` or `run_command`).

1. **For field-kit**: `mcpc` is not suitable for the core stamp (violates zero-dependency and stateless invariants), but represents a strong candidate for `plugins/shelf` or developer workstations where agents require access to large collections of remote or OAuth-secured MCP servers.
2. **For subsequent projects**: `mcpc` provides high leverage for complex agent workflows that connect to multiple external MCP services (e.g., databases, issue trackers, APIs) by preventing token bloat, enabling progressive tool discovery via `grep`, and allowing shell scripting (`--json` piped into `jq`).

---

## Primary source evidence

### 1. The core premise: shifting MCP from prompt definitions to UNIX shell

- **Source**: [`apify/mcpc` README](https://github.com/apify/mcpc#readme)
- **Verbatim quote / snippet**:
  ```text
  Many AI agents misuse MCP. They treat tools as prompt-time function calls,
  repeatedly injecting tool definitions and results into the context. Tokens get
  wasted, context rots, the agent gets slower and less reliable — hence the popular
  conclusion: "MCP sucks, CLIs are better".
  mcpc challenges that narrative. It maps every MCP operation to an intuitive CLI
  command that agents pick up from --help alone... Just one Bash() tool, and mcpc
  handles the rest.
  ```
- **Analysis**:
  In standard MCP implementations (e.g. Claude Desktop, basic agent wrappers), every connected MCP server dumps its entire JSON Schema tool definitions into the LLM system prompt on every turn. A setup with 4 servers and 40 tools easily consumes 10,000 to 20,000 tokens of prompt overhead per turn. `mcpc` reduces prompt overhead to zero tokens by delegating tool invocation to terminal execution.

### 2. Progressive tool discovery and shell pipeline composition

- **Source**: [`apify/mcpc` README](https://github.com/apify/mcpc#grep-search-across-sessions) / [`AI agents`](https://github.com/apify/mcpc#ai-agents)
- **Verbatim quote / snippet**:
  ```sh
  # Search tools and server instructions across all active sessions
  mcpc grep "search"

  # Chain tools across sessions in code mode via JSON pipelines
  mcpc --json @apify tools-call search-actors keywords:="scraper" \
    | jq '.content[0].text | fromjson | .items[0].id' \
    | xargs -I {} mcpc @apify tools-call get-actor actorId:="{}"
  ```
- **Analysis**:
  By emitting clean JSON (`--json`), `mcpc` allows agents to chain multiple MCP tools in a single subshell command without round-tripping intermediate outputs through LLM context windows. This significantly cuts token spend and execution latency for batch data fetching.

### 3. Architecture and background runtime

- **Source**: [`apify/mcpc` README](https://github.com/apify/mcpc#saved-state)
- **State and process layout**:
  - `~/.mcpc/sessions.json`: Active session registry with file locks.
  - `~/.mcpc/profiles.json`: OAuth metadata, refresh tokens, scopes.
  - `~/.mcpc/bridges/`: Unix domain sockets maintaining persistent stdio/HTTP daemon connections.
  - `~/.mcpc/logs/`: Bridge process logs (`bridge-<session>.log`).
  - OS Keychain / Secret Service API: Secure token storage.
- **Analysis**:
  `mcpc` runs a background bridge process for each connected session to maintain connection state and handle notifications (such as `tools/list_changed`). While this enables fast CLI response times and persistent authentication, it introduces a stateful daemon lifecycle that requires process management (`mcpc clean`).

---

## Compatibility analysis

### 1. Compatibility with field-kit

| Criterion | Evaluation | Verdict |
| :--- | :--- | :--- |
| **Stamp core** (`bin/field-kit new`) | Stamped projects must remain self-contained, lightweight, and forkable without mandatory global Node.js packages. | **Incompatible**: Do not add to the stamp template. |
| **Context discipline** | Replaces huge prompt tool definitions with on-demand CLI calls, protecting the context window. | **Compatible**: Strongly aligns with `pstack:principle-guard-the-context-window`. |
| **State management** | Spawns background bridge daemons, socket files in `~/.mcpc/bridges/`, and OS keychain entries. | **Friction**: Violates field-kit's "do not build a lifecycle" principle if relied on as an internal dependency. |
| **Skill packaging** | `mcpc help --skill` exports a clean, standalone `SKILL.md`. | **Compatible**: Can be shelved in `plugins/shelf/skills/mcpc/SKILL.md` under field-kit's cannibalization rules. |

### 2. Compatibility with subsequent projects

| Project archetype | Recommendation | Rationale |
| :--- | :--- | :--- |
| **Multi-service autonomous agents** | **Recommended** | When an agent orchestrates across GitHub, Slack, Postgres, and external APIs, `mcpc` eliminates the 30k prompt token tax and allows bash-level pipeline composition. |
| **Sandboxed code execution** (e.g. Docker, Firecracker) | **Recommended** | The `mcpc --proxy` feature permits host-level OAuth authentication while exposing a credential-free proxy port to untrusted agent code inside a sandbox. |
| **Minimalist CLI / library projects** | **Not recommended** | Adds Node.js / Bun runtime requirements and background socket management where plain curl or dedicated REST SDKs are simpler and zero-dependency. |
| **Headless CI/CD runners** | **Cautious** | In headless environments, OS keychain access requires configuring file fallbacks (`~/.mcpc/credentials.json`) or mock D-Bus daemons (`gnome-keyring`). |

---

## Constraints and hazards

1. **Daemon socket hygiene**: Stale Unix domain sockets in `~/.mcpc/bridges/` can cause connection hangs if bridge processes are abruptly terminated without running `mcpc clean`.
2. **Headless credential storage**: On Linux without a graphical desktop (e.g., cloud VMs, Docker containers), `mcpc` falls back to `~/.mcpc/credentials.json` mode 0600 unless explicit D-Bus keyring daemons are configured.
3. **Dual tool registration conflict**: If an agent harness simultaneously loads an MCP server via `.mcp.json` (as native prompt tools) and via `mcpc` (as CLI commands), the agent will duplicate tool surfaces and defeat the token-saving purpose.

---

## Actionable recommendation

1. **For field-kit**: Do not integrate `mcpc` into the stamp or core execution path. If MCP tool invocation from shell becomes a recurring need during agent sessions, place the exported `SKILL.md` from `mcpc help --skill` onto `plugins/shelf/` per `AGENTS.md` rules.
2. **For subsequent multi-tool agent projects**: Adopt `mcpc` when an agent connects to three or more MCP servers. Configure servers in `.vscode/mcp.json` or `.mcp.json`, but instruct the agent to query them through `mcpc grep` and `mcpc --json @session tools-call` rather than registering all tool schemas directly into prompt context.
