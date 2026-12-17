"""Every route through the Lambda handler, with an in-memory table and fakes (no network, no AWS)."""

import json

import pytest

from godi import api, coach, escalation, forecast, notify, sweep, voice
from test_voice import FakePolly, FakeS3, FakeTranscribe


@pytest.fixture
def app(table, clock, monkeypatch):
    """Seeded village, cold night (4.5C), no Bedrock, no Telegram, escalation recorded."""
    monkeypatch.setattr(sweep, "village_min", lambda day: (4.5, None))
    monkeypatch.setattr(coach, "_client", lambda: (_ for _ in ()).throw(RuntimeError("no bedrock in tests")))
    started, sent, resumed = [], [], []
    monkeypatch.setenv("ESCALATION_ARN", "arn:aws:states:ap-south-1:1:stateMachine:x")
    monkeypatch.setattr(escalation, "start_escalation", lambda a, b: started.append((a, b)) or "exec-arn")
    monkeypatch.setattr(escalation, "send_task_success", lambda tok, out=None: resumed.append((tok, out)))
    monkeypatch.setattr(notify, "send_message", lambda chat, text: sent.append((chat, text)) or {"sent": False})
    call("POST", "/admin/seed")
    return type("App", (), {"started": started, "sent": sent, "resumed": resumed})


def call(method, path, body=None, query=None, raw=None):
    event = {"rawPath": path, "requestContext": {"http": {"method": method}}}
    if query:
        event["queryStringParameters"] = query
    if raw is not None:
        event["body"] = raw
    elif body is not None:
        event["body"] = json.dumps(body)
    resp = api.handler(event)
    assert resp["headers"]["Access-Control-Allow-Origin"] == "*"
    data = json.loads(resp["body"]) if resp["body"] else None
    return resp["statusCode"], data


def ok(method, path, **kw):
    status, data = call(method, path, **kw)
    assert status == 200, data
    return data


# ---- plumbing -----------------------------------------------------------------------

def test_health_and_root(table):
    assert ok("GET", "/health") == {"ok": True}
    assert ok("GET", "/") == {"ok": True}
    assert ok("GET", "/health/") == {"ok": True}


def test_options_preflight(table):
    resp = api.handler({"rawPath": "/checkin", "requestContext": {"http": {"method": "OPTIONS"}}})
    assert resp["statusCode"] == 204 and resp["headers"]["Access-Control-Allow-Methods"]


def test_unknown_route_and_wrong_method(table):
    assert call("GET", "/nope")[0] == 404
    assert call("GET", "/checkin")[0] == 405
    assert call("POST", "/health")[0] == 405


def test_bad_json_and_non_object_body(table):
    assert call("POST", "/checkin", raw="{not json")[0] == 400
    assert call("POST", "/checkin", raw="[1,2]")[0] == 400


def test_base64_body(table):
    import base64

    event = {"rawPath": "/checkin", "requestContext": {"http": {"method": "POST"}}, "isBase64Encoded": True,
             "body": base64.b64encode(json.dumps({"baby_id": "B01"}).encode()).decode()}
    assert api.handler(event)["statusCode"] == 404  # parsed fine, baby not seeded yet


def test_unhandled_error_is_a_500_without_details(table, monkeypatch):
    import re

    monkeypatch.setattr(api, "_COMPILED", [("GET", re.compile("/boom$"), lambda req: 1 / 0)])
    resp = api.handler({"rawPath": "/boom", "requestContext": {"http": {"method": "GET"}}})
    assert resp["statusCode"] == 500 and json.loads(resp["body"]) == {"error": "internal error"}


# ---- admin / sweep / tonight --------------------------------------------------------

def test_admin_seed_is_idempotent(table, clock):
    assert ok("POST", "/admin/seed") == {"seeded": True, "babies": 25}
    assert ok("POST", "/admin/seed") == {"seeded": False, "babies": 25}
    assert ok("POST", "/admin/seed", body={"force": True}) == {"seeded": True, "babies": 25}


def test_sweep_ranks_and_stores(app):
    out = ok("POST", "/sweep", body={"date": "2026-12-17"})
    assert out["date"] == "2026-12-17" and out["forecast_min_c"] == 4.5 and out["cold_night"] is True
    scores = [r["score"] for r in out["babies"]]
    assert len(scores) == 25 and scores == sorted(scores, reverse=True)
    assert out["babies"][0]["state"] == "pending" and out["babies"][0]["forecast_min_c"] == 4.5
    assert {"baby_id", "name", "mother_name", "age_days", "birth_weight_g", "preterm", "house_type",
            "lat", "lon", "score", "band", "reasons_hi", "state"} <= set(out["babies"][0])
    assert ok("GET", "/tonight", query={"date": "2026-12-17"})["babies"][0]["baby_id"] == out["babies"][0]["baby_id"]


def test_sweep_min_c_override_and_validation(app):
    assert ok("POST", "/sweep", body={"min_c": 20})["cold_night"] is False
    assert call("POST", "/sweep", body={"min_c": "cold"})[0] == 400
    assert call("POST", "/sweep", body={"date": "17-12-2026"})[0] == 400
    assert app.sent == []  # no Telegram unless asked


def test_sweep_notify_flag_sends_telegram_to_asha(app, table):
    from godi import store

    store.set_worker_chat("A1", "777")
    ok("POST", "/sweep", body={"notify": True})
    assert app.sent and app.sent[0][0] == "777" and "°C" in app.sent[0][1]


def test_sweep_survives_forecast_failure(app, monkeypatch):
    monkeypatch.undo()  # drop the village_min fake: use the real one with a failing fetch
    monkeypatch.setattr(sweep, "village_confidence", lambda day: None)  # undo() also dropped the offline guard
    monkeypatch.setattr(forecast, "night_min_forecast", lambda *a, **k: (_ for _ in ()).throw(OSError("offline")))
    from godi import timeutil
    monkeypatch.setattr(timeutil, "today", lambda: __import__("datetime").date(2026, 12, 17))
    out = ok("POST", "/sweep", body={"date": "2026-12-17"})
    assert out["forecast_min_c"] is None and out["cold_night"] is False and "forecast_error" in out
    assert len(out["babies"]) == 25


def test_tonight_carries_the_stored_confidence_or_null(app, monkeypatch):
    conf = {"members": 122, "p_cold": 0.82, "p_severe": 0.1, "median_c": 8.4, "p10_c": 6.1, "p90_c": 10.9,
            "models": {"icon_seamless": {"members": 40, "median_c": 8.3}}, "models_agree": {"cold": 3, "total": 3}}
    assert ok("GET", "/tonight")["confidence"] is None  # app fixture: ensemble offline
    monkeypatch.setattr(sweep, "village_confidence", lambda day: conf)
    assert ok("POST", "/sweep")["confidence"] == conf
    assert ok("GET", "/tonight")["confidence"] == conf  # read back from the table (Decimal round trip)


def test_tonight_runs_sweep_on_demand_and_adds_latest_status(app):
    out = ok("GET", "/tonight", query={"asha_id": "A1"})
    assert out["date"] == "2026-12-17" and out["cold_night"] is True and out["forecast_min_c"] == 4.5
    assert len(out["babies"]) == 25 and all(b["latest_status"] is None for b in out["babies"])
    top = out["babies"][0]["baby_id"]
    ok("POST", "/checkin", body={"baby_id": top, "feet": "cold", "feeding": "good"})
    again = ok("GET", "/tonight")
    assert again["babies"][0]["latest_status"] == "YELLOW" and again["babies"][0]["state"] == "yellow"
    assert ok("GET", "/tonight", query={"asha_id": "A9"})["babies"] == []
    assert call("GET", "/tonight", query={"date": "x"})[0] == 400


def test_tonight_empty_table_seeds_itself(table, clock, monkeypatch):
    monkeypatch.setattr(sweep, "village_min", lambda day: (8.0, None))
    assert len(ok("GET", "/tonight")["babies"]) == 25


# ---- babies -------------------------------------------------------------------------

def test_get_baby(app):
    ok("POST", "/checkin", body={"baby_id": "B01", "feet": "warm", "feeding": "good", "lethargic": False, "temp_c": 36.8})
    out = ok("GET", "/babies/B01")
    assert out["baby"]["name"] == "Sunita ki beti" and out["baby"]["lat"] == pytest.approx(27.578)
    assert len(out["checkins"]) == 1 and out["checkins"][0]["status"] == "GREEN"
    assert out["checkins"][0]["answers"]["temp_c"] == 36.8
    assert call("GET", "/babies/B99")[0] == 404


# ---- check-in -----------------------------------------------------------------------

def test_checkin_green(app):
    out = ok("POST", "/checkin", body={"baby_id": "B01", "feet": "warm", "feeding": "good", "lethargic": False, "temp_c": 36.8})
    assert out["status"] == "GREEN" and out["reasons_hi"] == [] and "alert_id" not in out
    assert out["coaching_hi"] == coach.TEMPLATES["GREEN"] and out["coaching_source"] == "template"
    assert app.started == []


def test_checkin_yellow_when_anything_is_unknown(app):
    out = ok("POST", "/checkin", body={"baby_id": "B01"})
    assert out["status"] == "YELLOW" and len(out["reasons_hi"]) == 3 and "alert_id" not in out


@pytest.mark.parametrize("body", [
    {"feeding": "poor"}, {"lethargic": True}, {"temp_c": 35.0}, {"temp_c": "38.1"}])
def test_checkin_red_creates_alert_and_starts_escalation(app, body):
    out = ok("POST", "/checkin", body={"baby_id": "B01", "feet": "warm", "feeding": "good", **body})
    assert out["status"] == "RED" and out["alert_id"]
    assert app.started == [(out["alert_id"], "B01")]
    assert "108" in out["coaching_hi"]
    night = {r["baby_id"]: r for r in ok("GET", "/tonight")["babies"]}
    assert night["B01"]["state"] == "red" and night["B01"]["latest_status"] == "RED"
    alert = ok("GET", "/alerts")["alerts"][0]
    assert alert["alert_id"] == out["alert_id"] and alert["status"] == "open" and alert["baby_name"]


def test_repeated_red_reuses_the_open_alert(app):
    first = ok("POST", "/checkin", body={"baby_id": "B01", "feeding": "poor"})["alert_id"]
    second = ok("POST", "/checkin", body={"baby_id": "B01", "lethargic": True})["alert_id"]
    assert first == second and len(app.started) == 1


def test_red_without_state_machine_notifies_asha_directly(app, monkeypatch, table):
    from godi import store

    monkeypatch.setattr(escalation, "start_escalation", lambda a, b: None)
    store.set_worker_chat("A1", "42")
    ok("POST", "/checkin", body={"baby_id": "B01", "feeding": "poor"})
    assert app.sent[-1][0] == "42" and "Sunita" in app.sent[-1][1]


def test_red_when_state_machine_start_fails_still_alerts(app, monkeypatch):
    monkeypatch.setattr(escalation, "start_escalation", lambda a, b: (_ for _ in ()).throw(RuntimeError("boom")))
    out = ok("POST", "/checkin", body={"baby_id": "B01", "feeding": "poor"})
    assert out["alert_id"] and app.sent


def test_checkin_transcript_fills_unknowns_but_taps_win(app):
    out = ok("POST", "/checkin", body={"baby_id": "B01", "lethargic": False, "transcript": "पैर गर्म हैं, दूध पी रहा है, 36.7"})
    assert out["status"] == "GREEN"
    out = ok("POST", "/checkin", body={"baby_id": "B02", "feet": "cold", "feeding": "good",
                                       "transcript": "पैर गर्म हैं दूध नहीं पी रहा"})
    assert out["status"] == "YELLOW"  # tap said cold + good; transcript only fills unknown fields
    out = ok("POST", "/checkin", body={"baby_id": "B03", "feet": "warm", "feeding": "good",
                                       "transcript": "बच्चा सुस्त है"})
    assert out["status"] == "RED"  # a danger sign heard is never ignored


def test_checkin_validation(app):
    assert call("POST", "/checkin", body={})[0] == 400
    assert call("POST", "/checkin", body={"baby_id": 5})[0] == 400
    assert call("POST", "/checkin", body={"baby_id": "B01", "feet": "hot"})[0] == 400
    assert call("POST", "/checkin", body={"baby_id": "B01", "feeding": "ok"})[0] == 400
    assert call("POST", "/checkin", body={"baby_id": "B01", "lethargic": "yes"})[0] == 400
    assert call("POST", "/checkin", body={"baby_id": "B01", "temp_c": "abc"})[0] == 400
    assert call("POST", "/checkin", body={"baby_id": "B01", "temp_c": True})[0] == 400
    assert call("POST", "/checkin", body={"baby_id": "B01", "transcript": 5})[0] == 400
    assert call("POST", "/checkin", body={"baby_id": "NOPE", "feet": "warm"})[0] == 404


def test_checkin_implausible_temp_is_flagged_not_rejected(app):
    out = ok("POST", "/checkin", body={"baby_id": "B01", "feet": "warm", "feeding": "good", "temp_c": 99})
    assert out["status"] == "YELLOW" and any("रीडिंग" in r for r in out["reasons_hi"])


def test_checkin_returns_audio_when_polly_available(app, monkeypatch):
    monkeypatch.setattr(voice, "_get_client", {"s3": FakeS3(), "polly": FakePolly()}.__getitem__)
    monkeypatch.setenv("AUDIO_BUCKET", "bkt")
    out = ok("POST", "/checkin", body={"baby_id": "B01", "feet": "warm", "feeding": "good"})
    assert out["audio_url"].startswith("https://s3.fake/bkt/audio/")


# ---- visit / ack / alerts -----------------------------------------------------------

def test_visit_acks_open_alert_and_resumes_state_machine(app, table):
    from godi import store

    alert_id = ok("POST", "/checkin", body={"baby_id": "B01", "feeding": "poor"})["alert_id"]
    store.update_alert(alert_id, task_token="TOKEN-1")
    out = ok("POST", "/visit", body={"baby_id": "B01", "outcome": "warm"})
    assert out["ok"] is True and out["state"] == "visited" and out["acked_alerts"] == [alert_id]
    assert app.resumed == [("TOKEN-1", {"acked": True, "outcome": "warm"})]
    alert = ok("GET", "/alerts")["alerts"][0]
    assert alert["status"] == "acked" and alert["outcome"] == "warm" and "task_token" not in alert
    assert {r["baby_id"]: r["state"] for r in ok("GET", "/tonight")["babies"]}["B01"] == "visited"


def test_visit_without_token_or_after_timeout_does_not_fail(app, monkeypatch, table):
    from godi import store

    alert_id = ok("POST", "/checkin", body={"baby_id": "B01", "feeding": "poor"})["alert_id"]
    out = ok("POST", "/visit", body={"baby_id": "B01", "outcome": "referred"})  # no token stored yet
    assert out["acked_alerts"] == [alert_id] and app.resumed == []
    alert_id2 = ok("POST", "/checkin", body={"baby_id": "B02", "feeding": "poor"})["alert_id"]
    store.update_alert(alert_id2, task_token="T2", status="escalated")
    monkeypatch.setattr(escalation, "send_task_success", lambda *a: (_ for _ in ()).throw(RuntimeError("TaskTimedOut")))
    assert ok("POST", "/visit", body={"baby_id": "B02", "outcome": "warm"})["acked_alerts"] == [alert_id2]
    assert store.get_alert(alert_id2)["status"] == "acked"


def test_visit_without_alert_still_marks_visited(app):
    out = ok("POST", "/visit", body={"baby_id": "B05", "outcome": "warm"})
    assert out["acked_alerts"] == [] and out["state"] == "visited"


def test_visit_validation(app):
    assert call("POST", "/visit", body={"baby_id": "B01"})[0] == 400
    assert call("POST", "/visit", body={"baby_id": "B01", "outcome": "fine"})[0] == 400
    assert call("POST", "/visit", body={"baby_id": "NOPE", "outcome": "warm"})[0] == 404
    assert call("POST", "/visit", body={"outcome": "warm"})[0] == 400


def test_ack_route(app, table):
    from godi import store

    alert_id = ok("POST", "/checkin", body={"baby_id": "B01", "feeding": "poor"})["alert_id"]
    store.update_alert(alert_id, task_token="T")
    assert ok("POST", "/ack", body={"alert_id": alert_id}) == {"ok": True, "alert_id": alert_id, "status": "acked"}
    assert app.resumed[0][0] == "T"
    assert call("POST", "/ack", body={"alert_id": "nope"})[0] == 404
    assert call("POST", "/ack", body={})[0] == 400


def test_alerts_listing_newest_first_per_asha(app, monkeypatch):
    from godi import timeutil

    stamps = iter(f"2026-12-17T18:3{i}:00.000+05:30" for i in range(9))
    monkeypatch.setattr(timeutil, "now_iso", lambda: next(stamps))
    ok("POST", "/checkin", body={"baby_id": "B01", "feeding": "poor"})
    ok("POST", "/checkin", body={"baby_id": "B02", "lethargic": True})
    ids = [a["baby_id"] for a in ok("GET", "/alerts", query={"asha_id": "A1"})["alerts"]]
    assert ids == ["B02", "B01"]
    assert ok("GET", "/alerts", query={"asha_id": "A9"}) == {"alerts": []}


# ---- voice --------------------------------------------------------------------------

def test_prompt_audio(app, monkeypatch):
    monkeypatch.setattr(voice, "_get_client", {"s3": FakeS3(), "polly": FakePolly()}.__getitem__)
    monkeypatch.setenv("AUDIO_BUCKET", "bkt")
    out = ok("GET", "/prompt-audio", query={"baby_id": "B01"})
    assert out["audio_url"].startswith("https://s3.fake/")
    assert out["text_hi"].startswith("नमस्ते Sunita")
    assert call("GET", "/prompt-audio", query={"baby_id": "NOPE"})[0] == 404
    assert call("GET", "/prompt-audio")[0] == 400


def test_prompt_audio_failure_still_returns_text(app):
    status, data = call("GET", "/prompt-audio", query={"baby_id": "B01"})  # no AUDIO_BUCKET configured
    assert status == 502 and data["text_hi"].startswith("नमस्ते")


def test_voice_upload_url_and_async_parse(app, monkeypatch):
    tr = FakeTranscribe(["IN_PROGRESS", "COMPLETED"])
    monkeypatch.setattr(voice, "_get_client", {"s3": FakeS3(), "transcribe": tr}.__getitem__)
    monkeypatch.setattr(voice, "_fetch_json", lambda url: {"results": {"transcripts": [{"transcript": "पैर ठंडे हैं दूध नहीं पी रहा"}]}})
    monkeypatch.setenv("AUDIO_BUCKET", "bkt")
    up = ok("GET", "/voice/upload-url", query={"baby_id": "B01"})
    assert up["key"].startswith("uploads/B01/") and "put_object" in up["upload_url"]

    started = ok("POST", "/voice/parse", body={"key": up["key"]})  # returns at once, no polling
    assert list(started) == ["job"] and voice.valid_job(started["job"]) and tr.polled == 0

    assert ok("GET", "/voice/parse", query={"job": started["job"]}) == {"status": "IN_PROGRESS"}
    done = ok("GET", "/voice/parse", query={"job": started["job"]})
    assert done["status"] == "COMPLETED" and done["transcript"] == "पैर ठंडे हैं दूध नहीं पी रहा"
    assert done["answers"] == {"feet": "cold", "feeding": "poor", "lethargic": None, "temp_c": None}

    assert call("GET", "/voice/upload-url", query={"baby_id": "NOPE"})[0] == 404
    assert call("POST", "/voice/parse", body={})[0] == 400
    assert call("POST", "/voice/parse", body={"key": "secrets/x"})[0] == 400


def test_voice_parse_poll_failed_and_bad_job(app, monkeypatch):
    job = "godi-" + "b" * 32
    monkeypatch.setattr(voice, "_get_client", {"transcribe": FakeTranscribe(["FAILED"])}.__getitem__)
    assert ok("GET", "/voice/parse", query={"job": job}) == {"status": "FAILED", "error": "bad audio"}
    assert call("GET", "/voice/parse")[0] == 400
    assert call("GET", "/voice/parse", query={"job": "not-a-job"})[0] == 400  # never reads other jobs

    class Missing:
        def get_transcription_job(self, TranscriptionJobName):
            err = RuntimeError("no such job")
            err.response = {"Error": {"Code": "BadRequestException"}}
            raise err

    monkeypatch.setattr(voice, "_get_client", {"transcribe": Missing()}.__getitem__)
    assert call("GET", "/voice/parse", query={"job": job})[0] == 404

    class Down:
        def get_transcription_job(self, TranscriptionJobName):
            raise RuntimeError("boom")

    monkeypatch.setattr(voice, "_get_client", {"transcribe": Down()}.__getitem__)
    assert call("GET", "/voice/parse", query={"job": job})[0] == 502


def test_voice_parse_start_failure_is_a_502(app, monkeypatch):
    monkeypatch.setattr(voice, "start_transcription", lambda key: (_ for _ in ()).throw(RuntimeError("x")))
    assert call("POST", "/voice/parse", body={"key": "uploads/B01/a.webm"})[0] == 502


# ---- replay -------------------------------------------------------------------------

def fake_history(monkeypatch, mins):
    seen = []
    monkeypatch.setattr(forecast, "history_mins", lambda lat, lon, s, e: seen.append((s, e)) or mins)
    return seen


def test_replay_reports_cold_nights_and_high_risk_babies(app, monkeypatch):
    mins = {"2024-01-01": 3.0, "2024-01-02": 9.0, "2024-01-03": 18.0, "2024-01-04": 18.0}
    seen = fake_history(monkeypatch, mins)
    out = ok("POST", "/replay", body={"start": "2024-01-01", "end": "2024-01-03"})
    assert seen == [("2024-01-01", "2024-01-04")]
    assert [n["date"] for n in out["nights"]] == ["2024-01-01", "2024-01-02", "2024-01-03"]
    n1, n2, n3 = out["nights"]
    assert n1["min_c"] == 3.0 and n1["cold_night"] is True and n1["red"] == len(n1["high"]) > 0
    assert "B01" in n1["high"] and "B03" in n1["high"] and "B10" not in n1["high"]
    assert n2["cold_night"] is True and n2["red"] < n1["red"]
    assert n3["cold_night"] is False and n3["red"] == 0 and n3["high"] == []
    assert n1["tracked"] == 25


def test_replay_ages_babies_relative_to_each_night(app, monkeypatch):
    # B21 is 40 days old on the start date, so it leaves the 42-day window after 2 nights.
    mins = {f"2024-01-{d:02d}": 2.0 for d in range(1, 12)}
    fake_history(monkeypatch, mins)
    nights = ok("POST", "/replay", body={"start": "2024-01-01", "end": "2024-01-10"})["nights"]
    assert nights[0]["tracked"] == 25 and nights[9]["tracked"] < 25


def test_replay_defaults_cap_and_validation(app, monkeypatch):
    fake_history(monkeypatch, {})
    out = ok("POST", "/replay", body={})
    assert out["start"] == "2024-01-01" and out["end"] == "2024-01-15" and len(out["nights"]) == 15
    assert out["nights"][0]["min_c"] is None and out["nights"][0]["red"] == 0
    big = ok("POST", "/replay", body={"start": "2024-01-01", "end": "2024-06-30"})
    assert big["capped"] is True and len(big["nights"]) == 31 and big["end"] == "2024-01-31"
    assert call("POST", "/replay", body={"start": "2024-01-10", "end": "2024-01-01"})[0] == 400
    assert call("POST", "/replay", body={"start": "bad"})[0] == 400


def test_replay_upstream_failure_is_a_502(app, monkeypatch):
    monkeypatch.setattr(forecast, "history_mins", lambda *a, **k: (_ for _ in ()).throw(OSError("offline")))
    assert call("POST", "/replay", body={"start": "2024-01-01", "end": "2024-01-02"})[0] == 502


# ---- telegram -----------------------------------------------------------------------

def test_telegram_register(app, table):
    from godi import store

    out = ok("POST", "/telegram/register", body={"worker_id": "A1", "chat_id": 12345})
    assert out["ok"] is True and store.get_worker("A1")["telegram_chat_id"] == "12345"
    assert app.sent[-1][0] == "12345"
    assert ok("POST", "/telegram/register", body={"worker_id": "N1", "chat_id": "-100"})["worker_id"] == "N1"
    assert call("POST", "/telegram/register", body={"worker_id": "ZZ", "chat_id": 1})[0] == 404
    assert call("POST", "/telegram/register", body={"worker_id": "A1"})[0] == 400
    assert call("POST", "/telegram/register", body={"worker_id": "A1", "chat_id": True})[0] == 400
    assert call("POST", "/telegram/register", body={"chat_id": 1})[0] == 400


def test_telegram_updates_without_token(app, monkeypatch):
    monkeypatch.undo()
    out = ok("GET", "/telegram/updates")
    assert out == {"ok": False, "reason": "no token", "chats": []}


def test_admin_routes_need_key_when_configured(table, clock, monkeypatch):
    monkeypatch.setenv("ADMIN_KEY", "s3cret")
    assert call("POST", "/admin/seed")[0] == 403
    assert call("GET", "/telegram/updates")[0] == 403
    event = {"rawPath": "/admin/seed", "requestContext": {"http": {"method": "POST"}},
             "headers": {"x-admin-key": "s3cret"}}
    assert api.handler(event)["statusCode"] == 200
    assert ok("GET", "/health") == {"ok": True}  # public routes stay open
