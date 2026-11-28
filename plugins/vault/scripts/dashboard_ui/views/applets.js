/** Slice 3: Configured standalone HTML applet shelf confined to vault root.
 * Hides applets belonging to paused/archived pursuits behind a quiet toggle (ADR-0048).
 */

import { escapeHtml } from "../lib/math.js";

let activeAppletId = null;
let showPausedApplets = false;

export function renderAppletsView(root, { applets, pursuits, pursuit, onSelectPursuit }) {
  const activeApplets = (applets || []).filter((a) => !a.paused);
  const pausedApplets = (applets || []).filter((a) => a.paused);
  const pool = showPausedApplets ? applets || [] : activeApplets;

  const filtered = pursuit === "all"
    ? pool
    : pool.filter((a) => !a.pursuit || a.pursuit.toLowerCase() === pursuit.toLowerCase());

  const active = filtered.find((a) => a.id === activeAppletId) || null;

  const listHtml = filtered.length
    ? `<div class="applet-list">${filtered
        .map(
          (a) => `
          <div class="applet-row">
            <div>
              <div style="font-weight:500;">${escapeHtml(a.title)}${a.paused ? ` <span class="muted" style="font-size:12px;">(paused)</span>` : ""}</div>
              <div class="panel-sub mono">${escapeHtml(a.path)}${a.pursuit ? ` · ${escapeHtml(a.pursuit)}` : ""}</div>
            </div>
            <div class="focus-actions">
              ${
                a.exists
                  ? `${a.mode === "iframe" ? `<button type="button" class="${active && active.id === a.id ? "btn-primary" : ""}" data-open-iframe="${escapeHtml(a.id)}">${active && active.id === a.id ? "Showing" : "Open here"}</button>` : ""}
                     <a class="btn" href="${escapeHtml(a.url)}" target="_blank" rel="noopener">New tab</a>`
                  : `<span class="panel-sub" style="color:var(--danger);">File missing</span>`
              }
            </div>
          </div>`
        )
        .join("")}</div>`
    : `<p class="ledger-empty">No active study applets right now.${pausedApplets.length ? " Paused pursuit applets are hidden below." : ""}</p>`;

  const frameHtml = active && active.exists
    ? `
      <div class="applet-frame-wrap">
        <div class="applet-frame-bar">
          <span><strong>${escapeHtml(active.title)}</strong> <span class="muted">${active.pursuit ? `· ${escapeHtml(active.pursuit)}` : ""}</span></span>
          <div class="focus-actions">
            <a class="btn btn-sm" href="${escapeHtml(active.url)}" target="_blank" rel="noopener">Open in new tab</a>
            <button type="button" class="btn-ghost btn-sm" id="btnCloseApplet">Close</button>
          </div>
        </div>
        <iframe class="applet-frame" src="${escapeHtml(active.url)}" title="${escapeHtml(active.title)}" sandbox="allow-scripts allow-same-origin allow-forms allow-modals allow-downloads"></iframe>
      </div>
    `
    : "";

  root.innerHTML = `
    <div class="ledger-shell">
      <div class="ledger-sec-head" style="margin-bottom:14px;">
        <h1 class="ledger-title" style="font-size:var(--text-xl);margin:0;">Study Applets</h1>
        ${
          pausedApplets.length
            ? `<button type="button" class="btn-ghost btn-sm" id="btnTogglePausedApplets">${showPausedApplets ? "Hide paused" : `Show paused (${pausedApplets.length})`}</button>`
            : `<span class="panel-sub">Standalone vault HTML tools</span>`
        }
      </div>
      ${listHtml}
      ${frameHtml}
    </div>
  `;

  root.querySelector("#btnTogglePausedApplets")?.addEventListener("click", () => {
    showPausedApplets = !showPausedApplets;
    renderAppletsView(root, { applets, pursuits, pursuit, onSelectPursuit });
  });

  root.querySelectorAll("[data-open-iframe]").forEach((btn) => {
    btn.addEventListener("click", () => {
      activeAppletId = btn.dataset.openIframe;
      renderAppletsView(root, { applets, pursuits, pursuit, onSelectPursuit });
    });
  });

  root.querySelector("#btnCloseApplet")?.addEventListener("click", () => {
    activeAppletId = null;
    renderAppletsView(root, { applets, pursuits, pursuit, onSelectPursuit });
  });
}
