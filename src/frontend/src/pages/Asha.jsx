import { useEffect, useMemo, useRef, useState } from "react";
import { api, MOCK, resetDemo } from "../api.js";
import { usePolling, useNow } from "../hooks.js";
import MapView, { MARKER_COLORS } from "../components/MapView.jsx";
import Confidence from "../components/Confidence.jsx";

const BAND_HI = { high: "ज़्यादा जोखिम", medium: "मध्यम", low: "कम" };
const BAND_EN = { high: "High", medium: "Medium", low: "Low" };
const STATUS_HI = { GREEN: "हरा", YELLOW: "पीला", RED: "लाल" };

function statusOf(row) {
  const ls = row.latest_status;
  if (!ls) return null;
  return typeof ls === "string" ? ls : ls.status || null;
}

export function ago(iso, now) {
  const s = Math.max(0, Math.floor((now - Date.parse(iso)) / 1000));
  if (Number.isNaN(s)) return "";
  if (s < 60) return `${s} सेकंड पहले`;
  const m = Math.floor(s / 60);
  if (m < 60) return `${m} मिनट ${String(s % 60).padStart(2, "0")} सेकंड पहले`;
  return `${Math.floor(m / 60)} घंटे ${m % 60} मिनट पहले`;
}

function AlertCard({ alert, row, now, onVisit, busy }) {
  const escalated = alert.status === "escalated";
  const name = alert.baby_name || (row && row.name) || alert.baby_id;
  const mother = alert.mother_name || (row && row.mother_name);
  const reasons = alert.reasons_hi || (row && row.reasons_hi) || [];
  return (
    <article className={`alert-card${escalated ? " escalated" : ""}`}>
      <div className="alert-top">
        <span className="pulse-dot" aria-hidden="true" />
        <strong>{name}</strong>
        {mother && <span className="muted">माँ: {mother}</span>}
        <span className="alert-time">{ago(alert.started_at, now)}</span>
      </div>
      <p className="alert-line">
        लाल अलर्ट: {reasons.length ? reasons.slice(0, 2).join(", ") : "खतरे के संकेत"}
      </p>
      {escalated && <p className="alert-esc">समय पर जवाब नहीं मिला: ANM (कविता) को भेजा गया <small>Escalated to ANM</small></p>}
      <div className="alert-actions">
        <button type="button" className="btn good" disabled={busy} onClick={() => onVisit(alert.baby_id, "warm")}>
          देखा, बच्चा गर्म है <small>Visited, warm</small>
        </button>
        <button type="button" className="btn outline" disabled={busy} onClick={() => onVisit(alert.baby_id, "referred")}>
          रेफर किया <small>Referred</small>
        </button>
      </div>
    </article>
  );
}

function BabyCard({ row, selected, flash, onSelect, onVisit, busy, hasAlert }) {
  const st = statusOf(row);
  const done = row.state === "visited" || row.state === "referred";
  const cls = ["baby-card", row.band, done ? "done" : "", flash ? "flash" : "", selected ? "selected" : "", hasAlert ? "has-alert" : ""]
    .filter(Boolean)
    .join(" ");
  return (
    <article className={cls} onClick={() => onSelect(row.baby_id)} id={`card-${row.baby_id}`}>
      <div className="bc-head">
        <div>
          <h3>{row.name}</h3>
          <p className="muted">
            माँ: {row.mother_name} · {row.age_days} दिन · {(row.birth_weight_g / 1000).toFixed(2).replace(/0$/, "")} kg
          </p>
        </div>
        <span className={`band-pill ${row.band}`}>
          {BAND_HI[row.band]} <small>{BAND_EN[row.band]}</small>
        </span>
      </div>

      <div className="chips">
        {row.preterm && <span className="chip warn">समय से पहले जन्म</span>}
        {row.house_type === "kachha" && <span className="chip warn">कच्चा घर</span>}
        {st ? (
          <span className={`chip st-${st.toLowerCase()}`}>आखिरी जांच: {STATUS_HI[st]}</span>
        ) : (
          <span className="chip">आज जांच नहीं हुई</span>
        )}
        {done && (
          <span className="chip st-green">
            {row.state === "referred" ? "रेफर किया गया" : "देखा, बच्चा गर्म"}
          </span>
        )}
      </div>

      <div className="score" role="img" aria-label={`जोखिम स्कोर ${row.score} में से 100`}>
        <div className="score-bar">
          <span style={{ width: `${row.score}%` }} />
        </div>
        <b>{row.score}</b>
      </div>

      {row.reasons_hi && row.reasons_hi.length > 0 && (
        <ul className="bc-reasons">
          {row.reasons_hi.map((r) => (
            <li key={r}>{r}</li>
          ))}
        </ul>
      )}

      <div className="bc-actions">
        <button
          type="button"
          className="btn good"
          disabled={busy || row.state === "visited"}
          onClick={(e) => {
            e.stopPropagation();
            onVisit(row.baby_id, "warm");
          }}
        >
          देखा, बच्चा गर्म है <small>Visited, warm</small>
        </button>
        <button
          type="button"
          className="btn outline"
          disabled={busy || row.state === "referred"}
          onClick={(e) => {
            e.stopPropagation();
            onVisit(row.baby_id, "referred");
          }}
        >
          रेफर किया <small>Referred</small>
        </button>
      </div>
    </article>
  );
}

export default function Asha() {
  const { data, error, loading, refresh, setData } = usePolling(
    async () => {
      const [tonight, al] = await Promise.all([api.tonight("A1"), api.alerts("A1")]);
      return { tonight, alerts: (al && al.alerts) || [] };
    },
    5000,
    []
  );
  const now = useNow(1000);
  const [selected, setSelected] = useState(null);
  const [busyId, setBusyId] = useState(null);
  const [sweeping, setSweeping] = useState(false);
  const [toast, setToast] = useState("");
  const [flash, setFlash] = useState({});
  const seenAlerts = useRef(null);

  const tonight = data && data.tonight;
  const alerts = (data && data.alerts) || [];
  const rows = useMemo(
    () => (tonight ? [...tonight.babies].sort((a, b) => b.score - a.score || a.age_days - b.age_days) : []),
    [tonight]
  );
  const openAlerts = alerts.filter((a) => a.status === "open" || a.status === "escalated");
  const openIds = new Set(openAlerts.map((a) => a.baby_id));
  const byId = useMemo(() => Object.fromEntries(rows.map((r) => [r.baby_id, r])), [rows]);

  const counts = rows.reduce((c, r) => ({ ...c, [r.band]: (c[r.band] || 0) + 1 }), {});
  const visitedCount = rows.filter((r) => r.state === "visited" || r.state === "referred").length;

  // New RED alert arrives: tell the ASHA (title flash + toast).
  useEffect(() => {
    const ids = openAlerts.map((a) => a.alert_id || a.id).join(",");
    if (seenAlerts.current !== null && ids !== seenAlerts.current) {
      const fresh = openAlerts.filter((a) => !seenAlerts.current.split(",").includes(a.alert_id || a.id));
      if (fresh.length) {
        const b = byId[fresh[0].baby_id];
        say(`नया लाल अलर्ट: ${(b && b.name) || fresh[0].baby_id}`);
      }
    }
    seenAlerts.current = ids;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [openAlerts.map((a) => a.alert_id || a.id).join(",")]);

  function say(msg) {
    setToast(msg);
    setTimeout(() => setToast(""), 4000);
  }

  async function visit(babyId, outcome) {
    setBusyId(babyId);
    try {
      const r = await api.visit(babyId, outcome);
      const state = (r && r.state) || (outcome === "referred" ? "referred" : "visited");
      setData((d) =>
        d
          ? {
              tonight: { ...d.tonight, babies: d.tonight.babies.map((b) => (b.baby_id === babyId ? { ...b, state } : b)) },
              alerts: d.alerts.map((a) => (a.baby_id === babyId && a.status !== "acked" ? { ...a, status: "acked" } : a)),
            }
          : d
      );
      setFlash((f) => ({ ...f, [babyId]: true }));
      setTimeout(() => setFlash((f) => ({ ...f, [babyId]: false })), 1600);
      say(outcome === "referred" ? "रेफर दर्ज हुआ" : "दर्ज हुआ: बच्चा गर्म है");
      refresh();
    } catch (e) {
      say("दर्ज नहीं हुआ, दोबारा कोशिश कीजिए");
    } finally {
      setBusyId(null);
    }
  }

  async function runSweep() {
    setSweeping(true);
    try {
      const t = await api.sweep();
      setData((d) => ({ tonight: t, alerts: d ? d.alerts : [] }));
      say("शाम 6 बजे की जांच पूरी हुई: सूची अपडेट हो गई");
    } catch (e) {
      say("जांच नहीं चल पाई");
    } finally {
      setSweeping(false);
    }
  }

  function select(id) {
    setSelected(id);
    const el = document.getElementById(`card-${id}`);
    if (el) el.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  const markers = rows.map((r) => {
    let color = MARKER_COLORS[r.band] || MARKER_COLORS.neutral;
    if (r.state === "visited") color = MARKER_COLORS.visited;
    if (r.state === "referred") color = "#6a5acd";
    return {
      id: r.baby_id,
      lat: r.lat,
      lon: r.lon,
      color,
      pulse: openIds.has(r.baby_id),
      title: `${r.name} (${r.score})`,
    };
  });

  const min = tonight ? tonight.forecast_min_c : null;

  return (
    <div className="asha">
      <section className="banner">
        <div className="banner-main">
          <div>
            <p className="eyebrow">रामपुर (डेमो), बहराइच</p>
            <h1>आज रात की सूची <small>Tonight's list</small></h1>
          </div>
          <div className="banner-temp">
            <span className="deg">{min !== null && min !== undefined ? `${Number(min).toFixed(0)}°C` : "--"}</span>
            <small>आज रात का<br />न्यूनतम</small>
            {tonight && tonight.cold_night && <span className="badge cold-wave">ठंडी रात <small>Cold night</small></span>}
          </div>
        </div>
        {tonight && tonight.confidence && <Confidence confidence={tonight.confidence} />}
        <div className="banner-row">
          <div className="counts" role="list" aria-label="जोखिम की गिनती">
            <span className="count high" role="listitem"><b>{counts.high || 0}</b> ज़्यादा <small>High</small></span>
            <span className="count medium" role="listitem"><b>{counts.medium || 0}</b> मध्यम <small>Medium</small></span>
            <span className="count low" role="listitem"><b>{counts.low || 0}</b> कम <small>Low</small></span>
            <span className="count seen" role="listitem"><b>{visitedCount}</b> देखे गए <small>Visited</small></span>
          </div>
          <div className="banner-actions">
            <button type="button" className="btn primary" onClick={runSweep} disabled={sweeping}>
              {sweeping ? "जांच चल रही है..." : "शाम 6 बजे की जांच चलाएँ"}
              <small>Run 6 PM sweep</small>
            </button>
            {MOCK && (
              <button
                type="button"
                className="btn tiny"
                onClick={() => {
                  resetDemo();
                  refresh();
                }}
              >
                डेमो रीसेट <small>Reset demo</small>
              </button>
            )}
          </div>
        </div>
      </section>

      {error && !data && <p className="error" role="alert">सूची नहीं मिली: {String(error.message || error)}</p>}

      <section className="alerts" aria-live="polite" aria-label="खुले अलर्ट (Open alerts)">
        <h2>
          खुले अलर्ट <small>Open alerts</small>
          <span className="live"><span className="live-dot" /> लाइव</span>
        </h2>
        {openAlerts.length === 0 ? (
          <p className="empty">अभी कोई लाल अलर्ट नहीं है। नया अलर्ट आते ही यहाँ दिखेगा।</p>
        ) : (
          <div className="alert-list">
            {openAlerts.map((a) => (
              <AlertCard
                key={a.alert_id || a.id}
                alert={a}
                row={byId[a.baby_id]}
                now={now}
                busy={busyId === a.baby_id}
                onVisit={visit}
              />
            ))}
          </div>
        )}
      </section>

      <div className="split">
        <div className="map-col">
          <div className="map-box">
            <MapView markers={markers} selectedId={selected} onSelect={select} />
          </div>
          <ul className="legend" aria-label="नक्शे के रंग">
            <li><i style={{ background: MARKER_COLORS.high }} /> ज़्यादा</li>
            <li><i style={{ background: MARKER_COLORS.medium }} /> मध्यम</li>
            <li><i style={{ background: MARKER_COLORS.low }} /> कम / देखा गया</li>
            <li><i className="pulse-legend" /> खुला लाल अलर्ट</li>
          </ul>
        </div>
        <div className="list-col">
          {loading && !data && <p className="empty">सूची आ रही है...</p>}
          {rows.map((r) => (
            <BabyCard
              key={r.baby_id}
              row={r}
              selected={selected === r.baby_id}
              flash={!!flash[r.baby_id]}
              hasAlert={openIds.has(r.baby_id)}
              onSelect={select}
              onVisit={visit}
              busy={busyId === r.baby_id}
            />
          ))}
        </div>
      </div>

      {toast && <div className="toast" role="status">{toast}</div>}
    </div>
  );
}
