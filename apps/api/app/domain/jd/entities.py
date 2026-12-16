"""P1 JD Intelligence ORM entities — the seven business tables.

Contract: docs/p1/P1_DESIGN.md 1.3 §5 (fields), §5.9 (indexes/CHECK) and
docs/dev-log/P1_T1_PLAN.md R3b §2.3/§2.4. Conventions (plan §2.1):
- UUID PKs via Uuid(as_uuid=True), Python-side default uuid4;
- TIMESTAMPTZ everywhere, UTC-aware Python defaults; mutable entities
  (jobs, jd_analyses, runs) carry created_at/updated_at, immutable tables
  (job_revisions, requirements, requirement_evidence, idempotency_records)
  carry created_at only;
- enums stored as VARCHAR + CHECK (no PG native ENUM);
- JSONB assigned wholesale (no MutableDict in-place tracking);
- every FK ON DELETE RESTRICT, indexed or covered by a unique index.

Content immutability is enforced by Repository write primitives (T1.5);
the ORM itself only models structure. No migration is created in T1.1.
"""

import uuid
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import (
    CHAR,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.base import Base
from app.domain.jd.enums import (
    ANALYSIS_SCHEMA_VERSION,
    TAXONOMY_VERSION,
    AnalysisOrigin,
    AnalysisStatus,
    CapabilityCategory,
    Importance,
    JobStatus,
    RequirementType,
    RequirementTypeSource,
    RunStatus,
    SourceType,
)


def _utcnow() -> datetime:
    """UTC-aware timestamp default (application side, not server side)."""
    return datetime.now(UTC)


def _enum_check(column: str, enum_cls: type[StrEnum], name: str) -> CheckConstraint:
    """Build a VARCHAR IN (...) CHECK from the Python enum (single source)."""
    values = ", ".join(f"'{member.value}'" for member in enum_cls)
    return CheckConstraint(f"{column} IN ({values})", name=name)


class Job(Base):
    """Mutable job record; JD text lives in job_revisions, never here."""

    __tablename__ = "jobs"
    __table_args__ = (
        _enum_check("status", JobStatus, "ck_jobs_status"),
        Index("ix_jobs_status_created_id", "status", text("created_at DESC"), "id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    company: Mapped[str | None] = mapped_column(String(200), nullable=True)
    source_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default=JobStatus.ACTIVE.value
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )


class JobRevision(Base):
    """Immutable JD snapshot. Reuse requires content_hash AND normalized
    metadata_json to match the latest revision (ADR-P1-007); that decision
    lives in the revisions Repository (T1.5), not in the ORM."""

    __tablename__ = "job_revisions"
    __table_args__ = (
        CheckConstraint("version > 0", name="ck_job_revisions_version_positive"),
        UniqueConstraint("job_id", "version", name="uq_job_revisions_job_version"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("jobs.id", ondelete="RESTRICT"), nullable=False
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    raw_jd: Mapped[str] = mapped_column(Text, nullable=False)
    content_hash: Mapped[str] = mapped_column(CHAR(64), nullable=False)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


class Run(Base):
    """Mutable workflow run. Idempotency lives in idempotency_records only
    (ADR-P1-003); attempt_count counts provider calls of THIS run."""

    __tablename__ = "runs"
    __table_args__ = (
        _enum_check("status", RunStatus, "ck_runs_status"),
        CheckConstraint("attempt_count >= 0", name="ck_runs_attempt_count_non_negative"),
        Index("ix_runs_revision_status_created", "job_revision_id", "status", "created_at"),
        Index(
            "uq_runs_active_per_revision",
            "job_revision_id",
            unique=True,
            postgresql_where=text("status IN ('queued', 'running')"),
        ),
        Index("ix_runs_retry_of_run_id", "retry_of_run_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_revision_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("job_revisions.id", ondelete="RESTRICT"), nullable=False
    )
    workflow: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default=RunStatus.QUEUED.value
    )
    provider: Mapped[str | None] = mapped_column(String(100), nullable=True)
    model: Mapped[str | None] = mapped_column(String(150), nullable=True)
    prompt_version: Mapped[str | None] = mapped_column(String(30), nullable=True)
    attempt_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    checkpoint_json: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    error_json: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    usage_json: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    retry_of_run_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("runs.id", ondelete="RESTRICT"), nullable=True
    )
    cancel_requested_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )


class JdAnalysis(Base):
    """Analysis report: content immutable, lifecycle (status) mutable.
    schema_version fixed to 1.1 for P1 (ADR-P1-006)."""

    __tablename__ = "jd_analyses"
    __table_args__ = (
        CheckConstraint("version > 0", name="ck_jd_analyses_version_positive"),
        _enum_check("status", AnalysisStatus, "ck_jd_analyses_status"),
        _enum_check("origin", AnalysisOrigin, "ck_jd_analyses_origin"),
        UniqueConstraint("job_revision_id", "version", name="uq_jd_analyses_revision_version"),
        Index(
            "uq_jd_analyses_run_id",
            "run_id",
            unique=True,
            postgresql_where=text("run_id IS NOT NULL"),
        ),
        Index(
            "uq_jd_analyses_draft_per_revision",
            "job_revision_id",
            unique=True,
            postgresql_where=text("status = 'draft'"),
        ),
        Index(
            "uq_jd_analyses_confirmed_per_revision",
            "job_revision_id",
            unique=True,
            postgresql_where=text("status = 'confirmed'"),
        ),
        Index("ix_jd_analyses_parent_analysis_id", "parent_analysis_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_revision_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("job_revisions.id", ondelete="RESTRICT"), nullable=False
    )
    run_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("runs.id", ondelete="RESTRICT"), nullable=True
    )
    parent_analysis_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("jd_analyses.id", ondelete="RESTRICT"), nullable=True
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default=AnalysisStatus.DRAFT.value
    )
    origin: Mapped[str] = mapped_column(String(20), nullable=False)
    schema_version: Mapped[str] = mapped_column(
        String(30), nullable=False, default=ANALYSIS_SCHEMA_VERSION
    )
    taxonomy_version: Mapped[str] = mapped_column(
        String(30), nullable=False, default=TAXONOMY_VERSION
    )
    summary_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    unknowns_json: Mapped[list[Any]] = mapped_column(JSONB, nullable=False)
    provenance_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Requirement(Base):
    """Immutable identified capability. source_type = capability identification
    provenance; requirement_type_source = necessity classification provenance
    (ADR-P1-006) — independent columns, never conflated. Unknown items go to
    jd_analyses.unknowns_json, never into this table."""

    __tablename__ = "requirements"
    __table_args__ = (
        _enum_check("category", CapabilityCategory, "ck_requirements_category"),
        _enum_check("requirement_type", RequirementType, "ck_requirements_requirement_type"),
        _enum_check(
            "requirement_type_source",
            RequirementTypeSource,
            "ck_requirements_requirement_type_source",
        ),
        _enum_check("importance", Importance, "ck_requirements_importance"),
        _enum_check("source_type", SourceType, "ck_requirements_source_type"),
        CheckConstraint("sort_order >= 0", name="ck_requirements_sort_order_non_negative"),
        UniqueConstraint(
            "analysis_id", "capability_key", name="uq_requirements_analysis_capability"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    analysis_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("jd_analyses.id", ondelete="RESTRICT"), nullable=False
    )
    capability_key: Mapped[str] = mapped_column(String(150), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    category: Mapped[str] = mapped_column(String(50), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    technologies: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    requirement_type: Mapped[str] = mapped_column(String(30), nullable=False)
    requirement_type_source: Mapped[str] = mapped_column(String(20), nullable=False)
    importance: Mapped[str] = mapped_column(String(20), nullable=False)
    source_type: Mapped[str] = mapped_column(String(20), nullable=False)
    reasoning_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


class RequirementEvidence(Base):
    """Immutable verbatim quote. Offsets are Python Unicode code point
    half-open intervals; raw_jd[start:end] == source_quote is enforced by
    the domain validator (T1.2) before write — a DB CHECK cannot span tables."""

    __tablename__ = "requirement_evidence"
    __table_args__ = (
        CheckConstraint(
            "start_offset >= 0 AND end_offset > start_offset",
            name="ck_requirement_evidence_offsets",
        ),
        Index("ix_requirement_evidence_requirement", "requirement_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    requirement_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("requirements.id", ondelete="RESTRICT"), nullable=False
    )
    segment_id: Mapped[str] = mapped_column(String(30), nullable=False)
    source_quote: Mapped[str] = mapped_column(Text, nullable=False)
    start_offset: Mapped[int] = mapped_column(Integer, nullable=False)
    end_offset: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


class IdempotencyRecord(Base):
    """Immutable idempotency ledger (ADR-P1-003). operation naming follows
    P1_DESIGN §5.8: scoped `jobs.update:{id}` for existing resources,
    collection-level `jobs:create` for creation. No automatic cleanup in P1."""

    __tablename__ = "idempotency_records"
    __table_args__ = (
        CheckConstraint(
            "response_status >= 100 AND response_status <= 599",
            name="ck_idempotency_records_response_status",
        ),
        UniqueConstraint("operation", "idempotency_key", name="uq_idempotency_operation_key"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    operation: Mapped[str] = mapped_column(String(200), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False)
    request_hash: Mapped[str] = mapped_column(CHAR(64), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(50), nullable=False)
    resource_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    response_status: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    response_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
