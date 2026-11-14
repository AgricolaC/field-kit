# Spec: Life HQ Dual-Surface Cockpit (ADR-0020)

**Status:** Approved (Post-Adversarial Review & Remediation)  
**Date:** 2026-09-29  
**Surfaces:** `00_Life_Atlas.md`, `plugins/vault/scripts/day_boundary.py`, `plugins/vault/scripts/life_hq.py`, Antigravity Generative UI  
**ADR:** [ADR-0020: Life HQ Dual-Surface Cockpit](../adr/0020-life-hq-dual-surface-cockpit.md)  
**Governing Skills:** `core:flow`, `craft:code-review`, `rigor:referee`, `vault:vault-health`

---

## 1. Problem & Motivation

The Obsidian Vault and `field-kit` runtime established `00_Life_Atlas.md` as the authoritative life map and `life_hq.py` as the local task and horizon engine (< 30ms latency across the vault). 

Per ADR-0020, personal project analysis (Brian Little PPA), pull-based queueing (Cal Newport), and ecological capacity management (Donella Meadows $\le 5$ active pursuits) demand a dual-surface visualization:
1. **In-Vault Native Surface:** An embedded, reactive, zero-latency dashboard at the top of `00_Life_Atlas.md` (Section 0) allowing real-time task review without leaving Obsidian.
2. **In-Chat Surface:** A compact, interactive Generative UI card rendered during morning intake and conversational briefings.

A naive implementation poses severe architectural hazards:
- **Vault Performance Churn:** Unconstrained `dv.pages()` queries traverse all 1,000+ notes (including literature, attachments, and understory state), triggering continuous re-indexing and typing latency on mobile devices.
- **Parser Collisions in Life Atlas:** `DayBoundaryEngine.parse_life_atlas_roster()` parses Section I markdown tables. Any unshielded heading or marker in Section 0 can cause premature termination or corruption of active focal pursuit data.
- **Headless & Offline Degradation:** If Dataview is disabled, missing, or viewed in headless environments (e.g., git diff, web view, CLI `cat`), naive DataviewJS renders as inert code blocks.
- **Generative UI Breaking Points:** Antigravity chat enforces a strict Content Security Policy (blocking external CDNs), a 500px viewport ceiling, and dynamic theme switching.

This specification hardens both surfaces, formalizes the static fallback synchronization protocol in `day_boundary.py`, and locks down the DataviewJS engine.

---

## 2. Invariants & Hard Gates

1. **Performance Invariant (< 30ms Python, < 15ms DataviewJS):**
   - The DataviewJS block must query *only* scoped operational folders (`["30_Academic Operations", "50_Personal", "60_Projects", "40_Journal"]` and `00_Life_Atlas.md`). It must never scan the entire 1,000+ note vault.
2. **Clean Machine Seam (Vault Principle 1 & ADR-0001):**
   - Review logs, FSRS state, latencies, and machine timestamps live strictly in `.understory/`. The DataviewJS block and static fallback must never write machine telemetry into note markdown.
3. **Markdown SSOT & One-Way Mutability:**
   - Raw markdown frontmatter (`target-date`, `milestones`, `birthday`, `cadence`, `last-contact`) and inline task checkboxes (`- [ ] ... [due:: YYYY-MM-DD]`) remain the immutable single source of truth. Task completion occurs in note bodies or via explicit assistant CLI commands.
4. **Zero Life Atlas Parser Interference:**
   - Section 0 must never use headings containing `## I.` or roman numerals matching Section I. Section 1 markdown tables must remain 100% compliant with `DayBoundaryEngine.parse_life_atlas_roster()`.
5. **Deterministic Boundary Isolation:**
   - Static markdown fallback content is injected strictly between `<!-- LIFE_HQ_START -->` and `<!-- LIFE_HQ_END -->` using exact string partitioning, never greedy regex. The DataviewJS block sits outside these markers and is never overwritten.
6. **Strict CSP & Viewport Budget in Generative UI:**
   - Chat widgets must use only allowlisted Tailwind CSS (`https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js`), native inline SVGs, semantic CSS tokens (`var(--card)`, `var(--foreground)`, etc.), and fit inside a 500px height ceiling.

---

## 3. Adversarial Analysis & Epistemic Partitioning

Following `rigor:referee` and `craft:code-review`, the proposed architecture was evaluated across three epistemic categories:

### 3.1 Refuted Assumptions
- **Assumption: "DataviewJS date objects are interchangeable with JavaScript Date."**  
  *Refuted.* Dataview parses frontmatter and inline dates into Luxon `DateTime` objects, ISO strings, or raw integers depending on formatting. Direct calls to `.toISOString()` or `new Date(val)` without type-guards fail with unhandled `TypeError` exceptions.
- **Assumption: "Static fallback can sit directly in the note body without cluttering Obsidian."**  
  *Refuted.* When Dataview is active, rendering both a DataviewJS dashboard and raw static markdown creates duplicate visual noise. The fallback must be wrapped in a collapsed callout (`> [!note]- 📋 Headless Snapshot`) so it remains invisible inside Obsidian unless expanded, but immediately legible in headless git/CLI.

### 3.2 Underspecified Mechanisms
- **DataviewJS Re-render Churn:** Naive queries listening to all vault file events re-evaluate on every keystroke in `00_Life_Atlas.md`. Explicitly scoping `dv.pages()` to operational directories restricts cache invalidation.
- **Action Button Dispatch in Chat:** Chat iframes run sandboxed without shell access. Generative UI buttons cannot directly execute shell processes. They must dispatch via clipboard copy and pre-formatted prompt commands.

### 3.3 Prioritized Findings (`craft:code-review`)
1. **Act On (P0):** Scope DataviewJS search paths to operational folders. Unscoped `dv.pages()` crashes low-memory mobile devices.
2. **Act On (P0):** Use string index partitioning for `<!-- LIFE_HQ_START -->` in `day_boundary.py` to prevent regex catastrophic backtracking or accidental overwrites of the DataviewJS block.
3. **Act On (P1):** Isolate date calculations to local UTC date arithmetic (`Date.UTC(y, m-1, d)`) to eliminate midnight timezone rollover errors.
4. **Consider (P2):** Include native Obsidian Wikilinks in DataviewJS output to enable instant navigation to source notes.
5. **Noted (P3):** Provide clipboard toast feedback in Generative UI for button clicks.

---

## 4. In-Vault Surface: Hardened DataviewJS Engine

### 4.1 Placement in `00_Life_Atlas.md`
The block is placed as **Section 0** immediately below the top header quote and horizontal rule (Line 21), above `## 🏛️ Master Systems Architecture`.

```markdown
---
type: atlas
domain: executive-operations
...
---
# 🌐 00 Life Atlas & Master Executive Roster

> [Attentional Governor Quote]

---

## ⚡ Life HQ Horizon Cockpit

```dataviewjs
// DataviewJS Production Script (Section 4.2)
```

<!-- LIFE_HQ_START -->
> [!note]- 📋 Headless Horizon Snapshot (Updated: 2026-09-29)
> *Generated by day_boundary.py / life_hq.py for headless and non-Dataview environments.*
>
> - [ ] **[Biogenic]** Sleep Architecture Stabilization [[60_Projects/sleep/PURSUIT|Sleep]]
<!-- LIFE_HQ_END -->

---

## 🏛️ Master Systems Architecture
...
```

### 4.2 Production DataviewJS Script

```javascript
// Life HQ In-Vault Reactive Cockpit Engine (ADR-0020)
// Scope: Operational hubs & pursuits (< 15ms execution)

(function() {
  // 1. Target Directory Scoping (Matching life_hq.py)
  const targetDirs = [
    '"30_Academic Operations"',
    '"50_Personal"',
    '"60_Projects"',
    '"40_Journal"'
  ];
  const query = targetDirs.join(" or ") + ' or "00_Life_Atlas.md"';
  const pages = dv.pages(query);

  // 2. Safe Date & Time Helpers (Local UTC Zero-Hour Arithmetic)
  const now = new Date();
  const todayStr = [
    now.getFullYear(),
    String(now.getMonth() + 1).padStart(2, '0'),
    String(now.getDate()).padStart(2, '0')
  ].join('-');

  function toIso(val) {
    if (!val) return null;
    if (typeof val === "string") {
      const m = val.match(/\d{4}-\d{2}-\d{2}/);
      return m ? m[0] : null;
    }
    if (val.toISODate && typeof val.toISODate === "function") {
      return val.toISODate();
    }
    if (val instanceof Date) {
      return [
        val.getFullYear(),
        String(val.getMonth() + 1).padStart(2, '0'),
        String(val.getDate()).padStart(2, '0')
      ].join('-');
    }
    return null;
  }

  function getDaysDiff(dStr, baseStr) {
    if (!dStr || !baseStr) return 0;
    const [y1, m1, day1] = dStr.split('-').map(Number);
    const [y2, m2, day2] = baseStr.split('-').map(Number);
    const u1 = Date.UTC(y1, m1 - 1, day1);
    const u2 = Date.UTC(y2, m2 - 1, day2);
    return Math.round((u1 - u2) / 86400000);
  }

  function cleanText(txt) {
    if (!txt) return "";
    return txt
      .replace(/\[due::\s*\d{4}-\d{2}-\d{2}\]/gi, "")
      .replace(/📅\s*\d{4}-\d{2}-\d{2}/g, "")
      .replace(/\[priority::\s*(high|medium|low|urgent)\]/gi, "")
      .replace(/[🔺⏫🔼🔽]/g, "")
      .replace(/#\w+/g, "")
      .trim();
  }

  const items = [];

  // 3. Scan Pages
  for (const p of pages) {
    const filePath = p.file.path;
    const fileTitle = p.file.name.replace(/\.md$/, "");
    const subject = p.course || p["pursuit-id"] || p.domain || (p.file.folder ? p.file.folder.split('/').pop() : "Vault");

    // Frontmatter target-date / deadline / due
    const rawTarget = p["target-date"] || p.deadline || p.due;
    const targetIso = toIso(rawTarget);
    const status = String(p.status || "active").toLowerCase();

    if (targetIso && !["completed", "concluded", "done", "archived"].includes(status)) {
      const diff = getDaysDiff(targetIso, todayStr);
      items.push({
        type: "deadline",
        subject: subject,
        title: p.title || fileTitle,
        date: targetIso,
        days: diff,
        completed: false,
        file: filePath,
        link: p.file.link
      });
    }

    // Frontmatter Milestones
    if (Array.isArray(p.milestones)) {
      for (const m of p.milestones) {
        if (!m || typeof m !== "object") continue;
        const mIso = toIso(m.date || m.target);
        if (!mIso) continue;
        const isDone = Boolean(m.done || ["done", "completed"].includes(String(m.status).toLowerCase()));
        const diff = getDaysDiff(mIso, todayStr);
        items.push({
          type: "milestone",
          subject: subject,
          title: m.event || m.name || "Milestone",
          date: mIso,
          days: diff,
          completed: isDone,
          file: filePath,
          link: p.file.link
        });
      }
    }

    // Inline Tasks
    if (p.file.tasks && p.file.tasks.length > 0) {
      for (const t of p.file.tasks) {
        let dueIso = toIso(t.due);
        if (!dueIso && t.text) {
          const match = t.text.match(/(?:\[due::\s*|📅\s*)(\d{4}-\d{2}-\d{2})/);
          if (match) dueIso = match[1];
        }
        if (!dueIso) continue;

        const diff = getDaysDiff(dueIso, todayStr);
        items.push({
          type: "task",
          subject: subject,
          title: cleanText(t.text),
          date: dueIso,
          days: diff,
          completed: t.completed,
          file: filePath,
          link: t.link || p.file.link
        });
      }
    }

    // Ambient Social Tether: Birthdays
    if (p.birthday) {
      const bMatch = String(p.birthday).match(/(\d{1,2})[/-](\d{1,2})/);
      if (bMatch) {
        const bMonth = parseInt(bMatch[1], 10);
        const bDay = parseInt(bMatch[2], 10);
        const thisYear = now.getFullYear();
        let nextBDate = new Date(Date.UTC(thisYear, bMonth - 1, bDay));
        const todayUtc = new Date(Date.UTC(thisYear, now.getMonth(), now.getDate()));
        if (nextBDate < todayUtc) {
          nextBDate = new Date(Date.UTC(thisYear + 1, bMonth - 1, bDay));
        }
        const nextBIso = [
          nextBDate.getUTCFullYear(),
          String(nextBDate.getUTCMonth() + 1).padStart(2, '0'),
          String(nextBDate.getUTCDate()).padStart(2, '0')
        ].join('-');
        const diff = getDaysDiff(nextBIso, todayStr);
        items.push({
          type: "birthday",
          subject: "Social",
          title: `🎂 ${p.name || fileTitle}'s Birthday`,
          date: nextBIso,
          days: diff,
          completed: false,
          file: filePath,
          link: p.file.link
        });
      }
    }
  }

  // 4. Categorize Items
  const overdue = items.filter(i => i.days < 0 && !i.completed);
  const today = items.filter(i => i.days === 0 && !i.completed);
  const tomorrow = items.filter(i => i.days === 1 && !i.completed);
  const horizon = items.filter(i => i.days > 1 && i.days <= 14 && !i.completed);
  const completed = items.filter(i => i.completed);

  // 5. Render Obsidian Callouts
  let out = "";

  // Overdue
  const overdueCollapse = overdue.length > 0 ? "" : "-";
  out += `> [!danger]${overdueCollapse} 🔴 Overdue Action Items (${overdue.length})\n`;
  if (overdue.length === 0) {
    out += `> *Zero overdue commitments. Attentional runway clear.*\n`;
  } else {
    for (const it of overdue) {
      out += `> - [ ] **[${it.subject}]** ${it.title} (${Math.abs(it.days)}d overdue) — [[${it.file}|Note]]\n`;
    }
  }
  out += `\n`;

  // Today
  out += `> [!warning] ⚡ Due Today (${today.length})\n`;
  if (today.length === 0) {
    out += `> *No hard commitments due today.*\n`;
  } else {
    for (const it of today) {
      out += `> - [ ] **[${it.subject}]** ${it.title} — [[${it.file}|Note]]\n`;
    }
  }
  out += `\n`;

  // Tomorrow
  out += `> [!info] 🌅 Tomorrow's Horizon (${tomorrow.length})\n`;
  if (tomorrow.length === 0) {
    out += `> *Clear horizon for tomorrow.*\n`;
  } else {
    for (const it of tomorrow) {
      out += `> - [ ] **[${it.subject}]** ${it.title} — [[${it.file}|Note]]\n`;
    }
  }
  out += `\n`;

  // Next 14 Days
  out += `> [!calendar]- 📅 Next 14 Days Horizon (${horizon.length})\n`;
  if (horizon.length === 0) {
    out += `> *No deadlines or milestones in the next 14 days.*\n`;
  } else {
    horizon.sort((a, b) => a.days - b.days);
    for (const it of horizon) {
      out += `> - [ ] **${it.date}** (in ${it.days}d): **[${it.subject}]** ${it.title} — [[${it.file}|Note]]\n`;
    }
  }
  out += `\n`;

  // Completed
  if (completed.length > 0) {
    out += `> [!check]- ✅ Recently Completed (${completed.length})\n`;
    for (const it of completed.slice(0, 10)) {
      out += `> - [x] **[${it.subject}]** ${it.title} — [[${it.file}|Note]]\n`;
    }
    out += `\n`;
  }

  dv.paragraph(out.trim());
})();
```

---

## 5. Headless Surface: Static Fallback Injection Protocol

### 5.1 Seam Architecture
`day_boundary.py` governs morning intake (`scaffold_today`) and evening closure (`seal_debrief`). The static markdown fallback synchronization is integrated into `DayBoundaryEngine.sync_life_atlas_fallback(vault_path)`.

```
                    ┌────────────────────────────┐
                    │ day_boundary.scaffold_today│
                    └─────────────┬──────────────┘
                                  │
                                  ▼
                    ┌────────────────────────────┐
                    │ sync_life_atlas_fallback() │
                    └─────────────┬──────────────┘
                                  │
                                  ▼
                    ┌────────────────────────────┐
                    │ life_hq.scan_life_hq()     │
                    │ (< 30ms vault scan)        │
                    └─────────────┬──────────────┘
                                  │
                                  ▼
      ┌───────────────────────────────────────────────────────┐
      │  00_Life_Atlas.md                                     │
      │  Section 0                                            │
      │  ```dataviewjs ... ``` (Untouched)                   │
      │  <!-- LIFE_HQ_START -->                               │
      │  > [!note]- 📋 Headless Snapshot                      │
      │  > (Replaced strictly between markers)               │
      │  <!-- LIFE_HQ_END -->                                 │
      │                                                       │
      │  ## I. Active Focal Roster (Untouched)                │
      └───────────────────────────────────────────────────────┘
```

### 5.2 Python Implementation (`day_boundary.py`)

```python
    @classmethod
    def sync_life_atlas_fallback(
        cls, vault: Optional[Union[str, Path]] = None, ref_date: Optional[date] = None
    ) -> Dict[str, Any]:
        """
        Synchronizes the static markdown fallback in 00_Life_Atlas.md between
        <!-- LIFE_HQ_START --> and <!-- LIFE_HQ_END --> using life_hq.py data.
        Guarantees zero disruption to Section I tables or YAML frontmatter.
        """
        vault_path = Path(vault).resolve() if vault else None
        if vault_path is None:
            raise DayBoundaryError("Vault path must be provided to sync_life_atlas_fallback")

        atlas_file = vault_path / "00_Life_Atlas.md"
        if not atlas_file.exists():
            return {"status": "skipped", "reason": "00_Life_Atlas.md not found"}

        ref_dt = ref_date or date.today()
        today_iso = ref_dt.isoformat()

        # 1. Query life_hq engine (< 30ms)
        import life_hq
        hq_data = life_hq.scan_life_hq(vault_path, ref_date=ref_dt)
        filtered = life_hq.filter_items(hq_data["items"], time_filter="days:14", include_completed=False)

        # 2. Render static markdown formatted inside a collapsible callout
        rendered_md = life_hq.render_markdown(filtered, today_iso)
        callout_lines = [
            f"> [!note]- 📋 Headless Horizon Snapshot (Updated: {today_iso})",
            "> *Static fallback generated by day_boundary.py / life_hq.py for non-Dataview viewers.*",
            ">",
        ]
        for line in rendered_md.splitlines():
            callout_lines.append(f"> {line}" if line.strip() else ">")

        fallback_block = "\n" + "\n".join(callout_lines) + "\n"

        # 3. Safe string replacement via boundary indices
        content = atlas_file.read_text(encoding="utf-8")
        start_tag = "<!-- LIFE_HQ_START -->"
        end_tag = "<!-- LIFE_HQ_END -->"

        start_idx = content.find(start_tag)
        end_idx = content.find(end_tag)

        if start_idx == -1 or end_idx == -1 or end_idx <= start_idx:
            return {
                "status": "warning",
                "reason": "Boundary markers <!-- LIFE_HQ_START --> or <!-- LIFE_HQ_END --> missing",
            }

        new_content = (
            content[: start_idx + len(start_tag)]
            + fallback_block
            + content[end_idx:]
        )

        atlas_file.write_text(new_content, encoding="utf-8")
        return {
            "status": "synced",
            "date": today_iso,
            "items_count": len(filtered),
            "elapsed_ms": hq_data["elapsed_ms"],
        }
```

---

## 6. In-Chat Surface: Generative UI Card Template

### 6.1 Antigravity Chat Architecture & Constraints
- **CSP Compliance:** Script tag loads exclusively from `https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js`.
- **Theme Variables:** Adapts dynamically to light and dark modes via semantic CSS variables: `bg-[var(--card)]`, `text-[var(--foreground)]`, `text-[var(--muted-foreground)]`, `border-[var(--border)]`, `bg-[var(--primary)]`.
- **Viewport Height Budget:** Root body is transparent; widget card enforces `max-h-[460px]` with internal scrollable lists (`max-h-56 overflow-y-auto`) to guarantee zero iframe double-scrollbars under the 500px ceiling.
- **XSS Sanitization:** All note titles, subjects, and file paths pass through `escapeHtml()` prior to DOM insertion.
- **Action Button Dispatch:** Buttons trigger `navigator.clipboard.writeText(...)` with transient UI toast confirmation ("Copied to clipboard!"), providing one-click executable CLI commands.

### 6.2 Generative UI HTML/Tailwind Artifact (`life_hq_card.html`)

```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>Life HQ Cockpit</title>
  <script src="https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js"></script>
  <style>
    .custom-scroll::-webkit-scrollbar { width: 4px; }
    .custom-scroll::-webkit-scrollbar-thumb { background: var(--border); border-radius: 4px; }
  </style>
</head>
<body class="bg-transparent text-[var(--foreground)] antialiased p-3 font-sans selection:bg-indigo-500/20">

  <div class="bg-[var(--card)] text-[var(--foreground)] border border-[var(--border)] rounded-2xl p-4 shadow-xl max-w-xl mx-auto backdrop-blur-md">
    
    <!-- Top Bar: Header & Telemetry -->
    <div class="flex items-center justify-between border-b border-[var(--border)] pb-3 mb-3">
      <div class="flex items-center gap-2">
        <span class="text-xl">⚡</span>
        <div>
          <h2 class="text-sm font-bold tracking-tight text-[var(--foreground)]">Life HQ Cockpit</h2>
          <p class="text-[11px] text-[var(--muted-foreground)]">Local SSOT · <span id="telemetry-latency">1.05ms</span></p>
        </div>
      </div>
      <div class="flex items-center gap-1.5">
        <span id="badge-overdue" class="hidden px-2 py-0.5 text-[10px] font-bold bg-rose-500/10 text-rose-500 border border-rose-500/20 rounded-full"></span>
        <span id="badge-today" class="px-2 py-0.5 text-[10px] font-bold bg-amber-500/10 text-amber-500 border border-amber-500/20 rounded-full"></span>
      </div>
    </div>

    <!-- Navigation Tabs -->
    <div class="flex gap-1 bg-[var(--background)] p-1 rounded-xl border border-[var(--border)] mb-3 text-xs">
      <button onclick="setTab('today')" id="tab-today" class="flex-1 py-1.5 rounded-lg font-medium transition-all bg-[var(--card)] text-[var(--foreground)] shadow-xs">Today & Due</button>
      <button onclick="setTab('horizon')" id="tab-horizon" class="flex-1 py-1.5 rounded-lg font-medium transition-all text-[var(--muted-foreground)] hover:text-[var(--foreground)]">14d Horizon</button>
      <button onclick="setTab('social')" id="tab-social" class="flex-1 py-1.5 rounded-lg font-medium transition-all text-[var(--muted-foreground)] hover:text-[var(--foreground)]">Ambient Social</button>
    </div>

    <!-- Scrollable Item Container -->
    <div id="items-container" class="max-h-56 overflow-y-auto space-y-2 pr-1 custom-scroll mb-3">
      <!-- Dynamically Injected Cards -->
    </div>

    <!-- Conversational Action Buttons -->
    <div class="pt-2 border-t border-[var(--border)] flex items-center justify-between gap-2">
      <div class="flex gap-2">
        <button onclick="copyCommand('fk today')" class="text-[11px] font-medium px-2.5 py-1.5 rounded-lg bg-[var(--background)] hover:bg-[var(--border)] border border-[var(--border)] transition-colors flex items-center gap-1.5">
          <span>📋</span> Morning Intake
        </button>
        <button onclick="copyCommand('fk debrief')" class="text-[11px] font-medium px-2.5 py-1.5 rounded-lg bg-[var(--background)] hover:bg-[var(--border)] border border-[var(--border)] transition-colors flex items-center gap-1.5">
          <span>🌙</span> Evening Seal
        </button>
      </div>
      <span id="toast" class="text-[10px] text-emerald-500 font-medium opacity-0 transition-opacity">Copied command!</span>
    </div>

  </div>

  <script>
    // State Hydration (Injected by Assistant or life_hq.py --json)
    const state = {
      activeTab: 'today',
      items: [] // Injected payload
    };

    function escapeHtml(str) {
      if (!str) return '';
      return String(str)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#039;');
    }

    function setTab(tab) {
      state.activeTab = tab;
      ['today', 'horizon', 'social'].forEach(t => {
        const btn = document.getElementById(`tab-${t}`);
        if (t === tab) {
          btn.className = "flex-1 py-1.5 rounded-lg font-medium transition-all bg-[var(--card)] text-[var(--foreground)] shadow-xs";
        } else {
          btn.className = "flex-1 py-1.5 rounded-lg font-medium transition-all text-[var(--muted-foreground)] hover:text-[var(--foreground)]";
        }
      });
      render();
    }

    function copyCommand(cmd) {
      navigator.clipboard.writeText(cmd).then(() => {
        const toast = document.getElementById('toast');
        toast.style.opacity = '1';
        setTimeout(() => { toast.style.opacity = '0'; }, 2000);
      });
    }

    function render() {
      const container = document.getElementById('items-container');
      container.innerHTML = '';

      let filtered = [];
      if (state.activeTab === 'today') {
        filtered = state.items.filter(i => i.days_remaining <= 0 && !i.completed);
      } else if (state.activeTab === 'horizon') {
        filtered = state.items.filter(i => i.days_remaining > 0 && i.days_remaining <= 14 && !i.completed);
      } else if (state.activeTab === 'social') {
        filtered = state.items.filter(i => ['birthday', 'social'].includes(i.type));
      }

      if (filtered.length === 0) {
        container.innerHTML = `<div class="text-center py-8 text-xs text-[var(--muted-foreground)] italic">✨ No active items in this horizon view.</div>`;
        return;
      }

      filtered.forEach(it => {
        const isOverdue = it.days_remaining < 0;
        const isToday = it.days_remaining === 0;
        
        let badgeColor = "bg-[var(--background)] text-[var(--muted-foreground)] border-[var(--border)]";
        let badgeText = `${it.days_remaining}d`;
        if (isOverdue) {
          badgeColor = "bg-rose-500/10 text-rose-500 border-rose-500/20";
          badgeText = `${Math.abs(it.days_remaining)}d overdue`;
        } else if (isToday) {
          badgeColor = "bg-amber-500/10 text-amber-500 border-amber-500/20";
          badgeText = "Today";
        }

        const el = document.createElement('div');
        el.className = "p-2.5 rounded-xl border border-[var(--border)] bg-[var(--background)]/40 hover:bg-[var(--background)] transition-all flex items-start justify-between gap-3 text-xs";
        el.innerHTML = `
          <div class="flex-1 min-w-0">
            <div class="flex items-center gap-1.5 mb-1">
              <span class="px-1.5 py-0.5 rounded text-[10px] font-medium bg-[var(--card)] border border-[var(--border)] text-[var(--foreground)] truncate max-w-[120px]">
                ${escapeHtml(it.subject)}
              </span>
              <span class="text-[10px] text-[var(--muted-foreground)] truncate">${escapeHtml(it.file.split('/').pop())}</span>
            </div>
            <div class="font-medium text-[var(--foreground)] leading-snug break-words">
              ${escapeHtml(it.title)}
            </div>
          </div>
          <span class="shrink-0 text-[10px] font-semibold px-2 py-0.5 rounded-full border ${badgeColor}">
            ${badgeText}
          </span>
        `;
        container.appendChild(el);
      });
    }

    // Hydrate sample items if loaded directly
    if (state.items.length === 0) {
      state.items = [
        { subject: 'Sleep', title: 'Circadian anchor walkback to 13:30', days_remaining: 0, completed: false, file: '60_Projects/sleep/PURSUIT.md', type: 'task' },
        { subject: 'PoliTO', title: 'FAIMLDL exam credit check', days_remaining: -2, completed: false, file: '30_Academic Operations/PoliTO/PURSUIT.md', type: 'task' },
        { subject: 'GRE', title: 'ETS Quant Timed Diagnostic Section', days_remaining: 3, completed: false, file: '30_Academic Operations/GRE/PURSUIT.md', type: 'milestone' },
        { subject: 'Social', title: '🎂 Elena\'s Birthday', days_remaining: 5, completed: false, file: '50_Personal/People/Elena.md', type: 'birthday' }
      ];
      render();
    }
  </script>
</body>
</html>
```

---

## 7. Verification Plan & Test Strategy

To verify this specification under the rigor requirements of `core:flow` and `plugins/vault/scripts/tests`:

### 7.1 Automated Unit Tests (`test_life_hq_cockpit.py`)
1. **Section 1 Table Invariance:**
   - Execute `DayBoundaryEngine.parse_life_atlas_roster()` on `00_Life_Atlas.md` before and after Section 0 injection. Verify exact byte identity of extracted active focal pursuits.
2. **Boundary Partitioning Integrity:**
   - Test `sync_life_atlas_fallback()` against missing markers, inverted markers, and duplicate markers. Assert fail-safe error returns without file modification.
3. **Execution Latency:**
   - Benchmark `scan_life_hq()` across the vault. Assert elapsed time $< 30\text{ms}$.
4. **Luxon & ISO Date Boundary Tests:**
   - Execute date differences across month boundaries (e.g. Sept 30 to Oct 1) and leap years (Feb 29). Assert correct integer day calculations.

### 7.2 Manual Obsidian Verification
1. Open `00_Life_Atlas.md` in Obsidian Desktop and Mobile.
2. Verify DataviewJS renders collapsible callouts without console errors.
3. Verify clicking `[[...]]` links navigates directly to the target note.
4. Disable Dataview plugin in Obsidian settings. Verify that `> [!note]- 📋 Headless Horizon Snapshot` renders legibly as pure Markdown.
