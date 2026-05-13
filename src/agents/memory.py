import json
import time
from collections import defaultdict
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from src.agents.base import BaseAgent
from src.config.prompts import MEMORY_SYSTEM_PROMPT, MEMORY_USER_TEMPLATE
from src.models.schemas import AgentOutput


class MemoryLayer(Enum):
    L1_SESSION = "session"
    L2_PROJECT = "project"
    L3_STRUCTURE = "structure"
    L4_CONSTITUTION = "constitution"


DISAMBIGUATION_PRIORITY = {
    MemoryLayer.L4_CONSTITUTION: 4,
    MemoryLayer.L3_STRUCTURE: 3,
    MemoryLayer.L2_PROJECT: 2,
    MemoryLayer.L1_SESSION: 1,
}


@dataclass
class SessionWorkingMemory:
    chapter_goal: str = ""
    scene_chain: list[str] = field(default_factory=list)
    opening_hook: str = ""
    cliffhanger_target: str = ""
    current_scene_state: str = ""
    active_characters: list[str] = field(default_factory=list)
    unresolved_conflicts: list[str] = field(default_factory=list)


@dataclass
class ForeshadowRecord:
    foreshadow_id: str = ""
    content: str = ""
    planted_in_chapter: int = 0
    expected_resolve_chapter: int = 0
    status: str = "planted"
    related_characters: list[str] = field(default_factory=list)


@dataclass
class CharacterFile:
    character_id: str = ""
    name: str = ""
    dramatica_archetype: str = ""
    worldview: str = ""
    goal: str = ""
    methodology: str = ""
    personal_issues: str = ""
    relationships: dict[str, str] = field(default_factory=dict)
    appearance: str = ""
    status: str = "alive"
    last_updated_chapter: int = 0


@dataclass
class WorldRule:
    rule_id: str = ""
    category: str = ""
    description: str = ""
    constraints: list[str] = field(default_factory=list)
    violations: list[str] = field(default_factory=list)


class FourLayerMemoryManager:
    def __init__(self) -> None:
        self.l1_session = SessionWorkingMemory()
        self.l2_project: dict[str, Any] = {
            "task_log": [],
            "chapter_summaries": {},
            "foreshadows": [],
            "character_state_history": defaultdict(list),
            "plot_continuity_notes": [],
        }
        self.l3_structure: dict[str, Any] = {
            "project_overview": {},
            "volume_plans": [],
            "stage_goals": [],
            "change_log": [],
        }
        self.l4_constitution: dict[str, Any] = {
            "world_rules": [],
            "character_files": {},
            "power_system": {},
            "worldview": {},
            "genre_conventions": [],
        }

    def update_l1(self, chapter_goal: str = "", **kwargs: Any) -> None:
        if chapter_goal:
            self.l1_session.chapter_goal = chapter_goal
        for key, value in kwargs.items():
            if hasattr(self.l1_session, key):
                setattr(self.l1_session, key, value)

    def add_scene_to_chain(self, scene_summary: str) -> None:
        self.l1_session.scene_chain.append(scene_summary)
        if len(self.l1_session.scene_chain) > 20:
            self.l1_session.scene_chain = self.l1_session.scene_chain[-20:]

    def add_foreshadow(self, record: ForeshadowRecord) -> None:
        self.l2_project["foreshadows"].append(record)

    def get_active_foreshadows(self) -> list[ForeshadowRecord]:
        return [f for f in self.l2_project["foreshadows"] if f.status == "planted"]

    def resolve_foreshadow(self, foreshadow_id: str, chapter: int) -> bool:
        for f in self.l2_project["foreshadows"]:
            if f.foreshadow_id == foreshadow_id:
                f.status = "resolved"
                return True
        return False

    def update_character_file(self, character_id: str, **kwargs: Any) -> None:
        if character_id not in self.l4_constitution["character_files"]:
            self.l4_constitution["character_files"][character_id] = CharacterFile(character_id=character_id)
        char_file = self.l4_constitution["character_files"][character_id]
        for key, value in kwargs.items():
            if hasattr(char_file, key):
                setattr(char_file, key, value)

    def add_world_rule(self, rule: WorldRule) -> None:
        self.l4_constitution["world_rules"].append(rule)

    def add_chapter_summary(self, chapter_num: int, summary: str) -> None:
        self.l2_project["chapter_summaries"][chapter_num] = summary

    def get_context_for_chapter(self, current_chapter: int) -> dict[str, Any]:
        recent_summaries: dict[int, str] = {}
        for ch_num, summary in sorted(self.l2_project["chapter_summaries"].items()):
            if current_chapter - 10 <= ch_num < current_chapter:
                recent_summaries[ch_num] = summary

        return {
            "l1_session": {
                "chapter_goal": self.l1_session.chapter_goal,
                "scene_chain": self.l1_session.scene_chain[-5:],
                "opening_hook": self.l1_session.opening_hook,
                "cliffhanger_target": self.l1_session.cliffhanger_target,
                "active_characters": self.l1_session.active_characters,
            },
            "l2_recent_summaries": recent_summaries,
            "l2_active_foreshadows": [
                {"id": f.foreshadow_id, "content": f.content, "planted_chapter": f.planted_in_chapter}
                for f in self.get_active_foreshadows()
            ],
            "l3_structure": self.l3_structure,
            "l4_constitution": {
                "world_rules": [{"category": r.category, "description": r.description} for r in self.l4_constitution["world_rules"]],
                "character_files": {
                    cid: {"name": cf.name, "archetype": cf.dramatica_archetype, "status": cf.status}
                    for cid, cf in self.l4_constitution["character_files"].items()
                },
                "power_system": self.l4_constitution["power_system"],
                "worldview": self.l4_constitution["worldview"],
            },
        }

    def disambiguate(self, conflict_layer: MemoryLayer, claim: str) -> tuple[bool, str]:
        return True, f"L{DISAMBIGUATION_PRIORITY[conflict_layer]}层级优先"


class MemoryAgent(BaseAgent):
    agent_id = "memory"
    agent_name = "记忆管理Agent"

    async def execute(self, context: dict[str, Any]) -> AgentOutput:
        start_time = time.perf_counter()

        try:
            chapter_title = context.get("chapter_title", "未命名章节")
            chapter_content = context.get("refined_content", "")
            previous_character_states = context.get("previous_character_states", {})
            previous_foreshadowing = context.get("previous_foreshadowing", {})
            world_setting = context.get("world_setting", {})
            character_setting = context.get("character_setting", {})

            user_prompt = MEMORY_USER_TEMPLATE.format(
                chapter_title=chapter_title,
                chapter_content=chapter_content[:6000],
                previous_character_states=self._format_states(previous_character_states),
                previous_foreshadowing=self._format_states(previous_foreshadowing),
                world_setting=self._format_setting(world_setting),
                character_setting=self._format_setting(character_setting),
            )

            self.logger.info("memory_start", chapter_title=chapter_title)

            raw_response = await self._call_llm(
                system_prompt=MEMORY_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                temperature=0.3,
                max_tokens=4096,
            )

            memory_data = self._parse_json_response(raw_response, self.MEMORY_FALLBACK)

            self._validate_memory(memory_data)

            self.logger.info(
                "memory_complete",
                character_count=len(memory_data.get("character_states", {})),
                warning_count=len(memory_data.get("consistency_warnings", [])),
            )

            return self._build_output(
                status="success",
                data={"memory": memory_data},
                metadata={
                    "character_tracked": len(memory_data.get("character_states", {})),
                    "active_foreshadowing": len(
                        memory_data.get("plot_threads", {}).get("active_foreshadowing", [])
                    ),
                    "consistency_warnings": len(memory_data.get("consistency_warnings", [])),
                    "world_changes": len(memory_data.get("world_state_changes", [])),
                },
                start_time=start_time,
            )

        except Exception as e:
            self.logger.error("memory_failed", error=str(e))
            return self._build_error_output(str(e), start_time)

    MEMORY_FALLBACK = {
        "chapter_summary": "解析失败",
        "character_states": {},
        "plot_threads": {"active_foreshadowing": [], "resolved_foreshadowing": []},
        "world_state_changes": [],
        "new_details": [],
        "consistency_warnings": [],
        "next_chapter_notes": {
            "continuation_points": [],
            "character_states_to_maintain": [],
            "tension_level": 5,
        },
    }

    def _format_states(self, data: Any) -> str:
        if not data:
            return "暂无历史数据"
        if isinstance(data, dict):
            return json.dumps(data, ensure_ascii=False, indent=2)
        return str(data)

    def _validate_memory(self, memory_data: dict[str, Any]) -> list[str]:
        issues = []
        critical_warnings = memory_data.get("consistency_warnings", [])
        for warning in critical_warnings:
            if warning.get("severity") == "critical":
                issues.append(f"严重矛盾预警: {warning.get('description', '')}")
                self.logger.warning(
                    "critical_consistency_warning",
                    description=warning.get("description", ""),
                    location=warning.get("location", ""),
                )
        return issues

    def format_character_states_for_writer(self, memory_data: dict[str, Any]) -> str:
        states = memory_data.get("character_states", {})
        if not states:
            return "暂无角色状态历史"

        parts = []
        for name, state in states.items():
            lines = [f"【{name}】"]
            if state.get("location"):
                lines.append(f"  位置: {state['location']}")
            if state.get("emotional_state"):
                lines.append(f"  情绪: {state['emotional_state']}")
            if state.get("physical_state"):
                lines.append(f"  身体: {state['physical_state']}")
            if state.get("ability_status"):
                lines.append(f"  能力: {state['ability_status']}")
            if state.get("unresolved_conflicts"):
                lines.append(f"  未解冲突: {', '.join(state['unresolved_conflicts'])}")
            parts.append("\n".join(lines))

        return "\n".join(parts)

    def format_foreshadowing_for_writer(self, memory_data: dict[str, Any]) -> str:
        threads = memory_data.get("plot_threads", {})
        active = threads.get("active_foreshadowing", [])
        if not active:
            return "暂无活跃伏笔"

        parts = ["当前活跃伏笔："]
        for foreshadow in active:
            parts.append(
                f"  - [{foreshadow.get('id', '?')}] {foreshadow.get('description', '')} "
                f"(预期回收: {foreshadow.get('expected_payoff', '待定')})"
            )
        return "\n".join(parts)
