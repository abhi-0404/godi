import { useEffect, useMemo, useRef, useState } from "react";
import { api, MOCK } from "../api.js";
import MapView, { MARKER_COLORS } from "../components/MapView.jsx";
import { B, useLang } from "../lang.jsx";
import "../styles/home-mother.css";

const MONTHS = ["जन", "फ़र", "मार्च", "अप्रै", "मई", "जून", "जुला", "अग", "सित", "अक्टू", "नव", "दिस"];

const MONTHS_EN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

function fmt(iso, en = false) {
  const [, m, d] = iso.split("-").map(Number);
  return `${d} ${(en ? MONTHS_EN : MONTHS)[m - 1]}`;
}

const highCount = (n) => (n.high ? n.high.length : n.red || 0);

export default function Replay() {
  const { en, tx } = useLang();
  const [start, setStart] = useState("2024-01-01");
  const [end, setEnd] = useState("2024-01-20");
  const [nights, setNights] = useState(null);
  const [simulated, setSimulated] = useState(false);
  const [babies, setBabies] = useState([]);
  const [idx, setIdx] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null); // {hi, en}
  const timer = useRef(null);

  async function run() {
    setLoading(true);
    setError(null);
    setPlaying(false);
    try {
      const r = await api.replay(start, end);
      setNights(r.nights || []);
      setSimulated(!!r.simulated);
      setIdx(0);
    } catch (e) {
      const why = String(e.message || e);
      setError({ hi: "रीप्ले नहीं चल पाया: " + why, en: "The replay could not run: " + why });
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
    <div className="replay page-replay">
      <section className="banner">
        <div className="banner-main">
          <div>
            <p className="eyebrow"><B hi="पिछली सर्दी फिर से" en="Replay last winter" hiSub /></p>
            <h1><B hi="अगर गोदी तब होता..." en="If Godi had been there..." hiSub /></h1>
            <p className="banner-help">
              {tx(
                "पिछली सर्दी की तारीख़ें चुनिए और रीप्ले चलाइए दबाइए। लाल निशान वे बच्चे हैं जिन्हें गोदी उस रात चिह्नित करता।",
                "Pick dates from last winter and press Run replay. Red markers are babies Godi would have flagged that night."
              )}
            </p>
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
            <B hi="शुरू" en="From" />
            <input type="date" value={start} max={end} onChange={(e) => setStart(e.target.value)} />
          </label>
          <label>
            <B hi="अंत" en="To" />
            <input type="date" value={end} min={start} onChange={(e) => setEnd(e.target.value)} />
          </label>
          <button type="submit" className="btn primary" disabled={loading}>
            {en ? (loading ? "Running..." : "Run replay") : loading ? "चल रहा है..." : "रीप्ले चलाइए"}
            <small lang={en ? "hi" : undefined}>{en ? "रीप्ले चलाइए" : "Run replay"}</small>
          </button>
        </form>
      </section>

      {error && (
        <p className="error" role="alert">
          {tx(error.hi, error.en)}{" "}
          <button type="button" className="btn tiny" onClick={run}><B hi="दोबारा कोशिश" en="Try again" /></button>
        </p>
      )}

      {loading && !nights && (
        <div role="status" aria-live="polite">
          <div className="skel rp-skel" aria-hidden="true" />
          <p className="rp-status">{tx("हर रात की जाँच हो रही है...", "Checking every night in this range...")}</p>
        </div>
      )}

      {nights && nights.length === 0 && !loading && !error && (
        <p className="rp-empty" role="status">
          {tx("इन तारीख़ों के लिए कोई रात नहीं मिली। दूसरी तारीख़ें चुनिए।", "No nights found for these dates. Try a different range.")}
        </p>
      )}

      {stats && nights.length > 0 && (
        <section className={`headline${loading ? " busy" : ""}`} aria-live="polite">
          {en ? (
            <>
              <p className="big">
                Godi would have flagged <b>{stats.flagged}</b> high-risk night{stats.flagged === 1 ? "" : "s"} for this village
              </p>
              <p className="eng">
                {stats.cold} cold nights between {fmt(nights[0].date, true)} and {fmt(nights[nights.length - 1].date, true)}
                <span lang="hi"> · गोदी इस गाँव में {stats.flagged} रातों को चेतावनी देता</span>
              </p>
              <p className="rp-peak">Worst night: {stats.peak} {stats.peak === 1 ? "baby" : "babies"} flagged at once. Tap a bar below to see any night.</p>
            </>
          ) : (
            <>
              <p className="big">
                गोदी इस गाँव में <b>{stats.flagged}</b> रातों को ज़्यादा जोखिम वाले बच्चों की चेतावनी देता
              </p>
              <p className="eng">
                Godi would have flagged <b>{stats.flagged}</b> high-risk night{stats.flagged === 1 ? "" : "s"} for this village
                ({stats.cold} cold nights, {fmt(nights[0].date)} to {fmt(nights[nights.length - 1].date)})
              </p>
              <p className="rp-peak">सबसे ख़राब रात: एक साथ {stats.peak} बच्चे चिह्नित। किसी भी रात को देखने के लिए नीचे की पट्टी छुइए।</p>
            </>
          )}
          {(simulated || MOCK) && (
            <p className="sim">
              {en ? (
                <>{MOCK ? "MOCK: temperatures are fabricated (demo)." : "Simulated data."} <small>Temperatures are fabricated in mock mode.</small></>
              ) : (
                <>{MOCK ? "MOCK: तापमान बनावटी हैं (demo)।" : "सिम्युलेटेड डेटा।"} <small>Temperatures are fabricated in mock mode.</small></>
              )}
            </p>
          )}
        </section>
      )}

      {nights && nights.length > 0 && (
        <section className="timeline" aria-label={tx("रात-दर-रात न्यूनतम तापमान (Night by night minimum temperature)", "Night by night minimum temperature")}>
          <div className="timeline-head">
            <button type="button" className={`btn play${playing ? " on" : ""}`} onClick={togglePlay} aria-pressed={playing}>
              {en ? (playing ? "Pause" : "Play nights") : playing ? "रोकिए" : "चलाइए"}
              <small lang={en ? "hi" : undefined}>{en ? (playing ? "रोकिए" : "चलाइए") : playing ? "Pause" : "Play nights"}</small>
            </button>
            {night && (
              <div className="night-detail" role="status">
                <b>{fmt(night.date, en)}</b>
                <span className={night.cold_night ? "cold-t" : ""}>{Number(night.min_c).toFixed(1)}°C</span>
                {night.cold_night && <span className="badge cold-wave">{tx("ठंडी रात", "Cold night")}</span>}
                <span className={`hi-count${highCount(night) ? " on" : ""}`}>
                  {en ? (
                    <>{highCount(night)} {highCount(night) === 1 ? "baby" : "babies"} at high risk</>
                  ) : (
                    <>{highCount(night)} बच्चे ज़्यादा जोखिम में <small>high-risk</small></>
                  )}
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
                  aria-label={
                    en
                      ? `${fmt(n.date, true)}: ${Number(n.min_c).toFixed(1)} degrees, ${highCount(n)} babies at high risk`
                      : `${fmt(n.date)}: ${Number(n.min_c).toFixed(1)} डिग्री, ${highCount(n)} बच्चे ज़्यादा जोखिम में`
                  }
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
            <li><i style={{ background: "#2f6fd0" }} /> {tx("ठंडी रात (10°C या कम)", "Cold night (10°C or below)")}</li>
            <li><i style={{ background: "#e8b27a" }} /> {tx("सामान्य रात", "Normal night")}</li>
            <li><i style={{ background: MARKER_COLORS.high, borderRadius: "50%" }} /> {tx("ऊपर की संख्या: ज़्यादा जोखिम वाले बच्चे", "Number on top: babies at high risk")}</li>
          </ul>
        </section>
      )}

      <section className="replay-map">
        <div className="map-box tall">
          <MapView markers={markers} />
        </div>
        <p className="muted center"><B hi="लाल निशान: उस रात ज़्यादा जोखिम वाले बच्चे" en="Red marker: babies at high risk that night" /></p>
      </section>
    </div>
  );
}
