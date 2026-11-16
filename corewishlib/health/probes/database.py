"""
Database health probe — runs a lightweight SELECT 1 to verify connectivity.
"""

from __future__ import annotations

import asyncio

from corewishlib.health.probe import ProbeResult, ProbeStatus, TimedProbe


class DatabaseProbe(TimedProbe):
    """Checks relational database connectivity via a SQLAlchemy session.

    Accepts a sync ``sessionmaker`` or an ``async_sessionmaker``. A sync
    session is queried in a worker thread, so a slow database never blocks
    the event loop.
    """

    name = "database"

    def __init__(self, session_factory, probe_name: str = "database") -> None:
        self._factory = session_factory
        self.name = probe_name

    def _ping_sync(self) -> None:
        from sqlalchemy import text

        with self._factory() as session:
            session.execute(text("SELECT 1"))

    async def _ping_async(self, session) -> None:
        from sqlalchemy import text

        async with session:
            await session.execute(text("SELECT 1"))

    async def check(self) -> ProbeResult:
        async def _inner():
            try:
                session = self._factory()
                if hasattr(session, "__aenter__"):  # AsyncSession
                    await self._ping_async(session)
                else:
                    close = getattr(session, "close", None)
                    if callable(close):
                        close()  # only used to detect the session flavour
                    await asyncio.to_thread(self._ping_sync)
                return ProbeResult(name=self.name, status=ProbeStatus.HEALTHY)
            except Exception as exc:
                return ProbeResult(name=self.name, status=ProbeStatus.UNHEALTHY, message=str(exc))

        return await self.timed_check(_inner)
