"""M1 Career Profile ORM entities (nine tables; D01-R2.3 §5; Migration 0007).

Conventions follow P1/P2 entities: UUID PKs with Python-side uuid4 defaults,
TIMESTAMPTZ with UTC-aware Python defaults, no server defaults, VARCHAR +
named CHECK constraints (never native PG enums), JSONB wholesale assignment,
every FK ON DELETE RESTRICT.
"""

import uuid
from datetime import UTC, date, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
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
from app.domain.jd.enums import CapabilityCategory
from app.domain.profile.enums import (
    PROFILE_SCHEMA_VERSION,
    SKILL_TAXONOMY_VERSION,
    AssessmentOrigin,
    EvidenceKind,
    ProfileStatus,
    RevisionStatus,
    SkillOrigin,
    SkillStatus,
    SupportRole,
)


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _enum_check(column: str, values: tuple[str, ...], name: str) -> CheckConstraint:
    joined = ", ".join(f"'{value}'" for value in values)
    return CheckConstraint(f"{column} IN ({joined})", name=name)


_EVIDENCE_TARGET_CONDITION = (
    "(evidence_kind = 'self_declaration' AND education_record_id IS NULL "
    "AND work_experience_record_id IS NULL AND engineering_evidence_id IS NULL "
    "AND project_contribution_id IS NULL AND source_reference IS NULL) OR "
    "(evidence_kind = 'education_record' AND education_record_id IS NOT NULL "
    "AND work_experience_record_id IS NULL AND engineering_evidence_id IS NULL "
    "AND project_contribution_id IS NULL AND source_reference IS NULL) OR "
    "(evidence_kind = 'work_experience_record' AND education_record_id IS NULL "
    "AND work_experience_record_id IS NOT NULL AND engineering_evidence_id IS NULL "
    "AND project_contribution_id IS NULL AND source_reference IS NULL) OR "
    "(evidence_kind = 'external_material' AND education_record_id IS NULL "
    "AND work_experience_record_id IS NULL AND engineering_evidence_id IS NULL "
    "AND project_contribution_id IS NULL AND source_reference IS NOT NULL) OR "
    "(evidence_kind = 'engineering_evidence' AND education_record_id IS NULL "
    "AND work_experience_record_id IS NULL AND engineering_evidence_id IS NOT NULL "
    "AND project_contribution_id IS NULL AND source_reference IS NULL) OR "
    "(evidence_kind = 'project_contribution' AND education_record_id IS NULL "
    "AND work_experience_record_id IS NULL AND engineering_evidence_id IS NULL "
    "AND project_contribution_id IS NOT NULL AND source_reference IS NULL)"
)

_DATE_ORDER_CONDITION = (
    "end_date IS NULL OR start_date IS NULL OR start_date <= "
    "(CASE end_date_precision WHEN 'month' THEN "
    "(end_date + INTERVAL '1 month' - INTERVAL '1 day')::date ELSE end_date END)"
)

_MONTH_FIRST_DAY_CONDITION = (
    "(start_date_precision IS DISTINCT FROM 'month' OR EXTRACT(DAY FROM start_date) = 1) "
    "AND (end_date_precision IS DISTINCT FROM 'month' OR EXTRACT(DAY FROM end_date) = 1)"
)

_EDU_YEAR_RANGE_CONDITION = (
    "(start_date IS NULL OR (start_date >= DATE '1000-01-01' AND start_date <= DATE '9999-12-31')) "
    "AND (end_date IS NULL OR (end_date >= DATE '1000-01-01' AND end_date <= DATE '9999-12-31'))"
)

_WORK_YEAR_RANGE_CONDITION = (
    "(start_date IS NULL OR (start_date >= DATE '1000-01-01' AND start_date <= DATE '9999-12-31')) "
    "AND (end_date IS NULL OR (end_date >= DATE '1000-01-01' AND end_date <= DATE '9999-12-31'))"
)

_GOAL_YEAR_RANGE_CONDITION = (
    "target_date IS NULL OR (target_date >= DATE '1000-01-01' AND target_date <= DATE '9999-12-31')"
)


class CareerProfile(Base):
    __tablename__ = "career_profiles"
    __table_args__ = (
        _enum_check("status", tuple(m.value for m in ProfileStatus), "ck_career_profiles_status"),
        CheckConstraint("length(btrim(owner_id)) > 0", name="ck_career_profiles_owner_nonempty"),
        CheckConstraint("length(btrim(title)) > 0", name="ck_career_profiles_title_nonempty"),
        Index("ix_career_profiles_owner_created", "owner_id", text("created_at DESC"), "id"),
        Index(
            "ix_career_profiles_owner_status", "owner_id", "status", text("created_at DESC"), "id"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    owner_id: Mapped[str] = mapped_column(String(100), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default=ProfileStatus.ACTIVE.value
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


class CareerProfileRevision(Base):
    __tablename__ = "career_profile_revisions"
    __table_args__ = (
        UniqueConstraint(
            "profile_id", "version", name="uq_career_profile_revisions_profile_version"
        ),
        CheckConstraint("version > 0", name="ck_career_profile_revisions_version_positive"),
        _enum_check(
            "status", tuple(m.value for m in RevisionStatus), "ck_career_profile_revisions_status"
        ),
        CheckConstraint(
            "length(btrim(schema_version)) > 0",
            name="ck_career_profile_revisions_schema_version_nonempty",
        ),
        CheckConstraint(
            "content_fingerprint ~ '^[0-9a-f]{64}$'",
            name="ck_career_profile_revisions_fingerprint",
        ),
        CheckConstraint(
            "parent_revision_id IS NULL OR parent_revision_id <> id",
            name="ck_career_profile_revisions_parent_not_self",
        ),
        CheckConstraint(
            "(status = 'confirmed' AND confirmed_at IS NOT NULL) "
            "OR (status = 'draft' AND confirmed_at IS NULL) OR (status = 'superseded')",
            name="ck_career_profile_revisions_confirmed_at",
        ),
        Index(
            "uq_career_profile_revisions_active_draft",
            "profile_id",
            unique=True,
            postgresql_where=text("status = 'draft'"),
        ),
        Index(
            "uq_career_profile_revisions_active_confirmed",
            "profile_id",
            unique=True,
            postgresql_where=text("status = 'confirmed'"),
        ),
        Index(
            "ix_career_profile_revisions_profile_created",
            "profile_id",
            text("created_at DESC"),
            "id",
        ),
        Index("ix_career_profile_revisions_parent", "parent_revision_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    profile_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("career_profiles.id", ondelete="RESTRICT"),
        nullable=False,
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    parent_revision_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("career_profile_revisions.id", ondelete="RESTRICT"),
        nullable=True,
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default=RevisionStatus.DRAFT.value
    )
    schema_version: Mapped[str] = mapped_column(
        String(30), nullable=False, default=PROFILE_SCHEMA_VERSION
    )
    headline: Mapped[str | None] = mapped_column(String(300), nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    change_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    content_fingerprint: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class EducationRecord(Base):
    __tablename__ = "education_records"
    __table_args__ = (
        CheckConstraint(
            "length(btrim(institution)) > 0", name="ck_education_records_institution_nonempty"
        ),
        CheckConstraint(
            "(start_date IS NULL AND start_date_precision IS NULL) "
            "OR (start_date IS NOT NULL AND start_date_precision IS NOT NULL)",
            name="ck_education_records_start_precision_pair",
        ),
        CheckConstraint(
            "(end_date IS NULL AND end_date_precision IS NULL) "
            "OR (end_date IS NOT NULL AND end_date_precision IS NOT NULL)",
            name="ck_education_records_end_precision_pair",
        ),
        CheckConstraint(
            "start_date_precision IS NULL OR start_date_precision IN ('day', 'month')",
            name="ck_education_records_start_precision_values",
        ),
        CheckConstraint(
            "end_date_precision IS NULL OR end_date_precision IN ('day', 'month')",
            name="ck_education_records_end_precision_values",
        ),
        CheckConstraint(_MONTH_FIRST_DAY_CONDITION, name="ck_education_records_month_first_day"),
        CheckConstraint(_EDU_YEAR_RANGE_CONDITION, name="ck_education_records_date_year_range"),
        CheckConstraint(_DATE_ORDER_CONDITION, name="ck_education_records_dates_order"),
        CheckConstraint(
            "NOT is_current OR (end_date IS NULL AND end_date_precision IS NULL)",
            name="ck_education_records_current",
        ),
        CheckConstraint(
            "jsonb_typeof(highlights_json) = 'array'",
            name="ck_education_records_highlights_array",
        ),
        CheckConstraint("sort_order >= 0", name="ck_education_records_sort_order"),
        Index("ix_education_records_revision_sort", "revision_id", "sort_order", "id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    revision_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("career_profile_revisions.id", ondelete="RESTRICT"),
        nullable=False,
    )
    institution: Mapped[str] = mapped_column(String(300), nullable=False)
    degree: Mapped[str | None] = mapped_column(String(100), nullable=True)
    field_of_study: Mapped[str | None] = mapped_column(String(200), nullable=True)
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    start_date_precision: Mapped[str | None] = mapped_column(String(10), nullable=True)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    end_date_precision: Mapped[str | None] = mapped_column(String(10), nullable=True)
    is_current: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    highlights_json: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


class WorkExperienceRecord(Base):
    __tablename__ = "work_experience_records"
    __table_args__ = (
        CheckConstraint(
            "length(btrim(organization)) > 0",
            name="ck_work_experience_records_organization_nonempty",
        ),
        CheckConstraint(
            "length(btrim(role_title)) > 0", name="ck_work_experience_records_role_nonempty"
        ),
        CheckConstraint(
            "employment_type IS NULL OR employment_type IN ('full_time', 'part_time', "
            "'internship', 'contract', 'freelance', 'volunteer', 'other')",
            name="ck_work_experience_records_employment_type",
        ),
        CheckConstraint(
            "(start_date IS NULL AND start_date_precision IS NULL) "
            "OR (start_date IS NOT NULL AND start_date_precision IS NOT NULL)",
            name="ck_work_experience_records_start_precision_pair",
        ),
        CheckConstraint(
            "(end_date IS NULL AND end_date_precision IS NULL) "
            "OR (end_date IS NOT NULL AND end_date_precision IS NOT NULL)",
            name="ck_work_experience_records_end_precision_pair",
        ),
        CheckConstraint(
            "start_date_precision IS NULL OR start_date_precision IN ('day', 'month')",
            name="ck_work_experience_records_start_precision_values",
        ),
        CheckConstraint(
            "end_date_precision IS NULL OR end_date_precision IN ('day', 'month')",
            name="ck_work_experience_records_end_precision_values",
        ),
        CheckConstraint(
            _MONTH_FIRST_DAY_CONDITION, name="ck_work_experience_records_month_first_day"
        ),
        CheckConstraint(
            _WORK_YEAR_RANGE_CONDITION, name="ck_work_experience_records_date_year_range"
        ),
        CheckConstraint(_DATE_ORDER_CONDITION, name="ck_work_experience_records_dates_order"),
        CheckConstraint(
            "NOT is_current OR (end_date IS NULL AND end_date_precision IS NULL)",
            name="ck_work_experience_records_current",
        ),
        CheckConstraint(
            "jsonb_typeof(highlights_json) = 'array'",
            name="ck_work_experience_records_highlights_array",
        ),
        CheckConstraint("sort_order >= 0", name="ck_work_experience_records_sort_order"),
        Index("ix_work_experience_records_revision_sort", "revision_id", "sort_order", "id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    revision_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("career_profile_revisions.id", ondelete="RESTRICT"),
        nullable=False,
    )
    organization: Mapped[str] = mapped_column(String(300), nullable=False)
    role_title: Mapped[str] = mapped_column(String(200), nullable=False)
    employment_type: Mapped[str | None] = mapped_column(String(30), nullable=True)
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    start_date_precision: Mapped[str | None] = mapped_column(String(10), nullable=True)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    end_date_precision: Mapped[str | None] = mapped_column(String(10), nullable=True)
    is_current: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    highlights_json: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


class CareerGoal(Base):
    __tablename__ = "career_goals"
    __table_args__ = (
        CheckConstraint("length(btrim(title)) > 0", name="ck_career_goals_title_nonempty"),
        CheckConstraint(
            "(target_date IS NULL AND target_date_precision IS NULL) "
            "OR (target_date IS NOT NULL AND target_date_precision IS NOT NULL)",
            name="ck_career_goals_target_precision_pair",
        ),
        CheckConstraint(
            "target_date_precision IS NULL OR target_date_precision IN ('day', 'month')",
            name="ck_career_goals_target_precision_values",
        ),
        CheckConstraint(
            "target_date_precision IS DISTINCT FROM 'month' OR EXTRACT(DAY FROM target_date) = 1",
            name="ck_career_goals_target_month_first_day",
        ),
        CheckConstraint(_GOAL_YEAR_RANGE_CONDITION, name="ck_career_goals_target_year_range"),
        CheckConstraint("sort_order >= 0", name="ck_career_goals_sort_order"),
        Index("ix_career_goals_revision_sort", "revision_id", "sort_order", "id"),
        Index("ix_career_goals_target_job", "target_job_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    revision_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("career_profile_revisions.id", ondelete="RESTRICT"),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    target_role: Mapped[str | None] = mapped_column(String(200), nullable=True)
    target_industry: Mapped[str | None] = mapped_column(String(200), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    target_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    target_date_precision: Mapped[str | None] = mapped_column(String(10), nullable=True)
    target_job_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("jobs.id", ondelete="RESTRICT"), nullable=True
    )
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


class SkillCatalog(Base):
    __tablename__ = "skill_catalog"
    __table_args__ = (
        UniqueConstraint("skill_key", name="uq_skill_catalog_skill_key"),
        CheckConstraint(
            "skill_key ~ '^[a-z0-9][a-z0-9_.+-]{0,149}$'",
            name="ck_skill_catalog_skill_key_format",
        ),
        CheckConstraint("length(btrim(name)) > 0", name="ck_skill_catalog_name_nonempty"),
        _enum_check(
            "category",
            tuple(m.value for m in CapabilityCategory),
            "ck_skill_catalog_category",
        ),
        CheckConstraint(
            "jsonb_typeof(aliases_json) = 'array'", name="ck_skill_catalog_aliases_array"
        ),
        CheckConstraint(
            "length(btrim(taxonomy_version)) > 0",
            name="ck_skill_catalog_taxonomy_version_nonempty",
        ),
        _enum_check("origin", tuple(m.value for m in SkillOrigin), "ck_skill_catalog_origin"),
        _enum_check("status", tuple(m.value for m in SkillStatus), "ck_skill_catalog_status"),
        Index("ix_skill_catalog_category_status", "category", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    skill_key: Mapped[str] = mapped_column(String(150), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    category: Mapped[str] = mapped_column(String(50), nullable=False)
    aliases_json: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    taxonomy_version: Mapped[str] = mapped_column(
        String(30), nullable=False, default=SKILL_TAXONOMY_VERSION
    )
    origin: Mapped[str] = mapped_column(String(20), nullable=False, default=SkillOrigin.SEED.value)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default=SkillStatus.ACTIVE.value
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


class ProfileSkill(Base):
    __tablename__ = "profile_skills"
    __table_args__ = (
        UniqueConstraint("revision_id", "skill_id", name="uq_profile_skills_revision_skill"),
        CheckConstraint(
            "self_assessed_theory_level IS NULL OR self_assessed_theory_level BETWEEN 0 AND 4",
            name="ck_profile_skills_theory_level",
        ),
        CheckConstraint(
            "self_assessed_practice_level IS NULL OR self_assessed_practice_level BETWEEN 0 AND 4",
            name="ck_profile_skills_practice_level",
        ),
        Index("ix_profile_skills_skill", "skill_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    revision_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("career_profile_revisions.id", ondelete="RESTRICT"),
        nullable=False,
    )
    skill_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("skill_catalog.id", ondelete="RESTRICT"), nullable=False
    )
    self_assessed_theory_level: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    self_assessed_practice_level: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    declaration_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


class SkillAssessment(Base):
    __tablename__ = "skill_assessments"
    __table_args__ = (
        UniqueConstraint(
            "profile_skill_id", "assessment_origin", name="uq_skill_assessments_skill_origin"
        ),
        _enum_check(
            "assessment_origin",
            tuple(m.value for m in AssessmentOrigin),
            "ck_skill_assessments_origin",
        ),
        CheckConstraint(
            "assessment_origin <> 'rule_based' OR "
            "(rule_version IS NOT NULL AND length(btrim(rule_version)) > 0)",
            name="ck_skill_assessments_rule_version_required",
        ),
        CheckConstraint(
            "assessment_origin = 'rule_based' OR rule_version IS NULL",
            name="ck_skill_assessments_rule_version_forbidden",
        ),
        CheckConstraint(
            "assessed_theory_level IS NULL OR assessed_theory_level BETWEEN 0 AND 4",
            name="ck_skill_assessments_theory_level",
        ),
        CheckConstraint(
            "assessed_practice_level IS NULL OR assessed_practice_level BETWEEN 0 AND 4",
            name="ck_skill_assessments_practice_level",
        ),
        Index("ix_skill_assessments_revision", "revision_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    revision_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("career_profile_revisions.id", ondelete="RESTRICT"),
        nullable=False,
    )
    profile_skill_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("profile_skills.id", ondelete="RESTRICT"), nullable=False
    )
    assessment_origin: Mapped[str] = mapped_column(String(30), nullable=False)
    rule_version: Mapped[str | None] = mapped_column(String(30), nullable=True)
    assessed_theory_level: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    assessed_practice_level: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


class CareerSkillEvidence(Base):
    __tablename__ = "career_skill_evidence"
    __table_args__ = (
        _enum_check(
            "evidence_kind", tuple(m.value for m in EvidenceKind), "ck_career_skill_evidence_kind"
        ),
        CheckConstraint(_EVIDENCE_TARGET_CONDITION, name="ck_career_skill_evidence_target"),
        CheckConstraint(
            "evidence_kind <> 'self_declaration' OR (note IS NOT NULL AND length(btrim(note)) > 0)",
            name="ck_career_skill_evidence_self_declaration_note",
        ),
        CheckConstraint(
            "evidence_kind <> 'external_material' OR "
            "(source_reference IS NOT NULL AND length(btrim(source_reference)) > 0)",
            name="ck_career_skill_evidence_external_reference",
        ),
        _enum_check(
            "support_role",
            tuple(m.value for m in SupportRole),
            "ck_career_skill_evidence_support_role",
        ),
        Index("ix_career_skill_evidence_revision", "revision_id"),
        Index("ix_career_skill_evidence_profile_skill", "profile_skill_id"),
        Index("ix_career_skill_evidence_assessment", "assessment_id"),
        Index("ix_career_skill_evidence_education", "education_record_id"),
        Index("ix_career_skill_evidence_work", "work_experience_record_id"),
        Index("ix_career_skill_evidence_engineering", "engineering_evidence_id"),
        Index("ix_career_skill_evidence_contribution", "project_contribution_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    revision_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("career_profile_revisions.id", ondelete="RESTRICT"),
        nullable=False,
    )
    profile_skill_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("profile_skills.id", ondelete="RESTRICT"), nullable=False
    )
    assessment_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("skill_assessments.id", ondelete="RESTRICT"), nullable=True
    )
    evidence_kind: Mapped[str] = mapped_column(String(30), nullable=False)
    education_record_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("education_records.id", ondelete="RESTRICT"), nullable=True
    )
    work_experience_record_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("work_experience_records.id", ondelete="RESTRICT"),
        nullable=True,
    )
    engineering_evidence_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("engineering_evidence.id", ondelete="RESTRICT"),
        nullable=True,
    )
    project_contribution_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("project_contributions.id", ondelete="RESTRICT"),
        nullable=True,
    )
    source_reference: Mapped[str | None] = mapped_column(String(500), nullable=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    support_role: Mapped[str] = mapped_column(
        String(20), nullable=False, default=SupportRole.SUPPORTING.value
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
