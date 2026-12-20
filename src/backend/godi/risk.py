"""Nightly cold-risk score per newborn (0-100). Pure functions, no AWS."""

from datetime import date, datetime, timedelta

TRACK_DAYS = 42  # HBNC window
COLD_NIGHT_C = 10.0  # what counts as a cold night (also the ensemble's p_cold threshold)
# Alert margin: the forecast backtest (docs/evidence.md) found forecasts ran about 1.3C too warm in
# the Jan 2024 cold wave, so an alert at 10C missed 1 in 4 cold nights. Alerting at 12C caught
# 96-99% of them for a few extra check-in messages. For newborns a missed night costs more.
ALERT_MARGIN_C = 2.0

HIGH = "high"
MEDIUM = "medium"
LOW = "low"


def age_days(baby: dict, on: date) -> int:
    seed = date.fromisoformat(baby["seed_date"])
    return int(baby["age_days_at_seed"]) + (on - seed).days


def is_cold_night(min_c) -> bool:
    """Should tonight trigger the cold-night alert? Forecast at or below 10C plus the safety margin."""
    return min_c is not None and float(min_c) <= COLD_NIGHT_C + ALERT_MARGIN_C


def _age_points(days: int):
    if days <= 7:
        return 25, "उम्र 7 दिन या कम", "age", f"Age {days} days (first week)", "उम्र 7 दिन या कम"
    if days <= 14:
        return 18, "उम्र 8 से 14 दिन", "age", f"Age {days} days (second week)", "उम्र 8 से 14 दिन"
    if days <= 28:
        return 10, "उम्र 15 से 28 दिन", "age", f"Age {days} days (weeks 3 to 4)", "उम्र 15 से 28 दिन"
    return 4, None, "age", f"Age {days} days", "उम्र 29 से 42 दिन"


def _weight_points(grams: int):
    kg = f"{grams / 1000:.1f} kg"
    if grams < 1500:
        return 30, "जन्म वज़न 1.5 kg से कम", "low_birth_weight", f"Very low birth weight ({kg})", "जन्म वज़न 1.5 kg से कम"
    if grams < 2000:
        return 22, "जन्म वज़न 2 kg से कम", "low_birth_weight", f"Low birth weight ({kg})", "जन्म वज़न 2 kg से कम"
    if grams < 2500:
        return 12, "जन्म वज़न 2.5 kg से कम", "low_birth_weight", f"Low birth weight ({kg})", "जन्म वज़न 2.5 kg से कम"
    return 0, None, None, None, None


def _cold_points(min_c):
    if min_c is None:
        return 0, None, None, None, None
    m = float(min_c)
    if m <= 4:
        label = f"आज रात {m:.0f}°C (शीत लहर)"
        return 30, label, "cold_night", f"Cold wave tonight ({m:.0f}C forecast)", label
    if m <= 7:
        label = f"आज रात {m:.0f}°C (बहुत ठंड)"
        return 22, label, "cold_night", f"Very cold night ({m:.0f}C forecast)", label
    if m <= 10:
        label = f"आज रात {m:.0f}°C (ठंडी रात)"
        return 12, label, "cold_night", f"Cold night ({m:.0f}C forecast)", label
    if m <= 13:
        return 5, None, "cold_night", f"Cool night ({m:.0f}C forecast)", f"ठंडक भरी रात ({m:.0f}°C)"
    return 0, None, None, None, None


def _last_checkin_points(last_checkin, now: datetime):
    if not last_checkin:
        return 0, None, None, None, None
    try:
        ts = datetime.fromisoformat(last_checkin["ts"])
    except (KeyError, ValueError, TypeError):
        return 0, None, None, None, None
    if ts.tzinfo is None and now.tzinfo is not None:
        ts = ts.replace(tzinfo=now.tzinfo)
    elif ts.tzinfo is not None and now.tzinfo is None:
        now = now.replace(tzinfo=ts.tzinfo)
    if now - ts > timedelta(hours=48):
        return 0, None, None, None, None
    status = last_checkin.get("status")
    if status == "RED":
        label = "पिछली जांच में खतरे के संकेत (लाल)"
        return 15, label, "last_checkin", "Last check-in showed danger signs (RED)", label
    if status == "YELLOW":
        label = "पिछली जांच में चेतावनी (पीला)"
        return 8, label, "last_checkin", "Last check-in showed a warning (YELLOW)", label
    return 0, None, None, None, None


# Each contributor is (points, reason_hi or None, factor id, label_en, label_hi). reason_hi is the short line
# on the ASHA card (None when the factor is too small to mention); label_en / label_hi feed the "why" list.
def _contributors(baby: dict, days: int, min_c, last_checkin, now: datetime) -> list:
    return [
        _age_points(days),
        _weight_points(int(baby["birth_weight_g"])),
        (10, "समय से पहले जन्म", "preterm", "Born preterm", "समय से पहले जन्म") if baby.get("preterm")
        else (0, None, None, None, None),
        (8, "कच्चा घर", "kachha_house", "Kachha house (poor insulation)", "कच्चा घर") if baby.get("house_type") == "kachha"
        else (0, None, None, None, None),
        _cold_points(min_c),
        _last_checkin_points(last_checkin, now),
    ]


def why(parts: list, top: int = 3) -> list:
    """The biggest contributors to the score, largest first. weight is each one's share of the points
    added up (rounded down, so the list never sums to more than 1)."""
    total = sum(p[0] for p in parts)
    ranked = sorted((p for p in parts if p[0] > 0), key=lambda p: -p[0])[:top]
    return [{"factor": f, "label_en": en, "label_hi": hi, "weight": int(100 * pts / total) / 100}
            for pts, _, f, en, hi in ranked]


def why_for_row(row: dict, now: datetime, last_checkin=None) -> list:
    """`why` for a stored night row that has no why yet (rows written before this field existed)."""
    return why(_contributors(row, int(row["age_days"]), row.get("forecast_min_c"), last_checkin, now))


def score_baby(baby: dict, on: date, min_c, last_checkin=None, now: datetime | None = None):
    """Return a risk dict, or None if the baby is outside the 42-day window."""
    days = age_days(baby, on)
    if days < 0 or days > TRACK_DAYS:
        return None
    now = now or datetime.combine(on, datetime.min.time())
    parts = _contributors(baby, days, min_c, last_checkin, now)
    score = min(100, sum(p[0] for p in parts))
    band = HIGH if score >= 60 else MEDIUM if score >= 35 else LOW
    return {
        "baby_id": baby["id"],
        "age_days": days,
        "score": score,
        "band": band,
        "reasons_hi": [p[1] for p in parts if p[1]],
        "why": why(parts),
    }


def rank(babies, on: date, min_c, last_checkins=None, now=None):
    last_checkins = last_checkins or {}
    rows = []
    for b in babies:
        r = score_baby(b, on, min_c, last_checkins.get(b["id"]), now)
        if r:
            rows.append({**_public(b), **r})
    rows.sort(key=lambda r: (-r["score"], r["age_days"]))
    return rows


def _public(b):
    keys = ("name", "mother_name", "village", "asha_id", "birth_weight_g", "preterm", "house_type", "lat", "lon")
    return {k: b.get(k) for k in keys}
