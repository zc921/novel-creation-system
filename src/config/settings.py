from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── 系统 ──
    app_name: str = "novel-creation-system"
    app_env: str = "production"
    app_debug: bool = False
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    app_secret_key: str = "change-me-to-a-random-secret-key"
    cors_origins: list[str] = ["http://localhost:3000", "http://localhost:5173", "http://localhost:8000"]

    # ── 数据库 ──
    db_host: str = "localhost"
    db_port: int = 5432
    db_user: str = "novel_system"
    db_password: str = "change-me"
    db_name: str = "novel_creation"
    db_echo: bool = False
    db_pool_size: int = 10
    db_max_overflow: int = 20

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+asyncpg://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )

    @property
    def database_url_sync(self) -> str:
        return (
            f"postgresql://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )

    # ── Redis ──
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_password: str = ""
    redis_db: int = 0
    redis_max_connections: int = 20

    @property
    def redis_url(self) -> str:
        auth = f":{self.redis_password}@" if self.redis_password else ""
        return f"redis://{auth}{self.redis_host}:{self.redis_port}/{self.redis_db}"

    # ── LLM ──
    llm_provider: str = "openai"
    llm_api_key: str = "sk-xxx"
    llm_api_base: str = "https://api.openai.com/v1"
    llm_model_name: str = "gpt-4o"
    llm_temperature: float = 0.7
    llm_max_tokens: int = 4096
    llm_timeout: int = 120

    local_llm_enabled: bool = False
    local_llm_base_url: str = "http://localhost:11434"
    local_llm_model: str = "llama3"

    # ── Milvus ──
    milvus_host: str = "localhost"
    milvus_port: int = 19530
    milvus_collection: str = "knowledge_base"

    # ── MinIO ──
    minio_endpoint: str = "localhost:9000"
    minio_access_key: str = "minioadmin"
    minio_secret_key: str = "minioadmin"
    minio_bucket: str = "novel-creation"
    minio_secure: bool = False

    # ── 合规 ──
    compliance_enabled: bool = True
    compliance_api_url: str = ""
    compliance_api_key: str = ""
    compliance_sensitive_words_file: str = "config/sensitive_words.txt"
    compliance_max_retry: int = 3

    # ── 外部数据 ──
    hotdata_api_url: str = ""
    hotdata_api_key: str = ""
    hotdata_cache_ttl: int = 1800

    # ── 系统限制 ──
    max_concurrent_users: int = 5
    max_chapter_word_count: int = 8000
    min_chapter_word_count: int = 2000
    max_chapters_per_volume: int = 50
    max_volumes: int = 20


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
