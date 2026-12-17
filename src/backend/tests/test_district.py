"""District impact dashboard: aggregation maths on hand-built data, then the route end to end."""

from datetime import date

import pytest

from godi import api, district, store
from test_api import app, call, ok  # noqa: F401  (app is a fixture)

DAY = date(2026, 12, 17)


def row(baby_id, band, state="pending", min_c=4.5):
    return {"baby_id": baby_id, "band": band, "state": state, "forecast_min_c": min_c, "asha_id": "A1"}


def checkin(baby_id, status, day="2026-12-17", hhmm="19:00", **extra):
    return {"baby_id": baby_id, "status": status, "ts": f"{day}T{hhmm}:00.000+05:30", **extra}


def alert(aid, started, acked=None, status="open", escalated=None):
    a = {"alert_id": aid, "started_at": f"{started}:00.000+05:30", "status": status}
    if acked:
        a["acked_at"] = f"{acked}:00.000+05:30"
    if escalated:
        a["escalated_at"] = f"{escalated}:00.000+05:30"
    return a


# ---- pure aggregation ---------------------------------------------------------------

def test_counts_coverage_and_response_times():
    rows = [row("B1", "high", "visited"), row("B2", "high"), row("B3", "high"), row("B4", "medium", "referred"),
            row("B5", "low")]
    checkins = [
        checkin("B1", "RED"), checkin("B1", "GREEN", hhmm="21:00"), checkin("B2", "YELLOW"), checkin("B5", "GREEN"),
        checkin("B3", "RED", day="2026-12-16"),  # yesterday: not today's coverage
    ]
    alerts = [
        alert("a1", "2026-12-17T19:00", acked="2026-12-17T19:04", status="acked"),
        alert("a2", "2026-12-17T20:00", acked="2026-12-17T20:10", status="acked", escalated="2026-12-17T20:03"),
        alert("a3", "2026-12-17T21:00", status="escalated", escalated="2026-12-17T21:03"),
        alert("a4", "2026-12-17T22:00"),
        alert("old", "2026-12-16T22:00", acked="2026-12-16T22:30", status="acked"),
    ]
    out = district.build(DAY, {"2026-12-17": rows}, checkins, alerts)
    assert out["tracked"] == 5 and out["bands"] == {"high": 3, "medium": 1, "low": 1}
    assert out["checkins"] == {"total": 4, "GREEN": 2, "YELLOW": 1, "RED": 1, "babies_checked": 3}
    assert out["high_risk"] == {"total": 3, "checked": 2, "coverage_pct": 67}  # B1, B2 of B1, B2, B3
    assert out["alerts"] == {"red": 4, "acked": 2, "open": 2, "escalated_to_anm": 2,
                             "median_ack_min": 7.0, "max_ack_min": 10.0}  # 4 and 10 minutes
    assert out["visited_tonight"] == 2  # visited + referred
    assert out["forecast_min_c"] == 4.5 and out["cold_night"] is True and out["date"] == "2026-12-17"


def test_empty_night_has_no_division_by_zero():
    out = district.build(DAY, {}, [], [])
    assert out["tracked"] == 0 and out["high_risk"]["coverage_pct"] is None
    assert out["alerts"]["median_ack_min"] is None and out["alerts"]["max_ack_min"] is None
    assert out["forecast_min_c"] is None and out["cold_night"] is False
    assert out["cost"]["observed"]["per_mother_inr"] is None


def test_history_is_seven_nights_oldest_first_from_stored_rows():
    nights = {
        "2026-12-17": [row("B1", "high", min_c=4.5)],
        "2026-12-15": [row("B1", "high", min_c=8.0), row("B2", "high", min_c=8.0), row("B3", "low", min_c=8.0)],
    }
    checkins = [checkin("B1", "GREEN", day="2026-12-15"), checkin("B2", "RED", day="2026-12-15"),
                checkin("B1", "GREEN")]
    alerts = [alert("x", "2026-12-15T20:00", acked="2026-12-15T20:06", status="acked"),
              alert("y", "2026-12-15T21:00", acked="2026-12-15T21:02", status="acked")]
    h = district.build(DAY, nights, checkins, alerts)["history"]
    assert [d["date"] for d in h] == ["2026-12-11", "2026-12-12", "2026-12-13", "2026-12-14",
                                       "2026-12-15", "2026-12-16", "2026-12-17"]
    assert h[4] == {"date": "2026-12-15", "min_c": 8.0, "high": 2, "checkins": 2, "red": 2, "acked_median_min": 4.0}
    assert h[5] == {"date": "2026-12-16", "min_c": None, "high": 0, "checkins": 0, "red": 0, "acked_median_min": None}
    assert h[6]["min_c"] == 4.5 and h[6]["checkins"] == 1 and h[6]["red"] == 0


def test_acknowledged_before_started_or_unparseable_times_are_ignored():
    alerts = [alert("a", "2026-12-17T19:00", acked="2026-12-17T18:00", status="acked"),
              {"alert_id": "b", "started_at": "garbage", "acked_at": "garbage", "status": "acked"}]
    assert district._ack_minutes(alerts[0]) is None and district._ack_minutes(alerts[1]) is None


# ---- cost to serve ------------------------------------------------------------------

def test_season_cost_matches_the_idea_doc_unit_economics():
    c = district.cost_block({"checkins": 0, "polly_chars": 0, "transcribe_seconds": 0, "bedrock_calls": 0}, 25)
    season = c["season"]
    assert season["checkins"] == 10 and c["estimate"] is True
    b = season["breakdown_inr"]
    assert b["polly"] == pytest.approx(0.08 * 87, abs=0.01)       # 10 x 500 chars at $16 per 1M
    assert b["transcribe"] == pytest.approx(0.06 * 87, abs=0.01)  # 10 x 15 s at $0.024 per minute
    assert 20 <= season["per_mother_inr"] <= 25                   # idea.md: roughly Rs 20-25
    assert season["per_mother_inr"] == pytest.approx(sum(b.values()), abs=0.02)
    assert c["benchmarks_inr"] == {"call_centre_followup": 95, "bracelet": 2499}
    assert season["per_mother_inr"] < c["benchmarks_inr"]["call_centre_followup"]


def test_observed_usage_from_checkins():
    checkins = [
        {"coaching_hi": "aaaa", "coaching_source": "bedrock", "transcript": "x"},
        {"coaching_hi": "aaaa", "coaching_source": "template"},   # same text: Polly cache hit, counted once
        {"coaching_hi": "bb", "coaching_source": "bedrock", "transcript": "y"},
    ]
    u = district.usage_from_checkins(checkins, mothers=2)
    prompt = len(district.voice.prompt_text()) * 2
    assert u == {"checkins": 3, "polly_chars": 6 + prompt, "transcribe_seconds": 30, "bedrock_calls": 2}
    c = district.cost_block(u, 2)
    expect = (u["polly_chars"] * district.POLLY_USD_PER_CHAR + 30 * district.TRANSCRIBE_USD_PER_S
              + 2 * district.BEDROCK_USD_PER_CALL + 3 * district.OTHER_USD_PER_CHECKIN) * district.USD_INR
    assert c["observed"]["inr"] == pytest.approx(expect, abs=0.01)
    assert c["observed"]["per_mother_inr"] == pytest.approx(expect / 2, abs=0.01)


# ---- route --------------------------------------------------------------------------

def test_district_route_end_to_end(app):  # noqa: F811
    top = ok("GET", "/tonight")["babies"][0]["baby_id"]
    out = ok("GET", "/district")
    assert out["tracked"] == 25 and out["checkins"]["total"] == 0 and out["alerts"]["red"] == 0
    assert len(out["history"]) == 7 and out["history"][-1]["date"] == "2026-12-17"

    red = ok("POST", "/checkin", body={"baby_id": top, "feet": "cold", "feeding": "poor"})
    assert red["status"] == "RED"
    ok("POST", "/checkin", body={"baby_id": "B25", "feet": "warm", "feeding": "good", "lethargic": False})
    mid = ok("GET", "/district")
    assert mid["checkins"]["RED"] == 1 and mid["checkins"]["GREEN"] == 1
    assert mid["alerts"]["red"] == 1 and mid["alerts"]["open"] == 1 and mid["alerts"]["median_ack_min"] is None
    assert mid["high_risk"]["checked"] >= 1

    # make the alert look 5 minutes old, then acknowledge it with a visit
    a = store.list_alerts("A1")[0]
    store.update_alert(a["alert_id"], started_at="2026-12-17T18:25:00.000+05:30")
    ok("POST", "/visit", body={"baby_id": top, "outcome": "warm"})
    end = ok("GET", "/district")
    assert end["alerts"]["acked"] == 1 and end["alerts"]["open"] == 0
    assert end["alerts"]["median_ack_min"] is not None and end["alerts"]["max_ack_min"] >= 0
    assert end["visited_tonight"] == 1
    assert end["history"][-1]["red"] == 1 and end["history"][-1]["checkins"] == 2
    assert end["cost"]["observed"]["inr"] > 0 and end["cost"]["usage"]["checkins"] == 2


def test_district_date_validation_and_other_asha(app):  # noqa: F811
    assert call("GET", "/district", query={"date": "nope"})[0] == 400
    other = ok("GET", "/district", query={"asha_id": "A9"})
    assert other["tracked"] == 0


def test_admin_backfill_fills_missing_nights_once(app, monkeypatch):  # noqa: F811
    seen = []
    from godi import sweep

    real = sweep.run_sweep
    monkeypatch.setattr(sweep, "run_sweep", lambda day=None, **kw: seen.append(day) or real(day, **kw))
    out = ok("POST", "/admin/backfill", body={"days": 3})
    assert out["filled"] == ["2026-12-14", "2026-12-15", "2026-12-16"] and out["skipped"] == []
    again = ok("POST", "/admin/backfill", body={"days": 3})
    assert again["filled"] == [] and len(again["skipped"]) == 3
    assert call("POST", "/admin/backfill", body={"days": 0})[0] == 400
    assert call("POST", "/admin/backfill", body={"days": "3"})[0] == 400
    hist = ok("GET", "/district")["history"]
    assert [h["min_c"] for h in hist[-4:-1]] == [4.5, 4.5, 4.5]  # village_min is faked to 4.5 in the app fixture
