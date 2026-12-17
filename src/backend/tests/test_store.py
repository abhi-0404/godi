from decimal import Decimal

from godi import seed, store


def test_float_decimal_roundtrip():
    original = {"a": 1.5, "b": [2, 3.25], "c": {"d": True, "e": None, "f": "x"}, "g": 7}
    ddb = store.to_ddb(original)
    assert ddb["a"] == Decimal("1.5") and ddb["b"][1] == Decimal("3.25") and ddb["c"]["d"] is True
    assert store.from_ddb(ddb) == original
    assert isinstance(store.from_ddb(Decimal("7")), int)


def test_seed_if_empty_is_idempotent(table):
    assert store.seed_if_empty("2026-12-17") is True
    assert len(store.list_babies()) == 25
    assert store.seed_if_empty("2026-12-18") is False
    assert store.get_baby("B01")["seed_date"] == "2026-12-17"
    assert store.get_baby("B01")["lat"] == 27.578  # float survives the Decimal round trip
    assert store.get_baby("B99") is None
    assert store.seed_if_empty("2026-12-18", force=True) is True
    assert store.get_baby("B01")["seed_date"] == "2026-12-18"


def test_reseed_keeps_registered_telegram_chat(table):
    store.seed_if_empty("2026-12-17")
    store.set_worker_chat("A1", 12345)
    store.seed_if_empty("2026-12-17", force=True)
    assert store.get_worker("A1")["telegram_chat_id"] == "12345"
    assert store.get_worker("N1")["role"] == "ANM"


def test_list_babies_filters_by_asha(table):
    store.put_babies(seed.build_babies("2026-12-17"))
    assert len(store.list_babies("A1")) == 25
    assert store.list_babies("A2") == []


def test_checkins_newest_first_and_latest_per_baby(table):
    store.put_checkin("B01", {"ts": "2026-12-17T18:00:00+05:30", "status": "GREEN", "answers": {"temp_c": 36.8}})
    store.put_checkin("B01", {"ts": "2026-12-17T20:00:00+05:30", "status": "RED"})
    store.put_checkin("B02", {"ts": "2026-12-17T19:00:00+05:30", "status": "YELLOW"})
    assert [c["status"] for c in store.list_checkins("B01")] == ["RED", "GREEN"]
    assert store.list_checkins("B01")[1]["answers"]["temp_c"] == 36.8
    latest = store.latest_checkins(["B01", "B02", "B03"])
    assert latest["B01"]["status"] == "RED" and latest["B02"]["status"] == "YELLOW" and "B03" not in latest


def test_night_rows_sorted_and_state_update(table):
    rows = [
        {"baby_id": "B01", "score": 50, "age_days": 9, "state": "pending", "forecast_min_c": 4.5},
        {"baby_id": "B02", "score": 88, "age_days": 3, "state": "pending", "forecast_min_c": 4.5},
    ]
    store.put_night_rows("2026-12-17", rows)
    assert [r["baby_id"] for r in store.get_night("2026-12-17")] == ["B02", "B01"]
    assert store.get_night("2026-12-18") == []
    assert store.set_night_state("2026-12-17", "B01", "red") is True
    assert store.get_night("2026-12-17")[1]["state"] == "red"
    assert store.set_night_state("2026-12-17", "B77", "red") is False  # no row, nothing created
    assert len(store.get_night("2026-12-17")) == 2


def test_alert_lifecycle(table):
    a1 = {"alert_id": "a1", "baby_id": "B01", "asha_id": "A1", "started_at": "2026-12-17T18:00:00+05:30"}
    a2 = {"alert_id": "a2", "baby_id": "B02", "asha_id": "A1", "started_at": "2026-12-17T19:00:00+05:30"}
    created = store.create_alert(a1)
    store.create_alert(a2)
    assert created["status"] == "open" and created["task_token"] is None
    store.update_alert("a1", task_token="tok", status="acked")
    got = store.get_alert("a1")
    assert got["task_token"] == "tok" and got["status"] == "acked"
    assert [a["alert_id"] for a in store.list_alerts("A1")] == ["a2", "a1"]
    assert store.list_alerts("A9") == []
    assert store.get_alert("nope") is None


def test_worker_chat_id(table):
    store.put_worker({"id": "A1", "name": "Meena", "role": "ASHA"})
    store.set_worker_chat("A1", -100123)
    assert store.get_worker("A1")["telegram_chat_id"] == "-100123"
    assert store.get_worker("A1")["name"] == "Meena"
