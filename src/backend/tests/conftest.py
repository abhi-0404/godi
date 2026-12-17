"""Shared fakes: an in-memory DynamoDB table and a per-test store reset."""

import copy
import re
from decimal import Decimal

import pytest

from godi import store, timeutil


class FakeTable:
    """The subset of the boto3 Table API that godi.store uses.

    Mimics DynamoDB strictness: floats are rejected and ints come back as Decimal.
    """

    def __init__(self):
        self.items = {}

    @staticmethod
    def _check(value):
        if isinstance(value, float):
            raise TypeError("Float types are not supported. Use Decimal types instead.")
        if isinstance(value, bool):
            return value
        if isinstance(value, int):
            return Decimal(value)
        if isinstance(value, dict):
            return {k: FakeTable._check(v) for k, v in value.items()}
        if isinstance(value, list):
            return [FakeTable._check(v) for v in value]
        return value

    def put_item(self, Item):
        item = self._check(copy.deepcopy(Item))
        self.items[(item["PK"], item["SK"])] = item
        return {}

    def get_item(self, Key):
        item = self.items.get((Key["PK"], Key["SK"]))
        return {"Item": copy.deepcopy(item)} if item else {}

    def query(self, KeyConditionExpression, ExpressionAttributeValues, ScanIndexForward=True, Limit=None, **_):
        pk = ExpressionAttributeValues[":pk"]
        prefix = ExpressionAttributeValues.get(":sk")
        assert re.fullmatch(r"PK = :pk( AND begins_with\(SK, :sk\))?", KeyConditionExpression)
        found = sorted((i for (p, s), i in self.items.items() if p == pk and (prefix is None or s.startswith(prefix))),
                       key=lambda i: i["SK"], reverse=not ScanIndexForward)
        return {"Items": copy.deepcopy(found[:Limit] if Limit else found)}

    def update_item(self, Key, UpdateExpression, ExpressionAttributeNames, ExpressionAttributeValues):
        assert UpdateExpression.startswith("SET ")
        item = self.items.setdefault((Key["PK"], Key["SK"]), {"PK": Key["PK"], "SK": Key["SK"]})
        for part in UpdateExpression[4:].split(", "):
            name, value = (x.strip() for x in part.split("="))
            item[ExpressionAttributeNames[name]] = self._check(copy.deepcopy(ExpressionAttributeValues[value]))
        return {}


@pytest.fixture
def table():
    t = FakeTable()
    store.set_table(t)
    yield t
    store.set_table(None)


@pytest.fixture(autouse=True)
def _no_aws_env(monkeypatch):
    for name in ("TELEGRAM_BOT_TOKEN", "ESCALATION_ARN", "AUDIO_BUCKET", "TABLE_NAME", "FRONTEND_ORIGIN"):
        monkeypatch.delenv(name, raising=False)


@pytest.fixture(autouse=True)
def _no_ensemble_network(monkeypatch):
    """Never call the real ensemble API from a test: the call fails and confidence is None, unless a
    test passes fetch= or patches forecast.ensemble_night_min."""
    from godi import forecast

    def offline(url, params, timeout=8):
        raise OSError("network is off in tests")

    monkeypatch.setattr(forecast, "_get", offline)


@pytest.fixture
def clock(monkeypatch):
    """Freeze 'now' at 18:30 IST on 2026-12-17."""
    from datetime import datetime

    fixed = datetime(2026, 12, 17, 18, 30, tzinfo=timeutil.IST)
    monkeypatch.setattr(timeutil, "now", lambda: fixed)
    return fixed
