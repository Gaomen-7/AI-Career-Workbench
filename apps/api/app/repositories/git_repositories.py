"""Repository registry primitives (P2-T1, R2 §3.2/§7.2).

Shared registry: identity = path_normalized (UNIQUE). Registration is
idempotent by identity — an existing record is returned, and a concurrent
duplicate insert conflicts on uq_git_repositories_path_normalized, rolls
back to the SAVEPOINT and returns the committed winner (R2 §7.2).

begin_nested wraps add/flush (P1 verified lesson: autoflush must never put
the INSERT outside the savepoint, or a unique conflict kills the whole
transaction with PendingRollbackError).

T1 exposes NO public PATCH for name/availability_status (R2 Q8);
set_availability_status is an INTERNAL primitive reserved for T2 checks.
No physical DELETE primitive exists; unlinking a project never touches
this table.
"""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domain.project.entities import GitRepository
from app.domain.project.enums import AvailabilityStatus
from app.repositories import constraint_name


def register_repository(
    session: Session, *, name: str, path_normalized: str
) -> tuple[GitRepository, bool]:
    """Register or return the existing record for this canonical path.

    Returns (repository, created). The caller (Service) has already proved
    the path sits inside the fixed workspace root and exists as a directory
    (R2 §4); this primitive never re-derives identity from client input.
    """
    existing = get_repository_by_path(session, path_normalized)
    if existing is not None:
        return existing, False
    repository = GitRepository(name=name, path_normalized=path_normalized)
    try:
        with session.begin_nested():
            session.add(repository)
            session.flush()
    except IntegrityError as exc:
        if constraint_name(exc) == "uq_git_repositories_path_normalized":
            winner = get_repository_by_path(session, path_normalized)
            if winner is not None:
                return winner, False
        raise
    return repository, True


def get_repository(session: Session, repository_id: UUID) -> GitRepository | None:
    return session.get(GitRepository, repository_id)


def get_repository_by_path(session: Session, path_normalized: str) -> GitRepository | None:
    stmt = select(GitRepository).where(GitRepository.path_normalized == path_normalized)
    return session.scalars(stmt).one_or_none()


def list_repositories(session: Session, limit: int = 50, offset: int = 0) -> list[GitRepository]:
    """Stable ordering: created_at DESC, id (ix_git_repositories_created_id)."""
    stmt = (
        select(GitRepository)
        .order_by(GitRepository.created_at.desc(), GitRepository.id)
        .limit(limit)
        .offset(offset)
    )
    return list(session.scalars(stmt))


def set_availability_status(
    session: Session, repository_id: UUID, status: AvailabilityStatus
) -> GitRepository:
    """INTERNAL availability primitive (R2 Q8) — no public API in T1.

    T2 uses it when a registered path disappears (unavailable) or becomes
    accessible again. available never asserts Git validity (R2 Q3).
    """
    repository = get_repository(session, repository_id)
    if repository is None:
        raise LookupError(f"repository {repository_id} not found")
    repository.availability_status = status.value
    session.flush()
    return repository
