// Forecast confidence chip for the ASHA banner: "82% chance of cold night, 3/3 models agree"
// plus a tiny spread bar (p10 - median - p90) against the 10C cold-night line.
import { useLang } from "../lang.jsx";

const COLD_C = 10;

function SpreadBar({ c }) {
  const { en, tx } = useLang();
  const W = 260;
  const H = 40;
  const pad = 16;
  const lo = Math.min(c.p10_c, COLD_C) - 2;
  const hi = Math.max(c.p90_c, COLD_C) + 2;
  const x = (v) => pad + ((v - lo) / (hi - lo)) * (W - 2 * pad);
  const label = tx(
    `तापमान का दायरा: 10% संभावना ${c.p10_c} डिग्री से नीचे, बीच का अनुमान ${c.median_c}, 90% संभावना ${c.p90_c} से नीचे। ठंडी रात की सीमा 10 डिग्री।`,
    `Temperature range: 10% chance below ${c.p10_c} degrees, middle estimate ${c.median_c}, 90% chance below ${c.p90_c}. The cold-night line is 10 degrees.`
  );
  return (
    <svg className="conf-spread" viewBox={`0 0 ${W} ${H}`} role="img" aria-label={label}>
      <line x1={pad} x2={W - pad} y1={20} y2={20} className="cs-track" />
      <line x1={x(COLD_C)} x2={x(COLD_C)} y1={6} y2={34} className="cs-line" />
      <text x={x(COLD_C)} y={H - 1} textAnchor="middle" className="cs-note">10°C</text>
      <rect x={x(c.p10_c)} y={14} width={Math.max(3, x(c.p90_c) - x(c.p10_c))} height={12} rx={6} className="cs-band" />
      <circle cx={x(c.median_c)} cy={20} r={6} className="cs-median" />
      <text x={x(c.p10_c)} y={10} textAnchor="middle" className="cs-val">{c.p10_c}°</text>
      <text x={x(c.median_c)} y={10} textAnchor="middle" className="cs-val strong">{c.median_c}°</text>
      <text x={x(c.p90_c)} y={10} textAnchor="middle" className="cs-val">{c.p90_c}°</text>
    </svg>
  );
}

export default function Confidence({ confidence }) {
  const { en, tx } = useLang();
  if (!confidence) return null;
  const pct = Math.round(confidence.p_cold * 100);
  const agree = confidence.models_agree || { cold: 0, total: 0 };
  const level = pct >= 70 ? "high" : pct >= 40 ? "mid" : "low";
  return (
    <div className={`conf ${level}`} aria-label={tx("मौसम पूर्वानुमान का भरोसा (Forecast confidence)", "Forecast confidence")}>
      <div className="conf-text">
        {en ? (
          <>
            <p className="conf-main">
              <b>{pct}%</b> chance of a cold night
            </p>
            <p className="conf-en">
              {agree.cold}/{agree.total} weather models agree <span lang="hi">· ठंडी रात की संभावना</span>
            </p>
            <small className="conf-fine">{confidence.members} forecasts from {agree.total} weather models (ICON, GFS, ECMWF)</small>
          </>
        ) : (
          <>
            <p className="conf-main">
              <b>{pct}%</b> ठंडी रात की संभावना
            </p>
            <p className="conf-en">
              {pct}% chance of cold night, {agree.cold}/{agree.total} models agree
            </p>
            <small className="conf-fine">
              {confidence.members} अनुमान, {agree.total} मॉडल (ICON, GFS, ECMWF) <span>{confidence.members} forecasts from {agree.total} weather models</span>
            </small>
          </>
        )}
      </div>
      <SpreadBar c={confidence} />
    </div>
  );
}
