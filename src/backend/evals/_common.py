"""Small helpers shared by the evals (stdlib only)."""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
DATA = HERE / "data"
CACHE = HERE / "cache"


def ensure_utf8():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except Exception:
            pass


def write_result(name: str, payload: dict) -> Path:
    RESULTS.mkdir(parents=True, exist_ok=True)
    payload = {"generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), **payload}
    path = RESULTS / f"{name}.json"
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def pct(n, d):
    return round(100.0 * n / d, 1) if d else None


def summary(eval_id: str, name_en: str, metric: str, value, n: int, threshold, passed: bool, detail_en: str) -> dict:
    """One row of GET /quality (see docs/TRUST_CONTRACT.md). Every eval puts its rows under "summary" in
    its results file: a dict, or a list of dicts when one run reports several numbers."""
    return {"id": eval_id, "name_en": name_en, "metric": metric, "value": value, "n": n,
            "threshold": threshold, "passed": bool(passed), "detail_en": detail_en}
