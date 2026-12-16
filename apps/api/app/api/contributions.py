"""P2-T5 Contribution declaration HTTP endpoints (API R2.3 §6.3)."""

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Header, Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.api.helpers import require_idempotency_key, run_in_transaction
from app.domain.p2.enums import AIAssistanceLevel, ProficiencyLevel
from app.services import contributions as service
from app.services.projects import compute_request_hash

router = APIRouter(prefix="/api/v1", tags=["contributions"])


class ContributionCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    responsibility_area: Annotated[str, Field(min_length=1, max_length=200)]
    claimed_tasks: list[str] = Field(default_factory=list)
    claimed_design_decisions: list[str] = Field(default_factory=list)
    claimed_implementation: list[str] = Field(default_factory=list)
    claimed_testing: list[str] = Field(default_factory=list)
    claimed_reviews: list[str] = Field(default_factory=list)
    ai_assistance_level: AIAssistanceLevel
    self_assessed_proficiency: ProficiencyLevel | None = None
    notes: str | None = None
    related_evidence_ids: list[UUID] = Field(default_factory=list)
    parent_contribution_id: UUID | None = None


@router.post("/projects/{project_id}/contributions", status_code=201)
def create_contribution(
    request: Request,
    project_id: UUID,
    body: ContributionCreateRequest,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> Response:
    key = require_idempotency_key(idempotency_key)
    data = service.ContributionInput(
        responsibility_area=body.responsibility_area,
        claimed_tasks=body.claimed_tasks,
        claimed_design_decisions=body.claimed_design_decisions,
        claimed_implementation=body.claimed_implementation,
        claimed_testing=body.claimed_testing,
        claimed_reviews=body.claimed_reviews,
        ai_assistance_level=body.ai_assistance_level.value,
        self_assessed_proficiency=(
            body.self_assessed_proficiency.value
            if body.self_assessed_proficiency is not None
            else None
        ),
        notes=body.notes,
        related_evidence_ids=body.related_evidence_ids,
        parent_contribution_id=body.parent_contribution_id,
    )
    request_hash = compute_request_hash(
        {"project_id": str(project_id), "body": body.model_dump(mode="json")}
    )

    def operation(session: Session) -> tuple[int, dict[str, Any]]:
        return service.create_contribution(
            session,
            project_id,
            data,
            idempotency_key=key,
            request_hash=request_hash,
        )

    return run_in_transaction(request, operation)


@router.get("/projects/{project_id}/contributions")
def list_contributions(
    request: Request,
    project_id: UUID,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Response:
    def operation(session: Session) -> tuple[int, dict[str, Any]]:
        return 200, service.list_contributions(
            session, project_id, limit=limit, offset=offset
        )

    return run_in_transaction(request, operation)
