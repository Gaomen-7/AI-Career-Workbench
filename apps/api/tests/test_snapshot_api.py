"""P2-T3 Snapshot API integration tests (workbench_test ONLY, real temp repos).

Covers: import 201 / replay / existing 200; idempotency conflict & missing
key; commit/repository errors; metadata_bytes formula; raw-path byte order
and pagination; re-import verification facts only (identity metadata never
overwritten; manifest mismatch -> integrity_failed keeps original manifest);
snapshot/file read endpoints and 404s.
"""

import base64
import subprocess
from collections.abc import Iterator
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, select, update
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.domain.p2.entities import GitSnapshotFile
from app.domain.p2.enums import ContentInspectionStatus
from app.domain.project.entities import GitRepository
from app.main import create_app
from app.providers.git.adapter import GitReadAdapter
from tests.test_git_import_integration import _git, _make_repo
from tests.test_migration_0002 import ensure_test_database, upgrade_head_guarded

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def engine() -> Iterator[Engine]:
    url = ensure_test_database()
    upgrade_head_guarded(url)
    eng = create_engine(url, connect_args={"connect_timeout": 3})
    yield eng
    eng.dispose()


@pytest.fixture()
def workspace(tmp_path: Path) -> Path:
    root = tmp_path / "workspace"
    root.mkdir()
    return root


@pytest.fixture()
def client(engine: Engine, workspace: Path) -> Iterator[TestClient]:
    settings = Settings(_env_file=None, p2_workspace_root=str(workspace))
    with TestClient(create_app(settings=settings, engine=engine)) as c:
        yield c


def _key() -> str:
    return str(uuid4())


def _register_repo(client: TestClient, repo: Path) -> dict:
    resp = client.post(
        "/api/v1/repositories",
        json={"path": str(repo)},
        headers={"Idempotency-Key": _key()},
    )
    assert resp.status_code in (200, 201), resp.text
    return resp.json()


def _make_commit(workspace: Path, name: str = "demo") -> tuple[Path, str]:
    return _make_repo(workspace, name)


def _import(client: TestClient, repo_id: str, sha: str, key: str | None = None):
    return client.post(
        f"/api/v1/repositories/{repo_id}/snapshots",
        json={"commit_sha": sha},
        headers={"Idempotency-Key": key or _key()},
    )


def _raw_bytes(b64: str) -> bytes:
    return base64.b64decode(b64)


class TestSnapshotImportApi:
    def test_import_list_detail_files_and_replay(self, client: TestClient, workspace: Path) -> None:
        repo, sha = _make_commit(workspace)
        repository = _register_repo(client, repo)
        key = _key()
        first = _import(client, repository["id"], sha, key)
        assert first.status_code == 201, first.text
        snap = first.json()
        assert snap["repository_id"] == repository["id"]
        assert snap["commit_sha"] == sha
        assert snap["snapshot_status"] == "available"
        assert snap["integrity_status"] == "verified"
        assert snap["last_verified_at"] is not None
        assert snap["importer_version"] == "p2-t3-1.0"
        assert snap["file_count"] == 3
        assert snap["parent_commit_shas"] == []
        assert snap["commit_message"] == "initial commit\n"
        # metadata_bytes frozen formula (real adapter reads).
        adapter = GitReadAdapter()
        meta = adapter.read_commit_metadata(repo, sha)
        entries = adapter.list_tree_entries(repo, meta.tree_sha)
        expected_bytes = meta.raw_object_size + sum(
            len(_raw_bytes(e.path_raw_b64))
            + len(e.mode)
            + len(e.object_type)
            + len(e.object_sha)
            + 9
            for e in entries
        )
        assert snap["metadata_bytes"] == expected_bytes

        # Same key + same body = exact replay of stored 201.
        replay = _import(client, repository["id"], sha, key)
        assert replay.status_code == 201
        assert replay.json() == snap

        # Different key, same commit = existing snapshot 200 (verification only).
        again = _import(client, repository["id"], sha)
        assert again.status_code == 200
        assert again.json()["id"] == snap["id"]

        # GET detail and list.
        detail = client.get(f"/api/v1/snapshots/{snap['id']}")
        assert detail.status_code == 200
        assert detail.json()["id"] == snap["id"]
        listing = client.get(f"/api/v1/repositories/{repository['id']}/snapshots")
        assert listing.status_code == 200
        assert [item["id"] for item in listing.json()["items"]].count(snap["id"]) == 1

        # Files: tree dir node included, raw-path byte order.
        files = client.get(f"/api/v1/snapshots/{snap['id']}/files", params={"limit": 200})
        assert files.status_code == 200
        items = files.json()["items"]
        assert [i["path_display"] for i in items] == ["README.md", "src", "src/main.py"]
        assert items[1]["mode"] == "040000" and items[1]["object_type"] == "tree"
        assert items[1]["size_bytes"] is None
        assert items[2]["object_type"] == "blob" and items[2]["size_bytes"] > 0
        assert all(i["content_inspection_status"] == "not_inspected" for i in items)

    def test_files_pagination_stable(self, client: TestClient, workspace: Path) -> None:
        repo, sha = _make_commit(workspace)
        repository = _register_repo(client, repo)
        snap = _import(client, repository["id"], sha).json()
        full = client.get(f"/api/v1/snapshots/{snap['id']}/files").json()["items"]
        paged: list[dict] = []
        for offset in range(len(full)):
            page = client.get(
                f"/api/v1/snapshots/{snap['id']}/files",
                params={"limit": 1, "offset": offset},
            ).json()["items"]
            assert len(page) == 1
            paged.extend(page)
        assert [i["id"] for i in paged] == [i["id"] for i in full]

    def test_files_order_is_raw_bytes_not_base64_text(
        self, client: TestClient, engine: Engine, workspace: Path
    ) -> None:
        repo, sha = _make_commit(workspace)
        repository = _register_repo(client, repo)
        snap = _import(client, repository["id"], sha).json()
        # Raw b"z" (0x7a) sorts before b"\xf0"; base64 text order is reversed.
        z_b64 = base64.b64encode(b"z").decode("ascii")
        high_b64 = base64.b64encode(b"\xf0").decode("ascii")
        assert high_b64 < z_b64
        with Session(engine) as session:
            with session.begin():
                for raw_b64 in (z_b64, high_b64):
                    session.add(
                        GitSnapshotFile(
                            snapshot_id=UUID(snap["id"]),
                            path_raw_b64=raw_b64,
                            path_display="x",
                            mode="100644",
                            object_type="blob",
                            object_sha="b" * 40,
                            size_bytes=0,
                            is_symlink=False,
                            is_submodule=False,
                            content_inspection_status=(
                                ContentInspectionStatus.NOT_INSPECTED.value
                            ),
                        )
                    )
        items = client.get(
            f"/api/v1/snapshots/{snap['id']}/files", params={"limit": 200}
        ).json()["items"]
        order = [i["path_raw_b64"] for i in items]
        assert order.index(z_b64) < order.index(high_b64)

    def test_symlink_and_gitlink_entries_persisted(
        self, client: TestClient, workspace: Path
    ) -> None:
        repo, _sha = _make_commit(workspace, "special")
        link_blob = subprocess.run(
            ["git", "hash-object", "-w", "--stdin"],
            cwd=repo,
            input=b"../../outside-secret",
            capture_output=True,
            check=True,
        ).stdout.decode().strip()
        _git(repo, "update-index", "--add", "--cacheinfo", f"120000,{link_blob},escape-link")
        _git(repo, "update-index", "--add", "--cacheinfo", f"160000,{'a' * 40},vendor/sub")
        tree = _git(repo, "write-tree")
        commit = _git(repo, "commit-tree", tree, "-m", "special entries")
        repository = _register_repo(client, repo)
        resp = _import(client, repository["id"], commit)
        assert resp.status_code == 201, resp.text
        snap = resp.json()
        items = client.get(
            f"/api/v1/snapshots/{snap['id']}/files", params={"limit": 200}
        ).json()["items"]
        by_path = {i["path_display"]: i for i in items}
        assert by_path["escape-link"]["is_symlink"] is True
        assert by_path["escape-link"]["mode"] == "120000"
        assert by_path["escape-link"]["object_type"] == "blob"
        assert by_path["vendor/sub"]["is_submodule"] is True
        assert by_path["vendor/sub"]["mode"] == "160000"
        assert by_path["vendor/sub"]["object_type"] == "commit"
        assert by_path["vendor/sub"]["size_bytes"] is None
        assert not (repo / ".git" / "modules").exists()

    def test_idempotency_conflict_and_missing_key(
        self, client: TestClient, workspace: Path
    ) -> None:
        repo, sha = _make_commit(workspace)
        repository = _register_repo(client, repo)
        key = _key()
        first = _import(client, repository["id"], sha, key)
        assert first.status_code == 201
        other_sha = "0" * 40
        conflict = _import(client, repository["id"], other_sha, key)
        assert conflict.status_code == 409
        assert conflict.json()["code"] == "idempotency_conflict"
        missing = client.post(
            f"/api/v1/repositories/{repository['id']}/snapshots",
            json={"commit_sha": sha},
        )
        assert missing.status_code == 400
        assert missing.json()["code"] == "idempotency_key_required"

    def test_commit_errors_and_validation(self, client: TestClient, workspace: Path) -> None:
        repo, _sha = _make_commit(workspace)
        repository = _register_repo(client, repo)
        bad = _import(client, repository["id"], "deadbeef")
        assert bad.status_code == 422 and bad.json()["code"] == "commit_invalid"
        missing = _import(client, repository["id"], "f" * 40)
        assert missing.status_code == 404 and missing.json()["code"] == "commit_not_found"
        unknown = _import(client, str(uuid4()), "a" * 40)
        assert unknown.status_code == 404 and unknown.json()["code"] == "repository_not_found"
        extra = client.post(
            f"/api/v1/repositories/{repository['id']}/snapshots",
            json={"commit_sha": "a" * 40, "path": "x"},
            headers={"Idempotency-Key": _key()},
        )
        assert extra.status_code == 422 and extra.json()["code"] == "validation_error"

    def test_repository_unavailable_and_path_missing(
        self, client: TestClient, engine: Engine, workspace: Path
    ) -> None:
        repo, sha = _make_commit(workspace)
        repository = _register_repo(client, repo)
        # unavailable status -> 409
        with Session(engine) as session:
            with session.begin():
                session.execute(
                    update(GitRepository)
                    .where(GitRepository.id == UUID(repository["id"]))
                    .values(availability_status="unavailable")
                )
        resp = _import(client, repository["id"], sha)
        assert resp.status_code == 409
        assert resp.json()["code"] == "repository_unavailable"
        # Restore availability, remove directory -> path_validation_failed 422
        with Session(engine) as session:
            with session.begin():
                session.execute(
                    update(GitRepository)
                    .where(GitRepository.id == UUID(repository["id"]))
                    .values(availability_status="available")
                )
        # Rename away (Windows git object files are read-only) -> original path missing.
        repo.rename(repo.parent / (repo.name + "-moved"))
        gone = _import(client, repository["id"], sha)
        assert gone.status_code == 422
        assert gone.json()["code"] == "path_validation_failed"
        assert "path_not_found" in gone.json()["message"]

    def test_reimport_manifest_mismatch_keeps_original(
        self, client: TestClient, engine: Engine, workspace: Path
    ) -> None:
        repo, sha = _make_commit(workspace)
        repository = _register_repo(client, repo)
        snap = _import(client, repository["id"], sha).json()
        original = snap
        # Tamper stored manifest (changed object_sha) + stored identity field.
        with Session(engine) as session:
            with session.begin():
                row = session.scalars(
                    select(GitSnapshotFile).where(
                        GitSnapshotFile.snapshot_id == UUID(snap["id"]),
                        GitSnapshotFile.path_display == "src/main.py",
                    )
                ).one()
                row.object_sha = "e" * 40
                session.execute(
                    update(GitRepository)
                    .where(GitRepository.id == UUID(repository["id"]))
                    .values(name=repository["name"])  # no-op keeps row locked semantics
                )
        reverify = _import(client, repository["id"], sha)
        assert reverify.status_code == 200, reverify.text
        updated = reverify.json()
        assert updated["id"] == snap["id"]
        assert updated["snapshot_status"] == "integrity_failed"
        assert updated["integrity_status"] == "failed"
        # Identity metadata never overwritten by re-import.
        for field in (
            "commit_sha",
            "tree_sha",
            "author_name",
            "author_email",
            "commit_message_raw_b64",
            "file_count",
            "metadata_bytes",
            "importer_version",
        ):
            assert updated[field] == original[field], field
        # Original (tampered) manifest rows are preserved, not replaced.
        items = client.get(
            f"/api/v1/snapshots/{snap['id']}/files", params={"limit": 200}
        ).json()["items"]
        main = next(i for i in items if i["path_display"] == "src/main.py")
        assert main["object_sha"] == "e" * 40

    def test_reread_after_identity_tamper_marks_integrity_failed(
        self, client: TestClient, engine: Engine, workspace: Path
    ) -> None:
        repo, sha = _make_commit(workspace)
        repository = _register_repo(client, repo)
        snap = _import(client, repository["id"], sha).json()
        from app.domain.p2.entities import GitSnapshot

        with Session(engine) as session:
            with session.begin():
                row = session.get(GitSnapshot, UUID(snap["id"]))
                assert row is not None
                row.author_name = "Tampered Stored Name"
        reverify = _import(client, repository["id"], sha)
        assert reverify.status_code == 200
        body = reverify.json()
        assert body["snapshot_status"] == "integrity_failed"
        assert body["integrity_status"] == "failed"
        # Stored identity metadata is retained, never overwritten with the read value.
        assert body["author_name"] == "Tampered Stored Name"

    def test_read_endpoints_404(self, client: TestClient, workspace: Path) -> None:
        for path, code in (
            (f"/api/v1/snapshots/{uuid4()}", "snapshot_not_found"),
            (f"/api/v1/snapshots/{uuid4()}/files", "snapshot_not_found"),
            (f"/api/v1/repositories/{uuid4()}/snapshots", "repository_not_found"),
        ):
            resp = client.get(path)
            assert resp.status_code == 404, path
            assert resp.json()["code"] == code
