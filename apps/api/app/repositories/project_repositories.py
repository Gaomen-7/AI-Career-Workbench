"""Project↔Repository association primitives (P2-T1, R2 §3.3/§7.2).

N:M sharing (ADR-P2-008): one project links many repositories; one
repository serves many projects. link is idempotent — an existing row is
returned, and a concurrent duplicate conflicts on
uq_project_repositories_project_repository, rolls back to the SAVEPOINT
and returns the committed winner (begin_nested wraps add/flush, P1 lesson).

unlink physically deletes the association row ONLY (R2 Q4): never the
project, the repository, or any future snapshot/evidence/audit history.
Re-linking afterwards creates a NEW row (new id/created_at).

Existence and active-status preconditions are enforced by the Service
layer (R2 §3.3 four preconditions); link/unlink never touch
projects.updated_at (R2 §7.1).
"""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domain.project.entities import GitRepository, Project, ProjectRepository
from app.repositories import constraint_name


def get_association(
    session: Session, project_id: UUID, repository_id: UUID
) -> ProjectRepository | None:
    stmt = select(ProjectRepository).where(
        ProjectRepository.project_id == project_id,
        ProjectRepository.repository_id == repository_id,
    )
    return session.scalars(stmt).one_or_none()


def link_repository(
    session: Session, project_id: UUID, repository_id: UUID
) -> tuple[ProjectRepository, bool]:
    """Idempotent link. Returns (association, created); on a concurrent
    unique conflict the committed existing row is returned with created=False.
    Invalid FK targets surface as IntegrityError (the Service pre-checks
    existence and maps them to 404 before calling this primitive)."""
    existing = get_association(session, project_id, repository_id)
    if existing is not None:
        return existing, False
    association = ProjectRepository(project_id=project_id, repository_id=repository_id)
    try:
        with session.begin_nested():
            session.add(association)
            session.flush()
    except IntegrityError as exc:
        if constraint_name(exc) == "uq_project_repositories_project_repository":
            winner = get_association(session, project_id, repository_id)
            if winner is not None:
                return winner, False
        raise
    return association, True


def unlink_repository(session: Session, project_id: UUID, repository_id: UUID) -> None:
    """Physical delete of the association row only (R2 Q4). Raises
    LookupError when the association does not exist."""
    association = get_association(session, project_id, repository_id)
    if association is None:
        raise LookupError(f"association {project_id}/{repository_id} not found")
    session.delete(association)
    session.flush()


def list_repositories_for_project(
    session: Session, project_id: UUID, limit: int = 50, offset: int = 0
) -> list[GitRepository]:
    """Repositories linked to a project; stable ordering by association
    created_at DESC, repository id."""
    stmt = (
        select(GitRepository)
        .join(ProjectRepository, ProjectRepository.repository_id == GitRepository.id)
        .where(ProjectRepository.project_id == project_id)
        .order_by(ProjectRepository.created_at.desc(), GitRepository.id)
        .limit(limit)
        .offset(offset)
    )
    return list(session.scalars(stmt))


def list_projects_for_repository(
    session: Session, repository_id: UUID, limit: int = 50, offset: int = 0
) -> list[Project]:
    """Reverse shared-repository query (ix_project_repositories_repository):
    which projects use this repository. Stable ordering by association
    created_at DESC, project id."""
    stmt = (
        select(Project)
        .join(ProjectRepository, ProjectRepository.project_id == Project.id)
        .where(ProjectRepository.repository_id == repository_id)
        .order_by(ProjectRepository.created_at.desc(), Project.id)
        .limit(limit)
        .offset(offset)
    )
    return list(session.scalars(stmt))
