"""p2_project_foundation: P2-T1 three tables (hand-written, R2 approved contract)

Contract: docs/DATABASE_SCHEMA_P2_PROPOSAL_R2.md §3/§8 (Q1–Q10 approved).
Creates projects / git_repositories / project_repositories in dependency
order; downgrade drops in reverse. Enum values are frozen literals here
(migrations are historical artifacts); alignment with app.domain.project
is verified by the 0003 introspection / compare_metadata tests.

ALL defaults are application-side (R2 §2): no server_default anywhere.
0001_baseline.py and 0002_jd_intelligence.py are never modified.
Target: workbench_test ONLY (R2 Q7) — the env.py unified guard asserts
current_database() on the actual migration connection; the workbench
development database and the T1.6b dedicated entry are never used for P2.

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-16
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Tables in dependency order: projects -> git_repositories ->
    # project_repositories. CHECK/UNIQUE inline, indexes afterwards.
    op.create_table(
        "projects",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("goal", sa.Text(), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("tech_stack", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("status IN ('active', 'archived')", name="ck_projects_status"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "git_repositories",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("path_normalized", sa.Text(), nullable=False),
        sa.Column("availability_status", sa.String(length=20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "availability_status IN ('available', 'unavailable')",
            name="ck_git_repositories_availability_status",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("path_normalized", name="uq_git_repositories_path_normalized"),
    )
    op.create_table(
        "project_repositories",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("project_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("repository_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["repository_id"], ["git_repositories.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "project_id", "repository_id", name="uq_project_repositories_project_repository"
        ),
    )

    # Indexes (R2 §3): primary list index is ix_projects_created_id; the
    # status composite index is intentionally NOT created in 0003.
    op.create_index("ix_projects_created_id", "projects", [sa.text("created_at DESC"), "id"])
    op.create_index(
        "ix_git_repositories_created_id", "git_repositories", [sa.text("created_at DESC"), "id"]
    )
    op.create_index(
        "ix_project_repositories_repository", "project_repositories", ["repository_id"]
    )


def downgrade() -> None:
    # Reverse order: indexes first, then tables (test database only;
    # never executed against the development database).
    op.drop_index("ix_project_repositories_repository", table_name="project_repositories")
    op.drop_index("ix_git_repositories_created_id", table_name="git_repositories")
    op.drop_index("ix_projects_created_id", table_name="projects")
    op.drop_table("project_repositories")
    op.drop_table("git_repositories")
    op.drop_table("projects")
