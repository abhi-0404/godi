"""HTTP API router (API Gateway HTTP API, payload v2). One Lambda serves every route."""

import base64
import hmac
import json
import logging
import os
import re
import uuid
from datetime import date, timedelta
from decimal import Decimal

from . import coach, district, escalation, metrics, notify, quality, risk, rules, store, sweep, timeutil, voice

log = logging.getLogger(__name__)

CORS = {
    # Deployed stacks pin this to the Amplify URL (template parameter FrontendOrigin); "*" for local dev.
    "Access-Control-Allow-Origin": os.environ.get("FRONTEND_ORIGIN") or "*",
    "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
    "Access-Control-Allow-Headers": "*",
}
FEET = {"warm", "cold", "unknown"}
FEEDING = {"good", "poor", "unknown"}
DEFAULT_ASHA = "A1"
SAFE_ID = re.compile(r"^[A-Za-z0-9_-]{1,16}$")
MAX_WORDS = 500  # per-word Transcribe confidences accepted with a transcript


class ApiError(Exception):
    def __init__(self, status: int, message: str, **extra):
        super().__init__(message)
        self.status, self.message, self.extra = status, message, extra


# ---- request helpers ----------------------------------------------------------------

def _json_default(o):
    if isinstance(o, Decimal):
        return int(o) if o == o.to_integral_value() else float(o)
    raise TypeError(f"not JSON serializable: {type(o).__name__}")


def _response(status: int, payload=None) -> dict:
    resp = {"statusCode": status, "headers": {"Content-Type": "application/json", **CORS}}
    resp["body"] = "" if payload is None else json.dumps(payload, ensure_ascii=False, default=_json_default)
    return resp


def _body(event) -> dict:
    raw = event.get("body")
    if not raw:
        return {}
    if event.get("isBase64Encoded"):
        raw = base64.b64decode(raw).decode("utf-8")
    try:
        data = json.loads(raw)
    except ValueError:
        raise ApiError(400, "body must be valid JSON")
    if not isinstance(data, dict):
        raise ApiError(400, "body must be a JSON object")
    return data


def _str(data: dict, key: str, required=True, max_len=2000):
    v = data.get(key)
    if v is None or v == "":
        if required:
            raise ApiError(400, f"{key} is required")
        return None
    if not isinstance(v, str) or len(v) > max_len:
        raise ApiError(400, f"{key} must be a string")
    return v.strip()


def _date(value, key="date", default=None) -> date:
    if value in (None, ""):
        if default is None:
            raise ApiError(400, f"{key} is required")
        return default
    try:
        return date.fromisoformat(str(value))
    except ValueError:
        raise ApiError(400, f"{key} must be YYYY-MM-DD")


def _baby(baby_id: str) -> dict:
    baby = store.get_baby(baby_id)
    if not baby:
        extra = {"baby_id": baby_id} if SAFE_ID.match(baby_id) else {}  # never echo arbitrary input back
        raise ApiError(404, "baby not found", **extra)
    return baby


def _ensure_night(day: date) -> None:
    """Make sure tonight's rows exist, so a check-in or visit can record its state on them."""
    if not store.get_night(day.isoformat()):
        sweep.run_sweep(day)


def _tonight_min(day: str):
    rows = store.get_night(day)
    return rows[0].get("forecast_min_c") if rows else None


# ---- routes -------------------------------------------------------------------------

def health(req):
    return {"ok": True}


def post_sweep(req):
    body = req["body"]
    min_c = body.get("min_c")
    if min_c is not None and (isinstance(min_c, bool) or not isinstance(min_c, (int, float))):
        raise ApiError(400, "min_c must be a number")
    return sweep.run_sweep(_date(body.get("date"), default=timeutil.today()), min_c=min_c,
                           notify_asha=bool(body.get("notify")))


def get_tonight(req):
    q = req["query"]
    asha_id = q.get("asha_id") or DEFAULT_ASHA
    day = _date(q.get("date"), default=timeutil.today())
    rows = store.get_night(day.isoformat())
    if not rows:
        rows = sweep.run_sweep(day)["babies"]  # no sweep yet for this night: run it now
    rows = [r for r in rows if r.get("asha_id") == asha_id]
    latest = store.latest_checkins([r["baby_id"] for r in rows])
    for r in rows:
        c = latest.get(r["baby_id"])
        r["latest_status"] = c["status"] if c else None
        r["latest_checkin_at"] = c["ts"] if c else None
        if not r.get("why"):  # rows stored before the why-first list existed
            try:  # the stored score did not use today's check-in, so explain it without one
                r["why"] = risk.why_for_row(r, sweep._now_for(day), None)
            except Exception as e:  # one odd row must never take the whole list down
                log.warning("why_for_row failed for %s: %s", r.get("baby_id"), type(e).__name__)
                r["why"] = []
    rows.sort(key=lambda r: (-r["score"], r["age_days"]))
    min_c = rows[0].get("forecast_min_c") if rows else _tonight_min(day.isoformat())
    confidence = store.get_night_meta(day.isoformat()).get("confidence")
    return {"date": day.isoformat(), "forecast_min_c": min_c, "cold_night": risk.is_cold_night(min_c),
            "confidence": confidence, "babies": rows}


def get_district(req):
    q = req["query"]
    day = _date(q.get("date"), default=timeutil.today())
    _ensure_night(day)
    return district.gather(day, q.get("asha_id") or DEFAULT_ASHA)


def get_baby(req):
    baby = _baby(req["params"]["id"])
    return {"baby": baby, "checkins": store.list_checkins(baby["id"])}


def get_prompt_audio(req):
    baby = _baby(_str(req["query"], "baby_id"))
    text = voice.prompt_text(baby.get("mother_name"))
    try:
        return {"audio_url": voice.audio_url(text), "text_hi": text}
    except Exception as e:
        log.warning("prompt audio failed: %s", e)
        raise ApiError(502, "voice prompt unavailable", text_hi=text)


def _answers(body: dict) -> dict:
    feet = body.get("feet", "unknown")
    feeding = body.get("feeding", "unknown")
    if feet is None:
        feet = "unknown"
    if feeding is None:
        feeding = "unknown"
    if not isinstance(feet, str) or feet not in FEET:
        raise ApiError(400, "feet must be warm, cold or unknown")
    if not isinstance(feeding, str) or feeding not in FEEDING:
        raise ApiError(400, "feeding must be good, poor or unknown")
    lethargic = body.get("lethargic")  # None means not answered, which is never treated as "no"
    if lethargic is not None and not isinstance(lethargic, bool):
        raise ApiError(400, "lethargic must be true, false or null")
    temp = body.get("temp_c")
    if temp is not None and temp != "":
        if isinstance(temp, bool):
            raise ApiError(400, "temp_c must be a number")
        try:
            temp = float(temp)
        except (TypeError, ValueError):
            raise ApiError(400, "temp_c must be a number")
        if temp != temp or temp in (float("inf"), float("-inf")):
            raise ApiError(400, "temp_c must be a number")
    else:
        temp = None
    transcript = _str(body, "transcript", required=False)
    inputs = {  # where each answer came from: tap (sure), voice (parser confidence) or missing
        "feet": _input(feet, "unknown"), "feeding": _input(feeding, "unknown"),
        "lethargic": _input(lethargic, None), "temp_c": _input(temp, None),
    }
    _voice_confidence(body.get("voice_confidence"), inputs)
    if transcript:  # spoken answers only fill what the taps left unknown, never override a tap
        words = body.get("transcript_words")
        if words is not None and (not isinstance(words, list) or len(words) > MAX_WORDS):
            raise ApiError(400, "transcript_words must be a list of {text, confidence}")
        heard = voice.parse_detailed(transcript, words)
        if feet == "unknown":
            feet = _heard(inputs, "feet", heard["feet"], "unknown")
        if feeding == "unknown":
            feeding = _heard(inputs, "feeding", heard["feeding"], "unknown")
        if heard["lethargic"]["value"] is True:  # a heard danger sign always counts
            lethargic = _heard(inputs, "lethargic", heard["lethargic"], None)
        elif lethargic is None:
            lethargic = _heard(inputs, "lethargic", heard["lethargic"], None)
        if temp is None:
            temp = _heard(inputs, "temp_c", heard["temp_c"], None)
    return {"feet": feet, "feeding": feeding, "lethargic": lethargic, "temp_c": temp, "transcript": transcript,
            "inputs": inputs}


def _voice_confidence(given, inputs: dict) -> None:
    """Fields the browser says were spoken (already parsed via GET /voice/parse): {field: confidence 0-1}."""
    if given is None:
        return
    if not isinstance(given, dict):
        raise ApiError(400, "voice_confidence must be an object like {feeding: 0.62}")
    for field, c in given.items():
        if field not in inputs:
            raise ApiError(400, f"voice_confidence has an unknown field: {field[:20]}")
        if isinstance(c, bool) or not isinstance(c, (int, float)) or not 0 <= c <= 1:
            raise ApiError(400, "voice_confidence values must be numbers from 0 to 1")
        if inputs[field]["via"] != "missing":  # a field with no answer has nothing to be unsure about
            inputs[field].update(via="voice", confidence=round(float(c), 2))
            if c < rules.CONFIRM_BELOW:
                inputs[field]["needs_confirm"] = True


def _input(value, missing) -> dict:
    return {"value": value, "via": "missing" if value == missing else "tap", "confidence": 1.0}


def _heard(inputs: dict, field: str, h: dict, missing):
    """Record a spoken answer (with the parser's confidence) in the explanation inputs and return its value."""
    if h["value"] != missing:
        inputs[field] = {"value": h["value"], "via": "voice", "confidence": h["confidence"]}
        if h["needs_confirm"]:
            inputs[field]["needs_confirm"] = True
    return h["value"]


def post_checkin(req):
    body = req["body"]
    baby = _baby(_str(body, "baby_id"))
    answers = _answers(body)
    _ensure_night(timeutil.today())
    today = timeutil.today().isoformat()

    # A doubtful spoken answer can raise the status, never lower it (rules.apply_confidence).
    inputs = answers["inputs"]
    safe, treated = rules.apply_confidence(
        {k: answers[k] for k in ("feet", "feeding", "lethargic", "temp_c")},
        {k: v["confidence"] for k, v in inputs.items()})
    for field, read_as in treated.items():
        inputs[field]["treated_as"] = read_as
    t = rules.triage(safe["feet"], safe["feeding"], safe["lethargic"], safe["temp_c"])
    advice = coach.coach(
        t.status, t.reasons_hi, age_days=risk.age_days(baby, timeutil.today()),
        weight_g=baby.get("birth_weight_g"), min_c=_tonight_min(today), mother_name=baby.get("mother_name"))
    try:
        audio = voice.audio_url(advice["text"])
    except Exception as e:  # audio is a bonus: the text is already enough
        log.warning("coaching audio failed: %s", e)
        audio = None

    ts = timeutil.now_iso()
    store.put_checkin(baby["id"], {
        "ts": ts, "status": t.status, "reasons": t.reasons, "reasons_hi": t.reasons_hi,
        "answers": safe,
        "transcript": answers["transcript"], "coaching_hi": advice["text"],
        "coaching_source": advice["source"],
    })
    store.set_night_state(today, baby["id"], t.status.lower())
    # One structured line per check-in, so CloudWatch shows the rules decision and who wrote the words.
    log.info(json.dumps({"event": "checkin", "baby_id": baby["id"], "status": t.status,
                         "reasons": t.reasons, "coaching_source": advice["source"]}))

    resp = {"status": t.status, "reasons_hi": t.reasons_hi, "coaching_hi": advice["text"],
            "coaching_source": advice["source"], "coaching_check": advice["coaching_check"],
            "explanation": rules.explain(t, inputs)}
    if audio:
        resp["audio_url"] = audio
    if t.status == rules.RED:
        resp["alert_id"] = _raise_alert(baby, t.reasons_hi, ts)
    metrics.record_checkin(resp)
    return resp


def _raise_alert(baby: dict, reasons_hi: list, ts: str) -> str:
    """One open alert per baby: a repeated RED check-in reuses it instead of paging again."""
    for a in store.list_alerts(baby["asha_id"]):
        if a["baby_id"] == baby["id"] and a["status"] == "open":
            return a["alert_id"]
    alert = store.create_alert({
        "alert_id": uuid.uuid4().hex[:12], "baby_id": baby["id"], "baby_name": baby.get("name"),
        "asha_id": baby["asha_id"], "started_at": ts, "reasons_hi": reasons_hi,
    })
    started = False
    try:
        started = escalation.start_escalation(alert["alert_id"], baby["id"]) is not None
    except Exception as e:
        log.error("could not start escalation: %s", e)
    if not started:  # no state machine (local) or it failed: still tell the ASHA directly
        escalation.notify_asha_now(baby, alert)
    return alert["alert_id"]


def get_upload_url(req):
    baby = _baby(_str(req["query"], "baby_id"))
    return voice.upload_url(baby["id"])


def post_voice_parse(req):
    """Start the Transcribe job and return its name at once; the browser polls GET /voice/parse."""
    key = _str(req["body"], "key")
    if not key.startswith(voice.UPLOAD_PREFIX) or ".." in key:
        raise ApiError(400, "key must be an upload key")
    try:
        return {"job": voice.start_transcription(key)}
    except Exception as e:
        log.warning("could not start transcription: %s", e)
        raise ApiError(502, "could not start transcription, please tap the answers instead")


def get_voice_parse(req):
    job = _str(req["query"], "job")
    if not voice.valid_job(job):
        raise ApiError(400, "job is not a voice job")
    try:
        result = voice.transcription_result(job)
    except Exception as e:
        code = ((getattr(e, "response", None) or {}).get("Error") or {}).get("Code")
        if code in ("BadRequestException", "NotFoundException"):
            raise ApiError(404, "job not found", job=job)
        log.warning("transcription status failed: %s", e)
        raise ApiError(502, "could not read the transcription, please tap the answers instead")
    if result["status"] == "COMPLETED":
        result["answers"] = voice.parse_answers(result["transcript"])
        detail = voice.parse_detailed(result["transcript"], result.get("words"))
        result["confidence"] = {f: d["confidence"] for f, d in detail.items()}
        result["needs_confirm"] = [f for f, d in detail.items() if d["needs_confirm"]]
    return result


def _ack_alert(alert: dict, outcome: str | None = None) -> bool:
    """Mark an alert acked and resume its state machine. Returns True if a token was resumed."""
    fields = {"status": "acked", "acked_at": timeutil.now_iso()}
    if outcome:
        fields["outcome"] = outcome
    store.update_alert(alert["alert_id"], **fields)
    token = alert.get("task_token")
    if not token:
        return False
    try:
        escalation.send_task_success(token, {"acked": True, "outcome": outcome})
        return True
    except Exception as e:  # e.g. TaskTimedOut: already escalated to the ANM
        log.info("send_task_success skipped: %s", type(e).__name__)
        return False


def post_visit(req):
    body = req["body"]
    baby = _baby(_str(body, "baby_id"))
    outcome = _str(body, "outcome")
    if outcome not in ("warm", "referred"):
        raise ApiError(400, "outcome must be warm or referred")
    acked = []
    for a in store.list_alerts(baby["asha_id"]):
        if a["baby_id"] == baby["id"] and a["status"] in ("open", "escalated"):
            _ack_alert(a, outcome)
            acked.append(a["alert_id"])
    state = "referred" if outcome == "referred" else "visited"
    _ensure_night(timeutil.today())
    store.set_night_state(timeutil.today().isoformat(), baby["id"], state, visit_outcome=outcome)
    return {"ok": True, "state": state, "outcome": outcome, "acked_alerts": acked}


def post_ack(req):
    alert_id = _str(req["body"], "alert_id")
    alert = store.get_alert(alert_id)
    if not alert:
        raise ApiError(404, "alert not found", alert_id=alert_id)
    _ack_alert(alert)
    return {"ok": True, "alert_id": alert_id, "status": "acked"}


def get_alerts(req):
    alerts = store.list_alerts(req["query"].get("asha_id") or DEFAULT_ASHA)
    for a in alerts:
        a.pop("task_token", None)  # never leak the Step Functions token
    return {"alerts": alerts}


def post_replay(req):
    body = req["body"]
    start = _date(body.get("start"), "start", default=date(2024, 1, 1))
    end = _date(body.get("end"), "end", default=date(2024, 1, 15))
    if end < start:
        raise ApiError(400, "end must not be before start")
    try:
        return sweep.run_replay(start, end)
    except Exception as e:
        log.warning("replay failed: %s", e)
        raise ApiError(502, "historical weather unavailable")


def post_admin_seed(req):
    seeded = store.seed_if_empty(timeutil.today().isoformat(), force=bool(req["body"].get("force")))
    return {"seeded": seeded, "babies": len(store.list_babies())}


def post_admin_backfill(req):
    """Run the sweep for the previous nights that have no rows yet (real archive temperatures, no
    check-ins), so the district dashboard has a 7-night history on a fresh table."""
    days = req["body"].get("days", 6)
    if isinstance(days, bool) or not isinstance(days, int) or not 1 <= days <= 14:
        raise ApiError(400, "days must be a whole number from 1 to 14")
    today = timeutil.today()
    filled, skipped = [], []
    for i in range(days, 0, -1):
        d = today - timedelta(days=i)
        if store.get_night(d.isoformat()):
            skipped.append(d.isoformat())
        else:
            sweep.run_sweep(d)
            filled.append(d.isoformat())
    return {"filled": filled, "skipped": skipped}


def post_telegram_register(req):
    body = req["body"]
    worker_id = _str(body, "worker_id")
    chat_id = body.get("chat_id")
    if isinstance(chat_id, bool) or not isinstance(chat_id, (str, int)) or str(chat_id).strip() == "":
        raise ApiError(400, "chat_id is required")
    if not store.get_worker(worker_id):
        raise ApiError(404, "worker not found", worker_id=worker_id)
    store.set_worker_chat(worker_id, str(chat_id).strip())
    result = notify.send_message(str(chat_id).strip(), "Godi: यह चैट अब अलर्ट के लिए जुड़ गई है।")
    return {"ok": True, "worker_id": worker_id, "test_message": result}


def get_telegram_updates(req):
    return notify.get_updates()


def get_quality(req):
    """Public, read-only: eval results, build id and live counts. No personal data."""
    return quality.report()


ROUTES = [
    ("GET", r"/", health),
    ("GET", r"/health", health),
    ("POST", r"/sweep", post_sweep),
    ("GET", r"/tonight", get_tonight),
    ("GET", r"/district", get_district),
    ("GET", r"/babies/(?P<id>[^/]+)", get_baby),
    ("GET", r"/prompt-audio", get_prompt_audio),
    ("POST", r"/checkin", post_checkin),
    ("GET", r"/voice/upload-url", get_upload_url),
    ("POST", r"/voice/parse", post_voice_parse),
    ("GET", r"/voice/parse", get_voice_parse),
    ("POST", r"/visit", post_visit),
    ("POST", r"/ack", post_ack),
    ("GET", r"/alerts", get_alerts),
    ("POST", r"/replay", post_replay),
    ("POST", r"/admin/seed", post_admin_seed),
    ("POST", r"/admin/backfill", post_admin_backfill),
    ("POST", r"/telegram/register", post_telegram_register),
    ("GET", r"/telegram/updates", get_telegram_updates),
    ("GET", r"/quality", get_quality),
]
_COMPILED = [(m, re.compile(p + "$"), fn) for m, p, fn in ROUTES]


ADMIN_PREFIXES = ("/admin/", "/telegram/")


def _check_admin(event, path: str) -> None:
    """Cheap guard for the setup routes: if ADMIN_KEY is set, they need header x-admin-key."""
    key = os.environ.get("ADMIN_KEY", "")
    if not key or not path.startswith(ADMIN_PREFIXES):
        return
    headers = {str(k).lower(): v for k, v in (event.get("headers") or {}).items()}
    if not hmac.compare_digest(str(headers.get("x-admin-key", "")).encode(), key.encode()):
        raise ApiError(403, "admin key required")


def handler(event, context=None):
    http = (event.get("requestContext") or {}).get("http") or {}
    method = (http.get("method") or event.get("httpMethod") or "GET").upper()
    path = (event.get("rawPath") or event.get("path") or "/").rstrip("/") or "/"
    if method == "OPTIONS":
        return _response(204)
    try:
        _check_admin(event, path)
        path_known = False
        for m, rx, fn in _COMPILED:
            match = rx.match(path)
            if not match:
                continue
            path_known = True
            if m != method:
                continue
            req = {"query": event.get("queryStringParameters") or {}, "params": match.groupdict(),
                   "body": _body(event) if method == "POST" else {}}
            return _response(200, fn(req))
        raise ApiError(405 if path_known else 404, "method not allowed" if path_known else "not found")
    except ApiError as e:
        return _response(e.status, {"error": e.message, **e.extra})
    except Exception:
        log.exception("unhandled error on %s %s", method, path)
        return _response(500, {"error": "internal error"})
