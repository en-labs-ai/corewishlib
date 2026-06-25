from corewishlib.cache.protocols import ICacheBackend
from corewishlib.cache.service import CacheService
from corewishlib.cache.key_builder import KeyBuilder
from corewishlib.cache.decorators import cached, invalidates
from corewishlib.cache.backends.memory import MemoryBackend
from corewishlib.cache.backends.redis import RedisBackend

__all__ = [
    "ICacheBackend",
    "CacheService",
    "KeyBuilder",
    "cached",
    "invalidates",
    "MemoryBackend",
    "RedisBackend",
]
