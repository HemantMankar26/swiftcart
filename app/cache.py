import json
import os
from typing import Optional

import redis

REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")

_client: Optional[redis.Redis] = None


def get_redis() -> Optional[redis.Redis]:
    """
    Lazily connect to Redis. Returns None if Redis is unreachable so the API
    degrades gracefully (cache miss -> hit the DB) instead of crashing when
    Redis isn't running, e.g. in unit tests.
    """
    global _client
    if _client is None:
        try:
            _client = redis.Redis.from_url(REDIS_URL, socket_connect_timeout=0.2)
            _client.ping()
        except Exception:
            _client = False  # sentinel: "tried and failed"
    return _client or None


def cache_get(key: str):
    client = get_redis()
    if not client:
        return None
    val = client.get(key)
    return json.loads(val) if val else None


def cache_set(key: str, value, ttl_seconds: int = 60):
    client = get_redis()
    if not client:
        return
    client.set(key, json.dumps(value), ex=ttl_seconds)


def cache_invalidate(key: str):
    client = get_redis()
    if not client:
        return
    client.delete(key)
