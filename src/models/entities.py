import uuid
from datetime import datetime

from sqlalchemy import (
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.database import Base


def generate_uuid() -> str:
    return str(uuid.uuid4())


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=generate_uuid)
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(256), unique=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(256), nullable=False)
    is_active: Mapped[bool] = mapped_column(default=True)
    role: Mapped[str] = mapped_column(String(32), default="user")

    projects: Mapped[list["Project"]] = relationship(back_populates="owner", cascade="all, delete-orphan")


class Project(Base, TimestampMixin):
    __tablename__ = "projects"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=generate_uuid)
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(256), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    genre: Mapped[str] = mapped_column(String(64), default="fantasy")
    target_platform: Mapped[str | None] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(
        Enum("draft", "planning", "writing", "reviewing", "completed", "archived", name="project_status"),
        default="draft",
    )

    owner: Mapped["User"] = relationship(back_populates="projects")
    outline: Mapped["Outline | None"] = relationship(back_populates="project", cascade="all, delete-orphan", uselist=False)
    settings: Mapped[list["Setting"]] = relationship(back_populates="project", cascade="all, delete-orphan")
    volumes: Mapped[list["Volume"]] = relationship(back_populates="project", cascade="all, delete-orphan")
    workflow_runs: Mapped[list["WorkflowRun"]] = relationship(back_populates="project", cascade="all, delete-orphan")


class Outline(Base, TimestampMixin):
    __tablename__ = "outlines"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=generate_uuid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"), unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String(256), nullable=False)
    genre: Mapped[str] = mapped_column(String(64))
    theme: Mapped[str | None] = mapped_column(Text)
    synopsis: Mapped[str | None] = mapped_column(Text)
    selling_points: Mapped[dict | None] = mapped_column(JSONB)
    target_audience: Mapped[dict | None] = mapped_column(JSONB)
    market_analysis: Mapped[dict | None] = mapped_column(JSONB)
    volume_outline: Mapped[list | None] = mapped_column(JSONB)

    project: Mapped["Project"] = relationship(back_populates="outline")


class Setting(Base, TimestampMixin):
    __tablename__ = "settings"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=generate_uuid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"), nullable=False, index=True)
    setting_type: Mapped[str] = mapped_column(
        Enum("world", "faction", "character", "scene", "power_system", name="setting_type"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    content: Mapped[dict] = mapped_column(JSONB, nullable=False)

    project: Mapped["Project"] = relationship(back_populates="settings")


class Volume(Base, TimestampMixin):
    __tablename__ = "volumes"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=generate_uuid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"), nullable=False, index=True)
    volume_number: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(256), nullable=False)
    summary: Mapped[str | None] = mapped_column(Text)

    project: Mapped["Project"] = relationship(back_populates="volumes")
    chapters: Mapped[list["Chapter"]] = relationship(back_populates="volume", cascade="all, delete-orphan")


class Chapter(Base, TimestampMixin):
    __tablename__ = "chapters"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=generate_uuid)
    volume_id: Mapped[str] = mapped_column(ForeignKey("volumes.id"), nullable=False, index=True)
    chapter_number: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(256), nullable=False)
    summary: Mapped[str | None] = mapped_column(Text)
    pov_character: Mapped[str | None] = mapped_column(String(128))
    raw_content: Mapped[str | None] = mapped_column(Text)
    refined_content: Mapped[str | None] = mapped_column(Text)
    final_content: Mapped[str | None] = mapped_column(Text)
    word_count: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(
        Enum(
            "pending", "drafting", "drafted", "refining", "refined",
            "reviewing", "approved", "rejected", "completed",
            name="chapter_status",
        ),
        default="pending",
    )
    key_events: Mapped[list | None] = mapped_column(JSONB)
    emotional_arc: Mapped[dict | None] = mapped_column(JSONB)
    review_result: Mapped[dict | None] = mapped_column(JSONB)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)

    volume: Mapped["Volume"] = relationship(back_populates="chapters")
    scripts: Mapped[list["Script"]] = relationship(back_populates="chapter", cascade="all, delete-orphan")


class Script(Base, TimestampMixin):
    __tablename__ = "scripts"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=generate_uuid)
    chapter_id: Mapped[str] = mapped_column(ForeignKey("chapters.id"), nullable=False, index=True)
    format_type: Mapped[str] = mapped_column(
        Enum("tv_drama", "web_drama", "short_drama", name="script_format"), default="web_drama"
    )
    scene_list: Mapped[list] = mapped_column(JSONB, nullable=False)
    timeline: Mapped[dict | None] = mapped_column(JSONB)
    character_adaptation: Mapped[dict | None] = mapped_column(JSONB)
    scene_adaptation: Mapped[dict | None] = mapped_column(JSONB)
    metadata_: Mapped[dict | None] = mapped_column("metadata", JSONB)

    chapter: Mapped["Chapter"] = relationship(back_populates="scripts")


class WorkflowRun(Base, TimestampMixin):
    __tablename__ = "workflow_runs"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=generate_uuid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"), nullable=False, index=True)
    status: Mapped[str] = mapped_column(
        Enum("pending", "running", "paused", "completed", "failed", "cancelled", "checkpoint", name="workflow_status"),
        default="pending",
    )
    current_step: Mapped[str | None] = mapped_column(String(64))
    progress: Mapped[float] = mapped_column(Float, default=0.0)
    config: Mapped[dict | None] = mapped_column(JSONB)
    error_message: Mapped[str | None] = mapped_column(Text)
    checkpoint_data: Mapped[dict | None] = mapped_column(JSONB)
    checkpoint_step: Mapped[str | None] = mapped_column(String(64))
    checkpoint_chapter: Mapped[int] = mapped_column(Integer, default=0)
    memory_state: Mapped[dict | None] = mapped_column(JSONB)
    results: Mapped[dict | None] = mapped_column(JSONB)

    project: Mapped["Project"] = relationship(back_populates="workflow_runs")
