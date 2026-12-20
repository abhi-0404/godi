"""Backtest of the cold-night forecast Godi relies on, winter 2024-25, five cold-belt locations.

Primary period: every night D in 2024-12-01 .. 2025-02-14. Secondary period (it contains the January 2024
cold wave, which winter 2024-25 lacked): 2023-12-15 .. 2024-02-04. For every night D, the "night minimum" is computed exactly like
godi.forecast.night_mins_from_history: min(daily min of D, daily min of D+1).
  forecast = Open-Meteo Historical Forecast API (archived model forecasts, daily temperature_2m_min)
  forecast (true day-ahead, secondary) = Previous Runs API, hourly temperature_2m_previous_day1,
             i.e. what the model said one day earlier; daily minimum taken from the 24 hourly values
  actual   = Open-Meteo archive API (ERA5 reanalysis), the same source godi.forecast.history_mins uses

Run:  cd src/backend; uv run --offline python -m evals.forecast_backtest [--refresh]
Downloads are cached in evals/cache/ (git-ignored). A network failure for one location is reported as
coverage, never a crash.
"""

import hashlib
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, timedelta

from godi.forecast import night_mins_from_history

from ._common import CACHE, ensure_utf8, summary, write_result

# first and last NIGHT of each period; the day after the last night is fetched too
PERIODS = {
    "winter_2024_25": ("2024-12-01", "2025-02-14"),  # the period asked for
    "winter_2023_24": ("2023-12-15", "2024-02-04"),  # includes the January 2024 cold wave (colder, severe nights)
}
TZ = "Asia/Kolkata"
COLD_C = 10.0  # godi.risk.COLD_NIGHT_C

HF_URL = "https://historical-forecast-api.open-meteo.com/v1/forecast"
PREV_URL = "https://previous-runs-api.open-meteo.com/v1/forecast"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"

LOCATIONS = [
    ("Bahraich (demo village)", 27.574, 81.596),
    ("Lucknow", 26.847, 80.947),
    ("Patna", 25.594, 85.137),
    ("Jaipur", 26.912, 75.787),
    ("Delhi", 28.614, 77.209),
]


def get_json(url, params, refresh=False, retries=3):
    """GET with an on-disk cache. Returns parsed JSON or None after the retries fail."""
    full = f"{url}?{urllib.parse.urlencode(params)}"
    key = hashlib.sha256(full.encode()).hexdigest()[:24]
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f"{key}.json"
    if path.exists() and not refresh:
        return json.loads(path.read_text(encoding="utf-8"))
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(full, headers={"User-Agent": "godi-evals/0.1"})
            with urllib.request.urlopen(req, timeout=40) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            path.write_text(json.dumps(data), encoding="utf-8")
            return data
        except (urllib.error.URLError, TimeoutError, ValueError, OSError) as e:
            last = e
            time.sleep(2 * (attempt + 1))
    print(f"  network failure for {url}: {last}", file=sys.stderr)
    return None


def daily_mins(payload):
    daily = (payload or {}).get("daily") or {}
    return {d: float(m) for d, m in zip(daily.get("time") or [], daily.get("temperature_2m_min") or []) if m is not None}


def daily_mins_from_hourly(payload, var="temperature_2m_previous_day1", min_hours=20):
    hourly = (payload or {}).get("hourly") or {}
    by_day = {}
    for t, v in zip(hourly.get("time") or [], hourly.get(var) or []):
        if v is not None:
            by_day.setdefault(t[:10], []).append(float(v))
    return {d: min(v) for d, v in by_day.items() if len(v) >= min_hours}


def nights(mins):
    """Night minimum per date, only where both D and D+1 exist (so it is a full night)."""
    out = {}
    for d, v in night_mins_from_history(mins).items():
        nxt = (date.fromisoformat(d) + timedelta(days=1)).isoformat()
        if v is not None and nxt in mins:
            out[d] = v
    return out


def metrics(pairs, thresholds=(10.0, 11.0, 12.0)):
    """pairs: list of (date, forecast_night_min, actual_night_min)."""
    n = len(pairs)
    if not n:
        return {"n": 0}
    err = [f - a for _, f, a in pairs]
    out = {
        "n": n,
        "mae_c": round(sum(abs(e) for e in err) / n, 2),
        "rmse_c": round((sum(e * e for e in err) / n) ** 0.5, 2),
        "bias_c": round(sum(err) / n, 2),  # forecast minus actual; negative = forecast colder than reality
        "within_1c_pct": round(100 * sum(abs(e) <= 1 for e in err) / n, 1),
        "within_2c_pct": round(100 * sum(abs(e) <= 2 for e in err) / n, 1),
    }
    out["cold_night_detection"] = {}
    for thr in thresholds:
        tp = sum(1 for _, f, a in pairs if f <= thr and a <= COLD_C)
        fp = sum(1 for _, f, a in pairs if f <= thr and a > COLD_C)
        fn = sum(1 for _, f, a in pairs if f > thr and a <= COLD_C)
        prec = tp / (tp + fp) if tp + fp else None
        rec = tp / (tp + fn) if tp + fn else None
        f1 = 2 * prec * rec / (prec + rec) if prec and rec else (0.0 if tp + fp and tp + fn else None)
        out["cold_night_detection"][f"alert_if_forecast_le_{thr:g}"] = {
            "actual_cold_nights": tp + fn, "alerts": tp + fp, "tp": tp, "fp": fp, "fn": fn,
            "precision": None if prec is None else round(prec, 3),
            "recall": None if rec is None else round(rec, 3),
            "f1": None if f1 is None else round(f1, 3),
            "false_alarms_per_30_nights": round(30 * fp / n, 2),
        }
    sev = {}
    for sev_thr in (4.0, 6.0, 7.0, 8.0):
        pos = [(f, a) for _, f, a in pairs if a <= sev_thr]
        caught10 = sum(1 for f, a in pos if f <= COLD_C)
        sev[f"actual_le_{sev_thr:g}"] = {
            "nights": len(pos), "flagged_by_forecast_le_10": caught10,
            "recall": None if not pos else round(caught10 / len(pos), 3),
        }
    out["severe_cold_recall_at_alert_10"] = sev
    return out


TARGETS = ("godi_night_min", "next_morning_min")


def target_series(daily, target, last_night):
    """Value to predict per date D. godi_night_min = min(D, D+1) as forecast.py does; next_morning_min = D+1 only."""
    if target == "godi_night_min":
        return {d: v for d, v in nights(daily).items() if d <= last_night}
    out = {}
    for d in daily:
        nxt = (date.fromisoformat(d) + timedelta(days=1)).isoformat()
        if d <= last_night and nxt in daily:
            out[d] = daily[nxt]
    return out


def persistence_pairs(act_daily, act_target, target):
    """Baseline known at 6 PM on D: no forecast, just what already happened.
    godi_night_min: last night's value. next_morning_min: this morning's minimum (daily min of D)."""
    out = []
    for d, a in sorted(act_target.items()):
        if target == "godi_night_min":
            prev = (date.fromisoformat(d) - timedelta(days=1)).isoformat()
            guess = act_target.get(prev)
        else:
            guess = act_daily.get(d)
        if guess is not None:
            out.append((d, guess, a))
    return out


def run_location(name, lat, lon, period, refresh):
    first, last = PERIODS[period]
    end = (date.fromisoformat(last) + timedelta(days=1)).isoformat()
    base = {"latitude": lat, "longitude": lon, "start_date": first, "end_date": end, "timezone": TZ}
    hf = get_json(HF_URL, {**base, "daily": "temperature_2m_min"}, refresh)
    ar = get_json(ARCHIVE_URL, {**base, "daily": "temperature_2m_min"}, refresh)
    pv = get_json(PREV_URL, {**base, "hourly": "temperature_2m_previous_day1"}, refresh)
    expected_nights = (date.fromisoformat(last) - date.fromisoformat(first)).days + 1
    res = {"location": name, "lat": lat, "lon": lon, "expected_nights": expected_nights}
    if not ar:
        res["error"] = "archive (actuals) download failed"
        return res
    act_daily = daily_mins(ar)
    sources = {"historical_forecast": daily_mins(hf) if hf else None,
               "previous_day1": daily_mins_from_hourly(pv) if pv else None}
    res["targets"] = {}
    for target in TARGETS:
        act = target_series(act_daily, target, last)
        t = {"actual_nights_available": len(act), "actual_cold_nights_le_10": sum(v <= COLD_C for v in act.values()),
             "actual_min_c": min(act.values()) if act else None}
        for label, fdaily in sources.items():
            if fdaily is None:
                t[label] = {"error": "download failed", "coverage_pct": 0.0, "_pairs": []}
                continue
            fc = target_series(fdaily, target, last)
            pairs = [(d, fc[d], act[d]) for d in sorted(fc) if d in act]
            t[label] = {"coverage_nights": len(pairs), "coverage_pct": round(100 * len(pairs) / expected_nights, 1),
                        **metrics(pairs), "_pairs": [(d, round(f, 1), round(a, 1)) for d, f, a in pairs]}
        t["persistence_baseline"] = {**metrics(persistence_pairs(act_daily, act, target)),
                                     "_pairs": [(d, round(f, 1), round(a, 1)) for d, f, a in persistence_pairs(act_daily, act, target)]}
        res["targets"][target] = t
    return res


def pooled(results, target, label):
    pairs = []
    for r in results:
        pairs += [(f"{r['location']}:{d}", f, a) for d, f, a in ((r.get("targets") or {}).get(target, {}).get(label) or {}).get("_pairs", [])]
    return metrics(pairs)


def strip_pairs(obj, keep=False):
    """Remove the per-night pair lists (bulky) from a result tree, except where keep is set."""
    if isinstance(obj, dict):
        return {k: strip_pairs(v, keep) for k, v in obj.items() if keep or k != "_pairs"}
    if isinstance(obj, list):
        return [strip_pairs(v, keep) for v in obj]
    return obj


COLD_NIGHT_RECALL_THRESHOLD = 0.75  # at least 3 of 4 truly cold nights are flagged by the day-ahead forecast


def summarize(periods: dict) -> dict:
    """The /quality row: cold-night recall of the forecast Godi uses, pooled over every winter tested."""
    tp = fn = nights = 0
    detail = []
    for name, per in periods.items():
        hf = per["pooled"]["godi_night_min"]["historical_forecast"]
        d = hf["cold_night_detection"]["alert_if_forecast_le_10"]
        tp, fn, nights = tp + d["tp"], fn + d["fn"], nights + hf["n"]
        base = per["pooled"]["godi_night_min"]["persistence_baseline"]["cold_night_detection"]["alert_if_forecast_le_10"]
        detail.append(f"{name}: MAE {hf['mae_c']} C, recall {d['recall']} (persistence baseline {base['recall']})")
    recall = round(tp / (tp + fn), 3) if tp + fn else 0.0
    return summary("forecast_backtest", "Cold-night forecast backtest", "cold_night_recall", recall, nights,
                   COLD_NIGHT_RECALL_THRESHOLD, recall >= COLD_NIGHT_RECALL_THRESHOLD,
                   f"{tp} of {tp + fn} cold nights flagged in {nights} backtested nights; " + "; ".join(detail))


def main(argv):
    ensure_utf8()
    refresh = "--refresh" in argv
    out_periods = {}
    for period, (first, last) in PERIODS.items():
        results = []
        for name, lat, lon in LOCATIONS:
            print(f"[{period}] fetching {name} ...")
            results.append(run_location(name, lat, lon, period, refresh))
        summary = {tg: {lb: pooled(results, tg, lb) for lb in ("historical_forecast", "previous_day1", "persistence_baseline")}
                   for tg in TARGETS}
        out_periods[period] = {"nights": f"{first}..{last}", "pooled": summary, "locations": strip_pairs(results)}
        # keep per-night pairs only for the headline series so the file can be audited
        out_periods[period]["headline_pairs_historical_forecast_godi_night_min"] = {
            r["location"]: ((r.get("targets") or {}).get("godi_night_min", {}).get("historical_forecast") or {}).get("_pairs", [])
            for r in results}
        print(f"=== {period} ({first}..{last})")
        for tg in TARGETS:
            print(f"== target {tg}")
            for r in results:
                t = (r.get("targets") or {}).get(tg, {})
                hf = t.get("historical_forecast") or {}
                print(f"{r['location']:26s} nights={hf.get('coverage_nights', 0):3d} cov={hf.get('coverage_pct')}% "
                      f"MAE={hf.get('mae_c')} bias={hf.get('bias_c')} cold_nights={t.get('actual_cold_nights_le_10')} min={t.get('actual_min_c')}")
            for k, v in summary[tg].items():
                d10 = (v.get("cold_night_detection") or {}).get("alert_if_forecast_le_10", {})
                sv = v.get("severe_cold_recall_at_alert_10") or {}
                sev = " ".join(f"{n.replace('actual_le_', '<=')}:{x.get('flagged_by_forecast_le_10')}/{x.get('nights')}" for n, x in sv.items())
                print(f"POOLED {k:22s} n={v.get('n')} MAE={v.get('mae_c')} bias={v.get('bias_c')} "
                      f"P={d10.get('precision')} R={d10.get('recall')} F1={d10.get('f1')} FA/30n={d10.get('false_alarms_per_30_nights')} severe[{sev}]")
    payload = {
        "eval": "forecast_backtest", "alert_rule": "forecast night minimum <= 10 C (godi.risk.COLD_NIGHT_C)",
        "truth": "Open-Meteo archive (ERA5 reanalysis), not weather-station readings",
        "targets": {"godi_night_min": "min(daily min of D, daily min of D+1), exactly godi.forecast.night_mins_from_history",
                    "next_morning_min": "daily min of D+1 only (the coming early morning, nothing already elapsed)"},
        "sources": {"historical_forecast": "Historical Forecast API, daily temperature_2m_min (archived model runs)",
                    "previous_day1": "Previous Runs API, hourly temperature_2m_previous_day1 (true day-ahead; nights with <20 hourly values are dropped)",
                    "persistence_baseline": "no forecast: godi_night_min uses last night's actual, next_morning_min uses today's actual morning minimum"},
        "periods": out_periods,
    }
    payload["summary"] = summarize(out_periods)
    path = write_result("forecast_backtest", payload)
    print("wrote", path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
