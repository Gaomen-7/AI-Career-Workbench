"""M3 Gap Analysis ORM entities (three tables; D03 v1.0 §3.2-§3.4; Migration 0009).

Conventions follow P1/P2 entities. The tightened M3 level CHECK follows
D05-R1.2 C1 (non-unresolved items require NOT NULL levels in 1..4).
"""

import uuid
from datetime import UTC, datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.base import Base
from app.domain.gap.enums import (
    GAP_CONSUMER_VERSION,
    M3_RULE_VERSION,
    GapStatus,
    ItemKind,
    MappingResolutionStatus,
    Priority,
    ReasonCode,
    RecommendationKind,
)


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _enum_check(column: str, values: tuple[str, ...], name: str) -> CheckConstraint:
    joined = ", ".join(f"'{value}'" for value in values)
    return CheckConstraint(f"{column} IN ({joined})", name=name)


REQUIRED_LEVELS_CONDITION = (
    "(item_kind = 'requirement_unresolved' AND required_theory_level IS NULL "
    "AND required_practice_level IS NULL) OR (item_kind <> 'requirement_unresolved' "
    "AND required_theory_level IS NOT NULL AND required_theory_level BETWEEN 1 AND 4 "
    "AND required_practice_level IS NOT NULL AND required_practice_level BETWEEN 1 AND 4)"
)


class GapAnalysis(Base):
    __tablename__ = "gap_analyses"
    __table_args__ = (
        UniqueConstraint(
            "career_profile_revision_id",
            "jd_analysis_id",
            "version",
            name="uq_gap_analyses_scope_version",
        ),
        CheckConstraint("version > 0", name="ck_gap_analyses_version_positive"),
        _enum_check("status", tuple(m.value for m in GapStatus), "ck_gap_analyses_status"),
        CheckConstraint("requirement_count >= 0", name="ck_gap_analyses_requirement_count"),
        CheckConstraint("input_fingerprint ~ '^[0-9a-f]{64}$'", name="ck_gap_analyses_fingerprint"),
        CheckConstraint(
            "length(btrim(rule_version)) > 0 AND length(btrim(gap_consumer_version)) > 0",
            name="ck_gap_analyses_nonempty_versions",
        ),
        CheckConstraint(
            "jsonb_typeof(input_snapshot_json) = 'object' AND "
            "input_snapshot_json ? 'schema_version' AND input_snapshot_json ? 'career_profile' "
            "AND input_snapshot_json ? 'jd' AND input_snapshot_json ? 'mapping' AND "
            "input_snapshot_json ? 'p2_reference_states' AND "
            "input_snapshot_json ? 'date_context'",
            name="ck_gap_analyses_input_snapshot_object",
        ),
        CheckConstraint(
            "jsonb_typeof(summary_json) = 'object'", name="ck_gap_analyses_summary_object"
        ),
        CheckConstraint(
            "(status = 'confirmed' AND confirmed_at IS NOT NULL) OR "
            "(status = 'draft' AND confirmed_at IS NULL) OR (status = 'superseded')",
            name="ck_gap_analyses_confirmed_at",
        ),
        Index(
            "uq_gap_analyses_active_draft",
            "career_profile_revision_id",
            "jd_analysis_id",
            unique=True,
            postgresql_where=text("status = 'draft'"),
        ),
        Index(
            "uq_gap_analyses_active_confirmed",
            "career_profile_revision_id",
            "jd_analysis_id",
            unique=True,
            postgresql_where=text("status = 'confirmed'"),
        ),
        Index(
            "ix_gap_analyses_profile_created",
            "career_profile_revision_id",
            text("created_at DESC"),
            "id",
        ),
        Index("ix_gap_analyses_jd_status", "jd_analysis_id", "status"),
        Index("ix_gap_analyses_mapping_set", "mapping_set_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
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
    status: Mapped[str] = mapped_column(String(20), nullable=False, default=GapStatus.DRAFT.value)
    rule_version: Mapped[str] = mapped_column(String(30), nullable=False, default=M3_RULE_VERSION)
    gap_consumer_version: Mapped[str] = mapped_column(
        String(30), nullable=False, default=GAP_CONSUMER_VERSION
    )
    requirement_count: Mapped[int] = mapped_column(Integer, nullable=False)
    input_fingerprint: Mapped[str] = mapped_column(String(64), nullable=False)
    input_snapshot_json: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)
    summary_json: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class GapAnalysisItem(Base):
    __tablename__ = "gap_analysis_items"
    __table_args__ = (
        _enum_check("item_kind", tuple(m.value for m in ItemKind), "ck_gap_analysis_items_kind"),
        _enum_check(
            "requirement_type",
            ("required", "preferred", "unspecified"),
            "ck_gap_analysis_items_requirement_type",
        ),
        _enum_check(
            "importance",
            ("critical", "high", "medium", "low", "unknown"),
            "ck_gap_analysis_items_importance",
        ),
        _enum_check(
            "mapping_resolution_status",
            tuple(m.value for m in MappingResolutionStatus),
            "ck_gap_analysis_items_resolution",
        ),
        CheckConstraint(
            "(item_kind = 'requirement_unresolved' AND target_skill_id IS NULL) OR "
            "(item_kind IN ('no_gap', 'skill_gap', 'evidence_gap', 'info_unknown') "
            "AND target_skill_id IS NOT NULL)",
            name="ck_gap_analysis_items_target_by_kind",
        ),
        CheckConstraint(
            "(item_kind = 'requirement_unresolved' AND mapping_resolution_status IN "
            "('rejected_only', 'ambiguous', 'unmapped')) OR "
            "(item_kind <> 'requirement_unresolved' AND mapping_resolution_status = 'matched')",
            name="ck_gap_analysis_items_resolution_by_kind",
        ),
        CheckConstraint(REQUIRED_LEVELS_CONDITION, name="ck_gap_analysis_items_required_levels"),
        CheckConstraint(
            "jsonb_typeof(level_evaluation_json) = 'object' AND "
            "jsonb_typeof(evidence_summary_json) = 'object' AND "
            "jsonb_typeof(detail_json) = 'object'",
            name="ck_gap_analysis_items_json_objects",
        ),
        CheckConstraint(
            "length(btrim(rule_version)) > 0", name="ck_gap_analysis_items_rule_version_nonempty"
        ),
        Index(
            "uq_gap_analysis_items_analysis_req_skill",
            "analysis_id",
            "requirement_id",
            "target_skill_id",
            unique=True,
            postgresql_where=text("target_skill_id IS NOT NULL"),
        ),
        Index(
            "uq_gap_analysis_items_analysis_req_unresolved",
            "analysis_id",
            "requirement_id",
            unique=True,
            postgresql_where=text("target_skill_id IS NULL"),
        ),
        Index("ix_gap_analysis_items_analysis_kind", "analysis_id", "item_kind"),
        Index("ix_gap_analysis_items_requirement", "requirement_id"),
        Index("ix_gap_analysis_items_skill", "target_skill_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    analysis_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("gap_analyses.id", ondelete="RESTRICT"), nullable=False
    )
    requirement_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("requirements.id", ondelete="RESTRICT"), nullable=False
    )
    target_skill_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("skill_catalog.id", ondelete="RESTRICT"), nullable=True
    )
    item_kind: Mapped[str] = mapped_column(String(30), nullable=False)
    requirement_type: Mapped[str] = mapped_column(String(30), nullable=False)
    importance: Mapped[str] = mapped_column(String(20), nullable=False)
    required_theory_level: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    required_practice_level: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    profile_skill_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("profile_skills.id", ondelete="RESTRICT"), nullable=True
    )
    mapping_resolution_status: Mapped[str] = mapped_column(String(20), nullable=False)
    level_evaluation_json: Mapped[dict[str, object]] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    evidence_summary_json: Mapped[dict[str, object]] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    detail_json: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False, default=dict)
    rule_version: Mapped[str] = mapped_column(String(30), nullable=False, default=M3_RULE_VERSION)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


class GapRecommendation(Base):
    __tablename__ = "gap_recommendations"
    __table_args__ = (
        _enum_check(
            "recommendation_kind",
            tuple(m.value for m in RecommendationKind),
            "ck_gap_recommendations_kind",
        ),
        _enum_check(
            "reason_code", tuple(m.value for m in ReasonCode), "ck_gap_recommendations_reason"
        ),
        _enum_check(
            "priority", tuple(m.value for m in Priority), "ck_gap_recommendations_priority"
        ),
        CheckConstraint(
            "(reason_code, recommendation_kind) IN "
            "(('skill_gap', 'develop_skill_and_evidence'), "
            "('evidence_gap', 'provide_supporting_evidence'), "
            "('info_unknown', 'declare_or_assess_skill'), "
            "('requirement_unresolved', 'complete_skill_mapping'))",
            name="ck_gap_recommendations_kind_reason_tuple",
        ),
        CheckConstraint(
            "length(btrim(rule_version)) > 0",
            name="ck_gap_recommendations_rule_version_nonempty",
        ),
        UniqueConstraint("analysis_id", "item_id", name="uq_gap_recommendations_analysis_item"),
        Index("ix_gap_recommendations_analysis", "analysis_id"),
        Index("ix_gap_recommendations_target_skill", "target_skill_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    analysis_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("gap_analyses.id", ondelete="RESTRICT"), nullable=False
    )
    item_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("gap_analysis_items.id", ondelete="RESTRICT"),
        nullable=False,
    )
    requirement_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("requirements.id", ondelete="RESTRICT"), nullable=False
    )
    target_skill_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("skill_catalog.id", ondelete="RESTRICT"), nullable=True
    )
    recommendation_kind: Mapped[str] = mapped_column(String(40), nullable=False)
    reason_code: Mapped[str] = mapped_column(String(40), nullable=False)
    priority: Mapped[str] = mapped_column(String(20), nullable=False)
    rule_version: Mapped[str] = mapped_column(String(30), nullable=False, default=M3_RULE_VERSION)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
