"""Caching service with Redis backend and in-memory fallback.

This module provides distributed caching via Redis with automatic
fallback to in-memory cache when Redis becomes unavailable.
"""

import json
from loguru import logger
import redis.asyncio as aioredis
from app.core.config import settings


class CacheService:
    """Manages caching with Redis and in-memory fallback.

    The service gracefully handles Redis unavailability by switching to
    in-memory caching, ensuring the application remains functional even
    when the Redis service is not available.

    Attributes:
        _fallback_cache: In-memory dictionary for fallback caching.
        _redis: Redis async client instance.
        _redis_available: Flag indicating Redis availability status.
    """

    def __init__(self, url: str):
        """Initialize cache service.

        Args:
            url: Redis connection URL (e.g., 'redis://localhost:6379/0').
        """
        self._fallback_cache: dict[str, object] = {}
        self._redis = aioredis.from_url(url, decode_responses=True)
        self._redis_available = True

    async def _fallback_get(self, key: str):
        """Retrieve value from in-memory fallback cache.

        Args:
            key: Cache key to retrieve.

        Returns:
            Cached value or None if not found.
        """
        value = self._fallback_cache.get(key)
        if value is None:
            logger.debug("Fallback cache miss for {}", key)
            return None
        logger.debug("Fallback cache hit for {}", key)
        return value

    async def get(self, key: str):
        """Retrieve value from cache (Redis or fallback).

        Args:
            key: Cache key to retrieve.

        Returns:
            Cached value, deserialized from JSON, or None if not found.
        """
        if not self._redis_available:
            return await self._fallback_get(key)

        try:
            v = await self._redis.get(key)
            if v is None:
                logger.debug("Redis miss for {}", key)
                return None
            logger.debug("Redis hit for {}", key)
            return json.loads(v)
        except Exception as e:
            logger.warning("Redis unavailable, falling back to in-memory cache: {}", e)
            self._redis_available = False
            return await self._fallback_get(key)

    async def set(self, key: str, value, ttl: int = 3600):
        """Store value in cache with optional TTL.

        Args:
            key: Cache key to store under.
            value: Value to cache (will be JSON-serialized).
            ttl: Time-to-live in seconds (default: 1 hour).
        """
        if not self._redis_available:
            self._fallback_cache[key] = value
            return

        try:
            await self._redis.set(key, json.dumps(value), ex=ttl)
        except Exception as e:
            logger.warning("Redis set failed, switching to in-memory fallback: {}", e)
            self._redis_available = False
            self._fallback_cache[key] = value

    async def delete(self, key: str):
        """Remove value from cache.

        Args:
            key: Cache key to delete.
        """
        if not self._redis_available:
            self._fallback_cache.pop(key, None)
            return

        try:
            await self._redis.delete(key)
        except Exception as e:
            logger.warning(
                "Redis delete failed, clearing from in-memory fallback: %s", e
            )
            self._redis_available = False
            self._fallback_cache.pop(key, None)


cache_service = CacheService(settings.REDIS_URL)
