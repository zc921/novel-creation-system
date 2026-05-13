import re
import time
from typing import Any

from src.agents.base import BaseAgent
from src.models.schemas import AgentOutput
from src.utils.logger import get_logger


class ConsistencyCheckerAgent(BaseAgent):
    agent_id = "consistency_checker"
    agent_name = "一致性校验Agent"

    VALIDATION_DIMENSIONS = [
        "outline_coverage",
        "foreshadow_usage",
        "world_rule_conflict",
        "character_consistency",
        "timeline_logic",
        "setting_continuity",
    ]

    async def execute(self, context: dict[str, Any]) -> AgentOutput:
        start_time = time.perf_counter()

        try:
            content = context.get("content", "")
            chapter_outline = context.get("chapter_outline", {})
            character_setting = context.get("character_setting", {})
            world_setting = context.get("world_setting", {})
            previous_summary = context.get("previous_summary", "")
            foreshadows = context.get("foreshadows", [])

            if not content:
                return self._build_error_output("无内容可供校验", start_time)

            report = self._run_validation(
                content,
                chapter_outline,
                character_setting,
                world_setting,
                previous_summary,
                foreshadows,
            )

            total_score = self._calculate_total_score(report)
            passed = self._determine_pass(report)

            self.logger.info(
                "consistency_check_complete",
                total_score=total_score,
                passed=passed,
                issues_found=sum(len(r.get("issues", [])) for r in report.values()),
            )

            return self._build_output(
                status="success",
                data={
                    "report": report,
                    "total_score": total_score,
                    "passed": passed,
                    "dimension_scores": {dim: result["score"] for dim, result in report.items()},
                },
                metadata={"total_score": total_score, "passed": passed},
                start_time=start_time,
            )

        except Exception as e:
            self.logger.error("consistency_check_failed", error=str(e))
            return self._build_error_output(str(e), start_time)

    def _run_validation(
        self,
        content: str,
        chapter_outline: dict[str, Any],
        character_setting: dict[str, Any],
        world_setting: dict[str, Any],
        previous_summary: str,
        foreshadows: list[dict[str, Any]],
    ) -> dict[str, dict[str, Any]]:
        report: dict[str, dict[str, Any]] = {}
        report["outline_coverage"] = self._check_outline_coverage(content, chapter_outline)
        report["foreshadow_usage"] = self._check_foreshadow_usage(content, foreshadows)
        report["world_rule_conflict"] = self._check_world_rules(content, world_setting)
        report["character_consistency"] = self._check_character_consistency(content, character_setting)
        report["timeline_logic"] = self._check_timeline_logic(content, previous_summary)
        report["setting_continuity"] = self._check_setting_continuity(content, previous_summary)
        return report

    def _check_outline_coverage(self, content: str, outline: dict[str, Any]) -> dict[str, Any]:
        issues: list[str] = []
        score = 100.0

        summary = outline.get("summary", "")
        if summary:
            keywords = set(re.findall(r"[\u4e00-\u9fff]{2,4}", summary))
            if keywords:
                matched = sum(1 for kw in keywords if kw in content)
                coverage = matched / len(keywords)
                if coverage < 0.3:
                    issues.append(f"章纲关键词覆盖率仅{coverage:.0%}，内容可能偏离大纲")
                    score -= 30
                elif coverage < 0.5:
                    issues.append(f"章纲关键词覆盖率{coverage:.0%}，部分关键内容可能缺失")
                    score -= 15

        key_events = outline.get("key_events", [])
        for event in key_events:
            event_keywords = re.findall(r"[\u4e00-\u9fff]{2,4}", event)
            if event_keywords and not any(kw in content for kw in event_keywords):
                issues.append(f"章纲关键事件可能未体现：{event[:50]}")
                score -= 10

        return {"score": max(score, 0), "passed": score >= 60, "issues": issues}

    def _check_foreshadow_usage(
        self, content: str, foreshadows: list[dict[str, Any]]
    ) -> dict[str, Any]:
        issues: list[str] = []
        score = 100.0

        if not foreshadows:
            return {"score": 100, "passed": True, "issues": ["无伏笔记录"]}

        active_foreshadows = [f for f in foreshadows if not f.get("resolved")]
        for foreshadow in active_foreshadows:
            content_hint = foreshadow.get("content", "")
            if content_hint:
                keywords = re.findall(r"[\u4e00-\u9fff]{2,4}", content_hint)
                if keywords and not any(kw in content for kw in keywords):
                    issues.append(f"埋伏笔可能被遗忘：{content_hint[:50]}")

        return {"score": max(score, 0), "passed": score >= 70, "issues": issues}

    def _check_world_rules(self, content: str, world_setting: dict[str, Any]) -> dict[str, Any]:
        issues: list[str] = []
        score = 100.0

        if not world_setting:
            return {"score": 100, "passed": True, "issues": []}

        rules = world_setting.get("rules", [])
        if isinstance(rules, list):
            for rule in rules:
                rule_text = rule if isinstance(rule, str) else str(rule)
                negation_pattern = r"不可|不能|不会|禁止|绝对"
                if re.search(negation_pattern, rule_text):
                    rule_keywords = re.findall(r"[\u4e00-\u9fff]{2,4}", rule_text)
                    negated_keywords = [kw for kw in rule_keywords if len(kw) >= 2][:3]
                    for kw in negated_keywords:
                        if kw in content:
                            neg_context_start = max(0, content.index(kw) - 30)
                            neg_context = content[neg_context_start:content.index(kw) + len(kw) + 30]
                            if any(word in neg_context for word in ["可以", "能够", "允许", "成功"]):
                                issues.append(f"可能违反世界观规则：'{rule_text[:40]}' — 在文中发现'{kw}'与肯定语境共现")
                                score -= 15

        power_system = world_setting.get("power_system", {})
        if power_system and isinstance(power_system, dict):
            levels = power_system.get("levels", power_system.get("level_system", []))
            if levels:
                score += 0

        return {"score": max(score, 0), "passed": score >= 70, "issues": issues}

    def _check_character_consistency(
        self, content: str, character_setting: dict[str, Any]
    ) -> dict[str, Any]:
        issues: list[str] = []
        score = 100.0

        main_chars = character_setting.get("main_characters", [])
        if not main_chars:
            return {"score": 100, "passed": True, "issues": []}

        dialogue_pattern = re.compile('[\u201c\u300c](.*?)[\u201d\u300d]')
        dialogues = dialogue_pattern.findall(content)

        death_chars = []
        for char in main_chars:
            name = char.get("name", "")
            if not name:
                continue
            status = char.get("status", "")
            if status in ["死亡", "dead", "deceased", "已故"]:
                death_chars.append(name)
                if name in content:
                    content_before = content[:content.index(name)]
                    if any(verb in content_before[-50:] for verb in ["说", "道", "笑", "走", "跑", "回答"]):
                        issues.append(f"已故角色'{name}'可能出现在行动场景中")
                        score -= 20

        gender_map: dict[str, str] = {}
        for char in main_chars:
            name = char.get("name", "")
            gender = char.get("gender", "")
            if name and gender:
                gender_map[name] = gender

        # Check gender pronoun consistency
        male_pronouns = ["他", "他的", "先生", "公子", "少年"]
        female_pronouns = ["她", "她的", "小姐", "姑娘", "少女"]
        for name, gender in gender_map.items():
            if gender in ("男", "male"):
                for pronoun in female_pronouns:
                    if pronoun in content:
                        # Check if the pronoun appears near the character name
                        name_pos = content.find(name)
                        pronoun_pos = content.find(pronoun)
                        if name_pos != -1 and pronoun_pos != -1 and abs(name_pos - pronoun_pos) < 50:
                            issues.append(f"角色'{name}'性别为男，但附近出现女性代词'{pronoun}'")
                            score -= 10
            elif gender in ("女", "female"):
                for pronoun in male_pronouns:
                    if pronoun in content:
                        name_pos = content.find(name)
                        pronoun_pos = content.find(pronoun)
                        if name_pos != -1 and pronoun_pos != -1 and abs(name_pos - pronoun_pos) < 50:
                            issues.append(f"角色'{name}'性别为女，但附近出现男性代词'{pronoun}'")
                            score -= 10

        return {"score": max(score, 0), "passed": score >= 70, "issues": issues}

    def _check_timeline_logic(self, content: str, previous_summary: str) -> dict[str, Any]:
        issues: list[str] = []
        score = 100.0

        time_markers = {
            "昨天": -1, "前天": -2, "去年": -365,
            "今天": 0, "此刻": 0, "现在": 0,
            "明天": 1, "后天": 2,
        }

        found_markers: list[tuple[str, int, int]] = []
        for marker, offset in time_markers.items():
            pos = content.find(marker)
            if pos != -1:
                found_markers.append((marker, offset, pos))

        found_markers.sort(key=lambda x: x[2])

        for i in range(len(found_markers) - 1):
            m1, o1, p1 = found_markers[i]
            m2, o2, p2 = found_markers[i + 1]
            if o1 > o2:
                issues.append(f"时间逻辑可能矛盾：'{m1}'(位{p1})出现在'{m2}'(位{p2})之前")
                score -= 10

        return {"score": max(score, 0), "passed": score >= 70, "issues": issues}

    def _check_setting_continuity(self, content: str, previous_summary: str) -> dict[str, Any]:
        issues: list[str] = []
        score = 100.0

        if not previous_summary:
            return {"score": 100, "passed": True, "issues": ["无前文摘要"]}

        location_keywords = re.findall(r"[\u4e00-\u9fff]{2,4}(?:殿|宫|院|府|城|镇|村|山|谷|洞|楼|阁|堂)", previous_summary)
        for loc in location_keywords[:5]:
            if loc in content:
                pass

        char_names = re.findall(r"[\u4e00-\u9fff]{2,4}(?:说道|道|笑|问|答)", previous_summary[:500])
        for name_pattern in char_names[:3]:
            name = name_pattern.replace("说道", "").replace("道", "").replace("笑", "").replace("问", "").replace("答", "")
            if len(name) >= 2 and name not in content and len(content) > 1000:
                issues.append(f"前文角色'{name}'在本章未出现")

        return {"score": max(score, 0), "passed": score >= 70, "issues": issues}

    def _calculate_total_score(self, report: dict[str, dict[str, Any]]) -> float:
        weights = {
            "outline_coverage": 0.25,
            "foreshadow_usage": 0.15,
            "world_rule_conflict": 0.20,
            "character_consistency": 0.20,
            "timeline_logic": 0.10,
            "setting_continuity": 0.10,
        }
        total = sum(
            report[dim]["score"] * weights.get(dim, 0.1)
            for dim in report
        )
        return round(total, 1)

    def _determine_pass(self, report: dict[str, dict[str, Any]]) -> bool:
        critical_dims = ["outline_coverage", "character_consistency", "world_rule_conflict"]
        for dim in critical_dims:
            if dim in report and not report[dim].get("passed", True):
                return False

        all_passed = all(r.get("passed", True) for r in report.values())
        return all_passed
