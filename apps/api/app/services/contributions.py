"""P2-T5 Contribution declaration service (API R2.3 §6.2; Schema R2.2 §5).

Declarations are user_declared semantics only: no system_verified marker and
no contribution percentage calculation. Version allocation and JSONB
reference validation happen in the same transaction under the project row
lock; related_evidence_ids must exist in this project, have no duplicates and
length <= 200.
"""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.domain.p2.entities import EngineeringEvidence, ProjectContribution
from app.repositories import projects as projects_repo
from app.repositories.idempotency import OP_PROJECTS_CREATE_CONTRIBUTION
from app.services.evidence import EvidenceNotFoundError
from app.services.projects import (
    ProjectArchivedError,
    ProjectNotFoundError,
    _execute_idempotent,
)

MAX_RELATED_EVIDENCE_IDS = 200


@dataclass(frozen=True)
class ContributionInput:
    responsibility_area: str
    claimed_tasks: list[str] = field(default_factory=list)
    claimed_design_decisions: list[str] = field(default_factory=list)
    claimed_implementation: list[str] = field(default_factory=list)
    claimed_testing: list[str] = field(default_factory=list)
    claimed_reviews: list[str] = field(default_factory=list)
    ai_assistance_level: str = "none"
    self_assessed_proficiency: str | None = None
    notes: str | None = None
    related_evidence_ids: list[UUID] = field(default_factory=list)
    parent_contribution_id: UUID | None = None


def _contribution_payload(item: ProjectContribution) -> dict[str, Any]:
    return {
        "id": str(item.id),
        "project_id": str(item.project_id),
        "version_number": item.version_number,
        "parent_contribution_id": (
            str(item.parent_contribution_id)
            if item.parent_contribution_id is not None
            else None
        ),
        "responsibility_area": item.responsibility_area,
        "claimed_tasks": list(item.claimed_tasks),
        "claimed_design_decisions": list(item.claimed_design_decisions),
        "claimed_implementation": list(item.claimed_implementation),
        "claimed_testing": list(item.claimed_testing),
        "claimed_reviews": list(item.claimed_reviews),
        "ai_assistance_level": item.ai_assistance_level,
        "self_assessed_proficiency": item.self_assessed_proficiency,
        "notes": item.notes,
        "related_evidence_ids": list(item.related_evidence_ids),
        "created_at": item.created_at.isoformat(),
        "updated_at": item.updated_at.isoformat(),
    }


def _cross_project_error() -> AppError:
    return AppError(
        "cross_project_reference", "Reference is outside this project", 422
    )


def create_contribution(
    session: Session,
    project_id: UUID,
    data: ContributionInput,
    *,
    idempotency_key: str,
    request_hash: str,
) -> tuple[int, dict[str, Any]]:
    if not (1 <= len(data.responsibility_area) <= 200):
        raise AppError("validation_error", "Request validation failed", 422)
    if len(data.related_evidence_ids) > MAX_RELATED_EVIDENCE_IDS:
        raise AppError("validation_error", "Too many related evidence ids", 422)
    related_strs = [str(eid) for eid in data.related_evidence_ids]
    if len(set(related_strs)) != len(related_strs):
        raise AppError(
            "duplicate_evidence_reference",
            "Duplicate related evidence reference",
            422,
        )

    def write() -> tuple[int, dict[str, Any], UUID]:
        project = projects_repo.lock_project_for_update(session, project_id)
        if project is None:
            raise ProjectNotFoundError()
        if data.parent_contribution_id is not None:
            parent = session.get(ProjectContribution, data.parent_contribution_id)
            if parent is None or parent.project_id != project_id:
                raise _cross_project_error()
        if related_strs:
            rows = list(
                session.scalars(
                    select(EngineeringEvidence).where(
                        EngineeringEvidence.id.in_(data.related_evidence_ids)
                    )
                )
            )
            found = {str(row.id) for row in rows}
            if len(found) != len(related_strs):
                raise EvidenceNotFoundError()
            if any(row.project_id != project_id for row in rows):
                raise _cross_project_error()
        if project.status == "archived":
            raise ProjectArchivedError()
        now = datetime.now(UTC)
        max_version = session.scalar(
            select(func.max(ProjectContribution.version_number)).where(
                ProjectContribution.project_id == project_id
            )
        )
        version_number = int(max_version or 0) + 1
        contribution = ProjectContribution(
            project_id=project_id,
            version_number=version_number,
            parent_contribution_id=data.parent_contribution_id,
            responsibility_area=data.responsibility_area,
            claimed_tasks=list(data.claimed_tasks),
            claimed_design_decisions=list(data.claimed_design_decisions),
            claimed_implementation=list(data.claimed_implementation),
            claimed_testing=list(data.claimed_testing),
            claimed_reviews=list(data.claimed_reviews),
            ai_assistance_level=data.ai_assistance_level,
            self_assessed_proficiency=data.self_assessed_proficiency,
            notes=data.notes,
            related_evidence_ids=related_strs,
            created_at=now,
            updated_at=now,
        )
        session.add(contribution)
        session.flush()
        return 201, _contribution_payload(contribution), project_id

    return _execute_idempotent(
        session,
        operation=OP_PROJECTS_CREATE_CONTRIBUTION,
        resource_id=project_id,
        resource_type="project",
        idempotency_key=idempotency_key,
        request_hash=request_hash,
        write=write,
    )


def list_contributions(
    session: Session, project_id: UUID, *, limit: int = 50, offset: int = 0
) -> dict[str, Any]:
    if projects_repo.get_project(session, project_id) is None:
        raise ProjectNotFoundError()
    stmt = (
        select(ProjectContribution)
        .where(ProjectContribution.project_id == project_id)
        .order_by(ProjectContribution.created_at.desc(), ProjectContribution.id)
        .limit(limit)
        .offset(offset)
    )
    items = [_contribution_payload(item) for item in session.scalars(stmt)]
    return {"items": items, "limit": limit, "offset": offset}
