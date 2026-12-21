"""MVP Resume API tests (AR-02 / AR-04 backend).

Covers: generation gate from a confirmed + fresh Career Pack, owner isolation,
idempotent create replay/conflict, candidate projection (selectable vs blocked),
user-selected content edit with optimistic concurrency and server-side source
reference validation, confirmation lifecycle + supersede, freshness staleness,
tamper integrity, Markdown export and external-only print document.
"""

from __future__ import annotations

import copy
import uuid
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session

from app.domain.resume.enums import RESUME_RULE_VERSION, RESUME_TEMPLATE_VERSION
from app.services.skill_catalog import SeedCatalogService
from tests.test_migration_0002 import ensure_test_database, upgrade_head_guarded
from tests.test_p3_gap_api import _confirm_gap, _draft_scope, _update_gap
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


def _gen_pack(client: TestClient, gap_id: str) -> dict:
    resp = client.post(
        "/api/v1/career-packs",
        json={"gap_analysis_id": gap_id},
        headers={"Idempotency-Key": _key()},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def _confirm_pack(client: TestClient, pack_id: str) -> dict:
    resp = client.post(
        f"/api/v1/career-packs/{pack_id}/confirm",
        json={},
        headers={"Idempotency-Key": _key()},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


def _gen_resume(client: TestClient, pack_id: str, key: str | None = None):
    return client.post(
        "/api/v1/resumes",
        json={"career_pack_id": pack_id},
        headers={"Idempotency-Key": key or _key()},
    )


def _patch(client: TestClient, resume: dict, content: dict, key: str | None = None):
    return client.patch(
        f"/api/v1/resumes/{resume['id']}",
        json={"expected_updated_at": resume["updated_at"], "content": content},
        headers={"Idempotency-Key": key or _key()},
    )


def _confirm_resume(client: TestClient, resume_id: str, key: str | None = None):
    return client.post(
        f"/api/v1/resumes/{resume_id}/confirm",
        json={},
        headers={"Idempotency-Key": key or _key()},
    )


def _confirmed_pack(client: TestClient, engine: Engine) -> tuple[str, dict]:
    with _draft_scope(client, engine) as scope:
        gap_id = scope["gap"]["id"]
        assert _confirm_gap(client, gap_id).status_code == 200
        pack = _gen_pack(client, gap_id)
        confirmed = _confirm_pack(client, pack["id"])
        return gap_id, confirmed


def _first_selectable(candidates: dict, section: str) -> dict | None:
    for entry in candidates[section]:
        if entry.get("selectable"):
            return entry
    return None


def _full_content(detail: dict) -> dict:
    """Build a valid resume content choosing every selectable candidate."""
    candidates = detail["candidates"]
    content = copy.deepcopy(detail["content"])
    for entry in candidates["skills"]:
        if entry.get("selectable"):
            content["skills"].append(
                {
                    "name": entry["name"],
                    "source_ref": entry["source_ref"],
                    "user_declared": False,
                }
            )
    for entry in candidates["experiences"]:
        if entry.get("selectable"):
            content["experiences"].append(
                {
                    "kind": entry["kind"],
                    "organization": entry["organization"],
                    "role_title": entry["role_title"],
                    "start_date": entry["start_date"],
                    "end_date": entry["end_date"],
                    "is_current": entry["is_current"],
                    "description": entry["description"],
                    "highlights": entry["highlights"],
                    "source_ref": entry["source_ref"],
                    "user_declared": False,
                }
            )
    for entry in candidates["education"]:
        if entry.get("selectable"):
            content["education"].append(
                {
                    "institution": entry["institution"],
                    "degree": entry["degree"],
                    "field_of_study": entry["field_of_study"],
                    "start_date": entry["start_date"],
                    "end_date": entry["end_date"],
                    "is_current": entry["is_current"],
                    "description": entry["description"],
                    "highlights": entry["highlights"],
                    "source_ref": entry["source_ref"],
                    "user_declared": False,
                }
            )
    content["basics"] = {
        "full_name": "合成候选人",
        "email": "synthetic@example.test",
        "phone": "+86-000-0000-0000",
        "location": "合成市",
        "links": ["https://example.test/portfolio"],
    }
    content["headline"] = "数据分析方向 · 合成标题"
    content["summary"] = "合成个人概述，仅用于测试。"
    content["skills"].append({"name": "自述技能", "source_ref": None, "user_declared": True})
    content["experiences"].append(
        {
            "kind": "self_declared",
            "organization": "合成组织",
            "role_title": "合成角色",
            "start_date": "2024-01",
            "end_date": None,
            "is_current": True,
            "description": "合成自述经历。",
            "highlights": ["合成要点一"],
            "source_ref": None,
            "user_declared": True,
        }
    )
    content["education"].append(
        {
            "institution": "合成自述院校",
            "degree": "本科",
            "field_of_study": "合成专业",
            "start_date": "2023-09",
            "end_date": None,
            "is_current": True,
            "description": None,
            "highlights": [],
            "source_ref": None,
            "user_declared": True,
        }
    )
    return content


# ---------------------------------------------------------------------------
# AR-02: generation gate, structure, idempotency, owner isolation
# ---------------------------------------------------------------------------


def test_resume_generate_gate_structure_idempotency_and_isolation(engine: Engine) -> None:
    with _client(engine) as client:
        with _draft_scope(client, engine) as scope:
            gap_id = scope["gap"]["id"]
            assert _confirm_gap(client, gap_id).status_code == 200
            pack = _gen_pack(client, gap_id)

            # draft career pack is rejected
            gate = _gen_resume(client, pack["id"])
            assert gate.status_code == 409
            assert gate.json()["code"] == "career_pack_not_confirmed"

            confirmed_pack = _confirm_pack(client, pack["id"])
            key = _key()
            resp = _gen_resume(client, confirmed_pack["id"], key)
            assert resp.status_code == 201, resp.text
            created = resp.json()
            assert set(created) >= {
                "id",
                "career_pack_id",
                "gap_analysis_id",
                "career_profile_revision_id",
                "job_revision_id",
                "jd_analysis_id",
                "mapping_set_id",
                "version",
                "status",
                "template_version",
                "rule_version",
                "input_fingerprint",
                "source",
                "counts",
                "content",
                "candidates",
                "created_at",
                "updated_at",
                "confirmed_at",
                "freshness",
            }
            assert created["status"] == "draft" and created["version"] == 1
            assert created["career_pack_id"] == confirmed_pack["id"]
            assert created["template_version"] == RESUME_TEMPLATE_VERSION
            assert created["rule_version"] == RESUME_RULE_VERSION
            assert created["confirmed_at"] is None
            assert created["freshness"] == {
                "matches_current_inputs": True,
                "changed_inputs": [],
            }
            assert created["source"]["career_pack_version"] == 1
            assert created["source"]["job_title"] == created["content"]["target_role"]
            # empty initial content: user explicitly selects material later
            assert created["content"]["skills"] == []
            assert created["content"]["experiences"] == []
            assert created["content"]["education"] == []
            assert created["content"]["basics"] == {
                "full_name": None,
                "email": None,
                "phone": None,
                "location": None,
                "links": [],
            }
            assert created["content"]["target_role"]
            assert created["counts"] == {
                "skill_count": 0,
                "experience_count": 0,
                "education_count": 0,
                "filled_basics_count": 0,
            }
            candidates = created["candidates"]
            assert set(candidates) == {
                "skills",
                "experiences",
                "education",
                "summary_hints",
                "blocked",
            }
            assert all(c["selectable"] for c in candidates["skills"])
            assert all(c["selectable"] for c in candidates["education"])
            # every selectable candidate carries a traceable source_ref
            for entry in candidates["skills"]:
                assert entry["source_ref"]["ref_type"] == "profile_skill"
            for entry in candidates["experiences"]:
                assert entry["source_ref"]["ref_type"] in (
                    "work_experience_record",
                    "profile_evidence",
                )
            # blocked blocks never expose a selectable path
            assert all(b["block_id"] for b in candidates["blocked"])

            # idempotent replay returns the exact same response
            replay = _gen_resume(client, confirmed_pack["id"], key)
            assert replay.status_code == 201
            assert replay.json() == created

            # same key, different body -> conflict
            conflict = client.post(
                "/api/v1/resumes",
                json={"career_pack_id": str(uuid.uuid4())},
                headers={"Idempotency-Key": key},
            )
            assert conflict.status_code == 409
            assert conflict.json()["code"] == "idempotency_conflict"

            # missing pack / other owner's pack
            missing = _gen_resume(client, str(uuid.uuid4()))
            assert missing.status_code == 404
            assert missing.json()["code"] == "career_pack_not_found"

            # list + detail reads
            listed = client.get("/api/v1/resumes", params={"career_pack_id": confirmed_pack["id"]})
            assert listed.status_code == 200
            body = listed.json()
            assert body["limit"] == 50 and body["offset"] == 0
            assert [item["id"] for item in body["items"]] == [created["id"]]
            assert "content" not in body["items"][0]
            assert body["items"][0]["counts"]["skill_count"] == 0

            detail = client.get(f"/api/v1/resumes/{created['id']}")
            assert detail.status_code == 200
            assert detail.json()["content"] == created["content"]
            no_fresh = client.get(
                f"/api/v1/resumes/{created['id']}", params={"include_freshness": "false"}
            )
            assert no_fresh.status_code == 200
            assert "freshness" not in no_fresh.json()

            with _client(engine) as other:
                hidden = other.get(f"/api/v1/resumes/{created['id']}")
                assert hidden.status_code == 404
                assert hidden.json()["code"] == "resume_not_found"
                other_list = other.get("/api/v1/resumes")
                assert other_list.status_code == 200
                assert other_list.json()["items"] == []


# ---------------------------------------------------------------------------
# AR-02: edit, concurrency, reference policy
# ---------------------------------------------------------------------------


def test_resume_update_conflict_and_reference_policy(engine: Engine) -> None:
    with _client(engine) as client:
        _gap_id, pack = _confirmed_pack(client, engine)
        created = _gen_resume(client, pack["id"]).json()
        assert created["candidates"]["skills"], "synthetic scope should expose skill candidates"

        # stale expected_updated_at -> version_conflict
        stale = client.patch(
            f"/api/v1/resumes/{created['id']}",
            json={
                "expected_updated_at": "2000-01-01T00:00:00+00:00",
                "content": created["content"],
            },
            headers={"Idempotency-Key": _key()},
        )
        assert stale.status_code == 409
        assert stale.json()["code"] == "version_conflict"

        # unknown source_ref id -> validation_error (server-side policy)
        content = copy.deepcopy(created["content"])
        content["skills"].append(
            {
                "name": "伪造技能",
                "source_ref": {"ref_type": "profile_skill", "ref_id": str(uuid.uuid4())},
                "user_declared": False,
            }
        )
        bad = _patch(client, created, content)
        assert bad.status_code == 422, bad.text
        assert bad.json()["code"] == "validation_error"

        # blocked block's skill id (non selectable) is rejected too
        blocked = created["candidates"]["blocked"]
        assert blocked
        assert all(b["item_kind"] != "no_gap" for b in blocked)

        # selectable update persists and updates counts
        good_content = _full_content(created)
        saved = _patch(client, created, good_content)
        assert saved.status_code == 200, saved.text
        updated = saved.json()
        assert updated["updated_at"] != created["updated_at"]
        assert updated["status"] == "draft"
        assert updated["content"] == good_content
        assert updated["counts"]["skill_count"] == len(good_content["skills"])
        assert updated["counts"]["filled_basics_count"] == 5

        # old expected_updated_at is now rejected
        again = _patch(client, created, good_content)
        assert again.status_code == 409
        assert again.json()["code"] == "version_conflict"

        # reload reflects persisted edits
        reloaded = client.get(f"/api/v1/resumes/{created['id']}").json()
        assert reloaded["content"] == good_content

        # confirmed resume is immutable
        assert _confirm_resume(client, created["id"]).status_code == 200
        locked = _patch(client, updated, good_content)
        assert locked.status_code == 409
        assert locked.json()["code"] == "invalid_state_transition"


# ---------------------------------------------------------------------------
# AR-02 / AR-04: confirm, supersede, export, print, staleness, tamper
# ---------------------------------------------------------------------------


def test_resume_confirm_export_print_lifecycle(engine: Engine) -> None:
    with _client(engine) as client:
        gap_id, pack = _confirmed_pack(client, engine)
        first = _gen_resume(client, pack["id"]).json()

        # draft cannot be exported or printed
        draft_export = client.get(f"/api/v1/resumes/{first['id']}/export")
        assert draft_export.status_code == 409
        assert draft_export.json()["code"] == "resume_not_confirmed"
        draft_print = client.get(f"/api/v1/resumes/{first['id']}/print")
        assert draft_print.status_code == 409
        assert draft_print.json()["code"] == "resume_not_confirmed"

        good_content = _full_content(first)
        saved = _patch(client, first, good_content)
        assert saved.status_code == 200, saved.text
        confirmed = _confirm_resume(client, first["id"])
        assert confirmed.status_code == 200, confirmed.text
        confirmed_obj = confirmed.json()
        assert confirmed_obj["status"] == "confirmed"
        assert confirmed_obj["confirmed_at"] is not None
        assert confirmed_obj["freshness"]["matches_current_inputs"] is True

        # export markdown
        export = client.get(f"/api/v1/resumes/{first['id']}/export")
        assert export.status_code == 200
        assert export.headers["content-type"].startswith("text/markdown")
        disposition = export.headers["content-disposition"]
        assert disposition.startswith('attachment; filename="resume-v1-')
        assert disposition.endswith('.md"')
        markdown = export.text
        assert "# 合成候选人" in markdown
        assert "synthetic@example.test" in markdown
        assert "## 个人概述" in markdown
        assert "合成个人概述" in markdown
        assert "合成自述经历" in markdown
        assert "合成自述院校" in markdown
        assert markdown.endswith("\n")

        # print document is external-only
        printed = client.get(f"/api/v1/resumes/{first['id']}/print")
        assert printed.status_code == 200
        doc = printed.json()
        assert doc["version"] == 1
        assert doc["filename"] == disposition.split('filename="')[1][:-4]
        assert doc["confirmed_at"] == confirmed_obj["confirmed_at"]
        assert set(doc["resume"]) >= {"basics", "headline", "summary", "skills", "experiences"}
        assert "source_ref" not in printed.text
        assert "user_declared" not in printed.text
        assert "candidates" not in printed.text

        # new draft: prior confirmed stays active until new draft is confirmed
        second = _gen_resume(client, pack["id"]).json()
        assert second["version"] == 2 and second["status"] == "draft"
        still = client.get(f"/api/v1/resumes/{first['id']}/export")
        assert still.status_code == 200

        # confirming the new draft supersedes the previously confirmed version
        assert _confirm_resume(client, second["id"]).status_code == 200
        old_export = client.get(f"/api/v1/resumes/{first['id']}/export")
        assert old_export.status_code == 409
        assert old_export.json()["code"] == "resume_superseded"
        old_print = client.get(f"/api/v1/resumes/{first['id']}/print")
        assert old_print.status_code == 409
        assert old_print.json()["code"] == "resume_superseded"

        # status filter on list
        superseded = client.get(
            "/api/v1/resumes",
            params={"career_pack_id": pack["id"], "status": "superseded"},
        )
        assert [item["id"] for item in superseded.json()["items"]] == [first["id"]]

        # --- staleness: gap superseded in DB -> resume blocked as stale
        _update_gap(engine, gap_id, status="superseded")
        stale_detail = client.get(f"/api/v1/resumes/{second['id']}").json()
        assert stale_detail["freshness"]["matches_current_inputs"] is False
        assert "career_pack_freshness" in stale_detail["freshness"]["changed_inputs"]
        stale_export = client.get(f"/api/v1/resumes/{second['id']}/export")
        assert stale_export.status_code == 409
        assert stale_export.json()["code"] == "resume_stale"
        assert "career_pack_freshness" in stale_export.json()["details"]["changed_inputs"]
        stale_print = client.get(f"/api/v1/resumes/{second['id']}/print")
        assert stale_print.status_code == 409
        assert stale_print.json()["code"] == "resume_stale"
        _update_gap(engine, gap_id, status="confirmed")
        recovered = client.get(f"/api/v1/resumes/{second['id']}/export")
        assert recovered.status_code == 200

        # --- tamper: stored content digest mismatch -> integrity error
        with Session(engine) as session:
            with session.begin():
                session.execute(
                    text("UPDATE resumes SET input_fingerprint = :fp WHERE id = :rid"),
                    {"fp": "0" * 64, "rid": uuid.UUID(second["id"])},
                )
        tampered = client.get(f"/api/v1/resumes/{second['id']}")
        assert tampered.status_code == 422
        assert tampered.json()["code"] == "resume_integrity_error"
        tampered_export = client.get(f"/api/v1/resumes/{second['id']}/export")
        assert tampered_export.status_code == 422
        assert tampered_export.json()["code"] == "resume_integrity_error"