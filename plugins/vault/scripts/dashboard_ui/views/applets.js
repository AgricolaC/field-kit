/** Slice 3: Configured standalone HTML applet shelf (e.g. GRE AWA Studio) confined to vault root. */

import { escapeHtml } from "../lib/math.js";

let activeAppletId = null;

export function renderAppletsView(root, { applets, pursuits, pursuit, onSelectPursuit }) {
  const pursuitPills = [
    `<button type="button" class="pursuit-pill ${pursuit === "all" ? "active" : ""}" aria-pressed="${pursuit === "all"}" data-pursuit="all">All pursuits</button>`,
    ...pursuits.map((p) => {
      const active = pursuit.toLowerCase() === p.pursuit_id.toLowerCase();
      return `<button type="button" class="pursuit-pill ${active ? "active" : ""}" aria-pressed="${active}" data-pursuit="${escapeHtml(p.pursuit_id)}">${escapeHtml(p.pursuit_id)}</button>`;
    }),
  ].join("");

  const filtered = pursuit === "all"
    ? applets
    : applets.filter((a) => !a.pursuit || a.pursuit.toLowerCase() === pursuit.toLowerCase());

  const active = filtered.find((a) => a.id === activeAppletId) || null;

  const listHtml = filtered.length
    ? `<div class="applet-list">${filtered
        .map(
          (a) => `
          <div class="applet-row">
            <div>
              <div style="font-weight:500;">${escapeHtml(a.title)}</div>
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
    : `<div class="empty-state">No applets registered for this filter. Add entries under <code>dashboard.applets</code> in <code>.understory/vault_config.json</code>.</div>`;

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
    <div class="applets-layout">
      <div class="pursuit-bar" role="group" aria-label="Filter applets by pursuit">${pursuitPills}</div>
      <div class="panel-head" style="margin-bottom:0;">
        <h1>Study Applets</h1>
        <span class="panel-sub">Standalone vault HTML tools served strictly inside the vault root</span>
      </div>
      ${listHtml}
      ${frameHtml}
    </div>
  `;

  root.querySelectorAll("[data-pursuit]").forEach((btn) => {
    btn.addEventListener("click", () => onSelectPursuit(btn.dataset.pursuit));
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
