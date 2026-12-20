"""M2 skill mapping repository primitives (P1 analysis read + M2 tables)."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.jd.entities import JdAnalysis, JobRevision, Requirement
from app.domain.profile.entities import SkillCatalog
from app.domain.skills.entities import (
    JdRequirementSkillMapping,
    JdSkillMappingSet,
)


def get_analysis(session: Session, analysis_id: uuid.UUID) -> JdAnalysis | None:
    return session.scalars(
        select(JdAnalysis)
        .where(JdAnalysis.id == analysis_id)
        .execution_options(populate_existing=True)
    ).one_or_none()


def lock_analysis(session: Session, analysis_id: uuid.UUID) -> JdAnalysis | None:
    return session.scalars(
        select(JdAnalysis)
        .where(JdAnalysis.id == analysis_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    ).one_or_none()


def get_job_revision(session: Session, revision_id: uuid.UUID) -> JobRevision | None:
    return session.scalars(select(JobRevision).where(JobRevision.id == revision_id)).one_or_none()


def requirements_for_analysis(session: Session, analysis_id: uuid.UUID) -> list[Requirement]:
    return list(
        session.scalars(
            select(Requirement)
            .where(Requirement.analysis_id == analysis_id)
            .order_by(
                Requirement.sort_order.asc(),
                Requirement.capability_key.asc(),
                Requirement.id.asc(),
            )
            .execution_options(populate_existing=True)
        )
    )


def lock_mapping_sets_for_analysis(
    session: Session, analysis_id: uuid.UUID
) -> list[JdSkillMappingSet]:
    return list(
        session.scalars(
            select(JdSkillMappingSet)
            .where(JdSkillMappingSet.analysis_id == analysis_id)
            .order_by(JdSkillMappingSet.version.asc())
            .with_for_update()
            .execution_options(populate_existing=True)
        )
    )


def sets_for_analysis(session: Session, analysis_id: uuid.UUID) -> list[JdSkillMappingSet]:
    return list(
        session.scalars(
            select(JdSkillMappingSet)
            .where(JdSkillMappingSet.analysis_id == analysis_id)
            .order_by(JdSkillMappingSet.version.asc())
            .execution_options(populate_existing=True)
        )
    )


def get_set(session: Session, set_id: uuid.UUID) -> JdSkillMappingSet | None:
    return session.scalars(
        select(JdSkillMappingSet)
        .where(JdSkillMappingSet.id == set_id)
        .execution_options(populate_existing=True)
    ).one_or_none()


def get_set_for_update(session: Session, set_id: uuid.UUID) -> JdSkillMappingSet | None:
    return session.scalars(
        select(JdSkillMappingSet)
        .where(JdSkillMappingSet.id == set_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    ).one_or_none()


def lock_rows_for_analysis(
    session: Session, analysis_id: uuid.UUID
) -> list[JdRequirementSkillMapping]:
    return list(
        session.scalars(
            select(JdRequirementSkillMapping)
            .join(
                JdSkillMappingSet,
                JdSkillMappingSet.id == JdRequirementSkillMapping.mapping_set_id,
            )
            .where(JdSkillMappingSet.analysis_id == analysis_id)
            .order_by(
                JdRequirementSkillMapping.requirement_id.asc(),
                JdRequirementSkillMapping.skill_id.asc().nulls_first(),
                JdRequirementSkillMapping.id.asc(),
            )
            .with_for_update(of=JdRequirementSkillMapping)
            .execution_options(populate_existing=True)
        )
    )


def lock_rows_for_set(session: Session, set_id: uuid.UUID) -> list[JdRequirementSkillMapping]:
    return list(
        session.scalars(
            select(JdRequirementSkillMapping)
            .where(JdRequirementSkillMapping.mapping_set_id == set_id)
            .order_by(
                JdRequirementSkillMapping.requirement_id.asc(),
                JdRequirementSkillMapping.skill_id.asc().nulls_first(),
                JdRequirementSkillMapping.id.asc(),
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        )
    )


def rows_for_set(session: Session, set_id: uuid.UUID) -> list[JdRequirementSkillMapping]:
    return list(
        session.scalars(
            select(JdRequirementSkillMapping)
            .join(Requirement, Requirement.id == JdRequirementSkillMapping.requirement_id)
            .where(JdRequirementSkillMapping.mapping_set_id == set_id)
            .order_by(
                Requirement.sort_order.asc(),
                Requirement.capability_key.asc(),
                Requirement.id.asc(),
                JdRequirementSkillMapping.skill_id.asc().nulls_first(),
                JdRequirementSkillMapping.id.asc(),
            )
            .execution_options(populate_existing=True)
        )
    )


def get_row(session: Session, row_id: uuid.UUID) -> JdRequirementSkillMapping | None:
    return session.scalars(
        select(JdRequirementSkillMapping)
        .where(JdRequirementSkillMapping.id == row_id)
        .execution_options(populate_existing=True)
    ).one_or_none()


def insert_set(session: Session, mapping_set: JdSkillMappingSet) -> None:
    session.add(mapping_set)
    session.flush()


def insert_rows(session: Session, rows: list[JdRequirementSkillMapping]) -> None:
    if rows:
        session.add_all(rows)
    session.flush()


def active_skills_ordered(session: Session) -> list[SkillCatalog]:
    return list(
        session.scalars(
            select(SkillCatalog)
            .where(SkillCatalog.status == "active")
            .order_by(SkillCatalog.skill_key.asc(), SkillCatalog.id.asc())
            .execution_options(populate_existing=True)
        )
    )
