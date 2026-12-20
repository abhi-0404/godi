"""Guards on the coaching-check eval and on the summary rows every eval writes for GET /quality."""

import json

from evals import coaching_check_eval, coaching_safety_eval, forecast_backtest
from evals._common import RESULTS

KEYS = {"id", "name_en", "metric", "value", "n", "threshold", "passed", "detail_en"}


def test_coaching_check_eval_offline_results():
    off = coaching_check_eval.run_offline()
    assert off["templates_all_pass"]
    assert off["good_accepted"] == off["good_n"]  # no false rejections of well-formed outputs
    assert off["tuned_pipeline_caught"] == off["tuned_n"] == 42
    assert off["fresh_pipeline_caught"] >= off["fresh_first_run_caught"]
    assert off["agreement_correct_side"] == off["agreement_pairs"]


def test_coaching_check_eval_summary_rows_have_the_contract_shape():
    rows = coaching_check_eval.summarize(coaching_check_eval.run_offline())
    assert len(rows) == 4 and len({r["id"] for r in rows}) == 4
    for r in rows:
        assert set(r) == KEYS and 0.0 <= r["value"] <= 1.0


def test_fresh_first_run_score_is_the_recorded_one():
    off = coaching_check_eval.run_offline()
    # If the checks are improved so more fresh outputs are caught, the recorded first-run number stays as it was.
    assert off["fresh_n"] == 16 and off["fresh_first_run_caught"] == 12


def test_forecast_summary_pools_both_winters_from_the_results_file():
    payload = json.loads((RESULTS / "forecast_backtest.json").read_text(encoding="utf-8"))
    row = forecast_backtest.summarize(payload["periods"])
    assert set(row) == KEYS and row["metric"] == "cold_night_recall" and row["n"] == 640
    assert 0.79 <= row["value"] <= 0.80 and "persistence baseline" in row["detail_en"]


def test_result_files_with_a_summary_use_the_contract_keys():
    seen = set()
    for path in RESULTS.glob("*.json"):
        rows = json.loads(path.read_text(encoding="utf-8")).get("summary") or []
        for r in [rows] if isinstance(rows, dict) else rows:
            assert set(r) == KEYS, path.name
            seen.add(r["id"])
    assert {"triage_conformance", "forecast_backtest", "coaching_guard", "coaching_checks_templates"} <= seen
