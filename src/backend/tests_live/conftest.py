"""Shared helpers for the live and offline audit suites.

Live tests run only when GODI_LIVE_API is set to the API base URL (no trailing slash needed).
They use urllib only. They never send a RED check-in: a RED pages the founder's phone on Telegram.
"""

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass

import pytest

AMPLIFY_ORIGIN = os.environ.get("GODI_LIVE_WEB", "https://main.d4jg9ttpdlup1.amplifyapp.com")
FOREIGN_ORIGIN = "https://evil.example.com"
# Demo babies chosen because they are low risk and not used by the video rehearsal (B03).
GREEN_BABY = "B06"
YELLOW_BABY = "B14"


@dataclass
class Resp:
    status: int
    headers: dict
    raw: str
    elapsed_ms: float

    @property
    def json(self):
        return json.loads(self.raw) if self.raw else None


def _base() -> str:
    return os.environ["GODI_LIVE_API"].rstrip("/")


def call(method, path, body=None, raw_body=None, headers=None, timeout=30) -> Resp:
    """One HTTP call. body is JSON-encoded; raw_body (str) is sent as is. Never raises on 4xx/5xx."""
    data = None
    hdrs = {"Accept": "application/json", **(headers or {})}
    if raw_body is not None:
        data = raw_body.encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
    elif body is not None:
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(_base() + path, data=data, method=method, headers=hdrs)
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            status, rh, raw = r.status, dict(r.headers), r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        status, rh, raw = e.code, dict(e.headers), e.read().decode("utf-8", "replace")
    elapsed = (time.perf_counter() - t0) * 1000
    return Resp(status, {k.lower(): v for k, v in rh.items()}, raw, elapsed)


@pytest.fixture(scope="session")
def api():
    if not os.environ.get("GODI_LIVE_API"):
        pytest.skip("GODI_LIVE_API is not set: live tests skipped")
    return call


@pytest.fixture(scope="session")
def green_checkin(api):
    r = api("POST", "/checkin", {"baby_id": GREEN_BABY, "feet": "warm", "feeding": "good",
                                 "lethargic": False, "temp_c": 36.8})
    assert r.status == 200, r.raw
    return r.json


@pytest.fixture(scope="session")
def yellow_checkin(api):
    r = api("POST", "/checkin", {"baby_id": YELLOW_BABY, "feet": "cold", "feeding": "good",
                                 "lethargic": False, "temp_c": 36.0})
    assert r.status == 200, r.raw
    return r.json


@pytest.fixture(scope="session")
def tonight(api):
    r = api("GET", "/tonight")
    assert r.status == 200, r.raw
    return r.json
