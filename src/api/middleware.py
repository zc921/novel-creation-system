import logging
import time
import uuid

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger(__name__)


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        request_id = uuid.uuid4().hex[:16]
        request.state.request_id = request_id

        start_time = time.perf_counter()
        response = await call_next(request)
        elapsed = (time.perf_counter() - start_time) * 1000

        logger.info(
            "http_request method=%s path=%s status=%d elapsed_ms=%.2f rid=%s",
            request.method, request.url.path, response.status_code, elapsed, request_id,
        )
        response.headers["X-Process-Time-Ms"] = str(round(elapsed, 2))
        response.headers["X-Request-ID"] = request_id
        return response
