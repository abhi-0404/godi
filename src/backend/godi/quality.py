"""GET /quality: the evidence behind every number Godi shows, in one public read-only payload.

Eval rows come from evals/results/*.json (each eval writes a "summary" row there, see evals/_common.py).
The folder ships inside the Lambda package because template.yaml uses CodeUri ".", so there is no
build-time copy: regenerate with `uv run python -m evals.<name>` and `python -m evals.build_info`, then
`sam build`. Live counts are two cheap reads, cached for 60 seconds. No personal data is ever included:
only counts, eval metrics and the build id.
"""

import json
import logging
import os
import time
from pathlib import Path

from . import store, timeutil

log = logging.getLogger(__name__)

RESULTS_DIR = Path(__file__).resolve().parent.parent / "evals" / "results"
LIVE_TTL_S = 60

_evals_cache = None
_live_cache = {"at": 0.0, "day": None, "value": None}


ROW_KEYS = {"id", "name_en", "metric", "value", "n", "threshold", "passed", "detail_en"}


def _rows(payload) -> list:
    """The "summary" row(s) of a results file. A file that is itself one row (voice_calibration.json, which also
    carries `bins`) is accepted too. Extra keys such as `bins` pass through unchanged."""
    rows = payload.get("summary") if isinstance(payload, dict) else None
    if rows is None and isinstance(payload, dict) and ROW_KEYS <= set(payload):
        rows = {k: v for k, v in payload.items() if k != "generated_at"}
    if isinstance(rows, dict):
        rows = [rows]
    return [r for r in rows or [] if isinstance(r, dict) and r.get("id")]


def eval_rows(results_dir: Path | None = None) -> list:
    """Every eval summary row found in the results folder, sorted by id. Unreadable files are skipped."""
    global _evals_cache
    if results_dir is None and _evals_cache is not None:
        return _evals_cache
    rows = []
    for path in sorted((results_dir or RESULTS_DIR).glob("*.json")):
        try:
            rows.extend(_rows(json.loads(path.read_text(encoding="utf-8"))))
        except (OSError, ValueError) as e:
            log.warning("quality: skipping %s (%s)", path.name, type(e).__name__)
    rows.sort(key=lambda r: r["id"])
    if results_dir is None:
        _evals_cache = rows  # the files are fixed for the life of a Lambda container
    return rows


def build_info(results_dir: Path | None = None) -> dict:
    tests = None
    try:
        tests = json.loads(((results_dir or RESULTS_DIR) / "build_info.json").read_text(encoding="utf-8")).get("backend_tests")
    except (OSError, ValueError):
        pass
    return {"git_sha": os.environ.get("GIT_SHA") or "dev", "backend_tests": tests}


def _count_today(day: str) -> dict:
    checkins = reds = 0
    latest_ts, latest_source = "", None
    for baby in store.list_babies():
        for c in store.list_checkins(baby["id"], limit=10):
            ts = str(c.get("ts", ""))
            if not ts.startswith(day):
                continue
            checkins += 1
            reds += c.get("status") == "RED"
            if ts > latest_ts:
                latest_ts, latest_source = ts, c.get("coaching_source")
    return {"checkins_today": checkins, "red_today": reds,
            "coaching_source": latest_source if latest_source in ("template", "bedrock") else "template"}


def live_counts(now=time.monotonic) -> dict:
    """Check-ins and RED check-ins today (IST), and who wrote the latest coaching text. Cached 60 s."""
    day = timeutil.today().isoformat()
    c = _live_cache
    if c["value"] is not None and c["day"] == day and now() - c["at"] < LIVE_TTL_S:
        return c["value"]
    try:
        value = _count_today(day)
    except Exception as e:  # the page must never break because the table is unreachable
        log.warning("quality: live counts unavailable (%s)", type(e).__name__)
        value = {"checkins_today": 0, "red_today": 0, "coaching_source": "template"}
    c.update(at=now(), day=day, value=value)
    return value


def report() -> dict:
    return {"generated_at": timeutil.now_iso(), "build": build_info(), "evals": eval_rows(), "live": live_counts()}
