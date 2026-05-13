import json
from typing import Any

import httpx

from src.config import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)


class HotDataService:
    def __init__(self) -> None:
        self._cache: dict[str, Any] = {}
        self._cache_timestamp: float = 0

    async def get_hot_topics(self, category: str = "all") -> list[dict[str, Any]]:
        import time

        now = time.time()
        cache_key = f"hot_topics_{category}"
        if cache_key in self._cache and (now - self._cache_timestamp) < settings.hotdata_cache_ttl:
            return self._cache[cache_key]

        if not settings.hotdata_api_url:
            logger.warning("hotdata_api_not_configured")
            return self._get_default_topics()

        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.get(
                    f"{settings.hotdata_api_url}/topics",
                    params={"category": category},
                    headers={"Authorization": f"Bearer {settings.hotdata_api_key}"},
                )
                resp.raise_for_status()
                data = resp.json()
                topics = data.get("topics", [])

                self._cache[cache_key] = topics
                self._cache_timestamp = now
                return topics
        except Exception as e:
            logger.error("hotdata_fetch_failed", error=str(e))
            return self._cache.get(cache_key, self._get_default_topics())

    async def get_market_trends(self, genre: str) -> dict[str, Any]:
        if not settings.hotdata_api_url:
            return {"genre": genre, "trends": [], "hot_tags": []}

        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.get(
                    f"{settings.hotdata_api_url}/trends",
                    params={"genre": genre},
                    headers={"Authorization": f"Bearer {settings.hotdata_api_key}"},
                )
                resp.raise_for_status()
                return resp.json()
        except Exception as e:
            logger.error("market_trends_fetch_failed", error=str(e))
            return {"genre": genre, "trends": [], "hot_tags": []}

    def _get_default_topics(self) -> list[dict[str, Any]]:
        return [
            {"title": "系统流", "heat": 95, "genre": "fantasy"},
            {"title": "重生复仇", "heat": 90, "genre": "urban"},
            {"title": "无限流", "heat": 88, "genre": "sci-fi"},
            {"title": "穿书", "heat": 85, "genre": "romance"},
            {"title": "末日生存", "heat": 82, "genre": "post-apocalyptic"},
        ]


hotdata_service = HotDataService()
