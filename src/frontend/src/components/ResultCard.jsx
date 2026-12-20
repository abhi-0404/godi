import { useEffect, useRef, useState } from "react";
import { api } from "../api.js";
import { speak, stopSpeaking } from "../hooks.js";
import { SpeakerIcon, PhoneIcon } from "./Icons.jsx";

const STATUS = {
  GREEN: { cls: "green", hi: "हरा", en: "GREEN", line: "अभी खतरे का कोई संकेत नहीं मिला", icon: "check" },
  YELLOW: { cls: "yellow", hi: "पीला", en: "YELLOW", line: "सावधान: बच्चे को अभी गर्म रखिए", icon: "alert" },
  RED: { cls: "red", hi: "लाल", en: "RED", line: "खतरे के संकेत: मदद बुलाई जा रही है", icon: "alarm" },
};

// Honest note on who wrote the coaching words (the rules always decide the colour).
const SOURCE_NOTE = {
  template: "Hindi template coach (Bedrock access pending on new account)",
  bedrock: "Coached by Amazon Bedrock (Nova)",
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

export default function ResultCard({ result, babyName, onClose }) {
  const st = STATUS[result.status] || STATUS.YELLOW;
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

  return (
    <div className={`result ${st.cls}`} role="dialog" aria-modal="true" aria-labelledby="result-title">
      <div className="result-inner">
        <div className={`result-mark${result.status === "RED" ? " pulse-ring" : ""}`}>
          <StatusMark kind={st.icon} />
        </div>
        <h2 id="result-title">
          {st.hi} <small>{st.en}</small>
        </h2>
        <p className="result-line">{st.line}</p>
        {babyName && <p className="result-baby">{babyName}</p>}

        {result.reasons_hi && result.reasons_hi.length > 0 && (
          <ul className="reasons" aria-label="कारण (Reasons)">
            {result.reasons_hi.map((r) => (
              <li key={r}>{r}</li>
            ))}
          </ul>
        )}

        <div className="coach">
          <p>{result.coaching_hi}</p>
          {result.status !== "GREEN" && SOURCE_NOTE[result.coaching_source] && (
            <span className={`coach-source ${result.coaching_source}`}>{SOURCE_NOTE[result.coaching_source]}</span>
          )}
          <button type="button" className="btn ghost-light" onClick={play} aria-pressed={playing}>
            <SpeakerIcon /> {playing ? "रोकिए" : "सुनिए"} <small>{playing ? "Stop" : "Listen"}</small>
          </button>
        </div>

        {result.status === "YELLOW" && <p className="recheck">एक घंटे बाद दोबारा जांच कीजिए। <small>Check again in 1 hour.</small></p>}

        {result.status === "RED" && (
          <div className="red-help">
            <div className={`calling${acked ? " ok" : ""}`} role="status" aria-live="polite">
              <span className="pulse-dot" aria-hidden="true" />
              {acked ? (
                <span>आशा दीदी ने देख लिया है, मदद आ रही है <small>ASHA has seen the alert, help is coming</small></span>
              ) : (
                <span>आशा दीदी को बुलाया जा रहा है <small>Calling your ASHA didi</small></span>
              )}
            </div>
            <a className="btn call108" href="tel:108" aria-label="108 एम्बुलेंस को फ़ोन करें">
              <PhoneIcon size={32} /> 108 पर फ़ोन करें <small>Call ambulance</small>
            </a>
            <p className="skin">तब तक बच्चे को अपनी छाती से लगाए रखिए। <small>Keep the baby skin-to-skin until help arrives.</small></p>
          </div>
        )}

        <button type="button" className="btn solid-light" onClick={onClose}>
          वापस जाएँ <small>Back</small>
        </button>
        <p className="disclaimer">यह डॉक्टर की सलाह नहीं है</p>
      </div>
    </div>
  );
}
