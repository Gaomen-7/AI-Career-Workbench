"""P2-T5 Dossier HTTP endpoint (API R2.3 §6.3)."""

from uuid import UUID

from fastapi import APIRouter, Request, Response
from sqlalchemy.orm import Session

from app.services import dossier as service

router = APIRouter(prefix="/api/v1", tags=["dossier"])


@router.get("/projects/{project_id}/dossier")
def get_dossier(request: Request, project_id: UUID) -> Response:
    raw: bytes
    with Session(request.app.state.engine) as session:
        with session.begin():
            raw = service.build_dossier(
                session, request.app.state.settings, project_id
            )
    return Response(content=raw, media_type="application/json")
