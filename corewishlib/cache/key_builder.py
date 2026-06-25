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
    """

    def __init__(self, namespace: str = "cwl") -> None:
        self._ns = namespace

    def build(self, func: Callable, args: Tuple, kwargs: dict) -> str:
        sig = inspect.signature(func)
        bound = sig.bind(*args, **kwargs)
        bound.apply_defaults()

        try:
            args_str = json.dumps(dict(bound.arguments), sort_keys=True, default=str)
        except (TypeError, ValueError):
            args_str = repr(dict(bound.arguments))

        args_hash = hashlib.md5(args_str.encode()).hexdigest()[:12]
        func_id = f"{func.__module__}.{func.__qualname__}"
        return f"{self._ns}:{func_id}:{args_hash}"

    def build_custom(self, *parts: Any) -> str:
        raw = ":".join(str(p) for p in parts)
        return f"{self._ns}:{raw}"
