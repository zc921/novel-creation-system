from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from src.api.deps import CurrentUser, DB
from src.models.entities import Chapter, Outline, Project, Setting, Volume
from src.models.schemas import (
    BaseResponse,
    ChapterCreate,
    ChapterUpdate,
    OutlineUpdate,
    ProjectCreate,
    ProjectUpdate,
    SettingCreate,
    VolumeCreate,
    VolumeUpdate,
)

router = APIRouter(prefix="/projects", tags=["项目管理"])


@router.post("", response_model=BaseResponse)
async def create_project(data: ProjectCreate, user: CurrentUser, db: DB):
    project = Project(
        id=str(uuid4()),
        owner_id=user.id,
        title=data.title,
        description=data.description,
        genre=data.genre,
        target_platform=data.target_platform,
    )
    db.add(project)
    await db.flush()
    return BaseResponse(
        code=200, message="项目创建成功",
        data={"project_id": project.id, "title": project.title, "status": project.status},
        timestamp=datetime.now(timezone.utc),
    )


@router.get("", response_model=BaseResponse)
async def list_projects(user: CurrentUser, db: DB):
    result = await db.execute(select(Project).where(Project.owner_id == user.id).order_by(Project.updated_at.desc()))
    projects = result.scalars().all()
    return BaseResponse(
        code=200, message="success",
        data=[{
            "id": p.id, "title": p.title, "genre": p.genre,
            "status": p.status, "created_at": p.created_at.isoformat(),
            "updated_at": p.updated_at.isoformat(),
        } for p in projects],
        timestamp=datetime.now(timezone.utc),
    )


@router.get("/{project_id}", response_model=BaseResponse)
async def get_project(project_id: str, user: CurrentUser, db: DB):
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == user.id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")
    return BaseResponse(
        code=200, message="success",
        data={
            "id": project.id, "title": project.title, "description": project.description,
            "genre": project.genre, "status": project.status,
            "target_platform": project.target_platform,
            "created_at": project.created_at.isoformat(),
            "updated_at": project.updated_at.isoformat(),
        },
        timestamp=datetime.now(timezone.utc),
    )


@router.put("/{project_id}", response_model=BaseResponse)
async def update_project(project_id: str, data: ProjectUpdate, user: CurrentUser, db: DB):
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == user.id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")

    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        if value is not None:
            setattr(project, key, value if key != "status" else value.value)

    await db.flush()
    return BaseResponse(code=200, message="项目更新成功", timestamp=datetime.now(timezone.utc))


@router.delete("/{project_id}", response_model=BaseResponse)
async def delete_project(project_id: str, user: CurrentUser, db: DB):
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == user.id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")
    await db.delete(project)
    await db.flush()
    return BaseResponse(code=200, message="项目已删除", timestamp=datetime.now(timezone.utc))


@router.get("/{project_id}/outline", response_model=BaseResponse)
async def get_outline(project_id: str, user: CurrentUser, db: DB):
    result = await db.execute(
        select(Outline).join(Project).where(Project.id == project_id, Project.owner_id == user.id)
    )
    outline = result.scalar_one_or_none()
    if not outline:
        raise HTTPException(status_code=404, detail="大纲不存在")
    return BaseResponse(
        code=200, message="success",
        data={
            "id": outline.id, "title": outline.title, "genre": outline.genre,
            "theme": outline.theme, "synopsis": outline.synopsis,
            "selling_points": outline.selling_points,
            "target_audience": outline.target_audience,
            "market_analysis": outline.market_analysis,
            "volume_outline": outline.volume_outline,
        },
        timestamp=datetime.now(timezone.utc),
    )


@router.put("/{project_id}/outline", response_model=BaseResponse)
async def update_outline(project_id: str, data: OutlineUpdate, user: CurrentUser, db: DB):
    result = await db.execute(
        select(Outline).join(Project).where(Project.id == project_id, Project.owner_id == user.id)
    )
    outline = result.scalar_one_or_none()
    if not outline:
        raise HTTPException(status_code=404, detail="大纲不存在")

    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        if value is not None:
            setattr(outline, key, value)
    await db.flush()
    return BaseResponse(code=200, message="大纲更新成功", timestamp=datetime.now(timezone.utc))


@router.get("/{project_id}/chapters", response_model=BaseResponse)
async def list_chapters(project_id: str, user: CurrentUser, db: DB):
    result = await db.execute(
        select(Chapter)
        .join(Volume)
        .join(Project)
        .where(Project.id == project_id, Project.owner_id == user.id)
        .order_by(Chapter.chapter_number)
    )
    chapters = result.scalars().all()
    return BaseResponse(
        code=200, message="success",
        data=[{
            "id": ch.id, "chapter_number": ch.chapter_number,
            "title": ch.title, "word_count": ch.word_count,
            "status": ch.status,
        } for ch in chapters],
        timestamp=datetime.now(timezone.utc),
    )


@router.get("/{project_id}/chapters/{chapter_id}", response_model=BaseResponse)
async def get_chapter(project_id: str, chapter_id: str, user: CurrentUser, db: DB):
    result = await db.execute(
        select(Chapter)
        .join(Volume)
        .join(Project)
        .where(Chapter.id == chapter_id, Project.id == project_id, Project.owner_id == user.id)
    )
    chapter = result.scalar_one_or_none()
    if not chapter:
        raise HTTPException(status_code=404, detail="章节不存在")
    return BaseResponse(
        code=200, message="success",
        data={
            "id": chapter.id, "chapter_number": chapter.chapter_number,
            "title": chapter.title, "summary": chapter.summary,
            "final_content": chapter.final_content,
            "word_count": chapter.word_count, "status": chapter.status,
            "review_result": chapter.review_result,
        },
        timestamp=datetime.now(timezone.utc),
    )


@router.put("/{project_id}/chapters/{chapter_id}", response_model=BaseResponse)
async def update_chapter(project_id: str, chapter_id: str, data: ChapterUpdate, user: CurrentUser, db: DB):
    result = await db.execute(
        select(Chapter)
        .join(Volume)
        .join(Project)
        .where(Chapter.id == chapter_id, Project.id == project_id, Project.owner_id == user.id)
    )
    chapter = result.scalar_one_or_none()
    if not chapter:
        raise HTTPException(status_code=404, detail="章节不存在")

    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        if value is not None:
            setattr(chapter, key, value)
    await db.flush()
    return BaseResponse(code=200, message="章节更新成功", timestamp=datetime.now(timezone.utc))


@router.post("/{project_id}/settings", response_model=BaseResponse)
async def create_setting(project_id: str, data: SettingCreate, user: CurrentUser, db: DB):
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == user.id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")

    setting = Setting(
        id=str(uuid4()),
        project_id=project_id,
        setting_type=data.setting_type.value,
        name=data.name,
        content=data.content,
    )
    db.add(setting)
    await db.flush()
    return BaseResponse(
        code=200, message="设定创建成功",
        data={"setting_id": setting.id, "type": setting.setting_type, "name": setting.name},
        timestamp=datetime.now(timezone.utc),
    )


@router.get("/{project_id}/settings", response_model=BaseResponse)
async def list_settings(project_id: str, user: CurrentUser, db: DB):
    result = await db.execute(
        select(Setting).where(Setting.project_id == project_id)
    )
    settings_list = result.scalars().all()
    return BaseResponse(
        code=200, message="success",
        data=[{
            "id": s.id, "setting_type": s.setting_type,
            "name": s.name, "content": s.content,
        } for s in settings_list],
        timestamp=datetime.now(timezone.utc),
    )


# ── Volume CRUD ──

@router.post("/{project_id}/volumes", response_model=BaseResponse)
async def create_volume(project_id: str, data: VolumeCreate, user: CurrentUser, db: DB):
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == user.id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")

    volume = Volume(
        id=str(uuid4()),
        project_id=project_id,
        volume_number=data.volume_number,
        title=data.title,
        summary=data.summary,
    )
    db.add(volume)
    await db.flush()
    return BaseResponse(
        code=200, message="卷创建成功",
        data={"volume_id": volume.id, "volume_number": volume.volume_number, "title": volume.title},
        timestamp=datetime.now(timezone.utc),
    )


@router.get("/{project_id}/volumes", response_model=BaseResponse)
async def list_volumes(project_id: str, user: CurrentUser, db: DB):
    result = await db.execute(
        select(Volume)
        .join(Project)
        .where(Volume.project_id == project_id, Project.owner_id == user.id)
        .order_by(Volume.volume_number)
    )
    volumes = result.scalars().all()
    return BaseResponse(
        code=200, message="success",
        data=[{
            "id": v.id, "volume_number": v.volume_number,
            "title": v.title, "summary": v.summary,
        } for v in volumes],
        timestamp=datetime.now(timezone.utc),
    )


@router.get("/{project_id}/volumes/{volume_id}", response_model=BaseResponse)
async def get_volume(project_id: str, volume_id: str, user: CurrentUser, db: DB):
    result = await db.execute(
        select(Volume)
        .join(Project)
        .where(Volume.id == volume_id, Volume.project_id == project_id, Project.owner_id == user.id)
    )
    volume = result.scalar_one_or_none()
    if not volume:
        raise HTTPException(status_code=404, detail="卷不存在")
    return BaseResponse(
        code=200, message="success",
        data={
            "id": volume.id, "volume_number": volume.volume_number,
            "title": volume.title, "summary": volume.summary,
        },
        timestamp=datetime.now(timezone.utc),
    )


@router.put("/{project_id}/volumes/{volume_id}", response_model=BaseResponse)
async def update_volume(project_id: str, volume_id: str, data: VolumeUpdate, user: CurrentUser, db: DB):
    result = await db.execute(
        select(Volume)
        .join(Project)
        .where(Volume.id == volume_id, Volume.project_id == project_id, Project.owner_id == user.id)
    )
    volume = result.scalar_one_or_none()
    if not volume:
        raise HTTPException(status_code=404, detail="卷不存在")

    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        if value is not None:
            setattr(volume, key, value)
    await db.flush()
    return BaseResponse(code=200, message="卷更新成功", timestamp=datetime.now(timezone.utc))


@router.delete("/{project_id}/volumes/{volume_id}", response_model=BaseResponse)
async def delete_volume(project_id: str, volume_id: str, user: CurrentUser, db: DB):
    result = await db.execute(
        select(Volume)
        .join(Project)
        .where(Volume.id == volume_id, Volume.project_id == project_id, Project.owner_id == user.id)
    )
    volume = result.scalar_one_or_none()
    if not volume:
        raise HTTPException(status_code=404, detail="卷不存在")
    await db.delete(volume)
    await db.flush()
    return BaseResponse(code=200, message="卷已删除", timestamp=datetime.now(timezone.utc))


# ── Chapter Creation ──

@router.post("/{project_id}/volumes/{volume_id}/chapters", response_model=BaseResponse)
async def create_chapter(project_id: str, volume_id: str, data: ChapterCreate, user: CurrentUser, db: DB):
    result = await db.execute(
        select(Volume)
        .join(Project)
        .where(Volume.id == volume_id, Volume.project_id == project_id, Project.owner_id == user.id)
    )
    volume = result.scalar_one_or_none()
    if not volume:
        raise HTTPException(status_code=404, detail="卷不存在")

    chapter = Chapter(
        id=str(uuid4()),
        volume_id=volume_id,
        chapter_number=data.chapter_number,
        title=data.title,
        summary=data.summary,
    )
    db.add(chapter)
    await db.flush()
    return BaseResponse(
        code=200, message="章节创建成功",
        data={"chapter_id": chapter.id, "chapter_number": chapter.chapter_number, "title": chapter.title},
        timestamp=datetime.now(timezone.utc),
    )
