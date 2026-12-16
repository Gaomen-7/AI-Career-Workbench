"""P2-T2 secure Git import service (design §4, BR-P2-001..005).

Orchestrates: fail-closed workspace root -> T1 path validation -> gitdir /
common-dir boundary proof -> full-SHA commit validation -> metadata-only
commit reads. NO persistence here (snapshots are T3, after the schema gate);
NO repository code execution; NO Git write command is reachable.
"""

import os
import time
from pathlib import Path
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import AppError
from app.domain.project.validators import (
    PathValidationError,
    resolve_workspace_root,
    validate_repository_path,
)
from app.providers.git.adapter import (
    CommitMetadata,
    GitAdapterError,
    GitReadAdapter,
)
from app.repositories import git_repositories as git_repo
from app.services.projects import PathValidationAppError, WorkspaceRootUnavailableError

_DISCOVER_OK = "ok"


def _adapter_from_settings(settings: Settings) -> GitReadAdapter:
    return GitReadAdapter(
        executable=settings.p2_git_executable,
        timeout_seconds=settings.p2_git_timeout_seconds,
        max_output_bytes=settings.p2_git_max_output_bytes,
        max_stderr_bytes=settings.p2_git_max_stderr_bytes,
        max_tree_entries=settings.p2_git_max_tree_entries,
    )


def _require_root(settings: Settings) -> Path:
    root = resolve_workspace_root(settings.p2_workspace_root)
    if root is None:
        raise WorkspaceRootUnavailableError()
    return root


def discover_repositories(settings: Settings) -> dict[str, object]:
    """Bounded, read-only scan of the FIXED workspace root for Git repos.

    - never follows directory symlinks/junctions (explicit islink+isjunction
      pruning — os.walk(followlinks=False) alone misses Windows junctions);
    - depth, candidate-count, TOTAL-DIRECTORY and TOTAL-TIME caps (settings,
      absolute deployment caps enforced at config load);
    - traversal errors are counted (os.walk onerror) and make the scan
      explicitly incomplete — never silently ignored;
    - each candidate gets the full boundary proof; invalid candidates are
      reported with a stable reason, never silently imported;
    - discovery only RECORDS candidates; registration stays an explicit,
      idempotent user action (BR-P2-001).

    Response semantics (API R2): truncated = a cap stopped the scan;
    scan_complete = False whenever truncated OR any traversal error OR the
    time budget ran out; scan_error_count = number of unreadable directories.
    """
    root = _require_root(settings)
    adapter = _adapter_from_settings(settings)
    candidates: list[dict[str, object]] = []
    truncated = False
    scan_complete = True
    scan_error_count = 0
    dirs_visited = 0
    deadline = time.monotonic() + settings.p2_discover_timeout_seconds

    def _onerror(exc: OSError) -> None:
        nonlocal scan_error_count, scan_complete
        scan_error_count += 1
        scan_complete = False

    root_depth = len(root.parts)
    for dirpath, dirnames, _filenames in os.walk(root, followlinks=False, onerror=_onerror):
        if time.monotonic() > deadline:
            truncated = True
            scan_complete = False
            break
        dirs_visited += 1
        if dirs_visited > settings.p2_discover_max_directories:
            truncated = True
            scan_complete = False
            break
        current = Path(dirpath)
        depth = len(current.parts) - root_depth
        if depth >= settings.p2_discover_max_depth:
            dirnames[:] = []
        # Deterministic order; never descend into .git internals, symlinks,
        # OR Windows junctions (DirEntry.is_symlink is False for junctions).
        dirnames[:] = sorted(
            d
            for d in dirnames
            if d != ".git"
            and not os.path.islink(os.path.join(dirpath, d))
            and not os.path.isjunction(os.path.join(dirpath, d))
        )
        dotgit = current / ".git"
        if os.path.lexists(dotgit):
            dirnames[:] = []  # do not descend into a found repository
            if len(candidates) >= settings.p2_discover_max_repositories:
                truncated = True
                scan_complete = False
                break
            relative = current.relative_to(root).as_posix()
            try:
                adapter.verify_repository_layout(current, root)
                status = _DISCOVER_OK
            except GitAdapterError as exc:
                status = exc.code
            candidates.append(
                {
                    "path_relative": relative,
                    "name": current.name,
                    "layout_status": status,
                }
            )
    return {
        "items": candidates,
        "truncated": truncated,
        "scan_complete": scan_complete,
        "scan_error_count": scan_error_count,
    }


def inspect_commit(settings: Settings, raw_path: str, commit_sha: str) -> CommitMetadata:
    """Validate a candidate repository path + full commit SHA, read metadata.

    Raises WorkspaceRootUnavailableError (503 mapping), PathValidationError
    (422 mapping, T1 codes) or GitAdapterError (stable T2 codes; HTTP mapping
    frozen in the API contract). Metadata only — nothing is persisted.
    """
    root = _require_root(settings)
    repo = validate_repository_path(raw_path, root)
    adapter = _adapter_from_settings(settings)
    adapter.verify_repository_layout(repo, root)
    adapter.resolve_commit(repo, commit_sha)
    return adapter.read_commit_metadata(repo, commit_sha)


def inspect_registered_commit(
    session: Session,
    settings: Settings,
    repository_id: UUID,
    commit_sha: str,
) -> CommitMetadata:
    """Same validation for a REGISTERED repository (registry record is the
    path source; the path is re-validated at import time — the workspace
    root or filesystem may have changed since registration)."""
    record = git_repo.get_repository(session, repository_id)
    if record is None:
        raise AppError("repository_not_found", "repository not found", 404)
    if record.availability_status != "available":
        raise AppError("repository_unavailable", "repository is not available", 409)
    try:
        return inspect_commit(settings, record.path_normalized, commit_sha)
    except PathValidationError as exc:
        raise PathValidationAppError(exc.codes) from exc
