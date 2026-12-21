"""MVP private interview practice HTTP endpoints (AR-05)."""

from __future__ import annotations

from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Header, Query, Request, Response
from sqlalchemy.orm import Session

from app.api.career_profiles import require_p3_idempotency_key
from app.api.helpers import run_in_transaction
from app.domain.interview.schemas import InterviewPracticeCreate, InterviewPracticeUpdate
from app.services import interview_practices as service
from app.services import p3_idempotency as idem

router = APIRouter(prefix="/api/v1", tags=["interview-practices"])


def _owner(request: Request) -> str:
    return str(request.app.state.settings.p3_owner_id)


@router.post("/interview-practices", status_code=201)
def create_practice(
    request: Request,
    body: InterviewPracticeCreate,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> Response:
    key = require_p3_idempotency_key(idempotency_key)
    operation = "interview_practices:create"
    request_hash = idem.request_hash(
        method="POST",
        operation=operation,
        path_params={},
        body=body.model_dump(mode="json"),
    )

    def run(session: Session) -> tuple[int, dict[str, Any]]:
        return service.create_practice(
            session,
            owner_id=_owner(request),
            payload=body,
            idempotency_key=key,
            request_hash_value=request_hash,
        )

    return run_in_transaction(request, run)


@router.patch("/interview-practices/{practice_id}")
def update_practice(
    request: Request,
    practice_id: UUID,
    body: InterviewPracticeUpdate,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> Response:
    key = require_p3_idempotency_key(idempotency_key)
    operation = f"interview_practices.update:{practice_id}"
    request_hash = idem.request_hash(
        method="PATCH",
        operation=operation,
        path_params={"practice_id": str(practice_id)},
        body=body.model_dump(mode="json"),
    )

    def run(session: Session) -> tuple[int, dict[str, Any]]:
        return service.update_practice(
            session,
            owner_id=_owner(request),
            practice_id=practice_id,
            payload=body,
            idempotency_key=key,
            request_hash_value=request_hash,
        )

    return run_in_transaction(request, run)


@router.get("/interview-practices")
def list_practices(
    request: Request,
    career_pack_id: UUID | None = None,
    status: Literal["practiced", "needs_improvement"] | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Response:
    def run(session: Session) -> tuple[int, dict[str, Any]]:
        payload = service.list_practices(
            session,
            owner_id=_owner(request),
            career_pack_id=career_pack_id,
            status=status,
            limit=limit,
            offset=offset,
        )
        return 200, payload

    return run_in_transaction(request, run)


@router.get("/interview-practices/{practice_id}")
def get_practice(request: Request, practice_id: UUID) -> Response:
    def run(session: Session) -> tuple[int, dict[str, Any]]:
        payload = service.get_practice_detail(
            session, owner_id=_owner(request), practice_id=practice_id
        )
        return 200, payload

    return run_in_transaction(request, run)
