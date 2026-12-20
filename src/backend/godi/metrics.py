"""CloudWatch custom metrics through the Embedded Metric Format (EMF).

A Lambda prints one JSON line to stdout and CloudWatch turns it into metrics in the Godi namespace.
No SDK call, no extra dependency, no extra latency. The line is also a normal structured log entry.

Metrics (namespace Godi):
  CheckIns             count, dimension Status (GREEN, YELLOW, RED) and also without a dimension
  RedAlerts            count of RED check-ins
  CheckinLatencyMs     time from request start to the end of the check-in
  CoachingSource       count, dimension Source (template or bedrock)
  LowConfidenceInputs  voice answers below the confirm threshold in one check-in

Off under pytest (PYTEST_CURRENT_TEST is set) and when GODI_METRICS is off, 0 or false.
A metrics failure never breaks a check-in.
"""

import json
import logging
import os
import time

log = logging.getLogger(__name__)

NAMESPACE = "Godi"
_started = None  # perf_counter at the start of the current API invocation


def enabled() -> bool:
    if os.environ.get("PYTEST_CURRENT_TEST"):
        return False
    return os.environ.get("GODI_METRICS", "on").strip().lower() not in ("off", "0", "false", "no")


def _directive(dimensions: list, metrics: list) -> dict:
    return {"Namespace": NAMESPACE, "Dimensions": dimensions, "Metrics": metrics}


def build_emf(status: str, source: str, latency_ms: float | None, low_confidence: int, now_ms: int | None = None) -> dict:
    """The EMF document for one check-in (pure, so it is easy to test)."""
    status = (status or "UNKNOWN").upper()
    source = source or "template"
    red = 1 if status == "RED" else 0
    directives = [
        _directive([["Status"], []], [{"Name": "CheckIns", "Unit": "Count"}]),
        _directive([[]], [{"Name": "RedAlerts", "Unit": "Count"},
                          {"Name": "LowConfidenceInputs", "Unit": "Count"}]),
        _directive([["Source"]], [{"Name": "CoachingSource", "Unit": "Count"}]),
    ]
    doc = {
        "_aws": {"Timestamp": now_ms if now_ms is not None else int(time.time() * 1000),
                 "CloudWatchMetrics": directives},
        "Status": status, "Source": source,
        "CheckIns": 1, "RedAlerts": red, "CoachingSource": 1,
        "LowConfidenceInputs": int(low_confidence),
        "event": "metrics",
    }
    if latency_ms is not None:
        doc["CheckinLatencyMs"] = round(float(latency_ms), 1)
        directives.append(_directive([[]], [{"Name": "CheckinLatencyMs", "Unit": "Milliseconds"}]))
    return doc


def low_confidence_count(explanation: dict | None) -> int:
    """Inputs flagged needs_confirm in the trust-layer explanation (0 when there is none)."""
    inputs = (explanation or {}).get("inputs") or {}
    return sum(1 for v in inputs.values() if isinstance(v, dict) and v.get("needs_confirm"))


def emit(doc: dict) -> None:
    print(json.dumps(doc, separators=(",", ":")), flush=True)


def record_checkin(resp: dict) -> None:
    """Emit the metrics for a finished check-in. resp is the POST /checkin response body."""
    if not enabled():
        return
    try:
        latency = None if _started is None else (time.perf_counter() - _started) * 1000
        emit(build_emf(resp.get("status"), resp.get("coaching_source"), latency,
                       low_confidence_count(resp.get("explanation"))))
    except Exception as e:  # metrics are a bonus, never a reason to fail a check-in
        log.warning("metrics failed: %s", e)


def api_handler(event, context=None):
    """Lambda entry point: stamp the start time, then run godi.api.handler."""
    global _started
    _started = time.perf_counter()
    from . import api
    return api.handler(event, context)
