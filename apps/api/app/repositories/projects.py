"""Project repository primitives (P2-T1, R2 §3.1/§7.1).

Explicit Session everywhere; caller owns the transaction (P1 convention,
app/repositories/jobs.py). Metadata updates use expected_updated_at
optimistic concurrency; updated_at is a STRICTLY MONOTONIC version stamp:
under the row lock, new = max(now(UTC), old + 1µs), assigned explicitly so
the column onupdate default can never override it at flush (PO Final Fix).
Archived read-only rules are enforced by the Service layer (R2 §9.4), not
here. No physical DELETE primitive exists for projects (archive-only
lifecycle).
"""

from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.project.entities import Project
from app.domain.project.enums import ProjectStatus
from app.domain.project.schemas import ProjectCreate
from app.repositories import UNSET, VersionConflictError, _UnsetType


def create_project(session: Session, data: ProjectCreate) -> Project:
    project = Project(
        name=data.name,
        goal=data.goal,
        description=data.description,
        tech_stack=data.tech_stack,
    )
    session.add(project)
    session.flush()
    return project


def get_project(session: Session, project_id: UUID) -> Project | None:
    return session.get(Project, project_id)


def list_projects(
    session: Session,
    status: ProjectStatus | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[Project]:
    """Stable ordering: created_at DESC, id (ix_projects_created_id, R2 §3.1)."""
    stmt = select(Project)
    if status is not None:
        stmt = stmt.where(Project.status == status.value)
    stmt = stmt.order_by(Project.created_at.desc(), Project.id).limit(limit).offset(offset)
    return list(session.scalars(stmt))


def lock_project_for_update(session: Session, project_id: UUID) -> Project | None:
    """Row lock for metadata AND association concurrency (remediation Issue A).

    populate_existing=True forces the SELECT FOR UPDATE to refresh an
    already loaded Project in this Session's identity map, so a stale
    cached updated_at can never defeat the expected_updated_at optimistic
    check (P1 review Issue 2 lesson, reused verbatim).

    Service link/unlink acquire this SAME lock before checking project
    status, so archive and association writes serialize on the projects
    row within one transaction (no post-archive association change).
    """
    stmt = (
        select(Project)
        .where(Project.id == project_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    return session.scalars(stmt).one_or_none()


def update_project_metadata(
    session: Session,
    project_id: UUID,
    expected_updated_at: datetime,
    *,
    name: str | _UnsetType = UNSET,
    goal: str | None | _UnsetType = UNSET,
    description: str | None | _UnsetType = UNSET,
    tech_stack: list[str] | _UnsetType = UNSET,
    status: ProjectStatus | _UnsetType = UNSET,
) -> Project:
    """Optimistic metadata update (R2 §7.1): expected_updated_at must equal
    the current projects.updated_at, else VersionConflictError. UNSET fields
    are untouched; None explicitly clears nullable fields (goal/description).
    name/tech_stack/status are NOT NULL and never cleared. Archiving and
    reactivation go through this channel and use the SAME monotonic version
    rule (R2 §5): new updated_at = max(now(UTC), old + 1µs), strictly greater
    than the locked current value even under a fixed or rolled-back clock.
    The explicit assignment suppresses the column onupdate default at flush.
    Repository link/unlink never call this primitive (R2 §7.1)."""
    project = lock_project_for_update(session, project_id)
    if project is None:
        raise LookupError(f"project {project_id} not found")
    if project.updated_at != expected_updated_at:
        raise VersionConflictError(f"project {project_id} updated_at is stale")
    if not isinstance(name, _UnsetType):
        project.name = name
    if not isinstance(goal, _UnsetType):
        project.goal = goal
    if not isinstance(description, _UnsetType):
        project.description = description
    if not isinstance(tech_stack, _UnsetType):
        project.tech_stack = tech_stack
    if not isinstance(status, _UnsetType):
        project.status = status.value
    # Monotonic version stamp (PO Final Fix): strictly greater than the
    # locked current value; explicit assignment wins over onupdate at flush.
    project.updated_at = max(
        datetime.now(UTC), project.updated_at + timedelta(microseconds=1)
    )
    session.flush()
    return project
