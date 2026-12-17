// In-browser mock of the Godi HTTP API (see docs/architecture.md).
// State lives in localStorage so a mother's check-in in one tab shows up live in the ASHA tab.

import { buildBabies, triage, rank, isColdNight, addDays, fabricatedMin, RED, YELLOW, GREEN } from "./logic.js";

const KEY = "godi-mock-state-v1";
const TONIGHT_MIN_C = 4.0; // the demo story: 4 degrees tonight
const ESCALATION_TIMEOUT_S = 180;

const memory = {};
const store = {
  get: (k) => (typeof localStorage !== "undefined" ? localStorage.getItem(k) : memory[k] ?? null),
  set: (k, v) => {
    if (typeof localStorage !== "undefined") localStorage.setItem(k, v);
    else memory[k] = v;
  },
  del: (k) => {
    if (typeof localStorage !== "undefined") localStorage.removeItem(k);
    else delete memory[k];
  },
};

export function todayIso() {
  const d = new Date();
  const p = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
}

function fresh() {
  const today = todayIso();
  return { date: today, babies: buildBabies(today), checkins: [], visits: {}, alerts: [], nextAlert: 1 };
}

function load() {
  try {
    const raw = store.get(KEY);
    if (raw) {
      const s = JSON.parse(raw);
      if (s.date === todayIso()) return s;
    }
  } catch (e) {
    /* fall through to a fresh state */
  }
  const s = fresh();
  save(s);
  return s;
}

function save(s) {
  store.set(KEY, JSON.stringify(s));
}

export function resetMock() {
  store.del(KEY);
  save(fresh());
}

function sleep(ms = 120) {
  return new Promise((r) => setTimeout(r, ms));
}

function lastCheckinOf(s, babyId) {
  for (let i = s.checkins.length - 1; i >= 0; i--) if (s.checkins[i].baby_id === babyId) return s.checkins[i];
  return null;
}

function refreshAlerts(s) {
  const now = Date.now();
  let changed = false;
  for (const a of s.alerts) {
    if (a.status === "open" && now - Date.parse(a.started_at) > ESCALATION_TIMEOUT_S * 1000) {
      a.status = "escalated";
      changed = true;
    }
  }
  if (changed) save(s);
}

function tonightPayload(s) {
  refreshAlerts(s);
  const today = s.date;
  const last = {};
  for (const b of s.babies) {
    const c = lastCheckinOf(s, b.id);
    if (c) last[b.id] = c;
  }
  const rows = rank(s.babies, today, TONIGHT_MIN_C, last, Date.now()).map((r) => {
    const c = last[r.baby_id];
    let state = "pending";
    if (c) state = c.status.toLowerCase();
    const v = s.visits[r.baby_id];
    if (v) state = v; // "visited" or "referred"
    return {
      ...r,
      state,
      latest_status: c ? c.status : null,
      latest_checkin_ts: c ? c.ts : null,
    };
  });
  return { date: today, forecast_min_c: TONIGHT_MIN_C, cold_night: isColdNight(TONIGHT_MIN_C), babies: rows };
}

const PROMPT_HI =
  "नमस्ते। आज रात बहुत ठंड है। बच्चे के पैर छूकर देखिए, गर्म हैं या ठंडे? बच्चा ठीक से दूध पी रहा है? चाहें तो थर्मामीटर से तापमान भी देखिए।";

function coaching(status, reasons) {
  if (status === GREEN) {
    return "बहुत अच्छा। आज रात भी बच्चे को सीने से लगाकर (त्वचा से त्वचा) गर्म रखिए। सिर पर टोपी और पैरों में मोज़े पहनाइए, और बार-बार दूध पिलाइए। कोई भी परेशानी लगे तो आशा दीदी या 108 को बुलाइए।";
  }
  if (status === YELLOW) {
    return "बच्चे को अभी अपनी छाती से लगाकर त्वचा से त्वचा में रखिए। टोपी और मोज़े पहनाइए, दरवाज़े का छेद बंद कीजिए और दूध पिलाइए। एक घंटे बाद दोबारा जांच कीजिए। आशा दीदी को भी खबर है।";
  }
  if (reasons.includes("temp_fever") && reasons.length === 1) {
    return "घबराइए नहीं। बच्चे को ज़्यादा कपड़ों में न लपेटिए, हल्का कपड़ा रखिए और दूध पिलाते रहिए। आशा दीदी को खबर दे दी गई है, वे आ रही हैं। ज़रूरत हो तो 108 पर फ़ोन कीजिए।";
  }
  return "घबराइए नहीं। बच्चे को तुरंत अपनी छाती से लगाकर कंबल से ढक लीजिए और सिर पर टोपी पहनाइए। आशा दीदी को खबर दे दी गई है, वे आ रही हैं। ज़रूरत हो तो 108 पर फ़ोन कीजिए।";
}

export const mockApi = {
  async health() {
    return { ok: true };
  },

  async sweep() {
    await sleep(600);
    return tonightPayload(load());
  },

  async tonight() {
    await sleep();
    return tonightPayload(load());
  },

  async baby(id) {
    await sleep();
    const s = load();
    const b = s.babies.find((x) => x.id === id);
    if (!b) throw new Error("baby not found");
    return { baby: b, checkins: s.checkins.filter((c) => c.baby_id === id).reverse() };
  },

  async promptAudio() {
    await sleep();
    return { audio_url: null, text_hi: PROMPT_HI };
  },

  async checkin(body) {
    await sleep(350);
    const s = load();
    const baby = s.babies.find((x) => x.id === body.baby_id);
    if (!baby) throw new Error("baby not found");
    const t = triage({ feet: body.feet, feeding: body.feeding, lethargic: body.lethargic, temp_c: body.temp_c });
    const out = {
      status: t.status,
      reasons_hi: t.reasons_hi,
      coaching_hi: coaching(t.status, t.reasons),
      audio_url: null,
    };
    s.checkins.push({
      baby_id: baby.id,
      ts: new Date().toISOString(),
      status: t.status,
      reasons_hi: t.reasons_hi,
      answers: { feet: body.feet, feeding: body.feeding, lethargic: body.lethargic ?? null, temp_c: body.temp_c ?? null },
    });
    // A new check-in reopens the baby's card (a baby visited earlier tonight can get cold again).
    if (t.status !== GREEN) delete s.visits[baby.id];
    if (t.status === RED) {
      const open = s.alerts.find((a) => a.baby_id === baby.id && a.status === "open");
      if (open) {
        out.alert_id = open.alert_id;
      } else {
        const alert = {
          alert_id: `AL${String(s.nextAlert++).padStart(3, "0")}`,
          baby_id: baby.id,
          baby_name: baby.name,
          mother_name: baby.mother_name,
          asha_id: baby.asha_id,
          reasons_hi: t.reasons_hi,
          status: "open",
          started_at: new Date().toISOString(),
        };
        s.alerts.push(alert);
        out.alert_id = alert.alert_id;
      }
    }
    save(s);
    return out;
  },

  async voiceUploadUrl() {
    await sleep(100);
    return { upload_url: null, key: `mock/voice-${Date.now()}.webm` };
  },

  async voiceParse() {
    await sleep(900);
    // Mock mode cannot transcribe. It returns a fixed Hindi sentence so the flow can be shown offline.
    return {
      transcript: "बच्चे के पैर ठंडे हैं और वो दूध नहीं पी रहा",
      answers: { feet: "cold", feeding: "poor", lethargic: null, temp_c: null },
      simulated: true,
    };
  },

  async visit({ baby_id, outcome }) {
    await sleep(150);
    const s = load();
    const state = outcome === "referred" ? "referred" : "visited";
    s.visits[baby_id] = state;
    for (const a of s.alerts) {
      if (a.baby_id === baby_id && (a.status === "open" || a.status === "escalated")) {
        a.status = "acked";
        a.acked_at = new Date().toISOString();
      }
    }
    save(s);
    return { ok: true, state };
  },

  async alerts() {
    await sleep(80);
    const s = load();
    refreshAlerts(s);
    return { alerts: [...s.alerts].reverse() };
  },

  async replay({ start, end }) {
    await sleep(500);
    const babies = buildBabies(start); // the same village, babies as they were on the first night
    const nights = [];
    let d = start;
    let guard = 0;
    while (d <= end && guard++ < 120) {
      const minC = fabricatedMin(d);
      const rows = rank(babies, d, minC);
      const high = rows.filter((r) => r.band === "high").map((r) => r.baby_id);
      nights.push({ date: d, min_c: minC, cold_night: isColdNight(minC), red: high.length, high });
      d = addDays(d, 1);
    }
    return { nights, simulated: true };
  },
};
