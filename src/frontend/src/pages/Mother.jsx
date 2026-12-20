import { useEffect, useRef, useState } from "react";
import { api } from "../api.js";
import { speak, stopSpeaking } from "../hooks.js";
import { FootIcon, BottleIcon, SleepIcon, MicIcon, SpeakerIcon } from "../components/Icons.jsx";
import ResultCard from "../components/ResultCard.jsx";
import { B, useLang } from "../lang.jsx";
import "../styles/home-mother.css";

// Voice answers are transcribed in the background: the API returns a job at once and we poll it.
const VOICE_POLL_MS = 2000;
const VOICE_MAX_MS = 40000;
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

const PROMPT_FALLBACK =
  "नमस्ते। आज रात बहुत ठंड है। बच्चे के पैर छूकर देखिए, गर्म हैं या ठंडे? बच्चा ठीक से दूध पी रहा है? चाहें तो थर्मामीटर से तापमान भी देखिए।";

function Question({ n, title, sub, value, onChange, options }) {
  const { en } = useLang();
  return (
    <section className="qcard" aria-labelledby={`q${n}`}>
      <h3 id={`q${n}`}>
        <span className="qnum">{n}</span>
        <span>
          {en ? sub : title}
          <small lang={en ? "hi" : undefined}>{en ? title : sub}</small>
        </span>
      </h3>
      <div className="opts" role="group" aria-labelledby={`q${n}`}>
        {options.map((o) => (
          <button
            key={o.value}
            type="button"
            className={`opt ${o.tone}${value === o.value ? " selected" : ""}`}
            aria-pressed={value === o.value}
            onClick={() => onChange(value === o.value ? null : o.value)}
          >
            {o.icon}
            <span className="opt-label">{en ? o.enBig || o.en : o.label}</span>
            <small lang={en ? "hi" : undefined}>{en ? o.label : o.en}</small>
          </button>
        ))}
      </div>
    </section>
  );
}

export default function Mother({ babyId }) {
  const [baby, setBaby] = useState(null);
  const [tonight, setTonight] = useState(null);
  const { en, tx } = useLang();
  const [loadErr, setLoadErr] = useState(null);
  const [feet, setFeet] = useState(null);
  const [feeding, setFeeding] = useState(null);
  const [sleepy, setSleepy] = useState(null);
  const [temp, setTemp] = useState("");
  const [transcript, setTranscript] = useState("");
  const [rec, setRec] = useState("idle"); // idle | recording | processing
  const [micMsg, setMicMsg] = useState(null); // {hi, en} so it follows the language toggle
  const [listening, setListening] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [result, setResult] = useState(null);
  const audioRef = useRef(null);
  const recRef = useRef(null);
  const timerRef = useRef(null);
  const aliveRef = useRef(true);
  const voiceConf = useRef({}); // {field: 0-1} for fields filled by voice and not retapped since
  const lastPayload = useRef(null);
  const [heardFor, setHeardFor] = useState(0); // seconds spent waiting for the transcript

  useEffect(() => {
    aliveRef.current = true;
    let live = true;
    (async () => {
      try {
        const [b, t] = await Promise.all([api.baby(babyId), api.tonight("A1")]);
        if (!live) return;
        setBaby(b.baby);
        setTonight(t);
      } catch (e) {
        if (!live) return;
        setLoadErr(
          e && e.status === 404
            ? { hi: "बच्चा नहीं मिला", en: "Baby not found" }
            : { hi: "जानकारी नहीं मिली। इंटरनेट देखिए।", en: "Could not load. Please check your internet." }
        );
      }
    })();
    return () => {
      live = false;
      aliveRef.current = false;
      stopSpeaking();
      if (audioRef.current) audioRef.current.pause();
      clearTimeout(timerRef.current);
      if (recRef.current && recRef.current.state === "recording") recRef.current.stop();
    };
  }, [babyId]);

  const row = tonight && tonight.babies.find((x) => x.baby_id === babyId);
  const minC = tonight ? tonight.forecast_min_c : null;

  async function listen() {
    if (listening) {
      stopSpeaking();
      if (audioRef.current) audioRef.current.pause();
      setListening(false);
      return;
    }
    setListening(true);
    let text = PROMPT_FALLBACK;
    try {
      const p = await api.promptAudio(babyId);
      text = p.text_hi || text;
      if (p.audio_url) {
        const a = new Audio(p.audio_url);
        audioRef.current = a;
        a.onended = () => setListening(false);
        await a.play();
        return;
      }
    } catch (e) {
      /* use the browser voice below */
    }
    if (!speak(text, () => setListening(false))) setListening(false);
  }

  // A tap on a question replaces the voice answer, so that field is no longer "from voice".
  function tapped(field, setter) {
    return (v) => {
      delete voiceConf.current[field];
      setter(v);
    };
  }

  function applyAnswers(a, conf) {
    if (!a) return;
    const c = conf && typeof conf === "object" ? conf : {};
    const keep = (k) => {
      if (typeof c[k] === "number") voiceConf.current[k] = c[k];
    };
    if (a.feet === "warm" || a.feet === "cold") keep("feet");
    if (a.feeding === "good" || a.feeding === "poor") keep("feeding");
    if (a.lethargic === true || a.lethargic === false) keep("lethargic");
    if (a.temp_c !== null && a.temp_c !== undefined && a.temp_c !== "") keep("temp_c");
    if (a.feet === "warm" || a.feet === "cold") setFeet(a.feet);
    if (a.feeding === "good" || a.feeding === "poor") setFeeding(a.feeding);
    // lethargic: true / false only when it was said; null means "not mentioned", so leave the question alone.
    // A spoken "no" never replaces a "yes" the mother already tapped.
    if (a.lethargic === true) setSleepy("yes");
    else if (a.lethargic === false) setSleepy((cur) => (cur === "yes" ? "yes" : "no"));
    if (a.temp_c !== null && a.temp_c !== undefined && a.temp_c !== "") setTemp(String(a.temp_c));
  }

  // Start the transcription job, then ask every 2 s until it is COMPLETED (or FAILED, or 40 s have passed).
  async function transcribeInBackground(key) {
    const { job } = await api.voiceStart(key);
    const t0 = Date.now();
    setHeardFor(0);
    while (Date.now() - t0 < VOICE_MAX_MS) {
      await wait(VOICE_POLL_MS);
      if (!aliveRef.current) return null;
      setHeardFor(Math.round((Date.now() - t0) / 1000));
      const r = await api.voiceStatus(job);
      if (r.status === "COMPLETED") return r;
      if (r.status === "FAILED") throw new Error(r.error || "transcription failed");
    }
    throw new Error("transcription timed out");
  }

  async function toggleMic() {
    setMicMsg(null);
    if (rec === "recording") {
      clearTimeout(timerRef.current);
      recRef.current && recRef.current.stop();
      return;
    }
    if (rec === "processing") return;
    if (!navigator.mediaDevices || typeof MediaRecorder === "undefined") {
      setMicMsg({ hi: "इस फ़ोन में माइक नहीं चल रहा। नीचे टैप करके बताइए।", en: "The microphone does not work on this phone. Please tap your answers below." });
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mime = MediaRecorder.isTypeSupported("audio/webm") ? "audio/webm" : undefined;
      const mr = new MediaRecorder(stream, mime ? { mimeType: mime } : undefined);
      const chunks = [];
      mr.ondataavailable = (e) => e.data && e.data.size && chunks.push(e.data);
      mr.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop());
        setRec("processing");
        try {
          const blob = new Blob(chunks, { type: "audio/webm" });
          const { upload_url, key } = await api.voiceUploadUrl(babyId);
          await api.uploadAudio(upload_url, blob);
          const parsed = await transcribeInBackground(key);
          if (!parsed) return; // the page was closed while waiting
          setTranscript(parsed.transcript || "");
          applyAnswers(parsed.answers, parsed.confidence);
          setMicMsg(
            parsed.simulated
              ? { hi: "डेमो आवाज़ (MOCK): जवाब भर दिए गए। जाँच लीजिए।", en: "Demo voice (MOCK): answers filled in. Please check them." }
              : { hi: "जवाब भर दिए गए। एक बार जाँच लीजिए।", en: "Answers filled in. Please check them once." }
          );
        } catch (e) {
          setMicMsg({ hi: "आवाज़ समझ नहीं आई। नीचे टैप करके बताइए।", en: "We could not understand the voice. Please tap your answers below." });
        } finally {
          setRec("idle");
        }
      };
      recRef.current = mr;
      mr.start();
      setRec("recording");
      timerRef.current = setTimeout(() => mr.state === "recording" && mr.stop(), 12000);
    } catch (e) {
      setMicMsg({ hi: "माइक की अनुमति नहीं मिली। नीचे टैप करके बताइए।", en: "Microphone permission was not given. Please tap your answers below." });
      setRec("idle");
    }
  }

  async function submit() {
    setError(null);
    setBusy(true);
    stopSpeaking();
    try {
      const payload = {
        baby_id: babyId,
        feet: feet || "unknown",
        feeding: feeding || "unknown",
        lethargic: sleepy === "yes" ? true : sleepy === "no" ? false : null,
      };
      if (temp.trim() !== "") payload.temp_c = Number(temp.replace(",", "."));
      if (transcript) payload.transcript = transcript;
      if (Object.keys(voiceConf.current).length) payload.voice_confidence = { ...voiceConf.current };
      lastPayload.current = payload;
      setResult(await api.checkin(payload));
    } catch (e) {
      setError({ hi: "भेज नहीं पाए। दोबारा कोशिश कीजिए, या सीधे आशा दीदी को फ़ोन कीजिए।", en: "Could not send. Please try again, or call your ASHA didi directly." });
    } finally {
      setBusy(false);
    }
  }

  // "Please confirm": the mother taps the right answer on the result card and the check-in is sent again
  // with that field as a tap answer (confidence 1.0).
  async function confirmField(field, value) {
    const prev = lastPayload.current;
    if (!prev) return;
    const next = { ...prev, [field]: value };
    // The mother's tap is the answer now: do not resend the transcript, or the heard value could override it.
    delete next.transcript;
    delete next.transcript_words;
    if (next.voice_confidence) {
      next.voice_confidence = { ...next.voice_confidence };
      delete next.voice_confidence[field];
      if (!Object.keys(next.voice_confidence).length) delete next.voice_confidence;
    }
    delete voiceConf.current[field];
    if (field === "feet") setFeet(value);
    if (field === "feeding") setFeeding(value);
    if (field === "lethargic") setSleepy(value ? "yes" : "no");
    lastPayload.current = next;
    setResult(await api.checkin(next));
  }

  function reset() {
    voiceConf.current = {};
    lastPayload.current = null;
    setResult(null);
    setFeet(null);
    setFeeding(null);
    setSleepy(null);
    setTemp("");
    setTranscript("");
    setMicMsg(null);
  }

  const cold = tonight && tonight.cold_night;

  return (
    <div className="mother page-mother">
      <section className={`baby-head${cold ? " cold" : ""}`}>
        <div>
          <p className="eyebrow"><B hi="आज रात की जांच" en="Tonight's check" hiSub /></p>
          <h1>{baby ? baby.name : loadErr ? tx(loadErr.hi, loadErr.en) : "..."}</h1>
          {baby && (
            <p className="baby-meta">
              {tx("माँ", "Mother")}: {baby.mother_name}
              {row ? (en ? ` · ${row.age_days} days old` : ` · ${row.age_days} दिन का बच्चा`) : ""}
              {baby.birth_weight_g ? ` · ${(baby.birth_weight_g / 1000).toFixed(1)} kg` : ""}
            </p>
          )}
        </div>
        <div className="tonight-temp" aria-label={minC !== null ? tx(`आज रात का तापमान ${minC} डिग्री`, `Tonight's temperature ${minC} degrees`) : tx("तापमान", "Temperature")}>
          <span className="deg">{minC !== null ? `${Number(minC).toFixed(0)}°C` : "--"}</span>
          <small>{en ? "Tonight's low" : <>आज रात <br />Tonight's low</>}</small>
          {cold && <span className="badge cold-wave">{en ? "Cold night" : "ठंडी रात"}</span>}
        </div>
      </section>

      <p className="m-intro">
        {en ? (
          <>
            Answer 3 questions. Tap a picture or speak.
            <small className="hi-sub" lang="hi">3 सवालों के जवाब दीजिए। तस्वीर छुइए या बोलिए।</small>
          </>
        ) : (
          "3 सवालों के जवाब दीजिए। तस्वीर छुइए या बोलिए।"
        )}
      </p>

      <button type="button" className={`btn listen${listening ? " on" : ""}`} onClick={listen} aria-pressed={listening}>
        <SpeakerIcon size={36} />
        <span className="listen-text">
          {en ? (listening ? "Stop" : "Listen") : listening ? "रोकिए" : "सुनिए"}
          <small>{en ? (listening ? "रोकिए" : "to the questions, in Hindi") : listening ? "Stop" : "Listen to the questions"}</small>
        </span>
      </button>

      <Question
        n={1}
        title="बच्चे के पैर छूकर देखिए"
        sub="Touch the baby's feet: warm or cold?"
        value={feet}
        onChange={tapped("feet", setFeet)}
        options={[
          { value: "warm", tone: "warm", label: "गर्म", en: "Warm", enBig: "Warm", icon: <FootIcon warm /> },
          { value: "cold", tone: "cold", label: "ठंडे", en: "Cold", enBig: "Cold", icon: <FootIcon warm={false} /> },
        ]}
      />
      <Question
        n={2}
        title="बच्चा ठीक से दूध पी रहा है?"
        sub="Is the baby feeding well?"
        value={feeding}
        onChange={tapped("feeding", setFeeding)}
        options={[
          { value: "good", tone: "good", label: "हाँ, ठीक से", en: "Good", enBig: "Yes, feeding well", icon: <BottleIcon good /> },
          { value: "poor", tone: "bad", label: "नहीं, कम पी रहा", en: "Poor", enBig: "No, feeding poorly", icon: <BottleIcon good={false} /> },
        ]}
      />
      <Question
        n={3}
        title="बच्चा बहुत सुस्त है, जागता नहीं?"
        sub="Very sleepy or hard to wake?"
        value={sleepy}
        onChange={tapped("lethargic", setSleepy)}
        options={[
          { value: "no", tone: "good", label: "नहीं", en: "No", icon: <SleepIcon sleepy={false} /> },
          { value: "yes", tone: "bad", label: "हाँ", en: "Yes", icon: <SleepIcon sleepy /> },
        ]}
      />

      <section className="qcard temp-card">
        <label htmlFor="temp">
          {en ? "Thermometer reading, optional" : "थर्मामीटर से तापमान (चाहें तो)"}
          <small lang={en ? "hi" : undefined}>{en ? "थर्मामीटर से तापमान (चाहें तो)" : "Thermometer reading, optional"}</small>
        </label>
        <div className="temp-row">
          <input
            id="temp"
            type="number"
            inputMode="decimal"
            step="0.1"
            min="25"
            max="45"
            placeholder="36.8"
            value={temp}
            onChange={(e) => {
              delete voiceConf.current.temp_c;
              setTemp(e.target.value);
            }}
          />
          <span>°C</span>
        </div>
      </section>

      <section className="mic-card">
        <button
          type="button"
          className={`mic${rec === "recording" ? " recording" : ""}`}
          onClick={toggleMic}
          disabled={rec === "processing"}
          aria-pressed={rec === "recording"}
          aria-label={rec === "recording" ? tx("रिकॉर्डिंग रोकिए", "Stop recording") : tx("बोलकर बताइए", "Speak your answers")}
        >
          <MicIcon size={34} />
        </button>
        <div className="mic-text">
          <strong>
            {rec === "recording"
              ? tx("बोलिए... पूरा होने पर दोबारा दबाइए", "Speak now... press again when done")
              : rec === "processing"
                ? tx("सुन रहे हैं...", "Listening...")
                : tx("बोलकर बताइए", "Speak your answers")}
          </strong>
          <small>
            {rec === "processing"
              ? heardFor >= 10
                ? tx("थोड़ा समय लग रहा है, कृपया रुकिए।", "This is taking a little longer, please wait.")
                : tx("एक पल रुकिए", "One moment")
              : tx("हिंदी में बोलना सबसे अच्छा है। टैप भी कर सकते हैं।", "Hindi works best. You can also tap.")}
          </small>
          {micMsg && <span className="mic-msg" role="status">{tx(micMsg.hi, micMsg.en)}</span>}
          {transcript && <q className="transcript" lang="hi">{transcript}</q>}
        </div>
      </section>

      {error && <p className="error" role="alert">{tx(error.hi, error.en)}</p>}

      <button type="button" className="btn primary big" onClick={submit} disabled={busy || rec !== "idle"}>
        {en ? (busy ? "Sending..." : "Send check-in") : busy ? "भेज रहे हैं..." : "जांच भेजिए"}
        <small lang={en ? "hi" : undefined}>{en ? "जांच भेजिए" : "Send check-in"}</small>
      </button>

      {result && <ResultCard result={result} babyName={baby && baby.name} onClose={reset} onConfirm={confirmField} />}
    </div>
  );
}
