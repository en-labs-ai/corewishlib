"""
Helpers for organizing synchronous database seed routines.
"""

from typing import Callable, Dict, Iterable, Optional


class SeederRegistry:
    """Register and run named seed functions against a database session."""

    def __init__(self):
        self._seeders: Dict[str, Callable] = {}

    def register(self, name: str, seeder: Callable) -> None:
        self._seeders[name] = seeder

    def run(
        self,
        session,
        names: Optional[Iterable[str]] = None,
        **kwargs,
    ) -> None:
        seeder_names = list(names) if names is not None else list(self._seeders.keys())
        for name in seeder_names:
            if name not in self._seeders:
                raise KeyError(f"Seeder not found: {name}")
            self._seeders[name](session, **kwargs)
