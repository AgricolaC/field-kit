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

  const maxTotal = Math.max(60, ...parsed.map((p) => p.total));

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
      const revText = `${d.reviews} rev · ${Math.round(d.retrieval_minutes)}m`;
      return `
        <div class="tel-row">
          <span class="mono ${isToday ? "" : "muted"}">${escapeHtml(d.date.slice(5))}${isToday ? " ·" : ""}</span>
          <div class="tel-track" role="img" aria-label="${escapeHtml(d.date)} (${d.sourceLabel}): ${escapeHtml(summary || "no minutes logged")}">${segs}</div>
          <span class="tel-meta" title="Source: ${escapeHtml(d.sourceLabel)}">${escapeHtml(revText)}</span>
        </div>
      `;
    })
    .join("");

  const note = (telemetry.limitations || [])
    .map((l) => `<p class="tel-footnote">${escapeHtml(l)}</p>`)
    .join("");

  return `
    <div class="tel-legend">${legend}</div>
    <div class="tel-rows">${rows}</div>
    ${note}
  `;
}
