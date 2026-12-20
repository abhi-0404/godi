// Godi video renderer.
//   node render.mjs                      full render -> ../out/godi-demo.mp4
//   node render.mjs --scene s05_mother   render one scene (frames + ../out/seg/<scene>.mp4)
//   node render.mjs --preview            960x540 at 15 fps (fast check)
//   node render.mjs --encode-only        skip frame capture, re-run ffmpeg stages from existing frames
//   node render.mjs --no-mux             stop after frames + segments
// Run from anywhere. Needs ffmpeg on PATH and playwright in demo/video/node_modules.
import { chromium } from "playwright";
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, "..");
const args = process.argv.slice(2);
const flag = (n) => args.includes(n);
const opt = (n) => (args.includes(n) ? args[args.indexOf(n) + 1] : null);
const PREVIEW = flag("--preview");
const ONLY = opt("--scene");
const ENCODE_ONLY = flag("--encode-only");
const NO_MUX = flag("--no-mux");
const AT = opt("--at"); // dev: --scene X --at 1.5,4,9 (or "grid") writes full-res PNGs to out/dev
const FPS = PREVIEW ? 15 : 30;
const SCALE = PREVIEW ? 0.5 : 1;
const PAGES = 3;
const TR = 10 / 30; // transition seconds (10 frames at 30 fps)
const LEAD = 0.4;   // silence before each voiceover starts (must match shared.js)
const OUT = path.join(ROOT, PREVIEW ? "out_preview" : "out");
const FRAMES = path.join(ROOT, PREVIEW ? "frames_preview" : "frames");
fs.mkdirSync(OUT, { recursive: true });

// scene id, storyboard duration (fallback), extra hold after the voiceover (seconds), transition into the NEXT scene
const SCENES = [
  { id: "s01_cold_open", fb: 8, pad: 0.3, tr: "fade" },
  { id: "s02_problem", fb: 18, pad: 0, tr: "fade" },
  { id: "s03_logo", fb: 7, pad: 0.3, tr: "slideleft" },
  { id: "s04_how", fb: 16, pad: 0, tr: "fade" },
  { id: "s05_mother", fb: 26, pad: 0, tr: "slideleft" },
  { id: "s06_asha", fb: 20, pad: 0, tr: "fade" },
  { id: "s07_aws", fb: 30, pad: 0, tr: "fade" },
  { id: "s08_trust", fb: 22, pad: 0.2, tr: "slideleft" },
  { id: "s09_impact", fb: 16, pad: 0, tr: "fade" },
  { id: "s10_close", fb: 10, pad: 1.2, tr: "fade" },
];

const readJson = (p, d) => { try { return JSON.parse(fs.readFileSync(p, "utf8")); } catch { return d; } };
const timings = Object.fromEntries((readJson(path.join(ROOT, "audio/timings.json"), []) || []).map((t) => [t.scene, t.duration_s]));
const voScript = Object.fromEntries((readJson(path.join(ROOT, "audio/vo_script.json"), []) || []).map((t) => [t.scene, t.text]));
const manifest = readJson(path.join(ROOT, "assets/app/manifest.json"), { screenshots: [] });
const awsManifest = readJson(path.join(ROOT, "assets/aws/manifest.json"), null);

function pngSize(file) {
  const b = fs.readFileSync(file);
  if (b.readUInt32BE(0) === 0x89504e47) return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) };
  if (b[0] === 0xff && b[1] === 0xd8) { // jpeg: find SOF marker
    let i = 2;
    while (i < b.length) { if (b[i] !== 0xff) { i++; continue; } const m = b[i + 1]; if (m >= 0xc0 && m <= 0xcf && m !== 0xc4 && m !== 0xc8 && m !== 0xcc) return { h: b.readUInt16BE(i + 5), w: b.readUInt16BE(i + 7) }; i += 2 + b.readUInt16BE(i + 2); }
  }
  return null;
}
function scanImages() {
  const imgs = {};
  const meta = Object.fromEntries((manifest.screenshots || []).map((s) => [s.file, s]));
  const appDir = path.join(ROOT, "assets/app");
  if (fs.existsSync(appDir)) for (const f of fs.readdirSync(appDir)) {
    if (!/\.(png|jpe?g)$/i.test(f)) continue;
    const p = path.join(appDir, f); const sz = f.endsWith(".png") ? pngSize(p) : null; if (!sz) continue;
    const m = meta[f]; const dpr = (m && m.viewport && m.viewport.deviceScaleFactor) || 2;
    imgs[f.replace(/\.\w+$/, "")] = { src: pathToFileURL(p).href, w: sz.w / dpr, h: sz.h / dpr, hl: Object.fromEntries(((m && m.highlights) || []).map((h) => [h.name, h])), desc: m ? m.description : "" };
  }
  for (const sub of ["", "console"]) {
    const awsDir = path.join(ROOT, "assets/aws", sub);
    if (!fs.existsSync(awsDir)) continue;
    for (const f of fs.readdirSync(awsDir).sort()) {
      if (!/\.(png|jpe?g)$/i.test(f)) continue;
      const p = path.join(awsDir, f); const sz = pngSize(p); if (!sz) continue;
      imgs["aws/" + (sub ? sub + "/" : "") + f.replace(/\.\w+$/, "")] = { src: pathToFileURL(p).href, w: sz.w, h: sz.h, aws: true, file: f };
    }
  }
  return imgs;
}
const IMGS = scanImages();

const frameAlign = (s) => Math.round(s * 30) / 30;
function sceneCfg(sc) {
  const vo = timings[sc.id];
  const dur = frameAlign(vo != null ? vo + 0.8 + sc.pad : sc.fb);
  return { id: sc.id, dur, voDur: vo != null ? vo : dur - 0.8 - sc.pad, vo: voScript[sc.id] || "", imgs: IMGS, awsManifest, fps: FPS };
}

function run(cmd, a, o = {}) {
  const r = spawnSync(cmd, a, { stdio: ["ignore", "pipe", "pipe"], encoding: "utf8", maxBuffer: 1 << 28, ...o });
  if (r.status !== 0) { console.error(cmd, a.join(" ")); console.error(r.stderr.slice(-3000)); throw new Error(cmd + " failed"); }
  return r.stdout;
}

async function renderScene(browser, sc) {
  const cfg = sceneCfg(sc);
  const dir = path.join(FRAMES, sc.id);
  fs.rmSync(dir, { recursive: true, force: true });
  fs.mkdirSync(dir, { recursive: true });
  const N = Math.round(cfg.dur * FPS);
  const url = pathToFileURL(path.join(HERE, sc.id + ".html")).href;
  const t0 = Date.now();
  const ctxs = [], pages = [];
  for (let k = 0; k < PAGES; k++) {
    const ctx = await browser.newContext({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: SCALE });
    await ctx.addInitScript("window.__CFG=" + JSON.stringify(cfg));
    const page = await ctx.newPage();
    page.on("pageerror", (e) => console.error("[" + sc.id + "] pageerror:", e.message));
    page.on("console", (m) => { if (m.type() === "error") console.error("[" + sc.id + "] console:", m.text()); });
    await page.goto(url);
    await page.evaluate(() => window.__ready);
    await page.evaluate(() => document.fonts.ready);
    ctxs.push(ctx); pages.push(page);
  }
  const cues = await pages[0].evaluate(() => window.__cues);
  const chunk = Math.ceil(N / PAGES);
  await Promise.all(pages.map(async (page, k) => {
    for (let i = k * chunk; i < Math.min(N, (k + 1) * chunk); i++) {
      await page.evaluate((t) => window.__seek(t), i / FPS);
      const buf = await page.screenshot({ type: "jpeg", quality: PREVIEW ? 80 : 92 });
      fs.writeFileSync(path.join(dir, String(i).padStart(5, "0") + ".jpg"), buf);
    }
  }));
  for (const c of ctxs) await c.close();
  console.log(`${sc.id}: ${N} frames, ${cfg.dur.toFixed(2)} s, ${((Date.now() - t0) / 1000).toFixed(0)} s, ${cues.length} cues`);
  return { cues };
}

function encodeScene(sc) {
  const seg = path.join(OUT, "seg"); fs.mkdirSync(seg, { recursive: true });
  const out = path.join(seg, sc.id + ".mp4");
  run("ffmpeg", ["-y", "-framerate", String(FPS), "-i", path.join(FRAMES, sc.id, "%05d.jpg"), "-c:v", "libx264", "-preset", PREVIEW ? "veryfast" : "medium",
    "-crf", PREVIEW ? "23" : "18", "-pix_fmt", "yuv420p", "-r", String(FPS), "-movflags", "+faststart", out]);
  return out;
}

async function devFrames(browser, sc) {
  const cfg = sceneCfg(sc); const dir = path.join(ROOT, "out/dev"); fs.mkdirSync(dir, { recursive: true });
  const ctx = await browser.newContext({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
  await ctx.addInitScript("window.__CFG=" + JSON.stringify(cfg));
  const page = await ctx.newPage();
  page.on("pageerror", (e) => console.error("pageerror:", e.message)); page.on("console", (m) => { if (m.type() === "error") console.error("console:", m.text()); });
  await page.goto(pathToFileURL(path.join(HERE, sc.id + ".html")).href);
  await page.evaluate(() => window.__ready); await page.evaluate(() => document.fonts.ready);
  const ts = AT === "grid" ? [0.08, 0.2, 0.32, 0.44, 0.56, 0.68, 0.8, 0.92].map((f) => +(f * cfg.dur).toFixed(2)) : AT === "mid" ? [cfg.dur / 2] : AT.split(",").map(Number);
  console.log(sc.id, "dur", cfg.dur, "cues", (await page.evaluate(() => window.__cues)).map((c) => c.name + "@" + c.t).join(" "));
  for (const t of ts) { await page.evaluate((t) => window.__seek(t), t); const f = path.join(dir, sc.id + "_" + t.toFixed(1) + ".png"); await page.screenshot({ path: f }); console.log(f); }
  await ctx.close();
}

async function main() {
  if (AT) { const b = await chromium.launch({ headless: true }); for (const sc of (ONLY ? SCENES.filter((s) => s.id === ONLY) : SCENES)) await devFrames(b, sc); await b.close(); return; }
  const list = ONLY ? SCENES.filter((s) => s.id === ONLY) : SCENES;
  if (!list.length) throw new Error("unknown scene " + ONLY);
  const cuesFile = path.join(OUT, "scene_cues.json");
  const sceneCues = readJson(cuesFile, {});
  if (!ENCODE_ONLY) {
    const browser = await chromium.launch({ headless: true, args: ["--hide-scrollbars", "--force-color-profile=srgb"] });
    for (const sc of list) { const r = await renderScene(browser, sc); sceneCues[sc.id] = r.cues; }
    await browser.close();
    fs.writeFileSync(cuesFile, JSON.stringify(sceneCues, null, 1));
  }
  for (const sc of list) encodeScene(sc);
  if (ONLY || NO_MUX) return;

  // ---- timeline ----
  const durs = SCENES.map((s) => sceneCfg(s).dur);
  const starts = []; let acc = 0;
  durs.forEach((d, i) => { starts.push(+acc.toFixed(4)); acc += d - (i < durs.length - 1 ? TR : 0); });
  const total = +acc.toFixed(3);
  const timeline = { fps: FPS, transition_s: TR, total_s: total, scenes: SCENES.map((s, i) => ({ id: s.id, start: starts[i], dur: durs[i], vo_file: timings[s.id] != null ? "audio/vo/" + s.id + ".mp3" : null, vo_start: +(starts[i] + LEAD).toFixed(3), vo_dur: timings[s.id] ?? null })) };
  fs.writeFileSync(path.join(OUT, "timeline.json"), JSON.stringify(timeline, null, 2));
  const cues = [];
  SCENES.forEach((s, i) => {
    if (i > 0) cues.push({ t: +(starts[i] - 0.12).toFixed(3), name: "whoosh" });
    for (const c of sceneCues[s.id] || []) cues.push({ t: +(starts[i] + c.t).toFixed(3), name: c.name });
  });
  cues.sort((a, b) => a.t - b.t);
  fs.writeFileSync(path.join(OUT, "cues.json"), JSON.stringify(cues, null, 1));

  // ---- join with xfade ----
  const segs = SCENES.map((s) => path.join(OUT, "seg", s.id + ".mp4"));
  const inputs = segs.flatMap((s) => ["-i", s]);
  let fc = ""; let prev = "[0:v]";
  for (let i = 1; i < SCENES.length; i++) {
    const off = (starts[i]).toFixed(4);
    const lab = i === SCENES.length - 1 ? "[vout]" : `[x${i}]`;
    fc += `${prev}[${i}:v]xfade=transition=${SCENES[i - 1].tr}:duration=${TR.toFixed(4)}:offset=${off}${lab};`;
    prev = lab;
  }
  fc = fc.replace(/;$/, "");
  const silent = path.join(OUT, "video_only.mp4");
  run("ffmpeg", ["-y", ...inputs, "-filter_complex", fc, "-map", "[vout]", "-c:v", "libx264", "-preset", PREVIEW ? "veryfast" : "medium", "-crf", PREVIEW ? "23" : "18", "-pix_fmt", "yuv420p", "-r", String(FPS), "-movflags", "+faststart", silent]);
  console.log("video joined, total " + total + " s");

  // ---- audio mix ----
  const mix = path.join(OUT, "mix.wav");
  const mixPy = path.join(ROOT, "audio/mix.py");
  let mixed = false;
  if (fs.existsSync(mixPy)) {
    const GAIN = { whoosh: -14, click: -13, pop: -17, buzz: -10, chime: -12, alert: -12, tick: -26 };
    fs.writeFileSync(path.join(OUT, "mix_timeline.json"), JSON.stringify(timeline.scenes.map((s) => ({ scene: s.id, start_s: s.start }))));
    fs.writeFileSync(path.join(OUT, "mix_cues.json"), JSON.stringify(cues.map((c) => ({ t: c.t, sfx: c.name, gain_db: GAIN[c.name] ?? -16 }))));
    const r = spawnSync("python", [mixPy, "--timeline", path.join(OUT, "mix_timeline.json"), "--cues", path.join(OUT, "mix_cues.json"), "--timings", path.join(ROOT, "audio/timings.json"), "--out", mix, "--duration", String(total)], { cwd: path.join(ROOT, "audio"), encoding: "utf8" });
    if (r.status === 0 && fs.existsSync(mix)) { mixed = true; console.log("mix.py ok"); } else { console.error("mix.py failed, using fallback mix\n" + (r.stderr || "").slice(-1500)); }
  }
  if (!mixed) fallbackMix(timeline, cues, mix, total);
  const final = path.join(OUT, PREVIEW ? "godi-preview.mp4" : "godi-demo.mp4");
  run("ffmpeg", ["-y", "-i", silent, "-i", mix, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", String(total), "-movflags", "+faststart", final]);
  console.log("wrote " + final + "  (" + Math.floor(total / 60) + ":" + String(Math.round(total % 60)).padStart(2, "0") + ")");
}

// simple ffmpeg mix used only when audio/mix.py is missing or fails: VO at 0 dB, sfx at low gain, optional music bed
function fallbackMix(timeline, cues, outWav, total) {
  const ins = []; const parts = []; const labels = []; let n = 0;
  const add = (file, delayS, gainDb) => {
    if (!fs.existsSync(file)) return;
    ins.push("-i", file); const ms = Math.max(0, Math.round(delayS * 1000));
    parts.push(`[${n}:a]aresample=48000,aformat=channel_layouts=stereo,volume=${gainDb}dB,adelay=${ms}|${ms}[a${n}]`); labels.push(`[a${n}]`); n++;
  };
  const music = path.join(ROOT, "audio/music.wav");
  if (fs.existsSync(music)) add(music, 0, -22);
  for (const s of timeline.scenes) if (s.vo_file) add(path.join(ROOT, s.vo_file), s.vo_start, 0);
  const gain = { whoosh: -20, click: -18, pop: -20, buzz: -16, chime: -18, alert: -16, tick: -30 };
  for (const c of cues) add(path.join(ROOT, "audio/sfx", c.name + ".wav"), c.t, gain[c.name] ?? -20);
  if (!n) { run("ffmpeg", ["-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", String(total), outWav]); return; }
  const fc = parts.join(";") + ";" + labels.join("") + `amix=inputs=${n}:normalize=0:dropout_transition=0,loudnorm=I=-14:TP=-1.5:LRA=11[m]`;
  run("ffmpeg", ["-y", ...ins, "-filter_complex", fc, "-map", "[m]", "-t", String(total), outWav]);
}

main().catch((e) => { console.error(e); process.exit(1); });
