import asyncio
import re
import time
from typing import Any

from src.agents.base import BaseAgent
from src.models.schemas import AgentOutput
from src.utils.logger import get_logger


class CandidateScorerAgent(BaseAgent):
    agent_id = "candidate_scorer"
    agent_name = "多候选评分Agent"

    SCORING_DIMENSIONS = {
        "plot_coherence": "情节连贯性 - 与前文和章纲的逻辑一致性",
        "character_consistency": "角色一致性 - 言行是否符合人设与原型",
        "writing_quality": "文笔质量 - 语言表达的文学性与自然度",
        "outline_adherence": "大纲遵循度 - 是否忠实于章纲规划",
        "dialogue_richness": "对话丰富度 - 对话的个性化与推进力",
        "ai_trace_detection": "AI腔检测 - AI痕迹的程度（逆向，越少越好）",
    }

    async def execute(self, context: dict[str, Any]) -> AgentOutput:
        start_time = time.perf_counter()

        try:
            candidates = context.get("candidates", [])
            chapter_outline = context.get("chapter_outline", {})
            character_setting = context.get("character_setting", {})
            world_setting = context.get("world_setting", {})

            if not candidates:
                return self._build_error_output("无候选内容可供评分", start_time)

            if len(candidates) == 1:
                score = self._score_candidate(candidates[0], chapter_outline, character_setting)
                return self._build_output(
                    status="success",
                    data={
                        "best_candidate": candidates[0],
                        "best_index": 0,
                        "scores": [score],
                        "total_candidates": 1,
                    },
                    start_time=start_time,
                )

            scores = []
            for candidate in candidates:
                score = self._score_candidate(candidate, chapter_outline, character_setting)
                scores.append(score)

            best_index = self._select_best(scores)
            best_candidate = candidates[best_index]

            self.logger.info(
                "candidate_scorer_complete",
                total_candidates=len(candidates),
                best_index=best_index,
                best_score=scores[best_index].get("total_score", 0),
            )

            return self._build_output(
                status="success",
                data={
                    "best_candidate": best_candidate,
                    "best_index": best_index,
                    "scores": scores,
                    "total_candidates": len(candidates),
                },
                metadata={
                    "best_score": scores[best_index].get("total_score", 0),
                    "score_variance": self._calculate_variance(scores),
                },
                start_time=start_time,
            )

        except Exception as e:
            self.logger.error("candidate_scorer_failed", error=str(e))
            return self._build_error_output(str(e), start_time)

    def _score_candidate(
        self,
        content: str,
        chapter_outline: dict[str, Any],
        character_setting: dict[str, Any],
    ) -> dict[str, Any]:
        scores: dict[str, float] = {}

        scores["plot_coherence"] = self._score_plot_coherence(content, chapter_outline)
        scores["character_consistency"] = self._score_character_consistency(content, character_setting)
        scores["writing_quality"] = self._score_writing_quality(content)
        scores["outline_adherence"] = self._score_outline_adherence(content, chapter_outline)
        scores["dialogue_richness"] = self._score_dialogue_richness(content)
        scores["ai_trace_detection"] = self._score_ai_trace(content)

        weights = {
            "plot_coherence": 0.20,
            "character_consistency": 0.20,
            "writing_quality": 0.20,
            "outline_adherence": 0.15,
            "dialogue_richness": 0.10,
            "ai_trace_detection": 0.15,
        }

        total = sum(scores[k] * weights[k] for k in scores)

        return {
            "dimension_scores": scores,
            "total_score": round(total, 1),
            "char_count": len(content),
            "chinese_char_count": len(re.sub(r"[^\u4e00-\u9fff]", "", content)),
        }

    def _score_plot_coherence(self, content: str, outline: dict[str, Any]) -> float:
        score = 70.0
        key_events = outline.get("key_events", [])
        if key_events:
            mentioned = sum(1 for event in key_events if any(kw in content for kw in event.split()[:3]))
            coverage = mentioned / len(key_events) if key_events else 0
            score += coverage * 20

        summary = outline.get("summary", "")
        if summary:
            summary_keywords = set(re.findall(r"[\u4e00-\u9fff]{2,4}", summary[:200]))
            content_text = content[:2000]
            matched = sum(1 for kw in summary_keywords if kw in content_text)
            keyword_ratio = matched / max(len(summary_keywords), 1)
            score += keyword_ratio * 10

        return min(score, 100.0)

    def _score_character_consistency(self, content: str, character_setting: dict[str, Any]) -> float:
        score = 70.0
        main_chars = character_setting.get("main_characters", [])
        if not main_chars:
            return score

        dialogue_pattern = re.compile('[\u201c\u300c](.*?)[\u201d\u300d]')
        dialogues = dialogue_pattern.findall(content)

        if dialogues and main_chars:
            score += min(len(dialogues) / max(len(main_chars), 1) * 5, 15)

        return min(score, 100.0)

    def _score_writing_quality(self, content: str) -> float:
        score = 60.0
        chars = len(content)
        if chars < 500:
            return score

        sensory_words = ["光", "影", "声", "响", "味", "香", "冷", "热", "痛", "触", "风", "雨"]
        sensory_count = sum(content.count(w) for w in sensory_words)
        sensory_density = sensory_count / (chars / 1000)
        score += min(sensory_density * 5, 15)

        sentences = re.split(r"[。！？]", content)
        sentences = [s.strip() for s in sentences if s.strip()]
        if len(sentences) > 2:
            lengths = [len(s) for s in sentences]
            avg_len = sum(lengths) / len(lengths)
            variance = sum((l - avg_len) ** 2 for l in lengths) / len(lengths)
            diversity = min(variance ** 0.5 / avg_len, 1.0) if avg_len > 0 else 0
            score += diversity * 15

        paragraphs = content.split("\n\n")
        if len(paragraphs) > 2:
            p_lengths = [len(p) for p in paragraphs]
            p_avg = sum(p_lengths) / len(p_lengths)
            p_variance = sum((l - p_avg) ** 2 for l in p_lengths) / len(p_lengths)
            p_diversity = min(p_variance ** 0.5 / max(p_avg, 1), 1.0)
            score += p_diversity * 10

        return min(score, 100.0)

    def _score_outline_adherence(self, content: str, outline: dict[str, Any]) -> float:
        score = 75.0
        chapter_title = outline.get("title", "")
        if chapter_title and chapter_title in content[:200]:
            score += 5

        pov = outline.get("pov_character", "")
        if pov and pov in content:
            score += 5

        emotional_arc = outline.get("emotional_arc", {})
        if emotional_arc:
            score += 5

        return min(score, 100.0)

    def _score_dialogue_richness(self, content: str) -> float:
        score = 60.0
        dialogue_pattern = re.compile('[\u201c\u300c](.*?)[\u201d\u300d]')
        dialogues = dialogue_pattern.findall(content)

        if not dialogues:
            return 40.0

        dialogue_count = len(dialogues)
        content_len = len(content)
        dialogue_ratio = sum(len(d) for d in dialogues) / max(content_len, 1)

        if 0.15 <= dialogue_ratio <= 0.5:
            score += 15
        elif dialogue_ratio > 0:
            score += 8

        if dialogue_count >= 5:
            score += 10

        exclamatory = sum(1 for d in dialogues if "！" in d or "!" in d)
        ellipsis = sum(1 for d in dialogues if "…" in d or "..." in d)
        if exclamatory > 0 and ellipsis > 0:
            score += 10

        return min(score, 100.0)

    def _score_ai_trace(self, content: str) -> float:
        score = 100.0

        ai_patterns = {
            "不禁": -5,
            "忽然觉得": -5,
            "仿佛": -3,
            "微微一笑": -5,
            "轻轻叹": -5,
            "缓缓地": -4,
            "默默地": -4,
            "紧紧地": -3,
            "心中涌起": -5,
            "一股暖流": -5,
            "百感交集": -5,
            "思绪万千": -5,
            "与此同时": -3,
            "就在这时": -3,
            "不约而同": -4,
            "纷纷": -2,
            "所有人都": -4,
        }

        for pattern, penalty in ai_patterns.items():
            count = content.count(pattern)
            if count > 0:
                score += penalty * count

        return max(score, 0.0)

    def _select_best(self, scores: list[dict[str, Any]]) -> int:
        best_idx = 0
        best_score = -1
        for idx, score_data in enumerate(scores):
            total = score_data.get("total_score", 0)
            if total > best_score:
                best_score = total
                best_idx = idx
        return best_idx

    def _calculate_variance(self, scores: list[dict[str, Any]]) -> float:
        if len(scores) < 2:
            return 0.0
        totals = [s.get("total_score", 0) for s in scores]
        avg = sum(totals) / len(totals)
        return round(sum((t - avg) ** 2 for t in totals) / len(totals), 2)

    async def generate_and_score(
        self,
        writer_agent: BaseAgent,
        context: dict[str, Any],
        num_candidates: int = 3,
    ) -> AgentOutput:
        candidates = []
        temperatures = [0.7, 0.85, 1.0]

        tasks = []
        for i in range(num_candidates):
            variant_context = {**context}
            variant_context["_candidate_index"] = i
            tasks.append(writer_agent.execute(variant_context))

        results = await asyncio.gather(*tasks, return_exceptions=True)

        for result in results:
            if isinstance(result, Exception):
                self.logger.warning("candidate_generation_failed", error=str(result))
                continue
            if hasattr(result, "status") and result.status == "success":
                raw = result.data.get("raw_content", "")
                if raw:
                    candidates.append(raw)

        if not candidates:
            return self._build_error_output("所有候选生成均失败", time.perf_counter())

        score_context = {
            "candidates": candidates,
            "chapter_outline": context.get("chapter_outline", {}),
            "character_setting": context.get("character_setting", {}),
            "world_setting": context.get("world_setting", {}),
        }

        return await self.execute(score_context)
