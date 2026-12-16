"""P2-T1 workspace path validators (R2 §4, Q6/Q3).

T1 scope: pure path / filesystem METADATA checks only — existence, directory
type, safe canonical resolution, component-level containment inside the
fixed workspace root, symlink-escape rejection. NO Git object reads: .git,
gitdir/common-dir, commit SHAs, trees and blobs are all T2 (R2 §4.2).
Path existence never implies Git validity (boundary principle 1).

Boundary comparison is component-based (Path.parents), NEVER string prefix:
/workspace-evil/project-b is NOT inside /workspace/project-a (R2 §4.1).
Fail-closed: a missing/invalid/unresolvable workspace root disables
registration; no API parameter can ever change the allowed root.
"""

from pathlib import Path
from typing import Final

# Stable violation codes (the Service maps them to HTTP 422; error messages
# carry codes only — never local absolute paths, API contract §6).
PATH_UNRESOLVABLE: Final = "path_unresolvable"
PATH_NOT_FOUND: Final = "path_not_found"
PATH_NOT_DIRECTORY: Final = "path_not_directory"
PATH_OUTSIDE_WORKSPACE: Final = "path_outside_workspace"
NAME_TOO_LONG: Final = "name_too_long"

# Aligned with git_repositories.name VARCHAR(200) (R2 §3.2).
MAX_REPOSITORY_NAME_LENGTH: Final = 200


class PathValidationError(ValueError):
    """Deterministic path validation failure; carries stable violation codes."""

    def __init__(self, codes: tuple[str, ...]) -> None:
        super().__init__("; ".join(codes))
        self.codes: tuple[str, ...] = codes


def is_path_within(candidate: Path, root: Path) -> bool:
    """Component-level containment (candidate == root counts as inside).

    Pure decision, offline-testable. Path.parents compares whole path
    components, so a sibling like /workspace-evil never matches /workspace
    (the R2 §4.1 counterexample). Never use str.startswith here.
    """
    return candidate == root or root in candidate.parents


def resolve_workspace_root(root: str | None) -> Path | None:
    """Fail-closed deployment-root resolution (R2 §4.1).

    Returns None when the configuration is missing, empty, not absolute,
    unresolvable, or not an existing directory. The caller (Service) turns
    None into a 503 workspace_root_unavailable — registration is disabled,
    never silently widened.
    """
    if root is None or root == "":
        return None
    configured = Path(root)
    if not configured.is_absolute():
        return None
    try:
        resolved = configured.resolve()
    except (OSError, RuntimeError, ValueError):
        return None
    if not resolved.is_dir():
        return None
    return resolved


def validate_repository_path(raw_path: str, root: Path) -> Path:
    """T1 path validation (R2 §4.2), returning the canonical resolved path.

    Checks: safe canonical resolution; component-level containment inside
    the fixed root; existence; directory type. Relative inputs resolve
    against the workspace root (never the process CWD). Symlink/junction
    escapes are neutralized by canonical resolution: the RESOLVED target
    must sit inside the root, so a link pointing outside is rejected.
    Raises PathValidationError with stable codes; no path text in messages.
    """
    try:
        candidate = Path(raw_path)
        if not candidate.is_absolute():
            candidate = root / candidate
        resolved = candidate.resolve()
    except (OSError, RuntimeError, ValueError):
        raise PathValidationError((PATH_UNRESOLVABLE,)) from None
    if not is_path_within(resolved, root):
        raise PathValidationError((PATH_OUTSIDE_WORKSPACE,))
    if not resolved.exists():
        raise PathValidationError((PATH_NOT_FOUND,))
    if not resolved.is_dir():
        raise PathValidationError((PATH_NOT_DIRECTORY,))
    return resolved
