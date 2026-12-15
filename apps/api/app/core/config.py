"""Application settings loaded from environment / root .env file.

Secrets are never hardcoded here; defaults are local-development placeholders only.
"""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# apps/api/app/core/config.py -> repository root is parents[4]
ROOT_DIR = Path(__file__).resolve().parents[4]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ROOT_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = (
        "postgresql+psycopg://workbench:change_me_local_only@127.0.0.1:5432/workbench"
    )
    test_database_url: str = (
        "postgresql+psycopg://workbench:change_me_local_only@127.0.0.1:5432/workbench_test"
    )
    db_connect_timeout_seconds: int = 5

    api_host: str = "127.0.0.1"
    api_port: int = 8000

    # Comma-separated allowlist; never defaults to "*".
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()