"""p3_skill_mapping: M2 jd_skill_mapping_sets / jd_requirement_skill_mappings (Migration 0008)

Contract: docs/p3/P3_M2_JD_SKILL_MAPPING_DESIGN_R1.4.md §3.2-§3.3;
docs/p3/P3_IMPLEMENTATION_PLAN_R1.4.md §10.1-§10.3.
Target: workbench_test ONLY.

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-19
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0008"
down_revision: str | None = "0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

RULE_TUPLES_SQL = (
    "(mapping_status, match_method, confidence, review_status) IN (('mapped', 'exact_key', "
    "'high', 'not_required'), ('mapped', 'exact_name', 'high', 'not_required'), ('mapped', "
    "'exact_alias', 'high', 'not_required'), ('mapped', 'normalized_name', 'medium', "
    "'needs_review'), ('mapped', 'normalized_name', 'medium', 'approved'), ('mapped', "
    "'normalized_name', 'medium', 'rejected'), ('mapped', 'normalized_alias', 'medium', "
    "'needs_review'), ('mapped', 'normalized_alias', 'medium', 'approved'), ('mapped', "
    "'normalized_alias', 'medium', 'rejected'), ('mapped', 'manual_selection', 'high', "
    "'approved'), ('unmapped', 'none', 'none', 'not_required'), ('ambiguous', 'exact_name', "
    "'low', 'needs_review'), ('ambiguous', 'exact_alias', 'low', 'needs_review'), "
    "('ambiguous', 'normalized_name', 'low', 'needs_review'), ('ambiguous', "
    "'normalized_alias', 'low', 'needs_review'), ('ambiguous', 'technology_candidate', "
    "'low', 'needs_review'), ('ambiguous', 'exact_name', 'low', 'rejected'), ('ambiguous', "
    "'exact_alias', 'low', 'rejected'), ('ambiguous', 'normalized_name', 'low', 'rejected'), "
    "('ambiguous', 'normalized_alias', 'low', 'rejected'), ('ambiguous', "
    "'technology_candidate', 'low', 'rejected'))"
)


def upgrade() -> None:
    op.create_table(
        "jd_skill_mapping_sets",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("analysis_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("job_revision_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("mapping_rule_version", sa.String(length=30), nullable=False),
        sa.Column("taxonomy_version", sa.String(length=30), nullable=False),
        sa.Column("catalog_snapshot_hash", sa.String(length=64), nullable=False),
        sa.Column("catalog_snapshot_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("input_fingerprint", sa.String(length=64), nullable=False),
        sa.Column("content_fingerprint", sa.String(length=64), nullable=False),
        sa.Column("requirement_count", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("version > 0", name="ck_jd_skill_mapping_sets_version_positive"),
        sa.CheckConstraint(
            "status IN ('draft', 'active', 'superseded')",
            name="ck_jd_skill_mapping_sets_status",
        ),
        sa.CheckConstraint(
            "requirement_count >= 0", name="ck_jd_skill_mapping_sets_requirement_count"
        ),
        sa.CheckConstraint(
            "catalog_snapshot_hash ~ '^[0-9a-f]{64}$' AND "
            "input_fingerprint ~ '^[0-9a-f]{64}$' AND "
            "content_fingerprint ~ '^[0-9a-f]{64}$'",
            name="ck_jd_skill_mapping_sets_hashes",
        ),
        sa.CheckConstraint(
            "jsonb_typeof(catalog_snapshot_json) = 'object' AND "
            "catalog_snapshot_json ? 'schema_version' AND catalog_snapshot_json ? 'skills'",
            name="ck_jd_skill_mapping_sets_catalog_snapshot_object",
        ),
        sa.CheckConstraint(
            "length(btrim(mapping_rule_version)) > 0 AND length(btrim(taxonomy_version)) > 0",
            name="ck_jd_skill_mapping_sets_nonempty_versions",
        ),
        sa.CheckConstraint(
            "status <> 'active' OR confirmed_at IS NOT NULL",
            name="ck_jd_skill_mapping_sets_active_confirmed",
        ),
        sa.ForeignKeyConstraint(["analysis_id"], ["jd_analyses.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["job_revision_id"], ["job_revisions.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "analysis_id", "version", name="uq_jd_skill_mapping_sets_analysis_version"
        ),
    )
    op.create_index(
        "uq_jd_skill_mapping_sets_active_per_analysis",
        "jd_skill_mapping_sets",
        ["analysis_id"],
        unique=True,
        postgresql_where=sa.text("status = 'active'"),
    )
    op.create_index(
        "uq_jd_skill_mapping_sets_draft_per_analysis",
        "jd_skill_mapping_sets",
        ["analysis_id"],
        unique=True,
        postgresql_where=sa.text("status = 'draft'"),
    )
    op.create_index(
        "ix_jd_skill_mapping_sets_analysis_status",
        "jd_skill_mapping_sets",
        ["analysis_id", "status"],
    )
    op.create_index(
        "ix_jd_skill_mapping_sets_job_revision",
        "jd_skill_mapping_sets",
        ["job_revision_id"],
    )

    op.create_table(
        "jd_requirement_skill_mappings",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("mapping_set_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("requirement_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("skill_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("mapping_status", sa.String(length=20), nullable=False),
        sa.Column("match_method", sa.String(length=30), nullable=False),
        sa.Column("confidence", sa.String(length=10), nullable=False),
        sa.Column("review_status", sa.String(length=20), nullable=False),
        sa.Column("taxonomy_version", sa.String(length=30), nullable=False),
        sa.Column("mapping_rule_version", sa.String(length=30), nullable=False),
        sa.Column("candidates_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("match_basis_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("review_note", sa.Text(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "mapping_status IN ('mapped', 'unmapped', 'ambiguous')",
            name="ck_jd_req_skill_map_status",
        ),
        sa.CheckConstraint(
            "match_method IN ('exact_key', 'exact_name', 'exact_alias', 'normalized_name', "
            "'normalized_alias', 'technology_candidate', 'manual_selection', 'none')",
            name="ck_jd_req_skill_map_method",
        ),
        sa.CheckConstraint(
            "confidence IN ('high', 'medium', 'low', 'none')",
            name="ck_jd_req_skill_map_confidence",
        ),
        sa.CheckConstraint(
            "review_status IN ('not_required', 'needs_review', 'approved', 'rejected')",
            name="ck_jd_req_skill_map_review",
        ),
        sa.CheckConstraint(
            "(mapping_status = 'mapped' AND skill_id IS NOT NULL) OR "
            "(mapping_status IN ('unmapped', 'ambiguous') AND skill_id IS NULL)",
            name="ck_jd_req_skill_map_skill_id_by_status",
        ),
        sa.CheckConstraint(
            "mapping_status <> 'unmapped' OR (match_method = 'none' AND confidence = 'none' "
            "AND review_status = 'not_required' AND candidates_json = '[]'::jsonb)",
            name="ck_jd_req_skill_map_unmapped_shape",
        ),
        sa.CheckConstraint(
            "mapping_status <> 'ambiguous' OR (skill_id IS NULL AND confidence = 'low' "
            "AND review_status IN ('needs_review', 'rejected') "
            "AND jsonb_typeof(candidates_json) = 'array' "
            "AND candidates_json <> '[]'::jsonb)",
            name="ck_jd_req_skill_map_ambiguous_shape",
        ),
        sa.CheckConstraint(
            "mapping_status <> 'mapped' OR (skill_id IS NOT NULL AND match_method <> 'none' "
            "AND confidence IN ('high', 'medium') "
            "AND review_status IN ('not_required', 'needs_review', 'approved', 'rejected'))",
            name="ck_jd_req_skill_map_mapped_shape",
        ),
        sa.CheckConstraint(
            "mapping_status <> 'mapped' OR confidence <> 'medium' "
            "OR review_status IN ('needs_review', 'approved', 'rejected')",
            name="ck_jd_req_skill_map_medium_review",
        ),
        sa.CheckConstraint(
            "(review_status <> 'needs_review' OR mapping_status IN ('mapped', 'ambiguous')) "
            "AND (review_status <> 'approved' OR mapping_status = 'mapped') "
            "AND (mapping_status <> 'mapped' OR confidence <> 'low')",
            name="ck_jd_req_skill_map_review_consistency",
        ),
        sa.CheckConstraint(
            RULE_TUPLES_SQL,
            name="ck_jd_req_skill_map_rule_tuple",
        ),
        sa.CheckConstraint(
            "jsonb_typeof(candidates_json) = 'array' AND jsonb_typeof(match_basis_json) = 'object'",
            name="ck_jd_req_skill_map_candidates_array",
        ),
        sa.CheckConstraint(
            "length(btrim(taxonomy_version)) > 0 AND length(btrim(mapping_rule_version)) > 0",
            name="ck_jd_req_skill_map_nonempty_versions",
        ),
        sa.CheckConstraint(
            "(review_status IN ('approved', 'rejected') AND reviewed_at IS NOT NULL) OR "
            "(review_status IN ('not_required', 'needs_review') AND reviewed_at IS NULL)",
            name="ck_jd_req_skill_map_reviewed_at",
        ),
        sa.ForeignKeyConstraint(
            ["mapping_set_id"], ["jd_skill_mapping_sets.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(["requirement_id"], ["requirements.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["skill_id"], ["skill_catalog.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "uq_jd_req_skill_map_set_req_skill",
        "jd_requirement_skill_mappings",
        ["mapping_set_id", "requirement_id", "skill_id"],
        unique=True,
        postgresql_where=sa.text("skill_id IS NOT NULL"),
    )
    op.create_index(
        "uq_jd_req_skill_map_set_req_unresolved",
        "jd_requirement_skill_mappings",
        ["mapping_set_id", "requirement_id"],
        unique=True,
        postgresql_where=sa.text("skill_id IS NULL"),
    )
    op.create_index(
        "ix_jd_req_skill_map_set_status",
        "jd_requirement_skill_mappings",
        ["mapping_set_id", "mapping_status", "review_status"],
    )
    op.create_index(
        "ix_jd_req_skill_map_requirement",
        "jd_requirement_skill_mappings",
        ["requirement_id"],
    )
    op.create_index("ix_jd_req_skill_map_skill", "jd_requirement_skill_mappings", ["skill_id"])


def downgrade() -> None:
    op.drop_index("ix_jd_req_skill_map_skill", table_name="jd_requirement_skill_mappings")
    op.drop_index("ix_jd_req_skill_map_requirement", table_name="jd_requirement_skill_mappings")
    op.drop_index("ix_jd_req_skill_map_set_status", table_name="jd_requirement_skill_mappings")
    op.drop_index(
        "uq_jd_req_skill_map_set_req_unresolved",
        table_name="jd_requirement_skill_mappings",
    )
    op.drop_index("uq_jd_req_skill_map_set_req_skill", table_name="jd_requirement_skill_mappings")
    op.drop_table("jd_requirement_skill_mappings")

    op.drop_index("ix_jd_skill_mapping_sets_job_revision", table_name="jd_skill_mapping_sets")
    op.drop_index("ix_jd_skill_mapping_sets_analysis_status", table_name="jd_skill_mapping_sets")
    op.drop_index("uq_jd_skill_mapping_sets_draft_per_analysis", table_name="jd_skill_mapping_sets")
    op.drop_index(
        "uq_jd_skill_mapping_sets_active_per_analysis", table_name="jd_skill_mapping_sets"
    )
    op.drop_table("jd_skill_mapping_sets")
