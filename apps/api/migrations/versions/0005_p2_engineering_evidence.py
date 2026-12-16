"""p2_engineering_evidence: P2-T4 engineering_evidence (Migration 0005)

Contract: docs/DATABASE_SCHEMA_P2_T3_T5_PROPOSAL_R2.2.md §3 (R1/R2
unrevised clauses remain valid). Hand-written; 0004 is untouched.
Target: workbench_test ONLY.

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-16
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "engineering_evidence",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("project_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("repository_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("snapshot_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("commit_sha", sa.String(length=64), nullable=True),
        sa.Column("source_type", sa.String(length=20), nullable=False),
        sa.Column("evidence_type", sa.String(length=20), nullable=False),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("source_reference", sa.Text(), nullable=False),
        sa.Column(
            "locator_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False
        ),
        sa.Column("content_hash", sa.String(length=64), nullable=True),
        sa.Column("verification_status", sa.String(length=20), nullable=False),
        sa.Column(
            "verification_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True
        ),
        sa.Column("created_by", sa.String(length=100), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "source_type IN ('git_metadata', 'user_uploaded', 'user_declared', "
            "'agent_reported', 'system_verified')",
            name="ck_engineering_evidence_source_type",
        ),
        sa.CheckConstraint(
            "evidence_type IN ('design', 'implementation', 'test', 'issue', "
            "'decision', 'review', 'contribution', 'release', 'other')",
            name="ck_engineering_evidence_evidence_type",
        ),
        sa.CheckConstraint(
            "commit_sha IS NULL OR commit_sha ~ '^[0-9a-f]{40}$|^[0-9a-f]{64}$'",
            name="ck_engineering_evidence_commit_sha",
        ),
        sa.CheckConstraint(
            "jsonb_typeof(locator_json) = 'object'",
            name="ck_engineering_evidence_locator_object",
        ),
        sa.CheckConstraint(
            "content_hash IS NULL OR content_hash ~ '^[0-9a-f]{64}$'",
            name="ck_engineering_evidence_content_hash",
        ),
        sa.CheckConstraint(
            "verification_status IN ('unverified', 'source_checked', 'system_verified', "
            "'rejected', 'stale')",
            name="ck_engineering_evidence_verification_status",
        ),
        sa.CheckConstraint(
            "verification_json IS NULL OR jsonb_typeof(verification_json) = 'object'",
            name="ck_engineering_evidence_verification_json_object",
        ),
        sa.CheckConstraint(
            "verification_status <> 'system_verified' OR (source_type = 'system_verified' "
            "AND verification_json IS NOT NULL)",
            name="ck_engineering_evidence_system_verified_policy",
        ),
        sa.CheckConstraint(
            "verification_status <> 'source_checked' OR (source_type IN "
            "('git_metadata','user_uploaded','system_verified') "
            "AND verification_json IS NOT NULL)",
            name="ck_engineering_evidence_source_checked_policy",
        ),
        sa.CheckConstraint(
            "source_type NOT IN ('user_declared','agent_reported') OR verification_status IN "
            "('unverified','rejected','stale')",
            name="ck_engineering_evidence_user_source_status_policy",
        ),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["repository_id"], ["git_repositories.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(["snapshot_id"], ["git_snapshots.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_engineering_evidence_project_created",
        "engineering_evidence",
        ["project_id", sa.text("created_at DESC"), "id"],
    )
    op.create_index(
        "ix_engineering_evidence_snapshot", "engineering_evidence", ["snapshot_id"]
    )
    op.create_index(
        "ix_engineering_evidence_repository", "engineering_evidence", ["repository_id"]
    )


def downgrade() -> None:
    op.drop_index("ix_engineering_evidence_repository", table_name="engineering_evidence")
    op.drop_index("ix_engineering_evidence_snapshot", table_name="engineering_evidence")
    op.drop_index(
        "ix_engineering_evidence_project_created", table_name="engineering_evidence"
    )
    op.drop_table("engineering_evidence")
