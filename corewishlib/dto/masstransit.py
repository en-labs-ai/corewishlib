"""
MassTransit-compatible message envelope DTO.
Wraps messages in the MassTransit envelope format for .NET interop.
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import uuid


@dataclass
class MassTransitMessage:
    """
    MassTransit-compatible message envelope.
    Use this when publishing messages that need to be consumed by .NET MassTransit consumers.
    """

    message_type: List[str] = field(default_factory=list)
    message: Dict[str, Any] = field(default_factory=dict)
    message_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    conversation_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    source_address: str = ""
    destination_address: str = ""
    sent_time: str = field(default_factory=lambda: datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ"))
    headers: Dict[str, str] = field(default_factory=dict)
    host: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "messageId": self.message_id,
            "conversationId": self.conversation_id,
            "sourceAddress": self.source_address,
            "destinationAddress": self.destination_address,
            "messageType": self.message_type,
            "message": self.message,
            "sentTime": self.sent_time,
            "headers": self.headers,
            "host": self.host,
        }

    @classmethod
    def create(cls, message: Dict[str, Any], message_types: List[str],
               source: str = "", destination: str = "") -> "MassTransitMessage":
        """
        Create a MassTransit envelope.

        Args:
            message: The actual message payload.
            message_types: List of URN message types (e.g. ["urn:message:MyNamespace:MyEvent"]).
            source: Source address.
            destination: Destination address.
        """
        return cls(
            message=message,
            message_type=message_types,
            source_address=source,
            destination_address=destination,
        )
