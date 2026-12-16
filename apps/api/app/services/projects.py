"""P2-T1 Project Foundation service layer (R2 §3–§7; authorization scope).

Orchestrates project CRUD (archive-only lifecycle), repository registry
registration and project↔repository associations on top of the repository
primitives. Responsibilities enforced HERE (R2 §9.4):
- Archived read-only rules (explicit archive/reactivation via metadata
  PATCH; reactivation is the only write allowed on an archived project);
- link/unlink never touch projects.updated_at;
- workspace path security: fail-closed root, canonical resolution and
  component-level boundary checks before any registry write;
- idempotency: reuse of the P1 ledger (same-transaction record insert,
  replay on identical request hash, 409 on key reuse with a different
  hash, concurrent unique-conflict replay via SAVEPOINT rollback).

T1 does NOT read Git objects and implements no snapshot/evidence/audit or
/repositories/discover (T2–T5). Error messages never expose local absolute
paths (API contract §6).
"""

import hashlib
import json
from collections.abc import Callable, Mapping
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import AppError
from app.domain.project.entities import GitRepository, Project, ProjectRepository
from app.domain.project.enums import ProjectStatus
from app.domain.project.schemas import (
    P2ResourceType,
    ProjectCreate,
    ProjectIdempotencyRecordIn,
    RepositoryRegister,
)
from app.domain.project.validators import (
    MAX_REPOSITORY_NAME_LENGTH,
    NAME_TOO_LONG,
    PathValidationError,
    resolve_workspace_root,
    validate_repository_path,
)
from app.repositories import UNSET, VersionConflictError, _UnsetType, constraint_name
from app.repositories import git_repositories as git_repositories_repo
from app.repositories import idempotency as idempotency_repo
from app.repositories import project_repositories as assoc_repo
from app.repositories import projects as projects_repo
from app.repositories.idempotency import (
    OP_PROJECTS_CREATE,
    OP_PROJECTS_LINK_REPOSITORY,
    OP_PROJECTS_UNLINK_REPOSITORY,
    OP_PROJECTS_UPDATE,
    OP_REPOSITORIES_REGISTER,
    normalize_operation,
)

# ---------------------------------------------------------------------------
# Service errors (mapped to the unified {code, message, request_id} shape)
# ---------------------------------------------------------------------------


class ProjectNotFoundError(AppError):
    def __init__(self) -> None:
        super().__init__("project_not_found", "Project not found", 404)


class RepositoryNotFoundError(AppError):
    def __init__(self) -> None:
        super().__init__("repository_not_found", "Repository not found", 404)


class AssociationNotFoundError(AppError):
    def __init__(self) -> None:
        super().__init__("association_not_found", "Project/repository association not found", 404)


class ProjectArchivedError(AppError):
    def __init__(self) -> None:
        super().__init__(
            "project_archived",
            "Project is archived and read-only; reactivate explicitly before writing",
            409,
        )


class VersionConflictAppError(AppError):
    def __init__(self) -> None:
        super().__init__("version_conflict", "expected_updated_at is stale", 409)


class IdempotencyConflictError(AppError):
    def __init__(self) -> None:
        super().__init__(
            "idempotency_conflict",
            "Idempotency-Key reused with a different request payload",
            409,
        )


class IdempotencyKeyRequiredError(AppError):
    def __init__(self) -> None:
        super().__init__(
            "idempotency_key_required", "Stateful requests require an Idempotency-Key header", 400
        )


class WorkspaceRootUnavailableError(AppError):
    def __init__(self) -> None:
        super().__init__(
            "workspace_root_unavailable",
            "Repository registration is unavailable: workspace root missing or invalid",
            503,
        )


class PathValidationAppError(AppError):
    """422 with stable violation codes only — never local path text."""

    def __init__(self, codes: tuple[str, ...]) -> None:
        super().__init__("path_validation_failed", "; ".join(codes), 422)


# ---------------------------------------------------------------------------
# Request hash / payload serialization (T1 interim conventions, P2-T0 freeze
# pending; canonical JSON mirrors the P1 normalize_metadata_json style)
# ---------------------------------------------------------------------------


def compute_request_hash(payload: Mapping[str, Any]) -> str:
    """SHA-256 over canonical JSON (sorted keys, compact separators,
    ensure_ascii=False, UUID/datetime via str). Covers path parameters and
    the full request body; used for idempotent replay identity."""
    canonical = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _project_payload(project: Project) -> dict[str, Any]:
    return {
        "id": str(project.id),
        "name": project.name,
        "goal": project.goal,
        "description": project.description,
        "tech_stack": project.tech_stack,
        "status": project.status,
        "created_at": project.created_at.isoformat(),
        "updated_at": project.updated_at.isoformat(),
    }


def _repository_payload(repository: GitRepository) -> dict[str, Any]:
    return {
        "id": str(repository.id),
        "name": repository.name,
        "path_normalized": repository.path_normalized,
        "availability_status": repository.availability_status,
        "created_at": repository.created_at.isoformat(),
        "updated_at": repository.updated_at.isoformat(),
    }


def _association_payload(association: ProjectRepository) -> dict[str, Any]:
    return {
        "id": str(association.id),
        "project_id": str(association.project_id),
        "repository_id": str(association.repository_id),
        "created_at": association.created_at.isoformat(),
    }


# ---------------------------------------------------------------------------
# Idempotent write orchestration (P1 ledger reuse, R2 §6)
# ---------------------------------------------------------------------------


def _execute_idempotent(
    session: Session,
    *,
    operation: str,
    resource_id: UUID | None,
    resource_type: P2ResourceType,
    idempotency_key: str,
    request_hash: str,
    write: Callable[[], tuple[int, dict[str, Any], UUID]],
) -> tuple[int, dict[str, Any]]:
    """Replay-or-write against the P1 idempotency ledger.

    The business write and the ledger insert share ONE SAVEPOINT: a
    concurrent (operation, key) unique conflict rolls back both, then the
    committed winner's stored response is replayed (or 409 on hash
    mismatch). No orphan business rows, no second idempotency system.
    """
    normalized = normalize_operation(operation, resource_id)
    existing = idempotency_repo.get_record(session, normalized, idempotency_key)
    if existing is not None:
        if existing.request_hash != request_hash:
            raise IdempotencyConflictError()
        return existing.response_status, existing.response_json
    try:
        with session.begin_nested():
            status, payload, record_resource_id = write()
            idempotency_repo.insert_record(
                session,
                ProjectIdempotencyRecordIn(
                    operation=normalized,
                    idempotency_key=idempotency_key,
                    request_hash=request_hash,
                    resource_type=resource_type,
                    resource_id=record_resource_id,
                    response_status=status,
                    response_json=payload,
                ),
            )
    except IntegrityError as exc:
        if constraint_name(exc) == "uq_idempotency_operation_key":
            winner = idempotency_repo.get_record(session, normalized, idempotency_key)
            if winner is not None:
                if winner.request_hash != request_hash:
                    raise IdempotencyConflictError() from exc
                return winner.response_status, winner.response_json
        raise
    return status, payload


# ---------------------------------------------------------------------------
# Project writes
# ---------------------------------------------------------------------------


def create_project(
    session: Session,
    data: ProjectCreate,
    *,
    idempotency_key: str,
    request_hash: str,
) -> tuple[int, dict[str, Any]]:
    def write() -> tuple[int, dict[str, Any], UUID]:
        project = projects_repo.create_project(session, data)
        return 201, _project_payload(project), project.id

    return _execute_idempotent(
        session,
        operation=OP_PROJECTS_CREATE,
        resource_id=None,
        resource_type="project",
        idempotency_key=idempotency_key,
        request_hash=request_hash,
        write=write,
    )


def update_project(
    session: Session,
    project_id: UUID,
    *,
    expected_updated_at: datetime,
    idempotency_key: str,
    request_hash: str,
    name: str | _UnsetType = UNSET,
    goal: str | None | _UnsetType = UNSET,
    description: str | None | _UnsetType = UNSET,
    tech_stack: list[str] | _UnsetType = UNSET,
    status: ProjectStatus | _UnsetType = UNSET,
) -> tuple[int, dict[str, Any]]:
    """Metadata PATCH with optimistic concurrency (R2 §7.1) and archived
    read-only rules (R2 §5). On an archived project the ONLY accepted write
    is a pure reactivation (status=active, no other metadata fields);
    archive/reactivation refresh updated_at via the PATCH channel."""

    def write() -> tuple[int, dict[str, Any], UUID]:
        project = projects_repo.lock_project_for_update(session, project_id)
        if project is None:
            raise ProjectNotFoundError()
        if project.status == ProjectStatus.ARCHIVED.value:
            reactivation_only = (
                isinstance(status, ProjectStatus)
                and status is ProjectStatus.ACTIVE
                and isinstance(name, _UnsetType)
                and isinstance(goal, _UnsetType)
                and isinstance(description, _UnsetType)
                and isinstance(tech_stack, _UnsetType)
            )
            if not reactivation_only:
                raise ProjectArchivedError()
        try:
            updated = projects_repo.update_project_metadata(
                session,
                project_id,
                expected_updated_at,
                name=name,
                goal=goal,
                description=description,
                tech_stack=tech_stack,
                status=status,
            )
        except VersionConflictError as exc:
            raise VersionConflictAppError() from exc
        return 200, _project_payload(updated), project_id

    return _execute_idempotent(
        session,
        operation=OP_PROJECTS_UPDATE,
        resource_id=project_id,
        resource_type="project",
        idempotency_key=idempotency_key,
        request_hash=request_hash,
        write=write,
    )


# ---------------------------------------------------------------------------
# Association writes
# ---------------------------------------------------------------------------


def link_repository(
    session: Session,
    project_id: UUID,
    repository_id: UUID,
    *,
    idempotency_key: str,
    request_hash: str,
) -> tuple[int, dict[str, Any]]:
    """Link preconditions (R2 §3.3): project exists, repository exists,
    project active, no duplicate (duplicate returns the existing row).
    Never touches projects.updated_at (R2 §7.1).

    Concurrency (remediation Issue A): the status check runs under the SAME
    SELECT FOR UPDATE row lock (populate_existing refresh) that archive
    uses, in this same transaction. Archive and link therefore serialize
    on the projects row: an archive committed first makes this link fail
    with project_archived — no association write can land after a
    completed archive."""

    def write() -> tuple[int, dict[str, Any], UUID]:
        project = projects_repo.lock_project_for_update(session, project_id)
        if project is None:
            raise ProjectNotFoundError()
        if project.status != ProjectStatus.ACTIVE.value:
            raise ProjectArchivedError()
        repository = git_repositories_repo.get_repository(session, repository_id)
        if repository is None:
            raise RepositoryNotFoundError()
        association, created = assoc_repo.link_repository(session, project_id, repository_id)
        return (201 if created else 200), _association_payload(association), project_id

    return _execute_idempotent(
        session,
        operation=OP_PROJECTS_LINK_REPOSITORY,
        resource_id=project_id,
        resource_type="project",
        idempotency_key=idempotency_key,
        request_hash=request_hash,
        write=write,
    )


def unlink_repository(
    session: Session,
    project_id: UUID,
    repository_id: UUID,
    *,
    idempotency_key: str,
    request_hash: str,
) -> tuple[int, dict[str, Any]]:
    """Unlink = physical delete of the association row only (R2 Q4).
    Archived projects reject unlink (reactivate first, R2 §5). Never
    touches projects.updated_at or the repository record.

    Concurrency (remediation Issue A): same SELECT FOR UPDATE row lock as
    archive/link, status check and delete in one transaction — archive
    and unlink serialize on the projects row."""

    def write() -> tuple[int, dict[str, Any], UUID]:
        project = projects_repo.lock_project_for_update(session, project_id)
        if project is None:
            raise ProjectNotFoundError()
        if project.status != ProjectStatus.ACTIVE.value:
            raise ProjectArchivedError()
        if assoc_repo.get_association(session, project_id, repository_id) is None:
            raise AssociationNotFoundError()
        assoc_repo.unlink_repository(session, project_id, repository_id)
        return 204, {}, project_id

    return _execute_idempotent(
        session,
        operation=OP_PROJECTS_UNLINK_REPOSITORY,
        resource_id=project_id,
        resource_type="project",
        idempotency_key=idempotency_key,
        request_hash=request_hash,
        write=write,
    )


# ---------------------------------------------------------------------------
# Repository registry writes
# ---------------------------------------------------------------------------


def register_repository(
    session: Session,
    settings: Settings,
    data: RepositoryRegister,
    *,
    idempotency_key: str,
    request_hash: str,
) -> tuple[int, dict[str, Any]]:
    """Register a local repository by raw client path (R2 §3.2/§4).

    Fail-closed root resolution first; then T1 path validation (canonical
    resolution, component-level boundary, existence, directory type).
    Identity = str(resolved path); duplicate identity returns the existing
    record. No Git object is read (T2 verifies Git validity).
    """
    root = resolve_workspace_root(settings.p2_workspace_root)
    if root is None:
        raise WorkspaceRootUnavailableError()
    try:
        resolved = validate_repository_path(data.path, root)
    except PathValidationError as exc:
        raise PathValidationAppError(exc.codes) from exc
    name = data.name if data.name is not None else resolved.name
    if len(name) > MAX_REPOSITORY_NAME_LENGTH:
        raise PathValidationAppError((NAME_TOO_LONG,))
    path_normalized = str(resolved)

    def write() -> tuple[int, dict[str, Any], UUID]:
        repository, created = git_repositories_repo.register_repository(
            session, name=name, path_normalized=path_normalized
        )
        return (201 if created else 200), _repository_payload(repository), repository.id

    return _execute_idempotent(
        session,
        operation=OP_REPOSITORIES_REGISTER,
        resource_id=None,
        resource_type="repository",
        idempotency_key=idempotency_key,
        request_hash=request_hash,
        write=write,
    )


# ---------------------------------------------------------------------------
# Reads (no idempotency key required)
# ---------------------------------------------------------------------------


def get_project_detail(session: Session, project_id: UUID) -> dict[str, Any]:
    project = projects_repo.get_project(session, project_id)
    if project is None:
        raise ProjectNotFoundError()
    return _project_payload(project)


def list_projects(
    session: Session,
    *,
    status: ProjectStatus | None = None,
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any]:
    items = [
        _project_payload(project)
        for project in projects_repo.list_projects(session, status, limit, offset)
    ]
    return {"items": items, "limit": limit, "offset": offset}


def get_repository_detail(session: Session, repository_id: UUID) -> dict[str, Any]:
    repository = git_repositories_repo.get_repository(session, repository_id)
    if repository is None:
        raise RepositoryNotFoundError()
    return _repository_payload(repository)


def list_repositories(session: Session, *, limit: int = 50, offset: int = 0) -> dict[str, Any]:
    items = [
        _repository_payload(repository)
        for repository in git_repositories_repo.list_repositories(session, limit, offset)
    ]
    return {"items": items, "limit": limit, "offset": offset}


def list_project_repositories(
    session: Session, project_id: UUID, *, limit: int = 50, offset: int = 0
) -> dict[str, Any]:
    if projects_repo.get_project(session, project_id) is None:
        raise ProjectNotFoundError()
    items = [
        _repository_payload(repository)
        for repository in assoc_repo.list_repositories_for_project(
            session, project_id, limit, offset
        )
    ]
    return {"items": items, "limit": limit, "offset": offset}
