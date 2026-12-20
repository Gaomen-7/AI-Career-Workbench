"""M2 skill mapping ORM entities (two tables; D02-R1.4 §3.2-§3.3; Migration 0008).

The shared workspace catalog table skill_catalog lives in M1 (0007).
All conventions follow P1/P2 entities: UUID PKs, TIMESTAMPTZ with UTC Python
defaults, no server defaults, VARCHAR + named CHECK constraints, JSONB,
every FK ON DELETE RESTRICT.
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
    Text,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.base import Base
from app.domain.skills.enums import (
    RULE_TUPLES,
    Confidence,
    MappingReviewStatus,
    MappingSetStatus,
    MappingStatus,
    MatchMethod,
)


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _enum_check(column: str, values: tuple[str, ...], name: str) -> CheckConstraint:
    joined = ", ".join(f"'{value}'" for value in values)
    return CheckConstraint(f"{column} IN ({joined})", name=name)


MAP_RULE_TUPLES_SQL = (
    "(" + ", ".join("(" + ", ".join(f"'{v}'" for v in t) + ")" for t in RULE_TUPLES) + ")"
)


class JdSkillMappingSet(Base):
    __tablename__ = "jd_skill_mapping_sets"
    __table_args__ = (
        UniqueConstraint(
            "analysis_id", "version", name="uq_jd_skill_mapping_sets_analysis_version"
        ),
        CheckConstraint("version > 0", name="ck_jd_skill_mapping_sets_version_positive"),
        _enum_check(
            "status",
            tuple(m.value for m in MappingSetStatus),
            "ck_jd_skill_mapping_sets_status",
        ),
        CheckConstraint(
            "requirement_count >= 0", name="ck_jd_skill_mapping_sets_requirement_count"
        ),
        CheckConstraint(
            "catalog_snapshot_hash ~ '^[0-9a-f]{64}$' AND "
            "input_fingerprint ~ '^[0-9a-f]{64}$' AND "
            "content_fingerprint ~ '^[0-9a-f]{64}$'",
            name="ck_jd_skill_mapping_sets_hashes",
        ),
        CheckConstraint(
            "jsonb_typeof(catalog_snapshot_json) = 'object' AND "
            "catalog_snapshot_json ? 'schema_version' AND catalog_snapshot_json ? 'skills'",
            name="ck_jd_skill_mapping_sets_catalog_snapshot_object",
        ),
        CheckConstraint(
            "length(btrim(mapping_rule_version)) > 0 AND length(btrim(taxonomy_version)) > 0",
            name="ck_jd_skill_mapping_sets_nonempty_versions",
        ),
        CheckConstraint(
            "status <> 'active' OR confirmed_at IS NOT NULL",
            name="ck_jd_skill_mapping_sets_active_confirmed",
        ),
        Index(
            "uq_jd_skill_mapping_sets_active_per_analysis",
            "analysis_id",
            unique=True,
            postgresql_where=text("status = 'active'"),
        ),
        Index(
            "uq_jd_skill_mapping_sets_draft_per_analysis",
            "analysis_id",
            unique=True,
            postgresql_where=text("status = 'draft'"),
        ),
        Index("ix_jd_skill_mapping_sets_analysis_status", "analysis_id", "status"),
        Index("ix_jd_skill_mapping_sets_job_revision", "job_revision_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    analysis_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("jd_analyses.id", ondelete="RESTRICT"), nullable=False
    )
    job_revision_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("job_revisions.id", ondelete="RESTRICT"), nullable=False
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default=MappingSetStatus.DRAFT.value
    )
    mapping_rule_version: Mapped[str] = mapped_column(String(30), nullable=False)
    taxonomy_version: Mapped[str] = mapped_column(String(30), nullable=False)
    catalog_snapshot_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    catalog_snapshot_json: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)
    input_fingerprint: Mapped[str] = mapped_column(String(64), nullable=False)
    content_fingerprint: Mapped[str] = mapped_column(String(64), nullable=False)
    requirement_count: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class JdRequirementSkillMapping(Base):
    __tablename__ = "jd_requirement_skill_mappings"
    __table_args__ = (
        _enum_check(
            "mapping_status",
            tuple(m.value for m in MappingStatus),
            "ck_jd_req_skill_map_status",
        ),
        _enum_check(
            "match_method", tuple(m.value for m in MatchMethod), "ck_jd_req_skill_map_method"
        ),
        _enum_check(
            "confidence", tuple(m.value for m in Confidence), "ck_jd_req_skill_map_confidence"
        ),
        _enum_check(
            "review_status",
            tuple(m.value for m in MappingReviewStatus),
            "ck_jd_req_skill_map_review",
        ),
        CheckConstraint(
            "(mapping_status = 'mapped' AND skill_id IS NOT NULL) OR "
            "(mapping_status IN ('unmapped', 'ambiguous') AND skill_id IS NULL)",
            name="ck_jd_req_skill_map_skill_id_by_status",
        ),
        CheckConstraint(
            "mapping_status <> 'unmapped' OR (match_method = 'none' AND confidence = 'none' "
            "AND review_status = 'not_required' AND candidates_json = '[]'::jsonb)",
            name="ck_jd_req_skill_map_unmapped_shape",
        ),
        CheckConstraint(
            "mapping_status <> 'ambiguous' OR (skill_id IS NULL AND confidence = 'low' "
            "AND review_status IN ('needs_review', 'rejected') "
            "AND jsonb_typeof(candidates_json) = 'array' "
            "AND candidates_json <> '[]'::jsonb)",
            name="ck_jd_req_skill_map_ambiguous_shape",
        ),
        CheckConstraint(
            "mapping_status <> 'mapped' OR (skill_id IS NOT NULL AND match_method <> 'none' "
            "AND confidence IN ('high', 'medium') "
            "AND review_status IN ('not_required', 'needs_review', 'approved', 'rejected'))",
            name="ck_jd_req_skill_map_mapped_shape",
        ),
        CheckConstraint(
            "mapping_status <> 'mapped' OR confidence <> 'medium' "
            "OR review_status IN ('needs_review', 'approved', 'rejected')",
            name="ck_jd_req_skill_map_medium_review",
        ),
        CheckConstraint(
            "(review_status <> 'needs_review' OR mapping_status IN ('mapped', 'ambiguous')) "
            "AND (review_status <> 'approved' OR mapping_status = 'mapped') "
            "AND (mapping_status <> 'mapped' OR confidence <> 'low')",
            name="ck_jd_req_skill_map_review_consistency",
        ),
        CheckConstraint(
            "(mapping_status, match_method, confidence, review_status) IN " + MAP_RULE_TUPLES_SQL,
            name="ck_jd_req_skill_map_rule_tuple",
        ),
        CheckConstraint(
            "jsonb_typeof(candidates_json) = 'array' AND jsonb_typeof(match_basis_json) = 'object'",
            name="ck_jd_req_skill_map_candidates_array",
        ),
        CheckConstraint(
            "length(btrim(taxonomy_version)) > 0 AND length(btrim(mapping_rule_version)) > 0",
            name="ck_jd_req_skill_map_nonempty_versions",
        ),
        CheckConstraint(
            "(review_status IN ('approved', 'rejected') AND reviewed_at IS NOT NULL) OR "
            "(review_status IN ('not_required', 'needs_review') AND reviewed_at IS NULL)",
            name="ck_jd_req_skill_map_reviewed_at",
        ),
        Index(
            "uq_jd_req_skill_map_set_req_skill",
            "mapping_set_id",
            "requirement_id",
            "skill_id",
            unique=True,
            postgresql_where=text("skill_id IS NOT NULL"),
        ),
        Index(
            "uq_jd_req_skill_map_set_req_unresolved",
            "mapping_set_id",
            "requirement_id",
            unique=True,
            postgresql_where=text("skill_id IS NULL"),
        ),
        Index(
            "ix_jd_req_skill_map_set_status",
            "mapping_set_id",
            "mapping_status",
            "review_status",
        ),
        Index("ix_jd_req_skill_map_requirement", "requirement_id"),
        Index("ix_jd_req_skill_map_skill", "skill_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    mapping_set_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("jd_skill_mapping_sets.id", ondelete="RESTRICT"),
        nullable=False,
    )
    requirement_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("requirements.id", ondelete="RESTRICT"), nullable=False
    )
    skill_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("skill_catalog.id", ondelete="RESTRICT"), nullable=True
    )
    mapping_status: Mapped[str] = mapped_column(String(20), nullable=False)
    match_method: Mapped[str] = mapped_column(String(30), nullable=False)
    confidence: Mapped[str] = mapped_column(String(10), nullable=False)
    review_status: Mapped[str] = mapped_column(String(20), nullable=False)
    taxonomy_version: Mapped[str] = mapped_column(String(30), nullable=False)
    mapping_rule_version: Mapped[str] = mapped_column(String(30), nullable=False)
    candidates_json: Mapped[list[dict[str, object]]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    match_basis_json: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False, default=dict)
    review_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
