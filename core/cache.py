"""
core/cache.py
─────────────
Async cache layer for the MCP Commerce Engine.

Priority:
    1. Redis (redis.asyncio) when CACHE_ENABLED=true and Redis is reachable.
    2. In-memory dict fallback when Redis is unavailable or CACHE_ENABLED=false.

Environment variables:
    CACHE_ENABLED   – "true" / "false"  (default: false)
    REDIS_URL       – Redis connection URL (default: redis://localhost:6379)
    CACHE_TTL       – TTL in seconds     (default: 300 → 5 minutes)

Usage (inside an async FastAPI endpoint):
    from core.cache import get_cache, CacheBackend
    cache: CacheBackend = await get_cache()

    hit = await cache.get(key)
    if hit is None:
        result = expensive_call()
        await cache.set(key, result)
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import time
from typing import Any

logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────────────────────
# Configuration (read once at import time)
# ──────────────────────────────────────────────────────────────

CACHE_ENABLED: bool = os.getenv("CACHE_ENABLED", "false").strip().lower() == "true"
REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379")
CACHE_TTL: int = int(os.getenv("CACHE_TTL", "300"))  # seconds


# ──────────────────────────────────────────────────────────────
# In-memory fallback backend
# ──────────────────────────────────────────────────────────────

class _MemoryEntry:
    __slots__ = ("value", "expires_at")

    def __init__(self, value: Any, ttl: int) -> None:
        self.value = value
        self.expires_at = time.monotonic() + ttl


class MemoryCacheBackend:
    """
    Simple in-process dict cache with TTL expiry.
    Thread-safe enough for asyncio single-thread use.
    """

    def __init__(self) -> None:
        self._store: dict[str, _MemoryEntry] = {}

    async def get(self, key: str) -> Any | None:
        entry = self._store.get(key)
        if entry is None:
            return None
        if time.monotonic() > entry.expires_at:
            del self._store[key]
            return None
        return entry.value

    async def set(self, key: str, value: Any, ttl: int = CACHE_TTL) -> None:
        self._store[key] = _MemoryEntry(value, ttl)

    async def delete(self, key: str) -> None:
        self._store.pop(key, None)

    async def clear(self) -> None:
        self._store.clear()

    async def close(self) -> None:  # no-op; matches Redis interface
        pass

    @property
    def backend_name(self) -> str:
        return "in-memory"


# ──────────────────────────────────────────────────────────────
# Redis backend
# ──────────────────────────────────────────────────────────────

class RedisCacheBackend:
    """
    Async Redis cache backend wrapping redis.asyncio.

    Values are JSON-serialised so any JSON-compatible Python object
    (dict, list, str, int, …) can be stored and retrieved intact.
    """

    def __init__(self, client: Any) -> None:
        self._client = client

    async def get(self, key: str) -> Any | None:
        try:
            raw = await self._client.get(key)
            if raw is None:
                return None
            return json.loads(raw)
        except Exception as exc:
            logger.warning("Redis GET failed for key=%r: %s", key, exc)
            return None

    async def set(self, key: str, value: Any, ttl: int = CACHE_TTL) -> None:
        try:
            await self._client.setex(key, ttl, json.dumps(value, default=str))
        except Exception as exc:
            logger.warning("Redis SET failed for key=%r: %s", key, exc)

    async def delete(self, key: str) -> None:
        try:
            await self._client.delete(key)
        except Exception as exc:
            logger.warning("Redis DELETE failed for key=%r: %s", key, exc)

    async def clear(self) -> None:
        try:
            await self._client.flushdb(asynchronous=True)
        except Exception as exc:
            logger.warning("Redis FLUSHDB failed: %s", exc)

    async def close(self) -> None:
        try:
            await self._client.aclose()
        except Exception:
            pass

    @property
    def backend_name(self) -> str:
        return "redis"


# Union type hint for callers
CacheBackend = MemoryCacheBackend | RedisCacheBackend

# ──────────────────────────────────────────────────────────────
# Singleton management
# ──────────────────────────────────────────────────────────────

_cache_instance: CacheBackend | None = None
_cache_lock = asyncio.Lock()


async def get_cache() -> CacheBackend:
    """
    Return the shared cache singleton.

    On first call:
      - If CACHE_ENABLED=true, attempt to connect to Redis.
      - On any Redis error, fall back to in-memory cache and log a warning.
      - If CACHE_ENABLED=false, always use in-memory cache.

    Subsequent calls return the already-initialised singleton.
    """
    global _cache_instance

    if _cache_instance is not None:
        return _cache_instance

    async with _cache_lock:
        # Double-checked locking pattern
        if _cache_instance is not None:
            return _cache_instance

        if not CACHE_ENABLED:
            logger.info("Cache disabled (CACHE_ENABLED=false). Using in-memory fallback.")
            _cache_instance = MemoryCacheBackend()
            return _cache_instance

        # Attempt Redis connection
        try:
            import redis.asyncio as aioredis  # lazy import — optional dependency

            client = aioredis.from_url(
                REDIS_URL,
                encoding="utf-8",
                decode_responses=True,
                socket_connect_timeout=2,
                socket_timeout=2,
            )
            # Ping to verify connectivity
            await client.ping()
            _cache_instance = RedisCacheBackend(client)
            logger.info("Cache initialised: Redis at %s (TTL=%ds)", REDIS_URL, CACHE_TTL)

        except ImportError:
            logger.warning(
                "redis.asyncio not installed. Falling back to in-memory cache. "
                "Install it with: pip install redis[asyncio]"
            )
            _cache_instance = MemoryCacheBackend()

        except Exception as exc:
            logger.warning(
                "Redis unavailable (%s). Falling back to in-memory cache.", exc
            )
            _cache_instance = MemoryCacheBackend()

        return _cache_instance


async def close_cache() -> None:
    """Gracefully close the cache connection (call from FastAPI shutdown event)."""
    global _cache_instance
    if _cache_instance is not None:
        await _cache_instance.close()
        _cache_instance = None


# ──────────────────────────────────────────────────────────────
# Helper: build a canonical cache key from a search request
# ──────────────────────────────────────────────────────────────

def make_search_cache_key(
    query: str,
    result_mode: str = "top_5_overall",
    item_condition: str = "any",
    min_price: float | None = None,
    max_price: float | None = None,
) -> str:
    """
    Produce a deterministic, namespaced cache key for a search request.

    Format: mcp:search:<normalised_query>:<result_mode>:<item_condition>:<min>:<max>
    """
    normalised = query.strip().lower()
    return f"mcp:search:{normalised}:{result_mode}:{item_condition}:{min_price}:{max_price}"
