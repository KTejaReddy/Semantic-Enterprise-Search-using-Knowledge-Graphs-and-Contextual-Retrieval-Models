"""Application configuration loaded from environment variables.

Uses pydantic-settings with a .env file. Every deployment concern is
configurable so the platform runs on a laptop (SQLite, numpy vectors)
or in a full enterprise stack (PostgreSQL, Redis, FAISS, MinIO, Neo4j).
"""

from functools import lru_cache
from pathlib import Path
from typing import List, Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent  # backend/app
DATA_DIR = BASE_DIR.parent / "data"  # backend/data


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- Core ---
    APP_NAME: str = "Semantic Enterprise Search"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"  # development | staging | production
    API_PREFIX: str = "/api"
    DEBUG: bool = Field(default=True)

    # --- Security ---
    SECRET_KEY: str = "change-me-in-production-please-use-a-long-random-string"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24h
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    ENCRYPTION_KEY: str = ""  # 32-byte URL-safe base64 key; auto-generated if empty
    ALLOWED_ORIGINS: str = "http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173"
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_PER_MINUTE: int = 120

    # --- Database ---
    # Default: SQLite (zero-config demo). Set DATABASE_URL to a PostgreSQL DSN
    # (e.g. postgresql+psycopg2://user:pass@localhost:5432/ses) for production.
    DATABASE_URL: str = f"sqlite:///{DATA_DIR / 'ses.db'}"
    DATABASE_POOL_SIZE: int = 10
    DATABASE_MAX_OVERFLOW: int = 20

    # --- Vector store ---
    # Options: "numpy" (default, in-memory + persisted) | "faiss" | "chroma"
    VECTOR_BACKEND: str = "numpy"
    VECTOR_DIMENSION: int = 384
    EMBEDDING_MODEL: str = "local"  # "local" | "bge" | "e5" | "openai" | "provider"

    # --- Storage ---
    STORAGE_BACKEND: str = "local"  # "local" | "minio"
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"
    MINIO_BUCKET: str = "ses-documents"
    UPLOAD_DIR: str = str(DATA_DIR / "uploads")
    MAX_UPLOAD_SIZE_MB: int = 50

    # --- Redis / Celery ---
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/0"
    # When Celery is unreachable, jobs run inline in a background thread.
    USE_CELERY: bool = False

    # --- Graph database ---
    NEO4J_URI: str = "bolt://localhost:7687"
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = "neo4j"
    USE_NEO4J: bool = False

    # --- Elasticsearch ---
    ELASTICSEARCH_URL: str = "http://localhost:9200"
    USE_ELASTICSEARCH: bool = False

    # --- AI / LLM ---
    DEFAULT_LLM_PROVIDER: str = "openai"
    DEFAULT_LLM_MODEL: str = "gpt-4o-mini"
    DEFAULT_EMBEDDING_PROVIDER: str = "openai"
    DEFAULT_EMBEDDING_MODEL: str = "text-embedding-3-small"
    OPENAI_API_KEY: str = ""  # optional fallback; BYOK is the primary path
    EMBEDDING_API_KEY: str = ""
    EMBEDDING_BASE_URL: str = ""
    EMBEDDING_TIMEOUT_SECONDS: int = 60

    # --- Entity extraction ---
    EXTRACTION_BACKEND: str = "rules"  # "rules" | "spacy" | "llm"
    SPAcy_MODEL: str = "en_core_web_sm"

    # --- Duplicate detection ---
    DUPLICATE_THRESHOLD: float = 0.92  # cosine similarity above which docs are near-duplicates

    # --- Seed ---
    SEED_DEMO_DATA: bool = True
    CREATE_ADMIN_ON_START: bool = True
    ADMIN_EMAIL: str = "admin@enterprise.com"
    ADMIN_PASSWORD: str = "Admin@12345"

    # --- CORS ---
    @property
    def cors_origins(self) -> List[str]:
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",") if o.strip()]

    @property
    def sqlite(self) -> bool:
        return self.DATABASE_URL.startswith("sqlite")

    @property
    def async_mode(self) -> bool:
        return False  # SQLAlchemy sync session with threadpool; async toggle reserved


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
