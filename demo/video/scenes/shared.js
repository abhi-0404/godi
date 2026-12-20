/* Godi video: tiny deterministic timeline engine.
   No CSS transitions, no requestAnimationFrame, no Date. window.__seek(t) sets every animated
   property for time t (seconds). Everything is derived from the tween table, so seeking to any t
   in any order gives the same pixels. */
(function () {
  const G = (window.G = {});
  const CFG = (window.__CFG = window.__CFG || {});
  const NS = "http://www.w3.org/2000/svg";

  G.cfg = CFG;
  G.W = 1920; G.H = 1080;
  G.LEAD = 0.4;           // seconds of silence before the voiceover starts
  G.cues = (window.__cues = []);
  G.stage = null;

  /* ---------- easing ---------- */
  function bez(x1, y1, x2, y2) {
    const cx = 3 * x1, bx = 3 * (x2 - x1) - cx, ax = 1 - cx - bx;
    const cy = 3 * y1, by = 3 * (y2 - y1) - cy, ay = 1 - cy - by;
    const X = (t) => ((ax * t + bx) * t + cx) * t;
    const Y = (t) => ((ay * t + by) * t + cy) * t;
    const dX = (t) => (3 * ax * t + 2 * bx) * t + cx;
    return (x) => {
      if (x <= 0) return 0; if (x >= 1) return 1;
      let t = x;
      for (let i = 0; i < 8; i++) { const e = X(t) - x; if (Math.abs(e) < 1e-6) break; const d = dX(t); if (Math.abs(d) < 1e-6) break; t -= e / d; }
      let lo = 0, hi = 1;
      if (t < 0 || t > 1) { t = x; for (let i = 0; i < 30; i++) { const e = X(t); if (e < x) lo = t; else hi = t; t = (lo + hi) / 2; } }
      return Y(t);
    };
  }
  const EASE = {
    lin: (p) => p,
    out: bez(0.22, 1, 0.36, 1),
    inout: bez(0.65, 0, 0.35, 1),
    in: bez(0.55, 0, 1, 0.45),
    soft: bez(0.33, 1, 0.68, 1),
    step: (p) => (p >= 1 ? 1 : 0),
  };
  G.ease = EASE;
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  G.clamp = clamp;
  const lerp = (a, b, p) => a + (b - a) * p;

  /* ---------- core tween table ---------- */
  let uidN = 1;
  const uid = (el) => (el.__uid = el.__uid || uidN++);
  const groups = new Map(); // key -> {arr:[segs], sorted}
  const dirty = new Set();
  let ready = false;

  function V(key, from, to, start, dur, ease, apply) {
    let g = groups.get(key);
    if (!g) { g = { arr: [], sorted: true }; groups.set(key, g); }
    g.arr.push({ from, to, start, dur: Math.max(0, dur), ease: EASE[ease || "out"] || ease, apply, n: g.arr.length });
    g.sorted = false;
  }
  G.V = V;

  const DEF = { x: 0, y: 0, xp: 0, yp: 0, s: 1, sx: 1, sy: 1, r: 0 };
  function st(el) { return (el.__st = el.__st || Object.assign({ o: 1 }, DEF)); }
  function setProp(el, prop, v) { st(el)[prop] = v; dirty.add(el); }

  const hex2 = (h) => { h = h.replace("#", ""); return [0, 2, 4].map((i) => parseInt(h.substr(i, 2), 16)); };
  const mixHex = (a, b, p) => { const A = hex2(a), B = hex2(b); return "rgb(" + A.map((v, i) => Math.round(lerp(v, B[i], p))).join(",") + ")"; };
  G.mixHex = mixHex;

  const CSSPX = { w: "width", h: "height", fs: "fontSize", lh: "lineHeight", ls: "letterSpacing", l: "left", t: "top", rad: "borderRadius", bw: "borderWidth", sw: "strokeWidth" };
  const CSSCOL = { bg: "backgroundColor", col: "color", bd: "borderColor", fill: "fill", stroke: "stroke" };

  /* T(el, {o:[0,1], y:[40,0]}, start, dur, ease) : the one primitive most helpers build on */
  function T(el, props, start, dur, ease) {
    const id = uid(el);
    for (const k in props) {
      const [a, b] = props[k];
      const key = id + ":" + k;
      if (k in DEF || k === "o") V(key, a, b, start, dur, ease, (v) => setProp(el, k, v));
      else if (CSSPX[k]) V(key, a, b, start, dur, ease, (v) => { el.style[CSSPX[k]] = v + "px"; });
      else if (CSSCOL[k]) V(key, 0, 1, start, dur, ease, (p) => { el.style[CSSCOL[k]] = mixHex(a, b, p); });
      else if (k === "blur") V(key, a, b, start, dur, ease, (v) => { el.style.filter = v > 0.01 ? "blur(" + v + "px)" : "none"; });
      else if (k === "vis") V(key, a, b, start, dur, "step", (v) => { el.style.visibility = v ? "visible" : "hidden"; });
      else throw new Error("T: unknown prop " + k);
    }
    return start + dur;
  }
  G.T = T;

  function flush() {
    for (const el of dirty) {
      const s = el.__st;
      el.style.opacity = s.o;
      el.style.transform =
        "translate(" + s.x + "px," + s.y + "px) translate(" + s.xp + "%," + s.yp + "%) rotate(" + s.r + "deg) scale(" + s.s * s.sx + "," + s.s * s.sy + ")";
      if (el.__post) el.__post.forEach((f) => f(s));
    }
    dirty.clear();
  }

  window.__seek = function (t) {
    for (const g of groups.values()) {
      if (!g.sorted) { g.arr.sort((a, b) => a.start - b.start || a.n - b.n); g.sorted = true; }
      let act = g.arr[0];
      for (let i = 0; i < g.arr.length; i++) { if (g.arr[i].start <= t + 1e-9) act = g.arr[i]; else break; }
      const p = act.dur === 0 ? (t >= act.start ? 1 : 0) : clamp((t - act.start) / act.dur, 0, 1);
      const e = act.ease(p);
      act.apply(typeof act.from === "number" ? lerp(act.from, act.to, e) : e);
    }
    flush();
  };

  /* ---------- cues (sound effects), times are scene-local seconds ---------- */
  G.cue = function (name, t) { G.cues.push({ name, t: +t.toFixed(3) }); };

  /* ---------- simple animation helpers ---------- */
  G.fade = (el, start, dur = 0.5, ease = "out") => T(el, { o: [0, 1] }, start, dur, ease);
  G.fadeOut = (el, start, dur = 0.4) => T(el, { o: [1, 0] }, start, dur, "inout");
  G.hide = (el) => T(el, { o: [0, 0] }, 0, 0);
  G.slideUp = (el, start, dur = 0.6, dist = 40) => T(el, { o: [0, 1], y: [dist, 0] }, start, dur, "out");
  G.slideIn = (el, start, dur = 0.6, dx = 80) => T(el, { o: [0, 1], x: [dx, 0] }, start, dur, "out");
  G.exitUp = (el, start, dur = 0.45, dist = -30) => T(el, { o: [1, 0], y: [0, dist] }, start, dur, "inout");
  G.pop = (el, start, dur = 0.5, cue = true) => { if (cue) G.cue("pop", start); return T(el, { o: [0, 1], s: [0.94, 1], y: [14, 0] }, start, dur, "out"); };

  /* maskReveal: clip-path wipe. dir: l (left to right), r, u (bottom to top), d (top to bottom) */
  G.maskReveal = function (el, start, dur = 0.7, dir = "l", ease = "out") {
    const f = { l: (p) => "inset(-6% " + (100 - p * 100) + "% -6% -2%)", r: (p) => "inset(-6% -2% -6% " + (100 - p * 100) + "%)",
      u: (p) => "inset(" + (100 - p * 100) + "% -2% -2% -2%)", d: (p) => "inset(-2% -2% " + (100 - p * 100) + "% -2%)" }[dir];
    V(uid(el) + ":mask", 0, 1, start, dur, ease, (p) => { el.style.clipPath = f(p); });
    return start + dur;
  };
  /* rise: text in a .mk wrapper slides up out of its mask */
  G.rise = function (mk, start, dur = 0.7, delay = 0) {
    const ins = mk.classList.contains("mk") ? [mk.firstElementChild] : [...mk.querySelectorAll(".mk > .in")];
    ins.forEach((el, i) => T(el, { yp: [110, 0] }, start + i * delay, dur, "out"));
    return start + dur + delay * (ins.length - 1);
  };
  G.mk = (text, cls = "") => '<span class="mk ' + cls + '"><span class="in">' + text + "</span></span>";

  /* countUp: number formatting with commas. opts {dec, prefix, suffix, ticks:true} */
  G.countUp = function (el, from, to, start, dur = 1.2, opts = {}) {
    const dec = opts.dec || 0, pre = opts.prefix || "", suf = opts.suffix || "";
    const fmt = (v) => pre + v.toLocaleString("en-US", { minimumFractionDigits: dec, maximumFractionDigits: dec }) + suf;
    V(uid(el) + ":count", from, to, start, dur, opts.ease || "out", (v) => { el.textContent = fmt(dec ? v : Math.round(v)); });
    if (opts.ticks !== false) { const n = Math.min(10, Math.max(3, Math.round(dur * 6))); for (let i = 0; i < n; i++) G.cue("tick", start + 0.04 + (dur * 0.85 * i) / n); }
    return start + dur;
  };
  /* typewriter with optional caret element */
  G.typewriter = function (el, text, start, dur = 1.4, caret) {
    V(uid(el) + ":type", 0, text.length, start, dur, "lin", (v) => { el.textContent = text.slice(0, Math.floor(v + 1e-6)); });
    if (caret) T(caret, { o: [1, 1] }, 0, 0);
    return start + dur;
  };
  /* drawLine: stroke-dashoffset on an SVG path/line/rect/polyline */
  G.drawLine = function (el, start, dur = 0.8, ease = "inout") {
    const len = (el.getTotalLength ? el.getTotalLength() : 100) + 1;
    el.style.strokeDasharray = len; 
    V(uid(el) + ":draw", len, 0, start, dur, ease, (v) => { el.style.strokeDashoffset = v; });
    return start + dur;
  };
  G.svg = (tag, attrs = {}, parent) => { const e = document.createElementNS(NS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); if (parent) parent.appendChild(e); return e; };
  G.el = (tag, cls, parent, html) => { const e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; if (parent) parent.appendChild(e); return e; };
  G.px = (el, o) => { for (const k in o) el.style[k] = typeof o[k] === "number" ? o[k] + "px" : o[k]; return el; };

  /* ---------- zoomable screenshots ---------- */
  /* G.zoomable(vp, img, k): vp = clipping viewport element (position:relative; overflow:hidden),
     img = <img> inside .zw wrapper, k = display px per CSS px of the screenshot. */
  G.zoomable = function (vp, wrap, k) {
    wrap.__zs = { x: 0, y: 0, s: 1 }; wrap.__k = k; wrap.__vp = vp; st(wrap);
    return wrap;
  };
  /* zoomTo(wrap, box{x,y,w,h in screenshot css px}, scale, start, dur, opts{px,py: target point in viewport px}) */
  G.zoomTo = function (wrap, box, scale, start, dur = 0.9, opts = {}) {
    const k = wrap.__k, vw = wrap.__vp.clientWidth, vh = wrap.__vp.clientHeight, cur = wrap.__zs;
    const cx = (box.x + box.w / 2) * k, cy = (box.y + box.h / 2) * k;
    if (!scale) scale = clamp(Math.min(vw / (box.w * k), vh / (box.h * k)) * 0.78, 1.15, 2.6);
    const px = opts.px != null ? opts.px : vw / 2, py = opts.py != null ? opts.py : vh / 2;
    const zw = vw * scale, zh = (wrap.__h || wrap.offsetHeight) * scale;
    let tx = px - cx * scale, ty = py - cy * scale;
    tx = clamp(tx, vw - zw, 0); ty = clamp(ty, Math.min(0, vh - zh), 0);
    T(wrap, { x: [cur.x, tx], y: [cur.y, ty], s: [cur.s, scale] }, start, dur, "inout");
    wrap.__zs = { x: tx, y: ty, s: scale };
    return start + dur;
  };
  G.zoomReset = function (wrap, start, dur = 0.8) {
    const cur = wrap.__zs; T(wrap, { x: [cur.x, 0], y: [cur.y, 0], s: [cur.s, 1] }, start, dur, "inout"); wrap.__zs = { x: 0, y: 0, s: 1 }; return start + dur;
  };
  /* ambient slow push (1.0 -> 1.08) around the top-left origin */
  G.drift = function (wrap, start, dur, to = 1.05) { const cur = wrap.__zs; T(wrap, { s: [cur.s, to] }, start, dur, "soft"); wrap.__zs = { x: cur.x, y: cur.y, s: to }; };

  /* highlightBox: saffron 3px rounded outline that draws itself. parent = wrap (zoomable) or any element.
     rect in the parent's coordinate space (px). */
  G.highlightBox = function (parent, r, start, dur = 0.7, opts = {}) {
    const pad = opts.pad != null ? opts.pad : 8;
    const x = r.x - pad, y = r.y - pad, w = r.w + 2 * pad, h = r.h + 2 * pad, rad = opts.rad || 14;
    const svg = G.svg("svg", { class: "hbox", width: w, height: h, viewBox: "0 0 " + w + " " + h }, parent);
    svg.style.left = x + "px"; svg.style.top = y + "px";
    const rect = G.svg("rect", { x: 0, y: 0, width: w, height: h, rx: rad, ry: rad }, svg);
    const per = 2 * (w + h) + 4;
    rect.style.strokeDasharray = per;
    const sw = (s) => { rect.style.strokeWidth = 3 / (s || 1); };
    if (parent.__st || parent.__zs) { parent.__post = parent.__post || []; parent.__post.push((s) => sw(s.s)); }
    sw(1);
    V(uid(svg) + ":hb", per, 0, start, dur, "inout", (v) => { rect.style.strokeDashoffset = v; });
    if (opts.out != null) T(svg, { o: [1, 0] }, opts.out, 0.4, "inout"); else T(svg, { o: [1, 1] }, 0, 0);
    // hide before start (dashoffset hides stroke already); keep opacity 1
    return svg;
  };

  /* ---------- cursor ---------- */
  G.cursor = function (parent, x0, y0, start) {
    const c = G.el("div", "cursor", parent);
    c.innerHTML = '<svg width="44" height="44" viewBox="0 0 44 44"><path d="M6 4 L6 32 L13.5 25.5 L18.5 37 L24 34.6 L19 23.5 L29 23 Z" fill="#1D2140" stroke="#FFF8EF" stroke-width="2.2" stroke-linejoin="round"/></svg>';
    c.__pos = [x0, y0];
    T(c, { x: [x0, x0], y: [y0, y0], o: [0, 1] }, start, 0.35, "out");
    c.__t = start + 0.35;
    return c;
  };
  /* move cursor along a curved bezier; click:true adds a tap ripple on arrival. returns arrival time */
  G.cursorTo = function (c, x, y, start, dur = 0.9, opts = {}) {
    const [x0, y0] = c.__pos, mx = (x0 + x) / 2, my = (y0 + y) / 2, dx = x - x0, dy = y - y0;
    const len = Math.hypot(dx, dy) || 1, bend = opts.bend != null ? opts.bend : Math.min(140, len * 0.22);
    const cx = mx - (dy / len) * bend, cy = my + (dx / len) * bend;
    V(uid(c) + ":cur", 0, 1, start, dur, "inout", (p) => {
      const q = 1 - p;
      setProp(c, "x", q * q * x0 + 2 * q * p * cx + p * p * x);
      setProp(c, "y", q * q * y0 + 2 * q * p * cy + p * p * y);
    });
    c.__pos = [x, y];
    const arr = start + dur;
    if (opts.click) G.click(c, x, y, arr, opts.parent);
    return arr;
  };
  G.click = function (c, x, y, t, parent) {
    G.cue("click", t);
    const r = G.el("div", "ripple", parent || c.parentNode);
    r.style.left = x + 6 + "px"; r.style.top = y + 4 + "px";
    T(r, { o: [0.9, 0], s: [0.3, 1.7] }, t, 0.55, "out");
    T(r, { o: [0, 0] }, 0, 0);
    V(uid(r) + ":hide", 0, 1, 0, 0, "lin", () => {});
    // press feedback on the cursor itself
    V(uid(c) + ":press", 1, 0.84, t, 0.09, "out", (v) => { c.style.scale = v; });
    V(uid(c) + ":press", 0.84, 1, t + 0.09, 0.2, "out", (v) => { c.style.scale = v; });
    return t;
  };

  /* ---------- voiceover anchors and captions ---------- */
  G.voText = () => CFG.vo || "";
  G.voDur = () => (CFG.voDur != null ? CFG.voDur : G.D - 0.8);
  function units(text) { // character units with a small pause weight after sentence ends
    const u = []; let acc = 0;
    for (let i = 0; i < text.length; i++) { u.push(acc); acc += 1; if (/[.:?!]/.test(text[i]) && text[i + 1] === " ") acc += 4; else if (text[i] === "," && text[i + 1] === " ") acc += 1.5; }
    return { u, total: acc };
  }
  /* G.at("phrase", fallbackSeconds, lead): scene time when the VO reaches the phrase (minus lead) */
  G.at = function (phrase, fallback, lead = 0.15) {
    const text = G.voText(); if (!text) return fallback != null ? fallback : 0;
    const i = text.toLowerCase().indexOf(phrase.toLowerCase());
    if (i < 0) return fallback != null ? fallback : G.LEAD;
    const { u, total } = units(text);
    return G.LEAD + (u[i] / total) * G.voDur() - lead;
  };
  G.captions = function (stage) {
    const text = G.voText(); if (!text) return;
    const wrap = G.el("div", "cap-wrap", stage);
    const chunks = [];
    const sentences = text.match(/[^.:?!]+[.:?!]+(\s|$)|[^.:?!]+$/g) || [text];
    const split = (s) => { s = s.trim(); if (s.length <= 112) return [s]; const mid = s.length / 2; let best = -1, bd = 1e9;
      for (let i = 0; i < s.length; i++) if (s[i] === "," || (s.substr(i, 5) === " and " ) || (s.substr(i, 5) === " not ")) { const d = Math.abs(i - mid); if (d < bd) { bd = d; best = i; } }
      if (best < 0) { best = s.indexOf(" ", mid); } const cut = s[best] === "," ? best + 1 : best; return split(s.slice(0, cut)).concat(split(s.slice(cut))); };
    sentences.forEach((s) => split(s).forEach((c) => chunks.push(c.trim())));
    // time for each chunk: position of its start in the full text
    const { u, total } = units(text); let pos = 0;
    const starts = chunks.map((c) => { const i = text.indexOf(c, pos); pos = i + c.length; return G.LEAD + (u[Math.max(0, i)] / total) * G.voDur() - 0.1; });
    const ends = chunks.map((c, i) => (i + 1 < chunks.length ? starts[i + 1] : G.LEAD + G.voDur() + 0.35));
    chunks.forEach((c, i) => {
      const d = G.el("div", "cap", wrap); d.textContent = c;
      const a = Math.max(0, starts[i]);
      T(d, { o: [0, 1], y: [8, 0] }, a, 0.3, "out");
      if (i + 1 < chunks.length) T(d, { o: [1, 0] }, ends[i] - 0.18, 0.18, "inout");
    });
  };

  /* ---------- device frames ---------- */
  /* image lookup: CFG.imgs[key] = {src, w, h} where w,h are CSS px (natural/2 if DPR2). */
  G.img = (key) => (CFG.imgs && CFG.imgs[key]) || null;

  /* phone: returns {root, screen, vp(wrapper), wrap, k}. x,y,w,h = outer size including bezel */
  G.phone = function (parent, key, x, y, w, h, fallbackLabel) {
    const root = G.el("div", "phone", parent); G.px(root, { left: x, top: y, width: w, height: h });
    const screen = G.el("div", "screen", root);
    const wrap = G.el("div", "zw", screen);
    const info = G.img(key); const sw = w - 24, sh = h - 24;
    let k = 1;
    if (info) {
      k = sw / info.w; G.px(wrap, { width: sw, height: info.h * k }); wrap.__h = info.h * k;
      const im = G.el("img", "", wrap); im.src = info.src; im.alt = "";
    } else { G.px(wrap, { width: sw, height: sh }); wrap.__h = sh; G.el("div", "ph", wrap, fallbackLabel || key).style.cssText = "width:100%;height:100%;"; k = sw / 390; }
    const h0 = wrap.__h; G.zoomable(screen, wrap, k); wrap.__h = h0;
    return { root, screen, wrap, k, info };
  };
  /* swap helper: stack several screens in one phone; returns array of wraps (all absolutely stacked) */
  G.addLayer = function (screen, key, sw, fallbackLabel) {
    const wrap = G.el("div", "zw", screen); const info = G.img(key); let k = 1;
    let hh;
    if (info) { k = sw / info.w; hh = info.h * k; G.px(wrap, { width: sw, height: hh }); const im = G.el("img", "", wrap); im.src = info.src; im.alt = ""; }
    else { hh = screen.clientHeight; G.px(wrap, { width: sw, height: hh }); G.el("div", "ph", wrap, fallbackLabel || key).style.cssText = "width:100%;height:100%;"; k = sw / 390; }
    G.zoomable(screen, wrap, k); wrap.__h = hh;
    return { wrap, k, info };
  };
  /* desktop card: w = outer width, h = outer height; viewport shows the top of the screenshot */
  G.desktop = function (parent, key, x, y, w, h, urlText, fallbackLabel) {
    const root = G.el("div", "desk", parent); G.px(root, { left: x, top: y, width: w, height: h });
    const bar = G.el("div", "bar", root, "<i></i><i></i><i></i>" + (urlText ? '<span class="url">' + urlText + "</span>" : ""));
    const vp = G.el("div", "vp", root); G.px(vp, { width: w - 2, height: h - 36 - 2 });
    const wrap = G.el("div", "zw", vp); const info = G.img(key); let k = 1;
    let hh;
    if (info) { k = (w - 2) / info.w; hh = info.h * k; G.px(wrap, { width: w - 2, height: hh }); const im = G.el("img", "", wrap); im.src = info.src; im.alt = ""; }
    else { hh = h - 38; G.px(wrap, { width: w - 2, height: hh }); G.el("div", "ph", wrap, fallbackLabel || key).style.cssText = "width:100%;height:100%;"; k = (w - 2) / 1440; }
    G.zoomable(vp, wrap, k); wrap.__h = hh;
    return { root, vp, wrap, k, info };
  };
  /* box from manifest to wrapper px */
  G.boxPx = (b, k) => ({ x: b.x * k, y: b.y * k, w: b.w * k, h: b.h * k });

  /* ---------- scene boot ---------- */
  /* G.scene({id, dur (fallback), theme, tag, captions, build(stage)}) */
  G.scene = function (opts) {
    G.opts = opts;
    G.D = CFG.dur != null ? CFG.dur : opts.dur;
    if (CFG.voDur == null) CFG.voDur = G.D - 0.8;
    window.__ready = (async function () {
      await document.fonts.ready;
      await Promise.all(["500 40px 'Inter Tight'", "600 40px 'Inter Tight'", "700 40px 'Inter Tight'", "700 40px 'Noto Sans Devanagari'", "500 40px 'Noto Sans Devanagari'"].map((f) => document.fonts.load(f, "Aa0 \u0917\u094b\u0926\u0940")));
      const stage = (G.stage = G.el("div", "stage " + (opts.theme || "cream"), document.body));
      await opts.build(stage, G);
      if (opts.tag !== false) G.el("div", "tag", stage, "Fictional demo data");
      if (opts.captions !== false) G.captions(stage);
      await Promise.all([...document.images].map((i) => (i.decode ? i.decode().catch(() => {}) : Promise.resolve())));
      await document.fonts.ready;
      window.__seek(0);
      window.__duration = G.D;
      ready = true;
      return true;
    })();
  };
})();
