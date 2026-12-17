"""Open-Meteo client (free, no key). Uses urllib only so the Lambda has no dependencies."""

import json
import urllib.parse
import urllib.request

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
TZ = "Asia/Kolkata"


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
