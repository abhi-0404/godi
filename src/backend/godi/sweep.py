"""The evening cold sweep (scheduled) and the "Replay last winter" demo."""

import logging
from datetime import date, datetime, time, timedelta

from . import forecast, notify, risk, seed, store, timeutil

log = logging.getLogger(__name__)

MAX_REPLAY_DAYS = 31


def village_min(day: date):
    """(min_c, error). Forecast for tonight, or the archive for a past night. Never raises."""
    v = seed.VILLAGE
    try:
        if day < timeutil.today():
            mins = forecast.history_mins(v["lat"], v["lon"], day.isoformat(), (day + timedelta(days=1)).isoformat())
            return forecast.night_mins_from_history(mins).get(day.isoformat()), None
        return forecast.night_min_forecast(v["lat"], v["lon"], day.isoformat()), None
    except Exception as e:
        log.warning("forecast failed: %s", e)
        return None, f"forecast unavailable ({type(e).__name__})"


def village_confidence(day: date):
    """Ensemble confidence for tonight's cold (see forecast.ensemble_night_min), or None.

    Only for tonight and the next days: past nights have no ensemble. Never raises.
    """
    if day < timeutil.today():
        return None
    v = seed.VILLAGE
    return forecast.ensemble_night_min(v["lat"], v["lon"], day.isoformat())


def _now_for(day: date) -> datetime:
    return timeutil.now() if day == timeutil.today() else datetime.combine(day, time(18, 0), tzinfo=timeutil.IST)


def confidence_line_hi(confidence) -> str | None:
    """"ठंडी रात की संभावना 82% (3 में से 3 मॉडल सहमत)", or None without an ensemble."""
    if not confidence:
        return None
    agree = confidence.get("models_agree") or {}
    pct = round(float(confidence["p_cold"]) * 100)
    return f"ठंडी रात की संभावना {pct}% ({agree.get('total', 0)} में से {agree.get('cold', 0)} मॉडल सहमत)"


def summary_hi(day: str, min_c, rows: list, confidence=None) -> str:
    top = [r for r in rows if r["band"] != risk.LOW][:3] or rows[:3]
    lines = [f"आज रात ({day}) का न्यूनतम तापमान लगभग {min_c:.0f}°C रहेगा, ठंडी रात है।"]
    conf_line = confidence_line_hi(confidence)
    if conf_line:
        lines.append(conf_line)
    lines.append("सबसे ज़्यादा खतरे वाले बच्चे:")
    for i, r in enumerate(top, 1):
        why = ", ".join(r["reasons_hi"][:2])
        lines.append(f"{i}. {r['name']} (माँ: {r['mother_name']}), स्कोर {r['score']}. {why}")
    return "\n".join(lines)


def run_sweep(day: date | None = None, min_c=None, notify_asha: bool = False) -> dict:
    """Rank every tracked baby for the night of `day`, store the rows, optionally Telegram the ASHA.

    min_c overrides the forecast (handy for demoing a cold night on a warm evening). An override
    has no ensemble behind it, so `confidence` is then null instead of contradicting the number.
    """
    day = day or timeutil.today()
    store.seed_if_empty(day.isoformat())  # first run on a fresh table seeds the demo village
    error = None
    confidence = None
    if min_c is None:
        min_c, error = village_min(day)
        confidence = village_confidence(day)
    babies = store.list_babies()
    now = _now_for(day)
    rows = risk.rank(babies, day, min_c, store.latest_checkins([b["id"] for b in babies]), now)
    previous = {r["baby_id"]: r.get("state") for r in store.get_night(day.isoformat())}
    for r in rows:
        r["forecast_min_c"] = min_c
        r["state"] = previous.get(r["baby_id"]) or "pending"  # keep red/visited from earlier today
    store.put_night_rows(day.isoformat(), rows)
    store.put_night_meta(day.isoformat(), {"forecast_min_c": min_c, "confidence": confidence})
    cold = risk.is_cold_night(min_c)
    result = {"date": day.isoformat(), "forecast_min_c": min_c, "cold_night": cold,
              "confidence": confidence, "babies": rows}
    if error:
        result["forecast_error"] = error
    if notify_asha and cold and rows:
        text = summary_hi(day.isoformat(), min_c, rows, confidence)
        sent = {}
        for w in seed.WORKERS:
            if w["role"] == "ASHA":
                sent[w["id"]] = notify.send_message((store.get_worker(w["id"]) or {}).get("telegram_chat_id"), text)
        result["telegram"] = sent
    return result


def handler(event, context=None):
    """EventBridge Scheduler entry point (18:00 IST daily)."""
    event = event if isinstance(event, dict) else {}
    day = date.fromisoformat(event["date"]) if event.get("date") else None
    return run_sweep(day, min_c=event.get("min_c"), notify_asha=True)


def run_replay(start: date, end: date) -> dict:
    """Replay real archive temperatures over the demo village. Babies are re-aged so that
    their seed date is the replay start. Nothing is stored."""
    capped = False
    if (end - start).days >= MAX_REPLAY_DAYS:
        end, capped = start + timedelta(days=MAX_REPLAY_DAYS - 1), True
    v = seed.VILLAGE
    fetch_end = min(end + timedelta(days=1), timeutil.today())
    mins = forecast.history_mins(v["lat"], v["lon"], start.isoformat(), fetch_end.isoformat())
    nights_min = forecast.night_mins_from_history(mins)
    babies = seed.build_babies(start.isoformat())
    nights, d = [], start
    while d <= end:
        min_c = nights_min.get(d.isoformat())
        rows = risk.rank(babies, d, min_c)
        cold = risk.is_cold_night(min_c)
        # "red" cards only make sense on a cold night: a warm night warns nobody
        high = [r["baby_id"] for r in rows if cold and r["band"] == risk.HIGH]
        nights.append({
            "date": d.isoformat(), "min_c": min_c, "cold_night": cold,
            "red": len(high), "high": high,
            "medium": sum(1 for r in rows if r["band"] == risk.MEDIUM), "tracked": len(rows),
        })
        d += timedelta(days=1)
    return {"start": start.isoformat(), "end": end.isoformat(), "capped": capped, "nights": nights}
