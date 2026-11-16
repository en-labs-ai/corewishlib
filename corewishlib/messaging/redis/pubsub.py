"""
Redis Pub/Sub manager with auto-reconnection.

Usage:
    manager = RedisPubSubManager(redis_client=client, channels=["events:*"], handler=handle, use_patterns=True)
    task = asyncio.create_task(manager.run())
    ...
    manager.stop()      # graceful shutdown
    await task
"""

import asyncio
import time

from loguru import logger

try:
    import redis.asyncio  # noqa: F401  (availability probe only)
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False


class RedisPubSubManager:
    """Manages Redis Pub/Sub subscriptions with resilience.

    Args:
        redis_client: ``redis.asyncio.Redis`` client.
        channels: Channel names (or patterns when ``use_patterns=True``).
        handler: ``async def handler(message)`` called for every message.
            Handler errors are logged and never stop the subscription.
        use_patterns: Subscribe with PSUBSCRIBE instead of SUBSCRIBE.
        project_name: Label used in log lines.
        reconnect_fn: Optional ``async def () -> client`` used to obtain a fresh
            client after a connection failure (e.g. Sentinel failover).
        max_retries: Consecutive failed connection attempts before giving up.
        health_check_interval: Seconds between PINGs while the channel is idle.
        message_timeout: Deprecated, kept for compatibility (the periodic PING
            already detects a dead connection).
    """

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
        self._stopping = False

    def stop(self) -> None:
        """Ask ``run()`` to return after the current poll (within about a second)."""
        self._stopping = True

    async def _reader(self, pubsub):
        last_health_check = time.monotonic()

        while not self._stopping:
            # timeout=1.0 makes Redis wait for a message instead of returning
            # immediately, so an idle channel does not spin the event loop.
            message = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)

            if message is not None:
                try:
                    await self.handler(message)
                except Exception as e:
                    logger.exception(f"Handler error in {self.project_name}: {e}")
                continue

            now = time.monotonic()
            if now - last_health_check >= self.health_check_interval:
                last_health_check = now
                await self.redis_client.ping()  # raises on a dead connection -> reconnect

    async def run(self):
        """Start the subscription loop. Runs until ``stop()``, reconnecting on failure."""
        if not REDIS_AVAILABLE:
            raise ImportError("redis is not installed. Install with: pip install corewishlib[redis]")

        self._stopping = False
        retry_count = 0
        base_delay = 1

        while not self._stopping:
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

            except asyncio.CancelledError:
                raise
            except Exception as exc:
                retry_count += 1
                if retry_count >= self.max_retries:
                    logger.error(f"Redis subscription for {self.project_name} failed {retry_count} times — giving up")
                    raise
                delay = base_delay * (2 ** min(retry_count - 1, 5))
                logger.error(
                    f"Redis connection lost for {self.project_name} ({exc}). "
                    f"Retry {retry_count}/{self.max_retries} in {delay}s..."
                )
                await asyncio.sleep(delay)
                if self.reconnect_fn:
                    try:
                        self.redis_client = await self.reconnect_fn()
                    except Exception as re_err:
                        logger.exception(f"Reconnect failed: {re_err}")

        logger.info(f"Redis subscription for {self.project_name} stopped")
