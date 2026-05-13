from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class ProjectStatus(str, Enum):
    DRAFT = "draft"
    PLANNING = "planning"
    WRITING = "writing"
    REVIEWING = "reviewing"
    COMPLETED = "completed"
    ARCHIVED = "archived"


class ChapterStatus(str, Enum):
    PENDING = "pending"
    DRAFTING = "drafting"
    DRAFTED = "drafted"
    REFINING = "refining"
    REFINED = "refined"
    REVIEWING = "reviewing"
    APPROVED = "approved"
    REJECTED = "rejected"
    COMPLETED = "completed"


class WorkflowStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ReviewDecision(str, Enum):
    PASSED = "passed"
    REJECTED = "rejected"
    REVISION_NEEDED = "revision_needed"


class ScriptFormat(str, Enum):
    TV_DRAMA = "tv_drama"
    WEB_DRAMA = "web_drama"
    SHORT_DRAMA = "short_drama"


class SettingType(str, Enum):
    WORLD = "world"
    FACTION = "faction"
    CHARACTER = "character"
    SCENE = "scene"
    POWER_SYSTEM = "power_system"


# ═══════════════════════════════════════════════
# 请求Schema
# ═══════════════════════════════════════════════

class UserCreate(BaseModel):
    username: str = Field(..., min_length=2, max_length=64)
    email: str = Field(..., max_length=256)
    password: str = Field(..., min_length=8, max_length=128)


class UserLogin(BaseModel):
    username: str
    password: str


class ProjectCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=256)
    description: str | None = None
    genre: str = Field(default="fantasy", max_length=64)
    target_platform: str | None = None


class ProjectUpdate(BaseModel):
    title: str | None = Field(None, max_length=256)
    description: str | None = None
    genre: str | None = Field(None, max_length=64)
    target_platform: str | None = None
    status: ProjectStatus | None = None


class OutlineUpdate(BaseModel):
    title: str | None = Field(None, max_length=256)
    genre: str | None = None
    theme: str | None = None
    synopsis: str | None = None
    selling_points: dict[str, Any] | None = None
    target_audience: dict[str, Any] | None = None
    market_analysis: dict[str, Any] | None = None
    volume_outline: list[dict[str, Any]] | None = None


class SettingCreate(BaseModel):
    setting_type: SettingType
    name: str = Field(..., max_length=256)
    content: dict[str, Any]


class ChapterUpdate(BaseModel):
    title: str | None = Field(None, max_length=256)
    summary: str | None = None
    final_content: str | None = None


class ChapterCreate(BaseModel):
    volume_id: str | None = None
    chapter_number: int = Field(..., ge=1)
    title: str = Field(..., max_length=256)
    summary: str | None = None
    outline: dict[str, Any] | None = None


class WorkflowCreate(BaseModel):
    config: dict[str, Any] | None = None
    custom_prompt: str | None = None
    writer_prompt: str | None = None
    humanizer_prompt: str | None = None
    script_format: ScriptFormat = ScriptFormat.WEB_DRAMA
    quality_threshold: int = Field(default=70, ge=0, le=100, description="质量审计通过阈值")
    max_quality_retry: int = Field(default=2, ge=0, le=5, description="质量不达标时最大重试次数")
    enable_memory_tracking: bool = Field(default=True, description="是否启用跨章节记忆追踪")
    enable_quality_audit: bool = Field(default=True, description="是否启用多维度质量审计")


class AgentExecuteRequest(BaseModel):
    project_id: str
    custom_prompt: str | None = None
    parameters: dict[str, Any] | None = None


class KnowledgeUpload(BaseModel):
    filename: str
    content: str
    metadata: dict[str, Any] | None = None


class ExportRequest(BaseModel):
    project_id: str
    format: str = Field(default="txt", pattern="^(txt|epub|pdf|docx|fdx)$")
    include_scripts: bool = False


# ═══════════════════════════════════════════════
# 响应Schema
# ═══════════════════════════════════════════════

class BaseResponse(BaseModel):
    code: int = 200
    message: str = "success"
    request_id: str | None = None
    timestamp: datetime | None = None
    data: Any = None


class ReviewResult(BaseModel):
    status: ReviewDecision
    dramatica_consistency: dict[str, Any] | None = None
    consistency_report: dict[str, Any] | None = None
    literary_quality: dict[str, Any] | None = None
    compliance_report: dict[str, Any] | None = None
    revision_instructions: dict[str, Any] | None = None


class AgentOutput(BaseModel):
    agent_id: str
    status: str
    data: dict[str, Any]
    metadata: dict[str, Any] | None = None
    execution_time_ms: float = 0.0


class CandidateScore(BaseModel):
    dimension_scores: dict[str, float]
    total_score: float
    char_count: int = 0
    chinese_char_count: int = 0


class CandidateSelectionResult(BaseModel):
    best_candidate: str
    best_index: int
    scores: list[CandidateScore]
    total_candidates: int
    best_score: float = 0.0
    score_variance: float = 0.0


class ConsistencyDimensionResult(BaseModel):
    score: float
    passed: bool
    issues: list[str]


class ConsistencyReport(BaseModel):
    report: dict[str, ConsistencyDimensionResult]
    total_score: float
    passed: bool
    dimension_scores: dict[str, float]


class ChapterPipelineCommand(str, Enum):
    NEXT = "next"
    EXPAND = "expand"
    FINE = "fine"
    REWRITE = "rewrite"
    SIMPLIFY = "simplify"
    CONTINUE = "continue"
    REVIEW = "review"
    AUDIT = "audit"


# ═══════════════════════════════════════════════
# 补充Schema
# ═══════════════════════════════════════════════

class UserUpdate(BaseModel):
    email: str | None = Field(None, max_length=256)
    password: str | None = Field(None, min_length=8, max_length=128)


class VolumeCreate(BaseModel):
    volume_number: int = Field(..., ge=1)
    title: str = Field(..., max_length=256)
    summary: str | None = None


class VolumeUpdate(BaseModel):
    title: str | None = Field(None, max_length=256)
    summary: str | None = None


class PipelineRequest(BaseModel):
    project_id: str
    chapter_id: str
    command: ChapterPipelineCommand
    user_instruction: str | None = None
    num_candidates: int = Field(default=1, ge=1, le=5)


class PaginatedResponse(BaseModel):
    code: int = 200
    message: str = "success"
    request_id: str | None = None
    data: list[Any] = []
    total: int = 0
    page: int = 1
    page_size: int = 20
