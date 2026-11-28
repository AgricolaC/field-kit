/** Typed local API client with CSRF token header and structured error normalization. */

function getToken() {
  const meta = document.querySelector('meta[name="dashboard-token"]');
  return meta ? meta.getAttribute("content") || "" : "";
}

async function request(url, { method = "GET", body = null } = {}) {
  const headers = {};
  if (method !== "GET") {
    headers["X-Dashboard-Token"] = getToken();
  }
  if (body !== null) {
    headers["Content-Type"] = "application/json";
  }
  const resp = await fetch(url, {
    method,
    headers,
    body: body !== null ? JSON.stringify(body) : undefined,
    credentials: "same-origin",
  });
  let data = null;
  try {
    data = await resp.json();
  } catch {
    throw new Error(`HTTP ${resp.status} from ${url}`);
  }
  if (!resp.ok || !data || data.ok === false) {
    const err = new Error((data && data.error) || `Request failed (${resp.status})`);
    err.status = resp.status;
    throw err;
  }
  return data;
}

export const api = {
  overview(pursuit) {
    const q = pursuit && pursuit !== "all" ? `?pursuit=${encodeURIComponent(pursuit)}` : "";
    return request(`/api/overview${q}`);
  },
  readiness(pursuit, days) {
    const params = new URLSearchParams({ pursuit });
    if (days != null) params.set("days", String(days));
    return request(`/api/readiness?${params.toString()}`);
  },
  telemetry(days = 7) {
    return request(`/api/telemetry?days=${encodeURIComponent(String(days))}`);
  },
  why({ item, grade }) {
    const params = new URLSearchParams();
    if (item != null) params.set("item", String(item));
    if (grade != null) params.set("grade", String(grade));
    return request(`/api/why?${params.toString()}`);
  },
  session(id) {
    const q = id ? `?id=${encodeURIComponent(id)}` : "";
    return request(`/api/session${q}`);
  },
  applets() {
    return request("/api/applets");
  },
  startSession(payload) {
    return request("/api/session/start", { method: "POST", body: payload });
  },
  submitAnswer(payload) {
    return request("/api/review/answer", { method: "POST", body: payload });
  },
  submitRelearn(payload) {
    return request("/api/review/relearn", { method: "POST", body: payload });
  },
  finishSession(payload) {
    return request("/api/session/finish", { method: "POST", body: payload });
  },
  overrideGrade(payload) {
    return request("/api/grade/override", { method: "POST", body: payload });
  },
  confirmWeights() {
    return request("/api/weights/confirm", { method: "POST", body: {} });
  },
  sync() {
    return request("/api/sync", { method: "POST", body: {} });
  },
  pomodoroEvent(payload) {
    return request("/api/pomodoro/event", { method: "POST", body: payload });
  },
  pursuitDetail(file) {
    return request(`/api/pursuit/detail?file=${encodeURIComponent(file)}`);
  },
  settleMilestone(payload) {
    return request("/api/pursuit/milestone/settle", { method: "POST", body: payload });
  },
  noteMilestone(payload) {
    return request("/api/pursuit/milestone/note", { method: "POST", body: payload });
  },
  deleteMilestone(payload) {
    return request("/api/pursuit/milestone/delete", { method: "POST", body: payload });
  },
  addMilestone(payload) {
    return request("/api/pursuit/milestone/add", { method: "POST", body: payload });
  },
  toggleTask(payload) {
    return request("/api/pursuit/task/toggle", { method: "POST", body: payload });
  },
  addTask(payload) {
    return request("/api/pursuit/task/add", { method: "POST", body: payload });
  },
};
