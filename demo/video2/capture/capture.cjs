// Re-captures the Godi app screens for demo video v2 (deviceScaleFactor 2).
//
//   node capture.cjs [--stages=live,red] [--live=URL] [--red=path-to-red-response.json]
//
// live : read-only GETs against the live Amplify site (ASHA baseline, Hindi, Home, Replay, Trust, District).
// red  : mother flow and ASHA alert on the live site, but POST /checkin is answered locally with the real backend
//        code's RED response and GET /alerts gets one stubbed open alert. Any other write to the API is aborted,
//        so no real alert is raised and no ASHA is paged on Telegram.
//
// Output: ../assets/app/*.png and manifest.json. Highlight boxes are PNG pixels (x, y, w, h).
const { chromium } = require("D:/personal/hackathons/WINTER HACKS/demo/video/node_modules/playwright");
const fs = require("node:fs/promises");
const path = require("node:path");

const OUT = path.resolve(__dirname, "../assets/app");
const argv = Object.fromEntries(
  process.argv.slice(2).filter((a) => a.startsWith("--")).map((a) => a.slice(2).split("="))
);
const LIVE = (argv.live || "https://main.d4jg9ttpdlup1.amplifyapp.com").replace(/\/+$/, "");
const API = "https://8hz5zuhydg.execute-api.ap-south-1.amazonaws.com";
const RED_RESP = argv.red || "C:/Users/kumar/AppData/Local/Temp/claude/s/803569256153/scratchpad/red_resp.json";
const STAGES = (argv.stages || "live,red").split(",");
const DESKTOP = { width: 1440, height: 900 };
const MOBILE = { width: 390, height: 844 };
const SCALE = 2;
const entries = [];
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const round = (n) => Math.round(n);

async function settle(page, { map = false } = {}) {
  await page.waitForLoadState("networkidle", { timeout: 20000 }).catch(() => {});
  await page.evaluate(() => document.fonts.ready);
  await sleep(map ? 3000 : 700);
}

async function newCtx(browser, kind, storageState) {
  const common = { deviceScaleFactor: SCALE, locale: "en-IN", timezoneId: "Asia/Kolkata", colorScheme: "light" };
  if (storageState) common.storageState = storageState;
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

async function go(base, page, route, lang, opts = {}) {
  const sep = route.includes("?") ? "&" : "?";
  await page.goto(`${base}${route}${sep}lang=${lang}`, { waitUntil: "domcontentloaded" });
  await settle(page, opts);
}

// loc may be a selector string or a Locator. Boxes in PNG pixels.
async function boxes(page, highlights, fullPage, origin) {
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
      if (!b) {
        console.log(`  [warn] highlight "${name}" has no box (hidden)`);
        continue;
      }
      const ox = origin ? origin.x : 0;
      const oy = origin ? origin.y : 0;
      out.push({
        name,
        x: round((b.x + off.x - ox) * SCALE),
        y: round((b.y + off.y - oy) * SCALE),
        w: round(b.width * SCALE),
        h: round(b.height * SCALE),
      });
    } catch (e) {
      console.log(`  [warn] highlight "${name}": ${e.message}`);
    }
  }
  return out;
}

async function shot(page, file, meta, { fullPage = false, element = null, highlights = {} } = {}) {
  const target = path.join(OUT, file);
  let size;
  let hl;
  if (element) {
    const el = typeof element === "string" ? page.locator(element).first() : element.first();
    await el.scrollIntoViewIfNeeded();
    await sleep(250);
    const b = await el.boundingBox();
    hl = await boxes(page, highlights, false, { x: b.x, y: b.y });
    await el.screenshot({ path: target });
    size = { w: round(b.width * SCALE), h: round(b.height * SCALE) };
  } else {
    hl = await boxes(page, highlights, fullPage, null);
    await page.screenshot({ path: target, fullPage });
    const vp = page.viewportSize();
    const h = fullPage
      ? await page.evaluate(() => Math.max(document.documentElement.scrollHeight, document.body.scrollHeight))
      : vp.height;
    size = { w: vp.width * SCALE, h: h * SCALE };
  }
  entries.push({ file, size, route: meta.route, source: meta.source, lang: meta.lang, shows: meta.shows, boxes: hl });
  console.log(`  ok ${file} ${size.w}x${size.h} (${hl.length} boxes)`);
}

async function scrollToEl(page, loc, offset = 80) {
  await loc.first().evaluate((el, off) => {
    const top = el.getBoundingClientRect().top + window.scrollY - off;
    window.scrollTo(0, Math.max(0, top));
  }, offset);
  await sleep(500);
}
const scrollTop = async (page) => {
  await page.evaluate(() => window.scrollTo(0, 0));
  await sleep(300);
};

const COMMON = { lang_toggle_pill: ".lang-toggle", topbar_tabs: ".tabs", demo_badge: ".badge.demo" };

// ------------------------------------------------------------------ live (read-only GETs)
async function stageLive(browser) {
  const { ctx, page } = await newCtx(browser, "desktop");
  const m = (route, lang, shows) => ({ route, lang, shows, source: "live" });

  console.log("ASHA en (live, no open alert)");
  await go(LIVE, page, "/asha", "en", { map: true });
  await page.locator(".baby-card").first().waitFor({ timeout: 20000 });
  await sleep(500);
  const ashaHl = { ...COMMON, confidence_chip: ".conf", confidence_spread_bar: ".conf-spread", risk_counts: ".counts", banner: ".asha .banner", map: ".map-box", risk_list: ".list-col", first_baby_card: ".baby-card", why_first_chips: ".why-first" };
  await shot(page, "asha-en-top.png", m("/asha", "en", "ASHA page top, no open alert: banner, tonight's low, forecast confidence chip, counts, map."), { highlights: ashaHl });
  await shot(page, "asha-en-full.png", m("/asha", "en", "ASHA page, full length, baseline."), { fullPage: true, highlights: ashaHl });
  await shot(page, "asha-en-banner.png", m("/asha", "en", "Tight crop of the ASHA banner with confidence chip and counts."), { element: ".asha .banner", highlights: { confidence_chip: ".conf", confidence_spread_bar: ".conf-spread", risk_counts: ".counts" } });
  await shot(page, "asha-en-confidence-chip.png", m("/asha", "en", "Close crop of the forecast confidence chip (cold-night probability, models agreeing, forecast count)."), { element: ".conf", highlights: { confidence_text: ".conf-text", confidence_spread_bar: ".conf-spread" } });
  await scrollToEl(page, page.locator(".list-col"), 112);
  await shot(page, "asha-en-list.png", m("/asha", "en", "Risk list scrolled into view: bands, Why first chips, score bars, Visited/Referred buttons."), { highlights: { risk_list: ".list-col", first_baby_card: ".baby-card", why_first_chips: ".why-first", first_band_pill: ".band-pill", first_score_bar: ".score", visited_button: ".baby-card .btn.good", map: ".map-box" } });
  await shot(page, "asha-en-first-card.png", m("/asha", "en", "Close crop of the top-ranked baby card."), { element: ".baby-card", highlights: { why_first_chips: ".baby-card .why-first", band_pill: ".baby-card .band-pill", score_bar: ".baby-card .score", reasons: ".baby-card .bc-reasons", visited_button: ".baby-card .btn.good" } });
  const cards = page.locator(".baby-card");
  if ((await cards.count()) > 4) {
    await scrollToEl(page, cards.nth(4), 80);
    await shot(page, "asha-en-list-scrolled.png", m("/asha", "en", "Risk list scrolled further."), { highlights: { why_first_chips: ".why-first", risk_list: ".list-col" } });
  }
  await scrollTop(page);

  console.log("ASHA hi + toggle (live)");
  await go(LIVE, page, "/asha", "hi", { map: true });
  await page.locator(".baby-card").first().waitFor({ timeout: 20000 });
  await sleep(500);
  await shot(page, "asha-hi-top.png", m("/asha", "hi", "ASHA page in Hindi (toggle on Hindi)."), { highlights: { ...ashaHl } });
  await shot(page, "asha-hi-full.png", m("/asha", "hi", "ASHA page in Hindi, full length."), { fullPage: true, highlights: { ...ashaHl } });
  await shot(page, "toggle-hi-on.png", m("/asha", "hi", "Language toggle close-up, Hindi selected."), { element: ".lang-toggle", highlights: { lang_toggle_pill: ".lang-toggle" } });
  await page.locator(".lang-toggle button[lang=en]").click();
  await settle(page);
  await shot(page, "toggle-en-on.png", m("/asha", "en", "Language toggle close-up, English selected."), { element: ".lang-toggle", highlights: { lang_toggle_pill: ".lang-toggle" } });
  await shot(page, "asha-en-after-toggle.png", m("/asha", "en", "ASHA top right after clicking English."), { highlights: { ...COMMON } });

  console.log("Home (live)");
  await go(LIVE, page, "/", "en");
  await shot(page, "home-en.png", m("/", "en", "Home page entry points."), { highlights: { ...COMMON, main: "main" } });
  await shot(page, "home-en-full.png", m("/", "en", "Home page, full length."), { fullPage: true, highlights: { ...COMMON, main: "main" } });

  console.log("Replay (live)");
  await go(LIVE, page, "/replay", "en", { map: true });
  await page.locator(".bar").first().waitFor({ timeout: 20000 });
  await sleep(500);
  const replayHl = { ...COMMON, date_range: ".range", headline: ".headline", replay_chart: ".timeline .bars", timeline: ".timeline", play_button: ".btn.play", map: ".replay-map .map-box", night_detail: ".night-detail" };
  await shot(page, "replay-en-top.png", m("/replay", "en", "Replay of January 2024 cold wave: headline, range, night-by-night bars."), { highlights: replayHl });
  await shot(page, "replay-en-full.png", m("/replay", "en", "Replay, full length with map."), { fullPage: true, highlights: replayHl });
  const peak = await page.evaluate(() => {
    const bars = [...document.querySelectorAll(".bar")];
    let best = -1, bi = 0;
    bars.forEach((b, i) => {
      const n = parseInt((b.querySelector(".bar-hi") || {}).textContent || "0", 10) || 0;
      if (n > best) { best = n; bi = i; }
    });
    return { bi, best, label: bars[bi] ? bars[bi].textContent.trim().slice(0, 60) : "" };
  });
  console.log("  peak night bar:", JSON.stringify(peak));
  await page.locator(".bar").nth(peak.bi).click();
  await settle(page, { map: true });
  await scrollToEl(page, page.locator(".timeline"), 100);
  await shot(page, "replay-en-peak-night.png", m("/replay", "en", `Replay with the peak night selected (${peak.label}): detail and red markers.`), { highlights: { ...replayHl, selected_bar: ".bar.selected, .bar.sel, .bar[aria-pressed=true]" } });
  await shot(page, "replay-en-chart.png", m("/replay", "en", "Close crop of the replay chart, peak night selected."), { element: ".timeline", highlights: { replay_chart: ".timeline .bars", night_detail: ".night-detail", play_button: ".btn.play" } });
  await scrollToEl(page, page.locator(".replay-map"), 60);
  await shot(page, "replay-en-map.png", m("/replay", "en", "Replay map for the peak night."), { highlights: { map: ".replay-map .map-box" } });

  console.log("Trust (live)");
  await go(LIVE, page, "/quality", "en");
  await page.locator(".eval-card").first().waitFor({ timeout: 20000 });
  await sleep(1200);
  const card75 = page.locator(".eval-card").filter({ has: page.locator(".ec-val", { hasText: /^\s*75(\.0)?\s*%/ }) });
  console.log("  75% eval cards found:", await card75.count());
  const trustHl = { ...COMMON, badge_8_of_8: ".q-total", trust_banner: ".q-banner", eval_grid: ".eval-grid", first_eval_card: ".eval-card", card_75pct: card75, calibration_panel: ".calib-panel", build_panel: ".build-panel" };
  await shot(page, "trust-en-top.png", m("/quality", "en", "Trust page top: 8/8 badge and eval cards."), { highlights: trustHl });
  await shot(page, "trust-en-full.png", m("/quality", "en", "Trust page, full length: badge, eval cards, calibration, build and live counts."), { fullPage: true, highlights: trustHl });
  await shot(page, "trust-en-badge.png", m("/quality", "en", "Close crop of the Trust banner with the 8/8 badge."), { element: ".q-banner", highlights: { badge_8_of_8: ".q-total" } });
  await scrollToEl(page, page.locator(".eval-grid"), 70);
  await shot(page, "trust-en-evals.png", m("/quality", "en", "Trust page scrolled to the eval cards."), { highlights: { eval_grid: ".eval-grid", first_eval_card: ".eval-card", card_75pct: card75, badge_8_of_8: ".q-total" } });
  // The 75% card sits in the folded "Show more checks" block: open it (a viewer clicks it too).
  const more = page.locator(".q-more");
  if (await more.count()) {
    await more.locator("summary").first().click();
    await sleep(600);
    await scrollToEl(page, page.locator(".q-more"), 120);
    await shot(page, "trust-en-evals-more.png", m("/quality", "en", "Trust page with 'Show more checks' opened: the remaining four eval cards including the 75% card."), { highlights: { more_eval_grid: ".q-more .eval-grid", card_75pct: card75, badge_8_of_8: ".q-total" } });
    console.log("  75% card visible boxes:", await card75.count());
    if (await card75.count()) {
      await shot(page, "trust-en-75-card.png", m("/quality", "en", "Close crop of the eval card that reads 75%."), { element: card75, highlights: { card_75pct_value: ".ec-val" } });
    }
  }
  const calib = page.locator(".calib-panel");
  if (await calib.count()) {
    await calib.locator("summary").first().click();
    await sleep(700);
    await scrollToEl(page, calib, 70);
    await shot(page, "trust-en-calibration.png", m("/quality", "en", "Voice confidence calibration chart opened."), { highlights: { calibration_panel: ".calib-panel" } });
  }
  await scrollTop(page);
  await shot(page, "trust-en-full-open.png", m("/quality", "en", "Trust page, full length with both folds opened."), { fullPage: true, highlights: { ...trustHl } });

  console.log("District (live)");
  await go(LIVE, page, "/district", "en", { map: true });
  await page.locator(".kpi-grid").waitFor({ timeout: 20000 });
  await page.locator(".cost-bars").waitFor({ timeout: 20000 });
  await sleep(1200);
  const dHl = { ...COMMON, district_banner: ".district .banner", kpi_cards: ".kpi-grid", seven_nights_chart: ".nights-chart", cost_section: ".panel.cost", rs22_headline: ".cost-head", rs22_bar: ".cost-row:first-child", cost_bars: ".cost-bars" };
  await shot(page, "district-en-top.png", m("/district", "en", "District dashboard top."), { highlights: dHl });
  await shot(page, "district-en-full.png", m("/district", "en", "District dashboard, full length."), { fullPage: true, highlights: dHl });
  await scrollToEl(page, page.locator(".panel.cost"), 70);
  await shot(page, "district-en-cost.png", m("/district", "en", "Cost to serve per mother section in the viewport."), { highlights: { cost_section: ".panel.cost", rs22_headline: ".cost-head", rs22_bar: ".cost-row:first-child", cost_bars: ".cost-bars" } });
  await shot(page, "district-en-cost-crop.png", m("/district", "en", "Close crop of the cost panel (maths folded, no Bedrock line)."), { element: ".panel.cost", highlights: { rs22_headline: ".cost-head", rs22_bar: ".cost-row:first-child", cost_bars: ".cost-bars" } });
  await scrollToEl(page, page.locator(".nights-chart"), 120);
  await shot(page, "district-en-nights.png", m("/district", "en", "District last-7-nights chart."), { highlights: { seven_nights_chart: ".nights-chart" } });
  await ctx.close();
}

// ------------------------------------------------------------------ red (live GETs, stubbed writes)
async function openMother(page, babyId, lang = "en") {
  await go(LIVE, page, `/mother/${babyId}`, lang);
  await page.locator(".qcard").first().waitFor({ timeout: 20000 });
  await page.locator(".baby-head h1").filter({ hasNotText: "..." }).waitFor({ timeout: 20000 });
  await sleep(600);
}

const MOTHER_HL = (extra = {}) => ({
  lang_toggle_pill: ".lang-toggle",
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

async function scrollResult(page, sel, offset = 12) {
  await page.locator(".result").evaluate(
    (r, args) => {
      const el = document.querySelector(args.sel);
      if (!el) return;
      r.scrollTop = Math.max(0, el.getBoundingClientRect().top - r.getBoundingClientRect().top + r.scrollTop - args.off);
    },
    { sel, off: offset }
  );
  await sleep(400);
}

// Safety: nothing may POST to the live API. The RED check-in response is the real backend code's output
// (rules.triage + template coaching + verify + explain, run offline) and the open alert is stubbed in GET /alerts.
async function guard(ctx, redResp, alertStub) {
  await ctx.route("**/*", (route) => {
    const r = route.request();
    if (r.method() !== "GET" && r.method() !== "HEAD" && r.method() !== "OPTIONS" && r.url().startsWith(API)) {
      if (r.method() === "POST" && /\/checkin$/.test(new URL(r.url()).pathname)) {
        return route.fulfill({ status: 200, contentType: "application/json", headers: { "access-control-allow-origin": "*" }, body: JSON.stringify(redResp) });
      }
      console.log("  [blocked]", r.method(), r.url());
      return route.abort();
    }
    if (alertStub && r.method() === "GET" && /\/alerts$/.test(new URL(r.url()).pathname) && r.url().startsWith(API)) {
      return route.fulfill({ status: 200, contentType: "application/json", headers: { "access-control-allow-origin": "*" }, body: JSON.stringify({ alerts: [alertStub] }) });
    }
    return route.continue();
  });
}

async function stageRed(browser) {
  const redResp = JSON.parse(await fs.readFile(RED_RESP, "utf8"));
  const baby = await (await fetch(`${API}/babies/B01`)).json();
  const b = baby.baby || baby;
  const alertStub = {
    alert_id: "AL-DEMO", baby_id: "B01", baby_name: b.name, mother_name: b.mother_name, asha_id: b.asha_id || "A1",
    reasons_hi: redResp.reasons_hi, status: "open", started_at: new Date().toISOString(),
  };
  console.log("  alert stub:", JSON.stringify(alertStub).slice(0, 200));
  const { ctx, page } = await newCtx(browser, "mobile");
  await guard(ctx, redResp, null);
  const mm = (shows, lang = "en", route = "/mother/B01") => ({ route, lang, shows, source: "live site, RED check-in response and alert stubbed" });

  console.log("Mother B01 step shots (live, stubbed POST)");
  await openMother(page, "B01", "en");
  await shot(page, "mother-01-start.png", mm("Mother flow start: baby header, tonight's low, Listen button, question 1."), { highlights: MOTHER_HL() });
  await shot(page, "mother-01-start-full.png", mm("Mother flow, whole page before answering."), { fullPage: true, highlights: MOTHER_HL() });
  const q = page.locator("section.qcard");
  await scrollToEl(page, q.nth(0), 190);
  await shot(page, "mother-02-q1.png", mm("Question 1: feet warm or cold (unanswered)."), { highlights: { question: "section.qcard >> nth=0", option_warm: "section.qcard >> nth=0 >> .opt.warm", option_cold: "section.qcard >> nth=0 >> .opt.cold" } });
  await q.nth(0).locator(".opt.cold").click();
  await sleep(300);
  await scrollToEl(page, q.nth(0), 190);
  await shot(page, "mother-03-q1-cold.png", mm("Question 1 answered: cold."), { highlights: { question: "section.qcard >> nth=0", selected_option: "section.qcard >> nth=0 >> .opt.selected" } });
  await scrollToEl(page, q.nth(1), 190);
  await shot(page, "mother-04-q2.png", mm("Question 2: feeding (unanswered)."), { highlights: { question: "section.qcard >> nth=1", option_good: "section.qcard >> nth=1 >> .opt.good", option_poor: "section.qcard >> nth=1 >> .opt.bad" } });
  await q.nth(1).locator(".opt.bad").click();
  await sleep(300);
  await scrollToEl(page, q.nth(1), 190);
  await shot(page, "mother-05-q2-poor.png", mm("Question 2 answered: poor feeding."), { highlights: { question: "section.qcard >> nth=1", selected_option: "section.qcard >> nth=1 >> .opt.selected" } });
  await scrollToEl(page, q.nth(2), 190);
  await shot(page, "mother-06-q3.png", mm("Question 3: very sleepy (unanswered)."), { highlights: { question: "section.qcard >> nth=2", option_no: "section.qcard >> nth=2 >> .opt.good", option_yes: "section.qcard >> nth=2 >> .opt.bad" } });
  await q.nth(2).locator(".opt.bad").click();
  await sleep(300);
  await scrollToEl(page, q.nth(2), 190);
  await shot(page, "mother-07-q3-yes.png", mm("Question 3 answered: yes, very sleepy."), { highlights: { question: "section.qcard >> nth=2", selected_option: "section.qcard >> nth=2 >> .opt.selected" } });
  await scrollToEl(page, page.locator(".temp-card"), 190);
  await shot(page, "mother-08-ready-to-send.png", mm("All three answers given; thermometer, mic and Send check-in button visible."), { highlights: { thermometer: ".temp-card", mic_card: ".mic-card", send_button: ".btn.primary.big" } });
  await shot(page, "mother-09-answered-full.png", mm("Mother flow, whole page, all three answers selected."), { fullPage: true, highlights: MOTHER_HL() });

  console.log("Mother B01 RED (live, stubbed POST)");
  await page.locator(".btn.primary.big").click();
  await page.locator(".result").waitFor({ timeout: 30000 });
  await settle(page);
  await sleep(800);
  await shot(page, "mother-red-result.png", mm("RED result: status, reasons, Hindi coaching with English gloss, Why-this-result bar with pills."), {
    highlights: { result_card: ".result", status_title: "#result-title", reasons: ".reasons", coach: ".coach", why_toggle: ".why-toggle", decision_confidence_pill: ".why-toggle .dc-pill", safety_pill: ".why-toggle .chk-pill", call_108_button: ".call108" },
  });
  await scrollResult(page, ".red-help", 300);
  await shot(page, "mother-red-help.png", mm("RED result lower part: Calling your ASHA didi, Call 108 button, skin-to-skin."), { highlights: { calling_asha: ".calling", call_108_button: ".call108", skin_to_skin: ".skin" } });
  await scrollResult(page, ".why-toggle", 420);
  await shot(page, "mother-red-why-collapsed.png", mm("RED result scrolled to the collapsed Why-this-result bar."), { highlights: { why_toggle: ".why-toggle", decision_confidence_pill: ".why-toggle .dc-pill", safety_pill: ".why-toggle .chk-pill", coach: ".coach" } });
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
  await shot(page, "mother-red-why-1.png", mm("Why this result, part 1: pills and rules fired."), { highlights: whyHl });
  await scrollResult(page, ".why-body section[aria-label='Your answers']", 12);
  await shot(page, "mother-red-why-2.png", mm("Why this result, part 2: answers used, per-answer confidence."), { highlights: whyHl });
  await scrollResult(page, ".why-dc", 12);
  await shot(page, "mother-red-why-3.png", mm("Why this result, part 3: decision confidence and safety check."), { highlights: whyHl });
  // whole expanded result as one tall image to pan down
  await page.locator(".result").evaluate((r) => (r.scrollTop = 0));
  await sleep(300);
  const h = await page.evaluate(() => document.querySelector(".result-inner").scrollHeight + 40);
  await page.setViewportSize({ width: MOBILE.width, height: Math.max(h, MOBILE.height) });
  await sleep(700);
  await shot(page, "mother-red-why-tall.png", mm("RED result with Why-this-result expanded, whole content in one tall image for the pan."), {
    highlights: { ...whyHl, status_title: "#result-title", call_108_button: ".call108", calling_asha: ".calling", coach: ".coach" },
  });
  await page.setViewportSize(MOBILE);
  await ctx.close();

  console.log("ASHA with the B01 alert OPEN (stubbed alert)");
  const d = await newCtx(browser, "desktop");
  await guard(d.ctx, redResp, { ...alertStub, started_at: new Date(Date.now() - 20000).toISOString() });
  await go(LIVE, d.page, "/asha", "en", { map: true });
  await d.page.locator(".alert-card").first().waitFor({ timeout: 30000 });
  await sleep(1500);
  const alertHl = {
    ...COMMON,
    open_alert_card: ".alert-card",
    alert_line: ".alert-line",
    alert_actions: ".alert-actions",
    visited_button: ".alert-actions .btn.good",
    referred_button: ".alert-actions .btn.outline",
    confidence_chip: ".conf",
    open_alerts: ".alerts",
    risk_counts: ".counts",
    map: ".map-box",
    risk_list: ".list-col",
    why_first_chips: ".baby-card .why-first",
  };
  const am = (shows) => ({ route: "/asha", lang: "en", shows, source: "live site, RED check-in response and alert stubbed" });
  await shot(d.page, "asha-alert-open-top.png", am("ASHA page with the B01 RED alert open: alert card with Visited/Referred under banner and confidence chip."), { highlights: alertHl });
  await shot(d.page, "asha-alert-open-full.png", am("ASHA page, full length, B01 RED alert open."), { fullPage: true, highlights: alertHl });
  await shot(d.page, "asha-alert-card.png", am("Close crop of the open RED alert card."), { element: ".alert-card", highlights: { alert_line: ".alert-line", alert_actions: ".alert-actions", visited_button: ".alert-actions .btn.good", referred_button: ".alert-actions .btn.outline" } });
  await shot(d.page, "asha-alert-panel.png", am("Close crop of the Open alerts panel."), { element: ".alerts", highlights: { open_alert_card: ".alert-card", visited_button: ".alert-actions .btn.good" } });
  await scrollToEl(d.page, d.page.locator(".alerts"), 90);
  await shot(d.page, "asha-alert-open-scrolled.png", am("Scrolled so the open alert and the map with the pulsing marker are in view."), { highlights: { open_alert_card: ".alert-card", visited_button: ".alert-actions .btn.good", map: ".map-box", risk_list: ".list-col" } });
  await scrollToEl(d.page, d.page.locator(".baby-card.has-alert"), 90);
  await shot(d.page, "asha-alert-baby-card.png", am("The alerted baby's card in the list with Why first chips."), { highlights: { alert_baby_card: ".baby-card.has-alert", why_first_chips: ".baby-card.has-alert .why-first" } });
  await d.ctx.close();
}

async function main() {
  await fs.mkdir(OUT, { recursive: true });
  const browser = await chromium.launch({ headless: true });
  try {
    if (STAGES.includes("live")) { console.log("== live"); await stageLive(browser); }
    if (STAGES.includes("red")) { console.log("== red"); await stageRed(browser); }
  } finally {
    await browser.close();
    const mpath = path.join(OUT, "manifest.json");
    let old = [];
    try { old = JSON.parse(await fs.readFile(mpath, "utf8")).screenshots || []; } catch (e) { /* first run */ }
    const by = new Map(old.map((e) => [e.file, e]));
    entries.forEach((e) => by.set(e.file, e));
    const screenshots = [...by.values()].sort((a, b) => a.file.localeCompare(b.file));
    await fs.writeFile(mpath, JSON.stringify({
      live_app: LIVE,
      note: "All numbers are PNG pixels (devicePixelRatio 2). size is the PNG size; boxes are x, y, w, h inside that PNG. Phone shots were 390x844 CSS px, desktop 1440x900 CSS px. source 'live' = read-only GETs against the live site; 'live site, RED check-in response and alert stubbed' = the live frontend and live GET data, with POST /checkin answered locally (real backend rules and template coaching, run offline) and one stubbed open alert, so nothing was written to AWS or Telegram.",
      generated_at: new Date().toISOString(),
      screenshots,
    }, null, 2));
    console.log(`manifest: ${screenshots.length} screenshots`);
  }
}
main().catch((e) => { console.error(e); process.exit(1); });
