import asyncio
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from src.api.deps import CurrentUser, DB
from src.models.entities import Project, WorkflowRun
from src.models.schemas import BaseResponse, PipelineRequest, WorkflowCreate
from src.services.workflow_service import workflow_service

router = APIRouter(prefix="/workflows", tags=["工作流管理"])


@router.post("/start", response_model=BaseResponse)
async def start_workflow(data: WorkflowCreate, project_id: str, user: CurrentUser, db: DB):
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == user.id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")

    if not data.custom_prompt and not data.config:
        raise HTTPException(status_code=400, detail="请提供创作指令或配置")

    workflow_id = str(uuid4())
    workflow_run = WorkflowRun(
        id=workflow_id,
        project_id=project_id,
        status="running",
        current_step="planning",
        config=data.config,
    )
    db.add(workflow_run)
    project.status = "writing"
    await db.flush()

    user_instruction = data.custom_prompt or f"请为「{project.title}」创作一部{project.genre}题材的小说"

    asyncio.create_task(
        _run_workflow_background(
            workflow_id=workflow_id,
            project_id=project_id,
            user_instruction=user_instruction,
            custom_prompt=data.custom_prompt,
            writer_prompt=data.writer_prompt,
            humanizer_prompt=data.humanizer_prompt,
            script_format=data.script_format.value,
            config=data.config,
        )
    )

    return BaseResponse(
        code=200, message="工作流已启动",
        data={
            "workflow_id": workflow_id,
            "project_id": project_id,
            "status": "running",
            "message": "创作流程已启动，请通过状态接口查询进度",
        },
        timestamp=datetime.now(timezone.utc),
    )


async def _run_workflow_background(
    workflow_id: str,
    project_id: str,
    user_instruction: str,
    custom_prompt: str | None,
    writer_prompt: str | None,
    humanizer_prompt: str | None,
    script_format: str,
    config: dict | None,
):
    from src.models.database import async_session_factory

    try:
        result = await workflow_service.start_workflow(
            workflow_id=workflow_id,
            project_id=project_id,
            user_instruction=user_instruction,
            custom_prompt=custom_prompt,
            writer_prompt=writer_prompt,
            humanizer_prompt=humanizer_prompt,
            script_format=script_format,
            config=config,
        )

        async with async_session_factory() as db:
            wf_result = await db.execute(select(WorkflowRun).where(WorkflowRun.id == workflow_id))
            wf = wf_result.scalar_one_or_none()
            if wf:
                wf.status = result.get("status", "completed")
                wf.progress = 1.0 if result.get("status") == "completed" else wf.progress
                wf.error_message = result.get("error")
                if result.get("results"):
                    wf.results = result["results"]
                    wf.memory_state = result["results"].get("memory_snapshots", [{}])[-1] if result["results"].get("memory_snapshots") else None
                await db.commit()

    except Exception as e:
        async with async_session_factory() as db:
            wf_result = await db.execute(select(WorkflowRun).where(WorkflowRun.id == workflow_id))
            wf = wf_result.scalar_one_or_none()
            if wf:
                wf.status = "failed"
                wf.error_message = str(e)
                await db.commit()


@router.get("/{workflow_id}/status", response_model=BaseResponse)
async def get_workflow_status(workflow_id: str, user: CurrentUser, db: DB):
    result = await db.execute(
        select(WorkflowRun)
        .join(Project)
        .where(WorkflowRun.id == workflow_id, Project.owner_id == user.id)
    )
    wf = result.scalar_one_or_none()
    if not wf:
        raise HTTPException(status_code=404, detail="工作流不存在")

    live_status = await workflow_service.get_workflow_status(workflow_id)

    return BaseResponse(
        code=200, message="success",
        data={
            "workflow_id": wf.id,
            "project_id": wf.project_id,
            "status": live_status["status"].value if live_status else wf.status,
            "current_step": live_status["current_step"] if live_status else wf.current_step,
            "progress": live_status["progress"] if live_status else wf.progress,
            "error_message": wf.error_message,
            "created_at": wf.created_at.isoformat(),
            "updated_at": wf.updated_at.isoformat(),
        },
        timestamp=datetime.now(timezone.utc),
    )


@router.post("/{workflow_id}/cancel", response_model=BaseResponse)
async def cancel_workflow(workflow_id: str, user: CurrentUser, db: DB):
    result = await db.execute(
        select(WorkflowRun)
        .join(Project)
        .where(WorkflowRun.id == workflow_id, Project.owner_id == user.id)
    )
    wf = result.scalar_one_or_none()
    if not wf:
        raise HTTPException(status_code=404, detail="工作流不存在")

    wf.status = "cancelled"
    await db.flush()

    return BaseResponse(
        code=200, message="工作流已取消",
        data={"workflow_id": wf.id, "status": "cancelled"},
        timestamp=datetime.now(timezone.utc),
    )


@router.post("/{workflow_id}/resume", response_model=BaseResponse)
async def resume_workflow(workflow_id: str, user: CurrentUser, db: DB):
    result = await db.execute(
        select(WorkflowRun)
        .join(Project)
        .where(WorkflowRun.id == workflow_id, Project.owner_id == user.id)
    )
    wf = result.scalar_one_or_none()
    if not wf:
        raise HTTPException(status_code=404, detail="工作流不存在")

    if wf.status not in ("failed", "checkpoint"):
        raise HTTPException(status_code=400, detail=f"当前状态 '{wf.status}' 不支持恢复")

    asyncio.create_task(
        _resume_workflow_background(workflow_id=workflow_id, project_id=wf.project_id)
    )

    return BaseResponse(
        code=200, message="工作流恢复已启动",
        data={"workflow_id": wf.id, "status": "running"},
        timestamp=datetime.now(timezone.utc),
    )


async def _resume_workflow_background(workflow_id: str, project_id: str):
    from src.models.database import async_session_factory

    try:
        result = await workflow_service.resume_workflow(
            workflow_id=workflow_id, project_id=project_id,
        )
        async with async_session_factory() as db:
            wf_result = await db.execute(select(WorkflowRun).where(WorkflowRun.id == workflow_id))
            wf = wf_result.scalar_one_or_none()
            if wf:
                wf.status = result.get("status", "completed")
                wf.progress = 1.0 if result.get("status") == "completed" else wf.progress
                if result.get("results"):
                    wf.results = result["results"]
                await db.commit()
    except Exception as e:
        async with async_session_factory() as db:
            wf_result = await db.execute(select(WorkflowRun).where(WorkflowRun.id == workflow_id))
            wf = wf_result.scalar_one_or_none()
            if wf:
                wf.status = "failed"
                wf.error_message = str(e)
                await db.commit()


@router.post("/pipeline", response_model=BaseResponse)
async def run_pipeline(data: PipelineRequest, user: CurrentUser, db: DB):
    from src.models.entities import Chapter, Volume

    result = await db.execute(
        select(Project).where(Project.id == data.project_id, Project.owner_id == user.id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")

    ch_result = await db.execute(
        select(Chapter)
        .join(Volume)
        .where(Chapter.id == data.chapter_id, Volume.project_id == data.project_id)
    )
    chapter = ch_result.scalar_one_or_none()
    if not chapter:
        raise HTTPException(status_code=404, detail="章节不存在")

    chapter_context = {
        "project_id": data.project_id,
        "user_instruction": data.user_instruction or "",
        "chapter_outline": {"title": chapter.title, "summary": chapter.summary or ""},
        "raw_content": chapter.raw_content or "",
        "refined_content": chapter.refined_content or "",
        "final_content": chapter.final_content or "",
    }

    result = await workflow_service.run_chapter_pipeline(
        project_id=data.project_id,
        command=data.command.value,
        chapter_context=chapter_context,
        user_instruction=data.user_instruction or "",
        num_candidates=data.num_candidates,
    )

    return BaseResponse(
        code=200, message=f"Pipeline '{data.command.value}' 执行完成",
        data=result,
        timestamp=datetime.now(timezone.utc),
    )


@router.get("/list/{project_id}", response_model=BaseResponse)
async def list_workflows(project_id: str, user: CurrentUser, db: DB):
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == user.id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")

    wf_result = await db.execute(
        select(WorkflowRun)
        .where(WorkflowRun.project_id == project_id)
        .order_by(WorkflowRun.created_at.desc())
    )
    workflows = wf_result.scalars().all()
    return BaseResponse(
        code=200, message="success",
        data=[{
            "workflow_id": wf.id, "status": wf.status,
            "current_step": wf.current_step, "progress": wf.progress,
            "created_at": wf.created_at.isoformat(),
        } for wf in workflows],
        timestamp=datetime.now(timezone.utc),
    )
