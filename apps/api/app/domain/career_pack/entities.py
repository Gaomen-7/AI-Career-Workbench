"""MVP Career Pack ORM entity (one table; Migration 0010).

Persists the source snapshot, version/status lifecycle, input fingerprint and
the structured, editable content blocks of a career pack generated from a
confirmed gap analysis. Conventions follow the M3 gap entities.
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
from app.domain.career_pack.enums import (
    CAREER_PACK_RULE_VERSION,
    CAREER_PACK_TEMPLATE_VERSION,
    CareerPackStatus,
)


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _enum_check(column: str, values: tuple[str, ...], name: str) -> CheckConstraint:
    joined = ", ".join(f"'{value}'" for value in values)
    return CheckConstraint(f"{column} IN ({joined})", name=name)


class CareerPack(Base):
    __tablename__ = "career_packs"
    __table_args__ = (
        UniqueConstraint("gap_analysis_id", "version", name="uq_career_packs_gap_version"),
        CheckConstraint("version > 0", name="ck_career_packs_version_positive"),
        _enum_check(
            "status",
            tuple(m.value for m in CareerPackStatus),
            "ck_career_packs_status",
        ),
        CheckConstraint("input_fingerprint ~ '^[0-9a-f]{64}$'", name="ck_career_packs_fingerprint"),
        CheckConstraint(
            "length(btrim(template_version)) > 0 AND length(btrim(rule_version)) > 0",
            name="ck_career_packs_nonempty_versions",
        ),
        CheckConstraint(
            "jsonb_typeof(source_snapshot_json) = 'object' AND "
            "source_snapshot_json ? 'schema_version' AND "
            "source_snapshot_json ? 'gap_analysis' AND "
            "source_snapshot_json ? 'career_profile_revision' AND "
            "source_snapshot_json ? 'jd_analysis' AND "
            "source_snapshot_json ? 'mapping_set' AND "
            "source_snapshot_json ? 'template_version' AND "
            "source_snapshot_json ? 'rule_version'",
            name="ck_career_packs_source_snapshot_object",
        ),
        CheckConstraint(
            "jsonb_typeof(sections_json) = 'object' AND "
            "sections_json ? 'schema_version' AND sections_json ? 'sections'",
            name="ck_career_packs_sections_object",
        ),
        CheckConstraint(
            "(status = 'confirmed' AND confirmed_at IS NOT NULL) OR "
            "(status = 'draft' AND confirmed_at IS NULL) OR (status = 'superseded')",
            name="ck_career_packs_confirmed_at",
        ),
        Index(
            "uq_career_packs_active_draft",
            "gap_analysis_id",
            unique=True,
            postgresql_where=text("status = 'draft'"),
        ),
        Index(
            "uq_career_packs_active_confirmed",
            "gap_analysis_id",
            unique=True,
            postgresql_where=text("status = 'confirmed'"),
        ),
        Index(
            "ix_career_packs_gap_created",
            "gap_analysis_id",
            text("created_at DESC"),
            "id",
        ),
        Index("ix_career_packs_status", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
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
        String(20), nullable=False, default=CareerPackStatus.DRAFT.value
    )
    template_version: Mapped[str] = mapped_column(
        String(40), nullable=False, default=CAREER_PACK_TEMPLATE_VERSION
    )
    rule_version: Mapped[str] = mapped_column(
        String(30), nullable=False, default=CAREER_PACK_RULE_VERSION
    )
    input_fingerprint: Mapped[str] = mapped_column(String(64), nullable=False)
    source_snapshot_json: Mapped[dict[str, object]] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    sections_json: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
