"""jd_intelligence: P1 seven business tables (hand-written, ADR-P1-002/006/007)

Contract: docs/p1/P1_DESIGN.md 1.3 §5 / docs/dev-log/P1_T1_PLAN.md R3b §2.3/§2.4.
Enum values are frozen literals here (migrations are historical artifacts);
alignment with app.domain.jd.enums is verified by T1.4 introspection tests.
0001_baseline.py is never modified.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-16
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Tables in dependency order; CHECK/UNIQUE inline, indexes afterwards.
    op.create_table(
        "jobs",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=True),
        sa.Column("company", sa.String(length=200), nullable=True),
        sa.Column("source_url", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("status IN ('active', 'archived')", name="ck_jobs_status"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "job_revisions",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("job_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("raw_jd", sa.Text(), nullable=False),
        sa.Column("content_hash", sa.CHAR(length=64), nullable=False),
        sa.Column("metadata_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("version > 0", name="ck_job_revisions_version_positive"),
        sa.ForeignKeyConstraint(["job_id"], ["jobs.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("job_id", "version", name="uq_job_revisions_job_version"),
    )
    op.create_table(
        "runs",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("job_revision_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("workflow", sa.String(length=100), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("provider", sa.String(length=100), nullable=True),
        sa.Column("model", sa.String(length=150), nullable=True),
        sa.Column("prompt_version", sa.String(length=30), nullable=True),
        sa.Column("attempt_count", sa.Integer(), nullable=False),
        sa.Column("checkpoint_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("error_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("usage_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("retry_of_run_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("cancel_requested_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "status IN ('queued', 'running', 'succeeded', 'failed', 'cancelled')",
            name="ck_runs_status",
        ),
        sa.CheckConstraint("attempt_count >= 0", name="ck_runs_attempt_count_non_negative"),
        sa.ForeignKeyConstraint(["job_revision_id"], ["job_revisions.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["retry_of_run_id"], ["runs.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "jd_analyses",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("job_revision_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("run_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("parent_analysis_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("origin", sa.String(length=20), nullable=False),
        sa.Column("schema_version", sa.String(length=30), nullable=False),
        sa.Column("taxonomy_version", sa.String(length=30), nullable=False),
        sa.Column("summary_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("unknowns_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("provenance_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("version > 0", name="ck_jd_analyses_version_positive"),
        sa.CheckConstraint(
            "status IN ('draft', 'confirmed', 'superseded')", name="ck_jd_analyses_status"
        ),
        sa.CheckConstraint("origin IN ('llm', 'manual')", name="ck_jd_analyses_origin"),
        sa.ForeignKeyConstraint(["job_revision_id"], ["job_revisions.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["run_id"], ["runs.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["parent_analysis_id"], ["jd_analyses.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("job_revision_id", "version", name="uq_jd_analyses_revision_version"),
    )
    op.create_table(
        "requirements",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("analysis_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("capability_key", sa.String(length=150), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("category", sa.String(length=50), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("technologies", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("requirement_type", sa.String(length=30), nullable=False),
        sa.Column("requirement_type_source", sa.String(length=20), nullable=False),
        sa.Column("importance", sa.String(length=20), nullable=False),
        sa.Column("source_type", sa.String(length=20), nullable=False),
        sa.Column("reasoning_summary", sa.Text(), nullable=True),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "category IN ('programming', 'llm_application', 'agent_engineering', "
            "'retrieval', 'backend', 'data_engineering', 'infrastructure', "
            "'quality_assurance', 'observability', 'system_design', 'professional', 'other')",
            name="ck_requirements_category",
        ),
        sa.CheckConstraint(
            "requirement_type IN ('required', 'preferred', 'unspecified')",
            name="ck_requirements_requirement_type",
        ),
        sa.CheckConstraint(
            "requirement_type_source IN ('explicit', 'inferred')",
            name="ck_requirements_requirement_type_source",
        ),
        sa.CheckConstraint(
            "importance IN ('critical', 'high', 'medium', 'low', 'unknown')",
            name="ck_requirements_importance",
        ),
        sa.CheckConstraint(
            "source_type IN ('explicit', 'inferred')", name="ck_requirements_source_type"
        ),
        sa.CheckConstraint("sort_order >= 0", name="ck_requirements_sort_order_non_negative"),
        sa.ForeignKeyConstraint(["analysis_id"], ["jd_analyses.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "analysis_id", "capability_key", name="uq_requirements_analysis_capability"
        ),
    )
    op.create_table(
        "requirement_evidence",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("requirement_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("segment_id", sa.String(length=30), nullable=False),
        sa.Column("source_quote", sa.Text(), nullable=False),
        sa.Column("start_offset", sa.Integer(), nullable=False),
        sa.Column("end_offset", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "start_offset >= 0 AND end_offset > start_offset",
            name="ck_requirement_evidence_offsets",
        ),
        sa.ForeignKeyConstraint(["requirement_id"], ["requirements.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "idempotency_records",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("operation", sa.String(length=200), nullable=False),
        sa.Column("idempotency_key", sa.String(length=128), nullable=False),
        sa.Column("request_hash", sa.CHAR(length=64), nullable=False),
        sa.Column("resource_type", sa.String(length=50), nullable=False),
        sa.Column("resource_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("response_status", sa.SmallInteger(), nullable=False),
        sa.Column("response_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "response_status >= 100 AND response_status <= 599",
            name="ck_idempotency_records_response_status",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("operation", "idempotency_key", name="uq_idempotency_operation_key"),
    )

    # Indexes (P1_T1_PLAN §2.4), including partial unique indexes.
    op.create_index(
        "ix_jobs_status_created_id", "jobs", ["status", sa.text("created_at DESC"), "id"]
    )
    op.create_index(
        "ix_runs_revision_status_created", "runs", ["job_revision_id", "status", "created_at"]
    )
    op.create_index(
        "uq_runs_active_per_revision",
        "runs",
        ["job_revision_id"],
        unique=True,
        postgresql_where=sa.text("status IN ('queued', 'running')"),
    )
    op.create_index("ix_runs_retry_of_run_id", "runs", ["retry_of_run_id"])
    op.create_index(
        "uq_jd_analyses_run_id",
        "jd_analyses",
        ["run_id"],
        unique=True,
        postgresql_where=sa.text("run_id IS NOT NULL"),
    )
    op.create_index(
        "uq_jd_analyses_draft_per_revision",
        "jd_analyses",
        ["job_revision_id"],
        unique=True,
        postgresql_where=sa.text("status = 'draft'"),
    )
    op.create_index(
        "uq_jd_analyses_confirmed_per_revision",
        "jd_analyses",
        ["job_revision_id"],
        unique=True,
        postgresql_where=sa.text("status = 'confirmed'"),
    )
    op.create_index("ix_jd_analyses_parent_analysis_id", "jd_analyses", ["parent_analysis_id"])
    op.create_index(
        "ix_requirement_evidence_requirement", "requirement_evidence", ["requirement_id"]
    )


def downgrade() -> None:
    # Reverse order: indexes first, then tables (test database only;
    # never executed against the development database).
    op.drop_index("ix_requirement_evidence_requirement", table_name="requirement_evidence")
    op.drop_index("ix_jd_analyses_parent_analysis_id", table_name="jd_analyses")
    op.drop_index("uq_jd_analyses_confirmed_per_revision", table_name="jd_analyses")
    op.drop_index("uq_jd_analyses_draft_per_revision", table_name="jd_analyses")
    op.drop_index("uq_jd_analyses_run_id", table_name="jd_analyses")
    op.drop_index("ix_runs_retry_of_run_id", table_name="runs")
    op.drop_index("uq_runs_active_per_revision", table_name="runs")
    op.drop_index("ix_runs_revision_status_created", table_name="runs")
    op.drop_index("ix_jobs_status_created_id", table_name="jobs")
    op.drop_table("idempotency_records")
    op.drop_table("requirement_evidence")
    op.drop_table("requirements")
    op.drop_table("jd_analyses")
    op.drop_table("runs")
    op.drop_table("job_revisions")
    op.drop_table("jobs")
