import time
from typing import Any

from src.agents.base import BaseAgent
from src.config.prompts import WRITER_SYSTEM_PROMPT, WRITER_USER_TEMPLATE
from src.config.prompt_engine import compose_writer_system_prompt
from src.models.schemas import AgentOutput
from src.services.knowledge_service import knowledge_service


class WriterAgent(BaseAgent):
    agent_id = "writer"
    agent_name = "写手Agent"

    WRITER_STYLE_PRESETS = {
        "concise": "简洁明快风格：短句为主，节奏紧凑，少用修辞，直击重点",
        "flowery": "华丽细腻风格：善用修辞，描写细腻，辞藻丰富，意境深远",
        "humorous": "幽默诙谐风格：轻松搞笑，善用反转，对话有趣，节奏轻快",
        "serious": "沉郁厚重风格：深沉内敛，情感细腻，叙事沉稳，余韵悠长",
        "suspense": "悬疑紧张风格：氛围营造，节奏紧凑，线索铺设，层层递进",
    }

    POV_PRESETS = {
        "first_person": '第一人称视角（以"我"的视角叙述）',
        "third_limited": "第三人称有限视角（跟随POV角色，只知其知）",
        "third_omniscient": "第三人称全知视角（可自由切换视角）",
    }

    async def execute(self, context: dict[str, Any]) -> AgentOutput:
        start_time = time.perf_counter()

        try:
            user_instruction = context.get("user_instruction", "")
            custom_prompt = context.get("custom_prompt", "")
            writer_prompt = context.get("writer_prompt", "")
            settings_data = context.get("settings", {})
            chapter_outline = context.get("chapter_outline", {})
            previous_summary = context.get("previous_summary", "无前序章节")
            project_id = context.get("project_id", "")
            character_states = context.get("character_states", "暂无角色状态历史")

            # Pipeline-specific instructions
            pipeline_instruction = self._extract_pipeline_instruction(context)

            knowledge_context = await self._get_knowledge_context(
                query=chapter_outline.get("summary", ""), project_id=project_id
            )

            world_setting = settings_data.get("world_setting", {})
            character_setting = settings_data.get("character_setting", {})
            faction_setting = settings_data.get("faction_setting", {})

            full_writer_prompt = self._build_writer_prompt(writer_prompt, custom_prompt, pipeline_instruction)

            # Extract Dramatica structure from chapter outline
            dramatica_act = chapter_outline.get("dramatica_act", "未指定")
            throughline_advancement = ", ".join(chapter_outline.get("throughline_advancement", []))
            dramatica_signpost = chapter_outline.get("dramatica_signpost", "无")
            story_driver_event = chapter_outline.get("story_driver_event", "无")

            user_prompt = WRITER_USER_TEMPLATE.format(
                world_setting=self._format_setting(world_setting),
                character_setting=self._format_setting(character_setting),
                faction_setting=self._format_setting(faction_setting),
                chapter_title=chapter_outline.get("title", "未命名章节"),
                chapter_summary=chapter_outline.get("summary", ""),
                pov_character=chapter_outline.get("pov_character", "未知"),
                key_events=", ".join(chapter_outline.get("key_events", [])),
                emotional_arc=self._format_setting(chapter_outline.get("emotional_arc", {})),
                scene_locations=", ".join(chapter_outline.get("scene_locations", [])),
                dramatica_act=dramatica_act,
                throughline_advancement=throughline_advancement,
                dramatica_signpost=dramatica_signpost,
                story_driver_event=story_driver_event,
                previous_summary=previous_summary,
                character_states=character_states,
                writer_prompt=full_writer_prompt,
                custom_prompt_section=knowledge_context if knowledge_context else "",
            )

            self.logger.info(
                "writer_start",
                chapter_title=chapter_outline.get("title", ""),
                pov=chapter_outline.get("pov_character", ""),
            )

            raw_content = await self._call_llm(
                system_prompt=compose_writer_system_prompt(WRITER_SYSTEM_PROMPT),
                user_prompt=user_prompt,
                temperature=0.85,
                max_tokens=8192,
            )

            raw_content = self._clean_content(raw_content)
            stats = self._count_text_stats(raw_content)

            self.logger.info("writer_complete", char_count=stats["chinese_char_count"])

            return self._build_output(
                status="success",
                data={
                    "raw_content": raw_content,
                    "chapter_outline": chapter_outline,
                    "metadata": {
                        **stats,
                        "pov_character": chapter_outline.get("pov_character", ""),
                    },
                },
                start_time=start_time,
            )

        except Exception as e:
            self.logger.error("writer_failed", error=str(e))
            return self._build_error_output(str(e), start_time)

    async def _get_knowledge_context(self, query: str, project_id: str) -> str:
        try:
            docs = await knowledge_service.search(query=query, project_id=project_id, top_k=3)
            if not docs:
                return ""
            parts = []
            for doc in docs:
                parts.append(f"[参考 - 相关度:{doc['score']:.2f}]\n{doc['content'][:500]}")
            return "\n---\n".join(parts)
        except Exception:
            return ""

    @staticmethod
    def _extract_pipeline_instruction(context: dict[str, Any]) -> str:
        instructions = []
        if expand := context.get("expand_instruction"):
            instructions.append(f"【扩写指令】{expand}")
        if rewrite := context.get("rewrite_instruction"):
            instructions.append(f"【重写指令】{rewrite}")
        if simplify := context.get("simplify_instruction"):
            instructions.append(f"【精简指令】{simplify}")
        if cont := context.get("continue_instruction"):
            instructions.append(f"【续写指令】{cont}")
        if hints := context.get("quality_revision_hints"):
            instructions.append(f"【质量修订建议】{'; '.join(hints)}")
        return "\n".join(instructions)

    def _build_writer_prompt(self, writer_prompt: str, custom_prompt: str, pipeline_instruction: str = "") -> str:
        parts = []
        if pipeline_instruction:
            parts.append(pipeline_instruction)
        if writer_prompt:
            style_key = writer_prompt.lower().strip()
            if style_key in self.WRITER_STYLE_PRESETS:
                parts.append(f"风格要求：{self.WRITER_STYLE_PRESETS[style_key]}")
            elif style_key in self.POV_PRESETS:
                parts.append(f"视角要求：{self.POV_PRESETS[style_key]}")
            else:
                parts.append(f"写手指令：{writer_prompt}")
        if custom_prompt:
            parts.append(f"用户补充要求：{custom_prompt}")
        return "\n".join(parts) if parts else "按照标准网文风格创作"
