import { chromium } from "playwright";
import fs from "node:fs";
const BASE = "https://main.d4jg9ttpdlup1.amplifyapp.com";
const SHOTS = process.env.SHOTS || "shots";
const ROUTES = ["/", "/mother/B06", "/asha", "/replay", "/district", "/quality"];
const VPS = { desktop: { width: 1440, height: 900 }, mobile: { width: 390, height: 844 } };
const results = [];
const fails = [];
const rec = (name, ok, detail = "") => { results.push({ name, ok, detail }); if (!ok) fails.push({ name, detail }); console.log((ok ? "PASS " : "FAIL ") + name + (detail ? " :: " + detail : "")); };

const browser = await chromium.launch();

function attach(page, bag) {
  page.on("console", (m) => { if (["error", "warning"].includes(m.type())) bag.console.push(m.type() + ": " + m.text() + " @" + (m.location().url || "")); });
  page.on("pageerror", (e) => bag.console.push("pageerror: " + e.message));
  page.on("requestfailed", (r) => bag.failed.push(r.method() + " " + r.url() + " " + (r.failure() || {}).errorText));
  page.on("response", (r) => { if (r.status() >= 400) bag.failed.push(r.status() + " " + r.request().method() + " " + r.url()); });
}

async function audit(vpName, lang, route, how) {
  const ctx = await browser.newContext({ viewport: VPS[vpName], locale: "en-US" });
  const page = await ctx.newPage();
  const bag = { console: [], failed: [] };
  attach(page, bag);
  const tag = `${vpName}|${lang}(${how})|${route}`;
  let url = BASE + route;
  if (how === "param") url += "?lang=" + lang;
  const resp = await page.goto(url, { waitUntil: "networkidle" });
  if (how === "toggle" && lang === "hi") { await page.getByRole("button", { name: "हिंदी" }).click(); }
  await page.waitForTimeout(1800);
  const info = await page.evaluate(() => ({
    title: document.title, htmlLang: document.documentElement.lang,
    h1: (document.querySelector("h1") || {}).innerText || "",
    mock: !!document.querySelector(".badge.mock"),
    sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
    bodySw: document.body.scrollWidth,
    ls: Object.entries(localStorage),
    text: document.body.innerText.length,
    hasHindi: /[\u0900-\u097F]/.test((document.querySelector("main") || document.body).innerText),
    imgNoAlt: [...document.querySelectorAll("img:not([alt])")].length,
    btnNoName: [...document.querySelectorAll("button")].filter(b => !(b.innerText || "").trim() && !b.getAttribute("aria-label") && !b.getAttribute("title")).length,
    errText: /could not load|जानकारी नहीं मिली|Try again|दोबारा कोशिश/i.test((document.querySelector("main") || document.body).innerText),
  }));
  rec(`status ${tag}`, resp.status() === 200, "HTTP " + resp.status());
  rec(`no console errors ${tag}`, bag.console.length === 0, bag.console.join(" || "));
  rec(`no failed requests ${tag}`, bag.failed.length === 0, bag.failed.join(" || "));
  rec(`no MOCK badge ${tag}`, !info.mock);
  rec(`no horizontal overflow ${tag}`, info.sw <= info.cw + 1 && info.bodySw <= info.cw + 1, `scrollWidth ${info.sw} client ${info.cw} body ${info.bodySw}`);
  rec(`html lang ${tag}`, info.htmlLang === lang, info.htmlLang);
  rec(`no load-error text ${tag}`, !info.errText);
  rec(`unlabelled buttons ${tag}`, info.btnNoName === 0 && info.imgNoAlt === 0, `btnNoName ${info.btnNoName} imgNoAlt ${info.imgNoAlt}`);
  rec(`title ${tag}`, info.title.length > 3, JSON.stringify(info.title));
  const safe = route.replace(/\W+/g, "_") || "home";
  await page.screenshot({ path: `${SHOTS}/${vpName}_${lang}_${how}_${safe}.png`, fullPage: true });
  console.log("   info", tag, JSON.stringify({ title: info.title, h1: info.h1.replace(/\n/g, " / "), hasHindi: info.hasHindi }));
  // reload persistence
  if (how === "toggle") {
    await page.reload({ waitUntil: "networkidle" });
    await page.waitForTimeout(800);
    const l2 = await page.evaluate(() => document.documentElement.lang);
    rec(`toggle persists on reload ${tag}`, l2 === lang, "after reload lang=" + l2);
  }
  await ctx.close();
}

for (const vp of Object.keys(VPS)) {
  for (const route of ROUTES) {
    await audit(vp, "en", route, "default");
    await audit(vp, "hi", route, "param");
    await audit(vp, "hi", route, "toggle");
    await audit(vp, "en", route, "param");
  }
}
fs.writeFileSync("results-audit.json", JSON.stringify({ results, fails }, null, 1));
await browser.close();
console.log(`\nTOTAL ${results.length} FAIL ${fails.length}`);
