"""
RabbitMQ message publisher with MassTransit compatibility.

Usage:
    publisher = RabbitMQPublisher(settings)
    publisher.publish("my_exchange", {"key": "value"})
    publisher.publish_mass_transit("my_exchange", {"orderId": "123"})
"""

import json
from typing import Any, Dict, Optional

import pika
from loguru import logger

from corewishlib.messaging.rabbitmq.connection import initialize_rabbitmq_messaging
from corewishlib.messaging.rabbitmq.settings import RabbitMQSettings


class RabbitMQPublisher:
    """Reusable RabbitMQ publisher with connection management."""

    def __init__(self, settings: RabbitMQSettings):
        self.settings = settings
        self.connection: Optional[pika.BlockingConnection] = None
        self.channel: Optional[pika.channel.Channel] = None
        self._connect()

    def _connect(self) -> None:
        try:
            self.connection, self.channel = initialize_rabbitmq_messaging(self.settings)
        except Exception as exc:
            logger.exception(f"Publisher failed to connect: {exc}")
            raise

    def _ensure_connection(self) -> None:
        if (
            self.connection is None or not self.connection.is_open
            or self.channel is None or not self.channel.is_open
        ):
            logger.warning("Publisher connection lost, reconnecting...")
            self._connect()

    def publish(
        self, exchange: str, message: Any,
        routing_key: str = "", persistent: bool = False,
        content_type: str = "application/json",
    ) -> bool:
        """Publish a message to an exchange.

        Returns False when the broker did not confirm the message (e.g. no
        queue is bound — the message would be dropped). A connection lost
        mid-publish is retried once on a fresh connection.
        """
        try:
            self._ensure_connection()
            body = message if isinstance(message, str) else json.dumps(message)
            delivery_mode = (
                pika.spec.PERSISTENT_DELIVERY_MODE if persistent
                else pika.spec.TRANSIENT_DELIVERY_MODE
            )
            properties = pika.BasicProperties(delivery_mode=delivery_mode, content_type=content_type)
            try:
                self.channel.basic_publish(
                    exchange=exchange, routing_key=routing_key, body=body,
                    properties=properties, mandatory=True,
                )
            except (pika.exceptions.AMQPConnectionError, pika.exceptions.ChannelWrongStateError,
                    pika.exceptions.ChannelClosedByBroker) as exc:
                # is_open can lag behind a dropped TCP connection: reconnect and retry once.
                logger.warning(f"Publish failed ({exc}); reconnecting and retrying once")
                self._connect()
                self.channel.basic_publish(
                    exchange=exchange, routing_key=routing_key, body=body,
                    properties=properties, mandatory=True,
                )
            logger.debug(f"Published message to exchange '{exchange}'")
            return True
        except Exception as exc:
            logger.exception(f"Failed to publish message: {exc}")
            return False

    def publish_mass_transit(
        self, exchange: str, message: Dict[str, Any],
        routing_key: str = "", persistent: bool = False,
    ) -> bool:
        """Publish a MassTransit-compatible message envelope."""
        envelope = {
            "messageType": [f"urn:message:{exchange}"],
            "message": message,
        }
        return self.publish(exchange=exchange, message=envelope, routing_key=routing_key, persistent=persistent)

    def close(self) -> None:
        try:
            if self.channel and self.channel.is_open:
                self.channel.close()
            if self.connection and self.connection.is_open:
                self.connection.close()
            logger.info("Publisher connection closed")
        except Exception as exc:
            logger.warning(f"Error closing publisher: {exc}")
