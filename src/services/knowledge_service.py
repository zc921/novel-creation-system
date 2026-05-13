from typing import Any

from pymilvus import Collection, CollectionSchema, DataType, FieldSchema, connections

from src.config import settings
from src.services.llm_service import llm_service
from src.utils.logger import get_logger

logger = get_logger(__name__)


class KnowledgeService:
    def __init__(self) -> None:
        self._collection: Collection | None = None
        self._connected = False

    async def connect(self) -> None:
        try:
            connections.connect(
                alias="default",
                host=settings.milvus_host,
                port=settings.milvus_port,
            )
            self._ensure_collection()
            self._connected = True
            logger.info("milvus_connected", host=settings.milvus_host, port=settings.milvus_port)
        except Exception as e:
            logger.error("milvus_connection_failed", error=str(e))
            self._connected = False

    def _ensure_collection(self) -> None:
        collection_name = settings.milvus_collection
        if Collection.exists(collection_name):
            self._collection = Collection(collection_name)
            self._collection.load()
            return

        fields = [
            FieldSchema(name="id", dtype=DataType.VARCHAR, is_primary=True, max_length=64),
            FieldSchema(name="project_id", dtype=DataType.VARCHAR, max_length=64),
            FieldSchema(name="doc_type", dtype=DataType.VARCHAR, max_length=32),
            FieldSchema(name="content", dtype=DataType.VARCHAR, max_length=65535),
            FieldSchema(name="metadata", dtype=DataType.JSON),
            FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=1536),
        ]
        schema = CollectionSchema(fields, description="Knowledge base for novel creation")
        self._collection = Collection(collection_name, schema)
        self._collection.create_index(
            field_name="embedding",
            index_params={"metric_type": "COSINE", "index_type": "IVF_FLAT", "params": {"nlist": 1024}},
        )
        self._collection.load()

    async def add_document(
        self,
        doc_id: str,
        project_id: str,
        content: str,
        doc_type: str = "reference",
        metadata: dict[str, Any] | None = None,
    ) -> None:
        if not self._connected or not self._collection:
            logger.warning("milvus_not_connected")
            return

        embedding = await self._get_embedding(content)
        self._collection.insert([
            [doc_id],
            [project_id],
            [doc_type],
            [content[:65000]],
            [metadata or {}],
            [embedding],
        ])
        logger.info("knowledge_doc_added", doc_id=doc_id, project_id=project_id)

    async def search(
        self,
        query: str,
        project_id: str | None = None,
        doc_type: str | None = None,
        top_k: int = 5,
    ) -> list[dict[str, Any]]:
        if not self._connected or not self._collection:
            logger.warning("milvus_not_connected")
            return []

        query_embedding = await self._get_embedding(query)
        filter_parts = []
        if project_id:
            filter_parts.append(f'project_id == "{project_id}"')
        if doc_type:
            filter_parts.append(f'doc_type == "{doc_type}"')
        filter_expr = " and ".join(filter_parts) if filter_parts else None

        search_params = {"metric_type": "COSINE", "params": {"nprobe": 16}}
        results = self._collection.search(
            data=[query_embedding],
            anns_field="embedding",
            param=search_params,
            limit=top_k,
            expr=filter_expr,
            output_fields=["content", "doc_type", "metadata", "project_id"],
        )

        docs = []
        for hits in results:
            for hit in hits:
                docs.append({
                    "id": hit.id,
                    "score": hit.score,
                    "content": hit.entity.get("content"),
                    "doc_type": hit.entity.get("doc_type"),
                    "metadata": hit.entity.get("metadata"),
                    "project_id": hit.entity.get("project_id"),
                })
        return docs

    async def _get_embedding(self, text: str) -> list[float]:
        try:
            import litellm
            response = await litellm.aembedding(
                model="text-embedding-3-small",
                input=[text[:8000]],
            )
            return response.data[0]["embedding"]
        except Exception as e:
            logger.error("embedding_failed", error=str(e))
            return [0.0] * 1536

    async def delete_project_docs(self, project_id: str) -> None:
        if not self._connected or not self._collection:
            return
        self._collection.delete(f'project_id == "{project_id}"')
        logger.info("knowledge_project_docs_deleted", project_id=project_id)

    async def close(self) -> None:
        if self._connected:
            connections.disconnect("default")
            self._connected = False


knowledge_service = KnowledgeService()
