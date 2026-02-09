"""
Redis Pub/Sub manager with auto-reconnection.

Usage:
    manager = RedisPubSubManager(redis_client=client, channels=["events:*"], handler=handle, use_patterns=True)
    await manager.run()
"""

import asyncio
import time
from typing import Optional, Callable, List

from loguru import logger

try:
    import redis.asyncio as redis_async
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False


class RedisPubSubManager:
    """Manages Redis Pub/Sub subscriptions with resilience."""

    def __init__(
        self, redis_client, channels, handler,
        use_patterns=False, project_name="default",
        reconnect_fn=None, max_retries=5,
        health_check_interval=60, message_timeout=300,
    ):
        self.redis_client = redis_client
        self.channels = channels
        self.handler = handler
        self.use_patterns = use_patterns
        self.project_name = project_name
        self.reconnect_fn = reconnect_fn
        self.max_retries = max_retries
        self.health_check_interval = health_check_interval
        self.message_timeout = message_timeout

    async def _reader(self, pubsub):
        last_message_time = time.time()
        last_health_check = time.time()

        while True:
            try:
                message = await asyncio.wait_for(
                    pubsub.get_message(ignore_subscribe_messages=True), timeout=10.0,
                )
                current_time = time.time()

                if message is not None:
                    last_message_time = current_time
                    try:
                        await self.handler(message)
                    except Exception as e:
                        logger.exception(f"Handler error in {self.project_name}: {e}")
                else:
                    if current_time - last_health_check >= self.health_check_interval:
                        last_health_check = current_time
                        await self.redis_client.ping()

                    if current_time - last_message_time > self.message_timeout:
                        await self.redis_client.ping()
                        last_message_time = current_time

            except asyncio.TimeoutError:
                continue
            except Exception:
                raise
            finally:
                await asyncio.sleep(0.01)

    async def run(self):
        """Start the subscription loop. Blocks indefinitely, reconnecting on failure."""
        if not REDIS_AVAILABLE:
            raise ImportError("redis is not installed")

        retry_count = 0
        base_delay = 1

        while retry_count < self.max_retries:
            try:
                await self.redis_client.ping()

                async with self.redis_client.pubsub() as pubsub:
                    if self.use_patterns:
                        await pubsub.psubscribe(*self.channels)
                    else:
                        await pubsub.subscribe(*self.channels)

                    logger.info(f"Subscribed for {self.project_name}: {','.join(self.channels)}")
                    retry_count = 0
                    await self._reader(pubsub)

            except Exception as e:
                retry_count += 1
                delay = base_delay * (2 ** min(retry_count - 1, 5))
                logger.error(f"Redis connection lost for {self.project_name}. Retry {retry_count}/{self.max_retries} in {delay}s...")

                if retry_count < self.max_retries:
                    await asyncio.sleep(delay)
                    if self.reconnect_fn:
                        try:
                            self.redis_client = await self.reconnect_fn()
                        except Exception as re_err:
                            logger.exception(f"Reconnect failed: {re_err}")
                else:
                    raise
