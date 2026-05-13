from typing import Any
from src.workflow.engine import WorkflowEngine, WorkflowContext, WorkflowStatus
from src.utils.logger import get_logger
from src.utils.exceptions import WorkflowException, ErrorCategory, ErrorSeverity

logger = get_logger(__name__)


class WorkflowService:
    def __init__(self, engine: WorkflowEngine | None = None):
        self._engine = engine or WorkflowEngine()

    @property
    def engine(self) -> WorkflowEngine:
        return self._engine

    async def start_workflow(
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
        try:
            logger.info(
                "workflow_starting",
                workflow_id=workflow_id,
                project_id=project_id,
            )

            result = await self._engine.execute_workflow(
                workflow_id=workflow_id,
                project_id=project_id,
                user_instruction=user_instruction,
                custom_prompt=custom_prompt,
                writer_prompt=writer_prompt,
                humanizer_prompt=humanizer_prompt,
                script_format=script_format,
                config=config,
            )

            logger.info(
                "workflow_completed",
                workflow_id=workflow_id,
                status=result.get("status"),
            )

            return result

        except Exception as e:
            logger.error("workflow_service_error", workflow_id=workflow_id, error=str(e))
            raise WorkflowException(
                message=f"工作流执行失败: {str(e)}",
                category=ErrorCategory.WORKFLOW,
                severity=ErrorSeverity.HIGH,
                details={"workflow_id": workflow_id, "project_id": project_id},
            )

    async def resume_workflow(
        self,
        workflow_id: str,
        project_id: str,
    ) -> dict[str, Any]:
        try:
            logger.info("workflow_resuming", workflow_id=workflow_id)

            result = await self._engine.resume_workflow(
                workflow_id=workflow_id,
                project_id=project_id,
            )

            logger.info(
                "workflow_resumed",
                workflow_id=workflow_id,
                status=result.get("status"),
            )

            return result

        except Exception as e:
            logger.error("workflow_resume_error", workflow_id=workflow_id, error=str(e))
            raise WorkflowException(
                message=f"工作流恢复失败: {str(e)}",
                category=ErrorCategory.WORKFLOW,
                severity=ErrorSeverity.HIGH,
                details={"workflow_id": workflow_id, "project_id": project_id},
            )

    async def get_workflow_status(
        self,
        workflow_id: str,
    ) -> dict[str, Any] | None:
        return self._engine.get_workflow_status(workflow_id)

    async def run_chapter_pipeline(
        self,
        project_id: str,
        command: str,
        chapter_context: dict[str, Any],
        user_instruction: str = "",
        num_candidates: int = 1,
    ) -> dict[str, Any]:
        try:
            logger.info(
                "chapter_pipeline_starting",
                project_id=project_id,
                command=command,
            )

            result = await self._engine.run_chapter_pipeline(
                project_id=project_id,
                command=command,
                chapter_context=chapter_context,
                user_instruction=user_instruction,
                num_candidates=num_candidates,
            )

            logger.info(
                "chapter_pipeline_completed",
                project_id=project_id,
                command=command,
                status=result.get("status"),
            )

            return result

        except Exception as e:
            logger.error("chapter_pipeline_error", project_id=project_id, error=str(e))
            raise WorkflowException(
                message=f"章节流水线执行失败: {str(e)}",
                category=ErrorCategory.WORKFLOW,
                severity=ErrorSeverity.MEDIUM,
                details={"project_id": project_id, "command": command},
            )

    def get_active_workflows(self) -> dict[str, dict[str, Any]]:
        return self._engine._active_workflows

    def get_checkpoint(self, workflow_id: str) -> dict[str, Any] | None:
        return self._engine.load_checkpoint(workflow_id)

    def clear_checkpoint(self, workflow_id: str) -> None:
        self._engine.clear_checkpoint(workflow_id)


workflow_service = WorkflowService()
