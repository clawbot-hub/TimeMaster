"""
Test data factories — helpers for creating model instances in tests.
These will be expanded as models are added in subsequent phases.
"""
from datetime import date, datetime, timedelta, timezone


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


def future_date(days: int) -> str:
    return (date.today() + timedelta(days=days)).isoformat()


def future_dt(hours: int) -> str:
    return (datetime.now(timezone.utc) + timedelta(hours=hours)).isoformat()
