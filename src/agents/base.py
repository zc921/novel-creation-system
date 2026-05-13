import json
import time
from abc import ABC, abstractmethod
from typing import Any

from src.models.schemas import AgentOutput
from src.services.llm_service import llm_service
from src.utils.helpers import count_chinese_chars
from src.utils.logger import get_logger


class BaseAgent(ABC):
    agent_id: str = ""
    agent_name: str = ""

    def __init__(self) -> None:
        self.llm = llm_service
        self.logger = get_logger(self.__class__.__name__)

    @abstractmethod
    async def execute(self, context: dict[str, Any]) -> AgentOutput:
        ...

    async def _call_llm(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float | None = None,
        max_tokens: int | None = None,
        response_format: dict[str, Any] | None = None,
    ) -> str:
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        return await self.llm.generate(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            response_format=response_format,
        )

    async def _call_llm_with_messages(
        self,
        messages: list[dict[str, str]],
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> str:
        return await self.llm.generate(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )

    def _build_output(
        self,
        status: str,
        data: dict[str, Any],
        metadata: dict[str, Any] | None = None,
        start_time: float = 0,
    ) -> AgentOutput:
        elapsed = (time.perf_counter() - start_time) * 1000 if start_time else 0
        return AgentOutput(
            agent_id=self.agent_id,
            status=status,
            data=data,
            metadata=metadata or {},
            execution_time_ms=round(elapsed, 2),
        )

    def _build_error_output(self, error: str, start_time: float = 0) -> AgentOutput:
        return self._build_output(
            status="error",
            data={"error": error},
            start_time=start_time,
        )

    def _count_text_stats(self, text: str) -> dict[str, Any]:
        return {
            "char_count": len(text),
            "chinese_char_count": count_chinese_chars(text),
            "line_count": text.count("\n") + 1,
        }

    def _extract_json(self, text: str) -> str:
        if "```json" in text:
            start = text.index("```json") + 7
            end = text.index("```", start)
            return text[start:end].strip()
        if "```" in text:
            start = text.index("```") + 3
            end = text.index("```", start)
            return text[start:end].strip()
        start = text.index("{")
        depth = 0
        for i in range(start, len(text)):
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
                if depth == 0:
                    return text[start : i + 1]
        return text[start:]

    def _parse_json_response(self, raw: str, fallback: dict[str, Any] | None = None) -> dict[str, Any]:
        try:
            json_str = self._extract_json(raw)
            return json.loads(json_str)
        except (json.JSONDecodeError, ValueError):
            self.logger.warning("json_parse_failed", raw_length=len(raw))
            return fallback or {}

    def _clean_content(self, content: str) -> str:
        content = content.strip()
        prefixes = ["以下是", "好的，", "好的,", "根据", "第", "优化后", "润色后"]
        for prefix in prefixes:
            if content.startswith(prefix):
                first_newline = content.find("\n")
                if first_newline != -1 and first_newline < 100:
                    content = content[first_newline + 1 :].strip()
                break
        return content

    def _format_setting(self, data: Any) -> str:
        if isinstance(data, dict):
            return json.dumps(data, ensure_ascii=False, indent=2)
        return str(data)
