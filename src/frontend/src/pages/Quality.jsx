import { api } from "../api.js";
import { usePolling } from "../hooks.js";
import { B, Gloss, Term, useLang } from "../lang.jsx";
import "../styles/trust-district.css";

// "भरोसा" (Trust): every score shown here comes from a test that can be re-run. Public, read-only,
// no personal data. Built against docs/TRUST_CONTRACT.md GET /quality; any missing field is skipped.

const isNum = (x) => typeof x === "number" && Number.isFinite(x);
// Contract values are 0-1; a backend that already sends 0-100 is shown as is.
const asPct = (v) => (v > 1 ? v : v * 100);
const fmtPct = (v) => {
  const p = asPct(v);
  return `${Number.isInteger(Math.round(p * 10) / 10) ? Math.round(p) : (Math.round(p * 10) / 10).toFixed(1)}%`;
};

function fmtTime(iso) {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "";
  return d.toLocaleString("en-IN", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
}

// Hindi name and one-line meaning per eval id. The English name and the numbers (detail_en) come from the API.
const EVAL_HI = {
  triage_conformance: ["IMNCI नियमों से मिलान", "सभी 86 परिस्थितियाँ और 7,776 जवाब-मेल जाँचे गए, ताकि कोई ख़तरे का संकेत लाल से कम न रहे।"],
  voice_calibration: ["आवाज़ के भरोसे की सटीकता", "आवाज़ से समझे जवाब पर पार्सर जितना पक्का होता है, वह उतना ही सही निकलता है या नहीं।"],
  coaching_checks_regression: ["सलाह की जाँच: पुराने असुरक्षित पाठ", "हाथ से लिखे असुरक्षित पाठ रोके गए या नहीं। यह गिरावट पकड़ने की जाँच है।"],
  coaching_checks_templates: ["सलाह की जाँच: तय हिंदी टेम्पलेट", "तय हिंदी टेम्पलेट सुरक्षा जाँच में पास होते हैं।"],
  coaching_checks_unseen: ["सलाह की जाँच: नए असुरक्षित पाठ", "जाँच के बाद लिखे नए पाठ। कुछ छूटते हैं, इसलिए मॉडल का पाठ तभी जाता है जब दो नमूने मेल खाएँ।"],
  coaching_guard: ["सलाह की सुरक्षा दीवार", "विरोधी पाठों में से कोई भी माँ तक नहीं पहुँचा।"],
  forecast_backtest: ["ठंडी रात का पूर्वानुमान, पिछला परीक्षण", "पिछली सर्दियों की रातों पर पूर्वानुमान ने कितनी ठंडी रातें पकड़ीं।"],
  llm_agreement: ["LLM के जवाबों में आपसी मेल", "एक ही बात के दो रूप मेल खाते हैं और अलग बात अलग मानी जाती है। असली Bedrock नहीं, हाथ से बने नमूने।"],
};

// English title and one plain sentence per eval id (what was tested, what the result means).
// The API's detail_en stays available under "Technical detail". Unknown ids fall back to the API name.
const EVAL_EN = {
  triage_conformance: ["IMNCI rule check", "All 86 scenarios and 7,776 answer combinations are checked against the written rules. No danger sign may come out safer than it should."],
  voice_calibration: ["Voice answers: is the parser as sure as it should be?", "When the voice parser says it is sure of an answer, it should be right about that often. This checks that it is."],
  coaching_guard: ["Safety guard for coaching texts", "Unsafe coaching texts are fed to the guard. None may reach the mother."],
  coaching_safety: ["Safety guard for coaching texts", "Unsafe coaching texts are fed to the guard. None may reach the mother."],
  forecast_backtest: ["Cold-night forecast, past winters", "Replayed on past winter nights: the share of truly cold nights the forecast caught."],
  coaching_checks_regression: ["Safety check: old unsafe texts", "Unsafe texts found earlier are replayed, and each one must still be stopped."],
  coaching_checks_templates: ["Safety check: fixed Hindi messages", "The fixed Hindi coaching messages must all pass the same safety check."],
  coaching_checks_unseen: ["Safety check: new unsafe texts", "Unsafe texts written after the checks were built. A few can slip through, so a model-written message is sent only when two drafts agree."],
  llm_agreement: ["AI answer consistency (sample pairs)", "Two wordings of the same thing should match and different things should not. This uses hand-written samples, not live Bedrock output."],
};

// Most important first; anything not listed keeps its API order after these.
const EVAL_ORDER = ["triage_conformance", "voice_calibration", "coaching_guard", "coaching_safety", "forecast_backtest"];
const rank = (e) => {
  const i = EVAL_ORDER.indexOf(e.id);
  return i === -1 ? EVAL_ORDER.length : i;
};

function EvalCard({ ev }) {
  const { en, tx } = useLang();
  const pass = ev.passed === true;
  const hasVal = isNum(ev.value);
  const hi = EVAL_HI[ev.id];
  const plain = EVAL_EN[ev.id];
  return (
    <article className={`eval-card ${pass ? "pass" : "fail"}`}>
      <div className="ec-top">
        <h3>{en ? (plain ? plain[0] : ev.name_en || ev.id) : hi ? hi[0] : ev.name_en || ev.id}</h3>
        <span className={`ec-badge ${pass ? "pass" : "fail"}`}>
          <span aria-hidden="true">{pass ? "\u2713" : "!"}</span> {pass ? tx("पास", "PASS") : tx("लक्ष्य से कम", "BELOW TARGET")}
        </span>
      </div>
      <p className="ec-val">{hasVal ? fmtPct(ev.value) : "n/a"}</p>
      {hasVal && (
        <span className="ec-meter" role="img" aria-label={`${fmtPct(ev.value)} against a target of ${isNum(ev.threshold) ? fmtPct(ev.threshold) : "none"}`}>
          <i style={{ width: `${Math.min(100, asPct(ev.value))}%` }} />
          {isNum(ev.threshold) && <b style={{ left: `${Math.min(100, asPct(ev.threshold))}%` }} />}
        </span>
      )}
      <p className="ec-meta">
        {isNum(ev.n) && <span>n = {ev.n}</span>}
        {isNum(ev.threshold) && <span>{tx(`लक्ष्य: ${fmtPct(ev.threshold)} या ज़्यादा`, `Target: ${fmtPct(ev.threshold)} or more`)}</span>}
      </p>
      {en && plain && <p className="ec-detail" lang="en">{plain[1]}</p>}
      {!en && hi && <p className="ec-detail" lang="hi">{hi[1]}</p>}
      {ev.detail_en && (
        <details className="ec-tech">
          <summary>{tx("तकनीकी ब्योरा", "Technical detail")}</summary>
          <p lang="en">{ev.detail_en}</p>
        </details>
      )}
    </article>
  );
}

// Plain SVG bars: for each confidence bin, how often the voice parser was actually right.
// A dashed tick marks perfect calibration (accuracy equal to the middle of the bin).
function CalibrationChart({ bins: rawBins }) {
  const bins = [...rawBins].sort((a, b) => (Number(a.lo) || 0) - (Number(b.lo) || 0));
  const W = 560;
  const H = 230;
  const L = 44;
  const R = 12;
  const T = 16;
  const B = 52;
  const cw = W - L - R;
  const ch = H - T - B;
  const bw = cw / bins.length;
  const y = (v) => T + ch * (1 - Math.max(0, Math.min(1, v)));
  const label = bins
    .map((b) => `confidence ${Math.round(b.lo * 100)} to ${Math.round(b.hi * 100)} percent: right ${Math.round(b.accuracy * 100)} percent of ${b.n} answers`)
    .join("; ");
  return (
    <svg className="calib" viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`Voice confidence calibration. ${label}`}>
      {[0, 0.25, 0.5, 0.75, 1].map((t) => (
        <g key={t}>
          <line x1={L} x2={W - R} y1={y(t)} y2={y(t)} className="cb-grid" />
          <text x={L - 6} y={y(t) + 4} textAnchor="end" className="cb-axis">{Math.round(t * 100)}%</text>
        </g>
      ))}
      {bins.map((b, i) => {
        const x = L + i * bw + bw * 0.16;
        const w = bw * 0.68;
        const mid = (b.lo + b.hi) / 2;
        const good = b.accuracy >= mid - 0.05;
        return (
          <g key={`${b.lo}-${b.hi}`}>
            <rect x={x} y={y(b.accuracy)} width={w} height={Math.max(2, y(0) - y(b.accuracy))} rx={6} className={`cb-bar${good ? "" : " low"}`} />
            <text x={x + w / 2} y={y(b.accuracy) - 5} textAnchor="middle" className="cb-val">{Math.round(b.accuracy * 100)}%</text>
            <line x1={x - 4} x2={x + w + 4} y1={y(mid)} y2={y(mid)} className="cb-ideal" />
            <text x={x + w / 2} y={H - 30} textAnchor="middle" className="cb-axis">{Math.round(b.lo * 100)}-{Math.round(b.hi * 100)}%</text>
            <text x={x + w / 2} y={H - 14} textAnchor="middle" className="cb-n">n={b.n}</text>
          </g>
        );
      })}
    </svg>
  );
}

function validBins(x) {
  if (!Array.isArray(x)) return null;
  const ok = x.filter((b) => b && isNum(b.lo) && isNum(b.hi) && isNum(b.accuracy) && isNum(b.n));
  return ok.length ? ok : null;
}

function Skeleton() {
  const { tx } = useLang();
  return (
    <div className="quality" aria-busy="true" aria-label={tx("लोड हो रहा है (Loading)", "Loading")}>
      <div className="skel skel-banner" />
      <div className="eval-grid">
        {[0, 1, 2, 3].map((i) => (
          <div key={i} className="skel skel-card" />
        ))}
      </div>
    </div>
  );
}

export default function Quality() {
  const { en, tx } = useLang();
  const { data: q, error, loading, refresh } = usePolling(() => api.quality(), 30000, []);

  if (!q && loading) return <Skeleton />;
  if (!q) {
    return (
      <div className="quality">
        <div className="quality-error" role="alert">
          <p>
            {en ? (
              <>
                The test results could not be loaded{error ? `: ${String(error.message || error)}` : ""}. <small lang="hi">जाँच के नतीजे अभी नहीं आ पाए।</small>
              </>
            ) : (
              <>
                जाँच के नतीजे अभी नहीं आ पाए। <small>The test results could not be loaded{error ? `: ${String(error.message || error)}` : ""}.</small>
              </>
            )}
          </p>
          <button type="button" className="btn primary" onClick={refresh}>
            <B hi="दोबारा कोशिश कीजिए" en="Try again" />
          </button>
        </div>
      </div>
    );
  }

  const evals = Array.isArray(q.evals)
    ? q.evals.filter((e) => e && typeof e === "object").map((e, i) => [e, i]).sort((a, b) => rank(a[0]) - rank(b[0]) || a[1] - b[1]).map((x) => x[0])
    : [];
  const passing = evals.filter((e) => e.passed === true).length;
  const allPass = evals.length > 0 && passing === evals.length;
  const calEval = evals.find((e) => validBins(e.bins) || validBins(e.calibration_bins));
  const bins = validBins(calEval && (calEval.bins || calEval.calibration_bins)) || validBins(q.calibration_bins);
  const build = q.build && typeof q.build === "object" ? q.build : null;
  const live = q.live && typeof q.live === "object" ? q.live : null;
  const bedrockOn = live && live.coaching_source === "bedrock";

  return (
    <div className="quality page-quality">
      <section className="banner q-banner">
        <div className="banner-main">
          <div>
            <p className="eyebrow">{tx("हर नतीजे के पीछे एक जाँच", "A test behind every result")}</p>
            <h1>
              {en ? (
                <>Trust <small>How Godi is tested <span lang="hi">भरोसा</span></small></>
              ) : (
                <>भरोसा <small>Trust: how Godi is tested</small></>
              )}
            </h1>
          </div>
          {evals.length > 0 && (
            <div className={`q-total${allPass ? " all" : ""}`} role="status">
              <span className="q-total-n">{passing}/{evals.length}</span>
              <span className="q-total-t">
                {en ? (allPass ? "All checks passing" : "checks passing") : allPass ? "सभी जाँच पास" : "जाँच पास"}
                <small lang={en ? "hi" : undefined}>{en ? (allPass ? "सभी जाँच पास" : "जाँच पास") : allPass ? "All checks passing" : "checks passing"}</small>
              </span>
            </div>
          )}
        </div>
        <p className="q-lead">
          {en ? (
            <>Every number here comes from a test you can re-run. Fixed <Term k="imnci">IMNCI</Term> rules, not an AI model, decide the colour, and the tests check that the code follows them.</>
          ) : (
            <>यहाँ हर संख्या एक ऐसी जाँच से आती है जिसे आप दोबारा चला सकते हैं। रंग कोई AI मॉडल नहीं, तय <Term k="imnci">IMNCI</Term> नियम तय करते हैं, और जाँचें देखती हैं कि कोड इन नियमों पर चलता है।</>
          )}
          <Gloss k="imnci" />
        </p>
        {q.simulated && (
          <p className="q-sim" role="note">
            {tx(
              "ऑफ़लाइन डेमो: ट्रायाज की लाइन आपके ब्राउज़र में अभी चलती है, बाकी आँकड़े नमूने हैं। चालू ऐप असली नतीजे दिखाता है।",
              "Offline demo: the triage line is computed live in your browser, the other figures are sample numbers. The deployed app shows real results."
            )}
          </p>
        )}
      </section>

      {evals.length === 0 ? (
        <p className="empty"><B hi="अभी कोई जाँच दर्ज नहीं है।" en="No test results have been published yet." hiSub /></p>
      ) : (
        <section aria-label="Test results" className="eval-grid">
          {evals.map((e) => (
            <EvalCard key={e.id || e.name_en} ev={e} />
          ))}
        </section>
      )}

      {bins && (
        <section className="panel calib-panel" aria-label="Voice confidence calibration">
          <h2>
            {en ? (
              <>When the voice parser is X% sure, how often is it right? <small lang="hi">आवाज़ का भरोसा कितना सही?</small></>
            ) : (
              <>आवाज़ का भरोसा कितना सही? <small>When the voice parser is X% sure, how often is it right?</small></>
            )}
          </h2>
          <CalibrationChart bins={bins} />
          <p className="calib-note">
            {tx(
              "ठोस पट्टी = पार्सर कितनी बार सही निकला। बिंदीदार निशान = पूरी तरह सही भरोसा। 75% से कम पक्के जवाब माँ को \"कृपया पक्का कीजिए\" के साथ दिखाए जाते हैं और उन्हें कभी ज़्यादा सुरक्षित नहीं माना जाता।",
              "Solid bar = how often the parser was right. Dashed tick = perfect calibration. Answers below 75% sure are shown to the mother with a \"please confirm\" step and are never read as safer."
            )}
          </p>
        </section>
      )}

      <section className="panel build-panel" aria-label="Build and live counts">
        <h2>
          {en ? (
            <>This build and today's live counts <small lang="hi">इस बिल्ड की जानकारी</small></>
          ) : (
            <>इस बिल्ड की जानकारी <small>This build and today's live counts</small></>
          )}
        </h2>
        <dl className="facts">
          {build && build.git_sha && (
            <div>
              <dt>Build <small>git commit</small></dt>
              <dd><code>{String(build.git_sha).slice(0, 7)}</code></dd>
            </div>
          )}
          {build && isNum(build.backend_tests) && (
            <div>
              <dt>Backend tests <small>run before deploy</small></dt>
              <dd>{build.backend_tests}</dd>
            </div>
          )}
          {live && isNum(live.checkins_today) && (
            <div>
              <dt>Check-ins today <small>live</small></dt>
              <dd>{live.checkins_today}</dd>
            </div>
          )}
          {live && isNum(live.red_today) && (
            <div>
              <dt>RED alerts today <small>live</small></dt>
              <dd>{live.red_today}</dd>
            </div>
          )}
          {live && live.coaching_source && (
            <div>
              <dt>Coaching words by <small>who wrote them</small></dt>
              <dd className="plain">{live.coaching_source === "bedrock" ? "Amazon Bedrock" : "Hindi templates"}</dd>
            </div>
          )}
        </dl>
        {q.generated_at && fmtTime(q.generated_at) && <p className="q-time">Updated {fmtTime(q.generated_at)}</p>}
        {!bedrockOn && (
          <p className="bedrock-note" role="note">
            {en ? (
              <>
                <b>No AI-written coaching yet today.</b> <small>Until Bedrock writes a message, coaching uses fixed Hindi templates that pass the same safety checks, so there is no AI confidence to score.</small>
              </>
            ) : (
              <>
                <b>आज अभी तक AI से लिखी सलाह नहीं है।</b> <small>Bedrock के संदेश लिखने तक सलाह तय हिंदी टेम्पलेट से जाती है, जो वही सुरक्षा जाँच पास करते हैं, इसलिए आँकने को कोई AI भरोसा नहीं है।</small>
              </>
            )}
          </p>
        )}
      </section>
    </div>
  );
}
