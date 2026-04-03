"""
Type conversion helpers.

Provides tolerant string-to-type conversions for common service inputs.
"""

from typing import Any, Optional

from loguru import logger


_TRUE_VALUES = {"true", "1", "yes", "y", "on"}
_FALSE_VALUES = {"false", "0", "no", "n", "off"}


def str_to_float(value: Any, default: Optional[float] = None) -> Optional[float]:
    """
    Convert a value to float.

    Supports:
    - regular numeric types
    - strings with spaces
    - comma decimal separators
    - common thousands separators
    """
    if isinstance(value, float):
        return value
    if isinstance(value, int):
        return float(value)
    if isinstance(value, str):
        normalized = value.strip().replace(" ", "")
        if not normalized:
            return default

        # Normalize common decimal/thousands separator formats.
        if "," in normalized and "." in normalized:
            if normalized.rfind(",") > normalized.rfind("."):
                normalized = normalized.replace(".", "").replace(",", ".")
            else:
                normalized = normalized.replace(",", "")
        elif "," in normalized:
            normalized = normalized.replace(",", ".")

        try:
            return float(normalized)
        except ValueError:
            logger.error(f"Cannot convert string to float: {value}")
            return default

    logger.error(f"Cannot convert {type(value)} to float: {value}")
    return default


def str_to_bool(value: Any, default: Optional[bool] = None) -> Optional[bool]:
    """Convert a value to bool using common truthy and falsy strings."""
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)) and value in (0, 1):
        return bool(value)
    if isinstance(value, str):
        lower = value.strip().lower()
        if lower in _TRUE_VALUES:
            return True
        if lower in _FALSE_VALUES:
            return False
    logger.error(f"Cannot convert to boolean: {value}")
    return default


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
