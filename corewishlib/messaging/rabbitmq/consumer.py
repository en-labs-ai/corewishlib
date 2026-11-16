"""
Abstract RabbitMQ consumer with automatic reconnection.

Usage:
    class OrderConsumer(ConsumerBase):
        def on_message(self, channel, method, properties, body):
            data = json.loads(body)
            channel.basic_ack(delivery_tag=method.delivery_tag)

    consumer = OrderConsumer(queue_name="orders", exchange_name="order_exchange", settings=settings)
    consumer.connect()
    consumer.start_listening_messages()   # blocks; reconnects on connection loss
"""

from abc import ABC, abstractmethod
from typing import Optional

import pika
from loguru import logger

from corewishlib.messaging.rabbitmq.connection import initialize_rabbitmq_messaging
from corewishlib.messaging.rabbitmq.settings import RabbitMQSettings
from corewishlib.resilience.backoff import exponential_backoff


class ConsumerBase(ABC):
    """
    Abstract base class for RabbitMQ consumers.

    Provides exchange/queue declaration, QoS prefetch, manual acks,
    and automatic reconnection on connection failures.

    Args:
        queue_name: Queue to consume from (declared if missing).
        exchange_name: Exchange the queue is bound to (declared if missing).
        settings: Connection settings.
        exchange_type: ``fanout`` (default), ``direct``, ``topic`` or ``headers``.
        prefetch_count: Max unacknowledged messages delivered at once.
        queue_suffix: Optional suffix appended as ``<queue_name>-<suffix>``.
        durable: Declare exchange and queue as durable.
        routing_key: Binding key (needed for ``direct``/``topic`` exchanges).
        max_reconnect_attempts: Consecutive failed reconnects before giving up
            (``None`` = keep trying forever).
    """

    RECONNECT_EXCEPTIONS = (
        pika.exceptions.StreamLostError,
        pika.exceptions.ChannelClosedByBroker,
        pika.exceptions.ConnectionClosed,
        pika.exceptions.AMQPHeartbeatTimeout,
        pika.exceptions.ChannelWrongStateError,
        pika.exceptions.ConnectionClosedByBroker,
    )

    def __init__(
        self,
        queue_name: str,
        exchange_name: str,
        settings: Optional[RabbitMQSettings] = None,
        exchange_type: str = "fanout",
        prefetch_count: int = 1,
        queue_suffix: Optional[str] = None,
        durable: bool = True,
        routing_key: str = "",
        max_reconnect_attempts: Optional[int] = None,
    ):
        self.queue_name = queue_name
        self.exchange_name = exchange_name
        self.settings = settings or RabbitMQSettings()
        self.exchange_type = exchange_type
        self.prefetch_count = prefetch_count
        self.queue_suffix = queue_suffix
        self.durable = durable
        self.routing_key = routing_key
        self.max_reconnect_attempts = max_reconnect_attempts

        self.connection: Optional[pika.BlockingConnection] = None
        self.channel: Optional[pika.channel.Channel] = None
        self._stopping = False

    def connect(self, settings: Optional[RabbitMQSettings] = None) -> None:
        if settings:
            self.settings = settings
        try:
            self.connection, self.channel = initialize_rabbitmq_messaging(self.settings)
            logger.info("Consumer connected to RabbitMQ")
        except Exception as exc:
            logger.exception(f"Error connecting consumer: {exc}")
            raise

    def _reconnect(self) -> None:
        try:
            if self.connection and self.connection.is_open:
                self.connection.close()
        except Exception:
            pass
        self.connection, self.channel = initialize_rabbitmq_messaging(self.settings)

    def start_listening_messages(self) -> None:
        """Consume until ``stop()`` is called, reconnecting whenever the connection drops."""
        self._stopping = False
        failed_reconnects = 0
        while not self._stopping:
            try:
                self._start_consumer()
                return  # start_consuming() returned normally -> stop() was called
            except self.RECONNECT_EXCEPTIONS as exc:
                if self._stopping:
                    return
                logger.error(f"Connection issue, reconnecting: {exc}")
                try:
                    self._reconnect()
                    failed_reconnects = 0
                except Exception as reconnect_exc:
                    failed_reconnects += 1
                    if self.max_reconnect_attempts is not None and failed_reconnects >= self.max_reconnect_attempts:
                        raise
                    exponential_backoff(failed_reconnects, reconnect_exc)

    def _start_consumer(self) -> None:
        self.channel.exchange_declare(
            exchange=self.exchange_name,
            exchange_type=self.exchange_type,
            durable=self.durable,
        )
        resolved_queue = self._resolve_queue_name()
        self.channel.queue_declare(queue=resolved_queue, exclusive=False, auto_delete=False, durable=self.durable)
        self.channel.queue_bind(queue=resolved_queue, exchange=self.exchange_name, routing_key=self.routing_key)
        self.channel.basic_qos(prefetch_count=self.prefetch_count)
        self.channel.basic_consume(queue=resolved_queue, on_message_callback=self.on_message, auto_ack=False)

        logger.info(f"Awaiting messages on {resolved_queue}")
        self.channel.start_consuming()

    def _resolve_queue_name(self) -> str:
        if self.queue_suffix:
            return f"{self.queue_name}-{self.queue_suffix}"
        return self.queue_name

    @abstractmethod
    def on_message(self, channel, method, properties, body):
        """Handle an incoming message. Must call basic_ack/basic_nack."""
        ...

    def stop(self) -> None:
        """Stop consuming and close the connection.

        Call from the consumer's own thread (e.g. inside ``on_message`` or a
        signal handler in the main thread). From another thread use
        ``consumer.connection.add_callback_threadsafe(consumer.stop)`` — pika's
        blocking connection is not thread-safe.
        """
        self._stopping = True
        try:
            if self.channel and self.channel.is_open:
                self.channel.stop_consuming()
            if self.connection and self.connection.is_open:
                self.connection.close()
            logger.info("Consumer stopped")
        except Exception as exc:
            logger.warning(f"Error stopping consumer: {exc}")
