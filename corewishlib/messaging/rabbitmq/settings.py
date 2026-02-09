"""
RabbitMQ connection settings DTO.

Usage:
    settings = RabbitMQSettings(host="rabbitmq.prod", port=5672)
    settings = RabbitMQSettings.from_dict(app_settings["rabbitmq_settings"])
"""

from dataclasses import dataclass, field
from typing import Any, Dict


@dataclass
class RabbitMQSettings:
    """Connection parameters for RabbitMQ."""

    username: str = field(default="guest")
    password: str = field(default="guest")
    host: str = field(default="localhost")
    port: int = field(default=5672)
    virtual_host: str = field(default="/")
    heartbeat: int = field(default=300)
    blocked_connection_timeout: int = field(default=300)
    connection_attempts: int = field(default=3)
    retry_delay: int = field(default=5)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RabbitMQSettings":
        """Create settings from a dictionary. Supports both snake_case and camelCase."""
        return cls(
            username=data.get("username", data.get("userName", "guest")),
            password=data.get("password", "guest"),
            host=data.get("host", "localhost"),
            port=int(data.get("port", 5672)),
            virtual_host=data.get("virtual_host", data.get("virtualHost", "/")),
            heartbeat=int(data.get("heartbeat", 300)),
            blocked_connection_timeout=int(
                data.get("blocked_connection_timeout",
                         data.get("blockedConnectionTimeout", 300))
            ),
            connection_attempts=int(
                data.get("connection_attempts",
                         data.get("connectionAttempts", 3))
            ),
            retry_delay=int(data.get("retry_delay", data.get("retryDelay", 5))),
        )
