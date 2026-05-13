import json
from typing import Any

import redis.asyncio as redis

from src.config import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)


class CacheService:
    def __init__(self) -> None:
        self._client: redis.Redis | None = None

    async def connect(self) -> None:
        try:
            self._client = redis.from_url(
                settings.redis_url,
                max_connections=settings.redis_max_connections,
                decode_responses=True,
            )
            await self._client.ping()
            logger.info("redis_connected", url=settings.redis_url)
        except Exception as e:
            logger.warning("redis_connection_failed", error=str(e))
            self._client = None

    async def close(self) -> None:
        if self._client:
            await self._client.close()
            self._client = None

    @property
    def is_connected(self) -> bool:
        return self._client is not None

    async def get(self, key: str) -> Any | None:
        if not self._client:
            return None
        try:
            value = await self._client.get(key)
            if value is not None:
                return json.loads(value)
            return None
        except Exception as e:
            logger.warning("cache_get_error", key=key, error=str(e))
            return None

    async def set(
        self,
        key: str,
        value: Any,
        ttl: int | None = None,
    ) -> bool:
        if not self._client:
            return False
        try:
            serialized = json.dumps(value, ensure_ascii=False)
            if ttl:
                await self._client.setex(key, ttl, serialized)
            else:
                await self._client.set(key, serialized)
            return True
        except Exception as e:
            logger.warning("cache_set_error", key=key, error=str(e))
            return False

    async def delete(self, key: str) -> bool:
        if not self._client:
            return False
        try:
            await self._client.delete(key)
            return True
        except Exception as e:
            logger.warning("cache_delete_error", key=key, error=str(e))
            return False

    async def delete_pattern(self, pattern: str) -> int:
        if not self._client:
            return 0
        try:
            deleted = 0
            async for key in self._client.scan_iter(match=pattern):
                await self._client.delete(key)
                deleted += 1
            return deleted
        except Exception as e:
            logger.warning("cache_delete_pattern_error", pattern=pattern, error=str(e))
            return 0

    async def get_workflow_cache(self, workflow_id: str) -> dict[str, Any] | None:
        return await self.get(f"workflow:{workflow_id}")

    async def set_workflow_cache(
        self, workflow_id: str, data: dict[str, Any], ttl: int = 3600
    ) -> bool:
        return await self.set(f"workflow:{workflow_id}", data, ttl=ttl)

    async def get_llm_cache(self, prompt_hash: str) -> str | None:
        return await self.get(f"llm:{prompt_hash}")

    async def set_llm_cache(
        self, prompt_hash: str, response: str, ttl: int = 1800
    ) -> bool:
        return await self.set(f"llm:{prompt_hash}", response, ttl=ttl)

    async def get_project_cache(self, project_id: str) -> dict[str, Any] | None:
        return await self.get(f"project:{project_id}")

    async def set_project_cache(
        self, project_id: str, data: dict[str, Any], ttl: int = 600
    ) -> bool:
        return await self.set(f"project:{project_id}", data, ttl=ttl)

    async def invalidate_project_cache(self, project_id: str) -> None:
        await self.delete(f"project:{project_id}")
        await self.delete_pattern(f"project:{project_id}:*")


cache_service = CacheService()
