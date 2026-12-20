"""Trust layer A: voice confidence, the safety rule for doubtful answers, the explanation, why-first."""

import itertools
from datetime import date, datetime

import pytest

from godi import rules, voice
from godi.risk import score_baby, why, why_for_row
from godi.rules import CONFIRM_BELOW, apply_confidence, triage
from test_api import app, call, ok  # noqa: F401  (app is a fixture)
from test_voice import FakeS3, FakeTranscribe

ORDER = {"GREEN": 0, "YELLOW": 1, "RED": 2}


def conf(text, field, words=None):
    return voice.parse_detailed(text, words)[field]


# ---- per-field confidence ------------------------------------------------------------

@pytest.mark.parametrize("text,field,value", [
    ("पैर ठंडे हैं", "feet", "cold"),
    ("पैर गर्म हैं", "feet", "warm"),
    ("दूध नहीं पी रहा", "feeding", "poor"),
    ("बच्चा दूध पी रहा है", "feeding", "good"),
    ("बच्चा सुस्त है", "lethargic", True),
    ("बच्चा उठ नहीं रहा", "lethargic", True),
    ("तापमान 36.5", "temp_c", 36.5),
])
def test_clear_statements_are_confident(text, field, value):
    r = conf(text, field)
    assert r["value"] == value and r["confidence"] >= 0.9 and r["needs_confirm"] is False


@pytest.mark.parametrize("text,field,value,high", [
    ("बच्चा बहुत सोता है", "lethargic", True, 0.75),  # sleeping a lot is ambiguous in a newborn
    ("बच्चा नींद में है", "lethargic", True, 0.75),
    ("शायद दूध नहीं पी रहा", "feeding", "poor", 0.75),  # hedged
    ("पैर गर्म हैं और ठंडे भी हैं", "feet", "cold", 0.75),  # conflicting cues
    ("दूध पीता है लेकिन कभी कभी नहीं पीता", "feeding", "poor", 0.75),  # clauses disagree
    ("36.5 और 37.2", "temp_c", 36.5, 0.75),  # two different readings
])
def test_ambiguous_statements_need_confirmation(text, field, value, high):
    r = conf(text, field)
    assert r["value"] == value and r["confidence"] < high and r["needs_confirm"] is True


def test_negated_readings_are_less_sure_than_direct_ones():
    direct, negated = conf("पैर गर्म हैं", "feet"), conf("पैर ठंडे नहीं हैं", "feet")
    assert negated["value"] == "warm" and 0.75 <= negated["confidence"] < direct["confidence"]
    assert conf("बच्चा सुस्त नहीं है", "lethargic")["confidence"] < conf("बच्चा सुस्त है", "lethargic")["confidence"]


def test_denying_a_weak_lethargy_word_needs_confirmation():
    r = conf("नींद नहीं आ रही", "lethargic")
    assert r["value"] is False and r["needs_confirm"] is True


def test_dialect_wording_is_capped():
    r = conf("दूध नइखे पियत", "feeding")
    assert r["value"] == "poor" and 0.75 <= r["confidence"] <= 0.85


def test_weak_or_indirect_cues_are_less_sure_than_outright_ones():
    assert conf("कम दूध पी रहा है", "feeding")["confidence"] < conf("दूध नहीं पी रहा", "feeding")["confidence"]


def test_inferred_temperatures_are_less_sure_than_digits_with_a_decimal():
    assert conf("36.5", "temp_c")["confidence"] > conf("सैंतीस", "temp_c")["confidence"] >= 0.75
    f = conf("98.6", "temp_c")  # Fahrenheit, converted
    assert f["value"] == 37.0 and f["confidence"] < 0.95


def test_unmentioned_fields_have_nothing_to_doubt():
    r = voice.parse_detailed("hello")
    assert {k: (v["value"], v["confidence"], v["needs_confirm"]) for k, v in r.items()} == {
        "feet": ("unknown", 1.0, False), "feeding": ("unknown", 1.0, False),
        "lethargic": (None, 1.0, False), "temp_c": (None, 1.0, False)}


def test_detail_values_match_parse_answers():
    for text in ("पैर ठंडे हैं दूध नहीं पी रहा", "बच्चा सुस्त नहीं है 36.8", "feet are not warm, not feeding", ""):
        assert {k: v["value"] for k, v in voice.parse_detailed(text).items()} == voice.parse_answers(text)


def test_low_transcribe_word_confidence_lowers_the_answer():
    text = "पैर ठंडे हैं"
    sure = [{"text": "पैर", "confidence": 0.99}, {"text": "ठंडे", "confidence": 0.98}, {"text": "हैं", "confidence": 0.99}]
    unsure = [{"text": "पैर", "confidence": 0.99}, {"text": "ठंडे", "confidence": 0.45}, {"text": "हैं", "confidence": 0.99}]
    assert conf(text, "feet", sure)["needs_confirm"] is False
    low = conf(text, "feet", unsure)
    assert low["value"] == "cold" and low["needs_confirm"] is True and low["confidence"] < conf(text, "feet")["confidence"]


def test_bad_word_payloads_are_ignored():
    for bad in (None, [], "x", [1, None, {"text": "a"}, {"text": "ठंडे", "confidence": "x"}, {"text": "b", "confidence": 7}]):
        assert conf("पैर ठंडे हैं", "feet", bad)["confidence"] == 0.95


def test_transcription_result_returns_word_confidences(monkeypatch):
    class Job:
        def get_transcription_job(self, TranscriptionJobName):
            return {"TranscriptionJob": {"TranscriptionJobStatus": "COMPLETED", "Transcript": {"TranscriptFileUri": "u"}}}

    monkeypatch.setattr(voice, "_get_client", lambda name: Job())
    data = {"results": {"transcripts": [{"transcript": "पैर ठंडे हैं"}], "items": [
        {"type": "pronunciation", "alternatives": [{"content": "पैर", "confidence": "0.98"}]},
        {"type": "pronunciation", "alternatives": [{"content": "ठंडे", "confidence": "0.41"}]},
        {"type": "punctuation", "alternatives": [{"content": ".", "confidence": "0.0"}]}]}}
    out = voice.transcription_result("godi-x", fetch=lambda url: data)
    assert out["words"] == [{"text": "पैर", "confidence": 0.98}, {"text": "ठंडे", "confidence": 0.41}]


# ---- safety: a doubtful answer never makes the result safer ---------------------------

FEET = ["warm", "cold", "unknown"]
FEEDING = ["good", "poor", "unknown"]
LETHARGIC = [True, False, None]
TEMPS = [None, 34.0, 35.8, 36.8, 37.6, 12.0]


def _status(a):
    return triage(a["feet"], a["feeding"], a["lethargic"], a["temp_c"]).status


def _combos():
    for feet, feeding, leth, temp in itertools.product(FEET, FEEDING, LETHARGIC, TEMPS):
        yield {"feet": feet, "feeding": feeding, "lethargic": leth, "temp_c": temp}


def test_lowering_confidence_never_lowers_severity_in_any_combination():
    fields = ("feet", "feeding", "lethargic", "temp_c")
    checked = 0
    for a in _combos():
        base = ORDER[_status(a)]
        for n in range(1, len(fields) + 1):
            for doubtful in itertools.combinations(fields, n):
                safe, _ = apply_confidence(a, {f: 0.4 for f in doubtful})
                assert ORDER[_status(safe)] >= base, (a, doubtful)
                checked += 1
    assert checked == 3 * 3 * 3 * 6 * 15


def test_doubtful_danger_sign_is_still_present():
    a = {"feet": "cold", "feeding": "poor", "lethargic": True, "temp_c": 34.0}
    safe, treated = apply_confidence(a, {f: 0.1 for f in a})
    assert safe == a and treated == {} and _status(safe) == "RED"
    for field in ("feeding", "lethargic", "temp_c"):
        only = {"feet": "warm", "feeding": "good", "lethargic": False, "temp_c": 36.8}
        only[field] = {"feeding": "poor", "lethargic": True, "temp_c": 34.0}[field]
        safe, _ = apply_confidence(only, {field: 0.2})
        assert _status(safe) == "RED"


def test_doubtful_reassurance_is_never_green():
    a = {"feet": "warm", "feeding": "good", "lethargic": False, "temp_c": 36.8}
    assert _status(a) == "GREEN"
    for field in ("feet", "feeding", "lethargic"):
        safe, treated = apply_confidence(a, {field: 0.5})
        assert field in treated and _status(safe) == "YELLOW"
    safe, treated = apply_confidence(a, {"temp_c": 0.5})
    assert treated == {"temp_c": "ignored"} and _status(safe) == "GREEN"  # a normal temperature never made it GREEN


def test_confident_answers_pass_through_untouched():
    for a in _combos():
        assert apply_confidence(a, {f: CONFIRM_BELOW for f in a}) == (a, {})


def test_checkin_with_unsure_voice_does_not_go_green(app):  # noqa: F811
    words = [{"text": w, "confidence": 0.3} for w in "पैर गर्म हैं दूध पी रहा है".split()]
    out = ok("POST", "/checkin", body={"baby_id": "B01", "lethargic": False, "temp_c": 36.8,
                                       "transcript": "पैर गर्म हैं दूध पी रहा है", "transcript_words": words})
    assert out["status"] == "YELLOW"
    inputs = out["explanation"]["inputs"]
    assert inputs["feet"]["needs_confirm"] and inputs["feet"]["treated_as"] == "unknown"
    assert inputs["feeding"]["needs_confirm"] and inputs["feeding"]["treated_as"] == "unknown"
    assert out["explanation"]["decision_confidence"]["level"] == "low"


def test_checkin_unsure_danger_sign_stays_red(app):  # noqa: F811
    out = ok("POST", "/checkin", body={"baby_id": "B01", "transcript": "शायद बच्चा बहुत सोता है"})
    assert out["status"] == "RED" and out["explanation"]["inputs"]["lethargic"]["needs_confirm"] is True


def test_transcript_words_must_be_a_list(app):  # noqa: F811
    assert call("POST", "/checkin", body={"baby_id": "B01", "transcript": "hi", "transcript_words": "x"})[0] == 400


# ---- explanation ---------------------------------------------------------------------

def test_every_reason_code_has_an_explanation():
    assert set(rules.RULE_META) == set(rules.REASONS_HI)
    for level, label_en, source in rules.RULE_META.values():
        assert level in ("RED", "YELLOW") and label_en and source


def test_explanation_shape_for_a_tapped_red_checkin(app):  # noqa: F811
    out = ok("POST", "/checkin", body={"baby_id": "B01", "feet": "cold", "feeding": "good", "lethargic": False, "temp_c": 35.2})
    ex = out["explanation"]
    assert out["status"] == "RED"
    fired = {r["id"]: r for r in ex["rules_fired"]}
    assert set(fired) == {"temp_low_danger"}
    r = fired["temp_low_danger"]
    assert r["level"] == "RED" and r["label_hi"] == rules.REASONS_HI["temp_low_danger"]
    assert r["label_en"] == "Temperature below 35.5C" and "IMNCI" in r["source"]
    assert ex["inputs"] == {
        "feet": {"value": "cold", "via": "tap", "confidence": 1.0},
        "feeding": {"value": "good", "via": "tap", "confidence": 1.0},
        "lethargic": {"value": False, "via": "tap", "confidence": 1.0},
        "temp_c": {"value": 35.2, "via": "tap", "confidence": 1.0}}
    assert ex["decision_confidence"]["level"] == "high" and ex["decision_confidence"]["score"] == 1.0
    assert [x["id"] for x in ex["rules_fired"]] == [c for c in out["explanation"]["rules_fired"] and ["temp_low_danger"]]


def test_explanation_marks_voice_missing_and_confidence(app):  # noqa: F811
    out = ok("POST", "/checkin", body={"baby_id": "B01", "lethargic": False, "transcript": "दूध कम पी रहा है"})
    inputs = out["explanation"]["inputs"]
    assert inputs["feeding"]["via"] == "voice" and inputs["feeding"]["value"] == "poor"
    assert inputs["feeding"]["confidence"] == 0.8 and "needs_confirm" not in inputs["feeding"]
    assert inputs["feet"] == {"value": "unknown", "via": "missing", "confidence": 1.0}
    assert inputs["temp_c"] == {"value": None, "via": "missing", "confidence": 1.0}
    dc = out["explanation"]["decision_confidence"]
    assert dc["level"] == "medium" and dc["score"] == 0.8
    assert dc["reason_en"].startswith("Rules are deterministic; confidence is limited by the weakest answer (feeding, 0.80)")
    assert "not answered: feet, temp_c" in dc["reason_en"]
    assert out["reasons_hi"] == [r["label_hi"] for r in out["explanation"]["rules_fired"]]


def test_tap_overrides_voice_in_the_explanation(app):  # noqa: F811
    out = ok("POST", "/checkin", body={"baby_id": "B01", "feet": "cold", "lethargic": False,
                                       "transcript": "पैर गर्म हैं दूध पी रहा है"})
    assert out["explanation"]["inputs"]["feet"]["via"] == "tap"
    assert out["explanation"]["inputs"]["feeding"]["via"] == "voice"


def test_decision_confidence_levels():
    def level(score):
        return rules.decision_confidence({"a": {"confidence": 1.0}, "b": {"confidence": score}})["level"]
    assert [level(s) for s in (1.0, 0.9, 0.89, 0.75, 0.74, 0.1)] == ["high", "high", "medium", "medium", "low", "low"]
    assert rules.decision_confidence({})["score"] == 1.0


# ---- why-first -----------------------------------------------------------------------

TODAY = date(2026, 12, 17)
NOW = datetime(2026, 12, 17, 18, 0)  # naive on purpose: stored check-in times are aware


def sample(**kw):
    b = {"id": "X", "seed_date": TODAY.isoformat(), "age_days_at_seed": 9, "birth_weight_g": 1800,
         "preterm": True, "house_type": "kachha"}
    b.update(kw)
    return b


def test_why_lists_top_three_largest_first_with_both_languages():
    r = score_baby(sample(), TODAY, 4)
    w = r["why"]
    assert [x["factor"] for x in w] == ["cold_night", "low_birth_weight", "age"]  # 30, 22, 18 of 88
    assert w[1]["label_en"] == "Low birth weight (1.8 kg)" and w[1]["label_hi"]
    assert all(x["label_hi"] and x["label_en"] for x in w)
    assert [x["weight"] for x in w] == sorted((x["weight"] for x in w), reverse=True)
    assert w[0]["weight"] == 0.34  # 30 / 88, rounded down


def test_why_weights_never_sum_above_one():
    for age, grams, preterm, house, cold, last in itertools.product(
            (0, 10, 20, 40), (1200, 1800, 2200, 3000), (True, False), ("kachha", "pucca"),
            (None, 2, 6, 9, 12, 20), (None, {"ts": "2026-12-17T08:00:00+05:30", "status": "RED"})):
        b = sample(age_days_at_seed=age, birth_weight_g=grams, preterm=preterm, house_type=house)
        r = score_baby(b, TODAY, cold, last)
        total = sum(x["weight"] for x in r["why"])
        assert len(r["why"]) <= 3 and 0 <= total <= 1, (b, cold, r["why"])


def test_why_is_empty_when_nothing_contributes():
    assert why([(0, None, None, None, None)]) == []


def test_tonight_has_why_per_baby_and_old_rows_get_one(app):  # noqa: F811
    out = ok("GET", "/tonight", query={"asha_id": "A1"})
    assert out["babies"] and all(1 <= len(b["why"]) <= 3 for b in out["babies"] if b["score"] > 0)
    for b in out["babies"]:
        assert sum(x["weight"] for x in b["why"]) <= 1
    first = out["babies"][0]
    row = {k: v for k, v in first.items() if k != "why"}
    assert why_for_row(row, NOW) == first["why"]
    checked = {"ts": NOW.date().isoformat() + "T09:00:00+05:30", "status": "RED"}  # aware timestamp, naive default "now"
    plain = {**row, "birth_weight_g": 3000, "preterm": False, "house_type": "pucca", "forecast_min_c": 20, "age_days": 30}
    assert [x["factor"] for x in why_for_row(plain, NOW, checked)] == ["last_checkin", "age"]


# ---- input hardening (tester T-1, T-2) -----------------------------------------------

@pytest.mark.parametrize("field", ["feet", "feeding"])
@pytest.mark.parametrize("bad", [["cold"], {"a": 1}, 5, True])
def test_checkin_rejects_non_string_feet_and_feeding(app, field, bad):  # noqa: F811
    status, data = call("POST", "/checkin", body={"baby_id": "B01", field: bad})
    assert status == 400 and field in data["error"]


def test_unknown_baby_404_does_not_echo_unsafe_ids(app):  # noqa: F811
    status, data = call("GET", "/prompt-audio", query={"baby_id": "<script>alert(1)</script>"})
    assert status == 404 and "baby_id" not in data and "<" not in str(data)
    status, data = call("POST", "/checkin", body={"baby_id": "B99"})
    assert status == 404 and data["baby_id"] == "B99"  # a plain id is echoed


# ---- frontend contract: voice_confidence in, confidence out --------------------------

def test_checkin_voice_confidence_marks_fields_as_voice(app):  # noqa: F811
    out = ok("POST", "/checkin", body={"baby_id": "B01", "feet": "warm", "feeding": "good", "lethargic": False,
                                       "temp_c": 36.8, "voice_confidence": {"feet": 0.93, "feeding": 0.62}})
    inputs = out["explanation"]["inputs"]
    assert inputs["feet"] == {"value": "warm", "via": "voice", "confidence": 0.93}
    assert inputs["feeding"]["via"] == "voice" and inputs["feeding"]["confidence"] == 0.62
    assert inputs["feeding"]["needs_confirm"] is True and inputs["feeding"]["treated_as"] == "unknown"
    assert inputs["lethargic"]["via"] == "tap" and inputs["temp_c"]["via"] == "tap"
    assert out["status"] == "YELLOW"  # unsure "feeding is good" is not trusted
    assert out["explanation"]["decision_confidence"]["score"] == 0.62


def test_checkin_voice_confidence_ignores_fields_with_no_answer_and_validates(app):  # noqa: F811
    out = ok("POST", "/checkin", body={"baby_id": "B01", "voice_confidence": {"temp_c": 0.2}})
    assert out["explanation"]["inputs"]["temp_c"]["via"] == "missing"
    for bad in ("x", {"colour": 0.5}, {"feet": 1.5}, {"feet": "high"}, {"feet": True}, [0.5]):
        assert call("POST", "/checkin", body={"baby_id": "B01", "voice_confidence": bad})[0] == 400, bad


def test_voice_parse_returns_confidence_next_to_answers(app, monkeypatch):  # noqa: F811
    tr = FakeTranscribe(["COMPLETED"])
    monkeypatch.setattr(voice, "_get_client", {"s3": FakeS3(), "transcribe": tr}.__getitem__)
    monkeypatch.setattr(voice, "_fetch_json", lambda url: {"results": {"transcripts": [{"transcript": "पैर ठंडे हैं, शायद दूध नहीं पी रहा"}]}})
    job = "godi-" + "a" * 32
    done = ok("GET", "/voice/parse", query={"job": job})
    assert done["answers"]["feet"] == "cold" and done["answers"]["feeding"] == "poor"
    assert set(done["confidence"]) == {"feet", "feeding", "lethargic", "temp_c"}
    assert done["confidence"]["feet"] == 0.95 and done["confidence"]["feeding"] == 0.6
    assert done["needs_confirm"] == ["feeding"]


def test_calibration_eval_shape():
    from evals.voice_parser_eval import calibration_result

    cal = calibration_result()
    assert {"id", "name_en", "metric", "value", "n", "threshold", "passed", "detail_en", "bins"} <= set(cal)
    assert [(b["lo"], b["hi"]) for b in cal["bins"]] == [(0.9, 1.0), (0.75, 0.9), (0.0, 0.75)]
    assert all({"lo", "hi", "n", "accuracy"} <= set(b) for b in cal["bins"])
    assert cal["n"] == cal["bins"][0]["n"] and cal["passed"] == (cal["value"] >= cal["threshold"])


def test_missing_inputs_do_not_claim_every_input_was_clear():
    from godi import rules as _r
    dc = _r.decision_confidence({"feet": {"value": "cold", "via": "tap", "confidence": 1.0},
                                 "lethargic": {"value": None, "via": "missing", "confidence": 1.0}})
    assert dc["level"] == "high"
    assert "not answered: lethargic" in dc["reason_en"]
    assert "every input was clear" not in dc["reason_en"]
