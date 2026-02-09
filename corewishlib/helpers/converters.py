"""
Type conversion helpers.

Provides robust string-to-type conversions that handle edge cases
like comma decimal separators and case-insensitive booleans.
"""

from loguru import logger


def str_to_float(value):
    """Convert a string to float, handling comma decimal separators."""
    if isinstance(value, float):
        return value
    if isinstance(value, int):
        return float(value)
    if isinstance(value, str):
        return float(value.replace(',', '.'))
    logger.error(f"Cannot convert {type(value)} to float: {value}")
    return None


def str_to_bool(value):
    """Convert a string to boolean (case-insensitive)."""
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        lower = value.strip().lower()
        if lower == "true":
            return True
        elif lower == "false":
            return False
    logger.error(f"Cannot convert to boolean: {value}")
    return None


def str_to_int(value, default=None):
    """Convert a string to int, with an optional default."""
    try:
        return int(value)
    except (ValueError, TypeError):
        return default


def merge_dict(dict1, dict2):
    """Merge two dictionaries. Values in *dict2* override those in *dict1*."""
    return {**dict1, **dict2}


def safe_get(data, key, default=None, cast=None):
    """
    Safely get a value from a dict with optional type casting.

    Args:
        data: Source dictionary.
        key: Key to look up.
        default: Default if key is missing.
        cast: Optional callable to cast the value (e.g. ``int``, ``float``).
    """
    try:
        value = data.get(key, default)
        if cast is not None and value is not None:
            return cast(value)
        return value
    except Exception:
        return default
