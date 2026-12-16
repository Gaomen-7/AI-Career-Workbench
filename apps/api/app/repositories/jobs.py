"""Jobs repository primitives (P1_T1_PLAN R3b §4).

Explicit Session everywhere; caller owns the transaction. Metadata updates
use expected_updated_at optimistic concurrency (two-layer concurrency model,
P1_DESIGN §7.4); JD-text revision concurrency is handled in revisions.py.
"""

from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.jd.entities import Job
from app.domain.jd.enums import JobStatus
from app.domain.jd.schemas import JobCreate
from app.repositories import UNSET, VersionConflictError, _UnsetType


def create_job(session: Session, data: JobCreate) -> Job:
    job = Job(title=data.title, company=data.company, source_url=data.source_url)
    session.add(job)
    session.flush()
    return job


def get_job(session: Session, job_id: UUID) -> Job | None:
    return session.get(Job, job_id)


def list_jobs(
    session: Session, status: JobStatus | None = None, limit: int = 50, offset: int = 0
) -> list[Job]:
    """Stable ordering: created_at DESC, id (P1_DESIGN §5.9 index)."""
    stmt = select(Job)
    if status is not None:
        stmt = stmt.where(Job.status == status.value)
    stmt = stmt.order_by(Job.created_at.desc(), Job.id).limit(limit).offset(offset)
    return list(session.scalars(stmt))


def lock_job_for_update(session: Session, job_id: UUID) -> Job | None:
    """Row lock for revision version allocation / metadata concurrency.

    populate_existing=True forces the SELECT FOR UPDATE to refresh an already
    loaded Job in this Session's identity map from the locked row, so a stale
    cached updated_at can never defeat the expected_updated_at optimistic
    check (review Issue 2). FOR UPDATE itself is preserved.
    """
    stmt = (
        select(Job)
        .where(Job.id == job_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    return session.scalars(stmt).one_or_none()


def _get_or_raise(session: Session, job_id: UUID) -> Job:
    job = get_job(session, job_id)
    if job is None:
        raise LookupError(f"job {job_id} not found")
    return job


def update_job_metadata(
    session: Session,
    job_id: UUID,
    expected_updated_at: datetime,
    *,
    title: str | None | _UnsetType = UNSET,
    company: str | None | _UnsetType = UNSET,
    source_url: str | None | _UnsetType = UNSET,
) -> Job:
    """Optimistic metadata update: expected_updated_at must equal the current
    jobs.updated_at, else VersionConflictError. UNSET fields are untouched;
    None explicitly clears. updated_at refreshes via ORM onupdate."""
    job = lock_job_for_update(session, job_id)
    if job is None:
        raise LookupError(f"job {job_id} not found")
    if job.updated_at != expected_updated_at:
        raise VersionConflictError(f"job {job_id} updated_at is stale")
    if not isinstance(title, _UnsetType):
        job.title = title
    if not isinstance(company, _UnsetType):
        job.company = company
    if not isinstance(source_url, _UnsetType):
        job.source_url = source_url
    session.flush()
    return job


def set_job_status(session: Session, job_id: UUID, status: JobStatus) -> Job:
    """Lifecycle primitive (archive/restore); history is never deleted."""
    job = _get_or_raise(session, job_id)
    job.status = status.value
    session.flush()
    return job
