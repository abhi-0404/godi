from datetime import date, datetime, timedelta

from godi.forecast import night_mins_from_history, parse_daily_min, night_min_forecast
from godi.risk import HIGH, LOW, MEDIUM, age_days, is_cold_night, rank, score_baby
from godi.seed import build_babies

TODAY = date(2026, 12, 17)


def baby(**kw):
    b = {"id": "X", "seed_date": TODAY.isoformat(), "age_days_at_seed": 9, "birth_weight_g": 1800,
         "preterm": True, "house_type": "kachha"}
    b.update(kw)
    return b


def test_sunita_on_cold_wave_night_is_high_and_near_top():
    r = score_baby(baby(), TODAY, 4)
    # 18 age + 22 weight + 10 preterm + 8 kachha + 30 cold = 88
    assert r["score"] == 88 and r["band"] == HIGH


def test_healthy_older_baby_on_mild_night_is_low():
    r = score_baby(baby(age_days_at_seed=35, birth_weight_g=3200, preterm=False, house_type="pucca"), TODAY, 14)
    assert r["band"] == LOW


def test_same_baby_warmer_night_scores_lower():
    assert score_baby(baby(), TODAY, 12)["score"] < score_baby(baby(), TODAY, 3)["score"]


def test_outside_42_days_not_tracked():
    assert score_baby(baby(age_days_at_seed=43), TODAY, 4) is None
    assert score_baby(baby(age_days_at_seed=42), TODAY, 4) is not None


def test_not_yet_born_relative_to_replay_date_is_skipped():
    assert score_baby(baby(age_days_at_seed=0), TODAY - timedelta(days=3), 4) is None


def test_age_advances_with_date():
    assert age_days(baby(), TODAY + timedelta(days=5)) == 14


def test_missing_forecast_still_scores():
    r = score_baby(baby(), TODAY, None)
    assert r["score"] == 58 and r["band"] == MEDIUM


def test_recent_red_checkin_raises_score_and_old_one_does_not():
    now = datetime(2026, 12, 17, 20, 0)
    recent = {"ts": (now - timedelta(hours=5)).isoformat(), "status": "RED"}
    old = {"ts": (now - timedelta(hours=60)).isoformat(), "status": "RED"}
    base = score_baby(baby(), TODAY, 12, None, now)["score"]
    assert score_baby(baby(), TODAY, 12, recent, now)["score"] == base + 15
    assert score_baby(baby(), TODAY, 12, old, now)["score"] == base


def test_score_capped_at_100():
    r = score_baby(baby(age_days_at_seed=2, birth_weight_g=1200), TODAY, 2,
                   {"ts": "2026-12-17T10:00:00", "status": "RED"}, datetime(2026, 12, 17, 18))
    assert r["score"] == 100


def test_rank_orders_by_score_and_sunita_is_in_top_three():
    rows = rank(build_babies(TODAY.isoformat()), TODAY, 4)
    scores = [r["score"] for r in rows]
    assert scores == sorted(scores, reverse=True)
    assert "B01" in [r["baby_id"] for r in rows[:3]]
    assert all(r["reasons_hi"] for r in rows)


def test_seed_has_25_fictional_babies_inside_window():
    babies = build_babies(TODAY.isoformat())
    assert len(babies) == 25 and all(b["fictional"] for b in babies)
    assert len(rank(babies, TODAY, 8)) == 25


def test_cold_night_threshold():
    # 10C cold-night definition plus the 2C forecast safety margin from the backtest
    assert is_cold_night(10) and is_cold_night(12) and not is_cold_night(12.1) and not is_cold_night(None)


def test_parse_daily_min_skips_nulls():
    payload = {"daily": {"time": ["2024-01-01", "2024-01-02"], "temperature_2m_min": [5.2, None]}}
    assert parse_daily_min(payload) == {"2024-01-01": 5.2}


def test_night_min_uses_next_morning():
    payload = {"daily": {"time": ["2026-12-17", "2026-12-18", "2026-12-19"],
                         "temperature_2m_min": [8.0, 4.5, 9.0]}}
    assert night_min_forecast(0, 0, "2026-12-17", fetch=lambda *_: payload) == 4.5


def test_night_mins_from_history_last_day_uses_own_value():
    mins = {"2024-01-01": 6.0, "2024-01-02": 3.0}
    assert night_mins_from_history(mins) == {"2024-01-01": 3.0, "2024-01-02": 3.0}
