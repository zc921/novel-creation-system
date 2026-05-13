import json
import time
from typing import Any

from src.agents.base import BaseAgent
from src.config.prompts import COMPLIANCE_SYSTEM_PROMPT, REVIEWER_SYSTEM_PROMPT, REVIEWER_USER_TEMPLATE
from src.models.schemas import AgentOutput, ReviewDecision


class ReviewerAgent(BaseAgent):
    agent_id = "reviewer"
    agent_name = "审核Agent"

    CONSISTENCY_FALLBACK = {
        "overall_score": 70,
        "character_check": {"passed": True, "issues": []},
        "plot_check": {"passed": True, "issues": []},
        "world_check": {"passed": True, "issues": []},
        "timeline_check": {"passed": True, "issues": []},
    }

    COMPLIANCE_FALLBACK = {
        "passed": True,
        "risk_level": "unknown",
        "violations": [],
        "overall_comment": "合规审核异常，建议人工复核",
    }

    async def execute(self, context: dict[str, Any]) -> AgentOutput:
        start_time = time.perf_counter()

        try:
            refined_chapter = context.get("refined_content", "")
            outline = context.get("outline", {})
            character_setting = context.get("character_setting", {})
            world_setting = context.get("world_setting", {})
            chapter_outline = context.get("chapter_outline", {})
            retry_count = context.get("retry_count", 0)

            self.logger.info("reviewer_start", retry_count=retry_count)

            consistency_result = await self._consistency_review(
                refined_chapter=refined_chapter,
                outline=outline,
                character_setting=character_setting,
                world_setting=world_setting,
                chapter_outline=chapter_outline,
            )

            compliance_result = await self._compliance_review(refined_chapter)

            final_status = self._determine_final_status(consistency_result, compliance_result)

            review_result = {
                "status": final_status.value,
                "consistency_report": consistency_result,
                "compliance_report": compliance_result,
            }

            if final_status != ReviewDecision.PASSED:
                review_result["revision_instructions"] = self._build_revision_instructions(
                    consistency_result, compliance_result, final_status
                )

            self.logger.info("reviewer_complete", status=final_status.value)

            return self._build_output(
                status="success",
                data={"review_result": review_result},
                metadata={
                    "consistency_score": consistency_result.get("overall_score", 0),
                    "compliance_level": compliance_result.get("risk_level", "unknown"),
                    "final_decision": final_status.value,
                },
                start_time=start_time,
            )

        except Exception as e:
            self.logger.error("reviewer_failed", error=str(e))
            return self._build_error_output(str(e), start_time)

    async def _consistency_review(
        self,
        refined_chapter: str,
        outline: dict[str, Any],
        character_setting: dict[str, Any],
        world_setting: dict[str, Any],
        chapter_outline: dict[str, Any],
    ) -> dict[str, Any]:
        user_prompt = REVIEWER_USER_TEMPLATE.format(
            refined_chapter=refined_chapter[:6000],
            outline=json.dumps(outline, ensure_ascii=False, indent=2)[:2000],
            character_setting=json.dumps(character_setting, ensure_ascii=False, indent=2)[:2000],
            world_setting=json.dumps(world_setting, ensure_ascii=False, indent=2)[:1000],
            chapter_outline=json.dumps(chapter_outline, ensure_ascii=False, indent=2)[:1000],
        )

        try:
            raw = await self._call_llm(
                system_prompt=REVIEWER_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                temperature=0.3,
                max_tokens=4096,
            )
            return self._parse_json_response(raw, self.CONSISTENCY_FALLBACK)
        except Exception as e:
            self.logger.warning("consistency_review_fallback", error=str(e))
            return self.CONSISTENCY_FALLBACK

    async def _compliance_review(self, content: str) -> dict[str, Any]:
        messages = [
            {"role": "system", "content": COMPLIANCE_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"请审核以下内容的合规性：\n\n{content[:6000]}",
            },
        ]

        try:
            raw = await self.llm.generate(
                messages=messages,
                temperature=0.2,
                max_tokens=2048,
            )
            return self._parse_json_response(raw, self.COMPLIANCE_FALLBACK)
        except Exception as e:
            self.logger.warning("compliance_review_fallback", error=str(e))
            return self.COMPLIANCE_FALLBACK

    def _determine_final_status(
        self, consistency: dict[str, Any], compliance: dict[str, Any]
    ) -> ReviewDecision:
        if not compliance.get("passed", True):
            risk_level = compliance.get("risk_level", "high")
            if risk_level in ("critical", "high"):
                return ReviewDecision.REJECTED
            violations = compliance.get("violations", [])
            p0_violations = [v for v in violations if v.get("severity") == "P0"]
            if p0_violations:
                return ReviewDecision.REJECTED

        consistency_score = consistency.get("overall_score", 100)
        if consistency_score < 60:
            return ReviewDecision.REVISION_NEEDED

        all_checks = [
            consistency.get("character_check", {}).get("passed", True),
            consistency.get("plot_check", {}).get("passed", True),
            consistency.get("world_check", {}).get("passed", True),
            consistency.get("timeline_check", {}).get("passed", True),
        ]
        if not all(all_checks):
            return ReviewDecision.REVISION_NEEDED

        return ReviewDecision.PASSED

    def _build_revision_instructions(
        self,
        consistency: dict[str, Any],
        compliance: dict[str, Any],
        status: ReviewDecision,
    ) -> dict[str, Any]:
        target_agent = "writer" if status == ReviewDecision.REJECTED else "humanizer"

        specific_requirements = []
        priority_fixes = []

        for check_name in ["character_check", "plot_check", "world_check", "timeline_check"]:
            check_result = consistency.get(check_name, {})
            if not check_result.get("passed", True):
                for issue in check_result.get("issues", []):
                    specific_requirements.append(
                        f"[{check_name}] {issue.get('description', '')}"
                    )
                    if issue.get("severity") == "high":
                        priority_fixes.append(issue.get("description", ""))

        violations = compliance.get("violations", [])
        for v in violations:
            specific_requirements.append(f"[合规-{v.get('type', '')}] {v.get('description', '')}")
            priority_fixes.append(v.get("suggestion", ""))

        return {
            "target_agent": target_agent,
            "specific_requirements": specific_requirements,
            "priority_fixes": priority_fixes,
        }
