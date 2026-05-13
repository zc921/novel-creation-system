from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from src.api.deps import CurrentUser, DB
from src.models.entities import Chapter, Project, Script, Volume
from src.models.schemas import BaseResponse

router = APIRouter(prefix="/projects", tags=["剧本管理"])


@router.get("/{project_id}/chapters/{chapter_id}/scripts", response_model=BaseResponse)
async def list_scripts(project_id: str, chapter_id: str, user: CurrentUser, db: DB):
    result = await db.execute(
        select(Script)
        .join(Chapter)
        .join(Volume)
        .join(Project)
        .where(Script.chapter_id == chapter_id, Project.id == project_id, Project.owner_id == user.id)
    )
    scripts = result.scalars().all()
    return BaseResponse(
        code=200, message="success",
        data=[{
            "id": s.id, "format_type": s.format_type,
            "scene_list": s.scene_list,
            "created_at": s.created_at.isoformat(),
        } for s in scripts],
        timestamp=datetime.now(timezone.utc),
    )


@router.get("/{project_id}/chapters/{chapter_id}/scripts/{script_id}", response_model=BaseResponse)
async def get_script(project_id: str, chapter_id: str, script_id: str, user: CurrentUser, db: DB):
    result = await db.execute(
        select(Script)
        .join(Chapter)
        .join(Volume)
        .join(Project)
        .where(Script.id == script_id, Script.chapter_id == chapter_id, Project.id == project_id, Project.owner_id == user.id)
    )
    script = result.scalar_one_or_none()
    if not script:
        raise HTTPException(status_code=404, detail="剧本不存在")
    return BaseResponse(
        code=200, message="success",
        data={
            "id": script.id, "format_type": script.format_type,
            "scene_list": script.scene_list,
            "timeline": script.timeline,
            "character_adaptation": script.character_adaptation,
            "scene_adaptation": script.scene_adaptation,
        },
        timestamp=datetime.now(timezone.utc),
    )


@router.delete("/{project_id}/chapters/{chapter_id}/scripts/{script_id}", response_model=BaseResponse)
async def delete_script(project_id: str, chapter_id: str, script_id: str, user: CurrentUser, db: DB):
    result = await db.execute(
        select(Script)
        .join(Chapter)
        .join(Volume)
        .join(Project)
        .where(Script.id == script_id, Script.chapter_id == chapter_id, Project.id == project_id, Project.owner_id == user.id)
    )
    script = result.scalar_one_or_none()
    if not script:
        raise HTTPException(status_code=404, detail="剧本不存在")
    await db.delete(script)
    await db.flush()
    return BaseResponse(code=200, message="剧本已删除", timestamp=datetime.now(timezone.utc))
