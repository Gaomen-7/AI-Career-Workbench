"""P2-T5 Audit service (API R2.3 §6.1/§6.2; Schema R2.2 §4).

Creation flow: read-only validation + deterministic Fixture provider output
outside the write transaction -> single write transaction (project row lock,
version allocation max+1, manifest/fingerprint from locked state, Audit +
links same transaction, parent supersede rules, idempotency ledger).
Provider exceptions persist a status=failed version with output_json=NULL and
still return 201.
"""

import hashlib
import json
from datetime import UTC, datetime
from typing import Any, Final
from uuid import UUID

from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.domain.p2.entities import (
    AuditEvidenceLink,
    EngineeringEvidence,
    GitSnapshot,
    ProjectAudit,
)
from app.domain.p2.enums import AuditStatus
from app.domain.project.entities import ProjectRepository
from app.domain.project.enums import ProjectStatus
from app.repositories import idempotency as idempotency_repo
from app.repositories import projects as projects_repo
from app.repositories.idempotency import (
    OP_AUDITS_CONFIRM,
    OP_PROJECTS_CREATE_AUDIT,
    normalize_operation,
)
from app.services import fixture_provider
from app.services.projects import (
    IdempotencyConflictError,
    ProjectArchivedError,
    ProjectNotFoundError,
    _execute_idempotent,
)

MAX_CLAIM_TEXT: Final = 100000


class AuditNotFoundError(AppError):
    def __init__(self) -> None:
        super().__init__("audit_not_found", "Audit not found", 404)


class AuditNotConfirmableError(AppError):
    def __init__(self) -> None:
        super().__init__("audit_not_confirmable", "Audit is not in review_required state", 409)


class AuditAlreadyConfirmedError(AppError):
    def __init__(self) -> None:
        super().__init__("audit_already_confirmed", "Audit is already confirmed", 409)


def _now() -> datetime:
    return datetime.now(UTC)


def _cross_project_error() -> AppError:
    return AppError(
        "cross_project_reference", "Reference is outside this project", 422
    )


def _audit_payload(audit: ProjectAudit) -> dict[str, Any]:
    return {
        "id": str(audit.id),
        "project_id": str(audit.project_id),
        "version_number": audit.version_number,
        "parent_audit_id": (
            str(audit.parent_audit_id) if audit.parent_audit_id is not None else None
        ),
        "status": audit.status,
        "provider_name": audit.provider_name,
        "provider_version": audit.provider_version,
        "template_version": audit.template_version,
        "input_manifest_json": audit.input_manifest_json,
        "input_fingerprint": audit.input_fingerprint,
        "output_json": audit.output_json,
        "generated_at": audit.generated_at.isoformat() if audit.generated_at else None,
        "confirmed_at": audit.confirmed_at.isoformat() if audit.confirmed_at else None,
        "created_at": audit.created_at.isoformat(),
        "updated_at": audit.updated_at.isoformat(),
    }


def _load_input_evidences(
    session: Session, project_id: UUID, evidence_ids: list[UUID]
) -> list[EngineeringEvidence]:
    unique_ids = sorted({str(eid) for eid in evidence_ids})
    if not unique_ids:
        return []
    rows = list(
        session.scalars(
            select(EngineeringEvidence).where(
                EngineeringEvidence.id.in_([UUID(eid) for eid in unique_ids])
            )
        )
    )
    if len(rows) != len(unique_ids):
        raise _cross_project_error()
    for row in rows:
        if row.project_id != project_id:
            raise _cross_project_error()
    rows.sort(key=lambda row: str(row.id))
    return rows


def _load_parent(
    session: Session, project_id: UUID, parent_audit_id: UUID | None
) -> ProjectAudit | None:
    if parent_audit_id is None:
        return None
    parent = session.get(ProjectAudit, parent_audit_id)
    if parent is None or parent.project_id != project_id:
        raise _cross_project_error()
    return parent


def build_input_manifest(
    session: Session,
    project: Any,
    evidences: list[EngineeringEvidence],
    generated_at: datetime,
) -> dict[str, Any]:
    project_id: UUID = project.id
    repo_ids = sorted(
        str(rid)
        for rid in session.scalars(
            select(ProjectRepository.repository_id).where(
                ProjectRepository.project_id == project_id
            )
        )
    )
    snapshot_refs: list[dict[str, str]] = []
    if repo_ids:
        snapshots = session.scalars(
            select(GitSnapshot)
            .where(GitSnapshot.repository_id.in_([UUID(rid) for rid in repo_ids]))
            .order_by(GitSnapshot.repository_id, GitSnapshot.created_at, GitSnapshot.id)
        )
        snapshot_refs = [
            {"snapshot_id": str(snap.id), "commit_sha": snap.commit_sha}
            for snap in snapshots
        ]
    evidence_ids = sorted(str(ev.id) for ev in evidences)
    hashes = {str(ev.id): ev.content_hash for ev in evidences}
    return {
        "project_id": str(project.id),
        "project_updated_at": project.updated_at.isoformat(),
        "repository_ids": repo_ids,
        "snapshot_refs": snapshot_refs,
        "evidence_ids": evidence_ids,
        "evidence_content_hashes": hashes,
        "provider_name": fixture_provider.PROVIDER_NAME,
        "provider_version": fixture_provider.PROVIDER_VERSION,
        "template_version": fixture_provider.TEMPLATE_VERSION,
        "generated_at": generated_at.isoformat(),
    }


def compute_input_fingerprint(manifest: dict[str, Any]) -> str:
    canonical = json.dumps(
        manifest, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def create_audit(
    engine: Engine,
    project_id: UUID,
    evidence_ids: list[UUID],
    parent_audit_id: UUID | None,
    *,
    idempotency_key: str,
    request_hash: str,
) -> tuple[int, dict[str, Any]]:
    normalized = normalize_operation(OP_PROJECTS_CREATE_AUDIT, project_id)
    with Session(engine) as session:
        # Idempotency replay pre-check (before provider/reads).
        record_row = idempotency_repo.get_record(session, normalized, idempotency_key)
        if record_row is not None:
            if record_row.request_hash != request_hash:
                raise IdempotencyConflictError()
            return record_row.response_status, record_row.response_json
        project = projects_repo.get_project(session, project_id)
        if project is None:
            raise ProjectNotFoundError()
        evidences = _load_input_evidences(session, project_id, evidence_ids)
        _load_parent(session, project_id, parent_audit_id)
        if project.status == ProjectStatus.ARCHIVED.value:
            raise ProjectArchivedError()
        try:
            output = fixture_provider.generate_fixture_output(evidences)
            fixture_failed = False
        except Exception:
            output = None
            fixture_failed = True

    with Session(engine) as session:
        with session.begin():

            def write() -> tuple[int, dict[str, Any], UUID]:
                current = projects_repo.lock_project_for_update(session, project_id)
                if current is None:
                    raise ProjectNotFoundError()
                rows = _load_input_evidences(session, project_id, evidence_ids)
                parent = _load_parent(session, project_id, parent_audit_id)
                if current.status == ProjectStatus.ARCHIVED.value:
                    raise ProjectArchivedError()
                now = _now()
                manifest = build_input_manifest(session, current, rows, now)
                fingerprint = compute_input_fingerprint(manifest)
                max_version = session.scalar(
                    select(func.max(ProjectAudit.version_number)).where(
                        ProjectAudit.project_id == project_id
                    )
                )
                version_number = int(max_version or 0) + 1
                audit = ProjectAudit(
                    project_id=project_id,
                    version_number=version_number,
                    parent_audit_id=parent_audit_id,
                    status=(
                        AuditStatus.FAILED.value
                        if fixture_failed
                        else AuditStatus.REVIEW_REQUIRED.value
                    ),
                    provider_name=fixture_provider.PROVIDER_NAME,
                    provider_version=fixture_provider.PROVIDER_VERSION,
                    template_version=fixture_provider.TEMPLATE_VERSION,
                    input_manifest_json=manifest,
                    input_fingerprint=fingerprint,
                    output_json=output,
                    generated_at=None if fixture_failed else now,
                    confirmed_at=None,
                    created_at=now,
                    updated_at=now,
                )
                session.add(audit)
                session.flush()
                if output is not None and not fixture_failed:
                    link_rows = fixture_provider.links_from_output(output)
                    try:
                        fixture_provider.validate_audit_links(
                            output, {str(row.id) for row in rows}
                        )
                    except ValueError as exc:
                        raise AppError(
                            "internal_error", "Audit link consistency failed", 500
                        ) from exc
                    known_ids = {str(row.id) for row in rows}
                    for link in link_rows:
                        if link["evidence_id"] not in known_ids:
                            raise AppError(
                                "internal_error", "Audit link references unknown evidence", 500
                            )
                        session.add(
                            AuditEvidenceLink(
                                audit_id=audit.id,
                                evidence_id=UUID(link["evidence_id"]),
                                link_role=link["link_role"],
                                claim_key=link["claim_key"],
                                created_at=now,
                            )
                        )
                    session.flush()
                if parent is not None and parent.status == AuditStatus.REVIEW_REQUIRED.value:
                    parent.status = AuditStatus.SUPERSEDED.value
                    parent.updated_at = now
                    session.flush()
                return 201, _audit_payload(audit), project_id

            return _execute_idempotent(
                session,
                operation=OP_PROJECTS_CREATE_AUDIT,
                resource_id=project_id,
                resource_type="project",
                idempotency_key=idempotency_key,
                request_hash=request_hash,
                write=write,
            )


def confirm_audit(
    session: Session,
    audit_id: UUID,
    *,
    idempotency_key: str,
    request_hash: str,
) -> tuple[int, dict[str, Any]]:
    def write() -> tuple[int, dict[str, Any], UUID]:
        initial = session.get(ProjectAudit, audit_id)
        if initial is None:
            raise AuditNotFoundError()
        project = projects_repo.lock_project_for_update(session, initial.project_id)
        if project is None:
            raise ProjectNotFoundError()
        if project.status == ProjectStatus.ARCHIVED.value:
            raise ProjectArchivedError()
        audit = session.scalars(
            select(ProjectAudit)
            .where(ProjectAudit.id == audit_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        ).one_or_none()
        if audit is None:
            raise AuditNotFoundError()
        if audit.status == AuditStatus.CONFIRMED.value:
            raise AuditAlreadyConfirmedError()
        if audit.status != AuditStatus.REVIEW_REQUIRED.value:
            raise AuditNotConfirmableError()
        now = _now()
        audit.status = AuditStatus.CONFIRMED.value
        audit.confirmed_at = now
        audit.updated_at = now
        if audit.parent_audit_id is not None:
            parent = session.scalars(
                select(ProjectAudit)
                .where(ProjectAudit.id == audit.parent_audit_id)
                .with_for_update()
                .execution_options(populate_existing=True)
            ).one_or_none()
            if parent is not None and parent.status == AuditStatus.CONFIRMED.value:
                parent.status = AuditStatus.SUPERSEDED.value
                parent.updated_at = now
        session.flush()
        return 200, _audit_payload(audit), audit_id

    return _execute_idempotent(
        session,
        operation=OP_AUDITS_CONFIRM,
        resource_id=audit_id,
        resource_type="audit",
        idempotency_key=idempotency_key,
        request_hash=request_hash,
        write=write,
    )


def get_audit_detail(session: Session, audit_id: UUID) -> dict[str, Any]:
    audit = session.get(ProjectAudit, audit_id)
    if audit is None:
        raise AuditNotFoundError()
    return _audit_payload(audit)


def list_audits(
    session: Session, project_id: UUID, *, limit: int = 50, offset: int = 0
) -> dict[str, Any]:
    if projects_repo.get_project(session, project_id) is None:
        raise ProjectNotFoundError()
    stmt = (
        select(ProjectAudit)
        .where(ProjectAudit.project_id == project_id)
        .order_by(ProjectAudit.created_at.desc(), ProjectAudit.id)
        .limit(limit)
        .offset(offset)
    )
    items = [_audit_payload(audit) for audit in session.scalars(stmt)]
    return {"items": items, "limit": limit, "offset": offset}
