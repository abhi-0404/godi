"""Telegram Bot API over urllib. Never raises: a failed message must not fail a request.

TELEGRAM_BOT_TOKEN may be empty, in which case every call is a no-op.
"""

import json
import logging
import os
import urllib.error
import urllib.parse
import urllib.request

log = logging.getLogger(__name__)

API = "https://api.telegram.org"
NO_TOKEN = {"sent": False, "reason": "no token"}


def _token() -> str:
    return os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()


def _call(method: str, payload: dict, timeout: float = 6):
    """POST JSON to the Bot API, return the parsed response. Raises on any failure."""
    req = urllib.request.Request(
        f"{API}/bot{_token()}/{method}",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _safe(method: str, payload: dict) -> dict:
    if not _token():
        return dict(NO_TOKEN)
    try:
        data = _call(method, payload)
    except urllib.error.HTTPError as e:  # message has no URL, so the token stays out of logs
        log.warning("telegram %s failed: HTTP %s", method, e.code)
        return {"sent": False, "reason": f"http {e.code}"}
    except Exception as e:  # network, timeout, bad JSON
        log.warning("telegram %s failed: %s", method, type(e).__name__)
        return {"sent": False, "reason": type(e).__name__}
    if not data.get("ok"):
        return {"sent": False, "reason": str(data.get("description", "telegram error"))}
    return {"sent": True, "message_id": (data.get("result") or {}).get("message_id")}


def send_message(chat_id, text: str) -> dict:
    if not chat_id:
        return {"sent": False, "reason": "no chat_id"}
    return _safe("sendMessage", {"chat_id": chat_id, "text": text})


def send_audio(chat_id, audio_url: str, caption: str = "") -> dict:
    """Telegram fetches the mp3 from the (presigned) URL itself."""
    if not chat_id:
        return {"sent": False, "reason": "no chat_id"}
    return _safe("sendAudio", {"chat_id": chat_id, "audio": audio_url, "caption": caption})


def get_updates() -> dict:
    """Recent chats that messaged the bot, so the user can find their chat id."""
    if not _token():
        return {"ok": False, "reason": "no token", "chats": []}
    try:
        data = _call("getUpdates", {"timeout": 0, "limit": 50})
    except Exception as e:
        log.warning("telegram getUpdates failed: %s", type(e).__name__)
        return {"ok": False, "reason": type(e).__name__, "chats": []}
    chats = {}
    for upd in data.get("result", []):
        msg = upd.get("message") or upd.get("edited_message") or {}
        chat = msg.get("chat") or {}
        if "id" in chat:
            chats[chat["id"]] = {
                "chat_id": chat["id"],
                "name": " ".join(filter(None, [chat.get("first_name"), chat.get("last_name")])) or chat.get("title"),
                "username": chat.get("username"),
                "last_text": msg.get("text"),
            }
    return {"ok": bool(data.get("ok")), "chats": list(chats.values())}
