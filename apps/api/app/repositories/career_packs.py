"""MVP Career Pack repository primitives (owner-scoped, no delete)."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.career_pack.entities import CareerPack
from app.domain.gap.entities import GapAnalysis
from app.domain.profile.entities import CareerProfile, CareerProfileRevision


def _populate(stmt: Any) -> Any:
    return stmt.execution_options(populate_existing=True)


def _owner_scope(stmt: Any, owner_id: str) -> Any:
    return (
        stmt.join(GapAnalysis, GapAnalysis.id == CareerPack.gap_analysis_id)
        .join(
            CareerProfileRevision,
            CareerProfileRevision.id == GapAnalysis.career_profile_revision_id,
        )
        .join(CareerProfile, CareerProfile.id == CareerProfileRevision.profile_id)
        .where(CareerProfile.owner_id == owner_id)
    )


def get_pack_for_owner(
    session: Session, *, owner_id: str, pack_id: uuid.UUID, for_update: bool = False
) -> CareerPack | None:
    stmt = _owner_scope(select(CareerPack), owner_id).where(CareerPack.id == pack_id)
    if for_update:
        stmt = stmt.with_for_update(of=CareerPack)
    return session.scalars(_populate(stmt)).one_or_none()


def lock_packs_for_gap(session: Session, gap_analysis_id: uuid.UUID) -> list[CareerPack]:
    stmt = (
        select(CareerPack)
        .where(CareerPack.gap_analysis_id == gap_analysis_id)
        .order_by(CareerPack.version.asc(), CareerPack.id.asc())
        .with_for_update()
    )
    return list(session.scalars(_populate(stmt)))


def list_packs(
    session: Session,
    *,
    owner_id: str,
    gap_analysis_id: uuid.UUID | None,
    status: str | None,
    limit: int,
    offset: int,
) -> list[CareerPack]:
    stmt = _owner_scope(select(CareerPack), owner_id)
    if gap_analysis_id is not None:
        stmt = stmt.where(CareerPack.gap_analysis_id == gap_analysis_id)
    if status is not None:
        stmt = stmt.where(CareerPack.status == status)
    stmt = stmt.order_by(CareerPack.created_at.desc(), CareerPack.id.desc())
    stmt = stmt.limit(limit).offset(offset)
    return list(session.scalars(_populate(stmt)))


def insert_pack(session: Session, pack: CareerPack) -> None:
    session.add(pack)
    session.flush()
