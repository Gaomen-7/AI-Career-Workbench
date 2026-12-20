"""M2 skill catalog repository primitives (workspace shared; no delete)."""

from __future__ import annotations

import uuid

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.domain.profile.entities import SkillCatalog

ADVISORY_LOCK_SQL = text("SELECT pg_advisory_xact_lock(hashtext('skill_catalog_governance'))")


def acquire_catalog_advisory_lock(session: Session) -> None:
    session.execute(ADVISORY_LOCK_SQL)


def list_all_skills(session: Session) -> list[SkillCatalog]:
    return list(
        session.scalars(
            select(SkillCatalog).order_by(SkillCatalog.skill_key.asc(), SkillCatalog.id.asc())
        )
    )


def list_skills_filtered(
    session: Session,
    *,
    status: str | None,
    category: str | None,
    origin: str | None,
) -> list[SkillCatalog]:
    stmt = select(SkillCatalog)
    if status is not None:
        stmt = stmt.where(SkillCatalog.status == status)
    if category is not None:
        stmt = stmt.where(SkillCatalog.category == category)
    if origin is not None:
        stmt = stmt.where(SkillCatalog.origin == origin)
    stmt = stmt.order_by(SkillCatalog.skill_key.asc(), SkillCatalog.id.asc())
    return list(session.scalars(stmt))


def get_skill(session: Session, *, skill_id: uuid.UUID) -> SkillCatalog | None:
    return session.scalars(
        select(SkillCatalog)
        .where(SkillCatalog.id == skill_id)
        .execution_options(populate_existing=True)
    ).one_or_none()


def get_skill_for_update(session: Session, *, skill_id: uuid.UUID) -> SkillCatalog | None:
    return session.scalars(
        select(SkillCatalog)
        .where(SkillCatalog.id == skill_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    ).one_or_none()


def skills_by_ids(session: Session, ids: list[uuid.UUID]) -> dict[uuid.UUID, SkillCatalog]:
    if not ids:
        return {}
    rows = session.scalars(
        select(SkillCatalog)
        .where(SkillCatalog.id.in_(ids))
        .order_by(SkillCatalog.id.asc())
        .execution_options(populate_existing=True)
    )
    return {row.id: row for row in rows}


def insert_skill(session: Session, skill: SkillCatalog) -> None:
    session.add(skill)
    session.flush()
