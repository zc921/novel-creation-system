from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import select

from src.api.deps import CurrentUser, DB
from src.models.entities import Chapter, Outline, Project, Volume
from src.models.schemas import BaseResponse, ExportRequest

router = APIRouter(prefix="/export", tags=["导出"])


@router.post("", response_model=BaseResponse)
async def export_project(data: ExportRequest, user: CurrentUser, db: DB):
    result = await db.execute(
        select(Project).where(Project.id == data.project_id, Project.owner_id == user.id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")

    outline_result = await db.execute(
        select(Outline).where(Outline.project_id == data.project_id)
    )
    outline = outline_result.scalar_one_or_none()

    chapters_result = await db.execute(
        select(Chapter)
        .join(Volume)
        .where(Volume.project_id == data.project_id)
        .order_by(Chapter.chapter_number)
    )
    chapters = chapters_result.scalars().all()

    if data.format == "txt":
        content = _build_txt(project, outline, chapters, data.include_scripts)
        return BaseResponse(
            code=200, message="导出成功",
            data={
                "format": "txt",
                "content": content,
                "chapter_count": len(chapters),
                "total_chars": len(content),
            },
            timestamp=datetime.now(timezone.utc),
        )

    return BaseResponse(
        code=200, message=f"格式 '{data.format}' 暂仅支持 txt 导出",
        data={"format": data.format, "supported": ["txt"]},
        timestamp=datetime.now(timezone.utc),
    )


def _build_txt(project, outline, chapters, include_scripts: bool) -> str:
    parts = []

    parts.append(f"{'=' * 60}")
    parts.append(f"  {project.title}")
    parts.append(f"  类型: {project.genre}")
    if project.description:
        parts.append(f"  简介: {project.description}")
    parts.append(f"{'=' * 60}")
    parts.append("")

    if outline:
        if outline.theme:
            parts.append(f"【主题】{outline.theme}")
            parts.append("")
        if outline.synopsis:
            parts.append(f"【概要】{outline.synopsis}")
            parts.append("")

    for chapter in chapters:
        content = chapter.final_content or chapter.refined_content or chapter.raw_content
        if not content:
            continue

        parts.append(f"\n{'─' * 40}")
        parts.append(f"第{chapter.chapter_number}章 {chapter.title}")
        parts.append(f"{'─' * 40}\n")
        parts.append(content)
        parts.append("")

    return "\n".join(parts)
