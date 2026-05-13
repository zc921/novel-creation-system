import json
import time
from typing import Any

from src.agents.base import BaseAgent
from src.config.prompts import EDITOR_SYSTEM_PROMPT, EDITOR_USER_TEMPLATE
from src.models.schemas import AgentOutput
from src.services.hotdata_service import hotdata_service


class EditorAgent(BaseAgent):
    agent_id = "editor"
    agent_name = "编辑Agent"

    EVALUATION_FALLBACK = {
        "evaluation_report": {
            "overall_score": 60,
            "market_fit_score": 60,
            "viral_potential_score": 50,
            "contract_potential_score": 55,
            "dimension_scores": {},
            "strengths": [],
            "weaknesses": ["评估解析失败，建议人工审核"],
        },
        "revision_suggestions": [],
        "optimization_commands": [],
    }

    async def execute(self, context: dict[str, Any]) -> AgentOutput:
        start_time = time.perf_counter()

        try:
            final_chapters = context.get("final_chapters", [])
            final_scripts = context.get("final_scripts", [])
            outline = context.get("outline", {})
            genre = context.get("genre", "fantasy")

            hot_data = await self._get_hot_data(genre)

            chapters_text = self._format_chapters_for_review(final_chapters)
            scripts_text = self._format_scripts_for_review(final_scripts)

            user_prompt = EDITOR_USER_TEMPLATE.format(
                hot_data=json.dumps(hot_data, ensure_ascii=False, indent=2)[:1500],
                outline=json.dumps(outline, ensure_ascii=False, indent=2)[:2000],
                final_chapters=chapters_text[:4000],
                final_scripts=scripts_text[:3000],
            )

            self.logger.info("editor_start", chapter_count=len(final_chapters))

            raw_response = await self._call_llm(
                system_prompt=EDITOR_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                temperature=0.6,
                max_tokens=4096,
            )

            evaluation = self._parse_json_response(raw_response, self.EVALUATION_FALLBACK)

            self.logger.info(
                "editor_complete",
                overall_score=evaluation.get("evaluation_report", {}).get("overall_score", 0),
            )

            return self._build_output(
                status="success",
                data={"evaluation": evaluation},
                metadata={
                    "chapters_reviewed": len(final_chapters),
                    "scripts_reviewed": len(final_scripts),
                    "overall_score": evaluation.get("evaluation_report", {}).get("overall_score", 0),
                },
                start_time=start_time,
            )

        except Exception as e:
            self.logger.error("editor_failed", error=str(e))
            return self._build_error_output(str(e), start_time)

    async def _get_hot_data(self, genre: str) -> list[dict[str, Any]]:
        try:
            return await hotdata_service.get_hot_topics(genre)
        except Exception:
            return []

    def _format_chapters_for_review(self, chapters: list[dict[str, Any]]) -> str:
        parts = []
        for ch in chapters[:5]:
            title = ch.get("title", "未命名")
            content = ch.get("final_content", ch.get("refined_content", ""))
            word_count = ch.get("word_count", 0)
            parts.append(f"【{title}】({word_count}字)\n{content[:800]}...")
        return "\n---\n".join(parts)

    def _format_scripts_for_review(self, scripts: list[dict[str, Any]]) -> str:
        parts = []
        for script in scripts[:3]:
            scene_count = len(script.get("scene_list", []))
            parts.append(f"剧本(共{scene_count}个场景): {json.dumps(script, ensure_ascii=False)[:500]}...")
        return "\n---\n".join(parts)
