"""MVP private interview practice repository primitives (owner-scoped, no delete)."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.career_pack.entities import CareerPack
from app.domain.interview.entities import InterviewPractice


def _populate(stmt: Any) -> Any:
    return stmt.execution_options(populate_existing=True)


def get_practice_for_owner(
    session: Session,
    *,
    owner_id: str,
    practice_id: uuid.UUID,
    for_update: bool = False,
) -> InterviewPractice | None:
    stmt = select(InterviewPractice).where(
        InterviewPractice.id == practice_id,
        InterviewPractice.owner_id == owner_id,
    )
    if for_update:
        stmt = stmt.with_for_update(of=InterviewPractice)
    return session.scalars(_populate(stmt)).one_or_none()


def get_practice_for_pack_question(
    session: Session, *, career_pack_id: uuid.UUID, question_key: str
) -> InterviewPractice | None:
    stmt = select(InterviewPractice).where(
        InterviewPractice.career_pack_id == career_pack_id,
        InterviewPractice.question_key == question_key,
    )
    return session.scalars(_populate(stmt)).one_or_none()


def list_practices(
    session: Session,
    *,
    owner_id: str,
    career_pack_id: uuid.UUID | None,
    status: str | None,
    limit: int,
    offset: int,
) -> list[InterviewPractice]:
    stmt = select(InterviewPractice).where(InterviewPractice.owner_id == owner_id)
    if career_pack_id is not None:
        stmt = stmt.where(InterviewPractice.career_pack_id == career_pack_id)
    if status is not None:
        stmt = stmt.where(InterviewPractice.status == status)
    stmt = stmt.order_by(InterviewPractice.created_at.desc(), InterviewPractice.id.desc())
    stmt = stmt.limit(limit).offset(offset)
    return list(session.scalars(_populate(stmt)))


def owner_pack(
    session: Session, *, owner_id: str, career_pack_id: uuid.UUID, for_update: bool = False
) -> CareerPack | None:
    """Load a pack only when it belongs to the owner's workspace."""
    from app.repositories import career_packs as pack_repo

    return pack_repo.get_pack_for_owner(
        session, owner_id=owner_id, pack_id=career_pack_id, for_update=for_update
    )


def insert_practice(session: Session, practice: InterviewPractice) -> None:
    session.add(practice)
    session.flush()
