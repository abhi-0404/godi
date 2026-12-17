"""District impact dashboard (the payer view for an NHM / district health officer).

Everything here is computed from what is already stored: NIGHT rows, check-ins and alerts
(started_at, acked_at, escalated_at). Nothing new is written. build() is pure so it can be
tested without a table; gather() does the reads.
"""

import statistics
from datetime import date, datetime, timedelta

from . import risk, seed, store, voice

HISTORY_NIGHTS = 7
CHECKIN_READ_LIMIT = 200   # newest check-ins read per baby (the 7-night window is far inside this)
ALERT_READ_LIMIT = 100     # newest alerts read per ASHA

# ---- cost to serve: ESTIMATE, not an invoice ----------------------------------------
# Rates are the ones in docs/idea.md section 8 (list prices, ap-south-1, rounded).
USD_INR = 87.0                          # idea.md: $1.09 is "about Rs 95"
POLLY_USD_PER_CHAR = 16 / 1_000_000     # Polly neural, $16 per 1M characters
TRANSCRIBE_USD_PER_S = 0.024 / 60       # Transcribe batch, $0.024 per minute
BEDROCK_USD_PER_CALL = 0.0007           # Nova 2 Lite, one short coaching call (assumed ~600 in / 250 out tokens)
OTHER_USD_PER_CHECKIN = 0.0005          # Lambda + DynamoDB + Step Functions + API Gateway (idea.md: < $0.01 per mother)
DELIVERY_USD_PER_MOTHER_SEASON = 0.10   # production WhatsApp/voice delivery, ~20 messages, mid of $0.05-0.15 (to verify)
TRANSCRIBE_S_PER_VOICE_CHECKIN = 15     # a spoken answer is about 15 seconds

# One mother, one 42-day winter window (idea.md section 8): about 10 cold-night check-ins.
SEASON_CHECKINS = 10
SEASON_POLLY_CHARS_PER_CHECKIN = 500    # ~500 characters of Hindi per voice note
SEASON_TRANSCRIBE_S_PER_CHECKIN = 15
SEASON_BEDROCK_CALLS_PER_CHECKIN = 1

BENCHMARKS_INR = {
    "call_centre_followup": 95,         # UP call-centre newborn follow-up, $1.09 per case
    "bracelet": 2499,                   # Bempu TempWatch bracelet, per baby
}


def _inr(usd: float) -> float:
    return round(usd * USD_INR, 2)


def _ts(iso: str):
    try:
        return datetime.fromisoformat(iso)
    except (TypeError, ValueError):
        return None


def _ack_minutes(alert: dict):
    """Minutes from the alert being raised to the ASHA acknowledging it, or None if not acked."""
    start, end = _ts(alert.get("started_at")), _ts(alert.get("acked_at"))
    if not start or not end or end < start:
        return None
    return (end - start).total_seconds() / 60


def _escalated(alert: dict) -> bool:
    return alert.get("status") == "escalated" or bool(alert.get("escalated_at"))


def _median(values: list):
    return round(statistics.median(values), 1) if values else None


def _alert_stats(alerts: list) -> dict:
    mins = [m for m in (_ack_minutes(a) for a in alerts) if m is not None]
    return {
        "red": len(alerts),
        "acked": sum(1 for a in alerts if a.get("status") == "acked"),
        "open": sum(1 for a in alerts if a.get("status") in ("open", "escalated")),  # not yet acknowledged
        "escalated_to_anm": sum(1 for a in alerts if _escalated(a)),
        "median_ack_min": _median(mins),
        "max_ack_min": round(max(mins), 1) if mins else None,
    }


def cost_block(usage: dict, mothers: int) -> dict:
    """Cost to serve from usage counts. `usage` = {checkins, polly_chars, transcribe_seconds, bedrock_calls}."""
    polly = usage["polly_chars"] * POLLY_USD_PER_CHAR
    transcribe = usage["transcribe_seconds"] * TRANSCRIBE_USD_PER_S
    bedrock = usage["bedrock_calls"] * BEDROCK_USD_PER_CALL
    other = usage["checkins"] * OTHER_USD_PER_CHECKIN
    observed_usd = polly + transcribe + bedrock + other

    season_polly = SEASON_CHECKINS * SEASON_POLLY_CHARS_PER_CHECKIN * POLLY_USD_PER_CHAR
    season_transcribe = SEASON_CHECKINS * SEASON_TRANSCRIBE_S_PER_CHECKIN * TRANSCRIBE_USD_PER_S
    season_bedrock = SEASON_CHECKINS * SEASON_BEDROCK_CALLS_PER_CHECKIN * BEDROCK_USD_PER_CALL
    season_other = SEASON_CHECKINS * OTHER_USD_PER_CHECKIN
    season_usd = season_polly + season_transcribe + season_bedrock + season_other + DELIVERY_USD_PER_MOTHER_SEASON
    return {
        "estimate": True,
        "usd_inr": USD_INR,
        "usage": dict(usage),
        "observed": {  # what the stored check-ins used so far (AWS services only)
            "inr": _inr(observed_usd),
            "per_mother_inr": _inr(observed_usd / mothers) if mothers else None,
        },
        "season": {  # one mother, one winter: the number to compare with the benchmarks
            "checkins": SEASON_CHECKINS,
            "per_mother_inr": _inr(season_usd),
            "breakdown_inr": {
                "polly": _inr(season_polly), "transcribe": _inr(season_transcribe),
                "bedrock": _inr(season_bedrock), "other_aws": _inr(season_other),
                "delivery": _inr(DELIVERY_USD_PER_MOTHER_SEASON),
            },
        },
        "benchmarks_inr": dict(BENCHMARKS_INR),
        "note": "Estimate from list prices (docs/idea.md section 8), not an invoice.",
    }


def usage_from_checkins(checkins: list, mothers: int) -> dict:
    """Usage counts derived from stored check-ins.

    Polly: coaching audio is cached by text, so each distinct coaching text counts once, plus one
    prompt per tracked mother. Transcribe: a check-in with a transcript used one voice answer.
    Bedrock: a check-in whose coaching_source is "bedrock" made one call.
    """
    texts = {c.get("coaching_hi") for c in checkins if c.get("coaching_hi")}
    prompt_chars = len(voice.prompt_text()) * mothers
    return {
        "checkins": len(checkins),
        "polly_chars": sum(len(t) for t in texts) + prompt_chars,
        "transcribe_seconds": TRANSCRIBE_S_PER_VOICE_CHECKIN * sum(1 for c in checkins if c.get("transcript")),
        "bedrock_calls": sum(1 for c in checkins if c.get("coaching_source") == "bedrock"),
    }


def build(day: date, nights: dict, checkins: list, alerts: list) -> dict:
    """The dashboard payload for `day`.

    nights: {iso date: [night rows]} for at least the 7 nights ending on `day`.
    checkins: every stored check-in of the tracked babies (dicts with ts, status, baby_id, ...).
    alerts: every stored alert of the ASHA (dicts with started_at, acked_at, status, ...).
    """
    today = day.isoformat()
    rows = nights.get(today) or []
    bands = {b: sum(1 for r in rows if r.get("band") == b) for b in (risk.HIGH, risk.MEDIUM, risk.LOW)}
    min_c = rows[0].get("forecast_min_c") if rows else None

    def on(iso_day, items, key):
        return [i for i in items if str(i.get(key) or "").startswith(iso_day)]

    todays = on(today, checkins, "ts")
    checked_ids = {c["baby_id"] for c in todays if c.get("baby_id")}
    high_ids = {r["baby_id"] for r in rows if r.get("band") == risk.HIGH}
    high_checked = len(high_ids & checked_ids)
    todays_alerts = on(today, alerts, "started_at")

    history = []
    for i in range(HISTORY_NIGHTS - 1, -1, -1):
        d = (day - timedelta(days=i)).isoformat()
        night = nights.get(d) or []
        d_alerts = on(d, alerts, "started_at")
        mins = [m for m in (_ack_minutes(a) for a in d_alerts) if m is not None]
        history.append({
            "date": d,
            "min_c": night[0].get("forecast_min_c") if night else None,
            "high": sum(1 for r in night if r.get("band") == risk.HIGH),
            "checkins": len(on(d, checkins, "ts")),
            "red": len(d_alerts),
            "acked_median_min": _median(mins),
        })

    mothers = len(rows)
    return {
        "date": today,
        "village": seed.VILLAGE["name"],
        "district": seed.VILLAGE["district"],
        "forecast_min_c": min_c,
        "cold_night": risk.is_cold_night(min_c),
        "tracked": len(rows),
        "bands": bands,
        "checkins": {
            "total": len(todays),
            "GREEN": sum(1 for c in todays if c.get("status") == "GREEN"),
            "YELLOW": sum(1 for c in todays if c.get("status") == "YELLOW"),
            "RED": sum(1 for c in todays if c.get("status") == "RED"),
            "babies_checked": len(checked_ids),
        },
        "high_risk": {
            "total": len(high_ids),
            "checked": high_checked,
            "coverage_pct": round(100 * high_checked / len(high_ids)) if high_ids else None,
        },
        "alerts": _alert_stats(todays_alerts),
        "visited_tonight": sum(1 for r in rows if r.get("state") in ("visited", "referred")),
        "history": history,
        "cost": cost_block(usage_from_checkins(checkins, mothers), mothers),
    }


def gather(day: date, asha_id: str) -> dict:
    """Read the table and build the payload. Rows for `day` must already exist."""
    nights = {}
    for i in range(HISTORY_NIGHTS):
        d = (day - timedelta(days=i)).isoformat()
        nights[d] = [r for r in store.get_night(d) if r.get("asha_id") == asha_id]
    baby_ids = [r["baby_id"] for r in nights[day.isoformat()]]
    checkins = []
    for bid in baby_ids:
        checkins.extend(store.list_checkins(bid, CHECKIN_READ_LIMIT))
    alerts = store.list_alerts(asha_id, ALERT_READ_LIMIT)
    return build(day, nights, checkins, alerts)
