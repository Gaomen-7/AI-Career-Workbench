"""Snapshot HTTP endpoints (P2-T3; API contract R2.3 §4).

POST /repositories/{repository_id}/snapshots (idempotent import)
GET  /repositories/{repository_id}/snapshots (history)
GET  /snapshots/{snapshot_id}
GET  /snapshots/{snapshot_id}/files (bounded page in raw-path byte order)
"""

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Header, Query, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.api.helpers import require_idempotency_key, run_in_transaction
from app.core.config import Settings
from app.services import snapshots as service
from app.services.projects import compute_request_hash

router = APIRouter(prefix="/api/v1", tags=["snapshots"])


class SnapshotImportRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    commit_sha: str


@router.post("/repositories/{repository_id}/snapshots", status_code=201)
def import_snapshot(
    request: Request,
    repository_id: UUID,
    body: SnapshotImportRequest,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> Response:
    key = require_idempotency_key(idempotency_key)
    request_hash = compute_request_hash(
        {"repository_id": str(repository_id), "body": body.model_dump(mode="json")}
    )
    settings: Settings = request.app.state.settings
    status, payload = service.import_snapshot(
        request.app.state.engine,
        settings,
        repository_id,
        body.commit_sha,
        idempotency_key=key,
        request_hash=request_hash,
    )
    return JSONResponse(status_code=status, content=payload)


@router.get("/repositories/{repository_id}/snapshots")
def list_repository_snapshots(
    request: Request,
    repository_id: UUID,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Response:
    def operation(session: Session) -> tuple[int, dict[str, Any]]:
        return 200, service.list_repository_snapshots(
            session, repository_id, limit=limit, offset=offset
        )

    return run_in_transaction(request, operation)


@router.get("/snapshots/{snapshot_id}")
def get_snapshot(request: Request, snapshot_id: UUID) -> Response:
    def operation(session: Session) -> tuple[int, dict[str, Any]]:
        return 200, service.get_snapshot_detail(session, snapshot_id)

    return run_in_transaction(request, operation)


@router.get("/snapshots/{snapshot_id}/files")
def list_snapshot_files(
    request: Request,
    snapshot_id: UUID,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Response:
    def operation(session: Session) -> tuple[int, dict[str, Any]]:
        return 200, service.list_snapshot_files(session, snapshot_id, limit=limit, offset=offset)

    return run_in_transaction(request, operation)
