"""mvp_career_pack: MVP Career Pack persistence (Migration 0010)

Contract: P3_MVP_CAREER_PACK_EXECUTION_TASKBOOK_v1.0 (MVP-CP-03).
Adds one new table `career_packs` (no changes to existing tables).
Revision ID: 0010
Revises: 0009
Create Date: 2026-12-21
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0010"
down_revision: str | None = "0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "career_packs",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("gap_analysis_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("career_profile_revision_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("job_revision_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("jd_analysis_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("mapping_set_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("template_version", sa.String(length=40), nullable=False),
        sa.Column("rule_version", sa.String(length=30), nullable=False),
        sa.Column("input_fingerprint", sa.String(length=64), nullable=False),
        sa.Column("source_snapshot_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("sections_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("version > 0", name="ck_career_packs_version_positive"),
        sa.CheckConstraint(
            "status IN ('draft', 'confirmed', 'superseded')", name="ck_career_packs_status"
        ),
        sa.CheckConstraint(
            "input_fingerprint ~ '^[0-9a-f]{64}$'", name="ck_career_packs_fingerprint"
        ),
        sa.CheckConstraint(
            "length(btrim(template_version)) > 0 AND length(btrim(rule_version)) > 0",
            name="ck_career_packs_nonempty_versions",
        ),
        sa.CheckConstraint(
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
        sa.CheckConstraint(
            "jsonb_typeof(sections_json) = 'object' AND "
            "sections_json ? 'schema_version' AND sections_json ? 'sections'",
            name="ck_career_packs_sections_object",
        ),
        sa.CheckConstraint(
            "(status = 'confirmed' AND confirmed_at IS NOT NULL) OR "
            "(status = 'draft' AND confirmed_at IS NULL) OR (status = 'superseded')",
            name="ck_career_packs_confirmed_at",
        ),
        sa.ForeignKeyConstraint(["gap_analysis_id"], ["gap_analyses.id"], ondelete="RESTRICT"),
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
        sa.UniqueConstraint("gap_analysis_id", "version", name="uq_career_packs_gap_version"),
    )
    op.create_index(
        "uq_career_packs_active_draft",
        "career_packs",
        ["gap_analysis_id"],
        unique=True,
        postgresql_where=sa.text("status = 'draft'"),
    )
    op.create_index(
        "uq_career_packs_active_confirmed",
        "career_packs",
        ["gap_analysis_id"],
        unique=True,
        postgresql_where=sa.text("status = 'confirmed'"),
    )
    op.create_index(
        "ix_career_packs_gap_created",
        "career_packs",
        ["gap_analysis_id", sa.text("created_at DESC"), "id"],
    )
    op.create_index("ix_career_packs_status", "career_packs", ["status"])


def downgrade() -> None:
    op.drop_index("ix_career_packs_status", table_name="career_packs")
    op.drop_index("ix_career_packs_gap_created", table_name="career_packs")
    op.drop_index("uq_career_packs_active_confirmed", table_name="career_packs")
    op.drop_index("uq_career_packs_active_draft", table_name="career_packs")
    op.drop_table("career_packs")
