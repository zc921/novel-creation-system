from contextlib import asynccontextmanager

import logging
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from src.api.middleware import RequestLoggingMiddleware
from src.api.routes import agents, auth, export, knowledge, projects, scripts, workflows, ws
from src.config import settings
from src.models.database import close_db, init_db
from src.services.cache_service import cache_service
from src.services.knowledge_service import knowledge_service
from src.services.llm_service import llm_service
from src.utils.logger import setup_logging

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging(debug=settings.app_debug)
    try:
        await init_db()
    except Exception as e:
        logger.warning("db_init_failed: %s", e)
    try:
        await knowledge_service.connect()
    except Exception as e:
        logger.warning("knowledge_service_init_failed: %s", e)
    try:
        await cache_service.connect()
        if cache_service.is_connected:
            llm_service._set_cache(cache_service)
    except Exception as e:
        logger.warning("cache_service_init_failed: %s", e)
    yield
    try:
        await cache_service.close()
    except Exception as e:
        logger.warning("cache_service_close_failed: %s", e)
    try:
        await knowledge_service.close()
    except Exception as e:
        logger.warning("knowledge_service_close_failed: %s", e)
    try:
        await close_db()
    except Exception as e:
        logger.warning("db_close_failed: %s", e)


app = FastAPI(
    title="全流程小说与配套剧本创作多Agent系统",
    description="通过11个分工明确的专属Agent协作完成全链路创作",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RequestLoggingMiddleware)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    try:
        request_id = getattr(request.state, "request_id", None)
    except Exception:
        request_id = None
    try:
        logger.error("unhandled_exception: %s path=%s rid=%s", exc, request.url, request_id)
    except Exception:
        pass
    return JSONResponse(
        status_code=500,
        content={
            "code": 500,
            "message": f"服务器内部错误: {str(exc)}",
            "request_id": request_id,
        },
    )


app.include_router(auth.router, prefix="/api/v1")
app.include_router(projects.router, prefix="/api/v1")
app.include_router(workflows.router, prefix="/api/v1")
app.include_router(agents.router, prefix="/api/v1")
app.include_router(knowledge.router, prefix="/api/v1")
app.include_router(scripts.router, prefix="/api/v1")
app.include_router(export.router, prefix="/api/v1")
app.include_router(ws.router)


@app.get("/api/v1/system/health")
async def health_check():
    return {
        "status": "healthy",
        "version": "1.0.0",
        "service": settings.app_name,
    }


@app.get("/api/v1/system/config")
async def get_config():
    return {
        "max_concurrent_users": settings.max_concurrent_users,
        "llm_provider": settings.llm_provider,
        "llm_model": settings.llm_model_name,
        "compliance_enabled": settings.compliance_enabled,
    }


def main() -> None:
    import uvicorn

    uvicorn.run(
        "src.main:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=settings.app_debug,
    )


if __name__ == "__main__":
    main()
