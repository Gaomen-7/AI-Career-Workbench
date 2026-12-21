"""MVP private interview practice API tests (AR-05).

Covers: confirmed + fresh career pack gate, question key must exist in the
pack's interview_prep section, blank answers (including notes-only) rejected,
idempotent create replay/conflict, owner isolation, optimistic concurrency,
history readability when upstream turns stale/superseded, and list filters.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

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


def _pack_question(pack: dict) -> dict:
    section = next(sec for sec in pack["sections"] if sec["code"] == "interview_prep")
    assert section["blocks"], "synthetic pack should have interview prep questions"
    return section["blocks"][0]


def _confirmed_pack(client: TestClient, engine: Engine) -> tuple[str, dict]:
    with _draft_scope(client, engine) as scope:
        gap_id = scope["gap"]["id"]
        assert _confirm_gap(client, gap_id).status_code == 200
        pack = _gen_pack(client, gap_id)
        return gap_id, _confirm_pack(client, pack["id"])


def _answer(**overrides: object) -> dict:
    base = {
        "situation": "合成情境：课程数据分析项目。",
        "task": "合成任务：负责数据清洗与报表。",
        "action": "合成行动：使用 Python 与 SQL 完成清洗和指标汇总。",
        "result": "合成结果：形成可复现的分析报告。",
        "free_text": None,
        "notes": "待补充：面试前再核对一次指标口径。",
    }
    base.update(overrides)
    return base


def _create(
    client: TestClient,
    pack_id: str,
    question_key: str,
    *,
    status: str = "practiced",
    answer: dict | None = None,
    key: str | None = None,
):
    return client.post(
        "/api/v1/interview-practices",
        json={
            "career_pack_id": pack_id,
            "question_key": question_key,
            "status": status,
            "answer": answer if answer is not None else _answer(),
        },
        headers={"Idempotency-Key": key or _key()},
    )


def _update(
    client: TestClient,
    practice: dict,
    *,
    status: str = "needs_improvement",
    answer: dict | None = None,
    key: str | None = None,
):
    return client.patch(
        f"/api/v1/interview-practices/{practice['id']}",
        json={
            "expected_updated_at": practice["updated_at"],
            "status": status,
            "answer": answer if answer is not None else practice["answer"],
        },
        headers={"Idempotency-Key": key or _key()},
    )


# ---------------------------------------------------------------------------
# Create gate, validation, idempotency, owner isolation
# ---------------------------------------------------------------------------


def test_practice_create_gates_validation_idempotency_and_isolation(engine: Engine) -> None:
    with _client(engine) as client:
        with _draft_scope(client, engine) as scope:
            gap_id = scope["gap"]["id"]
            assert _confirm_gap(client, gap_id).status_code == 200
            pack = _gen_pack(client, gap_id)
            question = _pack_question(pack)
            key = question["block_id"]

            gate = _create(client, pack["id"], key)
            assert gate.status_code == 409
            assert gate.json()["code"] == "career_pack_not_confirmed"

            confirmed = _confirm_pack(client, pack["id"])
            assert confirmed["status"] == "confirmed"

            # question key must exist in the pack's interview_prep blocks
            missing = _create(client, confirmed["id"], "ip-999")
            assert missing.status_code == 422
            assert missing.json()["code"] == "validation_error"

            # notes alone are not a substantive answer
            notes_only = _create(
                client,
                confirmed["id"],
                key,
                answer=_answer(
                    situation=None,
                    task=None,
                    action=None,
                    result=None,
                    free_text="   ",
                    notes="只写了私人笔记",
                ),
            )
            assert notes_only.status_code == 422
            assert notes_only.json()["code"] == "validation_error"

            # free text alone is enough; status needs_improvement accepted
            idem_key = _key()
            created_resp = _create(
                client,
                confirmed["id"],
                key,
                status="needs_improvement",
                answer=_answer(
                    situation=None,
                    task=None,
                    action=None,
                    result=None,
                    free_text="合成自由回答：先补基础再讲项目。",
                    notes=None,
                ),
                key=idem_key,
            )
            assert created_resp.status_code == 201, created_resp.text
            created = created_resp.json()
            assert set(created) == {
                "id",
                "career_pack_id",
                "career_pack_version",
                "career_pack_status",
                "stale",
                "changed_inputs",
                "question_key",
                "question_title",
                "question_text",
                "requirement_name",
                "item_kind",
                "status",
                "answer",
                "created_at",
                "updated_at",
            }
            assert created["career_pack_id"] == confirmed["id"]
            assert created["career_pack_version"] == 1
            assert created["career_pack_status"] == "confirmed"
            assert created["stale"] is False
            assert created["changed_inputs"] == []
            assert created["question_key"] == key
            assert created["question_title"] == question["title"]
            assert created["question_text"] == question["content"]
            assert created["requirement_name"]
            assert created["item_kind"] == "no_gap"
            assert created["status"] == "needs_improvement"
            assert created["answer"]["free_text"] == "合成自由回答：先补基础再讲项目。"
            assert created["answer"]["situation"] is None

            # idempotent replay
            replay = _create(
                client,
                confirmed["id"],
                key,
                status="needs_improvement",
                answer=_answer(
                    situation=None,
                    task=None,
                    action=None,
                    result=None,
                    free_text="合成自由回答：先补基础再讲项目。",
                    notes=None,
                ),
                key=idem_key,
            )
            assert replay.status_code == 201
            assert replay.json() == created

            # same key with a different body conflicts
            conflict = _create(client, confirmed["id"], key, key=idem_key)
            assert conflict.status_code == 409
            assert conflict.json()["code"] == "idempotency_conflict"

            # one record per (pack, question)
            duplicate = _create(client, confirmed["id"], key)
            assert duplicate.status_code == 409
            assert duplicate.json()["code"] == "practice_already_exists"

            # reads
            detail = client.get(f"/api/v1/interview-practices/{created['id']}")
            assert detail.status_code == 200
            assert detail.json() == created
            listed = client.get(
                "/api/v1/interview-practices",
                params={"career_pack_id": confirmed["id"], "status": "needs_improvement"},
            )
            assert listed.status_code == 200
            assert [item["id"] for item in listed.json()["items"]] == [created["id"]]
            assert "question_text" not in listed.json()["items"][0]

            # another owner cannot read or write the record or the pack
            with _client(engine) as other:
                hidden = other.get(f"/api/v1/interview-practices/{created['id']}")
                assert hidden.status_code == 404
                assert hidden.json()["code"] == "practice_not_found"
                assert other.get("/api/v1/interview-practices").json()["items"] == []
                other_create = _create(other, confirmed["id"], key)
                assert other_create.status_code == 404
                assert other_create.json()["code"] == "career_pack_not_found"
                other_update = _update(other, created)
                assert other_update.status_code == 404
                assert other_update.json()["code"] == "practice_not_found"


# ---------------------------------------------------------------------------
# Update, concurrency, stale / superseded history
# ---------------------------------------------------------------------------


def test_practice_update_concurrency_and_history(engine: Engine) -> None:
    with _client(engine) as client:
        gap_id, pack = _confirmed_pack(client, engine)
        question = _pack_question(pack)
        created = _create(client, pack["id"], question["block_id"]).json()
        assert created["status"] == "practiced"

        # stale expected_updated_at -> version_conflict
        stale = client.patch(
            f"/api/v1/interview-practices/{created['id']}",
            json={
                "expected_updated_at": "2000-01-01T00:00:00+00:00",
                "status": "practiced",
                "answer": created["answer"],
            },
            headers={"Idempotency-Key": _key()},
        )
        assert stale.status_code == 409
        assert stale.json()["code"] == "version_conflict"

        # notes-only update is rejected
        bad = _update(
            client,
            created,
            answer=_answer(
                situation=None,
                task=None,
                action=None,
                result=None,
                free_text=None,
                notes="仅笔记",
            ),
        )
        assert bad.status_code == 422
        assert bad.json()["code"] == "validation_error"

        # real update persists and advances updated_at
        revised = _answer(
            situation="合成情境 v2",
            task="合成任务 v2",
            action="合成行动 v2",
            result=None,
            free_text=None,
            notes=None,
        )
        saved = _update(client, created, status="needs_improvement", answer=revised)
        assert saved.status_code == 200, saved.text
        updated = saved.json()
        assert updated["status"] == "needs_improvement"
        assert updated["answer"] == revised
        assert updated["updated_at"] != created["updated_at"]

        # old expected_updated_at now conflicts
        again = _update(client, created, status="practiced", answer=revised)
        assert again.status_code == 409
        assert again.json()["code"] == "version_conflict"

        # reload returns the persisted revision
        reloaded = client.get(f"/api/v1/interview-practices/{created['id']}").json()
        assert reloaded["answer"] == revised
        assert reloaded["status"] == "needs_improvement"

        # --- upstream stale: history remains readable and flagged, writes blocked
        _update_gap(engine, gap_id, status="superseded")
        stale_detail = client.get(f"/api/v1/interview-practices/{created['id']}")
        assert stale_detail.status_code == 200
        stale_body = stale_detail.json()
        assert stale_body["stale"] is True
        assert stale_body["career_pack_status"] == "confirmed"
        assert "career_pack_freshness" in stale_body["changed_inputs"]
        stale_update = _update(client, updated, status="practiced", answer=revised)
        assert stale_update.status_code == 409
        assert stale_update.json()["code"] == "career_pack_stale"
        _update_gap(engine, gap_id, status="confirmed")
        assert _update(client, updated, status="practiced", answer=revised).status_code == 200

        # --- new confirmed pack supersedes the old one; old practice stays readable
        new_pack = _gen_pack(client, gap_id)
        assert _confirm_pack(client, new_pack["id"])["status"] == "confirmed"
        superseded_detail = client.get(f"/api/v1/interview-practices/{created['id']}")
        assert superseded_detail.status_code == 200
        superseded = superseded_detail.json()
        assert superseded["stale"] is True
        assert superseded["career_pack_status"] == "superseded"
        assert "career_pack_status" in superseded["changed_inputs"]
        blocked_update = _update(client, superseded, status="practiced", answer=revised)
        assert blocked_update.status_code == 409
        assert blocked_update.json()["code"] == "career_pack_superseded"
        # the new pack's question has no carried-over practice record
        fresh_question = _pack_question(new_pack)
        new_list = client.get(
            "/api/v1/interview-practices", params={"career_pack_id": new_pack["id"]}
        )
        assert new_list.status_code == 200
        assert new_list.json()["items"] == []
        fresh_create = _create(client, new_pack["id"], fresh_question["block_id"])
        assert fresh_create.status_code == 201
        assert fresh_create.json()["career_pack_version"] == 2
        assert fresh_create.json()["stale"] is False