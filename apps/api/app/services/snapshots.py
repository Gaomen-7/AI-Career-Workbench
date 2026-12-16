"""P2-T3 Snapshot import service (Schema R2.2 §2; API contract R2.3 §4).

Flow: short read-only Session (repository lookup + idempotency replay check)
→ controlled read-only Git metadata read OUTSIDE any DB transaction →
single write transaction that persists the Snapshot + all File rows (or
re-verifies an existing Snapshot). Identity metadata is never overwritten;
re-import only updates verification facts, and a manifest/identity mismatch
keeps the original manifest and marks integrity_failed.
"""

import base64
import uuid
from datetime import UTC, datetime
from typing import Any, Final
from uuid import UUID

from sqlalchemy import Engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import AppError
from app.domain.p2.entities import GitSnapshot, GitSnapshotFile
from app.domain.p2.enums import ContentInspectionStatus, IntegrityStatus, SnapshotStatus
from app.domain.project.enums import AvailabilityStatus
from app.domain.project.validators import (
    PathValidationError,
    resolve_workspace_root,
    validate_repository_path,
)
from app.providers.git.adapter import (
    BOUNDARY_UNVERIFIABLE,
    COMMIT_INVALID,
    COMMIT_NOT_FOUND,
    CONFIG_INCLUDE_OUTSIDE_WORKSPACE,
    GIT_TIMEOUT,
    GITDIR_OUTSIDE_WORKSPACE,
    METADATA_TOO_LONG,
    OBJECT_CORRUPT,
    OBJECT_LIMIT_EXCEEDED,
    OBJECT_SHA_INVALID,
    OBJECT_STORE_OUTSIDE_WORKSPACE,
    OBJECT_TYPE_INVALID,
    OUTPUT_LIMIT_EXCEEDED,
    REPOSITORY_NOT_GIT,
    STDERR_LIMIT_EXCEEDED,
    CommitMetadata,
    GitAdapterError,
    GitReadAdapter,
    TreeEntry,
)
from app.repositories import constraint_name
from app.repositories import git_repositories as git_repo
from app.repositories import idempotency as idempotency_repo
from app.repositories import snapshots as snapshots_repo
from app.repositories.idempotency import OP_REPOSITORIES_IMPORT_SNAPSHOT, normalize_operation
from app.services.projects import (
    IdempotencyConflictError,
    PathValidationAppError,
    RepositoryNotFoundError,
    WorkspaceRootUnavailableError,
    _execute_idempotent,
)

IMPORTER_VERSION: Final = "p2-t3-1.0"
MAX_TREE_ENTRIES_ABSOLUTE: Final = 200_000

_422_GIT_CODES: Final = frozenset(
    {
        COMMIT_INVALID,
        OBJECT_CORRUPT,
        OBJECT_SHA_INVALID,
        OBJECT_TYPE_INVALID,
        METADATA_TOO_LONG,
        GITDIR_OUTSIDE_WORKSPACE,
        BOUNDARY_UNVERIFIABLE,
        REPOSITORY_NOT_GIT,
        OBJECT_STORE_OUTSIDE_WORKSPACE,
        CONFIG_INCLUDE_OUTSIDE_WORKSPACE,
        OUTPUT_LIMIT_EXCEEDED,
        OBJECT_LIMIT_EXCEEDED,
        STDERR_LIMIT_EXCEEDED,
    }
)


class RepositoryUnavailableError(AppError):
    def __init__(self) -> None:
        super().__init__("repository_unavailable", "Repository is not available", 409)


class SnapshotNotFoundError(AppError):
    def __init__(self) -> None:
        super().__init__("snapshot_not_found", "Snapshot not found", 404)


def _git_error(exc: GitAdapterError) -> AppError:
    """Map adapter error codes to the frozen HTTP mapping (API R2.3 §4/§7)."""
    if exc.code == COMMIT_NOT_FOUND:
        return AppError("commit_not_found", "Commit object not found", 404)
    if exc.code in _422_GIT_CODES:
        return AppError(exc.code, "Git object rejected", 422)
    if exc.code == GIT_TIMEOUT:
        return AppError("git_timeout", "Git command timed out", 503)
    return AppError("git_unavailable", "Git is unavailable", 503)


def _adapter_from_settings(settings: Settings) -> GitReadAdapter:
    return GitReadAdapter(
        executable=settings.p2_git_executable,
        timeout_seconds=settings.p2_git_timeout_seconds,
        max_output_bytes=settings.p2_git_max_output_bytes,
        max_stderr_bytes=settings.p2_git_max_stderr_bytes,
        max_tree_entries=settings.p2_git_max_tree_entries,
    )


def _raw_path(entry: TreeEntry) -> bytes:
    return base64.b64decode(entry.path_raw_b64, validate=True)


def compute_metadata_bytes(meta: CommitMetadata, entries: list[TreeEntry]) -> int:
    """Frozen deterministic formula (Schema R2.2 §2.1):
    len(commit_raw_object_bytes) + sum(len(path_raw) + len(mode_ascii) +
    len(object_type_ascii) + len(object_sha_ascii) + 9)."""
    total = meta.raw_object_size
    for entry in entries:
        total += (
            len(_raw_path(entry))
            + len(entry.mode.encode("ascii"))
            + len(entry.object_type.encode("ascii"))
            + len(entry.object_sha.encode("ascii"))
            + 9
        )
    return total


def sort_entries(entries: list[TreeEntry]) -> list[TreeEntry]:
    """Application-side raw-path byte unsigned lexicographic order."""
    return sorted(entries, key=_raw_path)


def _snapshot_payload(snapshot: GitSnapshot) -> dict[str, Any]:
    return {
        "id": str(snapshot.id),
        "repository_id": str(snapshot.repository_id),
        "commit_sha": snapshot.commit_sha,
        "tree_sha": snapshot.tree_sha,
        "parent_commit_shas": list(snapshot.parent_commit_shas),
        "author_name": snapshot.author_name,
        "author_email": snapshot.author_email,
        "author_timestamp": snapshot.author_timestamp,
        "author_tz": snapshot.author_tz,
        "committer_name": snapshot.committer_name,
        "committer_email": snapshot.committer_email,
        "committer_timestamp": snapshot.committer_timestamp,
        "committer_tz": snapshot.committer_tz,
        "commit_message": snapshot.commit_message,
        "commit_message_raw_b64": snapshot.commit_message_raw_b64,
        "commit_encoding": snapshot.commit_encoding,
        "imported_at": snapshot.imported_at.isoformat(),
        "snapshot_status": snapshot.snapshot_status,
        "integrity_status": snapshot.integrity_status,
        "last_verified_at": (
            snapshot.last_verified_at.isoformat() if snapshot.last_verified_at is not None else None
        ),
        "file_count": snapshot.file_count,
        "metadata_bytes": snapshot.metadata_bytes,
        "importer_version": snapshot.importer_version,
        "created_at": snapshot.created_at.isoformat(),
        "updated_at": snapshot.updated_at.isoformat(),
    }


def _file_payload(file: GitSnapshotFile) -> dict[str, Any]:
    return {
        "id": str(file.id),
        "snapshot_id": str(file.snapshot_id),
        "path_display": file.path_display,
        "path_raw_b64": file.path_raw_b64,
        "mode": file.mode,
        "object_type": file.object_type,
        "object_sha": file.object_sha,
        "size_bytes": file.size_bytes,
        "is_symlink": file.is_symlink,
        "is_submodule": file.is_submodule,
        "content_inspection_status": file.content_inspection_status,
        "created_at": file.created_at.isoformat(),
        "updated_at": file.updated_at.isoformat(),
    }


def _read_git_metadata(
    settings: Settings, repository_path: str, commit_sha: str
) -> tuple[CommitMetadata, list[TreeEntry]]:
    root = resolve_workspace_root(settings.p2_workspace_root)
    if root is None:
        raise WorkspaceRootUnavailableError()
    try:
        repo = validate_repository_path(repository_path, root)
    except PathValidationError as exc:
        raise PathValidationAppError(exc.codes) from exc
    try:
        adapter = _adapter_from_settings(settings)
        adapter.verify_repository_layout(repo, root)
        adapter.resolve_commit(repo, commit_sha)
        meta = adapter.read_commit_metadata(repo, commit_sha)
        entries = sort_entries(adapter.list_tree_entries(repo, meta.tree_sha))
    except GitAdapterError as exc:
        raise _git_error(exc) from exc
    return meta, entries


def _manifest_mismatch(
    session: Session, existing: GitSnapshot, meta: CommitMetadata, entries: list[TreeEntry]
) -> bool:
    """True when re-read commit identity or manifest differs from the stored
    snapshot. Stored identity/manifest is never modified by re-import."""
    if (
        existing.tree_sha != meta.tree_sha
        or list(existing.parent_commit_shas) != list(meta.parent_shas)
        or existing.author_name != meta.author_name
        or existing.author_email != meta.author_email
        or existing.committer_name != meta.committer_name
        or existing.committer_email != meta.committer_email
        or existing.author_timestamp != meta.author_timestamp
        or existing.committer_timestamp != meta.committer_timestamp
        or existing.author_tz != meta.author_tz
        or existing.committer_tz != meta.committer_tz
        or existing.commit_message_raw_b64 != meta.message_raw_b64
        or existing.commit_encoding != meta.encoding
        or existing.metadata_bytes != compute_metadata_bytes(meta, entries)
        or existing.file_count != len(entries)
    ):
        return True
    rows = snapshots_repo.list_all_snapshot_files(
        session, existing.id, max_entries=MAX_TREE_ENTRIES_ABSOLUTE + 1
    )
    if len(rows) != len(entries):
        return True
    try:
        stored = sorted(
            (
                base64.b64decode(row.path_raw_b64, validate=True),
                row.path_raw_b64,
                row.path_display,
                row.mode,
                row.object_type,
                row.object_sha,
                row.size_bytes,
                row.is_symlink,
                row.is_submodule,
            )
            for row in rows
        )
    except Exception:
        return True
    expected = sorted(
        (
            _raw_path(entry),
            entry.path_raw_b64,
            entry.path_display,
            entry.mode,
            entry.object_type,
            entry.object_sha,
            entry.size_bytes,
            entry.is_symlink,
            entry.is_submodule,
        )
        for entry in entries
    )
    return stored != expected


def import_snapshot(
    engine: Engine,
    settings: Settings,
    repository_id: UUID,
    commit_sha: str,
    *,
    idempotency_key: str,
    request_hash: str,
) -> tuple[int, dict[str, Any]]:
    normalized = normalize_operation(OP_REPOSITORIES_IMPORT_SNAPSHOT, repository_id)
    with Session(engine) as session:
        repository = git_repo.get_repository(session, repository_id)
        if repository is None:
            raise RepositoryNotFoundError()
        if repository.availability_status != AvailabilityStatus.AVAILABLE.value:
            raise RepositoryUnavailableError()
        record = idempotency_repo.get_record(session, normalized, idempotency_key)
        if record is not None:
            if record.request_hash != request_hash:
                raise IdempotencyConflictError()
            return record.response_status, record.response_json
        repository_path = repository.path_normalized

    # Controlled read-only Git access outside any DB transaction.
    meta, entries = _read_git_metadata(settings, repository_path, commit_sha)
    metadata_bytes = compute_metadata_bytes(meta, entries)

    with Session(engine) as session:
        with session.begin():

            def write() -> tuple[int, dict[str, Any], UUID]:
                repo = git_repo.get_repository(session, repository_id)
                if repo is None:
                    raise RepositoryNotFoundError()
                if repo.availability_status != AvailabilityStatus.AVAILABLE.value:
                    raise RepositoryUnavailableError()
                now = datetime.now(UTC)
                existing = snapshots_repo.get_snapshot_by_repository_commit(
                    session, repository_id, commit_sha
                )
                if existing is None:
                    snapshot = GitSnapshot(
                        id=uuid.uuid4(),
                        repository_id=repository_id,
                        commit_sha=meta.commit_sha,
                        tree_sha=meta.tree_sha,
                        parent_commit_shas=list(meta.parent_shas),
                        author_name=meta.author_name,
                        author_email=meta.author_email,
                        committer_name=meta.committer_name,
                        committer_email=meta.committer_email,
                        author_timestamp=meta.author_timestamp,
                        committer_timestamp=meta.committer_timestamp,
                        author_tz=meta.author_tz,
                        committer_tz=meta.committer_tz,
                        commit_message=meta.message_display,
                        commit_message_raw_b64=meta.message_raw_b64,
                        commit_encoding=meta.encoding,
                        imported_at=now,
                        snapshot_status=SnapshotStatus.AVAILABLE.value,
                        integrity_status=IntegrityStatus.VERIFIED.value,
                        last_verified_at=now,
                        file_count=len(entries),
                        metadata_bytes=metadata_bytes,
                        importer_version=IMPORTER_VERSION,
                        created_at=now,
                        updated_at=now,
                    )
                    files = [
                        GitSnapshotFile(
                            id=uuid.uuid4(),
                            snapshot_id=snapshot.id,
                            path_raw_b64=entry.path_raw_b64,
                            path_display=entry.path_display,
                            mode=entry.mode,
                            object_type=entry.object_type,
                            object_sha=entry.object_sha,
                            size_bytes=entry.size_bytes,
                            is_symlink=entry.is_symlink,
                            is_submodule=entry.is_submodule,
                            content_inspection_status=(
                                ContentInspectionStatus.NOT_INSPECTED.value
                            ),
                            created_at=now,
                            updated_at=now,
                        )
                        for entry in entries
                    ]
                    try:
                        with session.begin_nested():
                            snapshots_repo.add_snapshot_with_files(session, snapshot, files)
                        return 201, _snapshot_payload(snapshot), repository_id
                    except IntegrityError as exc:
                        if constraint_name(exc) != "uq_git_snapshots_repository_commit":
                            raise
                        existing = snapshots_repo.get_snapshot_by_repository_commit(
                            session, repository_id, commit_sha
                        )
                        if existing is None:
                            raise
                mismatch = _manifest_mismatch(session, existing, meta, entries)
                if mismatch:
                    existing.snapshot_status = SnapshotStatus.INTEGRITY_FAILED.value
                    existing.integrity_status = IntegrityStatus.FAILED.value
                else:
                    existing.snapshot_status = SnapshotStatus.AVAILABLE.value
                    existing.integrity_status = IntegrityStatus.VERIFIED.value
                existing.last_verified_at = now
                existing.updated_at = now
                session.flush()
                return 200, _snapshot_payload(existing), repository_id

            return _execute_idempotent(
                session,
                operation=OP_REPOSITORIES_IMPORT_SNAPSHOT,
                resource_id=repository_id,
                resource_type="repository",
                idempotency_key=idempotency_key,
                request_hash=request_hash,
                write=write,
            )


def get_snapshot_detail(session: Session, snapshot_id: UUID) -> dict[str, Any]:
    snapshot = snapshots_repo.get_snapshot(session, snapshot_id)
    if snapshot is None:
        raise SnapshotNotFoundError()
    return _snapshot_payload(snapshot)


def list_repository_snapshots(
    session: Session, repository_id: UUID, *, limit: int = 50, offset: int = 0
) -> dict[str, Any]:
    if git_repo.get_repository(session, repository_id) is None:
        raise RepositoryNotFoundError()
    items = [
        _snapshot_payload(snapshot)
        for snapshot in snapshots_repo.list_snapshots(session, repository_id, limit, offset)
    ]
    return {"items": items, "limit": limit, "offset": offset}


def list_snapshot_files(
    session: Session, snapshot_id: UUID, *, limit: int = 50, offset: int = 0
) -> dict[str, Any]:
    if snapshots_repo.get_snapshot(session, snapshot_id) is None:
        raise SnapshotNotFoundError()
    files = snapshots_repo.list_snapshot_files(session, snapshot_id, limit, offset)
    # Defense in depth: re-sort the returned page by raw path bytes.
    files = sorted(files, key=lambda row: base64.b64decode(row.path_raw_b64, validate=True))
    return {"items": [_file_payload(f) for f in files], "limit": limit, "offset": offset}
