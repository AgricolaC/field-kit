/** Progress View — Editorial Ledger (ADR-0048, ADR-0049).
 * Last 7 days (work + biogenic dip/SRI), Expandable Active Pursuits (deliverables & tasks
 * with inline Done/Note/Delete/Add), Exam Study Pace, and Weak Points.
 */

import { api } from "../lib/api.js";
import {
  renderFractionBar,
  renderMaturityBar,
  renderReadingRegisterBar,
  renderReadinessSvg,
  renderTelemetryStrip,
} from "../lib/charts.js";
import { escapeHtml } from "../lib/math.js";

const readinessCache = new Map();
const detailCache = new Map();
const expandedPursuits = new Set();
let showSecondaryPursuits = false;
let weakTabChoice = null;

export function clearReadinessCache() {
  readinessCache.clear();
  detailCache.clear();
}

export function renderTelemetryInto(root, telemetry) {
  const mount = root.querySelector("#telemetryMount");
  if (!mount) return;
  mount.innerHTML = renderTelemetryStrip(telemetry);
}

function basenameNote(path) {
  if (!path) return "";
  const parts = String(path).split("/");
  return parts[parts.length - 1].replace(/\.md$/i, "");
}

function obsidianUrl(vaultName, relPath) {
  if (!vaultName || !relPath) return "";
  return `obsidian://open?vault=${encodeURIComponent(vaultName)}&file=${encodeURIComponent(relPath)}`;
}

function isPrimaryPursuit(p) {
  if (p.sector === "love") return false;
  if (p.seasonal_role === "floor") return false;
  if (p.kind === "biogenic") return false;
  const dom = String(p.domain || "").toLowerCase();
  if (dom.includes("personal/relational") || dom.includes("personal/bureaucracy") || dom.includes("biogenic")) {
    return false;
  }
  return true;
}

function renderPursuitDrawerHtml(detail) {
  const openMs = (detail.milestones || []).filter((m) => !m.done);
  const doneMs = (detail.milestones || []).filter((m) => m.done);
  const tasks = detail.tasks || [];
  const obsLink = obsidianUrl(detail.vault_name, detail.file);

  const openList = openMs.length
    ? `<ul class="drawer-ms-list">${openMs
        .map(
          (m) => `
          <li class="drawer-ms-row" data-ms-idx="${m.index}">
            <div class="drawer-ms-main">
              <span class="mono muted drawer-ms-date">${escapeHtml(m.date || "—")}</span>
              <div class="drawer-ms-body">
                <div>${escapeHtml(m.event)}</div>
                ${m.note ? `<div class="dl-note-text">${escapeHtml(m.note)}</div>` : ""}
                <div class="dl-note-editor" data-ms-note-box="${m.index}" hidden></div>
              </div>
              <div class="dl-actions">
                <button type="button" class="btn-inline" data-ms-settle="${m.index}">Done</button>
                <button type="button" class="btn-inline" data-ms-note="${m.index}">${m.note ? "Edit note" : "Note"}</button>
                <button type="button" class="btn-inline btn-inline-danger" data-ms-del="${m.index}">Del</button>
              </div>
            </div>
          </li>`
        )
        .join("")}</ul>`
    : `<p class="ledger-empty">No open milestones.</p>`;

  const doneList = doneMs.length
    ? `
      <details class="drawer-done-details">
        <summary class="muted">Completed milestones (${doneMs.length})</summary>
        <ul class="drawer-ms-list">${doneMs
          .map(
            (m) => `
            <li class="drawer-ms-row is-done">
              <div class="drawer-ms-main">
                <span class="mono muted drawer-ms-date">${escapeHtml(m.date || "—")}</span>
                <div class="drawer-ms-body">
                  <div>${escapeHtml(m.event)}</div>
                  ${m.note ? `<div class="dl-note-text">${escapeHtml(m.note)}</div>` : ""}
                </div>
                <div class="dl-actions">
                  <button type="button" class="btn-inline" data-ms-reopen="${m.index}">Undo</button>
                </div>
              </div>
            </li>`
          )
          .join("")}</ul>
      </details>`
    : "";

  const taskList = tasks.length
    ? `<ul class="drawer-task-list">${tasks
        .map(
          (t) => `
          <li class="task-check-row ${t.done ? "is-done" : ""}">
            <label>
              <input type="checkbox" data-task-line="${t.line_no}" ${t.done ? "checked" : ""}>
              <span>${escapeHtml(t.text)}</span>
            </label>
          </li>`
        )
        .join("")}</ul>`
    : `<p class="ledger-empty">No checklist tasks in PURSUIT.md yet.</p>`;

  return `
    <div class="pursuit-drawer">
      <div class="pursuit-drawer-top">
        <span class="mono muted">${escapeHtml(detail.file)}</span>
        <div class="dl-actions">
          <button type="button" class="btn-inline" data-toggle-add-ms>+ Milestone</button>
          <button type="button" class="btn-inline" data-toggle-add-task>+ Task</button>
          ${obsLink ? `<a class="btn-inline" href="${obsLink}">Open in Obsidian ↗</a>` : ""}
        </div>
      </div>

      <form class="inline-add-form" data-add-ms-form hidden>
        <input type="date" name="date" class="inline-input inline-date" required aria-label="Milestone date">
        <input type="text" name="event" class="inline-input" placeholder="Deliverable or milestone title…" required aria-label="Milestone title">
        <input type="text" name="note" class="inline-input" placeholder="Optional note…" aria-label="Optional note">
        <button type="submit" class="btn-sm btn-primary">Add</button>
        <button type="button" class="btn-sm btn-ghost" data-cancel-add>Cancel</button>
      </form>

      <form class="inline-add-form" data-add-task-form hidden>
        <input type="text" name="text" class="inline-input" placeholder="New checklist task for this pursuit…" required aria-label="Task text">
        <button type="submit" class="btn-sm btn-primary">Add</button>
        <button type="button" class="btn-sm btn-ghost" data-cancel-add>Cancel</button>
      </form>

      <div class="pursuit-drawer-cols">
        <div>
          <h4 class="drawer-subhead">Milestones &amp; deliverables (${openMs.length} open)</h4>
          ${openList}
          ${doneList}
        </div>
        <div>
          <h4 class="drawer-subhead">Tasks (${tasks.filter((t) => !t.done).length} open)</h4>
          ${taskList}
        </div>
      </div>
    </div>
  `;
}

function renderDeliverablesTable(rows) {
  if (!rows.length) {
    return `<p class="ledger-empty">No active pursuits match this filter.</p>`;
  }

  const body = rows
    .map((p, idx) => {
      const m = p.milestones || {};
      const nextEvent = m.next_event || (p.target_benchmark ? p.target_benchmark : "No dated deliverable");
      const dueCell = m.overdue > 0
        ? `<span class="ledger-tag-warn">${m.overdue} overdue</span>`
        : m.next_date
          ? `<span class="mono muted">${escapeHtml(m.next_date.slice(5))}</span>`
          : p.target_date
            ? `<span class="mono muted">${escapeHtml(String(p.target_date).slice(0, 10))}</span>`
            : `<span class="muted">—</span>`;

      const finiteBars = [];
      if (p.syllabus && p.syllabus.total > 0) {
        finiteBars.push(
          renderFractionBar("Syllabus", p.syllabus.covered, p.syllabus.total, "var(--bar-deep)")
        );
      }
      if (p.reading_register && p.reading_register.total > 0) {
        finiteBars.push(renderReadingRegisterBar(p.reading_register));
      }
      if (p.maturity && p.maturity.total > 0) {
        finiteBars.push(renderMaturityBar(p.maturity));
      }

      const inventoryHtml = finiteBars.length
        ? `<div class="ledger-finite-stack">${finiteBars.join("")}</div>`
        : m.open > 0
          ? `<span class="mono muted">${m.open} open deliverable${m.open === 1 ? "" : "s"}</span>`
          : `<span class="muted">${p.artifacts?.notes_count || 0} notes</span>`;

      const canExpand = Boolean(p.path && p.path.endsWith("PURSUIT.md"));
      const isOpen = canExpand && expandedPursuits.has(p.path);

      return `
        <tr class="${canExpand ? "pursuit-row" : ""}" ${canExpand ? `data-p-idx="${idx}" data-p-file="${escapeHtml(p.path)}" tabindex="0" role="button" aria-expanded="${isOpen}"` : ""}>
          <td class="ledger-p-name">
            ${canExpand ? `<span class="pursuit-chevron muted" aria-hidden="true">${isOpen ? "▾" : "▸"}</span> ` : ""}<strong>${escapeHtml(p.pursuit_id)}</strong>
            ${p.seasonal_role === "floor" ? `<span class="muted" style="font-size:11px;display:block;padding-left:14px;">Maintenance floor</span>` : ""}
          </td>
          <td class="ledger-p-next" title="${escapeHtml(nextEvent)}">${escapeHtml(nextEvent.slice(0, 88))}${nextEvent.length > 88 ? "…" : ""}</td>
          <td class="num">${dueCell}</td>
          <td class="ledger-p-inv">${inventoryHtml}</td>
        </tr>
        ${
          canExpand
            ? `<tr class="pursuit-expand" data-p-expand="${idx}" ${isOpen ? "" : "hidden"}><td colspan="4"><div class="skeleton" style="height:84px;"></div></td></tr>`
            : ""
        }`;
    })
    .join("");

  return `
    <table class="ledger-table ledger-deliverables">
      <thead>
        <tr>
          <th>Pursuit</th>
          <th>Next deliverable</th>
          <th class="num">Due</th>
          <th>Bounded inventory</th>
        </tr>
      </thead>
      <tbody>${body}</tbody>
    </table>
  `;
}

function renderExamPaceTable(checkpoints) {
  if (!checkpoints.length) {
    return `<p class="ledger-empty">No SRS exam checkpoints for this filter.</p>`;
  }

  const rows = checkpoints
    .map((cp, idx) => {
      const totalItems = Number(cp.items || 0);
      const started = Number(cp.started_items || 0);
      const paceMin = Number(cp.review_min_per_day || 0) + Number(cp.new_material_min_per_day || 0);
      const status = cp.status || "green";
      const fitText = status === "red" ? "Over budget" : status === "yellow" ? "Tight" : "Fits budget";
      const progressText = totalItems === 0
        ? "No items"
        : started === 0
          ? `0/${totalItems} started`
          : `${started}/${totalItems} · ${(Number(cp.readiness || 0) * 100).toFixed(0)}% recall`;

      return `
        <tr class="radar-row" data-cp-idx="${idx}" data-cp-pursuit="${escapeHtml(cp.pursuit_id)}" data-cp-event="${escapeHtml(cp.event)}" tabindex="0" role="button" aria-expanded="false">
          <td>
            <div class="radar-event">
              <span>${escapeHtml(cp.event)}</span>
              <span class="radar-pursuit">${escapeHtml(cp.pursuit_id)}${cp.gap_topics ? ` · ${cp.gap_topics} syllabus gaps` : ""}</span>
            </div>
          </td>
          <td class="mono muted">${escapeHtml((cp.date || "").slice(5))}</td>
          <td class="mono num">${paceMin.toFixed(0)}m/d</td>
          <td class="mono muted num">${escapeHtml(progressText)}</td>
          <td class="num" style="white-space:nowrap;">
            <span class="fit-badge"><span class="status-dot ${escapeHtml(status)}" aria-hidden="true"></span><span>${fitText}</span></span>
          </td>
        </tr>
        <tr class="readiness-expand" data-expand-idx="${idx}" hidden>
          <td colspan="5"><div class="skeleton" style="height:120px;"></div></td>
        </tr>`;
    })
    .join("");

  return `
    <table class="ledger-table radar-table">
      <thead>
        <tr>
          <th>Exam / Unit</th>
          <th>Due</th>
          <th class="num">Pace needed</th>
          <th class="num">Coverage</th>
          <th class="num">Budget fit</th>
        </tr>
      </thead>
      <tbody>${rows}</tbody>
    </table>
  `;
}

export function renderProgressView(root, { overview, telemetry, pursuit, onSelectPursuit, onOpenWhy, onRefreshOverview, onNotice }) {
  const allPursuits = overview.pursuits || [];
  const allProgress = overview.pursuit_progress || [];
  const primaryPursuits = allPursuits.filter(isPrimaryPursuit);
  const secondaryCount = Math.max(0, allPursuits.length - primaryPursuits.length);

  const visiblePills = showSecondaryPursuits ? allPursuits : primaryPursuits;
  const visibleProgress = pursuit !== "all" || showSecondaryPursuits
    ? allProgress
    : allProgress.filter(isPrimaryPursuit);

  const pursuitPills = [
    `<button type="button" class="pursuit-pill ${pursuit === "all" ? "active" : ""}" aria-pressed="${pursuit === "all"}" data-pursuit="all">Active focal</button>`,
    ...visiblePills.map((p) => {
      const active = pursuit.toLowerCase() === p.pursuit_id.toLowerCase();
      return `<button type="button" class="pursuit-pill ${active ? "active" : ""}" aria-pressed="${active}" data-pursuit="${escapeHtml(p.pursuit_id)}">${escapeHtml(p.pursuit_id)}</button>`;
    }),
    secondaryCount > 0
      ? `<button type="button" class="btn-ghost btn-sm" id="btnToggleSecondary">${showSecondaryPursuits ? "Hide floors &amp; interests" : `+${secondaryCount} floors &amp; interests`}</button>`
      : "",
  ].join("");

  const checkpoints = (overview.radar || {}).checkpoints || [];
  const weak = overview.weak_points || {};
  const weakConcepts = (weak.concepts || []).slice(0, 10);
  const suspects = (weak.suspects || []).slice(0, 5);
  const leeches = (weak.leeches || []).slice(0, 12);
  const activeWeakTab = weakTabChoice || (leeches.length > 0 && weakConcepts.length <= 1 ? "leeches" : "concepts");

  const renderWeakBody = (tab) => {
    if (tab === "leeches") {
      if (!leeches.length) return `<p class="ledger-empty">No high-lapse cards in this scope.</p>`;
      return `<ul class="weak-list">${leeches
        .map(
          (l) => `
          <li class="weak-item clickable" data-why-item="${escapeHtml(l.card_id)}" tabindex="0" role="button">
            <span class="weak-name" title="${escapeHtml(l.question)}">${escapeHtml(l.question)}</span>
            <span class="weak-stat">${l.lapses} lapses · ${l.reps} reps</span>
          </li>`
        )
        .join("")}</ul>`;
    }
    const conceptsHtml = weakConcepts.length
      ? `<ul class="weak-list">${weakConcepts
          .map(
            (c) => `
            <li class="weak-item ${c.card_id ? "clickable" : ""}" ${c.card_id ? `data-why-item="${escapeHtml(c.card_id)}" tabindex="0" role="button"` : ""}>
              <span class="weak-name" title="${escapeHtml(c.concept)}">${escapeHtml(basenameNote(c.concept))}</span>
              <span class="weak-stat">${c.lapses} lapses · ${(Number(c.again_rate || 0) * 100).toFixed(0)}% again</span>
            </li>`
          )
          .join("")}</ul>`
      : `<p class="ledger-empty">No concept-linked weakness signal yet.</p>`;
    const suspectsHtml = suspects.length
      ? `<div class="weak-subhead">Prerequisite suspects</div><ul class="weak-list">${suspects
          .map(
            (s) => `
            <li class="weak-item ${s.card_id ? "clickable" : ""}" ${s.card_id ? `data-why-item="${escapeHtml(s.card_id)}" tabindex="0" role="button"` : ""}>
              <span class="weak-name" title="${escapeHtml(s.concept)}">${escapeHtml(basenameNote(s.concept))}</span>
              <span class="weak-stat">${s.count} failure${s.count === 1 ? "" : "s"}</span>
            </li>`
          )
          .join("")}</ul>`
      : "";
    return conceptsHtml + suspectsHtml;
  };

  const telemetryBody = telemetry
    ? renderTelemetryStrip(telemetry)
    : `<div class="skeleton" style="height:128px;"></div>`;

  root.innerHTML = `
    <div class="ledger-shell">
      <div class="pursuit-bar" role="group" aria-label="Filter progress by pursuit">${pursuitPills}</div>

      <section class="ledger-section" aria-label="Last 7 days work and biogenic rhythm">
        <div class="ledger-sec-head">
          <h2 class="ledger-sec-title">Last 7 days</h2>
          <span class="panel-sub">Work bars (120m Study Minimum tick) beside band sleep, wake, HR min, nocturnal dip, and RMSSD</span>
        </div>
        <div id="telemetryMount">${telemetryBody}</div>
      </section>

      <hr class="ledger-rule">

      <section class="ledger-section" aria-label="Active pursuit deliverables and finite inventories">
        <div class="ledger-sec-head">
          <h2 class="ledger-sec-title">Active pursuits${overview.active_pursuit ? ` · ${escapeHtml(overview.active_pursuit)}` : ""}</h2>
          <span class="panel-sub">Click any pursuit to expand deliverables, notes, and checklist tasks</span>
        </div>
        ${renderDeliverablesTable(visibleProgress)}
      </section>

      <hr class="ledger-rule">

      <div class="ledger-columns ledger-columns-wide">
        <section aria-label="Exam study pace">
          <div class="ledger-sec-head">
            <h2 class="ledger-sec-title">Exam study pace</h2>
            <span class="panel-sub">Click a row for predicted recall curve</span>
          </div>
          ${renderExamPaceTable(checkpoints)}
        </section>

        <section aria-label="Weak points and leeches">
          <div class="ledger-sec-head">
            <h2 class="ledger-sec-title">Weak points</h2>
            <div class="weak-tabs" role="tablist">
              <button type="button" class="weak-tab ${activeWeakTab === "leeches" ? "active" : ""}" role="tab" aria-selected="${activeWeakTab === "leeches"}" data-weak-tab="leeches">Leeches (${leeches.length})</button>
              <button type="button" class="weak-tab ${activeWeakTab === "concepts" ? "active" : ""}" role="tab" aria-selected="${activeWeakTab === "concepts"}" data-weak-tab="concepts">Concepts (${weakConcepts.length})</button>
            </div>
          </div>
          <div id="weakBody">${renderWeakBody(activeWeakTab)}</div>
        </section>
      </div>
    </div>
  `;

  root.querySelectorAll("[data-pursuit]").forEach((btn) => {
    btn.addEventListener("click", () => onSelectPursuit(btn.dataset.pursuit));
  });

  root.querySelector("#btnToggleSecondary")?.addEventListener("click", () => {
    showSecondaryPursuits = !showSecondaryPursuits;
    renderProgressView(root, { overview, telemetry, pursuit, onSelectPursuit, onOpenWhy, onRefreshOverview, onNotice });
  });

  // Expandable Pursuit Deliverables & Tasks drawer
  const mountPursuitDrawer = async (file, cell, forceFetch = false) => {
    try {
      let detail = !forceFetch ? detailCache.get(file) : null;
      if (!detail) {
        detail = await api.pursuitDetail(file);
        detailCache.set(file, detail);
      }
      cell.innerHTML = renderPursuitDrawerHtml(detail);
      bindPursuitDrawerActions(file, detail, cell);
    } catch (err) {
      cell.innerHTML = `<div class="error-panel"><span>Failed to load deliverables: ${escapeHtml(err.message)}</span></div>`;
    }
  };

  const afterPursuitMutation = async (file, updatedDetail, cell, message) => {
    detailCache.set(file, updatedDetail);
    if (message) onNotice?.(message);
    await onRefreshOverview?.();
  };

  const bindPursuitDrawerActions = (file, detail, cell) => {
    const sha = detail.file_sha256;
    const msForm = cell.querySelector("[data-add-ms-form]");
    const taskForm = cell.querySelector("[data-add-task-form]");

    cell.querySelector("[data-toggle-add-ms]")?.addEventListener("click", () => {
      if (!msForm) return;
      if (taskForm) taskForm.hidden = true;
      msForm.hidden = !msForm.hidden;
      if (!msForm.hidden) {
        const dInput = msForm.querySelector('input[name="date"]');
        if (dInput && !dInput.value) dInput.value = overview.today || "";
        msForm.querySelector('input[name="event"]')?.focus();
      }
    });

    cell.querySelector("[data-toggle-add-task]")?.addEventListener("click", () => {
      if (!taskForm) return;
      if (msForm) msForm.hidden = true;
      taskForm.hidden = !taskForm.hidden;
      if (!taskForm.hidden) taskForm.querySelector('input[name="text"]')?.focus();
    });

    cell.querySelectorAll("[data-cancel-add]").forEach((btn) => {
      btn.addEventListener("click", () => {
        if (msForm) msForm.hidden = true;
        if (taskForm) taskForm.hidden = true;
      });
    });

    msForm?.addEventListener("submit", async (e) => {
      e.preventDefault();
      const fd = new FormData(msForm);
      try {
        const updated = await api.addMilestone({
          file,
          date: String(fd.get("date") || "").trim(),
          event: String(fd.get("event") || "").trim(),
          note: String(fd.get("note") || "").trim(),
          expected_sha: sha,
        });
        await afterPursuitMutation(file, updated, cell, "Milestone added.");
      } catch (err) {
        onNotice?.(err.message, true);
      }
    });

    taskForm?.addEventListener("submit", async (e) => {
      e.preventDefault();
      const fd = new FormData(taskForm);
      try {
        const updated = await api.addTask({
          file,
          text: String(fd.get("text") || "").trim(),
          expected_sha: sha,
        });
        await afterPursuitMutation(file, updated, cell, "Task added.");
      } catch (err) {
        onNotice?.(err.message, true);
      }
    });

    cell.querySelectorAll("[data-ms-settle]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        btn.disabled = true;
        try {
          const updated = await api.settleMilestone({
            file,
            index: Number(btn.dataset.msSettle),
            done: true,
            expected_sha: sha,
          });
          await afterPursuitMutation(file, updated, cell, "Milestone marked done.");
        } catch (err) {
          onNotice?.(err.message, true);
          btn.disabled = false;
        }
      });
    });

    cell.querySelectorAll("[data-ms-reopen]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        btn.disabled = true;
        try {
          const updated = await api.settleMilestone({
            file,
            index: Number(btn.dataset.msReopen),
            done: false,
            expected_sha: sha,
          });
          await afterPursuitMutation(file, updated, cell, "Milestone reopened.");
        } catch (err) {
          onNotice?.(err.message, true);
          btn.disabled = false;
        }
      });
    });

    cell.querySelectorAll("[data-ms-note]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const mIdx = Number(btn.dataset.msNote);
        const cur = (detail.milestones || []).find((m) => m.index === mIdx);
        const box = cell.querySelector(`[data-ms-note-box="${mIdx}"]`);
        if (!cur || !box) return;
        if (!box.hidden) {
          box.hidden = true;
          box.innerHTML = "";
          return;
        }
        box.hidden = false;
        box.innerHTML = `
          <form class="inline-note-form">
            <input type="text" class="inline-input" value="${escapeHtml(cur.note || "")}" placeholder="Short note (blank clears)…" aria-label="Milestone note">
            <button type="submit" class="btn-sm btn-primary">Save</button>
            <button type="button" class="btn-sm btn-ghost" data-cancel-note>Cancel</button>
          </form>
        `;
        const input = box.querySelector("input");
        input?.focus();
        input?.select();
        box.querySelector("[data-cancel-note]")?.addEventListener("click", () => {
          box.hidden = true;
          box.innerHTML = "";
        });
        box.querySelector("form")?.addEventListener("submit", async (e) => {
          e.preventDefault();
          const val = input ? input.value.trim() : "";
          try {
            const updated = await api.noteMilestone({
              file,
              index: mIdx,
              note: val,
              expected_sha: sha,
            });
            await afterPursuitMutation(file, updated, cell, val ? "Note saved." : "Note cleared.");
          } catch (err) {
            onNotice?.(err.message, true);
          }
        });
      });
    });

    cell.querySelectorAll("[data-ms-del]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        if (btn.dataset.armed !== "true") {
          btn.dataset.armed = "true";
          btn.textContent = "Confirm?";
          window.setTimeout(() => {
            if (btn.isConnected && btn.dataset.armed === "true") {
              btn.dataset.armed = "false";
              btn.textContent = "Del";
            }
          }, 3500);
          return;
        }
        btn.disabled = true;
        try {
          const updated = await api.deleteMilestone({
            file,
            index: Number(btn.dataset.msDel),
            expected_sha: sha,
          });
          await afterPursuitMutation(file, updated, cell, "Milestone deleted.");
        } catch (err) {
          onNotice?.(err.message, true);
          btn.disabled = false;
        }
      });
    });

    cell.querySelectorAll("[data-task-line]").forEach((chk) => {
      chk.addEventListener("change", async () => {
        chk.disabled = true;
        try {
          const updated = await api.toggleTask({
            file,
            line_no: Number(chk.dataset.taskLine),
            done: chk.checked,
            expected_sha: sha,
          });
          await afterPursuitMutation(file, updated, cell, chk.checked ? "Task completed." : "Task reopened.");
        } catch (err) {
          onNotice?.(err.message, true);
          chk.checked = !chk.checked;
          chk.disabled = false;
        }
      });
    });
  };

  const togglePursuitRow = async (row) => {
    const idx = row.dataset.pIdx;
    const file = row.dataset.pFile;
    const expandRow = root.querySelector(`[data-p-expand="${idx}"]`);
    if (!expandRow || !file) return;
    const opening = expandRow.hidden;
    expandRow.hidden = !opening;
    row.setAttribute("aria-expanded", String(opening));
    const chev = row.querySelector(".pursuit-chevron");
    if (chev) chev.textContent = opening ? "▾" : "▸";
    if (opening) {
      expandedPursuits.add(file);
      await mountPursuitDrawer(file, expandRow.querySelector("td"));
    } else {
      expandedPursuits.delete(file);
    }
  };

  root.querySelectorAll(".pursuit-row").forEach((row) => {
    row.addEventListener("click", () => togglePursuitRow(row));
    row.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        togglePursuitRow(row);
      }
    });
    // Hydrate any pursuit row that was already open prior to refresh
    const file = row.dataset.pFile;
    if (file && expandedPursuits.has(file)) {
      const expandRow = root.querySelector(`[data-p-expand="${row.dataset.pIdx}"]`);
      if (expandRow) {
        mountPursuitDrawer(file, expandRow.querySelector("td"), false);
      }
    }
  });

  const bindWeakClicks = () => {
    root.querySelectorAll("[data-why-item]").forEach((el) => {
      const open = () => onOpenWhy(el.dataset.whyItem);
      el.addEventListener("click", open);
      el.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          open();
        }
      });
    });
  };
  bindWeakClicks();

  root.querySelectorAll("[data-weak-tab]").forEach((btn) => {
    btn.addEventListener("click", () => {
      weakTabChoice = btn.dataset.weakTab;
      root.querySelectorAll("[data-weak-tab]").forEach((b) => {
        const isAct = b.dataset.weakTab === weakTabChoice;
        b.classList.toggle("active", isAct);
        b.setAttribute("aria-selected", String(isAct));
      });
      const wb = root.querySelector("#weakBody");
      if (wb) {
        wb.innerHTML = renderWeakBody(weakTabChoice);
        bindWeakClicks();
      }
    });
  });

  const toggleExpand = async (row) => {
    const idx = row.dataset.cpIdx;
    const pid = row.dataset.cpPursuit;
    const ev = row.dataset.cpEvent;
    const expandRow = root.querySelector(`[data-expand-idx="${idx}"]`);
    if (!expandRow) return;
    const opening = expandRow.hidden;
    expandRow.hidden = !opening;
    row.setAttribute("aria-expanded", String(opening));
    if (!opening) return;

    const cell = expandRow.querySelector("td");
    try {
      let data = readinessCache.get(pid);
      if (!data) {
        data = await api.readiness(pid);
        readinessCache.set(pid, data);
      }
      cell.innerHTML = renderReadinessSvg(data.checkpoints, ev, data.target_recall);
    } catch (err) {
      cell.innerHTML = `<div class="error-panel"><span>Failed to load curve: ${escapeHtml(err.message)}</span></div>`;
    }
  };

  root.querySelectorAll(".radar-row").forEach((row) => {
    row.addEventListener("click", () => toggleExpand(row));
    row.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        toggleExpand(row);
      }
    });
  });
}
