import { useEffect, useRef, useState } from "react";
import { api } from "../api.js";
import { speak, stopSpeaking } from "../hooks.js";
import { FootIcon, BottleIcon, SleepIcon, MicIcon, SpeakerIcon } from "../components/Icons.jsx";
import ResultCard from "../components/ResultCard.jsx";

// Voice answers are transcribed in the background: the API returns a job at once and we poll it.
const VOICE_POLL_MS = 2000;
const VOICE_MAX_MS = 40000;
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

const PROMPT_FALLBACK =
  "नमस्ते। आज रात बहुत ठंड है। बच्चे के पैर छूकर देखिए, गर्म हैं या ठंडे? बच्चा ठीक से दूध पी रहा है? चाहें तो थर्मामीटर से तापमान भी देखिए।";

function Question({ n, title, sub, value, onChange, options }) {
  return (
    <section className="qcard" aria-labelledby={`q${n}`}>
      <h3 id={`q${n}`}>
        <span className="qnum">{n}</span>
        <span>
          {title}
          <small>{sub}</small>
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
            <span className="opt-label">{o.label}</span>
            <small>{o.en}</small>
          </button>
        ))}
      </div>
    </section>
  );
}

export default function Mother({ babyId }) {
  const [baby, setBaby] = useState(null);
  const [tonight, setTonight] = useState(null);
  const [loadErr, setLoadErr] = useState("");
  const [feet, setFeet] = useState(null);
  const [feeding, setFeeding] = useState(null);
  const [sleepy, setSleepy] = useState(null);
  const [temp, setTemp] = useState("");
  const [transcript, setTranscript] = useState("");
  const [rec, setRec] = useState("idle"); // idle | recording | processing
  const [micMsg, setMicMsg] = useState("");
  const [listening, setListening] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const audioRef = useRef(null);
  const recRef = useRef(null);
  const timerRef = useRef(null);
  const aliveRef = useRef(true);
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
        if (live) setLoadErr("जानकारी नहीं मिली। इंटरनेट देखिए।");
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

  function applyAnswers(a) {
    if (!a) return;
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
    setMicMsg("");
    if (rec === "recording") {
      clearTimeout(timerRef.current);
      recRef.current && recRef.current.stop();
      return;
    }
    if (rec === "processing") return;
    if (!navigator.mediaDevices || typeof MediaRecorder === "undefined") {
      setMicMsg("इस फ़ोन में माइक नहीं चल रहा। नीचे टैप करके बताइए।");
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
          applyAnswers(parsed.answers);
          setMicMsg(parsed.simulated ? "डेमो आवाज़ (MOCK): जवाब भर दिए गए। जाँच लीजिए।" : "जवाब भर दिए गए। एक बार जाँच लीजिए।");
        } catch (e) {
          setMicMsg("आवाज़ समझ नहीं आई। नीचे टैप करके बताइए।");
        } finally {
          setRec("idle");
        }
      };
      recRef.current = mr;
      mr.start();
      setRec("recording");
      timerRef.current = setTimeout(() => mr.state === "recording" && mr.stop(), 12000);
    } catch (e) {
      setMicMsg("माइक की अनुमति नहीं मिली। नीचे टैप करके बताइए।");
      setRec("idle");
    }
  }

  async function submit() {
    setError("");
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
      setResult(await api.checkin(payload));
    } catch (e) {
      setError("भेज नहीं पाए। दोबारा कोशिश कीजिए, या सीधे आशा दीदी को फ़ोन कीजिए।");
    } finally {
      setBusy(false);
    }
  }

  function reset() {
    setResult(null);
    setFeet(null);
    setFeeding(null);
    setSleepy(null);
    setTemp("");
    setTranscript("");
    setMicMsg("");
  }

  const cold = tonight && tonight.cold_night;

  return (
    <div className="mother">
      <section className={`baby-head${cold ? " cold" : ""}`}>
        <div>
          <p className="eyebrow">आज रात की जांच <small>Tonight's check</small></p>
          <h1>{baby ? baby.name : loadErr || "..."}</h1>
          {baby && (
            <p className="baby-meta">
              माँ: {baby.mother_name}
              {row ? ` · ${row.age_days} दिन का बच्चा` : ""}
              {baby.birth_weight_g ? ` · ${(baby.birth_weight_g / 1000).toFixed(1)} kg` : ""}
            </p>
          )}
        </div>
        <div className="tonight-temp" aria-label={minC !== null ? `आज रात का तापमान ${minC} डिग्री` : "तापमान"}>
          <span className="deg">{minC !== null ? `${Number(minC).toFixed(0)}°C` : "--"}</span>
          <small>आज रात <br />Tonight's low</small>
          {cold && <span className="badge cold-wave">ठंडी रात</span>}
        </div>
      </section>

      <button type="button" className={`btn listen${listening ? " on" : ""}`} onClick={listen} aria-pressed={listening}>
        <SpeakerIcon size={36} />
        <span className="listen-text">
          {listening ? "रोकिए" : "सुनिए"}
          <small>{listening ? "Stop" : "Listen to the questions"}</small>
        </span>
      </button>

      <Question
        n={1}
        title="बच्चे के पैर छूकर देखिए"
        sub="Touch the baby's feet: warm or cold?"
        value={feet}
        onChange={setFeet}
        options={[
          { value: "warm", tone: "warm", label: "गर्म", en: "Warm", icon: <FootIcon warm /> },
          { value: "cold", tone: "cold", label: "ठंडे", en: "Cold", icon: <FootIcon warm={false} /> },
        ]}
      />
      <Question
        n={2}
        title="बच्चा ठीक से दूध पी रहा है?"
        sub="Is the baby feeding well?"
        value={feeding}
        onChange={setFeeding}
        options={[
          { value: "good", tone: "good", label: "हाँ, ठीक से", en: "Good", icon: <BottleIcon good /> },
          { value: "poor", tone: "bad", label: "नहीं, कम पी रहा", en: "Poor", icon: <BottleIcon good={false} /> },
        ]}
      />
      <Question
        n={3}
        title="बच्चा बहुत सुस्त है, जागता नहीं?"
        sub="Very sleepy or hard to wake?"
        value={sleepy}
        onChange={setSleepy}
        options={[
          { value: "no", tone: "good", label: "नहीं", en: "No", icon: <SleepIcon sleepy={false} /> },
          { value: "yes", tone: "bad", label: "हाँ", en: "Yes", icon: <SleepIcon sleepy /> },
        ]}
      />

      <section className="qcard temp-card">
        <label htmlFor="temp">
          थर्मामीटर से तापमान (चाहें तो)
          <small>Thermometer reading, optional</small>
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
            onChange={(e) => setTemp(e.target.value)}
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
          aria-label={rec === "recording" ? "रिकॉर्डिंग रोकिए" : "बोलकर बताइए"}
        >
          <MicIcon size={34} />
        </button>
        <div className="mic-text">
          <strong>
            {rec === "recording" ? "बोलिए... पूरा होने पर दोबारा दबाइए" : rec === "processing" ? "सुन रहे हैं..." : "बोलकर बताइए"}
          </strong>
          <small>
            {rec === "processing"
              ? heardFor >= 10
                ? "Listening to your answer. This is taking a little longer, please wait."
                : "Listening to your answer, one moment"
              : "Or just speak your answer in Hindi"}
          </small>
          {micMsg && <span className="mic-msg" role="status">{micMsg}</span>}
          {transcript && <q className="transcript">{transcript}</q>}
        </div>
      </section>

      {error && <p className="error" role="alert">{error}</p>}

      <button type="button" className="btn primary big" onClick={submit} disabled={busy || rec !== "idle"}>
        {busy ? "भेज रहे हैं..." : "जांच भेजिए"}
        <small>Send check-in</small>
      </button>
      <p className="disclaimer">यह डॉक्टर की सलाह नहीं है</p>

      {result && <ResultCard result={result} babyName={baby && baby.name} onClose={reset} />}
    </div>
  );
}
