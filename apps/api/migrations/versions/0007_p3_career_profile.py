"""p3_career_profile: M1 Career Profile tables (Migration 0007)

Contract: docs/p3/P3_M1_CAREER_PROFILE_DESIGN_R2.3.md §5.1-§5.9;
docs/p3/P3_IMPLEMENTATION_PLAN_R1.4.md §10.1-§10.3.1.
Target: workbench_test ONLY.

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-19
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0007"
down_revision: str | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

EVIDENCE_TARGET_CONDITION = (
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

DATE_ORDER_CONDITION = (
    "end_date IS NULL OR start_date IS NULL OR start_date <= "
    "(CASE end_date_precision WHEN 'month' THEN "
    "(end_date + INTERVAL '1 month' - INTERVAL '1 day')::date ELSE end_date END)"
)

MONTH_FIRST_DAY_CONDITION = (
    "(start_date_precision IS DISTINCT FROM 'month' OR EXTRACT(DAY FROM start_date) = 1) "
    "AND (end_date_precision IS DISTINCT FROM 'month' OR EXTRACT(DAY FROM end_date) = 1)"
)

EDU_YEAR_RANGE_CONDITION = (
    "(start_date IS NULL OR (start_date >= DATE '1000-01-01' AND start_date <= DATE '9999-12-31')) "
    "AND (end_date IS NULL OR (end_date >= DATE '1000-01-01' AND end_date <= DATE '9999-12-31'))"
)

WORK_YEAR_RANGE_CONDITION = (
    "(start_date IS NULL OR (start_date >= DATE '1000-01-01' AND start_date <= DATE '9999-12-31')) "
    "AND (end_date IS NULL OR (end_date >= DATE '1000-01-01' AND end_date <= DATE '9999-12-31'))"
)

GOAL_YEAR_RANGE_CONDITION = (
    "target_date IS NULL OR (target_date >= DATE '1000-01-01' AND target_date <= DATE '9999-12-31')"
)

CAPABILITY_CATEGORIES = (
    "'programming', 'llm_application', 'agent_engineering', 'retrieval', 'backend', "
    "'data_engineering', 'infrastructure', 'quality_assurance', 'observability', "
    "'system_design', 'professional', 'other'"
)


def upgrade() -> None:
    op.create_table(
        "career_profiles",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("owner_id", sa.String(length=100), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("status IN ('active', 'archived')", name="ck_career_profiles_status"),
        sa.CheckConstraint("length(btrim(owner_id)) > 0", name="ck_career_profiles_owner_nonempty"),
        sa.CheckConstraint("length(btrim(title)) > 0", name="ck_career_profiles_title_nonempty"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_career_profiles_owner_created",
        "career_profiles",
        ["owner_id", sa.text("created_at DESC"), "id"],
    )
    op.create_index(
        "ix_career_profiles_owner_status",
        "career_profiles",
        ["owner_id", "status", sa.text("created_at DESC"), "id"],
    )

    op.create_table(
        "career_profile_revisions",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("profile_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("parent_revision_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("schema_version", sa.String(length=30), nullable=False),
        sa.Column("headline", sa.String(length=300), nullable=True),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("change_summary", sa.Text(), nullable=True),
        sa.Column("content_fingerprint", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("version > 0", name="ck_career_profile_revisions_version_positive"),
        sa.CheckConstraint(
            "status IN ('draft', 'confirmed', 'superseded')",
            name="ck_career_profile_revisions_status",
        ),
        sa.CheckConstraint(
            "length(btrim(schema_version)) > 0",
            name="ck_career_profile_revisions_schema_version_nonempty",
        ),
        sa.CheckConstraint(
            "content_fingerprint ~ '^[0-9a-f]{64}$'",
            name="ck_career_profile_revisions_fingerprint",
        ),
        sa.CheckConstraint(
            "parent_revision_id IS NULL OR parent_revision_id <> id",
            name="ck_career_profile_revisions_parent_not_self",
        ),
        sa.CheckConstraint(
            "(status = 'confirmed' AND confirmed_at IS NOT NULL) "
            "OR (status = 'draft' AND confirmed_at IS NULL) OR (status = 'superseded')",
            name="ck_career_profile_revisions_confirmed_at",
        ),
        sa.ForeignKeyConstraint(["profile_id"], ["career_profiles.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["parent_revision_id"], ["career_profile_revisions.id"], ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "profile_id", "version", name="uq_career_profile_revisions_profile_version"
        ),
    )
    op.create_index(
        "uq_career_profile_revisions_active_draft",
        "career_profile_revisions",
        ["profile_id"],
        unique=True,
        postgresql_where=sa.text("status = 'draft'"),
    )
    op.create_index(
        "uq_career_profile_revisions_active_confirmed",
        "career_profile_revisions",
        ["profile_id"],
        unique=True,
        postgresql_where=sa.text("status = 'confirmed'"),
    )
    op.create_index(
        "ix_career_profile_revisions_profile_created",
        "career_profile_revisions",
        ["profile_id", sa.text("created_at DESC"), "id"],
    )
    op.create_index(
        "ix_career_profile_revisions_parent", "career_profile_revisions", ["parent_revision_id"]
    )

    op.create_table(
        "education_records",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("revision_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("institution", sa.String(length=300), nullable=False),
        sa.Column("degree", sa.String(length=100), nullable=True),
        sa.Column("field_of_study", sa.String(length=200), nullable=True),
        sa.Column("start_date", sa.Date(), nullable=True),
        sa.Column("start_date_precision", sa.String(length=10), nullable=True),
        sa.Column("end_date", sa.Date(), nullable=True),
        sa.Column("end_date_precision", sa.String(length=10), nullable=True),
        sa.Column("is_current", sa.Boolean(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("highlights_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "length(btrim(institution)) > 0", name="ck_education_records_institution_nonempty"
        ),
        sa.CheckConstraint(
            "(start_date IS NULL AND start_date_precision IS NULL) "
            "OR (start_date IS NOT NULL AND start_date_precision IS NOT NULL)",
            name="ck_education_records_start_precision_pair",
        ),
        sa.CheckConstraint(
            "(end_date IS NULL AND end_date_precision IS NULL) "
            "OR (end_date IS NOT NULL AND end_date_precision IS NOT NULL)",
            name="ck_education_records_end_precision_pair",
        ),
        sa.CheckConstraint(
            "start_date_precision IS NULL OR start_date_precision IN ('day', 'month')",
            name="ck_education_records_start_precision_values",
        ),
        sa.CheckConstraint(
            "end_date_precision IS NULL OR end_date_precision IN ('day', 'month')",
            name="ck_education_records_end_precision_values",
        ),
        sa.CheckConstraint(MONTH_FIRST_DAY_CONDITION, name="ck_education_records_month_first_day"),
        sa.CheckConstraint(EDU_YEAR_RANGE_CONDITION, name="ck_education_records_date_year_range"),
        sa.CheckConstraint(DATE_ORDER_CONDITION, name="ck_education_records_dates_order"),
        sa.CheckConstraint(
            "NOT is_current OR (end_date IS NULL AND end_date_precision IS NULL)",
            name="ck_education_records_current",
        ),
        sa.CheckConstraint(
            "jsonb_typeof(highlights_json) = 'array'",
            name="ck_education_records_highlights_array",
        ),
        sa.CheckConstraint("sort_order >= 0", name="ck_education_records_sort_order"),
        sa.ForeignKeyConstraint(
            ["revision_id"], ["career_profile_revisions.id"], ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_education_records_revision_sort",
        "education_records",
        ["revision_id", "sort_order", "id"],
    )

    op.create_table(
        "work_experience_records",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("revision_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("organization", sa.String(length=300), nullable=False),
        sa.Column("role_title", sa.String(length=200), nullable=False),
        sa.Column("employment_type", sa.String(length=30), nullable=True),
        sa.Column("start_date", sa.Date(), nullable=True),
        sa.Column("start_date_precision", sa.String(length=10), nullable=True),
        sa.Column("end_date", sa.Date(), nullable=True),
        sa.Column("end_date_precision", sa.String(length=10), nullable=True),
        sa.Column("is_current", sa.Boolean(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("highlights_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "length(btrim(organization)) > 0",
            name="ck_work_experience_records_organization_nonempty",
        ),
        sa.CheckConstraint(
            "length(btrim(role_title)) > 0", name="ck_work_experience_records_role_nonempty"
        ),
        sa.CheckConstraint(
            "employment_type IS NULL OR employment_type IN ('full_time', 'part_time', "
            "'internship', 'contract', 'freelance', 'volunteer', 'other')",
            name="ck_work_experience_records_employment_type",
        ),
        sa.CheckConstraint(
            "(start_date IS NULL AND start_date_precision IS NULL) "
            "OR (start_date IS NOT NULL AND start_date_precision IS NOT NULL)",
            name="ck_work_experience_records_start_precision_pair",
        ),
        sa.CheckConstraint(
            "(end_date IS NULL AND end_date_precision IS NULL) "
            "OR (end_date IS NOT NULL AND end_date_precision IS NOT NULL)",
            name="ck_work_experience_records_end_precision_pair",
        ),
        sa.CheckConstraint(
            "start_date_precision IS NULL OR start_date_precision IN ('day', 'month')",
            name="ck_work_experience_records_start_precision_values",
        ),
        sa.CheckConstraint(
            "end_date_precision IS NULL OR end_date_precision IN ('day', 'month')",
            name="ck_work_experience_records_end_precision_values",
        ),
        sa.CheckConstraint(
            MONTH_FIRST_DAY_CONDITION, name="ck_work_experience_records_month_first_day"
        ),
        sa.CheckConstraint(
            WORK_YEAR_RANGE_CONDITION, name="ck_work_experience_records_date_year_range"
        ),
        sa.CheckConstraint(DATE_ORDER_CONDITION, name="ck_work_experience_records_dates_order"),
        sa.CheckConstraint(
            "NOT is_current OR (end_date IS NULL AND end_date_precision IS NULL)",
            name="ck_work_experience_records_current",
        ),
        sa.CheckConstraint(
            "jsonb_typeof(highlights_json) = 'array'",
            name="ck_work_experience_records_highlights_array",
        ),
        sa.CheckConstraint("sort_order >= 0", name="ck_work_experience_records_sort_order"),
        sa.ForeignKeyConstraint(
            ["revision_id"], ["career_profile_revisions.id"], ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_work_experience_records_revision_sort",
        "work_experience_records",
        ["revision_id", "sort_order", "id"],
    )

    op.create_table(
        "career_goals",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("revision_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("target_role", sa.String(length=200), nullable=True),
        sa.Column("target_industry", sa.String(length=200), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("target_date", sa.Date(), nullable=True),
        sa.Column("target_date_precision", sa.String(length=10), nullable=True),
        sa.Column("target_job_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("length(btrim(title)) > 0", name="ck_career_goals_title_nonempty"),
        sa.CheckConstraint(
            "(target_date IS NULL AND target_date_precision IS NULL) "
            "OR (target_date IS NOT NULL AND target_date_precision IS NOT NULL)",
            name="ck_career_goals_target_precision_pair",
        ),
        sa.CheckConstraint(
            "target_date_precision IS NULL OR target_date_precision IN ('day', 'month')",
            name="ck_career_goals_target_precision_values",
        ),
        sa.CheckConstraint(
            "target_date_precision IS DISTINCT FROM 'month' OR EXTRACT(DAY FROM target_date) = 1",
            name="ck_career_goals_target_month_first_day",
        ),
        sa.CheckConstraint(GOAL_YEAR_RANGE_CONDITION, name="ck_career_goals_target_year_range"),
        sa.CheckConstraint("sort_order >= 0", name="ck_career_goals_sort_order"),
        sa.ForeignKeyConstraint(
            ["revision_id"], ["career_profile_revisions.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(["target_job_id"], ["jobs.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_career_goals_revision_sort", "career_goals", ["revision_id", "sort_order", "id"]
    )
    op.create_index("ix_career_goals_target_job", "career_goals", ["target_job_id"])

    op.create_table(
        "skill_catalog",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("skill_key", sa.String(length=150), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("category", sa.String(length=50), nullable=False),
        sa.Column("aliases_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("taxonomy_version", sa.String(length=30), nullable=False),
        sa.Column("origin", sa.String(length=20), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "skill_key ~ '^[a-z0-9][a-z0-9_.+-]{0,149}$'",
            name="ck_skill_catalog_skill_key_format",
        ),
        sa.CheckConstraint("length(btrim(name)) > 0", name="ck_skill_catalog_name_nonempty"),
        sa.CheckConstraint(
            f"category IN ({CAPABILITY_CATEGORIES})", name="ck_skill_catalog_category"
        ),
        sa.CheckConstraint(
            "jsonb_typeof(aliases_json) = 'array'", name="ck_skill_catalog_aliases_array"
        ),
        sa.CheckConstraint(
            "length(btrim(taxonomy_version)) > 0",
            name="ck_skill_catalog_taxonomy_version_nonempty",
        ),
        sa.CheckConstraint("origin IN ('seed', 'user_created')", name="ck_skill_catalog_origin"),
        sa.CheckConstraint("status IN ('active', 'deprecated')", name="ck_skill_catalog_status"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("skill_key", name="uq_skill_catalog_skill_key"),
    )
    op.create_index("ix_skill_catalog_category_status", "skill_catalog", ["category", "status"])

    op.create_table(
        "profile_skills",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("revision_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("skill_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("self_assessed_theory_level", sa.SmallInteger(), nullable=True),
        sa.Column("self_assessed_practice_level", sa.SmallInteger(), nullable=True),
        sa.Column("declaration_note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "self_assessed_theory_level IS NULL OR self_assessed_theory_level BETWEEN 0 AND 4",
            name="ck_profile_skills_theory_level",
        ),
        sa.CheckConstraint(
            "self_assessed_practice_level IS NULL OR self_assessed_practice_level BETWEEN 0 AND 4",
            name="ck_profile_skills_practice_level",
        ),
        sa.ForeignKeyConstraint(
            ["revision_id"], ["career_profile_revisions.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(["skill_id"], ["skill_catalog.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("revision_id", "skill_id", name="uq_profile_skills_revision_skill"),
    )
    op.create_index("ix_profile_skills_skill", "profile_skills", ["skill_id"])

    op.create_table(
        "skill_assessments",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("revision_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("profile_skill_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("assessment_origin", sa.String(length=30), nullable=False),
        sa.Column("rule_version", sa.String(length=30), nullable=True),
        sa.Column("assessed_theory_level", sa.SmallInteger(), nullable=True),
        sa.Column("assessed_practice_level", sa.SmallInteger(), nullable=True),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "assessment_origin IN ('self_declared', 'rule_based', 'manual_review')",
            name="ck_skill_assessments_origin",
        ),
        sa.CheckConstraint(
            "assessment_origin <> 'rule_based' OR "
            "(rule_version IS NOT NULL AND length(btrim(rule_version)) > 0)",
            name="ck_skill_assessments_rule_version_required",
        ),
        sa.CheckConstraint(
            "assessment_origin = 'rule_based' OR rule_version IS NULL",
            name="ck_skill_assessments_rule_version_forbidden",
        ),
        sa.CheckConstraint(
            "assessed_theory_level IS NULL OR assessed_theory_level BETWEEN 0 AND 4",
            name="ck_skill_assessments_theory_level",
        ),
        sa.CheckConstraint(
            "assessed_practice_level IS NULL OR assessed_practice_level BETWEEN 0 AND 4",
            name="ck_skill_assessments_practice_level",
        ),
        sa.ForeignKeyConstraint(
            ["revision_id"], ["career_profile_revisions.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(["profile_skill_id"], ["profile_skills.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "profile_skill_id", "assessment_origin", name="uq_skill_assessments_skill_origin"
        ),
    )
    op.create_index("ix_skill_assessments_revision", "skill_assessments", ["revision_id"])

    op.create_table(
        "career_skill_evidence",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("revision_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("profile_skill_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("assessment_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("evidence_kind", sa.String(length=30), nullable=False),
        sa.Column("education_record_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("work_experience_record_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("engineering_evidence_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("project_contribution_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("source_reference", sa.String(length=500), nullable=True),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("support_role", sa.String(length=20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "evidence_kind IN ('self_declaration', 'education_record', "
            "'work_experience_record', 'external_material', 'engineering_evidence', "
            "'project_contribution')",
            name="ck_career_skill_evidence_kind",
        ),
        sa.CheckConstraint(EVIDENCE_TARGET_CONDITION, name="ck_career_skill_evidence_target"),
        sa.CheckConstraint(
            "evidence_kind <> 'self_declaration' OR (note IS NOT NULL AND length(btrim(note)) > 0)",
            name="ck_career_skill_evidence_self_declaration_note",
        ),
        sa.CheckConstraint(
            "evidence_kind <> 'external_material' OR "
            "(source_reference IS NOT NULL AND length(btrim(source_reference)) > 0)",
            name="ck_career_skill_evidence_external_reference",
        ),
        sa.CheckConstraint(
            "support_role IN ('primary', 'supporting', 'context')",
            name="ck_career_skill_evidence_support_role",
        ),
        sa.ForeignKeyConstraint(
            ["revision_id"], ["career_profile_revisions.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(["profile_skill_id"], ["profile_skills.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["assessment_id"], ["skill_assessments.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["education_record_id"], ["education_records.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["work_experience_record_id"], ["work_experience_records.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["engineering_evidence_id"], ["engineering_evidence.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["project_contribution_id"], ["project_contributions.id"], ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_career_skill_evidence_revision", "career_skill_evidence", ["revision_id"])
    op.create_index(
        "ix_career_skill_evidence_profile_skill", "career_skill_evidence", ["profile_skill_id"]
    )
    op.create_index(
        "ix_career_skill_evidence_assessment", "career_skill_evidence", ["assessment_id"]
    )
    op.create_index(
        "ix_career_skill_evidence_education", "career_skill_evidence", ["education_record_id"]
    )
    op.create_index(
        "ix_career_skill_evidence_work", "career_skill_evidence", ["work_experience_record_id"]
    )
    op.create_index(
        "ix_career_skill_evidence_engineering", "career_skill_evidence", ["engineering_evidence_id"]
    )
    op.create_index(
        "ix_career_skill_evidence_contribution",
        "career_skill_evidence",
        ["project_contribution_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_career_skill_evidence_contribution", table_name="career_skill_evidence")
    op.drop_index("ix_career_skill_evidence_engineering", table_name="career_skill_evidence")
    op.drop_index("ix_career_skill_evidence_work", table_name="career_skill_evidence")
    op.drop_index("ix_career_skill_evidence_education", table_name="career_skill_evidence")
    op.drop_index("ix_career_skill_evidence_assessment", table_name="career_skill_evidence")
    op.drop_index("ix_career_skill_evidence_profile_skill", table_name="career_skill_evidence")
    op.drop_index("ix_career_skill_evidence_revision", table_name="career_skill_evidence")
    op.drop_table("career_skill_evidence")

    op.drop_index("ix_skill_assessments_revision", table_name="skill_assessments")
    op.drop_table("skill_assessments")

    op.drop_index("ix_profile_skills_skill", table_name="profile_skills")
    op.drop_table("profile_skills")

    op.drop_index("ix_skill_catalog_category_status", table_name="skill_catalog")
    op.drop_table("skill_catalog")

    op.drop_index("ix_career_goals_target_job", table_name="career_goals")
    op.drop_index("ix_career_goals_revision_sort", table_name="career_goals")
    op.drop_table("career_goals")

    op.drop_index("ix_work_experience_records_revision_sort", table_name="work_experience_records")
    op.drop_table("work_experience_records")

    op.drop_index("ix_education_records_revision_sort", table_name="education_records")
    op.drop_table("education_records")

    op.drop_index("ix_career_profile_revisions_parent", table_name="career_profile_revisions")
    op.drop_index(
        "ix_career_profile_revisions_profile_created", table_name="career_profile_revisions"
    )
    op.drop_index(
        "uq_career_profile_revisions_active_confirmed", table_name="career_profile_revisions"
    )
    op.drop_index("uq_career_profile_revisions_active_draft", table_name="career_profile_revisions")
    op.drop_table("career_profile_revisions")

    op.drop_index("ix_career_profiles_owner_status", table_name="career_profiles")
    op.drop_index("ix_career_profiles_owner_created", table_name="career_profiles")
    op.drop_table("career_profiles")
