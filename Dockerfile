FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml .
RUN pip install --no-cache-dir -e ".[dev]" 2>/dev/null || pip install --no-cache-dir \
    fastapi uvicorn pydantic pydantic-settings sqlalchemy asyncpg \
    redis httpx langchain langchain-openai litellm \
    pymilvus minio python-jose passlib python-multipart \
    structlog tenacity tiktoken aiofiles

COPY src/ ./src/
COPY config/ ./config/

RUN mkdir -p /app/config && echo "# 敏感词列表（每行一个）" > /app/config/sensitive_words.txt

EXPOSE 8000

CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
