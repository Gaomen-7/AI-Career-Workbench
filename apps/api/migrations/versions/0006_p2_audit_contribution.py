"""p2_audit_contribution: P2-T5 project_audits, audit_evidence_links,
project_contributions (Migration 0006)

Contract: docs/DATABASE_SCHEMA_P2_T3_T5_PROPOSAL_R2.2.md §4/§5 (R2.2 revised
audit_evidence_links unique key + claim_key NOT NULL/format CHECK).
Target: workbench_test ONLY.

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-16
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "project_audits",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("project_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("parent_audit_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("provider_name", sa.String(length=50), nullable=False),
        sa.Column("provider_version", sa.String(length=50), nullable=False),
        sa.Column("template_version", sa.String(length=50), nullable=False),
        sa.Column(
            "input_manifest_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column("input_fingerprint", sa.String(length=64), nullable=False),
        sa.Column("output_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "status IN ('draft', 'generating', 'review_required', 'confirmed', "
            "'failed', 'superseded')",
            name="ck_project_audits_status",
        ),
        sa.CheckConstraint("version_number > 0", name="ck_project_audits_version_number"),
        sa.CheckConstraint(
            "provider_name = 'fixture'", name="ck_project_audits_provider_name"
        ),
        sa.CheckConstraint(
            "input_fingerprint ~ '^[0-9a-f]{64}$'",
            name="ck_project_audits_input_fingerprint",
        ),
        sa.CheckConstraint(
            "jsonb_typeof(input_manifest_json) = 'object'",
            name="ck_project_audits_input_manifest_object",
        ),
        sa.CheckConstraint(
            "output_json IS NULL OR jsonb_typeof(output_json) = 'object'",
            name="ck_project_audits_output_object",
        ),
        sa.CheckConstraint(
            "status NOT IN ('review_required','confirmed','superseded') "
            "OR output_json IS NOT NULL",
            name="ck_project_audits_status_output_required",
        ),
        sa.CheckConstraint(
            "status <> 'confirmed' OR confirmed_at IS NOT NULL",
            name="ck_project_audits_confirmed_at_required",
        ),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["parent_audit_id"], ["project_audits.id"], ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "project_id", "version_number", name="uq_project_audits_project_version"
        ),
    )
    op.create_index(
        "ix_project_audits_project_created",
        "project_audits",
        ["project_id", sa.text("created_at DESC"), "id"],
    )
    op.create_index("ix_project_audits_parent", "project_audits", ["parent_audit_id"])

    op.create_table(
        "audit_evidence_links",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("audit_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("evidence_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("link_role", sa.String(length=30), nullable=False),
        sa.Column("claim_key", sa.String(length=200), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "link_role IN ('supports', 'contradicts', 'context')",
            name="ck_audit_evidence_links_link_role",
        ),
        sa.CheckConstraint(
            "claim_key ~ '^[A-Za-z_][A-Za-z0-9_]*\\[[0-9]+\\]$' "
            "AND length(claim_key) <= 200",
            name="ck_audit_evidence_links_claim_key_format",
        ),
        sa.ForeignKeyConstraint(
            ["audit_id"], ["project_audits.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["evidence_id"], ["engineering_evidence.id"], ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "audit_id",
            "claim_key",
            "evidence_id",
            name="uq_audit_evidence_links_audit_claim_evidence",
        ),
    )
    op.create_index(
        "ix_audit_evidence_links_evidence", "audit_evidence_links", ["evidence_id"]
    )

    op.create_table(
        "project_contributions",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("project_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("parent_contribution_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("responsibility_area", sa.String(length=200), nullable=False),
        sa.Column(
            "claimed_tasks", postgresql.JSONB(astext_type=sa.Text()), nullable=False
        ),
        sa.Column(
            "claimed_design_decisions",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column(
            "claimed_implementation",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column(
            "claimed_testing", postgresql.JSONB(astext_type=sa.Text()), nullable=False
        ),
        sa.Column(
            "claimed_reviews", postgresql.JSONB(astext_type=sa.Text()), nullable=False
        ),
        sa.Column("ai_assistance_level", sa.String(length=20), nullable=False),
        sa.Column("self_assessed_proficiency", sa.String(length=20), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column(
            "related_evidence_ids",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "version_number > 0", name="ck_project_contributions_version_number"
        ),
        sa.CheckConstraint(
            "ai_assistance_level IN ('none', 'limited', 'substantial', 'dominant')",
            name="ck_project_contributions_ai_assistance_level",
        ),
        sa.CheckConstraint(
            "self_assessed_proficiency IS NULL OR self_assessed_proficiency IN "
            "('novice','advanced_beginner','competent','proficient','expert')",
            name="ck_project_contributions_self_assessed_proficiency",
        ),
        sa.CheckConstraint(
            "jsonb_typeof(related_evidence_ids) = 'array'",
            name="ck_project_contributions_related_array",
        ),
        sa.CheckConstraint(
            "jsonb_typeof(claimed_tasks) = 'array'",
            name="ck_project_contributions_claimed_tasks_array",
        ),
        sa.CheckConstraint(
            "jsonb_typeof(claimed_design_decisions) = 'array'",
            name="ck_project_contributions_claimed_design_decisions_array",
        ),
        sa.CheckConstraint(
            "jsonb_typeof(claimed_implementation) = 'array'",
            name="ck_project_contributions_claimed_implementation_array",
        ),
        sa.CheckConstraint(
            "jsonb_typeof(claimed_testing) = 'array'",
            name="ck_project_contributions_claimed_testing_array",
        ),
        sa.CheckConstraint(
            "jsonb_typeof(claimed_reviews) = 'array'",
            name="ck_project_contributions_claimed_reviews_array",
        ),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["parent_contribution_id"],
            ["project_contributions.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "project_id",
            "version_number",
            name="uq_project_contributions_project_version",
        ),
    )
    op.create_index(
        "ix_project_contributions_project_created",
        "project_contributions",
        ["project_id", sa.text("created_at DESC"), "id"],
    )
    op.create_index(
        "ix_project_contributions_parent", "project_contributions", ["parent_contribution_id"]
    )


def downgrade() -> None:
    op.drop_index(
        "ix_project_contributions_parent", table_name="project_contributions"
    )
    op.drop_index(
        "ix_project_contributions_project_created", table_name="project_contributions"
    )
    op.drop_table("project_contributions")
    op.drop_index("ix_audit_evidence_links_evidence", table_name="audit_evidence_links")
    op.drop_table("audit_evidence_links")
    op.drop_index("ix_project_audits_parent", table_name="project_audits")
    op.drop_index("ix_project_audits_project_created", table_name="project_audits")
    op.drop_table("project_audits")
