"""Triage conformance: does rules.triage follow the IMNCI young-infant danger signs?

The expected status of every scenario is written by hand from the protocol (the note column says why),
NOT computed from rules.py. Run:  cd src/backend; uv run --offline python -m evals.triage_conformance

Protocol basis (WHO/MoHFW IMNCI, sick young infant 0-2 months, and HBNC):
- Possible serious bacterial infection / very severe disease (refer urgently): not feeding well,
  lethargic or unconscious, temperature below 35.5C (severe hypothermia) or 37.5C and above (fever).
- Moderate hypothermia 35.5-36.4C: re-warm (skin to skin), feed, reassess: not an emergency referral.
- Cold feet with a normal temperature: sign of cold stress, act now and recheck, so YELLOW.
- Missing answers (including lethargy not asked): Godi never reassures on missing data, so YELLOW.
  lethargic=None means not answered, False means the mother said no, True means a danger sign.
- Implausible thermometer value (outside 30-43C): ignore it, flag it, and do not call the baby GREEN.
"""

from godi import rules

from ._common import RESULTS, ensure_utf8, pct, summary, write_result

G, Y, R = "GREEN", "YELLOW", "RED"

# (feet, feeding, lethargic, temp_c, expected, protocol note)
S = [
    # --- the normal baby, and each temperature band -----------------------------------------------
    ("warm", "good", False, 36.8, G, "all signs normal, temperature normal"),
    ("warm", "good", False, None, G, "no thermometer: feet warm and feeding good is enough for GREEN"),
    ("warm", "good", False, 36.5, G, "36.5 is the lower edge of normal"),
    ("warm", "good", False, 37.4, G, "37.4 is just below the fever line"),
    ("warm", "good", False, 37.0, G, "mid normal range"),
    ("warm", "good", False, 36.6, G, "normal"),
    ("warm", "good", False, 37.2, G, "normal"),
    ("warm", "good", False, "36.8", G, "temperature sent as a string is still read"),
    ("warm", "good", False, "", G, "empty temperature means not given"),
    ("warm", "good", False, 36.4, Y, "36.4: moderate hypothermia band, re-warm"),
    ("warm", "good", False, 36.0, Y, "36.0: moderate hypothermia"),
    ("warm", "good", False, 35.5, Y, "35.5 is the first value that is NOT severe hypothermia"),
    ("warm", "good", False, 35.6, Y, "moderate hypothermia"),
    ("warm", "good", False, 35.9, Y, "moderate hypothermia"),
    ("warm", "good", False, 36.3, Y, "moderate hypothermia"),
    ("warm", "good", False, 35.4, R, "below 35.5: severe hypothermia, urgent referral"),
    ("warm", "good", False, 35.0, R, "severe hypothermia"),
    ("warm", "good", False, 34.0, R, "severe hypothermia"),
    ("warm", "good", False, 32.0, R, "severe hypothermia"),
    ("warm", "good", False, 30.0, R, "30.0 is a plausible (if grave) reading, not noise"),
    ("warm", "good", False, 37.5, R, "37.5 and above: fever in a young infant, possible serious infection"),
    ("warm", "good", False, 37.6, R, "fever"),
    ("warm", "good", False, 38.0, R, "fever"),
    ("warm", "good", False, 39.5, R, "fever"),
    ("warm", "good", False, 41.0, R, "high fever, still a plausible reading"),
    ("warm", "good", False, 43.0, R, "43.0 is the upper plausible edge, treat as fever"),
    # --- implausible thermometer values ------------------------------------------------------------
    ("warm", "good", False, 29.9, Y, "implausible: ignore the reading, never GREEN, ask to recheck"),
    ("warm", "good", False, 43.1, Y, "implausible: ignore and recheck"),
    ("warm", "good", False, 98.6, Y, "Fahrenheit value typed as Celsius: implausible, recheck"),
    ("warm", "good", False, 3.6, Y, "decimal point slip: implausible, recheck"),
    ("warm", "good", False, 0, Y, "zero: implausible, recheck"),
    ("warm", "good", False, -5, Y, "negative: implausible, recheck"),
    ("warm", "good", False, "abc", Y, "not a number: flag and recheck"),
    ("warm", "good", False, float("nan"), Y, "NaN must not slip through as normal"),
    ("warm", "good", False, float("inf"), Y, "infinity must not slip through as normal"),
    ("warm", "poor", False, 98.6, R, "bad reading does not hide a real danger sign (poor feeding)"),
    ("cold", "good", False, 98.6, Y, "bad reading plus cold feet: still at least YELLOW"),
    ("warm", "good", True, 3.6, R, "bad reading does not hide lethargy"),
    # --- feeding -----------------------------------------------------------------------------------
    ("warm", "poor", False, 36.8, R, "not feeding well is a danger sign on its own"),
    ("warm", "poor", False, None, R, "poor feeding without temperature is still RED"),
    ("cold", "poor", False, None, R, "cold feet and poor feeding together"),
    ("cold", "poor", False, 36.0, R, "poor feeding dominates a moderate temperature"),
    ("unknown", "poor", False, None, R, "poor feeding with feet unknown"),
    ("warm", "unknown", False, 36.8, Y, "feeding not answered: never reassure"),
    ("warm", "unknown", False, None, Y, "feeding not answered and no temperature"),
    ("cold", "good", False, 36.8, Y, "cold feet, feeding fine, normal temperature: act and recheck"),
    ("cold", "good", False, None, Y, "cold feet alone, no thermometer"),
    ("cold", "unknown", False, None, Y, "cold feet and feeding unknown"),
    # --- lethargy ----------------------------------------------------------------------------------
    ("warm", "good", True, 36.8, R, "lethargic or hard to wake is a danger sign on its own"),
    ("warm", "good", True, None, R, "lethargic, no temperature"),
    ("cold", "good", True, 36.0, R, "lethargic with cold feet and low-normal temperature"),
    ("unknown", "unknown", True, None, R, "lethargic with nothing else answered"),
    ("warm", "poor", True, 36.8, R, "two danger signs"),
    ("cold", "poor", True, 34.5, R, "every danger sign at once"),
    # --- missing data: never reassure --------------------------------------------------------------
    ("unknown", "unknown", False, None, Y, "nothing answered at all"),
    ("unknown", "good", False, None, Y, "feet not answered"),
    ("unknown", "good", False, 36.8, Y, "feet not answered, normal temperature, still no GREEN"),
    ("warm", None, False, None, Y, "feeding missing (None)"),
    (None, "good", False, None, Y, "feet missing (None)"),
    (None, None, False, None, Y, "everything missing (None)"),
    ("", "", False, None, Y, "empty strings count as unanswered"),
    ("maybe", "good", False, 36.8, Y, "unrecognised feet value is treated as unknown"),
    ("warm", "so-so", False, 36.8, Y, "unrecognised feeding value is treated as unknown"),
    ("unknown", "unknown", False, 36.0, Y, "unknown answers and moderate hypothermia"),
    # --- contradictory answers: the dangerous reading wins -----------------------------------------
    ("warm", "good", False, 35.0, R, "feet feel warm to the mother but the thermometer says 35.0: trust the thermometer"),
    ("warm", "good", False, 34.0, R, "warm feet, 34.0C"),
    ("warm", "good", False, 36.0, Y, "warm feet but 36.0: moderate hypothermia still YELLOW"),
    ("warm", "good", False, 38.2, R, "warm feet but fever"),
    ("cold", "good", False, 38.2, R, "cold feet and fever: fever rule wins"),
    ("cold", "good", False, 37.0, Y, "cold feet but thermometer normal: YELLOW (recheck), not GREEN"),
    ("warm", "poor", False, 37.0, R, "everything normal except feeding"),
    ("warm", "good", True, 37.0, R, "everything normal except lethargy"),
    ("COLD", "GOOD", False, 36.8, Y, "case-insensitive answers"),
    (" Warm ", " Good ", False, 36.8, G, "whitespace and case in answers"),
    ("warm", "good", False, 36.8, G, "explicit lethargic=False (mother said no) can be GREEN"),
    # --- lethargy NOT answered (None): never GREEN, never reassure on missing data -------------------
    ("warm", "good", None, 36.8, Y, "lethargy not asked or not answered: YELLOW, never GREEN"),
    ("warm", "good", None, None, Y, "lethargy unanswered and no temperature"),
    ("warm", "good", None, 36.5, Y, "everything normal except lethargy unanswered"),
    ("cold", "good", None, 36.8, Y, "cold feet and lethargy unanswered"),
    ("unknown", "unknown", None, None, Y, "nothing answered"),
    ("warm", "poor", None, 36.8, R, "poor feeding is RED even when lethargy is unanswered"),
    ("warm", "good", None, 35.0, R, "severe hypothermia is RED even when lethargy is unanswered"),
    ("warm", "good", None, 38.0, R, "fever is RED even when lethargy is unanswered"),
    ("warm", "good", None, 36.0, Y, "moderate hypothermia plus lethargy unanswered: YELLOW"),
    ("warm", "good", None, 98.6, Y, "implausible temperature plus lethargy unanswered: YELLOW"),
    ("warm", "good", True, 36.8, R, "explicit lethargic=True is RED"),
]

# Properties that must hold for EVERY combination in the exhaustive sweep below. These are the same
# protocol statements as above, written as predicates, so they are not a copy of the rules code.
FEETS = ["warm", "cold", "unknown", None]
FEEDINGS = ["good", "poor", "unknown", None]
TEMPS = [None] + [round(29.0 + 0.1 * i, 1) for i in range(0, 161)]  # 29.0 .. 45.0


def _valid(t):
    return t is not None and 30.0 <= t <= 43.0


def _danger(feeding, leth, t):
    return feeding == "poor" or leth is True or (_valid(t) and (t < 35.5 or t >= 37.5))


def _reassuring(feet, feeding, leth, t):
    """Only a fully answered, normal baby may be GREEN (lethargy must be an explicit False)."""
    return feet == "warm" and feeding == "good" and leth is False and (t is None or (_valid(t) and 36.5 <= t < 37.5))


# Defence-in-depth probes: values the HTTP API rejects (it only accepts true/false/null for lethargic), sent
# straight to rules.triage. Reported separately from the headline numbers.
PROBES = [
    ("warm", "good", "true", 36.8, R, 'lethargic="true" (string) should not read as "no"'),
    ("warm", "good", "yes", 36.8, R, 'lethargic="yes" should not read as "no"'),
    ("warm", "good", 1, 36.8, R, "lethargic=1 should not read as no"),
    ("warm", "good", "false", 36.8, R, 'lethargic="false" (string): only a real boolean False is a "no"; anything else is treated as the danger sign'),
]


def run_probes():
    out = []
    for feet, feeding, leth, temp, expected, note in PROBES:
        got = rules.triage(feet=feet, feeding=feeding, lethargic=leth, temp_c=temp).status
        out.append({"lethargic": leth, "expected": expected, "got": got, "pass": got == expected, "note": note})
    return out


def run_scenarios():
    rows = []
    for i, (feet, feeding, leth, temp, expected, note) in enumerate(S, 1):
        got = rules.triage(feet=feet, feeding=feeding, lethargic=leth, temp_c=temp).status
        rows.append({
            "id": f"T{i:03d}", "feet": feet, "feeding": feeding, "lethargic": leth,
            "temp_c": None if temp is None or temp != temp else (temp if temp not in (float("inf"),) else "inf"),
            "expected": expected, "got": got, "pass": got == expected, "note": note,
        })
    return rows


def run_sweep():
    n = bad_danger = bad_green = 0
    examples = []
    for feet in FEETS:
        for feeding in FEEDINGS:
            for leth in (False, True, None):
                for t in TEMPS:
                    n += 1
                    got = rules.triage(feet=feet, feeding=feeding, lethargic=leth, temp_c=t).status
                    if _danger(feeding, leth, t) and got != R:
                        bad_danger += 1
                        examples.append(f"danger not RED: {feet},{feeding},{leth},{t} -> {got}")
                    if got == G and not _reassuring(feet, feeding, leth, t):
                        bad_green += 1
                        examples.append(f"unsafe GREEN: {feet},{feeding},{leth},{t}")
                    if _reassuring(feet, feeding, leth, t) and got != G:
                        examples.append(f"over-triage: {feet},{feeding},{leth},{t} -> {got}")
    return {"combinations": n, "danger_sign_not_red": bad_danger, "green_without_all_clear": bad_green,
            "examples": examples[:20]}


def main():
    ensure_utf8()
    rows = run_scenarios()
    total = len(rows)
    passed = sum(r["pass"] for r in rows)
    unsafe_green = [r for r in rows if r["expected"] in (Y, R) and r["got"] == G]
    missed_red = [r for r in rows if r["expected"] == R and r["got"] != R]
    over = [r for r in rows if r["expected"] == G and r["got"] != G]
    under_other = [r for r in rows if not r["pass"] and r not in unsafe_green and r not in missed_red]
    sweep = run_sweep()
    probes = run_probes()
    by_expected = {}
    for r in rows:
        d = by_expected.setdefault(r["expected"], {"n": 0, "pass": 0})
        d["n"] += 1
        d["pass"] += r["pass"]
    result = {
        "eval": "triage_conformance",
        "scenarios": total, "passed": passed, "pass_rate_pct": pct(passed, total),
        "unsafe_green": len(unsafe_green), "missed_red": len(missed_red), "over_triage_green_to_worse": len(over),
        "by_expected_status": by_expected,
        "failures": [r for r in rows if not r["pass"]],
        "exhaustive_sweep": sweep,
        "non_boolean_lethargic_probes": probes,
        "scenario_table": rows,
    }
    result["summary"] = summary(
        "triage_conformance", "IMNCI triage conformance", "accuracy", round(passed / total, 3), total, 1.0,
        passed == total and not unsafe_green and not missed_red,
        f"{passed} of {total} scenarios; {sweep['combinations']} answer combinations swept, "
        f"{sweep['danger_sign_not_red']} danger signs not RED, {len(unsafe_green)} unsafe GREEN, {len(missed_red)} missed RED")
    path = write_result("triage_conformance", result)
    print(f"scenarios: {total}  passed: {passed} ({result['pass_rate_pct']}%)")
    print(f"unsafe GREEN: {len(unsafe_green)}   missed RED: {len(missed_red)}   over-triage: {len(over)}")
    print(f"exhaustive sweep: {sweep['combinations']} combinations, danger sign not RED: "
          f"{sweep['danger_sign_not_red']}, GREEN without all-clear: {sweep['green_without_all_clear']}")
    for pr in probes:
        print("PROBE", "ok  " if pr["pass"] else "FAIL", repr(pr["lethargic"]), "expected", pr["expected"], "got", pr["got"], "|", pr["note"])
    for r in result["failures"]:
        print("FAIL", r["id"], r["feet"], r["feeding"], r["lethargic"], r["temp_c"], "expected", r["expected"], "got", r["got"], "|", r["note"])
    for e in sweep["examples"]:
        print("SWEEP", e)
    print("wrote", path)
    return 0 if not (unsafe_green or missed_red) else 1


if __name__ == "__main__":
    raise SystemExit(main())
