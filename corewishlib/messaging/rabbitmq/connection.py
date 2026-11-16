"""
RabbitMQ connection management with retry logic.

Usage:
    connection = get_rabbitmq_client(settings)
    connection, channel = initialize_rabbitmq_messaging(settings)
"""

import logging
import platform
from typing import Tuple

import pika
from loguru import logger

from corewishlib.messaging.rabbitmq.settings import RabbitMQSettings
from corewishlib.resilience.backoff import exponential_backoff


def get_rabbitmq_client(
    settings: RabbitMQSettings,
    max_retries: int = 0,
) -> pika.BlockingConnection:
    """
    Create a blocking Pika connection with retry logic.

    Args:
        settings: RabbitMQ connection parameters.
        max_retries: Max retry attempts. ``0`` means infinite retries.
    """
    effective_max = max_retries if max_retries > 0 else float("inf")
    retries = 0

    while retries < effective_max:
        try:
            credentials = pika.PlainCredentials(settings.username, settings.password)
            parameters = pika.ConnectionParameters(
                host=settings.host,
                port=settings.port,
                virtual_host=settings.virtual_host,
                credentials=credentials,
                heartbeat=settings.heartbeat,
                blocked_connection_timeout=settings.blocked_connection_timeout,
                connection_attempts=settings.connection_attempts,
                retry_delay=settings.retry_delay,
                client_properties={"connection_name": platform.node()},
            )
            connection = pika.BlockingConnection(parameters)
            logger.info("RabbitMQ connection established")
            return connection

        except pika.exceptions.AMQPConnectionError as exc:
            retries += 1
            exponential_backoff(retries, exc)

        except Exception as exc:
            retries += 1
            logger.error(f"Unexpected error in get_rabbitmq_client: {exc}")
            if retries < effective_max:
                exponential_backoff(retries, exc)  # never spin in a tight loop

    raise pika.exceptions.AMQPConnectionError("Max retries exceeded for RabbitMQ")


def initialize_rabbitmq_messaging(
    settings: RabbitMQSettings,
    max_retries: int = 0,
) -> Tuple[pika.BlockingConnection, pika.channel.Channel]:
    """
    Open a RabbitMQ connection and channel with delivery confirmation.

    Returns:
        Tuple of (connection, channel).
    """
    try:
        logging.getLogger("pika").setLevel(logging.WARNING)

        connection = get_rabbitmq_client(settings, max_retries)
        channel = connection.channel()
        channel.confirm_delivery()
        logger.info("RabbitMQ messaging initialized (delivery confirmation enabled)")
        return connection, channel

    except Exception as exc:
        logger.exception(f"Couldn't establish RabbitMQ connection: {exc}")
        raise
