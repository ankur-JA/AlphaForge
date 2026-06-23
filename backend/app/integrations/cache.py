import json
from typing import Any

from redis.asyncio import Redis


class Cache:
    def __init__(self, url: str):
        self.redis = Redis.from_url(url, decode_responses=True)

    async def get_json(self, key: str) -> Any | None:
        value = await self.redis.get(key)
        return json.loads(value) if value else None

    async def set_json(self, key: str, value: Any, ttl_seconds: int = 300) -> None:
        await self.redis.set(key, json.dumps(value, default=str), ex=ttl_seconds)

    async def close(self) -> None:
        await self.redis.aclose()
