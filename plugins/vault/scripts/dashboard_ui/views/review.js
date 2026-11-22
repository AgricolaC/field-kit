/** Slice 2: Distraction-free KaTeX Card Review + _relearn + Sort Pass + Grade Override + vault:learn Handoff. */

import { api } from "../lib/api.js";
import { escapeHtml, renderRichMath } from "../lib/math.js";

const RATINGS = [
  { val: 1, key: "1", label: "Again" },
  { val: 2, key: "2", label: "Hard" },
  { val: 3, key: "3", label: "Good" },
  { val: 4, key: "4", label: "Easy" },
];

export class ReviewViewController {
  constructor({ onExit, onProgress, onOpenWhy, onOpenWhyGrade, onNotice, onSessionChanged }) {
    this.onExit = onExit;
    this.onProgress = onProgress;
    this.onOpenWhy = onOpenWhy;
    this.onOpenWhyGrade = onOpenWhyGrade;
    this.onNotice = onNotice;
    this.onSessionChanged = onSessionChanged;

    this.root = null;
    this.overview = null;
    this.stage = "idle"; // "idle" | "review" | "relearn" | "sort" | "summary"
    this.session = null;
    this.queue = [];
    this.index = 0;
    this.revealed = false;
    this.startedMs = 0;
    this.revealedMs = 0;
    this.busy = false;
    this.missed = [];
    this.relearnQueue = [];
    this.tally = { Again: 0, Hard: 0, Good: 0, Easy: 0, skipped: 0, known: 0, unknown: 0, relearned: 0 };
    this.summaryData = null;
  }

  isActive() {
    return this.stage === "review" || this.stage === "relearn" || this.stage === "sort";
  }

  leaveStage() {
    this.onProgress("", false);
  }

  mount(root, overview) {
    this.root = root;
    this.overview = overview;
    if (this.isActive() && this.session) {
      this._renderStage();
      return;
    }
    this.stage = "idle";
    this.onProgress("", false);
    this._renderIdle();
  }

  async beginFromLauncher(opts = { mode: "auto" }) {
    await this.startSession(opts);
  }

  async startSession({ mode = "auto", force = false } = {}) {
    if (this.busy) return;
    this.busy = true;
    try {
      const sess = await api.startSession({ mode, force: force ? true : undefined });
      this.session = sess;
      this.tally = { Again: 0, Hard: 0, Good: 0, Easy: 0, skipped: 0, known: 0, unknown: 0, relearned: 0 };
      this.missed = [];
      this.relearnQueue = [];

      // Collect open card-only bundles (matching study_cli.cmd_review / cmd_sort)
      const cardBundles = (sess.bundles || []).filter((b) =>
        (b.slots || []).every((s) => s.kind === "card")
      );
      this.queue = cardBundles
        .flatMap((b) => b.slots)
        .filter((s) => s.status === "open");

      if (!this.queue.length) {
        this.stage = "summary";
        this.summaryData = { session: sess, note: "All cards in this session are already graded." };
        this.onProgress("", false);
        this._renderSummary();
        return;
      }

      this.index = 0;
      this.stage = mode === "sort" ? "sort" : "review";
      this._enterCard();
      this._renderStage();
    } catch (err) {
      this.onNotice(err.message, true);
      if (this.root) this._renderIdle();
    } finally {
      this.busy = false;
    }
  }

  _currentItem() {
    if (this.stage === "relearn") {
      return this.relearnQueue[0] ? this.relearnQueue[0].slot : null;
    }
    return this.queue[this.index] || null;
  }

  _enterCard() {
    this.revealed = false;
    this.startedMs = performance.now();
    this.revealedMs = 0;
  }

  toggleCurrentWhy() {
    const item = this._currentItem();
    if (item) this.onOpenWhy(item.card_id);
  }

  async exitToToday() {
    if (this.busy) return;
    if (this.session && this.isActive()) {
      try {
        const shouldEnd = this.session.mode === "sort";
        await api.finishSession({ session_id: this.session.session_id, end: shouldEnd });
        await this.onSessionChanged();
      } catch {
        // Already committed per answer; safe to exit
      }
    }
    this.stage = "idle";
    this.onProgress("", false);
    this.onExit();
  }

  reveal() {
    if (!this.isActive() || this.revealed || this.busy) return;
    this.revealed = true;
    this.revealedMs = performance.now();
    this._renderStage();
  }

  async submitRating(rating) {
    if (this.busy || !this.session) return;
    const item = this._currentItem();
    if (!item) return;

    const now = performance.now();
    const activeMs = Math.max(0, Math.round(now - this.startedMs));
    const isSort = this.stage === "sort";
    // ADR-0044: review recall latency stops at reveal (practice window runs to rating);
    // sort pass times through the decision key.
    const latencyMs = isSort
      ? activeMs
      : Math.max(0, Math.round((this.revealed ? this.revealedMs : now) - this.startedMs));

    this.busy = true;
    this._renderStage();
    try {
      const res = await api.submitAnswer({
        session_id: this.session.session_id,
        card_id: item.card_id,
        rating,
        latency_ms: latencyMs,
        active_ms: activeMs,
        rubric: isSort ? "sort" : "review",
      });
      if (isSort) {
        if (rating === 4) this.tally.known += 1;
        else this.tally.unknown += 1;
      } else {
        this.tally[res.rating_name] = (this.tally[res.rating_name] || 0) + 1;
        if (rating === 1) this.missed.push(item);
      }
      await this.onSessionChanged();
      this.index += 1;
      if (this.index < this.queue.length) {
        this._enterCard();
        this.busy = false;
        this._renderStage();
      } else if (!isSort && this.missed.length > 0) {
        this.stage = "relearn";
        this.relearnQueue = this.missed.map((slot) => ({ slot, attempt: 1 }));
        this._enterCard();
        this.busy = false;
        this._renderStage();
      } else {
        this.busy = false;
        await this._completeSession();
      }
    } catch (err) {
      if (err && err.status === 409) {
        this.onNotice("Card was already committed; advancing to next item.");
        this.index += 1;
        this.busy = false;
        if (this.index < this.queue.length) {
          this._enterCard();
          this._renderStage();
        } else if (!isSort && this.missed.length > 0) {
          this.stage = "relearn";
          this.relearnQueue = this.missed.map((slot) => ({ slot, attempt: 1 }));
          this._enterCard();
          this._renderStage();
        } else {
          await this._completeSession();
        }
        return;
      }
      this.busy = false;
      this.onNotice(`Failed to save grade: ${err.message}`, true);
      this._renderStage();
    }
  }

  async skipCurrent() {
    if (this.busy || (this.stage !== "review" && this.stage !== "sort")) return;
    this.tally.skipped += 1;
    this.index += 1;
    if (this.index < this.queue.length) {
      this._enterCard();
      this._renderStage();
    } else if (this.stage === "review" && this.missed.length > 0) {
      this.stage = "relearn";
      this.relearnQueue = this.missed.map((slot) => ({ slot, attempt: 1 }));
      this._enterCard();
      this._renderStage();
    } else {
      await this._completeSession();
    }
  }

  async submitRelearnOutcome(outcome) {
    if (this.busy || this.stage !== "relearn" || !this.relearnQueue.length) return;
    const current = this.relearnQueue.shift();
    const durationMs = Math.max(0, Math.round(performance.now() - this.startedMs));
    this.busy = true;
    this._renderStage();
    try {
      await api.submitRelearn({
        session_id: this.session.session_id,
        card_id: current.slot.card_id,
        duration_ms: durationMs,
        outcome,
      });
      if (outcome === "got") {
        this.tally.relearned += 1;
      } else if (current.attempt < (this.session.relearn_max_passes || 3)) {
        this.relearnQueue.push({ slot: current.slot, attempt: current.attempt + 1 });
      }
      this.busy = false;
      if (this.relearnQueue.length > 0) {
        this._enterCard();
        this._renderStage();
      } else {
        await this._completeSession();
      }
    } catch (err) {
      this.busy = false;
      this.onNotice(`Relearn log failed: ${err.message}`, true);
      this.relearnQueue.unshift(current);
      this._renderStage();
    }
  }

  async _completeSession() {
    const sid = this.session.session_id;
    const isSort = this.session.mode === "sort";
    const fin = await api.finishSession({ session_id: sid, end: isSort ? true : undefined });
    const latest = await api.session(sid);
    await this.onSessionChanged();
    this.session = latest;
    this.summaryData = { finish: fin, session: latest };
    this.stage = "summary";
    this.onProgress("", false);
    this._renderSummary();
  }

  handleKeydown(e) {
    if (!this.isActive() || this.busy) return;
    const key = e.key.toLowerCase();

    if (key === "w") {
      e.preventDefault();
      this.toggleCurrentWhy();
      return;
    }

    if (this.stage === "review") {
      if (!this.revealed && (e.key === " " || e.key === "Enter")) {
        e.preventDefault();
        this.reveal();
        return;
      }
      if (key === "s" && !this.revealed) {
        e.preventDefault();
        this.skipCurrent();
        return;
      }
      if (this.revealed && ["1", "2", "3", "4"].includes(key)) {
        e.preventDefault();
        this.submitRating(Number(key));
      }
      return;
    }

    if (this.stage === "relearn") {
      if (!this.revealed && (e.key === " " || e.key === "Enter")) {
        e.preventDefault();
        this.reveal();
        return;
      }
      if (this.revealed && (key === "y" || key === "n")) {
        e.preventDefault();
        this.submitRelearnOutcome(key === "y" ? "got" : "again");
      }
      return;
    }

    if (this.stage === "sort") {
      if (!this.revealed && (e.key === " " || e.key === "Enter")) {
        e.preventDefault();
        this.reveal();
        return;
      }
      if (key === "k") {
        e.preventDefault();
        this.submitRating(4);
      } else if (key === "j") {
        e.preventDefault();
        this.submitRating(1);
      } else if (key === "s") {
        e.preventDefault();
        this.skipCurrent();
      }
    }
  }

  _renderStage() {
    if (!this.root) return;
    const item = this._currentItem();
    if (!item) return;

    const progress =
      this.stage === "relearn"
        ? `Relearn · ${this.relearnQueue.length} remaining`
        : `${this.stage === "sort" ? "Sort" : "Card"} ${this.index + 1} of ${this.queue.length}`;
    this.onProgress(progress, true);

    const deckLabel = item.deck || item.doc_path || "";
    const maxPasses = (this.session && this.session.relearn_max_passes) || 3;
    const metaRight = this.stage === "relearn"
      ? `Attempt ${this.relearnQueue[0].attempt} of ${maxPasses} (no FSRS write)`
      : item.new
      ? "New card"
      : `${item.reps || 0} reps · ${item.lapses || 0} lapses`;

    const dis = this.busy ? "disabled" : "";
    let controlsHtml = "";
    if (this.stage === "review") {
      controlsHtml = this.revealed
        ? `<div class="rate-group">${RATINGS.map(
            (r) => `<button type="button" class="rate-btn" data-rating="${r.val}" ${dis}>${r.label} <kbd>${r.key}</kbd></button>`
          ).join("")}</div>`
        : `<button type="button" class="btn-primary" id="btnReveal" ${dis}>Show Answer <kbd>Space</kbd></button>
           <button type="button" class="btn-ghost" id="btnSkip" ${dis}>Skip <kbd>S</kbd></button>`;
    } else if (this.stage === "relearn") {
      controlsHtml = this.revealed
        ? `<div class="rate-group">
             <button type="button" class="rate-btn" data-relearn="again" ${dis}>Again <kbd>N</kbd></button>
             <button type="button" class="rate-btn btn-primary" data-relearn="got" ${dis}>Got it <kbd>Y</kbd></button>
           </div>`
        : `<button type="button" class="btn-primary" id="btnReveal" ${dis}>Show Answer <kbd>Space</kbd></button>`;
    } else if (this.stage === "sort") {
      controlsHtml = `
        <div class="rate-group">
          <button type="button" class="rate-btn" data-sort="1" ${dis}>Don't know <kbd>J</kbd></button>
          <button type="button" class="rate-btn btn-primary" data-sort="4" ${dis}>Know it <kbd>K</kbd></button>
        </div>
        ${!this.revealed ? `<button type="button" class="btn-ghost" id="btnReveal" ${dis}>Reveal <kbd>Space</kbd></button>` : ""}
        <button type="button" class="btn-ghost" id="btnSkip" ${dis}>Skip <kbd>S</kbd></button>
      `;
    }

    this.root.innerHTML = `
      <div class="review-stage">
        <div class="review-context">
          <span>${escapeHtml(deckLabel)}</span>
          <span class="tabular">${escapeHtml(metaRight)}</span>
        </div>

        <article class="review-sheet">
          <div class="review-question">${renderRichMath(item.question)}</div>
          ${this.revealed ? `<div class="review-answer">${renderRichMath(item.answer)}</div>` : ""}
        </article>

        <div class="review-controls">${controlsHtml}</div>
      </div>
    `;

    this.root.querySelector("#btnReveal")?.addEventListener("click", () => this.reveal());
    this.root.querySelector("#btnSkip")?.addEventListener("click", () => this.skipCurrent());
    this.root.querySelectorAll("[data-rating]").forEach((btn) => {
      btn.addEventListener("click", () => this.submitRating(Number(btn.dataset.rating)));
    });
    this.root.querySelectorAll("[data-relearn]").forEach((btn) => {
      btn.addEventListener("click", () => this.submitRelearnOutcome(btn.dataset.relearn));
    });
    this.root.querySelectorAll("[data-sort]").forEach((btn) => {
      btn.addEventListener("click", () => this.submitRating(Number(btn.dataset.sort)));
    });
  }

  _renderAgentHandoff(session) {
    if (!session || !session.agent_bundles || !session.agent_bundles.length) return "";
    const rows = session.agent_bundles
      .map(
        (b) => `
        <li class="weak-item">
          <span class="weak-name">${escapeHtml(b.label || b.kind)} (${b.open_items} item${b.open_items === 1 ? "" : "s"})</span>
          <span class="weak-stat mono">${escapeHtml(b.bundle_id)}</span>
        </li>`
      )
      .join("");
    return `
      <section class="handoff-panel" aria-label="Agent graded concepts and problems">
        <div>
          <h3>Open for vault:learn examiner</h3>
          <p class="panel-sub" style="margin-top:4px;">Concepts and problems require structured agent verdicts (ADR-0024). Resume in T3 Code:</p>
        </div>
        <div class="handoff-cmd">
          <span>${escapeHtml(session.handoff_command)}</span>
          <button type="button" class="btn-sm" id="btnCopyAgentCmd">Copy</button>
        </div>
        <ul class="weak-list">${rows}</ul>
      </section>
    `;
  }

  _renderRecentGrades(session) {
    const grades = (session && session.recent_grades) || [];
    if (!grades.length) return "";
    const rows = grades
      .slice(-12)
      .reverse()
      .map(
        (g) => `
        <tr>
          <td class="mono">#${g.grade_id}</td>
          <td>${escapeHtml(g.question || g.card_id)}</td>
          <td class="tabular">${g.rating} (${escapeHtml(g.rating_name)})</td>
          <td class="muted">${escapeHtml(g.status)}</td>
          <td style="text-align:right;white-space:nowrap;">
            <button type="button" class="btn-ghost btn-sm" data-override-id="${g.grade_id}">Override</button>
            <button type="button" class="btn-ghost btn-sm" data-why-grade="${g.grade_id}">Why</button>
          </td>
        </tr>`
      )
      .join("");
    return `
      <section class="panel" style="margin-top:18px;">
        <div class="panel-head">
          <h3>Session Grades</h3>
          <span class="panel-sub">${grades.length} recorded</span>
        </div>
        <table class="grade-log-table">
          <thead><tr><th>ID</th><th>Item</th><th>Rating</th><th>Status</th><th></th></tr></thead>
          <tbody>${rows}</tbody>
        </table>
      </section>
    `;
  }

  _renderIdle() {
    if (!this.root || !this.overview) return;
    const session = this.overview.today_session;
    const budget = this.overview.budget || {};
    const exhausted = Boolean(budget.exhausted);

    this.root.innerHTML = `
      <div class="review-stage" style="margin-top:0;">
        <section class="panel">
          <div class="panel-head">
            <h1>Review Workbench</h1>
            <span class="panel-sub tabular">${Math.round(budget.done_minutes || 0)} / ${Math.round(budget.minutes || 0)} retrieval min today</span>
          </div>
          <p class="muted" style="font-size:var(--text-sm);margin-bottom:18px;">
            Cards commit directly to FSRS per answer with ADR-0044 practice-window timing. Press <kbd>Space</kbd> to reveal, <kbd>1</kbd>–<kbd>4</kbd> to rate, <kbd>W</kbd> for score breakdown, <kbd>Esc</kbd> to return.
          </p>
          <div class="focus-actions">
            ${
              exhausted
                ? `<button type="button" class="btn-primary" id="btnLaunchForce">Force New Auto Session</button>`
                : `<button type="button" class="btn-primary" id="btnLaunchAuto">${session ? `Resume Session (${session.open_cards} cards left)` : "Start Today's Card Review"}</button>`
            }
            ${this.overview.sort_deck ? `<button type="button" id="btnLaunchSort">Sort Pass (${escapeHtml(this.overview.sort_deck)})</button>` : ""}
          </div>
        </section>

        ${this._renderAgentHandoff(session)}
        ${this._renderRecentGrades(session)}
      </div>
    `;

    this._wireSummaryActions(session);
    this.root.querySelector("#btnLaunchAuto")?.addEventListener("click", () => this.startSession({ mode: "auto" }));
    this.root.querySelector("#btnLaunchForce")?.addEventListener("click", () => this.startSession({ mode: "auto", force: true }));
    this.root.querySelector("#btnLaunchSort")?.addEventListener("click", () => this.startSession({ mode: "sort" }));
  }

  _renderSummary() {
    if (!this.root) return;
    const fin = (this.summaryData && this.summaryData.finish) || {};
    const sess = (this.summaryData && this.summaryData.session) || this.session;
    const isSort = sess && sess.mode === "sort";
    const statsLine = isSort
      ? `${this.tally.known} known · ${this.tally.unknown} to learn · ${this.tally.skipped} skipped`
      : `Again ${this.tally.Again} · Hard ${this.tally.Hard} · Good ${this.tally.Good} · Easy ${this.tally.Easy}${this.tally.relearned ? ` · Relearned ${this.tally.relearned}` : ""}`;

    this.root.innerHTML = `
      <div class="review-stage" style="margin-top:0;">
        <section class="panel">
          <div class="panel-head">
            <h1>Session Complete</h1>
            <span class="panel-sub mono">${escapeHtml(sess?.session_id || "")}</span>
          </div>
          <p style="font-size:var(--text-base);margin-bottom:8px;" class="tabular">${escapeHtml(statsLine)}</p>
          ${fin.day ? `<p class="muted tabular" style="font-size:var(--text-sm);margin-bottom:18px;">Waking Day total: ${fin.day.reviews} reviews · ${fin.day.minutes} min effective retrieval.</p>` : ""}
          ${this.summaryData?.note ? `<p class="muted" style="font-size:var(--text-sm);margin-bottom:18px;">${escapeHtml(this.summaryData.note)}</p>` : ""}
          <div class="focus-actions">
            <button type="button" class="btn-primary" id="btnBackToday">Back to Today</button>
            <button type="button" id="btnAnotherForce">Force Extra Session</button>
          </div>
        </section>

        ${this._renderAgentHandoff(sess)}
        ${this._renderRecentGrades(sess)}
      </div>
    `;

    this._wireSummaryActions(sess);
    this.root.querySelector("#btnBackToday")?.addEventListener("click", () => this.onExit());
    this.root.querySelector("#btnAnotherForce")?.addEventListener("click", () =>
      this.startSession({ mode: "auto", force: true })
    );
  }

  _wireSummaryActions(session) {
    if (!this.root) return;
    this.root.querySelector("#btnCopyAgentCmd")?.addEventListener("click", async () => {
      if (!session) return;
      try {
        await navigator.clipboard.writeText(session.handoff_command);
        this.onNotice(`Copied: ${session.handoff_command}`);
      } catch {
        this.onNotice(session.handoff_command);
      }
    });

    this.root.querySelectorAll("[data-override-id]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const gid = Number(btn.dataset.overrideId);
        const raw = window.prompt("New rating (1=Again, 2=Hard, 3=Good, 4=Easy):", "3");
        if (!raw) return;
        const rating = Number(raw);
        if (![1, 2, 3, 4].includes(rating)) {
          this.onNotice("Rating must be 1, 2, 3, or 4.", true);
          return;
        }
        try {
          await api.overrideGrade({ grade_id: gid, rating, note: "dashboard override" });
          this.onNotice(`Overrode grade #${gid} to ${rating}.`);
          await this.onSessionChanged();
          const refreshed = session ? await api.session(session.session_id) : null;
          if (refreshed) {
            this.session = refreshed;
            if (this.stage === "summary") {
              this.summaryData = { ...(this.summaryData || {}), session: refreshed };
              this._renderSummary();
            } else {
              this.overview = { ...(this.overview || {}), today_session: refreshed };
              this._renderIdle();
            }
          }
        } catch (err) {
          this.onNotice(`Override failed: ${err.message}`, true);
        }
      });
    });

    this.root.querySelectorAll("[data-why-grade]").forEach((btn) => {
      btn.addEventListener("click", () => {
        if (this.onOpenWhyGrade) {
          this.onOpenWhyGrade(Number(btn.dataset.whyGrade));
        }
      });
    });
  }
}
