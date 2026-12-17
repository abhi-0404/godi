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
