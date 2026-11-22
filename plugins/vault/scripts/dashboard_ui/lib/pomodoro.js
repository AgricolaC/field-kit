/** Top-rail Pomodoro countdown emitting optional Pulse Point Events (hard_work_start / done). */

import { api } from "./api.js";

const PRESETS = [
  { id: "25-5", label: "25 / 5", work: 25, rest: 5 },
  { id: "50-10", label: "50 / 10", work: 50, rest: 10 },
];

function fmt(seconds) {
  const s = Math.max(0, Math.floor(seconds));
  const m = Math.floor(s / 60);
  const rem = s % 60;
  return `${String(m).padStart(2, "0")}:${String(rem).padStart(2, "0")}`;
}

function chime() {
  try {
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) return;
    const ctx = new AudioCtx();
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = "sine";
    osc.frequency.value = 528;
    gain.gain.setValueAtTime(0.08, ctx.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.6);
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start();
    osc.stop(ctx.currentTime + 0.6);
  } catch {
    // Audio optional
  }
}

export class PomodoroController {
  constructor(mountEl, { getPursuit, onNotice }) {
    this.mountEl = mountEl;
    this.getPursuit = getPursuit;
    this.onNotice = onNotice;
    this.telemetryAvailable = false;
    this.logToPulse = false; // Strictly opt-in (ADR-0045); never scored as off-PC Deep
    this.open = false;

    this.workMinutes = 25;
    this.restMinutes = 5;
    this.phase = "work"; // "work" | "rest"
    this.running = false;
    this.remainingSec = this.workMinutes * 60;
    this.endAtMs = null;
    this.timerId = null;
    this._tickHandle = null;

    this._onDocClick = (e) => {
      if (this.open && !this.mountEl.contains(e.target)) {
        this.open = false;
        this.render();
      }
    };
    document.addEventListener("click", this._onDocClick);
    this.render();
  }

  setTelemetryAvailable(avail) {
    this.telemetryAvailable = Boolean(avail);
    if (!this.telemetryAvailable) this.logToPulse = false;
    this.render();
  }

  async _emit(kind) {
    if (!this.logToPulse || !this.telemetryAvailable || !this.timerId) return;
    try {
      const pursuit = this.getPursuit();
      const res = await api.pomodoroEvent({
        kind,
        timer_id: this.timerId,
        pursuit: pursuit && pursuit !== "all" ? pursuit : null,
        planned_minutes: this.workMinutes,
      });
      if (!res.recorded && res.reason) {
        this.onNotice(`Timer saved locally (Pulse: ${res.reason}).`);
      }
    } catch (err) {
      this.onNotice(`Pulse Point Event failed: ${err.message}`, true);
    }
  }

  start() {
    if (this.running) return;
    if (!this.timerId && this.phase === "work") {
      this.timerId = `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 7)}`;
      this._emit("hard_work_start");
    }
    this.running = true;
    this.endAtMs = Date.now() + this.remainingSec * 1000;
    this._tickHandle = window.setInterval(() => this._tick(), 250);
    this.open = false;
    this.render();
  }

  pause() {
    if (!this.running) return;
    this._syncRemaining();
    this.running = false;
    window.clearInterval(this._tickHandle);
    this._tickHandle = null;
    this.render();
  }

  async stop() {
    const hadWork = this.phase === "work" && Boolean(this.timerId);
    if (this.running) {
      window.clearInterval(this._tickHandle);
      this._tickHandle = null;
      this.running = false;
    }
    if (hadWork) {
      await this._emit("done");
    }
    this.timerId = null;
    this.phase = "work";
    this.remainingSec = this.workMinutes * 60;
    this.endAtMs = null;
    this.render();
  }

  _syncRemaining() {
    if (!this.endAtMs) return;
    this.remainingSec = Math.max(0, Math.ceil((this.endAtMs - Date.now()) / 1000));
  }

  async _tick() {
    this._syncRemaining();
    const pillTime = this.mountEl.querySelector("[data-pomo-time]");
    if (pillTime) pillTime.textContent = fmt(this.remainingSec);
    if (this.remainingSec <= 0) {
      window.clearInterval(this._tickHandle);
      this._tickHandle = null;
      this.running = false;
      chime();
      if (this.phase === "work") {
        await this._emit("done");
        this.timerId = null;
        this.phase = "rest";
        this.remainingSec = this.restMinutes * 60;
        this.onNotice(`Work block finished (${this.workMinutes} min). Ready for ${this.restMinutes} min break.`);
      } else {
        this.phase = "work";
        this.remainingSec = this.workMinutes * 60;
        this.onNotice("Break finished. Ready for next work block.");
      }
      this.render();
    }
  }

  selectPreset(work, rest) {
    if (this.running) return;
    this.workMinutes = Math.max(1, Math.min(180, Number(work) || 25));
    this.restMinutes = Math.max(1, Math.min(60, Number(rest) || 5));
    this.phase = "work";
    this.timerId = null;
    this.remainingSec = this.workMinutes * 60;
    this.render();
  }

  render() {
    const phaseLabel = this.phase === "rest" ? "Break" : "Focus";
    const pulseHint = this.telemetryAvailable
      ? "Opt-in Pulse Point Event marker (source=dashboard, not scored as off-PC Deep)"
      : "Pulse telemetry unavailable";

    this.mountEl.innerHTML = `
      <button type="button" class="pomo-pill ${this.running ? "running" : ""}" id="pomoToggleBtn" aria-expanded="${this.open}" title="Pomodoro timer">
        <span class="pomo-dot"></span>
        <span>${phaseLabel}</span>
        <span data-pomo-time>${fmt(this.remainingSec)}</span>
      </button>
      ${
        this.open
          ? `<div class="pomo-popover" role="dialog" aria-label="Pomodoro controls">
              <div class="pomo-presets">
                ${PRESETS.map(
                  (p) =>
                    `<button type="button" data-preset-work="${p.work}" data-preset-rest="${p.rest}"
                      class="${this.workMinutes === p.work && this.restMinutes === p.rest ? "active" : ""}"
                      ${this.running ? "disabled" : ""}>${p.label}</button>`
                ).join("")}
              </div>
              <div class="pomo-custom-row">
                <label for="pomoCustomMin">Custom min</label>
                <input id="pomoCustomMin" type="number" min="1" max="180" value="${this.workMinutes}" ${this.running ? "disabled" : ""}>
              </div>
              <div class="pomo-pulse-row">
                <label title="${pulseHint}">
                  <input type="checkbox" id="pomoPulseChk" ${this.logToPulse ? "checked" : ""} ${this.telemetryAvailable && !this.timerId ? "" : "disabled"}>
                  <span>Log Pulse marker</span>
                </label>
                <span>${this.telemetryAvailable ? (this.timerId ? "Locked" : "Opt-in") : "Off"}</span>
              </div>
              <div class="pomo-actions">
                ${
                  this.running
                    ? `<button type="button" id="pomoPauseBtn">Pause</button>`
                    : `<button type="button" class="btn-primary" id="pomoStartBtn">${this.timerId ? "Resume" : "Start"}</button>`
                }
                <button type="button" id="pomoStopBtn" ${this.timerId || this.running || this.phase === "rest" ? "" : "disabled"}>Stop</button>
              </div>
            </div>`
          : ""
      }
    `;

    this.mountEl.querySelector("#pomoToggleBtn")?.addEventListener("click", (e) => {
      e.stopPropagation();
      this.open = !this.open;
      this.render();
    });

    this.mountEl.querySelectorAll("[data-preset-work]").forEach((btn) => {
      btn.addEventListener("click", () => {
        this.selectPreset(Number(btn.dataset.presetWork), Number(btn.dataset.presetRest));
      });
    });

    this.mountEl.querySelector("#pomoCustomMin")?.addEventListener("change", (e) => {
      this.selectPreset(Number(e.target.value), this.restMinutes);
    });

    this.mountEl.querySelector("#pomoPulseChk")?.addEventListener("change", (e) => {
      this.logToPulse = Boolean(e.target.checked);
    });

    this.mountEl.querySelector("#pomoStartBtn")?.addEventListener("click", () => this.start());
    this.mountEl.querySelector("#pomoPauseBtn")?.addEventListener("click", () => this.pause());
    this.mountEl.querySelector("#pomoStopBtn")?.addEventListener("click", () => this.stop());
  }
}
