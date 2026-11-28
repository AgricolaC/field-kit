/** Semantic SVG visualizations inheriting Warm Studio CSS tokens. */

import { escapeHtml } from "./math.js";

export function renderReadinessSvg(checkpoints, targetEvent = null, targetRecall = 0.9) {
  const list = checkpoints || [];
  const cp =
    (targetEvent && list.find((c) => c.event === targetEvent && Array.isArray(c.readiness) && c.readiness.length > 0)) ||
    list.find((c) => Array.isArray(c.readiness) && c.readiness.length > 0);
  if (!cp) {
    return `<div class="empty-state">No readiness trajectory points available for this checkpoint.</div>`;
  }
  const pts = cp.readiness;
  const goal = Math.max(0.1, Math.min(0.99, Number(targetRecall || 0.9)));
  const W = 560;
  const H = 154;
  const pad = { top: 14, right: 18, bottom: 26, left: 42 };
  const innerW = W - pad.left - pad.right;
  const innerH = H - pad.top - pad.bottom;

  const xOf = (i) =>
    pts.length === 1 ? pad.left + innerW / 2 : pad.left + (i / (pts.length - 1)) * innerW;
  const yOf = (val) => {
    const clamped = Math.max(0, Math.min(1, Number(val || 0)));
    return pad.top + (1 - clamped) * innerH;
  };

  const pathD = pts
    .map((p, i) => `${i === 0 ? "M" : "L"}${xOf(i).toFixed(1)},${yOf(p.mean_recall).toFixed(1)}`)
    .join(" ");

  const yTicks = Array.from(new Set([0, 0.5, goal, 1.0])).sort((a, b) => a - b);
  const grid = yTicks
    .map((v) => {
      const y = yOf(v).toFixed(1);
      const isTarget = Math.abs(v - goal) < 1e-6;
      return `
        <line x1="${pad.left}" y1="${y}" x2="${W - pad.right}" y2="${y}"
              stroke="${isTarget ? "var(--ok)" : "var(--border)"}"
              stroke-dasharray="${isTarget ? "4 3" : "none"}"
              stroke-opacity="${isTarget ? "0.8" : "0.7"}" stroke-width="1" />
        <text x="${pad.left - 8}" y="${Number(y) + 3.5}" text-anchor="end"
              fill="${isTarget ? "var(--ok)" : "var(--text-muted)"}" font-size="10" font-family="var(--font-mono)">${Math.round(v * 100)}%</text>
      `;
    })
    .join("");

  const labelIdx = new Set([0, Math.floor((pts.length - 1) / 2), pts.length - 1]);
  const xLabels = Array.from(labelIdx)
    .map((i) => {
      const x = xOf(i).toFixed(1);
      const label = (pts[i].date || "").slice(5);
      return `<text x="${x}" y="${H - 6}" text-anchor="middle" fill="var(--text-muted)" font-size="10" font-family="var(--font-mono)">${escapeHtml(label)}</text>`;
    })
    .join("");

  const dots = pts
    .filter((_, i) => pts.length <= 16 || i === 0 || i === pts.length - 1 || i % Math.ceil(pts.length / 10) === 0)
    .map((p) => {
      const idx = pts.indexOf(p);
      const pct = (Number(p.mean_recall || 0) * 100).toFixed(1);
      return `<circle cx="${xOf(idx).toFixed(1)}" cy="${yOf(p.mean_recall).toFixed(1)}" r="3" fill="var(--accent)">
        <title>${escapeHtml(p.date)}: ${pct}% predicted recall (${p.items ?? 0} items)</title>
      </circle>`;
    })
    .join("");

  const startPct = (Number(pts[0].mean_recall || 0) * 100).toFixed(0);
  const endPct = (Number(pts[pts.length - 1].mean_recall || 0) * 100).toFixed(0);

  return `
    <div class="readiness-wrap">
      <div class="panel-sub" style="margin-bottom:6px;display:flex;justify-content:space-between;">
        <span>${escapeHtml(cp.event)} · predicted recall (target ${Math.round(goal * 100)}%)</span>
        <span class="tabular">${startPct}% → ${endPct}% (${pts[0].date} to ${pts[pts.length - 1].date})</span>
      </div>
      <svg class="readiness-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="Predicted recall trajectory for ${escapeHtml(cp.event)}">
        ${grid}
        <path d="${pathD}" fill="none" stroke="var(--accent)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" />
        ${dots}
        ${xLabels}
      </svg>
    </div>
  `;
}

const SEGMENTS = [
  { key: "deep", label: "Deep", color: "var(--bar-deep)" },
  { key: "retrieval", label: "Retrieval", color: "var(--bar-retrieval)" },
  { key: "build", label: "Build", color: "var(--bar-build)" },
  { key: "maintenance", label: "Maintenance", color: "var(--bar-maintenance)" },
  { key: "unverified_deep", label: "Unverified AI", color: "var(--bar-unverified)" },
];

function hasConfirmed(confirmed) {
  if (!confirmed) return false;
  return ["deep", "retrieval", "build", "maintenance"].some((k) => Number(confirmed[k] || 0) > 0);
}

export function renderTelemetryStrip(telemetry) {
  const days = telemetry?.days || [];
  if (!days.length) {
    return `<div class="empty-state">No telemetry days available.</div>`;
  }

  // Prefer operator-confirmed journal actuals over draft spans when confirmed entries exist.
  const parsed = days.map((d) => {
    const confirmed = hasConfirmed(d.confirmed_actuals);
    const src = confirmed
      ? {
          deep: Number(d.confirmed_actuals.deep || 0),
          retrieval: Number(d.confirmed_actuals.retrieval ?? d.retrieval_minutes ?? 0),
          build: Number(d.confirmed_actuals.build || 0),
          maintenance: Number(d.confirmed_actuals.maintenance || 0),
          unverified_deep: 0,
        }
      : d.span_actuals || {
          deep: 0,
          retrieval: Number(d.retrieval_minutes || 0),
          build: 0,
          maintenance: 0,
          unverified_deep: 0,
        };
    const vals = {};
    let sum = 0;
    for (const seg of SEGMENTS) {
      const v = Math.max(0, Number(src[seg.key] || 0));
      vals[seg.key] = v;
      sum += v;
    }
    const sourceLabel = confirmed ? "confirmed" : d.span_actuals ? "draft" : "srs";
    return { ...d, vals, total: sum, sourceLabel };
  });

  const maxTotal = Math.max(150, ...parsed.map((p) => p.total));
  const refPct = Math.min(96, (120 / maxTotal) * 100);

  const legend = SEGMENTS.map(
    (s) => `<span class="tel-legend-item"><span class="tel-swatch" style="background:${s.color}"></span>${s.label}</span>`
  ).join("");

  const rows = parsed
    .slice()
    .reverse()
    .map((d) => {
      const segs = SEGMENTS.map((s) => {
        const w = (d.vals[s.key] / maxTotal) * 100;
        if (w <= 0) return "";
        return `<div class="tel-seg" style="width:${w.toFixed(2)}%;background:${s.color}" title="${s.label}: ${d.vals[s.key].toFixed(0)} min (${d.sourceLabel})"></div>`;
      }).join("");
      const isToday = d.date === telemetry.today;
      const summary = SEGMENTS.filter((s) => d.vals[s.key] > 0)
        .map((s) => `${s.label} ${Math.round(d.vals[s.key])}m`)
        .join(", ");
      const totalLabel = d.total > 0 ? `${(d.total / 60).toFixed(1)}h` : "0h";
      const revSuffix = d.reviews > 0 ? ` · ${d.reviews} rev` : "";
      return `
        <div class="tel-row">
          <span class="mono ${isToday ? "" : "muted"}">${escapeHtml(d.date.slice(5))}${isToday ? " ·" : ""}</span>
          <div class="tel-track-wrap">
            <div class="tel-track" role="img" aria-label="${escapeHtml(d.date)} (${d.sourceLabel}): ${escapeHtml(summary || "no minutes logged")}">${segs}</div>
            <div class="tel-ref-line" style="left:${refPct.toFixed(1)}%" title="120m Study Minimum"></div>
          </div>
          <span class="tel-meta mono" title="Source: ${escapeHtml(d.sourceLabel)}${escapeHtml(revSuffix)}">${escapeHtml(totalLabel)}</span>
        </div>
      `;
    })
    .join("");

  const bio = telemetry?.biogenic || {};
  const sleepDays = (bio.sleep_days || []).slice().reverse();
  const latestSri = sleepDays.map((s) => s.sri).find((v) => v != null) ?? null;
  const bioRows = sleepDays
    .map((s) => {
      const sleepTxt = s.sleep_hours != null ? `${Number(s.sleep_hours).toFixed(1)}h` : "—";
      const wakeTxt = s.wake_time ? s.wake_time : "—";
      const hrTxt = s.hr_min_bpm != null ? `${Math.round(Number(s.hr_min_bpm))}` : "—";
      const dipTxt = s.dip_pct != null ? `${Math.round(Number(s.dip_pct))}%` : "—";
      const hrvTxt = s.rmssd_ms != null ? `${Math.round(Number(s.rmssd_ms))}ms` : "—";
      return `
        <div class="bio7-row mono">
          <span class="muted">${escapeHtml((s.date || "").slice(5))}</span>
          <span>${escapeHtml(sleepTxt)}</span>
          <span class="muted">${escapeHtml(wakeTxt)}</span>
          <span>${escapeHtml(hrTxt)}</span>
          <span>${escapeHtml(dipTxt)}</span>
          <span class="num">${escapeHtml(hrvTxt)}</span>
        </div>`;
    })
    .join("");

  const footParts = [];
  if (bio.wake_step_target) footParts.push(`Target wake ${escapeHtml(bio.wake_step_target)}`);
  if (bio.avg_sleep_hours != null) footParts.push(`avg ${bio.avg_sleep_hours}h`);
  if (latestSri != null) footParts.push(`SRI ${Math.round(Number(latestSri))}/100`);

  const bioTable = `
    <div class="bio7-panel">
      <div class="bio7-row bio7-head muted">
        <span>Day</span>
        <span>Sleep</span>
        <span>Wake</span>
        <span class="term-hint" title="Lowest 5-min rolling heart rate during sleep (bpm)">HR</span>
        <span class="term-hint" title="Nocturnal HR dip vs daytime mean (~10-20% healthy; late food flattens it)">Dip</span>
        <span class="num term-hint" title="Sleep HRV (RMSSD, ms) — parasympathetic recovery">RMSSD</span>
      </div>
      ${bioRows || `<p class="ledger-empty">No band or journal sleep data in trailing 7 days.</p>`}
      ${footParts.length ? `<div class="bio7-foot muted mono">${footParts.join(" · ")}</div>` : ""}
    </div>
  `;

  const note = (telemetry.limitations || [])
    .map((l) => `<p class="tel-footnote">${escapeHtml(l)}</p>`)
    .join("");

  return `
    <div class="tel-legend">${legend}<span class="tel-legend-item muted" style="margin-left:auto;">Tick = 120m floor</span></div>
    <div class="tel-dual-grid">
      <div class="tel-rows">${rows}</div>
      ${bioTable}
    </div>
    ${note}
    ${renderSecondaryTelemetry(telemetry)}
  `;
}

const MATURITY_SEGMENTS = [
  { key: "consolidated", label: "Consolidated (≥21d)", color: "var(--mat-consolidated)" },
  { key: "maturing", label: "Maturing (7–21d)", color: "var(--mat-maturing)" },
  { key: "fragile", label: "Fragile / Learning", color: "var(--mat-fragile)" },
  { key: "unseen", label: "Unseen", color: "var(--mat-unseen)" },
];

export function renderMaturityLegend() {
  return `<div class="tel-legend">${MATURITY_SEGMENTS.map(
    (s) => `<span class="tel-legend-item"><span class="tel-swatch" style="background:${s.color}"></span>${s.label}</span>`
  ).join("")}</div>`;
}

export function renderMaturityBar(maturity) {
  if (!maturity || !maturity.total) return "";
  const total = maturity.total;
  const segs = MATURITY_SEGMENTS.map((s) => {
    const count = Number(maturity[s.key] || 0);
    if (count <= 0) return "";
    const pct = (count / total) * 100;
    return `<div class="bar-fill" style="width:${pct.toFixed(2)}%;background:${s.color}" title="${s.label}: ${count} of ${total} (${Math.round(pct)}%)"></div>`;
  }).join("");
  const summary = MATURITY_SEGMENTS.filter((s) => Number(maturity[s.key] || 0) > 0)
    .map((s) => `${s.label.split(" ")[0]} ${maturity[s.key]}`)
    .join(" · ");
  const conceptNote =
    maturity.total_concepts > 0
      ? ` · ${maturity.tested_concepts}/${maturity.total_concepts} concepts tested`
      : "";
  return `
    <div class="bar-block">
      <div class="bar-label-row">
        <span>Item maturity (${total} items${escapeHtml(conceptNote)})</span>
        <span class="tabular">${escapeHtml(summary)}</span>
      </div>
      <div class="bar-track" role="img" aria-label="Item maturity: ${escapeHtml(summary)}">${segs}</div>
    </div>
  `;
}

export function renderReadingRegisterBar(reg) {
  if (!reg || !reg.total) return "";
  const total = reg.total;
  const segments = [
    { key: "done", label: "4-field-done", color: "var(--mat-consolidated)" },
    { key: "skimmed", label: "Skimmed", color: "var(--mat-maturing)" },
    { key: "other", label: "Other", color: "var(--mat-fragile)" },
    { key: "unread", label: "Unread", color: "var(--mat-unseen)" },
  ];
  const segs = segments
    .map((s) => {
      const count = Number(reg[s.key] || 0);
      if (count <= 0) return "";
      const pct = (count / total) * 100;
      return `<div class="bar-fill" style="width:${pct.toFixed(2)}%;background:${s.color}" title="${s.label}: ${count} of ${total} (${Math.round(pct)}%)"></div>`;
    })
    .join("");
  const reviewed = Number(reg.papers_reviewed ?? reg.done ?? 0);
  const skimmed = Number(reg.skimmed || 0);
  const unread = Number(reg.unread || 0);
  const other = Number(reg.other || 0);
  const tail = [`${skimmed} skimmed`, `${unread} unread`];
  if (other > 0) tail.push(`${other} other`);
  const aria = `Reading register: ${reviewed} of ${total} 4-field-done, ${tail.join(", ")}`;
  return `
    <div class="bar-block">
      <div class="bar-label-row">
        <span>Reading register</span>
        <span class="tabular"><strong>${reviewed}/${total}</strong> 4-field-done · ${escapeHtml(tail.join(" · "))}</span>
      </div>
      <div class="bar-track" role="img" aria-label="${escapeHtml(aria)}">${segs}</div>
    </div>
  `;
}

export function renderFractionBar(label, done, total, colorVar, detailText = "") {
  if (!total) return "";
  const pct = Math.max(0, Math.min(100, (done / total) * 100));
  return `
    <div class="bar-block">
      <div class="bar-label-row">
        <span>${escapeHtml(label)}</span>
        <span class="tabular"><strong>${done}/${total}</strong> (${Math.round(pct)}%)${detailText ? ` · ${escapeHtml(detailText)}` : ""}</span>
      </div>
      <div class="bar-track" role="img" aria-label="${escapeHtml(label)}: ${done} of ${total} (${Math.round(pct)}%)">
        ${pct > 0 ? `<div class="bar-fill" style="width:${pct.toFixed(2)}%;background:${colorVar}"></div>` : ""}
      </div>
    </div>
  `;
}

function renderSecondaryTelemetry(telemetry) {
  const gen = telemetry?.deep_generation || {};
  const exam = telemetry?.exam_ability || {};
  const cols = [];

  if (gen.labelled_total > 0) {
    cols.push(`
      <div class="tel-subcol">
        <h3>Deep generation</h3>
        <div class="bar-label-row">
          <span>Active share (${gen.days_labelled}d labelled)</span>
          <span class="tabular"><strong>${Math.round((gen.generation_ratio || 0) * 100)}%</strong> (gen ${gen.generate}m · solve ${gen.solve}m · absorb ${gen.absorb}m)</span>
        </div>
        ${renderFractionBar(
          "Active Deep (generate + solve)",
          Math.round((gen.generate || 0) + (gen.solve || 0)),
          Math.round(gen.labelled_total),
          "var(--bar-deep)"
        )}
      </div>
    `);
  }

  if (exam.active) {
    const domains = Object.values(exam.latest_by_domain || {});
    const irtHtml = domains.length
      ? domains
          .map(
            (d) =>
              `<div class="bar-label-row"><span>IRT ${escapeHtml(d.domain)}</span><span class="tabular"><strong>${d.scaled_score != null ? d.scaled_score : `θ ${d.theta}`}</strong></span></div>`
          )
          .join("")
      : "";
    const sims = exam.simulations || [];
    const simHtml = sims.length
      ? `<ul class="sim-list">${sims
          .map((s) => `<li><span class="mono muted">${escapeHtml(s.date || "")}</span><span>${escapeHtml(s.event)}</span></li>`)
          .join("")}</ul>`
      : "";
    cols.push(`
      <div class="tel-subcol">
        <h3>Exam benchmarks</h3>
        ${exam.target_benchmark ? `<p class="panel-sub">Target: ${escapeHtml(exam.target_benchmark)}</p>` : ""}
        ${irtHtml}
        ${simHtml}
      </div>
    `);
  }

  if (!cols.length) return "";
  return `<div class="tel-subgrid">${cols.join("")}</div>`;
}
