"""P2 Project Foundation ORM entities — the three P2-T1 tables (R2 §3).

Contract: docs/DATABASE_SCHEMA_P2_PROPOSAL_R2.md §2/§3. Conventions follow
P1 (app/domain/jd/entities.py):
- UUID PKs via Uuid(as_uuid=True), Python-side default uuid4;
- TIMESTAMPTZ everywhere, UTC-aware Python defaults; mutable entities
  (projects, git_repositories) carry created_at/updated_at, the immutable
  association table (project_repositories) carries created_at only;
- enums stored as VARCHAR + named CHECK (no PG native ENUM);
- JSONB assigned wholesale; every FK ON DELETE RESTRICT;
- ALL defaults are application-side (R2 §2: no server_default without an
  explicit design basis; the database only enforces NOT NULL / CHECK).

projects: metadata container, archive-only lifecycle, no physical DELETE.
git_repositories: shared registry; identity = path_normalized, computed
server-side (canonical resolution + component-level boundary, R2 §3.2/§4).
project_repositories: N:M association; unlink physically deletes the row
only — never the repository, the project, or any history (R2 Q4, ADR-P2-008).
"""

import uuid
from datetime import UTC, datetime
from enum import StrEnum

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.base import Base
from app.domain.project.enums import AvailabilityStatus, ProjectStatus


def _utcnow() -> datetime:
    """UTC-aware timestamp default (application side, not server side)."""
    return datetime.now(UTC)


def _enum_check(column: str, enum_cls: type[StrEnum], name: str) -> CheckConstraint:
    """Build a VARCHAR IN (...) CHECK from the Python enum (single source)."""
    values = ", ".join(f"'{member.value}'" for member in enum_cls)
    return CheckConstraint(f"{column} IN ({values})", name=name)


class Project(Base):
    """Mutable project metadata container. name is NOT unique (R2 Q1);
    identity is the UUID. updated_at is the metadata optimistic-concurrency
    version (R2 §7.1); link/unlink never touch it."""

    __tablename__ = "projects"
    __table_args__ = (
        _enum_check("status", ProjectStatus, "ck_projects_status"),
        # Primary list index (R2 engineering detail 1): supports the full
        # list ordering without a status filter. The status composite index
        # is intentionally NOT created in 0003.
        Index("ix_projects_created_id", text("created_at DESC"), "id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    goal: Mapped[str | None] = mapped_column(Text, nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    tech_stack: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default=ProjectStatus.ACTIVE.value
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )


class GitRepository(Base):
    """Shared local-repository registry record (metadata only in T1).

    Identity = path_normalized (UNIQUE, server-computed; clients never
    submit pre-normalized values). A repository relocated to a new path is
    a NEW record; records are never auto-merged (R2 §3.2). No physical
    DELETE; unlinking a project never removes this row.
    """

    __tablename__ = "git_repositories"
    __table_args__ = (
        _enum_check(
            "availability_status",
            AvailabilityStatus,
            "ck_git_repositories_availability_status",
        ),
        UniqueConstraint("path_normalized", name="uq_git_repositories_path_normalized"),
        Index("ix_git_repositories_created_id", text("created_at DESC"), "id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    path_normalized: Mapped[str] = mapped_column(Text, nullable=False)
    availability_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default=AvailabilityStatus.AVAILABLE.value
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )


class ProjectRepository(Base):
    """Immutable N:M association row (created_at only, no updated_at).

    UNIQUE(project_id, repository_id) backs concurrent duplicate links;
    both FKs are RESTRICT. unlink deletes this row only (R2 Q4); re-linking
    afterwards creates a NEW row with a new id/created_at.
    """

    __tablename__ = "project_repositories"
    __table_args__ = (
        UniqueConstraint(
            "project_id", "repository_id", name="uq_project_repositories_project_repository"
        ),
        Index("ix_project_repositories_repository", "repository_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="RESTRICT"), nullable=False
    )
    repository_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("git_repositories.id", ondelete="RESTRICT"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
