"""
Collection / dictionary utility functions.
"""

from collections import OrderedDict
from typing import Any, Callable, Iterable, List, Optional


def split_dict(data, chunk_size):
    """
    Split a dictionary into a list of smaller OrderedDicts.

    Args:
        data: Dictionary to split.
        chunk_size: Maximum number of items per chunk.

    Returns:
        List of OrderedDicts.
    """
    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than 0")
    items = list(data.items())
    return [
        OrderedDict(items[i:i + chunk_size])
        for i in range(0, len(items), chunk_size)
    ]


def key_value_list_to_dict(kv_list, key_field="Key", value_field="Value"):
    """
    Convert a list of ``{Key: ..., Value: ...}`` dicts to a flat dict.

    Args:
        kv_list: List of dicts, each with *key_field* and *value_field*.
        key_field: Field name for the key (default ``"Key"``).
        value_field: Field name for the value (default ``"Value"``).
    """
    result = {}
    for item in kv_list:
        result[item[key_field]] = item[value_field]
    return result


def chunk_list(lst, chunk_size):
    """Split a list into chunks of *chunk_size*."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than 0")
    return [lst[i:i + chunk_size] for i in range(0, len(lst), chunk_size)]


def unique_list(items: Iterable[Any], key: Optional[Callable[[Any], Any]] = None) -> List[Any]:
    """
    Return items with duplicates removed while preserving the first-seen order.

    Args:
        items: Input iterable.
        key: Optional function used to compute the uniqueness key.
    """
    seen = set()
    result = []

    for item in items:
        marker = key(item) if key is not None else item
        if marker in seen:
            continue
        seen.add(marker)
        result.append(item)

    return result
