"""D05 ID-level acceptance: G04 API validation matrix, error codes and D04 Chinese mapping."""

from __future__ import annotations

import json
import logging
import uuid
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session

from app.domain.profile.entities import SkillCatalog
from app.services.skill_catalog import SeedCatalogService
from tests.d05_support import (
    d05_client,
    db_row,
    db_scalar,
    expect_error,
    make_d05_evidence,
    new_key,
    note,
    record_db_env,
    rpc,
)
from tests.d05_web import run_web_probe
from tests.test_migration_0002 import ensure_test_database, upgrade_head_guarded
from tests.test_p3_gap_api import (
    _create_active_mapping,
    _create_analysis,
    _create_confirmed_profile,
    _mapping_specs,
    _skill_ids,
)
from tests.test_p3_profiles_api import _insert_skill, _revision_body
from tests.test_p3_skills_api import _mapping_analysis_specs

pytestmark = pytest.mark.integration
ROOT = None
from tests.d05_support import ROOT as _ROOT  # noqa: E402

ZH_CN = _ROOT / "apps" / "web" / "src" / "i18n" / "messages" / "zh-CN.json"
P3_CODES = [
    "validation_error",
    "idempotency_key_invalid",
    "idempotency_conflict",
    "version_conflict",
    "invalid_state_transition",
    "database_unavailable",
    "internal_error",
    "career_profile_not_found",
    "profile_archived",
    "profile_revision_not_found",
    "profile_revision_superseded",
    "parent_revision_invalid",
    "cross_revision_reference",
    "skill_evidence_mismatch",
    "duplicate_skill_declaration",
    "date_year_out_of_range",
    "date_order_invalid",
    "skill_not_found",
    "skill_deprecated",
    "evidence_not_found",
    "contribution_not_found",
    "seed_skill_immutable",
    "catalog_conflict",
    "catalog_seed_conflict",
    "skill_mapping_set_not_found",
    "mapping_row_not_found",
    "analysis_not_found",
    "analysis_not_confirmed",
    "analysis_superseded",
    "catalog_snapshot_stale",
    "catalog_integrity_anomaly",
    "mapping_review_incomplete",
    "mapping_integrity_error",
    "gap_analysis_not_found",
    "analysis_input_not_confirmed",
    "analysis_input_stale",
    "mapping_not_ready",
    "mapping_catalog_stale",
    "analysis_integrity_error",
]
DETAILS_WHITELIST = {
    "changed_inputs",
    "requirement_id",
    "skill_id",
    "existing_skill_ids",
    "expected_catalog_snapshot_hash",
    "current_catalog_snapshot_hash",
    "anomaly_requirement_ids",
    "anomaly_row_count",
    "reason",
    "conflicting_skill_keys",
}
SKILL_SUMMARY_KEYS = {"id", "skill_key", "origin", "status", "updated_at"}
CODE_RE = r"^[a-z][a-z0-9_]{0,63}$"


@pytest.fixture(scope="module")
def engine() -> Iterator[Engine]:
    url = ensure_test_database()
    upgrade_head_guarded(url)
    eng = create_engine(url, connect_args={"connect_timeout": 3})
    with Session(eng) as session:
        with session.begin():
            SeedCatalogService.import_seed(session)
    record_db_env(eng)
    yield eng
    eng.dispose()


@pytest.fixture(autouse=True)
def _d05_evidence(request: pytest.FixtureRequest) -> Iterator[None]:
    yield from make_d05_evidence(request)


def _owner(tag: str = "g04") -> str:
    return f"d05-{tag}-{uuid.uuid4().hex[:12]}"


def _profile(
    client: TestClient, title: str = "G04 Profile", key: str | None = None
) -> dict[str, Any]:
    r = client.post(
        "/api/v1/career-profiles",
        json={"title": title},
        headers={"Idempotency-Key": key or new_key()},
    )
    assert r.status_code == 201, r.text
    return r.json()


def _new_skill_payload(prefix: str = "d05.g04") -> dict[str, Any]:
    return {
        "skill_key": f"{prefix}.{uuid.uuid4().hex[:10]}",
        "name": f"G04 Skill {uuid.uuid4().hex[:8]}",
        "description": "synthetic g04 skill",
        "category": "other",
        "aliases": [],
    }


def _create_skill(
    client: TestClient, payload: dict[str, Any] | None = None, key: str | None = None
) -> Any:
    return client.post(
        "/api/v1/skills",
        json=payload or _new_skill_payload(),
        headers={"Idempotency-Key": key or new_key()},
    )


def _gen_map(client: TestClient, analysis_id: str, key: str | None = None) -> Any:
    return client.post(
        f"/api/v1/jd-analyses/{analysis_id}/skill-mappings",
        json={},
        headers={"Idempotency-Key": key or new_key()},
    )


def _review(
    client: TestClient, set_id: str, row_id: str, body: dict[str, Any], key: str | None = None
) -> Any:
    return client.post(
        f"/api/v1/skill-mapping-sets/{set_id}/rows/{row_id}/review",
        json=body,
        headers={"Idempotency-Key": key or new_key()},
    )


def _confirm_map(
    client: TestClient, set_id: str, body: dict[str, Any] | None = None, key: str | None = None
) -> Any:
    return client.post(
        f"/api/v1/skill-mapping-sets/{set_id}/confirm",
        json=body if body is not None else {},
        headers={"Idempotency-Key": key or new_key()},
    )


def _gap(client: TestClient, revision_id: str, analysis_id: str, key: str | None = None) -> Any:
    return client.post(
        "/api/v1/gap-analyses",
        json={"career_profile_revision_id": revision_id, "jd_analysis_id": analysis_id},
        headers={"Idempotency-Key": key or new_key()},
    )


def _confirm_gap(
    client: TestClient, gap_id: str, body: dict[str, Any] | None = None, key: str | None = None
) -> Any:
    return client.post(
        f"/api/v1/gap-analyses/{gap_id}/confirm",
        json=body if body is not None else {},
        headers={"Idempotency-Key": key or new_key()},
    )


def _ledger(engine: Engine, key: str) -> list[Any]:
    with engine.connect() as conn:
        return list(
            conn.execute(
                text(
                    "SELECT operation, request_hash, resource_type, resource_id, response_status, "
                    "response_json "
                    "FROM idempotency_records WHERE idempotency_key = :k"
                ),
                {"k": key},
            ).all()
        )


def _table_counts(engine: Engine) -> dict[str, int]:
    tables = [
        "career_profiles",
        "career_profile_revisions",
        "skill_catalog",
        "jd_skill_mapping_sets",
        "gap_analyses",
        "idempotency_records",
    ]
    with engine.connect() as conn:
        return {t: conn.execute(text(f"SELECT count(*) FROM {t}")).scalar_one() for t in tables}


def _exercise_all_writes(
    engine: Engine, client: TestClient, *, note: str = "matrix review"
) -> dict[str, Any]:
    """Call every P3 write endpoint once (with a fresh key) and verify ledger matches response."""
    steps: list[dict[str, Any]] = []
    sk = _insert_skill(engine)

    def call(
        name: str, method: str, path: str, body: Any, key: str, expected: int
    ) -> dict[str, Any]:
        resp = client.request(method, path, json=body, headers={"Idempotency-Key": key})
        assert resp.status_code == expected, (name, resp.status_code, resp.text)
        data = resp.json()
        steps.append(
            {
                "name": name,
                "key": key,
                "status": resp.status_code,
                "body": data,
                "method": method,
                "path": path,
            }
        )
        return data

    key = new_key()
    p = call(
        "m1_01_create_profile", "POST", "/api/v1/career-profiles", {"title": "G04 matrix"}, key, 201
    )
    key = new_key()
    p = call(
        "m1_04_patch_profile",
        "PATCH",
        f"/api/v1/career-profiles/{p['id']}",
        {"expected_updated_at": p["updated_at"], "title": "G04 matrix 2"},
        key,
        200,
    )
    key = new_key()
    rev = call(
        "m1_05_create_revision",
        "POST",
        f"/api/v1/career-profiles/{p['id']}/revisions",
        _revision_body(skill_ids=[sk]),
        key,
        201,
    )
    key = new_key()
    call(
        "m1_08_confirm_revision",
        "POST",
        f"/api/v1/career-profile-revisions/{rev['id']}/confirm",
        {},
        key,
        200,
    )
    key = new_key()
    skill = call(
        "m2_02_create_skill",
        "POST",
        "/api/v1/skills",
        _new_skill_payload("d05.g04matrix"),
        key,
        201,
    )
    key = new_key()
    call(
        "m2_03_patch_skill",
        "PATCH",
        f"/api/v1/skills/{skill['id']}",
        {"description": "matrix updated"},
        key,
        200,
    )
    key = new_key()
    call("m2_04_deprecate_skill", "POST", f"/api/v1/skills/{skill['id']}/deprecate", {}, key, 200)
    key = new_key()
    call("m2_05_restore_skill", "POST", f"/api/v1/skills/{skill['id']}/restore", {}, key, 200)
    analysis_id = _create_analysis(engine, _mapping_specs())
    key = new_key()
    mset = call(
        "m2_06_generate_mapping",
        "POST",
        f"/api/v1/jd-analyses/{analysis_id}/skill-mappings",
        {},
        key,
        201,
    )
    set_id = mset["id"]
    rows = client.get(f"/api/v1/skill-mapping-sets/{set_id}?limit=200").json()["rows"]
    target = next(r for r in rows if r["mapping_status"] == "unmapped")
    py_id = _skill_ids(engine)["programming.python"]
    key = new_key()
    review_body = {"action": "select", "skill_ids": [py_id], "note": note}
    call(
        "m2_09_review_row",
        "POST",
        f"/api/v1/skill-mapping-sets/{set_id}/rows/{target['id']}/review",
        review_body,
        key,
        200,
    )
    review_key, review_response = key, steps[-1]["body"]
    key = new_key()
    call(
        "m2_10_confirm_mapping",
        "POST",
        f"/api/v1/skill-mapping-sets/{set_id}/confirm",
        {},
        key,
        200,
    )
    key = new_key()
    gap = call(
        "m3_01_generate_gap",
        "POST",
        "/api/v1/gap-analyses",
        {"career_profile_revision_id": rev["id"], "jd_analysis_id": analysis_id},
        key,
        201,
    )
    key = new_key()
    call("m3_02_confirm_gap", "POST", f"/api/v1/gap-analyses/{gap['id']}/confirm", {}, key, 200)
    # ledger equality for every step
    ledger_info = {}
    for step in steps:
        rows = _ledger(engine, step["key"])
        assert len(rows) == 1, (step["name"], len(rows))
        row = rows[0]
        assert row.response_status == step["status"], step["name"]
        assert row.response_json == step["body"], step["name"]
        assert len(row.request_hash) == 64
        ledger_info[step["name"]] = row.operation
    return {
        "steps": steps,
        "ledger": ledger_info,
        "ids": {
            "profile": p["id"],
            "revision": rev["id"],
            "skill": skill["id"],
            "analysis": analysis_id,
            "set": set_id,
            "gap": gap["id"],
            "review_row": target["id"],
            "review_key": review_key,
            "review_response": review_response,
        },
    }


def test_d05_g04_p01_success_and_error_response_structures(engine: Engine) -> None:
    owner = _owner("p01")
    with d05_client(engine, owner) as client:
        matrix = _exercise_all_writes(engine, client)
        for step in matrix["steps"]:
            body = step["body"]
            assert isinstance(body, dict) and body, step["name"]
            text_ = json.dumps(body, ensure_ascii=False)
            assert "traceback" not in text_.lower() and 'File "' not in text_
        checks: list[tuple[Any, int, str]] = []
        checks.append(
            (client.get(f"/api/v1/career-profiles/{uuid.uuid4()}"), 404, "career_profile_not_found")
        )
        checks.append(
            (
                client.post(
                    "/api/v1/career-profiles",
                    json={"title": ""},
                    headers={"Idempotency-Key": new_key()},
                ),
                422,
                "validation_error",
            )
        )
        checks.append(
            (client.post("/api/v1/career-profiles", json={"title": "x"}), 422, "validation_error")
        )
        checks.append((client.get("/api/v1/skills?limit=201"), 422, "validation_error"))
        checks.append(
            (
                client.patch(
                    f"/api/v1/skills/{uuid.uuid4()}",
                    json={"name": "x"},
                    headers={"Idempotency-Key": new_key()},
                ),
                404,
                "skill_not_found",
            )
        )
        checks.append(
            (_gap(client, str(uuid.uuid4()), str(uuid.uuid4())), 404, "profile_revision_not_found")
        )
        # idempotency conflict
        key = new_key()
        assert (
            client.post(
                "/api/v1/career-profiles",
                json={"title": "P01 conflict"},
                headers={"Idempotency-Key": key},
            ).status_code
            == 201
        )
        checks.append(
            (
                client.post(
                    "/api/v1/career-profiles",
                    json={"title": "P01 other"},
                    headers={"Idempotency-Key": key},
                ),
                409,
                "idempotency_conflict",
            )
        )
        # invalid_state_transition: confirm an already confirmed revision with a new key
        checks.append(
            (
                client.post(
                    f"/api/v1/career-profile-revisions/{matrix['ids']['revision']}/confirm",
                    json={},
                    headers={"Idempotency-Key": new_key()},
                ),
                409,
                "invalid_state_transition",
            )
        )
        codes = []
        for resp, status, code in checks:
            body = rpc(resp)
            assert resp.status_code == status, (status, resp.status_code, resp.text)
            assert set(body) <= {"code", "message", "request_id", "details"}, body
            assert {"code", "message", "request_id"} <= set(body), body
            assert body["code"] == code, body
            assert "detail" not in body
            assert isinstance(body["message"], str) and body["message"]
            assert isinstance(body["request_id"], str) and len(body["request_id"]) == 32
            assert resp.headers.get("X-Request-ID") == body["request_id"]
            assert "traceback" not in resp.text.lower() and 'File "' not in resp.text
            if "details" in body:
                assert isinstance(body["details"], dict)
                assert set(body["details"]) <= DETAILS_WHITELIST, body
            codes.append([status, code])
        note("success_writes", len(matrix["steps"]), "error_cases", codes)


def test_d05_g04_p02_d04_registry_and_frontend_safe_text(engine: Engine) -> None:
    raw = ZH_CN.read_text(encoding="utf-8")

    def no_dup_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        keys = [k for k, _ in pairs]
        assert len(keys) == len(set(keys)), (
            f"duplicate JSON keys: {[k for k in keys if keys.count(k) > 1]}"
        )
        return dict(pairs)

    data = json.loads(raw, object_pairs_hook=no_dup_pairs)
    codes = data["errors"]["codes"]
    for code in P3_CODES:
        assert code in codes, f"missing D04 code: {code}"
        text_ = codes[code]
        assert isinstance(text_, str) and text_.strip(), code
        assert any("\u4e00" <= ch <= "\u9fff" for ch in text_), code
    import re as _re

    for key in codes:
        assert _re.match(CODE_RE, key), key
        assert not key.startswith("http_"), key
    probe = run_web_probe(
        {
            "ranges": [],
            "errors": [{"code": c, "status": 422} for c in P3_CODES],
            "enums": [],
            "dates": [],
        }
    )
    assert len(probe["errors"]) == len(P3_CODES)
    for code, display in zip(P3_CODES, probe["errors"], strict=False):
        assert display["title"] == codes[code], (code, display, codes[code])
        assert "BACKEND_MESSAGE_SENTINEL_NEVER_SHOWN" not in json.dumps(display, ensure_ascii=False)
        assert any("\u4e00" <= ch <= "\u9fff" for ch in display["title"])
    note("codes_checked", len(P3_CODES), "all_have_chinese", True, "frontend_all_safe", True)


def test_d05_g04_p03_a12_write_response_matrix(engine: Engine) -> None:
    owner = _owner("p03")
    with d05_client(engine, owner) as client:
        matrix = _exercise_all_writes(engine, client)
        for step in matrix["steps"]:
            body = step["body"]
            json_text = json.dumps(body, ensure_ascii=False, sort_keys=True)
            if step["name"] == "m2_09_review_row":
                assert set(body) == {"rows", "summary"}, body
                assert body["rows"], "review rows must be non-empty"
                row = body["rows"][0]
                assert {"review_note", "candidates", "match_basis"} <= set(row), sorted(row)
                assert row["review_note"] == "matrix review"
            else:
                assert "rows" not in body, step["name"]
                if step["name"] in (
                    "m2_02_create_skill",
                    "m2_03_patch_skill",
                    "m2_04_deprecate_skill",
                    "m2_05_restore_skill",
                ):
                    assert set(body) == SKILL_SUMMARY_KEYS, (step["name"], sorted(body))
                    assert "review_note" not in json_text
                else:
                    if step["name"] in ("m1_01_create_profile", "m1_04_patch_profile"):
                        assert {"id", "title", "status", "created_at", "updated_at"} <= set(body)
                    elif step["name"] in ("m1_05_create_revision", "m1_08_confirm_revision"):
                        assert {
                            "id",
                            "profile_id",
                            "version",
                            "status",
                            "content_fingerprint",
                            "counts",
                            "created_at",
                            "updated_at",
                        } <= set(body)
                    elif step["name"] in ("m2_06_generate_mapping", "m2_10_confirm_mapping"):
                        assert {
                            "id",
                            "version",
                            "status",
                            "catalog_snapshot_hash",
                            "input_fingerprint",
                            "content_fingerprint",
                            "requirement_count",
                            "summary",
                        } <= set(body)
                    elif step["name"] in ("m3_01_generate_gap", "m3_02_confirm_gap"):
                        assert {
                            "id",
                            "version",
                            "status",
                            "rule_version",
                            "input_fingerprint",
                            "summary",
                        } <= set(body)
                    assert "review_note" not in json_text
            # ledger holds exactly the same summary
            rows = _ledger(engine, step["key"])
            assert len(rows) == 1 and rows[0].response_json == body
        note("writes", [s["name"] for s in matrix["steps"]])
        note("exception", "m2_09_review_row only non-summary response")


def test_d05_g04_p04_skill_mutation_summary_contract(engine: Engine) -> None:
    owner = _owner("p04")
    with d05_client(engine, owner) as client:
        payload = _new_skill_payload("d05.g04p04")
        k1 = new_key()
        r1 = _create_skill(client, payload, k1)
        assert r1.status_code == 201, r1.text
        b1 = r1.json()
        assert (
            set(b1) == SKILL_SUMMARY_KEYS
            and b1["origin"] == "user_created"
            and b1["status"] == "active"
        )
        sid = b1["id"]
        k2 = new_key()
        r2 = client.patch(
            f"/api/v1/skills/{sid}",
            json={"description": "p04 desc"},
            headers={"Idempotency-Key": k2},
        )
        assert r2.status_code == 200, r2.text
        b2 = r2.json()
        assert set(b2) == SKILL_SUMMARY_KEYS
        k3 = new_key()
        r3 = client.post(
            f"/api/v1/skills/{sid}/deprecate", json={}, headers={"Idempotency-Key": k3}
        )
        assert r3.status_code == 200, r3.text
        b3 = r3.json()
        assert set(b3) == SKILL_SUMMARY_KEYS and b3["status"] == "deprecated"
        k4 = new_key()
        r4 = client.post(f"/api/v1/skills/{sid}/restore", json={}, headers={"Idempotency-Key": k4})
        assert r4.status_code == 200, r4.text
        b4 = r4.json()
        assert set(b4) == SKILL_SUMMARY_KEYS and b4["status"] == "active"
        for name, key, path, method, body, status, sent_body in (
            ("create", k1, "/api/v1/skills", "POST", b1, 201, payload),
            ("patch", k2, f"/api/v1/skills/{sid}", "PATCH", b2, 200, {"description": "p04 desc"}),
            ("deprecate", k3, f"/api/v1/skills/{sid}/deprecate", "POST", b3, 200, {}),
            ("restore", k4, f"/api/v1/skills/{sid}/restore", "POST", b4, 200, {}),
        ):
            rows = _ledger(engine, key)
            assert len(rows) == 1, name
            assert rows[0].response_status == status and rows[0].response_json == body, name
            forbidden = {"description", "aliases", "category", "name", "taxonomy_version", "rows"}
            for _blob in (
                json.dumps(body, ensure_ascii=False),
                json.dumps(rows[0].response_json, ensure_ascii=False),
            ):
                assert not (forbidden & set(body)), name
            replay = client.request(method, path, json=sent_body, headers={"Idempotency-Key": key})
            assert replay.status_code == status, (name, replay.text)
            assert replay.json() == body, name
            rows_after = _ledger(engine, key)
            assert len(rows_after) == 1 and rows_after[0].response_json == body, name
        # GET /skills remains the full catalog read contract
        full = client.get("/api/v1/skills?status=all&limit=200")
        assert full.status_code == 200
        item = next(i for i in full.json()["items"] if i["id"] == sid)
        assert {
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
        } <= set(item)
        assert item["description"] == "p04 desc"
        note(
            "summary_keys",
            sorted(SKILL_SUMMARY_KEYS),
            "replays_identical",
            True,
            "full_catalog_read_ok",
            True,
        )


def _key_state(engine: Engine, w: dict[str, Any]) -> dict[str, Any]:
    counts = _table_counts(engine)
    prof = db_row(
        engine,
        "SELECT title, status, updated_at FROM career_profiles WHERE id = :id",
        id=uuid.UUID(w["profile"]),
    )
    rev = db_row(
        engine,
        "SELECT status FROM career_profile_revisions WHERE id = :id",
        id=uuid.UUID(w["revision"]),
    )
    sk = db_row(
        engine,
        "SELECT status, description FROM skill_catalog WHERE id = :id",
        id=uuid.UUID(w["skill"]),
    )
    ms = db_row(
        engine,
        "SELECT status, updated_at, content_fingerprint FROM jd_skill_mapping_sets WHERE id = :id",
        id=uuid.UUID(w["set"]),
    )
    gap = db_row(engine, "SELECT status FROM gap_analyses WHERE id = :id", id=uuid.UUID(w["gap"]))
    return {
        "counts": counts,
        "profile": (prof.title, prof.status, str(prof.updated_at)),
        "revision": rev.status,
        "skill": (sk.status, sk.description),
        "mapping": (ms.status, str(ms.updated_at), ms.content_fingerprint),
        "gap": gap.status,
    }


def _build_key_world(engine: Engine, client: TestClient) -> dict[str, Any]:
    sk = _insert_skill(engine)
    p = _profile(client, "G04 key world")
    rev = client.post(
        f"/api/v1/career-profiles/{p['id']}/revisions",
        json=_revision_body(skill_ids=[sk]),
        headers={"Idempotency-Key": new_key()},
    )
    assert rev.status_code == 201, rev.text
    skill = _create_skill(client, _new_skill_payload("d05.g04key")).json()
    analysis_id = _create_analysis(engine, _mapping_specs())
    ms = _gen_map(client, analysis_id).json()
    rows = client.get(f"/api/v1/skill-mapping-sets/{ms['id']}?limit=200").json()["rows"]
    target = next(r for r in rows if r["mapping_status"] == "unmapped")
    _, confirming_rev = _create_confirmed_profile(client, engine)
    active_analysis_id, _ = _create_active_mapping(client, engine)
    gap = _gap(client, confirming_rev, active_analysis_id).json()
    return {
        "profile": p["id"],
        "profile_updated_at": p["updated_at"],
        "revision": rev.json()["id"],
        "skill": skill["id"],
        "analysis": analysis_id,
        "set": ms["id"],
        "row": target["id"],
        "confirmed_revision": confirming_rev,
        "active_analysis": active_analysis_id,
        "gap": gap["id"],
        "sk": sk,
    }


def _write_endpoints(w: dict[str, Any]) -> list[tuple[str, str, str, dict[str, Any]]]:
    return [
        ("m1_01_create_profile", "POST", "/api/v1/career-profiles", {"title": "N key"}),
        (
            "m1_04_patch_profile",
            "PATCH",
            f"/api/v1/career-profiles/{w['profile']}",
            {"expected_updated_at": w["profile_updated_at"], "title": "N key 2"},
        ),
        (
            "m1_05_create_revision",
            "POST",
            f"/api/v1/career-profiles/{w['profile']}/revisions",
            _revision_body(skill_ids=[w["sk"]]),
        ),
        (
            "m1_08_confirm_revision",
            "POST",
            f"/api/v1/career-profile-revisions/{w['revision']}/confirm",
            {},
        ),
        ("m2_02_create_skill", "POST", "/api/v1/skills", _new_skill_payload("d05.g04n01")),
        ("m2_03_patch_skill", "PATCH", f"/api/v1/skills/{w['skill']}", {"description": "n01"}),
        ("m2_04_deprecate_skill", "POST", f"/api/v1/skills/{w['skill']}/deprecate", {}),
        ("m2_05_restore_skill", "POST", f"/api/v1/skills/{w['skill']}/restore", {}),
        (
            "m2_06_generate_mapping",
            "POST",
            f"/api/v1/jd-analyses/{w['analysis']}/skill-mappings",
            {},
        ),
        (
            "m2_09_review_row",
            "POST",
            f"/api/v1/skill-mapping-sets/{w['set']}/rows/{w['row']}/review",
            {"action": "select", "skill_ids": [_skill_ids_safe(w)]},
        ),
        ("m2_10_confirm_mapping", "POST", f"/api/v1/skill-mapping-sets/{w['set']}/confirm", {}),
        (
            "m3_01_generate_gap",
            "POST",
            "/api/v1/gap-analyses",
            {
                "career_profile_revision_id": w["confirmed_revision"],
                "jd_analysis_id": w["active_analysis"],
            },
        ),
        ("m3_02_confirm_gap", "POST", f"/api/v1/gap-analyses/{w['gap']}/confirm", {}),
    ]


def _skill_ids_safe(w: dict[str, Any]) -> str:
    return w.get("py_skill", str(uuid.uuid4()))


def test_d05_g04_n01_idempotency_key_errors_all_write_endpoints(engine: Engine) -> None:
    owner = _owner("n01")
    with d05_client(engine, owner) as client:
        w = _build_key_world(engine, client)
        w["py_skill"] = _skill_ids(engine)["programming.python"]
        before = _key_state(engine, w)
        results = {}
        for name, method, path, body in _write_endpoints(w):
            for variant, header in (("missing", None), ("blank", "   "), ("too_long", "k" * 129)):
                new_key()
                headers: dict[str, str] = {}
                if header is not None:
                    headers["Idempotency-Key"] = header
                resp = client.request(method, path, json=body, headers=headers)
                code = "idempotency_key_invalid" if variant == "too_long" else "validation_error"
                expect_error(resp, 422, code)
                results[f"{name}:{variant}"] = code
            # a failed L0 key check must not create an idempotency record under the unique key of
            # this call
        after = _key_state(engine, w)
        assert after == before, (before, after)
        note(
            "calls", len(results), "codes", {"validation_error": 26, "idempotency_key_invalid": 13}
        )


def test_d05_g04_n02_extra_fields_rejected_on_all_write_endpoints(engine: Engine) -> None:
    owner = _owner("n02")
    with d05_client(engine, owner) as client:
        w = _build_key_world(engine, client)
        w["py_skill"] = _skill_ids(engine)["programming.python"]
        before = _key_state(engine, w)
        revision_extra = _revision_body(skill_ids=[w["sk"]])
        revision_extra["assessment_origin"] = "rule_based"
        skill_create_extra = _new_skill_payload("d05.g04n02")
        skill_create_extra["origin"] = "seed"
        endpoints = [
            ("m1_01", "POST", "/api/v1/career-profiles", {"title": "N02", "owner_id": "x"}),
            (
                "m1_04",
                "PATCH",
                f"/api/v1/career-profiles/{w['profile']}",
                {"expected_updated_at": w["profile_updated_at"], "title": "N02", "created_by": "x"},
            ),
            ("m1_05", "POST", f"/api/v1/career-profiles/{w['profile']}/revisions", revision_extra),
            (
                "m1_08",
                "POST",
                f"/api/v1/career-profile-revisions/{w['revision']}/confirm",
                {"id": str(uuid.uuid4())},
            ),
            ("m2_02", "POST", "/api/v1/skills", skill_create_extra),
            (
                "m2_03",
                "PATCH",
                f"/api/v1/skills/{w['skill']}",
                {"description": "x", "skill_key": "hack.key"},
            ),
            ("m2_04", "POST", f"/api/v1/skills/{w['skill']}/deprecate", {"owner_id": "x"}),
            ("m2_05", "POST", f"/api/v1/skills/{w['skill']}/restore", {"created_by": "x"}),
            (
                "m2_06",
                "POST",
                f"/api/v1/jd-analyses/{w['analysis']}/skill-mappings",
                {"owner_id": "x"},
            ),
            (
                "m2_09",
                "POST",
                f"/api/v1/skill-mapping-sets/{w['set']}/rows/{w['row']}/review",
                {
                    "action": "select",
                    "skill_ids": [w["py_skill"]],
                    "assessment_origin": "manual_review",
                },
            ),
            ("m2_10", "POST", f"/api/v1/skill-mapping-sets/{w['set']}/confirm", {"version": 1}),
            (
                "m3_01",
                "POST",
                "/api/v1/gap-analyses",
                {
                    "career_profile_revision_id": w["confirmed_revision"],
                    "jd_analysis_id": w["active_analysis"],
                    "owner_id": "x",
                },
            ),
            (
                "m3_02",
                "POST",
                f"/api/v1/gap-analyses/{w['gap']}/confirm",
                {"rule_version": "m3-rules-1.0"},
            ),
        ]
        for _name, method, path, body in endpoints:
            resp = client.request(method, path, json=body, headers={"Idempotency-Key": new_key()})
            expect_error(resp, 422, "validation_error")
        after = _key_state(engine, w)
        assert after == before, (before, after)
        note(
            "endpoints",
            [e[0] for e in endpoints],
            "all_422_validation_error",
            True,
            "state_unchanged",
            True,
        )


def test_d05_g04_n03_type_missing_enum_uuid_limit_errors_unified(engine: Engine) -> None:
    owner = _owner("n03")
    from tests.d05_support import expect_error as _expect

    with d05_client(engine, owner) as client:
        p = _profile(client, "N03")
        cases = [
            (
                "missing_title",
                client.post(
                    "/api/v1/career-profiles", json={}, headers={"Idempotency-Key": new_key()}
                ),
            ),
            (
                "type_title",
                client.post(
                    "/api/v1/career-profiles",
                    json={"title": 123},
                    headers={"Idempotency-Key": new_key()},
                ),
            ),
            ("unknown_status", client.get("/api/v1/career-profiles?status=bogus")),
            ("limit_201", client.get("/api/v1/career-profiles?limit=201")),
            ("limit_0", client.get("/api/v1/career-profiles?limit=0")),
            ("offset_neg", client.get("/api/v1/career-profiles?offset=-1")),
            ("bad_uuid_path", client.get("/api/v1/career-profiles/not-a-uuid")),
            ("skills_limit", client.get("/api/v1/skills?limit=201")),
            ("skills_status", client.get("/api/v1/skills?status=bogus")),
            ("gap_bad_uuid", client.get(f"/api/v1/gap-analyses/{uuid.uuid4()}/items?limit=201")),
            (
                "patch_bad_expected",
                client.patch(
                    f"/api/v1/career-profiles/{p['id']}",
                    json={"expected_updated_at": "not-a-date"},
                    headers={"Idempotency-Key": new_key()},
                ),
            ),
            (
                "patch_title_null",
                client.patch(
                    f"/api/v1/career-profiles/{p['id']}",
                    json={"expected_updated_at": p["updated_at"], "title": None},
                    headers={"Idempotency-Key": new_key()},
                ),
            ),
            (
                "skill_patch_empty",
                client.patch(
                    f"/api/v1/skills/{uuid.uuid4()}",
                    json={},
                    headers={"Idempotency-Key": new_key()},
                ),
            ),
            (
                "gap_bad_body",
                client.post(
                    "/api/v1/gap-analyses",
                    json={"career_profile_revision_id": "bad", "jd_analysis_id": "bad"},
                    headers={"Idempotency-Key": new_key()},
                ),
            ),
            (
                "enum_sentinel_status",
                client.get("/api/v1/career-profiles?status=SENTINEL_ENUM_VALUE"),
            ),
            (
                "bool_title_sentinel",
                client.post(
                    "/api/v1/career-profiles",
                    json={"title": {"x": "SENTINEL_TYPE_VALUE"}},
                    headers={"Idempotency-Key": new_key()},
                ),
            ),
        ]
        for _name, resp in cases:
            body = _expect(resp, 422, "validation_error")
            assert "detail" not in body
            assert "loc" not in body and "input" not in body and "msg" not in body
            assert "SENTINEL_ENUM_VALUE" not in resp.text
            assert "SENTINEL_TYPE_VALUE" not in resp.text
            assert "not-a-date" not in resp.text
            assert "not-a-uuid" not in resp.text
        note("cases", len(cases), "unified_validation_error", True, "no_input_echo", True)


def test_d05_g04_n04_validation_priority_matrix(engine: Engine) -> None:
    owner = _owner("n04")
    with d05_client(engine, owner) as client:
        # (a) M1: archived + invalid field (L0) -> 422 validation_error; archived + valid body/stale
        # token -> 409 profile_archived
        p = _profile(client, "N04 archive")
        arch = client.patch(
            f"/api/v1/career-profiles/{p['id']}",
            json={"expected_updated_at": p["updated_at"], "status": "archived"},
            headers={"Idempotency-Key": new_key()},
        )
        assert arch.status_code == 200, arch.text
        archived = arch.json()
        r_bad = client.patch(
            f"/api/v1/career-profiles/{p['id']}",
            json={"expected_updated_at": archived["updated_at"], "title": ""},
            headers={"Idempotency-Key": new_key()},
        )
        expect_error(r_bad, 422, "validation_error")
        r_extra = client.patch(
            f"/api/v1/career-profiles/{p['id']}",
            json={"expected_updated_at": archived["updated_at"], "title": "ok", "owner_id": "x"},
            headers={"Idempotency-Key": new_key()},
        )
        expect_error(r_extra, 422, "validation_error")
        r_arch = client.patch(
            f"/api/v1/career-profiles/{p['id']}",
            json={"expected_updated_at": "2000-01-01T00:00:00+00:00", "title": "ok"},
            headers={"Idempotency-Key": new_key()},
        )
        expect_error(r_arch, 409, "profile_archived")
        r_react = client.patch(
            f"/api/v1/career-profiles/{p['id']}",
            json={"expected_updated_at": archived["updated_at"], "status": "active"},
            headers={"Idempotency-Key": new_key()},
        )
        assert r_react.status_code == 200 and r_react.json()["status"] == "active", r_react.text
        # (b) M2: anomaly + needs_review -> catalog_integrity_anomaly; needs_review only ->
        # mapping_review_incomplete
        dirty_key = "zz.n04.dirty." + uuid.uuid4().hex[:8]
        with Session(engine) as session:
            dup = SkillCatalog(
                id=uuid.uuid4(),
                skill_key=dirty_key,
                name="Python 编程",
                description="dirty fixture",
                category="programming",
                aliases_json=[],
                taxonomy_version="1.0",
                origin="user_created",
                status="active",
                created_at=__import__("datetime").datetime.now(__import__("datetime").UTC),
                updated_at=__import__("datetime").datetime.now(__import__("datetime").UTC),
            )
            session.add(dup)
            session.commit()
            dup_id = dup.id
        try:
            specs = _mapping_analysis_specs()
            a_dirty = _create_analysis(engine, specs)
            ms_dirty = _gen_map(client, a_dirty)
            assert ms_dirty.status_code == 201, ms_dirty.text
            r_anom = _confirm_map(client, ms_dirty.json()["id"])
            expect_error(r_anom, 409, "catalog_integrity_anomaly")
            assert (
                db_scalar(
                    engine,
                    "SELECT status FROM jd_skill_mapping_sets WHERE id = :id",
                    id=uuid.UUID(ms_dirty.json()["id"]),
                )
                == "draft"
            )
        finally:
            with Session(engine) as session:
                row = session.get(SkillCatalog, dup_id)
                if row is not None:
                    session.delete(row)
                    session.commit()
        a_clean = _create_analysis(engine, _mapping_analysis_specs())
        ms_clean = _gen_map(client, a_clean)
        assert ms_clean.status_code == 201, ms_clean.text
        r_inc = _confirm_map(client, ms_clean.json()["id"])
        expect_error(r_inc, 422, "mapping_review_incomplete")
        # (c) M3: non-draft confirm takes invalid_state_transition before profile_archived; draft
        # archived -> profile_archived
        p3 = _profile(client, "N04 m3")
        sk = _insert_skill(engine)
        rev = client.post(
            f"/api/v1/career-profiles/{p3['id']}/revisions",
            json=_revision_body(skill_ids=[sk]),
            headers={"Idempotency-Key": new_key()},
        )
        assert rev.status_code == 201, rev.text
        rid = rev.json()["id"]
        assert (
            client.post(
                f"/api/v1/career-profile-revisions/{rid}/confirm",
                json={},
                headers={"Idempotency-Key": new_key()},
            ).status_code
            == 200
        )
        analysis_id, _ = _create_active_mapping(client, engine)
        g1 = _gap(client, rid, analysis_id)
        assert g1.status_code == 201, g1.text
        gid1 = g1.json()["id"]
        assert _confirm_gap(client, gid1).status_code == 200
        g2 = _gap(client, rid, analysis_id)
        assert g2.status_code == 201, g2.text
        gid2 = g2.json()["id"]
        prof = client.get(f"/api/v1/career-profiles/{p3['id']}").json()
        assert (
            client.patch(
                f"/api/v1/career-profiles/{p3['id']}",
                json={"expected_updated_at": prof["updated_at"], "status": "archived"},
                headers={"Idempotency-Key": new_key()},
            ).status_code
            == 200
        )
        r_non_draft = _confirm_gap(client, gid1)
        expect_error(r_non_draft, 409, "invalid_state_transition")
        r_arch_draft = _confirm_gap(client, gid2)
        expect_error(r_arch_draft, 409, "profile_archived")
        note(
            "priorities",
            {
                "archived_invalid_field": 422,
                "archived_valid": 409,
                "anomaly_over_needs_review": 409,
                "needs_review_only": 422,
                "m3_non_draft_over_archived": 409,
                "m3_draft_archived": 409,
            },
        )


def test_d05_g04_n05_shared_error_codes_in_direct_and_m1_reference_context(engine: Engine) -> None:
    owner = _owner("n05")
    py_id = _skill_ids(engine)["programming.python"]
    with d05_client(engine, owner) as client:
        direct_skill = client.patch(
            f"/api/v1/skills/{uuid.uuid4()}",
            json={"name": "x"},
            headers={"Idempotency-Key": new_key()},
        )
        b_direct = expect_error(direct_skill, 404, "skill_not_found")
        p = _profile(client, "N05")
        ref_body = {
            "profile_skills": [
                {
                    "skill_id": str(uuid.uuid4()),
                    "evidence": [
                        {
                            "evidence_kind": "self_declaration",
                            "support_role": "primary",
                            "note": "x",
                        }
                    ],
                }
            ]
        }
        ref_skill = client.post(
            f"/api/v1/career-profiles/{p['id']}/revisions",
            json=ref_body,
            headers={"Idempotency-Key": new_key()},
        )
        b_ref = expect_error(ref_skill, 422, "skill_not_found")
        direct_evidence = client.get(f"/api/v1/evidence/{uuid.uuid4()}")
        assert direct_evidence.status_code in (404, 422), direct_evidence.text
        b_ev_direct = rpc(direct_evidence)
        assert b_ev_direct.get("code") in ("evidence_not_found", "validation_error"), b_ev_direct
        ev_body = {
            "profile_skills": [
                {
                    "skill_id": py_id,
                    "evidence": [
                        {
                            "evidence_kind": "engineering_evidence",
                            "support_role": "primary",
                            "engineering_evidence_id": str(uuid.uuid4()),
                        }
                    ],
                }
            ]
        }
        ref_ev = client.post(
            f"/api/v1/career-profiles/{p['id']}/revisions",
            json=ev_body,
            headers={"Idempotency-Key": new_key()},
        )
        b_ev_ref = expect_error(ref_ev, 422, "evidence_not_found")
        zh = json.loads(ZH_CN.read_text(encoding="utf-8"))["errors"]["codes"]
        assert zh["skill_not_found"] == "技能不存在或不可访问。"
        assert zh["evidence_not_found"] == "工程证据不存在或不可访问。"
        assert b_direct["message"] == b_ref["message"] == "Skill not found"
        assert direct_skill.status_code == 404 and ref_skill.status_code == 422
        probe = run_web_probe(
            {
                "ranges": [],
                "errors": [{"code": "skill_not_found"}, {"code": "evidence_not_found"}],
                "enums": [],
                "dates": [],
            }
        )
        assert probe["errors"][0]["title"] == zh["skill_not_found"]
        assert probe["errors"][1]["title"] == zh["evidence_not_found"]
        note(
            "skill_contexts", {"direct": [404, b_direct["code"]], "reference": [422, b_ref["code"]]}
        )
        note(
            "evidence_contexts",
            {
                "direct": [direct_evidence.status_code, b_ev_direct.get("code")],
                "reference": [422, b_ev_ref["code"]],
            },
        )
        note("d04_texts", [zh["skill_not_found"], zh["evidence_not_found"]])


def test_d05_g04_n06_error_details_whitelist_no_user_text_leak(
    engine: Engine, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    owner = _owner("n06")
    sentinel = f"SENTINEL_USER_TEXT_{uuid.uuid4().hex[:8]}"
    py_id = _skill_ids(engine)["programming.python"]
    with d05_client(engine, owner) as client:
        details_seen: dict[str, Any] = {}
        # 1) catalog conflict: two skills with the same sentinel name
        s1 = _create_skill(
            client,
            {
                "skill_key": f"d05.g04n06.a{uuid.uuid4().hex[:6]}",
                "name": sentinel,
                "category": "other",
                "aliases": [],
            },
        )
        assert s1.status_code == 201, s1.text
        payload2 = {
            "skill_key": f"d05.g04n06.b{uuid.uuid4().hex[:6]}",
            "name": sentinel,
            "category": "other",
            "aliases": [],
        }
        conflict = _create_skill(client, payload2)
        b = expect_error(conflict, 409, "catalog_conflict")
        assert sentinel not in conflict.text
        assert set(b.get("details", {})) <= DETAILS_WHITELIST
        details_seen["catalog_conflict"] = b.get("details")
        # 2) mapping catalog stale: details only whitelist hashes
        analysis_id = _create_analysis(engine, [{"name": sentinel + " req"}])
        gen = _gen_map(client, analysis_id)
        assert gen.status_code == 201, gen.text
        extra_skill = _new_skill_payload("d05.g04n06.extra")
        extra_skill["name"] = f"G04 N06 extra {uuid.uuid4().hex[:6]}"
        assert _create_skill(client, extra_skill).status_code == 201
        stale = _confirm_map(client, gen.json()["id"])
        b2 = expect_error(stale, 409, "catalog_snapshot_stale")
        assert set(b2["details"]) == {
            "expected_catalog_snapshot_hash",
            "current_catalog_snapshot_hash",
        }
        for v in b2["details"].values():
            assert isinstance(v, str) and len(v) == 64 and v == v.lower()
        assert sentinel not in stale.text
        details_seen["catalog_snapshot_stale"] = b2["details"]
        # 3) M1 skill_not_found with sentinel note -> no echo, no details leak
        p = _profile(client, "N06")
        rev_body = {
            "profile_skills": [
                {
                    "skill_id": str(uuid.uuid4()),
                    "evidence": [
                        {
                            "evidence_kind": "self_declaration",
                            "support_role": "primary",
                            "note": sentinel,
                        }
                    ],
                }
            ]
        }
        r3 = client.post(
            f"/api/v1/career-profiles/{p['id']}/revisions",
            json=rev_body,
            headers={"Idempotency-Key": new_key()},
        )
        b3 = expect_error(r3, 422, "skill_not_found")
        assert sentinel not in r3.text
        details_seen["revision_skill_not_found"] = b3.get("details")
        # 4) M1 validation error with sentinel -> unified validation_error without echo
        r4 = client.post(
            f"/api/v1/career-profiles/{p['id']}/revisions",
            json={
                "headline": sentinel,
                "education_records": [
                    {
                        "client_ref": "e",
                        "institution": "U",
                        "start_date": "2026-02-30",
                        "start_date_precision": "day",
                    }
                ],
            },
            headers={"Idempotency-Key": new_key()},
        )
        b4 = expect_error(r4, 422, "validation_error")
        assert sentinel not in r4.text
        details_seen["revision_validation_error"] = b4.get("details")
        # 5) M3 analysis_input_stale with changed_inputs whitelist
        from app.domain.p2.entities import EngineeringEvidence
        from app.domain.project.entities import Project

        with Session(engine) as session:
            project = Project(name="N06 P2 " + uuid.uuid4().hex[:6])
            session.add(project)
            session.flush()
            ev = EngineeringEvidence(
                project_id=project.id,
                source_type="user_uploaded",
                evidence_type="implementation",
                title="n06 synthetic",
                description="synthetic",
                source_reference="synthetic://n06",
                locator_json={},
                content_hash=None,
                verification_status="unverified",
                verification_json=None,
                created_by=None,
            )
            session.add(ev)
            session.commit()
            ev_id = str(ev.id)
        # new owner world where P2 state can change after gap generation
        rev_body5 = {
            "profile_skills": [
                {
                    "skill_id": py_id,
                    "self_assessed_theory_level": 3,
                    "self_assessed_practice_level": 3,
                    "evidence": [
                        {
                            "evidence_kind": "engineering_evidence",
                            "support_role": "primary",
                            "engineering_evidence_id": ev_id,
                        }
                    ],
                }
            ]
        }
        p5 = _profile(client, "N06 p2")
        rv = client.post(
            f"/api/v1/career-profiles/{p5['id']}/revisions",
            json=rev_body5,
            headers={"Idempotency-Key": new_key()},
        )
        assert rv.status_code == 201, rv.text
        rid5 = rv.json()["id"]
        assert (
            client.post(
                f"/api/v1/career-profile-revisions/{rid5}/confirm",
                json={},
                headers={"Idempotency-Key": new_key()},
            ).status_code
            == 200
        )
        # fresh active mapping guaranteed to match the current catalog
        analysis5 = _create_analysis(engine, _mapping_specs())
        m5 = _gen_map(client, analysis5)
        assert m5.status_code == 201, m5.text
        assert _confirm_map(client, m5.json()["id"], key=new_key()).status_code == 200
        g5 = _gap(client, rid5, analysis5)
        assert g5.status_code == 201, g5.text
        with engine.begin() as conn:
            conn.execute(
                text(
                    "UPDATE engineering_evidence SET verification_status = 'rejected' WHERE id = "
                    ":id"
                ),
                {"id": uuid.UUID(ev_id)},
            )
        stale3 = _confirm_gap(client, g5.json()["id"])
        b5 = expect_error(stale3, 409, "analysis_input_stale")
        assert b5["details"] == {"changed_inputs": ["p2_reference_states"]}, b5
        assert sentinel not in stale3.text
        details_seen["analysis_input_stale"] = b5["details"]
        # all observed details keys are whitelisted; logs never contain the sentinel
        for details in details_seen.values():
            if details:
                assert set(details) <= DETAILS_WHITELIST, details
                for value in details.get("changed_inputs", []):
                    assert value in {
                        "profile_revision_status",
                        "jd_analysis_status",
                        "mapping_version",
                        "p2_reference_states",
                        "jd_analysis_content_digest",
                        "rule_version",
                        "gap_consumer_version",
                    }
        for entry in details_seen.values():
            assert sentinel not in json.dumps(entry or {}, ensure_ascii=False)
        assert sentinel not in caplog.text
        note(
            "details_keys",
            {k: sorted((v or {}).keys()) for k, v in details_seen.items()},
            "sentinel_leaked",
            False,
        )


def test_d05_g04_n07_m2_review_response_ledger_and_privacy(
    engine: Engine, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    owner = _owner("n07")
    sentinel = f"SENTINEL_REVIEW_NOTE_{uuid.uuid4().hex[:8]}"
    with d05_client(engine, owner) as client:
        analysis_id = _create_analysis(engine, _mapping_specs())
        ms = _gen_map(client, analysis_id).json()
        set_id = ms["id"]
        rows = client.get(f"/api/v1/skill-mapping-sets/{set_id}?limit=200").json()["rows"]
        target = next(r for r in rows if r["mapping_status"] == "unmapped")
        py_id = _skill_ids(engine)["programming.python"]
        key = new_key()
        body = {"action": "select", "skill_ids": [py_id], "note": sentinel}
        resp = _review(client, set_id, target["id"], body, key)
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert set(data) == {"rows", "summary"}
        assert sentinel in json.dumps(data, ensure_ascii=False)
        assert data["rows"][0]["review_note"] == sentinel
        replay = _review(client, set_id, target["id"], body, key)
        assert replay.status_code == 200 and replay.json() == data
        rows_ledger = _ledger(engine, key)
        assert len(rows_ledger) == 1
        assert rows_ledger[0].response_json == data
        # other write endpoints only store their summary ledgers (no review_note); use a non-catalog
        # write so the snapshot stays fresh
        k2 = new_key()
        created = client.post(
            "/api/v1/career-profiles",
            json={"title": "N07 other write"},
            headers={"Idempotency-Key": k2},
        )
        assert created.status_code == 201
        other = _ledger(engine, k2)[0]
        assert set(other.response_json) == {"id", "title", "status", "created_at", "updated_at"}
        assert sentinel not in json.dumps(other.response_json, ensure_ascii=False)
        # error responses for review do not echo the note
        err = _review(
            client, set_id, target["id"], {"action": "bogus", "note": sentinel}, new_key()
        )
        expect_error(err, 422, "validation_error")
        assert sentinel not in err.text
        # confirm mapping then gap: response and ledger of gap generate are summary only
        assert _confirm_map(client, set_id).status_code == 200
        p = _profile(client, "N07")
        sk = _skill_ids(engine)["programming.python"]
        rev = client.post(
            f"/api/v1/career-profiles/{p['id']}/revisions",
            json=_revision_body(skill_ids=[sk]),
            headers={"Idempotency-Key": new_key()},
        )
        assert rev.status_code == 201, rev.text
        rid = rev.json()["id"]
        assert (
            client.post(
                f"/api/v1/career-profile-revisions/{rid}/confirm",
                json={},
                headers={"Idempotency-Key": new_key()},
            ).status_code
            == 200
        )
        g = _gap(client, rid, analysis_id)
        if g.status_code == 409:
            # catalog may have drifted (extra skills inserted by other nodes); regenerate mapping
            # for this analysis and retry
            m_new = _gen_map(client, analysis_id)
            assert m_new.status_code == 201, m_new.text
            assert _confirm_map(client, m_new.json()["id"], key=new_key()).status_code == 200
            g = _gap(client, rid, analysis_id)
        assert g.status_code == 201, g.text
        assert sentinel not in g.text
        note(
            "review_response_has_note",
            True,
            "replay_identical",
            True,
            "other_ledger_summary_only",
            True,
            "errors_no_echo",
            True,
            "gap_response_no_note",
            True,
        )
        assert sentinel not in caplog.text


def test_d05_g04_n08_review_note_allowed_paths_and_retention_matrix(
    engine: Engine, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    owner = _owner("n08")
    sentinel = f"SENTINEL_REJNOTE_{uuid.uuid4().hex[:8]}"
    with d05_client(engine, owner) as client:
        rows_in = _mapping_analysis_specs()
        analysis_id = _create_analysis(engine, rows_in)
        ms = _gen_map(client, analysis_id)
        assert ms.status_code == 201, ms.text
        set_id = ms.json()["id"]
        rows = client.get(f"/api/v1/skill-mapping-sets/{set_id}?limit=200").json()["rows"]
        # resolve all needs_review rows: reject ambiguous ones (one with sentinel note), approve
        # mapped ones
        rejected_for_note = False
        for row in rows:
            if row["review_status"] != "needs_review":
                continue
            if row["mapping_status"] == "ambiguous":
                body: dict[str, Any] = {"action": "reject"}
                if not rejected_for_note:
                    body["note"] = sentinel
                    rejected_for_note = True
                rr = _review(client, set_id, row["id"], body)
                assert rr.status_code == 200, rr.text
            else:
                rr = _review(client, set_id, row["id"], {"action": "approve"})
                assert rr.status_code == 200, rr.text
        assert rejected_for_note, "expected an ambiguous needs_review row"
        conf = _confirm_map(client, set_id)
        assert conf.status_code == 200, conf.text
        # M1 / M3 chain (seed skill so the active catalog stays unchanged after mapping confirm)
        p = _profile(client, "N08 matrix")
        sk = _skill_ids(engine)["programming.python"]
        k_rev = new_key()
        rev = client.post(
            f"/api/v1/career-profiles/{p['id']}/revisions",
            json=_revision_body(skill_ids=[sk]),
            headers={"Idempotency-Key": k_rev},
        )
        assert rev.status_code == 201, rev.text
        rid = rev.json()["id"]
        # mapping set was confirmed before this revision; catalog unchanged afterwards -> gap
        # generation ok
        k_conf = new_key()
        assert (
            client.post(
                f"/api/v1/career-profile-revisions/{rid}/confirm",
                json={},
                headers={"Idempotency-Key": k_conf},
            ).status_code
            == 200
        )
        k_gap = new_key()
        g = _gap(client, rid, analysis_id, k_gap)
        assert g.status_code == 201, g.text
        gid = g.json()["id"]
        k_gconf = new_key()
        gconf = _confirm_gap(client, gid, key=k_gconf)
        assert gconf.status_code == 200, gconf.text
        # allowed paths: M2-08 rows, M2-09 response/replay (checked in N07), M3-07 full snapshot,
        # M3-05 include_rejected_history=true
        m2_detail = client.get(f"/api/v1/skill-mapping-sets/{set_id}?limit=200")
        assert sentinel in m2_detail.text, "M2-08 rows must expose review_note"
        snap = client.get(f"/api/v1/gap-analyses/{gid}/snapshot")
        assert sentinel in snap.text, "M3-07 full snapshot must keep rejected review_note"
        items_hist = client.get(
            f"/api/v1/gap-analyses/{gid}/items?include_rejected_history=true&limit=200"
        )
        assert items_hist.status_code == 200
        assert sentinel in items_hist.text, (
            "M3-05 include_rejected_history=true must expose rejected_candidates"
        )
        items_plain = client.get(f"/api/v1/gap-analyses/{gid}/items?limit=200")
        assert sentinel not in items_plain.text
        # forbidden paths: M3 summary/list reads, M1/M3 write responses and ledgers, logs, errors,
        # D04 text
        assert sentinel not in client.get(f"/api/v1/gap-analyses/{gid}").text
        lst = client.get("/api/v1/gap-analyses?limit=200")
        assert lst.status_code == 200 and sentinel not in lst.text
        assert (
            sentinel not in rev.text
            and sentinel not in client.get(f"/api/v1/career-profile-revisions/{rid}").text
        )
        assert sentinel not in g.text and sentinel not in gconf.text
        for key in (k_rev, k_conf, k_gap, k_gconf):
            for row in _ledger(engine, key):
                assert sentinel not in json.dumps(row.response_json, ensure_ascii=False), (
                    row.operation
                )
        # error message/details for an invalid transition on the now-active mapping set
        err = _confirm_map(client, set_id)
        assert err.status_code == 409
        assert sentinel not in err.text
        zh_raw = ZH_CN.read_text(encoding="utf-8")
        assert sentinel not in zh_raw
        assert sentinel not in caplog.text
        # owner clear scope (D05 10.8): inside a rolled-back transaction
        from tests.test_p3_g07_lifecycle_drill import _clear_owner_p3

        conn = engine.connect()
        trans = conn.begin()
        try:
            deleted = _clear_owner_p3(conn, owner)
            assert deleted["career_profiles"] >= 1 and deleted["gap_analyses"] >= 1, deleted
            owner_profiles = conn.execute(
                text("SELECT count(*) FROM career_profiles WHERE owner_id = :o"), {"o": owner}
            ).scalar_one()
            owner_gaps = conn.execute(
                text(
                    "SELECT count(*) FROM gap_analyses g JOIN career_profile_revisions r ON r.id = "
                    "g.career_profile_revision_id JOIN career_profiles p ON p.id = r.profile_id "
                    "WHERE p.owner_id = :o"
                ),
                {"o": owner},
            ).scalar_one()
            assert owner_profiles == 0 and owner_gaps == 0
            # M2 shared data + M2-09 review ledger remain and still contain the review_note
            remaining_m2 = conn.execute(
                text(
                    "SELECT count(*) FROM jd_requirement_skill_mappings WHERE mapping_set_id = :s "
                    "AND review_note = :n"
                ),
                {"s": uuid.UUID(set_id), "n": sentinel},
            ).scalar_one()
            assert remaining_m2 >= 1
            remaining_ledger = conn.execute(
                text(
                    "SELECT count(*) FROM idempotency_records WHERE operation LIKE "
                    "'skill_mappings.review:%' AND response_json::text LIKE :pat"
                ),
                {"pat": f"%{sentinel}%"},
            ).scalar_one()
            assert remaining_ledger >= 1
            # M3 snapshot copy is gone with the owner M3 graph
            remaining_gap = conn.execute(
                text("SELECT count(*) FROM gap_analyses WHERE id = :g"), {"g": uuid.UUID(gid)}
            ).scalar_one()
            assert remaining_gap == 0
        finally:
            trans.rollback()
            conn.close()
        # after rollback the data is intact
        assert client.get(f"/api/v1/gap-analyses/{gid}/snapshot").status_code == 200
        note(
            "allowed_paths",
            ["m2_08_rows", "m2_09_review", "m3_07_snapshot", "m3_05_include_rejected_history"],
            "forbidden_paths_clean",
            True,
            "clear_scope_keeps_m2_rows_and_review_ledger",
            True,
        )


def test_d05_g04_n09_a12_unique_exception_matrix(engine: Engine) -> None:
    owner = _owner("n09")
    with d05_client(engine, owner) as client:
        # enumerate every P3 write route from the OpenAPI document.
        # ADR-MVP-001 adds one separate manual-JD confirm route under the same
        # /api/v1/jd-analyses prefix; its idempotent write contract is covered
        # by tests/test_mvp_jd_core_api.py, so this legacy P3-Frozen matrix
        # keeps its original 13 routes and asserts the MVP route separately.
        mvp_confirm_route = ("POST", "/api/v1/jd-analyses/{analysis_id}/confirm")
        paths = client.get("/openapi.json").json()["paths"]
        assert "post" in {m.lower() for m in paths["/api/v1/jd-analyses/{analysis_id}/confirm"]}
        p3_write = []
        for path, ops in paths.items():
            if not (
                path.startswith("/api/v1/career-profiles")
                or path.startswith("/api/v1/career-profile-revisions")
                or path.startswith("/api/v1/skills")
                or path.startswith("/api/v1/jd-analyses")
                or path.startswith("/api/v1/skill-mapping-sets")
                or path.startswith("/api/v1/gap-analyses")
            ):
                continue
            for method in ops:
                if method.upper() in ("POST", "PATCH"):
                    route = (method.upper(), path)
                    if route == mvp_confirm_route:
                        continue
                    p3_write.append(route)
        assert len(p3_write) == 13, p3_write
        matrix = _exercise_all_writes(engine, client)
        step_names = {s["name"] for s in matrix["steps"]}
        assert len(step_names) == 13
        # every route is covered by the matrix (map by method suffix + path segment shape)
        summarised = [s for s in matrix["steps"] if s["name"] != "m2_09_review_row"]
        for step in summarised:
            body = step["body"]
            assert (
                "rows" not in body and "items" not in body and "input_snapshot_json" not in body
            ), step["name"]
            if step["name"] in (
                "m2_02_create_skill",
                "m2_03_patch_skill",
                "m2_04_deprecate_skill",
                "m2_05_restore_skill",
            ):
                assert set(body) == SKILL_SUMMARY_KEYS, step["name"]
            rows = _ledger(engine, step["key"])
            assert len(rows) == 1 and rows[0].response_json == body, step["name"]
        review = next(s for s in matrix["steps"] if s["name"] == "m2_09_review_row")
        assert set(review["body"]) == {"rows", "summary"}
        assert _ledger(engine, review["key"])[0].response_json == review["body"]
        # no other write endpoint returns full/non-summary DTOs
        [
            k
            for k in (
                "rows",
                "items",
                "recommendations",
                "input_snapshot_json",
                "input_snapshot",
                "input_fingerprint",
            )
        ]
        non_summary = []
        for step in matrix["steps"]:
            if step["name"] == "m2_09_review_row":
                continue
            body = step["body"]
            if (
                "rows" in body
                or "items" in body
                or "recommendations" in body
                or "input_snapshot_json" in body
            ):
                non_summary.append(step["name"])
        assert non_summary == [], non_summary
        assert len(p3_write) == len(matrix["steps"])
        note(
            "openapi_write_routes",
            len(p3_write),
            "exercise_steps",
            len(matrix["steps"]),
            "only_exception",
            "m2_09_review_row",
        )


def test_d05_g04_b01_length_range_boundaries(engine: Engine) -> None:
    owner = _owner("b01")
    with d05_client(engine, owner) as client:
        results: dict[str, Any] = {}
        results["title_1"] = client.post(
            "/api/v1/career-profiles", json={"title": "T"}, headers={"Idempotency-Key": new_key()}
        ).status_code
        p200 = client.post(
            "/api/v1/career-profiles",
            json={"title": "T" * 200},
            headers={"Idempotency-Key": new_key()},
        )
        results["title_200"] = p200.status_code
        results["title_201"] = client.post(
            "/api/v1/career-profiles",
            json={"title": "T" * 201},
            headers={"Idempotency-Key": new_key()},
        ).status_code
        results["title_blank"] = client.post(
            "/api/v1/career-profiles", json={"title": "   "}, headers={"Idempotency-Key": new_key()}
        ).status_code
        assert [
            results["title_1"],
            results["title_200"],
            results["title_201"],
            results["title_blank"],
        ] == [201, 201, 422, 422]
        # skill_key regex & aliases count
        good = _new_skill_payload("d05.b01.valid")
        good["aliases"] = [f"Alias B01 {i} {uuid.uuid4().hex[:4]}" for i in range(20)]
        r_ok = _create_skill(client, good)
        results["aliases_20"] = r_ok.status_code
        bad_alias = _new_skill_payload("d05.b01.alias")
        bad_alias["aliases"] = [f"Alias B01 x{i} {uuid.uuid4().hex[:4]}" for i in range(21)]
        results["aliases_21"] = _create_skill(client, bad_alias).status_code
        bad_key = _new_skill_payload("d05.b01.bad")
        bad_key["skill_key"] = "Bad Key!"
        results["skill_key_invalid"] = _create_skill(client, bad_key).status_code
        results["skill_key_valid"] = _create_skill(client, _new_skill_payload("a")).status_code
        assert results["aliases_20"] == 201 and results["aliases_21"] == 422
        assert results["skill_key_invalid"] == 422 and results["skill_key_valid"] == 201
        # list limits/offset
        results["limit_200"] = client.get("/api/v1/career-profiles?limit=200").status_code
        results["limit_201"] = client.get("/api/v1/career-profiles?limit=201").status_code
        results["offset_0"] = client.get("/api/v1/career-profiles?offset=0").status_code
        results["offset_neg"] = client.get("/api/v1/career-profiles?offset=-1").status_code
        assert [
            results["limit_200"],
            results["limit_201"],
            results["offset_0"],
            results["offset_neg"],
        ] == [200, 422, 200, 422]
        # review note 500 ok / 501 rejected (needs a needs_review row)
        analysis_id = _create_analysis(engine, _mapping_analysis_specs())
        ms = _gen_map(client, analysis_id)
        assert ms.status_code == 201, ms.text
        rows = client.get(f"/api/v1/skill-mapping-sets/{ms.json()['id']}?limit=200").json()["rows"]
        review_row = next(r for r in rows if r["review_status"] == "needs_review")
        too_long = _review(
            client, ms.json()["id"], review_row["id"], {"action": "reject", "note": "x" * 501}
        )
        results["note_501"] = too_long.status_code
        assert too_long.status_code == 422
        ok_note = _review(
            client, ms.json()["id"], review_row["id"], {"action": "reject", "note": "x" * 500}
        )
        results["note_500"] = ok_note.status_code
        assert ok_note.status_code == 200, ok_note.text
        # version token / version field boundaries
        p = p200.json()
        stale = client.patch(
            f"/api/v1/career-profiles/{p['id']}",
            json={"expected_updated_at": "2000-01-01T00:00:00+00:00", "title": "v"},
            headers={"Idempotency-Key": new_key()},
        )
        results["stale_token"] = stale.status_code
        assert stale.status_code == 409 and stale.json()["code"] == "version_conflict"
        extra_version = client.patch(
            f"/api/v1/career-profiles/{p['id']}",
            json={"expected_updated_at": p["updated_at"], "title": "v", "version": 1},
            headers={"Idempotency-Key": new_key()},
        )
        results["extra_version_field"] = extra_version.status_code
        assert extra_version.status_code == 422
        note("boundaries", results)


def test_d05_g04_i01_frontend_consumes_p3_error_codes(engine: Engine) -> None:
    zh = json.loads(ZH_CN.read_text(encoding="utf-8"))["errors"]
    codes = zh["codes"]
    probe = run_web_probe(
        {
            "ranges": [],
            "errors": [
                {"code": "validation_error", "status": 422},
                {"code": "mapping_catalog_stale", "status": 409},
                {"code": "analysis_integrity_error", "status": 422},
                {"code": "future_unknown_code", "status": 400},
                {"code": "../illegal code!", "status": 400},
                {"code": "http_404", "status": 404},
                {"code": "http_999", "status": 999},
            ],
            "errorsExtra": [
                {"kind": "timeout", "name": "TimeoutError"},
                {"kind": "timeout", "name": "AbortError"},
                {"kind": "network"},
                {"kind": "unexpected"},
            ],
            "enums": [],
            "dates": [],
        }
    )
    displays = probe["errors"]
    for i, code in enumerate(
        ["validation_error", "mapping_catalog_stale", "analysis_integrity_error"]
    ):
        assert displays[i]["title"] == codes[code]
    expected_unknown = zh["unknownWithCode"].replace("{code}", "future_unknown_code")
    assert displays[3]["title"] == expected_unknown
    assert displays[4]["title"] == zh["unknown"]
    expected_http = zh["httpStatus"].replace("{status}", "404")
    assert displays[5]["title"] == expected_http
    assert displays[6]["title"] == zh["unknownWithCode"].replace("{code}", "http_999")
    assert displays[7]["title"] == zh["timeout"]
    assert displays[8]["title"] == zh["timeout"]
    assert displays[9]["title"] == zh["network"]
    assert displays[10]["title"] == zh["unexpected"]
    for d in displays:
        assert "BACKEND_MESSAGE_SENTINEL_NEVER_SHOWN" not in json.dumps(d, ensure_ascii=False)
        assert d["title"] != "BACKEND_MESSAGE_SENTINEL_NEVER_SHOWN"
    note(
        "known",
        displays[0]["title"],
        "unknown",
        displays[3]["title"],
        "illegal",
        displays[4]["title"],
        "http",
        displays[5]["title"],
    )


def test_d05_g04_i02_p1_p2_error_contract_regression(engine: Engine) -> None:
    owner = _owner("i02")
    with d05_client(engine, owner) as client:
        # P2 create project: frozen behavior (missing key -> 400 idempotency_key_required, not P3
        # 422 validation_error)
        r_missing = client.post("/api/v1/projects", json={"name": "G04 I02"})
        b_missing = expect_error(r_missing, 400, "idempotency_key_required")
        r_blank = client.post(
            "/api/v1/projects", json={"name": "G04 I02"}, headers={"Idempotency-Key": ""}
        )
        expect_error(r_blank, 400, "idempotency_key_required")
        key = new_key()
        created = client.post(
            "/api/v1/projects", json={"name": "G04 I02 project"}, headers={"Idempotency-Key": key}
        )
        assert created.status_code == 201, created.text
        project = created.json()
        replay = client.post(
            "/api/v1/projects", json={"name": "G04 I02 project"}, headers={"Idempotency-Key": key}
        )
        assert replay.status_code == created.status_code and replay.json() == project
        conflict = client.post(
            "/api/v1/projects", json={"name": "G04 I02 other"}, headers={"Idempotency-Key": key}
        )
        b_conflict = expect_error(conflict, 409, "idempotency_conflict")
        not_found = client.get(f"/api/v1/projects/{uuid.uuid4()}")
        b_404 = expect_error(not_found, 404, "project_not_found")
        bad_body = client.post(
            "/api/v1/projects", json={"name": ""}, headers={"Idempotency-Key": new_key()}
        )
        b_bad = expect_error(bad_body, 422, "validation_error")
        for body in (b_missing, b_conflict, b_404, b_bad):
            assert set(body) <= {"code", "message", "request_id", "details"}
            assert "detail" not in body
        ok_get = client.get(f"/api/v1/projects/{project['id']}")
        assert ok_get.status_code == 200
        note(
            "p2_missing_key",
            [400, b_missing["code"]],
            "p2_conflict",
            b_conflict["code"],
            "p2_not_found",
            [404, b_404["code"]],
            "p2_replay_ok",
            True,
        )
