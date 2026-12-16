"""Repository registry HTTP endpoints (P2-T1; R2 Q8 + API proposal §2).

T1 surface ONLY: register / list / detail. No public PATCH for name or
availability_status (Q8 — internal primitive reserved for T2), no
/repositories/discover and no snapshot endpoints (T2/T3). Registration
accepts a raw path; identity is computed server-side (R2 §3.2/§4).
"""

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Header, Query, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.api.helpers import require_idempotency_key, run_in_transaction
from app.core.config import Settings
from app.core.errors import AppError
from app.domain.project.schemas import RepositoryRegister
from app.providers.git.adapter import GitAdapterError
from app.services import git_import
from app.services import projects as service

router = APIRouter(prefix="/api/v1", tags=["repositories"])


class DiscoverRequest(BaseModel):
    """T2 discovery takes NO parameters. Empty body or {} only; any field ->
    422 validation_error (API contract §3, extra=forbid)."""

    model_config = ConfigDict(extra="forbid")


class RepositoryRegisterRequest(BaseModel):
    """HTTP parsing model; converted to the strict domain RepositoryRegister."""

    model_config = ConfigDict(extra="forbid")

    path: Annotated[str, Field(min_length=1)]
    name: Annotated[str, Field(min_length=1, max_length=200)] | None = None


@router.post("/repositories", status_code=201)
def register_repository(
    request: Request,
    body: RepositoryRegisterRequest,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> Response:
    key = require_idempotency_key(idempotency_key)
    settings: Settings = request.app.state.settings
    data = RepositoryRegister(path=body.path, name=body.name)
    request_hash = service.compute_request_hash({"body": body.model_dump(mode="json")})

    def operation(session: Session) -> tuple[int, dict[str, Any]]:
        return service.register_repository(
            session, settings, data, idempotency_key=key, request_hash=request_hash
        )

    return run_in_transaction(request, operation)


@router.post("/repositories/discover")
def discover_repositories(
    request: Request,
    body: DiscoverRequest | None = None,
) -> Response:
    """T2 discovery: read-only scan of the fixed workspace root. No body
    parameters, no Idempotency-Key (frozen contract §1.4 exception)."""
    del body  # validated for shape only; the root is deployment config only
    settings: Settings = request.app.state.settings
    try:
        result = git_import.discover_repositories(settings)
    except GitAdapterError as exc:
        raise AppError("git_unavailable", "Git is unavailable", 503) from exc
    return JSONResponse(status_code=200, content=result)


@router.get("/repositories")
def list_repositories(
    request: Request,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Response:
    def operation(session: Session) -> tuple[int, dict[str, Any]]:
        return 200, service.list_repositories(session, limit=limit, offset=offset)

    return run_in_transaction(request, operation)


@router.get("/repositories/{repository_id}")
def get_repository(request: Request, repository_id: UUID) -> Response:
    def operation(session: Session) -> tuple[int, dict[str, Any]]:
        return 200, service.get_repository_detail(session, repository_id)

    return run_in_transaction(request, operation)
