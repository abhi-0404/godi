import { useEffect, useRef, useState } from "react";
import { api } from "../api.js";
import { speak, stopSpeaking } from "../hooks.js";
import { SpeakerIcon, PhoneIcon } from "./Icons.jsx";
import WhyPanel from "./WhyPanel.jsx";
import { B, Term, useLang } from "../lang.jsx";
import { COACHING_FALLBACK_EN, coachingEn, reasonEn } from "../i18n.js";

const STATUS = {
  GREEN: { cls: "green", hi: "हरा", en: "GREEN", line: "अभी खतरे का कोई संकेत नहीं मिला", lineEn: "No danger sign found right now", icon: "check" },
  YELLOW: { cls: "yellow", hi: "पीला", en: "YELLOW", line: "सावधान: बच्चे को अभी गर्म रखिए", lineEn: "Be careful: keep the baby warm now", icon: "alert" },
  RED: { cls: "red", hi: "लाल", en: "RED", line: "खतरे के संकेत: मदद बुलाई जा रही है", lineEn: "Danger signs: help is being called", icon: "alarm" },
};

// Honest note on who wrote the coaching words (the rules always decide the colour).
const SOURCE_NOTE = {
  template: "Advice from a fixed, pre-approved Hindi script",
  bedrock: "Advice worded by Amazon Bedrock (Nova), safety-checked",
};

function StatusMark({ kind }) {
  return (
    <svg width="72" height="72" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round">
      {kind === "check" && <path d="M5 12.5l4.5 4.5L19 7.5" />}
      {kind === "alert" && <path d="M12 8v5M12 17v.5M10.3 3.9L2.6 17.4A2 2 0 0 0 4.3 20.4h15.4a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z" />}
      {kind === "alarm" && <path d="M12 7v6M12 17v.5M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20z" />}
    </svg>
  );
}

export default function ResultCard({ result, babyName, onClose, onConfirm }) {
  const st = STATUS[result.status] || STATUS.YELLOW;
  const { en, tx } = useLang();
  const [playing, setPlaying] = useState(false);
  const [acked, setAcked] = useState(false);
  const audioRef = useRef(null);

  useEffect(() => () => {
    stopSpeaking();
    if (audioRef.current) audioRef.current.pause();
  }, []);

  // While RED: watch for the ASHA acknowledging (she taps "Visited" on her phone).
  useEffect(() => {
    if (result.status !== "RED" || !result.alert_id) return undefined;
    let stop = false;
    const tick = async () => {
      try {
        const { alerts } = await api.alerts();
        const a = (alerts || []).find((x) => (x.alert_id || x.id) === result.alert_id);
        if (!stop && a && a.status === "acked") setAcked(true);
      } catch (e) {
        /* keep trying */
      }
    };
    const id = setInterval(tick, 5000);
    return () => {
      stop = true;
      clearInterval(id);
    };
  }, [result]);

  async function play() {
    if (playing) {
      stopSpeaking();
      if (audioRef.current) audioRef.current.pause();
      setPlaying(false);
      return;
    }
    setPlaying(true);
    if (result.audio_url) {
      try {
        const a = new Audio(result.audio_url);
        audioRef.current = a;
        a.onended = () => setPlaying(false);
        a.onerror = () => {
          setPlaying(false);
          speak(result.coaching_hi, () => setPlaying(false)) && setPlaying(true);
        };
        await a.play();
        return;
      } catch (e) {
        /* fall back to the browser voice */
      }
    }
    if (!speak(result.coaching_hi, () => setPlaying(false))) setPlaying(false);
  }

  // English for each reason: the backend's own label_en when the rule fired, else the small table.
  const ruleEn = {};
  const fired = result.explanation && Array.isArray(result.explanation.rules_fired) ? result.explanation.rules_fired : [];
  fired.forEach((r) => {
    if (r && r.label_hi && r.label_en) ruleEn[r.label_hi] = r.label_en;
  });
  const gloss = coachingEn(result.coaching_hi);

  return (
    <div className={`result ${st.cls}`} role="dialog" aria-modal="true" aria-labelledby="result-title">
      <div className="result-inner">
        <div className={`result-mark${result.status === "RED" ? " pulse-ring" : ""}`}>
          <StatusMark kind={st.icon} />
        </div>
        <h2 id="result-title">
          {en ? (
            <>
              {st.en} <small className="hi-sub" lang="hi">{st.hi}</small>
            </>
          ) : (
            <>
              {st.hi} <small>{st.en}</small>
            </>
          )}
        </h2>
        <p className="result-line">{tx(st.line, st.lineEn)}</p>
        {babyName && <p className="result-baby">{babyName}</p>}

        {result.reasons_hi && result.reasons_hi.length > 0 && (
          <ul className="reasons" aria-label={tx("कारण (Reasons)", "Reasons")}>
            {result.reasons_hi.map((r) => {
              const e = ruleEn[r] || reasonEn(r);
              return en && e ? (
                <li key={r}>
                  {e}
                  <small className="hi-sub" lang="hi">{r}</small>
                </li>
              ) : (
                <li key={r} lang="hi">{r}</li>
              );
            })}
          </ul>
        )}

        <div className="coach">
          {en ? (
            gloss ? (
              <>
                <p className="coach-en">{gloss}</p>
                <p className="coach-hi" lang="hi">{result.coaching_hi}</p>
              </>
            ) : (
              <>
                <p className="coach-hi big" lang="hi">{result.coaching_hi}</p>
                <p className="coach-en soft">{COACHING_FALLBACK_EN}</p>
              </>
            )
          ) : (
            <p lang="hi">{result.coaching_hi}</p>
          )}
          {result.status !== "GREEN" && SOURCE_NOTE[result.coaching_source] && (
            <span className={`coach-source ${result.coaching_source}`}>{SOURCE_NOTE[result.coaching_source]}</span>
          )}
          <button type="button" className="btn ghost-light" onClick={play} aria-pressed={playing}>
            <SpeakerIcon />{" "}
            {en ? (
              <>
                {playing ? "Stop" : "Listen"} <small>{playing ? "रोकिए" : "in Hindi"}</small>
              </>
            ) : (
              <>
                {playing ? "रोकिए" : "सुनिए"} <small>{playing ? "Stop" : "Listen"}</small>
              </>
            )}
          </button>
        </div>

        <WhyPanel result={result} onConfirm={onConfirm} />

        {result.status === "YELLOW" && <p className="recheck"><B hi="एक घंटे बाद दोबारा जांच कीजिए।" en="Check again in 1 hour." hiSub /></p>}

        {result.status === "RED" && (
          <div className="red-help">
            <div className={`calling${acked ? " ok" : ""}`} role="status" aria-live="polite">
              <span className="pulse-dot" aria-hidden="true" />
              {acked ? (
                en ? (
                  <span><Term k="asha">ASHA</Term> didi has seen the alert, help is coming <small lang="hi">आशा दीदी ने देख लिया है, मदद आ रही है</small></span>
                ) : (
                  <span>आशा दीदी ने देख लिया है, मदद आ रही है <small>ASHA has seen the alert, help is coming</small></span>
                )
              ) : en ? (
                <span>Calling your <Term k="asha">ASHA</Term> didi <small lang="hi">आशा दीदी को बुलाया जा रहा है</small></span>
              ) : (
                <span>आशा दीदी को बुलाया जा रहा है <small>Calling your ASHA didi</small></span>
              )}
            </div>
            <a className="btn call108" href="tel:108" aria-label={tx("108 एम्बुलेंस को फ़ोन करें", "Call the 108 ambulance")}>
              <PhoneIcon size={32} />{" "}
              {en ? (
                <>
                  Call 108 <small>ambulance</small>
                </>
              ) : (
                <>
                  108 पर फ़ोन करें <small>Call ambulance</small>
                </>
              )}
            </a>
            <p className="skin"><B hi="तब तक बच्चे को अपनी छाती से लगाए रखिए।" en="Keep the baby skin-to-skin until help arrives." hiSub={false} /></p>
          </div>
        )}

        <button type="button" className="btn solid-light" onClick={onClose}>
          <B hi="वापस जाएँ" en="Back" />
        </button>
        <p className="disclaimer">{tx("यह डॉक्टर की सलाह नहीं है", "Not medical advice")}</p>
      </div>
    </div>
  );
}
