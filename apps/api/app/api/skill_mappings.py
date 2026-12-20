"""M2 skill mapping HTTP endpoints (M2-06..M2-10; D05 §3.5, §6.5)."""

from __future__ import annotations

from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Body, Header, Query, Request, Response
from sqlalchemy.orm import Session

from app.api.career_profiles import require_p3_idempotency_key
from app.api.helpers import run_in_transaction
from app.domain.skills.schemas import EmptyBody, MappingConfirm, MappingReview
from app.services import p3_idempotency as idem
from app.services import skill_mappings as service

router = APIRouter(prefix="/api/v1", tags=["skill-mappings"])

_EMPTY_BODY = Body(default_factory=EmptyBody)
_CONFIRM_BODY = Body(default_factory=MappingConfirm)


@router.post("/jd-analyses/{analysis_id}/skill-mappings", status_code=201)
def generate_mapping(
    request: Request,
    analysis_id: UUID,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
    body: EmptyBody = _EMPTY_BODY,
) -> Response:
    key = require_p3_idempotency_key(idempotency_key)
    _ = body
    operation = f"skill_mappings.generate:{analysis_id}"
    request_hash = idem.request_hash(
        method="POST",
        operation=operation,
        path_params={"analysis_id": str(analysis_id)},
        body={},
    )

    def run(session: Session) -> tuple[int, dict[str, Any]]:
        return service.generate_mapping(
            session,
            analysis_id=analysis_id,
            idempotency_key=key,
            request_hash_value=request_hash,
        )

    return run_in_transaction(request, run)


@router.get("/jd-analyses/{analysis_id}/skill-mappings")
def list_versions(
    request: Request,
    analysis_id: UUID,
    status: Literal["draft", "active", "superseded"] | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Response:
    def run(session: Session) -> tuple[int, dict[str, Any]]:
        payload = service.list_versions(
            session, analysis_id=analysis_id, status=status, limit=limit, offset=offset
        )
        return 200, payload

    return run_in_transaction(request, run)


@router.get("/skill-mapping-sets/{set_id}")
def get_set_detail(
    request: Request,
    set_id: UUID,
    row_status: Literal["mapped", "unmapped", "ambiguous"] | None = None,
    review_status: Literal["not_required", "needs_review", "approved", "rejected"] | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Response:
    def run(session: Session) -> tuple[int, dict[str, Any]]:
        payload = service.get_set_detail(
            session,
            set_id=set_id,
            row_status=row_status,
            review_status=review_status,
            limit=limit,
            offset=offset,
        )
        return 200, payload

    return run_in_transaction(request, run)


@router.post("/skill-mapping-sets/{set_id}/rows/{row_id}/review")
def review_row(
    request: Request,
    set_id: UUID,
    row_id: UUID,
    body: MappingReview,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> Response:
    key = require_p3_idempotency_key(idempotency_key)
    operation = f"skill_mappings.review:{set_id}:{row_id}"
    request_hash = idem.request_hash(
        method="POST",
        operation=operation,
        path_params={"set_id": str(set_id), "row_id": str(row_id)},
        body=body.model_dump(mode="json", exclude_unset=True),
    )

    def run(session: Session) -> tuple[int, dict[str, Any]]:
        return service.review_row(
            session,
            set_id=set_id,
            row_id=row_id,
            payload=body,
            idempotency_key=key,
            request_hash_value=request_hash,
        )

    return run_in_transaction(request, run)


@router.post("/skill-mapping-sets/{set_id}/confirm")
def confirm_mapping(
    request: Request,
    set_id: UUID,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
    body: MappingConfirm = _CONFIRM_BODY,
) -> Response:
    key = require_p3_idempotency_key(idempotency_key)
    operation = f"skill_mappings.confirm:{set_id}"
    request_hash = idem.request_hash(
        method="POST",
        operation=operation,
        path_params={"set_id": str(set_id)},
        body=body.model_dump(mode="json", exclude_unset=True),
    )

    def run(session: Session) -> tuple[int, dict[str, Any]]:
        return service.confirm_mapping(
            session,
            set_id=set_id,
            payload=body,
            idempotency_key=key,
            request_hash_value=request_hash,
        )

    return run_in_transaction(request, run)
