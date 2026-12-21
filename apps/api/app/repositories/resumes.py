"""MVP Resume repository primitives (owner-scoped, no delete)."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.career_pack.entities import CareerPack
from app.domain.gap.entities import GapAnalysis
from app.domain.profile.entities import CareerProfile, CareerProfileRevision
from app.domain.resume.entities import Resume


def _populate(stmt: Any) -> Any:
    return stmt.execution_options(populate_existing=True)


def _owner_scope(stmt: Any, owner_id: str) -> Any:
    return (
        stmt.join(CareerPack, CareerPack.id == Resume.career_pack_id)
        .join(GapAnalysis, GapAnalysis.id == CareerPack.gap_analysis_id)
        .join(
            CareerProfileRevision,
            CareerProfileRevision.id == GapAnalysis.career_profile_revision_id,
        )
        .join(CareerProfile, CareerProfile.id == CareerProfileRevision.profile_id)
        .where(CareerProfile.owner_id == owner_id)
    )


def get_resume_for_owner(
    session: Session, *, owner_id: str, resume_id: uuid.UUID, for_update: bool = False
) -> Resume | None:
    stmt = _owner_scope(select(Resume), owner_id).where(Resume.id == resume_id)
    if for_update:
        stmt = stmt.with_for_update(of=Resume)
    return session.scalars(_populate(stmt)).one_or_none()


def lock_resumes_for_pack(session: Session, career_pack_id: uuid.UUID) -> list[Resume]:
    stmt = (
        select(Resume)
        .where(Resume.career_pack_id == career_pack_id)
        .order_by(Resume.version.asc(), Resume.id.asc())
        .with_for_update()
    )
    return list(session.scalars(_populate(stmt)))


def list_resumes(
    session: Session,
    *,
    owner_id: str,
    career_pack_id: uuid.UUID | None,
    status: str | None,
    limit: int,
    offset: int,
) -> list[Resume]:
    stmt = _owner_scope(select(Resume), owner_id)
    if career_pack_id is not None:
        stmt = stmt.where(Resume.career_pack_id == career_pack_id)
    if status is not None:
        stmt = stmt.where(Resume.status == status)
    stmt = stmt.order_by(Resume.created_at.desc(), Resume.id.desc())
    stmt = stmt.limit(limit).offset(offset)
    return list(session.scalars(_populate(stmt)))


def insert_resume(session: Session, resume: Resume) -> None:
    session.add(resume)
    session.flush()
