"""MVP-JD-CORE manual JD analysis HTTP endpoints (ADR-MVP-001).

Users enter structured requirements with verbatim JD evidence; the frozen P1
repository performs all deterministic validation (BR-05, evidence slices,
capability-key uniqueness). No LLM, run or provider is involved.
"""

from __future__ import annotations

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Body, Header, Request, Response
from sqlalchemy.orm import Session

from app.api.career_profiles import require_p3_idempotency_key
from app.api.helpers import run_in_transaction
from app.domain.jd.http_schemas import JdAnalysisCreateRequest
from app.domain.skills.schemas import EmptyBody
from app.services import jobs as service
from app.services import p3_idempotency as idem

router = APIRouter(prefix="/api/v1", tags=["jd-analyses"])

_EMPTY_BODY = Body(default_factory=EmptyBody)


@router.post("/job-revisions/{revision_id}/analyses", status_code=201)
def create_analysis(
    request: Request,
    revision_id: UUID,
    body: JdAnalysisCreateRequest,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> Response:
    key = require_p3_idempotency_key(idempotency_key)
    operation = f"job_revisions.analyses.create:{revision_id}"
    request_hash = idem.request_hash(
        method="POST",
        operation=operation,
        path_params={"revision_id": str(revision_id)},
        body=body.model_dump(mode="json"),
    )

    def run(session: Session) -> tuple[int, dict[str, Any]]:
        return service.create_analysis(
            session,
            revision_id=revision_id,
            payload=body,
            idempotency_key=key,
            request_hash_value=request_hash,
        )

    return run_in_transaction(request, run)


@router.get("/job-revisions/{revision_id}/analyses")
def list_analyses(request: Request, revision_id: UUID) -> Response:
    def run(session: Session) -> tuple[int, dict[str, Any]]:
        return 200, service.list_analyses(session, revision_id=revision_id)

    return run_in_transaction(request, run)


@router.get("/jd-analyses/{analysis_id}")
def get_analysis(request: Request, analysis_id: UUID) -> Response:
    def run(session: Session) -> tuple[int, dict[str, Any]]:
        return 200, service.get_analysis_detail(session, analysis_id=analysis_id)

    return run_in_transaction(request, run)


@router.post("/jd-analyses/{analysis_id}/confirm")
def confirm_analysis(
    request: Request,
    analysis_id: UUID,
    body: EmptyBody = _EMPTY_BODY,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> Response:
    key = require_p3_idempotency_key(idempotency_key)
    _ = body
    operation = f"jd_analyses.confirm:{analysis_id}"
    request_hash = idem.request_hash(
        method="POST",
        operation=operation,
        path_params={"analysis_id": str(analysis_id)},
        body={},
    )

    def run(session: Session) -> tuple[int, dict[str, Any]]:
        return service.confirm_analysis(
            session,
            analysis_id=analysis_id,
            idempotency_key=key,
            request_hash_value=request_hash,
        )

    return run_in_transaction(request, run)
