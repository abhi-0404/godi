// API client. VITE_API_URL empty -> built-in mock (src/mock). Otherwise real HTTP against API Gateway.
import { mockApi, resetMock, todayIso } from "./mock/api.js";

const BASE = String(import.meta.env.VITE_API_URL || "").trim().replace(/\/+$/, "");
export const MOCK = BASE === "";
export { todayIso };

async function http(method, path, body) {
  const res = await fetch(BASE + path, {
    method,
    headers: body ? { "Content-Type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!res.ok) {
    let msg = "";
    try {
      msg = (await res.json()).error || "";
    } catch (e) {
      /* ignore */
    }
    const err = new Error(msg || `HTTP ${res.status}`);
    err.status = res.status;
    throw err;
  }
  return res.json();
}

const qs = (o) => {
  const p = new URLSearchParams();
  Object.entries(o).forEach(([k, v]) => v !== undefined && v !== null && v !== "" && p.set(k, v));
  const s = p.toString();
  return s ? `?${s}` : "";
};

export const api = {
  health: () => (MOCK ? mockApi.health() : http("GET", "/health")),
  sweep: (date) => (MOCK ? mockApi.sweep(date) : http("POST", "/sweep", date ? { date } : {})),
  tonight: (ashaId = "A1", date) => (MOCK ? mockApi.tonight() : http("GET", `/tonight${qs({ asha_id: ashaId, date })}`)),
  baby: (id) => (MOCK ? mockApi.baby(id) : http("GET", `/babies/${encodeURIComponent(id)}`)),
  promptAudio: (babyId) => (MOCK ? mockApi.promptAudio(babyId) : http("GET", `/prompt-audio${qs({ baby_id: babyId })}`)),
  checkin: (payload) => (MOCK ? mockApi.checkin(payload) : http("POST", "/checkin", payload)),
  voiceUploadUrl: (babyId) => (MOCK ? mockApi.voiceUploadUrl(babyId) : http("GET", `/voice/upload-url${qs({ baby_id: babyId })}`)),
  async uploadAudio(url, blob) {
    if (MOCK || !url) return;
    const res = await fetch(url, { method: "PUT", headers: { "Content-Type": "audio/webm" }, body: blob });
    if (!res.ok) throw new Error(`upload failed (${res.status})`);
  },
  // Async voice: voiceStart returns {job} at once; voiceStatus is polled until COMPLETED or FAILED.
  voiceStart: (key) => (MOCK ? mockApi.voiceStart(key) : http("POST", "/voice/parse", { key })),
  voiceStatus: (job) => (MOCK ? mockApi.voiceStatus(job) : http("GET", `/voice/parse${qs({ job })}`)),
  visit: (babyId, outcome) =>
    MOCK ? mockApi.visit({ baby_id: babyId, outcome }) : http("POST", "/visit", { baby_id: babyId, outcome }),
  alerts: (ashaId = "A1") => (MOCK ? mockApi.alerts() : http("GET", `/alerts${qs({ asha_id: ashaId })}`)),
  district: (date) => (MOCK ? mockApi.district(date) : http("GET", `/district${qs({ date })}`)),
  quality: () => (MOCK ? mockApi.quality() : http("GET", "/quality")),
  replay: (start, end) => (MOCK ? mockApi.replay({ start, end }) : http("POST", "/replay", { start, end })),
};

// Mock only: the other tab wrote to localStorage, so refresh right away instead of waiting for the poll.
export function onMockChange(cb) {
  if (!MOCK) return () => {};
  const h = (e) => {
    if (e.key && e.key.startsWith("godi-mock")) cb();
  };
  window.addEventListener("storage", h);
  return () => window.removeEventListener("storage", h);
}

export function resetDemo() {
  if (MOCK) resetMock();
}

export const getQuality = () => api.quality();
