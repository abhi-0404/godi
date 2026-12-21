// Shared helpers for the Godi video v2 motion-graphics pages (shots 2-6, and reusable by others).
// Page contract (saas-animation skill): canvas #c 1920x1080, window.renderAt(t), window.TOTAL, window.ready,
// window.EVENTS [{name,t}], ?t= for a still, ?scale= for supersampling.
// Each page calls GodiPage.run({...}). Transitions: the page ENDS with a shape morph that floods the next
// shot's background colour; it STARTS on its own background, content easing in 93% -> 100%.
(function (g) {
  const W = 1920, H = 1080, q = new URLSearchParams(location.search), SCALE = parseFloat(q.get('scale') || '1');
  const C = { night: '#1B1F4B', night2: '#2B3170', night3: '#3A4190', cream: '#FFF8EF', saffron: '#F28C28', saffronL: '#FFE9CF', gold: '#FFD27A',
    red: '#C8372D', redD: '#A52621', ink: '#1D2140', muted: '#5A6086', paper: '#FFFFFF', line: '#E6DFD3', green: '#167A43', blue: '#2F6FD0' };

  // ---------- math ----------
  const clamp01 = v => Math.max(0, Math.min(1, v)), lerp = (a, b, k) => a + (b - a) * k, prog = (t, a, b) => clamp01((t - a) / (b - a));
  const outCubic = k => 1 - Math.pow(1 - clamp01(k), 3), inCubic = k => Math.pow(clamp01(k), 3), outExpo = k => (k = clamp01(k)) >= 1 ? 1 : 1 - Math.pow(2, -10 * k);
  const inOutCubic = k => { k = clamp01(k); return k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2; };
  const sine = k => 0.5 - 0.5 * Math.cos(Math.PI * clamp01(k));
  const hex = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
  const mixc = (a, b, k) => { const x = hex(a), y = hex(b); return 'rgb(' + x.map((v, i) => Math.round(lerp(v, y[i], clamp01(k)))).join(',') + ')'; };

  // ---------- fonts: system fonts only (Segoe UI for Latin, Nirmala UI for Devanagari), loaded through local() ----------
  const st = document.createElement('style');
  st.textContent = `@font-face{font-family:Head;font-weight:400;src:local("Segoe UI")}
@font-face{font-family:Head;font-weight:600;src:local("Segoe UI Semibold"),local("Segoe UI")}
@font-face{font-family:Head;font-weight:700;src:local("Segoe UI Bold"),local("Segoe UI")}
@font-face{font-family:Head;font-weight:800;src:local("Segoe UI Black"),local("Segoe UI Bold")}
@font-face{font-family:Dev;font-weight:400 600;src:local("Nirmala UI")}
@font-face{font-family:Dev;font-weight:700 900;src:local("Nirmala UI Bold"),local("Nirmala UI")}
html,body{margin:0;background:#000;height:100%} body{display:flex;align-items:center;justify-content:center} canvas{width:min(100vw,calc(100vh*16/9));aspect-ratio:16/9;display:block}`;
  document.head.appendChild(st);
  const FONT = (w, s) => `${w} ${s}px Head, Dev, "Nirmala UI", "Segoe UI", sans-serif`;
  const loadFonts = () => Promise.all([document.fonts.load('400 20px Head'), document.fonts.load('600 20px Head'), document.fonts.load('700 20px Head'), document.fonts.load('800 20px Head'),
    document.fonts.load('400 20px Dev', 'गोदी'), document.fonts.load('700 20px Dev', 'गोदी')].map(p => p.catch(() => {})));

  // ---------- assets: fresh captures in assets/app, else the copies of the first capture in assets/app_fallback ----------
  const IMG = {}, MAN = { fresh: {}, old: {} };
  const loadImg = src => new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = () => rej(new Error('missing ' + src)); i.src = src; });
  const jget = u => fetch(u).then(r => r.ok ? r.json() : null).catch(() => null);
  async function loadAssets(names) {
    const [mf, mo] = await Promise.all([jget('../assets/app/manifest.json'), jget('../assets/app_fallback/manifest.json')]);
    [[mf, MAN.fresh], [mo, MAN.old]].forEach(([m, dst]) => (m && m.screenshots || []).forEach(s => dst[s.file.replace(/\.png$/, '')] = s));
    await Promise.all(names.map(async n => { try { IMG[n] = await loadImg('../assets/app/' + n + '.png'); IMG[n].fresh = true; } catch { IMG[n] = await loadImg('../assets/app_fallback/' + n + '.png'); } }));
  }
  const ASSET = n => { if (!IMG[n]) throw new Error('asset not loaded: ' + n); return IMG[n]; };
  const HL = (file, name) => {   // box in CSS px. Fresh manifest: boxes in PNG px (2x); old manifest: highlights in CSS px
    const fr = MAN.fresh[file]; if (fr && (!IMG[file] || IMG[file].fresh)) { const b = (fr.boxes || fr.highlights || []).find(x => x.name === name); if (b) return [b.x / 2, b.y / 2, b.w / 2, b.h / 2]; }
    const o = MAN.old[file], h = o && (o.highlights || []).find(x => x.name === name); if (h) return [h.x, h.y, h.w, h.h]; throw new Error('no box ' + file + ':' + name); };

  // ---------- drawing helpers ----------
  const rr = (c, x, y, w, h, r) => { c.beginPath(); c.roundRect(x, y, w, h, Math.max(0, Math.min(r, w / 2, h / 2))); };
  function words(c, str, u, t0, o = {}) {   // word by word: blur to sharp with a small rise; optional exit (o.out) the same way
    const size = o.size || 72, wt = o.weight || 700, stg = o.stagger ?? 0.08, dur = o.dur || 0.5, al = o.align || 'center', x = o.x ?? W / 2, y = o.y ?? H / 2, tOut = o.out ?? 1e9, od = o.outDur || 0.45;
    c.save(); const ga = c.globalAlpha; c.font = FONT(wt, size); c.letterSpacing = (-0.02 * size) + 'px'; c.textBaseline = 'alphabetic';
    const ws = str.split(' '), sp = c.measureText(' ').width, wd = ws.map(w => c.measureText(w).width), tot = wd.reduce((a, b) => a + b, 0) + sp * (ws.length - 1);
    let px = al === 'center' ? x - tot / 2 : al === 'left' ? x : x - tot;
    ws.forEach((w, i) => {
      const p = outCubic(prog(u, t0 + i * stg, t0 + i * stg + dur)), qq = sine(prog(u, tOut + i * stg * 0.6, tOut + i * stg * 0.6 + od)), a = p * (1 - qq);
      if (a > 0.004) { const bl = (1 - p) * 12 + qq * 12, dy = (1 - p) * size * 0.26 - qq * size * 0.2; c.globalAlpha = ga * (o.alpha ?? 1) * a; c.filter = bl > 0.4 ? `blur(${(bl * SCALE).toFixed(1)}px)` : 'none';
        if (o.grad) { const gr = c.createLinearGradient(0, y - size * 0.75, 0, y + size * 0.2); gr.addColorStop(0, o.grad[0]); gr.addColorStop(0.5, o.grad[0]); gr.addColorStop(1, o.grad[1]); c.fillStyle = gr; } else c.fillStyle = o.col || C.ink;
        c.fillText(w, px, y + dy); }
      px += wd[i] + sp; });
    c.restore(); return tot;
  }
  const textW = (c, str, wt, size, ls = -0.02) => { c.save(); c.font = FONT(wt, size); c.letterSpacing = (ls * size) + 'px'; const w = c.measureText(str).width; c.restore(); return w; };
  function fade(c, a, fn) { if (a <= 0.003) return; c.save(); c.globalAlpha *= a; fn(); c.restore(); }
  function tag(c, a = 1, col = C.muted) { fade(c, a, () => { c.font = FONT(400, 22); c.letterSpacing = '0px'; c.fillStyle = col; c.textAlign = 'right'; c.fillText('Fictional demo data', W - 64, H - 44); }); }

  // ---------- 3D helpers (gl3d.js) ----------
  const TS = 2;
  function panel(S3, w, h, pad, draw, ts = TS) {   // 2D-canvas texture on a panel; draw(g, ...args) in css units; redraw(args) skips identical args
    const c = document.createElement('canvas'); c.width = Math.round((w + pad * 2) * ts * SCALE); c.height = Math.round((h + pad * 2) * ts * SCALE); const p = { c, w: w + pad * 2, h: h + pad * 2, pad, tex: null, key: null };
    p.redraw = (...a) => { const key = JSON.stringify(a); if (key === p.key && p.tex) return p; p.key = key; const g2 = c.getContext('2d'); g2.setTransform(1, 0, 0, 1, 0, 0); g2.clearRect(0, 0, c.width, c.height);
      const k = ts * SCALE; g2.setTransform(k, 0, 0, k, pad * k, pad * k); draw(g2, ...a); if (p.tex) p.tex.update(); else p.tex = S3.texture(c); return p; };
    return p;
  }
  function panelPoint(pn, cx, cy) {   // css point inside a panel (origin at its content top-left, pad excluded) -> world point (matches gl3d model matrix: Rz, then Rx, then Ry, then translate)
    const s = pn.scale ?? 1, [rx, ry, rz] = pn.rot || [0, 0, 0];
    let x = (cx + pn.pad - pn.w / 2) * s, y = (pn.h / 2 - (cy + pn.pad)) * s, z = 0, t;
    t = x * Math.cos(rz) - y * Math.sin(rz); y = x * Math.sin(rz) + y * Math.cos(rz); x = t;
    t = y * Math.cos(rx) - z * Math.sin(rx); z = y * Math.sin(rx) + z * Math.cos(rx); y = t;
    t = x * Math.cos(ry) + z * Math.sin(ry); z = -x * Math.sin(ry) + z * Math.cos(ry); x = t;
    return [pn.pos[0] + x, pn.pos[1] + y, pn.pos[2] + z];
  }
  // renders sub-frames of a 3D scene (pre: 2D drawn behind, scene(ts) -> panels, cam(ts)) averaged for motion blur, onto the layer context
  function render3D(S3, layer, u, maxT, { pre, scene, cam, SUB = 4, shutter = 0.5 / 24 }) {
    const mkc = () => { const c = document.createElement('canvas'); c.width = W * SCALE; c.height = H * SCALE; return c; };
    render3D.TMP = render3D.TMP || mkc(); render3D.ACC = render3D.ACC || mkc(); const T = render3D.TMP.getContext('2d'), A = render3D.ACC.getContext('2d');
    A.setTransform(1, 0, 0, 1, 0, 0); A.globalAlpha = 1; A.globalCompositeOperation = 'source-over'; A.clearRect(0, 0, W * SCALE, H * SCALE);
    for (let i = 0; i < SUB; i++) { const ts = Math.max(0, Math.min(maxT, u + (SUB > 1 ? (i / (SUB - 1) - 0.5) : 0) * shutter));
      T.setTransform(1, 0, 0, 1, 0, 0); T.globalAlpha = 1; T.clearRect(0, 0, W * SCALE, H * SCALE); T.setTransform(SCALE, 0, 0, SCALE, 0, 0); if (pre) pre(T, ts);
      T.setTransform(1, 0, 0, 1, 0, 0); const cm = cam(ts); T.drawImage(S3.render(scene(ts, cm), cm), 0, 0);
      A.globalAlpha = 1 / (i + 1); A.drawImage(render3D.TMP, 0, 0); }
    layer.save(); layer.setTransform(1, 0, 0, 1, 0, 0); layer.globalAlpha = 1; layer.drawImage(render3D.ACC, 0, 0); layer.restore();
  }

  // ---------- phone frame (vector) ----------
  function phoneBody(g, w, h, shadowCol = 'rgba(15,20,60,0.40)') {   // w x h is the screen; the bezel adds 14 px each side
    const b = 14; g.save(); g.shadowColor = shadowCol; g.shadowBlur = 60 * TS * SCALE; g.shadowOffsetY = 28 * TS * SCALE;
    rr(g, -b, -b, w + b * 2, h + b * 2, 58); g.fillStyle = '#0B0D22'; g.fill(); g.restore();
    rr(g, -b, -b, w + b * 2, h + b * 2, 58); g.lineWidth = 2.2; g.strokeStyle = 'rgba(190,200,255,0.28)'; g.stroke();
    rr(g, -2, -2, w + 4, h + 4, 46); g.fillStyle = '#000'; g.fill();
    g.beginPath(); g.arc(w / 2, -b / 2 + 0.5, 3.2, 0, Math.PI * 2); g.fillStyle = '#1A1E4A'; g.fill();   // camera dot in the bezel
  }
  function cursor(g, x, y, press = 0) {   // arrow cursor, tip at (x,y)
    g.save(); g.translate(x, y); const s = 1.7 - 0.12 * press; g.scale(s, s); g.beginPath(); g.moveTo(0, 0); g.lineTo(0, 17); g.lineTo(4.2, 13.2); g.lineTo(7, 19.6); g.lineTo(9.6, 18.4); g.lineTo(6.8, 12.2); g.lineTo(12, 12); g.closePath();
    g.shadowColor = 'rgba(0,0,0,0.35)'; g.shadowBlur = 6; g.shadowOffsetY = 2; g.fillStyle = C.night; g.fill(); g.shadowColor = 'transparent'; g.lineWidth = 1.6; g.strokeStyle = '#fff'; g.stroke(); g.restore();
  }
  function ripple(g, x, y, k, col = C.saffron) { if (k <= 0 || k >= 1) return; const e = outCubic(k); g.save(); g.globalAlpha = (1 - k) * 0.7; g.lineWidth = 3.5 * (1 - k) + 1; g.strokeStyle = col; g.beginPath(); g.arc(x, y, 8 + 34 * e, 0, Math.PI * 2); g.stroke();
    g.globalAlpha = (1 - k) * 0.25; g.fillStyle = col; g.beginPath(); g.arc(x, y, 8 + 18 * e, 0, Math.PI * 2); g.fill(); g.restore(); }

  // ---------- transition morph ----------
  // o: {kind:'circle', cx, cy, r, sy (optional vertical stretch, eases to 1), col} or {kind:'rect', x, y, w, h, r, col}, in final screen coordinates.
  // squash ~8% (anticipation), then grow to fill the frame flooded with the next shot's colour.
  function morphGeom(u, TOTAL, TR, o, nextBg) {
    const e = prog(u, TOTAL - TR, TOTAL); if (e <= 0) return null;
    const sq = 1 - 0.08 * sine(prog(e, 0, 0.2)), gr = inOutCubic(prog(e, 0.2, 1)), col = mixc(o.col, nextBg, prog(gr, 0, 0.5));
    if (o.kind === 'circle') { const R = Math.hypot(W, H) / 2 + 12; return { e, gr, col, kind: 'circle', cx: lerp(o.cx, W / 2, gr), cy: lerp(o.cy, H / 2, gr), r: lerp(o.r * sq, R, gr), sy: lerp(o.sy || 1, 1, clamp01(gr * 3)) }; }
    const cx = o.x + o.w / 2, cy = o.y + o.h / 2, w0 = o.w * sq, h0 = o.h * sq, x0 = cx - w0 / 2, y0 = cy - h0 / 2, X1 = -40, Y1 = -40, X2 = W + 40, Y2 = H + 40;
    const x = lerp(x0, X1, gr), y = lerp(y0, Y1, gr), w = lerp(x0 + w0, X2, gr) - x, h = lerp(y0 + h0, Y2, gr) - y;
    return { e, gr, col, kind: 'rect', x, y, w, h, r: lerp(o.r * sq, 0, gr) };
  }
  function drawMorph(c, m) { if (!m) return; c.save(); c.fillStyle = m.col; if (m.kind === 'circle') { c.beginPath(); c.ellipse(m.cx, m.cy, m.r, m.r * (m.sy || 1), 0, 0, Math.PI * 2); } else rr(c, m.x, m.y, m.w, m.h, m.r); c.fill(); c.restore(); }

  // ---------- page runner ----------
  // cfg: {base, tr, bg, nextBg, vo:{ids, t0, gap}, beats(VS, TOTAL) -> B, draw(c, u, B, VS, TOTAL, inTr), out(u, B, VS, TOTAL) -> shape, events(B, VS, TOTAL) -> [{name,t}], assets:[names], init()}
  function run(cfg) {
    const cv = document.getElementById('c'); cv.width = W * SCALE; cv.height = H * SCALE; const ctx = cv.getContext('2d');
    const LAY = document.createElement('canvas'); LAY.width = cv.width; LAY.height = cv.height; const lc = LAY.getContext('2d');
    const TR = cfg.tr || 1.0; let VS = {}, B = {}, TOTAL = cfg.base;
    window.TOTAL = TOTAL; window.EVENTS = [];
    function setup(timings) {
      const dur = {}; (timings || []).forEach(t => dur[t.id] = t.seconds); let t = cfg.vo ? cfg.vo.t0 : 0; VS = {};
      (cfg.vo ? cfg.vo.ids : []).forEach(id => { const d = dur[id] ?? cfg.vo.fallback[id]; VS[id] = { start: t, dur: d, end: t + d }; t += d + cfg.vo.gap; });
      const last = cfg.vo ? Math.max(...cfg.vo.ids.map(id => VS[id].end)) : 0; TOTAL = Math.max(cfg.base, last + 1.0); window.TOTAL = TOTAL; B = cfg.beats ? cfg.beats(VS, TOTAL) : {};
      window.EVENTS = [...(cfg.vo ? cfg.vo.ids.map(id => ({ name: 'vo.' + id, t: +VS[id].start.toFixed(3) })) : []), ...(cfg.events ? cfg.events(B, VS, TOTAL).map(e => ({ name: e.name, t: +e.t.toFixed(3) })) : []), { name: 'sfx.whoosh', t: +(TOTAL - TR).toFixed(3) }].sort((a, b) => a.t - b.t);
    }
    function render(t) {
      const u = Math.max(0, Math.min(TOTAL, t)), inTr = u > TOTAL - TR;
      ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; ctx.fillStyle = cfg.bg; ctx.fillRect(0, 0, cv.width, cv.height);
      lc.setTransform(1, 0, 0, 1, 0, 0); lc.globalAlpha = 1; lc.clearRect(0, 0, cv.width, cv.height); lc.setTransform(SCALE, 0, 0, SCALE, 0, 0); lc.filter = 'none';
      cfg.draw(lc, u, B, VS, TOTAL, inTr);
      const k = lerp(0.93, 1, outCubic(prog(u, 0, 0.9))), a = outCubic(prog(u, 0, 0.5));
      ctx.save(); ctx.globalAlpha = a; ctx.translate(cv.width / 2, cv.height / 2); ctx.scale(k, k); ctx.drawImage(LAY, -cv.width / 2, -cv.height / 2); ctx.restore();
      if (inTr && cfg.out) { ctx.save(); ctx.setTransform(SCALE, 0, 0, SCALE, 0, 0); drawMorph(ctx, morphGeom(u, TOTAL, TR, cfg.out(u, B, VS, TOTAL), cfg.nextBg)); ctx.restore(); }
    }
    window.renderAt = t => { render(t); };
    window.ready = Promise.all([loadFonts(), cfg.assets ? loadAssets(cfg.assets) : Promise.resolve(), jget('../vo/timings.json')]).then(async ([, , tm]) => {
      setup(tm); if (cfg.init) await cfg.init(); if (q.has('t')) render(parseFloat(q.get('t'))); else (function tick(n) { render((n / 1000) % TOTAL); requestAnimationFrame(tick); })(0); return true; });
  }

  g.GodiPage = { run, W, H, SCALE, C, clamp01, lerp, prog, outCubic, inCubic, outExpo, inOutCubic, sine, mixc, FONT, rr, words, textW, fade, tag, panel, panelPoint, render3D, phoneBody, cursor, ripple, ASSET, HL, morphGeom, drawMorph, TS };
})(window);
