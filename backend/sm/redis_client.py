"""Redis client wiring. Used for rate-limit / cache stubs in v1."""

from __future__ import annotations

import logging
from typing import Any

import redis

from sm.settings import get_settings

logger = logging.getLogger(__name__)

_client: redis.Redis | None = None


def get_redis() -> redis.Redis | None:
    """Return a shared Redis client, or None if Redis is unreachable."""
    global _client
    if _client is not None:
        return _client
    settings = get_settings()
    try:
        client = redis.Redis.from_url(settings.redis_url, decode_responses=True)
        client.ping()
        _client = client
        return _client
    except redis.RedisError as exc:
        logger.warning("Redis unavailable (%s); continuing without cache/rate-limit", exc)
        return None


def redis_ping() -> bool:
    client = get_redis()
    if client is None:
        return False
    try:
        return bool(client.ping())
    except redis.RedisError:
        return False


def cache_get(key: str) -> Any | None:
    client = get_redis()
    if client is None:
        return None
    try:
        return client.get(key)
    except redis.RedisError:
        return None


def cache_set(key: str, value: str, ttl_seconds: int = 60) -> None:
    client = get_redis()
    if client is None:
        return
    try:
        client.setex(key, ttl_seconds, value)
    except redis.RedisError:
        return


def reset_redis_client() -> None:
    global _client
    _client = None
