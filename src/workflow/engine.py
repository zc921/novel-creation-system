import asyncio
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from src.agents import AGENT_REGISTRY, BaseAgent
from src.config import settings
from src.models.schemas import AgentOutput, ReviewDecision
from src.services.context_manager import ContextManager, ChapterContext
from src.utils.exceptions import (
    AgentExecutionError,
    WorkflowException,
    error_handler,
)
from src.utils.logger import get_logger

logger = get_logger(__name__)


class WorkflowStep(str, Enum):
    PLANNING = "planning"
    ARCHITECTING = "architecting"
    WRITING = "writing"
    HUMANIZING = "humanizing"
    REVIEWING = "reviewing"
    ADAPTING = "adapting"
    EDITING = "editing"
    MEMORY_TRACKING = "memory_tracking"
    QUALITY_AUDIT = "quality_audit"


class WorkflowStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class WorkflowContext:
    project_id: str
    user_instruction: str
    custom_prompt: str | None = None
    writer_prompt: str | None = None
    humanizer_prompt: str | None = None
    script_format: str = "web_drama"
    genre: str = "fantasy"
    enable_memory: bool = True
    enable_quality: bool = True
    quality_threshold: int = 70
    max_quality_retry: int = 2
    memory_state: dict[str, Any] = field(default_factory=dict)
    revision_history: list[dict[str, Any]] = field(default_factory=list)

    def to_base_context(self) -> dict[str, Any]:
        return {
            "user_instruction": self.user_instruction,
            "custom_prompt": self.custom_prompt,
            "project_id": self.project_id,
        }

    def get_character_states(self) -> str:
        memory = self.memory_state
        if not memory:
            return "暂无角色状态历史"

        states = memory.get("character_states", {})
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


class WorkflowEngine:
    def __init__(self) -> None:
        self._agents: dict[str, BaseAgent] = {}
        self._active_workflows: dict[str, dict[str, Any]] = {}
        self._checkpoints: dict[str, dict[str, Any]] = {}
        self._max_concurrent = settings.max_concurrent_users
        self._semaphore = asyncio.Semaphore(self._max_concurrent)
        self._queue: asyncio.Queue = asyncio.Queue()
        self._running_count = 0
        self._context_manager = ContextManager()
        self._initialize_agents()

    def _initialize_agents(self) -> None:
        for agent_id, agent_class in AGENT_REGISTRY.items():
            self._agents[agent_id] = agent_class()

    async def execute_workflow(
        self,
        workflow_id: str,
        project_id: str,
        user_instruction: str,
        custom_prompt: str | None = None,
        writer_prompt: str | None = None,
        humanizer_prompt: str | None = None,
        script_format: str = "web_drama",
        config: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        acquired = self._semaphore.acquire()
        try:
            await asyncio.wait_for(acquired, timeout=5.0)
        except asyncio.TimeoutError:
            return {"status": "rejected", "error": "系统繁忙，请稍后重试"}

        self._running_count += 1
        workflow_state = {
            "id": workflow_id,
            "project_id": project_id,
            "status": WorkflowStatus.RUNNING,
            "current_step": WorkflowStep.PLANNING,
            "progress": 0.0,
            "results": {},
            "errors": [],
            "start_time": time.time(),
            "memory_state": {},
            "revision_history": [],
        }
        self._active_workflows[workflow_id] = workflow_state

        # Initialize context manager for this workflow
        self._context_manager.initialize_context(
            workflow_id=workflow_id,
            project_id=project_id,
            base_context={"user_instruction": user_instruction, "custom_prompt": custom_prompt, "project_id": project_id},
        )

        config = config or {}
        workflow_context = WorkflowContext(
            project_id=project_id,
            user_instruction=user_instruction,
            custom_prompt=custom_prompt,
            writer_prompt=writer_prompt,
            humanizer_prompt=humanizer_prompt,
            script_format=script_format,
            genre=config.get("genre", "fantasy"),
            enable_memory=config.get("enable_memory_tracking", True),
            enable_quality=config.get("enable_quality_audit", True),
            quality_threshold=config.get("quality_threshold", 70),
            max_quality_retry=config.get("max_quality_retry", 2),
        )

        try:
            result = await self._run_pipeline(
                workflow_state=workflow_state,
                workflow_context=workflow_context,
            )
            workflow_state["status"] = WorkflowStatus.COMPLETED
            workflow_state["progress"] = 1.0
            return result

        except asyncio.CancelledError:
            workflow_state["status"] = WorkflowStatus.CANCELLED
            return {"status": "cancelled"}

        except Exception as e:
            logger.error("workflow_failed", workflow_id=workflow_id, error=str(e))
            workflow_state["status"] = WorkflowStatus.FAILED
            workflow_state["errors"].append(str(e))
            
            self.save_checkpoint(
                workflow_id=workflow_id,
                step=workflow_state.get("current_step", "unknown"),
                chapter_index=workflow_state.get("current_chapter", 0),
                data={
                    "results": workflow_state.get("results", {}),
                    "memory_state": workflow_context.memory_state,
                    "user_instruction": workflow_context.user_instruction,
                    "custom_prompt": workflow_context.custom_prompt,
                    "writer_prompt": workflow_context.writer_prompt,
                    "humanizer_prompt": workflow_context.humanizer_prompt,
                    "script_format": workflow_context.script_format,
                    "genre": workflow_context.genre,
                    "enable_memory": workflow_context.enable_memory,
                    "enable_quality": workflow_context.enable_quality,
                    "quality_threshold": workflow_context.quality_threshold,
                    "max_quality_retry": workflow_context.max_quality_retry,
                    **workflow_state.get("checkpoint_chapter_data", {}),
                }
            )
            
            return {"status": "failed", "error": str(e), "checkpoint_saved": True}

        finally:
            self._running_count -= 1
            self._semaphore.release()
            self._active_workflows.pop(workflow_id, None)
            self._context_manager.clear_context(workflow_id)

    async def _run_pipeline(
        self,
        workflow_state: dict[str, Any],
        workflow_context: WorkflowContext,
    ) -> dict[str, Any]:
        project_id = workflow_context.project_id
        base_context = workflow_context.to_base_context()

        results: dict[str, Any] = {}

        # ── Step 1: 策划 ──
        self._update_step(workflow_state, WorkflowStep.PLANNING, 0.05)
        planner_output = await self._execute_agent(
            "planner", {**base_context, "genre": workflow_context.genre}
        )
        if planner_output.status == "error":
            raise RuntimeError(f"策划Agent执行失败: {planner_output.data.get('error')}")
        results["outline"] = planner_output.data.get("outline", {})

        # ── Step 2: 架构 ──
        self._update_step(workflow_state, WorkflowStep.ARCHITECTING, 0.15)
        architect_output = await self._execute_agent(
            "architect", {**base_context, "outline": results["outline"]}
        )
        if architect_output.status == "error":
            raise RuntimeError(f"架构Agent执行失败: {architect_output.data.get('error')}")
        results["settings"] = architect_output.data.get("settings", {})

        # ── Step 3-8: 逐章处理（增强流水线） ──
        chapter_outlines = self._extract_chapter_outlines(results["settings"])
        total_chapters = len(chapter_outlines)
        results["chapters"] = []
        results["scripts"] = []
        results["quality_reports"] = []
        results["memory_snapshots"] = []

        for idx, chapter_outline in enumerate(chapter_outlines):
            workflow_state["current_chapter"] = idx
            chapter_progress_base = 0.2 + (idx / max(total_chapters, 1)) * 0.6

            previous_summary = self._get_previous_summary(results["chapters"])
            character_states = workflow_context.get_character_states()

            chapter_context = {
                **base_context,
                "settings": results["settings"],
                "outline": results["outline"],
                "chapter_outline": chapter_outline,
                "previous_summary": previous_summary,
                "writer_prompt": workflow_context.writer_prompt or "",
                "humanizer_prompt": workflow_context.humanizer_prompt or "",
                "character_setting": results["settings"].get("character_setting", {}),
                "world_setting": results["settings"].get("world_setting", {}),
                "scene_setting": results["settings"].get("scene_setting", {}),
                "character_states": character_states,
            }

            chapter_result = await self._process_chapter_enhanced(
                workflow_state=workflow_state,
                workflow_context=workflow_context,
                chapter_context=chapter_context,
                chapter_index=idx,
                total_chapters=total_chapters,
                chapter_progress_base=chapter_progress_base,
            )

            if chapter_result:
                results["chapters"].append(chapter_result["chapter"])
                if chapter_result.get("script"):
                    results["scripts"].append(chapter_result["script"])
                if chapter_result.get("quality_report"):
                    results["quality_reports"].append(chapter_result["quality_report"])
                if chapter_result.get("memory_snapshot"):
                    results["memory_snapshots"].append(chapter_result["memory_snapshot"])

                # Track chapter in context manager
                self._context_manager.add_chapter_context(
                    workflow_id=workflow_state["id"],
                    chapter_context=ChapterContext(
                        chapter_index=idx,
                        chapter_outline=chapter_outline,
                        raw_content=chapter_result["chapter"].get("raw_content"),
                        refined_content=chapter_result["chapter"].get("refined_content"),
                        final_content=chapter_result["chapter"].get("final_content"),
                        review_result=chapter_result["chapter"].get("review_result"),
                        quality_report=chapter_result.get("quality_report"),
                        memory_snapshot=chapter_result.get("memory_snapshot"),
                        script_data=chapter_result.get("script"),
                    ),
                )

                # Update memory state in context manager
                if chapter_result.get("memory_snapshot"):
                    self._context_manager.update_memory_state(
                        workflow_id=workflow_state["id"],
                        memory_state=chapter_result["memory_snapshot"],
                    )

        # ── Step 9: 编辑评估 ──
        self._update_step(workflow_state, WorkflowStep.EDITING, 0.9)
        editor_output = await self._execute_agent(
            "editor",
            {
                **base_context,
                "final_chapters": results["chapters"],
                "final_scripts": results["scripts"],
                "outline": results["outline"],
                "genre": workflow_context.genre,
            },
        )
        results["evaluation"] = editor_output.data.get("evaluation", {})

        self._update_step(workflow_state, WorkflowStep.EDITING, 1.0)
        return {"status": "completed", "results": results}

    async def _process_chapter_enhanced(
        self,
        workflow_state: dict[str, Any],
        workflow_context: WorkflowContext,
        chapter_context: dict[str, Any],
        chapter_index: int,
        total_chapters: int,
        chapter_progress_base: float,
        resume_from_step: str | None = None,
        checkpoint_data: dict[str, Any] | None = None,
    ) -> dict[str, Any] | None:
        max_retry = settings.compliance_max_retry
        checkpoint_data = checkpoint_data or {}

        for retry in range(max_retry + 1):
            # ── 写手Agent ──
            if resume_from_step and resume_from_step in (
                WorkflowStep.HUMANIZING.value,
                WorkflowStep.REVIEWING.value,
                WorkflowStep.QUALITY_AUDIT.value,
                WorkflowStep.MEMORY_TRACKING.value,
                WorkflowStep.ADAPTING.value,
            ):
                raw_content = checkpoint_data.get("raw_content", "")
                if not raw_content:
                    logger.warning("checkpoint_missing_raw_content", chapter_index=chapter_index)
                    resume_from_step = None
                    continue
            else:
                self._update_step(
                    workflow_state, WorkflowStep.WRITING, chapter_progress_base
                )
                writer_output = await self._execute_agent("writer", chapter_context)

            if not (resume_from_step and resume_from_step in (
                WorkflowStep.HUMANIZING.value,
                WorkflowStep.REVIEWING.value,
                WorkflowStep.QUALITY_AUDIT.value,
                WorkflowStep.MEMORY_TRACKING.value,
                WorkflowStep.ADAPTING.value,
            )):
                if writer_output.status == "error":
                    logger.warning("writer_failed_chapter", chapter_index=chapter_index, error=writer_output.data.get("error"))
                    if retry < max_retry:
                        continue
                    return None
                raw_content = writer_output.data.get("raw_content", "")

            # ── 去AI味Agent ──
            if resume_from_step and resume_from_step in (
                WorkflowStep.REVIEWING.value,
                WorkflowStep.QUALITY_AUDIT.value,
                WorkflowStep.MEMORY_TRACKING.value,
                WorkflowStep.ADAPTING.value,
            ):
                refined_content = checkpoint_data.get("refined_content", raw_content)
            else:
                self._update_step(
                    workflow_state, WorkflowStep.HUMANIZING, chapter_progress_base + 0.05
                )
                humanizer_output = await self._execute_agent(
                    "humanizer",
                    {
                        **chapter_context,
                        "raw_content": raw_content,
                    },
                )

                if humanizer_output.status == "error":
                    refined_content = raw_content
                else:
                    refined_content = humanizer_output.data.get("refined_content", raw_content)

            # Clear resume_from_step after the first iteration so retries run the full pipeline
            resume_from_step = None

            # Track intermediate data for checkpoint saving
            workflow_state["checkpoint_chapter_data"] = {
                "raw_content": raw_content,
                "refined_content": refined_content,
            }

            # ── 审核Agent（增强版：含Dramatica一致性 + 文学质量） ──
            self._update_step(
                workflow_state, WorkflowStep.REVIEWING, chapter_progress_base + 0.08
            )
            reviewer_output = await self._execute_agent(
                "reviewer",
                {
                    **chapter_context,
                    "refined_content": refined_content,
                    "retry_count": retry,
                },
            )

            review_result = reviewer_output.data.get("review_result", {})
            review_status = review_result.get("status", "passed")

            if review_status == ReviewDecision.PASSED.value:
                chapter_data = {
                    "chapter_number": chapter_index + 1,
                    "chapter_outline": chapter_context["chapter_outline"],
                    "raw_content": raw_content,
                    "refined_content": refined_content,
                    "final_content": refined_content,
                    "review_result": review_result,
                    "word_count": len(refined_content),
                }

                # ── 并行执行：质量审计 + 记忆管理 + 改编Agent ──
                self._update_step(
                    workflow_state, WorkflowStep.QUALITY_AUDIT, chapter_progress_base + 0.09
                )

                quality_task = None
                memory_task = None
                adapter_task = None

                if workflow_context.enable_quality:
                    quality_task = self._execute_agent(
                        "quality",
                        {
                            **chapter_context,
                            "refined_content": refined_content,
                        },
                    )

                if workflow_context.enable_memory:
                    memory_task = self._execute_agent(
                        "memory",
                        {
                            "chapter_title": chapter_context["chapter_outline"].get("title", ""),
                            "refined_content": refined_content,
                            "previous_character_states": workflow_context.memory_state.get("character_states", {}),
                            "previous_foreshadowing": workflow_context.memory_state.get("plot_threads", {}),
                            "world_setting": chapter_context.get("world_setting", {}),
                            "character_setting": chapter_context.get("character_setting", {}),
                        },
                    )

                adapter_task = self._execute_agent(
                    "adapter",
                    {
                        **chapter_context,
                        "approved_content": refined_content,
                        "script_format": workflow_context.script_format,
                    },
                )

                tasks = []
                task_names = []
                if quality_task:
                    tasks.append(quality_task)
                    task_names.append("quality")
                if memory_task:
                    tasks.append(memory_task)
                    task_names.append("memory")
                if adapter_task:
                    tasks.append(adapter_task)
                    task_names.append("adapter")

                results_list = await asyncio.gather(*tasks, return_exceptions=True)

                quality_report = None
                memory_snapshot = None
                adapter_output = None

                for i, result in enumerate(results_list):
                    task_name = task_names[i]
                    if isinstance(result, Exception):
                        logger.error(f"{task_name}_task_failed", chapter_index=chapter_index, error=str(result))
                    elif task_name == "quality":
                        quality_output = result
                        if quality_output.status != "error":
                            quality_report = quality_output.data.get("quality_report", {})
                            quality_agent = self._agents.get("quality")
                            if quality_agent and hasattr(quality_agent, "should_retry"):
                                if quality_agent.should_retry(quality_report, workflow_context.quality_threshold) and retry < workflow_context.max_quality_retry:
                                    logger.info(
                                        "quality_below_threshold_retrying",
                                        chapter_index=chapter_index,
                                        score=quality_report.get("overall_score", 0),
                                        threshold=workflow_context.quality_threshold,
                                    )
                                    revision_ctx = quality_agent.build_revision_context(quality_report)
                                    chapter_context["quality_revision_hints"] = revision_ctx.get("revision_hints", [])
                                    continue
                    elif task_name == "memory":
                        memory_output = result
                        if memory_output.status != "error":
                            memory_snapshot = memory_output.data.get("memory", {})
                            workflow_context.memory_state = memory_snapshot
                    elif task_name == "adapter":
                        adapter_output = result

                script_data = None
                if adapter_output is not None and adapter_output.status != "error":
                    script_data = {
                        "chapter_number": chapter_index + 1,
                        "script_format": workflow_context.script_format,
                        **adapter_output.data,
                    }

                return {
                    "chapter": chapter_data,
                    "script": script_data,
                    "quality_report": quality_report,
                    "memory_snapshot": memory_snapshot,
                }

            elif review_status == ReviewDecision.REJECTED.value:
                instructions = review_result.get("revision_instructions", {})
                logger.warning(
                    "chapter_rejected",
                    chapter_index=chapter_index,
                    retry=retry,
                    reasons=instructions.get("specific_requirements", []),
                )
                workflow_state["revision_history"].append({
                    "chapter_index": chapter_index,
                    "retry": retry,
                    "decision": "rejected",
                    "reasons": instructions.get("specific_requirements", []),
                })
                continue

            else:
                instructions = review_result.get("revision_instructions", {})
                logger.info(
                    "chapter_revision_needed",
                    chapter_index=chapter_index,
                    retry=retry,
                )
                workflow_state["revision_history"].append({
                    "chapter_index": chapter_index,
                    "retry": retry,
                    "decision": "revision_needed",
                    "reasons": instructions.get("specific_requirements", []),
                })
                continue

        logger.error("chapter_max_retry_exceeded", chapter_index=chapter_index)
        return None

    async def _execute_agent(self, agent_id: str, context: dict[str, Any]) -> AgentOutput:
        agent = self._agents.get(agent_id)
        if not agent:
            return AgentOutput(
                agent_id=agent_id, status="error",
                data={"error": f"Agent {agent_id} not found"},
            )
        try:
            return await agent.execute(context)
        except Exception as e:
            logger.error("agent_execution_error", agent_id=agent_id, error=str(e))
            
            workflow_error = AgentExecutionError(
                agent_id=agent_id,
                message=str(e),
                details={"context_keys": list(context.keys())},
            )
            
            error_result = await error_handler.handle_error(workflow_error, context)
            
            return AgentOutput(
                agent_id=agent_id, status="error",
                data={"error": str(e), "error_details": error_result},
            )

    def _update_step(
        self, workflow_state: dict[str, Any], step: WorkflowStep, progress: float
    ) -> None:
        workflow_state["current_step"] = step.value
        workflow_state["progress"] = min(progress, 1.0)

    def save_checkpoint(
        self,
        workflow_id: str,
        step: str,
        chapter_index: int,
        data: dict[str, Any]
    ) -> None:
        checkpoint = {
            "workflow_id": workflow_id,
            "step": step,
            "chapter_index": chapter_index,
            "data": data,
            "timestamp": time.time(),
        }
        self._checkpoints[workflow_id] = checkpoint
        logger.info("checkpoint_saved", workflow_id=workflow_id, step=step, chapter_index=chapter_index)

    def load_checkpoint(self, workflow_id: str) -> dict[str, Any] | None:
        return self._checkpoints.get(workflow_id)

    def clear_checkpoint(self, workflow_id: str) -> None:
        self._checkpoints.pop(workflow_id, None)

    async def resume_workflow(
        self,
        workflow_id: str,
        project_id: str,
    ) -> dict[str, Any]:
        checkpoint = self.load_checkpoint(workflow_id)
        if not checkpoint:
            return {"status": "error", "error": "未找到检查点"}

        if self._running_count >= self._max_concurrent:
            return {"status": "rejected", "error": "系统繁忙，请稍后重试"}

        self._running_count += 1
        workflow_state = {
            "id": workflow_id,
            "project_id": project_id,
            "status": WorkflowStatus.RUNNING,
            "current_step": checkpoint["step"],
            "progress": 0.0,
            "results": checkpoint["data"].get("results", {}),
            "errors": [],
            "start_time": time.time(),
            "memory_state": checkpoint["data"].get("memory_state", {}),
            "revision_history": [],
        }
        self._active_workflows[workflow_id] = workflow_state

        try:
            workflow_context = WorkflowContext(
                project_id=project_id,
                user_instruction=checkpoint["data"].get("user_instruction", ""),
                custom_prompt=checkpoint["data"].get("custom_prompt"),
                writer_prompt=checkpoint["data"].get("writer_prompt"),
                humanizer_prompt=checkpoint["data"].get("humanizer_prompt"),
                script_format=checkpoint["data"].get("script_format", "web_drama"),
                genre=checkpoint["data"].get("genre", "fantasy"),
                enable_memory=checkpoint["data"].get("enable_memory", True),
                enable_quality=checkpoint["data"].get("enable_quality", True),
                quality_threshold=checkpoint["data"].get("quality_threshold", 70),
                max_quality_retry=checkpoint["data"].get("max_quality_retry", 2),
                memory_state=checkpoint["data"].get("memory_state", {}),
            )

            result = await self._run_pipeline_from_checkpoint(
                workflow_state=workflow_state,
                workflow_context=workflow_context,
                checkpoint=checkpoint,
            )
            workflow_state["status"] = WorkflowStatus.COMPLETED
            workflow_state["progress"] = 1.0
            self.clear_checkpoint(workflow_id)
            return result

        except asyncio.CancelledError:
            workflow_state["status"] = WorkflowStatus.CANCELLED
            return {"status": "cancelled"}

        except Exception as e:
            logger.error("workflow_resume_failed", workflow_id=workflow_id, error=str(e))
            workflow_state["status"] = WorkflowStatus.FAILED
            workflow_state["errors"].append(str(e))
            return {"status": "failed", "error": str(e)}

        finally:
            self._running_count -= 1
            self._active_workflows.pop(workflow_id, None)

    async def _run_pipeline_from_checkpoint(
        self,
        workflow_state: dict[str, Any],
        workflow_context: WorkflowContext,
        checkpoint: dict[str, Any],
    ) -> dict[str, Any]:
        checkpoint_step = checkpoint["step"]
        checkpoint_chapter = checkpoint["chapter_index"]
        results = checkpoint["data"].get("results", {})
        base_context = workflow_context.to_base_context()

        chapter_outlines = self._extract_chapter_outlines(results.get("settings", {}))
        total_chapters = len(chapter_outlines)

        # If checkpoint is at EDITING step, skip chapter processing entirely
        if checkpoint_step == WorkflowStep.EDITING.value:
            self._update_step(workflow_state, WorkflowStep.EDITING, 0.9)
            editor_output = await self._execute_agent(
                "editor",
                {
                    **base_context,
                    "final_chapters": results.get("chapters", []),
                    "final_scripts": results.get("scripts", []),
                    "outline": results.get("outline", {}),
                    "genre": workflow_context.genre,
                },
            )
            results["evaluation"] = editor_output.data.get("evaluation", {})
            self._update_step(workflow_state, WorkflowStep.EDITING, 1.0)
            self.clear_checkpoint(workflow_state["id"])
            return {"status": "completed", "results": results}

        for idx in range(checkpoint_chapter, total_chapters):
            chapter_outline = chapter_outlines[idx]
            chapter_progress_base = 0.2 + (idx / max(total_chapters, 1)) * 0.6

            previous_summary = self._get_previous_summary(results.get("chapters", []))
            character_states = workflow_context.get_character_states()

            chapter_context = {
                **base_context,
                "settings": results.get("settings", {}),
                "outline": results.get("outline", {}),
                "chapter_outline": chapter_outline,
                "previous_summary": previous_summary,
                "writer_prompt": workflow_context.writer_prompt or "",
                "humanizer_prompt": workflow_context.humanizer_prompt or "",
                "character_setting": results.get("settings", {}).get("character_setting", {}),
                "world_setting": results.get("settings", {}).get("world_setting", {}),
                "scene_setting": results.get("settings", {}).get("scene_setting", {}),
                "character_states": character_states,
            }

            # Determine resume step: use checkpoint step only for the first chapter after checkpoint
            current_resume_step = checkpoint_step if idx == checkpoint_chapter else None
            cp_data = checkpoint["data"] if idx == checkpoint_chapter else {}

            self.save_checkpoint(
                workflow_id=workflow_state["id"],
                step=WorkflowStep.WRITING.value,
                chapter_index=idx,
                data={
                    "results": results,
                    "memory_state": workflow_context.memory_state,
                    "user_instruction": workflow_context.user_instruction,
                    "custom_prompt": workflow_context.custom_prompt,
                    "writer_prompt": workflow_context.writer_prompt,
                    "humanizer_prompt": workflow_context.humanizer_prompt,
                    "script_format": workflow_context.script_format,
                    "genre": workflow_context.genre,
                    "enable_memory": workflow_context.enable_memory,
                    "enable_quality": workflow_context.enable_quality,
                    "quality_threshold": workflow_context.quality_threshold,
                    "max_quality_retry": workflow_context.max_quality_retry,
                }
            )

            chapter_result = await self._process_chapter_enhanced(
                workflow_state=workflow_state,
                workflow_context=workflow_context,
                chapter_context=chapter_context,
                chapter_index=idx,
                total_chapters=total_chapters,
                chapter_progress_base=chapter_progress_base,
                resume_from_step=current_resume_step,
                checkpoint_data=cp_data,
            )

            if chapter_result:
                if "chapters" not in results:
                    results["chapters"] = []
                if "scripts" not in results:
                    results["scripts"] = []
                if "quality_reports" not in results:
                    results["quality_reports"] = []
                if "memory_snapshots" not in results:
                    results["memory_snapshots"] = []

                results["chapters"].append(chapter_result["chapter"])
                if chapter_result.get("script"):
                    results["scripts"].append(chapter_result["script"])
                if chapter_result.get("quality_report"):
                    results["quality_reports"].append(chapter_result["quality_report"])
                if chapter_result.get("memory_snapshot"):
                    results["memory_snapshots"].append(chapter_result["memory_snapshot"])

        self._update_step(workflow_state, WorkflowStep.EDITING, 0.9)
        editor_output = await self._execute_agent(
            "editor",
            {
                **base_context,
                "final_chapters": results.get("chapters", []),
                "final_scripts": results.get("scripts", []),
                "outline": results.get("outline", {}),
                "genre": workflow_context.genre,
            },
        )
        results["evaluation"] = editor_output.data.get("evaluation", {})

        self._update_step(workflow_state, WorkflowStep.EDITING, 1.0)
        self.clear_checkpoint(workflow_state["id"])
        return {"status": "completed", "results": results}

    def _extract_chapter_outlines(self, settings_data: dict[str, Any]) -> list[dict[str, Any]]:
        vol_chapter = settings_data.get("volume_chapter_outline", {})
        volumes = vol_chapter.get("volumes", [])
        chapters = []
        for vol in volumes:
            for ch in vol.get("chapters", []):
                chapters.append(ch)
        return chapters

    def _get_previous_summary(self, chapters: list[dict[str, Any]]) -> str:
        if not chapters:
            return "无前序章节"
        last_chapter = chapters[-1]
        outline = last_chapter.get("chapter_outline", {})
        title = outline.get("title", "")
        summary = outline.get("summary", "")
        return f"上一章「{title}」: {summary}"

    def get_workflow_status(self, workflow_id: str) -> dict[str, Any] | None:
        return self._active_workflows.get(workflow_id)

    async def run_chapter_pipeline(
        self,
        project_id: str,
        command: str,
        chapter_context: dict[str, Any],
        user_instruction: str = "",
        num_candidates: int = 1,
    ) -> dict[str, Any]:
        import uuid
        from src.models.schemas import ChapterPipelineCommand

        workflow_id = f"pipeline-{uuid.uuid4().hex[:8]}"
        workflow_state: dict[str, Any] = {
            "workflow_id": workflow_id,
            "project_id": project_id,
            "status": "running",
            "command": command,
            "current_step": "initializing",
            "progress": 0.0,
        }

        self._active_workflows[workflow_id] = workflow_state

        try:
            if command == ChapterPipelineCommand.NEXT.value:
                result = await self._pipeline_next(chapter_context, num_candidates)
            elif command == ChapterPipelineCommand.EXPAND.value:
                result = await self._pipeline_expand(chapter_context, user_instruction)
            elif command == ChapterPipelineCommand.FINE.value:
                result = await self._pipeline_fine(chapter_context)
            elif command == ChapterPipelineCommand.REWRITE.value:
                result = await self._pipeline_rewrite(chapter_context, user_instruction)
            elif command == ChapterPipelineCommand.SIMPLIFY.value:
                result = await self._pipeline_simplify(chapter_context)
            elif command == ChapterPipelineCommand.CONTINUE.value:
                result = await self._pipeline_continue(chapter_context, user_instruction)
            elif command == ChapterPipelineCommand.REVIEW.value:
                result = await self._pipeline_review(chapter_context)
            elif command == ChapterPipelineCommand.AUDIT.value:
                result = await self._pipeline_audit(chapter_context)
            else:
                result = {"status": "error", "error": f"未知命令: {command}"}

            workflow_state["status"] = "completed"
            workflow_state["progress"] = 1.0
            return result

        except Exception as e:
            workflow_state["status"] = "failed"
            return {"status": "error", "error": str(e)}

        finally:
            self._active_workflows.pop(workflow_id, None)

    async def _pipeline_next(
        self, context: dict[str, Any], num_candidates: int = 1
    ) -> dict[str, Any]:
        if num_candidates > 1:
            from src.agents.candidate_scorer import CandidateScorerAgent
            scorer = CandidateScorerAgent()
            result = await scorer.generate_and_score(
                writer_agent=self._agents["writer"],
                context=context,
                num_candidates=num_candidates,
            )
            if result.status == "success":
                best_content = result.data.get("best_candidate", "")
                scores = result.data.get("scores", [])
                humanizer_output = await self._execute_agent(
                    "humanizer", {**context, "raw_content": best_content}
                )
                refined = humanizer_output.data.get("refined_content", best_content) if humanizer_output.status != "error" else best_content
                return {
                    "status": "success",
                    "content": refined,
                    "candidate_scores": scores,
                    "best_index": result.data.get("best_index", 0),
                }
            return {"status": "error", "error": "多候选生成失败"}
        else:
            writer_output = await self._execute_agent("writer", context)
            if writer_output.status == "error":
                return {"status": "error", "error": writer_output.data.get("error", "写手Agent失败")}
            raw_content = writer_output.data.get("raw_content", "")
            humanizer_output = await self._execute_agent(
                "humanizer", {**context, "raw_content": raw_content}
            )
            refined = humanizer_output.data.get("refined_content", raw_content) if humanizer_output.status != "error" else raw_content
            return {"status": "success", "content": refined}

    async def _pipeline_expand(
        self, context: dict[str, Any], instruction: str
    ) -> dict[str, Any]:
        expand_ctx = {**context, "expand_instruction": instruction}
        writer_output = await self._execute_agent("writer", expand_ctx)
        if writer_output.status == "error":
            return {"status": "error", "error": writer_output.data.get("error", "扩写失败")}
        return {"status": "success", "content": writer_output.data.get("raw_content", "")}

    async def _pipeline_fine(self, context: dict[str, Any]) -> dict[str, Any]:
        humanizer_output = await self._execute_agent("humanizer", context)
        if humanizer_output.status == "error":
            return {"status": "error", "error": humanizer_output.data.get("error", "精细打磨失败")}
        return {"status": "success", "content": humanizer_output.data.get("refined_content", "")}

    async def _pipeline_rewrite(
        self, context: dict[str, Any], instruction: str
    ) -> dict[str, Any]:
        rewrite_ctx = {**context, "rewrite_instruction": instruction}
        writer_output = await self._execute_agent("writer", rewrite_ctx)
        if writer_output.status == "error":
            return {"status": "error", "error": writer_output.data.get("error", "重写失败")}
        return {"status": "success", "content": writer_output.data.get("raw_content", "")}

    async def _pipeline_simplify(self, context: dict[str, Any]) -> dict[str, Any]:
        simplify_ctx = {**context, "simplify_instruction": "精简压缩内容，保持核心情节不变"}
        writer_output = await self._execute_agent("writer", simplify_ctx)
        if writer_output.status == "error":
            return {"status": "error", "error": writer_output.data.get("error", "精简失败")}
        return {"status": "success", "content": writer_output.data.get("raw_content", "")}

    async def _pipeline_continue(
        self, context: dict[str, Any], instruction: str
    ) -> dict[str, Any]:
        continue_ctx = {**context, "continue_instruction": instruction}
        writer_output = await self._execute_agent("writer", continue_ctx)
        if writer_output.status == "error":
            return {"status": "error", "error": writer_output.data.get("error", "续写失败")}
        return {"status": "success", "content": writer_output.data.get("raw_content", "")}

    async def _pipeline_review(self, context: dict[str, Any]) -> dict[str, Any]:
        from src.agents.consistency_checker import ConsistencyCheckerAgent
        checker = ConsistencyCheckerAgent()
        result = await checker.execute(context)
        if result.status == "error":
            return {"status": "error", "error": result.data.get("error", "校验失败")}
        return {"status": "success", "consistency_report": result.data}

    async def _pipeline_audit(self, context: dict[str, Any]) -> dict[str, Any]:
        quality_output = await self._execute_agent("quality", context)
        if quality_output.status == "error":
            return {"status": "error", "error": quality_output.data.get("error", "审计失败")}
        return {"status": "success", "quality_report": quality_output.data.get("quality_report", {})}
