"""
RabbitMQ health probe — verifies the broker connection is open.
"""

from __future__ import annotations

from corewishlib.health.probe import ProbeResult, ProbeStatus, TimedProbe


class RabbitMQProbe(TimedProbe):
    """Checks a Pika connection is open and not closed."""

    name = "rabbitmq"

    def __init__(self, connection_factory) -> None:
        self._factory = connection_factory

    async def check(self) -> ProbeResult:
        async def _inner():
            try:
                conn = self._factory()
                if conn and conn.is_open:
                    return ProbeResult(name=self.name, status=ProbeStatus.HEALTHY)
                return ProbeResult(name=self.name, status=ProbeStatus.UNHEALTHY, message="Connection is not open")
            except Exception as exc:
                return ProbeResult(name=self.name, status=ProbeStatus.UNHEALTHY, message=str(exc))

        return await self.timed_check(_inner)
