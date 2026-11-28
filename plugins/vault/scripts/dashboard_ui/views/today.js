/** Today View — Editorial Ledger (ADR-0048, ADR-0049).
 * One-screen Operate surface: today's study output, 120m Study Minimum mode bar,
 * interactive external hard deadlines (<=14d), biogenic readiness, and promoted 3-day floor alerts.
 */

import { api } from "../lib/api.js";
import { escapeHtml } from "../lib/math.js";

const HR_MIN_TIP = "Lowest 5-minute rolling heart rate during sleep. Lower means better recovery; +4 to +8 bpm above your baseline signals fatigue, late food, or illness.";
const RMSSD_TIP = "Heart-rate variability during sleep (parasympathetic/vagal recovery). Higher relative to your 7-day baseline means well-recovered; withheld when noisy.";

function num(v) {
  const n = Number(v);
  return Number.isFinite(n) ? n : null;
}

function mins(v) {
  const n = num(v);
  return n === null ? "—" : `${Math.round(n)}m`;
}

function trendList(items, field, unit) {
  const parts = (Array.isArray(items) ? items : [])
    .map((it) => ({ date: it?.date || "", v: num(it?.[field]) }))
    .filter((p) => p.v !== null)
    .map((p) => `<span title="${escapeHtml(p.date)}">${Math.round(p.v)}</span>`);
  return parts.length ? `${parts.join(" · ")} ${unit}` : "—";
}

function obsidianUrl(vaultName, relPath) {
  if (!vaultName || !relPath) return "";
  return `obsidian://open?vault=${encodeURIComponent(vaultName)}&file=${encodeURIComponent(relPath)}`;
}

function renderFloorBanner(floors) {
  if (!floors.length) return "";
  const items = floors
    .map(
      (f) => `
      <li class="ledger-alert-item">
        <strong>${escapeHtml(f.label || f.id || "Floor")}</strong>
        <span class="muted">${escapeHtml(f.detail || "Broken 3 consecutive days")}</span>
      </li>`
    )
    .join("");
  return `
    <section class="ledger-alert" role="alert" aria-label="Chassis floors broken three days running">
      <div class="ledger-alert-head">
        <span class="status-dot red" aria-hidden="true"></span>
        <span>${floors.length} chassis floor${floors.length === 1 ? "" : "s"} broken 3 days running</span>
      </div>
      <ul class="ledger-alert-list">${items}</ul>
    </section>
  `;
}

export function renderTodayView(root, { overview, onStartReview, onConfirmWeights, onRefreshOverview, onNotice }) {
  const cockpit = overview.cockpit || {};
  const study = cockpit.study_output || {};
  const modes = cockpit.mode_budget || {};
  const bio = cockpit.biogenic_readiness || {};
  const deadlines = Array.isArray(cockpit.hard_deadlines_14d) ? cockpit.hard_deadlines_14d : [];
  const brokenFloors = Array.isArray(cockpit.broken_floors_3d) ? cockpit.broken_floors_3d : [];

  const budget = overview.budget || {};
  const session = overview.today_session;
  const exhausted = Boolean(budget.exhausted);
  const openCards = num(study.open_cards) ?? 0;
  const openAgent = num(study.open_for_agent) ?? 0;
  const doneMin = num(study.done_minutes) ?? 0;
  const remMin = num(study.remaining_minutes) ?? 0;
  const retBudget = Math.round(doneMin + remMin);

  const containers = modes.containers || {};
  const cDeep = containers.deep || {};
  const cRet = containers.retrieval || {};
  const cBuild = containers.build || {};
  const cMaint = containers.maintenance || {};
  const studyMin = Math.max(1, num(modes.study_minimum) ?? 120);
  const studyActual = num(modes.study_actual) ?? 0;
  const totalBudget = Math.max(
    studyMin,
    num(modes.total_minutes) ?? 0,
    (num(cDeep.actual) ?? 0) + (num(cRet.actual) ?? 0) + (num(cBuild.actual) ?? 0) + (num(cMaint.actual) ?? 0)
  );

  const segs = [
    { key: "deep", label: "Deep", a: num(cDeep.actual) ?? 0, b: num(cDeep.budget) ?? 0, color: "var(--bar-deep)" },
    { key: "retrieval", label: "Retrieval", a: num(cRet.actual) ?? 0, b: num(cRet.budget) ?? 0, color: "var(--bar-retrieval)" },
    { key: "build", label: "Build", a: num(cBuild.actual) ?? 0, b: num(cBuild.budget) ?? 0, color: "var(--bar-build)" },
    { key: "maintenance", label: "Maint.", a: num(cMaint.actual) ?? 0, b: num(cMaint.budget) ?? 0, color: "var(--bar-maintenance)" },
  ];
  const barSegs = segs
    .filter((s) => s.a > 0)
    .map((s) => {
      const w = Math.min(100, (s.a / totalBudget) * 100);
      return `<div class="ledger-seg" style="width:${w.toFixed(2)}%;background:${s.color}" title="${s.label}: ${Math.round(s.a)} / ${Math.round(s.b)}m"></div>`;
    })
    .join("");
  const refPct = Math.min(98, (studyMin / totalBudget) * 100);
  const unverified = num(modes.unverified_deep) ?? 0;

  const ctaLabel = exhausted
    ? `Force Review <kbd>R</kbd>`
    : session
      ? `Resume Review <kbd>R</kbd>`
      : `Start Review <kbd>R</kbd>`;

  const headline = (study.text || "").trim() || `Waking Day ${overview.today}`;

  const shownDeadlines = deadlines.slice(0, 6);
  const deadlineRows = shownDeadlines.length
    ? `
      <table class="ledger-table">
        <tbody>
          ${shownDeadlines
            .map((d, idx) => {
              const days = num(d.days_until);
              const when = days === 0 ? "today" : days === null ? "—" : `in ${Math.round(days)}d`;
              const editable = d.milestone_index != null && d.file && d.file.endsWith("PURSUIT.md");
              const obsLink = obsidianUrl(d.vault_name, d.file);
              const noteHtml = d.note ? `<div class="dl-note-text">${escapeHtml(d.note)}</div>` : "";
              const actionsHtml = editable
                ? `
                  <div class="dl-actions">
                    <button type="button" class="btn-inline" data-dl-settle="${idx}" title="Mark milestone done">Done</button>
                    <button type="button" class="btn-inline" data-dl-note="${idx}" title="Add or edit a 1-line note">${d.note ? "Edit note" : "Note"}</button>
                    <button type="button" class="btn-inline btn-inline-danger" data-dl-del="${idx}" title="Remove milestone">Del</button>
                    ${obsLink ? `<a class="btn-inline" href="${obsLink}" title="Open PURSUIT.md in Obsidian">↗</a>` : ""}
                  </div>`
                : obsLink
                  ? `<div class="dl-actions"><a class="btn-inline" href="${obsLink}" title="Open in Obsidian">↗</a></div>`
                  : "";
              return `
                <tr class="dl-row-main" data-dl-idx="${idx}">
                  <td class="mono muted ledger-when">${escapeHtml(when)}</td>
                  <td class="ledger-dl-title">
                    <div>${escapeHtml(d.title || "")}</div>
                    ${noteHtml}
                    <div class="dl-note-editor" data-dl-editor="${idx}" hidden></div>
                  </td>
                  <td class="num ledger-dl-meta">
                    <div class="mono muted ledger-dl-pid">${escapeHtml(d.pursuit_id || "")}</div>
                    ${actionsHtml}
                  </td>
                </tr>`;
            })
            .join("")}
        </tbody>
      </table>`
    : `<p class="ledger-empty">No external hard deadlines in the next 14 days.</p>`;

  const sleepH = num(bio.latest_sleep_hours);
  const eff = num(bio.sleep_efficiency);
  const sleepText = sleepH === null ? "—" : `${sleepH.toFixed(1)} h${eff === null ? "" : ` · ${Math.round(eff * 100)}%`}`;
  const wakeText = bio.latest_wake_time ? escapeHtml(bio.latest_wake_time) : "—";
  const targetText = bio.wake_step_target ? escapeHtml(bio.wake_step_target) : "unset";

  const warnings = [];
  if (overview.weights_stale) {
    const label = overview.weights_age_days == null
      ? "Study weights never confirmed"
      : `Study weights confirmed ${Math.round(overview.weights_age_days)}d ago`;
    warnings.push(
      `<span class="warning-item"><span>${escapeHtml(label)}</span><button type="button" class="btn-sm" id="btnConfirmWeights">Confirm</button></span>`
    );
  }
  for (const w of overview.warnings || []) {
    warnings.push(`<span class="warning-item">${escapeHtml(w)}</span>`);
  }

  root.innerHTML = `
    <div class="ledger-shell">
      ${renderFloorBanner(brokenFloors)}

      <section class="ledger-hero" aria-label="Today's study output and mode budget">
        <div class="ledger-hero-row">
          <div class="ledger-hero-copy">
            <h1 class="ledger-title">${escapeHtml(headline)}</h1>
            <div class="ledger-metrics tabular">
              <span>Queue <strong>${openCards} card${openCards === 1 ? "" : "s"}${openAgent > 0 ? ` · ${openAgent} vault:learn` : ""}</strong></span>
              <span>Retrieval <strong>${Math.round(doneMin)} / ${retBudget}m</strong></span>
              <span>Study Minimum <strong>${Math.round(studyActual)} / ${Math.round(studyMin)}m</strong></span>
              <span class="mono muted">${escapeHtml(modes.profile || "study")} · ${escapeHtml(modes.load || "cruise")}</span>
            </div>
          </div>
          <div class="ledger-hero-actions">
            <button type="button" class="btn-primary" id="btnStartReview" data-force="${exhausted ? "true" : "false"}">${ctaLabel}</button>
            ${overview.sort_deck ? `<button type="button" id="btnStartSort">Sort ${escapeHtml(overview.sort_deck.split("::").pop())}</button>` : ""}
            ${session && openAgent > 0 ? `<button type="button" class="btn-ghost btn-sm" id="btnCopyHandoff">Copy vault:learn</button>` : ""}
          </div>
        </div>

        <div class="ledger-bar-wrap" title="Vertical tick marks ${Math.round(studyMin)}m Study Minimum">
          <div class="ledger-bar" role="img" aria-label="Mode budget: Deep ${Math.round(cDeep.actual || 0)}m, Retrieval ${Math.round(cRet.actual || 0)}m, Build ${Math.round(cBuild.actual || 0)}m">
            ${barSegs}
          </div>
          <div class="ledger-ref" style="left:${refPct.toFixed(1)}%"></div>
        </div>

        <div class="ledger-legend tabular">
          ${segs
            .filter((s) => s.b > 0 || s.a > 0)
            .map(
              (s) => `<span><span class="ledger-dot" style="background:${s.color}"></span>${s.label} ${mins(s.a)}/${mins(s.b)}</span>`
            )
            .join("")}
          ${unverified > 0 ? `<span class="muted">· ${mins(unverified)} unverified AI</span>` : ""}
          <span class="ledger-legend-end muted">Tick = ${Math.round(studyMin)}m floor</span>
        </div>
      </section>

      <hr class="ledger-rule">

      <div class="ledger-columns">
        <section aria-label="External hard deadlines within 14 days">
          <h2 class="ledger-sec-title">Hard deadlines (next 14 days)</h2>
          ${deadlineRows}
        </section>

        <section aria-label="Biogenic readiness and chassis floors">
          <h2 class="ledger-sec-title">Biogenic readiness</h2>
          <dl class="ledger-kv">
            <div class="ledger-kv-row"><dt>Wake vs target</dt><dd class="mono">${wakeText} <span class="muted">/ ${targetText}</span></dd></div>
            <div class="ledger-kv-row"><dt>Sleep</dt><dd class="mono">${sleepText}</dd></div>
            <div class="ledger-kv-row"><dt><span class="term-hint" title="${escapeHtml(HR_MIN_TIP)}">Night HR min (3d)</span></dt><dd class="mono">${trendList(bio.hr_min_3d, "bpm", "bpm")}</dd></div>
            <div class="ledger-kv-row"><dt><span class="term-hint" title="${escapeHtml(RMSSD_TIP)}">RMSSD (3d)</span></dt><dd class="mono">${trendList(bio.rmssd_3d, "ms", "ms")}</dd></div>
          </dl>
          ${
            !brokenFloors.length
              ? `<div class="ledger-floor-ok"><span class="status-dot green" aria-hidden="true"></span><span>All 5 chassis floors holding (0 broken ≥3d)</span></div>`
              : ""
          }
        </section>
      </div>

      ${warnings.length ? `<div class="inline-warnings" style="margin-top:16px;">${warnings.join("")}</div>` : ""}
    </div>
  `;

  root.querySelector("#btnStartReview")?.addEventListener("click", (e) => {
    const force = e.currentTarget.dataset.force === "true";
    onStartReview({ mode: "auto", force });
  });
  root.querySelector("#btnStartSort")?.addEventListener("click", () => {
    onStartReview({ mode: "sort", deck: overview.sort_deck });
  });
  root.querySelector("#btnCopyHandoff")?.addEventListener("click", async () => {
    const cmd = session?.handoff_command || "vault:learn (session)";
    try {
      await navigator.clipboard.writeText(cmd);
      onNotice?.(`Copied: ${cmd}`);
    } catch (_) {
      onNotice?.(`Run in chat: ${cmd}`);
    }
  });
  root.querySelector("#btnConfirmWeights")?.addEventListener("click", () => onConfirmWeights?.());

  // Inline milestone actions on Hard Deadlines
  root.querySelectorAll("[data-dl-settle]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const d = shownDeadlines[Number(btn.dataset.dlSettle)];
      if (!d) return;
      btn.disabled = true;
      try {
        await api.settleMilestone({
          file: d.file,
          index: d.milestone_index,
          done: true,
          expected_sha: d.file_sha256,
        });
        onNotice?.(`Settled: ${d.title}`);
        await onRefreshOverview?.();
      } catch (err) {
        onNotice?.(err.message, true);
        btn.disabled = false;
      }
    });
  });

  root.querySelectorAll("[data-dl-note]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const idx = Number(btn.dataset.dlNote);
      const d = shownDeadlines[idx];
      const box = root.querySelector(`[data-dl-editor="${idx}"]`);
      if (!d || !box) return;
      if (!box.hidden) {
        box.hidden = true;
        box.innerHTML = "";
        return;
      }
      box.hidden = false;
      box.innerHTML = `
        <form class="inline-note-form">
          <input type="text" class="inline-input" value="${escapeHtml(d.note || "")}" placeholder="Short note on this deliverable (blank clears)…" aria-label="Milestone note">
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
          await api.noteMilestone({
            file: d.file,
            index: d.milestone_index,
            note: val,
            expected_sha: d.file_sha256,
          });
          onNotice?.(val ? "Milestone note saved." : "Milestone note cleared.");
          await onRefreshOverview?.();
        } catch (err) {
          onNotice?.(err.message, true);
        }
      });
    });
  });

  root.querySelectorAll("[data-dl-del]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const idx = Number(btn.dataset.dlDel);
      const d = shownDeadlines[idx];
      if (!d) return;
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
        await api.deleteMilestone({
          file: d.file,
          index: d.milestone_index,
          expected_sha: d.file_sha256,
        });
        onNotice?.(`Deleted milestone: ${d.title}`);
        await onRefreshOverview?.();
      } catch (err) {
        onNotice?.(err.message, true);
        btn.disabled = false;
      }
    });
  });
}
