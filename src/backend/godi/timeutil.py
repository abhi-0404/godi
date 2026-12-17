"""Clock helpers. The village runs on Indian Standard Time, so "tonight" is an IST date."""

from datetime import date, datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))


def now() -> datetime:
    return datetime.now(IST)


def today() -> date:
    return now().date()


def now_iso() -> str:
    return now().isoformat(timespec="milliseconds")
