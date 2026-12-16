"""Project HTTP endpoints (P2-T1; R2 contract + API contract proposal §1).

Interim T1 conventions (exact request/response schemas, pagination and
status codes are still to be frozen in P2-T0 — recorded in the P2-T1
implementation report):
- base path /api/v1; unified errors {code, message, request_id};
- stateful writes (POST/PATCH/DELETE unlink) require Idempotency-Key;
- metadata PATCH carries expected_updated_at (optimistic concurrency);
- archived projects are read-only except explicit reactivation;
- no physical project DELETE exists (archive via PATCH status=archived).
"""

from datetime import datetime
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Header, Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy.orm import Session

from app.api.helpers import require_idempotency_key, run_in_transaction
from app.core.errors import AppError
from app.domain.project.enums import ProjectStatus
from app.domain.project.schemas import ProjectCreate
from app.services import projects as service

router = APIRouter(prefix="/api/v1", tags=["projects"])


class ProjectCreateRequest(BaseModel):
    """HTTP parsing model (lax JSON coercion); converted to the strict
    domain ProjectCreate before reaching the service."""

    model_config = ConfigDict(extra="forbid")

    name: Annotated[str, Field(min_length=1, max_length=200)]
    goal: str | None = None
    description: str | None = None
    tech_stack: list[str] = Field(default_factory=list)


class ProjectPatchRequest(BaseModel):
    """PATCH body: only provided fields (model_fields_set) are applied.
    goal/description accept explicit null (clear); name/tech_stack/status
    are NOT NULL and reject explicit null with 422."""

    model_config = ConfigDict(extra="forbid")

    expected_updated_at: datetime
    name: Annotated[str, Field(min_length=1, max_length=200)] | None = None
    goal: str | None = None
    description: str | None = None
    tech_stack: list[str] | None = None
    status: ProjectStatus | None = None

    @field_validator("expected_updated_at")
    @classmethod
    def _timezone_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            raise ValueError("expected_updated_at must be timezone-aware (UTC ISO-8601)")
        return value


class LinkRepositoryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    repository_id: UUID


@router.post("/projects", status_code=201)
def create_project(
    request: Request,
    body: ProjectCreateRequest,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> Response:
    key = require_idempotency_key(idempotency_key)
    data = ProjectCreate(
        name=body.name, goal=body.goal, description=body.description, tech_stack=body.tech_stack
    )
    request_hash = service.compute_request_hash({"body": body.model_dump(mode="json")})

    def operation(session: Session) -> tuple[int, dict[str, Any]]:
        return service.create_project(
            session, data, idempotency_key=key, request_hash=request_hash
        )

    return run_in_transaction(request, operation)


@router.get("/projects")
def list_projects(
    request: Request,
    status: ProjectStatus | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Response:
    def operation(session: Session) -> tuple[int, dict[str, Any]]:
        return 200, service.list_projects(session, status=status, limit=limit, offset=offset)

    return run_in_transaction(request, operation)


@router.get("/projects/{project_id}")
def get_project(request: Request, project_id: UUID) -> Response:
    def operation(session: Session) -> tuple[int, dict[str, Any]]:
        return 200, service.get_project_detail(session, project_id)

    return run_in_transaction(request, operation)


@router.patch("/projects/{project_id}")
def patch_project(
    request: Request,
    project_id: UUID,
    body: ProjectPatchRequest,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> Response:
    key = require_idempotency_key(idempotency_key)
    kwargs: dict[str, Any] = {}
    for field in ("name", "goal", "description", "tech_stack", "status"):
        if field in body.model_fields_set:
            value = getattr(body, field)
            if value is None and field in ("name", "tech_stack", "status"):
                raise AppError("invalid_patch", f"{field} cannot be null", 422)
            kwargs[field] = value
    request_hash = service.compute_request_hash(
        {"project_id": str(project_id), "body": body.model_dump(mode="json")}
    )

    def operation(session: Session) -> tuple[int, dict[str, Any]]:
        return service.update_project(
            session,
            project_id,
            expected_updated_at=body.expected_updated_at,
            idempotency_key=key,
            request_hash=request_hash,
            **kwargs,
        )

    return run_in_transaction(request, operation)


@router.post("/projects/{project_id}/repositories", status_code=201)
def link_repository(
    request: Request,
    project_id: UUID,
    body: LinkRepositoryRequest,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> Response:
    key = require_idempotency_key(idempotency_key)
    request_hash = service.compute_request_hash(
        {"project_id": str(project_id), "body": body.model_dump(mode="json")}
    )

    def operation(session: Session) -> tuple[int, dict[str, Any]]:
        return service.link_repository(
            session, project_id, body.repository_id, idempotency_key=key, request_hash=request_hash
        )

    return run_in_transaction(request, operation)


@router.get("/projects/{project_id}/repositories")
def list_linked_repositories(
    request: Request,
    project_id: UUID,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Response:
    def operation(session: Session) -> tuple[int, dict[str, Any]]:
        return 200, service.list_project_repositories(
            session, project_id, limit=limit, offset=offset
        )

    return run_in_transaction(request, operation)


@router.delete("/projects/{project_id}/repositories/{repository_id}", status_code=204)
def unlink_repository(
    request: Request,
    project_id: UUID,
    repository_id: UUID,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> Response:
    key = require_idempotency_key(idempotency_key)
    request_hash = service.compute_request_hash(
        {"project_id": str(project_id), "repository_id": str(repository_id)}
    )

    def operation(session: Session) -> tuple[int, dict[str, Any]]:
        return service.unlink_repository(
            session, project_id, repository_id, idempotency_key=key, request_hash=request_hash
        )

    return run_in_transaction(request, operation)
