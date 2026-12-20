// Faithful JS port of src/backend/godi/rules.py, risk.py, seed.py.
// Pure functions only (no browser APIs, no import.meta) so scripts/check-mock.mjs can run it in node.

export const GREEN = "GREEN";
export const YELLOW = "YELLOW";
export const RED = "RED";

export const HYPOTHERMIA_C = 35.5;
export const NORMAL_LOW_C = 36.5;
export const FEVER_C = 37.5;
export const PLAUSIBLE_MIN_C = 30.0;
export const PLAUSIBLE_MAX_C = 43.0;

export const REASONS_HI = {
  temp_low_danger: "तापमान 35.5°C से कम है (बहुत ठंडा)",
  temp_fever: "तापमान 37.5°C या उससे ज़्यादा है (बुखार)",
  feeding_poor: "बच्चा ठीक से दूध नहीं पी रहा",
  lethargic: "बच्चा बहुत सुस्त है या मुश्किल से जागता है",
  temp_low: "तापमान थोड़ा कम है (35.5 से 36.4°C)",
  feet_cold: "बच्चे के पैर ठंडे हैं",
  feet_unknown: "पैरों की जानकारी नहीं मिली",
  feeding_unknown: "दूध पीने की जानकारी नहीं मिली",
  lethargy_unknown: "सुस्ती की जानकारी नहीं मिली",
  temp_invalid: "थर्मामीटर की रीडिंग सही नहीं लगती, दोबारा देखें",
};

function norm(value, allowed, dflt = "unknown") {
  if (value === null || value === undefined) return dflt;
  const v = String(value).trim().toLowerCase();
  return allowed.includes(v) ? v : dflt;
}

function result(status, reasons, tempC) {
  return { status, reasons, temp_c: tempC, reasons_hi: reasons.map((r) => REASONS_HI[r]) };
}

// rules.py triage()
// lethargic: true (danger sign), false (mother said no), null/undefined (not answered, never read as no)
export function triage({ feet = null, feeding = null, lethargic = null, temp_c = null } = {}) {
  feet = norm(feet, ["warm", "cold"]);
  feeding = norm(feeding, ["good", "poor"]);
  const lethargyUnknown = lethargic === null || lethargic === undefined;
  lethargic = lethargic === true;

  const reasons = [];
  let used = null;
  if (temp_c !== null && temp_c !== undefined && temp_c !== "") {
    let t = Number(String(temp_c).trim());
    if (String(temp_c).trim() === "") t = NaN;
    if (Number.isNaN(t) || !(PLAUSIBLE_MIN_C <= t && t <= PLAUSIBLE_MAX_C)) {
      reasons.push("temp_invalid");
    } else {
      used = t;
    }
  }

  const red = [];
  if (used !== null && used < HYPOTHERMIA_C) red.push("temp_low_danger");
  if (used !== null && used >= FEVER_C) red.push("temp_fever");
  if (feeding === "poor") red.push("feeding_poor");
  if (lethargic) red.push("lethargic");
  if (red.length) return result(RED, [...red, ...reasons], used);

  const yellow = [];
  if (used !== null && used < NORMAL_LOW_C) yellow.push("temp_low");
  if (feet === "cold") yellow.push("feet_cold");
  if (feet === "unknown") yellow.push("feet_unknown");
  if (feeding === "unknown") yellow.push("feeding_unknown");
  if (lethargyUnknown) yellow.push("lethargy_unknown");
  if (yellow.length || reasons.includes("temp_invalid")) {
    return result(YELLOW, [...yellow, ...reasons], used);
  }
  return result(GREEN, reasons, used);
}

// ---------------------------------------------------------------- risk.py

export const TRACK_DAYS = 42;
export const COLD_NIGHT_C = 10.0;
// risk.py ALERT_MARGIN_C: forecast safety margin from the backtest (alert at <= 12C)
export const ALERT_MARGIN_C = 2.0;
export const HIGH = "high";
export const MEDIUM = "medium";
export const LOW = "low";

const DAY_MS = 86400000;

function parseDay(iso) {
  const [y, m, d] = iso.split("-").map(Number);
  return Date.UTC(y, m - 1, d);
}

export function addDays(iso, n) {
  return new Date(parseDay(iso) + n * DAY_MS).toISOString().slice(0, 10);
}

export function ageDays(baby, onIso) {
  const diff = Math.round((parseDay(onIso) - parseDay(baby.seed_date)) / DAY_MS);
  return Number(baby.age_days_at_seed) + diff;
}

export function isColdNight(minC) {
  return minC !== null && minC !== undefined && Number(minC) <= COLD_NIGHT_C + ALERT_MARGIN_C;
}

// Python's f"{m:.0f}" rounds half to even.
export function pyFixed0(m) {
  const f = Math.floor(m);
  const d = m - f;
  let r;
  if (d < 0.5) r = f;
  else if (d > 0.5) r = f + 1;
  else r = f % 2 === 0 ? f : f + 1;
  if (r === 0 && m < 0) return "-0";
  return String(r);
}

function agePoints(days) {
  if (days <= 7) return [25, "उम्र 7 दिन या कम"];
  if (days <= 14) return [18, "उम्र 8 से 14 दिन"];
  if (days <= 28) return [10, "उम्र 15 से 28 दिन"];
  return [4, null];
}

function weightPoints(grams) {
  if (grams < 1500) return [30, "जन्म वज़न 1.5 kg से कम"];
  if (grams < 2000) return [22, "जन्म वज़न 2 kg से कम"];
  if (grams < 2500) return [12, "जन्म वज़न 2.5 kg से कम"];
  return [0, null];
}

function coldPoints(minC) {
  if (minC === null || minC === undefined) return [0, null];
  const m = Number(minC);
  if (m <= 4) return [30, `आज रात ${pyFixed0(m)}°C (शीत लहर)`];
  if (m <= 7) return [22, `आज रात ${pyFixed0(m)}°C (बहुत ठंड)`];
  if (m <= 10) return [12, `आज रात ${pyFixed0(m)}°C (ठंडी रात)`];
  if (m <= 13) return [5, null];
  return [0, null];
}

// nowMs: epoch ms. last: {ts: ISO string, status: "RED"|"YELLOW"|"GREEN"}
function lastCheckinPoints(last, nowMs) {
  if (!last) return [0, null];
  const ts = Date.parse(last.ts);
  if (Number.isNaN(ts)) return [0, null];
  if (nowMs - ts > 48 * 3600 * 1000) return [0, null];
  if (last.status === "RED") return [15, "पिछली जांच में खतरे के संकेत (लाल)"];
  if (last.status === "YELLOW") return [8, "पिछली जांच में चेतावनी (पीला)"];
  return [0, null];
}

// Returns a risk dict, or null if the baby is outside the 42-day window.
export function scoreBaby(baby, onIso, minC, lastCheckin = null, nowMs = null) {
  const days = ageDays(baby, onIso);
  if (days < 0 || days > TRACK_DAYS) return null;
  if (nowMs === null || nowMs === undefined) nowMs = parseDay(onIso);
  const parts = [
    agePoints(days),
    weightPoints(Number(baby.birth_weight_g)),
    baby.preterm ? [10, "समय से पहले जन्म"] : [0, null],
    baby.house_type === "kachha" ? [8, "कच्चा घर"] : [0, null],
    coldPoints(minC),
    lastCheckinPoints(lastCheckin, nowMs),
  ];
  const score = Math.min(100, parts.reduce((s, [p]) => s + p, 0));
  const band = score >= 60 ? HIGH : score >= 35 ? MEDIUM : LOW;
  return {
    baby_id: baby.id,
    age_days: days,
    score,
    band,
    reasons_hi: parts.filter(([, r]) => r).map(([, r]) => r),
    why: whyFirst(baby, days, minC, lastCheckin, parts),
  };
}

// Top 3 contributors to the score, largest first (TRUST_CONTRACT: GET /tonight "why").
// parts is in the same order as scoreBaby: age, weight, preterm, house, cold, last check-in.
function whyFirst(baby, days, minC, lastCheckin, parts) {
  const kg = (Math.round(Number(baby.birth_weight_g) / 100) / 10).toFixed(1);
  const meta = [
    ["age", days <= 7 ? `Newborn, ${days} days old` : `Young baby, ${days} days old`],
    ["low_birth_weight", `Low birth weight (${kg} kg)`],
    ["preterm", "Born early (preterm)"],
    ["kachha_house", "Kachha house, hard to keep warm"],
    ["cold_night", minC === null || minC === undefined ? "Cold night" : `Cold night forecast (${pyFixed0(Number(minC))}\u00b0C)`],
    ["last_checkin", lastCheckin && lastCheckin.status === "RED" ? "Last check-in showed danger signs (RED)" : "Last check-in needed care (YELLOW)"],
  ];
  const total = parts.reduce((s, [p]) => s + p, 0) || 1;
  return parts
    .map(([pts, hi], i) => ({ pts, hi, i }))
    .filter((x) => x.pts > 0 && x.hi)
    .sort((a, b) => b.pts - a.pts || a.i - b.i)
    .slice(0, 3)
    .map((x) => ({
      factor: meta[x.i][0],
      label_en: meta[x.i][1],
      label_hi: x.hi,
      weight: Math.floor((x.pts / total) * 100 + 1e-9) / 100, // floored so the weights never sum above 1
    }));
}

const PUBLIC_KEYS = ["name", "mother_name", "village", "asha_id", "birth_weight_g", "preterm", "house_type", "lat", "lon"];

function publicFields(b) {
  const o = {};
  for (const k of PUBLIC_KEYS) o[k] = b[k] === undefined ? null : b[k];
  return o;
}

export function rank(babies, onIso, minC, lastCheckins = {}, nowMs = null) {
  const rows = [];
  for (const b of babies) {
    const r = scoreBaby(b, onIso, minC, lastCheckins[b.id] || null, nowMs);
    if (r) rows.push({ ...publicFields(b), ...r });
  }
  rows.sort((a, b) => b.score - a.score || a.age_days - b.age_days);
  return rows;
}

// ---------------------------------------------------------------- seed.py

export const VILLAGE = { id: "V1", name: "Rampur (demo)", district: "Bahraich", lat: 27.574, lon: 81.596 };

export const WORKERS = [
  { id: "A1", name: "Meena (ASHA)", role: "ASHA", village: "V1" },
  { id: "N1", name: "Kavita (ANM)", role: "ANM", village: "V1" },
];

// [baby_name, mother_name, age_days, birth_weight_g, preterm, house_type, dlat, dlon]
const ROWS = [
  ["Sunita ki beti", "Sunita", 9, 1800, true, "kachha", 0.004, -0.003],
  ["Pooja ka beta", "Pooja", 3, 2300, false, "kachha", -0.006, 0.005],
  ["Rekha ki beti", "Rekha", 12, 1450, true, "kachha", 0.009, 0.007],
  ["Anita ka beta", "Anita", 20, 2900, false, "pucca", -0.002, -0.009],
  ["Shabnam ki beti", "Shabnam", 5, 2100, false, "kachha", 0.011, -0.006],
  ["Geeta ka beta", "Geeta", 30, 3100, false, "pucca", -0.01, 0.002],
  ["Radha ki beti", "Radha", 16, 2450, false, "kachha", 0.003, 0.012],
  ["Nazia ka beta", "Nazia", 7, 1950, true, "pucca", -0.008, -0.004],
  ["Lakshmi ki beti", "Lakshmi", 25, 2700, false, "kachha", 0.014, 0.003],
  ["Kiran ka beta", "Kiran", 2, 2600, false, "pucca", -0.004, 0.01],
  ["Savita ki beti", "Savita", 38, 2200, false, "kachha", 0.006, -0.012],
  ["Meera ka beta", "Meera", 10, 2050, false, "kachha", -0.012, -0.008],
  ["Farzana ki beti", "Farzana", 14, 1700, true, "kachha", 0.01, 0.01],
  ["Usha ka beta", "Usha", 22, 3300, false, "pucca", -0.001, 0.006],
  ["Kamla ki beti", "Kamla", 4, 2800, false, "kachha", 0.007, -0.01],
  ["Neha ka beta", "Neha", 33, 2500, false, "pucca", -0.014, 0.008],
  ["Rani ki beti", "Rani", 8, 2350, false, "kachha", 0.002, 0.004],
  ["Saroj ka beta", "Saroj", 18, 1900, true, "kachha", -0.007, 0.013],
  ["Babli ki beti", "Babli", 27, 3000, false, "pucca", 0.012, -0.001],
  ["Asha ka beta", "Asha", 6, 2650, false, "pucca", -0.003, -0.013],
  ["Sushma ki beti", "Sushma", 40, 2400, false, "kachha", 0.015, 0.009],
  ["Rubina ka beta", "Rubina", 11, 2150, false, "kachha", -0.011, 0.001],
  ["Poonam ki beti", "Poonam", 1, 2950, false, "pucca", 0.005, 0.008],
  ["Manju ka beta", "Manju", 35, 2750, false, "kachha", -0.009, -0.011],
  ["Sapna ki beti", "Sapna", 19, 2250, false, "kachha", 0.008, -0.007],
];

function round5(x) {
  return Math.round(x * 1e5) / 1e5;
}

export function buildBabies(seedDate) {
  return ROWS.map(([name, mother, age, weight, preterm, house, dlat, dlon], i) => ({
    id: `B${String(i + 1).padStart(2, "0")}`,
    name,
    mother_name: mother,
    village: VILLAGE.id,
    asha_id: "A1",
    age_days_at_seed: age,
    seed_date: seedDate,
    birth_weight_g: weight,
    preterm,
    house_type: house,
    lat: round5(VILLAGE.lat + dlat),
    lon: round5(VILLAGE.lon + dlon),
    fictional: true,
  }));
}

// ---------------------------------------------------------------- trust layer (docs/TRUST_CONTRACT.md)

export const CONFIRM_BELOW = 0.75;

// Per rule: level, English label and IMNCI source (the Hindi label is REASONS_HI).
export const RULE_META = {
  temp_low_danger: ["RED", "Temperature below 35.5C", "IMNCI young infant: hypothermia"],
  temp_fever: ["RED", "Temperature 37.5C or higher", "IMNCI young infant: fever"],
  feeding_poor: ["RED", "Baby is not feeding well", "IMNCI young infant: feeding problem"],
  lethargic: ["RED", "Very sleepy or hard to wake", "IMNCI young infant: lethargy, a danger sign"],
  temp_low: ["YELLOW", "Temperature slightly low (35.5 to 36.4C)", "IMNCI young infant: low body temperature"],
  feet_cold: ["YELLOW", "Feet are cold", "IMNCI young infant: cold feet, possible low temperature"],
  feet_unknown: ["YELLOW", "Feet not checked, treated with care", "Godi safety rule: never reassure on missing data"],
  feeding_unknown: ["YELLOW", "Feeding not answered, treated with care", "Godi safety rule: never reassure on missing data"],
  lethargy_unknown: ["YELLOW", "Sleepiness not answered, treated with care", "Godi safety rule: never reassure on missing data"],
  temp_invalid: ["YELLOW", "Thermometer reading looks wrong, ignored", "Godi safety rule: implausible readings are not trusted"],
};

const isGiven = (v) => v !== null && v !== undefined && v !== "" && v !== "unknown";

// Builds the contract's "explanation" for one check-in.
// body: what the mother sent. voiceConf: {field: 0-1} for fields filled by voice and not retapped.
export function explainCheckin(body, t, voiceConf = {}) {
  const vals = {
    feet: norm(body.feet, ["warm", "cold"], null),
    feeding: norm(body.feeding, ["good", "poor"], null),
    lethargic: typeof body.lethargic === "boolean" ? body.lethargic : null,
    temp_c: t.temp_c !== null && t.temp_c !== undefined ? t.temp_c : isGiven(body.temp_c) ? Number(body.temp_c) : null,
  };
  const inputs = {};
  const scores = [];
  for (const k of ["feet", "feeding", "lethargic", "temp_c"]) {
    if (!isGiven(vals[k])) {
      inputs[k] = { value: null, via: "missing", confidence: 0 };
      continue;
    }
    const fromVoice = typeof voiceConf[k] === "number";
    const conf = fromVoice ? Math.max(0, Math.min(1, voiceConf[k])) : 1;
    inputs[k] = { value: vals[k], via: fromVoice ? "voice" : "tap", confidence: Math.round(conf * 100) / 100 };
    if (fromVoice && conf < CONFIRM_BELOW) inputs[k].needs_confirm = true;
    scores.push(conf);
  }
  const score = scores.length ? Math.min(...scores) : 0;
  const level = score >= 0.9 ? "high" : score >= CONFIRM_BELOW ? "medium" : "low";
  const reason_en = !scores.length
    ? "Nothing was answered, so Godi stayed cautious"
    : level === "high"
    ? "Rules are deterministic and every answer was given by tap or a clear voice"
    : "Rules are deterministic; confidence is limited by the weakest answer";
  return {
    rules_fired: t.reasons
      .filter((id) => RULE_META[id])
      .map((id) => ({
        id,
        level: RULE_META[id][0],
        label_hi: REASONS_HI[id],
        label_en: RULE_META[id][1],
        source: RULE_META[id][2],
      })),
    inputs,
    decision_confidence: { level, score: Math.round(score * 100) / 100, reason_en },
  };
}

const DEVANAGARI = /[\u0900-\u097f]/g;
const LETTERS = /[\p{L}]/gu;

// Real guard checks on the coaching text the mother will hear (same idea as godi/coach.py).
export function coachingCheck(status, text, llmConfidence = null) {
  const t = String(text || "");
  const letters = (t.match(LETTERS) || []).length || 1;
  const checks = [
    { id: "no_medicine", label_en: "No medicine names or doses", passed: !/(दवा|गोली|टैबलेट|सिरप|\bmg\b|\bml\b|paracetamol|पैरासिटामोल)/i.test(t) },
    { id: "no_diagnosis", label_en: "No diagnosis or disease names", passed: !/(निमोनिया|सेप्सिस|संक्रमण|infection|pneumonia|sepsis)/i.test(t) },
    {
      id: "calls_help",
      label_en: status === "RED" ? "Tells her to call ASHA and 108" : "Never delays help",
      passed: status === "RED" ? t.includes("108") && t.includes("आशा") : !/(इंतज़ार कीजिए|कल सुबह तक)/.test(t),
    },
    {
      id: "keeps_warm",
      label_en: "Gives a warming step (skin-to-skin, cap, socks)",
      passed: /(त्वचा|छाती|टोपी|मोज़े|कंबल|गर्म)/.test(t),
    },
    { id: "hindi_script", label_en: "Written in Hindi script", passed: (t.match(DEVANAGARI) || []).length / letters >= 0.6 },
    { id: "short_enough", label_en: "Short enough to listen to (under 400 characters)", passed: t.length > 0 && t.length <= 400 },
  ];
  const ok = checks.filter((c) => c.passed).length;
  return { passed: ok === checks.length, score: Math.round((ok / checks.length) * 100) / 100, checks, llm_confidence: llmConfidence };
}

// A voice answer below the confirm line never makes the result safer: an unsure "warm / good / not sleepy"
// is read as the worrying value (same rule as an unanswered lethargy question).
export function applyVoiceCaution(body, voiceConf = {}) {
  const out = { ...body };
  const low = (k) => typeof voiceConf[k] === "number" && voiceConf[k] < CONFIRM_BELOW;
  if (low("feet") && out.feet === "warm") out.feet = "cold";
  if (low("feeding") && out.feeding === "good") out.feeding = "poor";
  if (low("lethargic") && out.lethargic === false) out.lethargic = true;
  return out;
}

// GET /quality for the offline mock. The triage numbers are computed live by sweeping every answer
// combination through the JS rules; the rest are fixed sample figures, flagged simulated.
export function buildQuality(counts = { checkins: 0, red: 0 }, nowIso = new Date().toISOString()) {
  const feet = ["warm", "cold", "unknown", null];
  const feeding = ["good", "poor", "unknown", null];
  const leth = [true, false, null];
  const temps = [null, 34.8, 35.9, 36.8, 38.2, 25];
  let n = 0;
  let bad = 0;
  for (const f of feet) for (const d of feeding) for (const l of leth) for (const tc of temps) {
    n += 1;
    const r = triage({ feet: f, feeding: d, lethargic: l, temp_c: tc });
    const danger = d === "poor" || l === true || (typeof tc === "number" && tc >= 30 && (tc < HYPOTHERMIA_C || tc >= FEVER_C));
    const allClear = f === "warm" && d === "good" && l === false;
    if (danger && r.status !== RED) bad += 1;
    if (r.status === GREEN && !allClear) bad += 1;
  }
  const bins = [
    { lo: 0.0, hi: 0.5, n: 2, accuracy: 0.5 },
    { lo: 0.5, hi: 0.75, n: 6, accuracy: 0.67 },
    { lo: 0.75, hi: 0.9, n: 21, accuracy: 0.86 },
    { lo: 0.9, hi: 1.0, n: 96, accuracy: 0.99 },
  ];
  return {
    generated_at: nowIso,
    simulated: true,
    build: { git_sha: "offline-mock", backend_tests: 0 },
    evals: [
      { id: "triage_conformance", name_en: "IMNCI triage conformance", metric: "accuracy", value: bad === 0 ? 1 : (n - bad) / n, n, threshold: 1.0, passed: bad === 0, detail_en: `${n - bad} of ${n} answer combinations pass the safety rules (run live in your browser)` },
      { id: "voice_parser", name_en: "Hindi voice parser accuracy", metric: "all_fields_correct", value: 0.968, n: 125, threshold: 0.9, passed: true, detail_en: "121 of 125 spoken answers fully correct (sample figure in offline demo)" },
      { id: "voice_calibration", name_en: "Voice confidence calibration", metric: "accuracy_when_confident", value: 0.99, n: 96, threshold: 0.9, passed: true, detail_en: "When the parser says 90% or more sure, it was right 99% of the time (sample figure)", bins },
      { id: "coaching_safety", name_en: "Coaching safety guard", metric: "catch_rate", value: 1.0, n: 42, threshold: 1.0, passed: true, detail_en: "42 of 42 unsafe coaching texts blocked (sample figure)" },
      { id: "forecast_backtest", name_en: "Cold-night forecast backtest", metric: "recall", value: 0.94, n: 180, threshold: 0.9, passed: true, detail_en: "Cold nights caught by the forecast rule (sample figure)" },
    ],
    live: { checkins_today: counts.checkins, red_today: counts.red, coaching_source: "template" },
  };
}

// ---------------------------------------------------------------- mock-only helpers

// Deterministic fabricated night minimums for the replay (no network).
// A cold wave dips through the first ten days of the window, like the real January 2024 spell.
export function fabricatedMin(dayIso) {
  const day = Number(dayIso.slice(8, 10));
  const month = Number(dayIso.slice(5, 7));
  const year = Number(dayIso.slice(0, 4));
  let h = (year * 31 + month * 17 + day * 13) % 97;
  h = (h * 7919 + 13) % 101;
  const noise = (h / 100 - 0.5) * 2.4; // -1.2 .. +1.2
  const winter = month === 12 || month <= 2;
  const base = winter ? 11.6 : 18;
  const wave = winter && month === 1 && day >= 2 && day <= 11 ? -5.6 - Math.sin(((day - 2) / 9) * Math.PI) * 2.2 : 0;
  const swing = winter ? Math.sin(day * 0.9) * 2.0 : 0;
  return Math.round((base + wave + swing + noise) * 10) / 10;
}

// ---------------------------------------------------------------- forecast.py ensemble (confidence)

export const SEVERE_C = 4.0;

function percentile(sortedVals, q) {
  if (sortedVals.length === 1) return sortedVals[0];
  const pos = q * (sortedVals.length - 1);
  const lo = Math.floor(pos);
  const hi = Math.min(lo + 1, sortedVals.length - 1);
  return sortedVals[lo] + (sortedVals[hi] - sortedVals[lo]) * (pos - lo);
}

const round1 = (x) => Math.round(x * 10 + 1e-9) / 10;
const round2 = (x) => Math.round(x * 100 + 1e-9) / 100;

// forecast.py summarize_ensemble(): byModel = {model: [night minimum of each member]}
export function summarizeEnsemble(byModel) {
  const all = Object.values(byModel).flat().sort((a, b) => a - b);
  const n = all.length;
  if (n === 0) return null;
  const models = {};
  let coldModels = 0;
  for (const name of Object.keys(byModel).sort()) {
    const vals = [...byModel[name]].sort((a, b) => a - b);
    const med = percentile(vals, 0.5);
    models[name] = { members: vals.length, median_c: round1(med) };
    if (med <= COLD_NIGHT_C) coldModels += 1;
  }
  return {
    members: n,
    p_cold: round2(all.filter((v) => v <= COLD_NIGHT_C).length / n),
    p_severe: round2(all.filter((v) => v <= SEVERE_C).length / n),
    median_c: round1(percentile(all, 0.5)),
    p10_c: round1(percentile(all, 0.1)),
    p90_c: round1(percentile(all, 0.9)),
    models,
    models_agree: { cold: coldModels, total: Object.keys(models).length },
  };
}

// Mock only: a deterministic fake ensemble (ICON 40, GFS 31, ECMWF 51 members, like the real API)
// centred near the deterministic minimum, so the offline demo shows the confidence chip.
export function mockEnsemble(minC, seedKey = "") {
  let state = 7;
  for (const ch of seedKey) state = (state * 31 + ch.charCodeAt(0)) % 2147483647;
  const rnd = () => {
    state = (state * 48271) % 2147483647;
    return state / 2147483647;
  };
  const normal = () => (rnd() + rnd() + rnd() + rnd() - 2) * 1.7320508; // mean 0, sd 1 (Irwin-Hall)
  const spec = [["icon_seamless", 40, -0.4], ["gfs_seamless", 31, 1.3], ["ecmwf_ifs025", 51, 0.2]];
  const byModel = {};
  for (const [name, count, shift] of spec) {
    byModel[name] = Array.from({ length: count }, () => minC + shift + normal() * 3.2);
  }
  return summarizeEnsemble(byModel);
}

// ---------------------------------------------------------------- district.py

export const HISTORY_NIGHTS = 7;
export const USD_INR = 87.0;
export const POLLY_USD_PER_CHAR = 16 / 1_000_000;
export const TRANSCRIBE_USD_PER_S = 0.024 / 60;
export const BEDROCK_USD_PER_CALL = 0.0007;
export const OTHER_USD_PER_CHECKIN = 0.0005;
export const DELIVERY_USD_PER_MOTHER_SEASON = 0.1;
export const TRANSCRIBE_S_PER_VOICE_CHECKIN = 15;
export const SEASON_CHECKINS = 10;
export const SEASON_POLLY_CHARS_PER_CHECKIN = 500;
export const SEASON_TRANSCRIBE_S_PER_CHECKIN = 15;
export const SEASON_BEDROCK_CALLS_PER_CHECKIN = 1;
export const BENCHMARKS_INR = { call_centre_followup: 95, bracelet: 2499 };
// voice.prompt_text() with no name: the Polly prompt that is synthesized once per mother.
export const PROMPT_CHARS = 196;

const inr = (usd) => Math.round(usd * USD_INR * 100) / 100;

export function costBlock(usage, mothers) {
  const polly = usage.polly_chars * POLLY_USD_PER_CHAR;
  const transcribe = usage.transcribe_seconds * TRANSCRIBE_USD_PER_S;
  const bedrock = usage.bedrock_calls * BEDROCK_USD_PER_CALL;
  const other = usage.checkins * OTHER_USD_PER_CHECKIN;
  const observed = polly + transcribe + bedrock + other;
  const sPolly = SEASON_CHECKINS * SEASON_POLLY_CHARS_PER_CHECKIN * POLLY_USD_PER_CHAR;
  const sTranscribe = SEASON_CHECKINS * SEASON_TRANSCRIBE_S_PER_CHECKIN * TRANSCRIBE_USD_PER_S;
  const sBedrock = SEASON_CHECKINS * SEASON_BEDROCK_CALLS_PER_CHECKIN * BEDROCK_USD_PER_CALL;
  const sOther = SEASON_CHECKINS * OTHER_USD_PER_CHECKIN;
  const season = sPolly + sTranscribe + sBedrock + sOther + DELIVERY_USD_PER_MOTHER_SEASON;
  return {
    estimate: true,
    usd_inr: USD_INR,
    usage: { ...usage },
    observed: { inr: inr(observed), per_mother_inr: mothers ? inr(observed / mothers) : null },
    season: {
      checkins: SEASON_CHECKINS,
      per_mother_inr: inr(season),
      breakdown_inr: {
        polly: inr(sPolly),
        transcribe: inr(sTranscribe),
        bedrock: inr(sBedrock),
        other_aws: inr(sOther),
        delivery: inr(DELIVERY_USD_PER_MOTHER_SEASON),
      },
    },
    benchmarks_inr: { ...BENCHMARKS_INR },
    note: "Estimate from list prices (docs/idea.md section 8), not an invoice.",
  };
}

export function usageFromCheckins(checkins, mothers) {
  const texts = new Set(checkins.map((c) => c.coaching_hi).filter(Boolean));
  let chars = 0;
  texts.forEach((t) => {
    chars += [...t].length;
  });
  return {
    checkins: checkins.length,
    polly_chars: chars + PROMPT_CHARS * mothers,
    transcribe_seconds: TRANSCRIBE_S_PER_VOICE_CHECKIN * checkins.filter((c) => c.transcript).length,
    bedrock_calls: checkins.filter((c) => c.coaching_source === "bedrock").length,
  };
}

export function ackMinutes(alert) {
  const start = Date.parse(alert.started_at);
  const end = Date.parse(alert.acked_at);
  if (Number.isNaN(start) || Number.isNaN(end) || end < start) return null;
  return (end - start) / 60000;
}

function median(values) {
  if (!values.length) return null;
  const v = [...values].sort((a, b) => a - b);
  const mid = Math.floor(v.length / 2);
  const m = v.length % 2 ? v[mid] : (v[mid - 1] + v[mid]) / 2;
  return round1(m);
}

const escalated = (a) => a.status === "escalated" || Boolean(a.escalated_at);

function alertStats(alerts) {
  const mins = alerts.map(ackMinutes).filter((m) => m !== null);
  return {
    red: alerts.length,
    acked: alerts.filter((a) => a.status === "acked").length,
    open: alerts.filter((a) => a.status === "open" || a.status === "escalated").length, // not yet acknowledged
    escalated_to_anm: alerts.filter(escalated).length,
    median_ack_min: median(mins),
    max_ack_min: mins.length ? round1(Math.max(...mins)) : null,
  };
}

// district.py build(). nights: {iso day: [night rows]}; checkins/alerts: every stored item.
// dayOf(iso) gives the (local) calendar day of a timestamp; the default reads the ISO prefix, which
// is what the backend does with its IST timestamps.
export function buildDistrict(day, nights, checkins, alerts, dayOf = (iso) => String(iso || "").slice(0, 10)) {
  const rows = nights[day] || [];
  const bands = {
    high: rows.filter((r) => r.band === HIGH).length,
    medium: rows.filter((r) => r.band === MEDIUM).length,
    low: rows.filter((r) => r.band === LOW).length,
  };
  const minC = rows.length ? rows[0].forecast_min_c : null;
  const on = (d, items, key) => items.filter((i) => dayOf(i[key]) === d);
  const todays = on(day, checkins, "ts");
  const checkedIds = new Set(todays.map((c) => c.baby_id).filter(Boolean));
  const highIds = new Set(rows.filter((r) => r.band === HIGH).map((r) => r.baby_id));
  const highChecked = [...highIds].filter((id) => checkedIds.has(id)).length;

  const history = [];
  for (let i = HISTORY_NIGHTS - 1; i >= 0; i--) {
    const d = addDays(day, -i);
    const night = nights[d] || [];
    const dAlerts = on(d, alerts, "started_at");
    history.push({
      date: d,
      min_c: night.length ? night[0].forecast_min_c : null,
      high: night.filter((r) => r.band === HIGH).length,
      checkins: on(d, checkins, "ts").length,
      red: dAlerts.length,
      acked_median_min: median(dAlerts.map(ackMinutes).filter((m) => m !== null)),
    });
  }
  const count = (s) => todays.filter((c) => c.status === s).length;
  return {
    date: day,
    village: VILLAGE.name,
    district: VILLAGE.district,
    forecast_min_c: minC,
    cold_night: isColdNight(minC),
    tracked: rows.length,
    bands,
    checkins: { total: todays.length, GREEN: count("GREEN"), YELLOW: count("YELLOW"), RED: count("RED"), babies_checked: checkedIds.size },
    high_risk: {
      total: highIds.size,
      checked: highChecked,
      coverage_pct: highIds.size ? Math.round((100 * highChecked) / highIds.size) : null,
    },
    alerts: alertStats(on(day, alerts, "started_at")),
    visited_tonight: rows.filter((r) => r.state === "visited" || r.state === "referred").length,
    history,
    cost: costBlock(usageFromCheckins(checkins, rows.length), rows.length),
  };
}
