"""mvp_resume: MVP targeted Resume persistence (Migration 0011)

Contract: P3_MVP_APPLICATION_READY_EXECUTION_TASKBOOK_v1.0 (AR-02).
Adds one new table `resumes` (no changes to existing tables).
Revision ID: 0011
Revises: 0010
Create Date: 2026-12-21
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0011"
down_revision: str | None = "0010"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "resumes",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("career_pack_id", sa.Uuid(as_uuid=True), nullable=False),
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
        sa.Column("content_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("version > 0", name="ck_resumes_version_positive"),
        sa.CheckConstraint(
            "status IN ('draft', 'confirmed', 'superseded')", name="ck_resumes_status"
        ),
        sa.CheckConstraint(
            "input_fingerprint ~ '^[0-9a-f]{64}$'", name="ck_resumes_fingerprint"
        ),
        sa.CheckConstraint(
            "length(btrim(template_version)) > 0 AND length(btrim(rule_version)) > 0",
            name="ck_resumes_nonempty_versions",
        ),
        sa.CheckConstraint(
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
        sa.CheckConstraint(
            "jsonb_typeof(content_json) = 'object' AND "
            "content_json ? 'schema_version' AND content_json ? 'basics' AND "
            "content_json ? 'skills' AND content_json ? 'experiences' AND "
            "content_json ? 'education'",
            name="ck_resumes_content_object",
        ),
        sa.CheckConstraint(
            "(status = 'confirmed' AND confirmed_at IS NOT NULL) OR "
            "(status = 'draft' AND confirmed_at IS NULL) OR (status = 'superseded')",
            name="ck_resumes_confirmed_at",
        ),
        sa.ForeignKeyConstraint(["career_pack_id"], ["career_packs.id"], ondelete="RESTRICT"),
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
        sa.UniqueConstraint("career_pack_id", "version", name="uq_resumes_pack_version"),
    )
    op.create_index(
        "uq_resumes_active_draft",
        "resumes",
        ["career_pack_id"],
        unique=True,
        postgresql_where=sa.text("status = 'draft'"),
    )
    op.create_index(
        "uq_resumes_active_confirmed",
        "resumes",
        ["career_pack_id"],
        unique=True,
        postgresql_where=sa.text("status = 'confirmed'"),
    )
    op.create_index(
        "ix_resumes_pack_created",
        "resumes",
        ["career_pack_id", sa.text("created_at DESC"), "id"],
    )
    op.create_index("ix_resumes_status", "resumes", ["status"])


def downgrade() -> None:
    op.drop_index("ix_resumes_status", table_name="resumes")
    op.drop_index("ix_resumes_pack_created", table_name="resumes")
    op.drop_index("uq_resumes_active_confirmed", table_name="resumes")
    op.drop_index("uq_resumes_active_draft", table_name="resumes")
    op.drop_table("resumes")