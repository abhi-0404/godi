import { chromium } from "playwright";
import fs from "node:fs";
const BASE = "https://main.d4jg9ttpdlup1.amplifyapp.com";
const SHOTS = "shots";
const VPS = { desktop: { width: 1440, height: 900 }, mobile: { width: 390, height: 844 } };
const results = [];
const rec = (name, ok, detail = "") => { results.push({ name, ok, detail }); console.log((ok ? "PASS " : "FAIL ") + name + (detail ? " :: " + detail : "")); };
const browser = await chromium.launch();

async function ctxFor(vp, lang) {
  const ctx = await browser.newContext({ viewport: VPS[vp], locale: "en-US" });
  const page = await ctx.newPage();
  const bag = { console: [], failed: [], posts: [] };
  page.on("console", (m) => { if (["error", "warning"].includes(m.type())) bag.console.push(m.type() + ": " + m.text()); });
  page.on("pageerror", (e) => bag.console.push("pageerror: " + e.message));
  page.on("requestfailed", (r) => bag.failed.push(r.method() + " " + r.url()));
  page.on("response", (r) => { if (r.status() >= 400) bag.failed.push(r.status() + " " + r.url()); });
  page.on("request", (r) => { if (r.method() === "POST") bag.posts.push(r.url()); });
  return { ctx, page, bag };
}

async function checkin(vp, lang, babyId, answers, expectStatus, opts = {}) {
  const { ctx, page, bag } = await ctxFor(vp, lang);
  const tag = `${vp}|${lang}|${babyId}|${expectStatus}`;
  await page.goto(`${BASE}/mother/${babyId}?lang=${lang}`, { waitUntil: "networkidle" });
  await page.waitForTimeout(1000);
  const h1 = await page.locator("h1").innerText();
  rec(`baby name loads ${tag}`, h1 && h1 !== "...", h1);
  const q = (n) => page.locator(`#q${n}`).locator("xpath=..").locator("button.opt");
  await q(1).nth(answers.feet === "warm" ? 0 : 1).click();
  await q(2).nth(answers.feeding === "good" ? 0 : 1).click();
  await q(3).nth(answers.sleepy === "no" ? 0 : 1).click();
  const sel = await page.locator("button.opt.selected").count();
  rec(`3 answers selected ${tag}`, sel === 3, "selected " + sel);
  const send = page.locator("button.btn.primary.big");
  const respP = page.waitForResponse((r) => r.url().includes("/checkin") && r.request().method() === "POST", { timeout: 20000 });
  const t0 = Date.now();
  if (opts.dbl) await send.dblclick(); else await send.click();
  let body = null, status = 0;
  try { const r = await respP; status = r.status(); body = await r.json(); } catch (e) { rec(`checkin response ${tag}`, false, String(e)); }
  const ms = Date.now() - t0;
  rec(`POST /checkin 200 ${tag}`, status === 200, `status ${status} in ${ms} ms`);
  rec(`API status ${expectStatus} ${tag}`, body && body.status === expectStatus, body && `${body.status} source ${body.coaching_source} conf ${body.explanation && body.explanation.decision_confidence && body.explanation.decision_confidence.level}`);
  await page.waitForTimeout(1200);
  const dlg = page.locator("#result-title");
  rec(`result card visible ${tag}`, await dlg.isVisible(), (await dlg.innerText().catch(() => "")).replace(/\n/g, " / "));
  if (opts.dbl) { await page.waitForTimeout(1000); rec(`double click sends one POST ${tag}`, bag.posts.filter((u) => u.includes("/checkin")).length === 1, "POST count " + bag.posts.filter((u) => u.includes("/checkin")).length); }
  // why panel
  const why = page.locator("button.why-toggle");
  rec(`why toggle present ${tag}`, (await why.count()) === 1);
  if (await why.count()) {
    await why.click();
    await page.waitForTimeout(400);
    const exp = await why.getAttribute("aria-expanded");
    const bodyTxt = await page.locator("#why-body").innerText().catch(() => "");
    rec(`why panel opens ${tag}`, exp === "true" && bodyTxt.length > 50, `expanded=${exp} chars=${bodyTxt.length}`);
    if (opts.dumpWhy) fs.writeFileSync(`why-${vp}-${lang}-${babyId}.txt`, bodyTxt);
  }
  const coach = await page.locator(".coach").innerText();
  console.log("   coach:", coach.replace(/\n/g, " | ").slice(0, 300));
  const ov = await page.evaluate(() => [document.documentElement.scrollWidth, document.documentElement.clientWidth]);
  rec(`no overflow on result ${tag}`, ov[0] <= ov[1] + 1, ov.join("/"));
  await page.screenshot({ path: `${SHOTS}/flow_${vp}_${lang}_${babyId}_${expectStatus}.png`, fullPage: false });
  rec(`no console errors/failed requests ${tag}`, bag.console.length === 0 && bag.failed.length === 0, [...bag.console, ...bag.failed].join(" || "));
  // back button closes
  await page.getByRole("button", { name: /Back|वापस/ }).click();
  await page.waitForTimeout(300);
  rec(`Back closes result ${tag}`, !(await dlg.isVisible().catch(() => false)));
  await ctx.close();
}

// GREEN B06, YELLOW B14 on desktop+mobile, EN and HI
await checkin("desktop", "en", "B06", { feet: "warm", feeding: "good", sleepy: "no" }, "GREEN", { dumpWhy: true, dbl: true });
await checkin("desktop", "en", "B14", { feet: "cold", feeding: "good", sleepy: "no" }, "YELLOW", { dumpWhy: true });
await checkin("mobile", "hi", "B06", { feet: "warm", feeding: "good", sleepy: "no" }, "GREEN", { dumpWhy: true });
await checkin("mobile", "hi", "B14", { feet: "cold", feeding: "good", sleepy: "no" }, "YELLOW", { dumpWhy: true });
await checkin("mobile", "en", "B06", { feet: "warm", feeding: "good", sleepy: "no" }, "GREEN");

// Trust page 8/8
for (const vp of ["desktop", "mobile"]) for (const lang of ["en", "hi"]) {
  const { ctx, page, bag } = await ctxFor(vp, lang);
  await page.goto(`${BASE}/quality?lang=${lang}`, { waitUntil: "networkidle" });
  await page.waitForTimeout(1500);
  const tot = await page.locator(".q-total-n").innerText().catch(() => "none");
  rec(`Trust shows 8/8 ${vp}|${lang}`, tot.trim() === "8/8", tot);
  const txt = await page.locator("main").innerText();
  fs.writeFileSync(`quality-${vp}-${lang}.txt`, txt);
  await ctx.close();
}

// SPA deep links and unknown path
for (const p of ["/mother/B06", "/asha", "/replay", "/district", "/quality", "/does-not-exist", "/mother/ZZ99"]) {
  const { ctx, page, bag } = await ctxFor("desktop", "en");
  const r = await page.goto(BASE + p, { waitUntil: "networkidle" });
  await page.waitForTimeout(800);
  const h1 = await page.locator("h1").first().innerText().catch(() => "(no h1)");
  rec(`deep link ${p} HTTP 200 and renders`, r.status() === 200 && h1 !== "(no h1)", `HTTP ${r.status()} h1=${h1.replace(/\n/g, " / ")} fails=${bag.failed.join(",")}`);
  await ctx.close();
}

// Navigation by clicking tabs (client-side), and browser back
{
  const { ctx, page, bag } = await ctxFor("desktop", "en");
  await page.goto(BASE + "/", { waitUntil: "networkidle" });
  for (const name of ["Mother", "ASHA", "Replay", "District", "Trust"]) {
    await page.locator("nav.tabs a", { hasText: name }).click();
    await page.waitForTimeout(900);
  }
  await page.goBack(); await page.waitForTimeout(500);
  rec("tab nav and history back", page.url().endsWith("/district"), page.url());
  rec("tab nav no console errors", bag.console.length === 0 && bag.failed.length === 0, [...bag.console, ...bag.failed].join(" || "));
  await ctx.close();
}

// Accessibility smoke
{
  const { ctx, page } = await ctxFor("desktop", "en");
  await page.goto(BASE + "/", { waitUntil: "networkidle" });
  await page.keyboard.press("Tab");
  const first = await page.evaluate(() => document.activeElement.className + " " + document.activeElement.textContent.trim().slice(0, 30));
  console.log("   first tab stop:", first);
  let found = null;
  for (let i = 0; i < 20; i++) {
    await page.keyboard.press("Tab");
    const ae = await page.evaluate(() => {
      const e = document.activeElement; const cs = getComputedStyle(e);
      return { txt: (e.textContent || "").trim().slice(0, 20), inToggle: !!e.closest(".lang-toggle"), outline: cs.outlineStyle + " " + cs.outlineWidth + " " + cs.outlineColor, shadow: cs.boxShadow, fv: e.matches(":focus-visible") };
    });
    if (ae.inToggle) { found = ae; break; }
  }
  rec("keyboard focus reaches language toggle", !!found, JSON.stringify(found));
  if (found) {
    rec("focus visible on toggle (outline or shadow)", found.fv && (!/^none/.test(found.outline) || found.shadow !== "none"), found.outline + " | " + found.shadow);
    await page.screenshot({ path: `${SHOTS}/a11y_focus_toggle.png`, clip: { x: 0, y: 0, width: 1440, height: 120 } });
    await page.keyboard.press("Enter"); // activates focused button
    await page.waitForTimeout(300);
    console.log("   lang after Enter:", await page.evaluate(() => document.documentElement.lang));
  }
  // Contrast spot check
  const contrast = await page.evaluate(() => {
    const parse = (c) => { const m = c.match(/[\d.]+/g).map(Number); return { r: m[0], g: m[1], b: m[2], a: m[3] === undefined ? 1 : m[3] }; };
    const lum = ({ r, g, b }) => { const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
    const bgOf = (el) => { let e = el; while (e) { const c = parse(getComputedStyle(e).backgroundColor); if (c.a > 0.5) return c; e = e.parentElement; } return { r: 255, g: 255, b: 255, a: 1 }; };
    const out = [];
    const sel = ["h1", ".lead", "main p", ".tab", ".tab small", ".badge.demo", ".foot span", ".foot small", "button.btn.primary", ".disclaimer", "small"];
    for (const s of sel) {
      document.querySelectorAll(s).forEach((el, i) => { if (i > 2) return; const cs = getComputedStyle(el); if (!el.innerText.trim()) return;
        const fg = parse(cs.color), bg = bgOf(el); const a = lum(fg), b = lum(bg); const cr = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
        out.push({ s, text: el.innerText.trim().slice(0, 30), size: cs.fontSize, cr: Math.round(cr * 100) / 100 }); });
    }
    return out;
  });
  for (const c of contrast) console.log("   contrast", JSON.stringify(c));
  const low = contrast.filter((c) => c.cr < 4.5);
  rec("contrast spot check >= 4.5:1 on home", low.length === 0, JSON.stringify(low));
  await ctx.close();
}
fs.writeFileSync("results-flows.json", JSON.stringify(results, null, 1));
await browser.close();
console.log("TOTAL", results.length, "FAIL", results.filter((r) => !r.ok).length);
