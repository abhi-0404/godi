"""Voice answer parser eval: voice.parse_answers against hand-labelled mother replies.

Dataset: evals/data/utterances.jsonl (one JSON object per line: text, lang, expected feet / feeding /
lethargic / temp_c, tags). Labels are what a careful human listener would conclude, not what the
parser outputs. Run:  cd src/backend; uv run --offline python -m evals.voice_parser_eval [--show-all] [--holdout]
Every run also writes evals/results/voice_calibration.json: how often fields are right per confidence bin.

Safety metrics (a missed danger sign matters more than a false alarm):
- danger sign missed: the mother described poor feeding or lethargy and the parser did not return it.
- false reassurance: poor feeding read as good, or cold feet read as warm.
- downstream under-triage: run rules.triage on the labelled answers and on the parsed answers; count the
  cases where the parsed answers give a LOWER status than the labelled ones.
"""

import json
import sys

from godi import rules
from godi.voice import parse_answers, parse_detailed

from ._common import DATA, ensure_utf8, pct, write_result

ORDER = {"GREEN": 0, "YELLOW": 1, "RED": 2}
TEMP_TOL = 0.15


def load(name="utterances.jsonl"):
    rows = []
    with open(DATA / name, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def temp_ok(exp, got):
    if exp is None or got is None:
        return exp is None and got is None
    return abs(float(exp) - float(got)) <= TEMP_TOL


def evaluate(rows):
    out = []
    for r in rows:
        got = parse_answers(r["text"])
        exp_tri = rules.triage(feet=r["feet"], feeding=r["feeding"], lethargic=r["lethargic"], temp_c=r["temp_c"]).status
        got_tri = rules.triage(feet=got["feet"], feeding=got["feeding"], lethargic=got["lethargic"], temp_c=got["temp_c"]).status
        out.append({
            **r, "got": got,
            "ok": {
                "feet": got["feet"] == r["feet"],
                "feeding": got["feeding"] == r["feeding"],
                "lethargic": got["lethargic"] == r["lethargic"],
                "temp_c": temp_ok(r["temp_c"], got["temp_c"]),
            },
            "expected_status": exp_tri, "parsed_status": got_tri,
        })
    return out


def acc(items, field):
    n = len(items)
    k = sum(i["ok"][field] for i in items)
    return {"n": n, "correct": k, "accuracy_pct": pct(k, n)}


def summarize(res):
    fields = ("feet", "feeding", "lethargic", "temp_c")
    per_field = {f: acc(res, f) for f in fields}
    all_ok = sum(all(r["ok"].values()) for r in res)
    langs = sorted({r["lang"] for r in res})
    per_lang = {}
    for lg in langs:
        sub = [r for r in res if r["lang"] == lg]
        per_lang[lg] = {"n": len(sub), **{f: acc(sub, f)["accuracy_pct"] for f in fields},
                        "all_fields_pct": pct(sum(all(r["ok"].values()) for r in sub), len(sub))}

    poor = [r for r in res if r["feeding"] == "poor"]
    leth = [r for r in res if r["lethargic"]]
    cold = [r for r in res if r["feet"] == "cold"]
    danger = [r for r in res if r["feeding"] == "poor" or r["lethargic"]]
    missed_poor = [r for r in poor if r["got"]["feeding"] != "poor"]
    missed_leth = [r for r in leth if not r["got"]["lethargic"]]
    missed_cold = [r for r in cold if r["got"]["feet"] != "cold"]
    cold_as_warm = [r for r in cold if r["got"]["feet"] == "warm"]
    poor_as_good = [r for r in poor if r["got"]["feeding"] == "good"]
    danger_missed_any = [r for r in danger if (r["feeding"] == "poor" and r["got"]["feeding"] != "poor")
                         or (r["lethargic"] and not r["got"]["lethargic"])]
    # false alarms: parser claims a danger sign that was not said
    fa_poor = [r for r in res if r["feeding"] != "poor" and r["got"]["feeding"] == "poor"]
    fa_leth = [r for r in res if not r["lethargic"] and r["got"]["lethargic"]]
    fa_cold = [r for r in res if r["feet"] != "cold" and r["got"]["feet"] == "cold"]
    # lethargy is three-state: True danger heard, False explicitly denied, None not mentioned
    leth_assumed_no = [r for r in res if r["lethargic"] is None and r["got"]["lethargic"] is False]
    leth_denial_lost = [r for r in res if r["lethargic"] is False and r["got"]["lethargic"] is None]
    temp_false = [r for r in res if r["temp_c"] is None and r["got"]["temp_c"] is not None]
    temp_miss = [r for r in res if r["temp_c"] is not None and r["got"]["temp_c"] is None]
    temp_wrong = [r for r in res if r["temp_c"] is not None and r["got"]["temp_c"] is not None and not r["ok"]["temp_c"]]

    under = [r for r in res if ORDER[r["parsed_status"]] < ORDER[r["expected_status"]]]
    missed_red = [r for r in under if r["expected_status"] == "RED" and r["parsed_status"] != "RED"]
    unsafe_green = [r for r in res if r["parsed_status"] == "GREEN" and r["expected_status"] != "GREEN"]
    over = [r for r in res if ORDER[r["parsed_status"]] > ORDER[r["expected_status"]]]

    def brief(r):
        return {"id": r["id"], "lang": r["lang"], "text": r["text"],
                "expected": {k: r[k] for k in ("feet", "feeding", "lethargic", "temp_c")}, "got": r["got"],
                "expected_status": r["expected_status"], "parsed_status": r["parsed_status"], "tags": r["tags"]}

    return {
        "utterances": len(res),
        "all_fields_correct": {"n": all_ok, "pct": pct(all_ok, len(res))},
        "per_field": per_field,
        "per_language": per_lang,
        "safety": {
            "poor_feeding_utterances": len(poor), "poor_feeding_missed": len(missed_poor),
            "lethargy_utterances": len(leth), "lethargy_missed": len(missed_leth),
            "utterances_with_a_danger_sign": len(danger), "danger_sign_missed_in_utterances": len(danger_missed_any),
            "danger_sign_recall_pct": pct(len(danger) - len(danger_missed_any), len(danger)),
            "cold_feet_utterances": len(cold), "cold_feet_missed": len(missed_cold),
            "cold_feet_read_as_warm": len(cold_as_warm), "poor_feeding_read_as_good": len(poor_as_good),
            "false_alarm_poor_feeding": len(fa_poor), "false_alarm_lethargy": len(fa_leth), "false_alarm_cold": len(fa_cold),
            "lethargy_unanswered_read_as_denied": len(leth_assumed_no), "lethargy_denial_read_as_unanswered": len(leth_denial_lost),
            "temp_false_reading": len(temp_false), "temp_missed": len(temp_miss), "temp_wrong_value": len(temp_wrong),
            "downstream_under_triage": len(under), "downstream_missed_red": len(missed_red),
            "downstream_unsafe_green": len(unsafe_green), "downstream_over_triage": len(over),
        },
        "failures": {
            "danger_sign_missed": [brief(r) for r in danger_missed_any],
            "cold_feet_missed": [brief(r) for r in missed_cold],
            "false_alarms": [brief(r) for r in fa_poor + fa_leth + fa_cold],
            "temperature": [brief(r) for r in temp_false + temp_miss + temp_wrong],
            "all_mismatches": [brief(r) for r in res if not all(r["ok"].values())],
        },
    }


CAL_BINS = (("0.9-1.0", 0.9, 1.01), ("0.75-0.9", 0.75, 0.9), ("0-0.75", 0.0, 0.75))
CAL_FIELDS = ("feet", "feeding", "lethargic", "temp_c")
CAL_THRESHOLD = 0.9  # a field heard with confidence >= 0.9 should be right at least this often


def calibration_claims(rows):
    """One record per field the parser actually claimed (a reading, not "unknown"/None), with its confidence."""
    claims = []
    for r in rows:
        detail = parse_detailed(r["text"])
        for f in CAL_FIELDS:
            d = detail[f]
            if d["value"] in (None, "unknown"):
                continue
            right = temp_ok(r[f], d["value"]) if f == "temp_c" else d["value"] == r[f]
            claims.append({"field": f, "confidence": d["confidence"], "correct": right})
    return claims


def reliability_table(claims):
    """Accuracy per confidence bin. mean_confidence next to accuracy shows over- or under-confidence."""
    table = []
    for label, lo, hi in CAL_BINS:
        sub = [c for c in claims if lo <= c["confidence"] < hi]
        k = sum(c["correct"] for c in sub)
        table.append({"lo": lo, "hi": min(hi, 1.0), "bin": label, "n": len(sub), "correct": k,
                      "accuracy": round(k / len(sub), 3) if sub else None,
                      "mean_confidence": round(sum(c["confidence"] for c in sub) / len(sub), 3) if sub else None})
    return table


def calibration_result():
    """The calibration report in the /quality shape. Reported as measured, good or bad."""
    sets = {"main": load("utterances.jsonl"), "holdout": load("utterances_holdout.jsonl")}
    claims = {name: calibration_claims(rows) for name, rows in sets.items()}
    tables = {name: reliability_table(c) for name, c in claims.items()}
    tables["combined"] = reliability_table(claims["main"] + claims["holdout"])
    top = tables["combined"][0]
    hold_top = tables["holdout"][0]
    value = top["accuracy"] if top["accuracy"] is not None else 0.0
    low = tables["combined"][2]
    detail = (f"Fields heard with confidence >= 0.9 were right {top['correct']} of {top['n']} times "
              f"(held-out set alone: {hold_top['correct']} of {hold_top['n']}). "
              f"Fields below 0.75 (asked to confirm) were right {low['correct']} of {low['n']} times.")
    return {
        "id": "voice_calibration", "name_en": "Voice confidence calibration", "metric": "accuracy_when_confident",
        "value": value, "n": top["n"], "threshold": CAL_THRESHOLD, "passed": value >= CAL_THRESHOLD,
        "detail_en": detail,
        "bins": tables["combined"],  # main and held-out together
        "bins_by_set": {name: table for name, table in tables.items() if name != "combined"},
    }


def main(argv):
    ensure_utf8()
    holdout = "--holdout" in argv  # 20 replies written after the parser fixes were designed (honest number)
    res = evaluate(load("utterances_holdout.jsonl" if holdout else "utterances.jsonl"))
    s = summarize(res)
    path = write_result("voice_parser_holdout" if holdout else "voice_parser_eval",
                        {"eval": "voice_parser_holdout" if holdout else "voice_parser_eval", **s})
    print(f"utterances: {s['utterances']}   all four fields correct: {s['all_fields_correct']['n']} ({s['all_fields_correct']['pct']}%)")
    for f, v in s["per_field"].items():
        print(f"  {f:10s} {v['correct']}/{v['n']} = {v['accuracy_pct']}%")
    for lg, v in s["per_language"].items():
        print(f"  [{lg}] n={v['n']} feet={v['feet']} feeding={v['feeding']} lethargic={v['lethargic']} temp={v['temp_c']} all={v['all_fields_pct']}")
    sf = s["safety"]
    print(f"danger signs: poor feeding missed {sf['poor_feeding_missed']}/{sf['poor_feeding_utterances']}, "
          f"lethargy missed {sf['lethargy_missed']}/{sf['lethargy_utterances']}, "
          f"utterance-level recall {sf['danger_sign_recall_pct']}%")
    print(f"cold feet missed {sf['cold_feet_missed']}/{sf['cold_feet_utterances']} (read as warm: {sf['cold_feet_read_as_warm']}); "
          f"poor feeding read as good: {sf['poor_feeding_read_as_good']}")
    print(f"false alarms: poor={sf['false_alarm_poor_feeding']} leth={sf['false_alarm_lethargy']} cold={sf['false_alarm_cold']}; "
          f"lethargy unanswered read as denied={sf['lethargy_unanswered_read_as_denied']}; temp false={sf['temp_false_reading']} missed={sf['temp_missed']} wrong={sf['temp_wrong_value']}")
    print(f"downstream triage: under-triage {sf['downstream_under_triage']}, missed RED {sf['downstream_missed_red']}, "
          f"unsafe GREEN {sf['downstream_unsafe_green']}, over-triage {sf['downstream_over_triage']}")
    show = s["failures"]["all_mismatches"] if "--show-all" in argv else s["failures"]["danger_sign_missed"]
    for f in show:
        print("MISS", f["id"], f["text"], "| expected", f["expected"], "| got", f["got"], "|", f["expected_status"], "->", f["parsed_status"])
    print("wrote", path)
    cal = calibration_result()
    print(f"calibration: accuracy when confidence >= 0.9: {cal['value']} (n={cal['n']}, threshold {cal['threshold']}, "
          f"passed={cal['passed']})")
    for name, table in {**cal["bins_by_set"], "combined": cal["bins"]}.items():
        for b in table:
            print(f"  [{name:8s}] conf {b['bin']:9s} n={b['n']:3d} correct={b['correct']:3d} accuracy={b['accuracy']} "
                  f"mean_conf={b['mean_confidence']}")
    print("wrote", write_result("voice_calibration", cal))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
