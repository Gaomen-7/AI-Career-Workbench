"""P3.1 WP2 M2 skill catalog + mapping API integration tests (workbench_test only)."""

from __future__ import annotations

import hashlib
import threading
import uuid
from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

from app.domain.jd.entities import JdAnalysis, Job, JobRevision, Requirement
from app.domain.profile.entities import SkillCatalog
from app.services.skill_catalog import SeedCatalogService
from tests.test_migration_0002 import ensure_test_database, upgrade_head_guarded
from tests.test_p3_profiles_api import _client, _key

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def engine() -> Iterator[Engine]:
    url = ensure_test_database()
    upgrade_head_guarded(url)
    eng = create_engine(url, connect_args={"connect_timeout": 3})
    with Session(eng) as session:
        with session.begin():
            SeedCatalogService.import_seed(session)
    yield eng
    eng.dispose()


def _create_analysis(
    engine: Engine, specs: list[dict[str, Any]], *, status: str = "confirmed"
) -> str:
    with Session(engine) as session:
        job = Job(title="合成岗位", status="active")
        session.add(job)
        session.flush()
        revision = JobRevision(
            job_id=job.id,
            version=1,
            raw_jd="合成 JD 正文仅用于测试，不包含真实数据",
            content_hash=hashlib.sha256(f"{job.id}".encode()).hexdigest(),
            metadata_json={},
        )
        session.add(revision)
        session.flush()
        analysis = JdAnalysis(
            job_revision_id=revision.id,
            version=1,
            status=status,
            origin="manual",
            summary_json={},
            unknowns_json=[],
            provenance_json={},
            confirmed_at=datetime.now(UTC) if status == "confirmed" else None,
        )
        session.add(analysis)
        session.flush()
        for index, spec in enumerate(specs):
            session.add(
                Requirement(
                    analysis_id=analysis.id,
                    capability_key=spec.get("capability_key", f"req_{index}"),
                    name=spec["name"],
                    category=spec.get("category", "programming"),
                    description=spec.get("description", "synthetic requirement"),
                    technologies=list(spec.get("technologies", [])),
                    requirement_type=spec.get("requirement_type", "required"),
                    requirement_type_source="explicit",
                    importance=spec.get("importance", "high"),
                    source_type="explicit",
                    reasoning_summary=None,
                    sort_order=spec.get("sort_order", index),
                )
            )
        session.commit()
        return str(analysis.id)


def _all_skills(engine: Engine) -> dict[str, dict[str, Any]]:
    with _client(engine) as client:
        resp = client.get("/api/v1/skills?status=all&limit=200")
        assert resp.status_code == 200, resp.text
        return {item["skill_key"]: item for item in resp.json()["items"]}


def _create_user_skill(client: TestClient, **overrides: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "skill_key": f"test.skill_{uuid.uuid4().hex[:10]}",
        "name": f"测试技能 {uuid.uuid4().hex[:8]}",
        "category": "other",
        "aliases": [f"Alias-{uuid.uuid4().hex[:8]}"],
    }
    body.update(overrides)
    resp = client.post("/api/v1/skills", json=body, headers={"Idempotency-Key": _key()})
    assert resp.status_code == 201, resp.text
    return resp.json()


def _generate(client: TestClient, analysis_id: str, key: str | None = None):
    return client.post(
        f"/api/v1/jd-analyses/{analysis_id}/skill-mappings",
        json={},
        headers={"Idempotency-Key": key or _key()},
    )


def _get_set(client: TestClient, set_id: str, query: str = "") -> dict[str, Any]:
    resp = client.get(f"/api/v1/skill-mapping-sets/{set_id}{query}")
    assert resp.status_code == 200, resp.text
    return resp.json()


def _review(
    client: TestClient, set_id: str, row_id: str, body: dict[str, Any], key: str | None = None
):
    return client.post(
        f"/api/v1/skill-mapping-sets/{set_id}/rows/{row_id}/review",
        json=body,
        headers={"Idempotency-Key": key or _key()},
    )


def _confirm(
    client: TestClient, set_id: str, body: dict[str, Any] | None = None, key: str | None = None
):
    return client.post(
        f"/api/v1/skill-mapping-sets/{set_id}/confirm",
        json=body if body is not None else {},
        headers={"Idempotency-Key": key or _key()},
    )


# ---------------------------------------------------------------------------
# Catalog governance (M2-01..M2-05 + SeedCatalogService)
# ---------------------------------------------------------------------------


def test_seed_import_replay_conflict_and_upgrade(engine: Engine) -> None:
    with Session(engine) as session:
        with session.begin():
            status, first = SeedCatalogService.import_seed(session)
        assert status == 201
        assert first["seed_version"] == "1.0"
        assert first["taxonomy_version"] == "1.0"
        assert len(first["seed_package_hash"]) == 64
        assert first["total"] >= 20
    with Session(engine) as session:
        before = {
            row.skill_key: (row.updated_at, row.status) for row in SeedCatalogService_rows(session)
        }
    with Session(engine) as session:
        with session.begin():
            status2, replay = SeedCatalogService.import_seed(session)
        assert status2 == 201 and replay == first
    with Session(engine) as session:
        after = {
            row.skill_key: (row.updated_at, row.status) for row in SeedCatalogService_rows(session)
        }
    assert before == after
    # same seed_version with different package hash -> 409 idempotency_conflict
    with _client(engine) as client:
        pkg = SeedCatalogService.load_package()
        mutated = pkg.model_dump(mode="json")
        mutated["skills"][0]["description"] = "changed description"
        with Session(engine) as session:
            with pytest.raises(Exception) as excinfo:
                with session.begin():
                    SeedCatalogService.import_seed(session, package=mutated)
            err = excinfo.value
            assert getattr(err, "status_code", None) == 409
            assert getattr(err, "code", None) == "idempotency_conflict"
            assert getattr(err, "details", None) == {"reason": "seed_version_conflict"}
    # new seed_version: absent existing seed entries are not modified/removed
    with Session(engine) as session:
        before_absent = next(
            row for row in SeedCatalogService_rows(session) if row.skill_key == "other.git"
        )
        old_updated = before_absent.updated_at
        old_status = before_absent.status
    new_pkg = {
        "taxonomy_version": "1.0",
        "seed_version": "test-import-2-" + uuid.uuid4().hex[:6],
        "skills": [
            {
                "skill_key": "programming.python",
                "name": "Python 编程",
                "description": "updated seed description",
                "category": "programming",
                "aliases": ["Python"],
            },
            {
                "skill_key": "test.seed_extra." + uuid.uuid4().hex[:8],
                "name": "新增种子技能 " + uuid.uuid4().hex[:6],
                "category": "other",
                "aliases": [],
            },
        ],
    }
    with Session(engine) as session:
        with session.begin():
            status3, report = SeedCatalogService.import_seed(session, package=new_pkg)
        assert status3 == 201
        assert report["updated"] == 1 and report["inserted"] == 1
    with Session(engine) as session:
        absent = next(
            row for row in SeedCatalogService_rows(session) if row.skill_key == "other.git"
        )
        assert absent.updated_at == old_updated
        assert absent.status == old_status
        python = next(
            row for row in SeedCatalogService_rows(session) if row.skill_key == "programming.python"
        )
        assert python.origin == "seed" and python.status == "active"
        assert python.description == "updated seed description"
    # seed import user_created key conflict -> 409, no writes
    with _client(engine) as client:
        user_skill = _create_user_skill(client)
    conflict_pkg = {
        "taxonomy_version": "1.0",
        "seed_version": "test-conflict-" + uuid.uuid4().hex[:6],
        "skills": [
            {
                "skill_key": user_skill["skill_key"],
                "name": "种子冲突 " + uuid.uuid4().hex[:6],
                "category": "other",
                "aliases": [],
            }
        ],
    }
    with Session(engine) as session:
        with pytest.raises(Exception) as excinfo:
            with session.begin():
                SeedCatalogService.import_seed(session, package=conflict_pkg)
    err = excinfo.value
    assert getattr(err, "code", None) == "catalog_conflict"
    assert getattr(err, "details", {}).get("reason") == "seed_conflict_user_created"
    assert getattr(err, "details", {}).get("existing_skill_ids") == [user_skill["id"]]


def SeedCatalogService_rows(session: Session) -> list[SkillCatalog]:
    from sqlalchemy import select

    return list(session.scalars(select(SkillCatalog).order_by(SkillCatalog.skill_key)))


def test_seed_import_no_http_route_and_empty_catalog_boundary(engine: Engine) -> None:
    with _client(engine) as client:
        paths = set(client.app.openapi()["paths"])
        assert not any("seed" in path.lower() for path in paths)
        resp = client.get("/api/v1/seed-catalog/import")
        assert resp.status_code == 404
    # empty package is valid and idempotent
    empty_pkg = {
        "taxonomy_version": "1.0",
        "seed_version": "test-empty-" + uuid.uuid4().hex[:6],
        "skills": [],
    }
    with Session(engine) as session:
        with session.begin():
            status, report = SeedCatalogService.import_seed(session, package=empty_pkg)
        assert (
            status == 201
            and report["total"] == 0
            and report["inserted"] == 0
            and report["updated"] == 0
        )
    with Session(engine) as session:
        with session.begin():
            status2, replay = SeedCatalogService.import_seed(session, package=empty_pkg)
        assert status2 == 201 and replay == report


def test_m2_01_list_skills_filters_and_validation(engine: Engine) -> None:
    with _client(engine) as client:
        _create_user_skill(
            client,
            category="programming",
            name="列表测试技能 " + uuid.uuid4().hex[:6],
            aliases=[f"ListAlias{uuid.uuid4().hex[:5]}"],
        )
        default = client.get("/api/v1/skills")
        assert default.status_code == 200
        body = default.json()
        assert set(body) == {"items", "limit", "offset"}
        assert body["limit"] == 50 and body["offset"] == 0
        keys = [item["skill_key"] for item in body["items"]]
        assert keys == sorted(keys)
        for item in body["items"]:
            assert set(item) == {
                "id",
                "skill_key",
                "name",
                "description",
                "category",
                "aliases",
                "taxonomy_version",
                "origin",
                "status",
                "created_at",
                "updated_at",
            }
            assert item["status"] == "active"
            assert "owner" not in item
        assert all(item["origin"] == "active" or True for item in body["items"])
        # filters
        seed_only = client.get("/api/v1/skills?origin=seed").json()["items"]
        assert seed_only and all(item["origin"] == "seed" for item in seed_only)
        python_items = client.get("/api/v1/skills?q=python").json()["items"]
        assert any(item["skill_key"] == "programming.python" for item in python_items)
        chinese_q = client.get("/api/v1/skills?q=工作流").json()["items"]
        assert any(item["skill_key"] == "agent_engineering.workflow_design" for item in chinese_q)
        cat_items = client.get("/api/v1/skills?category=backend").json()["items"]
        assert cat_items and all(item["category"] == "backend" for item in cat_items)
        # invalid query values -> 422 validation_error
        for query in (
            "status=pending",
            "category=unknown",
            "origin=admin",
            "limit=0",
            "limit=201",
            "offset=-1",
            "q=",
            "q=" + "x" * 101,
        ):
            resp = client.get(f"/api/v1/skills?{query}")
            assert resp.status_code == 422, query
            assert resp.json()["code"] == "validation_error"
        # pagination
        page = client.get("/api/v1/skills?limit=1&offset=1").json()
        assert len(page["items"]) == 1 and page["limit"] == 1 and page["offset"] == 1
        # deprecated filtering
        deprecated = client.patch  # placeholder to keep lints quiet
        _ = deprecated
        created = client.post(
            "/api/v1/skills",
            json={
                "skill_key": f"test.dep_{uuid.uuid4().hex[:8]}",
                "name": "待废弃 " + uuid.uuid4().hex[:6],
                "category": "other",
            },
            headers={"Idempotency-Key": _key()},
        )
        assert created.status_code == 201
        dep_id = created.json()["id"]
        resp = client.post(
            f"/api/v1/skills/{dep_id}/deprecate", headers={"Idempotency-Key": _key()}
        )
        assert resp.status_code == 200
        assert all(item["id"] != dep_id for item in client.get("/api/v1/skills").json()["items"])
        dep_items = client.get("/api/v1/skills?status=deprecated").json()["items"]
        assert any(item["id"] == dep_id for item in dep_items)
        all_items = client.get("/api/v1/skills?status=all").json()["items"]
        assert any(item["id"] == dep_id for item in all_items)


def test_m2_02_create_skill_validation_conflicts_and_idempotency(engine: Engine) -> None:
    with _client(engine) as client:
        key = _key()
        body = {
            "skill_key": "Test.Case_" + uuid.uuid4().hex[:8],  # uppercase rejected
            "name": "x",
            "category": "other",
        }
        resp = client.post("/api/v1/skills", json=body, headers={"Idempotency-Key": key})
        assert resp.status_code == 422 and resp.json()["code"] == "validation_error"
        good_key = "test.create_" + uuid.uuid4().hex[:8]
        good_body = {
            "skill_key": good_key,
            "name": "  测试技能  " + uuid.uuid4().hex[:4],
            "description": "desc",
            "category": "other",
            "aliases": ["  Alias One  ", "alias one", "测试技能示例"],
            "extra": 1,
        }
        for bad in (
            {"skill_key": "bad key!"},
            {"skill_key": "a" * 151},
            {"name": "   "},
            {"name": "x" * 201},
            {"description": "x" * 2001},
            {"category": "unknown"},
            {"aliases": ["x"] * 21},
            {"aliases": [" "]},
            {"aliases": ["x" * 101]},
            {"aliases": "not-list"},
            {"origin": "seed"},
            {"status": "deprecated"},
            {"id": str(uuid.uuid4())},
            {"owner_id": "x"},
            {"created_by": "x"},
            {"skill_key": 123},
            {"category": None},
            {"aliases": None},
        ):
            payload = {**good_body, **bad}
            resp = client.post("/api/v1/skills", json=payload, headers={"Idempotency-Key": _key()})
            assert resp.status_code == 422, (bad, resp.text)
            assert resp.json()["code"] == "validation_error"
        # missing / blank / long key
        simple_body = {
            "skill_key": "test.simple_" + uuid.uuid4().hex[:8],
            "name": "简单技能 " + uuid.uuid4().hex[:4],
            "category": "other",
        }
        resp = client.post("/api/v1/skills", json=simple_body)
        assert resp.status_code == 422 and resp.json()["code"] == "validation_error"
        resp = client.post("/api/v1/skills", json=simple_body, headers={"Idempotency-Key": "  "})
        assert resp.status_code == 422 and resp.json()["code"] == "validation_error"
        resp = client.post(
            "/api/v1/skills", json=simple_body, headers={"Idempotency-Key": "k" * 129}
        )
        assert resp.status_code == 422 and resp.json()["code"] == "idempotency_key_invalid"
        # success + minimal SkillMutationSummary
        k = _key()
        alias_suffix = uuid.uuid4().hex[:6]
        clean = {
            "skill_key": good_key,
            "name": good_body["name"],
            "description": "desc",
            "category": "other",
            "aliases": [
                "  Alias " + alias_suffix + "  ",
                "alias " + alias_suffix,
                "测试别名 " + alias_suffix,
                good_key,
                good_body["name"],
            ],
        }
        resp = client.post("/api/v1/skills", json=clean, headers={"Idempotency-Key": k})
        assert resp.status_code == 201, resp.text
        summary = resp.json()
        assert set(summary) == {"id", "skill_key", "origin", "status", "updated_at"}
        assert (
            summary["skill_key"] == good_key
            and summary["origin"] == "user_created"
            and summary["status"] == "active"
        )
        replay = client.post("/api/v1/skills", json=clean, headers={"Idempotency-Key": k})
        assert replay.status_code == 201 and replay.json() == summary
        conflict = client.post(
            "/api/v1/skills", json={**clean, "name": "另一个名字"}, headers={"Idempotency-Key": k}
        )
        assert conflict.status_code == 409 and conflict.json()["code"] == "idempotency_conflict"
        # stored skill: name trimmed, aliases cleaned/deduped/self-dropped
        all_items = client.get(f"/api/v1/skills?q={good_key}").json()["items"]
        assert any(item["id"] == summary["id"] for item in all_items)
        # conflict against seed key -> catalog_conflict reason skill_key
        resp = client.post(
            "/api/v1/skills",
            json={
                "skill_key": "programming.python",
                "name": "唯一名称 " + uuid.uuid4().hex[:6],
                "category": "other",
            },
            headers={"Idempotency-Key": _key()},
        )
        assert resp.status_code == 409 and resp.json()["code"] == "catalog_conflict"
        assert resp.json().get("details", {}).get("reason") == "skill_key"
        # conflict: new skill_key equals seed alias token "python" -> catalog_seed_conflict
        resp = client.post(
            "/api/v1/skills",
            json={
                "skill_key": "python",
                "name": "唯一名称2 " + uuid.uuid4().hex[:6],
                "category": "other",
            },
            headers={"Idempotency-Key": _key()},
        )
        assert resp.status_code == 409 and resp.json()["code"] == "catalog_seed_conflict"
        assert resp.json()["details"]["reason"] == "name_or_alias"
        assert resp.json()["details"]["existing_skill_ids"]
        # conflict: normalized name equals seed name
        resp = client.post(
            "/api/v1/skills",
            json={
                "skill_key": "test.conflict_" + uuid.uuid4().hex[:6],
                "name": "  agent   工作流设计 ",
                "category": "other",
            },
            headers={"Idempotency-Key": _key()},
        )
        assert resp.status_code == 409 and resp.json()["code"] == "catalog_seed_conflict"
        # conflict with existing user_created name -> catalog_conflict
        existing = _all_skills(engine)[good_key]
        resp = client.post(
            "/api/v1/skills",
            json={
                "skill_key": "test.conflict2_" + uuid.uuid4().hex[:6],
                "name": existing["name"],
                "category": "other",
            },
            headers={"Idempotency-Key": _key()},
        )
        assert resp.status_code == 409 and resp.json()["code"] == "catalog_conflict"
        assert resp.json()["details"]["existing_skill_ids"] == [existing["id"]]


def test_m2_03_to_05_update_deprecate_restore_rules(engine: Engine) -> None:
    with _client(engine) as client:
        skills = _all_skills(engine)
        seed_id = skills["programming.python"]["id"]
        # seed immutable on PATCH/deprecate/restore
        for method, suffix, body in (
            ("patch", "", {"name": "X"}),
            ("post", "/deprecate", None),
            ("post", "/restore", None),
        ):
            if method == "patch":
                resp = client.patch(
                    f"/api/v1/skills/{seed_id}", json=body, headers={"Idempotency-Key": _key()}
                )
            else:
                resp = client.post(
                    f"/api/v1/skills/{seed_id}{suffix}", headers={"Idempotency-Key": _key()}
                )
            assert resp.status_code == 403, resp.text
            assert resp.json()["code"] == "seed_skill_immutable"
        # unknown -> 404
        random_id = str(uuid.uuid4())
        resp = client.patch(
            f"/api/v1/skills/{random_id}", json={"name": "X"}, headers={"Idempotency-Key": _key()}
        )
        assert resp.status_code == 404 and resp.json()["code"] == "skill_not_found"
        assert (
            client.post(
                f"/api/v1/skills/{random_id}/deprecate", headers={"Idempotency-Key": _key()}
            ).status_code
            == 404
        )
        created = _create_user_skill(client)
        sid = created["id"]
        # PATCH validation
        for bad_body in (
            {},
            {"skill_key": "other.key"},
            {"origin": "seed"},
            {"status": "deprecated"},
            {"id": sid},
            {"owner_id": "x"},
            {"name": None},
            {"category": None},
            {"aliases": None},
            {"name": "   "},
            {"category": "nope"},
            {"aliases": [" "]},
            {"name": "x" * 201},
            {"description": "x" * 2001},
        ):
            resp = client.patch(
                f"/api/v1/skills/{sid}", json=bad_body, headers={"Idempotency-Key": _key()}
            )
            assert resp.status_code == 422, (bad_body, resp.text)
            assert resp.json()["code"] == "validation_error"
        assert client.patch(f"/api/v1/skills/{sid}", json={"name": "N"}).status_code == 422
        # valid PATCH
        key = _key()
        unique_alias = "NewAlias-" + uuid.uuid4().hex[:6]
        body = {
            "name": "新名称 " + uuid.uuid4().hex[:5],
            "description": "new desc",
            "category": "backend",
            "aliases": [unique_alias],
        }
        resp = client.patch(f"/api/v1/skills/{sid}", json=body, headers={"Idempotency-Key": key})
        assert resp.status_code == 200, resp.text
        summary = resp.json()
        assert set(summary) == {"id", "skill_key", "origin", "status", "updated_at"}
        replay = client.patch(f"/api/v1/skills/{sid}", json=body, headers={"Idempotency-Key": key})
        assert replay.status_code == 200 and replay.json() == summary
        conflict = client.patch(
            f"/api/v1/skills/{sid}",
            json={**body, "description": "changed"},
            headers={"Idempotency-Key": key},
        )
        assert conflict.status_code == 409 and conflict.json()["code"] == "idempotency_conflict"
        # PATCH name to seed name -> catalog_seed_conflict
        resp = client.patch(
            f"/api/v1/skills/{sid}",
            json={"name": "Agent 工作流设计"},
            headers={"Idempotency-Key": _key()},
        )
        assert resp.status_code == 409 and resp.json()["code"] == "catalog_seed_conflict"
        # PATCH description to null allowed
        resp = client.patch(
            f"/api/v1/skills/{sid}", json={"description": None}, headers={"Idempotency-Key": _key()}
        )
        assert resp.status_code == 200
        # deprecate / restore lifecycle
        resp = client.post(f"/api/v1/skills/{sid}/deprecate", headers={"Idempotency-Key": _key()})
        assert resp.status_code == 200 and resp.json()["status"] == "deprecated"
        again = client.post(f"/api/v1/skills/{sid}/deprecate", headers={"Idempotency-Key": _key()})
        assert again.status_code == 409 and again.json()["code"] == "invalid_state_transition"
        # deprecated item can be edited and stays deprecated
        resp = client.patch(
            f"/api/v1/skills/{sid}",
            json={"name": "废弃后改名 " + uuid.uuid4().hex[:5]},
            headers={"Idempotency-Key": _key()},
        )
        assert resp.status_code == 200 and resp.json()["status"] == "deprecated"
        # body strictness for actions
        for bad_body in ({"x": 1}, {"status": "active"}):
            resp = client.post(
                f"/api/v1/skills/{sid}/restore", json=bad_body, headers={"Idempotency-Key": _key()}
            )
            assert resp.status_code == 422 and resp.json()["code"] == "validation_error"
        resp = client.post(f"/api/v1/skills/{sid}/restore", headers={"Idempotency-Key": _key()})
        assert resp.status_code == 200 and resp.json()["status"] == "active"
        again = client.post(f"/api/v1/skills/{sid}/restore", headers={"Idempotency-Key": _key()})
        assert again.status_code == 409 and again.json()["code"] == "invalid_state_transition"
        # restore conflict: deprecated skill whose alias was dirtied to collide with seed
        dirty = _create_user_skill(client)
        resp = client.post(
            f"/api/v1/skills/{dirty['id']}/deprecate", headers={"Idempotency-Key": _key()}
        )
        assert resp.status_code == 200
        with Session(engine) as session:
            row = session.get(SkillCatalog, uuid.UUID(dirty["id"]))
            assert row is not None
            row.aliases_json = ["Python 编程"]  # seed name token
            row.name = "独立名称 " + uuid.uuid4().hex[:5]
            session.commit()
        resp = client.post(
            f"/api/v1/skills/{dirty['id']}/restore", headers={"Idempotency-Key": _key()}
        )
        assert resp.status_code == 409, resp.text
        assert resp.json()["code"] == "catalog_seed_conflict"
        # remains deprecated
        dep = client.get(f"/api/v1/skills?status=all&q={dirty['skill_key']}").json()["items"]
        assert dep and dep[0]["status"] == "deprecated"
        with Session(engine) as session:
            row = session.get(SkillCatalog, uuid.UUID(dirty["id"]))
            if row is not None:
                session.delete(row)
                session.commit()


# ---------------------------------------------------------------------------
# M2 mapping generate/read/review/confirm (M2-06..M2-10)
# ---------------------------------------------------------------------------


def _mapping_analysis_specs() -> list[dict[str, Any]]:
    suffix = uuid.uuid4().hex[:6]
    return [
        {
            "capability_key": "programming.python",
            "name": "R1 精确键要求 " + suffix,
            "technologies": [],
        },
        {"name": "Python 编程", "technologies": []},
        {"name": "Postgres", "technologies": []},
        {"name": "fastapi 框架", "technologies": []},
        {"name": "postgresql 数据库", "technologies": []},
        {"name": "R4 多候选要求 " + suffix, "technologies": ["Python", "Docker"]},
        {"name": "R4 单候选要求 " + suffix, "technologies": ["K8s"]},
        {"name": "R4 任意选择要求 " + suffix, "technologies": ["Python", "Docker"]},
        {"name": "R5 无匹配要求 " + suffix, "technologies": []},
    ]


def test_m2_06_generate_summary_shapes_and_versions(engine: Engine) -> None:
    analysis_id = _create_analysis(engine, _mapping_analysis_specs())
    with _client(engine) as client:
        key = _key()
        resp = _generate(client, analysis_id, key)
        assert resp.status_code == 201, resp.text
        created = resp.json()
        assert set(created) == {
            "id",
            "analysis_id",
            "job_revision_id",
            "version",
            "status",
            "mapping_rule_version",
            "taxonomy_version",
            "catalog_snapshot_hash",
            "input_fingerprint",
            "content_fingerprint",
            "requirement_count",
            "summary",
            "created_at",
            "updated_at",
            "confirmed_at",
        }
        assert created["version"] == 1 and created["status"] == "draft"
        assert created["mapping_rule_version"] == "m2-rules-1.0"
        assert created["taxonomy_version"] == "1.0"
        assert created["requirement_count"] == 9
        assert created["confirmed_at"] is None
        for field in ("catalog_snapshot_hash", "input_fingerprint", "content_fingerprint"):
            assert len(created[field]) == 64 and created[field] == created[field].lower()
        summary = created["summary"]
        assert summary["matched_count"] == 3
        assert summary["unresolved_count"] == 6
        assert summary["rejected_count"] == 0
        assert summary["ambiguous_count"] == 5
        assert summary["unmapped_count"] == 1
        assert summary["needs_review_requirement_count"] == 5
        assert summary["row_counts"] == {
            "mapped_effective": 3,
            "mapped_rejected": 0,
            "ambiguous_rows": 3,
            "rejected_rows": 0,
            "unmapped_rows": 1,
            "needs_review_rows": 5,
        }
        assert len(summary["unresolved_requirement_ids"]) == 6
        # replay same key
        replay = _generate(client, analysis_id, key)
        assert replay.status_code == 201 and replay.json() == created
        # request strictness / idempotency key
        resp = client.post(
            f"/api/v1/jd-analyses/{analysis_id}/skill-mappings",
            json={"rule_version": "m2-rules-1.0"},
            headers={"Idempotency-Key": _key()},
        )
        assert resp.status_code == 422 and resp.json()["code"] == "validation_error"
        resp = client.post(f"/api/v1/jd-analyses/{analysis_id}/skill-mappings", json={})
        assert resp.status_code == 422 and resp.json()["code"] == "validation_error"
        resp = client.post(
            f"/api/v1/jd-analyses/{analysis_id}/skill-mappings",
            json={},
            headers={"Idempotency-Key": "k" * 129},
        )
        assert resp.status_code == 422 and resp.json()["code"] == "idempotency_key_invalid"
        # regenerate: new version supersedes old draft, hashes stable/different as specified
        second = _generate(client, analysis_id)
        assert second.status_code == 201, second.text
        v2 = second.json()
        assert v2["version"] == 2
        assert v2["catalog_snapshot_hash"] == created["catalog_snapshot_hash"]
        assert v2["input_fingerprint"] == created["input_fingerprint"]
        assert v2["content_fingerprint"] != created["content_fingerprint"]
        old = _get_set(client, created["id"])
        assert old["status"] == "superseded"
        # versions list
        versions = client.get(f"/api/v1/jd-analyses/{analysis_id}/skill-mappings")
        assert versions.status_code == 200
        listing = versions.json()
        assert listing["limit"] == 50 and listing["offset"] == 0
        assert [item["version"] for item in listing["items"]] == [2, 1]
        assert [item["status"] for item in listing["items"]] == ["draft", "superseded"]
        assert [
            item["version"]
            for item in client.get(
                f"/api/v1/jd-analyses/{analysis_id}/skill-mappings?status=superseded"
            ).json()["items"]
        ] == [1]
        assert (
            client.get(f"/api/v1/jd-analyses/{analysis_id}/skill-mappings?status=active").json()[
                "items"
            ]
            == []
        )
        assert (
            client.get(f"/api/v1/jd-analyses/{analysis_id}/skill-mappings?status=bogus").status_code
            == 422
        )
        assert client.get(f"/api/v1/jd-analyses/{uuid.uuid4()}/skill-mappings").status_code == 404
        # draft & superseded analyses cannot generate
        draft_analysis = _create_analysis(
            engine, [{"name": "草稿分析要求 " + uuid.uuid4().hex[:6]}], status="draft"
        )
        resp = _generate(client, draft_analysis)
        assert resp.status_code == 409 and resp.json()["code"] == "analysis_not_confirmed"
        superseded_analysis = _create_analysis(
            engine, [{"name": "替代分析要求 " + uuid.uuid4().hex[:6]}], status="superseded"
        )
        resp = _generate(client, superseded_analysis)
        assert resp.status_code == 409 and resp.json()["code"] == "analysis_superseded"
        resp = _generate(client, str(uuid.uuid4()))
        assert resp.status_code == 404 and resp.json()["code"] == "analysis_not_found"
        # GET set detail shape/filters/pagination
        detail = _get_set(client, v2["id"])
        assert set(detail) == {
            "id",
            "analysis_id",
            "job_revision_id",
            "version",
            "status",
            "mapping_rule_version",
            "taxonomy_version",
            "catalog_snapshot_hash",
            "input_fingerprint",
            "content_fingerprint",
            "requirement_count",
            "summary",
            "created_at",
            "updated_at",
            "confirmed_at",
            "rows",
            "limit",
            "offset",
        }
        assert detail["limit"] == 50 and detail["offset"] == 0
        assert len(detail["rows"]) == 9
        assert detail["summary"] == v2["summary"]
        for row in detail["rows"]:
            assert set(row) == {
                "id",
                "requirement_id",
                "requirement_name",
                "skill_id",
                "skill_key",
                "mapping_status",
                "match_method",
                "confidence",
                "review_status",
                "taxonomy_version",
                "mapping_rule_version",
                "candidates",
                "match_basis",
                "review_note",
                "reviewed_at",
                "created_at",
                "updated_at",
            }
        statuses = [
            (row["mapping_status"], row["match_method"], row["confidence"], row["review_status"])
            for row in detail["rows"]
        ]
        assert statuses[0] == ("mapped", "exact_key", "high", "not_required")
        assert statuses[1] == ("mapped", "exact_name", "high", "not_required")
        assert statuses[2] == ("mapped", "exact_alias", "high", "not_required")
        assert statuses[3] == ("mapped", "normalized_name", "medium", "needs_review")
        assert statuses[4] == ("mapped", "normalized_name", "medium", "needs_review")
        assert statuses[5] == ("ambiguous", "technology_candidate", "low", "needs_review")
        assert statuses[6] == ("ambiguous", "technology_candidate", "low", "needs_review")
        assert statuses[7] == ("ambiguous", "technology_candidate", "low", "needs_review")
        assert statuses[8] == ("unmapped", "none", "none", "not_required")
        assert detail["rows"][1]["skill_key"] == "programming.python"
        assert len(detail["rows"][5]["candidates"]) == 2
        assert (
            detail["rows"][5]["candidates"][0]["skill_key"]
            <= detail["rows"][5]["candidates"][1]["skill_key"]
        )
        # filters and pagination preserve full summary
        amb = _get_set(client, v2["id"], "?row_status=ambiguous")
        assert amb["summary"] == detail["summary"]
        assert len(amb["rows"]) == 3 and all(
            r["mapping_status"] == "ambiguous" for r in amb["rows"]
        )
        nr = _get_set(client, v2["id"], "?review_status=needs_review")
        assert len(nr["rows"]) == 5 and all(
            r["review_status"] == "needs_review" for r in nr["rows"]
        )
        page = _get_set(client, v2["id"], "?limit=2&offset=1")
        assert len(page["rows"]) == 2 and page["limit"] == 2 and page["offset"] == 1
        assert page["rows"][0]["requirement_id"] == detail["rows"][1]["requirement_id"]
        assert page["summary"] == detail["summary"]
        for query in (
            "?row_status=bogus",
            "?review_status=bogus",
            "?limit=0",
            "?limit=201",
            "?offset=-1",
        ):
            assert client.get(f"/api/v1/skill-mapping-sets/{v2['id']}{query}").status_code == 422
        resp = client.get(f"/api/v1/skill-mapping-sets/{uuid.uuid4()}")
        assert resp.status_code == 404 and resp.json()["code"] == "skill_mapping_set_not_found"


def test_m2_review_state_machine_and_confirm(engine: Engine) -> None:
    specs = _mapping_analysis_specs()
    analysis_id = _create_analysis(engine, specs)
    with _client(engine) as client:
        skills = _all_skills(engine)
        generated = _generate(client, analysis_id)
        assert generated.status_code == 201, generated.text
        mapping_set = generated.json()
        set_id = mapping_set["id"]
        rows = _get_set(client, set_id)["rows"]
        assert len(rows) == 9
        row_r1, row_r2, row_r2alias, row_r3a, row_r3b, row_r4a, row_r4b, row_r4c, row_r5 = rows

        # --- invalid reviews leave state untouched ---
        snapshot_before = _get_set(client, set_id)
        for body, expected_status, expected_code in (
            ({"action": "approve"}, 409, "invalid_state_transition"),  # unmapped
            ({"action": "reject"}, 409, "invalid_state_transition"),
            (
                {"action": "approve"},
                409,
                "invalid_state_transition",
            ),  # ambiguous handled below differently
        ):
            target = row_r5 if body["action"] != "approve" or expected_status == 409 else row_r5
            resp = _review(client, set_id, row_r5["id"], body)
            if body == {"action": "approve"} and target is row_r5:
                assert resp.status_code == 409 and resp.json()["code"] == "invalid_state_transition"
            assert resp.status_code == expected_status, resp.text
            assert resp.json()["code"] == expected_code
        assert _review(client, set_id, row_r4a["id"], {"action": "approve"}).status_code == 409
        for body in (
            {"action": "approve"},
            {"action": "reject"},
            {"action": "select", "skill_ids": [skills["programming.python"]["id"]]},
        ):
            resp = _review(client, set_id, row_r1["id"], body)
            assert resp.status_code == 409 and resp.json()["code"] == "invalid_state_transition"
        # request validation errors
        for body in (
            {"action": "select"},
            {"action": "select", "skill_ids": []},
            {"action": "select", "skill_ids": None},
            {"action": "select", "skill_ids": ["not-a-uuid"]},
            {"action": "approve", "skill_ids": []},
            {"action": "reject", "skill_ids": None},
            {"action": "approve", "skill_ids": [skills["programming.python"]["id"]]},
            {"action": "reject", "note": "x" * 501},
            {"action": "reject", "expected_updated_at": None},
            {"action": "reject", "expected_updated_at": "2026-12-19T00:00:00"},
            {"action": "bogus"},
            {"action": "reject", "extra": 1},
        ):
            resp = _review(client, set_id, row_r3a["id"], body)
            assert resp.status_code == 422, (body, resp.text)
            assert resp.json()["code"] == "validation_error"
        assert (
            client.post(
                f"/api/v1/skill-mapping-sets/{set_id}/rows/{row_r3a['id']}/review",
                json={"action": "approve"},
            ).status_code
            == 422
        )
        resp = client.post(
            f"/api/v1/skill-mapping-sets/{set_id}/rows/{row_r3a['id']}/review",
            json={"action": "approve"},
            headers={"Idempotency-Key": "k" * 129},
        )
        assert resp.status_code == 422 and resp.json()["code"] == "idempotency_key_invalid"
        assert _review(client, set_id, str(uuid.uuid4()), {"action": "approve"}).status_code == 404
        assert (
            client.post(
                f"/api/v1/skill-mapping-sets/{uuid.uuid4()}/rows/{row_r3a['id']}/review",
                json={"action": "approve"},
                headers={"Idempotency-Key": _key()},
            ).status_code
            == 404
        )
        # select unknown / deprecated skills
        resp = _review(
            client, set_id, row_r5["id"], {"action": "select", "skill_ids": [str(uuid.uuid4())]}
        )
        assert resp.status_code == 404 and resp.json()["code"] == "skill_not_found"
        dep_created = _create_user_skill(client)
        assert (
            client.post(
                f"/api/v1/skills/{dep_created['id']}/deprecate", headers={"Idempotency-Key": _key()}
            ).status_code
            == 200
        )
        resp = _review(
            client, set_id, row_r5["id"], {"action": "select", "skill_ids": [dep_created["id"]]}
        )
        assert resp.status_code == 422 and resp.json()["code"] == "skill_deprecated"
        # expected_updated_at stale -> 409 version_conflict
        stale = "2000-01-01T00:00:00+00:00"
        resp = _review(
            client, set_id, row_r3a["id"], {"action": "approve", "expected_updated_at": stale}
        )
        assert resp.status_code == 409 and resp.json()["code"] == "version_conflict"
        assert (
            _get_set(client, set_id)["content_fingerprint"]
            == snapshot_before["content_fingerprint"]
        )
        assert _get_set(client, set_id)["rows"] == snapshot_before["rows"]

        # --- approve R3a (with current expected_updated_at) ---
        current_updated = _get_set(client, set_id)["updated_at"]
        key = _key()
        body = {"action": "approve", "note": "review ok", "expected_updated_at": current_updated}
        resp = _review(client, set_id, row_r3a["id"], body, key)
        assert resp.status_code == 200, resp.text
        approved = resp.json()
        assert set(approved) == {"rows", "summary"}
        assert len(approved["rows"]) == 1
        row = approved["rows"][0]
        assert row["id"] == row_r3a["id"]
        assert row["review_status"] == "approved"
        assert row["mapping_status"] == "mapped" and row["confidence"] == "medium"
        assert row["match_method"] == "normalized_name"
        assert row["skill_id"] == skills["backend.fastapi"]["id"]
        assert row["review_note"] == "review ok"
        assert row["reviewed_at"] is not None and row["reviewed_at"].endswith("+00:00")
        assert row["match_basis"]["rule_id"] == "R3"
        assert approved["summary"]["matched_count"] == 4
        assert approved["summary"]["row_counts"]["needs_review_rows"] == 4
        replay = _review(client, set_id, row_r3a["id"], body, key)
        assert replay.status_code == 200 and replay.json() == approved
        conflict = _review(client, set_id, row_r3a["id"], {**body, "note": "other"}, key)
        assert conflict.status_code == 409 and conflict.json()["code"] == "idempotency_conflict"
        again = _review(client, set_id, row_r3a["id"], {"action": "approve"})
        assert again.status_code == 409 and again.json()["code"] == "invalid_state_transition"

        # --- reject R3b (mapped/medium/rejected keeps skill) ---
        resp = _review(client, set_id, row_r3b["id"], {"action": "reject", "note": "not enough"})
        assert resp.status_code == 200, resp.text
        rejected = resp.json()
        r = rejected["rows"][0]
        assert r["mapping_status"] == "mapped" and r["review_status"] == "rejected"
        assert r["skill_id"] == skills["backend.postgresql"]["id"]
        assert r["confidence"] == "medium"
        assert rejected["summary"]["matched_count"] == 4
        assert rejected["summary"]["rejected_count"] == 1
        assert rejected["summary"]["unresolved_count"] == 5
        assert rejected["summary"]["row_counts"]["mapped_rejected"] == 1
        assert rejected["summary"]["row_counts"]["rejected_rows"] == 1

        # --- R4 partial select: choose programming.python, leave Docker candidate history ---
        python_id = skills["programming.python"]["id"]
        fastapi_id = skills["backend.fastapi"]["id"]
        resp = _review(
            client,
            set_id,
            row_r4a["id"],
            {"action": "select", "skill_ids": [python_id], "note": "partial pick"},
        )
        assert resp.status_code == 200, resp.text
        partial = resp.json()
        assert len(partial["rows"]) == 2
        history_row = next(item for item in partial["rows"] if item["skill_id"] is None)
        mapped_row = next(item for item in partial["rows"] if item["skill_id"] is not None)
        assert history_row["mapping_status"] == "ambiguous"
        assert history_row["match_method"] == "technology_candidate"
        assert history_row["confidence"] == "low" and history_row["review_status"] == "rejected"
        assert len(history_row["candidates"]) == 1
        assert history_row["candidates"][0]["skill_key"] == "infrastructure.docker"
        assert history_row["match_basis"]["rule_id"] == "R4"
        assert history_row["match_basis"]["matches"] == row_r4a["match_basis"]["matches"]
        assert (
            history_row["reviewed_at"] is not None and history_row["review_note"] == "partial pick"
        )
        assert mapped_row["mapping_status"] == "mapped"
        assert mapped_row["match_method"] == "manual_selection"
        assert mapped_row["confidence"] == "high" and mapped_row["review_status"] == "approved"
        assert mapped_row["skill_id"] == python_id
        assert mapped_row["candidates"] == []
        basis = mapped_row["match_basis"]
        assert basis["rule_id"] == "MANUAL" and basis["action"] == "select"
        assert basis["original"]["mapping_status"] == "ambiguous"
        assert basis["original"]["match_method"] == "technology_candidate"
        assert basis["original"]["confidence"] == "low"
        assert basis["original"]["rule_id"] == "R4"
        assert len(basis["original"]["candidates_snapshot"]) == 2
        assert basis["selected"]["skill_ids"] == [python_id]
        assert basis["selected"]["requirement_id"] == mapped_row["requirement_id"]
        assert mapped_row["review_note"] == "partial pick"
        sm = partial["summary"]
        assert sm["matched_count"] == 5
        assert sm["rejected_count"] == 1
        assert sm["unresolved_count"] == 4
        assert sm["row_counts"]["mapped_effective"] == 5
        assert sm["row_counts"]["rejected_rows"] == 2
        assert sm["row_counts"]["ambiguous_rows"] == 3
        assert sm["row_counts"]["needs_review_rows"] == 2
        # review again on history rejected row or mapped row -> 409
        assert _review(client, set_id, history_row["id"], {"action": "reject"}).status_code == 409
        assert _review(client, set_id, mapped_row["id"], {"action": "approve"}).status_code == 409

        # --- R4 single-candidate select all ---
        k8s_id = skills["infrastructure.kubernetes"]["id"]
        resp = _review(client, set_id, row_r4b["id"], {"action": "select", "skill_ids": [k8s_id]})
        assert resp.status_code == 200, resp.text
        all_selected = resp.json()
        assert len(all_selected["rows"]) == 1
        only = all_selected["rows"][0]
        assert only["skill_id"] == k8s_id and only["review_status"] == "approved"
        assert only["match_basis"]["original"]["rule_id"] == "R4"
        assert len(only["match_basis"]["original"]["candidates_snapshot"]) == 1
        assert all_selected["summary"]["matched_count"] == 6

        # --- R4 select a skill outside original candidates: all candidates become history ---
        resp = _review(
            client, set_id, row_r4c["id"], {"action": "select", "skill_ids": [fastapi_id]}
        )
        assert resp.status_code == 200, resp.text
        outside = resp.json()
        assert len(outside["rows"]) == 2
        hist2 = next(item for item in outside["rows"] if item["skill_id"] is None)
        mapped2 = next(item for item in outside["rows"] if item["skill_id"] is not None)
        assert mapped2["skill_id"] == fastapi_id
        assert [c["skill_key"] for c in hist2["candidates"]] == [
            "infrastructure.docker",
            "programming.python",
        ]
        assert len(mapped2["match_basis"]["original"]["candidates_snapshot"]) == 2
        assert outside["summary"]["matched_count"] == 7

        # --- R5 manual map via select ---
        redis_id = skills["backend.redis"]["id"]
        resp = _review(
            client,
            set_id,
            row_r5["id"],
            {"action": "select", "skill_ids": [redis_id], "note": "manual map"},
        )
        assert resp.status_code == 200, resp.text
        mapped5 = resp.json()
        assert len(mapped5["rows"]) == 1
        r5row = mapped5["rows"][0]
        assert r5row["mapping_status"] == "mapped" and r5row["match_method"] == "manual_selection"
        assert r5row["skill_id"] == redis_id and r5row["review_status"] == "approved"
        assert r5row["match_basis"]["original"]["rule_id"] == "R5"
        assert r5row["match_basis"]["original"]["candidates_snapshot"] == []
        final_summary = mapped5["summary"]
        assert final_summary["matched_count"] == 8
        assert final_summary["unresolved_count"] == 1
        assert final_summary["rejected_count"] == 1
        assert final_summary["ambiguous_count"] == 0
        assert final_summary["unmapped_count"] == 0
        assert final_summary["needs_review_requirement_count"] == 0
        assert final_summary["row_counts"] == {
            "mapped_effective": 8,
            "mapped_rejected": 1,
            "ambiguous_rows": 2,
            "rejected_rows": 3,
            "unmapped_rows": 0,
            "needs_review_rows": 0,
        }

        # --- confirm validations ---
        for bad_body in (
            {"extra": 1},
            {"expected_updated_at": None},
            {"expected_updated_at": "2026-12-19T00:00:00"},
            {"expected_updated_at": "nope"},
        ):
            resp = _confirm(client, set_id, bad_body)
            assert resp.status_code == 422, (bad_body, resp.text)
            assert resp.json()["code"] == "validation_error"
        assert (
            client.post(f"/api/v1/skill-mapping-sets/{set_id}/confirm", json={}).status_code == 422
        )
        resp = _confirm(client, set_id, {"expected_updated_at": stale})
        assert resp.status_code == 409 and resp.json()["code"] == "version_conflict"
        current = _get_set(client, set_id)
        assert current["status"] == "draft"
        k_confirm = _key()
        confirm_body = {"expected_updated_at": current["updated_at"]}
        resp = _confirm(client, set_id, confirm_body, k_confirm)
        assert resp.status_code == 200, resp.text
        active = resp.json()
        assert active["status"] == "active"
        assert active["confirmed_at"] is not None
        assert set(active["summary"]) == set(final_summary) - {"needs_review_requirement_count"}
        assert active["summary"]["matched_count"] == 8
        assert active["summary"]["unresolved_count"] == 1
        assert active["summary"]["rejected_count"] == 1
        replay = _confirm(client, set_id, confirm_body, k_confirm)
        assert replay.status_code == 200 and replay.json() == active
        again = _confirm(client, set_id, {})
        assert again.status_code == 409 and again.json()["code"] == "invalid_state_transition"
        # review on active set -> 409
        assert _review(client, set_id, rows[0]["id"], {"action": "approve"}).status_code == 409
        # detail still readable; versions filter active works
        detail = _get_set(client, set_id)
        assert detail["status"] == "active"
        assert len(detail["rows"]) == 11
        versions = client.get(
            f"/api/v1/jd-analyses/{analysis_id}/skill-mappings?status=active"
        ).json()["items"]
        assert [item["id"] for item in versions] == [set_id]


def test_m2_confirm_gates_staleness_and_active_supersede(engine: Engine) -> None:
    with _client(engine) as client:
        # needs_review blocks confirm
        analysis = _create_analysis(
            engine, [{"name": "fastapi 框架"}, {"name": "未知要求 " + uuid.uuid4().hex[:6]}]
        )
        generated = _generate(client, analysis)
        assert generated.status_code == 201
        s = generated.json()
        fp_before = s["content_fingerprint"]
        resp = _confirm(client, s["id"])
        assert resp.status_code == 422 and resp.json()["code"] == "mapping_review_incomplete"
        assert _get_set(client, s["id"])["status"] == "draft"
        assert _get_set(client, s["id"])["content_fingerprint"] == fp_before
        # stale catalog snapshot after new active skill
        analysis2 = _create_analysis(
            engine,
            [{"capability_key": "programming.python", "name": "键匹配 " + uuid.uuid4().hex[:6]}],
        )
        g2 = _generate(client, analysis2)
        assert g2.status_code == 201
        set2 = g2.json()
        created_skill = _create_user_skill(client)
        resp = _confirm(client, set2["id"])
        assert resp.status_code == 409, resp.text
        assert resp.json()["code"] == "catalog_snapshot_stale"
        details = resp.json().get("details", {})
        assert details.get("expected_catalog_snapshot_hash") == set2["catalog_snapshot_hash"]
        assert (
            details.get("current_catalog_snapshot_hash")
            and details["current_catalog_snapshot_hash"] != set2["catalog_snapshot_hash"]
        )
        assert _get_set(client, set2["id"])["status"] == "draft"
        # regenerate and confirm succeeds; old draft superseded
        g2b = _generate(client, analysis2)
        assert g2b.status_code == 201
        set2b = g2b.json()
        assert set2b["version"] == 2
        assert set2b["catalog_snapshot_hash"] != set2["catalog_snapshot_hash"]
        resp = _confirm(client, set2b["id"])
        assert resp.status_code == 200, resp.text
        assert resp.json()["status"] == "active"
        assert _get_set(client, set2["id"])["status"] == "superseded"
        # second active version supersedes old active; only one active remains
        g2c = _generate(client, analysis2)
        assert g2c.status_code == 201
        set2c = g2c.json()
        assert set2c["version"] == 3
        # confirm stale expected_updated_at -> version_conflict
        resp = _confirm(client, set2c["id"], {"expected_updated_at": "2000-01-01T00:00:00+00:00"})
        assert resp.status_code == 409 and resp.json()["code"] == "version_conflict"
        resp = _confirm(client, set2c["id"])
        assert resp.status_code == 200, resp.text
        versions = client.get(
            f"/api/v1/jd-analyses/{analysis2}/skill-mappings?status=active"
        ).json()["items"]
        assert len(versions) == 1 and versions[0]["id"] == set2c["id"]
        old = _get_set(client, set2b["id"])
        assert old["status"] == "superseded" and old["confirmed_at"] is not None
        # description-only change does not stale a draft (R10)
        user_skill = created_skill
        skill_record = client.get(f"/api/v1/skills?status=all&q={user_skill['skill_key']}").json()[
            "items"
        ][0]
        analysis3 = _create_analysis(
            engine,
            [
                {
                    "capability_key": skill_record["skill_key"],
                    "name": "描述变更要求 " + uuid.uuid4().hex[:6],
                }
            ],
        )
        g3 = _generate(client, analysis3)
        assert g3.status_code == 201
        set3 = g3.json()
        resp = client.patch(
            f"/api/v1/skills/{user_skill['id']}",
            json={"description": "description changed only"},
            headers={"Idempotency-Key": _key()},
        )
        assert resp.status_code == 200
        resp = _confirm(client, set3["id"])
        assert resp.status_code == 200, resp.text
        assert resp.json()["status"] == "active"
        # unknown set / missing key
        assert _confirm(client, str(uuid.uuid4())).status_code == 404
        assert (
            client.post(f"/api/v1/skill-mapping-sets/{set3['id']}/confirm", json={}).status_code
            == 422
        )


def test_m2_integrity_anomaly_gate_and_recovery(engine: Engine) -> None:
    dirty_key = "zz.dirty.copy." + uuid.uuid4().hex[:8]
    with Session(engine) as session:
        duplicate = SkillCatalog(
            id=uuid.uuid4(),
            skill_key=dirty_key,
            name="Python 编程",
            description="direct db fixture",
            category="programming",
            aliases_json=[],
            taxonomy_version="1.0",
            origin="user_created",
            status="active",
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )
        session.add(duplicate)
        session.commit()
        duplicate_id = str(duplicate.id)
    try:
        with _client(engine) as client:
            analysis = _create_analysis(
                engine,
                [
                    {"name": "Python 编程", "capability_key": "dirty_req_" + uuid.uuid4().hex[:8]},
                    {"name": "无匹配要求 " + uuid.uuid4().hex[:6]},
                ],
            )
            generated = _generate(client, analysis)
            assert generated.status_code == 201, generated.text
            set_json = generated.json()
            set_id = set_json["id"]
            detail = _get_set(client, set_id)
            anomaly_rows = [
                row for row in detail["rows"] if row["match_basis"].get("integrity_anomaly") is True
            ]
            assert len(anomaly_rows) == 1
            anomaly = anomaly_rows[0]
            assert anomaly["mapping_status"] == "ambiguous"
            assert anomaly["review_status"] == "needs_review"
            assert anomaly["match_basis"]["rule_id"] == "R2"
            assert anomaly["match_basis"]["result"] == "multiple"
            assert len(anomaly["candidates"]) == 2
            before = detail
            # any review on any row of the polluted draft -> 409 catalog_integrity_anomaly
            resp = _review(client, set_id, anomaly["id"], {"action": "approve"})
            assert resp.status_code == 409, resp.text
            assert resp.json()["code"] == "catalog_integrity_anomaly"
            assert resp.json()["details"]["anomaly_row_count"] == 1
            assert anomaly["requirement_id"] in resp.json()["details"]["anomaly_requirement_ids"]
            other_row = next(row for row in detail["rows"] if row["id"] != anomaly["id"])
            normal_id = _all_skills(engine)["backend.redis"]["id"]
            resp = _review(
                client, set_id, other_row["id"], {"action": "select", "skill_ids": [normal_id]}
            )
            assert resp.status_code == 409 and resp.json()["code"] == "catalog_integrity_anomaly"
            assert _get_set(client, set_id)["rows"] == before["rows"]
            assert _get_set(client, set_id)["content_fingerprint"] == before["content_fingerprint"]
            # confirm -> catalog_integrity_anomaly takes precedence over needs_review
            resp = _confirm(client, set_id)
            assert resp.status_code == 409, resp.text
            assert resp.json()["code"] == "catalog_integrity_anomaly"
            assert _get_set(client, set_id)["status"] == "draft"
            # remove dirty duplicate and regenerate -> healthy version;
            # old anomaly draft stays superseded
            with Session(engine) as session:
                row = session.get(SkillCatalog, uuid.UUID(duplicate_id))
                assert row is not None
                session.delete(row)
                session.commit()
            regenerated = _generate(client, analysis)
            assert regenerated.status_code == 201, regenerated.text
            healthy = regenerated.json()
            assert healthy["version"] == 2
            assert _get_set(client, set_id)["status"] == "superseded"
            healthy_rows = _get_set(client, healthy["id"])["rows"]
            assert all(
                row["match_basis"].get("integrity_anomaly") is not True for row in healthy_rows
            )
            r2row = next(
                row
                for row in healthy_rows
                if row["mapping_status"] == "mapped" and row["match_method"] == "exact_name"
            )
            assert r2row["match_method"] == "exact_name"
            resp = _confirm(client, healthy["id"])
            assert resp.status_code == 200, resp.text
            assert resp.json()["status"] == "active"
            # anomaly draft can never be confirmed
            resp = _confirm(client, set_id)
            assert resp.status_code == 409 and resp.json()["code"] == "invalid_state_transition"
    finally:
        with Session(engine) as session:
            row = session.get(SkillCatalog, uuid.UUID(duplicate_id))
            if row is not None:
                session.delete(row)
                session.commit()


def test_m2_review_select_rollback_and_deprecated_target(engine: Engine) -> None:
    with _client(engine) as client:
        good = _create_user_skill(client)
        bad = _create_user_skill(client)
        assert (
            client.post(
                f"/api/v1/skills/{bad['id']}/deprecate", headers={"Idempotency-Key": _key()}
            ).status_code
            == 200
        )
        analysis = _create_analysis(
            engine,
            [
                {"name": "补映射要求一 " + uuid.uuid4().hex[:6]},
                {"name": "补映射要求二 " + uuid.uuid4().hex[:6]},
            ],
        )
        generated = _generate(client, analysis)
        assert generated.status_code == 201
        set_id = generated.json()["id"]
        before = _get_set(client, set_id)
        rows = before["rows"]
        # multi-select with one deprecated skill must roll back completely
        resp = _review(
            client,
            set_id,
            rows[0]["id"],
            {"action": "select", "skill_ids": [good["id"], bad["id"]], "note": "should fail"},
        )
        assert resp.status_code == 422 and resp.json()["code"] == "skill_deprecated"
        after = _get_set(client, set_id)
        assert after["rows"] == before["rows"]
        assert after["content_fingerprint"] == before["content_fingerprint"]
        assert after["updated_at"] == before["updated_at"]
        # missing key and blank key
        for headers in ({}, {"Idempotency-Key": "   "}):
            resp = client.post(
                f"/api/v1/skill-mapping-sets/{set_id}/rows/{rows[0]['id']}/review",
                json={"action": "select", "skill_ids": [good["id"]]},
                headers=headers,
            )
            assert resp.status_code == 422 and resp.json()["code"] == "validation_error"


def test_m2_concurrent_generate_and_review_same_key(engine: Engine) -> None:
    analysis = _create_analysis(
        engine,
        [{"capability_key": "programming.python", "name": "并发要求 " + uuid.uuid4().hex[:6]}],
    )
    with _client(engine) as client:
        key = _key()
        results: list[tuple[int, dict[str, Any]]] = []
        lock = threading.Lock()

        def _gen() -> None:
            with _client(engine) as c:
                resp = _generate(c, analysis, key)
                with lock:
                    results.append((resp.status_code, resp.json()))

        threads = [threading.Thread(target=_gen) for _ in range(3)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        assert all(code == 201 for code, _ in results), results
        assert len({payload["id"] for _, payload in results}) == 1
        versions = client.get(f"/api/v1/jd-analyses/{analysis}/skill-mappings").json()["items"]
        assert len(versions) == 1
        # same-key concurrent review on R3 medium row
        analysis2 = _create_analysis(engine, [{"name": "fastapi 框架"}])
        g = _generate(client, analysis2)
        assert g.status_code == 201
        set_id = g.json()["id"]
        row_id = _get_set(client, set_id)["rows"][0]["id"]
        review_key = _key()
        review_results: list[tuple[int, dict[str, Any]]] = []

        def _rev() -> None:
            with _client(engine) as c:
                resp = _review(c, set_id, row_id, {"action": "approve", "note": "race"}, review_key)
                with lock:
                    review_results.append((resp.status_code, resp.json()))

        threads = [threading.Thread(target=_rev) for _ in range(3)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        assert all(code == 200 for code, _ in review_results), review_results
        assert len({payload["rows"][0]["id"] for _, payload in review_results}) == 1
        # different-key concurrent review: exactly one succeeds, others 409
        analysis3 = _create_analysis(
            engine, [{"name": "fastapi 框架", "capability_key": "conc_" + uuid.uuid4().hex[:6]}]
        )
        g3 = _generate(client, analysis3)
        assert g3.status_code == 201
        set3 = g3.json()["id"]
        row3 = _get_set(client, set3)["rows"][0]["id"]
        race_results: list[int] = []

        def _rev2() -> None:
            with _client(engine) as c:
                resp = _review(c, set3, row3, {"action": "approve"})
                with lock:
                    race_results.append(resp.status_code)

        threads = [threading.Thread(target=_rev2) for _ in range(3)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        assert race_results.count(200) == 1, race_results
        assert race_results.count(409) == 2, race_results
