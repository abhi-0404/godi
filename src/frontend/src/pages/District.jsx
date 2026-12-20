import { api } from "../api.js";
import { usePolling } from "../hooks.js";
import { B, Gloss, Term, useLang } from "../lang.jsx";

const MONTHS = ["जन", "फ़र", "मार्च", "अप्रै", "मई", "जून", "जुला", "अग", "सित", "अक्टू", "नव", "दिस"];

const MONTHS_EN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

function fmtDay(iso, en = false) {
  const [, m, d] = iso.split("-").map(Number);
  return `${d} ${(en ? MONTHS_EN : MONTHS)[m - 1]}`;
}

const dash = "-";
const minutes = (v, en = false) =>
  v === null || v === undefined ? dash : `${Number(v).toFixed(1).replace(/\.0$/, "")} ${en ? "min" : "मिनट"}`;
const rupees = (v, digits = 0) => `Rs ${Number(v).toLocaleString("en-IN", { maximumFractionDigits: digits })}`;

function Kpi({ tone = "", label, en, value, unit, sub, children }) {
  const l = useLang();
  return (
    <article className={`kpi ${tone}`}>
      <h3>
        {l.en ? en : label}
        <small lang={l.en ? "hi" : undefined}>{l.en ? label : en}</small>
      </h3>
      <p className="kpi-val">
        {value}
        {unit && <span className="kpi-unit">{unit}</span>}
      </p>
      {children}
      {sub && <p className="kpi-sub">{sub}</p>}
    </article>
  );
}

// 7-night chart in plain SVG: bars = high-risk babies (right scale), line = night minimum (left scale).
function NightsChart({ history }) {
  const { en, tx } = useLang();
  const W = 640;
  const H = 270;
  const m = { l: 44, r: 40, t: 22, b: 44 };
  const pw = W - m.l - m.r;
  const ph = H - m.t - m.b;
  const step = pw / history.length;
  const cx = (i) => m.l + step * (i + 0.5);

  const temps = history.map((h) => h.min_c).filter((t) => t !== null && t !== undefined);
  const tLo = Math.floor(Math.min(...temps, 10) - 2);
  const tHi = Math.ceil(Math.max(...temps, 10) + 2);
  const ty = (t) => m.t + ph - ((t - tLo) / (tHi - tLo)) * ph;
  const bMax = Math.max(1, ...history.map((h) => h.high));
  const by = (n) => m.t + ph - (n / bMax) * ph;

  const segments = [];
  let cur = [];
  history.forEach((h, i) => {
    if (h.min_c === null || h.min_c === undefined) {
      if (cur.length) segments.push(cur);
      cur = [];
    } else {
      cur.push([cx(i), ty(h.min_c)]);
    }
  });
  if (cur.length) segments.push(cur);

  const ticks = [];
  for (let t = Math.ceil(tLo / 2) * 2; t <= tHi; t += 2) ticks.push(t);
  const summary = history
    .map((h) =>
      en
        ? `${fmtDay(h.date, true)}: ${h.min_c === null ? "no temperature" : `${h.min_c} degrees`}, ${h.high} babies at high risk`
        : `${fmtDay(h.date)}: ${h.min_c === null ? "तापमान नहीं" : `${h.min_c} डिग्री`}, ${h.high} ज़्यादा जोखिम वाले बच्चे`
    )
    .join("; ");

  return (
    <svg className="nights-chart" viewBox={`0 0 ${W} ${H}`} role="img" aria-label={tx(`पिछली 7 रातें। ${summary}`, `Last 7 nights. ${summary}`)}>
      {ticks.map((t) => (
        <g key={t}>
          <line x1={m.l} x2={W - m.r} y1={ty(t)} y2={ty(t)} className="nc-grid" />
          <text x={m.l - 6} y={ty(t) + 4} textAnchor="end" className="nc-axis">{t}°</text>
        </g>
      ))}
      <line x1={m.l} x2={W - m.r} y1={ty(10)} y2={ty(10)} className="nc-cold" />
      <text x={W - m.r - 2} y={ty(10) - 5} textAnchor="end" className="nc-cold-label">{tx("10°C ठंडी रात की सीमा", "10°C cold-night line")}</text>

      {history.map((h, i) => (
        <g key={h.date}>
          <rect x={cx(i) - step * 0.2} y={by(h.high)} width={step * 0.4} height={m.t + ph - by(h.high)} rx={4} className="nc-bar" />
          {h.high > 0 && (
            <text x={cx(i)} y={by(h.high) - 4} textAnchor="middle" className="nc-bar-val">{h.high}</text>
          )}
          <text x={cx(i)} y={H - 22} textAnchor="middle" className="nc-axis">{fmtDay(h.date, en)}</text>
          {h.red > 0 && <text x={cx(i)} y={H - 7} textAnchor="middle" className="nc-red">{h.red} {en ? "RED" : "लाल"}</text>}
        </g>
      ))}
      <text x={W - m.r + 6} y={m.t + 4} className="nc-axis">{bMax}</text>
      <text x={W - m.r + 6} y={m.t + ph + 4} className="nc-axis">0</text>

      {segments.map((seg, k) => (
        <polyline key={k} points={seg.map((p) => p.join(",")).join(" ")} className="nc-line" />
      ))}
      {history.map((h, i) =>
        h.min_c === null || h.min_c === undefined ? null : (
          <g key={h.date}>
            <circle cx={cx(i)} cy={ty(h.min_c)} r={4.5} className="nc-dot" />
            <text x={cx(i)} y={ty(h.min_c) - 9} textAnchor="middle" className="nc-temp">{Number(h.min_c).toFixed(1)}°</text>
          </g>
        )
      )}
    </svg>
  );
}

function CostBars({ cost }) {
  const { en: isEn } = useLang();
  const mine = cost.season.per_mother_inr;
  const { call_centre_followup: call, bracelet } = cost.benchmarks_inr;
  const wide = (v) => Math.min(100, Math.max(2, (v / call) * 100));
  const rows = [
    { key: "godi", label: "गोदी", en: "Godi (estimate)", value: mine, width: wide(mine), cls: "godi" },
    { key: "call", label: "कॉल सेंटर फॉलो-अप", en: "Call-centre follow-up, per case", value: call, width: 100, cls: "bench" },
    { key: "band", label: "ब्रेसलेट", en: "Temperature bracelet, per baby", value: bracelet, width: 100, cls: "bench cut" },
  ];
  return (
    <div className="cost-bars" role="list">
      {rows.map((r) => (
        <div className="cost-row" role="listitem" key={r.key}>
          <div className="cost-label">
            {isEn ? <>{r.en} <small lang="hi">{r.label}</small></> : <>{r.label} <small>{r.en}</small></>}
          </div>
          <div className="cost-track">
            <span className={`cost-fill ${r.cls}`} style={{ width: `${r.width}%` }} />
          </div>
          <b className="cost-num">{rupees(r.value)}</b>
        </div>
      ))}
      <p className="cost-foot">
        {isEn ? (
          <>The first two bars share one scale; the bracelet bar is cut short ({Math.round(bracelet / mine)}x more).</>
        ) : (
          <>
            पहली दो पट्टियाँ एक ही पैमाने पर हैं; ब्रेसलेट की पट्टी छोटी करके दिखाई गई है (यह {Math.round(bracelet / mine)} गुना ज़्यादा है)
            <small>The first two bars share one scale; the bracelet bar is cut short ({Math.round(bracelet / mine)}x more).</small>
          </>
        )}
      </p>
    </div>
  );
}

export default function District() {
  const { en, tx } = useLang();
  const { data: d, error, loading, refresh } = usePolling(() => api.district(), 8000, []);

  if (error && !d) {
    return (
      <p className="error" role="alert">
        {tx("डैशबोर्ड नहीं मिला", "Could not load the dashboard")}: {String(error.message || error)}{" "}
        <button type="button" className="btn tiny" onClick={refresh}><B hi="दोबारा कोशिश" en="Try again" /></button>
      </p>
    );
  }
  if (!d) return <p className="empty">{loading ? tx("डैशबोर्ड आ रहा है...", "Loading the dashboard...") : ""}</p>;

  const cov = d.high_risk.coverage_pct;
  const cost = d.cost;
  const b = cost.season.breakdown_inr;
  const ratio = Math.round(cost.benchmarks_inr.call_centre_followup / cost.season.per_mother_inr);

  return (
    <div className="district">
      <section className="banner">
        <div className="banner-main">
          <div>
            <p className="eyebrow">{d.village}, <Term k="district">{d.district}</Term> · {fmtDay(d.date, en)}</p>
            <h1>{en ? "District dashboard" : "जिला डैशबोर्ड"}</h1>
            <p className="banner-sub">
              {en ? (
                <>for the District Health Officer, <Term k="nhm">NHM</Term> <span lang="hi">जिला डैशबोर्ड</span></>
              ) : (
                <>District dashboard (District Health Officer, <Term k="nhm">NHM</Term>)</>
              )}
            </p>
            <Gloss k="district" />
          </div>
          <div className="banner-temp">
            <span className="deg">{d.forecast_min_c !== null && d.forecast_min_c !== undefined ? `${Number(d.forecast_min_c).toFixed(0)}°C` : "--"}</span>
            <small>{en ? "Tonight's low" : <>आज रात का<br />न्यूनतम</>}</small>
            {d.cold_night && <span className="badge cold-wave">{en ? "Cold night" : <>ठंडी रात <small>Cold night</small></>}</span>}
          </div>
        </div>
        <p className="district-note">
          {en ? (
            <>
              One village tonight: who is covered, who was checked, and how fast the <Term k="asha">ASHA</Term> responded.
              <small lang="hi">एक गाँव की आज की तस्वीर: कितने बच्चे निगरानी में हैं, कितनों की जांच हुई, और आशा ने कितनी जल्दी जवाब दिया।</small>
            </>
          ) : (
            <>
              एक गाँव की आज की तस्वीर: कितने बच्चे निगरानी में हैं, कितनों की जांच हुई, और आशा ने कितनी जल्दी जवाब दिया।
              <small>One village tonight: who is covered, who was checked, and how fast the <Term k="asha">ASHA</Term> responded.</small>
            </>
          )}
        </p>
      </section>

      <section className="kpi-grid" aria-label={tx("मुख्य आँकड़े (Key numbers)", "Key numbers")}>
        <Kpi
          tone="blue"
          label="आज रात सुरक्षित निगरानी में बच्चे"
          en="Babies protected tonight"
          value={d.tracked}
          sub={tx(
            `${d.bands.high} ज़्यादा, ${d.bands.medium} मध्यम, ${d.bands.low} कम जोखिम · ${d.visited_tonight} को आशा ने देखा`,
            `${d.bands.high} high, ${d.bands.medium} medium, ${d.bands.low} low risk · ${d.visited_tonight} visited by the ASHA`
          )}
        />
        <Kpi
          tone={cov === null ? "" : cov >= 80 ? "green" : cov >= 50 ? "amber" : "red"}
          label="ज़्यादा जोखिम वाले बच्चों की जांच"
          en="High-risk babies checked"
          value={cov === null ? dash : cov}
          unit={cov === null ? "" : "%"}
          sub={tx(
            `${d.high_risk.checked} में से ${d.high_risk.total} ज़्यादा जोखिम वाले बच्चों की आज जांच हुई`,
            `${d.high_risk.checked} of ${d.high_risk.total} high-risk babies were checked today`
          )}
        >
          <div className="kpi-meter" role="img" aria-label={cov === null ? tx("कोई ज़्यादा जोखिम वाला बच्चा नहीं", "No high-risk babies") : tx(`${cov} प्रतिशत`, `${cov} percent`)}>
            <span style={{ width: `${cov || 0}%` }} />
          </div>
        </Kpi>
        <Kpi
          tone={d.alerts.escalated_to_anm > 0 ? "amber" : "green"}
          label="आशा का औसत जवाब समय"
          en="Median ASHA response time"
          value={d.alerts.median_ack_min === null ? dash : String(d.alerts.median_ack_min).replace(/\.0$/, "")}
          unit={d.alerts.median_ack_min === null ? "" : tx("मिनट", "min")}
          sub={tx(
            `सबसे देर: ${minutes(d.alerts.max_ack_min)} · ${d.alerts.red} लाल अलर्ट, ${d.alerts.acked} का जवाब मिला`,
            `Slowest: ${minutes(d.alerts.max_ack_min, true)} · ${d.alerts.red} RED alerts, ${d.alerts.acked} answered`
          )}
        />
        <Kpi
          tone={d.alerts.escalated_to_anm > 0 ? "red" : "green"}
          label="ANM को भेजे गए अलर्ट"
          en="Escalations to ANM"
          value={d.alerts.escalated_to_anm}
          sub={
            d.alerts.open > 0
              ? tx(`${d.alerts.open} अलर्ट अभी खुले हैं`, `${d.alerts.open} alerts still open`)
              : tx("कोई अलर्ट खुला नहीं", "No alert is open")
          }
        >
          <p className="kpi-sub"><Gloss k="anm" /></p>
        </Kpi>
      </section>

      <section className="panel" aria-label={tx("आज की जांच (Check-ins today)", "Check-ins today")}>
        <h2><B hi="आज की जांच" en="Check-ins today" hiSub /></h2>
        <div className="status-row">
          <span className="chip st-green">{tx("हरा", "GREEN")} <b>{d.checkins.GREEN}</b></span>
          <span className="chip st-yellow">{tx("पीला", "YELLOW")} <b>{d.checkins.YELLOW}</b></span>
          <span className="chip st-red">{tx("लाल", "RED")} <b>{d.checkins.RED}</b></span>
          <span className="muted">
            {tx(`कुल ${d.checkins.total} जांच, ${d.checkins.babies_checked} बच्चे`, `${d.checkins.total} check-ins in all, ${d.checkins.babies_checked} babies`)}
          </span>
        </div>
      </section>

      <section className="panel" aria-label={tx("पिछली 7 रातें (Last 7 nights)", "Last 7 nights")}>
        <h2><B hi="पिछली 7 रातें" en="Last 7 nights" hiSub /></h2>
        <ul className="legend chart-legend" aria-hidden="true">
          <li><i className="lg-line" /> {tx("रात का न्यूनतम तापमान", "Night minimum temperature")}</li>
          <li><i className="lg-bar" /> {tx("ज़्यादा जोखिम वाले बच्चे", "Babies at high risk")}</li>
        </ul>
        <NightsChart history={d.history} />
        {d.simulated_history && (
          <p className="sim">
            {en ? (
              <>Demo (MOCK): the earlier 6 nights are simulated <small>पिछली 6 रातें नकली आँकड़ों से बनाई गई हैं</small></>
            ) : (
              <>डेमो (MOCK): पिछली 6 रातें नकली आँकड़ों से बनाई गई हैं <small>Mock mode: the earlier 6 nights are simulated</small></>
            )}
          </p>
        )}
        <details className="numbers">
          <summary><B hi="आँकड़े तालिका में देखें" en="Show the numbers" /></summary>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th scope="col"><B hi="रात" en="Night" /></th>
                  <th scope="col">{en ? <>Min °C</> : <>न्यूनतम °C <small>Min</small></>}</th>
                  <th scope="col"><B hi="ज़्यादा जोखिम" en="High risk" /></th>
                  <th scope="col"><B hi="जांच" en="Check-ins" /></th>
                  <th scope="col"><B hi="लाल" en="RED" /></th>
                  <th scope="col">{en ? <>Median reply (min)</> : <>जवाब (मिनट) <small>Median ack</small></>}</th>
                </tr>
              </thead>
              <tbody>
                {d.history.map((h) => (
                  <tr key={h.date}>
                    <th scope="row">{fmtDay(h.date, en)}</th>
                    <td>{h.min_c === null || h.min_c === undefined ? dash : Number(h.min_c).toFixed(1)}</td>
                    <td>{h.high}</td>
                    <td>{h.checkins}</td>
                    <td>{h.red}</td>
                    <td>{h.acked_median_min === null || h.acked_median_min === undefined ? dash : h.acked_median_min}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </details>
      </section>

      <section className="panel cost" aria-label={tx("सेवा की लागत (Cost to serve)", "Cost to serve")}>
        <h2>
          {en ? (
            <>Cost to serve per mother, this season <small>estimate <span lang="hi">प्रति माँ लागत, इस सर्दी</span></small></>
          ) : (
            <>प्रति माँ लागत, इस सर्दी <small>Cost to serve per mother, this season (estimate)</small></>
          )}
        </h2>
        <p className="cost-head">
          <b>{rupees(cost.season.per_mother_inr)}</b> {en ? "per mother" : "प्रति माँ"} <span className="est">{tx("अनुमान", "estimate")}</span>
          <small>
            About {ratio}x cheaper than a call-centre follow-up ({rupees(cost.benchmarks_inr.call_centre_followup)}) and far below a bracelet ({rupees(cost.benchmarks_inr.bracelet)}).
          </small>
        </p>
        <CostBars cost={cost} />
        <p className="muted breakdown">
          {tx(
            `${cost.season.checkins} जांच प्रति माँ: आवाज़ (Polly) ${rupees(b.polly, 1)} · बोला हुआ जवाब (Transcribe) ${rupees(b.transcribe, 1)} · Bedrock ${rupees(b.bedrock, 1)} · बाकी AWS ${rupees(b.other_aws, 1)} · संदेश भेजना ${rupees(b.delivery, 1)}`,
            `${cost.season.checkins} check-ins per mother: voice out (Polly) ${rupees(b.polly, 1)} · voice in (Transcribe) ${rupees(b.transcribe, 1)} · Bedrock ${rupees(b.bedrock, 1)} · other AWS ${rupees(b.other_aws, 1)} · message delivery ${rupees(b.delivery, 1)}`
          )}
        </p>
        <p className="muted breakdown">
          {tx(
            `अब तक का असली उपयोग: ${cost.usage.checkins} जांच, ${cost.usage.polly_chars} Polly अक्षर, ${cost.usage.transcribe_seconds} Transcribe सेकंड, ${cost.usage.bedrock_calls} Bedrock कॉल, लगभग ${rupees(cost.observed.inr, 1)} कुल।`,
            `Real usage so far: ${cost.usage.checkins} check-ins, ${cost.usage.polly_chars} Polly characters, ${cost.usage.transcribe_seconds} Transcribe seconds, ${cost.usage.bedrock_calls} Bedrock calls, about ${rupees(cost.observed.inr, 1)} in all.`
          )}
        </p>
        <p className="disclaimer-line">
          {en ? (
            <>An estimate, not a bill: worked out from AWS list prices. <small>Estimate from list prices (docs/idea.md section 8), not an invoice. <span lang="hi">यह अनुमान है, बिल नहीं।</span></small></>
          ) : (
            <>यह अनुमान है, बिल नहीं: AWS की सूची कीमतों से निकाला गया। <small>Estimate from list prices (docs/idea.md section 8), not an invoice.</small></>
          )}
        </p>
      </section>
    </div>
  );
}
