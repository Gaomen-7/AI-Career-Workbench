"""P2-T5 Audit HTTP endpoints (API R2.3 §6.1/§6.2)."""

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Header, Query, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.api.helpers import require_idempotency_key, run_in_transaction
from app.services import audits as service
from app.services.projects import compute_request_hash

router = APIRouter(prefix="/api/v1", tags=["audits"])


class AuditCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    evidence_ids: list[UUID]
    parent_audit_id: UUID | None = None


class AuditConfirmRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")


@router.post("/projects/{project_id}/audits", status_code=201)
def create_audit(
    request: Request,
    project_id: UUID,
    body: AuditCreateRequest,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> Response:
    key = require_idempotency_key(idempotency_key)
    request_hash = compute_request_hash(
        {"project_id": str(project_id), "body": body.model_dump(mode="json")}
    )
    status, payload = service.create_audit(
        request.app.state.engine,
        project_id,
        body.evidence_ids,
        body.parent_audit_id,
        idempotency_key=key,
        request_hash=request_hash,
    )
    return JSONResponse(status_code=status, content=payload)


@router.post("/audits/{audit_id}/confirm")
def confirm_audit(
    request: Request,
    audit_id: UUID,
    body: AuditConfirmRequest,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> Response:
    key = require_idempotency_key(idempotency_key)
    request_hash = compute_request_hash(
        {"audit_id": str(audit_id), "body": body.model_dump(mode="json")}
    )

    def operation(session: Session) -> tuple[int, dict[str, Any]]:
        return service.confirm_audit(
            session, audit_id, idempotency_key=key, request_hash=request_hash
        )

    return run_in_transaction(request, operation)


@router.get("/projects/{project_id}/audits")
def list_audits(
    request: Request,
    project_id: UUID,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Response:
    def operation(session: Session) -> tuple[int, dict[str, Any]]:
        return 200, service.list_audits(session, project_id, limit=limit, offset=offset)

    return run_in_transaction(request, operation)


@router.get("/audits/{audit_id}")
def get_audit(request: Request, audit_id: UUID) -> Response:
    def operation(session: Session) -> tuple[int, dict[str, Any]]:
        return 200, service.get_audit_detail(session, audit_id)

    return run_in_transaction(request, operation)
