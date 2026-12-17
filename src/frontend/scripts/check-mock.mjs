// Quick assertions that the JS mock matches the Python rules.py / risk.py expectations.
// Run: node scripts/check-mock.mjs
import assert from "node:assert/strict";
import { triage, scoreBaby, rank, buildBabies, REASONS_HI, pyFixed0, addDays } from "../src/mock/logic.js";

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

console.log(`\nAll ${n} check groups passed.`);
