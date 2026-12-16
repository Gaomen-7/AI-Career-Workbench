"""p2_git_snapshots: P2-T3 git_snapshots + git_snapshot_files (Migration 0004)

Contract: docs/DATABASE_SCHEMA_P2_T3_T5_PROPOSAL_R2.2.md §2 (R1/R2 unrevised
clauses remain valid). Hand-written; 0001/0002/0003 are never modified.
Target: workbench_test ONLY (env.py unified guard asserts current_database()
on the actual migration connection).

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-16
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "git_snapshots",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("repository_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("commit_sha", sa.String(length=64), nullable=False),
        sa.Column("tree_sha", sa.String(length=64), nullable=False),
        sa.Column(
            "parent_commit_shas",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column("author_name", sa.String(length=500), nullable=False),
        sa.Column("author_email", sa.String(length=320), nullable=False),
        sa.Column("committer_name", sa.String(length=500), nullable=False),
        sa.Column("committer_email", sa.String(length=320), nullable=False),
        sa.Column("author_timestamp", sa.BigInteger(), nullable=False),
        sa.Column("committer_timestamp", sa.BigInteger(), nullable=False),
        sa.Column("author_tz", sa.String(length=6), nullable=False),
        sa.Column("committer_tz", sa.String(length=6), nullable=False),
        sa.Column("commit_message", sa.Text(), nullable=False),
        sa.Column("commit_message_raw_b64", sa.Text(), nullable=False),
        sa.Column("commit_encoding", sa.String(length=50), nullable=True),
        sa.Column("imported_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("snapshot_status", sa.String(length=20), nullable=False),
        sa.Column("integrity_status", sa.String(length=20), nullable=False),
        sa.Column("last_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("file_count", sa.Integer(), nullable=False),
        sa.Column("metadata_bytes", sa.BigInteger(), nullable=False),
        sa.Column("importer_version", sa.String(length=50), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "snapshot_status IN ('available', 'unavailable', 'integrity_failed')",
            name="ck_git_snapshots_snapshot_status",
        ),
        sa.CheckConstraint(
            "integrity_status IN ('pending', 'verified', 'failed')",
            name="ck_git_snapshots_integrity_status",
        ),
        sa.CheckConstraint(
            "commit_sha ~ '^[0-9a-f]{40}$|^[0-9a-f]{64}$'",
            name="ck_git_snapshots_commit_sha",
        ),
        sa.CheckConstraint(
            "tree_sha ~ '^[0-9a-f]{40}$|^[0-9a-f]{64}$'",
            name="ck_git_snapshots_tree_sha",
        ),
        sa.CheckConstraint(
            "jsonb_typeof(parent_commit_shas) = 'array'",
            name="ck_git_snapshots_parent_commit_shas_array",
        ),
        sa.CheckConstraint(
            "(snapshot_status = 'integrity_failed' AND integrity_status = 'failed') "
            "OR (snapshot_status <> 'integrity_failed' AND integrity_status <> 'failed')",
            name="ck_git_snapshots_status_combination",
        ),
        sa.CheckConstraint("file_count >= 0", name="ck_git_snapshots_file_count"),
        sa.CheckConstraint("metadata_bytes >= 0", name="ck_git_snapshots_metadata_bytes"),
        sa.ForeignKeyConstraint(["repository_id"], ["git_repositories.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "repository_id", "commit_sha", name="uq_git_snapshots_repository_commit"
        ),
    )
    op.create_table(
        "git_snapshot_files",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("snapshot_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("path_raw_b64", sa.Text(), nullable=False),
        sa.Column("path_display", sa.Text(), nullable=False),
        sa.Column("mode", sa.String(length=6), nullable=False),
        sa.Column("object_type", sa.String(length=10), nullable=False),
        sa.Column("object_sha", sa.String(length=64), nullable=False),
        sa.Column("size_bytes", sa.BigInteger(), nullable=True),
        sa.Column("is_symlink", sa.Boolean(), nullable=False),
        sa.Column("is_submodule", sa.Boolean(), nullable=False),
        sa.Column("content_inspection_status", sa.String(length=30), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "mode IN ('100644', '100755', '120000', '160000', '040000')",
            name="ck_git_snapshot_files_mode",
        ),
        sa.CheckConstraint(
            "object_type IN ('blob', 'tree', 'commit')",
            name="ck_git_snapshot_files_object_type",
        ),
        sa.CheckConstraint(
            "object_sha ~ '^[0-9a-f]{40}$|^[0-9a-f]{64}$'",
            name="ck_git_snapshot_files_object_sha",
        ),
        sa.CheckConstraint(
            "size_bytes IS NULL OR size_bytes >= 0",
            name="ck_git_snapshot_files_size_bytes",
        ),
        sa.CheckConstraint(
            "content_inspection_status IN ('not_inspected', 'inspected', 'too_large', "
            "'rejected_binary', 'rejected_sensitive', 'rejected_encoding')",
            name="ck_git_snapshot_files_content_inspection_status",
        ),
        sa.CheckConstraint(
            "(mode IN ('100644','100755','120000') AND object_type = 'blob' "
            "AND size_bytes IS NOT NULL) "
            "OR (mode = '040000' AND object_type = 'tree' AND size_bytes IS NULL) "
            "OR (mode = '160000' AND object_type = 'commit' AND size_bytes IS NULL)",
            name="ck_git_snapshot_files_mode_object_type",
        ),
        sa.CheckConstraint(
            "is_symlink = (mode = '120000') AND is_submodule = (mode = '160000')",
            name="ck_git_snapshot_files_mode_flags",
        ),
        sa.ForeignKeyConstraint(["snapshot_id"], ["git_snapshots.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "snapshot_id", "path_raw_b64", name="uq_git_snapshot_files_snapshot_path"
        ),
    )
    op.create_index(
        "ix_git_snapshots_repository_created",
        "git_snapshots",
        ["repository_id", sa.text("created_at DESC"), "id"],
    )


def downgrade() -> None:
    op.drop_index("ix_git_snapshots_repository_created", table_name="git_snapshots")
    op.drop_table("git_snapshot_files")
    op.drop_table("git_snapshots")
