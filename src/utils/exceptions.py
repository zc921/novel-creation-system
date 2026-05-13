from enum import Enum
from typing import Any, Callable
from src.utils.logger import get_logger

logger = get_logger(__name__)


class ErrorCategory(str, Enum):
    AGENT_EXECUTION = "agent_execution"
    LLM_SERVICE = "llm_service"
    COMPLIANCE = "compliance"
    QUALITY = "quality"
    WORKFLOW = "workflow"
    DATABASE = "database"
    EXTERNAL_SERVICE = "external_service"
    VALIDATION = "validation"
    TIMEOUT = "timeout"
    UNKNOWN = "unknown"


class ErrorSeverity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class WorkflowException(Exception):
    def __init__(
        self,
        message: str,
        category: ErrorCategory = ErrorCategory.UNKNOWN,
        severity: ErrorSeverity = ErrorSeverity.MEDIUM,
        details: dict[str, Any] | None = None,
        recoverable: bool = True,
        retry_count: int = 0,
        max_retries: int = 3,
    ):
        super().__init__(message)
        self.message = message
        self.category = category
        self.severity = severity
        self.details = details or {}
        self.recoverable = recoverable
        self.retry_count = retry_count
        self.max_retries = max_retries

    def can_retry(self) -> bool:
        return self.recoverable and self.retry_count < self.max_retries

    def increment_retry(self) -> None:
        self.retry_count += 1

    def to_dict(self) -> dict[str, Any]:
        return {
            "message": self.message,
            "category": self.category.value,
            "severity": self.severity.value,
            "details": self.details,
            "recoverable": self.recoverable,
            "retry_count": self.retry_count,
            "max_retries": self.max_retries,
        }


class AgentExecutionError(WorkflowException):
    def __init__(
        self,
        agent_id: str,
        message: str,
        details: dict[str, Any] | None = None,
        recoverable: bool = True,
    ):
        super().__init__(
            message=message,
            category=ErrorCategory.AGENT_EXECUTION,
            severity=ErrorSeverity.HIGH,
            details={"agent_id": agent_id, **(details or {})},
            recoverable=recoverable,
        )
        self.agent_id = agent_id


class LLMServiceError(WorkflowException):
    def __init__(
        self,
        message: str,
        details: dict[str, Any] | None = None,
        recoverable: bool = True,
    ):
        super().__init__(
            message=message,
            category=ErrorCategory.LLM_SERVICE,
            severity=ErrorSeverity.HIGH,
            details=details or {},
            recoverable=recoverable,
        )


class ComplianceError(WorkflowException):
    def __init__(
        self,
        message: str,
        rejection_reason: str | None = None,
        details: dict[str, Any] | None = None,
        recoverable: bool = True,
    ):
        super().__init__(
            message=message,
            category=ErrorCategory.COMPLIANCE,
            severity=ErrorSeverity.MEDIUM,
            details={"rejection_reason": rejection_reason, **(details or {})},
            recoverable=recoverable,
        )
        self.rejection_reason = rejection_reason


class QualityError(WorkflowException):
    def __init__(
        self,
        message: str,
        score: float | None = None,
        threshold: float | None = None,
        details: dict[str, Any] | None = None,
        recoverable: bool = True,
    ):
        super().__init__(
            message=message,
            category=ErrorCategory.QUALITY,
            severity=ErrorSeverity.MEDIUM,
            details={"score": score, "threshold": threshold, **(details or {})},
            recoverable=recoverable,
        )
        self.score = score
        self.threshold = threshold


class WorkflowTimeoutError(WorkflowException):
    def __init__(
        self,
        message: str,
        timeout_seconds: float | None = None,
        details: dict[str, Any] | None = None,
    ):
        super().__init__(
            message=message,
            category=ErrorCategory.TIMEOUT,
            severity=ErrorSeverity.HIGH,
            details={"timeout_seconds": timeout_seconds, **(details or {})},
            recoverable=True,
        )
        self.timeout_seconds = timeout_seconds


class ErrorHandler:
    def __init__(self):
        self._handlers: dict[ErrorCategory, list[Callable]] = {}
        self._fallback_handlers: dict[ErrorCategory, Callable] = {}

    def register_handler(
        self,
        category: ErrorCategory,
        handler: Callable,
    ) -> None:
        if category not in self._handlers:
            self._handlers[category] = []
        self._handlers[category].append(handler)

    def register_fallback(
        self,
        category: ErrorCategory,
        handler: Callable,
    ) -> None:
        self._fallback_handlers[category] = handler

    async def handle_error(
        self,
        error: WorkflowException,
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        logger.error(
            "workflow_error",
            category=error.category.value,
            severity=error.severity.value,
            message=error.message,
            details=error.details,
        )

        handlers = self._handlers.get(error.category, [])
        for handler in handlers:
            try:
                result = await handler(error, context)
                if result:
                    return result
            except Exception as e:
                logger.error("handler_failed", handler=handler.__name__, error=str(e))

        fallback = self._fallback_handlers.get(error.category)
        if fallback:
            try:
                return await fallback(error, context)
            except Exception as e:
                logger.error("fallback_failed", error=str(e))

        return {
            "status": "error",
            "error": error.to_dict(),
            "recoverable": error.recoverable,
            "can_retry": error.can_retry(),
        }

    async def handle_with_retry(
        self,
        func: Callable,
        *args,
        max_retries: int = 3,
        retry_delay: float = 1.0,
        **kwargs,
    ) -> Any:
        import asyncio

        last_error = None
        for attempt in range(max_retries + 1):
            try:
                return await func(*args, **kwargs)
            except WorkflowException as e:
                last_error = e
                e.increment_retry()
                if not e.can_retry() or attempt == max_retries:
                    raise
                logger.warning(
                    "retrying_after_error",
                    attempt=attempt + 1,
                    max_retries=max_retries,
                    error=e.message,
                )
                await asyncio.sleep(retry_delay * (2 ** attempt))
            except Exception as e:
                last_error = WorkflowException(
                    message=str(e),
                    category=ErrorCategory.UNKNOWN,
                    recoverable=False,
                )
                raise last_error

        raise last_error


error_handler = ErrorHandler()


async def default_agent_error_handler(
    error: WorkflowException,
    context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if isinstance(error, AgentExecutionError):
        agent_id = error.agent_id
        logger.warning("agent_error_fallback", agent_id=agent_id)
        return {
            "status": "error",
            "agent_id": agent_id,
            "error": error.message,
            "fallback": True,
        }
    return None


async def default_llm_error_handler(
    error: WorkflowException,
    context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if isinstance(error, LLMServiceError):
        logger.warning("llm_error_fallback")
        return {
            "status": "error",
            "error": error.message,
            "fallback": True,
            "suggestion": "请稍后重试或检查LLM服务状态",
        }
    return None


error_handler.register_handler(ErrorCategory.AGENT_EXECUTION, default_agent_error_handler)
error_handler.register_handler(ErrorCategory.LLM_SERVICE, default_llm_error_handler)
