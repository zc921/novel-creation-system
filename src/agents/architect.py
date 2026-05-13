import json
import time
from typing import Any

from src.agents.base import BaseAgent
from src.config.prompts import ARCHITECT_SYSTEM_PROMPT, ARCHITECT_USER_TEMPLATE
from src.models.schemas import AgentOutput
from src.services.knowledge_service import knowledge_service


class ArchitectAgent(BaseAgent):
    agent_id = "architect"
    agent_name = "架构Agent"

    FALLBACK_SETTINGS = {
        "world_setting": {"name": "默认世界", "description": ""},
        "faction_setting": {"factions": []},
        "character_setting": {"main_characters": [], "supporting_characters": []},
        "scene_setting": {"scenes": []},
        "volume_chapter_outline": {"volumes": []},
    }

    async def execute(self, context: dict[str, Any]) -> AgentOutput:
        start_time = time.perf_counter()

        try:
            user_instruction = context.get("user_instruction", "")
            custom_prompt = context.get("custom_prompt", "")
            outline = context.get("outline", {})
            project_id = context.get("project_id", "")

            knowledge_context = await self._get_knowledge_context(
                query=json.dumps(outline, ensure_ascii=False)[:2000],
                project_id=project_id,
            )

            custom_prompt_section = f"用户补充指令：\n{custom_prompt}" if custom_prompt else ""

            user_prompt = ARCHITECT_USER_TEMPLATE.format(
                outline=json.dumps(outline, ensure_ascii=False, indent=2),
                user_instruction=user_instruction,
                custom_prompt_section=custom_prompt_section,
                knowledge_context=knowledge_context or "暂无相关知识库内容",
            )

            self.logger.info("architect_start", project_id=project_id)

            raw_response = await self._call_llm(
                system_prompt=ARCHITECT_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                temperature=0.7,
                max_tokens=8192,
            )

            fallback = {**self.FALLBACK_SETTINGS, "world_setting": {"name": "默认世界", "description": raw_response[:1000]}}
            settings_data = self._parse_json_response(raw_response, fallback)

            self._validate_consistency(settings_data)

            self.logger.info("architect_complete", setting_count=len(settings_data))

            return self._build_output(
                status="success",
                data={"settings": settings_data},
                metadata={
                    "knowledge_docs_used": len(knowledge_context.split("---")) if knowledge_context else 0,
                    "setting_types": list(settings_data.keys()),
                },
                start_time=start_time,
            )

        except Exception as e:
            self.logger.error("architect_failed", error=str(e))
            return self._build_error_output(str(e), start_time)

    async def _get_knowledge_context(self, query: str, project_id: str) -> str:
        try:
            docs = await knowledge_service.search(query=query, project_id=project_id, top_k=5)
            if not docs:
                return ""
            parts = []
            for doc in docs:
                parts.append(f"[参考文档 - 相关度:{doc['score']:.2f}]\n{doc['content']}")
            return "\n---\n".join(parts)
        except Exception as e:
            self.logger.warning("knowledge_search_failed", error=str(e))
            return ""

    def _validate_consistency(self, settings_data: dict[str, Any]) -> list[str]:
        issues = []
        if "character_setting" in settings_data:
            chars = settings_data["character_setting"]
            main_chars = chars.get("main_characters", [])
            names = [c.get("name") for c in main_chars]
            if len(names) != len(set(names)):
                issues.append("存在重名角色")
        return issues
