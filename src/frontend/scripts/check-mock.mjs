// Quick assertions that the JS mock matches the Python rules.py / risk.py expectations.
// Run: node scripts/check-mock.mjs
import assert from "node:assert/strict";
import {
  triage, scoreBaby, rank, buildBabies, REASONS_HI, pyFixed0, addDays,
  summarizeEnsemble, mockEnsemble, buildDistrict, costBlock, usageFromCheckins, PROMPT_CHARS,
} from "../src/mock/logic.js";

let n = 0;
const ok = (name, fn) => {
  fn();
  n += 1;
  console.log(`ok ${n} - ${name}`);
};

const WARM_GOOD = { feet: "warm", feeding: "good", lethargic: false };

ok("triage temperature thresholds", () => {
  assert.equal(triage({ ...WARM_GOOD, temp_c: 35.4 }).status, "RED");
  assert.equal(triage({ ...WARM_GOOD, temp_c: 35.5 }).status, "YELLOW");
  assert.equal(triage({ ...WARM_GOOD, temp_c: 36.4 }).status, "YELLOW");
  assert.equal(triage({ ...WARM_GOOD, temp_c: 36.5 }).status, "GREEN");
  assert.equal(triage({ ...WARM_GOOD, temp_c: 37.4 }).status, "GREEN");
  assert.equal(triage({ ...WARM_GOOD, temp_c: 37.5 }).status, "RED");
});

ok("triage danger signs", () => {
  assert.equal(triage({ feet: "warm", feeding: "poor" }).status, "RED");
  assert.deepEqual(triage({ feet: "warm", feeding: "poor" }).reasons, ["feeding_poor"]);
  assert.equal(triage({ ...WARM_GOOD, lethargic: true }).status, "RED");
  assert.equal(triage({ feet: "cold", feeding: "poor" }).status, "RED");
});

ok("triage never reassures on missing data", () => {
  assert.equal(triage({}).status, "YELLOW");
  assert.deepEqual(triage({}).reasons, ["feet_unknown", "feeding_unknown", "lethargy_unknown"]);
  assert.equal(triage({ feet: "warm", feeding: "good", temp_c: 36.8 }).status, "YELLOW");
  assert.equal(triage({ feet: "warm" }).status, "YELLOW");
  assert.equal(triage({ feet: "banana", feeding: "good" }).status, "YELLOW");
  assert.equal(triage({ feet: "cold", feeding: "good" }).status, "YELLOW");
  assert.equal(triage({ ...WARM_GOOD }).status, "GREEN");
});

ok("triage implausible temperature is ignored and flagged", () => {
  const t = triage({ ...WARM_GOOD, temp_c: 25 });
  assert.equal(t.status, "YELLOW");
  assert.deepEqual(t.reasons, ["temp_invalid"]);
  assert.equal(t.temp_c, null);
  assert.equal(triage({ ...WARM_GOOD, temp_c: 44 }).status, "YELLOW");
  assert.equal(triage({ ...WARM_GOOD, temp_c: "abc" }).status, "YELLOW");
  assert.equal(triage({ ...WARM_GOOD, temp_c: "" }).status, "GREEN");
  assert.equal(triage({ feet: "warm", feeding: "poor", temp_c: 25 }).reasons.join(), "feeding_poor,temp_invalid");
});

ok("triage Hindi reasons match rules.py", () => {
  assert.equal(REASONS_HI.feeding_poor, "बच्चा ठीक से दूध नहीं पी रहा");
  assert.equal(triage({ feet: "cold", feeding: "good" }).reasons_hi[0], "बच्चे के पैर ठंडे हैं");
});

ok("risk: Sunita (9 d, 1800 g, preterm, kachha) at 4C scores 88 high", () => {
  const today = "2026-12-17";
  const babies = buildBabies(today);
  const sunita = babies[0];
  const r = scoreBaby(sunita, today, 4.0);
  assert.equal(r.score, 88);
  assert.equal(r.band, "high");
  assert.equal(r.age_days, 9);
  assert.deepEqual(r.reasons_hi, [
    "उम्र 8 से 14 दिन",
    "जन्म वज़न 2 kg से कम",
    "समय से पहले जन्म",
    "कच्चा घर",
    "आज रात 4°C (शीत लहर)",
  ]);
});

ok("risk: cold bands, last check-in bonus, window", () => {
  const today = "2026-12-17";
  const sunita = buildBabies(today)[0];
  assert.equal(scoreBaby(sunita, today, 7.0).score, 80);
  assert.equal(scoreBaby(sunita, today, 10.0).score, 70);
  assert.equal(scoreBaby(sunita, today, 13.0).score, 63);
  assert.equal(scoreBaby(sunita, today, 20.0).score, 58);
  assert.equal(scoreBaby(sunita, today, null).score, 58);
  const now = Date.parse("2026-12-17T21:40:00Z");
  const red = { ts: "2026-12-17T20:00:00Z", status: "RED" };
  assert.equal(scoreBaby(sunita, today, 4.0, red, now).score, 100); // capped
  assert.equal(scoreBaby(sunita, today, 10.0, red, now).score, 85);
  assert.equal(scoreBaby(sunita, today, 10.0, { ts: "2026-12-17T20:00:00Z", status: "YELLOW" }, now).score, 78);
  const stale = { ts: "2026-12-14T20:00:00Z", status: "RED" };
  assert.equal(scoreBaby(sunita, today, 10.0, stale, now).score, 70);
  assert.equal(scoreBaby({ ...sunita, age_days_at_seed: 43 }, today, 4), null);
  assert.equal(scoreBaby({ ...sunita, age_days_at_seed: -1 }, today, 4), null);
});

ok("risk: bands (34 low, 42 medium, 63 high)", () => {
  const base = { id: "X", seed_date: "2026-12-17", age_days_at_seed: 30, birth_weight_g: 3000, preterm: false, house_type: "pucca" };
  const on = "2026-12-17";
  assert.equal(scoreBaby(base, on, null).score, 4);
  const light = { ...base, birth_weight_g: 1000 };
  assert.deepEqual([scoreBaby(light, on, null).score, scoreBaby(light, on, null).band], [34, "low"]);
  const kachha = { ...light, house_type: "kachha" };
  assert.deepEqual([scoreBaby(kachha, on, null).score, scoreBaby(kachha, on, null).band], [42, "medium"]);
  const newborn = { ...kachha, age_days_at_seed: 5 };
  assert.deepEqual([scoreBaby(newborn, on, null).score, scoreBaby(newborn, on, null).band], [63, "high"]);
});

ok("rank: 25 babies seeded, sorted by score then age, Sunita not first only if outscored", () => {
  const today = "2026-12-17";
  const babies = buildBabies(today);
  assert.equal(babies.length, 25);
  const rows = rank(babies, today, 4.0);
  assert.equal(rows.length, 25);
  for (let i = 1; i < rows.length; i++) {
    const a = rows[i - 1];
    const b = rows[i];
    assert.ok(a.score > b.score || (a.score === b.score && a.age_days <= b.age_days));
  }
  assert.equal(rows[0].baby_id, "B03"); // Rekha: 1450 g, 12 d, preterm, kachha, 4C = 18+30+10+8+30 = 96
  assert.equal(rows[0].score, 96);
  assert.ok(rows.find((r) => r.baby_id === "B01").score === 88);
});

ok("helpers: python-style rounding and date math", () => {
  assert.equal(pyFixed0(4.5), "4");
  assert.equal(pyFixed0(5.5), "6");
  assert.equal(pyFixed0(4.0), "4");
  assert.equal(addDays("2024-01-31", 1), "2024-02-01");
  assert.equal(addDays("2024-02-28", 2), "2024-03-01");
});

// ---- ensemble confidence (same cases as backend tests/test_ensemble.py)

ok("ensemble: probabilities and spread match forecast.py on a known set", () => {
  const out = summarizeEnsemble({ a: [2, 3, 4, 5, 12], b: [9, 10, 11, 13, 14] });
  assert.equal(out.members, 10);
  assert.equal(out.p_cold, 0.6);
  assert.equal(out.p_severe, 0.3);
  assert.equal(out.median_c, 9.5);
  assert.equal(out.p10_c, 2.9);
  assert.equal(out.p90_c, 13.1);
  assert.deepEqual(out.models, { a: { members: 5, median_c: 4 }, b: { members: 5, median_c: 11 } });
  assert.deepEqual(out.models_agree, { cold: 1, total: 2 });
  const edge = summarizeEnsemble({ m: [4, 10, 10.1, 4.1] });
  assert.equal(edge.p_cold, 0.75);
  assert.equal(edge.p_severe, 0.25);
  assert.equal(summarizeEnsemble({}), null);
  const one = summarizeEnsemble({ m: [7.5] });
  assert.deepEqual([one.members, one.p_cold, one.p_severe, one.p10_c, one.p90_c], [1, 1, 0, 7.5, 7.5]);
});

ok("ensemble: the mock produces 3 models and 122 members, deterministic per date", () => {
  const a = mockEnsemble(4.0, "2026-12-17");
  assert.equal(a.members, 122);
  assert.deepEqual(Object.keys(a.models), ["ecmwf_ifs025", "gfs_seamless", "icon_seamless"]);
  assert.deepEqual(a.models_agree, { cold: 3, total: 3 });
  assert.ok(a.p_cold > 0.8 && a.p_cold <= 1 && a.p_severe < a.p_cold);
  assert.ok(a.p10_c <= a.median_c && a.median_c <= a.p90_c);
  assert.deepEqual(mockEnsemble(4.0, "2026-12-17"), a);
  assert.ok(mockEnsemble(16.0, "2026-12-17").p_cold < 0.1); // a warm night is not called cold
});

// ---- district dashboard (same hand-built case as backend tests/test_district.py)

const dRow = (id, band, state = "pending") => ({ baby_id: id, band, state, forecast_min_c: 4.5 });
const dCheckin = (id, status, day = "2026-12-17", hhmm = "19:00") => ({ baby_id: id, status, ts: `${day}T${hhmm}:00.000+05:30` });
const dAlert = (aid, started, acked, status = "open", escalated) => ({
  alert_id: aid,
  started_at: `${started}:00.000+05:30`,
  status,
  ...(acked ? { acked_at: `${acked}:00.000+05:30` } : {}),
  ...(escalated ? { escalated_at: `${escalated}:00.000+05:30` } : {}),
});

ok("district: counts, coverage and response times match district.py", () => {
  const rows = [dRow("B1", "high", "visited"), dRow("B2", "high"), dRow("B3", "high"), dRow("B4", "medium", "referred"), dRow("B5", "low")];
  const checkins = [
    dCheckin("B1", "RED"), dCheckin("B1", "GREEN", "2026-12-17", "21:00"), dCheckin("B2", "YELLOW"), dCheckin("B5", "GREEN"),
    dCheckin("B3", "RED", "2026-12-16"),
  ];
  const alerts = [
    dAlert("a1", "2026-12-17T19:00", "2026-12-17T19:04", "acked"),
    dAlert("a2", "2026-12-17T20:00", "2026-12-17T20:10", "acked", "2026-12-17T20:03"),
    dAlert("a3", "2026-12-17T21:00", null, "escalated", "2026-12-17T21:03"),
    dAlert("a4", "2026-12-17T22:00"),
    dAlert("old", "2026-12-16T22:00", "2026-12-16T22:30", "acked"),
  ];
  const out = buildDistrict("2026-12-17", { "2026-12-17": rows }, checkins, alerts);
  assert.equal(out.tracked, 5);
  assert.deepEqual(out.bands, { high: 3, medium: 1, low: 1 });
  assert.deepEqual(out.checkins, { total: 4, GREEN: 2, YELLOW: 1, RED: 1, babies_checked: 3 });
  assert.deepEqual(out.high_risk, { total: 3, checked: 2, coverage_pct: 67 });
  assert.deepEqual(out.alerts, { red: 4, acked: 2, open: 2, escalated_to_anm: 2, median_ack_min: 7, max_ack_min: 10 });
  assert.equal(out.visited_tonight, 2);
  assert.equal(out.history.length, 7);
  assert.equal(out.history[0].date, "2026-12-11");
  assert.deepEqual(out.history[5], { date: "2026-12-16", min_c: null, high: 0, checkins: 1, red: 1, acked_median_min: 30 });
});

ok("district: an empty night has no division by zero", () => {
  const out = buildDistrict("2026-12-17", {}, [], []);
  assert.equal(out.high_risk.coverage_pct, null);
  assert.equal(out.alerts.median_ack_min, null);
  assert.equal(out.cold_night, false);
  assert.equal(out.cost.observed.per_mother_inr, null);
});

ok("district: season cost per mother matches the idea doc (Rs 20-25, under the Rs 95 benchmark)", () => {
  const c = costBlock({ checkins: 0, polly_chars: 0, transcribe_seconds: 0, bedrock_calls: 0 }, 25);
  assert.equal(c.estimate, true);
  assert.ok(Math.abs(c.season.breakdown_inr.polly - 0.08 * 87) < 0.01);
  assert.ok(Math.abs(c.season.breakdown_inr.transcribe - 0.06 * 87) < 0.01);
  assert.ok(c.season.per_mother_inr >= 20 && c.season.per_mother_inr <= 25);
  assert.deepEqual(c.benchmarks_inr, { call_centre_followup: 95, bracelet: 2499 });
  const u = usageFromCheckins(
    [
      { coaching_hi: "aaaa", coaching_source: "bedrock", transcript: "x" },
      { coaching_hi: "aaaa", coaching_source: "template" },
      { coaching_hi: "bb", coaching_source: "bedrock", transcript: "y" },
    ],
    2
  );
  assert.deepEqual(u, { checkins: 3, polly_chars: 6 + PROMPT_CHARS * 2, transcribe_seconds: 30, bedrock_calls: 2 });
});

console.log(`\nAll ${n} check groups passed.`);
