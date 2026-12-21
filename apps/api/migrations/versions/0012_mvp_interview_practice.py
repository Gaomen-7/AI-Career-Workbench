"""mvp_interview_practice: private interview practice persistence (Migration 0012)

Contract: P3_MVP_APPLICATION_READY_EXECUTION_TASKBOOK_v1.0 (AR-05).
Adds one new table `interview_practices` (no changes to existing tables).
Revision ID: 0012
Revises: 0011
Create Date: 2026-12-21
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0012"
down_revision: str | None = "0011"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "interview_practices",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("owner_id", sa.String(length=100), nullable=False),
        sa.Column("career_pack_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("question_key", sa.String(length=10), nullable=False),
        sa.Column("question_title", sa.String(length=300), nullable=False),
        sa.Column("question_text", sa.Text(), nullable=False),
        sa.Column("requirement_name", sa.String(length=200), nullable=True),
        sa.Column("item_kind", sa.String(length=30), nullable=True),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("answer_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "question_key ~ '^ip-[0-9]{3}$'", name="ck_interview_practices_question_key"
        ),
        sa.CheckConstraint(
            "length(btrim(owner_id)) > 0", name="ck_interview_practices_owner_nonempty"
        ),
        sa.CheckConstraint(
            "status IN ('practiced', 'needs_improvement')",
            name="ck_interview_practices_status",
        ),
        sa.CheckConstraint(
            "jsonb_typeof(answer_json) = 'object' AND "
            "answer_json ? 'situation' AND answer_json ? 'task' AND "
            "answer_json ? 'action' AND answer_json ? 'result' AND "
            "answer_json ? 'free_text' AND answer_json ? 'notes'",
            name="ck_interview_practices_answer_object",
        ),
        sa.ForeignKeyConstraint(["career_pack_id"], ["career_packs.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "career_pack_id", "question_key", name="uq_interview_practices_pack_question"
        ),
    )
    op.create_index(
        "ix_interview_practices_owner_pack",
        "interview_practices",
        ["owner_id", "career_pack_id", "created_at"],
    )
    op.create_index("ix_interview_practices_pack", "interview_practices", ["career_pack_id"])


def downgrade() -> None:
    op.drop_index("ix_interview_practices_pack", table_name="interview_practices")
    op.drop_index("ix_interview_practices_owner_pack", table_name="interview_practices")
    op.drop_table("interview_practices")