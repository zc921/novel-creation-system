import json
import time
from typing import Any

from src.agents.base import BaseAgent
from src.config.prompts import PLANNER_SYSTEM_PROMPT, PLANNER_USER_TEMPLATE
from src.models.schemas import AgentOutput
from src.services.hotdata_service import hotdata_service


class PlannerAgent(BaseAgent):
    agent_id = "planner"
    agent_name = "策划Agent"

    FALLBACK_OUTLINE = {
        "title": "未命名作品",
        "genre": "未知",
        "theme": "",
        "synopsis": "",
        "selling_points": [],
        "target_audience": {},
        "market_analysis": {},
        "volume_outline": [],
    }

    async def execute(self, context: dict[str, Any]) -> AgentOutput:
        start_time = time.perf_counter()

        try:
            user_instruction = context.get("user_instruction", "")
            custom_prompt = context.get("custom_prompt", "")
            genre = context.get("genre", "fantasy")

            hot_data = await self._get_hot_data(genre)

            custom_prompt_section = f"用户补充指令：\n{custom_prompt}" if custom_prompt else ""

            user_prompt = PLANNER_USER_TEMPLATE.format(
                user_instruction=user_instruction,
                custom_prompt_section=custom_prompt_section,
                hot_data=json.dumps(hot_data, ensure_ascii=False, indent=2),
            )

            self.logger.info("planner_start", genre=genre)

            raw_response = await self._call_llm(
                system_prompt=PLANNER_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                temperature=0.8,
                max_tokens=4096,
            )

            fallback = {**self.FALLBACK_OUTLINE, "synopsis": raw_response[:2000]}
            outline = self._parse_json_response(raw_response, fallback)

            self.logger.info("planner_complete", title=outline.get("title", ""))

            return self._build_output(
                status="success",
                data={"outline": outline},
                metadata={
                    "hot_data_used": len(hot_data),
                    "text_stats": self._count_text_stats(json.dumps(outline, ensure_ascii=False)),
                },
                start_time=start_time,
            )

        except Exception as e:
            self.logger.error("planner_failed", error=str(e))
            return self._build_error_output(str(e), start_time)

    async def _get_hot_data(self, genre: str) -> list[dict[str, Any]]:
        try:
            topics = await hotdata_service.get_hot_topics(genre)
            trends = await hotdata_service.get_market_trends(genre)
            return [{"topics": topics, "trends": trends}]
        except Exception as e:
            self.logger.warning("hotdata_fetch_failed", error=str(e))
            return []
