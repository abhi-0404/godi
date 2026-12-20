import json

from godi import metrics


def _names(doc):
    return {m["Name"] for d in doc["_aws"]["CloudWatchMetrics"] for m in d["Metrics"]}


def test_build_emf_green():
    doc = metrics.build_emf("GREEN", "template", 120.44, 0, now_ms=1)
    assert doc["Status"] == "GREEN" and doc["Source"] == "template"
    assert doc["CheckIns"] == 1 and doc["RedAlerts"] == 0 and doc["CoachingSource"] == 1
    assert doc["CheckinLatencyMs"] == 120.4
    assert _names(doc) == {"CheckIns", "RedAlerts", "LowConfidenceInputs", "CoachingSource", "CheckinLatencyMs"}
    assert doc["_aws"]["Timestamp"] == 1


def test_build_emf_red_and_dimensions():
    doc = metrics.build_emf("red", "bedrock", None, 2)
    assert doc["Status"] == "RED" and doc["RedAlerts"] == 1 and doc["LowConfidenceInputs"] == 2
    assert "CheckinLatencyMs" not in doc and "CheckinLatencyMs" not in _names(doc)
    dims = {m["Name"]: d["Dimensions"] for d in doc["_aws"]["CloudWatchMetrics"] for m in d["Metrics"]}
    assert dims["CheckIns"] == [["Status"], []]
    assert dims["CoachingSource"] == [["Source"]]
    # every metric named in a directive has a value at the root
    assert all(n in doc for n in _names(doc))


def test_low_confidence_count():
    assert metrics.low_confidence_count(None) == 0
    exp = {"inputs": {"feet": {"needs_confirm": True}, "feeding": {"confidence": 1.0},
                      "lethargic": {"needs_confirm": True}}}
    assert metrics.low_confidence_count(exp) == 2


def test_noop_under_pytest(capsys):
    assert metrics.enabled() is False  # PYTEST_CURRENT_TEST is set
    metrics.record_checkin({"status": "RED", "coaching_source": "template"})
    assert capsys.readouterr().out == ""


def test_emits_when_enabled(monkeypatch, capsys):
    monkeypatch.delenv("PYTEST_CURRENT_TEST")
    monkeypatch.setenv("GODI_METRICS", "on")
    monkeypatch.setattr(metrics, "_started", None)
    metrics.record_checkin({"status": "RED", "coaching_source": "template",
                            "explanation": {"inputs": {"feeding": {"needs_confirm": True}}}})
    doc = json.loads(capsys.readouterr().out.strip())
    assert doc["RedAlerts"] == 1 and doc["LowConfidenceInputs"] == 1 and doc["Status"] == "RED"


def test_flag_off(monkeypatch, capsys):
    monkeypatch.delenv("PYTEST_CURRENT_TEST")
    monkeypatch.setenv("GODI_METRICS", "off")
    metrics.record_checkin({"status": "GREEN"})
    assert capsys.readouterr().out == ""


def test_failure_never_raises(monkeypatch):
    monkeypatch.delenv("PYTEST_CURRENT_TEST")
    monkeypatch.setattr(metrics, "emit", lambda doc: (_ for _ in ()).throw(RuntimeError("boom")))
    metrics.record_checkin({"status": "GREEN"})


def test_api_handler_stamps_start_and_delegates(monkeypatch):
    from godi import api
    monkeypatch.setattr(api, "handler", lambda event, context=None: {"statusCode": 204})
    monkeypatch.setattr(metrics, "_started", None)
    assert metrics.api_handler({}, None) == {"statusCode": 204}
    assert metrics._started is not None
