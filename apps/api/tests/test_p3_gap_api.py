"""P3.1 WP3 M3 gap analysis API integration tests (workbench_test only)."""

from __future__ import annotations

import hashlib
import json
import threading
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, select, text
from sqlalchemy.orm import Session

from app.domain.jd.entities import JdAnalysis, Job, JobRevision, Requirement
from app.domain.p2.entities import EngineeringEvidence, ProjectContribution
from app.domain.profile.entities import SkillCatalog
from app.domain.project.entities import Project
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


def _skill_ids(engine: Engine) -> dict[str, str]:
    keys = [
        "programming.python",
        "backend.postgresql",
        "backend.fastapi",
        "backend.redis",
        "infrastructure.docker",
    ]
    with Session(engine) as session:
        rows = session.scalars(select(SkillCatalog).where(SkillCatalog.skill_key.in_(keys))).all()
        return {row.skill_key: str(row.id) for row in rows}


def _create_analysis(
    engine: Engine,
    specs: list[dict[str, Any]],
    *,
    status: str = "confirmed",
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
            summary_json={"note": "synthetic"},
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


def _mapping_specs() -> list[dict[str, Any]]:
    suffix = uuid.uuid4().hex[:6]
    return [
        {
            "capability_key": "programming.python",
            "name": "Python 工程要求 " + suffix,
            "importance": "high",
        },
        {
            "name": "Python 编程",
            "requirement_type": "preferred",
            "importance": "medium",
        },
        {"name": "Postgres", "importance": "critical"},
        {"name": "FastAPI 框架", "importance": "high"},
        {"name": "Redis 缓存", "importance": "medium"},
        {
            "capability_key": "unmatched_" + suffix,
            "name": "未映射要求 " + suffix,
            "importance": "high",
        },
    ]


def _revision_body(engine: Engine) -> dict[str, Any]:
    ids = _skill_ids(engine)
    return {
        "headline": "Synthetic M3 profile",
        "summary": "Synthetic summary",
        "education_records": [
            {
                "client_ref": "edu-valid",
                "institution": "Synthetic University A",
                "start_date": "2020-09-01",
                "start_date_precision": "month",
                "end_date": "2024-06-01",
                "end_date_precision": "month",
                "is_current": False,
                "sort_order": 0,
            },
            {
                "client_ref": "edu-overlap",
                "institution": "Synthetic University B",
                "start_date": "2021-01-01",
                "start_date_precision": "month",
                "end_date": "2021-01-01",
                "end_date_precision": "month",
                "is_current": False,
                "sort_order": 1,
            },
            {
                "client_ref": "edu-missing",
                "institution": "Synthetic University C",
                "start_date": None,
                "start_date_precision": None,
                "end_date": "2022-01-01",
                "end_date_precision": "day",
                "is_current": False,
                "sort_order": 2,
            },
        ],
        "work_experience_records": [
            {
                "client_ref": "work-current",
                "organization": "Synthetic Org",
                "role_title": "Engineer",
                "start_date": "2024-07-01",
                "start_date_precision": "day",
                "end_date": None,
                "end_date_precision": None,
                "is_current": True,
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
                "skill_id": ids["programming.python"],
                "self_assessed_theory_level": 3,
                "self_assessed_practice_level": 3,
                "evidence": [
                    {
                        "evidence_kind": "self_declaration",
                        "support_role": "primary",
                        "note": "I use Python",
                    }
                ],
            },
            {
                "skill_id": ids["backend.postgresql"],
                "self_assessed_theory_level": 3,
                "self_assessed_practice_level": 3,
                "evidence": [
                    {
                        "evidence_kind": "self_declaration",
                        "support_role": "primary",
                        "note": "I use PostgreSQL",
                    }
                ],
            },
            {
                "skill_id": ids["backend.fastapi"],
                "self_assessed_theory_level": 3,
                "self_assessed_practice_level": 3,
                "evidence": [],
            },
        ],
    }


def _create_confirmed_profile(
    client: TestClient, engine: Engine, *, body: dict[str, Any] | None = None
) -> tuple[str, str]:
    profile = client.post(
        "/api/v1/career-profiles",
        json={"title": "M3 Profile"},
        headers={"Idempotency-Key": _key()},
    ).json()
    revision = client.post(
        f"/api/v1/career-profiles/{profile['id']}/revisions",
        json=body if body is not None else _revision_body(engine),
        headers={"Idempotency-Key": _key()},
    )
    assert revision.status_code == 201, revision.text
    revision_id = revision.json()["id"]
    confirm = client.post(
        f"/api/v1/career-profile-revisions/{revision_id}/confirm",
        json={},
        headers={"Idempotency-Key": _key()},
    )
    assert confirm.status_code == 200, confirm.text
    return profile["id"], revision_id


def _create_active_mapping(client: TestClient, engine: Engine) -> tuple[str, str]:
    analysis_id = _create_analysis(engine, _mapping_specs())
    generated = client.post(
        f"/api/v1/jd-analyses/{analysis_id}/skill-mappings",
        json={},
        headers={"Idempotency-Key": _key()},
    )
    assert generated.status_code == 201, generated.text
    set_id = generated.json()["id"]
    confirmed = client.post(
        f"/api/v1/skill-mapping-sets/{set_id}/confirm",
        json={},
        headers={"Idempotency-Key": _key()},
    )
    assert confirmed.status_code == 200, confirmed.text
    return analysis_id, set_id


def _generate_gap(client: TestClient, revision_id: str, analysis_id: str, key: str | None = None):
    return client.post(
        "/api/v1/gap-analyses",
        json={
            "career_profile_revision_id": revision_id,
            "jd_analysis_id": analysis_id,
        },
        headers={"Idempotency-Key": key or _key()},
    )


def _confirm_gap(client: TestClient, gap_id: str, key: str | None = None, body: Any | None = None):
    return client.post(
        f"/api/v1/gap-analyses/{gap_id}/confirm",
        json=body if body is not None else {},
        headers={"Idempotency-Key": key or _key()},
    )


@contextmanager
def _draft_scope(client: TestClient, engine: Engine) -> Iterator[dict[str, Any]]:
    _, revision_id = _create_confirmed_profile(client, engine)
    analysis_id, set_id = _create_active_mapping(client, engine)
    resp = _generate_gap(client, revision_id, analysis_id)
    assert resp.status_code == 201, resp.text
    yield {
        "revision_id": revision_id,
        "analysis_id": analysis_id,
        "set_id": set_id,
        "gap": resp.json(),
    }


def _update_gap(engine: Engine, gap_id: str, **fields: Any) -> None:
    parts: list[str] = []
    values: dict[str, Any] = {"gap_id": uuid.UUID(gap_id)}
    for name, value in fields.items():
        if name in ("summary_json", "input_snapshot_json"):
            parts.append(f"{name} = CAST(:{name} AS jsonb)")
            values[name] = json.dumps(value)
        else:
            parts.append(f"{name} = :{name}")
            values[name] = value
    with Session(engine) as session:
        with session.begin():
            session.execute(
                text(f"UPDATE gap_analyses SET {', '.join(parts)} WHERE id = :gap_id"),
                values,
            )


# ---------------------------------------------------------------------------
# M3-01..M3-07 generate, deterministic rules and reads
# ---------------------------------------------------------------------------


def test_m3_generate_items_summary_snapshot_and_reads(engine: Engine) -> None:
    with _client(engine) as client:
        ids = _skill_ids(engine)
        _, revision_id = _create_confirmed_profile(client, engine)
        analysis_id, _ = _create_active_mapping(client, engine)
        key = _key()
        resp = _generate_gap(client, revision_id, analysis_id, key)
        assert resp.status_code == 201, resp.text
        created = resp.json()
        assert set(created) == {
            "id",
            "career_profile_revision_id",
            "job_revision_id",
            "jd_analysis_id",
            "mapping_set_id",
            "version",
            "status",
            "rule_version",
            "gap_consumer_version",
            "requirement_count",
            "input_fingerprint",
            "summary",
            "created_at",
            "updated_at",
            "confirmed_at",
        }
        assert created["status"] == "draft" and created["version"] == 1
        assert created["rule_version"] == "m3-rules-1.0"
        assert created["gap_consumer_version"] == "m3-input.v1"
        assert created["requirement_count"] == 6
        assert created["confirmed_at"] is None
        assert len(created["input_fingerprint"]) == 64
        assert created["input_fingerprint"] == created["input_fingerprint"].lower()
        assert created["input_fingerprint"] != _skill_ids(engine)["programming.python"]
        summary = created["summary"]
        assert summary["schema_version"] == "m3.summary.v1"
        assert summary["requirement_count"] == 6
        assert summary["matched_requirement_count"] == 5
        assert summary["unresolved_requirement_count"] == 1
        assert summary["rejected_only_count"] == 0
        assert summary["ambiguous_count"] == 0
        assert summary["unmapped_count"] == 1
        assert summary["item_total"] == 6
        assert summary["item_counts"] == {
            "no_gap": 2,
            "skill_gap": 1,
            "evidence_gap": 1,
            "info_unknown": 1,
            "requirement_unresolved": 1,
        }
        assert summary["recommendation_total"] == 4
        assert summary["recommendation_counts"] == {
            "develop_skill_and_evidence": 1,
            "provide_supporting_evidence": 1,
            "declare_or_assess_skill": 1,
            "complete_skill_mapping": 1,
        }
        assert summary["requirements_with_gap_item_count"] == 3
        # replay
        replay = _generate_gap(client, revision_id, analysis_id, key)
        assert replay.status_code == 201 and replay.json() == created

        gap_id = created["id"]
        detail = client.get(f"/api/v1/gap-analyses/{gap_id}?include_freshness=true")
        assert detail.status_code == 200, detail.text
        payload = detail.json()
        assert set(payload) == {
            "analysis",
            "summary",
            "items",
            "recommendations",
            "limit",
            "offset",
            "freshness",
        }
        assert payload["limit"] == 50 and payload["offset"] == 0
        assert payload["freshness"] == {
            "matches_current_inputs": True,
            "changed_inputs": [],
        }
        assert payload["summary"] == summary
        assert len(payload["items"]) == 6 and len(payload["recommendations"]) == 4
        for item in payload["items"]:
            assert set(item) == {
                "id",
                "requirement_id",
                "target_skill_id",
                "item_kind",
                "requirement_type",
                "importance",
                "required_theory_level",
                "required_practice_level",
                "profile_skill_id",
                "mapping_resolution_status",
                "level_evaluation",
                "evidence_summary",
                "detail",
                "rule_version",
            }
            assert item["rule_version"] == "m3-rules-1.0"
        for rec in payload["recommendations"]:
            assert set(rec) == {
                "id",
                "item_id",
                "requirement_id",
                "target_skill_id",
                "recommendation_kind",
                "reason_code",
                "priority",
                "rule_version",
            }
        # snapshot
        snap_resp = client.get(f"/api/v1/gap-analyses/{gap_id}/snapshot")
        assert snap_resp.status_code == 200
        snap_payload = snap_resp.json()
        assert set(snap_payload) == {
            "gap_analysis_id",
            "input_fingerprint",
            "input_snapshot_json",
        }
        assert snap_payload["gap_analysis_id"] == gap_id
        assert snap_payload["input_fingerprint"] == created["input_fingerprint"]
        snapshot = snap_payload["input_snapshot_json"]
        assert snapshot["schema_version"] == "m3.input_snapshot.v1"
        assert snapshot["rule_version"] == "m3-rules-1.0"
        assert set(snapshot["career_profile"]) == {
            "career_profile_revision_id",
            "profile_id",
            "revision_version",
            "content_fingerprint",
            "m1_schema_version",
            "reference_kind",
        }
        assert snapshot["jd"]["requirements_sorted_by"] == [
            "sort_order",
            "capability_key",
            "id",
        ]
        assert snapshot["jd"]["requirements_evidence_sorted_by"] == [
            "requirement_id",
            "segment_id",
            "start_offset",
            "end_offset",
        ]
        assert (
            snapshot["mapping"]["catalog_snapshot_ref"]["mapping_set_id"]
            == created["mapping_set_id"]
        )
        # date context four states
        statuses = {
            (entry["record_type"], entry["date_order_status"], entry["date_order_reason"])
            for entry in snapshot["date_context"]
        }
        assert ("education_record", "definite_valid", None) in statuses
        assert ("education_record", "indeterminate", "precision_overlap") in statuses
        assert ("education_record", "not_comparable", "missing_start") in statuses
        assert ("work_experience_record", "open_ended", "current_no_end") in statuses
        assert ("career_goal", None, None) in statuses
        goal = next(e for e in snapshot["date_context"] if e["record_type"] == "career_goal")
        assert goal["target_date"] == "2026-12-01" and goal["date_order_status"] is None
        assert len(snapshot["p2_reference_states"]) == 2
        self_state = snapshot["p2_reference_states"][0]
        assert self_state["evidence_kind"] == "self_declaration"
        assert self_state["evidence_channel"] == "user_declaration"
        assert self_state["p2_source_type"] is None
        assert self_state["referenced_fact_verification"] == "not_applicable"
        assert self_state["referenced_fact_validity"] == "not_applicable"
        assert self_state["fact_valid_for_support"] is True
        assert self_state["user_attribution_qualified"] is True
        assert self_state["attribution_basis"] == "self_declaration"
        assert self_state["counts_as_capability_support"] is True
        assert self_state["support_limit_reason"] is None
        assert [
            (s["profile_skill_id"], s["evidence_kind"], s["career_skill_evidence_id"])
            for s in snapshot["p2_reference_states"]
        ] == sorted(
            (s["profile_skill_id"], s["evidence_kind"], s["career_skill_evidence_id"])
            for s in snapshot["p2_reference_states"]
        )
        # requirement mapping via snapshot
        reqs = snapshot["jd"]["requirements"]
        req_python1 = next(r for r in reqs if r["capability_key"] == "programming.python")
        req_python2 = next(r for r in reqs if r["name"] == "Python 编程")
        req_pg = next(r for r in reqs if r["name"] == "Postgres")
        req_fastapi = next(r for r in reqs if r["name"] == "FastAPI 框架")
        req_redis = next(r for r in reqs if r["name"] == "Redis 缓存")
        req_unmapped = reqs[-1]
        items_by_req = {i["requirement_id"]: i for i in payload["items"]}
        py_item = items_by_req[req_python1["id"]]
        assert py_item["item_kind"] == "no_gap"
        assert py_item["target_skill_id"] == ids["programming.python"]
        assert py_item["required_theory_level"] == 3
        assert py_item["required_practice_level"] == 3
        assert py_item["level_evaluation"]["theory"]["known_level"] == 3
        assert py_item["level_evaluation"]["theory"]["level_source"] == "rule_based"
        assert py_item["level_evaluation"]["practice"]["known_level"] == 3
        assert py_item["evidence_summary"]["supporting_count"] == 1
        assert py_item["evidence_summary"]["sufficient"] is True
        assert py_item["evidence_summary"]["total_evidence_count"] == 1
        assert set(py_item["detail"]) >= {
            "reason_code",
            "profile_skill_id",
            "thresholds",
            "rule_applicability",
            "level_evaluation",
            "mapping_resolution_status",
            "rule_trace",
            "date_context_ref",
        }
        assert py_item["detail"]["reason_code"] == "no_gap_sufficient"
        assert py_item["detail"]["thresholds"] == {"theory": 3, "practice": 3}
        assert py_item["detail"]["rule_applicability"] == "hard"
        py2 = items_by_req[req_python2["id"]]
        assert py2["item_kind"] == "no_gap"
        assert py2["requirement_type"] == "preferred"
        assert py2["required_theory_level"] == 1 and py2["required_practice_level"] == 1
        assert py2["detail"]["rule_applicability"] == "soft"
        pg = items_by_req[req_pg["id"]]
        assert pg["item_kind"] == "skill_gap"
        assert pg["required_theory_level"] == 3 and pg["required_practice_level"] == 4
        assert pg["detail"]["reason_code"] == "skill_gap_below_threshold"
        assert pg["level_evaluation"]["practice"]["status"] == "below"
        fastapi = items_by_req[req_fastapi["id"]]
        assert fastapi["item_kind"] == "evidence_gap"
        assert fastapi["profile_skill_id"] is not None
        assert fastapi["evidence_summary"]["sufficient"] is False
        assert fastapi["detail"]["reason_code"] == "evidence_gap_no_supporting_evidence"
        redis = items_by_req[req_redis["id"]]
        assert redis["item_kind"] == "info_unknown"
        assert redis["target_skill_id"] == ids["backend.redis"]
        assert redis["profile_skill_id"] is None
        assert redis["level_evaluation"]["theory"]["status"] == "unknown"
        assert redis["level_evaluation"]["theory"]["known_level"] is None
        assert redis["detail"]["reason_code"] == "info_unknown_no_declaration"
        assert redis["evidence_summary"]["total_evidence_count"] == 0
        unmapped = items_by_req[req_unmapped["id"]]
        assert unmapped["item_kind"] == "requirement_unresolved"
        assert unmapped["target_skill_id"] is None
        assert unmapped["profile_skill_id"] is None
        assert unmapped["required_theory_level"] is None
        assert unmapped["required_practice_level"] is None
        assert unmapped["mapping_resolution_status"] == "unmapped"
        assert unmapped["level_evaluation"] == {}
        assert unmapped["evidence_summary"] == {}
        assert unmapped["detail"]["reason_code"] == "requirement_unresolved"
        assert unmapped["detail"]["thresholds"] is None
        assert unmapped["detail"]["mapping_resolution_status"] == "unmapped"
        assert unmapped["detail"]["rule_trace"] == ["m3-rules-1.0/ITEM-CLASS/UNRESOLVED"]
        # recommendations mapping and filters
        rec_by_item = {r["item_id"]: r for r in payload["recommendations"]}
        assert (
            pg["id"] in rec_by_item
            and rec_by_item[pg["id"]]["recommendation_kind"] == "develop_skill_and_evidence"
        )
        assert rec_by_item[fastapi["id"]]["recommendation_kind"] == "provide_supporting_evidence"
        assert rec_by_item[redis["id"]]["recommendation_kind"] == "declare_or_assess_skill"
        assert rec_by_item[unmapped["id"]]["recommendation_kind"] == "complete_skill_mapping"
        assert rec_by_item[unmapped["id"]]["priority"] == "high"
        assert rec_by_item[pg["id"]]["priority"] == "high"
        assert rec_by_item[redis["id"]]["priority"] == "medium"
        recs_resp = client.get(
            f"/api/v1/gap-analyses/{gap_id}/recommendations?recommendation_kind=provide_supporting_evidence"
        )
        assert recs_resp.status_code == 200
        assert [r["item_id"] for r in recs_resp.json()["items"]] == [fastapi["id"]]
        recs_resp = client.get(f"/api/v1/gap-analyses/{gap_id}/recommendations?priority=high")
        assert len(recs_resp.json()["items"]) == 3
        items_resp = client.get(f"/api/v1/gap-analyses/{gap_id}/items?item_kind=skill_gap")
        assert items_resp.status_code == 200
        assert set(items_resp.json()) == {"items", "limit", "offset"}
        assert [i["id"] for i in items_resp.json()["items"]] == [pg["id"]]
        assert "rejected_candidates" not in items_resp.json()["items"][0]
        items_history = client.get(
            f"/api/v1/gap-analyses/{gap_id}/items?include_rejected_history=true"
        ).json()["items"]
        assert len(items_history) == 6
        for item in items_history:
            assert "rejected_candidates" in item
            assert item["rejected_candidates"] == []
        req_items = client.get(
            f"/api/v1/gap-analyses/{gap_id}/items?requirement_id={req_pg['id']}"
        ).json()["items"]
        assert [i["id"] for i in req_items] == [pg["id"]]
        # pagination on detail
        page = client.get(f"/api/v1/gap-analyses/{gap_id}?limit=2&offset=2").json()
        assert len(page["items"]) == 2
        page_ids = {i["id"] for i in page["items"]}
        assert [r["item_id"] for r in page["recommendations"]] == [
            p for p in (i["id"] for i in payload["items"][2:4]) if p in rec_by_item
        ]
        assert all(r["item_id"] in page_ids for r in page["recommendations"])
        # list endpoint
        listing = client.get(
            f"/api/v1/gap-analyses?career_profile_revision_id={revision_id}"
            f"&jd_analysis_id={analysis_id}&status=draft"
        )
        assert listing.status_code == 200
        assert set(listing.json()) == {"items", "limit", "offset"}
        assert listing.json()["items"] == [created]
        assert "input_snapshot_json" not in listing.json()["items"][0]
        # validations
        assert client.get("/api/v1/gap-analyses?limit=201").status_code == 422
        assert client.get("/api/v1/gap-analyses?offset=-1").status_code == 422
        assert client.get("/api/v1/gap-analyses?status=bad").status_code == 422
        assert client.get(f"/api/v1/gap-analyses/{gap_id}/items?item_kind=bad").status_code == 422
        assert (
            client.get(f"/api/v1/gap-analyses/{gap_id}/recommendations?priority=bad").status_code
            == 422
        )
        assert client.get("/api/v1/gap-analyses/not-a-uuid").status_code == 422
        # wrong owner
        with _client(engine) as other:
            assert other.get(f"/api/v1/gap-analyses/{gap_id}").status_code == 404
            assert (
                other.get(f"/api/v1/gap-analyses/{gap_id}/snapshot").json()["code"]
                == "gap_analysis_not_found"
            )
            assert other.get(f"/api/v1/gap-analyses/{gap_id}/items").status_code == 404
            assert other.get(f"/api/v1/gap-analyses/{gap_id}/recommendations").status_code == 404
            assert _confirm_gap(other, gap_id).status_code == 404
            assert other.get("/api/v1/gap-analyses").json()["items"] == []


def test_m3_confirm_state_machine_versioning_and_owner_scope(engine: Engine) -> None:
    with _client(engine) as client:
        _, revision_id = _create_confirmed_profile(client, engine)
        analysis_id, _ = _create_active_mapping(client, engine)
        v1 = _generate_gap(client, revision_id, analysis_id).json()
        ckey = _key()
        first = _confirm_gap(client, v1["id"], ckey)
        assert first.status_code == 200, first.text
        confirmed = first.json()
        assert confirmed["status"] == "confirmed" and confirmed["confirmed_at"] is not None
        replay = _confirm_gap(client, v1["id"], ckey)
        assert replay.status_code == 200 and replay.json() == confirmed
        again = _confirm_gap(client, v1["id"])
        assert again.status_code == 409 and again.json()["code"] == "invalid_state_transition"
        # new version keeps confirmed v1 until v2 confirms
        v2 = _generate_gap(client, revision_id, analysis_id).json()
        assert v2["version"] == 2 and v2["status"] == "draft"
        v1_after = client.get(f"/api/v1/gap-analyses/{v1['id']}").json()
        assert v1_after["analysis"]["status"] == "confirmed"
        # confirm v2 -> v1 superseded
        second = _confirm_gap(client, v2["id"])
        assert second.status_code == 200, second.text
        v1_after = client.get(f"/api/v1/gap-analyses/{v1['id']}").json()
        assert v1_after["analysis"]["status"] == "superseded"
        assert v1_after["analysis"]["confirmed_at"] is not None
        versions = client.get(f"/api/v1/gap-analyses/{v1['id']}").json()
        assert versions["analysis"]["status"] == "superseded"
        listing = client.get(f"/api/v1/gap-analyses?jd_analysis_id={analysis_id}").json()
        assert [i["version"] for i in listing["items"]] == [2, 1]
        assert [i["status"] for i in listing["items"]] == ["confirmed", "superseded"]

        # draft profile preview generates draft, confirm refuses
        profile2 = client.post(
            "/api/v1/career-profiles",
            json={"title": "Preview Profile"},
            headers={"Idempotency-Key": _key()},
        ).json()
        rev_draft = client.post(
            f"/api/v1/career-profiles/{profile2['id']}/revisions",
            json=_revision_body(engine),
            headers={"Idempotency-Key": _key()},
        ).json()
        preview = _generate_gap(client, rev_draft["id"], analysis_id)
        assert preview.status_code == 201, preview.text
        assert preview.json()["status"] == "draft"
        refused = _confirm_gap(client, preview.json()["id"])
        assert refused.status_code == 409
        assert refused.json()["code"] == "analysis_input_not_confirmed"

        # key / body validation
        bad = client.post(
            "/api/v1/gap-analyses",
            json={
                "career_profile_revision_id": revision_id,
                "jd_analysis_id": analysis_id,
            },
        )
        assert bad.status_code == 422 and bad.json()["code"] == "validation_error"
        blank = client.post(
            "/api/v1/gap-analyses",
            json={
                "career_profile_revision_id": revision_id,
                "jd_analysis_id": analysis_id,
            },
            headers={"Idempotency-Key": "   "},
        )
        assert blank.status_code == 422 and blank.json()["code"] == "validation_error"
        long_key = client.post(
            "/api/v1/gap-analyses",
            json={
                "career_profile_revision_id": revision_id,
                "jd_analysis_id": analysis_id,
            },
            headers={"Idempotency-Key": "k" * 129},
        )
        assert long_key.status_code == 422 and long_key.json()["code"] == "idempotency_key_invalid"
        extra_field = client.post(
            "/api/v1/gap-analyses",
            json={
                "career_profile_revision_id": revision_id,
                "jd_analysis_id": analysis_id,
                "extra": 1,
            },
            headers={"Idempotency-Key": _key()},
        )
        assert extra_field.status_code == 422 and extra_field.json()["code"] == "validation_error"
        bad_confirm_body = _confirm_gap(client, v2["id"], body={"extra": 1})
        assert bad_confirm_body.status_code == 422
        bad_confirm_missing = client.post(f"/api/v1/gap-analyses/{v2['id']}/confirm", json={})
        assert bad_confirm_missing.status_code == 422
        # idempotency conflict on generate same key different body
        gkey = _key()
        g1 = _generate_gap(client, revision_id, analysis_id, gkey)
        assert g1.status_code == 201
        conflict = client.post(
            "/api/v1/gap-analyses",
            json={
                "career_profile_revision_id": rev_draft["id"],
                "jd_analysis_id": analysis_id,
            },
            headers={"Idempotency-Key": gkey},
        )
        assert conflict.status_code == 409 and conflict.json()["code"] == "idempotency_conflict"
        # unknown refs
        unknown = str(uuid.uuid4())
        unknown_rev = _generate_gap(client, unknown, analysis_id)
        assert (
            unknown_rev.status_code == 404
            and unknown_rev.json()["code"] == "profile_revision_not_found"
        )
        unknown_an = _generate_gap(client, revision_id, unknown)
        assert unknown_an.status_code == 404 and unknown_an.json()["code"] == "analysis_not_found"
        # cross owner generate 404
        with _client(engine) as other:
            cross = _generate_gap(other, revision_id, analysis_id)
            assert cross.status_code == 404 and cross.json()["code"] == "profile_revision_not_found"


def test_m3_generate_gates_and_confirm_staleness(engine: Engine) -> None:
    with _client(engine) as client:
        # archived profile
        profile_id, revision_id = _create_confirmed_profile(client, engine)
        analysis_id, _ = _create_active_mapping(client, engine)
        archived = client.patch(
            f"/api/v1/career-profiles/{profile_id}",
            json={
                "status": "archived",
                "expected_updated_at": client.get(f"/api/v1/career-profiles/{profile_id}").json()[
                    "updated_at"
                ],
            },
            headers={"Idempotency-Key": _key()},
        )
        assert archived.status_code == 200, archived.text
        blocked = _generate_gap(client, revision_id, analysis_id)
        assert blocked.status_code == 409 and blocked.json()["code"] == "profile_archived"

        # superseded revision
        _, rev2 = _create_confirmed_profile(client, engine)
        profile3 = client.get(
            f"/api/v1/career-profiles/{client.get(f'/api/v1/career-profile-revisions/{rev2}').json()['profile_id']}"
        ).json()
        rev3 = client.post(
            f"/api/v1/career-profiles/{profile3['id']}/revisions",
            json=_revision_body(engine),
            headers={"Idempotency-Key": _key()},
        ).json()
        assert (
            client.post(
                f"/api/v1/career-profile-revisions/{rev3['id']}/confirm",
                json={},
                headers={"Idempotency-Key": _key()},
            ).status_code
            == 200
        )
        old_rev = _generate_gap(client, rev2, analysis_id)
        assert (
            old_rev.status_code == 409 and old_rev.json()["code"] == "profile_revision_superseded"
        )

        # jd analysis superseded / draft without active mapping
        superseded_an = _create_analysis(engine, _mapping_specs(), status="superseded")
        resp = _generate_gap(client, rev3["id"], superseded_an)
        assert resp.status_code == 409 and resp.json()["code"] == "analysis_superseded"
        draft_an = _create_analysis(engine, _mapping_specs(), status="draft")
        resp = _generate_gap(client, rev3["id"], draft_an)
        assert resp.status_code == 409 and resp.json()["code"] == "mapping_not_ready"

        # catalog stale gate + recovery by deprecating the extra skill
        with _draft_scope(client, engine) as scope:
            gap_id = scope["gap"]["id"]
            extra = client.post(
                "/api/v1/skills",
                json={
                    "skill_key": "test.gap_catalog_" + uuid.uuid4().hex[:8],
                    "name": "临时技能 " + uuid.uuid4().hex[:6],
                    "category": "other",
                    "aliases": [],
                },
                headers={"Idempotency-Key": _key()},
            ).json()
            stale = _confirm_gap(client, gap_id)
            assert stale.status_code == 409 and stale.json()["code"] == "mapping_catalog_stale"
            assert set(stale.json()["details"]) == {
                "expected_catalog_snapshot_hash",
                "current_catalog_snapshot_hash",
            }
            assert (
                stale.json()["details"]["expected_catalog_snapshot_hash"]
                != stale.json()["details"]["current_catalog_snapshot_hash"]
            )
            fresh = client.get(f"/api/v1/gap-analyses/{gap_id}?include_freshness=true").json()
            assert fresh["freshness"]["changed_inputs"] == ["catalog_snapshot"]
            gen_stale = _generate_gap(client, scope["revision_id"], scope["analysis_id"])
            assert (
                gen_stale.status_code == 409 and gen_stale.json()["code"] == "mapping_catalog_stale"
            )
            dep = client.post(
                f"/api/v1/skills/{extra['id']}/deprecate",
                json={},
                headers={"Idempotency-Key": _key()},
            )
            assert dep.status_code == 200, dep.text
            recovered = _confirm_gap(client, gap_id)
            assert recovered.status_code == 200, recovered.text

        # mapping replaced
        with _draft_scope(client, engine) as scope:
            gap_id = scope["gap"]["id"]
            regenerated = client.post(
                f"/api/v1/jd-analyses/{scope['analysis_id']}/skill-mappings",
                json={},
                headers={"Idempotency-Key": _key()},
            )
            assert regenerated.status_code == 201
            new_set = regenerated.json()
            assert new_set["version"] == 2
            confirm_set = client.post(
                f"/api/v1/skill-mapping-sets/{new_set['id']}/confirm",
                json={},
                headers={"Idempotency-Key": _key()},
            )
            assert confirm_set.status_code == 200, confirm_set.text
            stale = _confirm_gap(client, gap_id)
            assert stale.status_code == 409 and stale.json()["code"] == "analysis_input_stale"
            assert stale.json()["details"]["changed_inputs"] == ["mapping_version"]
            fresh = client.get(f"/api/v1/gap-analyses/{gap_id}?include_freshness=true").json()
            assert fresh["freshness"]["matches_current_inputs"] is False
            assert "mapping_version" in fresh["freshness"]["changed_inputs"]
            # new draft uses new active mapping set
            new_gap = _generate_gap(client, scope["revision_id"], scope["analysis_id"])
            assert new_gap.status_code == 201, new_gap.text
            assert new_gap.json()["mapping_set_id"] == new_set["id"]
            assert new_gap.json()["version"] == 2
            assert _confirm_gap(client, new_gap.json()["id"]).status_code == 200

        # jd analysis superseded after draft generated
        with _draft_scope(client, engine) as scope:
            gap_id = scope["gap"]["id"]
            with Session(engine) as session:
                with session.begin():
                    session.execute(
                        text("UPDATE jd_analyses SET status = 'superseded' WHERE id = :id"),
                        {"id": uuid.UUID(scope["analysis_id"])},
                    )
            stale = _confirm_gap(client, gap_id)
            assert stale.status_code == 409 and stale.json()["code"] == "analysis_input_stale"
            assert stale.json()["details"]["changed_inputs"] == ["jd_analysis_status"]
            fresh = client.get(f"/api/v1/gap-analyses/{gap_id}?include_freshness=true").json()
            assert "jd_analysis_status" in fresh["freshness"]["changed_inputs"]

        # jd analysis content digest changes
        with _draft_scope(client, engine) as scope:
            gap_id = scope["gap"]["id"]
            with Session(engine) as session:
                with session.begin():
                    session.execute(
                        text(
                            "UPDATE requirements SET name = :name WHERE analysis_id = :id "
                            "AND capability_key = 'programming.python'"
                        ),
                        {"name": "修改后的要求", "id": uuid.UUID(scope["analysis_id"])},
                    )
            stale = _confirm_gap(client, gap_id)
            assert stale.status_code == 409 and stale.json()["code"] == "analysis_input_stale"
            assert stale.json()["details"]["changed_inputs"] == ["jd_analysis_content_digest"]
            fresh = client.get(f"/api/v1/gap-analyses/{gap_id}?include_freshness=true").json()
            assert fresh["freshness"]["changed_inputs"] == ["jd_analysis_content_digest"]


def test_m3_confirm_integrity_tampering(engine: Engine) -> None:
    with _client(engine) as client:
        # fingerprint tamper
        with _draft_scope(client, engine) as scope:
            gap_id = scope["gap"]["id"]
            _update_gap(engine, gap_id, input_fingerprint="0" * 64)
            resp = _confirm_gap(client, gap_id)
            assert resp.status_code == 422 and resp.json()["code"] == "analysis_integrity_error"
            assert "details" not in resp.json() or "snapshot" not in str(
                resp.json().get("details", {})
            )
        # summary tamper
        with _draft_scope(client, engine) as scope:
            gap_id = scope["gap"]["id"]
            detail = client.get(f"/api/v1/gap-analyses/{gap_id}").json()
            summary = detail["summary"]
            summary["item_total"] = 99
            _update_gap(engine, gap_id, summary_json=summary)
            resp = _confirm_gap(client, gap_id)
            assert resp.status_code == 422 and resp.json()["code"] == "analysis_integrity_error"
        # item tamper (change kind incompatible with detail)
        with _draft_scope(client, engine) as scope:
            gap_id = scope["gap"]["id"]
            detail = client.get(f"/api/v1/gap-analyses/{gap_id}").json()
            item_id = next(i["id"] for i in detail["items"] if i["item_kind"] == "no_gap")
            with Session(engine) as session:
                with session.begin():
                    session.execute(
                        text(
                            "UPDATE gap_analysis_items SET item_kind = 'skill_gap' WHERE id = :id"
                        ),
                        {"id": uuid.UUID(item_id)},
                    )
            resp = _confirm_gap(client, gap_id)
            assert resp.status_code == 422 and resp.json()["code"] == "analysis_integrity_error"
        # recommendation tamper
        with _draft_scope(client, engine) as scope:
            gap_id = scope["gap"]["id"]
            detail = client.get(f"/api/v1/gap-analyses/{gap_id}").json()
            rec_id = detail["recommendations"][0]["id"]
            with Session(engine) as session:
                with session.begin():
                    session.execute(
                        text("UPDATE gap_recommendations SET priority = 'low' WHERE id = :id"),
                        {"id": uuid.UUID(rec_id)},
                    )
            resp = _confirm_gap(client, gap_id)
            assert resp.status_code == 422 and resp.json()["code"] == "analysis_integrity_error"
        # snapshot extra key -> integrity error
        with _draft_scope(client, engine) as scope:
            gap_id = scope["gap"]["id"]
            snapshot = client.get(f"/api/v1/gap-analyses/{gap_id}/snapshot").json()[
                "input_snapshot_json"
            ]
            snapshot["extra"] = True
            _update_gap(engine, gap_id, input_snapshot_json=snapshot)
            resp = _confirm_gap(client, gap_id)
            assert resp.status_code == 422 and resp.json()["code"] == "analysis_integrity_error"
        # snapshot rule_version / gap_consumer_version changes -> stale
        # (checked before schema integrity)
        with _draft_scope(client, engine) as scope:
            gap_id = scope["gap"]["id"]
            snapshot = client.get(f"/api/v1/gap-analyses/{gap_id}/snapshot").json()[
                "input_snapshot_json"
            ]
            snapshot["rule_version"] = "m3-rules-0.9"
            _update_gap(engine, gap_id, input_snapshot_json=snapshot)
            resp = _confirm_gap(client, gap_id)
            assert resp.status_code == 409 and resp.json()["code"] == "analysis_input_stale"
            assert resp.json()["details"]["changed_inputs"] == ["rule_version"]
        with _draft_scope(client, engine) as scope:
            gap_id = scope["gap"]["id"]
            snapshot = client.get(f"/api/v1/gap-analyses/{gap_id}/snapshot").json()[
                "input_snapshot_json"
            ]
            snapshot["gap_consumer_version"] = "m3-input.v0"
            _update_gap(engine, gap_id, input_snapshot_json=snapshot)
            resp = _confirm_gap(client, gap_id)
            assert resp.status_code == 409 and resp.json()["code"] == "analysis_input_stale"
            assert resp.json()["details"]["changed_inputs"] == ["gap_consumer_version"]
        # missing item -> integrity error
        with _draft_scope(client, engine) as scope:
            gap_id = scope["gap"]["id"]
            detail = client.get(f"/api/v1/gap-analyses/{gap_id}").json()
            item_id = detail["items"][0]["id"]
            with Session(engine) as session:
                with session.begin():
                    session.execute(
                        text("DELETE FROM gap_recommendations WHERE item_id = :id"),
                        {"id": uuid.UUID(item_id)},
                    )
                    session.execute(
                        text("DELETE FROM gap_analysis_items WHERE id = :id"),
                        {"id": uuid.UUID(item_id)},
                    )
            resp = _confirm_gap(client, gap_id)
            assert resp.status_code == 422 and resp.json()["code"] == "analysis_integrity_error"


def _create_p2_rows(engine: Engine) -> tuple[str, str]:
    with Session(engine) as session:
        project = Project(name="Synthetic P2 project " + uuid.uuid4().hex[:6])
        session.add(project)
        session.flush()
        evidence = EngineeringEvidence(
            project_id=project.id,
            source_type="user_uploaded",
            evidence_type="implementation",
            title="Synthetic engineering evidence",
            description="synthetic",
            source_reference="synthetic://evidence",
            locator_json={},
            content_hash=None,
            verification_status="unverified",
            verification_json=None,
            created_by=None,
        )
        contribution = ProjectContribution(
            project_id=project.id,
            version_number=1,
            responsibility_area="backend",
            claimed_tasks=["api"],
            claimed_design_decisions=[],
            claimed_implementation=["impl"],
            claimed_testing=[],
            claimed_reviews=[],
            ai_assistance_level="none",
            self_assessed_proficiency=None,
            notes=None,
            related_evidence_ids=[],
        )
        session.add_all([evidence, contribution])
        session.commit()
        return str(evidence.id), str(contribution.id)


def test_m3_p2_two_axes_unknown_and_staleness(engine: Engine) -> None:
    with _client(engine) as client:
        ids = _skill_ids(engine)
        evidence_id, contribution_id = _create_p2_rows(engine)
        body = _revision_body(engine)
        body["profile_skills"] = [
            {
                "skill_id": ids["backend.redis"],
                "self_assessed_theory_level": 3,
                "self_assessed_practice_level": 3,
                "evidence": [
                    {
                        "evidence_kind": "engineering_evidence",
                        "support_role": "primary",
                        "engineering_evidence_id": evidence_id,
                    }
                ],
            },
            {
                "skill_id": ids["backend.fastapi"],
                "self_assessed_theory_level": 3,
                "self_assessed_practice_level": 3,
                "evidence": [
                    {
                        "evidence_kind": "project_contribution",
                        "support_role": "primary",
                        "project_contribution_id": contribution_id,
                    }
                ],
            },
        ]
        _, revision_id = _create_confirmed_profile(client, engine, body=body)
        analysis_id, _ = _create_active_mapping(client, engine)
        first = _generate_gap(client, revision_id, analysis_id)
        assert first.status_code == 201, first.text
        snapshot = client.get(f"/api/v1/gap-analyses/{first.json()['id']}/snapshot").json()[
            "input_snapshot_json"
        ]
        states = snapshot["p2_reference_states"]
        assert len(states) == 2
        eng_state = next(s for s in states if s["evidence_kind"] == "engineering_evidence")
        assert eng_state["p2_source_type"] == "user_uploaded"
        assert eng_state["referenced_fact_verification"] == "unverified"
        assert eng_state["referenced_fact_validity"] == "unverified"
        assert eng_state["fact_valid_for_support"] is True
        assert eng_state["user_attribution_qualified"] is True
        assert eng_state["attribution_basis"] == "user_uploaded"
        assert eng_state["counts_as_capability_support"] is True
        assert eng_state["support_limit_reason"] is None
        contrib_state = next(s for s in states if s["evidence_kind"] == "project_contribution")
        assert contrib_state["p2_source_type"] == "user_declared"
        assert contrib_state["referenced_fact_verification"] == "not_applicable"
        assert contrib_state["referenced_fact_validity"] == "not_applicable"
        assert contrib_state["fact_valid_for_support"] is True
        assert contrib_state["user_attribution_qualified"] is True
        assert contrib_state["attribution_basis"] == "project_contribution_declaration"
        assert contrib_state["counts_as_capability_support"] is True
        detail = client.get(f"/api/v1/gap-analyses/{first.json()['id']}").json()
        for item in detail["items"]:
            if item["target_skill_id"] == ids["backend.redis"]:
                assert item["item_kind"] == "no_gap"
                assert item["evidence_summary"]["supporting_count"] == 1
            if item["target_skill_id"] == ids["backend.fastapi"]:
                assert item["item_kind"] == "no_gap"
        # P2 fact becomes rejected -> confirm stale and freshness changed
        with Session(engine) as session:
            with session.begin():
                session.execute(
                    text(
                        "UPDATE engineering_evidence SET verification_status = 'rejected' "
                        "WHERE id = :id"
                    ),
                    {"id": uuid.UUID(evidence_id)},
                )
        stale = _confirm_gap(client, first.json()["id"])
        assert stale.status_code == 409 and stale.json()["code"] == "analysis_input_stale"
        assert stale.json()["details"]["changed_inputs"] == ["p2_reference_states"]
        fresh = client.get(
            f"/api/v1/gap-analyses/{first.json()['id']}?include_freshness=true"
        ).json()
        assert fresh["freshness"]["changed_inputs"] == ["p2_reference_states"]
        # regenerate draft with rejected engineering fact: attribution true, fact false
        second = _generate_gap(client, revision_id, analysis_id)
        assert second.status_code == 201, second.text
        assert second.json()["version"] == 2
        snapshot2 = client.get(f"/api/v1/gap-analyses/{second.json()['id']}/snapshot").json()[
            "input_snapshot_json"
        ]
        eng_state2 = next(
            s
            for s in snapshot2["p2_reference_states"]
            if s["evidence_kind"] == "engineering_evidence"
        )
        assert eng_state2["referenced_fact_validity"] == "rejected"
        assert eng_state2["fact_valid_for_support"] is False
        assert eng_state2["user_attribution_qualified"] is True
        assert eng_state2["attribution_basis"] == "user_uploaded"
        assert eng_state2["counts_as_capability_support"] is False
        assert eng_state2["support_limit_reason"] == "evidence_rejected"
        detail2 = client.get(f"/api/v1/gap-analyses/{second.json()['id']}").json()
        redis_item = next(
            i for i in detail2["items"] if i["target_skill_id"] == ids["backend.redis"]
        )
        assert redis_item["item_kind"] == "evidence_gap"
        assert redis_item["evidence_summary"]["supporting_count"] == 0
        assert redis_item["evidence_summary"]["sufficient"] is False
        redis_ev = redis_item["evidence_summary"]["evidence_items"][0]
        assert redis_ev["fact_valid_for_support"] is False
        assert redis_ev["user_attribution_qualified"] is True
        assert redis_ev["support_limit_reason"] == "evidence_rejected"
        fastapi_item = next(
            i for i in detail2["items"] if i["target_skill_id"] == ids["backend.fastapi"]
        )
        assert fastapi_item["item_kind"] == "no_gap"
        assert _confirm_gap(client, second.json()["id"]).status_code == 200


def test_m3_concurrent_same_and_different_keys(engine: Engine) -> None:
    with _client(engine) as client:
        _, revision_id = _create_confirmed_profile(client, engine)
        analysis_id, _ = _create_active_mapping(client, engine)
        key = _key()
        results: list[tuple[int, Any]] = []
        lock = threading.Lock()

        def worker(k: str) -> None:
            with _client(engine, owner=client.app.state.settings.p3_owner_id) as c:
                r = _generate_gap(c, revision_id, analysis_id, k)
                with lock:
                    results.append((r.status_code, r.json()))

        threads = [threading.Thread(target=worker, args=(key,)) for _ in range(3)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        assert all(code == 201 for code, _ in results), results
        assert len({body["id"] for _, body in results}) == 1
        gap_id = results[0][1]["id"]
        # concurrent confirm with same key
        ckey = _key()
        confirm_results: list[tuple[int, Any]] = []

        def confirm_worker(k: str) -> None:
            with _client(engine, owner=client.app.state.settings.p3_owner_id) as c:
                r = _confirm_gap(c, gap_id, k)
                with lock:
                    confirm_results.append((r.status_code, r.json()))

        threads = [threading.Thread(target=confirm_worker, args=(ckey,)) for _ in range(3)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        assert all(code == 200 for code, _ in confirm_results), confirm_results
        assert len({body["confirmed_at"] for _, body in confirm_results}) == 1

    # different key confirm competing on same draft -> one 200, others 409
    with _client(engine) as client:
        _, revision_id = _create_confirmed_profile(client, engine)
        analysis_id, _ = _create_active_mapping(client, engine)
        gap = _generate_gap(client, revision_id, analysis_id).json()
        owner = client.app.state.settings.p3_owner_id
        compete: list[int] = []

        def compete_worker() -> None:
            with _client(engine, owner=owner) as c:
                r = _confirm_gap(c, gap["id"])
                with lock:
                    compete.append(r.status_code)

        threads = [threading.Thread(target=compete_worker) for _ in range(3)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        assert sorted(compete) == [200, 409, 409]


def test_m3_rejected_history_ambiguous_and_multiple_effective(engine: Engine) -> None:
    with _client(engine) as client:
        ids = _skill_ids(engine)
        suffix = uuid.uuid4().hex[:6]
        specs = [
            {
                "capability_key": "r4_partial_" + suffix,
                "name": "R4 部分选择 " + suffix,
                "technologies": ["Python", "Docker"],
                "importance": "high",
            },
            {
                "capability_key": "r3_reject_" + suffix,
                "name": "python",  # normalized alias -> mapped medium needs_review
                "importance": "high",
            },
            {
                "capability_key": "r4_reject_" + suffix,
                "name": "R4 整行驳回 " + suffix,
                "technologies": ["Redis"],
                "importance": "high",
            },
            {
                "capability_key": "programming.python",
                "name": "精确键要求 " + suffix,
                "importance": "high",
            },
            {
                "capability_key": "unmapped_" + suffix,
                "name": "无映射要求 " + suffix,
                "importance": "high",
            },
            {
                "capability_key": "r4_multi_" + suffix,
                "name": "R4 多选 " + suffix,
                "technologies": ["Python", "Docker"],
                "importance": "high",
            },
        ]
        analysis_id = _create_analysis(engine, specs)
        generated = client.post(
            f"/api/v1/jd-analyses/{analysis_id}/skill-mappings",
            json={},
            headers={"Idempotency-Key": _key()},
        )
        assert generated.status_code == 201, generated.text
        set_id = generated.json()["id"]
        rows = client.get(f"/api/v1/skill-mapping-sets/{set_id}").json()["rows"]
        by_req_name = {}
        for row in rows:
            by_req_name.setdefault(row["requirement_name"], []).append(row)
        r4_partial = by_req_name["R4 部分选择 " + suffix][0]
        assert r4_partial["mapping_status"] == "ambiguous"
        r3_reject = by_req_name["python"][0]
        assert r3_reject["mapping_status"] == "mapped"
        assert r3_reject["review_status"] == "needs_review"
        r4_reject = by_req_name["R4 整行驳回 " + suffix][0]
        assert r4_reject["mapping_status"] == "ambiguous"
        r4_multi = by_req_name["R4 多选 " + suffix][0]
        assert r4_multi["mapping_status"] == "ambiguous"
        # review actions
        resp = client.post(
            f"/api/v1/skill-mapping-sets/{set_id}/rows/{r4_partial['id']}/review",
            json={
                "action": "select",
                "skill_ids": [ids["programming.python"]],
                "note": "partial note",
            },
            headers={"Idempotency-Key": _key()},
        )
        assert resp.status_code == 200, resp.text
        resp = client.post(
            f"/api/v1/skill-mapping-sets/{set_id}/rows/{r3_reject['id']}/review",
            json={"action": "reject", "note": "rejected mapped note"},
            headers={"Idempotency-Key": _key()},
        )
        assert resp.status_code == 200, resp.text
        resp = client.post(
            f"/api/v1/skill-mapping-sets/{set_id}/rows/{r4_reject['id']}/review",
            json={"action": "reject", "note": "rejected ambiguous note"},
            headers={"Idempotency-Key": _key()},
        )
        assert resp.status_code == 200, resp.text
        resp = client.post(
            f"/api/v1/skill-mapping-sets/{set_id}/rows/{r4_multi['id']}/review",
            json={
                "action": "select",
                "skill_ids": [ids["programming.python"], ids["infrastructure.docker"]],
            },
            headers={"Idempotency-Key": _key()},
        )
        assert resp.status_code == 200, resp.text
        confirm_set = client.post(
            f"/api/v1/skill-mapping-sets/{set_id}/confirm",
            json={},
            headers={"Idempotency-Key": _key()},
        )
        assert confirm_set.status_code == 200, confirm_set.text
        # profile with Python only
        body = _revision_body(engine)
        body["profile_skills"] = [
            {
                "skill_id": ids["programming.python"],
                "self_assessed_theory_level": 3,
                "self_assessed_practice_level": 3,
                "evidence": [
                    {
                        "evidence_kind": "self_declaration",
                        "support_role": "primary",
                        "note": "I use Python",
                    }
                ],
            }
        ]
        body["education_records"] = []
        body["work_experience_records"] = []
        body["career_goals"] = []
        _, revision_id = _create_confirmed_profile(client, engine, body=body)
        resp = _generate_gap(client, revision_id, analysis_id)
        assert resp.status_code == 201, resp.text
        created = resp.json()
        summary = created["summary"]
        assert summary["requirement_count"] == 6
        assert summary["matched_requirement_count"] == 3
        assert summary["unresolved_requirement_count"] == 3
        assert summary["rejected_only_count"] == 1
        assert summary["ambiguous_count"] == 1
        assert summary["unmapped_count"] == 1
        assert summary["item_counts"] == {
            "no_gap": 3,
            "skill_gap": 0,
            "evidence_gap": 0,
            "info_unknown": 1,
            "requirement_unresolved": 3,
        }
        assert summary["item_total"] == 7
        assert summary["recommendation_total"] == 4
        assert summary["recommendation_counts"] == {
            "develop_skill_and_evidence": 0,
            "provide_supporting_evidence": 0,
            "declare_or_assess_skill": 1,
            "complete_skill_mapping": 3,
        }
        assert summary["requirements_with_gap_item_count"] == 1
        detail = client.get(f"/api/v1/gap-analyses/{created['id']}").json()
        items = detail["items"]
        snapshot = client.get(f"/api/v1/gap-analyses/{created['id']}/snapshot").json()[
            "input_snapshot_json"
        ]
        reqs_by_name = {r["name"]: r for r in snapshot["jd"]["requirements"]}
        req_partial = reqs_by_name["R4 部分选择 " + suffix]
        req_r3 = reqs_by_name["python"]
        req_r4_reject = reqs_by_name["R4 整行驳回 " + suffix]
        req_exact = reqs_by_name["精确键要求 " + suffix]
        req_unmapped = reqs_by_name["无映射要求 " + suffix]
        req_multi = reqs_by_name["R4 多选 " + suffix]
        # snapshot resolutions
        resolutions = {
            res["requirement_id"]: res for res in snapshot["mapping"]["requirements_resolution"]
        }
        assert resolutions[req_partial["id"]]["resolution_status"] == "matched"
        assert [m["skill_id"] for m in resolutions[req_partial["id"]]["effective_mappings"]] == [
            ids["programming.python"]
        ]
        assert resolutions[req_r3["id"]]["resolution_status"] == "rejected_only"
        assert resolutions[req_r3["id"]]["effective_mappings"] == []
        assert resolutions[req_r4_reject["id"]]["resolution_status"] == "ambiguous"
        assert resolutions[req_multi["id"]]["resolution_status"] == "matched"
        assert [m["skill_key"] for m in resolutions[req_multi["id"]]["effective_mappings"]] == [
            "infrastructure.docker",
            "programming.python",
        ]
        # rejected_candidates exact fields, order and content
        rejected = snapshot["mapping"]["rejected_candidates"]
        assert len(rejected) == 3
        for entry in rejected:
            assert set(entry) == {
                "requirement_id",
                "resolution_status",
                "mapping_status",
                "skill_id",
                "skill_key",
                "name",
                "match_method",
                "confidence",
                "review_status",
                "taxonomy_version",
                "mapping_rule_version",
                "candidates_json",
                "match_basis_json",
                "reviewed_at",
                "review_note",
            }
            assert entry["review_status"] == "rejected"
            assert entry["reviewed_at"].endswith("+00:00")
        assert [e["requirement_id"] for e in rejected] == [
            req_partial["id"],
            req_r3["id"],
            req_r4_reject["id"],
        ]
        partial_history = rejected[0]
        assert partial_history["mapping_status"] == "ambiguous"
        assert partial_history["skill_id"] is None and partial_history["skill_key"] is None
        assert partial_history["resolution_status"] == "matched"
        assert partial_history["review_note"] == "partial note"
        assert [c["skill_key"] for c in partial_history["candidates_json"]] == [
            "infrastructure.docker"
        ]
        mapped_history = rejected[1]
        assert mapped_history["mapping_status"] == "mapped"
        assert mapped_history["skill_id"] == ids["programming.python"]
        assert mapped_history["skill_key"] == "programming.python"
        assert mapped_history["resolution_status"] == "rejected_only"
        assert mapped_history["review_note"] == "rejected mapped note"
        ambiguous_history = rejected[2]
        assert ambiguous_history["mapping_status"] == "ambiguous"
        assert ambiguous_history["skill_id"] is None
        assert ambiguous_history["resolution_status"] == "ambiguous"
        assert [c["skill_key"] for c in ambiguous_history["candidates_json"]] == ["backend.redis"]
        # items per requirement
        items_by_req: dict[str, list[dict[str, Any]]] = {}
        for item in items:
            items_by_req.setdefault(item["requirement_id"], []).append(item)
        partial_items = items_by_req[req_partial["id"]]
        assert len(partial_items) == 1 and partial_items[0]["item_kind"] == "no_gap"
        assert partial_items[0]["target_skill_id"] == ids["programming.python"]
        exact_items = items_by_req[req_exact["id"]]
        assert len(exact_items) == 1 and exact_items[0]["item_kind"] == "no_gap"
        multi_items = items_by_req[req_multi["id"]]
        assert {i["target_skill_id"] for i in multi_items} == {
            ids["programming.python"],
            ids["infrastructure.docker"],
        }
        multi_kinds = {i["target_skill_id"]: i["item_kind"] for i in multi_items}
        assert multi_kinds[ids["programming.python"]] == "no_gap"
        assert multi_kinds[ids["infrastructure.docker"]] == "info_unknown"
        for req, status in (
            (req_r3, "rejected_only"),
            (req_r4_reject, "ambiguous"),
            (req_unmapped, "unmapped"),
        ):
            req_items = items_by_req[req["id"]]
            assert len(req_items) == 1
            assert req_items[0]["item_kind"] == "requirement_unresolved"
            assert req_items[0]["mapping_resolution_status"] == status
            assert req_items[0]["target_skill_id"] is None
            assert req_items[0]["detail"]["mapping_resolution_status"] == status
        # include_rejected_history attaches complete history per requirement
        with_history = client.get(
            f"/api/v1/gap-analyses/{created['id']}/items?include_rejected_history=true&limit=200"
        ).json()["items"]
        by_req_hist: dict[str, list[dict[str, Any]]] = {}
        for item in with_history:
            by_req_hist.setdefault(item["requirement_id"], []).append(item)
        assert by_req_hist[req_partial["id"]][0]["rejected_candidates"] == [partial_history]
        assert by_req_hist[req_r3["id"]][0]["rejected_candidates"] == [mapped_history]
        assert by_req_hist[req_r4_reject["id"]][0]["rejected_candidates"] == [ambiguous_history]
        assert by_req_hist[req_unmapped["id"]][0]["rejected_candidates"] == []
        assert by_req_hist[req_multi["id"]][0]["rejected_candidates"] == []
        # no include flag omits field
        plain = client.get(f"/api/v1/gap-analyses/{created['id']}/items").json()["items"]
        assert all("rejected_candidates" not in item for item in plain)
        # confirm succeeds
        assert _confirm_gap(client, created["id"]).status_code == 200
