"""P2-T5 Contribution + Dossier integration tests (workbench_test only)."""

import json
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.domain.p2.entities import (
    EngineeringEvidence,
    GitSnapshot,
    ProjectAudit,
    ProjectContribution,
)
from app.domain.p2.enums import EvidenceSourceType
from app.main import create_app
from app.services import evidence as evidence_service
from app.services.evidence import AgentReportIntakeService
from tests.test_git_import_integration import _make_repo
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
    # Unique path per test invocation: workbench_test persists across runs.
    root = tmp_path / f"ws-{uuid4().hex[:10]}"
    root.mkdir()
    return root


@pytest.fixture()
def upload_root(tmp_path: Path) -> Path:
    root = tmp_path / "uploads"
    root.mkdir()
    return root


@pytest.fixture()
def settings(workspace: Path, upload_root: Path) -> Settings:
    return Settings(
        _env_file=None,
        p2_workspace_root=str(workspace),
        p2_upload_root=str(upload_root),
    )


@pytest.fixture()
def client(engine: Engine, settings: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(settings=settings, engine=engine)) as c:
        yield c


def _key() -> str:
    return str(uuid4())


def _project(client: TestClient, name: str = "记录项目") -> dict:
    resp = client.post(
        "/api/v1/projects", json={"name": name}, headers={"Idempotency-Key": _key()}
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def _declare(client: TestClient, project_id: str, etype: str, title: str) -> dict:
    resp = client.post(
        f"/api/v1/projects/{project_id}/evidence",
        json={
            "evidence_type": etype,
            "title": title,
            "source_reference": f"ref/{title}",
            "locator_json": {},
        },
        headers={"Idempotency-Key": _key()},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def _contribution(client: TestClient, project_id: str, *, key: str | None = None, **ov):
    body: dict = {
        "responsibility_area": "后端开发",
        "claimed_tasks": ["任务1"],
        "claimed_design_decisions": ["决策1"],
        "claimed_implementation": ["实现1"],
        "claimed_testing": ["测试1"],
        "claimed_reviews": ["评审1"],
        "ai_assistance_level": "limited",
        "self_assessed_proficiency": "competent",
        "notes": "说明",
        "related_evidence_ids": [],
    }
    body.update(ov)
    return client.post(
        f"/api/v1/projects/{project_id}/contributions",
        json=body,
        headers={"Idempotency-Key": key or _key()},
    )


class TestContributionApi:
    def test_create_replay_versions_and_list(self, client: TestClient) -> None:
        project = _project(client)
        ev1 = _declare(client, project["id"], "design", "设计1")
        ev2 = _declare(client, project["id"], "test", "测试1")
        key = _key()
        first = _contribution(
            client,
            project["id"],
            key=key,
            related_evidence_ids=[ev2["id"], ev1["id"]],
        )
        assert first.status_code == 201, first.text
        body = first.json()
        assert body["version_number"] == 1
        assert body["project_id"] == project["id"]
        assert body["related_evidence_ids"] == [ev2["id"], ev1["id"]]
        assert body["ai_assistance_level"] == "limited"
        assert body["self_assessed_proficiency"] == "competent"
        assert body["parent_contribution_id"] is None
        assert "contribution_percentage" not in body
        assert "verification_status" not in body
        replay = _contribution(
            client,
            project["id"],
            key=key,
            related_evidence_ids=[ev2["id"], ev1["id"]],
        )
        assert replay.status_code == 201 and replay.json() == body
        conflict = _contribution(client, project["id"], key=key, notes="changed")
        assert conflict.status_code == 409
        assert conflict.json()["code"] == "idempotency_conflict"
        second = _contribution(
            client,
            project["id"],
            parent_contribution_id=body["id"],
            self_assessed_proficiency=None,
            ai_assistance_level="substantial",
            related_evidence_ids=[ev1["id"]],
        )
        assert second.status_code == 201
        body2 = second.json()
        assert body2["version_number"] == 2
        assert body2["parent_contribution_id"] == body["id"]
        assert body2["self_assessed_proficiency"] is None
        listing = client.get(f"/api/v1/projects/{project['id']}/contributions")
        assert listing.status_code == 200
        assert len(listing.json()["items"]) == 2
        assert {item["id"] for item in listing.json()["items"]} == {
            body["id"],
            body2["id"],
        }

    def test_reference_and_validation_errors(self, client: TestClient) -> None:
        project_a = _project(client, "A")
        project_b = _project(client, "B")
        ev_a = _declare(client, project_a["id"], "design", "A design")
        ev_b = _declare(client, project_b["id"], "design", "B design")
        # duplicate related ids
        dup = _contribution(
            client, project_a["id"], related_evidence_ids=[ev_a["id"], ev_a["id"]]
        )
        assert dup.status_code == 422
        assert dup.json()["code"] == "duplicate_evidence_reference"
        # too many ids (>200) rejected before existence
        too_many = _contribution(
            client, project_a["id"], related_evidence_ids=[str(uuid4()) for _ in range(201)]
        )
        assert too_many.status_code == 422
        assert too_many.json()["code"] == "validation_error"
        # missing evidence -> 404 evidence_not_found
        missing = _contribution(client, project_a["id"], related_evidence_ids=[str(uuid4())])
        assert missing.status_code == 404
        assert missing.json()["code"] == "evidence_not_found"
        # foreign evidence -> 422 cross_project_reference
        foreign = _contribution(client, project_b["id"], related_evidence_ids=[ev_a["id"]])
        assert foreign.status_code == 422
        assert foreign.json()["code"] == "cross_project_reference"
        # foreign parent contribution
        parent = _contribution(client, project_a["id"]).json()
        bad_parent = _contribution(
            client, project_b["id"], parent_contribution_id=parent["id"]
        )
        assert bad_parent.status_code == 422
        assert bad_parent.json()["code"] == "cross_project_reference"
        # extra field / invalid enum -> 422 validation_error
        extra = _contribution(client, project_a["id"], source_type="user_declared")
        assert extra.status_code == 422 and extra.json()["code"] == "validation_error"
        bad_enum = _contribution(client, project_a["id"], ai_assistance_level="extreme")
        assert bad_enum.status_code == 422 and bad_enum.json()["code"] == "validation_error"
        # archived gate / refs-before-archive order / replay
        good_key = _key()
        good = _contribution(client, project_a["id"], key=good_key)
        assert good.status_code == 201
        archived = client.patch(
            f"/api/v1/projects/{project_a['id']}",
            json={
                "expected_updated_at": project_a["updated_at"],
                "status": "archived",
            },
            headers={"Idempotency-Key": _key()},
        )
        assert archived.status_code == 200
        key = _key()
        blocked = _contribution(client, project_a["id"], key=key)
        assert blocked.status_code == 409
        assert blocked.json()["code"] == "project_archived"
        cross_archived = _contribution(
            client, project_a["id"], related_evidence_ids=[ev_b["id"]]
        )
        assert cross_archived.status_code == 422
        assert cross_archived.json()["code"] == "cross_project_reference"
        replay = _contribution(client, project_a["id"], key=good_key)
        assert replay.status_code == 201 and replay.json() == good.json()
        assert client.get(f"/api/v1/projects/{project_a['id']}/contributions").status_code == 200
        assert client.get(f"/api/v1/projects/{uuid4()}/contributions").status_code == 404


class TestDossierApi:
    def test_dossier_partitions_and_determinism(
        self, client: TestClient, engine: Engine, settings: Settings, workspace: Path
    ) -> None:
        project = _project(client, "Dossier项目")
        # linked repository + snapshot
        repo, sha = _make_repo(workspace, "demo")
        registered = client.post(
            "/api/v1/repositories",
            json={"path": str(repo)},
            headers={"Idempotency-Key": _key()},
        ).json()
        link = client.post(
            f"/api/v1/projects/{project['id']}/repositories",
            json={"repository_id": registered["id"]},
            headers={"Idempotency-Key": _key()},
        )
        assert link.status_code in (200, 201)
        snapshot = client.post(
            f"/api/v1/repositories/{registered['id']}/snapshots",
            json={"commit_sha": sha},
            headers={"Idempotency-Key": _key()},
        )
        assert snapshot.status_code == 201
        snap = snapshot.json()
        # evidences across provenance types
        decl1 = _declare(client, project["id"], "design", "设计声明")
        decl2 = _declare(client, project["id"], "test", "测试声明")
        upload = client.post(
            f"/api/v1/projects/{project['id']}/evidence/uploads",
            files={"file": ("notes.txt", b"hello upload", "text/plain")},
            data={"evidence_type": "implementation", "title": "上传材料"},
            headers={"Idempotency-Key": _key()},
        )
        assert upload.status_code == 201
        upload_ev = upload.json()
        agent_ev = AgentReportIntakeService(engine, settings).create_agent_report(
            UUID(project["id"]),
            evidence_type="review",
            title="Agent 报告",
            report_body="report body",
            agent_integration_id="i1",
            agent_name="agent",
            agent_run_id="r1",
        )
        with Session(engine) as session:
            with session.begin():
                git_ev = evidence_service.create_git_metadata_evidence(
                    session,
                    UUID(project["id"]),
                    evidence_type="implementation",
                    title="git 元数据",
                    description=None,
                    source_reference="snap",
                    locator_json={"path": "README.md"},
                    verification_json={
                        "check_action": "read",
                        "checked_at": "2026-12-16T00:00:00Z",
                        "tool": "git",
                        "result": "ok",
                    },
                    repository_id=UUID(registered["id"]),
                    snapshot_id=UUID(snap["id"]),
                    commit_sha=sha,
                )
                sys_ev = evidence_service.create_system_verified_evidence(
                    session,
                    UUID(project["id"]),
                    evidence_type="test",
                    title="系统验证",
                    description=None,
                    source_reference="run",
                    locator_json={},
                    verification_json={
                        "action": "run",
                        "verified_at": "2026-12-16T00:00:00Z",
                        "tool": "pytest",
                        "tool_version": "8",
                        "input": "tests",
                        "result": "passed",
                    },
                )
        all_ev_ids = [decl1["id"], decl2["id"], upload_ev["id"], agent_ev["id"]]
        # two audits: v1 confirmed then v2 parented & confirmed (supersedes v1)
        a1 = client.post(
            f"/api/v1/projects/{project['id']}/audits",
            json={"evidence_ids": all_ev_ids},
            headers={"Idempotency-Key": _key()},
        )
        assert a1.status_code == 201
        audit1 = a1.json()
        assert client.post(
            f"/api/v1/audits/{audit1['id']}/confirm",
            json={},
            headers={"Idempotency-Key": _key()},
        ).status_code == 200
        a2 = client.post(
            f"/api/v1/projects/{project['id']}/audits",
            json={"evidence_ids": all_ev_ids, "parent_audit_id": audit1["id"]},
            headers={"Idempotency-Key": _key()},
        )
        assert a2.status_code == 201
        audit2 = a2.json()
        assert client.post(
            f"/api/v1/audits/{audit2['id']}/confirm",
            json={},
            headers={"Idempotency-Key": _key()},
        ).status_code == 200
        # two contributions
        c1 = _contribution(client, project["id"]).json()
        c2 = _contribution(
            client, project["id"], parent_contribution_id=c1["id"], notes="第二版"
        ).json()
        resp = client.get(f"/api/v1/projects/{project['id']}/dossier")
        assert resp.status_code == 200, resp.text
        assert resp.headers["content-type"].startswith("application/json")
        raw = resp.content
        data = json.loads(raw)
        assert list(data.keys()) == [
            "project",
            "repositories",
            "snapshots",
            "evidence",
            "audit",
            "contributions",
            "truncation",
        ]
        assert data["project"]["id"] == project["id"]
        assert len(data["repositories"]) == 1
        repo_item = data["repositories"][0]
        assert repo_item["id"] == registered["id"]
        assert set(repo_item["link"]) == {"id", "created_at"}
        assert len(data["snapshots"]) == 1
        group = data["snapshots"][0]
        assert group["repository_id"] == registered["id"]
        assert group["total_count"] == 1
        assert len(group["items"]) == 1
        assert group["items"][0]["commit_sha"] == sha
        evidence_part = data["evidence"]
        assert evidence_part["total_count"] == 6
        assert len(evidence_part["items"]) == 6
        assert set(evidence_part["source_type_counts"]) == {
            "git_metadata",
            "user_uploaded",
            "user_declared",
            "agent_reported",
            "system_verified",
        }
        assert evidence_part["source_type_counts"] == {
            "git_metadata": 1,
            "user_uploaded": 1,
            "user_declared": 2,
            "agent_reported": 1,
            "system_verified": 1,
        }
        assert evidence_part["pagination"]["limit"] == 200
        assert evidence_part["pagination"]["offset"] == 0
        # provenance not merged: distinct source_type/verification_status on items
        by_id = {item["id"]: item for item in evidence_part["items"]}
        assert by_id[git_ev["id"]]["source_type"] == "git_metadata"
        assert by_id[git_ev["id"]]["verification_status"] == "source_checked"
        assert by_id[sys_ev["id"]]["source_type"] == "system_verified"
        assert by_id[upload_ev["id"]]["source_type"] == "user_uploaded"
        assert by_id[agent_ev["id"]]["source_type"] == "agent_reported"
        assert by_id[agent_ev["id"]]["verification_status"] == "unverified"
        audit_part = data["audit"]
        assert audit_part["latest_confirmed"]["id"] == audit2["id"]
        assert audit_part["latest_confirmed"]["provider_name"] == "fixture"
        assert audit_part["latest_confirmed"]["status"] == "confirmed"
        assert audit_part["latest_confirmed"]["confirmed_at"] is not None
        assert len(audit_part["history"]) == 2
        assert set(audit_part["history"][0]) == {
            "id",
            "version_number",
            "status",
            "created_at",
        }
        contrib_part = data["contributions"]
        assert contrib_part["latest"]["id"] == c2["id"]
        assert contrib_part["latest"]["version_number"] == 2
        assert len(contrib_part["history"]) == 2
        assert set(contrib_part["history"][0]) == {
            "id",
            "version_number",
            "responsibility_area",
            "created_at",
        }
        assert data["truncation"] == {
            "snapshots": False,
            "evidence": False,
            "audit": False,
            "contributions": False,
            "repositories": False,
            "policy": "p2-dossier-truncation-v1",
        }
        # same DB state => byte-identical response
        resp2 = client.get(f"/api/v1/projects/{project['id']}/dossier")
        assert resp2.content == raw
        # 404
        missing = client.get(f"/api/v1/projects/{uuid4()}/dossier")
        assert missing.status_code == 404
        assert missing.json()["code"] == "project_not_found"


def _seed_bulk_project(engine: Engine, client: TestClient) -> tuple[dict, dict]:
    project = _project(client, "大记录项目")
    repo, _sha = _make_repo(Path(client.app.state.settings.p2_workspace_root), "bulk-repo")
    registered = client.post(
        "/api/v1/repositories",
        json={"path": str(repo)},
        headers={"Idempotency-Key": _key()},
    ).json()
    client.post(
        f"/api/v1/projects/{project['id']}/repositories",
        json={"repository_id": registered["id"]},
        headers={"Idempotency-Key": _key()},
    )
    pid = UUID(project["id"])
    rid = UUID(registered["id"])
    base = datetime(2026, 1, 1, tzinfo=UTC)
    with Session(engine) as session:
        with session.begin():
            for i in range(25):
                ts = base + timedelta(seconds=i)
                session.add(
                    GitSnapshot(
                        repository_id=rid,
                        commit_sha=f"{i:040x}",
                        tree_sha=f"{i:040x}",
                        parent_commit_shas=[],
                        author_name="A",
                        author_email="a@e",
                        committer_name="C",
                        committer_email="c@e",
                        author_timestamp=i,
                        committer_timestamp=i,
                        author_tz="+0000",
                        committer_tz="+0000",
                        commit_message="m",
                        commit_message_raw_b64="bQ==",
                        commit_encoding=None,
                        imported_at=ts,
                        snapshot_status="available",
                        integrity_status="verified",
                        last_verified_at=ts,
                        file_count=0,
                        metadata_bytes=0,
                        importer_version="p2-t3-1.0",
                        created_at=ts,
                        updated_at=ts,
                    )
                )
            for i in range(1, 23):
                ts = base + timedelta(seconds=i)
                session.add(
                    ProjectAudit(
                        project_id=pid,
                        version_number=i,
                        parent_audit_id=None,
                        status="confirmed" if i == 22 else "failed",
                        provider_name="fixture",
                        provider_version="fixture-1.0.0",
                        template_version="p2-audit-template-1.0.0",
                        input_manifest_json={},
                        input_fingerprint="a" * 64,
                        output_json={} if i == 22 else None,
                        generated_at=ts if i == 22 else None,
                        confirmed_at=ts if i == 22 else None,
                        created_at=ts,
                        updated_at=ts,
                    )
                )
            for i in range(1, 26):
                ts = base + timedelta(seconds=i)
                session.add(
                    ProjectContribution(
                        project_id=pid,
                        version_number=i,
                        parent_contribution_id=None,
                        responsibility_area="area",
                        claimed_tasks=[],
                        claimed_design_decisions=[],
                        claimed_implementation=[],
                        claimed_testing=[],
                        claimed_reviews=[],
                        ai_assistance_level="none",
                        self_assessed_proficiency=None,
                        notes=None,
                        related_evidence_ids=[],
                        created_at=ts,
                        updated_at=ts,
                    )
                )
            for i in range(205):
                ts = base + timedelta(seconds=i)
                session.add(
                    EngineeringEvidence(
                        project_id=pid,
                        source_type=EvidenceSourceType.USER_DECLARED.value,
                        evidence_type="design",
                        title=f"evidence-{i}",
                        description=None,
                        source_reference=f"ref/{i}",
                        locator_json={},
                        content_hash=None,
                        verification_status="unverified",
                        verification_json=None,
                        created_by="local_user",
                        created_at=ts,
                        updated_at=ts,
                    )
                )
    return project, registered


class TestDossierLimitsAndTruncation:
    def test_bounded_lists_and_counts(
        self, client: TestClient, engine: Engine
    ) -> None:
        project, _registered = _seed_bulk_project(engine, client)
        resp = client.get(f"/api/v1/projects/{project['id']}/dossier")
        assert resp.status_code == 200, resp.text
        assert len(resp.content) <= 2 * 1024 * 1024
        data = json.loads(resp.content)
        assert data["snapshots"][0]["total_count"] == 25
        assert len(data["snapshots"][0]["items"]) == 20
        assert data["evidence"]["total_count"] == 205
        assert len(data["evidence"]["items"]) == 200
        assert data["evidence"]["source_type_counts"]["user_declared"] == 205
        assert sum(data["evidence"]["source_type_counts"].values()) == 205
        assert len(data["audit"]["history"]) == 20
        assert data["audit"]["latest_confirmed"]["version_number"] == 22
        assert data["contributions"]["latest"]["version_number"] == 25
        assert len(data["contributions"]["history"]) == 20
        assert data["truncation"]["policy"] == "p2-dossier-truncation-v1"

    def test_truncation_priority_and_all_removed(
        self, client: TestClient, engine: Engine, settings: Settings
    ) -> None:
        project, _registered = _seed_bulk_project(engine, client)
        full_resp = client.get(f"/api/v1/projects/{project['id']}/dossier")
        assert full_resp.status_code == 200
        full_bytes = full_resp.content
        # budget 1 byte smaller than full -> exactly P1 triggers (snapshot summary removed)
        budget_p1 = len(full_bytes) - 1
        settings_p1 = Settings(
            _env_file=None,
            p2_workspace_root=settings.p2_workspace_root,
            p2_upload_root=settings.p2_upload_root,
            p2_dossier_max_bytes=budget_p1,
        )
        with TestClient(create_app(settings=settings_p1, engine=engine)) as c1:
            resp = c1.get(f"/api/v1/projects/{project['id']}/dossier")
        assert resp.status_code == 200, resp.text
        data = json.loads(resp.content)
        assert data["truncation"]["snapshots"] is True
        assert data["truncation"]["contributions"] is False
        assert data["truncation"]["audit"] is False
        assert data["truncation"]["evidence"] is False
        assert data["truncation"]["repositories"] is False
        assert len(data["snapshots"][0]["items"]) == 19
        assert data["snapshots"][0]["total_count"] == 25
        assert data["evidence"]["total_count"] == 205
        # skeleton with every truncatable partition emptied
        skel = json.loads(full_bytes)
        skel["repositories"] = []
        for group in skel["snapshots"]:
            group["items"] = []
        skel["evidence"]["items"] = []
        skel["audit"]["latest_confirmed"] = None
        skel["audit"]["history"] = []
        skel["contributions"]["latest"] = None
        skel["contributions"]["history"] = []
        skel["truncation"] = {
            "snapshots": True,
            "evidence": True,
            "audit": True,
            "contributions": True,
            "repositories": True,
            "policy": "p2-dossier-truncation-v1",
        }
        skel_bytes = json.dumps(
            skel, ensure_ascii=False, separators=(",", ":"), allow_nan=False
        ).encode("utf-8")
        settings_skel = Settings(
            _env_file=None,
            p2_workspace_root=settings.p2_workspace_root,
            p2_upload_root=settings.p2_upload_root,
            p2_dossier_max_bytes=len(skel_bytes),
        )
        with TestClient(create_app(settings=settings_skel, engine=engine)) as c2:
            resp2 = c2.get(f"/api/v1/projects/{project['id']}/dossier")
        assert resp2.status_code == 200, resp2.text
        assert resp2.content == skel_bytes
        data2 = json.loads(resp2.content)
        assert all(
            data2["truncation"][key] is True
            for key in ("snapshots", "evidence", "audit", "contributions", "repositories")
        )
        # real counts preserved despite truncation
        assert data2["snapshots"][0]["total_count"] == 25
        assert data2["evidence"]["total_count"] == 205
        assert data2["evidence"]["source_type_counts"]["user_declared"] == 205
        assert data2["project"]["id"] == project["id"]
