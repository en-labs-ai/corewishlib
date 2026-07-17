"""
Common datetime helper functions.
"""

from datetime import datetime, timezone


def utc_now() -> datetime:
    """Return the current UTC datetime (timezone-aware)."""
    return datetime.now(timezone.utc)


def utc_now_naive() -> datetime:
    """Return the current UTC datetime without tzinfo.

    Use this for values stored in databases whose DateTime columns are not
    timezone-aware, so stored values and comparisons stay consistent.
    """
    return datetime.now(timezone.utc).replace(tzinfo=None)


def utc_now_iso() -> str:
    """Return the current UTC datetime as an ISO 8601 string."""
    return datetime.now(timezone.utc).isoformat()


def utc_timestamp() -> float:
    """Return the current UTC time as a Unix timestamp (float seconds)."""
    return datetime.now(timezone.utc).timestamp()
