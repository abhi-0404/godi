import { useEffect, useMemo, useRef, useState } from "react";
import { api, MOCK } from "../api.js";
import MapView, { MARKER_COLORS } from "../components/MapView.jsx";

const MONTHS = ["जन", "फ़र", "मार्च", "अप्रै", "मई", "जून", "जुला", "अग", "सित", "अक्टू", "नव", "दिस"];

function fmt(iso) {
  const [, m, d] = iso.split("-").map(Number);
  return `${d} ${MONTHS[m - 1]}`;
}

const highCount = (n) => (n.high ? n.high.length : n.red || 0);

export default function Replay() {
  const [start, setStart] = useState("2024-01-01");
  const [end, setEnd] = useState("2024-01-20");
  const [nights, setNights] = useState(null);
  const [simulated, setSimulated] = useState(false);
  const [babies, setBabies] = useState([]);
  const [idx, setIdx] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const timer = useRef(null);

  async function run() {
    setLoading(true);
    setError("");
    setPlaying(false);
    try {
      const r = await api.replay(start, end);
      setNights(r.nights || []);
      setSimulated(!!r.simulated);
      setIdx(0);
    } catch (e) {
      setError("रीप्ले नहीं चल पाया: " + String(e.message || e));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    run();
    api.tonight("A1").then((t) => setBabies(t.babies)).catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (!playing || !nights) return undefined;
    timer.current = setInterval(() => {
      setIdx((i) => {
        if (i >= nights.length - 1) {
          setPlaying(false);
          return i;
        }
        return i + 1;
      });
    }, 900);
    return () => clearInterval(timer.current);
  }, [playing, nights]);

  const stats = useMemo(() => {
    if (!nights) return null;
    const flagged = nights.filter((n) => n.cold_night && highCount(n) > 0);
    const cold = nights.filter((n) => n.cold_night);
    const temps = nights.map((n) => n.min_c);
    return {
      flagged: flagged.length,
      cold: cold.length,
      lo: Math.min(...temps),
      hi: Math.max(...temps),
      peak: Math.max(0, ...nights.map(highCount)),
    };
  }, [nights]);

  const night = nights && nights[idx];
  const highSet = new Set((night && night.high) || []);

  const markers = babies.map((b) => ({
    id: b.baby_id,
    lat: b.lat,
    lon: b.lon,
    color: highSet.has(b.baby_id) ? MARKER_COLORS.high : MARKER_COLORS.neutral,
    pulse: highSet.has(b.baby_id) && night && night.cold_night,
    title: b.name,
  }));

  function togglePlay() {
    if (!nights || nights.length === 0) return;
    if (!playing && idx >= nights.length - 1) setIdx(0);
    setPlaying((p) => !p);
  }

  const range = stats ? Math.max(1, stats.hi - Math.min(stats.lo, 0)) : 1;
  const floor = stats ? Math.min(stats.lo, 0) : 0;

  return (
    <div className="replay">
      <section className="banner">
        <div className="banner-main">
          <div>
            <p className="eyebrow">पिछली सर्दी फिर से <small>Replay last winter</small></p>
            <h1>अगर गोदी तब होता... <small>If Godi had been there</small></h1>
          </div>
        </div>
        <form
          className="range"
          onSubmit={(e) => {
            e.preventDefault();
            run();
          }}
        >
          <label>
            शुरू <small>From</small>
            <input type="date" value={start} max={end} onChange={(e) => setStart(e.target.value)} />
          </label>
          <label>
            अंत <small>To</small>
            <input type="date" value={end} min={start} onChange={(e) => setEnd(e.target.value)} />
          </label>
          <button type="submit" className="btn primary" disabled={loading}>
            {loading ? "चल रहा है..." : "रीप्ले चलाइए"}
            <small>Run replay</small>
          </button>
        </form>
      </section>

      {error && <p className="error" role="alert">{error}</p>}

      {stats && (
        <section className="headline" aria-live="polite">
          <p className="big">
            गोदी इस गाँव में <b>{stats.flagged}</b> रातों को ज़्यादा जोखिम वाले बच्चों की चेतावनी देता
          </p>
          <p className="eng">
            Godi would have flagged <b>{stats.flagged}</b> high-risk night{stats.flagged === 1 ? "" : "s"} for this village
            ({stats.cold} cold nights, {fmt(nights[0].date)} to {fmt(nights[nights.length - 1].date)})
          </p>
          {(simulated || MOCK) && (
            <p className="sim">
              {MOCK ? "MOCK: तापमान बनावटी हैं (demo)।" : "सिम्युलेटेड डेटा।"} <small>Temperatures are fabricated in mock mode.</small>
            </p>
          )}
        </section>
      )}

      {nights && nights.length > 0 && (
        <section className="timeline" aria-label="रात-दर-रात न्यूनतम तापमान (Night by night minimum temperature)">
          <div className="timeline-head">
            <button type="button" className={`btn play${playing ? " on" : ""}`} onClick={togglePlay} aria-pressed={playing}>
              {playing ? "रोकिए" : "चलाइए"}
              <small>{playing ? "Pause" : "Play nights"}</small>
            </button>
            {night && (
              <div className="night-detail" role="status">
                <b>{fmt(night.date)}</b>
                <span className={night.cold_night ? "cold-t" : ""}>{Number(night.min_c).toFixed(1)}°C</span>
                {night.cold_night && <span className="badge cold-wave">ठंडी रात</span>}
                <span className={`hi-count${highCount(night) ? " on" : ""}`}>
                  {highCount(night)} बच्चे ज़्यादा जोखिम में <small>high-risk</small>
                </span>
              </div>
            )}
          </div>
          <div className="bars" role="list">
            {nights.map((n, i) => {
              const h = 10 + ((n.min_c - floor) / range) * 85;
              return (
                <button
                  key={n.date}
                  type="button"
                  role="listitem"
                  className={`bar${n.cold_night ? " cold" : ""}${i === idx ? " active" : ""}`}
                  onClick={() => {
                    setPlaying(false);
                    setIdx(i);
                  }}
                  aria-label={`${fmt(n.date)}: ${Number(n.min_c).toFixed(1)} डिग्री, ${highCount(n)} बच्चे ज़्यादा जोखिम में`}
                  aria-current={i === idx ? "true" : undefined}
                >
                  <span className="bar-hi">{highCount(n) > 0 ? highCount(n) : ""}</span>
                  <span className="bar-fill" style={{ height: `${h}%` }} />
                  <span className="bar-t">{Number(n.min_c).toFixed(0)}°</span>
                  <span className="bar-d">{n.date.slice(8)}</span>
                </button>
              );
            })}
          </div>
          <ul className="legend">
            <li><i style={{ background: "#2f6fd0" }} /> ठंडी रात (10°C या कम)</li>
            <li><i style={{ background: "#e8b27a" }} /> सामान्य रात</li>
            <li><i style={{ background: MARKER_COLORS.high, borderRadius: "50%" }} /> ऊपर की संख्या: ज़्यादा जोखिम वाले बच्चे</li>
          </ul>
        </section>
      )}

      <section className="replay-map">
        <div className="map-box tall">
          <MapView markers={markers} />
        </div>
        <p className="muted center">लाल निशान: उस रात ज़्यादा जोखिम वाले बच्चे <small>Red = high-risk that night</small></p>
      </section>
    </div>
  );
}
