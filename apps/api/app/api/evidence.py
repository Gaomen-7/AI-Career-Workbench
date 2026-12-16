"""P2-T4 Evidence HTTP endpoints (API contract R2.3 §5).

Public surface: declaration (user_declared), multipart upload (user_uploaded),
list/detail reads. No public agent-reports endpoint; agent_reported is only
created by the in-process AgentReportIntakeService.
"""

import hashlib
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Header, Query, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.api.helpers import require_idempotency_key, run_in_transaction
from app.core.config import Settings
from app.domain.p2.enums import EvidenceSourceType, EvidenceType
from app.services import evidence as service
from app.services import uploads as upload_service
from app.services.projects import compute_request_hash

router = APIRouter(prefix="/api/v1", tags=["evidence"])


class EvidenceDeclarationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    evidence_type: EvidenceType
    title: Annotated[str, Field(min_length=1, max_length=300)]
    description: str | None = None
    source_reference: Annotated[str, Field(min_length=1)]
    locator_json: dict[str, Any] = Field(default_factory=dict)
    repository_id: UUID | None = None
    snapshot_id: UUID | None = None
    commit_sha: Annotated[
        str, Field(pattern=r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")
    ] | None = None


@router.post("/projects/{project_id}/evidence", status_code=201)
def create_evidence(
    request: Request,
    project_id: UUID,
    body: EvidenceDeclarationRequest,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> Response:
    key = require_idempotency_key(idempotency_key)
    data = service.EvidenceDeclaration(
        evidence_type=body.evidence_type.value,
        title=body.title,
        description=body.description,
        source_reference=body.source_reference,
        locator_json=body.locator_json,
        repository_id=body.repository_id,
        snapshot_id=body.snapshot_id,
        commit_sha=body.commit_sha,
    )
    request_hash = compute_request_hash(
        {"project_id": str(project_id), "body": body.model_dump(mode="json")}
    )

    def operation(session: Session) -> tuple[int, dict[str, Any]]:
        return service.create_declaration(
            session,
            project_id,
            data,
            idempotency_key=key,
            request_hash=request_hash,
        )

    return run_in_transaction(request, operation)


@router.post("/projects/{project_id}/evidence/uploads", status_code=201)
async def upload_evidence(
    request: Request,
    project_id: UUID,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> Response:
    key = require_idempotency_key(idempotency_key)
    settings: Settings = request.app.state.settings
    max_body = settings.p2_upload_max_file_bytes + upload_service.MAX_MULTIPART_OVERHEAD
    body = await upload_service.read_bounded_body(request, max_body)
    parsed = upload_service.parse_upload_body(
        body, request.headers.get("content-type"), settings.p2_upload_max_file_bytes
    )
    file_hash = hashlib.sha256(parsed.file_bytes).hexdigest()
    fields: dict[str, Any] = {
        "evidence_type": parsed.evidence_type,
        "title": parsed.title,
    }
    if parsed.description is not None:
        fields["description"] = parsed.description
    if parsed.locator_json is not None:
        fields["locator_json"] = parsed.locator_json
    request_hash = compute_request_hash(
        {"project_id": str(project_id), "fields": fields, "file_sha256": file_hash}
    )
    status, payload = await run_in_threadpool(
        upload_service.create_uploaded_evidence,
        request.app.state.engine,
        settings,
        project_id,
        parsed,
        request_hash=request_hash,
        idempotency_key=key,
    )
    return JSONResponse(status_code=status, content=payload)


@router.get("/projects/{project_id}/evidence")
def list_evidence(
    request: Request,
    project_id: UUID,
    source_type: EvidenceSourceType | None = None,
    evidence_type: EvidenceType | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Response:
    def operation(session: Session) -> tuple[int, dict[str, Any]]:
        return 200, service.list_evidence(
            session,
            project_id,
            source_type=source_type.value if source_type is not None else None,
            evidence_type=evidence_type.value if evidence_type is not None else None,
            limit=limit,
            offset=offset,
        )

    return run_in_transaction(request, operation)


@router.get("/evidence/{evidence_id}")
def get_evidence(request: Request, evidence_id: UUID) -> Response:
    def operation(session: Session) -> tuple[int, dict[str, Any]]:
        return 200, service.get_evidence_detail(session, evidence_id)

    return run_in_transaction(request, operation)
