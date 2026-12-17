"""Open-Meteo client (free, no key). Uses urllib only so the Lambda has no dependencies."""

import json
import logging
import re
import urllib.parse
import urllib.request

log = logging.getLogger(__name__)

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
ENSEMBLE_URL = "https://ensemble-api.open-meteo.com/v1/ensemble"
ENSEMBLE_MODELS = "icon_seamless,gfs_seamless,ecmwf_ifs025"
TZ = "Asia/Kolkata"

# Same thresholds as risk.py (cold night) and the 4C band that scores highest there.
COLD_C = 10.0
SEVERE_C = 4.0
NIGHT_START_HOUR = 18   # the night counts from 18:00 on the day ...
NIGHT_END_HOUR = 8      # ... to 08:00 the next morning (IST)
MIN_NIGHT_HOURS = 8     # a member with fewer valid hours in the window is ignored


def _get(url: str, params: dict, timeout=8) -> dict:
    full = f"{url}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(full, headers={"User-Agent": "godi-hackathon/0.1"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def parse_daily_min(payload: dict) -> dict:
    """Map {date: min_temp_c} from an Open-Meteo daily payload; skips null values."""
    daily = payload.get("daily") or {}
    days = daily.get("time") or []
    mins = daily.get("temperature_2m_min") or []
    return {d: float(m) for d, m in zip(days, mins) if m is not None}


def night_min_forecast(lat: float, lon: float, day: str, fetch=_get):
    """Forecast minimum for the night of `day` (uses the next morning's minimum if present).

    The coldest hour of a night falls in the early morning of the next date, so we take
    the lower of day and day+1 minimums.
    """
    data = fetch(
        FORECAST_URL,
        {"latitude": lat, "longitude": lon, "daily": "temperature_2m_min", "timezone": TZ, "forecast_days": 3},
    )
    mins = parse_daily_min(data)
    return _night_min(mins, day)


def history_mins(lat: float, lon: float, start: str, end: str, fetch=_get) -> dict:
    data = fetch(
        ARCHIVE_URL,
        {"latitude": lat, "longitude": lon, "start_date": start, "end_date": end,
         "daily": "temperature_2m_min", "timezone": TZ},
    )
    return parse_daily_min(data)


def _next_day(day: str) -> str:
    from datetime import date, timedelta
    return (date.fromisoformat(day) + timedelta(days=1)).isoformat()


def _night_min(mins: dict, day: str):
    vals = [mins[d] for d in (day, _next_day(day)) if d in mins]
    return min(vals) if vals else None


def night_mins_from_history(mins: dict) -> dict:
    return {d: _night_min(mins, d) for d in sorted(mins)}


# ---- multi-model ensemble (forecast confidence) -------------------------------------
# The ensemble API answers hourly only. With several models in one request every key carries the
# model name as a suffix, and the suffix is not always the name that was requested:
#   temperature_2m_icon_seamless_eps               control run of ICON
#   temperature_2m_member01_icon_seamless_eps      perturbed member 1 of ICON
#   temperature_2m_member01_ncep_gefs_seamless     GFS ensemble (requested as gfs_seamless)
#   temperature_2m_member01_ecmwf_ifs025_ensemble  ECMWF IFS ensemble (requested as ecmwf_ifs025)
# Verified against the live API on 2026-12-17 (ICON 40, GFS 31, ECMWF 51 members incl. control).

_ENS_KEY = re.compile(r"^temperature_2m(?:_member\d+)?_(?P<model>.+)$")
_MODEL_ALIASES = {
    "icon_seamless_eps": "icon_seamless",
    "ncep_gefs_seamless": "gfs_seamless",
    "ecmwf_ifs025_ensemble": "ecmwf_ifs025",
}


def _percentile(sorted_vals: list, q: float) -> float:
    """Linear-interpolated percentile (q in 0..1) of an already sorted list."""
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    pos = q * (len(sorted_vals) - 1)
    lo = int(pos)
    hi = min(lo + 1, len(sorted_vals) - 1)
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (pos - lo)


def _round1(x: float) -> float:
    return round(x, 1)


def member_night_mins(payload: dict, day: str) -> dict:
    """{model: [night minimum of each member, deg C]} for the night of `day`.

    The night is 18:00 on `day` to 08:00 the next day, in the payload's own (IST) clock.
    Members with too few valid hours in that window are skipped.
    """
    hourly = (payload or {}).get("hourly") or {}
    times = hourly.get("time") or []
    start = f"{day}T{NIGHT_START_HOUR:02d}:00"
    end = f"{_next_day(day)}T{NIGHT_END_HOUR:02d}:00"
    idx = [i for i, t in enumerate(times) if start <= t <= end]  # ISO strings sort like time
    out: dict = {}
    for key, series in hourly.items():
        m = _ENS_KEY.match(key)
        if not m or not isinstance(series, list):
            continue
        vals = [series[i] for i in idx if i < len(series) and isinstance(series[i], (int, float))
                and not isinstance(series[i], bool)]
        if len(vals) < MIN_NIGHT_HOURS:
            continue
        model = _MODEL_ALIASES.get(m.group("model"), m.group("model"))
        out.setdefault(model, []).append(float(min(vals)))
    return out


def summarize_ensemble(by_model: dict):
    """Probabilities and spread from per-member night minimums, or None if there are no members."""
    all_vals = sorted(v for vals in by_model.values() for v in vals)
    n = len(all_vals)
    if n == 0:
        return None
    models, cold_models = {}, 0
    for name in sorted(by_model):
        vals = sorted(by_model[name])
        med = _percentile(vals, 0.5)
        models[name] = {"members": len(vals), "median_c": _round1(med)}
        if med <= COLD_C:
            cold_models += 1
    return {
        "members": n,
        "p_cold": round(sum(1 for v in all_vals if v <= COLD_C) / n, 2),
        "p_severe": round(sum(1 for v in all_vals if v <= SEVERE_C) / n, 2),
        "median_c": _round1(_percentile(all_vals, 0.5)),
        "p10_c": _round1(_percentile(all_vals, 0.1)),
        "p90_c": _round1(_percentile(all_vals, 0.9)),
        "models": models,
        "models_agree": {"cold": cold_models, "total": len(models)},
    }


def ensemble_night_min(lat: float, lon: float, day: str, fetch=None):
    """Confidence that the night of `day` is cold, from ICON, GFS and ECMWF ensembles.

    Returns the summary dict (see summarize_ensemble) or None if the call fails or has no usable
    members. It never raises: the deterministic forecast keeps working without it.
    """
    try:
        data = (fetch or _get)(
            ENSEMBLE_URL,
            {"latitude": lat, "longitude": lon, "models": ENSEMBLE_MODELS, "hourly": "temperature_2m",
             "timezone": TZ, "forecast_days": 3},
        )
        return summarize_ensemble(member_night_mins(data, day))
    except Exception as e:
        log.warning("ensemble forecast failed: %s", e)
        return None
