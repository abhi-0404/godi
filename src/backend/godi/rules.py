"""IMNCI-based danger-sign triage for a newborn check-in.

This module decides GREEN / YELLOW / RED. It is deterministic and has no AI in it:
the language model only phrases advice after this decision is made.
"""

from dataclasses import dataclass, field

GREEN = "GREEN"
YELLOW = "YELLOW"
RED = "RED"

HYPOTHERMIA_C = 35.5  # IMNCI: below this is hypothermia
NORMAL_LOW_C = 36.5  # WHO normal lower bound
FEVER_C = 37.5  # IMNCI young infant: fever is a sign of possible serious infection
PLAUSIBLE_MIN_C = 30.0
PLAUSIBLE_MAX_C = 43.0

REASONS_HI = {
    "temp_low_danger": "तापमान 35.5°C से कम है (बहुत ठंडा)",
    "temp_fever": "तापमान 37.5°C या उससे ज़्यादा है (बुखार)",
    "feeding_poor": "बच्चा ठीक से दूध नहीं पी रहा",
    "lethargic": "बच्चा बहुत सुस्त है या मुश्किल से जागता है",
    "temp_low": "तापमान थोड़ा कम है (35.5 से 36.4°C)",
    "feet_cold": "बच्चे के पैर ठंडे हैं",
    "feet_unknown": "पैरों की जानकारी नहीं मिली",
    "feeding_unknown": "दूध पीने की जानकारी नहीं मिली",
    "lethargy_unknown": "सुस्ती की जानकारी नहीं मिली",
    "temp_invalid": "थर्मामीटर की रीडिंग सही नहीं लगती, दोबारा देखें",
}

CONFIRM_BELOW = 0.75  # a spoken answer heard with less confidence than this needs a tap to confirm
CONF_HIGH = 0.9

# What each reason code means, for the explanation shown with every result. "source" is the IMNCI
# (Integrated Management of Neonatal and Childhood Illness) young-infant sign the rule implements.
_SAFETY_RULE = "Godi safety rule: IMNCI asks about this sign, so a missing answer is never read as no"
RULE_META = {
    "temp_low_danger": ("RED", "Temperature below 35.5C", "IMNCI young infant: hypothermia"),
    "temp_fever": ("RED", "Temperature 37.5C or above", "IMNCI young infant: fever, possible serious bacterial infection"),
    "feeding_poor": ("RED", "Not feeding well", "IMNCI young infant: not feeding well"),
    "lethargic": ("RED", "Very sleepy or hard to wake", "IMNCI young infant: lethargic or unconscious"),
    "temp_low": ("YELLOW", "Temperature slightly low (35.5 to 36.4C)",
                 "IMNCI young infant: mild hypothermia (WHO normal range is 36.5 to 37.5C)"),
    "feet_cold": ("YELLOW", "Feet are cold", "IMNCI young infant: cold to touch, early sign of hypothermia"),
    "feet_unknown": ("YELLOW", "Feet were not checked", _SAFETY_RULE),
    "feeding_unknown": ("YELLOW", "Feeding was not answered", _SAFETY_RULE),
    "lethargy_unknown": ("YELLOW", "Sleepiness was not answered", _SAFETY_RULE),
    "temp_invalid": ("YELLOW", "Thermometer reading looks wrong", "Godi input check: plausible range is 30 to 43C"),
}


@dataclass
class Triage:
    status: str
    reasons: list = field(default_factory=list)  # reason codes
    temp_c: float | None = None  # the temperature actually used, if any

    @property
    def reasons_hi(self) -> list:
        return [REASONS_HI[r] for r in self.reasons]


def _norm(value, allowed, default="unknown"):
    if value is None:
        return default
    v = str(value).strip().lower()
    return v if v in allowed else default


def triage(feet=None, feeding=None, lethargic=None, temp_c=None) -> Triage:
    """lethargic: True (danger sign), False (mother said no), None (not answered: never read as no)."""
    feet = _norm(feet, {"warm", "cold"})
    feeding = _norm(feeding, {"good", "poor"})
    lethargy_unknown = lethargic is None
    # Only an explicit False is a "no". Any other value ("yes", 1, "true") is treated as the danger sign.
    lethargic = not lethargy_unknown and lethargic is not False

    reasons = []
    used_temp = None
    if temp_c is not None and temp_c != "":
        try:
            t = float(temp_c)
        except (TypeError, ValueError):
            t = None
        if t is None or not (PLAUSIBLE_MIN_C <= t <= PLAUSIBLE_MAX_C):
            reasons.append("temp_invalid")
        else:
            used_temp = t

    red = []
    if used_temp is not None and used_temp < HYPOTHERMIA_C:
        red.append("temp_low_danger")
    if used_temp is not None and used_temp >= FEVER_C:
        red.append("temp_fever")
    if feeding == "poor":
        red.append("feeding_poor")
    if lethargic:
        red.append("lethargic")
    if red:
        return Triage(RED, red + reasons, used_temp)

    yellow = []
    if used_temp is not None and used_temp < NORMAL_LOW_C:
        yellow.append("temp_low")
    if feet == "cold":
        yellow.append("feet_cold")
    if feet == "unknown":
        yellow.append("feet_unknown")
    if feeding == "unknown":
        yellow.append("feeding_unknown")
    if lethargy_unknown:
        yellow.append("lethargy_unknown")
    if yellow or "temp_invalid" in reasons:
        return Triage(YELLOW, yellow + reasons, used_temp)

    return Triage(GREEN, reasons, used_temp)


# ---- confidence ---------------------------------------------------------------------

def _temp_is_alarming(t) -> bool:
    """A reading that on its own would raise the status (or is invalid): never dropped for low confidence."""
    try:
        v = float(t)
    except (TypeError, ValueError):
        return True
    return not (PLAUSIBLE_MIN_C <= v <= PLAUSIBLE_MAX_C) or v < NORMAL_LOW_C or v >= FEVER_C


def apply_confidence(answers: dict, confidence: dict):
    """Make low-confidence answers safe: a doubtful answer can raise the status, never lower it.

    Alarming readings (poor feeding, lethargy, cold feet, a low or high temperature) stay as heard, so a
    danger sign that is possible but unsure counts as present. A doubtful *reassuring* reading (good feeding,
    warm feet, "not lethargic", a normal temperature) is not trusted: it becomes unanswered, which triage
    already treats as a warning and never as "no" (same rule as unanswered lethargy).

    Returns (safe_answers, treated_as) where treated_as maps each changed field to what it was read as.
    """
    safe = dict(answers)
    treated = {}

    def doubtful(field):
        return confidence.get(field, 1.0) < CONFIRM_BELOW

    if doubtful("feet") and safe.get("feet") == "warm":
        safe["feet"], treated["feet"] = "unknown", "unknown"
    if doubtful("feeding") and safe.get("feeding") == "good":
        safe["feeding"], treated["feeding"] = "unknown", "unknown"
    if doubtful("lethargic") and safe.get("lethargic") is False:
        safe["lethargic"], treated["lethargic"] = None, "unanswered"
    if doubtful("temp_c") and safe.get("temp_c") is not None and not _temp_is_alarming(safe["temp_c"]):
        safe["temp_c"], treated["temp_c"] = None, "ignored"
    return safe, treated


def decision_confidence(inputs: dict) -> dict:
    """The rules are deterministic, so the decision is only as sure as its weakest input."""
    given = [(k, v["confidence"]) for k, v in inputs.items() if v.get("via") != "missing"]
    missing = [k for k, v in inputs.items() if v.get("via") == "missing"]
    weakest, score = min(given, key=lambda kv: kv[1], default=(None, 1.0))
    level = "high" if score >= CONF_HIGH else "medium" if score >= CONFIRM_BELOW else "low"
    if level == "high":
        reason = "Rules are deterministic and every answer given was clear"
    else:
        reason = f"Rules are deterministic; confidence is limited by the weakest answer ({weakest}, {score:.2f})"
    if missing:
        reason += "; not answered: " + ", ".join(missing) + " (treated cautiously, never as safe)"
    return {"level": level, "score": round(score, 2), "reason_en": reason}


def explain(t: Triage, inputs: dict) -> dict:
    """The explanation block of a check-in result: which rules fired, on what inputs, and how sure."""
    fired = []
    for code in t.reasons:
        level, label_en, source = RULE_META[code]
        fired.append({"id": code, "level": level, "label_hi": REASONS_HI[code], "label_en": label_en, "source": source})
    return {"rules_fired": fired, "inputs": inputs, "decision_confidence": decision_confidence(inputs)}
