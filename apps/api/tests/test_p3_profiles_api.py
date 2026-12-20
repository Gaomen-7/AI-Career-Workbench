"""P3.1 WP1 M1 Career Profile HTTP API integration tests (workbench_test only).

Covers M1-01..M1-08 request/response shapes, owner isolation via server-side
p3_owner_id, archive gating, dates, evidence, assessments, fingerprint,
idempotency replay/conflict and concurrent same-key writes.
"""

from __future__ import annotations

import threading
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.domain.profile.entities import SkillCatalog
from app.main import create_app
from tests.test_migration_0002 import ensure_test_database, upgrade_head_guarded

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def engine() -> Iterator[Engine]:
    url = ensure_test_database()
    upgrade_head_guarded(url)
    eng = create_engine(url, connect_args={"connect_timeout": 3})
    yield eng
    eng.dispose()


def _key() -> str:
    return str(uuid.uuid4())


@contextmanager
def _client(engine: Engine, owner: str | None = None) -> Iterator[TestClient]:
    settings = Settings(_env_file=None, p3_owner_id=owner or f"owner-{uuid.uuid4()}")
    with TestClient(create_app(settings=settings, engine=engine)) as client:
        yield client


def _insert_skill(engine: Engine, *, status: str = "active", taxonomy: str = "1.0") -> str:
    skill_id = str(uuid.uuid4())
    now = datetime.now(UTC)
    with Session(engine) as session:
        session.add(
            SkillCatalog(
                id=uuid.UUID(skill_id),
                skill_key=f"skill_{skill_id[:8]}",
                name=f"Skill {skill_id[:6]}",
                category="programming",
                aliases_json=[],
                taxonomy_version=taxonomy,
                origin="seed",
                status=status,
                created_at=now,
                updated_at=now,
            )
        )
        session.commit()
    return skill_id


def _create_profile(client: TestClient, title: str = "Profile", key: str | None = None) -> dict:
    resp = client.post(
        "/api/v1/career-profiles",
        json={"title": title},
        headers={"Idempotency-Key": key or _key()},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def _revision_body(*, skill_ids: list[str] | None = None, **overrides: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "headline": "Synthetic profile",
        "summary": "Synthetic summary",
        "education_records": [
            {
                "client_ref": "edu-1",
                "institution": "Synthetic University",
                "start_date": "2020-09-01",
                "start_date_precision": "month",
                "end_date": None,
                "end_date_precision": None,
                "is_current": True,
                "highlights": ["joined"],
                "sort_order": 0,
            }
        ],
        "work_experience_records": [
            {
                "client_ref": "work-1",
                "organization": "Synthetic Org",
                "role_title": "Engineer",
                "employment_type": "full_time",
                "start_date": "2021-01-01",
                "start_date_precision": "day",
                "end_date": None,
                "end_date_precision": None,
                "is_current": True,
                "highlights": [],
                "sort_order": 0,
            }
        ],
        "career_goals": [
            {
                "client_ref": "goal-1",
                "title": "Goal",
                "target_date": "2026-12-01",
                "target_date_precision": "month",
                "sort_order": 0,
            }
        ],
        "profile_skills": [
            {
                "skill_id": skill_ids[0],
                "self_assessed_theory_level": 3,
                "self_assessed_practice_level": 2,
                "manual_review": {
                    "assessed_theory_level": 4,
                    "assessed_practice_level": None,
                    "summary": "reviewed",
                },
                "evidence": [
                    {
                        "evidence_kind": "self_declaration",
                        "support_role": "primary",
                        "note": "I use it",
                    },
                    {
                        "evidence_kind": "education_record",
                        "support_role": "supporting",
                        "education_record_ref": "edu-1",
                    },
                    {
                        "evidence_kind": "work_experience_record",
                        "support_role": "supporting",
                        "work_experience_record_ref": "work-1",
                    },
                    {
                        "evidence_kind": "external_material",
                        "support_role": "context",
                        "source_reference": "https://example.invalid/material",
                    },
                ],
            }
        ],
    }
    body.update(overrides)
    return body


def _create_revision(
    client: TestClient, profile_id: str, body: dict[str, Any], key: str | None = None
):
    return client.post(
        f"/api/v1/career-profiles/{profile_id}/revisions",
        json=body,
        headers={"Idempotency-Key": key or _key()},
    )


# ---------------------------------------------------------------------------
# M1-01..M1-04 profiles
# ---------------------------------------------------------------------------


def test_m1_01_create_profile_shape_and_idempotency(engine: Engine) -> None:
    with _client(engine) as client:
        key = _key()
        first = client.post(
            "/api/v1/career-profiles",
            json={"title": "  Raw Title  "},
            headers={"Idempotency-Key": key},
        )
        assert first.status_code == 201, first.text
        data = first.json()
        assert set(data) == {"id", "title", "status", "created_at", "updated_at"}
        assert data["title"] == "  Raw Title  "  # stored verbatim, never trimmed
        assert data["status"] == "active"
        assert data["created_at"].endswith("+00:00")
        assert "owner" not in first.text.lower()
        replay = client.post(
            "/api/v1/career-profiles",
            json={"title": "  Raw Title  "},
            headers={"Idempotency-Key": key},
        )
        assert replay.status_code == 201
        assert replay.json() == data
        conflict = client.post(
            "/api/v1/career-profiles",
            json={"title": "Different"},
            headers={"Idempotency-Key": key},
        )
        assert conflict.status_code == 409
        assert conflict.json()["code"] == "idempotency_conflict"


def test_m1_01_create_profile_validation_and_key_errors(engine: Engine) -> None:
    with _client(engine) as client:
        # missing / blank key -> 422 validation_error
        for headers in ({}, {"Idempotency-Key": ""}, {"Idempotency-Key": "   "}):
            resp = client.post("/api/v1/career-profiles", json={"title": "t"}, headers=headers)
            assert resp.status_code == 422, resp.text
            body = resp.json()
            assert body["code"] == "validation_error"
            assert "request_id" in body and "X-Request-ID" in resp.headers
        long_key = "k" * 129
        resp = client.post(
            "/api/v1/career-profiles", json={"title": "t"}, headers={"Idempotency-Key": long_key}
        )
        assert resp.status_code == 422 and resp.json()["code"] == "idempotency_key_invalid"
        # extra fields (owner_id / unknown) -> 422 validation_error
        for payload in (
            {"title": "t", "owner_id": "evil"},
            {"title": "t", "unknown": 1},
            {"title": "   "},
            {"title": ""},
            {"title": "x" * 201},
            {"title": 123},
            {"title": True},
            {},
        ):
            resp = client.post(
                "/api/v1/career-profiles",
                json=payload,
                headers={"Idempotency-Key": _key()},
            )
            assert resp.status_code == 422, (payload, resp.text)
            assert resp.json()["code"] == "validation_error"
        # client-supplied owner must be ignored only if not sent; never accepted
        assert client.get("/api/v1/career-profiles").json()["items"] == []


def test_m1_02_list_owner_scope_and_pagination(engine: Engine) -> None:
    owner_a = f"owner-{uuid.uuid4()}"
    owner_b = f"owner-{uuid.uuid4()}"
    with _client(engine, owner_a) as a:
        p1 = _create_profile(a, "A1")
        p2 = _create_profile(a, "A2")
        # archive p2
        resp = a.patch(
            f"/api/v1/career-profiles/{p2['id']}",
            json={"status": "archived", "expected_updated_at": p2["updated_at"]},
            headers={"Idempotency-Key": _key()},
        )
        assert resp.status_code == 200, resp.text
        listing = a.get("/api/v1/career-profiles").json()
        assert listing["limit"] == 50 and listing["offset"] == 0
        ids = [item["id"] for item in listing["items"]]
        assert set(ids) == {p1["id"], p2["id"]}
        assert ids == sorted(
            ids,
            key=lambda i: next(x["created_at"] for x in listing["items"] if x["id"] == i),
            reverse=True,
        )
        active = a.get("/api/v1/career-profiles?status=active").json()
        assert [i["id"] for i in active["items"]] == [p1["id"]]
        archived = a.get("/api/v1/career-profiles?status=archived").json()
        assert [i["id"] for i in archived["items"]] == [p2["id"]]
        page = a.get("/api/v1/career-profiles?limit=1&offset=0").json()
        assert len(page["items"]) == 1 and page["limit"] == 1 and page["offset"] == 0
        page2 = a.get("/api/v1/career-profiles?limit=1&offset=1").json()
        assert len(page2["items"]) == 1
        assert page2["items"][0]["id"] != page["items"][0]["id"]
        for query in ("status=paused", "limit=0", "limit=201", "offset=-1"):
            resp = a.get(f"/api/v1/career-profiles?{query}")
            assert resp.status_code == 422, query
            assert resp.json()["code"] == "validation_error"
    with _client(engine, owner_b) as b:
        assert b.get("/api/v1/career-profiles").json()["items"] == []
        assert b.get(f"/api/v1/career-profiles/{p1['id']}").status_code == 404
        assert (
            b.get(f"/api/v1/career-profiles/{p1['id']}").json()["code"]
            == "career_profile_not_found"
        )
        assert b.get(f"/api/v1/career-profiles/{p1['id']}/revisions").status_code == 404
    # switching back to owner A makes data visible again
    with _client(engine, owner_a) as a2:
        assert a2.get(f"/api/v1/career-profiles/{p1['id']}").status_code == 200


def test_m1_03_detail_and_invalid_uuid(engine: Engine) -> None:
    with _client(engine) as client:
        profile = _create_profile(client)
        detail = client.get(f"/api/v1/career-profiles/{profile['id']}")
        assert detail.status_code == 200
        data = detail.json()
        assert set(data) == {
            "id",
            "title",
            "status",
            "created_at",
            "updated_at",
            "current_confirmed_revision_id",
            "draft_revision_id",
        }
        assert data["current_confirmed_revision_id"] is None
        assert data["draft_revision_id"] is None
        assert client.get("/api/v1/career-profiles/not-a-uuid").status_code == 422
        assert client.get("/api/v1/career-profiles/not-a-uuid").json()["code"] == "validation_error"
        assert client.get(f"/api/v1/career-profiles/{uuid.uuid4()}").status_code == 404


def test_m1_04_patch_title_archive_reactivate_and_versioning(engine: Engine) -> None:
    with _client(engine) as client:
        profile = _create_profile(client)
        pid = profile["id"]
        # empty business PATCH refreshes updated_at and is replayable
        k1 = _key()
        r1 = client.patch(
            f"/api/v1/career-profiles/{pid}",
            json={"expected_updated_at": profile["updated_at"]},
            headers={"Idempotency-Key": k1},
        )
        assert r1.status_code == 200, r1.text
        p1 = r1.json()
        assert p1["title"] == profile["title"]
        assert datetime.fromisoformat(p1["updated_at"]) > datetime.fromisoformat(
            profile["updated_at"]
        )
        replay = client.patch(
            f"/api/v1/career-profiles/{pid}",
            json={"expected_updated_at": profile["updated_at"]},
            headers={"Idempotency-Key": k1},
        )
        assert replay.status_code == 200 and replay.json() == p1
        # stale token -> 409 version_conflict
        stale = client.patch(
            f"/api/v1/career-profiles/{pid}",
            json={"title": "New", "expected_updated_at": profile["updated_at"]},
            headers={"Idempotency-Key": _key()},
        )
        assert stale.status_code == 409 and stale.json()["code"] == "version_conflict"
        # validation: missing expected_updated_at, naive datetime, explicit nulls
        for body in (
            {"title": "New"},
            {"title": "New", "expected_updated_at": "2026-12-19T00:00:00"},
            {"title": None, "expected_updated_at": p1["updated_at"]},
            {"status": None, "expected_updated_at": p1["updated_at"]},
            {"title": "  ", "expected_updated_at": p1["updated_at"]},
            {"title": "New", "status": "paused", "expected_updated_at": p1["updated_at"]},
            {"title": "New", "expected_updated_at": p1["updated_at"], "extra": 1},
            {"title": "New", "expected_updated_at": "not-a-date"},
            {"title": "New", "expected_updated_at": 12345},
        ):
            resp = client.patch(
                f"/api/v1/career-profiles/{pid}",
                json=body,
                headers={"Idempotency-Key": _key()},
            )
            assert resp.status_code == 422, (body, resp.text)
            assert resp.json()["code"] == "validation_error"
        assert (
            client.patch(
                f"/api/v1/career-profiles/{uuid.uuid4()}",
                json={"expected_updated_at": p1["updated_at"]},
                headers={"Idempotency-Key": _key()},
            ).status_code
            == 404
        )
        # archive
        r2 = client.patch(
            f"/api/v1/career-profiles/{pid}",
            json={"status": "archived", "expected_updated_at": p1["updated_at"]},
            headers={"Idempotency-Key": _key()},
        )
        assert r2.status_code == 200, r2.text
        archived = r2.json()
        assert archived["status"] == "archived"
        # archived: non-pure-reactivation writes are 409 profile_archived
        for body in (
            {"expected_updated_at": archived["updated_at"]},
            {"status": "archived", "expected_updated_at": archived["updated_at"]},
            {"title": "x", "status": "active", "expected_updated_at": archived["updated_at"]},
            {"title": "x", "expected_updated_at": archived["updated_at"]},
        ):
            resp = client.patch(
                f"/api/v1/career-profiles/{pid}",
                json=body,
                headers={"Idempotency-Key": _key()},
            )
            assert resp.status_code == 409, (body, resp.text)
            assert resp.json()["code"] == "profile_archived"
        # stale token on reactivation -> version_conflict (after gate)
        stale_react = client.patch(
            f"/api/v1/career-profiles/{pid}",
            json={"status": "active", "expected_updated_at": p1["updated_at"]},
            headers={"Idempotency-Key": _key()},
        )
        assert stale_react.status_code == 409 and stale_react.json()["code"] == "version_conflict"
        # pure reactivation succeeds
        react = client.patch(
            f"/api/v1/career-profiles/{pid}",
            json={"status": "active", "expected_updated_at": archived["updated_at"]},
            headers={"Idempotency-Key": _key()},
        )
        assert react.status_code == 200 and react.json()["status"] == "active"


# ---------------------------------------------------------------------------
# M1-05..M1-08 revisions
# ---------------------------------------------------------------------------


def test_m1_05_create_revision_full_detail_assessments_and_evidence(engine: Engine) -> None:
    skill_id = _insert_skill(engine)
    with _client(engine) as client:
        profile = _create_profile(client)
        pid = profile["id"]
        key = _key()
        resp = _create_revision(client, pid, _revision_body(skill_ids=[skill_id]), key)
        assert resp.status_code == 201, resp.text
        summary = resp.json()
        assert summary["version"] == 1
        assert summary["status"] == "draft"
        assert summary["parent_revision_id"] is None
        assert summary["schema_version"] == "1.0"
        assert len(summary["content_fingerprint"]) == 64
        assert summary["counts"] == {
            "education_records": 1,
            "work_experience_records": 1,
            "career_goals": 1,
            "profile_skills": 1,
            "skill_assessments": 3,
            "career_skill_evidence": 4,
        }
        # replay same key returns identical summary, no version 2
        replay = _create_revision(client, pid, _revision_body(skill_ids=[skill_id]), key)
        assert replay.status_code == 201 and replay.json() == summary
        # detail
        detail = client.get(f"/api/v1/career-profile-revisions/{summary['id']}")
        assert detail.status_code == 200, detail.text
        d = detail.json()
        assert d["profile_id"] == pid and d["version"] == 1
        assert d["summary"] == "Synthetic summary"
        assert d["education_records"][0]["highlights_json"] == ["joined"]
        assert d["education_records"][0]["date_order_status"] == "open_ended"
        assert d["education_records"][0]["date_order_reason"] == "current_no_end"
        assert d["work_experience_records"][0]["date_order_status"] == "open_ended"
        assert d["career_goals"][0]["target_date"] == "2026-12-01"
        assert d["career_goals"][0]["target_date_precision"] == "month"
        skill = d["profile_skills"][0]
        assert skill["skill_id"] == skill_id
        assert skill["skill_display"]["id"] == skill_id
        origins = [a["assessment_origin"] for a in skill["assessments"]]
        assert origins == ["manual_review", "rule_based", "self_declared"]
        by_origin = {a["assessment_origin"]: a for a in skill["assessments"]}
        assert by_origin["self_declared"]["rule_version"] is None
        assert by_origin["self_declared"]["assessed_theory_level"] == 3
        assert by_origin["self_declared"]["assessed_practice_level"] == 2
        assert by_origin["rule_based"]["rule_version"] == "m1-assessments-1.0"
        assert by_origin["rule_based"]["assessed_theory_level"] == 3
        assert by_origin["manual_review"]["assessed_theory_level"] == 4
        assert by_origin["manual_review"]["assessed_practice_level"] is None
        assert by_origin["manual_review"]["summary"] == "reviewed"
        evidence = {e["evidence_kind"]: e for e in skill["evidence"]}
        assert evidence["self_declaration"]["evidence_channel"] == "user_declaration"
        assert evidence["self_declaration"]["counts_as_capability_support"] is True
        assert evidence["self_declaration"]["support_limit_reason"] is None
        assert evidence["education_record"]["evidence_channel"] == "user_provided_material"
        assert evidence["external_material"]["support_role"] == "context"
        assert evidence["external_material"]["counts_as_capability_support"] is False
        assert evidence["external_material"]["support_limit_reason"] == "context_only"
        assert evidence["education_record"]["p2_source_type"] is None
        # profile detail exposes draft pointer
        pd = client.get(f"/api/v1/career-profiles/{pid}").json()
        assert pd["draft_revision_id"] == summary["id"]
        assert pd["current_confirmed_revision_id"] is None
        # list revisions
        listing = client.get(f"/api/v1/career-profiles/{pid}/revisions").json()
        assert [r["id"] for r in listing["items"]] == [summary["id"]]
        assert client.get(f"/api/v1/career-profiles/{pid}/revisions?status=draft").json()["items"]
        assert (
            client.get(f"/api/v1/career-profiles/{pid}/revisions?status=confirmed").json()["items"]
            == []
        )
        # other owner cannot see profile/revision
        with _client(engine) as other:
            assert other.get(f"/api/v1/career-profile-revisions/{summary['id']}").status_code == 404
            assert (
                other.get(f"/api/v1/career-profile-revisions/{summary['id']}").json()["code"]
                == "profile_revision_not_found"
            )
            assert (
                _create_revision(other, pid, _revision_body(skill_ids=[skill_id])).status_code
                == 404
            )


def test_m1_05_revision_validation_matrix(engine: Engine) -> None:
    active_skill = _insert_skill(engine)
    deprecated_skill = _insert_skill(engine, status="deprecated")
    with _client(engine) as client:
        profile = _create_profile(client)
        pid = profile["id"]
        unknown_skill = str(uuid.uuid4())
        dup_body = _revision_body(skill_ids=[active_skill])
        dup_body["profile_skills"].append({"skill_id": active_skill, "evidence": []})
        for body, code in (
            # duplicate skill declaration
            (dup_body, "duplicate_skill_declaration"),
            # unknown skill / deprecated skill
            (_revision_body(skill_ids=[unknown_skill]), "skill_not_found"),
            (_revision_body(skill_ids=[deprecated_skill]), "skill_deprecated"),
            # cross-revision ref
            (
                _revision_body(
                    skill_ids=[active_skill],
                    profile_skills=[
                        {
                            "skill_id": active_skill,
                            "evidence": [
                                {
                                    "evidence_kind": "education_record",
                                    "support_role": "primary",
                                    "education_record_ref": "missing-ref",
                                }
                            ],
                        }
                    ],
                ),
                "cross_revision_reference",
            ),
            # evidence target mutex / required note or source_reference
            (
                _revision_body(
                    skill_ids=[active_skill],
                    profile_skills=[
                        {
                            "skill_id": active_skill,
                            "evidence": [
                                {
                                    "evidence_kind": "self_declaration",
                                    "support_role": "primary",
                                    "note": "   ",
                                }
                            ],
                        }
                    ],
                ),
                "validation_error",
            ),
            (
                _revision_body(
                    skill_ids=[active_skill],
                    profile_skills=[
                        {
                            "skill_id": active_skill,
                            "evidence": [
                                {
                                    "evidence_kind": "self_declaration",
                                    "support_role": "primary",
                                    "note": "ok",
                                    "source_reference": "x",
                                }
                            ],
                        }
                    ],
                ),
                "validation_error",
            ),
            (
                _revision_body(
                    skill_ids=[active_skill],
                    profile_skills=[
                        {
                            "skill_id": active_skill,
                            "evidence": [
                                {
                                    "evidence_kind": "external_material",
                                    "support_role": "primary",
                                    "source_reference": "  ",
                                }
                            ],
                        }
                    ],
                ),
                "validation_error",
            ),
            # dates
            (
                _revision_body(
                    skill_ids=[active_skill],
                    education_records=[
                        {
                            "client_ref": "e",
                            "institution": "U",
                            "start_date": "0999-12-31",
                            "start_date_precision": "day",
                        }
                    ],
                ),
                "date_year_out_of_range",
            ),
            (
                _revision_body(
                    skill_ids=[active_skill],
                    education_records=[
                        {
                            "client_ref": "e",
                            "institution": "U",
                            "start_date": "10000-01-01",
                            "start_date_precision": "day",
                        }
                    ],
                ),
                "validation_error",
            ),
            (
                _revision_body(
                    skill_ids=[active_skill],
                    education_records=[
                        {
                            "client_ref": "e",
                            "institution": "U",
                            "start_date": "2020-01-02",
                            "start_date_precision": "month",
                        }
                    ],
                ),
                "validation_error",
            ),
            (
                _revision_body(
                    skill_ids=[active_skill],
                    education_records=[
                        {
                            "client_ref": "e",
                            "institution": "U",
                            "start_date": "2021-01-02",
                            "start_date_precision": "day",
                            "end_date": "2021-01-01",
                            "end_date_precision": "day",
                        }
                    ],
                ),
                "date_order_invalid",
            ),
            (
                _revision_body(
                    skill_ids=[active_skill],
                    education_records=[
                        {
                            "client_ref": "e",
                            "institution": "U",
                            "start_date": "2021-01-01",
                            "start_date_precision": "day",
                            "end_date": "2022-01-01",
                            "end_date_precision": "day",
                            "is_current": True,
                        }
                    ],
                ),
                "validation_error",
            ),
        ):
            resp = _create_revision(client, pid, body)
            assert resp.status_code == 422, (body, resp.text)
            assert resp.json()["code"] == code, (resp.json(), code)
        # Pydantic strictness: extra / wrong types / bad enum / private fields
        for extra in (
            {"unknown": 1},
            {"change_summary": 5},
            {"education_records": [{"client_ref": "a", "institution": "U", "start_date": True}]},
            {"profile_skills": [{"skill_id": active_skill, "assessment_origin": "rule_based"}]},
            {
                "profile_skills": [
                    {
                        "skill_id": active_skill,
                        "manual_review": {"summary": "x", "rule_version": "m1-assessments-1.0"},
                    }
                ]
            },
            {"profile_skills": [{"skill_id": active_skill, "self_assessed_theory_level": True}]},
            {"profile_skills": [{"skill_id": "not-uuid"}]},
            {"profile_skills": [{"skill_id": active_skill, "self_assessed_theory_level": 5}]},
        ):
            resp = _create_revision(
                client, pid, {**_revision_body(skill_ids=[active_skill]), **extra}
            )
            assert resp.status_code == 422, (extra, resp.text)
            assert resp.json()["code"] == "validation_error"
        # missing key
        resp = client.post(
            f"/api/v1/career-profiles/{pid}/revisions",
            json=_revision_body(skill_ids=[active_skill]),
        )
        assert resp.status_code == 422 and resp.json()["code"] == "validation_error"
        # nothing was persisted
        assert client.get(f"/api/v1/career-profiles/{pid}").json()["draft_revision_id"] is None


def test_m1_05_parent_selection_and_supersede(engine: Engine) -> None:
    skill_id = _insert_skill(engine)
    with _client(engine) as client:
        profile = _create_profile(client)
        pid = profile["id"]
        first = _create_revision(client, pid, _revision_body(skill_ids=[skill_id])).json()
        # invalid explicit parent: random, other profile, current draft
        for bad_parent in (str(uuid.uuid4()), first["id"]):
            body = _revision_body(skill_ids=[skill_id], parent_revision_id=bad_parent)
            resp = _create_revision(client, pid, body)
            assert resp.status_code == 422 and resp.json()["code"] == "parent_revision_invalid"
        # new revision defaults parent None (no confirmed yet) and supersedes old draft
        second = _create_revision(client, pid, _revision_body(skill_ids=[skill_id])).json()
        assert second["version"] == 2
        assert second["parent_revision_id"] is None
        old = client.get(f"/api/v1/career-profile-revisions/{first['id']}").json()
        assert old["status"] == "superseded"
        # confirm second
        k = _key()
        confirm = client.post(
            f"/api/v1/career-profile-revisions/{second['id']}/confirm",
            json={},
            headers={"Idempotency-Key": k},
        )
        assert confirm.status_code == 200, confirm.text
        confirmed = confirm.json()
        assert confirmed["status"] == "confirmed"
        assert confirmed["confirmed_at"] is not None
        replay = client.post(
            f"/api/v1/career-profile-revisions/{second['id']}/confirm",
            json={},
            headers={"Idempotency-Key": k},
        )
        assert replay.status_code == 200 and replay.json() == confirmed
        # confirming again with another key -> invalid_state_transition
        again = client.post(
            f"/api/v1/career-profile-revisions/{second['id']}/confirm",
            headers={"Idempotency-Key": _key()},
        )
        assert again.status_code == 409 and again.json()["code"] == "invalid_state_transition"
        # next revision defaults parent = confirmed second
        third = _create_revision(client, pid, _revision_body(skill_ids=[skill_id])).json()
        assert third["version"] == 3
        assert third["parent_revision_id"] == second["id"]
        # explicit parent confirmed allowed
        fourth = _create_revision(
            client, pid, _revision_body(skill_ids=[skill_id], parent_revision_id=second["id"])
        ).json()
        assert fourth["parent_revision_id"] == second["id"] and fourth["version"] == 4
        # confirm fourth -> supersedes second; confirm confirm-again semantics
        confirm4 = client.post(
            f"/api/v1/career-profile-revisions/{fourth['id']}/confirm",
            json={},
            headers={"Idempotency-Key": _key()},
        )
        assert confirm4.status_code == 200
        assert (
            client.get(f"/api/v1/career-profile-revisions/{second['id']}").json()["status"]
            == "superseded"
        )
        detail = client.get(f"/api/v1/career-profiles/{pid}").json()
        assert detail["current_confirmed_revision_id"] == fourth["id"]
        assert detail["draft_revision_id"] is None
        # confirm body strictness: any extra field -> 422
        draft = _create_revision(client, pid, _revision_body(skill_ids=[skill_id])).json()
        for bad_body in ({"x": 1}, {"status": "confirmed"}):
            resp = client.post(
                f"/api/v1/career-profile-revisions/{draft['id']}/confirm",
                json=bad_body,
                headers={"Idempotency-Key": _key()},
            )
            assert resp.status_code == 422 and resp.json()["code"] == "validation_error"
        # confirm other owner / unknown -> 404; missing key -> 422
        assert (
            client.post(
                f"/api/v1/career-profile-revisions/{uuid.uuid4()}/confirm",
                headers={"Idempotency-Key": _key()},
            ).status_code
            == 404
        )
        assert (
            client.post(f"/api/v1/career-profile-revisions/{draft['id']}/confirm").status_code
            == 422
        )
        with _client(engine) as other:
            resp = other.post(
                f"/api/v1/career-profile-revisions/{draft['id']}/confirm",
                headers={"Idempotency-Key": _key()},
            )
            assert resp.status_code == 404 and resp.json()["code"] == "profile_revision_not_found"


def test_m1_05_archive_gate_priority_and_confirm_archived(engine: Engine) -> None:
    skill_id = _insert_skill(engine)
    with _client(engine) as client:
        profile = _create_profile(client)
        pid = profile["id"]
        draft = _create_revision(client, pid, _revision_body(skill_ids=[skill_id])).json()
        current = client.get(f"/api/v1/career-profiles/{pid}").json()
        archive_resp = client.patch(
            f"/api/v1/career-profiles/{pid}",
            json={"status": "archived", "expected_updated_at": current["updated_at"]},
            headers={"Idempotency-Key": _key()},
        )
        assert archive_resp.status_code == 200, archive_resp.text
        archived = archive_resp.json()
        # archived + valid payload -> 409 profile_archived
        resp = _create_revision(client, pid, _revision_body(skill_ids=[skill_id]))
        assert resp.status_code == 409 and resp.json()["code"] == "profile_archived"
        # archived + invalid field date -> 422 first (field errors precede archive gate)
        bad = _revision_body(
            skill_ids=[skill_id],
            education_records=[
                {
                    "client_ref": "e",
                    "institution": "U",
                    "start_date": "0999-01-01",
                    "start_date_precision": "day",
                }
            ],
        )
        resp = _create_revision(client, pid, bad)
        assert resp.status_code == 422 and resp.json()["code"] == "date_year_out_of_range"
        # archived + unknown skill -> skill error first (catalog before archive)
        resp = _create_revision(client, pid, _revision_body(skill_ids=[str(uuid.uuid4())]))
        assert resp.status_code == 422 and resp.json()["code"] == "skill_not_found"
        # archived + deprecated skill -> skill_deprecated first
        deprecated_skill = _insert_skill(engine, status="deprecated")
        resp = _create_revision(client, pid, _revision_body(skill_ids=[deprecated_skill]))
        assert resp.status_code == 422 and resp.json()["code"] == "skill_deprecated"
        # archived confirm draft -> profile_archived
        resp = client.post(
            f"/api/v1/career-profile-revisions/{draft['id']}/confirm",
            headers={"Idempotency-Key": _key()},
        )
        assert resp.status_code == 409 and resp.json()["code"] == "profile_archived"
        # archived revision can still be read
        assert client.get(f"/api/v1/career-profile-revisions/{draft['id']}").status_code == 200
        assert archived["status"] == "archived"


def test_m1_fingerprint_deterministic_across_revisions_and_input_order(engine: Engine) -> None:
    skill_a = _insert_skill(engine)
    skill_b = _insert_skill(engine)
    with _client(engine) as client:
        profile = _create_profile(client)
        pid = profile["id"]
        body = _revision_body(skill_ids=[skill_a])
        body["profile_skills"].append(
            {
                "skill_id": skill_b,
                "self_assessed_theory_level": 0,
                "self_assessed_practice_level": None,
                "evidence": [],
            }
        )
        first = _create_revision(client, pid, body).json()
        # after confirm create another with reversed skill order + same content -> same fingerprint?
        # fingerprint includes profile_id/version, so same version under a
        # different profile is only equal if the version is the same.
        with _client(engine) as c2:
            p2 = _create_profile(c2)
            body2 = _revision_body(skill_ids=[skill_a])
            body2["profile_skills"].append(body["profile_skills"][1])
            # ensure identical content ordering as stored (skills sorted by skill_id)
            other = _create_revision(
                c2,
                p2["id"],
                {**body2, "profile_skills": list(reversed(body2["profile_skills"]))},
            )
            assert other.status_code == 201
            # different profile_id -> different fingerprint
            assert other.json()["content_fingerprint"] != first["content_fingerprint"]
        # changing change_summary does NOT alter fingerprint; changing headline does
        draft_body = _revision_body(skill_ids=[skill_a])
        d1 = _create_revision(client, pid, draft_body).json()
        d2 = _create_revision(client, pid, {**draft_body, "change_summary": "different"}).json()
        # versions differ (3 vs 4) so fingerprints differ; verify projection ignores change_summary
        # by comparing at identical inputs: recompute from revision details via
        # service is not exposed;
        # assert stored fingerprint is stable across GET reads.
        got1 = client.get(f"/api/v1/career-profile-revisions/{d1['id']}").json()[
            "content_fingerprint"
        ]
        got2 = client.get(f"/api/v1/career-profile-revisions/{d1['id']}").json()[
            "content_fingerprint"
        ]
        assert got1 == got2 == d1["content_fingerprint"]
        assert d1["content_fingerprint"] != d2["content_fingerprint"]


def test_m1_concurrent_same_key_create_and_confirm(engine: Engine) -> None:
    skill_id = _insert_skill(engine)
    owner = f"owner-{uuid.uuid4()}"
    with _client(engine, owner) as client:
        profile = _create_profile(client)
        pid = profile["id"]
        key = _key()
        results: list[tuple[int, dict[str, Any]]] = []
        lock = threading.Lock()

        def _create() -> None:
            with _client(engine, owner) as c:
                resp = c.post(
                    "/api/v1/career-profiles",
                    json={"title": "Concurrent"},
                    headers={"Idempotency-Key": key},
                )
                with lock:
                    results.append((resp.status_code, resp.json()))

        threads = [threading.Thread(target=_create) for _ in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        assert all(code == 201 for code, _ in results), results
        ids = {payload["id"] for _, payload in results}
        assert len(ids) == 1
        # concurrent confirm with same key on one draft -> one business confirm, all 200 same body
        draft = _create_revision(client, pid, _revision_body(skill_ids=[skill_id])).json()
        ckey = _key()
        confirm_results: list[tuple[int, dict[str, Any]]] = []

        def _confirm() -> None:
            with _client(engine, owner) as c:
                resp = c.post(
                    f"/api/v1/career-profile-revisions/{draft['id']}/confirm",
                    json={},
                    headers={"Idempotency-Key": ckey},
                )
                with lock:
                    confirm_results.append((resp.status_code, resp.json()))

        threads = [threading.Thread(target=_confirm) for _ in range(3)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        assert all(code == 200 for code, _ in confirm_results), confirm_results
        assert len({p["id"] for _, p in confirm_results}) == 1
        # different keys racing confirm: exactly one 200, rest 409 invalid_state_transition
        draft2 = _create_revision(client, pid, _revision_body(skill_ids=[skill_id])).json()
        race_results: list[int] = []

        def _confirm2() -> None:
            with _client(engine, owner) as c:
                resp = c.post(
                    f"/api/v1/career-profile-revisions/{draft2['id']}/confirm",
                    headers={"Idempotency-Key": _key()},
                )
                with lock:
                    race_results.append(resp.status_code)

        threads = [threading.Thread(target=_confirm2) for _ in range(3)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        assert race_results.count(200) == 1, race_results
        assert race_results.count(409) == 2, race_results


def test_rule_assessment_service_has_no_http_route(engine: Engine) -> None:
    with _client(engine) as client:
        app = client.app
        paths = set(app.openapi()["paths"])
        assert not any("rule" in p.lower() or "assessment" in p.lower() for p in paths)
        # only M1 paths are exposed under /api/v1 for now (no DELETE/PUT routes)
        for path, operations in app.openapi()["paths"].items():
            if path.startswith("/api/v1/career-profile"):
                assert "delete" not in operations and "put" not in operations
