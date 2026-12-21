"""MVP private interview practice ORM entity (one table; Migration 0012)."""

import uuid
from datetime import UTC, datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.base import Base
from app.domain.interview.enums import ANSWER_FIELDS, PRACTICE_STATUSES


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _status_check() -> CheckConstraint:
    joined = ", ".join(f"'{value}'" for value in PRACTICE_STATUSES)
    return CheckConstraint(f"status IN ({joined})", name="ck_interview_practices_status")


def _answer_object_check() -> CheckConstraint:
    parts = ["jsonb_typeof(answer_json) = 'object'"]
    for field in ANSWER_FIELDS:
        parts.append(f"answer_json ? '{field}'")
    return CheckConstraint(" AND ".join(parts), name="ck_interview_practices_answer_object")


class InterviewPractice(Base):
    __tablename__ = "interview_practices"
    __table_args__ = (
        UniqueConstraint(
            "career_pack_id",
            "question_key",
            name="uq_interview_practices_pack_question",
        ),
        CheckConstraint(
            "question_key ~ '^ip-[0-9]{3}$'", name="ck_interview_practices_question_key"
        ),
        CheckConstraint(
            "length(btrim(owner_id)) > 0", name="ck_interview_practices_owner_nonempty"
        ),
        _status_check(),
        _answer_object_check(),
        Index("ix_interview_practices_owner_pack", "owner_id", "career_pack_id", "created_at"),
        Index("ix_interview_practices_pack", "career_pack_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    owner_id: Mapped[str] = mapped_column(String(100), nullable=False)
    career_pack_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("career_packs.id", ondelete="RESTRICT"), nullable=False
    )
    question_key: Mapped[str] = mapped_column(String(10), nullable=False)
    question_title: Mapped[str] = mapped_column(String(300), nullable=False)
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    requirement_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    item_kind: Mapped[str | None] = mapped_column(String(30), nullable=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False)
    answer_json: Mapped[dict[str, object]] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )