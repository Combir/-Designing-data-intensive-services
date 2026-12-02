import json
import os
from collections.abc import Awaitable, Callable
from typing import Any, TypeVar

import redis.asyncio as aioredis

T = TypeVar("T")

REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")
DEFAULT_TTL = int(os.getenv("CACHE_TTL", "60"))

_redis_client: aioredis.Redis | None = None


def get_redis() -> aioredis.Redis:
    global _redis_client
    if _redis_client is None:
        _redis_client = aioredis.from_url(REDIS_URL, decode_responses=True)
    return _redis_client


async def cached(
    key: str,
    fetch_fn: Callable[[], Awaitable[T]],
    ttl: int = DEFAULT_TTL,
) -> T:
    client = get_redis()
    raw = await client.get(key)
    if raw is not None:
        return json.loads(raw)

    data = await fetch_fn()
    await client.set(key, json.dumps(data, default=str), ex=ttl)
    return data


async def invalidate(*keys: str) -> int:
    if not keys:
        return 0
    client = get_redis()
    return await client.delete(*keys)


async def invalidate_pattern(pattern: str) -> int:
    client = get_redis()
    keys: list[str] = []
    async for k in client.scan_iter(match=pattern):
        keys.append(k)
    if not keys:
        return 0
    return await client.delete(*keys)