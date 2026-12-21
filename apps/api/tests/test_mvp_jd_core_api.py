"""MVP-JD-CORE integration tests: Jobs / JD revisions / manual JD analyses + vertical flow.

Runs against the guarded workbench_test database only (synthetic data).
Covers the new JD HTTP slice (ADR-MVP-001) and the end-to-end
Profile -> JD -> Mapping -> Gap flow through real HTTP endpoints.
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


def _headers(key: str | None = None) -> dict[str, str]:
    return {"Idempotency-Key": key or _key()}


@contextmanager
def _client(engine: Engine, owner: str | None = None) -> Iterator[TestClient]:
    settings = Settings(_env_file=None, p3_owner_id=owner or f"owner-{uuid.uuid4()}")
    with TestClient(create_app(settings=settings, engine=engine)) as client:
        yield client


def _insert_skill(
    engine: Engine, *, skill_key: str, name: str, aliases: list[str], category: str
) -> str:
    skill_id = str(uuid.uuid4())
    now = datetime.now(UTC)
    unique_key = f"{skill_key}.{skill_id[:8]}"[:150]
    with Session(engine) as session:
        session.add(
            SkillCatalog(
                id=uuid.UUID(skill_id),
                skill_key=unique_key,
                name=name,
                description=f"Synthetic {name}",
                category=category,
                aliases_json=list(aliases),
                taxonomy_version="1.0",
                origin="seed",
                status="active",
                created_at=now,
                updated_at=now,
            )
        )
        session.commit()
    return skill_id


def _synthetic_jd(token: str) -> str:
    """Synthetic JD with per-run unique tokens so accumulated test-catalog rows
    from earlier runs can never compete for the same alias/name."""
    return (
        f"【合成测试岗位 {token}】后端开发实习生\n"
        "岗位要求：\n"
        f"1. 熟练掌握 {token}Py 开发，能够编写清晰可维护的代码；\n"
        f"2. 具备 {token}PG 数据库实践，理解关系建模与查询优化；\n"
        f"3. 熟悉 {token}Fast 框架，能够开发 REST 接口；\n"
        f"4. 掌握 {token}Redis 缓存的使用；\n"
        f"5. 了解特殊内部流程「ZXQ-{token}-内部规则-演示」者优先。\n"
        "以上内容仅用于合成测试，不来自任何真实招聘信息。"
    )


def _synthetic_requirements(token: str) -> list[dict[str, Any]]:
    return [
        {
            "name": f"{token}Py",
            "category": "programming",
            "description": "熟练使用 Python 开发",
            "technologies": [f"{token}Py"],
            "requirement_type": "required",
            "importance": "critical",
            "evidence": [{"source_quote": f"熟练掌握 {token}Py 开发"}],
        },
        {
            "name": f"{token}PG 数据库实践",
            "category": "backend",
            "description": "具备 PostgreSQL 数据库实践",
            "technologies": [f"{token}PG"],
            "requirement_type": "required",
            "importance": "high",
            "evidence": [{"source_quote": f"具备 {token}PG 数据库实践"}],
        },
        {
            "name": f"{token}Fast 框架",
            "category": "backend",
            "description": "熟悉 FastAPI 框架",
            "technologies": [f"{token}Fast"],
            "requirement_type": "required",
            "importance": "high",
            "evidence": [{"source_quote": f"熟悉 {token}Fast 框架"}],
        },
        {
            "name": f"{token}Redis 缓存",
            "category": "backend",
            "description": "掌握 Redis 缓存",
            "technologies": [f"{token}Redis"],
            "requirement_type": "required",
            "importance": "medium",
            "evidence": [{"source_quote": f"掌握 {token}Redis 缓存"}],
        },
        {
            "name": f"ZXQ-{token}-内部规则-演示",
            "category": "other",
            "description": "合成未知要求，目录中无对应技能",
            "technologies": [],
            "requirement_type": "required",
            "importance": "high",
            "evidence": [{"source_quote": f"「ZXQ-{token}-内部规则-演示」"}],
        },
    ]


SYNTHETIC_JD = _synthetic_jd("val01")


def test_jd_core_vertical_flow(engine: Engine) -> None:
    token = uuid.uuid4().hex[:6]
    raw_jd = _synthetic_jd(token)
    python_id = _insert_skill(
        engine,
        skill_key=f"programming.python.{token}",
        name=f"{token}Py 编程",
        aliases=[f"{token}Py"],
        category="programming",
    )
    pg_id = _insert_skill(
        engine,
        skill_key=f"backend.postgresql.{token}",
        name=f"{token}PG 数据库",
        aliases=[f"{token}PG"],
        category="backend",
    )
    fastapi_id = _insert_skill(
        engine,
        skill_key=f"backend.fastapi.{token}",
        name=f"{token}Fast 框架",
        aliases=[f"{token}Fast"],
        category="backend",
    )
    redis_id = _insert_skill(
        engine,
        skill_key=f"backend.redis.{token}",
        name=f"{token}Redis 缓存",
        aliases=[f"{token}Redis"],
        category="backend",
    )

    with _client(engine) as client:
        # --- job create: without raw_jd, then with raw_jd in one transaction ---
        job_only = client.post(
            "/api/v1/jobs",
            json={"title": "仅岗位元数据", "company": "合成公司A"},
            headers=_headers(),
        )
        assert job_only.status_code == 201, job_only.text
        assert job_only.json()["latest_revision"] is None
        assert job_only.json()["company"] == "合成公司A"

        created = client.post(
            "/api/v1/jobs",
            json={
                "title": "后端开发实习生（合成）",
                "company": "合成测试公司",
                "source_url": "https://example.invalid/jobs/synthetic-001",
                "raw_jd": raw_jd,
            },
            headers=_headers(),
        )
        assert created.status_code == 201, created.text
        job = created.json()
        job_id = job["id"]
        assert job["status"] == "active"
        assert job["latest_revision"]["version"] == 1
        revision_id = job["latest_revision"]["id"]

        detail = client.get(f"/api/v1/jobs/{job_id}")
        assert detail.status_code == 200
        assert "raw_jd" not in detail.text
        assert detail.json()["latest_revision"]["id"] == revision_id

        listing = client.get("/api/v1/jobs?limit=200")
        assert listing.status_code == 200
        assert any(item["id"] == job_id for item in listing.json()["items"])
        assert "raw_jd" not in listing.text

        rev_detail = client.get(f"/api/v1/job-revisions/{revision_id}")
        assert rev_detail.status_code == 200
        assert rev_detail.json()["raw_jd"] == raw_jd

        # --- revisions: dual-dedup reuse + new immutable version ---
        same = client.post(
            f"/api/v1/jobs/{job_id}/revisions",
            json={"raw_jd": raw_jd},
            headers=_headers(),
        )
        assert same.status_code == 201, same.text
        assert same.json()["id"] == revision_id
        assert same.json()["reused"] is True

        revised_text = raw_jd + "\n补充：能够阅读英文技术文档。"
        changed = client.post(
            f"/api/v1/jobs/{job_id}/revisions",
            json={"raw_jd": revised_text},
            headers=_headers(),
        )
        assert changed.status_code == 201, changed.text
        assert changed.json()["version"] == 2
        assert changed.json()["reused"] is False
        # v1 body is unchanged (immutable history)
        assert client.get(f"/api/v1/job-revisions/{revision_id}").json()["raw_jd"] == raw_jd
        revs = client.get(f"/api/v1/jobs/{job_id}/revisions")
        assert [item["version"] for item in revs.json()["items"]] == [1, 2]
        assert "raw_jd" not in revs.text

        # --- manual analysis: draft, list, detail ---
        requirements = _synthetic_requirements(token)
        analysis_resp = client.post(
            f"/api/v1/job-revisions/{revision_id}/analyses",
            json={"requirements": requirements},
            headers=_headers(),
        )
        assert analysis_resp.status_code == 201, analysis_resp.text
        analysis = analysis_resp.json()
        analysis_id = analysis["id"]
        assert analysis["status"] == "draft"
        assert analysis["origin"] == "manual"
        assert analysis["version"] == 1
        assert analysis["requirement_count"] == 5
        assert analysis["provenance"]["entry_mode"] == "manual"
        assert [req["sort_order"] for req in analysis["requirements"]] == [0, 1, 2, 3, 4]
        keys = [req["capability_key"] for req in analysis["requirements"]]
        assert keys == [
            f"{token}py",
            f"{token}pg_数据库实践",
            f"{token}fast_框架",
            f"{token}redis_缓存",
            f"zxq_{token}_内部规则_演示",
        ]
        for req in analysis["requirements"]:
            assert req["evidence"], req
            quote = req["evidence"][0]["source_quote"]
            start = req["evidence"][0]["start_offset"]
            end = req["evidence"][0]["end_offset"]
            assert raw_jd[start:end] == quote
            assert req["evidence"][0]["segment_id"] == "manual"

        listed = client.get(f"/api/v1/job-revisions/{revision_id}/analyses")
        assert listed.status_code == 200
        assert [(i["id"], i["status"], i["requirement_count"]) for i in listed.json()["items"]] == [
            (analysis_id, "draft", 5)
        ]
        fetched = client.get(f"/api/v1/jd-analyses/{analysis_id}")
        assert fetched.status_code == 200
        assert fetched.json()["summary"] == {"entry_mode": "manual", "requirement_count": 5}

        # mapping cannot start from a draft analysis
        blocked_mapping = client.post(
            f"/api/v1/jd-analyses/{analysis_id}/skill-mappings", json={}, headers=_headers()
        )
        assert blocked_mapping.status_code == 409, blocked_mapping.text

        # --- confirm analysis ---
        confirm_key = _key()
        confirmed = client.post(
            f"/api/v1/jd-analyses/{analysis_id}/confirm", json={}, headers=_headers(confirm_key)
        )
        assert confirmed.status_code == 200, confirmed.text
        assert confirmed.json()["status"] == "confirmed"
        assert confirmed.json()["confirmed_at"] is not None
        replay = client.post(
            f"/api/v1/jd-analyses/{analysis_id}/confirm", json={}, headers=_headers(confirm_key)
        )
        assert replay.status_code == 200
        assert replay.json() == confirmed.json()
        # confirming an already confirmed analysis with a new key is not a legal edge
        again = client.post(
            f"/api/v1/jd-analyses/{analysis_id}/confirm", json={}, headers=_headers()
        )
        assert again.status_code == 409
        assert again.json()["code"] == "invalid_state_transition"

        # --- mapping: generate, incomplete-confirm block, manual select, confirm ---
        mapping_resp = client.post(
            f"/api/v1/jd-analyses/{analysis_id}/skill-mappings", json={}, headers=_headers()
        )
        assert mapping_resp.status_code == 201, mapping_resp.text
        set_id = mapping_resp.json()["id"]
        set_detail = client.get(f"/api/v1/skill-mapping-sets/{set_id}").json()
        rows = set_detail["rows"]
        assert len(rows) == 5
        by_req = {row["requirement_name"]: row for row in rows}
        assert by_req[f"{token}Py"]["skill_id"] == python_id
        assert by_req[f"{token}Py"]["mapping_status"] == "mapped"
        assert by_req[f"{token}Py"]["match_method"] == "exact_alias"
        assert by_req[f"{token}Fast 框架"]["skill_id"] == fastapi_id
        assert by_req[f"{token}Redis 缓存"]["skill_id"] == redis_id
        pg_row = by_req[f"{token}PG 数据库实践"]
        assert pg_row["mapping_status"] == "ambiguous"
        assert pg_row["review_status"] == "needs_review"
        assert [c["skill_id"] for c in pg_row["candidates"]] == [pg_id]
        unknown_row = by_req[f"ZXQ-{token}-内部规则-演示"]
        assert unknown_row["mapping_status"] == "unmapped"
        assert unknown_row["review_status"] == "not_required"

        incomplete = client.post(
            f"/api/v1/skill-mapping-sets/{set_id}/confirm", json={}, headers=_headers()
        )
        assert incomplete.status_code == 422
        assert incomplete.json()["code"] == "mapping_review_incomplete"

        selected = client.post(
            f"/api/v1/skill-mapping-sets/{set_id}/rows/{pg_row['id']}/review",
            json={
                "action": "select",
                "skill_ids": [pg_id],
                "note": "人工确认对应 PostgreSQL 数据库",
            },
            headers=_headers(),
        )
        assert selected.status_code == 200, selected.text
        affected = selected.json()["rows"]
        assert len(affected) == 1
        assert affected[0]["mapping_status"] == "mapped"
        assert affected[0]["match_method"] == "manual_selection"
        assert affected[0]["review_status"] == "approved"
        assert selected.json()["summary"]["row_counts"]["needs_review_rows"] == 0

        active_mapping = client.post(
            f"/api/v1/skill-mapping-sets/{set_id}/confirm", json={}, headers=_headers()
        )
        assert active_mapping.status_code == 200, active_mapping.text
        assert active_mapping.json()["status"] == "active"

        # --- profile: Python(4/4 + self declaration), PostgreSQL(3/2), FastAPI(4/4 no evidence) ---
        profile = client.post(
            "/api/v1/career-profiles", json={"title": "合成画像"}, headers=_headers()
        )
        assert profile.status_code == 201, profile.text
        profile_id = profile.json()["id"]
        revision_payload = {
            "headline": "后端方向合成画像",
            "summary": "仅用于 MVP 闭环验收的合成数据",
            "education_records": [],
            "work_experience_records": [],
            "career_goals": [],
            "profile_skills": [
                {
                    "skill_id": python_id,
                    "self_assessed_theory_level": 4,
                    "self_assessed_practice_level": 4,
                    "declaration_note": "合成自述：熟练使用 Python",
                    "evidence": [
                        {
                            "evidence_kind": "self_declaration",
                            "support_role": "primary",
                            "note": "合成自述：在课程项目中持续使用 Python 完成数据处理脚本",
                        }
                    ],
                },
                {
                    "skill_id": pg_id,
                    "self_assessed_theory_level": 3,
                    "self_assessed_practice_level": 2,
                    "declaration_note": "合成自述：理论了解但实践不足",
                    "evidence": [],
                },
                {
                    "skill_id": fastapi_id,
                    "self_assessed_theory_level": 4,
                    "self_assessed_practice_level": 4,
                    "declaration_note": "合成自述：无支持证据",
                    "evidence": [],
                },
            ],
        }
        rev_resp = client.post(
            f"/api/v1/career-profiles/{profile_id}/revisions",
            json=revision_payload,
            headers=_headers(),
        )
        assert rev_resp.status_code == 201, rev_resp.text
        profile_revision_id = rev_resp.json()["id"]
        confirmed_profile = client.post(
            f"/api/v1/career-profile-revisions/{profile_revision_id}/confirm",
            json={},
            headers=_headers(),
        )
        assert confirmed_profile.status_code == 200, confirmed_profile.text
        assert confirmed_profile.json()["status"] == "confirmed"

        # --- gap analysis ---
        gap_resp = client.post(
            "/api/v1/gap-analyses",
            json={
                "career_profile_revision_id": profile_revision_id,
                "jd_analysis_id": analysis_id,
            },
            headers=_headers(),
        )
        assert gap_resp.status_code == 201, gap_resp.text
        gap = gap_resp.json()
        gap_id = gap["id"]
        summary = gap["summary"]
        assert summary["item_counts"] == {
            "no_gap": 1,
            "skill_gap": 1,
            "evidence_gap": 1,
            "info_unknown": 1,
            "requirement_unresolved": 1,
        }
        assert summary["recommendation_total"] == 4
        assert summary["unresolved_requirement_count"] == 1
        assert gap["mapping_set_id"] == set_id

        gap_detail = client.get(f"/api/v1/gap-analyses/{gap_id}?include_freshness=true")
        assert gap_detail.status_code == 200
        envelope = gap_detail.json()
        assert envelope["freshness"]["matches_current_inputs"] is True
        items = {item["item_kind"]: item for item in envelope["items"]}
        assert items["no_gap"]["target_skill_id"] == python_id
        assert items["skill_gap"]["target_skill_id"] == pg_id
        assert items["evidence_gap"]["target_skill_id"] == fastapi_id
        assert items["info_unknown"]["target_skill_id"] == redis_id
        assert items["requirement_unresolved"]["mapping_resolution_status"] == "unmapped"
        rec_kinds = sorted(rec["recommendation_kind"] for rec in envelope["recommendations"])
        assert rec_kinds == [
            "complete_skill_mapping",
            "declare_or_assess_skill",
            "develop_skill_and_evidence",
            "provide_supporting_evidence",
        ]
        snapshot = client.get(f"/api/v1/gap-analyses/{gap_id}/snapshot").json()
        assert snapshot["input_snapshot_json"]["mapping"]["mapping_set_id"] == set_id

        confirmed_gap = client.post(
            f"/api/v1/gap-analyses/{gap_id}/confirm", json={}, headers=_headers()
        )
        assert confirmed_gap.status_code == 200, confirmed_gap.text
        assert confirmed_gap.json()["status"] == "confirmed"

        # --- analysis lifecycle: drafts supersede old drafts; confirming supersedes confirmed ---
        draft2 = client.post(
            f"/api/v1/job-revisions/{revision_id}/analyses",
            json={"requirements": [_synthetic_requirements(token)[0]]},
            headers=_headers(),
        )
        assert draft2.status_code == 201, draft2.text
        assert draft2.json()["version"] == 2
        assert client.get(f"/api/v1/jd-analyses/{analysis_id}").json()["status"] == "confirmed"
        draft3 = client.post(
            f"/api/v1/job-revisions/{revision_id}/analyses",
            json={"requirements": [_synthetic_requirements(token)[0]]},
            headers=_headers(),
        )
        assert draft3.status_code == 201, draft3.text
        assert draft3.json()["version"] == 3
        assert (
            client.get(f"/api/v1/jd-analyses/{draft2.json()['id']}").json()["status"]
            == "superseded"
        )

        confirm3 = client.post(
            f"/api/v1/jd-analyses/{draft3.json()['id']}/confirm", json={}, headers=_headers()
        )
        assert confirm3.status_code == 200, confirm3.text
        assert client.get(f"/api/v1/jd-analyses/{analysis_id}").json()["status"] == "superseded"
        # gap freshness now detects that its JD analysis is no longer confirmed
        stale_detail = client.get(f"/api/v1/gap-analyses/{gap_id}?include_freshness=true").json()
        assert stale_detail["freshness"]["matches_current_inputs"] is False
        assert "jd_analysis_status" in stale_detail["freshness"]["changed_inputs"]
        # confirming a superseded analysis is rejected
        superseded_confirm = client.post(
            f"/api/v1/jd-analyses/{analysis_id}/confirm", json={}, headers=_headers()
        )
        assert superseded_confirm.status_code == 409
        assert superseded_confirm.json()["code"] == "invalid_state_transition"


def test_jd_core_validation_idempotency_and_errors(engine: Engine) -> None:
    with _client(engine) as client:
        # missing / invalid Idempotency-Key
        missing = client.post("/api/v1/jobs", json={"title": "无幂等键"})
        assert missing.status_code == 422
        assert missing.json()["code"] == "validation_error"
        too_long = client.post(
            "/api/v1/jobs", json={"title": "过长幂等键"}, headers=_headers("k" * 129)
        )
        assert too_long.status_code == 422
        assert too_long.json()["code"] == "idempotency_key_invalid"

        # replay + conflict on the same key
        key = _key()
        body = {"title": "幂等测试岗位（合成）", "raw_jd": SYNTHETIC_JD}
        first = client.post("/api/v1/jobs", json=body, headers=_headers(key))
        assert first.status_code == 201, first.text
        replay = client.post("/api/v1/jobs", json=body, headers=_headers(key))
        assert replay.status_code == 201
        assert replay.json() == first.json()
        conflict = client.post("/api/v1/jobs", json={"title": "另一个标题"}, headers=_headers(key))
        assert conflict.status_code == 409
        assert conflict.json()["code"] == "idempotency_conflict"

        revision_id = first.json()["latest_revision"]["id"]

        # input validation
        assert (
            client.post("/api/v1/jobs", json={"title": "   "}, headers=_headers()).status_code
            == 422
        )
        assert (
            client.post(
                "/api/v1/jobs", json={"title": "空白 JD", "raw_jd": "  \n "}, headers=_headers()
            ).status_code
            == 422
        )
        assert (
            client.post(
                "/api/v1/jobs",
                json={"title": "超长 JD", "raw_jd": "字" * 30001},
                headers=_headers(),
            ).status_code
            == 422
        )
        assert (
            client.post(
                "/api/v1/jobs", json={"title": "未知字段", "status": "archived"}, headers=_headers()
            ).status_code
            == 422
        )

        # 404s
        missing_uuid = str(uuid.uuid4())
        assert client.get(f"/api/v1/jobs/{missing_uuid}").json()["code"] == "job_not_found"
        assert (
            client.get(f"/api/v1/job-revisions/{missing_uuid}").json()["code"]
            == "job_revision_not_found"
        )
        assert (
            client.get(f"/api/v1/jd-analyses/{missing_uuid}").json()["code"] == "analysis_not_found"
        )
        assert (
            client.post(
                f"/api/v1/jobs/{missing_uuid}/revisions",
                json={"raw_jd": SYNTHETIC_JD},
                headers=_headers(),
            ).status_code
            == 404
        )

        # BR-05 + evidence violations, with rollback (nothing persisted)
        def create_analysis(requirements: list[dict[str, Any]]) -> Any:
            return client.post(
                f"/api/v1/job-revisions/{revision_id}/analyses",
                json={"requirements": requirements},
                headers=_headers(),
            )

        no_evidence = create_analysis(
            [{"name": "Python", "requirement_type": "required", "importance": "high"}]
        )
        assert no_evidence.status_code == 422
        assert no_evidence.json()["code"] == "validation_error"
        assert "required_needs_valid_evidence" in no_evidence.json()["details"]["violations"]

        inferred_required = create_analysis(
            [
                {
                    "name": "Python",
                    "requirement_type": "required",
                    "requirement_type_source": "inferred",
                    "importance": "high",
                    "evidence": [{"source_quote": "熟练掌握 val01Py 开发"}],
                }
            ]
        )
        assert inferred_required.status_code == 422
        assert (
            "required_needs_explicit_type_source"
            in inferred_required.json()["details"]["violations"]
        )

        inferred_source = create_analysis(
            [
                {
                    "name": "Python",
                    "requirement_type": "unspecified",
                    "importance": "unknown",
                    "source_type": "inferred",
                }
            ]
        )
        assert inferred_source.status_code == 422
        assert (
            "inferred_missing_reasoning_summary" in inferred_source.json()["details"]["violations"]
        )

        bad_quote = create_analysis(
            [
                {
                    "name": "Rust",
                    "requirement_type": "required",
                    "importance": "high",
                    "evidence": [{"source_quote": "必须精通 Rust 语言"}],
                }
            ]
        )
        assert bad_quote.status_code == 422
        assert bad_quote.json()["details"]["violations"] == ["invalid_evidence"]

        wrong_offsets = create_analysis(
            [
                {
                    "name": "Python",
                    "requirement_type": "required",
                    "importance": "high",
                    "evidence": [
                        {
                            "source_quote": "熟练掌握 val01Py 开发",
                            "start_offset": 0,
                            "end_offset": 3,
                        }
                    ],
                }
            ]
        )
        assert wrong_offsets.status_code == 422
        assert "invalid_evidence" in wrong_offsets.json()["details"]["violations"]

        half_offsets = create_analysis(
            [
                {
                    "name": "Python",
                    "requirement_type": "unspecified",
                    "evidence": [{"source_quote": "val01Py", "start_offset": 0}],
                }
            ]
        )
        assert half_offsets.status_code == 422

        duplicate_key = create_analysis(
            [
                {"name": "Python", "capability_key": "same.key", "requirement_type": "unspecified"},
                {
                    "name": "PostgreSQL",
                    "capability_key": "same.key",
                    "requirement_type": "unspecified",
                },
            ]
        )
        assert duplicate_key.status_code == 422
        assert "duplicate_capability_key" in duplicate_key.json()["details"]["violations"]

        empty_requirements = create_analysis([])
        assert empty_requirements.status_code == 422

        # failed attempts persisted nothing
        listed = client.get(f"/api/v1/job-revisions/{revision_id}/analyses").json()
        assert listed["items"] == []

        # unspecified/unknown without evidence is legal and uses explicit offsets when given
        start = SYNTHETIC_JD.find("val01Py")
        ok = create_analysis(
            [
                {
                    "name": "Python",
                    "requirement_type": "unspecified",
                    "importance": "unknown",
                    "evidence": [
                        {
                            "source_quote": "val01Py",
                            "start_offset": start,
                            "end_offset": start + len("val01Py"),
                        }
                    ],
                },
                {
                    "name": "临时要求（合成）",
                    "requirement_type": "unspecified",
                    "importance": "unknown",
                },
            ]
        )
        assert ok.status_code == 201, ok.text
        assert ok.json()["requirements"][0]["evidence"][0]["start_offset"] == start
        assert ok.json()["requirements"][0]["requirement_type_source"] == "explicit"
        assert ok.json()["requirements"][0]["importance"] == "unknown"

        # concurrent same-key job creation -> one job, identical replay responses
        concurrency_key = _key()
        results: list[tuple[int, str]] = []
        lock = threading.Lock()

        def worker() -> None:
            resp = client.post(
                "/api/v1/jobs",
                json={"title": "并发幂等岗位（合成）"},
                headers=_headers(concurrency_key),
            )
            with lock:
                results.append((resp.status_code, resp.json().get("id", "")))

        threads = [threading.Thread(target=worker) for _ in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        assert [code for code, _ in results] == [201, 201, 201, 201], results
        assert len({job for _, job in results}) == 1, results
        jobs = client.get("/api/v1/jobs?limit=200").json()["items"]
        assert sum(1 for item in jobs if item["id"] == results[0][1]) == 1


def test_mvp_idempotency_whitelist_extension() -> None:
    from app.repositories import idempotency as idem_repo
    from app.repositories.idempotency import normalize_operation

    rid = uuid.uuid4()
    for op in idem_repo.MVP_SCOPED_OPERATIONS:
        assert normalize_operation(op, rid) == f"{op}:{rid}"
    assert idem_repo.MVP_SCOPED_OPERATIONS.isdisjoint(idem_repo.SCOPED_OPERATIONS)
    assert idem_repo.MVP_SCOPED_OPERATIONS.isdisjoint(idem_repo.P2_SCOPED_OPERATIONS)
    assert idem_repo.MVP_SCOPED_OPERATIONS.isdisjoint(idem_repo.P3_SCOPED_OPERATIONS)
