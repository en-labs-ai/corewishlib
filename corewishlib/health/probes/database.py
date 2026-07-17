"""
Database health probe — runs a lightweight SELECT 1 to verify connectivity.
"""

from __future__ import annotations

from corewishlib.health.probe import ProbeResult, ProbeStatus, TimedProbe


class DatabaseProbe(TimedProbe):
    """Checks relational database connectivity via a SQLAlchemy session."""

    name = "database"

    def __init__(self, session_factory) -> None:
        self._factory = session_factory

    async def check(self) -> ProbeResult:
        async def _inner():
            try:
                from sqlalchemy import text

                with self._factory() as session:
                    session.execute(text("SELECT 1"))
                return ProbeResult(name=self.name, status=ProbeStatus.HEALTHY)
            except Exception as exc:
                return ProbeResult(name=self.name, status=ProbeStatus.UNHEALTHY, message=str(exc))

        return await self.timed_check(_inner)
