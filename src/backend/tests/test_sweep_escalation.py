import json
from datetime import date

import pytest

from godi import escalation, forecast, notify, store, sweep


@pytest.fixture
def seeded(table, clock, monkeypatch):
    store.seed_if_empty("2026-12-17")
    sent = []
    monkeypatch.setattr(notify, "send_message", lambda chat, text: sent.append((chat, text)) or {"sent": True})
    return sent


# ---- sweep handler ------------------------------------------------------------------

def test_scheduled_sweep_notifies_asha_on_cold_night(seeded, monkeypatch):
    monkeypatch.setattr(sweep, "village_min", lambda day: (3.0, None))
    store.set_worker_chat("A1", "900")
    out = sweep.handler({}, None)
    assert out["cold_night"] is True and out["forecast_min_c"] == 3.0 and out["telegram"] == {"A1": {"sent": True}}
    chat, text = seeded[0]
    assert chat == "900" and "3°C" in text
    top3 = out["babies"][:3]
    assert all(b["name"] in text for b in top3) and out["babies"][3]["name"] not in text
    assert len(store.get_night("2026-12-17")) == 25


def test_scheduled_sweep_is_quiet_on_a_mild_night(seeded, monkeypatch):
    monkeypatch.setattr(sweep, "village_min", lambda day: (15.0, None))
    out = sweep.handler({}, None)
    assert out["cold_night"] is False and "telegram" not in out and seeded == []


def test_sweep_event_overrides(seeded, monkeypatch):
    monkeypatch.setattr(sweep, "village_min", lambda day: (15.0, None))
    out = sweep.handler({"min_c": 2, "date": "2026-12-17"}, None)
    assert out["forecast_min_c"] == 2 and out["cold_night"] is True


def test_rerunning_sweep_keeps_red_and_visited_states(seeded, monkeypatch):
    monkeypatch.setattr(sweep, "village_min", lambda day: (3.0, None))
    sweep.run_sweep()
    store.set_night_state("2026-12-17", "B01", "red")
    rows = {r["baby_id"]: r for r in sweep.run_sweep()["babies"]}
    assert rows["B01"]["state"] == "red" and rows["B02"]["state"] == "pending"


def test_recent_red_checkin_raises_the_score(seeded, monkeypatch):
    monkeypatch.setattr(sweep, "village_min", lambda day: (3.0, None))
    before = {r["baby_id"]: r["score"] for r in sweep.run_sweep()["babies"]}
    store.put_checkin("B10", {"ts": "2026-12-17T10:00:00.000+05:30", "status": "RED"})
    after = {r["baby_id"]: r["score"] for r in sweep.run_sweep()["babies"]}
    assert after["B10"] == before["B10"] + 15


def test_village_min_uses_forecast_for_today_and_archive_for_past(clock, monkeypatch):
    monkeypatch.setattr(forecast, "night_min_forecast", lambda lat, lon, day: 6.5)
    monkeypatch.setattr(forecast, "history_mins", lambda lat, lon, s, e: {"2026-12-10": 7.0, "2026-12-11": 5.0})
    assert sweep.village_min(date(2026, 12, 17)) == (6.5, None)
    assert sweep.village_min(date(2026, 12, 10)) == (5.0, None)  # lower of the night and next morning


def test_village_min_never_raises(clock, monkeypatch):
    monkeypatch.setattr(forecast, "night_min_forecast", lambda *a: (_ for _ in ()).throw(OSError("offline")))
    min_c, err = sweep.village_min(date(2026, 12, 17))
    assert min_c is None and "OSError" in err


# ---- escalation ---------------------------------------------------------------------

class FakeSfn:
    def __init__(self):
        self.started, self.success = [], []

    def start_execution(self, **kw):
        self.started.append(kw)
        return {"executionArn": "arn:exec"}

    def send_task_success(self, **kw):
        self.success.append(kw)


def test_start_escalation_passes_ids_and_timeout(monkeypatch):
    sfn = FakeSfn()
    monkeypatch.setattr(escalation, "_sfn", lambda: sfn)
    assert escalation.start_escalation("a1", "B01") is None  # not configured
    monkeypatch.setenv("ESCALATION_ARN", "arn:sm")
    monkeypatch.setenv("ESCALATION_TIMEOUT_S", "90")
    assert escalation.start_escalation("a1", "B01") == "arn:exec"
    call = sfn.started[0]
    assert call["stateMachineArn"] == "arn:sm" and call["name"] == "alert-a1"
    assert json.loads(call["input"]) == {"alert_id": "a1", "baby_id": "B01", "timeout_s": 90}


def test_timeout_setting_has_safe_default(monkeypatch):
    assert escalation.timeout_s() == 120
    monkeypatch.setenv("ESCALATION_TIMEOUT_S", "abc")
    assert escalation.timeout_s() == 120


def make_alert(**kw):
    store.create_alert({"alert_id": "a1", "baby_id": "B01", "asha_id": "A1", "started_at": "2026-12-17T18:30:00+05:30",
                        "reasons_hi": ["बच्चा बहुत सुस्त है या मुश्किल से जागता है"], **kw})


def test_notify_asha_stores_token_and_messages_asha(seeded, monkeypatch):
    store.set_worker_chat("A1", "900")
    make_alert()
    monkeypatch.setenv("FRONTEND_ORIGIN", "https://godi.example")
    out = escalation.notify_asha({"alert_id": "a1", "baby_id": "B01", "task_token": "TOK"}, None)
    assert store.get_alert("a1")["task_token"] == "TOK" and out == {"telegram": {"sent": True}}
    chat, text = seeded[0]
    assert chat == "900" and "Sunita ki beti" in text and "सुस्त" in text and "https://godi.example/asha" in text
    assert "2 मिनट" in text


def test_notify_asha_resumes_immediately_if_already_acked(seeded, monkeypatch):
    sfn = FakeSfn()
    monkeypatch.setattr(escalation, "_sfn", lambda: sfn)
    make_alert(status="acked")
    out = escalation.notify_asha({"alert_id": "a1", "baby_id": "B01", "task_token": "TOK"}, None)
    assert out == {"already_acked": True} and sfn.success[0]["taskToken"] == "TOK" and seeded == []


def test_notify_anm_marks_alert_escalated(seeded):
    store.set_worker_chat("N1", "321")
    make_alert()
    escalation.notify_anm({"alert_id": "a1", "baby_id": "B01"}, None)
    alert = store.get_alert("a1")
    assert alert["status"] == "escalated" and alert["escalated_at"]
    assert seeded[0][0] == "321" and "ANM" in seeded[0][1]


def test_notify_anm_skips_if_asha_acked_in_time(seeded):
    make_alert(status="acked")
    assert escalation.notify_anm({"alert_id": "a1", "baby_id": "B01"}, None) == {"skipped": "already acked"}
    assert store.get_alert("a1")["status"] == "acked" and seeded == []


def test_missing_chat_id_does_not_break_escalation(table, clock, monkeypatch):
    store.seed_if_empty("2026-12-17")  # workers have no chat id, token unset
    make_alert()
    out = escalation.notify_asha({"alert_id": "a1", "baby_id": "B01", "task_token": "T"}, None)
    assert out["telegram"]["sent"] is False
