"""MVP-JD-CORE Jobs & JD revision HTTP endpoints (ADR-MVP-001).

Minimal REST surface for jobs and immutable JD revisions. All writes require
a valid Idempotency-Key header; raw JD text is returned only by the single
revision-detail endpoint.
"""

from __future__ import annotations

from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Header, Query, Request, Response
from sqlalchemy.orm import Session

from app.api.career_profiles import require_p3_idempotency_key
from app.api.helpers import run_in_transaction
from app.domain.jd.http_schemas import JobCreateRequest, RevisionCreateRequest
from app.services import jobs as service
from app.services import p3_idempotency as idem

router = APIRouter(prefix="/api/v1", tags=["jobs"])


@router.post("/jobs", status_code=201)
def create_job(
    request: Request,
    body: JobCreateRequest,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> Response:
    key = require_p3_idempotency_key(idempotency_key)
    operation = "jobs:create"
    request_hash = idem.request_hash(
        method="POST",
        operation=operation,
        path_params={},
        body=body.model_dump(mode="json"),
    )

    def run(session: Session) -> tuple[int, dict[str, Any]]:
        return service.create_job(
            session,
            payload=body,
            idempotency_key=key,
            request_hash_value=request_hash,
        )

    return run_in_transaction(request, run)


@router.get("/jobs")
def list_jobs(
    request: Request,
    status: Literal["active", "archived"] | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Response:
    def run(session: Session) -> tuple[int, dict[str, Any]]:
        return 200, service.list_jobs(session, status=status, limit=limit, offset=offset)

    return run_in_transaction(request, run)


@router.get("/jobs/{job_id}")
def get_job(request: Request, job_id: UUID) -> Response:
    def run(session: Session) -> tuple[int, dict[str, Any]]:
        return 200, service.get_job_detail(session, job_id=job_id)

    return run_in_transaction(request, run)


@router.post("/jobs/{job_id}/revisions", status_code=201)
def create_revision(
    request: Request,
    job_id: UUID,
    body: RevisionCreateRequest,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> Response:
    key = require_p3_idempotency_key(idempotency_key)
    operation = f"jobs.revisions.create:{job_id}"
    request_hash = idem.request_hash(
        method="POST",
        operation=operation,
        path_params={"job_id": str(job_id)},
        body=body.model_dump(mode="json"),
    )

    def run(session: Session) -> tuple[int, dict[str, Any]]:
        return service.create_revision(
            session,
            job_id=job_id,
            payload=body,
            idempotency_key=key,
            request_hash_value=request_hash,
        )

    return run_in_transaction(request, run)


@router.get("/jobs/{job_id}/revisions")
def list_revisions(request: Request, job_id: UUID) -> Response:
    def run(session: Session) -> tuple[int, dict[str, Any]]:
        return 200, service.list_revisions(session, job_id=job_id)

    return run_in_transaction(request, run)


@router.get("/job-revisions/{revision_id}")
def get_revision(request: Request, revision_id: UUID) -> Response:
    def run(session: Session) -> tuple[int, dict[str, Any]]:
        return 200, service.get_revision_detail(session, revision_id=revision_id)

    return run_in_transaction(request, run)
