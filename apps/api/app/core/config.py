"""Application settings loaded from environment / root .env file.

Secrets are never hardcoded here; defaults are local-development placeholders only.
"""

from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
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

    # P2-T1 (R2 Q6): fixed deployment workspace root for local repository
    # registration. Additive P2 field — P1 fields above are unchanged.
    # None/empty/invalid => fail-closed (registration unavailable, 503).
    # Must be an absolute existing directory; never overridable via API.
    p2_workspace_root: str | None = None

    # P2-T2 (design §4.2/§12): controlled read-only Git adapter limits.
    # Additive P2 fields — P1 fields unchanged. The executable is resolved
    # ONCE at adapter construction (fixed path, never per-request input).
    # PO APPROVED V1 defaults (2026-12-16): timeout 10s, stdout 16 MiB,
    # tree entries 50000, discover depth 4, discover candidates 200.
    # Absolute deployment caps below are ARCHITECTURE PROPOSALS (R2 review):
    # env may tune within bounds, never beyond; out-of-range fails closed.
    p2_git_executable: str | None = None
    p2_git_timeout_seconds: float = 10.0
    p2_git_max_output_bytes: int = 16 * 1024 * 1024
    p2_git_max_stderr_bytes: int = 1024 * 1024
    p2_git_max_tree_entries: int = 50_000
    p2_discover_max_depth: int = 4
    p2_discover_max_repositories: int = 200
    p2_discover_max_directories: int = 20_000
    p2_discover_timeout_seconds: float = 30.0

    # P2-T4 (API R2.3 §5.3/§8): upload subsystem roots and hard limits.
    # Upload root defaults to <repo>/data/uploads; both roots are resolved
    # fail-closed and must be mutually disjoint at every upload operation.
    p2_upload_root: str | None = None
    p2_upload_max_file_bytes: int = 10 * 1024 * 1024
    p2_upload_max_total_bytes: int = 512 * 1024 * 1024
    # P2-T5 Dossier response byte budget (PO fixed default, absolute 2 MiB).
    p2_dossier_max_bytes: int = 2 * 1024 * 1024

    # P3 (D05-A01 / G01): server-side data ownership scope for M1/M3.
    # Additive P3 field - P1/P2 settings above are unchanged. Validation is
    # fail-closed: str, length 1..100, no leading/trailing whitespace,
    # non-blank, no ASCII control characters (ord < 32 or DEL). Default is
    # for local/test only; production must set P3_OWNER_ID explicitly.
    p3_owner_id: str = "local-workspace"

    @field_validator("p3_owner_id", mode="before")
    @classmethod
    def _owner_scope_validate(cls, value: object) -> str:
        if not isinstance(value, str):
            raise ValueError("p3_owner_id must be a string")
        if not 1 <= len(value) <= 100:
            raise ValueError("p3_owner_id length must be within 1..100")
        if value.strip() != value or not value.strip():
            raise ValueError("p3_owner_id must be non-blank without surrounding whitespace")
        if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
            raise ValueError("p3_owner_id must not contain ASCII control characters")
        return value

    @field_validator("p2_git_timeout_seconds", "p2_discover_timeout_seconds")
    @classmethod
    def _seconds_absolute_cap(cls, value: float) -> float:
        if not 0 < value <= 60:
            raise ValueError("seconds settings must be within (0, 60] (absolute cap)")
        return value

    @field_validator("p2_git_max_output_bytes")
    @classmethod
    def _stdout_absolute_cap(cls, value: int) -> int:
        if not 1024 <= value <= 64 * 1024 * 1024:
            raise ValueError("stdout cap must be within [1 KiB, 64 MiB] (absolute cap)")
        return value

    @field_validator("p2_git_max_stderr_bytes")
    @classmethod
    def _stderr_absolute_cap(cls, value: int) -> int:
        if not 1024 <= value <= 4 * 1024 * 1024:
            raise ValueError("stderr cap must be within [1 KiB, 4 MiB] (absolute cap)")
        return value

    @field_validator("p2_git_max_tree_entries")
    @classmethod
    def _entries_absolute_cap(cls, value: int) -> int:
        if not 1 <= value <= 200_000:
            raise ValueError("tree entry cap must be within [1, 200000] (absolute cap)")
        return value

    @field_validator("p2_discover_max_depth")
    @classmethod
    def _depth_absolute_cap(cls, value: int) -> int:
        if not 1 <= value <= 8:
            raise ValueError("discover depth must be within [1, 8] (absolute cap)")
        return value

    @field_validator("p2_discover_max_repositories")
    @classmethod
    def _candidates_absolute_cap(cls, value: int) -> int:
        if not 1 <= value <= 1000:
            raise ValueError("discover candidates must be within [1, 1000] (absolute cap)")
        return value

    @field_validator("p2_discover_max_directories")
    @classmethod
    def _directories_absolute_cap(cls, value: int) -> int:
        if not 1 <= value <= 100_000:
            raise ValueError("discover directory cap must be within [1, 100000] (absolute cap)")
        return value

    @field_validator("p2_upload_max_file_bytes")
    @classmethod
    def _upload_file_absolute_cap(cls, value: int) -> int:
        if not 1 <= value <= 10 * 1024 * 1024:
            raise ValueError("upload single-file cap must be within [1, 10 MiB] (absolute 10 MiB)")
        return value

    @field_validator("p2_upload_max_total_bytes")
    @classmethod
    def _upload_total_absolute_cap(cls, value: int) -> int:
        if not 1 <= value <= 1024 * 1024 * 1024:
            raise ValueError("upload total cap must be within [1 byte, 1 GiB] (absolute 1 GiB)")
        return value

    @field_validator("p2_dossier_max_bytes")
    @classmethod
    def _dossier_absolute_cap(cls, value: int) -> int:
        if not 1 <= value <= 2 * 1024 * 1024:
            raise ValueError("dossier byte budget must be within [1 byte, 2 MiB] (absolute 2 MiB)")
        return value

    @property
    def upload_root_config(self) -> str:
        return self.p2_upload_root or str(ROOT_DIR / "data" / "uploads")

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
