from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter

from src.api.deps import CurrentUser
from src.models.schemas import BaseResponse, KnowledgeUpload
from src.services.knowledge_service import knowledge_service

router = APIRouter(prefix="/knowledge", tags=["知识库管理"])


@router.post("/documents", response_model=BaseResponse)
async def upload_document(data: KnowledgeUpload, user: CurrentUser, project_id: str = "global"):
    doc_id = str(uuid4())
    await knowledge_service.add_document(
        doc_id=doc_id,
        project_id=project_id,
        content=data.content,
        doc_type="reference",
        metadata=data.metadata,
    )
    return BaseResponse(
        code=200, message="文档上传成功",
        data={"doc_id": doc_id, "filename": data.filename},
        timestamp=datetime.now(timezone.utc),
    )


@router.post("/search", response_model=BaseResponse)
async def search_knowledge(query: str, user: CurrentUser, project_id: str = "global", top_k: int = 5):
    results = await knowledge_service.search(
        query=query, project_id=project_id, top_k=top_k,
    )
    return BaseResponse(
        code=200, message="success",
        data=results,
        timestamp=datetime.now(timezone.utc),
    )


@router.delete("/documents/{project_id}", response_model=BaseResponse)
async def delete_project_documents(project_id: str, user: CurrentUser):
    await knowledge_service.delete_project_docs(project_id)
    return BaseResponse(
        code=200, message="知识库文档已删除",
        timestamp=datetime.now(timezone.utc),
    )
