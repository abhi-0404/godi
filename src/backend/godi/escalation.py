"""RED escalation: Step Functions helpers and the two task Lambdas.

Flow: POST /checkin (RED) -> start_escalation -> state machine -> notify_asha (waits for a task
token) -> POST /visit or /ack calls send_task_success -> Resolved. If nobody acknowledges before
the timeout, the machine runs notify_anm and ends in EscalatedToAnm.
"""

import json
import logging
import os

from . import notify, risk, store, timeutil

log = logging.getLogger(__name__)

DEFAULT_TIMEOUT_S = 120
ANM_ID = "N1"

_sfn_client = None


def _sfn():
    global _sfn_client
    if _sfn_client is None:
        import boto3

        _sfn_client = boto3.client("stepfunctions")
    return _sfn_client


def timeout_s() -> int:
    try:
        return int(os.environ.get("ESCALATION_TIMEOUT_S", DEFAULT_TIMEOUT_S))
    except ValueError:
        return DEFAULT_TIMEOUT_S


def start_escalation(alert_id: str, baby_id: str):
    """Start the state machine for an alert. Returns the execution ARN, or None if not configured."""
    arn = os.environ.get("ESCALATION_ARN")
    if not arn:
        return None
    resp = _sfn().start_execution(
        stateMachineArn=arn, name=f"alert-{alert_id}",
        input=json.dumps({"alert_id": alert_id, "baby_id": baby_id, "timeout_s": timeout_s()}))
    return resp["executionArn"]


def send_task_success(token: str, output: dict | None = None) -> None:
    _sfn().send_task_success(taskToken=token, output=json.dumps(output or {"acked": True}))


# ---- messages -----------------------------------------------------------------------

def _link() -> str:
    origin = os.environ.get("FRONTEND_ORIGIN", "*")
    return f"{origin.rstrip('/')}/asha" if origin and origin != "*" else ""


def asha_message(baby: dict, alert: dict) -> str:
    try:
        age = risk.age_days(baby, timeutil.today())
    except Exception:
        age = baby.get("age_days_at_seed", "?")
    lines = [
        f"लाल अलर्ट: {baby.get('name')} (माँ: {baby.get('mother_name')}), उम्र {age} दिन।",
        "कारण: " + "; ".join(alert.get("reasons_hi") or ["खतरे के संकेत"]),
        f"कृपया अभी जाकर बच्चे को देखिए। {timeout_s() // 60 or 1} मिनट में जवाब न मिला तो ANM को खबर जाएगी।",
    ]
    link = _link()
    if link:
        lines.append(link)
    return "\n".join(lines)


def anm_message(baby: dict, alert: dict) -> str:
    return (f"ANM अलर्ट: आशा ने जवाब नहीं दिया। {baby.get('name')} (माँ: {baby.get('mother_name')}) "
            f"में खतरे के संकेत हैं: " + "; ".join(alert.get("reasons_hi") or ["लाल स्थिति"])
            + ". कृपया तुरंत मदद भेजिए।")


def notify_asha_now(baby: dict, alert: dict) -> dict:
    """Send the ASHA Telegram alert directly (used by the state machine task and as a fallback)."""
    worker = store.get_worker(baby.get("asha_id") or "") or {}
    return notify.send_message(worker.get("telegram_chat_id"), asha_message(baby, alert))


# ---- Step Functions task handlers ---------------------------------------------------

def notify_asha(event, context=None):
    """Input: {alert_id, baby_id, task_token}. Keeps the token so /visit can resume the machine."""
    alert_id, token = event["alert_id"], event["task_token"]
    store.update_alert(alert_id, task_token=token)
    alert = store.get_alert(alert_id) or {}
    if alert.get("status") == "acked":  # acknowledged before the token was stored
        send_task_success(token, {"acked": True})
        return {"already_acked": True}
    baby = store.get_baby(event["baby_id"]) or {"name": event["baby_id"]}
    return {"telegram": notify_asha_now(baby, alert)}


def notify_anm(event, context=None):
    """Timeout path: nobody acknowledged. Mark the alert escalated and tell the ANM."""
    alert = store.get_alert(event["alert_id"]) or {}
    if alert.get("status") == "acked":
        return {"skipped": "already acked"}
    store.update_alert(event["alert_id"], status="escalated", escalated_at=timeutil.now_iso())
    baby = store.get_baby(event["baby_id"]) or {"name": event["baby_id"]}
    anm = store.get_worker(os.environ.get("ANM_ID", ANM_ID)) or {}
    return {"telegram": notify.send_message(anm.get("telegram_chat_id"), anm_message(baby, alert))}
