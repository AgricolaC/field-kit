/** Slice 1: Today Tactical Cockpit + Pursuit Filter + Radar/Readiness + Weak Points (Leeches & Concepts) + Pursuit Progress + 7d Telemetry. */

import { api } from "../lib/api.js";
import {
  renderFractionBar,
  renderMaturityBar,
  renderMaturityLegend,
  renderReadingRegisterBar,
  renderReadinessSvg,
  renderTelemetryStrip,
} from "../lib/charts.js";
import { escapeHtml } from "../lib/math.js";

const readinessCache = new Map();
let weakTabChoice = null; // null = auto-select ("leeches" | "concepts")

export function clearReadinessCache() {
  readinessCache.clear();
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

function countSummary(counts) {
  const order = ["card", "concept", "problem"];
  const parts = [];
  for (const k of order) {
    const n = Number((counts && counts[k]) || 0);
    if (n > 0) parts.push(`${n} ${k}${n === 1 ? "" : "s"}`);
  }
  return parts.length ? parts.join(" · ") : "nothing due";
}

function fitLabel(status) {
  if (status === "red") return "Over";
  if (status === "yellow") return "Tight";
  return "On track";
}

function pursuitKindLabel(kind) {
  if (kind === "biogenic") return "Biogenic / Habit";
  if (kind === "exam_course") return "Course / Exam";
  return "Research / Deliverable";
}

function renderPursuitProgressSection(progressRows, activePursuit) {
  const rows = progressRows || [];
  if (!rows.length) return "";

  const hasMaturity = rows.some((r) => r.maturity && r.maturity.total > 0);
  const body = rows
    .map((p) => {
      const bars = [];
      if (p.syllabus && p.syllabus.total > 0) {
        bars.push(
          renderFractionBar(
            "Syllabus notes",
            p.syllabus.covered,
            p.syllabus.total,
            "var(--bar-deep)",
            p.syllabus.gaps > 0 ? `${p.syllabus.gaps} gaps` : "complete"
          )
        );
      }
      if (p.maturity && p.maturity.total > 0) {
        bars.push(renderMaturityBar(p.maturity));
      }
      if (p.reading_register && p.reading_register.total > 0) {
        bars.push(renderReadingRegisterBar(p.reading_register));
      }
      if (p.milestones && p.milestones.total > 0) {
        const overdueNote = p.milestones.overdue > 0 ? `${p.milestones.overdue} overdue` : p.milestones.next_date ? `next ${p.milestones.next_date}` : "all done";
        bars.push(
          renderFractionBar(
            "Milestones",
            p.milestones.done,
            p.milestones.total,
            p.milestones.overdue > 0 ? "var(--warn)" : "var(--ok)",
            overdueNote
          )
        );
      }
      if (p.actions && p.actions.total > 0) {
        bars.push(
          renderFractionBar("Action checklist", p.actions.done, p.actions.total, "var(--accent)")
        );
      }
      if (p.kind === "biogenic" && p.wake_step_target) {
        bars.push(
          `<div class="bar-label-row"><span>Circadian walkback target</span><span class="mono"><strong>${escapeHtml(p.wake_step_target)}</strong> (see 7d Biogenic rhythm below)</span></div>`
        );
      }
      if (!bars.length) {
        bars.push(
          `<p class="panel-sub">No syllabus, SRS items, or milestones declared yet (${p.artifacts?.notes_count ?? 0} notes in folder).</p>`
        );
      }

      const metaParts = [];
      if (p.target_date) metaParts.push(`target ${p.target_date}`);
      if (p.artifacts && p.artifacts.notes_count > 0) {
        metaParts.push(`${p.artifacts.notes_count} notes (${p.artifacts.recent_7d_edits} edited 7d)`);
      }

      return `
        <div class="progress-row">
          <div class="progress-id">
            <div class="progress-title-line">
              <span class="progress-title">${escapeHtml(p.pursuit_id)}</span>
              <span class="progress-kind">${pursuitKindLabel(p.kind)}</span>
            </div>
            ${metaParts.length ? `<div class="panel-sub tabular">${escapeHtml(metaParts.join(" · "))}</div>` : ""}
            ${
              p.milestones && p.milestones.next_event
                ? `<div class="panel-sub" title="${escapeHtml(p.milestones.next_event)}">Next: ${escapeHtml(p.milestones.next_event.slice(0, 72))}${p.milestones.next_event.length > 72 ? "…" : ""}</div>`
                : ""
            }
          </div>
          <div class="progress-bars">${bars.join("")}</div>
        </div>
      `;
    })
    .join("");

  return `
    <section class="panel progress-section" aria-label="Pursuit progress across exams, research, and habits">
      <div class="panel-head">
        <h2>Pursuit Progress${activePursuit ? ` · ${escapeHtml(activePursuit)}` : ""}</h2>
        <span class="panel-sub">Syllabus coverage, item maturity, milestones, and deliverables</span>
      </div>
      ${hasMaturity ? `<div style="margin-bottom:10px;">${renderMaturityLegend()}</div>` : ""}
      <div class="progress-rows">${body}</div>
    </section>
  `;
}

export function renderTodayView(root, {
  overview,
  telemetry,
  pursuit,
  onSelectPursuit,
  onStartReview,
  onOpenWhy,
  onConfirmWeights,
  onNotice,
}) {
  const budget = overview.budget || {};
  const preview = overview.plan_preview || {};
  const session = overview.today_session;
  const radar = overview.radar || {};
  const weak = overview.weak_points || {};
  const pursuits = overview.pursuits || [];
  const progressRows = overview.pursuit_progress || [];

  const openCards = session ? session.open_cards : Number((preview.counts || {}).card || 0);
  const openAgent = session
    ? session.open_for_agent
    : Number((preview.counts || {}).concept || 0) + Number((preview.counts || {}).problem || 0);
  const exhausted = Boolean(budget.exhausted);

  const pursuitPills = [
    `<button type="button" class="pursuit-pill ${pursuit === "all" ? "active" : ""}" aria-pressed="${pursuit === "all"}" data-pursuit="all">All pursuits</button>`,
    ...pursuits.map((p) => {
      const active = pursuit.toLowerCase() === p.pursuit_id.toLowerCase();
      return `<button type="button" class="pursuit-pill ${active ? "active" : ""}" aria-pressed="${active}" data-pursuit="${escapeHtml(p.pursuit_id)}">${escapeHtml(p.pursuit_id)}</button>`;
    }),
  ].join("");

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

  const checkpoints = radar.checkpoints || [];
  const radarBody = checkpoints.length
    ? checkpoints
        .map((cp, idx) => {
          const rPct = `${(Number(cp.readiness || 0) * 100).toFixed(1)}%`;
          const status = cp.status || "green";
          return `
            <tr class="radar-row" data-cp-idx="${idx}" data-cp-pursuit="${escapeHtml(cp.pursuit_id)}" data-cp-event="${escapeHtml(cp.event)}" tabindex="0" role="button" aria-expanded="false">
              <td>
                <div class="radar-event">
                  <span>${escapeHtml(cp.event)}</span>
                  <span class="radar-pursuit">${escapeHtml(cp.pursuit_id)} · ${cp.items ?? 0} items${cp.gap_topics ? ` · ${cp.gap_topics} syllabus gaps` : ""}</span>
                </div>
              </td>
              <td class="mono muted">${escapeHtml(cp.date)}</td>
              <td class="num" title="Mean FSRS predicted recall at target date (unseen items = 0%)">${rPct}</td>
              <td class="num">${Number(cp.review_min_per_day || 0).toFixed(1)}m</td>
              <td class="num">${Number(cp.new_material_min_per_day || 0).toFixed(1)}m</td>
              <td style="text-align:right;white-space:nowrap;">
                <span class="fit-badge"><span class="status-dot ${escapeHtml(status)}" aria-hidden="true"></span><span>${fitLabel(status)}</span></span>
              </td>
            </tr>
            <tr class="readiness-expand" data-expand-idx="${idx}" hidden>
              <td colspan="6"><div class="skeleton" style="height:120px;"></div></td>
            </tr>
          `;
        })
        .join("")
    : `<tr><td colspan="6"><div class="empty-state">No exam checkpoints for this filter. See Pursuit Progress below for milestones and deliverables.</div></td></tr>`;

  const containers = radar.containers || {};
  const containerLine = Object.entries(containers)
    .map(([name, c]) => `${name} ${Number(c.demand || 0).toFixed(0)}/${Number(c.capacity || 0).toFixed(0)}m`)
    .join(" · ");

  // Weak Points: Leeches (high-lapse cards) + Weak Concepts & Prerequisite Suspects
  const weakConcepts = (weak.concepts || []).slice(0, 10);
  const suspects = (weak.suspects || []).slice(0, 5);
  const leeches = (weak.leeches || []).slice(0, 12);

  const activeWeakTab =
    weakTabChoice || (leeches.length > 0 && weakConcepts.length <= 1 ? "leeches" : "concepts");

  const renderWeakBody = (tab) => {
    if (tab === "leeches") {
      if (!leeches.length) {
        return `<div class="empty-state">No high-lapse cards in this scope yet.</div>`;
      }
      return `<ul class="weak-list">${leeches
        .map(
          (l) => `
          <li class="weak-item clickable" data-why-item="${escapeHtml(l.card_id)}" tabindex="0" role="button">
            <span class="weak-name" title="${escapeHtml(l.question)} (${escapeHtml(l.deck || l.doc_path || "")})">${escapeHtml(l.question)}</span>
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
      : `<div class="empty-state">No concept-linked weakness signal yet (run vault:learn on concept notes).</div>`;

    const suspectsHtml = suspects.length
      ? `<div class="weak-subhead">Prerequisite suspects</div>
         <ul class="weak-list">${suspects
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
    <div class="pursuit-bar" role="group" aria-label="Filter by pursuit">${pursuitPills}</div>

    <section class="focus-strip" aria-label="Today's study focus">
      <div class="focus-copy">
        <h1>${escapeHtml(overview.study_output || `Waking Day ${overview.today}`)}</h1>
        <div class="focus-meta">
          <span class="tabular"><strong>${Math.round(budget.done_minutes || 0)}</strong> of ${Math.round(budget.minutes || 0)} retrieval min (${escapeHtml(budget.source || "default")})</span>
          <span>Queue: <strong>${escapeHtml(session ? `${openCards} open card${openCards === 1 ? "" : "s"}` : countSummary(preview.counts))}</strong></span>
          ${openAgent > 0 ? `<span><strong>${openAgent}</strong> for <code>vault:learn</code></span>` : ""}
        </div>
      </div>
      <div class="focus-actions">
        ${
          exhausted
            ? `<button type="button" class="btn-primary" id="btnForceStart">Force Review</button>`
            : `<button type="button" class="btn-primary" id="btnStartReview">${session ? "Resume Review" : "Start Review"}</button>`
        }
        ${overview.sort_deck ? `<button type="button" id="btnStartSort">Sort ${escapeHtml(overview.sort_deck.split("::").pop())}</button>` : ""}
        ${
          session && openAgent > 0
            ? `<button type="button" class="btn-ghost" id="btnCopyHandoff" title="Copy vault:learn resume command">Copy vault:learn cmd</button>`
            : ""
        }
      </div>
    </section>

    ${warnings.length ? `<div class="inline-warnings">${warnings.join("")}</div>` : ""}

    <div class="today-grid">
      <section class="panel" aria-label="Checkpoint feasibility radar">
        <div class="panel-head">
          <h2>Checkpoint Radar</h2>
          <span class="panel-sub">Predicted recall at target date (click row for curve)</span>
        </div>
        <table class="radar-table">
          <thead>
            <tr>
              <th>Checkpoint</th>
              <th>Date</th>
              <th class="num" title="Mean FSRS predicted recall at checkpoint date">Recall</th>
              <th class="num">Rev/d</th>
              <th class="num">New/d</th>
              <th style="text-align:right;">Fit</th>
            </tr>
          </thead>
          <tbody>${radarBody}</tbody>
        </table>
        <div class="radar-footer tabular">
          <span>Total: ${Number((radar.total || {}).review_min_per_day || 0).toFixed(1)}m rev/d · ${Number((radar.total || {}).new_material_min_per_day || 0).toFixed(1)}m new/d</span>
          <span>${escapeHtml(containerLine || `Available retrieval: ${Number(radar.available || 0).toFixed(0)}m/d`)}</span>
        </div>
      </section>

      <section class="panel" aria-label="Weak points and high-lapse cards">
        <div class="panel-head">
          <h2>Weak Points</h2>
          <div class="seg-toggle" role="group" aria-label="Weak point view">
            <button type="button" class="${activeWeakTab === "leeches" ? "active" : ""}" aria-pressed="${activeWeakTab === "leeches"}" data-weak-tab="leeches">Leeches (${leeches.length})</button>
            <button type="button" class="${activeWeakTab === "concepts" ? "active" : ""}" aria-pressed="${activeWeakTab === "concepts"}" data-weak-tab="concepts">Concepts (${weakConcepts.length})</button>
          </div>
        </div>
        <div id="weakPointsBody">${renderWeakBody(activeWeakTab)}</div>
      </section>
    </div>

    ${renderPursuitProgressSection(progressRows, overview.active_pursuit)}

    <section class="panel telemetry-section" aria-label="Seven day telemetry actuals">
      <div class="panel-head">
        <h2>Last 7 Days</h2>
        <span class="panel-sub tabular">Today: ${overview.day_study?.reviews ?? 0} reviews · ${Math.round(overview.day_study?.minutes ?? 0)} min retrieval (${escapeHtml(overview.day_shape?.profile || "study")} / ${escapeHtml(overview.day_shape?.load || "cruise")})</span>
      </div>
      <div id="telemetryMount">${telemetryBody}</div>
    </section>
  `;

  const wireWhyClickables = (scopeEl) => {
    scopeEl.querySelectorAll("[data-why-item]").forEach((el) => {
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
  wireWhyClickables(root);

  root.querySelectorAll("[data-weak-tab]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const next = btn.dataset.weakTab;
      weakTabChoice = next;
      root.querySelectorAll("[data-weak-tab]").forEach((b) => {
        const isAct = b.dataset.weakTab === next;
        b.classList.toggle("active", isAct);
        b.setAttribute("aria-pressed", String(isAct));
      });
      const bodyEl = root.querySelector("#weakPointsBody");
      if (bodyEl) {
        bodyEl.innerHTML = renderWeakBody(next);
        wireWhyClickables(bodyEl);
      }
    });
  });

  root.querySelectorAll("[data-pursuit]").forEach((btn) => {
    btn.addEventListener("click", () => onSelectPursuit(btn.dataset.pursuit));
  });

  root.querySelector("#btnStartReview")?.addEventListener("click", () =>
    onStartReview({ mode: "auto", force: false })
  );
  root.querySelector("#btnForceStart")?.addEventListener("click", () =>
    onStartReview({ mode: "auto", force: true })
  );
  root.querySelector("#btnStartSort")?.addEventListener("click", () =>
    onStartReview({ mode: "sort" })
  );
  root.querySelector("#btnConfirmWeights")?.addEventListener("click", onConfirmWeights);
  root.querySelector("#btnCopyHandoff")?.addEventListener("click", async () => {
    if (!session) return;
    try {
      await navigator.clipboard.writeText(session.handoff_command);
      onNotice(`Copied: ${session.handoff_command}`);
    } catch {
      onNotice(session.handoff_command);
    }
  });

  const toggleRow = async (row) => {
    const idx = row.dataset.cpIdx;
    const pid = row.dataset.cpPursuit;
    const evName = row.dataset.cpEvent;
    const expand = root.querySelector(`[data-expand-idx="${idx}"]`);
    if (!expand) return;
    const opening = expand.hidden;
    expand.hidden = !opening;
    row.setAttribute("aria-expanded", String(opening));
    if (!opening) return;

    const cell = expand.querySelector("td");
    if (readinessCache.has(pid)) {
      const cached = readinessCache.get(pid);
      cell.innerHTML = renderReadinessSvg(cached.checkpoints, evName, cached.target_recall);
      return;
    }
    try {
      const res = await api.readiness(pid);
      readinessCache.set(pid, res);
      cell.innerHTML = renderReadinessSvg(res.checkpoints || [], evName, res.target_recall);
    } catch (err) {
      cell.innerHTML = `<div class="error-panel"><span>${escapeHtml(err.message)}</span></div>`;
    }
  };

  root.querySelectorAll(".radar-row").forEach((row) => {
    row.addEventListener("click", () => toggleRow(row));
    row.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        toggleRow(row);
      }
    });
  });
}
