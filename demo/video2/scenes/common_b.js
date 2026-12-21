// common_b.js: helpers for scenes s07-s10 (shots 7-10 of the Godi demo video v2).
// Page contract (saas-animation skill): canvas #c 1920x1080, window.renderAt(t), window.TOTAL, window.ready, window.EVENTS, ?t=, ?scale=.
// Every page ENDS with a shape morph (named shape squashes ~8%, grows to fill the frame flooded with the NEXT shot's colour)
// and STARTS on its own flat background colour, easing in 93% -> 100%.
(function () {
  const W = 1920, H = 1080;
  const q = new URLSearchParams(location.search), SCALE = parseFloat(q.get('scale') || '1');
  const clamp01 = v => Math.max(0, Math.min(1, v)), lerp = (a, b, k) => a + (b - a) * k, prog = (t, a, b) => clamp01((t - a) / (b - a));
  const outCubic = k => 1 - Math.pow(1 - clamp01(k), 3), inOutCubic = k => { k = clamp01(k); return k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2; };
  const sine = k => 0.5 - 0.5 * Math.cos(Math.PI * clamp01(k)), outQuint = k => 1 - Math.pow(1 - clamp01(k), 5);
  const COL = { night: '#1B1F4B', night2: '#2B3170', night3: '#3A4190', cream: '#FFF8EF', paper: '#FFFFFF', line: '#E6DFD3', ink: '#1D2140', muted: '#5A6086',
    saffron: '#F28C28', saffronL: '#FFE9CF', red: '#C8372D', green: '#167A43', greenBg: '#E4F5EA' };
  const FONT = '"Inter Tight","Segoe UI","Nirmala UI",system-ui,sans-serif', MONO = 'Consolas,"Cascadia Mono",monospace';
  const V0 = 0.55;       // VO starts this long after the page starts (after the 93% -> 100% ease-in)
  const TRD = 0.8, ANT = 0.22;   // transition window at the end of the page, and the squash (anticipation) part of it

  // ---- colour mixing ----
  const hex = h => { if (h.startsWith('rgb')) return h.match(/[\d.]+/g).slice(0, 3).map(Number); h = h.replace('#', ''); return [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16)); };
  const mix = (a, b, k) => { const x = hex(a), y = hex(b); return `rgb(${x.map((v, i) => Math.round(lerp(v, y[i], clamp01(k)))).join(',')})`; };

  // ---- drawing helpers (all coordinates are 1920x1080 logical px; the canvas transform carries SCALE) ----
  function setShadow(c, blur, oy, col) { c.shadowColor = col || 'rgba(27,31,75,0.22)'; c.shadowBlur = blur * SCALE; c.shadowOffsetX = 0; c.shadowOffsetY = oy * SCALE; }
  const noShadow = c => { c.shadowColor = 'transparent'; c.shadowBlur = 0; c.shadowOffsetY = 0; };
  function rr(c, x, y, w, h, r) { c.beginPath(); c.roundRect(x, y, w, h, Math.max(0, Math.min(r, w / 2, h / 2))); }
  function setBlur(c, px) { c.filter = px > 0.3 ? `blur(${(px * SCALE).toFixed(2)}px)` : 'none'; }
  function text(c, str, x, y, o = {}) {
    c.save(); c.font = `${o.weight || 600} ${o.size || 40}px ${o.font || FONT}`; c.textAlign = o.align || 'left'; c.textBaseline = o.base || 'alphabetic';
    if (c.letterSpacing !== undefined) c.letterSpacing = ((o.track ?? -0.02) * (o.size || 40)) + 'px';
    c.globalAlpha *= o.alpha ?? 1; setBlur(c, o.blur || 0); c.fillStyle = o.col || COL.ink; c.fillText(str, x, y); c.restore();
  }
  function measure(c, str, o = {}) { c.save(); c.font = `${o.weight || 600} ${o.size || 40}px ${o.font || FONT}`; if (c.letterSpacing !== undefined) c.letterSpacing = ((o.track ?? -0.02) * (o.size || 40)) + 'px'; const w = c.measureText(str).width; c.restore(); return w; }
  // Word by word: each word fades up from blurred to sharp (and leaves the same way from tOut), no hard reveal edge.
  function words(c, str, lt, t0, o = {}) {
    const size = o.size || 72, weight = o.weight || 700, align = o.align || 'center', x0 = o.x ?? W / 2, y = o.y ?? 160, stg = o.stagger ?? 0.08, dur = o.dur ?? 0.5, tOut = o.out;
    const ws = str.split(' '); c.save(); c.font = `${weight} ${size}px ${o.font || FONT}`; if (c.letterSpacing !== undefined) c.letterSpacing = ((o.track ?? -0.025) * size) + 'px';
    const sp = c.measureText(' ').width, wd = ws.map(w => c.measureText(w).width), total = wd.reduce((a, b) => a + b, 0) + sp * (ws.length - 1);
    let x = align === 'center' ? x0 - total / 2 : align === 'right' ? x0 - total : x0;
    ws.forEach((w, i) => {
      const ai = outCubic(prog(lt, t0 + i * stg, t0 + i * stg + dur)), ao = tOut == null ? 0 : outCubic(prog(lt, tOut + i * stg * 0.6, tOut + i * stg * 0.6 + dur * 0.8)), a = ai * (1 - ao);
      if (a > 0.004) { c.save(); c.globalAlpha *= a; setBlur(c, (1 - a) * size * 0.14); c.fillStyle = (o.cols && o.cols[i]) || o.col || COL.ink; c.fillText(w, x, y + (1 - ai) * size * 0.3 - ao * size * 0.18); c.restore(); }
      x += wd[i] + sp;
    });
    c.restore(); return total;
  }
  // Saffron highlight box that draws itself on (p 0..1), then holds with a faint fill.
  function hbox(c, x, y, w, h, p, o = {}) {
    if (p <= 0) return; const pad = o.pad ?? 8, r = o.r ?? 12; x -= pad; y -= pad; w += pad * 2; h += pad * 2;
    const per = 2 * (w + h) - (8 - 2 * Math.PI) * r, e = outCubic(p); c.save(); c.lineJoin = 'round'; c.lineCap = 'round';
    if (e > 0.98) { rr(c, x, y, w, h, r); c.fillStyle = 'rgba(242,140,40,0.10)'; c.fill(); }
    rr(c, x, y, w, h, r); c.strokeStyle = o.col || COL.saffron; c.lineWidth = o.width ?? 6; c.setLineDash([per * e, per]); c.lineDashOffset = -per * 0.0; c.stroke(); c.restore();
  }
  function count(lt, t0, t1, to) { return Math.round(to * outCubic(prog(lt, t0, t1))); }
  const fmt = n => n.toLocaleString('en-US');

  // ---- forward-moving stack of panels: one monotone curve with slow holds (a <1 keeps speed > 0 at every hold) ----
  // keys: hold centre times of items 0..n-1. u(t) = i + x - a*sin(2*pi*x)/(2*pi) inside each segment. Before the first / after the last key it extends smoothly.
  function stairs(t, keys, a = 0.85) {
    const n = keys.length; let i = 0; while (i < n - 2 && t >= keys[i + 1]) i++;
    const seg = keys[i + 1] - keys[i], x = (t - keys[i]) / seg;
    if (x > 1) return i + 1 + (1 - a) * (t - keys[i + 1]) / seg;      // after the last hold: keep creeping forward at the hold speed
    if (x < 0) return i + (1 - a) * x;                                  // before the first hold: same slow creep
    return i + x - a * Math.sin(2 * Math.PI * x) / (2 * Math.PI);
  }
  // look of item i when the stack position is u: scale grows exponentially as the item comes toward the camera
  function look(u, i, lam = 1.1, inW = [-0.8, -0.3], outW = [0.18, 0.6]) {
    const d = u - i; return { s: Math.exp(lam * d), a: outCubic(prog(d, inW[0], inW[1])) * (1 - inOutCubic(prog(d, outW[0], outW[1]))), d };
  }


  // ---- one clean forward push between stacked items: the old item rushes toward the camera and fades fast, the next one arrives
  // from depth (smaller), so two items are never both half-visible at the same size. X[i] = time of the change from item i to i+1.
  function pushItem(t, X, i, o = {}) {
    const dOut = o.dOut ?? 0.5, dIn = o.dIn ?? 0.6, pre = o.pre ?? 0.35, inS = o.inS ?? 0.72, outS = o.outS ?? 1.9; let s = 1, a = 1;
    if (i > 0) { const p = clamp01((t - (X[i - 1] - 0.05)) / dIn); s *= lerp(inS, 1, outCubic(p)); a *= outCubic(prog(p, 0, 0.55)); }
    if (i < X.length) { const p = clamp01((t - (X[i] - pre)) / dOut); s *= lerp(1, outS, Math.pow(p, 1.7)); a *= 1 - prog(p, 0.15, 0.75); }
    return { s, a };
  }
  const creep = (t, hc) => 1 + 0.012 * Math.max(-4, Math.min(6, t - hc));   // always drifting forward a little while held
  function pushXf(t, X, i, hc, o) { const f = pushItem(t, X, i, o); return { s: f.s * creep(t, hc), a: f.a }; }
  function pushWrap(c, t, X, i, hc, fn, o = {}) {
    const f = pushXf(t, X, i, hc, o); if (f.a <= 0.003) return; const cx = o.cx ?? 960, cy = o.cy ?? 540;
    c.save(); c.translate(cx, cy); c.scale(f.s, f.s); c.translate(-cx, -cy); c.globalAlpha *= f.a; fn(f); c.restore();
  }

  // ---- assets: prefer demo/video2/assets/<kind>/, fall back to the first-pass captures (junction assets/_v1 -> demo/video/assets) ----
  const BASES = { app: ['../assets/app/', '../assets/_v1/app/', '../../video/assets/app/'], aws: ['../assets/_v1/aws/', '../../video/assets/aws/', '../assets/aws/'] };
  const ASSET = (name, kind = 'app') => new Promise((res, rej) => {
    const list = BASES[kind]; let i = 0; const tryNext = () => { if (i >= list.length) return rej(new Error('asset not found: ' + name));
      const im = new Image(), src = list[i++] + name; im.onload = () => { im.srcUrl = src; im.fresh = i === 1; console.log('ASSET', name, i === 1 ? '(fresh)' : '(fallback)'); res(im); }; im.onerror = tryNext; im.src = src; }; tryNext();
  });
  const loadAll = async map => { const out = {}; await Promise.all(Object.entries(map).map(async ([k, v]) => { out[k] = await ASSET(v[0], v[1] || 'app'); })); return out; };
  // draw a sub-rectangle (source px) of an image into a rounded rect
  function crop(c, im, sx, sy, sw, sh, dx, dy, dw, dh, r = 0) { c.save(); if (r) { rr(c, dx, dy, dw, dh, r); c.clip(); } c.drawImage(im, sx, sy, sw, sh, dx, dy, dw, dh); c.restore(); }
  // a panel with shadow, image crop inside it
  function panel(c, im, sx, sy, sw, sh, dx, dy, dw, dh, r = 22, shadow = true) {
    c.save(); if (shadow) { setShadow(c, 60, 24, 'rgba(27,31,75,0.28)'); } rr(c, dx, dy, dw, dh, r); c.fillStyle = '#fff'; c.fill(); noShadow(c); c.restore();
    crop(c, im, sx, sy, sw, sh, dx, dy, dw, dh, r); c.save(); rr(c, dx, dy, dw, dh, r); c.strokeStyle = 'rgba(27,31,75,0.14)'; c.lineWidth = 2; c.stroke(); c.restore();
  }

  // ---- page boot ----
  // cfg: id, D (storyboard seconds), voSecs (fallback VO length), bg, next (next shot bg), assets {key:[file,kind]}, draw(c, lt, A), out(lt, A) -> shape|null, events: [{name,t}] (absolute seconds)
  // shape: {x,y,w,h,rad,fill,content(c,r,a)}  (rect in frame px, unsquashed)
  function boot(cfg) {
    const cv = document.getElementById('c'); cv.width = W * SCALE; cv.height = H * SCALE; const ctx = cv.getContext('2d'); let A = null;
    const setTotal = vo => { window.TOTAL = Math.max(cfg.D, (cfg.v0 ?? V0) + vo + 1.0); window.TR0 = window.TOTAL - TRD; };
    setTotal(cfg.voSecs); const api = { };
    function render(t) {
      const TOT = window.TOTAL, TR0 = window.TR0, lt = Math.max(0, Math.min(TOT, t)); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; ctx.filter = 'none';
      ctx.fillStyle = cfg.bg; ctx.fillRect(0, 0, cv.width, cv.height); ctx.setTransform(SCALE, 0, 0, SCALE, 0, 0);
      const s0 = lerp(0.93, 1, outCubic(prog(lt, 0, 0.7))), ga = outCubic(prog(lt, 0, 0.45));
      ctx.save(); ctx.translate(W / 2, H / 2); ctx.scale(s0, s0); ctx.translate(-W / 2, -H / 2); ctx.globalAlpha = ga;
      cfg.draw(ctx, lt, A);
      const sh = cfg.out ? cfg.out(lt, A) : null;
      if (sh) {
        const sq = sine(prog(lt, TR0, TR0 + ANT)), e = inOutCubic(prog(lt, TR0 + ANT, TOT)), cx = sh.x + sh.w / 2, cy = sh.y + sh.h / 2;
        const sy = 1 - 0.08 * sq, sx = 1 + 0.03 * sq, w0 = sh.w * sx, h0 = sh.h * sy;
        const x0 = cx - w0 / 2, y0 = cy - h0 / 2, rect = [lerp(x0, -60, e), lerp(y0, -60, e), lerp(w0, W + 120, e), lerp(h0, H + 120, e)], rad = lerp(sh.rad * sy, 0, e);
        ctx.save(); if (e < 0.6) setShadow(ctx, 40, 14, 'rgba(0,0,0,0.20)'); rr(ctx, ...rect, rad); ctx.fillStyle = mix(sh.fill, cfg.next, prog(e, ...(sh.mixR || [0, 0.55]))); ctx.fill(); noShadow(ctx); if (sh.stroke) { ctx.save(); ctx.globalAlpha *= 1 - e; ctx.strokeStyle = sh.stroke; ctx.lineWidth = sh.sw || 3; ctx.stroke(); ctx.restore(); }
        ctx.clip(); const ca = 1 - prog(e, 0, 0.3); if (ca > 0.01 && sh.content) { ctx.globalAlpha *= ca; sh.content(ctx, { x: rect[0], y: rect[1], w: rect[2], h: rect[3], e }, ca); } ctx.restore();
      }
      ctx.restore();
    }
    window.renderAt = t => render(t);
    window.EVENTS = [];
    const buildEvents = () => { const ev = [{ name: 'vo.' + cfg.id, t: cfg.v0 ?? V0 }, ...(cfg.events || []), { name: 'morph.' + cfg.id, t: window.TR0 + ANT }]; window.EVENTS = ev.sort((a, b) => a.t - b.t).map(e => ({ name: e.name, t: +e.t.toFixed(3) })); };
    buildEvents();
    window.ready = (async () => {
      try { const tj = await (await fetch('../vo/timings.json', { cache: 'no-store' })).json(), row = (Array.isArray(tj) ? tj : Object.values(tj)).find(r => r.id === cfg.id); if (row) setTotal(row.seconds ?? row.duration_s ?? row.duration); } catch (e) { console.log('timings.json not read, using fallback'); }
      buildEvents(); A = await loadAll(cfg.assets || {}); if (document.fonts && document.fonts.ready) await document.fonts.ready.catch(() => {});
      if (q.has('t')) render(parseFloat(q.get('t'))); else (function tick(n) { render((n / 1000) % window.TOTAL); requestAnimationFrame(tick); })(0);
      return true;
    })();
    return api;
  }
  window.CB = { W, H, SCALE, clamp01, lerp, prog, outCubic, inOutCubic, sine, outQuint, COL, FONT, MONO, V0, TRD, ANT, mix, setShadow, noShadow, rr, setBlur, text, measure, words, hbox, count, fmt, stairs, look, pushItem, pushXf, pushWrap, ASSET, loadAll, crop, panel, boot };
})();
