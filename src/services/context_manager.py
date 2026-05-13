from typing import Any
from dataclasses import dataclass, field
from src.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class ChapterContext:
    chapter_index: int
    chapter_outline: dict[str, Any]
    raw_content: str | None = None
    refined_content: str | None = None
    final_content: str | None = None
    review_result: dict[str, Any] | None = None
    quality_report: dict[str, Any] | None = None
    memory_snapshot: dict[str, Any] | None = None
    script_data: dict[str, Any] | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


class ContextManager:
    def __init__(self):
        self._contexts: dict[str, dict[str, Any]] = {}
        self._chapter_contexts: dict[str, list[ChapterContext]] = {}
        self._memory_states: dict[str, dict[str, Any]] = {}

    def initialize_context(
        self,
        workflow_id: str,
        project_id: str,
        base_context: dict[str, Any],
    ) -> None:
        self._contexts[workflow_id] = {
            "project_id": project_id,
            "base_context": base_context,
            "chapters": [],
            "results": {},
            "metadata": {},
        }
        self._chapter_contexts[workflow_id] = []
        self._memory_states[workflow_id] = {}

    def get_context(self, workflow_id: str) -> dict[str, Any] | None:
        return self._contexts.get(workflow_id)

    def update_context(
        self,
        workflow_id: str,
        key: str,
        value: Any,
    ) -> None:
        if workflow_id in self._contexts:
            self._contexts[workflow_id][key] = value

    def add_chapter_context(
        self,
        workflow_id: str,
        chapter_context: ChapterContext,
    ) -> None:
        if workflow_id not in self._chapter_contexts:
            self._chapter_contexts[workflow_id] = []
        self._chapter_contexts[workflow_id].append(chapter_context)

        if workflow_id in self._contexts:
            self._contexts[workflow_id]["chapters"].append(chapter_context)

    def get_chapter_context(
        self,
        workflow_id: str,
        chapter_index: int,
    ) -> ChapterContext | None:
        chapters = self._chapter_contexts.get(workflow_id, [])
        if 0 <= chapter_index < len(chapters):
            return chapters[chapter_index]
        return None

    def get_all_chapters(self, workflow_id: str) -> list[ChapterContext]:
        return self._chapter_contexts.get(workflow_id, [])

    def update_memory_state(
        self,
        workflow_id: str,
        memory_state: dict[str, Any],
    ) -> None:
        self._memory_states[workflow_id] = memory_state
        if workflow_id in self._contexts:
            self._contexts[workflow_id]["memory_state"] = memory_state

    def get_memory_state(self, workflow_id: str) -> dict[str, Any]:
        return self._memory_states.get(workflow_id, {})

    def build_chapter_context(
        self,
        workflow_id: str,
        chapter_index: int,
        chapter_outline: dict[str, Any],
        additional_context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        context = self._contexts.get(workflow_id, {})
        base_context = context.get("base_context", {})
        memory_state = self._memory_states.get(workflow_id, {})

        character_states = self._format_character_states(memory_state)

        previous_summary = self._get_previous_summary(workflow_id, chapter_index)

        chapter_context = {
            **base_context,
            "chapter_outline": chapter_outline,
            "previous_summary": previous_summary,
            "character_states": character_states,
            "memory_state": memory_state,
            "chapter_index": chapter_index,
        }

        if additional_context:
            chapter_context.update(additional_context)

        return chapter_context

    def _format_character_states(self, memory_state: dict[str, Any]) -> str:
        if not memory_state:
            return "暂无角色状态历史"

        states = memory_state.get("character_states", {})
        if not states:
            return "暂无角色状态历史"

        parts = []
        for name, state in states.items():
            lines = [f"【{name}】"]
            if isinstance(state, dict):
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

    def _get_previous_summary(
        self,
        workflow_id: str,
        chapter_index: int,
    ) -> str:
        chapters = self._chapter_contexts.get(workflow_id, [])
        if not chapters or chapter_index == 0:
            return "无前序章节"

        previous_chapter = chapters[chapter_index - 1]
        outline = previous_chapter.chapter_outline
        title = outline.get("title", "")
        summary = outline.get("summary", "")

        if previous_chapter.final_content:
            content_preview = previous_chapter.final_content[:200]
            return f"上一章「{title}」: {summary}\n内容预览: {content_preview}..."

        return f"上一章「{title}」: {summary}"

    def clear_context(self, workflow_id: str) -> None:
        self._contexts.pop(workflow_id, None)
        self._chapter_contexts.pop(workflow_id, None)
        self._memory_states.pop(workflow_id, None)

    def get_context_summary(self, workflow_id: str) -> dict[str, Any]:
        context = self._contexts.get(workflow_id, {})
        chapters = self._chapter_contexts.get(workflow_id, [])

        return {
            "workflow_id": workflow_id,
            "project_id": context.get("project_id"),
            "total_chapters": len(chapters),
            "completed_chapters": len([c for c in chapters if c.final_content]),
            "has_memory_state": bool(self._memory_states.get(workflow_id)),
        }


context_manager = ContextManager()
