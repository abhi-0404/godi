"""Forecast confidence: member parsing and probability math on a real (trimmed) API payload."""

import json
from pathlib import Path

import pytest

from godi import forecast, sweep

FIXTURE = json.loads((Path(__file__).parent / "fixtures" / "ensemble_sample.json").read_text(encoding="utf-8"))


def synthetic(members: dict, day="2026-12-17"):
    """Hourly payload with a flat night: members = {key: night minimum}. 18:00 .. 08:00 is covered."""
    times = [f"{day}T{h:02d}:00" for h in range(12, 24)] + [f"2026-12-18T{h:02d}:00" for h in range(0, 13)]
    hourly = {"time": times}
    for key, low in members.items():
        series = [low + 6.0] * len(times)  # warm outside the night window, so only the window decides
        for i, t in enumerate(times):
            if f"{day}T18:00" <= t <= "2026-12-18T08:00":
                series[i] = low + (i % 3) * 0.5  # the minimum of the window is exactly `low`
        hourly[key] = series
    return {"hourly": hourly}


# ---- parsing ------------------------------------------------------------------------

def test_member_night_mins_on_the_real_payload_groups_by_model_with_aliases():
    by_model = forecast.member_night_mins(FIXTURE, "2026-12-17")
    assert set(by_model) == {"icon_seamless", "gfs_seamless", "ecmwf_ifs025"}  # ncep_gefs -> gfs, etc.
    assert all(len(v) == 5 for v in by_model.values())  # control + member01..04 each


def test_real_payload_night_min_matches_a_hand_computation():
    hourly = FIXTURE["hourly"]
    window = [i for i, t in enumerate(hourly["time"]) if "2026-12-17T18:00" <= t <= "2026-12-18T08:00"]
    assert len(window) == 15
    control = hourly["temperature_2m_member01_icon_seamless_eps"]
    expected = min(control[i] for i in window)
    assert expected in forecast.member_night_mins(FIXTURE, "2026-12-17")["icon_seamless"]


def test_window_is_18_to_08_ist_not_the_whole_day():
    # 3C at 16:00 and 12C at 10:00 next day are outside the window; the night itself is 9C.
    times = ["2026-12-17T16:00"] + [f"2026-12-17T{h:02d}:00" for h in range(18, 24)] + \
            [f"2026-12-18T{h:02d}:00" for h in range(0, 9)] + ["2026-12-18T10:00"]
    series = [3.0] + [9.0] * 15 + [-2.0]
    series[-1] = 12.0
    out = forecast.member_night_mins({"hourly": {"time": times, "temperature_2m_member01_icon_seamless_eps": series}},
                                     "2026-12-17")
    assert out == {"icon_seamless": [9.0]}
    # 08:00 itself is inside the window
    series[-2] = 1.0
    out = forecast.member_night_mins({"hourly": {"time": times, "temperature_2m_member01_icon_seamless_eps": series}},
                                     "2026-12-17")
    assert out == {"icon_seamless": [1.0]}


def test_members_with_too_few_valid_hours_are_skipped_and_nulls_ignored():
    p = synthetic({"temperature_2m_member01_icon_seamless_eps": 6.0, "temperature_2m_member02_icon_seamless_eps": 7.0})
    p["hourly"]["temperature_2m_member02_icon_seamless_eps"] = [None] * len(p["hourly"]["time"])
    out = forecast.member_night_mins(p, "2026-12-17")
    assert out == {"icon_seamless": [6.0]}


def test_unknown_model_suffix_is_kept_and_non_member_keys_ignored():
    p = synthetic({"temperature_2m_member01_future_model": 5.0})
    p["hourly"]["relative_humidity_2m_member01_future_model"] = [50] * len(p["hourly"]["time"])
    assert forecast.member_night_mins(p, "2026-12-17") == {"future_model": [5.0]}


def test_day_outside_the_payload_gives_no_members():
    assert forecast.member_night_mins(FIXTURE, "2026-12-25") == {}
    assert forecast.member_night_mins({}, "2026-12-17") == {}


# ---- probability math ---------------------------------------------------------------

def test_probabilities_and_spread_on_a_known_set():
    by_model = {"a": [2.0, 3.0, 4.0, 5.0, 12.0], "b": [9.0, 10.0, 11.0, 13.0, 14.0]}
    out = forecast.summarize_ensemble(by_model)
    assert out["members"] == 10
    assert out["p_cold"] == 0.6    # 2,3,4,5,9,10 are <= 10
    assert out["p_severe"] == 0.3  # 2,3,4 are <= 4
    assert out["median_c"] == 9.5  # sorted: 2 3 4 5 9 10 11 12 13 14 -> (9+10)/2
    assert out["p10_c"] == 2.9     # 0.1 * 9 = position 0.9, between 2 and 3
    assert out["p90_c"] == 13.1    # position 8.1, between 13 and 14
    assert out["models"] == {"a": {"members": 5, "median_c": 4.0}, "b": {"members": 5, "median_c": 11.0}}
    assert out["models_agree"] == {"cold": 1, "total": 2}


def test_boundaries_are_inclusive_at_10_and_4():
    out = forecast.summarize_ensemble({"m": [4.0, 10.0, 10.1, 4.1]})
    assert out["p_cold"] == 0.75 and out["p_severe"] == 0.25


def test_single_member_and_empty():
    one = forecast.summarize_ensemble({"m": [7.5]})
    assert (one["members"], one["p_cold"], one["p_severe"], one["median_c"], one["p10_c"], one["p90_c"]) == \
        (1, 1.0, 0.0, 7.5, 7.5, 7.5)
    assert forecast.summarize_ensemble({}) is None
    assert forecast.summarize_ensemble({"m": []}) is None


def test_end_to_end_with_synthetic_models_three_of_three_agree():
    keys = {}
    for model, lows in (("icon_seamless_eps", (3, 5, 6)), ("ncep_gefs_seamless", (6, 8, 9)),
                        ("ecmwf_ifs025_ensemble", (2, 4, 7))):
        for n, low in enumerate(lows, 1):
            keys[f"temperature_2m_member{n:02d}_{model}"] = float(low)
    out = forecast.ensemble_night_min(27.5, 81.6, "2026-12-17", fetch=lambda url, params: synthetic(keys))
    assert out["members"] == 9 and out["p_cold"] == 1.0
    assert out["p_severe"] == round(3 / 9, 2)  # 3, 2, 4
    assert out["models_agree"] == {"cold": 3, "total": 3}
    assert set(out["models"]) == {"icon_seamless", "gfs_seamless", "ecmwf_ifs025"}


def test_real_fixture_end_to_end_and_request_parameters():
    seen = {}

    def fetch(url, params):
        seen.update(url=url, params=params)
        return FIXTURE

    out = forecast.ensemble_night_min(27.574, 81.596, "2026-12-17", fetch=fetch)
    assert seen["url"] == forecast.ENSEMBLE_URL
    assert seen["params"]["models"] == "icon_seamless,gfs_seamless,ecmwf_ifs025"
    assert seen["params"]["hourly"] == "temperature_2m" and seen["params"]["timezone"] == "Asia/Kolkata"
    assert seen["params"]["forecast_days"] == 3
    assert out["members"] == 15 and out["models_agree"]["total"] == 3
    assert 0.0 <= out["p_severe"] <= out["p_cold"] <= 1.0
    assert out["p10_c"] <= out["median_c"] <= out["p90_c"]


# ---- failure never breaks the forecast ----------------------------------------------

@pytest.mark.parametrize("fetch", [
    lambda url, params: (_ for _ in ()).throw(OSError("offline")),
    lambda url, params: {"error": True, "reason": "bad"},
    lambda url, params: None,
    lambda url, params: {"hourly": {"time": ["2026-12-17T18:00"]}},
])
def test_ensemble_returns_none_on_any_failure(fetch):
    assert forecast.ensemble_night_min(27.5, 81.6, "2026-12-17", fetch=fetch) is None


# ---- sweep wiring -------------------------------------------------------------------

CONF = {"members": 122, "p_cold": 0.82, "p_severe": 0.1, "median_c": 8.4, "p10_c": 6.1, "p90_c": 10.9,
        "models": {}, "models_agree": {"cold": 3, "total": 3}}


def test_hindi_confidence_line():
    assert sweep.confidence_line_hi(CONF) == "ठंडी रात की संभावना 82% (3 में से 3 मॉडल सहमत)"
    assert sweep.confidence_line_hi(None) is None
    assert "2 में से 1 मॉडल" in sweep.confidence_line_hi({**CONF, "models_agree": {"cold": 1, "total": 2}})


def test_sweep_stores_and_returns_confidence_and_texts_it(table, clock, monkeypatch):
    from godi import notify, store

    store.seed_if_empty("2026-12-17")
    sent = []
    monkeypatch.setattr(notify, "send_message", lambda chat, text: sent.append(text) or {"sent": True})
    monkeypatch.setattr(sweep, "village_min", lambda day: (4.5, None))
    monkeypatch.setattr(forecast, "ensemble_night_min", lambda lat, lon, day: CONF)
    out = sweep.handler({}, None)
    assert out["confidence"] == CONF and out["forecast_min_c"] == 4.5
    assert "ठंडी रात की संभावना 82% (3 में से 3 मॉडल सहमत)" in sent[0]
    assert store.get_night_meta("2026-12-17")["confidence"]["p_cold"] == 0.82


def test_sweep_without_ensemble_has_null_confidence_and_no_extra_line(table, clock, monkeypatch):
    from godi import notify, store

    store.seed_if_empty("2026-12-17")
    sent = []
    monkeypatch.setattr(notify, "send_message", lambda chat, text: sent.append(text) or {"sent": True})
    monkeypatch.setattr(sweep, "village_min", lambda day: (4.5, None))
    out = sweep.handler({}, None)  # conftest: ensemble returns None
    assert out["confidence"] is None and "ठंडी रात की संभावना" not in sent[0]


def test_min_c_override_and_past_nights_skip_the_ensemble(table, clock, monkeypatch):
    from datetime import date

    calls = []
    monkeypatch.setattr(forecast, "ensemble_night_min", lambda *a: calls.append(a) or CONF)
    monkeypatch.setattr(sweep, "village_min", lambda day: (4.5, None))
    assert sweep.run_sweep(min_c=2.0)["confidence"] is None and calls == []  # demo override
    assert sweep.run_sweep(date(2026, 12, 10))["confidence"] is None and calls == []  # past night
    assert sweep.run_sweep()["confidence"] == CONF and len(calls) == 1
