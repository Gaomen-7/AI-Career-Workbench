"""MVP Resume ORM entity (one table; Migration 0011).

Persists the immutable source snapshot, version/status lifecycle, input
fingerprint and the user-selected/edited resume content of a targeted resume
generated from a confirmed and fresh career pack. Conventions follow the
MVP Career Pack entity.
"""

import uuid
from datetime import UTC, datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.base import Base
from app.domain.resume.enums import (
    RESUME_RULE_VERSION,
    RESUME_TEMPLATE_VERSION,
    ResumeStatus,
)


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _enum_check(column: str, values: tuple[str, ...], name: str) -> CheckConstraint:
    joined = ", ".join(f"'{value}'" for value in values)
    return CheckConstraint(f"{column} IN ({joined})", name=name)


class Resume(Base):
    __tablename__ = "resumes"
    __table_args__ = (
        UniqueConstraint("career_pack_id", "version", name="uq_resumes_pack_version"),
        CheckConstraint("version > 0", name="ck_resumes_version_positive"),
        _enum_check(
            "status",
            tuple(m.value for m in ResumeStatus),
            "ck_resumes_status",
        ),
        CheckConstraint("input_fingerprint ~ '^[0-9a-f]{64}$'", name="ck_resumes_fingerprint"),
        CheckConstraint(
            "length(btrim(template_version)) > 0 AND length(btrim(rule_version)) > 0",
            name="ck_resumes_nonempty_versions",
        ),
        CheckConstraint(
            "jsonb_typeof(source_snapshot_json) = 'object' AND "
            "source_snapshot_json ? 'schema_version' AND "
            "source_snapshot_json ? 'career_pack' AND "
            "source_snapshot_json ? 'gap_analysis' AND "
            "source_snapshot_json ? 'career_profile_revision' AND "
            "source_snapshot_json ? 'jd_analysis' AND "
            "source_snapshot_json ? 'mapping_set' AND "
            "source_snapshot_json ? 'template_version' AND "
            "source_snapshot_json ? 'rule_version'",
            name="ck_resumes_source_snapshot_object",
        ),
        CheckConstraint(
            "jsonb_typeof(content_json) = 'object' AND "
            "content_json ? 'schema_version' AND content_json ? 'basics' AND "
            "content_json ? 'skills' AND content_json ? 'experiences' AND "
            "content_json ? 'education'",
            name="ck_resumes_content_object",
        ),
        CheckConstraint(
            "(status = 'confirmed' AND confirmed_at IS NOT NULL) OR "
            "(status = 'draft' AND confirmed_at IS NULL) OR (status = 'superseded')",
            name="ck_resumes_confirmed_at",
        ),
        Index(
            "uq_resumes_active_draft",
            "career_pack_id",
            unique=True,
            postgresql_where=text("status = 'draft'"),
        ),
        Index(
            "uq_resumes_active_confirmed",
            "career_pack_id",
            unique=True,
            postgresql_where=text("status = 'confirmed'"),
        ),
        Index(
            "ix_resumes_pack_created",
            "career_pack_id",
            text("created_at DESC"),
            "id",
        ),
        Index("ix_resumes_status", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    career_pack_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("career_packs.id", ondelete="RESTRICT"), nullable=False
    )
    gap_analysis_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("gap_analyses.id", ondelete="RESTRICT"), nullable=False
    )
    career_profile_revision_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("career_profile_revisions.id", ondelete="RESTRICT"),
        nullable=False,
    )
    job_revision_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("job_revisions.id", ondelete="RESTRICT"), nullable=False
    )
    jd_analysis_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("jd_analyses.id", ondelete="RESTRICT"), nullable=False
    )
    mapping_set_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("jd_skill_mapping_sets.id", ondelete="RESTRICT"),
        nullable=False,
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default=ResumeStatus.DRAFT.value
    )
    template_version: Mapped[str] = mapped_column(
        String(40), nullable=False, default=RESUME_TEMPLATE_VERSION
    )
    rule_version: Mapped[str] = mapped_column(
        String(30), nullable=False, default=RESUME_RULE_VERSION
    )
    input_fingerprint: Mapped[str] = mapped_column(String(64), nullable=False)
    source_snapshot_json: Mapped[dict[str, object]] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    content_json: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
