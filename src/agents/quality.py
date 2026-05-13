import json
import time
from typing import Any

from src.agents.base import BaseAgent
from src.config.prompts import QUALITY_SYSTEM_PROMPT, QUALITY_USER_TEMPLATE
from src.config.prompt_engine import compose_quality_system_prompt
from src.models.schemas import AgentOutput


class QualityAgent(BaseAgent):
    agent_id = "quality"
    agent_name = "质量审计Agent"

    GRADE_THRESHOLDS = {
        "S": 90,
        "A": 80,
        "B": 70,
        "C": 60,
        "D": 0,
    }

    DIMENSION_WEIGHTS = {
        "language": ["Q1_fluency", "Q2_vocabulary", "Q3_syntax"],
        "narrative": ["Q4_visual", "Q5_dialogue", "Q6_emotion"],
        "structure": ["Q7_pacing", "Q8_hook", "Q9_coherence"],
        "ai_trace": ["Q10_template", "Q11_homogenization", "Q12_mechanical"],
    }

    async def execute(self, context: dict[str, Any]) -> AgentOutput:
        start_time = time.perf_counter()

        try:
            refined_content = context.get("refined_content", "")
            chapter_outline = context.get("chapter_outline", {})
            character_setting = context.get("character_setting", {})

            user_prompt = QUALITY_USER_TEMPLATE.format(
                chapter_content=refined_content[:6000],
                chapter_outline=json.dumps(chapter_outline, ensure_ascii=False, indent=2)[:1000],
                character_setting=json.dumps(character_setting, ensure_ascii=False, indent=2)[:1500],
            )

            self.logger.info("quality_audit_start")

            raw_response = await self._call_llm(
                system_prompt=compose_quality_system_prompt(QUALITY_SYSTEM_PROMPT),
                user_prompt=user_prompt,
                temperature=0.3,
                max_tokens=4096,
            )

            quality_data = self._parse_json_response(raw_response, self.QUALITY_FALLBACK)

            quality_data = self._recalculate_scores(quality_data)

            grade = self._determine_grade(quality_data.get("overall_score", 0))
            quality_data["grade"] = grade

            dimension_analysis = self._analyze_dimensions(quality_data.get("scores", {}))

            self.logger.info(
                "quality_audit_complete",
                overall_score=quality_data.get("overall_score", 0),
                grade=grade,
            )

            return self._build_output(
                status="success",
                data={
                    "quality_report": quality_data,
                    "dimension_analysis": dimension_analysis,
                },
                metadata={
                    "overall_score": quality_data.get("overall_score", 0),
                    "grade": grade,
                    "weakest_dimension": dimension_analysis.get("weakest", {}).get("name", ""),
                    "ai_trace_score": quality_data.get("ai_trace_analysis", {}).get("overall_ai_score", 100),
                },
                start_time=start_time,
            )

        except Exception as e:
            self.logger.error("quality_audit_failed", error=str(e))
            return self._build_error_output(str(e), start_time)

    QUALITY_FALLBACK = {
        "scores": {f"Q{i}": 60 for i in range(1, 13)},
        "overall_score": 60,
        "grade": "C",
        "strengths": [],
        "weaknesses": [{"dimension": "整体", "description": "解析失败，建议人工审核", "suggestion": "请人工审核"}],
        "ai_trace_analysis": {"detected_patterns": [], "overall_ai_score": 60},
        "improvement_priorities": [],
    }

    def _recalculate_scores(self, data: dict[str, Any]) -> dict[str, Any]:
        scores = data.get("scores", {})

        language_keys = ["Q1_fluency", "Q2_vocabulary", "Q3_syntax"]
        narrative_keys = ["Q4_visual", "Q5_dialogue", "Q6_emotion"]
        structure_keys = ["Q7_pacing", "Q8_hook", "Q9_coherence"]
        ai_keys = ["Q10_template", "Q11_homogenization", "Q12_mechanical"]

        language_avg = self._avg_scores(scores, language_keys)
        narrative_avg = self._avg_scores(scores, narrative_keys)
        structure_avg = self._avg_scores(scores, structure_keys)
        ai_avg = self._avg_scores(scores, ai_keys)

        positive_avg = (language_avg + narrative_avg + structure_avg) / 3
        overall = int(positive_avg * 0.7 + ai_avg * 0.3)

        data["overall_score"] = overall
        data["dimension_averages"] = {
            "language": language_avg,
            "narrative": narrative_avg,
            "structure": structure_avg,
            "ai_trace": ai_avg,
        }

        return data

    def _avg_scores(self, scores: dict[str, Any], keys: list[str]) -> int:
        values = []
        for key in keys:
            val = scores.get(key, 60)
            if isinstance(val, (int, float)):
                values.append(val)
        return int(sum(values) / len(values)) if values else 60

    def _determine_grade(self, score: int) -> str:
        for grade, threshold in self.GRADE_THRESHOLDS.items():
            if score >= threshold:
                return grade
        return "D"

    def _analyze_dimensions(self, scores: dict[str, Any]) -> dict[str, Any]:
        dimension_scores = {}
        for dim_name, keys in self.DIMENSION_WEIGHTS.items():
            dim_score = self._avg_scores(scores, keys)
            dimension_scores[dim_name] = dim_score

        if not dimension_scores:
            return {"weakest": {"name": "unknown", "score": 0}, "strongest": {"name": "unknown", "score": 0}}

        weakest_name = min(dimension_scores, key=dimension_scores.get)
        strongest_name = max(dimension_scores, key=dimension_scores.get)

        return {
            "dimension_scores": dimension_scores,
            "weakest": {"name": weakest_name, "score": dimension_scores[weakest_name]},
            "strongest": {"name": strongest_name, "score": dimension_scores[strongest_name]},
            "balance_score": int(100 - (max(dimension_scores.values()) - min(dimension_scores.values()))),
        }

    def should_retry(self, quality_data: dict[str, Any], threshold: int = 70) -> bool:
        overall = quality_data.get("overall_score", 0)
        if overall < threshold:
            return True

        ai_score = quality_data.get("ai_trace_analysis", {}).get("overall_ai_score", 100)
        if ai_score < 60:
            return True

        return False

    def build_revision_context(self, quality_data: dict[str, Any]) -> dict[str, Any]:
        weaknesses = quality_data.get("weaknesses", [])
        ai_patterns = quality_data.get("ai_trace_analysis", {}).get("detected_patterns", [])

        revision_hints = []
        for w in weaknesses:
            revision_hints.append(f"[{w.get('dimension', '')}] {w.get('suggestion', '')}")

        ai_fixes = []
        for p in ai_patterns:
            ai_fixes.append(f"替换「{p.get('pattern', '')}」为: {p.get('replacement_suggestion', '')}")

        return {
            "revision_hints": revision_hints,
            "ai_pattern_fixes": ai_fixes,
            "priority_dimension": quality_data.get("dimension_analysis", {}).get("weakest", {}).get("name", ""),
        }
