"""P2-T4 Evidence service: public declarations, reads and internal channels.

Public HTTP endpoints only create user_declared (POST /projects/{id}/evidence)
and user_uploaded (uploads service). Internal service functions create
git_metadata / system_verified in the system trust domain; agent_reported is
created ONLY via the in-process AgentReportIntakeService (no HTTP route).
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import AppError
from app.domain.p2.entities import EngineeringEvidence
from app.domain.p2.enums import EvidenceSourceType, EvidenceType, VerificationStatus
from app.domain.project.entities import ProjectRepository
from app.domain.project.enums import ProjectStatus
from app.repositories import projects as projects_repo
from app.repositories import snapshots as snapshots_repo
from app.repositories.idempotency import OP_PROJECTS_CREATE_EVIDENCE
from app.services.evidence_rules import (
    evidence_payload,
    validate_locator_json,
    validation_error,
)
from app.services.projects import (
    ProjectArchivedError,
    ProjectNotFoundError,
    _execute_idempotent,
)
from app.services.uploads import store_evidence_content

_EVIDENCE_TYPE_VALUES = frozenset(member.value for member in EvidenceType)
_CROSS_PROJECT_MESSAGE = "Reference is outside this project"


class EvidenceNotFoundError(AppError):
    def __init__(self) -> None:
        super().__init__("evidence_not_found", "Evidence not found", 404)


def _cross_project_error() -> AppError:
    return AppError("cross_project_reference", _CROSS_PROJECT_MESSAGE, 422)


@dataclass(frozen=True)
class EvidenceDeclaration:
    evidence_type: str
    title: str
    description: str | None
    source_reference: str
    locator_json: dict[str, Any]
    repository_id: UUID | None = None
    snapshot_id: UUID | None = None
    commit_sha: str | None = None


def _validate_references(
    session: Session,
    project_id: UUID,
    *,
    repository_id: UUID | None,
    snapshot_id: UUID | None,
    commit_sha: str | None,
) -> None:
    """Cross-project reference checks. Runs before the archived gate
    (frozen order: 422 cross_project_reference, then 409 project_archived)."""
    linked = set(
        session.scalars(
            select(ProjectRepository.repository_id).where(
                ProjectRepository.project_id == project_id
            )
        )
    )
    if repository_id is not None and repository_id not in linked:
        raise _cross_project_error()
    if snapshot_id is not None:
        snapshot = snapshots_repo.get_snapshot(session, snapshot_id)
        if snapshot is None:
            raise _cross_project_error()
        if snapshot.repository_id not in linked:
            raise _cross_project_error()
        if repository_id is not None and snapshot.repository_id != repository_id:
            raise _cross_project_error()
        if commit_sha is not None and snapshot.commit_sha != commit_sha:
            raise _cross_project_error()


def _lock_and_check_writable(session: Session, project_id: UUID) -> None:
    project = projects_repo.lock_project_for_update(session, project_id)
    if project is None:
        raise ProjectNotFoundError()
    if project.status == ProjectStatus.ARCHIVED.value:
        raise ProjectArchivedError()


def create_declaration(
    session: Session,
    project_id: UUID,
    data: EvidenceDeclaration,
    *,
    idempotency_key: str,
    request_hash: str,
) -> tuple[int, dict[str, Any]]:
    """Public POST /projects/{id}/evidence: fixed user_declared/unverified."""
    if data.evidence_type not in _EVIDENCE_TYPE_VALUES:
        raise validation_error()
    if not (1 <= len(data.title) <= 300):
        raise validation_error()
    if data.locator_json is not None:
        validate_locator_json(data.locator_json)

    def write() -> tuple[int, dict[str, Any], UUID]:
        project = projects_repo.lock_project_for_update(session, project_id)
        if project is None:
            raise ProjectNotFoundError()
        _validate_references(
            session,
            project_id,
            repository_id=data.repository_id,
            snapshot_id=data.snapshot_id,
            commit_sha=data.commit_sha,
        )
        if project.status == ProjectStatus.ARCHIVED.value:
            raise ProjectArchivedError()
        now = datetime.now(UTC)
        evidence = EngineeringEvidence(
            project_id=project_id,
            repository_id=data.repository_id,
            snapshot_id=data.snapshot_id,
            commit_sha=data.commit_sha,
            source_type=EvidenceSourceType.USER_DECLARED.value,
            evidence_type=data.evidence_type,
            title=data.title,
            description=data.description,
            source_reference=data.source_reference,
            locator_json=dict(data.locator_json or {}),
            content_hash=None,
            verification_status=VerificationStatus.UNVERIFIED.value,
            verification_json=None,
            created_by="local_user",
            created_at=now,
            updated_at=now,
        )
        session.add(evidence)
        session.flush()
        return 201, evidence_payload(evidence), project_id

    return _execute_idempotent(
        session,
        operation=OP_PROJECTS_CREATE_EVIDENCE,
        resource_id=project_id,
        resource_type="project",
        idempotency_key=idempotency_key,
        request_hash=request_hash,
        write=write,
    )


def _verification_record_required() -> AppError:
    return AppError(
        "verification_record_required", "A complete verification record is required", 422
    )


def _require_record_fields(record: dict[str, Any] | None, fields: tuple[str, ...]) -> None:
    if not isinstance(record, dict):
        raise _verification_record_required()
    for field in fields:
        value = record.get(field)
        if value is None or (isinstance(value, str) and value.strip() == ""):
            raise _verification_record_required()


def create_git_metadata_evidence(
    session: Session,
    project_id: UUID,
    *,
    evidence_type: str,
    title: str,
    description: str | None,
    source_reference: str,
    locator_json: dict[str, Any],
    verification_json: dict[str, Any] | None,
    repository_id: UUID | None = None,
    snapshot_id: UUID | None = None,
    commit_sha: str | None = None,
) -> dict[str, Any]:
    """Internal Snapshot-service path: git_metadata starts source_checked
    with an actual source-check record (Schema R2.2 §3.1)."""
    if evidence_type not in _EVIDENCE_TYPE_VALUES or not (1 <= len(title) <= 300):
        raise validation_error()
    _require_record_fields(
        verification_json, ("check_action", "checked_at", "tool", "result")
    )
    if snapshot_id is None:
        raise validation_error()
    project = projects_repo.lock_project_for_update(session, project_id)
    if project is None:
        raise ProjectNotFoundError()
    _validate_references(
        session,
        project_id,
        repository_id=repository_id,
        snapshot_id=snapshot_id,
        commit_sha=commit_sha,
    )
    if project.status == ProjectStatus.ARCHIVED.value:
        raise ProjectArchivedError()
    snapshot = snapshots_repo.get_snapshot(session, snapshot_id)
    assert snapshot is not None
    now = datetime.now(UTC)
    evidence = EngineeringEvidence(
        project_id=project_id,
        repository_id=repository_id if repository_id is not None else snapshot.repository_id,
        snapshot_id=snapshot_id,
        commit_sha=commit_sha if commit_sha is not None else snapshot.commit_sha,
        source_type=EvidenceSourceType.GIT_METADATA.value,
        evidence_type=evidence_type,
        title=title,
        description=description,
        source_reference=source_reference,
        locator_json=dict(locator_json),
        content_hash=None,
        verification_status=VerificationStatus.SOURCE_CHECKED.value,
        verification_json=dict(verification_json or {}),
        created_by="system",
        created_at=now,
        updated_at=now,
    )
    session.add(evidence)
    session.flush()
    return evidence_payload(evidence)


def create_system_verified_evidence(
    session: Session,
    project_id: UUID,
    *,
    evidence_type: str,
    title: str,
    description: str | None,
    source_reference: str,
    locator_json: dict[str, Any],
    verification_json: dict[str, Any] | None,
    content_hash: str | None = None,
) -> dict[str, Any]:
    """Internal system-verification service path: system_verified requires a
    complete verification record (action/verified_at/tool/tool_version/input/result)."""
    if evidence_type not in _EVIDENCE_TYPE_VALUES or not (1 <= len(title) <= 300):
        raise validation_error()
    _require_record_fields(
        verification_json,
        ("action", "verified_at", "tool", "tool_version", "input", "result"),
    )
    project = projects_repo.lock_project_for_update(session, project_id)
    if project is None:
        raise ProjectNotFoundError()
    if project.status == ProjectStatus.ARCHIVED.value:
        raise ProjectArchivedError()
    now = datetime.now(UTC)
    evidence = EngineeringEvidence(
        project_id=project_id,
        source_type=EvidenceSourceType.SYSTEM_VERIFIED.value,
        evidence_type=evidence_type,
        title=title,
        description=description,
        source_reference=source_reference,
        locator_json=dict(locator_json),
        content_hash=content_hash,
        verification_status=VerificationStatus.SYSTEM_VERIFIED.value,
        verification_json=dict(verification_json or {}),
        created_by="system",
        created_at=now,
        updated_at=now,
    )
    session.add(evidence)
    session.flush()
    return evidence_payload(evidence)


def get_evidence_detail(session: Session, evidence_id: UUID) -> dict[str, Any]:
    evidence = session.get(EngineeringEvidence, evidence_id)
    if evidence is None:
        raise EvidenceNotFoundError()
    return evidence_payload(evidence)


def list_evidence(
    session: Session,
    project_id: UUID,
    *,
    source_type: str | None = None,
    evidence_type: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any]:
    if projects_repo.get_project(session, project_id) is None:
        raise ProjectNotFoundError()
    stmt = select(EngineeringEvidence).where(EngineeringEvidence.project_id == project_id)
    if source_type is not None:
        stmt = stmt.where(EngineeringEvidence.source_type == source_type)
    if evidence_type is not None:
        stmt = stmt.where(EngineeringEvidence.evidence_type == evidence_type)
    stmt = (
        stmt.order_by(EngineeringEvidence.created_at.desc(), EngineeringEvidence.id)
        .limit(limit)
        .offset(offset)
    )
    items = [evidence_payload(row) for row in session.scalars(stmt)]
    return {"items": items, "limit": limit, "offset": offset}


class AgentReportIntakeService:
    """In-process Agent report channel (API R2.3 §5.4). No HTTP route exists.
    Server-side provenance identity is supplied by the trusted orchestrator;
    the report body is untrusted DATA stored through the same controlled
    content storage. Initial status is fixed unverified and never
    auto-upgrades to system_verified."""

    def __init__(self, engine: Engine, settings: Settings) -> None:
        self._engine = engine
        self._settings = settings

    def create_agent_report(
        self,
        project_id: UUID,
        *,
        evidence_type: str,
        title: str,
        report_body: str,
        agent_integration_id: str,
        agent_name: str,
        agent_run_id: str,
        description: str | None = None,
        locator_json: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        if evidence_type not in _EVIDENCE_TYPE_VALUES:
            raise validation_error()
        if not (1 <= len(title) <= 300):
            raise validation_error()
        if not isinstance(report_body, str):
            raise validation_error()
        for value in (agent_integration_id, agent_name, agent_run_id):
            if not isinstance(value, str) or value.strip() == "":
                raise validation_error()
        locator = validate_locator_json(locator_json) if locator_json is not None else None
        data = report_body.encode("utf-8")
        if len(data) > self._settings.p2_upload_max_file_bytes:
            raise AppError("upload_too_large", "Report exceeds 10 MiB limit", 422)
        _status, payload = store_evidence_content(
            self._engine,
            self._settings,
            project_id,
            data,
            evidence_type=evidence_type,
            title=title,
            description=description,
            locator_client=locator,
            display_filename="agent-report.txt",
            locator_extra={
                "agent_integration_id": agent_integration_id,
                "agent_name": agent_name,
                "agent_run_id": agent_run_id,
            },
            source_type=EvidenceSourceType.AGENT_REPORTED.value,
            verification_status=VerificationStatus.UNVERIFIED.value,
            verification_json=None,
            created_by="agent_service",
            idempotency_key=None,
            request_hash=None,
        )
        return payload


__all__ = [
    "AgentReportIntakeService",
    "EvidenceDeclaration",
    "EvidenceNotFoundError",
    "create_declaration",
    "create_git_metadata_evidence",
    "create_system_verified_evidence",
    "get_evidence_detail",
    "list_evidence",
]
