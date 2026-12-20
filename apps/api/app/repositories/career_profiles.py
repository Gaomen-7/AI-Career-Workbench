"""M1 Career Profile repository primitives (owner-scoped; no delete primitive)."""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.domain.p2.entities import EngineeringEvidence, ProjectContribution
from app.domain.profile.entities import (
    CareerGoal,
    CareerProfile,
    CareerProfileRevision,
    CareerSkillEvidence,
    EducationRecord,
    ProfileSkill,
    SkillAssessment,
    SkillCatalog,
    WorkExperienceRecord,
)


def _now() -> datetime:
    return datetime.now(UTC)


def create_profile(session: Session, *, owner_id: str, title: str) -> CareerProfile:
    now = _now()
    profile = CareerProfile(
        owner_id=owner_id, title=title, status="active", created_at=now, updated_at=now
    )
    session.add(profile)
    session.flush()
    return profile


def list_profiles(
    session: Session, *, owner_id: str, status: str | None, limit: int, offset: int
) -> list[CareerProfile]:
    stmt = select(CareerProfile).where(CareerProfile.owner_id == owner_id)
    if status is not None:
        stmt = stmt.where(CareerProfile.status == status)
    stmt = stmt.order_by(CareerProfile.created_at.desc(), CareerProfile.id.desc())
    stmt = stmt.limit(limit).offset(offset)
    return list(session.scalars(stmt))


def get_profile(
    session: Session, *, owner_id: str, profile_id: uuid.UUID, for_update: bool = False
) -> CareerProfile | None:
    stmt = select(CareerProfile).where(
        CareerProfile.id == profile_id, CareerProfile.owner_id == owner_id
    )
    if for_update:
        stmt = stmt.with_for_update().execution_options(populate_existing=True)
    return session.scalars(stmt).one_or_none()


def get_revision(
    session: Session, *, owner_id: str, revision_id: uuid.UUID, for_update: bool = False
) -> CareerProfileRevision | None:
    stmt = (
        select(CareerProfileRevision)
        .join(CareerProfile, CareerProfile.id == CareerProfileRevision.profile_id)
        .where(
            CareerProfileRevision.id == revision_id,
            CareerProfile.owner_id == owner_id,
        )
    )
    if for_update:
        stmt = stmt.with_for_update(of=CareerProfileRevision).execution_options(
            populate_existing=True
        )
    return session.scalars(stmt).one_or_none()


def lock_revision(session: Session, revision_id: uuid.UUID) -> CareerProfileRevision | None:
    stmt = (
        select(CareerProfileRevision)
        .where(CareerProfileRevision.id == revision_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    return session.scalars(stmt).one_or_none()


def list_revisions(
    session: Session,
    *,
    owner_id: str,
    profile_id: uuid.UUID,
    status: str | None,
) -> list[CareerProfileRevision]:
    stmt = (
        select(CareerProfileRevision)
        .join(CareerProfile, CareerProfile.id == CareerProfileRevision.profile_id)
        .where(
            CareerProfileRevision.profile_id == profile_id,
            CareerProfile.owner_id == owner_id,
        )
    )
    if status is not None:
        stmt = stmt.where(CareerProfileRevision.status == status)
    stmt = stmt.order_by(CareerProfileRevision.version.desc())
    return list(session.scalars(stmt))


def latest_version(session: Session, profile_id: uuid.UUID) -> int:
    value = session.execute(
        select(func.max(CareerProfileRevision.version)).where(
            CareerProfileRevision.profile_id == profile_id
        )
    ).scalar_one()
    return int(value or 0)


def draft_revision(session: Session, profile_id: uuid.UUID) -> CareerProfileRevision | None:
    stmt = (
        select(CareerProfileRevision)
        .where(
            CareerProfileRevision.profile_id == profile_id,
            CareerProfileRevision.status == "draft",
        )
        .execution_options(populate_existing=True)
    )
    return session.scalars(stmt).one_or_none()


def confirmed_revision(session: Session, profile_id: uuid.UUID) -> CareerProfileRevision | None:
    stmt = (
        select(CareerProfileRevision)
        .where(
            CareerProfileRevision.profile_id == profile_id,
            CareerProfileRevision.status == "confirmed",
        )
        .execution_options(populate_existing=True)
    )
    return session.scalars(stmt).one_or_none()


def lock_skill_catalog_rows(
    session: Session, skill_ids: Sequence[uuid.UUID]
) -> dict[uuid.UUID, str]:
    if not skill_ids:
        return {}
    stmt = (
        select(SkillCatalog.id, SkillCatalog.status)
        .where(SkillCatalog.id.in_(list(skill_ids)))
        .order_by(SkillCatalog.id.asc())
        .with_for_update(read=True)
    )
    return {row[0]: row[1] for row in session.execute(stmt).all()}


def engineering_evidence_facts(
    session: Session, ids: Sequence[uuid.UUID]
) -> dict[uuid.UUID, tuple[str, str]]:
    if not ids:
        return {}
    stmt = select(
        EngineeringEvidence.id,
        EngineeringEvidence.source_type,
        EngineeringEvidence.verification_status,
    ).where(EngineeringEvidence.id.in_(list(ids)))
    return {row[0]: (row[1], row[2]) for row in session.execute(stmt).all()}


def contribution_ids_exist(session: Session, ids: Sequence[uuid.UUID]) -> set[uuid.UUID]:
    if not ids:
        return set()
    stmt = select(ProjectContribution.id).where(ProjectContribution.id.in_(list(ids)))
    return {row[0] for row in session.execute(stmt).all()}


def profile_revision_exists(session: Session, revision_id: uuid.UUID) -> bool:
    return (
        session.execute(
            select(CareerProfileRevision.id).where(CareerProfileRevision.id == revision_id)
        ).first()
        is not None
    )


def insert_revision_bundle(
    session: Session,
    *,
    revision: CareerProfileRevision,
    education_rows: list[EducationRecord],
    work_rows: list[WorkExperienceRecord],
    goal_rows: list[CareerGoal],
    skill_rows: list[ProfileSkill],
    assessment_rows: list[SkillAssessment],
    evidence_rows: list[CareerSkillEvidence],
) -> None:
    session.add(revision)
    session.flush()
    session.add_all(education_rows)
    session.add_all(work_rows)
    session.add_all(goal_rows)
    session.add_all(skill_rows)
    session.flush()
    session.add_all(assessment_rows)
    session.add_all(evidence_rows)
    session.flush()


def revision_children(session: Session, revision_id: uuid.UUID) -> dict[str, list[Any]]:
    education = list(
        session.scalars(
            select(EducationRecord)
            .where(EducationRecord.revision_id == revision_id)
            .order_by(EducationRecord.sort_order.asc(), EducationRecord.id.asc())
        )
    )
    work = list(
        session.scalars(
            select(WorkExperienceRecord)
            .where(WorkExperienceRecord.revision_id == revision_id)
            .order_by(WorkExperienceRecord.sort_order.asc(), WorkExperienceRecord.id.asc())
        )
    )
    goals = list(
        session.scalars(
            select(CareerGoal)
            .where(CareerGoal.revision_id == revision_id)
            .order_by(CareerGoal.sort_order.asc(), CareerGoal.id.asc())
        )
    )
    skills = list(
        session.scalars(
            select(ProfileSkill)
            .where(ProfileSkill.revision_id == revision_id)
            .order_by(ProfileSkill.skill_id.asc())
        )
    )
    assessments = list(
        session.scalars(
            select(SkillAssessment)
            .where(SkillAssessment.revision_id == revision_id)
            .order_by(
                SkillAssessment.profile_skill_id.asc(),
                SkillAssessment.assessment_origin.asc(),
                SkillAssessment.id.asc(),
            )
        )
    )
    evidence = list(
        session.scalars(
            select(CareerSkillEvidence)
            .where(CareerSkillEvidence.revision_id == revision_id)
            .order_by(
                CareerSkillEvidence.profile_skill_id.asc(),
                CareerSkillEvidence.evidence_kind.asc(),
                CareerSkillEvidence.id.asc(),
            )
        )
    )
    return {
        "education_records": education,
        "work_experience_records": work,
        "career_goals": goals,
        "profile_skills": skills,
        "skill_assessments": assessments,
        "career_skill_evidence": evidence,
    }
