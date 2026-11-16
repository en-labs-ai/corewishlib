"""
Generic Redis data access utilities.

Usage:
    data = await fetch_hash_data(client, "my_key")
    results = await scan_hashes(client, "SMC:*")
    keys = await scan_keys(client, "prefix:*")
"""

import asyncio
import ast

from loguru import logger
from corewishlib.resilience.backoff import backoff_delay

try:
    import redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False


async def _backoff(retries, exc):
    """Async-friendly backoff: never blocks the event loop while waiting."""
    delay = backoff_delay(retries)
    logger.error(f"Redis error, retrying in {delay}s: {exc}")
    await asyncio.sleep(delay)


async def fetch_hash_data(client, key):
    """Fetch all fields of a Redis hash."""
    return await client.hgetall(key)


async def scan_hashes(client, pattern, max_retries=float('inf'), data_field='data', parse_fn=None):
    """
    Scan Redis for matching hash keys and return their data.

    Args:
        client: Async Redis client.
        pattern: Key pattern to match.
        max_retries: Max retries on connection errors.
        data_field: Field name containing the data (None for raw hash).
        parse_fn: Optional callable to parse each hash value.
    """
    if not REDIS_AVAILABLE:
        raise ImportError("redis is not installed")

    value_list = []
    cursor = 0
    retries = 0

    while retries < max_retries:
        try:
            result = await client.scan(cursor, match=pattern, count=50)
            cursor = result[0]

            tasks = [fetch_hash_data(client, key) for key in result[1]]
            hash_data_list = await asyncio.gather(*tasks)

            if hash_data_list:
                for data in hash_data_list:
                    if data_field is not None and data_field in data:
                        value_list.append(ast.literal_eval(data[data_field]))
                    elif parse_fn is not None:
                        value_list.append(parse_fn(data))
                    else:
                        value_list.append(data)

            if cursor == 0:
                break

        except ValueError as e:
            logger.exception(f"Value error parsing data: {e}")
            break
        except (redis.ConnectionError, redis.TimeoutError) as e:
            await _backoff(retries, e)
            retries += 1
        except Exception as e:
            logger.error(f"Scan error: {e}")
            break

    return value_list if value_list else None


async def scan_keys(client, pattern, max_retries=float('inf')):
    """Scan Redis and return all matching key names."""
    if not REDIS_AVAILABLE:
        raise ImportError("redis is not installed")

    keys_list = []
    cursor = 0
    retries = 0

    while retries < max_retries:
        try:
            result = await client.scan(cursor, match=pattern, count=50)
            cursor = result[0]
            for key in result[1]:
                keys_list.append(str(key))
            if cursor == 0:
                break
        except (redis.ConnectionError, redis.TimeoutError) as e:
            await _backoff(retries, e)
            retries += 1
        except Exception as e:
            logger.error(f"Scan keys error: {e}")
            break

    return keys_list
