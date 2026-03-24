import json
import time
from typing import Any, Optional

from backend.core.config import settings


class FakeRedis:
    """A lightweight async cache used when Redis is unavailable."""

    def __init__(self) -> None:
        self._store: dict[str, tuple[Any, Optional[float]]] = {}

    def _expired(self, key: str) -> bool:
        value = self._store.get(key)
        if value is None:
            return True
        _, expires_at = value
        if expires_at is None or expires_at > time.time():
            return False
        self._store.pop(key, None)
        return True

    async def get(self, key: str) -> Optional[Any]:
        if self._expired(key):
            return None
        value, _ = self._store[key]
        return value

    async def setex(self, key: str, ttl_seconds: int, value: Any) -> None:
        self._store[key] = (value, time.time() + max(int(ttl_seconds), 1))

    async def set(self, key: str, value: Any) -> None:
        self._store[key] = (value, None)

    async def delete(self, *keys: str) -> int:
        count = 0
        for key in keys:
            if key in self._store:
                self._store.pop(key, None)
                count += 1
        return count

    async def close(self) -> None:
        self._store.clear()


redis_client: Optional[Any] = None


async def init_redis() -> Any:
    global redis_client
    if redis_client is not None:
        return redis_client

    try:
        from redis import asyncio as aioredis

        client = aioredis.from_url(settings.redis_url, decode_responses=True)
        await client.ping()
        redis_client = client
    except Exception as exc:
        print(f"Warning: failed to connect to Redis ({exc}), using in-memory cache instead.")
        redis_client = FakeRedis()
    return redis_client


def get_redis() -> Any:
    if redis_client is None:
        raise RuntimeError("Redis has not been initialized. Call init_redis first.")
    return redis_client


async def close_redis() -> None:
    global redis_client
    if redis_client is not None:
        await redis_client.close()
        redis_client = None


async def cache_get_json(key: str) -> Any:
    value = await get_redis().get(key)
    if value in (None, ""):
        return None
    if isinstance(value, (dict, list)):
        return value
    if isinstance(value, (int, float, bool)):
        return value
    try:
        return json.loads(value)
    except (TypeError, json.JSONDecodeError):
        return value


async def cache_set_json(key: str, value: Any, ttl_seconds: Optional[int] = None) -> None:
    ttl = int(ttl_seconds or settings.cache_ttl_seconds)
    serialized = json.dumps(value, ensure_ascii=False)
    client = get_redis()
    if ttl > 0:
        await client.setex(key, ttl, serialized)
    else:
        await client.set(key, serialized)


async def cache_delete(*keys: str) -> int:
    valid_keys = [key for key in keys if key]
    if not valid_keys:
        return 0
    return int(await get_redis().delete(*valid_keys))
