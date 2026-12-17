import io
import urllib.error

from godi import notify


def test_no_token_is_a_noop(monkeypatch):
    monkeypatch.setattr(notify, "_call", lambda *a, **k: (_ for _ in ()).throw(AssertionError("must not call")))
    assert notify.send_message("123", "hi") == {"sent": False, "reason": "no token"}
    assert notify.send_audio("123", "https://x/a.mp3") == {"sent": False, "reason": "no token"}
    assert notify.get_updates() == {"ok": False, "reason": "no token", "chats": []}


def test_no_chat_id(monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "t")
    assert notify.send_message("", "hi") == {"sent": False, "reason": "no chat_id"}
    assert notify.send_message(None, "hi")["sent"] is False


def test_send_message_success(monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "t")
    seen = {}

    def fake_call(method, payload, timeout=6):
        seen.update(method=method, payload=payload)
        return {"ok": True, "result": {"message_id": 7}}

    monkeypatch.setattr(notify, "_call", fake_call)
    assert notify.send_message("55", "नमस्ते") == {"sent": True, "message_id": 7}
    assert seen == {"method": "sendMessage", "payload": {"chat_id": "55", "text": "नमस्ते"}}


def test_telegram_errors_never_raise(monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "secret-token")

    def boom(*a, **k):
        raise ConnectionError("network down")

    monkeypatch.setattr(notify, "_call", boom)
    assert notify.send_message("1", "x") == {"sent": False, "reason": "ConnectionError"}

    def http_error(*a, **k):
        raise urllib.error.HTTPError("https://api.telegram.org/botsecret-token/x", 401, "Unauthorized", {}, io.BytesIO())

    monkeypatch.setattr(notify, "_call", http_error)
    res = notify.send_message("1", "x")
    assert res == {"sent": False, "reason": "http 401"} and "secret-token" not in str(res)

    monkeypatch.setattr(notify, "_call", lambda *a, **k: {"ok": False, "description": "chat not found"})
    assert notify.send_message("1", "x") == {"sent": False, "reason": "chat not found"}


def test_get_updates_lists_distinct_chats(monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "t")
    monkeypatch.setattr(notify, "_call", lambda *a, **k: {"ok": True, "result": [
        {"message": {"chat": {"id": 9, "first_name": "Meena", "username": "meena"}, "text": "hi"}},
        {"message": {"chat": {"id": 9, "first_name": "Meena", "username": "meena"}, "text": "again"}},
        {"message": {"chat": {"id": -5, "title": "Group"}, "text": "x"}},
        {"callback_query": {}},
    ]})
    out = notify.get_updates()
    assert out["ok"] is True
    assert [c["chat_id"] for c in out["chats"]] == [9, -5]
    assert out["chats"][0]["last_text"] == "again" and out["chats"][1]["name"] == "Group"


def test_get_updates_failure_is_reported_not_raised(monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "t")
    monkeypatch.setattr(notify, "_call", lambda *a, **k: (_ for _ in ()).throw(TimeoutError()))
    assert notify.get_updates() == {"ok": False, "reason": "TimeoutError", "chats": []}
