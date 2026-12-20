// Renders "live from AWS" evidence cards from real data pulled with the AWS CLI (data/*.json).
// Run from demo/video: node assets/aws/make_cards.mjs
import { chromium } from "playwright";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const rd = (f) => JSON.parse(fs.readFileSync(path.join(here, "data", f), "utf8"));
const ist = (s) =>
  new Date(s * 1000).toLocaleTimeString("en-GB", { timeZone: "Asia/Kolkata", hour12: false }) + " IST";

const schedule = rd("schedule.json");
const execs = rd("sfn_execs.json");
const hist = rd("sfn_history.json");
const xray = rd("xray_graph.json");
const ddb = rd("ddb_b03.json");
const logs = rd("log_lines.json");
const stack = rd("stack_resources.json");

const esc = (s) => String(s).replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" })[c]);
const SUB = "Live in our AWS account (id hidden) | ap-south-1 (Mumbai) | read with the AWS CLI, 20 Dec 2026";

const css = `
@import url('https://fonts.googleapis.com/css2?family=Inter+Tight:wght@500;600;700&family=JetBrains+Mono:wght@400;600&display=swap');
*{box-sizing:border-box;margin:0}
body{width:1600px;height:900px;background:#FFF8EF;font-family:'Inter Tight',sans-serif;color:#1D2140;padding:56px 64px}
.top{display:flex;align-items:center;gap:18px}
.svc{display:inline-flex;align-items:center;justify-content:center;width:56px;height:56px;border-radius:14px;color:#fff;font-weight:700;font-size:22px}
h1{font-size:44px;font-weight:700;letter-spacing:-.02em}
.sub{margin-top:10px;color:#5A6086;font-size:20px}
.card{margin-top:36px;background:#fff;border:1px solid #E6DFD3;border-radius:20px;padding:36px 40px;box-shadow:0 18px 40px -24px rgba(27,31,75,.25)}
.mono{font-family:'JetBrains Mono',monospace}
.pill{display:inline-block;padding:6px 16px;border-radius:999px;font-weight:600;font-size:20px}
.ok{background:#E3F3EA;color:#167A43}.red{background:#FBE5E3;color:#C8372D}
table{width:100%;border-collapse:collapse;font-size:22px}
th{text-align:left;color:#5A6086;font-weight:600;font-size:18px;padding:12px 14px;border-bottom:1px solid #E6DFD3}
td{padding:14px;border-bottom:1px solid #F1ECE3}
.k{color:#2B3170;font-weight:600}.s{color:#B85D06}
`;

function page(color, abbr, title, body) {
  return `<!doctype html><html><head><meta charset="utf-8"><style>${css}</style></head><body>
  <div class="top"><span class="svc" style="background:${color}">${abbr}</span><h1>${esc(title)}</h1></div>
  <div class="sub">${SUB}</div>${body}</body></html>`;
}

const cards = {};

cards.scheduler = page("#E7157B", "EB", "Amazon EventBridge Scheduler", `
<div class="card" style="display:grid;grid-template-columns:1fr 1fr;gap:28px 48px;font-size:26px">
  <div><div class="sub" style="margin:0 0 8px">Schedule</div><div class="mono" style="font-size:28px">${esc(schedule.Name)}</div></div>
  <div><div class="sub" style="margin:0 0 8px">State</div><span class="pill ok">${esc(schedule.State)}</span></div>
  <div><div class="sub" style="margin:0 0 8px">Expression</div><div class="mono" style="font-size:40px;font-weight:600">${esc(schedule.ScheduleExpression)}</div></div>
  <div><div class="sub" style="margin:0 0 8px">Time zone</div><div style="font-size:40px;font-weight:600">${esc(schedule.Timezone)}</div></div>
  <div style="grid-column:1/3;color:#5A6086;font-size:24px">Every evening at 18:00 India time it starts the sweep Lambda: tonight's forecast against every newborn.</div>
</div>`);

{
  const e = execs[0];
  const t0 = hist[0][0];
  const rows = hist
    .filter((h) => ["ExecutionStarted", "TaskStateEntered", "TaskSubmitted", "TaskSucceeded", "ExecutionSucceeded"].includes(h[1]))
    .map((h) => `<tr><td class="mono">${ist(h[0])}</td><td>${esc(h[1])}</td><td class="mono" style="color:#5A6086">+${(h[0] - t0).toFixed(1)} s</td></tr>`)
    .join("");
  const node = (x, y, w, label, sub, fill, stroke) =>
    `<g><rect x="${x}" y="${y}" width="${w}" height="74" rx="14" fill="${fill}" stroke="${stroke}" stroke-width="3"/>
     <text x="${x + w / 2}" y="${y + 33}" text-anchor="middle" font-size="22" font-weight="700" fill="#1D2140">${label}</text>
     <text x="${x + w / 2}" y="${y + 58}" text-anchor="middle" font-size="16" fill="#5A6086">${sub}</text></g>`;
  const G = "#E3F3EA", GS = "#167A43", N = "#F7F5F0", NS = "#C9C2B6";
  cards.stepfunctions = page("#CD2264", "SF", "AWS Step Functions: RED escalation", `
<div style="display:grid;grid-template-columns:640px 1fr;gap:28px">
  <div class="card" style="padding:24px">
    <svg width="590" height="560" viewBox="0 0 590 560" font-family="Inter Tight">
      <defs><marker id="a" markerWidth="10" markerHeight="10" refX="8" refY="5" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#5A6086"/></marker></defs>
      <circle cx="160" cy="30" r="14" fill="#167A43"/><text x="185" y="36" font-size="18" fill="#5A6086">Start</text>
      <line x1="160" y1="44" x2="160" y2="100" stroke="#167A43" stroke-width="3" marker-end="url(#a)"/>
      ${node(30, 104, 260, "NotifyAsha", "Lambda, waitForTaskToken", G, GS)}
      <line x1="160" y1="178" x2="160" y2="300" stroke="#167A43" stroke-width="3" marker-end="url(#a)"/>
      <text x="172" y="245" font-size="16" fill="#167A43">ASHA visited</text>
      ${node(30, 304, 260, "Resolved", "Succeed", G, GS)}
      <path d="M290 141 H420 V300" fill="none" stroke="${NS}" stroke-width="3" stroke-dasharray="7 6" marker-end="url(#a)"/>
      <text x="330" y="128" font-size="16" fill="#5A6086">no reply in time</text>
      ${node(310, 304, 230, "NotifyAnm", "Lambda", N, NS)}
      <line x1="425" y1="378" x2="425" y2="440" stroke="${NS}" stroke-width="3" stroke-dasharray="7 6" marker-end="url(#a)"/>
      ${node(310, 444, 230, "EscalatedToAnm", "Succeed", N, NS)}
    </svg>
  </div>
  <div class="card">
    <div class="sub" style="margin:0 0 8px">Execution</div>
    <div class="mono" style="font-size:26px;font-weight:600">${esc(e[0])}</div>
    <div style="margin:14px 0 22px"><span class="pill ok">${esc(e[1])}</span>
      <span style="margin-left:14px;color:#5A6086;font-size:22px">${(e[3] - e[2]).toFixed(1)} s, from RED check-in to ASHA visit</span></div>
    <table><tr><th>Time</th><th>Event</th><th>Elapsed</th></tr>${rows}</table>
  </div>
</div>`);
}

{
  const svcs = xray.Services;
  const by = (id) => svcs.find((s) => s.ReferenceId === id);
  const stat = (s) => {
    const ss = s.SummaryStatistics || {};
    const n = ss.TotalCount || 0;
    return { n, ms: n ? Math.round((ss.TotalResponseTime / n) * 1000) : 0 };
  };
  const api = svcs.find((s) => s.Type === "AWS::Lambda" && s.Name.includes("Api"));
  const sfn = svcs.find((s) => s.Type === "AWS::StepFunctions::StateMachine");
  const asha = svcs.find((s) => s.Type === "AWS::Lambda" && s.Name.includes("NotifyAsha"));
  const a = stat(api), f = stat(sfn), h = stat(asha);
  const circ = (cx, cy, label, sub, n, c = "#167A43") => `<g><circle cx="${cx}" cy="${cy}" r="62" fill="#fff" stroke="${c}" stroke-width="8" ${c === "#167A43" ? "" : 'stroke-dasharray="10 8"'}/>
    <text x="${cx}" y="${cy + 8}" text-anchor="middle" font-size="22" font-weight="700" fill="#1D2140">${n}</text>
    <text x="${cx}" y="${cy + 100}" text-anchor="middle" font-size="22" font-weight="600" fill="#1D2140">${label}</text>
    <text x="${cx}" y="${cy + 128}" text-anchor="middle" font-size="18" fill="#5A6086">${sub}</text></g>`;
  const arrow = (x1, x2, y) => `<line x1="${x1}" y1="${y}" x2="${x2}" y2="${y}" stroke="#5A6086" stroke-width="3" marker-end="url(#b)"/>`;
  cards.xray = page("#8C4FFF", "XR", "AWS X-Ray: service map, last 5 hours", `
<div class="card" style="padding:28px">
  <svg width="1450" height="560" viewBox="0 0 1450 560" font-family="Inter Tight">
    <defs><marker id="b" markerWidth="10" markerHeight="10" refX="8" refY="5" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#5A6086"/></marker></defs>
    <text x="40" y="40" font-size="20" fill="#5A6086">Green ring = traced by X-Ray, no errors or faults. Dashed = downstream call.</text>
    ${circ(180, 170, "Clients", "app and Telegram", "", "#C9C2B6")}
    ${arrow(250, 500, 170)}
    ${circ(580, 170, "API Lambda", `avg ${a.ms} ms`, a.n)}
    ${circ(180, 400, "Step Functions", "escalation", f.n)}
    ${arrow(250, 500, 400)}
    ${circ(580, 400, "NotifyAsha Lambda", `avg ${h.ms} ms`, h.n)}
    ${arrow(650, 900, 400)}
    ${circ(980, 400, "Telegram", "ASHA's phone", "", "#C9C2B6")}
    ${arrow(650, 900, 170)}
    ${circ(980, 170, "DynamoDB, Polly, S3", "called from the Lambda", "", "#C9C2B6")}
    <text x="1120" y="290" font-size="20" fill="#5A6086">Numbers inside = traced calls</text>
  </svg>
</div>`);
}

{
  const v = (it, k) => (it[k] ? String(Object.values(it[k])[0]) : "");
  const rows = ddb.Items.slice(0, 5)
    .map((it) => {
      const st = v(it, "status");
      return `<tr><td class="mono">${esc(v(it, "PK"))}</td><td class="mono">${esc(v(it, "SK"))}</td>
      <td>${st ? `<span class="pill ${st === "RED" ? "red" : "ok"}">${esc(st)}</span>` : ""}</td><td>${esc(v(it, "coaching_source"))}</td></tr>`;
    })
    .join("");
  cards.dynamodb = page("#2E27AD", "DB", "Amazon DynamoDB: single-table design", `
<div class="card"><div class="sub" style="margin:0 0 18px">Table GodiTable | query PK = BABY#B03</div>
<table><tr><th>PK</th><th>SK</th><th>status</th><th>coaching_source</th></tr>${rows}</table></div>`);
}

{
  const line = logs.find((x) => x.includes("checkin")) || logs[0];
  let o;
  try { o = JSON.parse(line); o.message = JSON.parse(o.message); } catch { o = { raw: line }; }
  const pretty = esc(JSON.stringify(o, null, 2))
    .replace(/&quot;|"/g, '"')
    .replace(/"([a-z_A-Z]+)":/g, '<span class="k">"$1"</span>:')
    .replace(/: "([^"]*)"/g, ': <span class="s">"$1"</span>');
  cards.cloudwatch = page("#E7157B", "CW", "Amazon CloudWatch Logs: structured JSON", `
<div class="card" style="font-size:22px;line-height:1.55"><div class="sub" style="margin:0 0 14px">/aws/lambda/godi-ApiFunction | a real RED check-in</div>
<pre class="mono" style="white-space:pre-wrap">${pretty}</pre></div>`);
}

{
  const counts = {};
  for (const [, t] of stack) counts[t] = (counts[t] || 0) + 1;
  const allOk = stack.every((r) => /COMPLETE$/.test(r[2]) && !/ROLLBACK|FAILED/.test(r[2]));
  const rows = Object.entries(counts)
    .sort((a, b) => b[1] - a[1])
    .map(([t, n]) => `<div style="display:flex;justify-content:space-between;padding:12px 0;border-bottom:1px solid #F1ECE3;font-size:23px"><span class="mono">${esc(t)}</span><b>${n}</b></div>`)
    .join("");
  cards.stack = page("#E7157B", "CF", "AWS CloudFormation: stack godi (AWS SAM)", `
<div class="card" style="display:grid;grid-template-columns:1fr 1fr;gap:0 56px">
  <div style="grid-column:1/3;margin-bottom:12px"><span class="pill ${allOk ? "ok" : "red"}">${stack.length} resources, ${allOk ? "all deployed" : "check status"}</span></div>
  ${rows}</div>`);
}

const browser = await chromium.launch();
const pg = await browser.newPage({ viewport: { width: 1600, height: 900 }, deviceScaleFactor: 2 });
for (const [name, html] of Object.entries(cards)) {
  await pg.setContent(html, { waitUntil: "networkidle" });
  await pg.evaluate(() => document.fonts.ready);
  await pg.screenshot({ path: path.join(here, `card_${name}.png`) });
  console.log("wrote", `card_${name}.png`);
}
await browser.close();
