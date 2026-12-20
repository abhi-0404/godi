import { Fragment, useEffect, useMemo, useRef, useState } from "react";
import { api, MOCK, resetDemo } from "../api.js";
import { usePolling, useNow } from "../hooks.js";
import MapView, { MARKER_COLORS } from "../components/MapView.jsx";
import Confidence from "../components/Confidence.jsx";
import { B, Gloss, Term, useLang } from "../lang.jsx";
import { reasonEn } from "../i18n.js";
import "../styles/asha.css";

const BAND_HI = { high: "ज़्यादा जोखिम", medium: "मध्यम", low: "कम" };
const BAND_EN = { high: "High", medium: "Medium", low: "Low" };
const GROUP_HI = { high: "ज़्यादा जोखिम: पहले जाएँ", medium: "मध्यम जोखिम: इसके बाद", low: "कम जोखिम: आख़िर में" };
const GROUP_EN = { high: "High risk: visit first", medium: "Medium risk: next", low: "Low risk: if time allows" };
const STATUS_HI = { GREEN: "हरा", YELLOW: "पीला", RED: "लाल" };

// A reason line: Hindi in hi mode; English with the Hindi small underneath in en mode.
function Reason({ hi }) {
  const { en } = useLang();
  const e = reasonEn(hi);
  if (en && e) {
    return (
      <>
        {e}
        <small className="hi-inline" lang="hi">{hi}</small>
      </>
    );
  }
  return <span lang="hi">{hi}</span>;
}

function statusOf(row) {
  const ls = row.latest_status;
  if (!ls) return null;
  return typeof ls === "string" ? ls : ls.status || null;
}

export function ago(iso, now, en = false) {
  const s = Math.max(0, Math.floor((now - Date.parse(iso)) / 1000));
  if (Number.isNaN(s)) return "";
  if (en) {
    if (s < 60) return `${s} s ago`;
    const mm = Math.floor(s / 60);
    if (mm < 60) return `${mm} min ${String(s % 60).padStart(2, "0")} s ago`;
    return `${Math.floor(mm / 60)} h ${mm % 60} min ago`;
  }
  if (s < 60) return `${s} सेकंड पहले`;
  const m = Math.floor(s / 60);
  if (m < 60) return `${m} मिनट ${String(s % 60).padStart(2, "0")} सेकंड पहले`;
  return `${Math.floor(m / 60)} घंटे ${m % 60} मिनट पहले`;
}

function AlertCard({ alert, row, now, onVisit, busy }) {
  const { en, tx } = useLang();
  const escalated = alert.status === "escalated";
  const name = alert.baby_name || (row && row.name) || alert.baby_id;
  const mother = alert.mother_name || (row && row.mother_name);
  const reasons = alert.reasons_hi || (row && row.reasons_hi) || [];
  return (
    <article className={`alert-card${escalated ? " escalated" : ""}`}>
      <div className="alert-top">
        <span className="pulse-dot" aria-hidden="true" />
        <strong>{name}</strong>
        {mother && <span className="muted">{tx("माँ", "Mother")}: {mother}</span>}
        <span className="alert-time">{ago(alert.started_at, now, en)}</span>
      </div>
      <p className="alert-line">
        {en ? "RED alert: " : "लाल अलर्ट: "}
        {reasons.length
          ? reasons.slice(0, 2).map((r) => (en ? reasonEn(r) || r : r)).join(", ")
          : tx("खतरे के संकेत", "danger signs")}
      </p>
      {escalated && (
        <p className="alert-esc">
          {en ? (
            <>No reply in time: sent to the <Term k="anm">ANM</Term> (Kavita) <small lang="hi">समय पर जवाब नहीं मिला: ANM (कविता) को भेजा गया</small></>
          ) : (
            <>समय पर जवाब नहीं मिला: <Term k="anm">ANM</Term> (कविता) को भेजा गया <small>Escalated to ANM</small></>
          )}
        </p>
      )}
      <div className="alert-actions">
        <button type="button" className="btn good" disabled={busy} onClick={() => onVisit(alert.baby_id, "warm")}>
          <B hi="देखा, बच्चा गर्म है" en="Visited, baby is warm" />
        </button>
        <button type="button" className="btn outline" disabled={busy} onClick={() => onVisit(alert.baby_id, "referred")}>
          <B hi="रेफर किया" en="Referred" />
        </button>
      </div>
    </article>
  );
}

function BabyCard({ row, selected, flash, onSelect, onVisit, busy, hasAlert }) {
  const { en, tx } = useLang();
  const st = statusOf(row);
  const done = row.state === "visited" || row.state === "referred";
  const cls = ["baby-card", row.band, row.band === "low" && !hasAlert ? "compact" : "", done ? "done" : "", flash ? "flash" : "", selected ? "selected" : "", hasAlert ? "has-alert" : ""]
    .filter(Boolean)
    .join(" ");
  return (
    <article className={cls} onClick={() => onSelect(row.baby_id)} id={`card-${row.baby_id}`}>
      <div className="bc-head">
        <div>
          <h3>{row.name}</h3>
          <p className="muted">
            {tx("माँ", "Mother")}: {row.mother_name} · {en ? `${row.age_days} days` : `${row.age_days} दिन`} · {(row.birth_weight_g / 1000).toFixed(2).replace(/0$/, "")} kg
          </p>
        </div>
        <span className={`band-pill ${row.band}`}>
          {en ? <>{BAND_EN[row.band]} risk <small lang="hi">{BAND_HI[row.band]}</small></> : <>{BAND_HI[row.band]} <small>{BAND_EN[row.band]}</small></>}
        </span>
      </div>

      <div className="chips">
        {row.preterm && <span className="chip warn">{tx("समय से पहले जन्म", "Born early (preterm)")}</span>}
        {row.house_type === "kachha" && (
          <span className="chip warn">{en ? <><Term k="kachha">Kachha</Term> house</> : "कच्चा घर"}</span>
        )}
        {st ? (
          <span className={`chip st-${st.toLowerCase()}`}>{en ? `Last check: ${st}` : `आखिरी जांच: ${STATUS_HI[st]}`}</span>
        ) : (
          <span className="chip">{tx("आज जांच नहीं हुई", "Not checked today")}</span>
        )}
        {done && (
          <span className="chip st-green">
            {row.state === "referred" ? tx("रेफर किया गया", "Referred") : tx("देखा, बच्चा गर्म", "Visited, baby warm")}
          </span>
        )}
      </div>

      {Array.isArray(row.why) && row.why.length > 0 && (
        <div className="why-first" aria-label={tx("पहले क्यों (Why first)", "Why first")}>
          <span className="wf-lead">{en ? "Why first" : <>पहले क्यों <small>Why first</small></>}</span>
          <ul>
            {row.why.slice(0, 3).map((w) => (
              <li key={w.factor} className="wf-chip" title={typeof w.weight === "number" ? `${Math.round(w.weight * 100)}% of the risk score` : undefined}>
                {en ? (
                  <>
                    <span className="wf-hi">{w.label_en || w.label_hi}</span>
                    {w.label_hi && w.label_en && <small lang="hi">{w.label_hi}</small>}
                  </>
                ) : (
                  <>
                    <span className="wf-hi">{w.label_hi || w.label_en}</span>
                    {w.label_hi && w.label_en && <small>{w.label_en}</small>}
                  </>
                )}
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="score" role="img" aria-label={tx(`जोखिम स्कोर ${row.score} में से 100`, `Risk score ${row.score} out of 100`)}>
        <div className="score-bar">
          <span style={{ width: `${row.score}%` }} />
        </div>
        <b>{row.score}</b>
      </div>

      {row.reasons_hi && row.reasons_hi.length > 0 && (
        <details className="bc-more" onClick={(e) => e.stopPropagation()}>
          <summary>
            <B hi="पूरी जानकारी" en="Details" sub={false} hiSub />
          </summary>
          <ul className="bc-reasons">
            {row.reasons_hi.map((r) => (
              <li key={r}><Reason hi={r} /></li>
            ))}
          </ul>
        </details>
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
          <B hi="देखा, बच्चा गर्म है" en="Visited, baby is warm" />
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
          <B hi="रेफर किया" en="Referred" />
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
  const { en, tx } = useLang();
  const [selected, setSelected] = useState(null);
  const [busyId, setBusyId] = useState(null);
  const [sweeping, setSweeping] = useState(false);
  const [toast, setToast] = useState(null); // {hi, en}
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
        const nm = (b && b.name) || fresh[0].baby_id;
        say({ hi: `नया लाल अलर्ट: ${nm}`, en: `New RED alert: ${nm}` });
      }
    }
    seenAlerts.current = ids;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [openAlerts.map((a) => a.alert_id || a.id).join(",")]);

  function say(msg) {
    setToast(msg);
    setTimeout(() => setToast(null), 4000);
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
      say(outcome === "referred" ? { hi: "रेफर दर्ज हुआ", en: "Referral recorded" } : { hi: "दर्ज हुआ: बच्चा गर्म है", en: "Recorded: baby is warm" });
      refresh();
    } catch (e) {
      say({ hi: "दर्ज नहीं हुआ, दोबारा कोशिश कीजिए", en: "Could not record it, please try again" });
    } finally {
      setBusyId(null);
    }
  }

  async function runSweep() {
    setSweeping(true);
    try {
      const t = await api.sweep();
      setData((d) => ({ tonight: t, alerts: d ? d.alerts : [] }));
      say({ hi: "शाम 6 बजे की जांच पूरी हुई: सूची अपडेट हो गई", en: "6 PM sweep done: the list is updated" });
    } catch (e) {
      say({ hi: "जांच नहीं चल पाई", en: "The sweep could not run" });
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
    <div className="asha page-asha">
      <section className="banner">
        <div className="banner-main">
          <div>
            <p className="eyebrow">
              {en ? <><Term k="asha">ASHA</Term> view · Rampur (demo), <Term k="district">Bahraich</Term></> : <>रामपुर (डेमो), <Term k="district">बहराइच</Term></>}
            </p>
            <h1><B hi="आज रात की सूची" en="Tonight's list" hiSub /></h1>
            <p className="banner-hint">
              <B
                hi="सबसे ऊपर वाले बच्चों से शुरू करें। बच्चा गर्म मिले तो &quot;देखा, बच्चा गर्म है&quot; दबाएँ।"
                en="Visit the top babies first. Tap Visited when the baby is warm."
                sub={false}
                hiSub
              />
            </p>
            <Gloss k="asha" />
          </div>
          <div className="banner-temp">
            <span className="deg">{min !== null && min !== undefined ? `${Number(min).toFixed(0)}°C` : "--"}</span>
            <small>{en ? "Tonight's low" : <>आज रात का<br />न्यूनतम</>}</small>
            {tonight && tonight.cold_night && <span className="badge cold-wave">{en ? "Cold night" : <>ठंडी रात <small>Cold night</small></>}</span>}
          </div>
        </div>
        {tonight && tonight.confidence && <Confidence confidence={tonight.confidence} />}
        <div className="banner-row">
          <div className="counts" role="list" aria-label={tx("जोखिम की गिनती", "Risk counts")}>
            <span className="count high" role="listitem"><b>{counts.high || 0}</b> <B hi="ज़्यादा" en="High" /></span>
            <span className="count medium" role="listitem"><b>{counts.medium || 0}</b> <B hi="मध्यम" en="Medium" /></span>
            <span className="count low" role="listitem"><b>{counts.low || 0}</b> <B hi="कम" en="Low" /></span>
            <span className="count seen" role="listitem"><b>{visitedCount}</b> <B hi="देखे गए" en="Visited" /></span>
          </div>
          <div className="banner-actions">
            <button type="button" className="btn primary" onClick={runSweep} disabled={sweeping}>
              {en ? (sweeping ? "Running the sweep..." : "Run the 6 PM sweep") : sweeping ? "जांच चल रही है..." : "शाम 6 बजे की जांच चलाएँ"}
              <small lang={en ? "hi" : undefined}>{en ? "शाम 6 बजे की जांच चलाएँ" : "Run 6 PM sweep"}</small>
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
                <B hi="डेमो रीसेट" en="Reset demo" />
              </button>
            )}
          </div>
        </div>
      </section>

      {error && !data && (
        <p className="error" role="alert">
          {tx("सूची नहीं मिली", "Could not load the list")}: {String(error.message || error)}{" "}
          <button type="button" className="btn tiny" onClick={refresh}><B hi="दोबारा कोशिश" en="Try again" /></button>
        </p>
      )}

      <section className="alerts" aria-live="polite" aria-label={tx("खुले अलर्ट (Open alerts)", "Open alerts")}>
        <h2>
          <B hi="खुले अलर्ट" en="Open alerts" />
          <span className="live"><span className="live-dot" /> {tx("लाइव", "Live")}</span>
        </h2>
        {openAlerts.length === 0 ? (
          <p className="empty">{tx("अभी कोई लाल अलर्ट नहीं है। नया अलर्ट आते ही यहाँ दिखेगा।", "No RED alert right now. A new one will appear here the moment it arrives.")}</p>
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
          <ul className="legend" aria-label={tx("नक्शे के रंग", "Map colours")}>
            <li><i style={{ background: MARKER_COLORS.high }} /> {tx("ज़्यादा", "High risk")}</li>
            <li><i style={{ background: MARKER_COLORS.medium }} /> {tx("मध्यम", "Medium")}</li>
            <li><i style={{ background: MARKER_COLORS.low }} /> {tx("कम / देखा गया", "Low / visited")}</li>
            <li><i className="pulse-legend" /> {tx("खुला लाल अलर्ट", "Open RED alert")}</li>
          </ul>
        </div>
        <div className="list-col">
          {loading && !data && <p className="empty">{tx("सूची आ रही है...", "Loading the list...")}</p>}
          {rows.map((r, i) => (
            <Fragment key={r.baby_id}>
              {(i === 0 || rows[i - 1].band !== r.band) && (
                <h2 className={`grp-head ${r.band}`}>
                  <span className="grp-name">{en ? GROUP_EN[r.band] : GROUP_HI[r.band]}</span>
                  <span className="grp-count">{counts[r.band] || 0}</span>
                </h2>
              )}
              <BabyCard
                row={r}
                selected={selected === r.baby_id}
                flash={!!flash[r.baby_id]}
                hasAlert={openIds.has(r.baby_id)}
                onSelect={select}
                onVisit={visit}
                busy={busyId === r.baby_id}
              />
            </Fragment>
          ))}
        </div>
      </div>

      {toast && <div className="toast" role="status">{tx(toast.hi, toast.en)}</div>}
    </div>
  );
}
