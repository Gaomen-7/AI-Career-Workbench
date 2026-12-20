"""M2 skill catalog HTTP endpoints (D05 §3.5, §6.3, §7).

GET /skills plus M2-02..M2-05 writes returning the frozen minimal
SkillMutationSummary. Writes require Idempotency-Key and serialize on the
catalog governance advisory lock inside a single transaction.
"""

from __future__ import annotations

from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Body, Header, Query, Request, Response
from sqlalchemy.orm import Session

from app.api.career_profiles import require_p3_idempotency_key
from app.api.helpers import run_in_transaction
from app.domain.skills.schemas import EmptyBody, SkillCreate, SkillUpdate
from app.services import p3_idempotency as idem
from app.services import skill_catalog as service

router = APIRouter(prefix="/api/v1", tags=["skills"])

_EMPTY_BODY = Body(default_factory=EmptyBody)

CategoryLiteral = Literal[
    "programming",
    "llm_application",
    "agent_engineering",
    "retrieval",
    "backend",
    "data_engineering",
    "infrastructure",
    "quality_assurance",
    "observability",
    "system_design",
    "professional",
    "other",
]


@router.get("/skills")
def list_skills(
    request: Request,
    status: Literal["active", "deprecated", "all"] | None = None,
    category: CategoryLiteral | None = None,
    origin: Literal["seed", "user_created"] | None = None,
    q: Annotated[str | None, Query(min_length=1, max_length=100)] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Response:
    def run(session: Session) -> tuple[int, dict[str, Any]]:
        payload = service.list_skills(
            session,
            status=status,
            category=category,
            origin=origin,
            q=q,
            limit=limit,
            offset=offset,
        )
        return 200, payload

    return run_in_transaction(request, run)


@router.post("/skills", status_code=201)
def create_skill(
    request: Request,
    body: SkillCreate,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> Response:
    key = require_p3_idempotency_key(idempotency_key)
    operation = "skills:create"
    request_hash = idem.request_hash(
        method="POST",
        operation=operation,
        path_params={},
        body=body.model_dump(mode="json"),
    )

    def run(session: Session) -> tuple[int, dict[str, Any]]:
        return service.create_skill(
            session,
            payload=body,
            idempotency_key=key,
            request_hash_value=request_hash,
        )

    return run_in_transaction(request, run)


@router.patch("/skills/{skill_id}")
def update_skill(
    request: Request,
    skill_id: UUID,
    body: SkillUpdate,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> Response:
    key = require_p3_idempotency_key(idempotency_key)
    operation = f"skills.update:{skill_id}"
    request_hash = idem.request_hash(
        method="PATCH",
        operation=operation,
        path_params={"skill_id": str(skill_id)},
        body=body.model_dump(mode="json", exclude_unset=True),
    )

    def run(session: Session) -> tuple[int, dict[str, Any]]:
        return service.update_skill(
            session,
            skill_id=skill_id,
            payload=body,
            idempotency_key=key,
            request_hash_value=request_hash,
        )

    return run_in_transaction(request, run)


@router.post("/skills/{skill_id}/deprecate")
def deprecate_skill(
    request: Request,
    skill_id: UUID,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
    body: EmptyBody = _EMPTY_BODY,
) -> Response:
    key = require_p3_idempotency_key(idempotency_key)
    _ = body
    operation = f"skills.deprecate:{skill_id}"
    request_hash = idem.request_hash(
        method="POST",
        operation=operation,
        path_params={"skill_id": str(skill_id)},
        body={},
    )

    def run(session: Session) -> tuple[int, dict[str, Any]]:
        return service.deprecate_skill(
            session,
            skill_id=skill_id,
            idempotency_key=key,
            request_hash_value=request_hash,
        )

    return run_in_transaction(request, run)


@router.post("/skills/{skill_id}/restore")
def restore_skill(
    request: Request,
    skill_id: UUID,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
    body: EmptyBody = _EMPTY_BODY,
) -> Response:
    key = require_p3_idempotency_key(idempotency_key)
    _ = body
    operation = f"skills.restore:{skill_id}"
    request_hash = idem.request_hash(
        method="POST",
        operation=operation,
        path_params={"skill_id": str(skill_id)},
        body={},
    )

    def run(session: Session) -> tuple[int, dict[str, Any]]:
        return service.restore_skill(
            session,
            skill_id=skill_id,
            idempotency_key=key,
            request_hash_value=request_hash,
        )

    return run_in_transaction(request, run)
