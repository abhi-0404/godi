"""GET /quality: eval rows, build info, live counts, and no personal data."""

import json

import pytest

from godi import api, coach, quality, store
from test_api import app, call, ok  # noqa: F401  (the seeded-village fixture and the request helpers)


@pytest.fixture(autouse=True)
def _fresh_caches():
    quality._evals_cache = None
    quality._live_cache.update(at=0.0, day=None, value=None)
    yield
    quality._evals_cache = None
    quality._live_cache.update(at=0.0, day=None, value=None)


def write(folder, name, payload):
    (folder / name).write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


ROW = {"id": "x", "name_en": "X", "metric": "accuracy", "value": 1.0, "n": 3, "threshold": 1.0, "passed": True, "detail_en": "d"}


def test_eval_rows_reads_dict_and_list_summaries_and_skips_bad_files(tmp_path):
    write(tmp_path, "a.json", {"summary": {**ROW, "id": "b_row"}})
    write(tmp_path, "b.json", {"summary": [{**ROW, "id": "a_row"}, {**ROW, "id": "c_row"}]})
    write(tmp_path, "c.json", {"no": "summary"})
    write(tmp_path, "d.json", {"summary": [{"id": ""}, "junk", 3]})
    (tmp_path / "e.json").write_text("{not json", encoding="utf-8")
    assert [r["id"] for r in quality.eval_rows(tmp_path)] == ["a_row", "b_row", "c_row"]


def test_missing_results_folder_gives_an_empty_list(tmp_path):
    assert quality.eval_rows(tmp_path / "nope") == []
    assert quality.build_info(tmp_path / "nope")["backend_tests"] is None


def test_build_info_uses_git_sha_env_and_the_test_count(tmp_path, monkeypatch):
    write(tmp_path, "build_info.json", {"backend_tests": 387})
    monkeypatch.delenv("GIT_SHA", raising=False)
    assert quality.build_info(tmp_path) == {"git_sha": "dev", "backend_tests": 387}
    monkeypatch.setenv("GIT_SHA", "abc1234")
    assert quality.build_info(tmp_path)["git_sha"] == "abc1234"


def test_quality_route_has_the_contract_shape(table, clock):
    data = ok("GET", "/quality")
    assert set(data) == {"generated_at", "build", "evals", "live"}
    assert data["generated_at"].startswith("2026-12-17T18:30")
    assert set(data["build"]) == {"git_sha", "backend_tests"}
    assert isinstance(data["build"]["backend_tests"], int)
    assert set(data["live"]) == {"checkins_today", "red_today", "coaching_source"}
    assert data["live"]["coaching_source"] in ("template", "bedrock")
    ids = {e["id"] for e in data["evals"]}
    assert {"triage_conformance", "forecast_backtest", "coaching_guard", "coaching_checks_templates",
            "coaching_checks_unseen", "llm_agreement"} <= ids
    for e in data["evals"]:
        assert quality.ROW_KEYS <= set(e)
        assert isinstance(e["passed"], bool) and isinstance(e["n"], int) and 0.0 <= e["value"] <= 1.0 or e["metric"] != "accuracy"


def test_bundled_results_are_all_passing_or_explained():
    # A failing row is allowed (it is honest), but it must say why in its detail text.
    for e in quality.eval_rows():
        assert e["passed"] or len(e["detail_en"]) > 40, e["id"]


def _first_babies(n):
    return ok("GET", "/tonight")["babies"][:n]


def test_live_counts_checkins_and_reds_today(app, table, clock):
    a, b = _first_babies(2)
    ok("POST", "/checkin", body={"baby_id": a["baby_id"], "feet": "warm", "feeding": "good", "lethargic": False, "temp_c": 36.8})
    ok("POST", "/checkin", body={"baby_id": b["baby_id"], "feet": "cold", "feeding": "poor", "lethargic": True})
    live = ok("GET", "/quality")["live"]
    assert live["checkins_today"] == 2 and live["red_today"] == 1 and live["coaching_source"] == "template"


def test_live_counts_are_cached_for_60_seconds(app, table, clock, monkeypatch):
    baby = _first_babies(1)[0]["baby_id"]
    t = [1000.0]
    assert quality.live_counts(now=lambda: t[0])["checkins_today"] == 0
    ok("POST", "/checkin", body={"baby_id": baby, "feet": "warm", "feeding": "good", "lethargic": False, "temp_c": 36.8})
    t[0] += 30
    assert quality.live_counts(now=lambda: t[0])["checkins_today"] == 0  # cached
    t[0] += 31
    assert quality.live_counts(now=lambda: t[0])["checkins_today"] == 1  # refreshed


def test_coaching_source_shows_bedrock_when_the_latest_checkin_used_it(app, table, clock, monkeypatch):
    baby = _first_babies(1)[0]["baby_id"]
    text = "बच्चे को अभी छाती से चिपकाकर रखिए। टोपी और मोज़े पहनाइए, सिर ढकिए, दूध पिलाइए। एक घंटे बाद फिर देखिए। आशा दीदी को बता दिया गया है।"

    class Stub:
        def converse(self, **kw):
            return {"output": {"message": {"content": [{"text": text}]}}}

    monkeypatch.setattr(coach, "_client", lambda: Stub())
    ok("POST", "/checkin", body={"baby_id": baby, "feet": "cold", "feeding": "good", "lethargic": False, "temp_c": 36.0})
    assert ok("GET", "/quality")["live"]["coaching_source"] == "bedrock"


def test_live_counts_survive_a_broken_table(table, clock, monkeypatch):
    monkeypatch.setattr(store, "list_babies", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("down")))
    assert ok("GET", "/quality")["live"] == {"checkins_today": 0, "red_today": 0, "coaching_source": "template"}


def test_quality_has_no_personal_data(app, table, clock):
    baby = _first_babies(1)[0]["baby_id"]
    ok("POST", "/checkin", body={"baby_id": baby, "feet": "cold", "feeding": "poor", "lethargic": True,
                                 "transcript": "meri beti ka naam Sunita hai"})
    raw = json.dumps(ok("GET", "/quality"), ensure_ascii=False)
    for b in store.list_babies():
        for field in ("name", "mother_name", "id"):
            assert str(b[field]) not in raw, field
    assert "sunita" not in raw.lower()

    def keys(o):
        if isinstance(o, dict):
            for k, v in o.items():
                yield k
                yield from keys(v)
        elif isinstance(o, list):
            for v in o:
                yield from keys(v)

    assert not {"transcript", "mother_name", "baby_id", "name", "lat", "lon", "phone", "chat_id", "answers"} & set(keys(json.loads(raw)))


def test_quality_is_public_read_only(table, clock, monkeypatch):
    monkeypatch.setenv("ADMIN_KEY", "secret")
    assert call("GET", "/quality")[0] == 200
    assert call("POST", "/quality")[0] == 405


def test_checkin_response_carries_the_coaching_check(app, table, clock):
    baby = _first_babies(1)[0]["baby_id"]
    out = ok("POST", "/checkin", body={"baby_id": baby, "feet": "cold", "feeding": "poor", "lethargic": True})
    check = out["coaching_check"]
    assert out["status"] == "RED" and out["coaching_source"] == "template"
    assert check["passed"] and check["score"] == 1.0 and check["llm_confidence"] is None
    assert {c["id"] for c in check["checks"]} >= {"no_medicine", "skin_to_skin", "asha_called", "call_108"}
    assert check["fallback_reason"] == "bedrock_unavailable"


def test_a_row_file_with_bins_passes_through_unchanged(tmp_path):
    bins = [{"lo": 0.0, "hi": 0.5, "n": 4, "accuracy": 0.5}, {"lo": 0.5, "hi": 1.0, "n": 20, "accuracy": 0.95}]
    write(tmp_path, "voice_calibration.json", {"generated_at": "t", **ROW, "id": "voice_calibration", "bins": bins})
    rows = quality.eval_rows(tmp_path)
    assert rows[0]["bins"] == bins and "generated_at" not in rows[0]


def test_bundled_voice_calibration_row_carries_bins(table, clock):
    row = {e["id"]: e for e in ok("GET", "/quality")["evals"]}["voice_calibration"]
    assert row["bins"] and set(row["bins"][0]) >= {"lo", "hi", "n", "accuracy"}
    assert 0.0 <= row["value"] <= 1.0
