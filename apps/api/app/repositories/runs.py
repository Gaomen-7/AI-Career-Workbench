"""Runs repository primitives (P1_T1_PLAN R3b §4).

create_run enforces the single-active-run rule via the partial unique index
(uq_runs_active_per_revision), translating that specific violation to
ActiveRunExistsError. Status/field updates are primitives: transition
legality is the T1.2 table's concern, orchestrated by T3/T4 — no Worker,
no SKIP LOCKED claim, no scheduling here. UNSET distinguishes "not
provided" from explicit null for nullable fields.
"""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domain.jd.entities import Run
from app.domain.jd.enums import RunStatus
from app.domain.jd.schemas import RunCreate
from app.repositories import UNSET, ActiveRunExistsError, _UnsetType, constraint_name


def create_run(session: Session, data: RunCreate) -> Run:
    run = Run(
        job_revision_id=data.job_revision_id,
        workflow=data.workflow,
        retry_of_run_id=data.retry_of_run_id,
    )
    try:
        with session.begin_nested():
            session.add(run)
            session.flush()
    except IntegrityError as exc:
        if constraint_name(exc) == "uq_runs_active_per_revision":
            raise ActiveRunExistsError(
                f"revision {data.job_revision_id} already has an active run"
            ) from exc
        raise
    return run


def get_run(session: Session, run_id: UUID) -> Run | None:
    return session.get(Run, run_id)


def active_run_exists(session: Session, revision_id: UUID) -> bool:
    stmt = (
        select(Run.id)
        .where(
            Run.job_revision_id == revision_id,
            Run.status.in_([RunStatus.QUEUED.value, RunStatus.RUNNING.value]),
        )
        .limit(1)
    )
    return session.scalars(stmt).first() is not None


def update_run_status(
    session: Session,
    run_id: UUID,
    status: RunStatus,
    *,
    started_at: datetime | None | _UnsetType = UNSET,
    finished_at: datetime | None | _UnsetType = UNSET,
    attempt_count: int | None = None,
    provider: str | None = None,
    model: str | None = None,
    prompt_version: str | None = None,
    checkpoint_json: dict[str, Any] | None | _UnsetType = UNSET,
    error_json: dict[str, Any] | None | _UnsetType = UNSET,
    usage_json: dict[str, Any] | None | _UnsetType = UNSET,
) -> Run:
    """Field-update primitive. None-valued optional args are left untouched;
    UNSET/None on timestamp & JSON fields have distinct meanings (skip vs
    explicit null). Caller (T3/T4) validates transitions against the T1.2
    table before calling."""
    run = get_run(session, run_id)
    if run is None:
        raise LookupError(f"run {run_id} not found")
    run.status = status.value
    if not isinstance(started_at, _UnsetType):
        run.started_at = started_at
    if not isinstance(finished_at, _UnsetType):
        run.finished_at = finished_at
    if attempt_count is not None:
        run.attempt_count = attempt_count
    if provider is not None:
        run.provider = provider
    if model is not None:
        run.model = model
    if prompt_version is not None:
        run.prompt_version = prompt_version
    if not isinstance(checkpoint_json, _UnsetType):
        run.checkpoint_json = checkpoint_json
    if not isinstance(error_json, _UnsetType):
        run.error_json = error_json
    if not isinstance(usage_json, _UnsetType):
        run.usage_json = usage_json
    session.flush()
    return run


def set_cancel_requested(session: Session, run_id: UUID) -> Run:
    """Cancellation-request primitive (§6.3: request flag only; the Worker
    decides when to honor it — no late cancellation of terminal runs is
    enforced here, that edge lives in the T1.2 transition table)."""
    run = get_run(session, run_id)
    if run is None:
        raise LookupError(f"run {run_id} not found")
    run.cancel_requested_at = datetime.now(UTC)
    session.flush()
    return run
