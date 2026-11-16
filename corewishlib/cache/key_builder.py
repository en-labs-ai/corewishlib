"""
Deterministic cache key builder.
Converts function signatures into stable, collision-resistant string keys.
"""

from __future__ import annotations

import hashlib
import inspect
import json
from typing import Any, Callable, Tuple


class KeyBuilder:
    """
    Builds cache keys from a namespace, function reference, and call arguments.

    Key format: ``<namespace>:<module>.<qualname>:<args_hash>``

    The ``self``/``cls`` argument of methods is ignored, so the same call on
    two instances (e.g. one repository per request) shares a cache entry.
    """

    def __init__(self, namespace: str = "cwl") -> None:
        self._ns = namespace

    def build(self, func: Callable, args: Tuple, kwargs: dict) -> str:
        bound = inspect.signature(func).bind(*args, **kwargs)
        bound.apply_defaults()
        arguments = dict(bound.arguments)
        first = next(iter(arguments), None)
        if first in ("self", "cls"):
            del arguments[first]

        try:
            args_str = json.dumps(arguments, sort_keys=True, default=str)
        except (TypeError, ValueError):
            args_str = repr(arguments)

        # sha256 (not md5) so key building also works on FIPS-enabled hosts.
        args_hash = hashlib.sha256(args_str.encode()).hexdigest()[:16]
        return f"{self.prefix_for(func)}:{args_hash}"

    def prefix_for(self, func: Callable) -> str:
        """Key prefix shared by every cached call of *func* (useful for invalidation)."""
        return f"{self._ns}:{func.__module__}.{func.__qualname__}"

    def build_custom(self, *parts: Any) -> str:
        raw = ":".join(str(p) for p in parts)
        return f"{self._ns}:{raw}"
