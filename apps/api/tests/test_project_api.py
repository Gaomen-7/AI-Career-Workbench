"""P2-T1 HTTP API integration tests (workbench_test ONLY).

Full T1 surface: project CRUD (archive-only), repository registry,
associations; idempotency replay/conflict/missing-key; archived read-only
rules; optimistic concurrency via expected_updated_at; workspace path
security (fail-closed root, boundary/traversal/symlink escape, no absolute
paths in error bodies); shared-repository semantics; concurrent identical
Idempotency-Key writes.
"""

import threading
from collections.abc import Iterator
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from httpx import Response
from sqlalchemy import Engine, create_engine

from app.core.config import Settings
from app.main import create_app
from tests.test_migration_0002 import ensure_test_database, upgrade_head_guarded
from tests.test_project_domain import _make_directory_link

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def engine() -> Iterator[Engine]:
    url = ensure_test_database()
    upgrade_head_guarded(url)
    eng = create_engine(url, connect_args={"connect_timeout": 3})
    yield eng
    eng.dispose()


@pytest.fixture(scope="module")
def workspace(tmp_path_factory: pytest.TempPathFactory) -> Path:
    root = tmp_path_factory.mktemp("p2ws")
    (root / "repo-a").mkdir()
    (root / "repo-b").mkdir()
    return root


@pytest.fixture()
def client(engine: Engine, workspace: Path) -> Iterator[TestClient]:
    settings = Settings(_env_file=None, p2_workspace_root=str(workspace))
    with TestClient(create_app(settings=settings, engine=engine)) as c:
        yield c


def _key() -> str:
    return str(uuid4())


def _create_project(client: TestClient, name: str = "API项目", key: str | None = None) -> dict:
    resp = client.post(
        "/api/v1/projects", json={"name": name}, headers={"Idempotency-Key": key or _key()}
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def _register_repo(
    client: TestClient, path: str, key: str | None = None, name: str | None = None
) -> dict:
    body: dict = {"path": path}
    if name is not None:
        body["name"] = name
    resp = client.post(
        "/api/v1/repositories", json=body, headers={"Idempotency-Key": key or _key()}
    )
    assert resp.status_code in (200, 201), resp.text
    return resp.json()


def _link(
    client: TestClient, project_id: str, repository_id: str, key: str | None = None
) -> Response:
    return client.post(
        f"/api/v1/projects/{project_id}/repositories",
        json={"repository_id": repository_id},
        headers={"Idempotency-Key": key or _key()},
    )


def _assert_unified_error(resp: Response, status: int, code: str) -> None:
    assert resp.status_code == status
    body = resp.json()
    assert set(body.keys()) == {"code", "message", "request_id"}
    assert body["code"] == code


class TestProjectApi:
    def test_create_and_detail(self, client: TestClient) -> None:
        project = _create_project(client, "创建与详情")
        assert project["status"] == "active"
        assert project["tech_stack"] == []
        assert project["goal"] is None
        resp = client.get(f"/api/v1/projects/{project['id']}")
        assert resp.status_code == 200
        assert resp.json() == project

    def test_create_requires_idempotency_key(self, client: TestClient) -> None:
        resp = client.post("/api/v1/projects", json={"name": "无键"})
        _assert_unified_error(resp, 400, "idempotency_key_required")
        resp = client.post(
            "/api/v1/projects", json={"name": "空键"}, headers={"Idempotency-Key": ""}
        )
        _assert_unified_error(resp, 400, "idempotency_key_required")
        resp = client.post(
            "/api/v1/projects", json={"name": "长键"}, headers={"Idempotency-Key": "k" * 129}
        )
        _assert_unified_error(resp, 422, "idempotency_key_invalid")

    def test_create_replay_conflict_and_new_key(self, client: TestClient) -> None:
        key = _key()
        name = f"幂等-{uuid4()}"
        first = client.post(
            "/api/v1/projects", json={"name": name}, headers={"Idempotency-Key": key}
        )
        assert first.status_code == 201
        replay = client.post(
            "/api/v1/projects", json={"name": name}, headers={"Idempotency-Key": key}
        )
        assert replay.status_code == 201
        assert replay.json()["id"] == first.json()["id"]
        conflict = client.post(
            "/api/v1/projects", json={"name": name + "改"}, headers={"Idempotency-Key": key}
        )
        _assert_unified_error(conflict, 409, "idempotency_conflict")
        other = client.post(
            "/api/v1/projects", json={"name": name}, headers={"Idempotency-Key": _key()}
        )
        assert other.status_code == 201
        assert other.json()["id"] != first.json()["id"]
        listing = client.get("/api/v1/projects", params={"limit": 200}).json()
        assert sum(1 for p in listing["items"] if p["name"] == name) == 2

    def test_create_validation_unified_422(self, client: TestClient) -> None:
        resp = client.post(
            "/api/v1/projects", json={}, headers={"Idempotency-Key": _key()}
        )
        _assert_unified_error(resp, 422, "validation_error")
        resp = client.post(
            "/api/v1/projects",
            json={"name": "x", "unknown": 1},
            headers={"Idempotency-Key": _key()},
        )
        _assert_unified_error(resp, 422, "validation_error")

    def test_list_filter_and_pagination(self, client: TestClient) -> None:
        names = [f"列表API-{uuid4()}" for _ in range(3)]
        projects = [_create_project(client, n) for n in names]
        archive_key = _key()
        resp = client.patch(
            f"/api/v1/projects/{projects[0]['id']}",
            json={"expected_updated_at": projects[0]["updated_at"], "status": "archived"},
            headers={"Idempotency-Key": archive_key},
        )
        assert resp.status_code == 200
        archived = client.get("/api/v1/projects", params={"status": "archived", "limit": 200})
        assert projects[0]["id"] in {p["id"] for p in archived.json()["items"]}
        page = client.get("/api/v1/projects", params={"limit": 2, "offset": 0}).json()
        assert len(page["items"]) == 2
        assert page["limit"] == 2 and page["offset"] == 0

    def test_detail_404_unified(self, client: TestClient) -> None:
        resp = client.get(f"/api/v1/projects/{uuid4()}")
        _assert_unified_error(resp, 404, "project_not_found")

    def test_patch_metadata_and_version_conflict(self, client: TestClient) -> None:
        project = _create_project(client, "补丁")
        resp = client.patch(
            f"/api/v1/projects/{project['id']}",
            json={"expected_updated_at": project["updated_at"], "name": "补丁改", "goal": "G"},
            headers={"Idempotency-Key": _key()},
        )
        assert resp.status_code == 200
        updated = resp.json()
        assert updated["name"] == "补丁改" and updated["goal"] == "G"
        assert updated["updated_at"] != project["updated_at"]
        stale = client.patch(
            f"/api/v1/projects/{project['id']}",
            json={"expected_updated_at": project["updated_at"], "name": "过期"},
            headers={"Idempotency-Key": _key()},
        )
        _assert_unified_error(stale, 409, "version_conflict")
        cleared = client.patch(
            f"/api/v1/projects/{project['id']}",
            json={"expected_updated_at": updated["updated_at"], "goal": None},
            headers={"Idempotency-Key": _key()},
        )
        assert cleared.status_code == 200
        assert cleared.json()["goal"] is None
        assert cleared.json()["name"] == "补丁改"

    def test_patch_invalid_bodies(self, client: TestClient) -> None:
        project = _create_project(client, "非法补丁")
        resp = client.patch(
            f"/api/v1/projects/{project['id']}",
            json={"expected_updated_at": project["updated_at"], "name": None},
            headers={"Idempotency-Key": _key()},
        )
        _assert_unified_error(resp, 422, "invalid_patch")
        resp = client.patch(
            f"/api/v1/projects/{project['id']}",
            json={"expected_updated_at": "2026-12-16T12:00:00", "name": "naive"},
            headers={"Idempotency-Key": _key()},
        )
        _assert_unified_error(resp, 422, "validation_error")
        resp = client.patch(
            f"/api/v1/projects/{project['id']}",
            json={"expected_updated_at": project["updated_at"], "bogus": 1},
            headers={"Idempotency-Key": _key()},
        )
        _assert_unified_error(resp, 422, "validation_error")

    def test_patch_replay_single_version_bump(self, client: TestClient) -> None:
        project = _create_project(client, "补丁幂等")
        key = _key()
        body = {"expected_updated_at": project["updated_at"], "name": "补丁幂等改"}
        first = client.patch(
            f"/api/v1/projects/{project['id']}", json=body, headers={"Idempotency-Key": key}
        )
        assert first.status_code == 200
        replay = client.patch(
            f"/api/v1/projects/{project['id']}", json=body, headers={"Idempotency-Key": key}
        )
        assert replay.status_code == 200
        assert replay.json() == first.json()
        current = client.get(f"/api/v1/projects/{project['id']}").json()
        assert current["updated_at"] == first.json()["updated_at"]


class TestArchivedRules:
    def _archived_with_link(self, client: TestClient, workspace: Path) -> tuple[dict, dict]:
        project = _create_project(client, f"归档-{uuid4()}")
        repository = _register_repo(client, str(workspace / "repo-a"))
        resp = _link(client, project["id"], repository["id"])
        assert resp.status_code == 201
        patched = client.patch(
            f"/api/v1/projects/{project['id']}",
            json={"expected_updated_at": project["updated_at"], "status": "archived"},
            headers={"Idempotency-Key": _key()},
        )
        assert patched.status_code == 200
        return patched.json(), repository

    def test_archived_read_only(self, client: TestClient, workspace: Path) -> None:
        archived, repository = self._archived_with_link(client, workspace)
        assert archived["status"] == "archived"
        resp = client.patch(
            f"/api/v1/projects/{archived['id']}",
            json={"expected_updated_at": archived["updated_at"], "name": "归档改名"},
            headers={"Idempotency-Key": _key()},
        )
        _assert_unified_error(resp, 409, "project_archived")
        resp = _link(client, archived["id"], repository["id"])
        _assert_unified_error(resp, 409, "project_archived")
        resp = client.delete(
            f"/api/v1/projects/{archived['id']}/repositories/{repository['id']}",
            headers={"Idempotency-Key": _key()},
        )
        _assert_unified_error(resp, 409, "project_archived")
        assert client.get(f"/api/v1/projects/{archived['id']}").status_code == 200

    def test_reactivation_must_be_pure(self, client: TestClient, workspace: Path) -> None:
        archived, _ = self._archived_with_link(client, workspace)
        mixed = client.patch(
            f"/api/v1/projects/{archived['id']}",
            json={
                "expected_updated_at": archived["updated_at"],
                "status": "active",
                "name": "混合",
            },
            headers={"Idempotency-Key": _key()},
        )
        _assert_unified_error(mixed, 409, "project_archived")
        pure = client.patch(
            f"/api/v1/projects/{archived['id']}",
            json={"expected_updated_at": archived["updated_at"], "status": "active"},
            headers={"Idempotency-Key": _key()},
        )
        assert pure.status_code == 200
        assert pure.json()["status"] == "active"
        assert pure.json()["updated_at"] != archived["updated_at"]

    def test_unlink_after_reactivation(self, client: TestClient, workspace: Path) -> None:
        archived, repository = self._archived_with_link(client, workspace)
        reactivated = client.patch(
            f"/api/v1/projects/{archived['id']}",
            json={"expected_updated_at": archived["updated_at"], "status": "active"},
            headers={"Idempotency-Key": _key()},
        ).json()
        assert reactivated["status"] == "active"
        resp = client.delete(
            f"/api/v1/projects/{archived['id']}/repositories/{repository['id']}",
            headers={"Idempotency-Key": _key()},
        )
        assert resp.status_code == 204


class TestRepositoryApi:
    def test_register_defaults_and_identity(self, client: TestClient, workspace: Path) -> None:
        repository = _register_repo(client, str(workspace / "repo-a"))
        assert repository["name"] == "repo-a"
        assert repository["path_normalized"] == str((workspace / "repo-a").resolve())
        assert repository["availability_status"] == "available"
        detail = client.get(f"/api/v1/repositories/{repository['id']}")
        assert detail.status_code == 200
        assert detail.json() == repository

    def test_register_custom_name_and_relative_path(
        self, client: TestClient, workspace: Path
    ) -> None:
        repository = _register_repo(client, "repo-b", name="自定义名")
        assert repository["name"] == "自定义名"
        assert repository["path_normalized"] == str((workspace / "repo-b").resolve())

    def test_duplicate_identity_returns_existing(
        self, client: TestClient, workspace: Path
    ) -> None:
        first = _register_repo(client, str(workspace / "repo-a"))
        again = client.post(
            "/api/v1/repositories",
            json={"path": str(workspace / "repo-a"), "name": "另一个名字"},
            headers={"Idempotency-Key": _key()},
        )
        assert again.status_code == 200
        assert again.json()["id"] == first["id"]
        assert again.json()["name"] == first["name"]

    def test_register_replay(self, client: TestClient, workspace: Path) -> None:
        fresh = workspace / f"repo-replay-{uuid4()}"
        fresh.mkdir()
        key = _key()
        first = client.post(
            "/api/v1/repositories",
            json={"path": str(fresh)},
            headers={"Idempotency-Key": key},
        )
        assert first.status_code == 201
        replay = client.post(
            "/api/v1/repositories",
            json={"path": str(fresh)},
            headers={"Idempotency-Key": key},
        )
        assert replay.status_code == 201
        assert replay.json()["id"] == first.json()["id"]

    def test_register_requires_key(self, client: TestClient, workspace: Path) -> None:
        resp = client.post("/api/v1/repositories", json={"path": str(workspace / "repo-a")})
        _assert_unified_error(resp, 400, "idempotency_key_required")

    def test_no_public_patch_and_discover_enabled(
        self, client: TestClient, workspace: Path
    ) -> None:
        repository = _register_repo(client, str(workspace / "repo-a"))
        resp = client.patch(
            f"/api/v1/repositories/{repository['id']}",
            json={"name": "x"},
            headers={"Idempotency-Key": _key()},
        )
        _assert_unified_error(resp, 405, "http_405")
        # T2 authorize: POST /repositories/discover is now a frozen public
        # endpoint (API contract R2.3 §3); the old "not yet implemented" 405
        # expectation is replaced by the frozen 200 contract, not dropped.
        resp = client.post(
            "/api/v1/repositories/discover", json={}, headers={"Idempotency-Key": _key()}
        )
        assert resp.status_code == 200, resp.text
        assert set(resp.json()) == {"items", "truncated", "scan_complete", "scan_error_count"}

    def test_list_and_404(self, client: TestClient, workspace: Path) -> None:
        _register_repo(client, str(workspace / "repo-a"))
        listing = client.get("/api/v1/repositories", params={"limit": 200}).json()
        assert len(listing["items"]) >= 1
        _assert_unified_error(
            client.get(f"/api/v1/repositories/{uuid4()}"), 404, "repository_not_found"
        )


class TestPathSecurity:
    def test_outside_root_and_prefix_sibling_rejected(
        self, client: TestClient, workspace: Path
    ) -> None:
        evil = workspace.parent / (workspace.name + "-evil")
        evil.mkdir(exist_ok=True)
        resp = client.post(
            "/api/v1/repositories",
            json={"path": str(evil)},
            headers={"Idempotency-Key": _key()},
        )
        _assert_unified_error(resp, 422, "path_validation_failed")
        assert "path_outside_workspace" in resp.json()["message"]
        assert str(workspace) not in resp.text
        assert str(evil) not in resp.text

    def test_traversal_rejected(self, client: TestClient, workspace: Path) -> None:
        resp = client.post(
            "/api/v1/repositories",
            json={"path": "../outside"},
            headers={"Idempotency-Key": _key()},
        )
        _assert_unified_error(resp, 422, "path_validation_failed")
        assert "path_outside_workspace" in resp.json()["message"]

    def test_missing_and_non_directory(self, client: TestClient, workspace: Path) -> None:
        resp = client.post(
            "/api/v1/repositories",
            json={"path": "does-not-exist"},
            headers={"Idempotency-Key": _key()},
        )
        _assert_unified_error(resp, 422, "path_validation_failed")
        assert "path_not_found" in resp.json()["message"]
        a_file = workspace / "file.txt"
        a_file.write_text("x", encoding="utf-8")
        resp = client.post(
            "/api/v1/repositories",
            json={"path": "file.txt"},
            headers={"Idempotency-Key": _key()},
        )
        _assert_unified_error(resp, 422, "path_validation_failed")
        assert "path_not_directory" in resp.json()["message"]

    def test_symlink_escape_rejected(self, client: TestClient, workspace: Path) -> None:
        outside = workspace.parent / "symlink-target"
        outside.mkdir(exist_ok=True)
        link = workspace / "escape-link"
        if not link.exists():
            if not _make_directory_link(link, outside):
                pytest.skip(
                    "symlink/junction creation unsupported on this host (explicit, not a pass)"
                )
        resp = client.post(
            "/api/v1/repositories",
            json={"path": "escape-link"},
            headers={"Idempotency-Key": _key()},
        )
        _assert_unified_error(resp, 422, "path_validation_failed")
        assert "path_outside_workspace" in resp.json()["message"]
        assert str(outside) not in resp.text

    def test_root_unset_fail_closed(self, engine: Engine, workspace: Path) -> None:
        settings = Settings(_env_file=None, p2_workspace_root=None)
        with TestClient(create_app(settings=settings, engine=engine)) as c:
            resp = c.post(
                "/api/v1/repositories",
                json={"path": str(workspace / "repo-a")},
                headers={"Idempotency-Key": _key()},
            )
            _assert_unified_error(resp, 503, "workspace_root_unavailable")

    def test_root_invalid_fail_closed(self, engine: Engine, workspace: Path) -> None:
        a_file = workspace / "root-as-file.txt"
        a_file.write_text("x", encoding="utf-8")
        settings = Settings(_env_file=None, p2_workspace_root=str(a_file))
        with TestClient(create_app(settings=settings, engine=engine)) as c:
            resp = c.post(
                "/api/v1/repositories",
                json={"path": "repo-a"},
                headers={"Idempotency-Key": _key()},
            )
            _assert_unified_error(resp, 503, "workspace_root_unavailable")


class TestAssociationApi:
    def test_link_idempotent_and_replay(self, client: TestClient, workspace: Path) -> None:
        project = _create_project(client, f"关联-{uuid4()}")
        repository = _register_repo(client, str(workspace / "repo-a"))
        key = _key()
        first = _link(client, project["id"], repository["id"], key)
        assert first.status_code == 201
        replay = _link(client, project["id"], repository["id"], key)
        assert replay.status_code == 201
        assert replay.json()["id"] == first.json()["id"]
        duplicate = _link(client, project["id"], repository["id"])
        assert duplicate.status_code == 200
        assert duplicate.json()["id"] == first.json()["id"]

    def test_link_missing_targets(self, client: TestClient, workspace: Path) -> None:
        project = _create_project(client, "缺失目标")
        repository = _register_repo(client, str(workspace / "repo-a"))
        _assert_unified_error(
            _link(client, str(uuid4()), repository["id"]), 404, "project_not_found"
        )
        _assert_unified_error(
            _link(client, project["id"], str(uuid4())), 404, "repository_not_found"
        )

    def test_link_preserves_project_version(self, client: TestClient, workspace: Path) -> None:
        project = _create_project(client, "版本不变")
        repository = _register_repo(client, str(workspace / "repo-a"))
        resp = _link(client, project["id"], repository["id"])
        assert resp.status_code == 201
        after = client.get(f"/api/v1/projects/{project['id']}").json()
        assert after["updated_at"] == project["updated_at"]

    def test_list_linked_and_unlink_preserves_history(
        self, client: TestClient, workspace: Path
    ) -> None:
        project = _create_project(client, f"解除-{uuid4()}")
        repo_a = _register_repo(client, str(workspace / "repo-a"))
        repo_b = _register_repo(client, str(workspace / "repo-b"))
        first_a = _link(client, project["id"], repo_a["id"])
        assert first_a.status_code == 201
        assert _link(client, project["id"], repo_b["id"]).status_code == 201
        linked = client.get(f"/api/v1/projects/{project['id']}/repositories").json()
        assert {r["id"] for r in linked["items"]} == {repo_a["id"], repo_b["id"]}
        key = _key()
        unlink = client.delete(
            f"/api/v1/projects/{project['id']}/repositories/{repo_a['id']}",
            headers={"Idempotency-Key": key},
        )
        assert unlink.status_code == 204
        replay = client.delete(
            f"/api/v1/projects/{project['id']}/repositories/{repo_a['id']}",
            headers={"Idempotency-Key": key},
        )
        assert replay.status_code == 204  # stored 204 replay
        assert client.get(f"/api/v1/repositories/{repo_a['id']}").status_code == 200
        assert client.get(f"/api/v1/projects/{project['id']}").status_code == 200
        remaining = client.get(f"/api/v1/projects/{project['id']}/repositories").json()
        assert {r["id"] for r in remaining["items"]} == {repo_b["id"]}
        relink = _link(client, project["id"], repo_a["id"])
        assert relink.status_code == 201
        assert relink.json()["id"] != first_a.json()["id"]  # NEW association row
        missing = client.delete(
            f"/api/v1/projects/{project['id']}/repositories/{uuid4()}",
            headers={"Idempotency-Key": _key()},
        )
        _assert_unified_error(missing, 404, "association_not_found")

    def test_unlink_requires_key(self, client: TestClient, workspace: Path) -> None:
        project = _create_project(client, "解除无键")
        repository = _register_repo(client, str(workspace / "repo-a"))
        _link(client, project["id"], repository["id"])
        resp = client.delete(
            f"/api/v1/projects/{project['id']}/repositories/{repository['id']}"
        )
        _assert_unified_error(resp, 400, "idempotency_key_required")

    def test_shared_repository_across_projects(
        self, client: TestClient, workspace: Path
    ) -> None:
        project_a = _create_project(client, f"共享A-{uuid4()}")
        project_b = _create_project(client, f"共享B-{uuid4()}")
        shared = _register_repo(client, str(workspace / "repo-a"))
        assert _link(client, project_a["id"], shared["id"]).status_code == 201
        assert _link(client, project_b["id"], shared["id"]).status_code == 201
        unlink = client.delete(
            f"/api/v1/projects/{project_a['id']}/repositories/{shared['id']}",
            headers={"Idempotency-Key": _key()},
        )
        assert unlink.status_code == 204
        b_linked = client.get(f"/api/v1/projects/{project_b['id']}/repositories").json()
        assert shared["id"] in {r["id"] for r in b_linked["items"]}
        assert client.get(f"/api/v1/repositories/{shared['id']}").status_code == 200


class TestConcurrentIdempotency:
    def test_concurrent_same_key_single_resource(
        self, client: TestClient, workspace: Path
    ) -> None:
        key = _key()
        name = f"并发幂等-{uuid4()}"
        barrier = threading.Barrier(2)
        results: list[dict] = []
        errors: list[BaseException] = []

        def worker() -> None:
            try:
                barrier.wait(timeout=10)
                resp = client.post(
                    "/api/v1/projects",
                    json={"name": name},
                    headers={"Idempotency-Key": key},
                )
                assert resp.status_code == 201, resp.text
                results.append(resp.json())
            except BaseException as exc:  # noqa: BLE001
                errors.append(exc)

        threads = [threading.Thread(target=worker) for _ in range(2)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=30)
        assert not errors, errors
        assert len(results) == 2
        assert results[0]["id"] == results[1]["id"]
        listing = client.get("/api/v1/projects", params={"limit": 200}).json()
        assert sum(1 for p in listing["items"] if p["name"] == name) == 1
