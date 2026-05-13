import time
from typing import Any

from src.agents.base import BaseAgent
from src.config.prompts import HUMANIZER_SYSTEM_PROMPT, HUMANIZER_USER_TEMPLATE
from src.config.prompt_engine import compose_humanizer_system_prompt
from src.models.schemas import AgentOutput


class HumanizerAgent(BaseAgent):
    agent_id = "humanizer"
    agent_name = "去AI味Agent"

    POLISH_LEVELS = {
        "light": "轻度润色：主要修正明显的AI痕迹，保持原文80%以上不变",
        "medium": "中度润色：较大幅度优化语言质感，消除模板化表达，保持核心内容",
        "deep": "深度润色：全面重构表达方式，注入自然文学质感，保持情节与设定一致",
    }

    STYLE_TARGETS = {
        "web_novel": "网文风格：节奏明快，对话活泼，场景描写简洁有力",
        "literary": "文学风格：语言优美，意境深远，情感表达含蓄细腻",
        "popular": "通俗风格：平易近人，贴近生活，叙事流畅自然",
    }

    AI_PATTERNS = [
        "不禁", "忽然觉得", "一股暖流涌上心头", "他深深地",
        "仿佛", "似乎", "竟然", "居然", "不知不觉",
        "心如刀割", "百感交集", "思绪万千", "感慨万千",
        "他微微一笑", "她轻轻叹了口气", "他缓缓地",
    ]

    async def execute(self, context: dict[str, Any]) -> AgentOutput:
        start_time = time.perf_counter()

        try:
            raw_chapter = context.get("raw_content", "")
            custom_prompt = context.get("custom_prompt", "")
            humanizer_prompt = context.get("humanizer_prompt", "")
            character_setting = context.get("character_setting", {})
            previous_summary = context.get("previous_summary", "无前序章节")
            project_id = context.get("project_id", "")
            character_states = context.get("character_states", "暂无角色状态历史")

            polish_level = self._determine_polish_level(humanizer_prompt)
            style_target = self._determine_style_target(humanizer_prompt)

            ai_pattern_analysis = self._analyze_ai_patterns(raw_chapter)

            user_prompt = HUMANIZER_USER_TEMPLATE.format(
                raw_chapter=raw_chapter,
                polish_level=polish_level,
                style_target=style_target,
                custom_prompt=custom_prompt or "无特殊要求",
                character_setting=self._format_setting(character_setting) if character_setting else "无",
                previous_summary=previous_summary,
                character_states=character_states,
            )

            self.logger.info(
                "humanizer_start",
                polish_level=polish_level,
                ai_pattern_count=ai_pattern_analysis["total_patterns"],
            )

            refined_content = await self._call_llm(
                system_prompt=compose_humanizer_system_prompt(HUMANIZER_SYSTEM_PROMPT),
                user_prompt=user_prompt,
                temperature=0.9,
                max_tokens=8192,
            )

            refined_content = self._clean_content(refined_content)

            quality_score = self._calculate_quality_score(raw_chapter, refined_content, ai_pattern_analysis)

            change_log = self._generate_change_log(raw_chapter, refined_content)

            self.logger.info("humanizer_complete", quality_score=quality_score["overall"])

            return self._build_output(
                status="success",
                data={
                    "refined_content": refined_content,
                    "quality_score": quality_score,
                    "change_log": change_log,
                    "original_stats": self._count_text_stats(raw_chapter),
                    "refined_stats": self._count_text_stats(refined_content),
                },
                start_time=start_time,
            )

        except Exception as e:
            self.logger.error("humanizer_failed", error=str(e))
            return self._build_error_output(str(e), start_time)

    def _determine_polish_level(self, prompt: str) -> str:
        if not prompt:
            return self.POLISH_LEVELS["medium"]
        prompt_lower = prompt.lower()
        if any(kw in prompt_lower for kw in ["轻度", "light", "微调", "小幅"]):
            return self.POLISH_LEVELS["light"]
        if any(kw in prompt_lower for kw in ["深度", "deep", "大幅", "全面"]):
            return self.POLISH_LEVELS["deep"]
        return self.POLISH_LEVELS["medium"]

    def _determine_style_target(self, prompt: str) -> str:
        if not prompt:
            return self.STYLE_TARGETS["web_novel"]
        prompt_lower = prompt.lower()
        if any(kw in prompt_lower for kw in ["文学", "literary", "优美", "诗意"]):
            return self.STYLE_TARGETS["literary"]
        if any(kw in prompt_lower for kw in ["通俗", "popular", "生活", "平实"]):
            return self.STYLE_TARGETS["popular"]
        return self.STYLE_TARGETS["web_novel"]

    def _analyze_ai_patterns(self, text: str) -> dict[str, Any]:
        pattern_counts: dict[str, int] = {}
        for pattern in self.AI_PATTERNS:
            count = text.count(pattern)
            if count > 0:
                pattern_counts[pattern] = count
        return {
            "patterns_found": pattern_counts,
            "total_patterns": sum(pattern_counts.values()),
            "density": sum(pattern_counts.values()) / max(len(text), 1) * 1000,
        }

    def _calculate_quality_score(
        self, original: str, refined: str, ai_analysis: dict[str, Any]
    ) -> dict[str, Any]:
        refined_ai_count = sum(refined.count(p) for p in self.AI_PATTERNS)
        naturalness = max(0, 100 - refined_ai_count * 5)

        orig_len = len(original)
        refined_len = len(refined)
        length_ratio = refined_len / max(orig_len, 1)
        readability = 100 if 0.8 <= length_ratio <= 1.2 else max(0, 100 - abs(length_ratio - 1) * 100)

        consistency = 85

        overall = int(naturalness * 0.4 + readability * 0.3 + consistency * 0.3)

        return {
            "overall": overall,
            "naturalness": naturalness,
            "readability": int(readability),
            "consistency": consistency,
            "ai_pattern_reduction": max(0, ai_analysis["total_patterns"] - refined_ai_count),
        }

    def _generate_change_log(self, original: str, refined: str) -> list[dict[str, str]]:
        changes: list[dict[str, str]] = []

        # Detect removed AI patterns
        for pattern in self.AI_PATTERNS:
            orig_count = original.count(pattern)
            refined_count = refined.count(pattern)
            if orig_count > 0 and refined_count < orig_count:
                changes.append({
                    "type": "ai_pattern_removed",
                    "description": f"消除AI痕迹「{pattern}」：原文{orig_count}处 → 优化后{refined_count}处",
                })

        # Detect length changes
        orig_len = len(original)
        refined_len = len(refined)
        ratio = refined_len / max(orig_len, 1)
        if abs(ratio - 1.0) > 0.1:
            direction = "扩展" if ratio > 1 else "精简"
            changes.append({
                "type": "length_adjustment",
                "description": f"篇幅{direction}：{orig_len}字 → {refined_len}字（{ratio:.0%}）",
            })

        # Detect sentence structure changes
        orig_sentences = [s.strip() for s in original.replace("。", "。\n").split("\n") if s.strip()]
        refined_sentences = [s.strip() for s in refined.replace("。", "。\n").split("\n") if s.strip()]
        if len(orig_sentences) > 0 and len(refined_sentences) > 0:
            sentence_ratio = len(refined_sentences) / len(orig_sentences)
            if abs(sentence_ratio - 1.0) > 0.15:
                changes.append({
                    "type": "sentence_restructure",
                    "description": f"句式重构：{len(orig_sentences)}句 → {len(refined_sentences)}句",
                })

        if not changes:
            changes.append({"type": "summary", "description": "已完成去AI味优化处理，语言质感提升"})

        return changes
