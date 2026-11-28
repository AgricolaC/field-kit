/** Study Desk SPA shell: hash routing, global pursuit state, theme toggle, why drawer, keyboard dispatch. */

import { api } from "./lib/api.js";
import { escapeHtml, renderRichMath } from "./lib/math.js";
import { PomodoroController } from "./lib/pomodoro.js";
import { renderTodayView } from "./views/today.js";
import { clearReadinessCache, renderProgressView, renderTelemetryInto } from "./views/progress.js";
import { ReviewViewController } from "./views/review.js";
import { renderAppletsView } from "./views/applets.js";

const state = {
  view: "today",
  pursuit: "all",
  overview: null,
  telemetry: null,
  applets: null,
  drawerOpen: false,
  drawerKey: null,
  drawerTrigger: null,
};

const els = {
  viewRoot: document.getElementById("viewRoot"),
  notice: document.getElementById("globalNotice"),
  btnTheme: document.getElementById("btnTheme"),
  btnSync: document.getElementById("btnSync"),
  pomoWidget: document.getElementById("pomoWidget"),
  railReviewBar: document.getElementById("railReviewBar"),
  railReviewProgress: document.getElementById("railReviewProgress"),
  btnExitReview: document.getElementById("btnExitReview"),
  btnRailWhy: document.getElementById("btnRailWhy"),
  drawer: document.getElementById("whyDrawer"),
  drawerBackdrop: document.getElementById("drawerBackdrop"),
  drawerTitle: document.getElementById("whyDrawerTitle"),
  drawerBody: document.getElementById("whyDrawerBody"),
  btnCloseDrawer: document.getElementById("btnCloseDrawer"),
};

let noticeTimer = null;
function showNotice(message, isError = false) {
  if (!message) {
    els.notice.hidden = true;
    return;
  }
  els.notice.className = isError ? "notice-bar error" : "notice-bar";
  els.notice.innerHTML = `<span>${escapeHtml(message)}</span><button type="button" class="btn-ghost btn-sm" id="dismissNotice">Dismiss</button>`;
  els.notice.hidden = false;
  els.notice.querySelector("#dismissNotice")?.addEventListener("click", () => {
    els.notice.hidden = true;
  });
  window.clearTimeout(noticeTimer);
  if (!isError) {
    noticeTimer = window.setTimeout(() => {
      els.notice.hidden = true;
    }, 5500);
  }
}

function updateThemeButton() {
  const cur = document.documentElement.getAttribute("data-theme") || "dark";
  els.btnTheme.textContent = cur === "dark" ? "Light" : "Dark";
}

function toggleTheme() {
  const cur = document.documentElement.getAttribute("data-theme") || "dark";
  const next = cur === "dark" ? "light" : "dark";
  document.documentElement.setAttribute("data-theme", next);
  try { localStorage.setItem("understory.theme", next); } catch (_) {}
  updateThemeButton();
}

function formatWhyPayload(data) {
  if (data.grade_id != null) {
    return `
      <dl class="kv-list">
        <dt>Grade ID</dt><dd class="mono">#${escapeHtml(data.grade_id)}</dd>
        <dt>Rating</dt><dd>${escapeHtml(data.rating)} (${escapeHtml(data.rating_name)})</dd>
        <dt>Grader</dt><dd>${escapeHtml(data.grader)}</dd>
        <dt>Status</dt><dd>${escapeHtml(data.status)}</dd>
        <dt>Latency</dt><dd>${escapeHtml(data.latency_ms)} ms</dd>
        <dt>Rubric</dt><dd>${escapeHtml(data.rubric || "—")}</dd>
        <dt>Rationale</dt><dd>${escapeHtml(data.rationale || "—")}</dd>
      </dl>
    `;
  }
  const it = data.item || {};
  const terms = Array.isArray(data.terms) ? data.terms : [];
  const termsTable = terms.length
    ? `
      <div>
        <h3 style="margin-bottom:8px;">Score terms</h3>
        <table class="terms-table">
          <thead>
            <tr>
              <th>Checkpoint</th>
              <th class="num">Wt</th>
              <th class="num">Recall</th>
              <th class="num">Gain</th>
              <th class="num">Contrib</th>
            </tr>
          </thead>
          <tbody>
            ${terms
              .map((t) => {
                const r0 = typeof t.recall_without === "number" ? `${(t.recall_without * 100).toFixed(0)}%` : "—";
                const r1 = typeof t.recall_with === "number" ? `${(t.recall_with * 100).toFixed(0)}%` : "—";
                const gain = typeof t.gain === "number" ? `+${(t.gain * 100).toFixed(1)}%` : "—";
                const contrib = typeof t.contribution === "number" ? t.contribution.toFixed(4) : "—";
                const wt = typeof t.weight === "number" ? t.weight.toFixed(2) : "—";
                return `
                  <tr>
                    <td>${escapeHtml(t.label || t.pursuit_id || "evergreen")}${t.horizon ? `<div class="muted">${escapeHtml(t.horizon)}</div>` : ""}</td>
                    <td class="num">${wt}</td>
                    <td class="num">${r0}→${r1}</td>
                    <td class="num">${gain}</td>
                    <td class="num">${contrib}</td>
                  </tr>
                `;
              })
              .join("")}
          </tbody>
        </table>
      </div>
    `
    : "";

  return `
    <div>
      <div class="panel-sub" style="margin-bottom:6px;">${escapeHtml(it.deck || it.doc_path || it.card_id || "")}</div>
      <div style="font-family:var(--font-serif);font-size:1.05rem;">${renderRichMath(it.question || it.doc_path || "")}</div>
    </div>
    <dl class="kv-list">
      <dt>Rank</dt><dd>${escapeHtml(data.rank)} of ${escapeHtml(data.of)}</dd>
      <dt>Score</dt><dd>${typeof data.score === "number" ? data.score.toFixed(5) : "—"}</dd>
      <dt>Recall now</dt><dd>${typeof data.recall_now === "number" ? (data.recall_now * 100).toFixed(1) + "%" : "—"}</dd>
      <dt>Kind</dt><dd>${escapeHtml(it.kind || "—")}</dd>
      <dt>Reps / Lapses</dt><dd>${escapeHtml(it.reps ?? 0)} / ${escapeHtml(it.lapses ?? 0)}</dd>
      <dt>Stability</dt><dd>${typeof it.stability === "number" ? it.stability.toFixed(2) + " d" : "—"}</dd>
      <dt>Difficulty</dt><dd>${typeof it.difficulty === "number" ? it.difficulty.toFixed(2) : "—"}</dd>
      <dt>Cost est.</dt><dd>${typeof data.cost_minutes === "number" ? data.cost_minutes.toFixed(2) + " min" : "—"}</dd>
      <dt>Source</dt><dd class="mono">${escapeHtml(it.doc_path || "—")}</dd>
    </dl>
    ${termsTable}
  `;
}

async function openWhyDrawer({ item, grade }) {
  state.drawerTrigger = document.activeElement instanceof HTMLElement ? document.activeElement : null;
  state.drawerOpen = true;
  state.drawerKey = item || `grade:${grade}`;
  els.drawerTitle.textContent = grade != null ? `Grade #${grade}` : "Score Breakdown";
  els.drawerBody.innerHTML = `<div class="skeleton" style="height:20px;width:65%"></div><div class="skeleton" style="height:14px;width:90%"></div><div class="skeleton" style="height:14px;width:75%"></div>`;
  els.drawerBackdrop.hidden = false;
  els.drawer.hidden = false;
  els.btnCloseDrawer.focus();
  try {
    const data = await api.why({ item, grade });
    els.drawerBody.innerHTML = formatWhyPayload(data);
  } catch (err) {
    els.drawerBody.innerHTML = `<div class="error-panel"><span>${escapeHtml(err.message)}</span></div>`;
  }
}

function closeWhyDrawer() {
  const wasOpen = state.drawerOpen;
  state.drawerOpen = false;
  state.drawerKey = null;
  els.drawer.hidden = true;
  els.drawerBackdrop.hidden = true;
  if (wasOpen && state.drawerTrigger && document.contains(state.drawerTrigger)) {
    state.drawerTrigger.focus();
  }
  state.drawerTrigger = null;
}

function trapDrawerFocus(e) {
  if (!state.drawerOpen || e.key !== "Tab") return;
  const focusable = Array.from(
    els.drawer.querySelectorAll('button:not([disabled]), a[href], input:not([disabled]), [tabindex]:not([tabindex="-1"])')
  );
  if (!focusable.length) return;
  const first = focusable[0];
  const last = focusable[focusable.length - 1];
  if (e.shiftKey && document.activeElement === first) {
    e.preventDefault();
    last.focus();
  } else if (!e.shiftKey && document.activeElement === last) {
    e.preventDefault();
    first.focus();
  }
}

const pomo = new PomodoroController(els.pomoWidget, {
  getPursuit: () => state.pursuit,
  onNotice: showNotice,
});

const reviewController = new ReviewViewController({
  onExit: () => navigate("today"),
  onProgress: (text, active) => {
    document.body.classList.toggle("is-reviewing", Boolean(active));
    els.railReviewBar.hidden = !active;
    els.railReviewProgress.textContent = text || "";
  },
  onOpenWhy: (cardId) => {
    if (state.drawerOpen && state.drawerKey === cardId) {
      closeWhyDrawer();
    } else if (cardId) {
      openWhyDrawer({ item: cardId });
    }
  },
  onOpenWhyGrade: (gradeId) => {
    openWhyDrawer({ grade: gradeId });
  },
  onNotice: showNotice,
  onSessionChanged: async () => {
    state.overview = null;
    state.telemetry = null;
    clearReadinessCache();
  },
});

function parseHash() {
  const raw = (window.location.hash || "#today").slice(1);
  const [routePart, queryPart] = raw.split("?");
  const view = ["today", "progress", "review", "applets"].includes(routePart) ? routePart : "today";
  const params = new URLSearchParams(queryPart || "");
  const pursuit = params.get("pursuit") || state.pursuit || "all";
  return { view, pursuit };
}

function navigate(view, pursuit = state.pursuit) {
  const nextPursuit = pursuit || "all";
  const q = nextPursuit !== "all" ? `?pursuit=${encodeURIComponent(nextPursuit)}` : "";
  const target = `#${view}${q}`;
  if (window.location.hash === target) {
    renderRoute();
  } else {
    window.location.hash = target;
  }
}

function setActiveNav(view) {
  document.querySelectorAll(".nav-link").forEach((a) => {
    a.classList.toggle("active", a.dataset.nav === view);
  });
}

async function ensureOverview(force = false) {
  if (!force && state.overview && (state.overview.active_pursuit || "all") === state.pursuit) {
    return state.overview;
  }
  const ov = await api.overview(state.pursuit);
  state.overview = ov;
  pomo.setTelemetryAvailable(Boolean(ov.telemetry_available));
  return ov;
}

let renderSeq = 0;
async function renderRoute() {
  const seq = ++renderSeq;
  const { view, pursuit } = parseHash();
  const changedPursuit = pursuit !== state.pursuit;
  state.view = view;
  state.pursuit = pursuit;
  setActiveNav(view);

  if (view !== "review") {
    reviewController.leaveStage();
  }

  if (view === "today") {
    els.viewRoot.innerHTML = `<div class="ledger-shell"><div class="skeleton" style="height:28px;width:54%;margin-bottom:12px;"></div><div class="skeleton" style="height:12px;width:100%;"></div></div>`;
    try {
      const overview = await ensureOverview(changedPursuit || !state.overview);
      if (seq !== renderSeq) return;
      renderTodayView(els.viewRoot, {
        overview,
        onStartReview: (opts) => {
          navigate("review", state.pursuit);
          reviewController.beginFromLauncher(opts);
        },
        onConfirmWeights: async () => {
          await api.confirmWeights();
          state.overview = null;
          showNotice("Pursuit study weights confirmed.");
          renderRoute();
        },
        onRefreshOverview: async () => {
          state.overview = null;
          await renderRoute();
        },
        onNotice: showNotice,
      });
    } catch (err) {
      els.viewRoot.innerHTML = `<div class="error-panel"><span>Failed to load Today cockpit: ${escapeHtml(err.message)}</span><button type="button" id="retryToday">Retry</button></div>`;
      els.viewRoot.querySelector("#retryToday")?.addEventListener("click", () => {
        state.overview = null;
        renderRoute();
      });
    }
    return;
  }

  if (view === "progress") {
    els.viewRoot.innerHTML = `<div class="ledger-shell"><div class="skeleton" style="height:24px;width:36%;margin-bottom:14px;"></div><div class="skeleton" style="height:120px;width:100%;"></div></div>`;
    try {
      const overview = await ensureOverview(changedPursuit || !state.overview);
      if (seq !== renderSeq) return;
      renderProgressView(els.viewRoot, {
        overview,
        telemetry: state.telemetry,
        pursuit: state.pursuit,
        onSelectPursuit: (pid) => {
          state.overview = null;
          navigate("progress", pid);
        },
        onOpenWhy: (cardId) => openWhyDrawer({ item: cardId }),
        onRefreshOverview: async () => {
          state.overview = null;
          await renderRoute();
        },
        onNotice: showNotice,
      });

      if (!state.telemetry) {
        api
          .telemetry(7)
          .then((tel) => {
            state.telemetry = tel;
            if (seq === renderSeq && state.view === "progress") {
              renderTelemetryInto(els.viewRoot, tel);
            }
          })
          .catch((err) => {
            if (seq === renderSeq && state.view === "progress") {
              const mount = els.viewRoot.querySelector("#telemetryMount");
              if (mount) {
                mount.innerHTML = `<div class="error-panel"><span>Telemetry failed: ${escapeHtml(err.message)}</span></div>`;
              }
            }
          });
      }
    } catch (err) {
      els.viewRoot.innerHTML = `<div class="error-panel"><span>Failed to load Progress view: ${escapeHtml(err.message)}</span><button type="button" id="retryProgress">Retry</button></div>`;
      els.viewRoot.querySelector("#retryProgress")?.addEventListener("click", () => {
        state.overview = null;
        renderRoute();
      });
    }
    return;
  }

  if (view === "review") {
    try {
      const overview = await ensureOverview(false);
      if (seq !== renderSeq) return;
      reviewController.mount(els.viewRoot, overview);
    } catch (err) {
      els.viewRoot.innerHTML = `<div class="error-panel"><span>Failed to load Review workbench: ${escapeHtml(err.message)}</span></div>`;
    }
    return;
  }

  if (view === "applets") {
    els.viewRoot.innerHTML = `<div class="panel"><div class="skeleton" style="height:22px;width:30%;"></div></div>`;
    try {
      const [overview, appletsRes] = await Promise.all([
        ensureOverview(false),
        state.applets ? Promise.resolve(state.applets) : api.applets(),
      ]);
      if (seq !== renderSeq) return;
      state.applets = appletsRes;
      renderAppletsView(els.viewRoot, {
        applets: appletsRes.applets || [],
        pursuits: overview.pursuits || [],
        pursuit: state.pursuit,
        onSelectPursuit: (pid) => navigate("applets", pid),
      });
    } catch (err) {
      els.viewRoot.innerHTML = `<div class="error-panel"><span>Failed to load applets: ${escapeHtml(err.message)}</span></div>`;
    }
  }
}

updateThemeButton();
els.btnTheme.addEventListener("click", toggleTheme);

els.btnSync.addEventListener("click", async () => {
  els.btnSync.disabled = true;
  const orig = els.btnSync.textContent;
  els.btnSync.textContent = "Syncing…";
  try {
    const res = await api.sync();
    state.overview = null;
    state.telemetry = null;
    clearReadinessCache();
    const c = res.cards || {};
    const k = res.concepts || {};
    showNotice(`Synced: +${c.inserted || 0} cards, +${k.inserted || 0} concepts, ${res.links || 0} links.`);
    await renderRoute();
  } catch (err) {
    showNotice(`Sync failed: ${err.message}`, true);
  } finally {
    els.btnSync.disabled = false;
    els.btnSync.textContent = orig;
  }
});

els.btnExitReview.addEventListener("click", () => {
  reviewController.exitToToday();
});

els.btnRailWhy.addEventListener("click", () => {
  reviewController.toggleCurrentWhy();
});

els.btnCloseDrawer.addEventListener("click", closeWhyDrawer);
els.drawerBackdrop.addEventListener("click", closeWhyDrawer);

document.addEventListener("keydown", (e) => {
  if (state.drawerOpen) {
    trapDrawerFocus(e);
    if (e.key === "Escape" || e.key.toLowerCase() === "w") {
      e.preventDefault();
      closeWhyDrawer();
    }
    return;
  }

  const target = e.target;
  const tag = (target && target.tagName) || "";
  if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || (target && target.isContentEditable)) {
    return;
  }
  if (e.key === "Escape" && state.view === "review") {
    e.preventDefault();
    reviewController.exitToToday();
    return;
  }
  // Never hijack Enter/Space when keyboard focus is on a native button, link, or interactive control
  if ((e.key === "Enter" || e.key === " ") && target instanceof HTMLElement) {
    if (target.closest("button, a, [role='button']")) {
      return;
    }
  }
  if (state.view === "review") {
    reviewController.handleKeydown(e);
    return;
  }

  // Global Operate shortcuts (1-4 tabs, R to launch/resume review)
  if (!e.metaKey && !e.ctrlKey && !e.altKey) {
    const key = e.key.toLowerCase();
    if (key === "1") { e.preventDefault(); navigate("today"); return; }
    if (key === "2") { e.preventDefault(); navigate("progress"); return; }
    if (key === "3") { e.preventDefault(); navigate("review"); return; }
    if (key === "4") { e.preventDefault(); navigate("applets"); return; }
    if (key === "r" && (state.view === "today" || state.view === "progress")) {
      e.preventDefault();
      const exhausted = Boolean(state.overview && state.overview.budget && state.overview.budget.exhausted);
      navigate("review", state.pursuit);
      reviewController.beginFromLauncher({ mode: "auto", force: exhausted });
    }
  }
});

window.addEventListener("hashchange", () => {
  closeWhyDrawer();
  renderRoute();
});

renderRoute();
