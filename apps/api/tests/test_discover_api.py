"""P2-T2 Discovery HTTP endpoint tests (frozen API contract §3).

Endpoint-level guarantees: POST /repositories/discover is read-only, takes
no parameters (extra=forbid), needs no Idempotency-Key, scans only the
deployment-fixed workspace root, and maps failures to the frozen codes.
Uses real synthetic temporary repos; never imports or executes repo code.
"""

import hashlib
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from tests.test_git_import_integration import _git, _make_repo
from tests.test_project_domain import _make_directory_link


def _client(root: Path | None) -> TestClient:
    settings = Settings(_env_file=None, p2_workspace_root=(str(root) if root is not None else None))
    return TestClient(create_app(settings=settings))


@pytest.fixture
def workspace(tmp_path: Path) -> Iterator[Path]:
    root = tmp_path / "workspace"
    root.mkdir()
    yield root


def _snapshot_tree(root: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for path in sorted(root.rglob("*")):
        if path.is_file():
            out[path.relative_to(root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return out


class TestDiscoverEndpoint:
    def test_empty_body_and_empty_object_accepted(self, workspace: Path) -> None:
        _make_repo(workspace, "demo")
        client = _client(workspace)
        # No Idempotency-Key required; empty body and {} both accepted.
        for kwargs in ({}, {"json": {}}):
            resp = client.post("/api/v1/repositories/discover", **kwargs)
            assert resp.status_code == 200, resp.text
            body = resp.json()
            assert set(body) == {"items", "truncated", "scan_complete", "scan_error_count"}
            assert body["items"] == [
                {"path_relative": "demo", "name": "demo", "layout_status": "ok"}
            ]
            assert body["truncated"] is False
            assert body["scan_complete"] is True
            assert body["scan_error_count"] == 0
    def test_any_body_parameter_rejected(self, workspace: Path) -> None:
        client = _client(workspace)
        for payload in ({"path": "x"}, {"root": "C:/"}, {"max_depth": 9}):
            resp = client.post("/api/v1/repositories/discover", json=payload)
            assert resp.status_code == 422
            assert resp.json()["code"] == "validation_error"
    def test_workspace_root_unavailable_fail_closed(self) -> None:
        client = _client(None)
        resp = client.post("/api/v1/repositories/discover")
        assert resp.status_code == 503
        body = resp.json()
        assert body["code"] == "workspace_root_unavailable"
        assert set(body) == {"code", "message", "request_id"}
    def test_read_only_no_repository_mutation(self, workspace: Path) -> None:
        repo, _sha = _make_repo(workspace, "demo")
        before_head = _git(repo, "rev-parse", "HEAD")
        before_status = _git(repo, "status", "--porcelain")
        before_tree = _snapshot_tree(repo)
        client = _client(workspace)
        resp = client.post("/api/v1/repositories/discover")
        assert resp.status_code == 200
        assert _git(repo, "rev-parse", "HEAD") == before_head
        assert _git(repo, "status", "--porcelain") == before_status
        assert _snapshot_tree(repo) == before_tree
    def test_non_git_candidates_reported_not_registered(self, workspace: Path) -> None:
        # A directory containing a plain .git FILE/dir that is not a valid repo.
        fake = workspace / "not-repo"
        (fake / ".git").mkdir(parents=True)
        (fake / ".git" / "config").write_text("[core]\n", encoding="utf-8")
        client = _client(workspace)
        resp = client.post("/api/v1/repositories/discover")
        assert resp.status_code == 200
        items = resp.json()["items"]
        assert len(items) == 1
        assert items[0]["path_relative"] == "not-repo"
        assert items[0]["layout_status"] != "ok"
    def test_symlink_directory_not_followed(self, workspace: Path, tmp_path: Path) -> None:
        outside = tmp_path / "outside"
        outside.mkdir()
        _make_repo(outside, "hidden-repo")
        link = workspace / "link-out"
        if not _make_directory_link(link, outside):
            pytest.skip("symlink/junction creation unsupported on this host")
        client = _client(workspace)
        resp = client.post("/api/v1/repositories/discover")
        assert resp.status_code == 200
        assert resp.json()["items"] == []
    def test_no_idempotency_record_or_state_created(self, workspace: Path) -> None:
        # No Idempotency-Key is read or required; repeated calls return the same body.
        _make_repo(workspace, "demo")
        client = _client(workspace)
        first = client.post("/api/v1/repositories/discover")
        second = client.post(
            "/api/v1/repositories/discover", headers={"Idempotency-Key": "any-key"}
        )
        assert first.status_code == second.status_code == 200
        assert first.json() == second.json()
