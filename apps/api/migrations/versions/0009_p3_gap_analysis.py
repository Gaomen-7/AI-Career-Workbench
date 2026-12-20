"""p3_gap_analysis: M3 gap_analyses / gap_analysis_items / gap_recommendations (Migration 0009)

Contract: docs/p3/P3_M3_GAP_ANALYSIS_DESIGN.md §3.2-§3.4;
docs/p3/P3_IMPLEMENTATION_PLAN_R1.4.md §10.1-§10.3.3 (R1.2 C1 level CHECK).
Target: workbench_test ONLY.

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-19
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0009"
down_revision: str | None = "0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

REQUIRED_LEVELS_CONDITION = (
    "(item_kind = 'requirement_unresolved' AND required_theory_level IS NULL "
    "AND required_practice_level IS NULL) OR (item_kind <> 'requirement_unresolved' "
    "AND required_theory_level IS NOT NULL AND required_theory_level BETWEEN 1 AND 4 "
    "AND required_practice_level IS NOT NULL AND required_practice_level BETWEEN 1 AND 4)"
)


def upgrade() -> None:
    op.create_table(
        "gap_analyses",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("career_profile_revision_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("job_revision_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("jd_analysis_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("mapping_set_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("rule_version", sa.String(length=30), nullable=False),
        sa.Column("gap_consumer_version", sa.String(length=30), nullable=False),
        sa.Column("requirement_count", sa.Integer(), nullable=False),
        sa.Column("input_fingerprint", sa.String(length=64), nullable=False),
        sa.Column("input_snapshot_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("summary_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("version > 0", name="ck_gap_analyses_version_positive"),
        sa.CheckConstraint(
            "status IN ('draft', 'confirmed', 'superseded')", name="ck_gap_analyses_status"
        ),
        sa.CheckConstraint("requirement_count >= 0", name="ck_gap_analyses_requirement_count"),
        sa.CheckConstraint(
            "input_fingerprint ~ '^[0-9a-f]{64}$'", name="ck_gap_analyses_fingerprint"
        ),
        sa.CheckConstraint(
            "length(btrim(rule_version)) > 0 AND length(btrim(gap_consumer_version)) > 0",
            name="ck_gap_analyses_nonempty_versions",
        ),
        sa.CheckConstraint(
            "jsonb_typeof(input_snapshot_json) = 'object' AND "
            "input_snapshot_json ? 'schema_version' AND input_snapshot_json ? 'career_profile' "
            "AND input_snapshot_json ? 'jd' AND input_snapshot_json ? 'mapping' AND "
            "input_snapshot_json ? 'p2_reference_states' AND "
            "input_snapshot_json ? 'date_context'",
            name="ck_gap_analyses_input_snapshot_object",
        ),
        sa.CheckConstraint(
            "jsonb_typeof(summary_json) = 'object'", name="ck_gap_analyses_summary_object"
        ),
        sa.CheckConstraint(
            "(status = 'confirmed' AND confirmed_at IS NOT NULL) OR "
            "(status = 'draft' AND confirmed_at IS NULL) OR (status = 'superseded')",
            name="ck_gap_analyses_confirmed_at",
        ),
        sa.ForeignKeyConstraint(
            ["career_profile_revision_id"],
            ["career_profile_revisions.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(["job_revision_id"], ["job_revisions.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["jd_analysis_id"], ["jd_analyses.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["mapping_set_id"], ["jd_skill_mapping_sets.id"], ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "career_profile_revision_id",
            "jd_analysis_id",
            "version",
            name="uq_gap_analyses_scope_version",
        ),
    )
    op.create_index(
        "uq_gap_analyses_active_draft",
        "gap_analyses",
        ["career_profile_revision_id", "jd_analysis_id"],
        unique=True,
        postgresql_where=sa.text("status = 'draft'"),
    )
    op.create_index(
        "uq_gap_analyses_active_confirmed",
        "gap_analyses",
        ["career_profile_revision_id", "jd_analysis_id"],
        unique=True,
        postgresql_where=sa.text("status = 'confirmed'"),
    )
    op.create_index(
        "ix_gap_analyses_profile_created",
        "gap_analyses",
        ["career_profile_revision_id", sa.text("created_at DESC"), "id"],
    )
    op.create_index("ix_gap_analyses_jd_status", "gap_analyses", ["jd_analysis_id", "status"])
    op.create_index("ix_gap_analyses_mapping_set", "gap_analyses", ["mapping_set_id"])

    op.create_table(
        "gap_analysis_items",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("analysis_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("requirement_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("target_skill_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("item_kind", sa.String(length=30), nullable=False),
        sa.Column("requirement_type", sa.String(length=30), nullable=False),
        sa.Column("importance", sa.String(length=20), nullable=False),
        sa.Column("required_theory_level", sa.SmallInteger(), nullable=True),
        sa.Column("required_practice_level", sa.SmallInteger(), nullable=True),
        sa.Column("profile_skill_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("mapping_resolution_status", sa.String(length=20), nullable=False),
        sa.Column("level_evaluation_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("evidence_summary_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("detail_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("rule_version", sa.String(length=30), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "item_kind IN ('no_gap', 'skill_gap', 'evidence_gap', 'info_unknown', "
            "'requirement_unresolved')",
            name="ck_gap_analysis_items_kind",
        ),
        sa.CheckConstraint(
            "requirement_type IN ('required', 'preferred', 'unspecified')",
            name="ck_gap_analysis_items_requirement_type",
        ),
        sa.CheckConstraint(
            "importance IN ('critical', 'high', 'medium', 'low', 'unknown')",
            name="ck_gap_analysis_items_importance",
        ),
        sa.CheckConstraint(
            "mapping_resolution_status IN ('matched', 'rejected_only', 'ambiguous', 'unmapped')",
            name="ck_gap_analysis_items_resolution",
        ),
        sa.CheckConstraint(
            "(item_kind = 'requirement_unresolved' AND target_skill_id IS NULL) OR "
            "(item_kind IN ('no_gap', 'skill_gap', 'evidence_gap', 'info_unknown') "
            "AND target_skill_id IS NOT NULL)",
            name="ck_gap_analysis_items_target_by_kind",
        ),
        sa.CheckConstraint(
            "(item_kind = 'requirement_unresolved' AND mapping_resolution_status IN "
            "('rejected_only', 'ambiguous', 'unmapped')) OR "
            "(item_kind <> 'requirement_unresolved' AND mapping_resolution_status = 'matched')",
            name="ck_gap_analysis_items_resolution_by_kind",
        ),
        sa.CheckConstraint(REQUIRED_LEVELS_CONDITION, name="ck_gap_analysis_items_required_levels"),
        sa.CheckConstraint(
            "jsonb_typeof(level_evaluation_json) = 'object' AND "
            "jsonb_typeof(evidence_summary_json) = 'object' AND "
            "jsonb_typeof(detail_json) = 'object'",
            name="ck_gap_analysis_items_json_objects",
        ),
        sa.CheckConstraint(
            "length(btrim(rule_version)) > 0", name="ck_gap_analysis_items_rule_version_nonempty"
        ),
        sa.ForeignKeyConstraint(["analysis_id"], ["gap_analyses.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["requirement_id"], ["requirements.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["target_skill_id"], ["skill_catalog.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["profile_skill_id"], ["profile_skills.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "uq_gap_analysis_items_analysis_req_skill",
        "gap_analysis_items",
        ["analysis_id", "requirement_id", "target_skill_id"],
        unique=True,
        postgresql_where=sa.text("target_skill_id IS NOT NULL"),
    )
    op.create_index(
        "uq_gap_analysis_items_analysis_req_unresolved",
        "gap_analysis_items",
        ["analysis_id", "requirement_id"],
        unique=True,
        postgresql_where=sa.text("target_skill_id IS NULL"),
    )
    op.create_index(
        "ix_gap_analysis_items_analysis_kind", "gap_analysis_items", ["analysis_id", "item_kind"]
    )
    op.create_index("ix_gap_analysis_items_requirement", "gap_analysis_items", ["requirement_id"])
    op.create_index("ix_gap_analysis_items_skill", "gap_analysis_items", ["target_skill_id"])

    op.create_table(
        "gap_recommendations",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("analysis_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("item_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("requirement_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("target_skill_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("recommendation_kind", sa.String(length=40), nullable=False),
        sa.Column("reason_code", sa.String(length=40), nullable=False),
        sa.Column("priority", sa.String(length=20), nullable=False),
        sa.Column("rule_version", sa.String(length=30), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "recommendation_kind IN ('develop_skill_and_evidence', "
            "'provide_supporting_evidence', 'declare_or_assess_skill', "
            "'complete_skill_mapping')",
            name="ck_gap_recommendations_kind",
        ),
        sa.CheckConstraint(
            "reason_code IN ('skill_gap', 'evidence_gap', 'info_unknown', "
            "'requirement_unresolved')",
            name="ck_gap_recommendations_reason",
        ),
        sa.CheckConstraint(
            "priority IN ('high', 'medium', 'low')", name="ck_gap_recommendations_priority"
        ),
        sa.CheckConstraint(
            "(reason_code, recommendation_kind) IN "
            "(('skill_gap', 'develop_skill_and_evidence'), "
            "('evidence_gap', 'provide_supporting_evidence'), "
            "('info_unknown', 'declare_or_assess_skill'), "
            "('requirement_unresolved', 'complete_skill_mapping'))",
            name="ck_gap_recommendations_kind_reason_tuple",
        ),
        sa.CheckConstraint(
            "length(btrim(rule_version)) > 0",
            name="ck_gap_recommendations_rule_version_nonempty",
        ),
        sa.ForeignKeyConstraint(["analysis_id"], ["gap_analyses.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["item_id"], ["gap_analysis_items.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["requirement_id"], ["requirements.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["target_skill_id"], ["skill_catalog.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("analysis_id", "item_id", name="uq_gap_recommendations_analysis_item"),
    )
    op.create_index("ix_gap_recommendations_analysis", "gap_recommendations", ["analysis_id"])
    op.create_index(
        "ix_gap_recommendations_target_skill", "gap_recommendations", ["target_skill_id"]
    )


def downgrade() -> None:
    op.drop_index("ix_gap_recommendations_target_skill", table_name="gap_recommendations")
    op.drop_index("ix_gap_recommendations_analysis", table_name="gap_recommendations")
    op.drop_table("gap_recommendations")

    op.drop_index("ix_gap_analysis_items_skill", table_name="gap_analysis_items")
    op.drop_index("ix_gap_analysis_items_requirement", table_name="gap_analysis_items")
    op.drop_index("ix_gap_analysis_items_analysis_kind", table_name="gap_analysis_items")
    op.drop_index("uq_gap_analysis_items_analysis_req_unresolved", table_name="gap_analysis_items")
    op.drop_index("uq_gap_analysis_items_analysis_req_skill", table_name="gap_analysis_items")
    op.drop_table("gap_analysis_items")

    op.drop_index("ix_gap_analyses_mapping_set", table_name="gap_analyses")
    op.drop_index("ix_gap_analyses_jd_status", table_name="gap_analyses")
    op.drop_index("ix_gap_analyses_profile_created", table_name="gap_analyses")
    op.drop_index("uq_gap_analyses_active_confirmed", table_name="gap_analyses")
    op.drop_index("uq_gap_analyses_active_draft", table_name="gap_analyses")
    op.drop_table("gap_analyses")
