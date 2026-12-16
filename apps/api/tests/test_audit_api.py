"""P2-T5 Audit API integration tests (workbench_test only)."""

from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.domain.p2.entities import AuditEvidenceLink, EngineeringEvidence
from app.main import create_app
from app.services import audits as audits_service
from app.services import fixture_provider
from tests.test_migration_0002 import ensure_test_database, upgrade_head_guarded

pytestmark = pytest.mark.integration

FIXED_NOW = datetime(2026, 12, 16, 12, 0, 0, tzinfo=UTC)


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


def _create_project(client: TestClient, name: str = "审计项目") -> dict:
    resp = client.post(
        "/api/v1/projects", json={"name": name}, headers={"Idempotency-Key": _key()}
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def _declare(client: TestClient, project_id: str, evidence_type: str, title: str) -> dict:
    resp = client.post(
        f"/api/v1/projects/{project_id}/evidence",
        json={
            "evidence_type": evidence_type,
            "title": title,
            "source_reference": f"ref/{title}",
            "locator_json": {},
        },
        headers={"Idempotency-Key": _key()},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def _create_audit(
    client: TestClient,
    project_id: str,
    evidence_ids: list[str],
    *,
    parent_audit_id: str | None = None,
    key: str | None = None,
):
    body: dict = {"evidence_ids": evidence_ids}
    if parent_audit_id is not None:
        body["parent_audit_id"] = parent_audit_id
    return client.post(
        f"/api/v1/projects/{project_id}/audits",
        json=body,
        headers={"Idempotency-Key": key or _key()},
    )


def _confirm(client: TestClient, audit_id: str, *, key: str | None = None, body=None):
    return client.post(
        f"/api/v1/audits/{audit_id}/confirm",
        json={} if body is None else body,
        headers={"Idempotency-Key": key or _key()},
    )


class TestAuditApi:
    def test_generation_links_determinism_and_versions(
        self, client: TestClient, engine: Engine, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(audits_service, "_now", lambda: FIXED_NOW)
        project = _create_project(client)
        declared: dict[str, dict] = {}
        for etype in (
            "design",
            "implementation",
            "test",
            "decision",
            "issue",
            "contribution",
            "review",
            "release",
            "other",
        ):
            declared[etype] = _declare(client, project["id"], etype, f"证据-{etype}")
        # rejected evidence created via DB (no public path creates rejected)
        with Session(engine) as session:
            with session.begin():
                rejected = EngineeringEvidence(
                    project_id=UUID(project["id"]),
                    source_type="user_declared",
                    evidence_type="design",
                    title="被拒绝的设计",
                    source_reference="ref/rejected",
                    locator_json={},
                    verification_status="rejected",
                    created_by="local_user",
                )
                session.add(rejected)
                session.flush()
                rejected_id = str(rejected.id)
        all_ids = [ev["id"] for ev in declared.values()] + [rejected_id]
        first = _create_audit(client, project["id"], all_ids)
        assert first.status_code == 201, first.text
        audit = first.json()
        assert audit["status"] == "review_required"
        assert audit["version_number"] == 1
        assert audit["provider_name"] == "fixture"
        assert audit["provider_version"] == "fixture-1.0.0"
        assert audit["template_version"] == "p2-audit-template-1.0.0"
        assert audit["generated_at"] == FIXED_NOW.isoformat()
        assert audit["confirmed_at"] is None
        manifest = audit["input_manifest_json"]
        assert set(manifest) == {
            "project_id",
            "project_updated_at",
            "repository_ids",
            "snapshot_refs",
            "evidence_ids",
            "evidence_content_hashes",
            "provider_name",
            "provider_version",
            "template_version",
            "generated_at",
        }
        assert manifest["evidence_ids"] == sorted(all_ids)
        assert manifest["generated_at"] == FIXED_NOW.isoformat()
        assert len(audit["input_fingerprint"]) == 64
        output = audit["output_json"]
        assert set(output) == {
            "project_overview",
            "goals",
            "architecture_summary",
            "implementation_summary",
            "engineering_decisions",
            "testing_summary",
            "issues_and_resolutions",
            "contribution_summary",
            "limitations",
            "risks",
            "evidence_links",
            "unverified_claims",
        }
        # mapped evidence referenced; rejected/other not in any evidence_ids
        assert output["architecture_summary"]["items"][0]["evidence_ids"] == [
            declared["design"]["id"]
        ]
        assert output["testing_summary"]["items"][0]["evidence_ids"] == [
            declared["test"]["id"]
        ]
        assert output["limitations"]["items"][0]["evidence_ids"] == []
        assert output["limitations"]["items"][0]["verification_marker"] == "unverified"
        referenced: set[str] = set()
        for section, value in output.items():
            if section in ("evidence_links", "unverified_claims"):
                continue
            for item in value["items"]:
                referenced.update(item["evidence_ids"])
        assert rejected_id not in referenced
        assert declared["other"]["id"] not in referenced
        links = output["evidence_links"]["items"]
        roles = {(link["claim_key"], link["evidence_id"], link["link_role"]) for link in links}
        assert ("project_overview[0]", rejected_id, "contradicts") in roles
        assert ("project_overview[0]", declared["other"]["id"], "context") in roles
        assert ("testing_summary[0]", declared["test"]["id"], "supports") in roles
        unverified_keys = {item["claim_key"] for item in output["unverified_claims"]["items"]}
        assert "limitations[0]" in unverified_keys
        assert "risks[0]" in unverified_keys
        # links persisted in same transaction, matching output_json
        with Session(engine) as session:
            db_links = session.scalars(
                select(AuditEvidenceLink).where(
                    AuditEvidenceLink.audit_id == UUID(audit["id"])
                )
            ).all()
            assert len(db_links) == len(links)
            assert {
                (row.claim_key, str(row.evidence_id), row.link_role) for row in db_links
            } == roles
        # deterministic: same input + fixed clock => same fingerprint & output
        second = _create_audit(client, project["id"], list(reversed(all_ids)))
        assert second.status_code == 201
        audit2 = second.json()
        assert audit2["version_number"] == 2
        assert audit2["input_fingerprint"] == audit["input_fingerprint"]
        assert audit2["output_json"] == output

        # parent review_required -> superseded on new version creation
        third = _create_audit(client, project["id"], all_ids, parent_audit_id=audit["id"])
        assert third.status_code == 201
        audit3 = third.json()
        assert audit3["version_number"] == 3
        v1 = client.get(f"/api/v1/audits/{audit['id']}").json()
        assert v1["status"] == "superseded"
        # superseded audit cannot be confirmed
        bad_confirm = _confirm(client, audit["id"])
        assert bad_confirm.status_code == 409
        assert bad_confirm.json()["code"] == "audit_not_confirmable"
        # confirm review_required -> confirmed, output unchanged
        key = _key()
        confirmed = _confirm(client, audit3["id"], key=key)
        assert confirmed.status_code == 200, confirmed.text
        confirmed_body = confirmed.json()
        assert confirmed_body["status"] == "confirmed"
        assert confirmed_body["confirmed_at"] is not None
        assert confirmed_body["output_json"] == audit3["output_json"]
        # replay confirm with same key -> stored 200
        replay = _confirm(client, audit3["id"], key=key)
        assert replay.status_code == 200 and replay.json() == confirmed_body
        # different key on confirmed -> 409 audit_already_confirmed
        again = _confirm(client, audit3["id"])
        assert again.status_code == 409
        assert again.json()["code"] == "audit_already_confirmed"
        # parent confirmed stays confirmed until child is confirmed
        fourth = _create_audit(
            client, project["id"], all_ids, parent_audit_id=audit3["id"]
        )
        assert fourth.status_code == 201
        audit4 = fourth.json()
        assert audit4["version_number"] == 4
        v3 = client.get(f"/api/v1/audits/{audit3['id']}").json()
        assert v3["status"] == "confirmed"
        confirm4 = _confirm(client, audit4["id"])
        assert confirm4.status_code == 200
        v3_after = client.get(f"/api/v1/audits/{audit3['id']}").json()
        assert v3_after["status"] == "superseded"
        # list + detail + 404s
        listing = client.get(f"/api/v1/projects/{project['id']}/audits")
        assert listing.status_code == 200
        assert len(listing.json()["items"]) == 4
        missing = client.get(f"/api/v1/audits/{uuid4()}")
        assert missing.status_code == 404 and missing.json()["code"] == "audit_not_found"
        no_project = client.get(f"/api/v1/projects/{uuid4()}/audits")
        assert no_project.status_code == 404

    def test_provider_failure_persists_failed_201(
        self,
        client: TestClient,
        engine: Engine,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        project = _create_project(client)
        ev = _declare(client, project["id"], "test", "test evidence")

        def _boom(evidences: list[EngineeringEvidence]) -> dict:
            raise RuntimeError("fixture failure")

        monkeypatch.setattr(fixture_provider, "generate_fixture_output", _boom)
        resp = _create_audit(client, project["id"], [ev["id"]])
        assert resp.status_code == 201, resp.text
        failed = resp.json()
        assert failed["status"] == "failed"
        assert failed["output_json"] is None
        assert failed["generated_at"] is None
        assert failed["input_fingerprint"]
        with Session(engine) as session:
            count = session.scalar(
                select(func.count())
                .select_from(AuditEvidenceLink)
                .where(AuditEvidenceLink.audit_id == UUID(failed["id"]))
            )
            assert count == 0
        monkeypatch.undo()
        confirm = _confirm(client, failed["id"])
        assert confirm.status_code == 409
        assert confirm.json()["code"] == "audit_not_confirmable"

    def test_references_archived_and_idempotency(
        self, client: TestClient, workspace: Path
    ) -> None:
        project_a = _create_project(client, "A")
        project_b = _create_project(client, "B")
        ev_a = _declare(client, project_a["id"], "design", "A design")
        cross = _create_audit(client, project_b["id"], [ev_a["id"]])
        assert cross.status_code == 422
        assert cross.json()["code"] == "cross_project_reference"
        missing = _create_audit(client, project_b["id"], [str(uuid4())])
        assert missing.status_code == 422
        assert missing.json()["code"] == "cross_project_reference"
        audit_a = _create_audit(client, project_a["id"], []).json()
        bad_parent = _create_audit(
            client, project_b["id"], [], parent_audit_id=audit_a["id"]
        )
        assert bad_parent.status_code == 422
        assert bad_parent.json()["code"] == "cross_project_reference"
        # idempotency missing/conflict/extra field
        no_key = client.post(
            f"/api/v1/projects/{project_b['id']}/audits", json={"evidence_ids": []}
        )
        assert no_key.status_code == 400
        key = _key()
        first = _create_audit(client, project_b["id"], [], key=key)
        assert first.status_code == 201
        conflict = _create_audit(
            client, project_b["id"], [ev_a["id"]], key=key
        )
        assert conflict.status_code == 409
        assert conflict.json()["code"] == "idempotency_conflict"
        extra = client.post(
            f"/api/v1/projects/{project_b['id']}/audits",
            json={"evidence_ids": [], "provider_name": "openai"},
            headers={"Idempotency-Key": _key()},
        )
        assert extra.status_code == 422
        assert extra.json()["code"] == "validation_error"
        confirm_extra = client.post(
            f"/api/v1/audits/{first.json()['id']}/confirm",
            json={"x": 1},
            headers={"Idempotency-Key": _key()},
        )
        assert confirm_extra.status_code == 422
        # archived gate
        archived = client.patch(
            f"/api/v1/projects/{project_b['id']}",
            json={
                "expected_updated_at": project_b["updated_at"],
                "status": "archived",
            },
            headers={"Idempotency-Key": _key()},
        )
        assert archived.status_code == 200
        blocked = _create_audit(client, project_b["id"], [])
        assert blocked.status_code == 409
        assert blocked.json()["code"] == "project_archived"
        confirm_blocked = _confirm(client, first.json()["id"])
        assert confirm_blocked.status_code == 409
        assert confirm_blocked.json()["code"] == "project_archived"
        # stored create replay unaffected by archive
        replay = _create_audit(client, project_b["id"], [], key=key)
        assert replay.status_code == 201 and replay.json() == first.json()
        # reads allowed
        assert client.get(f"/api/v1/projects/{project_b['id']}/audits").status_code == 200
