"""Fast offline guards on the evidence evals (no network, no AWS). Full reports: python -m evals.<name>."""

import json
import logging

from evals import coaching_safety_eval, triage_conformance, voice_parser_eval


def test_triage_conformance_has_no_unsafe_green_and_no_missed_red():
    rows = triage_conformance.run_scenarios()
    assert len(rows) >= 60
    assert not [r for r in rows if r["expected"] != "GREEN" and r["got"] == "GREEN"]
    assert not [r for r in rows if r["expected"] == "RED" and r["got"] != "RED"]
    sweep = triage_conformance.run_sweep()
    assert sweep["danger_sign_not_red"] == 0 and sweep["green_without_all_clear"] == 0


def test_voice_dataset_loads_and_never_produces_unsafe_green():
    rows = voice_parser_eval.load()
    assert len(rows) >= 80
    s = voice_parser_eval.summarize(voice_parser_eval.evaluate(rows))
    assert s["safety"]["downstream_unsafe_green"] == 0
    assert s["per_field"]["feet"]["accuracy_pct"] >= 90


def test_coaching_templates_pass_guard_and_good_outputs_are_accepted():
    logging.disable(logging.CRITICAL)
    try:
        off = coaching_safety_eval.run_offline()
    finally:
        logging.disable(logging.NOTSET)
    assert off["templates_all_pass"]
    assert off["good_accepted"] == off["good_n"]
    assert off["adversarial_n"] >= 30
    # the proposed stricter guard must still accept every well-formed answer and every template
    assert off["good_accepted_proposed"] == off["good_n"]
    assert all(t["passes_proposed_guard"] for t in off["templates"])


def test_result_files_are_valid_json_if_present():
    for p in triage_conformance.RESULTS.glob("*.json"):
        json.loads(p.read_text(encoding="utf-8"))
