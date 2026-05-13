import hashlib
import json
from typing import Any

import litellm
from tenacity import retry, stop_after_attempt, wait_exponential

from src.config import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)


class LLMService:
    def __init__(self) -> None:
        self._configure_litellm()
        self._cache: Any = None

    def _set_cache(self, cache: Any) -> None:
        self._cache = cache

    def _cache_key(self, messages: list[dict[str, str]], temperature: float, max_tokens: int) -> str:
        content = json.dumps(messages, ensure_ascii=False, sort_keys=True)
        return hashlib.sha256(f"{content}:{temperature}:{max_tokens}".encode()).hexdigest()

    def _configure_litellm(self) -> None:
        litellm.api_key = settings.llm_api_key
        if settings.llm_api_base:
            litellm.api_base = settings.llm_api_base
        litellm.drop_params = True

    def _get_model_name(self) -> str:
        if settings.local_llm_enabled:
            return f"ollama/{settings.local_llm_model}"
        provider_prefix = {
            "openai": "",
            "azure": "azure/",
            "anthropic": "anthropic/",
            "zhipu": "zhipuai/",
            "qwen": "qwen/",
        }
        prefix = provider_prefix.get(settings.llm_provider, "")
        return f"{prefix}{settings.llm_model_name}"

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=30))
    async def generate(
        self,
        messages: list[dict[str, str]],
        temperature: float | None = None,
        max_tokens: int | None = None,
        response_format: dict[str, Any] | None = None,
        stop: list[str] | None = None,
        use_cache: bool = True,
    ) -> str:
        model = self._get_model_name()
        temp = temperature if temperature is not None else settings.llm_temperature
        tokens = max_tokens or settings.llm_max_tokens

        # Check cache for non-streaming, deterministic requests
        if use_cache and self._cache and temp == 0:
            cache_key = self._cache_key(messages, temp, tokens)
            cached = await self._cache.get_llm_cache(cache_key)
            if cached:
                logger.info("llm_cache_hit", model=model)
                return cached

        logger.info("llm_request", model=model, message_count=len(messages), temperature=temp)

        kwargs: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temp,
            "max_tokens": tokens,
            "timeout": settings.llm_timeout,
        }
        if response_format:
            kwargs["response_format"] = response_format
        if stop:
            kwargs["stop"] = stop

        if settings.local_llm_enabled:
            kwargs["api_base"] = settings.local_llm_base_url

        response = await litellm.acompletion(**kwargs)
        content = response.choices[0].message.content or ""
        logger.info("llm_response", model=model, tokens_used=response.usage.total_tokens if response.usage else 0)

        # Cache deterministic responses
        if use_cache and self._cache and temp == 0:
            cache_key = self._cache_key(messages, temp, tokens)
            await self._cache.set_llm_cache(cache_key, content, ttl=1800)

        return content

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=30))
    async def generate_stream(
        self,
        messages: list[dict[str, str]],
        temperature: float | None = None,
        max_tokens: int | None = None,
    ):
        model = self._get_model_name()
        temp = temperature if temperature is not None else settings.llm_temperature
        tokens = max_tokens or settings.llm_max_tokens

        kwargs: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temp,
            "max_tokens": tokens,
            "stream": True,
        }
        if settings.local_llm_enabled:
            kwargs["api_base"] = settings.local_llm_base_url

        response = await litellm.acompletion(**kwargs)
        async for chunk in response:
            delta = chunk.choices[0].delta
            if delta.content:
                yield delta.content


llm_service = LLMService()
