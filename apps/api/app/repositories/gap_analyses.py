"""M3 gap analysis repository primitives (no delete, no content update)."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.gap.entities import (
    GapAnalysis,
    GapAnalysisItem,
    GapRecommendation,
)
from app.domain.jd.entities import (
    JdAnalysis,
    Requirement,
    RequirementEvidence,
)
from app.domain.p2.entities import EngineeringEvidence, ProjectContribution
from app.domain.profile.entities import (
    CareerProfile,
    CareerProfileRevision,
    CareerSkillEvidence,
)


def _populate(stmt: Any) -> Any:
    return stmt.execution_options(populate_existing=True)


def get_revision_for_owner(
    session: Session, *, owner_id: str, revision_id: uuid.UUID
) -> CareerProfileRevision | None:
    stmt = (
        select(CareerProfileRevision)
        .join(CareerProfile, CareerProfile.id == CareerProfileRevision.profile_id)
        .where(
            CareerProfileRevision.id == revision_id,
            CareerProfile.owner_id == owner_id,
        )
    )
    return session.scalars(_populate(stmt)).one_or_none()


def get_gap_analysis_for_owner(
    session: Session, *, owner_id: str, gap_analysis_id: uuid.UUID
) -> GapAnalysis | None:
    stmt = (
        select(GapAnalysis)
        .join(
            CareerProfileRevision,
            CareerProfileRevision.id == GapAnalysis.career_profile_revision_id,
        )
        .join(CareerProfile, CareerProfile.id == CareerProfileRevision.profile_id)
        .where(
            GapAnalysis.id == gap_analysis_id,
            CareerProfile.owner_id == owner_id,
        )
    )
    return session.scalars(_populate(stmt)).one_or_none()


def lock_profile_for_share(
    session: Session, *, owner_id: str, profile_id: uuid.UUID
) -> CareerProfile | None:
    stmt = (
        select(CareerProfile)
        .where(CareerProfile.id == profile_id, CareerProfile.owner_id == owner_id)
        .with_for_update(read=True)
    )
    return session.scalars(_populate(stmt)).one_or_none()


def lock_revision_for_share(
    session: Session, revision_id: uuid.UUID
) -> CareerProfileRevision | None:
    stmt = (
        select(CareerProfileRevision)
        .where(CareerProfileRevision.id == revision_id)
        .with_for_update(read=True)
    )
    return session.scalars(_populate(stmt)).one_or_none()


def lock_analysis_for_share(session: Session, analysis_id: uuid.UUID) -> JdAnalysis | None:
    stmt = select(JdAnalysis).where(JdAnalysis.id == analysis_id).with_for_update(read=True)
    return session.scalars(_populate(stmt)).one_or_none()


def lock_mapping_sets_for_share(session: Session, analysis_id: uuid.UUID) -> list[Any]:
    from app.domain.skills.entities import JdSkillMappingSet

    stmt = (
        select(JdSkillMappingSet)
        .where(JdSkillMappingSet.analysis_id == analysis_id)
        .order_by(JdSkillMappingSet.version.asc())
        .with_for_update(read=True)
    )
    return list(session.scalars(_populate(stmt)))


def lock_gap_analyses_scope(
    session: Session,
    *,
    career_profile_revision_id: uuid.UUID,
    jd_analysis_id: uuid.UUID,
) -> list[GapAnalysis]:
    stmt = (
        select(GapAnalysis)
        .where(
            GapAnalysis.career_profile_revision_id == career_profile_revision_id,
            GapAnalysis.jd_analysis_id == jd_analysis_id,
        )
        .order_by(GapAnalysis.version.asc())
        .with_for_update()
    )
    return list(session.scalars(_populate(stmt)))


def requirement_evidence_for_analysis(
    session: Session, analysis_id: uuid.UUID
) -> list[RequirementEvidence]:
    stmt = (
        select(RequirementEvidence)
        .join(Requirement, Requirement.id == RequirementEvidence.requirement_id)
        .where(Requirement.analysis_id == analysis_id)
        .order_by(
            RequirementEvidence.requirement_id.asc(),
            RequirementEvidence.segment_id.asc(),
            RequirementEvidence.start_offset.asc(),
            RequirementEvidence.end_offset.asc(),
            RequirementEvidence.id.asc(),
        )
    )
    return list(session.scalars(_populate(stmt)))


def insert_gap_analysis(session: Session, analysis: GapAnalysis) -> None:
    session.add(analysis)
    session.flush()


def insert_items(session: Session, items: list[GapAnalysisItem]) -> None:
    if items:
        session.add_all(items)
    session.flush()


def insert_recommendations(session: Session, recommendations: list[GapRecommendation]) -> None:
    if recommendations:
        session.add_all(recommendations)
    session.flush()


def items_for_analysis(session: Session, analysis_id: uuid.UUID) -> list[GapAnalysisItem]:
    stmt = (
        select(GapAnalysisItem)
        .join(Requirement, Requirement.id == GapAnalysisItem.requirement_id)
        .where(GapAnalysisItem.analysis_id == analysis_id)
        .order_by(
            Requirement.sort_order.asc(),
            Requirement.capability_key.asc(),
            Requirement.id.asc(),
            GapAnalysisItem.target_skill_id.asc().nulls_first(),
            GapAnalysisItem.id.asc(),
        )
    )
    return list(session.scalars(_populate(stmt)))


def recommendations_for_analysis(
    session: Session, analysis_id: uuid.UUID
) -> list[GapRecommendation]:
    stmt = (
        select(GapRecommendation)
        .join(GapAnalysisItem, GapAnalysisItem.id == GapRecommendation.item_id)
        .join(Requirement, Requirement.id == GapAnalysisItem.requirement_id)
        .where(GapRecommendation.analysis_id == analysis_id)
        .order_by(
            Requirement.sort_order.asc(),
            Requirement.capability_key.asc(),
            Requirement.id.asc(),
            GapAnalysisItem.target_skill_id.asc().nulls_first(),
            GapAnalysisItem.id.asc(),
            GapRecommendation.id.asc(),
        )
    )
    return list(session.scalars(_populate(stmt)))


def list_gap_analyses(
    session: Session,
    *,
    owner_id: str,
    career_profile_revision_id: uuid.UUID | None,
    jd_analysis_id: uuid.UUID | None,
    status: str | None,
    limit: int,
    offset: int,
) -> list[GapAnalysis]:
    stmt = (
        select(GapAnalysis)
        .join(
            CareerProfileRevision,
            CareerProfileRevision.id == GapAnalysis.career_profile_revision_id,
        )
        .join(CareerProfile, CareerProfile.id == CareerProfileRevision.profile_id)
        .where(CareerProfile.owner_id == owner_id)
    )
    if career_profile_revision_id is not None:
        stmt = stmt.where(GapAnalysis.career_profile_revision_id == career_profile_revision_id)
    if jd_analysis_id is not None:
        stmt = stmt.where(GapAnalysis.jd_analysis_id == jd_analysis_id)
    if status is not None:
        stmt = stmt.where(GapAnalysis.status == status)
    stmt = stmt.order_by(GapAnalysis.created_at.desc(), GapAnalysis.id.desc())
    stmt = stmt.limit(limit).offset(offset)
    return list(session.scalars(_populate(stmt)))


def p2_reference_rows_for_revision(session: Session, revision_id: uuid.UUID) -> list[Any]:
    """Single-statement consistent read (D05 R1.1/G03) of P2 objects for a revision."""
    stmt = (
        select(
            CareerSkillEvidence.id,
            CareerSkillEvidence.profile_skill_id,
            CareerSkillEvidence.evidence_kind,
            CareerSkillEvidence.engineering_evidence_id,
            CareerSkillEvidence.project_contribution_id,
            CareerSkillEvidence.support_role,
            EngineeringEvidence.id.label("ee_id"),
            EngineeringEvidence.source_type.label("ee_source_type"),
            EngineeringEvidence.verification_status.label("ee_verification_status"),
            ProjectContribution.id.label("pc_id"),
        )
        .select_from(CareerSkillEvidence)
        .outerjoin(
            EngineeringEvidence,
            EngineeringEvidence.id == CareerSkillEvidence.engineering_evidence_id,
        )
        .outerjoin(
            ProjectContribution,
            ProjectContribution.id == CareerSkillEvidence.project_contribution_id,
        )
        .where(CareerSkillEvidence.revision_id == revision_id)
    )
    return list(session.execute(stmt).all())


def map_rows_for_set(session: Session, set_id: uuid.UUID) -> list[Any]:
    from app.repositories.skill_mappings import rows_for_set

    return rows_for_set(session, set_id)
