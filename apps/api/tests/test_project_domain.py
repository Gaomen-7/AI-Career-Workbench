"""P2-T1 offline unit tests: enums, strict schemas, path validators,
idempotency whitelist extension and request-hash determinism.

No database, no network. Filesystem checks use pytest tmp_path only.
Contract: docs/DATABASE_SCHEMA_P2_PROPOSAL_R2.md §2/§3/§4/§6.
"""

import os
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.domain.jd.schemas import IdempotencyRecordIn
from app.domain.project import entities as project_entities
from app.domain.project.enums import AvailabilityStatus, ProjectStatus
from app.domain.project.schemas import (
    ProjectCreate,
    ProjectIdempotencyRecordIn,
    RepositoryRegister,
)
from app.domain.project.validators import (
    NAME_TOO_LONG,
    PATH_NOT_DIRECTORY,
    PATH_NOT_FOUND,
    PATH_OUTSIDE_WORKSPACE,
    PATH_UNRESOLVABLE,
    PathValidationError,
    is_path_within,
    resolve_workspace_root,
    validate_repository_path,
)
from app.repositories import idempotency as idem
from app.services.projects import compute_request_hash

# ---------------------------------------------------------------------------
# Enums (R2 Q10 / Q3)
# ---------------------------------------------------------------------------


def test_project_status_values() -> None:
    assert {m.value for m in ProjectStatus} == {"active", "archived"}


def test_availability_status_values() -> None:
    assert {m.value for m in AvailabilityStatus} == {"available", "unavailable"}


def test_p2_orm_tables_registered() -> None:
    assert project_entities.Project.__tablename__ == "projects"
    assert project_entities.GitRepository.__tablename__ == "git_repositories"
    assert project_entities.ProjectRepository.__tablename__ == "project_repositories"


# ---------------------------------------------------------------------------
# Strict schemas (R2 Q2 / §3.2)
# ---------------------------------------------------------------------------


def test_project_create_defaults_and_bounds() -> None:
    data = ProjectCreate(name="项目A")
    assert data.tech_stack == []
    assert data.goal is None and data.description is None
    with pytest.raises(ValidationError):
        ProjectCreate(name="")
    with pytest.raises(ValidationError):
        ProjectCreate(name="x" * 201)
    with pytest.raises(ValidationError):
        ProjectCreate(name="ok", extra_field=1)  # type: ignore[call-arg]
    with pytest.raises(ValidationError):
        ProjectCreate()  # type: ignore[call-arg]


def test_project_create_strict_types() -> None:
    with pytest.raises(ValidationError):
        ProjectCreate(name="ok", tech_stack="python")  # type: ignore[arg-type]
    with pytest.raises(ValidationError):
        ProjectCreate(name="ok", tech_stack=[1])  # type: ignore[list-item]


def test_repository_register_input() -> None:
    data = RepositoryRegister(path="repo-a")
    assert data.name is None
    with pytest.raises(ValidationError):
        RepositoryRegister(path="")
    with pytest.raises(ValidationError):
        RepositoryRegister(path="p", name="x" * 201)
    with pytest.raises(ValidationError):
        RepositoryRegister(path="p", path_normalized="/x")  # type: ignore[call-arg]


def test_p2_idempotency_input_resource_types() -> None:
    rid = uuid4()
    for resource_type in ("project", "repository"):
        record = ProjectIdempotencyRecordIn(
            operation="projects:create",
            idempotency_key="k",
            request_hash="a" * 64,
            resource_type=resource_type,  # type: ignore[arg-type]
            resource_id=rid,
            response_status=201,
            response_json={},
        )
        assert record.resource_type == resource_type
    with pytest.raises(ValidationError):
        ProjectIdempotencyRecordIn(
            operation="projects:create",
            idempotency_key="k",
            request_hash="a" * 64,
            resource_type="job",  # type: ignore[arg-type]
            resource_id=rid,
            response_status=201,
            response_json={},
        )


def test_p1_idempotency_input_unchanged() -> None:
    # P1 schema still rejects P2 resource types (frozen, not widened).
    with pytest.raises(ValidationError):
        IdempotencyRecordIn(
            operation="jobs:create",
            idempotency_key="k",
            request_hash="a" * 64,
            resource_type="project",  # type: ignore[arg-type]
            resource_id=uuid4(),
            response_status=201,
            response_json={},
        )


# ---------------------------------------------------------------------------
# Component-level boundary (R2 §4.1 counterexample) — pure decisions
# ---------------------------------------------------------------------------


def test_boundary_component_comparison() -> None:
    root = Path("workspace")
    assert is_path_within(Path("workspace/project-a"), root)
    assert is_path_within(Path("workspace/a/b/c"), root)
    assert is_path_within(root, root)
    # The frozen counterexample: prefix-similar sibling is NOT inside.
    assert not is_path_within(Path("workspace-evil/project-b"), root)
    assert not is_path_within(Path("workspace2"), root)
    assert not is_path_within(Path("other/project"), root)


def test_boundary_absolute_paths(tmp_path: Path) -> None:
    root = tmp_path / "workspace"
    root.mkdir()
    evil = tmp_path / "workspace-evil"
    evil.mkdir()
    assert is_path_within(root / "repo", root)
    assert not is_path_within(evil / "repo", root)


# ---------------------------------------------------------------------------
# Workspace root fail-closed resolution (R2 §4.1)
# ---------------------------------------------------------------------------


def test_root_resolution_fail_closed(tmp_path: Path) -> None:
    assert resolve_workspace_root(None) is None
    assert resolve_workspace_root("") is None
    assert resolve_workspace_root("relative/path") is None
    assert resolve_workspace_root(str(tmp_path / "missing")) is None
    a_file = tmp_path / "file.txt"
    a_file.write_text("x", encoding="utf-8")
    assert resolve_workspace_root(str(a_file)) is None
    assert resolve_workspace_root(str(tmp_path)) == tmp_path.resolve()


# ---------------------------------------------------------------------------
# T1 path validation (R2 §4.2) — filesystem metadata only, no Git reads
# ---------------------------------------------------------------------------


def test_valid_path_and_relative_resolution(tmp_path: Path) -> None:
    root = tmp_path / "ws"
    (root / "repo-a").mkdir(parents=True)
    resolved = validate_repository_path(str(root / "repo-a"), root)
    assert resolved == (root / "repo-a").resolve()
    assert validate_repository_path("repo-a", root) == resolved
    assert validate_repository_path(str(root), root) == root.resolve()


def test_outside_root_and_traversal_rejected(tmp_path: Path) -> None:
    root = tmp_path / "ws"
    root.mkdir()
    evil = tmp_path / "ws-evil"
    evil.mkdir()
    with pytest.raises(PathValidationError) as exc:
        validate_repository_path(str(evil), root)
    assert exc.value.codes == (PATH_OUTSIDE_WORKSPACE,)
    with pytest.raises(PathValidationError) as exc:
        validate_repository_path("../ws-evil", root)
    assert exc.value.codes == (PATH_OUTSIDE_WORKSPACE,)


def test_missing_and_non_directory_rejected(tmp_path: Path) -> None:
    root = tmp_path / "ws"
    root.mkdir()
    with pytest.raises(PathValidationError) as exc:
        validate_repository_path("missing", root)
    assert exc.value.codes == (PATH_NOT_FOUND,)
    a_file = root / "file.txt"
    a_file.write_text("x", encoding="utf-8")
    with pytest.raises(PathValidationError) as exc:
        validate_repository_path("file.txt", root)
    assert exc.value.codes == (PATH_NOT_DIRECTORY,)


def test_unresolvable_path_rejected(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # Deterministic cross-platform exercise of the resolution-failure branch:
    # force Path.resolve to raise (real OS error shapes differ by platform).
    def _raise(self: Path) -> Path:
        raise OSError("synthetic resolution failure")

    monkeypatch.setattr(Path, "resolve", _raise)
    with pytest.raises(PathValidationError) as exc:
        validate_repository_path("anything", tmp_path)
    assert exc.value.codes == (PATH_UNRESOLVABLE,)
    assert resolve_workspace_root(str(tmp_path)) is None


def _make_directory_link(link: Path, target: Path) -> bool:
    """Symlink if permitted; Windows junction fallback (no admin needed)."""
    try:
        os.symlink(target, link, target_is_directory=True)
        return True
    except OSError:
        pass
    if os.name == "nt":
        try:
            import _winapi

            _winapi.CreateJunction(str(target), str(link))
            return True
        except (OSError, AttributeError):
            return False
    return False


def test_symlink_escape_rejected(tmp_path: Path) -> None:
    root = tmp_path / "ws"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    link = root / "escape"
    if not _make_directory_link(link, outside):
        pytest.skip("symlink/junction creation unsupported on this host (explicit, not a pass)")
    with pytest.raises(PathValidationError) as exc:
        validate_repository_path("escape", root)
    assert exc.value.codes == (PATH_OUTSIDE_WORKSPACE,)


def test_name_too_long_code_constant() -> None:
    assert NAME_TOO_LONG == "name_too_long"


# ---------------------------------------------------------------------------
# Idempotency whitelist extension (R2 §6, Q9) — P1 rules preserved
# ---------------------------------------------------------------------------


def test_p2_collection_operations() -> None:
    assert idem.normalize_operation(idem.OP_PROJECTS_CREATE) == "projects:create"
    assert idem.normalize_operation(idem.OP_REPOSITORIES_REGISTER) == "repositories:register"
    for op in (idem.OP_PROJECTS_CREATE, idem.OP_REPOSITORIES_REGISTER):
        with pytest.raises(ValueError):
            idem.normalize_operation(op, uuid4())


def test_p2_scoped_operations() -> None:
    rid = uuid4()
    for op in (
        idem.OP_PROJECTS_UPDATE,
        idem.OP_PROJECTS_LINK_REPOSITORY,
        idem.OP_PROJECTS_UNLINK_REPOSITORY,
    ):
        assert idem.normalize_operation(op, rid) == f"{op}:{rid}"
        with pytest.raises(ValueError):
            idem.normalize_operation(op)


def test_p1_operations_unchanged() -> None:
    rid = uuid4()
    assert idem.normalize_operation(idem.OP_JOBS_CREATE) == "jobs:create"
    assert idem.normalize_operation(idem.OP_JOBS_UPDATE, rid) == f"jobs.update:{rid}"
    with pytest.raises(ValueError):
        idem.normalize_operation(idem.OP_JOBS_CREATE, rid)
    with pytest.raises(ValueError):
        idem.normalize_operation("projects.delete", rid)
    with pytest.raises(ValueError):
        idem.normalize_operation("repositories.patch", rid)


def test_p2_whitelist_sets_disjoint_from_p1() -> None:
    assert not (idem.P2_COLLECTION_OPERATIONS & idem.SCOPED_OPERATIONS)
    assert not (idem.P2_SCOPED_OPERATIONS & idem.SCOPED_OPERATIONS)
    assert idem.OP_JOBS_CREATE not in idem.P2_COLLECTION_OPERATIONS


# ---------------------------------------------------------------------------
# Request hash determinism (T1 interim convention)
# ---------------------------------------------------------------------------


def test_request_hash_deterministic_and_sensitive() -> None:
    rid = uuid4()
    now = datetime.now(UTC)
    a = compute_request_hash({"body": {"name": "A"}, "project_id": str(rid)})
    b = compute_request_hash({"project_id": str(rid), "body": {"name": "A"}})
    assert a == b
    assert len(a) == 64
    c = compute_request_hash({"body": {"name": "B"}, "project_id": str(rid)})
    assert a != c
    d = compute_request_hash({"when": now, "id": rid})
    assert len(d) == 64
