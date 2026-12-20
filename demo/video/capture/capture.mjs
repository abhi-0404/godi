// Captures screenshots of the LIVE Godi app for the submission video.
//
//   cd demo/video && node capture/capture.mjs [--stages=pre,mobile,red,post] [--base=URL]
//
// Output: demo/video/assets/app/*.png (deviceScaleFactor 2) and manifest.json.
// The manifest is merged by file name, so a stage can be re-run without losing the others.
//
// Stages (default order): pre -> mobile -> red -> post
//   pre     desktop pages before any new check-in (ASHA baseline, Home, Replay, Trust, Hindi ASHA)
//   mobile  mother flow: step shots on B01, then GREEN (B06) and YELLOW (B14) results
//   red     RED check-in on B01 (opens ONE real alert, Step Functions run and Telegram message),
//           then the ASHA page with that alert open, then POST /visit to close it
//   post    District (after the check-ins above), ASHA after the visit
//
// WARNING: the red stage has real side effects on the live system. Run it once.

import { chromium } from "playwright";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.resolve(HERE, "../assets/app");
const argv = Object.fromEntries(
  process.argv.slice(2).filter((a) => a.startsWith("--")).map((a) => a.slice(2).split("="))
);
const BASE = (argv.base || "https://main.d4jg9ttpdlup1.amplifyapp.com").replace(/\/+$/, "");
const API = "https://8hz5zuhydg.execute-api.ap-south-1.amazonaws.com";
const STAGES = (argv.stages || "pre,mobile,red,post").split(",");

const DESKTOP = { width: 1440, height: 900 };
const MOBILE = { width: 390, height: 844 };

const entries = [];

function sleep(ms) {
  return new Promise((r) => setTimeout(r, ms));
}

async function settle(page, { map = false } = {}) {
  await page.waitForLoadState("networkidle", { timeout: 20000 }).catch(() => {});
  await page.evaluate(() => document.fonts.ready);
  if (map) await sleep(3000);
  else await sleep(700);
}

async function newCtx(browser, kind) {
  const common = { deviceScaleFactor: 2, locale: "en-IN", timezoneId: "Asia/Kolkata", colorScheme: "light" };
  const ctx =
    kind === "mobile"
      ? await browser.newContext({
          ...common,
          viewport: MOBILE,
          isMobile: true,
          hasTouch: true,
          userAgent:
            "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Mobile Safari/537.36",
        })
      : await browser.newContext({ ...common, viewport: DESKTOP });
  const page = await ctx.newPage();
  page.on("pageerror", (e) => console.log("  [pageerror]", e.message));
  return { ctx, page };
}

async function go(page, route, lang, opts = {}) {
  const sep = route.includes("?") ? "&" : "?";
  await page.goto(`${BASE}${route}${sep}lang=${lang}`, { waitUntil: "domcontentloaded" });
  await settle(page, opts);
}

// Bounding boxes in CSS px, relative to the PNG (document coordinates for fullPage shots).
async function boxes(page, highlights, fullPage) {
  const out = [];
  const off = fullPage ? await page.evaluate(() => ({ x: window.scrollX, y: window.scrollY })) : { x: 0, y: 0 };
  for (const [name, loc] of Object.entries(highlights || {})) {
    const l = typeof loc === "string" ? page.locator(loc).first() : loc.first();
    try {
      if ((await l.count()) === 0) {
        console.log(`  [warn] highlight "${name}" not found`);
        continue;
      }
      const b = await l.boundingBox();
      if (!b) continue;
      out.push({ name, x: round(b.x + off.x), y: round(b.y + off.y), w: round(b.width), h: round(b.height) });
    } catch (e) {
      console.log(`  [warn] highlight "${name}": ${e.message}`);
    }
  }
  return out;
}
const round = (n) => Math.round(n * 10) / 10;

async function shot(page, file, meta, { fullPage = false, element = null, highlights = {} } = {}) {
  const target = path.join(OUT, file);
  let vp = page.viewportSize();
  let hl;
  if (element) {
    const el = typeof element === "string" ? page.locator(element).first() : element.first();
    await el.scrollIntoViewIfNeeded();
    await sleep(200);
    const b = await el.boundingBox();
    hl = await boxes(page, highlights, false);
    // express highlight boxes relative to the element crop
    hl = hl.map((h) => ({ ...h, x: round(h.x - b.x), y: round(h.y - b.y) }));
    await el.screenshot({ path: target });
    vp = { width: Math.round(b.width), height: Math.round(b.height) };
  } else {
    hl = await boxes(page, highlights, fullPage);
    await page.screenshot({ path: target, fullPage });
    if (fullPage) {
      const h = await page.evaluate(() => Math.max(document.documentElement.scrollHeight, document.body.scrollHeight));
      vp = { width: vp.width, height: h };
    }
  }
  entries.push({
    file,
    route: meta.route,
    viewport: { ...vp, deviceScaleFactor: 2, mobile: meta.mobile || false, fullPage, element: !!element },
    lang: meta.lang,
    description: meta.description,
    highlights: hl,
  });
  console.log(`  ok ${file} (${hl.length} highlights)`);
}

async function scrollToEl(page, loc, offset = 80) {
  await loc.first().evaluate((el, off) => {
    const top = el.getBoundingClientRect().top + window.scrollY - off;
    window.scrollTo(0, Math.max(0, top));
  }, offset);
  await sleep(500);
}

async function scrollTop(page) {
  await page.evaluate(() => window.scrollTo(0, 0));
  await sleep(300);
}

// ---------------------------------------------------------------- stage: pre (desktop)

const COMMON_HL = { lang_toggle: ".lang-toggle", topbar_tabs: ".tabs", demo_badge: ".badge.demo" };

async function stagePre(browser) {
  const { ctx, page } = await newCtx(browser, "desktop");

  // ASHA, English
  console.log("ASHA (en), baseline");
  await go(page, "/asha", "en", { map: true });
  await page.locator(".baby-card").first().waitFor({ timeout: 20000 });
  await sleep(500);
  const ashaHl = {
    ...COMMON_HL,
    forecast_confidence_chip: ".conf",
    confidence_spread_bar: ".conf-spread",
    risk_counts: ".counts",
    run_sweep_button: ".banner-actions .btn.primary",
    banner: ".asha .banner",
    open_alerts: ".alerts",
    map: ".map-box",
    risk_list: ".list-col",
    first_baby_card: ".baby-card",
    why_first: ".why-first",
    first_score_bar: ".score",
  };
  await shot(page, "asha-en-top.png", { route: "/asha", lang: "en", description: "ASHA page top, before any new alert: banner with tonight's low, forecast confidence chip (75% cold night, 2/3 models agree), risk counts, empty open-alerts panel, map and list start." }, { highlights: ashaHl });
  await shot(page, "asha-en-full.png", { route: "/asha", lang: "en", description: "ASHA page, full length, baseline (no open alert): banner, alerts panel, map and the whole risk-ordered baby list." }, { fullPage: true, highlights: ashaHl });
  await shot(page, "asha-en-banner.png", { route: "/asha", lang: "en", description: "Tight crop of the ASHA banner: tonight's low, forecast confidence chip with p10/median/p90 spread bar and counts." }, { element: ".asha .banner", highlights: { forecast_confidence_chip: ".conf", confidence_spread_bar: ".conf-spread", risk_counts: ".counts" } });
  await shot(page, "asha-en-confidence-chip.png", { route: "/asha", lang: "en", description: "Close crop of the forecast confidence chip: '75% chance of a cold night, 2/3 weather models agree', 122 forecasts from 3 models, spread bar." }, { element: ".conf", highlights: { confidence_text: ".conf-text", confidence_spread_bar: ".conf-spread" } });

  // list scrolled: first cards with "why first" chips (always visible, not expandable)
  await scrollToEl(page, page.locator(".list-col"), 112);
  await shot(page, "asha-en-list.png", { route: "/asha", lang: "en", description: "ASHA risk list scrolled into view: babies ordered by risk with High/Medium/Low pills, 'Why first' chips (always shown, not collapsible), score bars, reasons and Visited/Referred buttons." }, {
    highlights: { risk_list: ".list-col", first_baby_card: ".baby-card", why_first: ".why-first", first_band_pill: ".band-pill", first_score_bar: ".score", first_reasons: ".bc-reasons", map: ".map-box" },
  });
  await shot(page, "asha-en-first-card.png", { route: "/asha", lang: "en", description: "Close crop of the top-ranked baby card: risk pill, 'Why first' chips, score bar, reasons." }, { element: ".baby-card", highlights: { why_first: ".baby-card .why-first", band_pill: ".baby-card .band-pill", score_bar: ".baby-card .score", reasons: ".baby-card .bc-reasons" } });
  const cards = page.locator(".baby-card");
  if ((await cards.count()) > 4) {
    await scrollToEl(page, cards.nth(4), 80);
    await shot(page, "asha-en-list-scrolled.png", { route: "/asha", lang: "en", description: "ASHA list scrolled further: lower-ranked (medium) babies, each with its own 'Why first' chips." }, { highlights: { why_first: ".why-first", risk_list: ".list-col" } });
  }
  await scrollTop(page);

  // ASHA, Hindi: one version plus the toggle states
  console.log("ASHA (hi)");
  await go(page, "/asha", "hi", { map: true });
  await page.locator(".baby-card").first().waitFor({ timeout: 20000 });
  await sleep(500);
  await shot(page, "asha-hi-top.png", { route: "/asha", lang: "hi", description: "ASHA page in Hindi (toggle set to Hindi): same content, Hindi large with English small." }, { highlights: { ...ashaHl } });
  await shot(page, "asha-hi-full.png", { route: "/asha", lang: "hi", description: "ASHA page in Hindi, full length." }, { fullPage: true, highlights: { ...ashaHl } });
  await scrollToEl(page, page.locator(".list-col"), 112);
  await shot(page, "asha-hi-list.png", { route: "/asha", lang: "hi", description: "ASHA risk list in Hindi, scrolled." }, { highlights: { risk_list: ".list-col", first_baby_card: ".baby-card", why_first: ".why-first" } });
  await scrollTop(page);
  // header toggle close-ups in both states
  await shot(page, "toggle-hi-on.png", { route: "/asha", lang: "hi", description: "Language toggle close-up with Hindi selected." }, { element: ".lang-toggle", highlights: { lang_toggle: ".lang-toggle" } });
  await page.locator(".lang-toggle button[lang=en]").click();
  await settle(page);
  await shot(page, "toggle-en-on.png", { route: "/asha", lang: "en", description: "Language toggle close-up with English selected (after clicking English)." }, { element: ".lang-toggle", highlights: { lang_toggle: ".lang-toggle" } });
  await shot(page, "asha-en-after-toggle.png", { route: "/asha", lang: "en", description: "ASHA top right after clicking the English toggle (the state the video flips to)." }, { highlights: { lang_toggle: ".lang-toggle", ...COMMON_HL } });

  // Home
  console.log("Home");
  await go(page, "/", "en");
  await shot(page, "home-en.png", { route: "/", lang: "en", description: "Home page: entry points to Mother, ASHA, Replay, District, Trust." }, { highlights: { ...COMMON_HL, main: "main" } });
  await shot(page, "home-en-full.png", { route: "/", lang: "en", description: "Home page, full length." }, { fullPage: true, highlights: { ...COMMON_HL, main: "main" } });

  // Replay
  console.log("Replay");
  await go(page, "/replay", "en", { map: true });
  await page.locator(".bar").first().waitFor({ timeout: 20000 });
  await sleep(500);
  const replayHl = { ...COMMON_HL, replay_banner: ".replay .banner", date_range: ".range", headline: ".headline", replay_chart: ".timeline .bars", timeline: ".timeline", play_button: ".btn.play", map: ".replay-map .map-box", night_detail: ".night-detail" };
  await shot(page, "replay-en-top.png", { route: "/replay", lang: "en", description: "Replay of 1-20 Jan 2024 (cold wave): headline (nights Godi would have flagged), date range, night-by-night bar chart." }, { highlights: replayHl });
  await shot(page, "replay-en-full.png", { route: "/replay", lang: "en", description: "Replay page, full length, including the map of babies flagged on the selected night." }, { fullPage: true, highlights: replayHl });
  // select the night with the most high-risk babies
  const peakIdx = await page.evaluate(() => {
    const bars = [...document.querySelectorAll(".bar")];
    let best = -1, bi = 0;
    bars.forEach((b, i) => {
      const n = parseInt((b.querySelector(".bar-hi") || {}).textContent || "0", 10) || 0;
      if (n > best) { best = n; bi = i; }
    });
    return bi;
  });
  await page.locator(".bar").nth(peakIdx).click();
  await settle(page, { map: true });
  await scrollToEl(page, page.locator(".timeline"), 100);
  await shot(page, "replay-en-peak-night.png", { route: "/replay", lang: "en", description: "Replay with the peak night selected: night detail, red markers on the map for babies Godi would have flagged." }, { highlights: { ...replayHl } });
  await shot(page, "replay-en-chart.png", { route: "/replay", lang: "en", description: "Close crop of the replay night-by-night chart." }, { element: ".timeline", highlights: { replay_chart: ".timeline .bars", night_detail: ".night-detail", play_button: ".btn.play" } });
  await scrollToEl(page, page.locator(".replay-map"), 60);
  await shot(page, "replay-en-map.png", { route: "/replay", lang: "en", description: "Replay map for the selected peak night." }, { highlights: { map: ".replay-map .map-box" } });

  // Trust
  console.log("Trust");
  await go(page, "/quality", "en");
  await page.locator(".eval-card").first().waitFor({ timeout: 20000 });
  await sleep(1200);
  const trustHl = { ...COMMON_HL, trust_badge_8_of_8: ".q-total", trust_banner: ".q-banner", eval_cards: ".eval-grid", first_eval_card: ".eval-card", calibration_panel: ".calib-panel", build_panel: ".build-panel" };
  await shot(page, "trust-en-top.png", { route: "/quality", lang: "en", description: "Trust page top: 8/8 all-checks-passing badge and the grid of eval cards." }, { highlights: trustHl });
  await shot(page, "trust-en-full.png", { route: "/quality", lang: "en", description: "Trust page, full length: badge, eval cards, voice calibration chart, build and live counts." }, { fullPage: true, highlights: trustHl });
  await shot(page, "trust-en-badge.png", { route: "/quality", lang: "en", description: "Close crop of the Trust banner with the 8/8 badge." }, { element: ".q-banner", highlights: { trust_badge_8_of_8: ".q-total" } });
  await scrollToEl(page, page.locator(".eval-grid"), 70);
  await shot(page, "trust-en-evals.png", { route: "/quality", lang: "en", description: "Trust page scrolled to the eval cards (86/86 scenarios, 7,776 sweep, tests, voice accuracy)." }, { highlights: { eval_cards: ".eval-grid", first_eval_card: ".eval-card" } });
  if (await page.locator(".calib-panel").count()) {
    await scrollToEl(page, page.locator(".calib-panel"), 70);
    await shot(page, "trust-en-calibration.png", { route: "/quality", lang: "en", description: "Trust page: voice confidence calibration chart." }, { highlights: { calibration_panel: ".calib-panel" } });
  }
  await ctx.close();
}

// ---------------------------------------------------------------- stage: mobile

async function openMother(page, babyId, lang = "en") {
  await go(page, `/mother/${babyId}`, lang);
  await page.locator(".qcard").first().waitFor({ timeout: 20000 });
  await page.locator(".baby-head h1").filter({ hasNotText: "..." }).waitFor({ timeout: 20000 });
  await sleep(600);
}

const MOTHER_HL = (extra = {}) => ({
  lang_toggle: ".lang-toggle",
  baby_header: ".baby-head",
  tonight_temp: ".tonight-temp",
  listen_button: ".btn.listen",
  q1: ".qcard >> nth=0",
  q2: ".qcard >> nth=1",
  q3: ".qcard >> nth=2",
  thermometer: ".temp-card",
  mic_card: ".mic-card",
  send_button: ".btn.primary.big",
  ...extra,
});

async function fillAnswers(page, feet, feeding, lethargic) {
  const q = page.locator("section.qcard");
  await q.nth(0).locator(`.opt.${feet}`).click();
  await q.nth(1).locator(`.opt.${feeding}`).click();
  await q.nth(2).locator(`.opt.${lethargic}`).click();
}

async function resultTop(page) {
  await page.locator(".result").waitFor({ timeout: 30000 });
  await settle(page);
  await sleep(600);
}

async function scrollResult(page, loc, offset = 12) {
  await page.locator(".result").evaluate(
    (r, args) => {
      const el = document.querySelector(args.sel);
      if (!el) return;
      r.scrollTop = Math.max(0, el.getBoundingClientRect().top - r.getBoundingClientRect().top + r.scrollTop - args.off);
    },
    { sel: loc, off: offset }
  );
  await sleep(400);
}

async function stageMobile(browser) {
  const { ctx, page } = await newCtx(browser, "mobile");

  console.log("Mother B01 step shots (en)");
  await openMother(page, "B01", "en");
  const meta = (description, lang = "en") => ({ route: "/mother/B01", lang, mobile: true, description });
  await shot(page, "mother-01-start.png", meta("Mother flow start (B01, Hindi-first voice prompt): baby header, tonight's low, Listen button, question 1."), { highlights: MOTHER_HL() });
  await shot(page, "mother-01-start-full.png", meta("Mother flow, whole page length before answering."), { fullPage: true, highlights: MOTHER_HL() });

  const q = page.locator("section.qcard");
  await scrollToEl(page, q.nth(0), 190);
  await shot(page, "mother-02-q1.png", meta("Question 1: touch the baby's feet, warm or cold (unanswered)."), { highlights: { question: "section.qcard >> nth=0", option_warm: "section.qcard >> nth=0 >> .opt.warm", option_cold: "section.qcard >> nth=0 >> .opt.cold" } });
  await q.nth(0).locator(".opt.cold").click();
  await sleep(300);
  await scrollToEl(page, q.nth(0), 190);
  await shot(page, "mother-03-q1-cold.png", meta("Question 1 answered: feet cold (selected)."), { highlights: { question: "section.qcard >> nth=0", selected_option: "section.qcard >> nth=0 >> .opt.selected" } });

  await scrollToEl(page, q.nth(1), 190);
  await shot(page, "mother-04-q2.png", meta("Question 2: is the baby feeding well (unanswered)."), { highlights: { question: "section.qcard >> nth=1", option_good: "section.qcard >> nth=1 >> .opt.good", option_poor: "section.qcard >> nth=1 >> .opt.bad" } });
  await q.nth(1).locator(".opt.bad").click();
  await sleep(300);
  await scrollToEl(page, q.nth(1), 190);
  await shot(page, "mother-05-q2-poor.png", meta("Question 2 answered: feeding poorly (selected)."), { highlights: { question: "section.qcard >> nth=1", selected_option: "section.qcard >> nth=1 >> .opt.selected" } });

  await scrollToEl(page, q.nth(2), 190);
  await shot(page, "mother-06-q3.png", meta("Question 3: very sleepy or hard to wake (unanswered)."), { highlights: { question: "section.qcard >> nth=2", option_no: "section.qcard >> nth=2 >> .opt.good", option_yes: "section.qcard >> nth=2 >> .opt.bad" } });
  await q.nth(2).locator(".opt.bad").click();
  await sleep(300);
  await scrollToEl(page, q.nth(2), 190);
  await shot(page, "mother-07-q3-yes.png", meta("Question 3 answered: yes, very sleepy (selected)."), { highlights: { question: "section.qcard >> nth=2", selected_option: "section.qcard >> nth=2 >> .opt.selected" } });

  await scrollToEl(page, page.locator(".temp-card"), 190);
  await shot(page, "mother-08-ready-to-send.png", meta("All three answers given; thermometer field, speak-your-answers mic and Send check-in button visible."), { highlights: { thermometer: ".temp-card", mic_card: ".mic-card", send_button: ".btn.primary.big" } });
  await shot(page, "mother-09-answered-full.png", meta("Mother flow, whole page with all three answers selected."), { fullPage: true, highlights: MOTHER_HL() });
  await ctx.close();

  // Hindi start
  {
    const c2 = await newCtx(browser, "mobile");
    await openMother(c2.page, "B01", "hi");
    await shot(c2.page, "mother-hi-start.png", { route: "/mother/B01", lang: "hi", mobile: true, description: "Mother flow start in Hindi (toggle set to Hindi): questions in Hindi, English small." }, { highlights: MOTHER_HL() });
    await c2.ctx.close();
  }

  // GREEN on B06, YELLOW on B14
  for (const spec of [
    { id: "B06", cls: "green", feet: "warm", feeding: "good", leth: "good", desc: "GREEN result (B06): feet warm, feeding well, not sleepy." },
    { id: "B14", cls: "yellow", feet: "cold", feeding: "good", leth: "good", desc: "YELLOW result (B14): feet cold, feeding well, not sleepy: keep warm and re-check in one hour." },
  ]) {
    console.log(`Mother ${spec.id} ${spec.cls}`);
    const c = await newCtx(browser, "mobile");
    await openMother(c.page, spec.id, "en");
    await fillAnswers(c.page, spec.feet, spec.feeding, spec.leth);
    await shot(c.page, `mother-${spec.cls}-answers.png`, { route: `/mother/${spec.id}`, lang: "en", mobile: true, description: `${spec.id} answers filled in before sending (whole page).` }, { fullPage: true, highlights: MOTHER_HL() });
    await c.page.locator(".btn.primary.big").click();
    await resultTop(c.page);
    const rm = (d) => ({ route: `/mother/${spec.id}`, lang: "en", mobile: true, description: d });
    await shot(c.page, `mother-${spec.cls}-result.png`, rm(spec.desc), { highlights: { result_card: ".result", status_title: "#result-title", coach: ".coach", why_toggle: ".why-toggle", reasons: ".reasons" } });
    await c.page.locator(".why-toggle").click();
    await sleep(500);
    await scrollResult(c.page, ".why-toggle", 8);
    await shot(c.page, `mother-${spec.cls}-why.png`, rm(`${spec.id} ${spec.cls.toUpperCase()} result with 'Why this result' panel expanded.`), { highlights: { why_toggle: ".why-toggle", rules_fired: ".why-body section[aria-label='Rules fired']", decision_confidence: ".why-dc", coaching_safety_check: ".why-body section[aria-label='Coaching safety check']" } });
    await c.ctx.close();
  }
}

// ---------------------------------------------------------------- stage: red

async function stageRed(browser) {
  console.log("Mother B01 RED (live: opens one real alert)");
  const { ctx, page } = await newCtx(browser, "mobile");
  await openMother(page, "B01", "en");
  await fillAnswers(page, "cold", "bad", "bad");
  await page.locator(".btn.primary.big").click();
  await resultTop(page);
  const rm = (d) => ({ route: "/mother/B01", lang: "en", mobile: true, description: d });
  await shot(page, "mother-red-result.png", rm("RED result card (B01): status, reasons, Hindi coaching with English gloss, 'Why this result' header with decision-confidence pill and safety-check pill, Calling your ASHA didi."), {
    highlights: { result_card: ".result", status_title: "#result-title", reasons: ".reasons", coach: ".coach", why_toggle: ".why-toggle", decision_confidence_pill: ".why-toggle .dc-pill", safety_pill: ".why-toggle .chk-pill" },
  });
  await scrollResult(page, ".red-help", 300);
  await shot(page, "mother-red-help.png", rm("RED result lower part: 'Calling your ASHA didi' status, Call 108 button, keep skin-to-skin."), { highlights: { calling_asha: ".calling", call_108: ".call108", skin_to_skin: ".skin" } });
  await scrollResult(page, ".why-toggle", 420);
  await shot(page, "mother-red-why-collapsed.png", rm("RED result scrolled: coaching text and the collapsed 'Why this result?' bar with High confidence and 8/8 Safety pills."), { highlights: { why_toggle: ".why-toggle", decision_confidence_pill: ".why-toggle .dc-pill", safety_pill: ".why-toggle .chk-pill", coach: ".coach" } });
  await scrollResult(page, ".why-toggle", 8);
  await page.locator(".why-toggle").click();
  await sleep(600);
  await scrollResult(page, ".why-toggle", 8);
  const whyHl = {
    why_panel: ".why",
    why_toggle: ".why-toggle",
    rules_fired: ".why-body section[aria-label='Rules fired']",
    answers_used: ".why-body section[aria-label='Your answers']",
    decision_confidence: ".why-dc",
    coaching_safety_check: ".why-body section[aria-label='Coaching safety check']",
  };
  await shot(page, "mother-red-why-1.png", rm("RED result with 'Why this result' expanded, part 1: toggle with confidence and safety pills, rules that fired (with IMNCI source)."), { highlights: whyHl });
  await scrollResult(page, ".why-body section[aria-label='Your answers']", 12);
  await shot(page, "mother-red-why-2.png", rm("RED 'Why this result', part 2: what answers were used (tapped) and per-answer confidence bars."), { highlights: whyHl });
  await scrollResult(page, ".why-dc", 12);
  await shot(page, "mother-red-why-3.png", rm("RED 'Why this result', part 3: decision confidence and the coaching safety check (all checks passed)."), { highlights: whyHl });
  // the whole expanded result as one tall image for panning
  const inner = page.locator(".result-inner");
  await page.locator(".result").evaluate((r) => (r.scrollTop = 0));
  await sleep(300);
  const hlTall = await boxes(page, whyHl, false);
  const bb = await inner.boundingBox();
  const full = path.join(OUT, "mother-red-why-tall.png");
  // Render the full scrolling content by growing the viewport (fixed overlay needs a tall viewport).
  const h = await page.evaluate(() => document.querySelector(".result-inner").scrollHeight + 40);
  await page.setViewportSize({ width: MOBILE.width, height: Math.max(h, MOBILE.height) });
  await sleep(600);
  await page.screenshot({ path: full });
  const hlTall2 = await boxes(page, whyHl, false);
  entries.push({
    file: "mother-red-why-tall.png",
    route: "/mother/B01",
    viewport: { width: MOBILE.width, height: Math.max(h, MOBILE.height), deviceScaleFactor: 2, mobile: true, fullPage: false, element: false },
    lang: "en",
    description: "RED result with 'Why this result' expanded, whole content in one tall image (for the video to pan down).",
    highlights: hlTall2,
  });
  console.log(`  ok mother-red-why-tall.png (${hlTall2.length} highlights)`);
  void hlTall; void bb;
  await page.setViewportSize(MOBILE);
  await ctx.close();

  // ASHA with the alert open
  console.log("ASHA with the B01 alert OPEN");
  const d = await newCtx(browser, "desktop");
  await go(d.page, "/asha", "en", { map: true });
  await d.page.locator(".alert-card").first().waitFor({ timeout: 30000 });
  await sleep(1500);
  const alertHl = {
    ...COMMON_HL,
    open_alert_card: ".alert-card",
    alert_line: ".alert-line",
    alert_actions: ".alert-actions",
    forecast_confidence_chip: ".conf",
    open_alerts: ".alerts",
    risk_counts: ".counts",
    map: ".map-box",
    risk_list: ".list-col",
    why_first: ".baby-card .why-first",
  };
  const am = (description) => ({ route: "/asha", lang: "en", description });
  await shot(d.page, "asha-alert-open-top.png", am("ASHA page with the B01 RED alert OPEN: pulsing alert card with Visited/Referred buttons under the banner and confidence chip."), { highlights: alertHl });
  await shot(d.page, "asha-alert-open-full.png", am("ASHA page, full length, with the B01 RED alert open."), { fullPage: true, highlights: alertHl });
  await shot(d.page, "asha-alert-card.png", am("Close crop of the open RED alert card."), { element: ".alert-card", highlights: { alert_line: ".alert-line", alert_actions: ".alert-actions" } });
  await shot(d.page, "asha-alert-panel.png", am("Close crop of the 'Open alerts' panel with the live indicator and the RED alert."), { element: ".alerts", highlights: { open_alert_card: ".alert-card" } });
  await scrollToEl(d.page, d.page.locator(".alerts"), 90);
  await shot(d.page, "asha-alert-open-scrolled.png", am("ASHA page scrolled so the open alert and the map with the pulsing marker are in view."), { highlights: { open_alert_card: ".alert-card", map: ".map-box", risk_list: ".list-col" } });
  await scrollToEl(d.page, d.page.locator(".baby-card.has-alert"), 90);
  await shot(d.page, "asha-alert-baby-card.png", am("The alerted baby's card in the list (has-alert highlight) with 'Why first' chips."), { highlights: { alert_baby_card: ".baby-card.has-alert", why_first: ".baby-card.has-alert .why-first" } });
  await d.ctx.close();

  // Close the alert
  console.log("POST /visit B01 warm");
  const res = await fetch(`${API}/visit`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ baby_id: "B01", outcome: "warm" }) });
  const body = await res.text();
  console.log(`  /visit -> HTTP ${res.status} ${body.slice(0, 300)}`);
  await writeFile(path.join(HERE, "visit-response.json"), JSON.stringify({ status: res.status, body }, null, 2));
  const al = await (await fetch(`${API}/alerts?asha_id=A1`)).json();
  const b01 = (al.alerts || []).filter((a) => a.baby_id === "B01");
  console.log("  B01 alerts now:", b01.map((a) => `${a.alert_id}:${a.status}`).join(", "));
}

// ---------------------------------------------------------------- stage: post

async function stagePost(browser) {
  const { ctx, page } = await newCtx(browser, "desktop");
  console.log("District");
  await go(page, "/district", "en", { map: true });
  await page.locator(".kpi-grid").waitFor({ timeout: 20000 });
  await page.locator(".cost-bars").waitFor({ timeout: 20000 });
  await sleep(1200);
  const dHl = { ...COMMON_HL, district_banner: ".district .banner", kpi_cards: ".kpi-grid", checkins_today: "section[aria-label='Check-ins today']", seven_nights_chart: ".nights-chart", cost_section: ".panel.cost", cost_per_mother: ".cost-head", cost_bars: ".cost-bars" };
  const dm = (description, lang = "en") => ({ route: "/district", lang, description });
  await shot(page, "district-en-top.png", dm("District dashboard top: banner, key KPI cards (coverage, response time) and check-ins today."), { highlights: dHl });
  await shot(page, "district-en-full.png", dm("District dashboard full length including last-7-nights chart and cost to serve per mother."), { fullPage: true, highlights: dHl });
  await scrollToEl(page, page.locator(".panel.cost"), 70);
  await shot(page, "district-en-cost.png", dm("District 'Cost to serve per mother' section: per-mother rupee estimate, benchmarks, cost bars and breakdown."), { highlights: { cost_section: ".panel.cost", cost_per_mother: ".cost-head", cost_bars: ".cost-bars" } });
  await shot(page, "district-en-cost-crop.png", dm("Close crop of the cost-to-serve panel."), { element: ".panel.cost", highlights: { cost_per_mother: ".cost-head", cost_bars: ".cost-bars" } });
  await scrollToEl(page, page.locator(".nights-chart"), 120);
  await shot(page, "district-en-nights.png", dm("District last-7-nights chart: minimum temperature line, high-risk bars, RED counts."), { highlights: { seven_nights_chart: ".nights-chart" } });
  await scrollTop(page);

  console.log("ASHA after visit");
  await go(page, "/asha", "en", { map: true });
  await page.locator(".baby-card").first().waitFor({ timeout: 20000 });
  await sleep(1200);
  await shot(page, "asha-en-after-visit.png", { route: "/asha", lang: "en", description: "ASHA page after B01's alert was acknowledged via /visit: alerts panel empty again, B01 marked visited." }, { highlights: { open_alerts: ".alerts", forecast_confidence_chip: ".conf", risk_counts: ".counts" } });
  await ctx.close();
}

// ---------------------------------------------------------------- main

async function main() {
  await mkdir(OUT, { recursive: true });
  const browser = await chromium.launch({ headless: true });
  try {
    const fns = { pre: stagePre, mobile: stageMobile, red: stageRed, post: stagePost };
    for (const s of ["pre", "mobile", "red", "post"]) {
      if (STAGES.includes(s)) {
        console.log(`== stage ${s}`);
        await fns[s](browser);
      }
    }
  } finally {
    await browser.close();
    // merge into the manifest by file name
    const mpath = path.join(OUT, "manifest.json");
    let old = [];
    try {
      old = JSON.parse(await readFile(mpath, "utf8")).screenshots || [];
    } catch (e) {
      /* first run */
    }
    const byFile = new Map(old.map((e) => [e.file, e]));
    entries.forEach((e) => byFile.set(e.file, e));
    const screenshots = [...byFile.values()].sort((a, b) => a.file.localeCompare(b.file));
    await writeFile(
      mpath,
      JSON.stringify(
        {
          app: BASE,
          note: "Coordinates are CSS px relative to the PNG (PNG pixels = CSS px x 2). Full-page and element shots use document / element-local coordinates.",
          generated_at: new Date().toISOString(),
          screenshots,
        },
        null,
        2
      )
    );
    console.log(`manifest: ${screenshots.length} screenshots`);
  }
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
