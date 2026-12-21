"""MVP Career Pack API tests (MVP-CP-03/04/05).

Covers: deterministic generation from a confirmed gap analysis, gate errors,
owner isolation, structured edit with optimistic concurrency, idempotent replay
and conflicts, confirm lifecycle / supersede history, freshness staleness and
recovery, tamper integrity, minimal-disclosure Markdown export.
"""

from __future__ import annotations

import re
import uuid
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session

from app.domain.career_pack.enums import (
    CAREER_PACK_RULE_VERSION,
    CAREER_PACK_TEMPLATE_VERSION,
    GENERATED_BLOCK_KINDS,
    SECTION_BLOCK_PREFIX,
    SECTION_ORDER,
    SECTION_TITLES,
)
from app.services.skill_catalog import SeedCatalogService
from tests.test_migration_0002 import ensure_test_database, upgrade_head_guarded
from tests.test_p3_gap_api import (
    _confirm_gap,
    _draft_scope,
    _revision_body,
    _update_gap,
)
from tests.test_p3_profiles_api import _client, _key

pytestmark = pytest.mark.integration

UUID_RE = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")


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


def _gen_pack(client: TestClient, gap_id: str, key: str | None = None):
    return client.post(
        "/api/v1/career-packs",
        json={"gap_analysis_id": gap_id},
        headers={"Idempotency-Key": key or _key()},
    )


def _confirmed_pack(client: TestClient, gap_id: str) -> dict:
    resp = _gen_pack(client, gap_id)
    assert resp.status_code == 201, resp.text
    pack = resp.json()["id"]
    confirmed = client.post(
        f"/api/v1/career-packs/{pack}/confirm",
        json={},
        headers={"Idempotency-Key": _key()},
    )
    assert confirmed.status_code == 200, confirmed.text
    return confirmed.json()


def _all_blocks(pack: dict) -> list[dict]:
    return [block for sec in pack["sections"] for block in sec["blocks"]]


def _edit(client: TestClient, pack: dict, edits: list[dict], key: str | None = None):
    return client.patch(
        f"/api/v1/career-packs/{pack['id']}",
        json={"expected_updated_at": pack["updated_at"], "edits": edits},
        headers={"Idempotency-Key": key or _key()},
    )


# ---------------------------------------------------------------------------
# CP-03: deterministic generation, structure and reads
# ---------------------------------------------------------------------------


def test_cp_generate_sections_deterministic_and_reads(engine: Engine) -> None:
    with _client(engine) as client:
        with _draft_scope(client, engine) as scope:
            gap_id = scope["gap"]["id"]
            block_preview = _gen_pack(client, gap_id)
            assert block_preview.status_code == 409
            assert block_preview.json()["code"] == "gap_analysis_not_confirmed"
            assert _confirm_gap(client, gap_id).status_code == 200

            key = _key()
            resp = _gen_pack(client, gap_id, key)
            assert resp.status_code == 201, resp.text
            created = resp.json()
            assert set(created) == {
                "id",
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
                "summary",
                "created_at",
                "updated_at",
                "confirmed_at",
                "sections",
                "freshness",
            }
            assert created["gap_analysis_id"] == gap_id
            assert created["status"] == "draft" and created["version"] == 1
            assert created["template_version"] == CAREER_PACK_TEMPLATE_VERSION
            assert created["rule_version"] == CAREER_PACK_RULE_VERSION
            assert created["confirmed_at"] is None
            assert created["freshness"] == {"matches_current_inputs": True, "changed_inputs": []}
            assert created["summary"]["section_count"] == 4
            assert created["summary"]["edited_block_count"] == 0

            sections = created["sections"]
            assert [sec["code"] for sec in sections] == list(SECTION_ORDER)
            assert [sec["title"] for sec in sections] == [
                SECTION_TITLES[code] for code in SECTION_ORDER
            ]
            total_items = sum(created["summary"]["item_kind_counts"].values())
            assert total_items == 6
            all_blocks: list[dict] = []
            for sec in sections:
                assert len(sec["blocks"]) == total_items
                for idx, block in enumerate(sec["blocks"], start=1):
                    prefix = SECTION_BLOCK_PREFIX[sec["code"]]
                    assert block["block_id"] == f"{prefix}-{idx:03d}"
                    assert block["section"] == sec["code"]
                    assert block["kind"] in GENERATED_BLOCK_KINDS
                    assert block["origin_kind"] == block["kind"]
                    assert block["edited"] is False and block["edited_at"] is None
                    assert block["title"].strip()
                    assert block["generated_content"].strip()
                    assert block["content"] == block["generated_content"]
                    assert block["provenance"], block["block_id"]
                    for entry in block["provenance"]:
                        assert entry["ref_type"] in {
                            "gap_analysis",
                            "gap_item",
                            "gap_recommendation",
                            "requirement",
                            "skill",
                            "profile_skill",
                            "profile_evidence",
                        }
                        assert entry["label"].strip()
                    all_blocks.append(block)
            assert created["summary"]["block_count"] == len(all_blocks)
            assert created["summary"]["edited_block_count"] == 0
            assert set(created["summary"]["block_kind_counts"]) == set(GENERATED_BLOCK_KINDS) | {
                "user_edited"
            }
            assert created["summary"]["block_kind_counts"]["user_edited"] == 0
            # Deterministic template never invents projects/achievements/metrics.
            for block in all_blocks:
                assert (
                    "项目名称待替换" not in block["content"] or block["kind"] == "generic_example"
                )

            # Same-key replay returns the stored response.
            replay = _gen_pack(client, gap_id, key)
            assert replay.status_code == 201
            assert replay.json() == created

            # Same key, different request body -> conflict.
            other_gap = str(uuid.uuid4())
            conflict = _gen_pack(client, other_gap, key)
            assert conflict.status_code == 409
            assert conflict.json()["code"] == "idempotency_conflict"
            # Missing idempotency key -> validation error.
            missing = client.post("/api/v1/career-packs", json={"gap_analysis_id": gap_id})
            assert missing.status_code == 422
            assert missing.json()["code"] == "validation_error"

            # Second generation supersedes the old draft and is deterministic.
            second = _gen_pack(client, gap_id)
            assert second.status_code == 201, second.text
            second_body = second.json()
            assert second_body["version"] == 2
            assert second_body["sections"] == sections
            assert second_body["input_fingerprint"] == created["input_fingerprint"]
            old = client.get(f"/api/v1/career-packs/{created['id']}").json()
            assert old["status"] == "superseded"
            assert old["freshness"]["matches_current_inputs"] is True

            listed = client.get(f"/api/v1/career-packs?gap_analysis_id={gap_id}")
            assert listed.status_code == 200
            items = listed.json()["items"]
            assert [row["version"] for row in items] == [2, 1]
            assert [row["status"] for row in items] == ["draft", "superseded"]
            assert all("sections" not in row for row in items)
            only_draft = client.get(
                f"/api/v1/career-packs?gap_analysis_id={gap_id}&status=draft"
            ).json()
            assert [row["id"] for row in only_draft["items"]] == [second_body["id"]]

            detail = client.get(f"/api/v1/career-packs/{second_body['id']}")
            assert detail.status_code == 200
            assert detail.json()["sections"] == sections
            no_fresh = client.get(
                f"/api/v1/career-packs/{second_body['id']}?include_freshness=false"
            ).json()
            assert "freshness" not in no_fresh

            not_found = client.get(f"/api/v1/career-packs/{uuid.uuid4()}")
            assert not_found.status_code == 404
            assert not_found.json()["code"] == "career_pack_not_found"


# ---------------------------------------------------------------------------
# CP-04: structured editing, optimistic concurrency, idempotency, confirm
# ---------------------------------------------------------------------------


def test_cp_update_edit_confirm_version_and_history(engine: Engine) -> None:
    with _client(engine) as client:
        with _draft_scope(client, engine) as scope:
            gap_id = scope["gap"]["id"]
            assert _confirm_gap(client, gap_id).status_code == 200
            pack = _gen_pack(client, gap_id).json()

            # stale expected_updated_at -> version_conflict
            stale = client.patch(
                f"/api/v1/career-packs/{pack['id']}",
                json={
                    "expected_updated_at": "2000-01-01T00:00:00+00:00",
                    "edits": [{"block_id": "rf-001", "content": "x"}],
                },
                headers={"Idempotency-Key": _key()},
            )
            assert stale.status_code == 409
            assert stale.json()["code"] == "version_conflict"

            # validation errors
            blank = _edit(client, pack, [{"block_id": "rf-001", "content": "   "}])
            assert blank.status_code == 422
            bad_id = _edit(client, pack, [{"block_id": "zz-001", "content": "ok"}])
            assert bad_id.status_code == 422
            long_text = "a" * 5001
            too_long = _edit(client, pack, [{"block_id": "rf-001", "content": long_text}])
            assert too_long.status_code == 422
            dup = _edit(
                client,
                pack,
                [
                    {"block_id": "rf-001", "content": "a"},
                    {"block_id": "rf-001", "content": "b"},
                ],
            )
            assert dup.status_code == 422
            unknown = _edit(client, pack, [{"block_id": "rf-999", "content": "ok"}])
            assert unknown.status_code == 422
            assert unknown.json()["code"] == "validation_error"
            assert (
                client.get(f"/api/v1/career-packs/{pack['id']}").json()["updated_at"]
                == pack["updated_at"]
            )

            key = _key()
            edited = _edit(
                client,
                pack,
                [
                    {
                        "block_id": "rf-001",
                        "content": "我使用 Python 完成课程数据分析（用户自述，待核实）",
                    }
                ],
                key,
            )
            assert edited.status_code == 200, edited.text
            body = edited.json()
            assert body["updated_at"] != pack["updated_at"]
            rf1 = next(b for b in body["sections"][0]["blocks"] if b["block_id"] == "rf-001")
            original = next(b for b in pack["sections"][0]["blocks"] if b["block_id"] == "rf-001")
            assert rf1["edited"] is True and rf1["edited_at"]
            assert rf1["kind"] == "user_edited" and rf1["origin_kind"] == original["kind"]
            assert rf1["content"].startswith("我使用 Python")
            assert rf1["generated_content"] == original["generated_content"]
            assert body["summary"]["edited_block_count"] == 1
            assert body["summary"]["block_kind_counts"]["user_edited"] == 1
            # Only the targeted block changed.
            for sec_before, sec_after in zip(pack["sections"], body["sections"], strict=True):
                for b_before, b_after in zip(
                    sec_before["blocks"], sec_after["blocks"], strict=True
                ):
                    if b_before["block_id"] != "rf-001":
                        assert b_before == b_after

            # replay same key+body -> identical stored response
            replay = _edit(
                client,
                pack,
                [
                    {
                        "block_id": "rf-001",
                        "content": "我使用 Python 完成课程数据分析（用户自述，待核实）",
                    }
                ],
                key,
            )
            assert replay.status_code == 200 and replay.json() == body
            # same key different payload -> idempotency conflict
            other = _edit(client, body, [{"block_id": "kw-001", "content": "不同内容"}], key)
            assert other.status_code == 409 and other.json()["code"] == "idempotency_conflict"

            confirmed = client.post(
                f"/api/v1/career-packs/{pack['id']}/confirm",
                headers={"Idempotency-Key": _key()},
            )
            assert confirmed.status_code == 200, confirmed.text
            cbody = confirmed.json()
            assert cbody["status"] == "confirmed" and cbody["confirmed_at"] is not None
            assert cbody["freshness"] == {
                "matches_current_inputs": True,
                "changed_inputs": [],
            }
            # editing or re-confirming a confirmed pack is rejected
            after_confirm = _edit(client, cbody, [{"block_id": "rf-002", "content": "不可修改"}])
            assert after_confirm.status_code == 409
            assert after_confirm.json()["code"] == "invalid_state_transition"
            again = client.post(
                f"/api/v1/career-packs/{pack['id']}/confirm",
                headers={"Idempotency-Key": _key()},
            )
            assert again.status_code == 409
            assert again.json()["code"] == "invalid_state_transition"

            # new draft (v2); old confirmed remains until v2 is confirmed
            v2 = _gen_pack(client, gap_id)
            assert v2.status_code == 201, v2.text
            assert v2.json()["version"] == 2 and v2.json()["status"] == "draft"
            v1_after = client.get(f"/api/v1/career-packs/{pack['id']}").json()
            assert v1_after["status"] == "confirmed"
            # v1 still has the user's edit
            assert _all_blocks(v1_after)[0]["content"].startswith("我使用 Python")

            # export of the old confirmed is rejected while a newer draft exists?
            # No: export checks only confirmed+current inputs -> still allowed.
            old_export = client.get(f"/api/v1/career-packs/{pack['id']}/export")
            assert old_export.status_code == 200, old_export.text

            confirm_v2 = client.post(
                f"/api/v1/career-packs/{v2.json()['id']}/confirm",
                headers={"Idempotency-Key": _key()},
            )
            assert confirm_v2.status_code == 200, confirm_v2.text
            assert confirm_v2.json()["status"] == "confirmed"
            v1_final = client.get(f"/api/v1/career-packs/{pack['id']}").json()
            assert v1_final["status"] == "superseded"
            old_export_now = client.get(f"/api/v1/career-packs/{pack['id']}/export")
            assert old_export_now.status_code == 409
            assert old_export_now.json()["code"] == "career_pack_superseded"
            confirm_old_again = client.post(
                f"/api/v1/career-packs/{pack['id']}/confirm",
                headers={"Idempotency-Key": _key()},
            )
            assert confirm_old_again.status_code == 409
            assert confirm_old_again.json()["code"] == "invalid_state_transition"


# ---------------------------------------------------------------------------
# Owner isolation
# ---------------------------------------------------------------------------


def test_cp_owner_isolation(engine: Engine) -> None:
    with _client(engine) as client:
        owner = client.app.state.settings.p3_owner_id
        with _draft_scope(client, engine) as scope:
            gap_id = scope["gap"]["id"]
            assert _confirm_gap(client, gap_id).status_code == 200
            pack = _gen_pack(client, gap_id).json()
            pack_id = pack["id"]
            with _client(engine, owner=owner) as same:
                assert same.get(f"/api/v1/career-packs/{pack_id}").status_code == 200
            with _client(engine) as other:
                assert other.get(f"/api/v1/career-packs/{pack_id}").status_code == 404
                listed = other.get("/api/v1/career-packs").json()["items"]
                assert pack_id not in [row["id"] for row in listed]
                patch = other.patch(
                    f"/api/v1/career-packs/{pack_id}",
                    json={
                        "expected_updated_at": pack["updated_at"],
                        "edits": [{"block_id": "rf-001", "content": "越权"}],
                    },
                    headers={"Idempotency-Key": _key()},
                )
                assert patch.status_code == 404
                assert patch.json()["code"] == "career_pack_not_found"
                conf = other.post(
                    f"/api/v1/career-packs/{pack_id}/confirm",
                    headers={"Idempotency-Key": _key()},
                )
                assert conf.status_code == 404
                exp = other.get(f"/api/v1/career-packs/{pack_id}/export")
                assert exp.status_code == 404
                unchanged = client.get(f"/api/v1/career-packs/{pack_id}").json()
                assert unchanged["status"] == "draft"
                assert unchanged["updated_at"] == pack["updated_at"]


# ---------------------------------------------------------------------------
# CP-05: export minimal disclosure, draft/stale/superseded errors, freshness
# ---------------------------------------------------------------------------


def test_cp_export_modes_and_freshness_staleness(engine: Engine) -> None:
    with _client(engine) as client:
        owner = str(client.app.state.settings.p3_owner_id)
        with _draft_scope(client, engine) as scope:
            gap_id = scope["gap"]["id"]
            analysis_id = scope["analysis_id"]
            assert _confirm_gap(client, gap_id).status_code == 200
            pack = _gen_pack(client, gap_id).json()
            pack_id = pack["id"]

            draft_export = client.get(f"/api/v1/career-packs/{pack_id}/export")
            assert draft_export.status_code == 409
            assert draft_export.json()["code"] == "career_pack_not_confirmed"

            confirmed = client.post(
                f"/api/v1/career-packs/{pack_id}/confirm",
                json={},
                headers={"Idempotency-Key": _key()},
            )
            assert confirmed.status_code == 200, confirmed.text

            ext = client.get(f"/api/v1/career-packs/{pack_id}/export")
            assert ext.status_code == 200, ext.text
            assert ext.headers["content-type"].startswith("text/markdown")
            assert (
                f'filename="career-pack-v1-{pack_id[:8]}.md"' in ext.headers["content-disposition"]
            )
            md = ext.text
            assert "# 求职材料包（Career Pack） v1" in md
            assert "> 目标岗位：合成岗位" in md
            assert "外发版（最小披露）" in md
            assert "证据原文：不包含" in md
            for code in SECTION_ORDER:
                assert SECTION_TITLES[code] in md
            # Minimal disclosure: no internal UUIDs / owner / raw JD / evidence text.
            assert UUID_RE.search(md) is None
            assert owner not in md
            assert gap_id not in md
            assert analysis_id not in md
            assert "合成 JD 正文" not in md
            assert "block_id=" not in md
            assert "rf-001" not in md
            # Evidence excerpts are only appended when explicitly requested.
            assert "证据原文（用户自述/材料摘录，未验证）：" not in md
            assert "rf-001" not in md
            assert "profile_evidence=" not in md
            assert "来源摘要：" in md

            ext_notes = client.get(
                f"/api/v1/career-packs/{pack_id}/export?include_evidence_notes=true"
            )
            assert ext_notes.status_code == 200
            assert "证据原文：包含" in ext_notes.text
            assert "证据原文（用户自述/材料摘录，未验证）：用户自述：I use Python" in ext_notes.text
            assert UUID_RE.search(ext_notes.text) is None
            assert "block_id=" not in ext_notes.text

            internal = client.get(
                f"/api/v1/career-packs/{pack_id}/export?source_mode=internal&include_evidence_notes=true"
            )
            assert internal.status_code == 200
            imd = internal.text
            assert "内部预览（含内部引用 ID，请勿直接外发）" in imd
            assert "block_id=rf-001" in imd
            assert f"gap_analysis={gap_id}" in imd
            assert "profile_evidence=" in imd
            assert "用户自述：I use Python" in imd

            # --- staleness: gap superseded directly in DB -> export blocked
            _update_gap(engine, gap_id, status="superseded")
            stale_detail = client.get(f"/api/v1/career-packs/{pack_id}").json()
            assert stale_detail["freshness"]["matches_current_inputs"] is False
            assert "gap_analysis_status" in stale_detail["freshness"]["changed_inputs"]
            stale_export = client.get(f"/api/v1/career-packs/{pack_id}/export")
            assert stale_export.status_code == 409
            assert stale_export.json()["code"] == "career_pack_stale"
            assert "gap_analysis_status" in stale_export.json()["details"]["changed_inputs"]
            # recovery after restoring gap status
            _update_gap(engine, gap_id, status="confirmed")
            recovered = client.get(f"/api/v1/career-packs/{pack_id}/export")
            assert recovered.status_code == 200
            assert client.get(f"/api/v1/career-packs/{pack_id}").json()["freshness"] == {
                "matches_current_inputs": True,
                "changed_inputs": [],
            }

        # --- a draft generated before inputs changed cannot be confirmed
        with _draft_scope(client, engine) as scope:
            gap_id = scope["gap"]["id"]
            assert _confirm_gap(client, gap_id).status_code == 200
            draft = _gen_pack(client, gap_id).json()
            with Session(engine) as session:
                with session.begin():
                    session.execute(
                        text(
                            "UPDATE requirements SET name = :name WHERE analysis_id = :id "
                            "AND capability_key = 'programming.python'"
                        ),
                        {"name": "修改后的要求", "id": uuid.UUID(scope["analysis_id"])},
                    )
            stale_confirm = client.post(
                f"/api/v1/career-packs/{draft['id']}/confirm",
                json={},
                headers={"Idempotency-Key": _key()},
            )
            assert stale_confirm.status_code == 409
            assert stale_confirm.json()["code"] == "career_pack_stale"
            changed = stale_confirm.json()["details"]["changed_inputs"]
            assert changed == ["jd_analysis_content_digest"]
            detail = client.get(f"/api/v1/career-packs/{draft['id']}").json()
            assert detail["status"] == "draft"
            assert detail["freshness"]["matches_current_inputs"] is False
            blocked_export = client.get(f"/api/v1/career-packs/{draft['id']}/export")
            assert blocked_export.status_code == 409
            assert blocked_export.json()["code"] == "career_pack_not_confirmed"


# ---------------------------------------------------------------------------
# Generation gates: gap stale / missing / owner-scoped; tamper integrity
# ---------------------------------------------------------------------------


def test_cp_generate_gates_and_tamper_integrity(engine: Engine) -> None:
    with _client(engine) as client:
        # unknown gap
        missing = _gen_pack(client, str(uuid.uuid4()))
        assert missing.status_code == 404
        assert missing.json()["code"] == "gap_analysis_not_found"

        # gap stale because profile revision was superseded by a new revision
        with _draft_scope(client, engine) as scope:
            gap_id = scope["gap"]["id"]
            assert _confirm_gap(client, gap_id).status_code == 200
            rev_old = client.get(f"/api/v1/career-profile-revisions/{scope['revision_id']}").json()
            new_rev = client.post(
                f"/api/v1/career-profiles/{rev_old['profile_id']}/revisions",
                json=_revision_body(engine),
                headers={"Idempotency-Key": _key()},
            )
            assert new_rev.status_code == 201, new_rev.text
            assert (
                client.post(
                    f"/api/v1/career-profile-revisions/{new_rev.json()['id']}/confirm",
                    json={},
                    headers={"Idempotency-Key": _key()},
                ).status_code
                == 200
            )
            stale = _gen_pack(client, gap_id)
            assert stale.status_code == 409
            assert stale.json()["code"] == "gap_analysis_stale"
            assert stale.json()["details"]["changed_inputs"] == ["profile_revision_status"]

        # gap superseded by a newer confirmed gap in the same scope
        with _draft_scope(client, engine) as scope:
            gap_a = scope["gap"]["id"]
            assert _confirm_gap(client, gap_a).status_code == 200
            new_gap = client.post(
                "/api/v1/gap-analyses",
                json={
                    "career_profile_revision_id": scope["revision_id"],
                    "jd_analysis_id": scope["analysis_id"],
                },
                headers={"Idempotency-Key": _key()},
            )
            assert new_gap.status_code == 201, new_gap.text
            pack_a = _gen_pack(client, gap_a)
            assert pack_a.status_code == 201, pack_a.text
            assert (
                client.post(
                    f"/api/v1/gap-analyses/{new_gap.json()['id']}/confirm",
                    json={},
                    headers={"Idempotency-Key": _key()},
                ).status_code
                == 200
            )
            # gap A superseded -> new pack rejected and existing pack stale
            rejected = _gen_pack(client, gap_a)
            assert rejected.status_code == 409
            assert rejected.json()["code"] == "gap_analysis_superseded"
            stale_detail = client.get(f"/api/v1/career-packs/{pack_a.json()['id']}").json()
            assert stale_detail["freshness"]["matches_current_inputs"] is False
            assert "gap_analysis_status" in stale_detail["freshness"]["changed_inputs"]

        # tampered stored pack -> integrity error on read / update / export
        with _draft_scope(client, engine) as scope:
            gap_id = scope["gap"]["id"]
            assert _confirm_gap(client, gap_id).status_code == 200
            pack = _confirmed_pack(client, gap_id)
            with Session(engine) as session:
                with session.begin():
                    session.execute(
                        text("UPDATE career_packs SET input_fingerprint = :fp WHERE id = :id"),
                        {"fp": "0" * 64, "id": uuid.UUID(pack["id"])},
                    )
            bad_get = client.get(f"/api/v1/career-packs/{pack['id']}")
            assert bad_get.status_code == 422
            assert bad_get.json()["code"] == "career_pack_integrity_error"
            bad_export = client.get(f"/api/v1/career-packs/{pack['id']}/export")
            assert bad_export.status_code == 422
            assert bad_export.json()["code"] == "career_pack_integrity_error"
            bad_list = client.get("/api/v1/career-packs")
            assert bad_list.status_code == 422
            assert bad_list.json()["code"] == "career_pack_integrity_error"


# ---------------------------------------------------------------------------
# DB-level invariants: partial unique active draft/confirmed + RESTRICT FK
# ---------------------------------------------------------------------------


def _duplicate_pack_sql(status: str, version: int, confirmed: bool) -> object:
    confirmed_expr = "now()" if confirmed else "NULL"
    return text(
        "INSERT INTO career_packs (id, gap_analysis_id, career_profile_revision_id, "
        "job_revision_id, jd_analysis_id, mapping_set_id, version, status, template_version, "
        "rule_version, input_fingerprint, source_snapshot_json, sections_json, created_at, "
        "updated_at, confirmed_at) "
        "SELECT gen_random_uuid(), gap_analysis_id, career_profile_revision_id, job_revision_id, "
        "jd_analysis_id, mapping_set_id, :version, :status, template_version, rule_version, "
        "input_fingerprint, source_snapshot_json, sections_json, now(), now(), "
        f"{confirmed_expr} FROM career_packs WHERE id = :id"
    )


def test_cp_db_partial_unique_indexes_and_restrict_fk(engine: Engine) -> None:
    from sqlalchemy.exc import IntegrityError

    with _client(engine) as client:
        with _draft_scope(client, engine) as scope:
            gap_id = scope["gap"]["id"]
            assert _confirm_gap(client, gap_id).status_code == 200
            pack = _gen_pack(client, gap_id).json()
            with pytest.raises(IntegrityError):
                with engine.begin() as conn:
                    conn.execute(
                        _duplicate_pack_sql("draft", 99, False),
                        {"id": uuid.UUID(pack["id"]), "version": 99, "status": "draft"},
                    )
            confirmed = client.post(
                f"/api/v1/career-packs/{pack['id']}/confirm",
                json={},
                headers={"Idempotency-Key": _key()},
            )
            assert confirmed.status_code == 200, confirmed.text
            with pytest.raises(IntegrityError):
                with engine.begin() as conn:
                    conn.execute(
                        _duplicate_pack_sql("confirmed", 98, True),
                        {"id": uuid.UUID(pack["id"]), "version": 98, "status": "confirmed"},
                    )
            # RESTRICT FK: cannot delete the referenced gap analysis row.
            with pytest.raises(IntegrityError):
                with engine.begin() as conn:
                    conn.execute(
                        text("DELETE FROM gap_analyses WHERE id = :id"),
                        {"id": uuid.UUID(gap_id)},
                    )
            # CHECK: invalid status is rejected at the DB level.
            with pytest.raises(IntegrityError):
                with engine.begin() as conn:
                    conn.execute(
                        text("UPDATE career_packs SET status = 'archived' WHERE id = :id"),
                        {"id": uuid.UUID(pack["id"])},
                    )
