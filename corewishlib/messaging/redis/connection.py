"""
Redis Sentinel connection management.

Usage:
    sentinel, master = await get_redis_sentinel_client(config)
    parsed = parse_sentinel_connection_string("10.0.0.1:26379,10.0.0.2:26379,serviceName=mymaster")
"""

from loguru import logger

try:
    from redis.asyncio.client import Redis
    from redis.asyncio.sentinel import Sentinel
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False


async def get_redis_sentinel_client(config):
    """
    Create a Redis Sentinel client and discover the master.

    Args:
        config: Dict with ``sentinels``, ``service_name``, ``password`` (Sentinel
            auth), ``decode_responses``, and optionally ``master_password`` when
            the Redis master itself requires AUTH.

    Returns:
        Tuple of (sentinel_client, master_redis_client).
    """
    if not REDIS_AVAILABLE:
        raise ImportError("redis is not installed. Install with: pip install corewishlib[redis]")

    try:
        sentinel_client = Sentinel(
            config['sentinels'],
            decode_responses=config.get('decode_responses', True),
            sentinel_kwargs={'password': config.get('password')},
        )
        master = await get_redis_master_client(
            sentinel_client,
            config['service_name'],
            password=config.get('master_password'),
            decode_responses=config.get('decode_responses', True),
        )
        return sentinel_client, master
    except Exception as e:
        logger.exception(f"Couldn't create Redis Sentinel client: {e}")
        raise


async def get_redis_master_client(sentinel_client, service_name, password=None, decode_responses=True):
    """Discover and connect to the Redis master via Sentinel.

    Args:
        password: AUTH password of the master (``None`` when it has no auth).
        decode_responses: Return ``str`` instead of ``bytes``.
    """
    if not REDIS_AVAILABLE:
        raise ImportError("redis is not installed")

    try:
        master_address, master_port = await sentinel_client.discover_master(service_name)
        return await Redis(
            host=master_address, port=master_port,
            password=password, decode_responses=decode_responses,
        )
    except Exception as e:
        logger.exception(f"Failed to get Redis master: {e}")
        raise


def parse_sentinel_connection_string(sentinel_string):
    """
    Parse a sentinel connection string into structured config.

    Format: ``IP:port,IP:port,serviceName=mymaster,password=secret``

    Returns:
        Dict with ``sentinels``, ``service_name``, ``allow_admin``, ``password``.
    """
    try:
        segments = sentinel_string.split(",")
        sentinels = []
        service_name = None
        allow_admin = None
        password = None

        for segment in segments:
            if ':' in segment and '=' not in segment:
                ip, port = segment.split(':')
                sentinels.append((ip.strip(), int(port.strip())))
            elif '=' in segment:
                key, value = segment.split('=', 1)
                key = key.strip()
                value = value.strip()
                if key == 'serviceName':
                    service_name = value
                elif key == 'allowAdmin':
                    allow_admin = value
                elif key == 'password':
                    password = value

        if not sentinels or not service_name:
            raise ValueError("Missing required sentinel addresses or service name")

        return {
            'sentinels': sentinels,
            'service_name': service_name,
            'allow_admin': allow_admin,
            'password': password,
        }
    except Exception as e:
        logger.exception(f"Couldn't parse sentinel connection string: {e}")
        raise
