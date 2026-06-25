"""
Domain Event base class.
Events are immutable value objects — they describe something that happened.
They are named in past tense (UserCreated, OrderShipped).
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict


@dataclass
class DomainEvent:
    """
    Base class for all domain events.

    ``event_id`` and ``occurred_at`` are auto-populated — do not pass them in.
    Add domain-specific fields in subclasses as normal dataclass fields.

    Example::

        @dataclass
        class UserCreated(DomainEvent):
            user_id: str
            email: str

        event = UserCreated(user_id="123", email="john@example.com")
        print(event.event_id)  # auto-generated UUID
    """

    # init=False keeps these out of __init__ so subclass non-default fields don't conflict.
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()), init=False)
    occurred_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc), init=False)

    @property
    def event_name(self) -> str:
        """Human-readable name derived from class name."""
        return type(self).__name__

    def to_dict(self) -> Dict[str, Any]:
        import dataclasses
        data = dataclasses.asdict(self)
        data["event_name"] = self.event_name
        data["occurred_at"] = self.occurred_at.isoformat()
        return data
