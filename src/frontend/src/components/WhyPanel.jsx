import { Component, useState } from "react";
import { B, Term, useLang } from "../lang.jsx";

// "Why this result": the rules that fired, how each answer was given and how sure we are of it,
// the coaching safety checks, and (only when a real LLM wrote the words) the LLM's own confidence.
// Everything here is optional: an older backend that sends none of these fields shows nothing.

const FIELDS = [
  ["feet", "पैर", "Feet"],
  ["feeding", "दूध पीना", "Feeding"],
  ["lethargic", "सुस्ती", "Sleepiness"],
  ["temp_c", "तापमान", "Temperature"],
];

const VALUE_TEXT = {
  feet: { warm: ["गर्म", "Warm"], cold: ["ठंडे", "Cold"] },
  feeding: { good: ["ठीक से", "Good"], poor: ["कम पी रहा", "Poor"] },
  lethargic: { true: ["हाँ, सुस्त", "Yes"], false: ["नहीं", "No"] },
};

// Quick-tap choices for the "please confirm" step: [value, Hindi, English]
const CONFIRM_OPTS = {
  feet: [["warm", "गर्म", "Warm"], ["cold", "ठंडे", "Cold"]],
  feeding: [["good", "ठीक से", "Good"], ["poor", "कम पी रहा", "Poor"]],
  lethargic: [[false, "नहीं", "No"], [true, "हाँ, सुस्त", "Yes"]],
};

const VIA = {
  tap: ["टैप", "Tapped"],
  voice: ["आवाज़", "Voice"],
  missing: ["नहीं बताया", "Not given"],
};

const LEVEL = {
  high: ["ऊँचा", "High confidence"],
  medium: ["मध्यम", "Medium confidence"],
  low: ["कम", "Low confidence"],
};

const pct = (x) => `${Math.round(Number(x) * 100)}%`;
const isNum = (x) => typeof x === "number" && Number.isFinite(x);
const arr = (x) => (Array.isArray(x) ? x : []);

function valueText(field, v) {
  if (field === "temp_c") return v === null || v === undefined ? null : [`${v}°C`, `${v}°C`];
  const t = VALUE_TEXT[field] && VALUE_TEXT[field][String(v)];
  return t || [String(v), String(v)];
}

function fieldName(field) {
  const f = FIELDS.find((x) => x[0] === field);
  return f ? [f[1], f[2]] : [field, field];
}

export function ConfidencePill({ level }) {
  const { en } = useLang();
  const l = LEVEL[level];
  if (!l) return null;
  return (
    <span className={`dc-pill ${level}`} title="How sure Godi is about this result">
      {en ? l[1] : <>भरोसा: {l[0]} <small>{l[1]}</small></>}
    </span>
  );
}

function Bar({ value, label }) {
  const v = isNum(value) ? Math.max(0, Math.min(1, value)) : 0;
  const tone = v >= 0.9 ? "hi" : v >= 0.75 ? "mid" : "lo";
  return (
    <span className={`cbar ${tone}`} role="img" aria-label={`${label}: ${pct(v)}`}>
      <i style={{ width: pct(v) }} />
    </span>
  );
}

// Needs-confirm strip: always visible (not hidden in the expandable part) because it asks her to act.
function ConfirmStrip({ inputs, onConfirm }) {
  const { en: isEn, tx } = useLang();
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const rows = FIELDS.map(([k]) => [k, inputs[k]]).filter(([, v]) => v && v.needs_confirm);
  if (rows.length === 0) return null;

  async function pick(field, value) {
    if (!onConfirm || busy) return;
    setBusy(true);
    setErr("");
    try {
      await onConfirm(field, value);
    } catch (e) {
      setErr(tx("भेज नहीं पाए, दोबारा टैप कीजिए। Could not send, please tap again.", "Could not send, please tap again."));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="confirm-strip" role="group" aria-label={tx("कृपया पुष्टि कीजिए (Please confirm)", "Please confirm")}>
      <p className="cs-title">
        {isEn ? (
          <>
            Did we hear that right? <small>Please confirm what we heard. Voice answers we are less sure of are treated with extra care. <span lang="hi">क्या हमने सही सुना?</span></small>
          </>
        ) : (
          <>
            क्या हमने सही सुना? <small>Please confirm what we heard. Voice answers we are less sure of are treated with extra care.</small>
          </>
        )}
      </p>
      {rows.map(([field, inp]) => {
        const [hi, en] = fieldName(field);
        const heard = valueText(field, inp.value);
        const opts = CONFIRM_OPTS[field];
        return (
          <div className="cs-row" key={field}>
            <p>
              {isEn ? (
                <>
                  <b>{en}</b>: {heard ? heard[1] : "?"}
                </>
              ) : (
                <>
                  <b>{hi}</b> <span className="en">{en}</span>: {heard ? `${heard[0]} (${heard[1]})` : "?"}
                </>
              )}
              <span className="cs-conf"> {isNum(inp.confidence) ? `${pct(inp.confidence)} sure` : ""}</span>
            </p>
            {opts ? (
              <div className="cs-btns">
                {opts.map(([val, h, e]) => (
                  <button key={String(val)} type="button" className="cs-btn" disabled={busy} onClick={() => pick(field, val)}>
                    <B hi={h} en={e} hiSub />
                  </button>
                ))}
              </div>
            ) : (
              <p className="cs-hint"><B hi="वापस जाइए और थर्मामीटर से फिर से नापिए।" en="Go back and measure again with the thermometer." /></p>
            )}
          </div>
        );
      })}
      {err && <p className="cs-err" role="alert">{err}</p>}
    </div>
  );
}

function Body({ explanation, coachingCheck, source }) {
  const { en: isEn } = useLang();
  const rules = arr(explanation && explanation.rules_fired);
  const inputs = (explanation && explanation.inputs) || {};
  const dc = explanation && explanation.decision_confidence;
  const checks = arr(coachingCheck && coachingCheck.checks);
  const llm = coachingCheck && coachingCheck.llm_confidence;
  const okCount = checks.filter((c) => c && c.passed).length;

  return (
    <div className="why-body">
      {explanation && (
        <section aria-label="Rules fired">
          <h4><B hi="कौन से नियम लगे" en="Rules that fired" /></h4>
          {rules.length === 0 ? (
            <p className="why-none"><B hi="कोई खतरे का संकेत नहीं मिला।" en="No danger sign matched." /></p>
          ) : (
            <ul className="why-rules">
              {rules.map((r) => (
                <li key={r.id} className={String(r.level || "").toLowerCase()}>
                  <span className="lvl">{r.level}</span>
                  <span className="txt">
                    {isEn ? (
                      <>
                        <b>{r.label_en || r.label_hi}</b>
                        {r.label_hi && <span className="en" lang="hi">{r.label_hi}</span>}
                      </>
                    ) : (
                      <>
                        <b>{r.label_hi}</b>
                        <span className="en">{r.label_en}</span>
                      </>
                    )}
                    {r.source && <span className="src">Source: {/IMNCI/.test(r.source) ? <Term k="imnci">{r.source}</Term> : r.source}</span>}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </section>
      )}

      {explanation && Object.keys(inputs).length > 0 && (
        <section aria-label="Your answers">
          <h4><B hi="आपके जवाब" en="What we used, and how sure we are" hiSub /></h4>
          <ul className="why-inputs">
            {FIELDS.filter(([k]) => inputs[k]).map(([k, hi, en]) => {
              const inp = inputs[k];
              const via = VIA[inp.via] || VIA.missing;
              const val = inp.via === "missing" ? null : valueText(k, inp.value);
              return (
                <li key={k} className={inp.needs_confirm ? "unsure" : ""}>
                  <div className="wi-head">
                    <span className="wi-name">{isEn ? <>{en} <small lang="hi">{hi}</small></> : <>{hi} <small>{en}</small></>}</span>
                    {isEn ? (
                      <span className="wi-val">{val ? val[1] : "-"}</span>
                    ) : (
                      <span className="wi-val">{val ? `${val[0]}` : "-"}{val && val[0] !== val[1] ? <small>{val[1]}</small> : null}</span>
                    )}
                    <span className={`wi-via ${inp.via}`}>{isEn ? via[1] : <>{via[0]} <small>{via[1]}</small></>}</span>
                  </div>
                  {inp.via !== "missing" && isNum(inp.confidence) && (
                    <div className="wi-conf">
                      <Bar value={inp.confidence} label={`${en} confidence`} />
                      <span className="wi-pct">{pct(inp.confidence)}</span>
                    </div>
                  )}
                </li>
              );
            })}
          </ul>
        </section>
      )}

      {dc && LEVEL[dc.level] && (
        <section aria-label="Decision confidence" className="why-dc">
          <ConfidencePill level={dc.level} />
          {dc.reason_en && <p className="dc-reason">{dc.reason_en}{isNum(dc.score) ? ` (weakest answer ${pct(dc.score)})` : ""}</p>}
        </section>
      )}

      {checks.length > 0 && (
        <section aria-label="Coaching safety check">
          <h4>
            {isEn ? (
              <>
                Coaching safety check <small>{coachingCheck.passed ? "Passed" : "Needs review"}: {okCount}/{checks.length} checks <span lang="hi">सलाह की सुरक्षा जांच</span></small>
              </>
            ) : (
              <>
                सलाह की सुरक्षा जांच <small>{coachingCheck.passed ? "सुरक्षा जांच पास" : "दोबारा देखना ज़रूरी"}: {okCount}/{checks.length} <span lang="en">Safety check {coachingCheck.passed ? "passed" : "needs review"}</span></small>
              </>
            )}
          </h4>
          <ul className="why-checks">
            {checks.map((c) => (
              <li key={c.id} className={c.passed ? "pass" : "fail"}>
                <span className="tick" aria-hidden="true">{c.passed ? "\u2713" : "\u2717"}</span>
                <span>{c.label_en}</span>
                <span className="sr">{c.passed ? "passed" : "failed"}</span>
              </li>
            ))}
          </ul>
        </section>
      )}

      {llm && typeof llm === "object" && (
        <section aria-label="AI wording confidence" className="why-llm">
          <h4><B hi="AI के शब्दों का भरोसा" en="AI wording confidence" hiSub /></h4>
          <p>
            {isNum(llm.agreement) ? <b>{pct(llm.agreement)}</b> : null} agreement
            {isNum(llm.samples) ? ` across ${llm.samples} drafts` : ""}
            {llm.method === "self_consistency" ? " (self-consistency check)" : ""}.{source === "bedrock" ? " The words also passed the safety check above before they reached you." : " The drafts did not pass every check, so the fixed Hindi template was used instead."}
          </p>
        </section>
      )}
    </div>
  );
}

class Boundary extends Component {
  constructor(p) {
    super(p);
    this.state = { bad: false };
  }
  static getDerivedStateFromError() {
    return { bad: true };
  }
  render() {
    return this.state.bad ? null : this.props.children;
  }
}

export default function WhyPanel({ result, onConfirm }) {
  const [open, setOpen] = useState(false);
  const { en: isEn } = useLang();
  const explanation = result && typeof result.explanation === "object" ? result.explanation : null;
  const coachingCheck = result && typeof result.coaching_check === "object" ? result.coaching_check : null;
  if (!explanation && !coachingCheck) return null;
  const inputs = (explanation && explanation.inputs) || {};
  const dc = explanation && explanation.decision_confidence;
  const checks = arr(coachingCheck && coachingCheck.checks);
  const okCount = checks.filter((c) => c && c.passed).length;

  return (
    <Boundary>
      <div className="why">
        <ConfirmStrip inputs={inputs} onConfirm={onConfirm} />
        <button type="button" className="why-toggle" aria-expanded={open} aria-controls="why-body" onClick={() => setOpen((o) => !o)}>
          <span className="why-title">
            {isEn ? (
              <>
                Why this result? <small lang="hi">क्यों यह नतीजा?</small>
              </>
            ) : (
              <>
                क्यों यह नतीजा? <small>Why this result</small>
              </>
            )}
          </span>
          <span className="why-sum">
            {dc && <ConfidencePill level={dc.level} />}
            {checks.length > 0 && (
              <span className={`chk-pill${coachingCheck.passed ? "" : " bad"}`}>
                {coachingCheck.passed ? "\u2713" : "!"} {okCount}/{checks.length} <small>Safety</small>
              </span>
            )}
            <span className="chev" aria-hidden="true">{open ? "\u25b2" : "\u25bc"}</span>
          </span>
        </button>
        {open && (
          <div id="why-body">
            <Body explanation={explanation} coachingCheck={coachingCheck} source={result && result.coaching_source} />
          </div>
        )}
      </div>
    </Boundary>
  );
}
