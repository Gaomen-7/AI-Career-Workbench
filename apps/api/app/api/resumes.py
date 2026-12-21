"""MVP Resume HTTP endpoints (AR-02 / AR-04)."""

from __future__ import annotations

from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Body, Header, Query, Request, Response
from sqlalchemy.orm import Session

from app.api.career_profiles import require_p3_idempotency_key
from app.api.helpers import run_in_transaction
from app.domain.resume.schemas import ResumeConfirm, ResumeCreate, ResumeUpdate
from app.services import p3_idempotency as idem
from app.services import resumes as service

router = APIRouter(prefix="/api/v1", tags=["resumes"])

_CONFIRM_BODY = Body(default_factory=ResumeConfirm)


def _owner(request: Request) -> str:
    return str(request.app.state.settings.p3_owner_id)


@router.post("/resumes", status_code=201)
def generate_resume(
    request: Request,
    body: ResumeCreate,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> Response:
    key = require_p3_idempotency_key(idempotency_key)
    operation = "resumes:create"
    request_hash = idem.request_hash(
        method="POST",
        operation=operation,
        path_params={},
        body=body.model_dump(mode="json"),
    )

    def run(session: Session) -> tuple[int, dict[str, Any]]:
        return service.generate_resume(
            session,
            owner_id=_owner(request),
            payload=body,
            idempotency_key=key,
            request_hash_value=request_hash,
        )

    return run_in_transaction(request, run)


@router.patch("/resumes/{resume_id}")
def update_resume(
    request: Request,
    resume_id: UUID,
    body: ResumeUpdate,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> Response:
    key = require_p3_idempotency_key(idempotency_key)
    operation = f"resumes.update:{resume_id}"
    request_hash = idem.request_hash(
        method="PATCH",
        operation=operation,
        path_params={"resume_id": str(resume_id)},
        body=body.model_dump(mode="json"),
    )

    def run(session: Session) -> tuple[int, dict[str, Any]]:
        return service.update_resume(
            session,
            owner_id=_owner(request),
            resume_id=resume_id,
            payload=body,
            idempotency_key=key,
            request_hash_value=request_hash,
        )

    return run_in_transaction(request, run)


@router.post("/resumes/{resume_id}/confirm")
def confirm_resume(
    request: Request,
    resume_id: UUID,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
    body: ResumeConfirm = _CONFIRM_BODY,
) -> Response:
    key = require_p3_idempotency_key(idempotency_key)
    _ = body
    operation = f"resumes.confirm:{resume_id}"
    request_hash = idem.request_hash(
        method="POST",
        operation=operation,
        path_params={"resume_id": str(resume_id)},
        body={},
    )

    def run(session: Session) -> tuple[int, dict[str, Any]]:
        return service.confirm_resume(
            session,
            owner_id=_owner(request),
            resume_id=resume_id,
            idempotency_key=key,
            request_hash_value=request_hash,
        )

    return run_in_transaction(request, run)


@router.get("/resumes")
def list_resumes(
    request: Request,
    career_pack_id: UUID | None = None,
    status: Literal["draft", "confirmed", "superseded"] | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Response:
    def run(session: Session) -> tuple[int, dict[str, Any]]:
        payload = service.list_resumes(
            session,
            owner_id=_owner(request),
            career_pack_id=career_pack_id,
            status=status,
            limit=limit,
            offset=offset,
        )
        return 200, payload

    return run_in_transaction(request, run)


@router.get("/resumes/{resume_id}")
def get_resume(
    request: Request,
    resume_id: UUID,
    include_freshness: bool = True,
) -> Response:
    def run(session: Session) -> tuple[int, dict[str, Any]]:
        payload = service.get_resume_detail(
            session,
            owner_id=_owner(request),
            resume_id=resume_id,
            include_freshness=include_freshness,
        )
        return 200, payload

    return run_in_transaction(request, run)


@router.get("/resumes/{resume_id}/print")
def get_resume_print(
    request: Request,
    resume_id: UUID,
) -> Response:
    def run(session: Session) -> tuple[int, dict[str, Any]]:
        payload = service.get_resume_print_document(
            session, owner_id=_owner(request), resume_id=resume_id
        )
        return 200, payload

    return run_in_transaction(request, run)


@router.get("/resumes/{resume_id}/export")
def export_resume(
    request: Request,
    resume_id: UUID,
    format: Literal["markdown"] = "markdown",
) -> Response:
    _ = format
    engine = request.app.state.engine
    with Session(engine) as session:
        with session.begin():
            filename, markdown = service.export_resume_markdown(
                session, owner_id=_owner(request), resume_id=resume_id
            )
    return Response(
        content=markdown,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
