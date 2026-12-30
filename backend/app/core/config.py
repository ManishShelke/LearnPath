"""Core backend configuration loaded from environment variables."""

from __future__ import annotations

import os
import secrets
from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_IS_VERCEL = bool(os.environ.get("VERCEL"))
_DEFAULT_DB_URL = "sqlite:////tmp/learnpath.db" if _IS_VERCEL else "sqlite:///./learnpath.db"
_DEFAULT_UPLOAD_DIR = "/tmp/learnpath_uploads" if _IS_VERCEL else "./storage/uploads"


def _load_or_create_dev_secret(storage_dir: Path) -> str:
    storage_dir.mkdir(parents=True, exist_ok=True)
    secret_file = storage_dir / ".secret_key"
    if secret_file.exists():
        val = secret_file.read_text(encoding="utf-8").strip()
        if len(val) >= 32:
            return val
    val = secrets.token_urlsafe(48)
    secret_file.write_text(val, encoding="utf-8")
    return val


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_ENV: str = "development"
    APP_NAME: str = "LearnPath AI"
    SECRET_KEY: str = ""
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120
    RESET_TOKEN_EXPIRE_MINUTES: int = 30
    COOKIE_SECURE: bool = False
    COOKIE_NAME: str = "lp_access_token"

    DATABASE_URL: str = _DEFAULT_DB_URL
    REDIS_URL: str = ""

    UPLOAD_DIR: str = _DEFAULT_UPLOAD_DIR
    MAX_UPLOAD_MB: int = 15

    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    # LLM Adapter
    LLM_PROVIDER: str = "none"  # none | auto | openai | gemini | ollama | openai_compatible
    LLM_API_KEY: str = ""
    LLM_MODEL: str = ""
    LLM_BASE_URL: str = ""
    LLM_TIMEOUT_SECONDS: int = 30

    # Embeddings
    EMBEDDING_PROVIDER: str = "auto"  # auto | tfidf | sentence_transformers
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"

    # Resource discovery
    SEARCH_PROVIDER: str = "none"  # none | tavily | serper | brave
    SEARCH_API_KEY: str = ""
    SCRAPER_USER_AGENT: str = "LearnPathAI-EduBot/1.0 (+https://learnpath.local/bot)"
    SCRAPER_TIMEOUT_SECONDS: int = 10
    SCRAPER_MAX_BYTES: int = 1_500_000

    # Rate limits
    RATE_LIMIT_REQUESTS_PER_MINUTE: int = 180
    AUTH_RATE_LIMIT_PER_MINUTE: int = 30

    # Optional admin bootstrap
    ADMIN_EMAIL: str = ""
    ADMIN_PASSWORD: str = ""

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def upload_path(self) -> Path:
        p = Path(self.UPLOAD_DIR).resolve()
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def storage_root(self) -> Path:
        return self.upload_path.parent

    @property
    def is_sqlite(self) -> bool:
        return self.DATABASE_URL.startswith("sqlite")

    @property
    def resolved_secret_key(self) -> str:
        if self.SECRET_KEY and len(self.SECRET_KEY) >= 32 and not self.SECRET_KEY.startswith("change-this"):
            return self.SECRET_KEY
        if self.APP_ENV.lower() == "production":
            raise RuntimeError(
                "SECRET_KEY must be set to a random value of at least 32 characters in production."
            )
        return _load_or_create_dev_secret(self.storage_root)

    @property
    def max_upload_bytes(self) -> int:
        return max(1, self.MAX_UPLOAD_MB) * 1024 * 1024

    @field_validator("LLM_PROVIDER", "EMBEDDING_PROVIDER", "SEARCH_PROVIDER", mode="before")
    @classmethod
    def _lower_strip(cls, v: object) -> str:
        return str(v or "").strip().lower()


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
