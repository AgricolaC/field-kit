# 0020 — Life HQ Dual-Surface Cockpit (In-Vault DataviewJS & In-Chat Generative UI)

**Status:** Accepted

## Context

The Obsidian Vault and field-kit underwent architectural simplification, consolidating 13 phantom atlases into a single Life HQ map (`00_Life_Atlas.md`) and establishing `life_hq.py` as a high-speed local task and horizon engine (< 30ms latency). 

A key question emerged regarding whether to introduce a graphical user interface (GUI) to visualize and manage tasks, pursuits, and horizons across the vault.

## Decision Drivers

- **Zero-Friction Cognitive Focus:** Avoid split-brain application switching between Obsidian (where work happens) and an external desktop application.
- **Machine Absorbs Clerical Friction:** Protect Vault Principle 1: markdown notes remain the authoritative SSOT, while the machine handles parsing and aggregation.
- **Dual Working Modes:** Support both deep asynchronous work inside Obsidian and interactive conversational planning with an AI assistant.
- **Zero Heavy Dependencies:** Avoid Electron/Tauri desktop wrappers, OS-level menubar daemons, or brittle two-way file synchronizers.

## Considered Options

| Option | Pros | Cons |
|--------|------|------|
| **1. Standalone External GUI (Tauri / Electron / Web)** | Complete UI control, custom drag-and-drop Kanban. | High maintenance overhead, split-brain context switching, write lock contention with Obsidian, zero mobile support. |
| **2. In-Vault Native View (`00_Life_Atlas.md` DataviewJS)** | Embedded where work occurs, real-time reactive rendering, zero extra processes, works on desktop and mobile Obsidian. | Limited to Obsidian application surface. |
| **3. In-Chat Generative UI (`generative_ui`)** | Rich interactive visual cards rendered on demand during conversational briefings, one-click action buttons. | Only available during active chat sessions with the AI assistant. |
| **4. Ambient Desktop Glance (macOS Menubar / Raycast)** | Glanceable without opening any application. | Passive notification ticker only; no workspace for doing actual work. |

## Decision

**Chosen: Dual-Surface Architecture (Option 2 + Option 3 Hybrid with Section 0 Top Anchor in `00_Life_Atlas.md`).**

1. **In-Vault Surface (`00_Life_Atlas.md: Section 0`):**
   - Embedded directly at the top of `00_Life_Atlas.md` using a reactive **DataviewJS codeblock**.
   - Queries `[due:: YYYY-MM-DD]` inline tasks, YAML `target-date`, `milestones`, birthdays, and social cadences in real-time without disk mutations.
   - Pinned to Obsidian's right-hand sidebar or viewed as the root life document.
   - Backed by an autonomous static Markdown fallback populated by `day_boundary.py` / `life_hq.py` for headless environments.

2. **In-Chat Surface (Agent Generative UI):**
   - When the user asks for morning briefings, agenda summaries, or horizon planning in chat, the assistant invokes `life_hq.py --json` and renders an interactive, tabbed HTML/Tailwind card with subject pills and conversational action buttons (`[Mark Done]`, `[Push 1 Day]`, `[Focus Socratic Grill]`).

3. **No External Desktop Bloat:**
   - Standalone Electron/Tauri GUI apps and desktop menubar extensions are rejected to preserve single-pane cognitive focus.

## Consequences

**Positive:**
- Eliminates context-switching; the visual radar lives directly inside Obsidian and within agent chat.
- Zero extra background servers, daemons, or external package dependencies.
- Retains pure Markdown frontmatter and inline checkboxes as the immutable single source of truth.
- Interactive action buttons in chat paste executable commands directly to the agent, eliminating tedious clerical typing.

**Negative:**
- In-vault reactivity requires the Obsidian Dataview community plugin to be installed and enabled.

**Neutral:**
- State mutations remain strictly one-way or conversational: checking off tasks occurs in note markdown or via conversational assistant instructions.
