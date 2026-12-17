"""DynamoDB single-table access (see docs/architecture.md).

The table object is injectable: tests call set_table(FakeTable()); in Lambda it is created
lazily from env TABLE_NAME. boto3 is imported only when the real table is first needed.

Key layout (attributes PK and SK):
  BABY#<id>      PROFILE | CHECKIN#<iso ts>
  ROSTER         BABY#<id>                 copy of the profile, so listing needs one query
  NIGHT#<date>   BABY#<id>                 risk row + state
  NIGHT#<date>   META                      per-night extras (forecast confidence)
  ALERT#<id>     META
  ALERTS#<asha>  <started_at>#<id>         pointer rows so alerts can be listed per ASHA
  WORKER#<id>    PROFILE
"""

import os
from decimal import Decimal

from . import seed

_table = None


def set_table(table) -> None:
    global _table
    _table = table


def table():
    global _table
    if _table is None:
        import boto3

        _table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
    return _table


# ---- float/Decimal conversion -------------------------------------------------------

def to_ddb(value):
    """DynamoDB rejects float: convert recursively to Decimal."""
    if isinstance(value, bool):
        return value
    if isinstance(value, float):
        return Decimal(str(value))
    if isinstance(value, dict):
        return {k: to_ddb(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [to_ddb(v) for v in value]
    return value


def from_ddb(value):
    """Decimal back to int (whole numbers) or float."""
    if isinstance(value, Decimal):
        return int(value) if value == value.to_integral_value() else float(value)
    if isinstance(value, dict):
        return {k: from_ddb(v) for k, v in value.items()}
    if isinstance(value, list):
        return [from_ddb(v) for v in value]
    return value


def _clean(item):
    if not item:
        return None
    return from_ddb({k: v for k, v in item.items() if k not in ("PK", "SK")})


def _put(pk: str, sk: str, data: dict) -> None:
    table().put_item(Item=to_ddb({**data, "PK": pk, "SK": sk}))


def _get(pk: str, sk: str):
    return _clean(table().get_item(Key={"PK": pk, "SK": sk}).get("Item"))


def _query(pk: str, prefix: str | None = None, reverse=False, limit: int | None = None) -> list:
    expr = "PK = :pk"
    values = {":pk": pk}
    if prefix is not None:
        expr += " AND begins_with(SK, :sk)"
        values[":sk"] = prefix
    kwargs = {"KeyConditionExpression": expr, "ExpressionAttributeValues": values,
              "ScanIndexForward": not reverse}
    if limit:
        kwargs["Limit"] = limit
    items = []
    while True:
        resp = table().query(**kwargs)
        items.extend(resp.get("Items", []))
        last = resp.get("LastEvaluatedKey")
        if not last or (limit and len(items) >= limit):
            break
        kwargs["ExclusiveStartKey"] = last
    return [_clean(i) for i in (items[:limit] if limit else items)]


def _update(pk: str, sk: str, fields: dict) -> None:
    """SET the given fields. Names are aliased because status/state are DynamoDB reserved words."""
    names, values, parts = {}, {}, []
    for i, (k, v) in enumerate(fields.items()):
        names[f"#f{i}"] = k
        values[f":v{i}"] = to_ddb(v)
        parts.append(f"#f{i} = :v{i}")
    table().update_item(
        Key={"PK": pk, "SK": sk},
        UpdateExpression="SET " + ", ".join(parts),
        ExpressionAttributeNames=names,
        ExpressionAttributeValues=values,
    )


# ---- babies -------------------------------------------------------------------------

def put_babies(babies: list) -> None:
    for b in babies:
        _put(f"BABY#{b['id']}", "PROFILE", b)
        _put("ROSTER", f"BABY#{b['id']}", b)


def get_baby(baby_id: str):
    return _get(f"BABY#{baby_id}", "PROFILE")


def list_babies(asha_id: str | None = None) -> list:
    babies = _query("ROSTER", "BABY#")
    if asha_id:
        babies = [b for b in babies if b.get("asha_id") == asha_id]
    return babies


def seed_if_empty(seed_date: str, force: bool = False) -> bool:
    """Load the fictional village. Returns True if anything was written (idempotent otherwise)."""
    if not force and list_babies():
        return False
    put_babies(seed.build_babies(seed_date))
    for w in seed.WORKERS:
        if not get_worker(w["id"]):  # keep an already registered telegram_chat_id
            put_worker(w)
    return True


# ---- check-ins ----------------------------------------------------------------------

def put_checkin(baby_id: str, checkin: dict) -> dict:
    """checkin must carry 'ts' (iso string)."""
    _put(f"BABY#{baby_id}", f"CHECKIN#{checkin['ts']}", {**checkin, "baby_id": baby_id})
    return checkin


def list_checkins(baby_id: str, limit: int = 20) -> list:
    return _query(f"BABY#{baby_id}", "CHECKIN#", reverse=True, limit=limit)


def latest_checkins(baby_ids) -> dict:
    out = {}
    for bid in baby_ids:
        rows = _query(f"BABY#{bid}", "CHECKIN#", reverse=True, limit=1)
        if rows:
            out[bid] = rows[0]
    return out


# ---- nightly risk rows --------------------------------------------------------------

def put_night_rows(day: str, rows: list) -> None:
    for r in rows:
        _put(f"NIGHT#{day}", f"BABY#{r['baby_id']}", {**r, "date": day})


def get_night(day: str) -> list:
    rows = _query(f"NIGHT#{day}", "BABY#")
    rows.sort(key=lambda r: (-r.get("score", 0), r.get("age_days", 0)))
    return rows


def put_night_meta(day: str, meta: dict) -> None:
    _put(f"NIGHT#{day}", "META", {**meta, "date": day})


def get_night_meta(day: str) -> dict:
    return _get(f"NIGHT#{day}", "META") or {}


def set_night_state(day: str, baby_id: str, state: str, **extra) -> bool:
    """Update a baby's state for a night. No-op (False) if the baby has no row that night."""
    if _get(f"NIGHT#{day}", f"BABY#{baby_id}") is None:
        return False
    _update(f"NIGHT#{day}", f"BABY#{baby_id}", {"state": state, **extra})
    return True


# ---- alerts -------------------------------------------------------------------------

def create_alert(alert: dict) -> dict:
    """alert needs alert_id, baby_id, asha_id, started_at; status defaults to open."""
    alert = {"status": "open", "task_token": None, **alert}
    _put(f"ALERT#{alert['alert_id']}", "META", alert)
    _put(f"ALERTS#{alert['asha_id']}", f"{alert['started_at']}#{alert['alert_id']}",
         {"alert_id": alert["alert_id"]})
    return alert


def get_alert(alert_id: str):
    return _get(f"ALERT#{alert_id}", "META")


def update_alert(alert_id: str, **fields) -> None:
    _update(f"ALERT#{alert_id}", "META", fields)


def list_alerts(asha_id: str, limit: int = 50) -> list:
    out = []
    for ptr in _query(f"ALERTS#{asha_id}", reverse=True, limit=limit):
        a = get_alert(ptr["alert_id"])
        if a:
            out.append(a)
    return out


# ---- workers ------------------------------------------------------------------------

def get_worker(worker_id: str):
    return _get(f"WORKER#{worker_id}", "PROFILE")


def put_worker(worker: dict) -> None:
    _put(f"WORKER#{worker['id']}", "PROFILE", worker)


def set_worker_chat(worker_id: str, chat_id) -> None:
    _update(f"WORKER#{worker_id}", "PROFILE", {"telegram_chat_id": str(chat_id)})
