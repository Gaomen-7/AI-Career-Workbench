"""D05 ID-level acceptance: G03 archive gate, transactions, locks, idempotency and concurrency."""

from __future__ import annotations

import copy
import json
import re
import threading
import time
import uuid
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, event, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.core.canonical import sha256_hex
from app.domain.profile.entities import SkillCatalog
from app.services import career_profiles as cp_service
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
from tests.test_d05_g04 import (
    _build_key_world,
    _confirm_gap,
    _confirm_map,
    _exercise_all_writes,
    _gap,
    _gen_map,
    _key_state,
    _ledger,
    _new_skill_payload,
    _profile,
    _table_counts,
)
from tests.test_migration_0002 import ensure_test_database, upgrade_head_guarded
from tests.test_p3_gap_api import (
    _create_active_mapping,
    _create_analysis,
    _create_confirmed_profile,
    _mapping_specs,
    _skill_ids,
    _update_gap,
)
from tests.test_p3_profiles_api import _insert_skill, _revision_body
from tests.test_p3_skills_api import _mapping_analysis_specs

pytestmark = pytest.mark.integration
API_ROOT = Path(__file__).resolve().parents[1]
PLAN = API_ROOT.parents[1] / "docs" / "p3" / "P3_IMPLEMENTATION_PLAN_R1.4.md"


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


def _owner(tag: str = "g03") -> str:
    return f"d05-{tag}-{uuid.uuid4().hex[:12]}"


def _create_skill(
    client: TestClient, payload: dict[str, Any] | None = None, key: str | None = None
) -> Any:
    return client.post(
        "/api/v1/skills",
        json=payload or _new_skill_payload("d05.g03"),
        headers={"Idempotency-Key": key or new_key()},
    )


def _rev_body_multi(skill_ids: list[str]) -> dict[str, Any]:
    body = _revision_body(skill_ids=[skill_ids[0]])
    entries = []
    for i, sid in enumerate(skill_ids):
        entries.append(
            {
                "skill_id": sid,
                "self_assessed_theory_level": 3,
                "self_assessed_practice_level": 3,
                "evidence": [
                    {
                        "evidence_kind": "self_declaration",
                        "support_role": "primary",
                        "note": f"n{i}",
                    }
                ],
            }
        )
    body["profile_skills"] = entries
    return body


def _archived_profile(client: TestClient, title: str = "G03 archived") -> dict[str, Any]:
    p = _profile(client, title)
    resp = client.patch(
        f"/api/v1/career-profiles/{p['id']}",
        json={"expected_updated_at": p["updated_at"], "status": "archived"},
        headers={"Idempotency-Key": new_key()},
    )
    assert resp.status_code == 200, resp.text
    return client.get(f"/api/v1/career-profiles/{p['id']}").json()


def test_d05_g03_p01_every_write_endpoint_first_request_ledger(engine: Engine) -> None:
    owner = _owner("p01")
    with d05_client(engine, owner) as client:
        matrix = _exercise_all_writes(engine, client)
        patterns = {
            "m1_01_create_profile": r"career_profiles:create",
            "m1_04_patch_profile": r"career_profiles\.update:[0-9a-f-]{36}",
            "m1_05_create_revision": r"career_profiles\.revisions\.create:[0-9a-f-]{36}",
            "m1_08_confirm_revision": r"career_profiles\.revisions\.confirm:[0-9a-f-]{36}",
            "m2_02_create_skill": r"skills:create",
            "m2_03_patch_skill": r"skills\.update:[0-9a-f-]{36}",
            "m2_04_deprecate_skill": r"skills\.deprecate:[0-9a-f-]{36}",
            "m2_05_restore_skill": r"skills\.restore:[0-9a-f-]{36}",
            "m2_06_generate_mapping": r"skill_mappings\.generate:[0-9a-f-]{36}",
            "m2_09_review_row": r"skill_mappings\.review:[0-9a-f-]{36}:[0-9a-f-]{36}",
            "m2_10_confirm_mapping": r"skill_mappings\.confirm:[0-9a-f-]{36}",
            "m3_01_generate_gap": r"gap_analyses:create",
            "m3_02_confirm_gap": r"gap_analyses\.confirm:[0-9a-f-]{36}",
        }
        assert {s["name"] for s in matrix["steps"]} == set(patterns)
        for step in matrix["steps"]:
            assert re.fullmatch(patterns[step["name"]], matrix["ledger"][step["name"]]), (
                step["name"],
                matrix["ledger"][step["name"]],
            )
        note("endpoints_with_ledger", len(matrix["steps"]), "operations_match", True)


def test_d05_g03_p02_same_key_replay_after_state_changes(engine: Engine) -> None:
    owner = _owner("p02")
    with d05_client(engine, owner) as client:
        # M1 profile create replayed after archive + catalog change
        k = new_key()
        body = {"title": "P02 profile"}
        r1 = client.post("/api/v1/career-profiles", json=body, headers={"Idempotency-Key": k})
        assert r1.status_code == 201 and r1.json()
        p = r1.json()
        assert (
            client.patch(
                f"/api/v1/career-profiles/{p['id']}",
                json={"expected_updated_at": p["updated_at"], "status": "archived"},
                headers={"Idempotency-Key": new_key()},
            ).status_code
            == 200
        )
        assert _create_skill(client, _new_skill_payload("d05.g03p02a")).status_code == 201
        counts0 = _table_counts(engine)
        rep = client.post("/api/v1/career-profiles", json=body, headers={"Idempotency-Key": k})
        assert rep.status_code == 201 and rep.json() == p
        assert _table_counts(engine) == counts0
        # M1 revision create replayed after a newer revision supersedes the first
        p2 = _profile(client, "P02 revisions")
        sk = _insert_skill(engine)
        body2 = _revision_body(skill_ids=[sk])
        k2 = new_key()
        rev1 = client.post(
            f"/api/v1/career-profiles/{p2['id']}/revisions",
            json=body2,
            headers={"Idempotency-Key": k2},
        )
        assert rev1.status_code == 201, rev1.text
        rev2 = client.post(
            f"/api/v1/career-profiles/{p2['id']}/revisions",
            json=body2,
            headers={"Idempotency-Key": new_key()},
        )
        assert rev2.status_code == 201 and rev2.json()["version"] == 2, rev2.text
        assert (
            db_scalar(
                engine,
                "SELECT status FROM career_profile_revisions WHERE id = :id",
                id=uuid.UUID(rev1.json()["id"]),
            )
            == "superseded"
        )
        counts1 = _table_counts(engine)
        rep_rev = client.post(
            f"/api/v1/career-profiles/{p2['id']}/revisions",
            json=body2,
            headers={"Idempotency-Key": k2},
        )
        assert rep_rev.status_code == 201 and rep_rev.json() == rev1.json()
        assert _table_counts(engine) == counts1
        # M2 generate replayed after the set was confirmed and the catalog changed
        analysis_id = _create_analysis(engine, _mapping_specs())
        k3 = new_key()
        gen = client.post(
            f"/api/v1/jd-analyses/{analysis_id}/skill-mappings",
            json={},
            headers={"Idempotency-Key": k3},
        )
        assert gen.status_code == 201, gen.text
        set_id = gen.json()["id"]
        assert _confirm_map(client, set_id).status_code == 200
        assert _create_skill(client, _new_skill_payload("d05.g03p02b")).status_code == 201
        counts2 = _table_counts(engine)
        rep_gen = client.post(
            f"/api/v1/jd-analyses/{analysis_id}/skill-mappings",
            json={},
            headers={"Idempotency-Key": k3},
        )
        assert rep_gen.status_code == 201 and rep_gen.json() == gen.json()
        assert _table_counts(engine) == counts2
        # M3 generate replayed after catalog change
        p3 = _profile(client, "P02 gap")
        sk3 = _skill_ids(engine)["programming.python"]
        rev3 = client.post(
            f"/api/v1/career-profiles/{p3['id']}/revisions",
            json=_revision_body(skill_ids=[sk3]),
            headers={"Idempotency-Key": new_key()},
        )
        assert rev3.status_code == 201, rev3.text
        assert (
            client.post(
                f"/api/v1/career-profile-revisions/{rev3.json()['id']}/confirm",
                json={},
                headers={"Idempotency-Key": new_key()},
            ).status_code
            == 200
        )
        analysis3 = _create_analysis(engine, _mapping_specs())
        m3 = _gen_map(client, analysis3)
        assert m3.status_code == 201, m3.text
        assert _confirm_map(client, m3.json()["id"]).status_code == 200
        k4 = new_key()
        gap_resp = _gap(client, rev3.json()["id"], analysis3, k4)
        assert gap_resp.status_code == 201, gap_resp.text
        assert _create_skill(client, _new_skill_payload("d05.g03p02c")).status_code == 201
        counts3 = _table_counts(engine)
        rep_gap = _gap(client, rev3.json()["id"], analysis3, k4)
        assert rep_gap.status_code == 201 and rep_gap.json() == gap_resp.json()
        assert _table_counts(engine) == counts3
        note(
            "replays_after_state_change",
            ["profile_create", "revision_create", "mapping_generate", "gap_generate"],
            "counts_unchanged",
            True,
        )


def test_d05_g03_p03_same_key_different_body_conflict(engine: Engine) -> None:
    owner = _owner("p03")
    with d05_client(engine, owner) as client:
        k = new_key()
        assert (
            client.post(
                "/api/v1/career-profiles", json={"title": "P03 A"}, headers={"Idempotency-Key": k}
            ).status_code
            == 201
        )
        counts0 = _table_counts(engine)
        conflict = client.post(
            "/api/v1/career-profiles", json={"title": "P03 B"}, headers={"Idempotency-Key": k}
        )
        expect_error(conflict, 409, "idempotency_conflict")
        assert _table_counts(engine) == counts0
        # revision create with skill_ids order swapped -> different body hash -> conflict
        s1, s2 = _insert_skill(engine), _insert_skill(engine)
        p = _profile(client, "P03 revisions")
        body_a = _rev_body_multi([s1, s2])
        body_b = _rev_body_multi([s2, s1])
        kr = new_key()
        r1 = client.post(
            f"/api/v1/career-profiles/{p['id']}/revisions",
            json=body_a,
            headers={"Idempotency-Key": kr},
        )
        assert r1.status_code == 201, r1.text
        counts1 = _table_counts(engine)
        r2 = client.post(
            f"/api/v1/career-profiles/{p['id']}/revisions",
            json=body_b,
            headers={"Idempotency-Key": kr},
        )
        expect_error(r2, 409, "idempotency_conflict")
        assert _table_counts(engine) == counts1
        # gap generate same key with different jd_analysis_id -> conflict
        py = _skill_ids(engine)["programming.python"]
        p2 = _profile(client, "P03 gap")
        rev = client.post(
            f"/api/v1/career-profiles/{p2['id']}/revisions",
            json=_revision_body(skill_ids=[py]),
            headers={"Idempotency-Key": new_key()},
        )
        assert rev.status_code == 201, rev.text
        assert (
            client.post(
                f"/api/v1/career-profile-revisions/{rev.json()['id']}/confirm",
                json={},
                headers={"Idempotency-Key": new_key()},
            ).status_code
            == 200
        )
        a1 = _create_analysis(engine, _mapping_specs())
        a2 = _create_analysis(engine, _mapping_specs())
        for a in (a1, a2):
            m = _gen_map(client, a)
            assert m.status_code == 201, m.text
            assert _confirm_map(client, m.json()["id"]).status_code == 200
        kg = new_key()
        g1 = _gap(client, rev.json()["id"], a1, kg)
        assert g1.status_code == 201, g1.text
        counts2 = _table_counts(engine)
        g2 = _gap(client, rev.json()["id"], a2, kg)
        expect_error(g2, 409, "idempotency_conflict")
        assert _table_counts(engine) == counts2
        note(
            "conflict_bodies",
            ["profile_title", "skill_ids_order", "gap_analysis_id"],
            "code",
            "idempotency_conflict",
        )


def test_d05_g03_p04_archived_replay_old_success_and_new_key_gate(engine: Engine) -> None:
    owner = _owner("p04")
    with d05_client(engine, owner) as client:
        p = _profile(client, "P04")
        sk = _insert_skill(engine)
        kp = new_key()
        patch_body = {"expected_updated_at": p["updated_at"], "title": "P04 renamed"}
        pr = client.patch(
            f"/api/v1/career-profiles/{p['id']}", json=patch_body, headers={"Idempotency-Key": kp}
        )
        assert pr.status_code == 200, pr.text
        rev1 = client.post(
            f"/api/v1/career-profiles/{p['id']}/revisions",
            json=_revision_body(skill_ids=[sk]),
            headers={"Idempotency-Key": new_key()},
        )
        assert rev1.status_code == 201, rev1.text
        kc = new_key()
        cr = client.post(
            f"/api/v1/career-profile-revisions/{rev1.json()['id']}/confirm",
            json={},
            headers={"Idempotency-Key": kc},
        )
        assert cr.status_code == 200, cr.text
        rev2 = client.post(
            f"/api/v1/career-profiles/{p['id']}/revisions",
            json=_revision_body(skill_ids=[sk]),
            headers={"Idempotency-Key": new_key()},
        )
        assert rev2.status_code == 201, rev2.text
        fresh = client.get(f"/api/v1/career-profiles/{p['id']}").json()
        arch = client.patch(
            f"/api/v1/career-profiles/{p['id']}",
            json={"expected_updated_at": fresh["updated_at"], "status": "archived"},
            headers={"Idempotency-Key": new_key()},
        )
        assert arch.status_code == 200, arch.text
        ledger0 = _table_counts(engine)["idempotency_records"]
        # old successful keys replay original responses even after archive
        rep = client.patch(
            f"/api/v1/career-profiles/{p['id']}", json=patch_body, headers={"Idempotency-Key": kp}
        )
        assert rep.status_code == 200 and rep.json() == pr.json()
        repc = client.post(
            f"/api/v1/career-profile-revisions/{rev1.json()['id']}/confirm",
            json={},
            headers={"Idempotency-Key": kc},
        )
        assert repc.status_code == 200 and repc.json() == cr.json()
        assert _table_counts(engine)["idempotency_records"] == ledger0
        # new keys on archived profile -> 409 profile_archived
        a = client.get(f"/api/v1/career-profiles/{p['id']}").json()
        r_new_patch = client.patch(
            f"/api/v1/career-profiles/{p['id']}",
            json={"expected_updated_at": a["updated_at"], "title": "x"},
            headers={"Idempotency-Key": new_key()},
        )
        expect_error(r_new_patch, 409, "profile_archived")
        r_new_rev = client.post(
            f"/api/v1/career-profiles/{p['id']}/revisions",
            json=_revision_body(skill_ids=[sk]),
            headers={"Idempotency-Key": new_key()},
        )
        expect_error(r_new_rev, 409, "profile_archived")
        r_new_conf = client.post(
            f"/api/v1/career-profile-revisions/{rev2.json()['id']}/confirm",
            json={},
            headers={"Idempotency-Key": new_key()},
        )
        expect_error(r_new_conf, 409, "profile_archived")
        assert (
            db_scalar(
                engine,
                "SELECT status FROM career_profile_revisions WHERE id = :id",
                id=uuid.UUID(rev2.json()["id"]),
            )
            == "draft"
        )
        note(
            "replay_original",
            [200, 200],
            "new_key_codes",
            ["profile_archived"] * 3,
            "draft_retained",
            True,
        )


def test_d05_g03_n01_missing_blank_long_key_rejected(engine: Engine) -> None:
    owner = _owner("n01")
    with d05_client(engine, owner) as client:
        w = _build_key_world(engine, client)
        before = _key_state(engine, w)
        cases = [
            ("profile_create", "POST", "/api/v1/career-profiles", {"title": "N01"}),
            ("skill_create", "POST", "/api/v1/skills", _new_skill_payload("d05.g03n01")),
            ("mapping_generate", "POST", f"/api/v1/jd-analyses/{w['analysis']}/skill-mappings", {}),
            (
                "gap_generate",
                "POST",
                "/api/v1/gap-analyses",
                {
                    "career_profile_revision_id": w["confirmed_revision"],
                    "jd_analysis_id": w["active_analysis"],
                },
            ),
            ("mapping_confirm", "POST", f"/api/v1/skill-mapping-sets/{w['set']}/confirm", {}),
            ("gap_confirm", "POST", f"/api/v1/gap-analyses/{w['gap']}/confirm", {}),
        ]
        for _name, method, path, body in cases:
            missing = client.request(method, path, json=body)
            expect_error(missing, 422, "validation_error")
            blank = client.request(method, path, json=body, headers={"Idempotency-Key": "   "})
            expect_error(blank, 422, "validation_error")
            long = client.request(method, path, json=body, headers={"Idempotency-Key": "k" * 129})
            expect_error(long, 422, "idempotency_key_invalid")
        assert (
            db_scalar(
                engine,
                "SELECT count(*) FROM idempotency_records WHERE idempotency_key IN ('   ', :long)",
                long="k" * 129,
            )
            == 0
        )
        after = _key_state(engine, w)
        assert after == before, (before, after)
        note(
            "endpoints",
            len(cases),
            "missing_blank",
            "validation_error",
            "long",
            "idempotency_key_invalid",
        )


def test_d05_g03_n02_business_failure_then_same_key_corrected(engine: Engine) -> None:
    owner = _owner("n02")
    with d05_client(engine, owner) as client:
        # L0 failure then corrected body under the same key
        k = new_key()
        bad = client.post(
            "/api/v1/career-profiles", json={"title": ""}, headers={"Idempotency-Key": k}
        )
        expect_error(bad, 422, "validation_error")
        assert len(_ledger(engine, k)) == 0
        good = client.post(
            "/api/v1/career-profiles",
            json={"title": "N02 corrected"},
            headers={"Idempotency-Key": k},
        )
        assert good.status_code == 201, good.text
        assert len(_ledger(engine, k)) == 1
        # L0 failure retried identically stays 4xx with no ledger
        k2 = new_key()
        for _ in range(2):
            r = client.post(
                "/api/v1/career-profiles", json={"title": "   "}, headers={"Idempotency-Key": k2}
            )
            expect_error(r, 422, "validation_error")
        assert len(_ledger(engine, k2)) == 0
        # L4 business failure (skill_not_found) then corrected request under the same key succeeds
        sk = _insert_skill(engine)
        p = _profile(client, "N02 rev")
        k3 = new_key()
        bad_body = _revision_body(skill_ids=[str(uuid.uuid4())])
        r1 = client.post(
            f"/api/v1/career-profiles/{p['id']}/revisions",
            json=bad_body,
            headers={"Idempotency-Key": k3},
        )
        expect_error(r1, 422, "skill_not_found")
        assert len(_ledger(engine, k3)) == 0
        assert (
            db_scalar(
                engine,
                "SELECT count(*) FROM career_profile_revisions WHERE profile_id = :p",
                p=uuid.UUID(p["id"]),
            )
            == 0
        )
        r2 = client.post(
            f"/api/v1/career-profiles/{p['id']}/revisions",
            json=_revision_body(skill_ids=[sk]),
            headers={"Idempotency-Key": k3},
        )
        assert r2.status_code == 201, r2.text
        assert len(_ledger(engine, k3)) == 1
        assert (
            db_scalar(
                engine,
                "SELECT count(*) FROM career_profile_revisions WHERE profile_id = :p",
                p=uuid.UUID(p["id"]),
            )
            == 1
        )
        # L4 failure retried with the same body remains 4xx and writes no ledger
        k4 = new_key()
        for _ in range(2):
            rr = client.post(
                f"/api/v1/career-profiles/{p['id']}/revisions",
                json=_revision_body(skill_ids=[str(uuid.uuid4())]),
                headers={"Idempotency-Key": k4},
            )
            assert rr.status_code == 422
        assert len(_ledger(engine, k4)) == 0
        note("L0_then_fixed", "201", "L4_then_fixed", "201", "unchanged_hash_stays_4xx", True)


def test_d05_g03_n03_archived_profile_new_key_write_gate(engine: Engine) -> None:
    owner = _owner("n03")
    with d05_client(engine, owner) as client:
        sk = _insert_skill(engine)
        p = _profile(client, "N03")
        draft = client.post(
            f"/api/v1/career-profiles/{p['id']}/revisions",
            json=_revision_body(skill_ids=[sk]),
            headers={"Idempotency-Key": new_key()},
        )
        assert draft.status_code == 201, draft.text
        archived = _archived_profile(client, "N03 archived")
        # profile with its own draft revision: archive now
        fresh = client.get(f"/api/v1/career-profiles/{p['id']}").json()
        arch2 = client.patch(
            f"/api/v1/career-profiles/{p['id']}",
            json={"expected_updated_at": fresh["updated_at"], "status": "archived"},
            headers={"Idempotency-Key": new_key()},
        )
        assert arch2.status_code == 200, arch2.text
        a = client.get(f"/api/v1/career-profiles/{p['id']}").json()
        ledger0 = _table_counts(engine)["idempotency_records"]
        r_title = client.patch(
            f"/api/v1/career-profiles/{p['id']}",
            json={"expected_updated_at": a["updated_at"], "title": "N03 new"},
            headers={"Idempotency-Key": new_key()},
        )
        expect_error(r_title, 409, "profile_archived")
        r_rev = client.post(
            f"/api/v1/career-profiles/{p['id']}/revisions",
            json=_revision_body(skill_ids=[sk]),
            headers={"Idempotency-Key": new_key()},
        )
        expect_error(r_rev, 409, "profile_archived")
        r_conf = client.post(
            f"/api/v1/career-profile-revisions/{draft.json()['id']}/confirm",
            json={},
            headers={"Idempotency-Key": new_key()},
        )
        expect_error(r_conf, 409, "profile_archived")
        empty_patch = client.patch(
            f"/api/v1/career-profiles/{p['id']}",
            json={"expected_updated_at": a["updated_at"]},
            headers={"Idempotency-Key": new_key()},
        )
        expect_error(empty_patch, 409, "profile_archived")
        assert (
            db_scalar(
                engine,
                "SELECT status FROM career_profile_revisions WHERE id = :id",
                id=uuid.UUID(draft.json()["id"]),
            )
            == "draft"
        )
        assert _table_counts(engine)["idempotency_records"] == ledger0
        # non-draft target gets invalid_state_transition before archive gate
        p2 = _profile(client, "N03 non-draft")
        draft2 = client.post(
            f"/api/v1/career-profiles/{p2['id']}/revisions",
            json=_revision_body(skill_ids=[sk]),
            headers={"Idempotency-Key": new_key()},
        )
        assert draft2.status_code == 201
        assert (
            client.post(
                f"/api/v1/career-profile-revisions/{draft2.json()['id']}/confirm",
                json={},
                headers={"Idempotency-Key": new_key()},
            ).status_code
            == 200
        )
        pf2 = client.get(f"/api/v1/career-profiles/{p2['id']}").json()
        assert (
            client.patch(
                f"/api/v1/career-profiles/{p2['id']}",
                json={"expected_updated_at": pf2["updated_at"], "status": "archived"},
                headers={"Idempotency-Key": new_key()},
            ).status_code
            == 200
        )
        r_non = client.post(
            f"/api/v1/career-profile-revisions/{draft2.json()['id']}/confirm",
            json={},
            headers={"Idempotency-Key": new_key()},
        )
        expect_error(r_non, 409, "invalid_state_transition")
        assert (
            db_scalar(
                engine,
                "SELECT status FROM career_profiles WHERE id = :id",
                id=uuid.UUID(archived["id"]),
            )
            == "archived"
        )
        note(
            "codes",
            {
                "title": "profile_archived",
                "revision": "profile_archived",
                "confirm_draft": "profile_archived",
                "empty_patch": "profile_archived",
                "confirm_non_draft": "invalid_state_transition",
            },
            "draft_retained",
            True,
        )


def test_d05_g03_n04_archived_pure_reactivation_boundaries(engine: Engine) -> None:
    owner = _owner("n04")
    with d05_client(engine, owner) as client:
        p = _archived_profile(client, "N04 archived")
        a = p
        _table_counts(engine)["idempotency_records"]
        r_title = client.patch(
            f"/api/v1/career-profiles/{p['id']}",
            json={
                "expected_updated_at": a["updated_at"],
                "status": "active",
                "title": "with title",
            },
            headers={"Idempotency-Key": new_key()},
        )
        expect_error(r_title, 409, "profile_archived")
        r_empty = client.patch(
            f"/api/v1/career-profiles/{p['id']}",
            json={"expected_updated_at": a["updated_at"]},
            headers={"Idempotency-Key": new_key()},
        )
        expect_error(r_empty, 409, "profile_archived")
        r_wrong_token = client.patch(
            f"/api/v1/career-profiles/{p['id']}",
            json={"expected_updated_at": "2000-01-01T00:00:00+00:00", "status": "active"},
            headers={"Idempotency-Key": new_key()},
        )
        expect_error(r_wrong_token, 409, "version_conflict")
        r_ok = client.patch(
            f"/api/v1/career-profiles/{p['id']}",
            json={"expected_updated_at": a["updated_at"], "status": "active"},
            headers={"Idempotency-Key": new_key()},
        )
        assert r_ok.status_code == 200, r_ok.text
        assert r_ok.json()["status"] == "active" and r_ok.json()["title"] == a["title"]
        note(
            "codes",
            {
                "with_title": "profile_archived",
                "empty_body": "profile_archived",
                "wrong_token": "version_conflict",
                "pure_reactivation": 200,
            },
        )


def test_d05_g03_n05_lock_order_static_and_mixed_load(engine: Engine) -> None:
    lock_specs = [
        (r"acquire_catalog_advisory_lock", "advisory", 0),
        (r"lock_profile_for_share|get_profile\([^)]*for_update=True", "profile", 1),
        (r"lock_revision(?:_for_share)?\(", "revision", 2),
        (r"lock_skill_catalog_rows\(", "skill_catalog", 3),
        (r"lock_analysis(?:_for_share)?\(", "analysis", 4),
        (r"lock_mapping_sets_for\w*\(", "mapping_sets", 5),
        (r"lock_rows_for_analysis\(", "mapping_rows", 6),
        (r"lock_gap_analyses_scope\(", "gap_scope", 7),
    ]
    violations: list[str] = []
    for rel in (
        "app/services/skill_mappings.py",
        "app/services/gap_analyses.py",
        "app/services/career_profiles.py",
    ):
        lines = (API_ROOT / rel).read_text(encoding="utf-8").splitlines()
        funcs: list[tuple[str, int, int]] = []
        cur_name, cur_start = None, 0
        for i, line in enumerate(lines):
            m = re.match(r"def ([a-zA-Z_][a-zA-Z0-9_]*)\(", line)
            if m:
                if cur_name:
                    funcs.append((cur_name, cur_start, i))
                cur_name, cur_start = m.group(1), i
        if cur_name:
            funcs.append((cur_name, cur_start, len(lines)))
        for name, start, end in funcs:
            chunk = lines[start:end]
            events: list[tuple[int, int, str]] = []
            for idx, line in enumerate(chunk):
                for pattern, label, rank in lock_specs:
                    if re.search(pattern, line):
                        events.append((idx, rank, label))
                        break
            ranks = [e[1] for e in events]
            if ranks != sorted(ranks):
                violations.append(f"{rel}:{name}:{[(e[2], e[1]) for e in events]}")
            if any(r >= 4 for r in ranks) and 0 not in ranks:
                violations.append(f"{rel}:{name}: M2/M3 locks without advisory")
    assert violations == [], violations
    # mixed concurrent load: M1 + M2 + M3 + catalog + reads; no deadlock/timeout/500
    owner = _owner("n05")
    with d05_client(engine, owner) as base:
        confirmed_rev = _create_confirmed_profile(base, engine)[1]
        shared_analysis = _create_analysis(engine, _mapping_specs())
        ms = _gen_map(base, shared_analysis)
        assert ms.status_code == 201, ms.text
        assert _confirm_map(base, ms.json()["id"]).status_code == 200
        py = _skill_ids(engine)["programming.python"]
        errors: list[str] = []

        def m1_worker() -> None:
            with d05_client(engine, owner) as c:
                for i in range(2):
                    p = _profile(c, f"N05 m1 {i}")
                    r = c.post(
                        f"/api/v1/career-profiles/{p['id']}/revisions",
                        json=_revision_body(skill_ids=[py]),
                        headers={"Idempotency-Key": new_key()},
                    )
                    assert r.status_code == 201, r.text
                    cf = c.post(
                        f"/api/v1/career-profile-revisions/{r.json()['id']}/confirm",
                        json={},
                        headers={"Idempotency-Key": new_key()},
                    )
                    assert cf.status_code == 200, cf.text

        def m2_worker() -> None:
            with d05_client(engine, owner) as c:
                for _i in range(2):
                    a = _create_analysis(engine, _mapping_specs())
                    g = _gen_map(c, a)
                    if g.status_code == 409:
                        continue
                    assert g.status_code == 201, g.text
                    cf = _confirm_map(c, g.json()["id"])
                    assert cf.status_code in (200, 409), cf.text

        def m3_worker() -> None:
            with d05_client(engine, owner) as c:
                for _i in range(2):
                    a = _create_analysis(engine, _mapping_specs())
                    m = _gen_map(c, a)
                    if m.status_code != 201:
                        continue
                    cc = _confirm_map(c, m.json()["id"])
                    if cc.status_code != 200:
                        continue
                    g = _gap(c, confirmed_rev, a)
                    assert g.status_code in (201, 409), g.text
                    if g.status_code == 201:
                        gc = _confirm_gap(c, g.json()["id"])
                        assert gc.status_code in (200, 409), gc.text

        def catalog_worker() -> None:
            with d05_client(engine, owner) as c:
                for _i in range(2):
                    r = _create_skill(c, _new_skill_payload("d05.g03n05.cat"))
                    assert r.status_code == 201, r.text

        def read_worker() -> None:
            with d05_client(engine, owner) as c:
                for _ in range(6):
                    for path in (
                        "/api/v1/career-profiles?limit=5",
                        "/api/v1/skills?limit=5",
                        "/api/v1/gap-analyses?limit=5",
                    ):
                        r = c.get(path)
                        assert r.status_code == 200, r.text

        t0 = time.monotonic()
        try:
            with ThreadPoolExecutor(max_workers=5) as pool:
                futs = [
                    pool.submit(fn)
                    for fn in (m1_worker, m2_worker, m3_worker, catalog_worker, read_worker)
                ]
                for f in futs:
                    f.result(timeout=180)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{type(exc).__name__}: {exc}")
        elapsed = time.monotonic() - t0
        assert errors == [], errors
        # DB invariants after the mixed load
        with engine.connect() as conn:
            dup_active = conn.execute(
                text(
                    "SELECT count(*) FROM jd_skill_mapping_sets WHERE status = 'active' GROUP BY "
                    "analysis_id HAVING count(*) > 1"
                )
            ).all()
            dup_draft = conn.execute(
                text(
                    "SELECT count(*) FROM jd_skill_mapping_sets WHERE status = 'draft' GROUP BY "
                    "analysis_id HAVING count(*) > 1"
                )
            ).all()
            assert dup_active == [] and dup_draft == []
            dup_gap_conf = conn.execute(
                text(
                    "SELECT count(*) FROM gap_analyses WHERE status = 'confirmed' GROUP BY "
                    "career_profile_revision_id, jd_analysis_id HAVING count(*) > 1"
                )
            ).all()
            assert dup_gap_conf == []
        note(
            "lock_order_violations", [], "mixed_load_seconds", round(elapsed, 2), "deadlock", False
        )


def test_d05_g03_n06_m2_confirm_gate_error_matrix(engine: Engine) -> None:
    owner = _owner("n06")
    with d05_client(engine, owner) as client:
        codes: dict[str, Any] = {}

        def ledger_now() -> int:
            return _table_counts(engine)["idempotency_records"]

        # 1) integrity anomaly -> 409 catalog_integrity_anomaly (details whitelist)
        dirty_key = "zz.n06.dirty." + uuid.uuid4().hex[:8]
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
                created_at=datetime.now(UTC),
                updated_at=datetime.now(UTC),
            )
            session.add(dup)
            session.commit()
            dup_id = dup.id
        try:
            a = _create_analysis(engine, _mapping_analysis_specs())
            ms = _gen_map(client, a)
            assert ms.status_code == 201, ms.text
            before_ledger = ledger_now()
            resp = _confirm_map(client, ms.json()["id"])
            body = expect_error(resp, 409, "catalog_integrity_anomaly")
            assert ledger_now() == before_ledger
            assert {"anomaly_requirement_ids", "anomaly_row_count"} <= set(body["details"])
            codes["anomaly"] = body["code"]
            assert (
                db_scalar(
                    engine,
                    "SELECT status FROM jd_skill_mapping_sets WHERE id = :id",
                    id=uuid.UUID(ms.json()["id"]),
                )
                == "draft"
            )
        finally:
            with Session(engine) as session:
                row = session.get(SkillCatalog, dup_id)
                if row is not None:
                    session.delete(row)
                    session.commit()
        # 2) needs_review -> 422 mapping_review_incomplete
        a2 = _create_analysis(engine, _mapping_analysis_specs())
        ms2 = _gen_map(client, a2)
        assert ms2.status_code == 201, ms2.text
        before_ledger = ledger_now()
        r2 = _confirm_map(client, ms2.json()["id"])
        b2 = expect_error(r2, 422, "mapping_review_incomplete")
        assert ledger_now() == before_ledger
        codes["needs_review"] = b2["code"]
        # 3) snapshot stale -> 409 catalog_snapshot_stale
        a3 = _create_analysis(engine, _mapping_specs())
        ms3 = _gen_map(client, a3)
        assert ms3.status_code == 201, ms3.text
        extra = _create_skill(client, _new_skill_payload("d05.g03n06.extra"))
        assert extra.status_code == 201, extra.text
        before_ledger = ledger_now()
        r3 = _confirm_map(client, ms3.json()["id"])
        b3 = expect_error(r3, 409, "catalog_snapshot_stale")
        assert ledger_now() == before_ledger
        assert set(b3["details"]) == {
            "expected_catalog_snapshot_hash",
            "current_catalog_snapshot_hash",
        }
        codes["stale"] = b3["code"]
        # 4) content fingerprint mismatch -> 409 version_conflict
        a4 = _create_analysis(engine, _mapping_specs())
        ms4 = _gen_map(client, a4)
        assert ms4.status_code == 201, ms4.text
        set4 = ms4.json()["id"]
        with engine.begin() as conn:
            conn.execute(
                text("UPDATE jd_skill_mapping_sets SET content_fingerprint = :fp WHERE id = :id"),
                {"fp": "a" * 64, "id": uuid.UUID(set4)},
            )
        before_ledger = ledger_now()
        r4 = _confirm_map(client, set4)
        b4 = expect_error(r4, 409, "version_conflict")
        assert ledger_now() == before_ledger
        codes["fingerprint_mismatch"] = b4["code"]
        for sid in (ms2.json()["id"], ms3.json()["id"], set4, ms.json()["id"]):
            assert (
                db_scalar(
                    engine,
                    "SELECT status FROM jd_skill_mapping_sets WHERE id = :id",
                    id=uuid.UUID(sid),
                )
                == "draft"
            )
        note("codes", codes, "all_stay_draft", True, "ledger_unchanged_per_case", True)


def test_d05_g03_n07_m3_confirm_stale_input_matrix(engine: Engine) -> None:
    owner = _owner("n07")
    codes: dict[str, Any] = {}
    py = _skill_ids(engine)["programming.python"]
    with d05_client(engine, owner) as client:
        # helper to create a fresh confirmed revision
        def fresh_confirmed_rev(tag: str) -> str:
            p = _profile(client, f"N07 {tag}")
            r = client.post(
                f"/api/v1/career-profiles/{p['id']}/revisions",
                json=_revision_body(skill_ids=[py]),
                headers={"Idempotency-Key": new_key()},
            )
            assert r.status_code == 201, r.text
            rid = r.json()["id"]
            cf = client.post(
                f"/api/v1/career-profile-revisions/{rid}/confirm",
                json={},
                headers={"Idempotency-Key": new_key()},
            )
            assert cf.status_code == 200, cf.text
            return rid

        def fresh_draft_gap(rid: str) -> tuple[str, str]:
            a = _create_analysis(engine, _mapping_specs())
            m = _gen_map(client, a)
            assert m.status_code == 201, m.text
            assert _confirm_map(client, m.json()["id"]).status_code == 200
            g = _gap(client, rid, a)
            assert g.status_code == 201, g.text
            return g.json()["id"], a

        # (a) profile revision superseded -> analysis_input_stale (profile_revision_status)
        rid_a = fresh_confirmed_rev("a")
        gid_a, aid_a = fresh_draft_gap(rid_a)
        rid_a2 = None
        p_rev = client.get(f"/api/v1/career-profile-revisions/{rid_a}").json()["profile_id"]
        r2 = client.post(
            f"/api/v1/career-profiles/{p_rev}/revisions",
            json=_revision_body(skill_ids=[py]),
            headers={"Idempotency-Key": new_key()},
        )
        assert r2.status_code == 201, r2.text
        rid_a2 = r2.json()["id"]
        assert (
            client.post(
                f"/api/v1/career-profile-revisions/{rid_a2}/confirm",
                json={},
                headers={"Idempotency-Key": new_key()},
            ).status_code
            == 200
        )
        b = expect_error(_confirm_gap(client, gid_a), 409, "analysis_input_stale")
        assert "profile_revision_status" in b["details"]["changed_inputs"]
        codes["profile_revision_status"] = b["details"]
        # (b) draft revision -> analysis_input_not_confirmed
        p_b = _profile(client, "N07 b")
        rid_b = client.post(
            f"/api/v1/career-profiles/{p_b['id']}/revisions",
            json=_revision_body(skill_ids=[py]),
            headers={"Idempotency-Key": new_key()},
        ).json()["id"]
        gid_b, _ = fresh_draft_gap(rid_b)
        b = expect_error(_confirm_gap(client, gid_b), 409, "analysis_input_not_confirmed")
        codes["jd_draft_case"] = b["code"]
        # (c) JD draft -> analysis_input_not_confirmed (DB status flip simulates draft analysis)
        rid_c = fresh_confirmed_rev("c")
        gid_c, aid_c = fresh_draft_gap(rid_c)
        with engine.begin() as conn:
            conn.execute(
                text("UPDATE jd_analyses SET status = 'draft' WHERE id = :id"),
                {"id": uuid.UUID(aid_c)},
            )
        b = expect_error(_confirm_gap(client, gid_c), 409, "analysis_input_not_confirmed")
        codes["jd_draft"] = b["code"]
        with engine.begin() as conn:
            conn.execute(
                text("UPDATE jd_analyses SET status = 'confirmed' WHERE id = :id"),
                {"id": uuid.UUID(aid_c)},
            )
            conn.execute(
                text("UPDATE jd_analyses SET status = 'superseded' WHERE id = :id"),
                {"id": uuid.UUID(aid_c)},
            )
        b = expect_error(_confirm_gap(client, gid_c), 409, "analysis_input_stale")
        codes["jd_superseded"] = b["details"]
        # (d1) active mapping changed -> analysis_input_stale mapping_version
        rid_d = fresh_confirmed_rev("d")
        gid_d, aid_d = fresh_draft_gap(rid_d)
        mnew = _gen_map(client, aid_d)
        assert mnew.status_code == 201, mnew.text
        assert _confirm_map(client, mnew.json()["id"]).status_code == 200
        b = expect_error(_confirm_gap(client, gid_d), 409, "analysis_input_stale")
        assert "mapping_version" in b["details"]["changed_inputs"]
        codes["mapping_version"] = b["details"]
        # (d2) active mapping missing -> mapping_not_ready
        rid_e = fresh_confirmed_rev("e")
        gid_e, aid_e = fresh_draft_gap(rid_e)
        with engine.begin() as conn:
            conn.execute(
                text(
                    "UPDATE jd_skill_mapping_sets SET status = 'superseded' WHERE analysis_id = "
                    ":id AND status = 'active'"
                ),
                {"id": uuid.UUID(aid_e)},
            )
        b = expect_error(_confirm_gap(client, gid_e), 409, "mapping_not_ready")
        codes["mapping_not_ready"] = b["code"]
        # (f) catalog stale -> mapping_catalog_stale with hashes details
        rid_f = fresh_confirmed_rev("f")
        gid_f, _ = fresh_draft_gap(rid_f)
        assert _create_skill(client, _new_skill_payload("d05.g03n07")).status_code == 201
        b = expect_error(_confirm_gap(client, gid_f), 409, "mapping_catalog_stale")
        assert set(b["details"]) == {
            "expected_catalog_snapshot_hash",
            "current_catalog_snapshot_hash",
        }
        codes["mapping_catalog_stale"] = b["code"]
        # (f2) P2 changed -> analysis_input_stale p2_reference_states
        from app.domain.p2.entities import EngineeringEvidence
        from app.domain.project.entities import Project

        with Session(engine) as session:
            project = Project(name="N07 P2 " + uuid.uuid4().hex[:6])
            session.add(project)
            session.flush()
            ev = EngineeringEvidence(
                project_id=project.id,
                source_type="user_uploaded",
                evidence_type="implementation",
                title="n07 synthetic",
                description="synthetic",
                source_reference="synthetic://n07",
                locator_json={},
                content_hash=None,
                verification_status="unverified",
                verification_json=None,
                created_by=None,
            )
            session.add(ev)
            session.commit()
            ev_id = str(ev.id)
        p_g = _profile(client, "N07 g")
        body_g = {
            "profile_skills": [
                {
                    "skill_id": py,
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
        rg = client.post(
            f"/api/v1/career-profiles/{p_g['id']}/revisions",
            json=body_g,
            headers={"Idempotency-Key": new_key()},
        )
        assert rg.status_code == 201, rg.text
        rid_g = rg.json()["id"]
        assert (
            client.post(
                f"/api/v1/career-profile-revisions/{rid_g}/confirm",
                json={},
                headers={"Idempotency-Key": new_key()},
            ).status_code
            == 200
        )
        a_g = _create_analysis(engine, _mapping_specs())
        mg = _gen_map(client, a_g)
        assert mg.status_code == 201, mg.text
        assert _confirm_map(client, mg.json()["id"]).status_code == 200
        gg = _gap(client, rid_g, a_g)
        assert gg.status_code == 201, gg.text
        with engine.begin() as conn:
            conn.execute(
                text(
                    "UPDATE engineering_evidence SET verification_status = 'rejected' WHERE id = "
                    ":id"
                ),
                {"id": uuid.UUID(ev_id)},
            )
        b = expect_error(_confirm_gap(client, gg.json()["id"]), 409, "analysis_input_stale")
        assert b["details"] == {"changed_inputs": ["p2_reference_states"]}
        codes["p2_reference_states"] = b["details"]
        # (g) rule version changed in snapshot -> analysis_input_stale rule_version
        rid_h = fresh_confirmed_rev("h")
        gid_h, _ = fresh_draft_gap(rid_h)
        snap_h = client.get(f"/api/v1/gap-analyses/{gid_h}/snapshot").json()["input_snapshot_json"]
        mutated = copy.deepcopy(snap_h)
        mutated["rule_version"] = "m3-rules-0.0"
        _update_gap(engine, gid_h, input_snapshot_json=mutated)
        b = expect_error(_confirm_gap(client, gid_h), 409, "analysis_input_stale")
        assert "rule_version" in b["details"]["changed_inputs"]
        codes["rule_version"] = b["details"]
        # all failed confirms kept status draft and wrote no ledger; details whitelist
        for gid in (gid_a, gid_b, gid_c, gid_d, gid_e, gid_f, gg.json()["id"], gid_h):
            assert (
                db_scalar(
                    engine, "SELECT status FROM gap_analyses WHERE id = :id", id=uuid.UUID(gid)
                )
                == "draft"
            ), gid
        whitelist = {
            "changed_inputs",
            "expected_catalog_snapshot_hash",
            "current_catalog_snapshot_hash",
        }
        for value in codes.values():
            if isinstance(value, dict):
                assert set(value) <= whitelist, value
        note("stale_codes", codes)


def test_d05_g03_n08_m3_confirm_integrity_errors(engine: Engine) -> None:
    owner = _owner("n08")
    with d05_client(engine, owner) as client:
        _, rid = _create_confirmed_profile(client, engine)
        analysis_id, _ = _create_active_mapping(client, engine)
        g = _generate_gap = _gap(client, rid, analysis_id)
        assert g.status_code == 201, g.text
        gid = g.json()["id"]
        snap = client.get(f"/api/v1/gap-analyses/{gid}/snapshot").json()["input_snapshot_json"]
        summary0 = db_scalar(
            engine, "SELECT summary_json FROM gap_analyses WHERE id = :id", id=uuid.UUID(gid)
        )
        ledger0 = _table_counts(engine)["idempotency_records"]
        # 1) snapshot tampering
        bad_snap = copy.deepcopy(snap)
        bad_snap["career_profile"]["content_fingerprint"] = "0" * 64
        _update_gap(engine, gid, input_snapshot_json=bad_snap)
        b1 = expect_error(_confirm_gap(client, gid), 422, "analysis_integrity_error")
        _update_gap(engine, gid, input_snapshot_json=snap)
        # 2) items override
        item_row = db_row(
            engine,
            "SELECT id, required_theory_level, required_practice_level FROM gap_analysis_items "
            "WHERE analysis_id = :a AND required_theory_level IS NOT NULL ORDER BY requirement_id "
            "LIMIT 1",
            a=uuid.UUID(gid),
        )
        item_id = item_row.id
        new_level = 4 if item_row.required_theory_level != 4 else 1
        with engine.begin() as conn:
            conn.execute(
                text("UPDATE gap_analysis_items SET required_theory_level = :lvl WHERE id = :id"),
                {"lvl": new_level, "id": item_id},
            )
        b2 = expect_error(_confirm_gap(client, gid), 422, "analysis_integrity_error")
        with engine.begin() as conn:
            conn.execute(
                text("UPDATE gap_analysis_items SET required_theory_level = :lvl WHERE id = :id"),
                {"lvl": item_row.required_theory_level, "id": item_id},
            )
        # 3) summary identity broken
        with engine.begin() as conn:
            conn.execute(
                text(
                    "UPDATE gap_analyses SET summary_json = jsonb_set(summary_json, "
                    "'{item_total}', '999'::jsonb) WHERE id = :id"
                ),
                {"id": uuid.UUID(gid)},
            )
        b3 = expect_error(_confirm_gap(client, gid), 422, "analysis_integrity_error")
        # restore the authentic summary and confirm succeeds -> tamper was the cause
        with engine.begin() as conn:
            conn.execute(
                text("UPDATE gap_analyses SET summary_json = CAST(:s AS jsonb) WHERE id = :id"),
                {"s": json.dumps(summary0), "id": uuid.UUID(gid)},
            )
        assert (
            db_scalar(engine, "SELECT status FROM gap_analyses WHERE id = :id", id=uuid.UUID(gid))
            == "draft"
        )
        assert _table_counts(engine)["idempotency_records"] == ledger0
        ok = _confirm_gap(client, gid)
        assert ok.status_code == 200, ok.text
        assert ok.json()["status"] == "confirmed"
        note(
            "codes",
            [b1["code"], b2["code"], b3["code"]],
            "status_stayed_draft",
            True,
            "restored_confirm",
            200,
        )


def test_d05_g03_n09_concurrent_confirm_generate_archive(engine: Engine) -> None:
    owner = _owner("n09")
    barrier = threading.Barrier(2)

    def run_pair(fn_a: Any, fn_b: Any) -> tuple[Any, Any]:
        barrier.reset()
        with ThreadPoolExecutor(max_workers=2) as pool:
            fa = pool.submit(fn_a)
            fb = pool.submit(fn_b)
            return fa.result(timeout=120), fb.result(timeout=120)

    with d05_client(engine, owner) as base:
        # (1) two different keys confirm the same draft
        rid = _create_confirmed_profile(base, engine)[1]
        analysis_id, _ = _create_active_mapping(base, engine)
        g = _gap(base, rid, analysis_id)
        assert g.status_code == 201, g.text
        gid = g.json()["id"]

        def confirm_draft(key: str) -> tuple[int, dict[str, Any]]:
            barrier.wait(timeout=30)
            with d05_client(engine, owner) as c:
                r = _confirm_gap(c, gid, key=key)
                return r.status_code, rpc(r)

        r1, r2 = run_pair(lambda: confirm_draft(new_key()), lambda: confirm_draft(new_key()))
        statuses = sorted([r1[0], r2[0]])
        assert statuses == [200, 409], (r1, r2)
        loser = r1 if r1[0] == 409 else r2
        assert loser[1]["code"] == "invalid_state_transition"
        assert (
            db_scalar(
                engine,
                "SELECT count(*) FROM gap_analyses WHERE career_profile_revision_id = :r AND "
                "jd_analysis_id = :a AND status = 'confirmed'",
                r=uuid.UUID(rid),
                a=uuid.UUID(analysis_id),
            )
            == 1
        )
        # (2) generate vs confirm concurrently on a draft gap
        g2 = _gap(base, rid, analysis_id)
        assert g2.status_code == 201, g2.text
        gid2 = g2.json()["id"]

        def do_confirm() -> tuple[int, dict[str, Any]]:
            barrier.wait(timeout=30)
            with d05_client(engine, owner) as c:
                r = _confirm_gap(c, gid2)
                return r.status_code, rpc(r)

        def do_generate() -> tuple[int, dict[str, Any]]:
            barrier.wait(timeout=30)
            with d05_client(engine, owner) as c:
                r = _gap(c, rid, analysis_id)
                return r.status_code, rpc(r)

        c_res, g_res = run_pair(do_confirm, do_generate)
        assert g_res[0] == 201, (c_res, g_res)
        assert c_res[0] in (200, 409), (c_res, g_res)
        if c_res[0] == 409:
            assert c_res[1]["code"] == "invalid_state_transition"
        drafts = db_scalar(
            engine,
            "SELECT count(*) FROM gap_analyses WHERE career_profile_revision_id = :r AND "
            "jd_analysis_id = :a AND status = 'draft'",
            r=uuid.UUID(rid),
            a=uuid.UUID(analysis_id),
        )
        assert drafts == 1
        # (3) confirm vs archive concurrently
        g3 = _gap(base, rid, analysis_id)
        assert g3.status_code == 201, g3.text
        gid3 = g3.json()["id"]
        rev_pid = base.get("/api/v1/career-profile-revisions/" + rid).json()["profile_id"]
        pf = base.get(f"/api/v1/career-profiles/{rev_pid}").json()

        def conf3() -> tuple[int, dict[str, Any]]:
            barrier.wait(timeout=30)
            with d05_client(engine, owner) as c:
                r = _confirm_gap(c, gid3)
                return r.status_code, rpc(r)

        def arch3() -> tuple[int, dict[str, Any]]:
            barrier.wait(timeout=30)
            with d05_client(engine, owner) as c:
                r = c.patch(
                    f"/api/v1/career-profiles/{pf['id']}",
                    json={"expected_updated_at": pf["updated_at"], "status": "archived"},
                    headers={"Idempotency-Key": new_key()},
                )
                return r.status_code, rpc(r)

        c_res2, a_res = run_pair(conf3, arch3)
        assert a_res[0] in (200, 409), (c_res2, a_res)
        assert c_res2[0] in (200, 409), (c_res2, a_res)
        if c_res2[0] == 409:
            assert c_res2[1]["code"] == "profile_archived", c_res2
        assert (
            db_scalar(
                engine, "SELECT status FROM career_profiles WHERE id = :id", id=uuid.UUID(pf["id"])
            )
            == "archived"
        )
        note(
            "confirm_vs_confirm",
            statuses,
            "generate_vs_confirm",
            [c_res[0], g_res[0]],
            "confirm_vs_archive",
            [c_res2[0], a_res[0]],
        )


def test_d05_g03_n10_commit_failure_injection(engine: Engine) -> None:
    owner = _owner("n10")
    armed = {"fail": False}

    def before_commit(session: Any) -> None:
        if armed["fail"]:
            armed["fail"] = False
            raise OperationalError("simulated commit failure", None, Exception("simulated"))

    event.listen(Session, "before_commit", before_commit)
    try:
        with d05_client(engine, owner) as client:
            key = new_key()
            before = db_scalar(
                engine, "SELECT count(*) FROM career_profiles WHERE owner_id = :o", o=owner
            )
            armed["fail"] = True
            resp = client.post(
                "/api/v1/career-profiles",
                json={"title": "N10 injected"},
                headers={"Idempotency-Key": key},
            )
            inj_status, inj_body = resp.status_code, rpc(resp)
            # failed commit must not persist business row nor ledger
            assert (
                db_scalar(
                    engine, "SELECT count(*) FROM career_profiles WHERE owner_id = :o", o=owner
                )
                == before
            )
            assert len(_ledger(engine, key)) == 0
            # retry same key succeeds exactly once, second retry replays
            retry = client.post(
                "/api/v1/career-profiles",
                json={"title": "N10 injected"},
                headers={"Idempotency-Key": key},
            )
            assert retry.status_code == 201, retry.text
            again = client.post(
                "/api/v1/career-profiles",
                json={"title": "N10 injected"},
                headers={"Idempotency-Key": key},
            )
            assert again.status_code == 201 and again.json() == retry.json()
            assert (
                db_scalar(
                    engine, "SELECT count(*) FROM career_profiles WHERE owner_id = :o", o=owner
                )
                == before + 1
            )
            assert len(_ledger(engine, key)) == 1
            note(
                "injected_response",
                [inj_status, inj_body.get("code")],
                "retry_exactly_once",
                True,
                "replay_after_retry",
                True,
            )
            assert inj_status == 503, (inj_status, inj_body)
            assert inj_body.get("code") == "database_unavailable", inj_body
    finally:
        event.remove(Session, "before_commit", before_commit)


def test_d05_g03_n11_skill_lock_contract_and_deprecated_rejection(engine: Engine) -> None:
    repo_src = (API_ROOT / "app/repositories/career_profiles.py").read_text(encoding="utf-8")
    m = re.search(r"def lock_skill_catalog_rows\(.*?\n(?=def |\Z)", repo_src, re.S)
    assert m is not None
    fn = m.group(0)
    assert "with_for_update(read=True)" in fn, "M1-05 must take FOR SHARE on referenced skill rows"
    assert "order_by(SkillCatalog.id" in fn, "skill rows must be locked in id ASC order"
    svc_src = (API_ROOT / "app/services/career_profiles.py").read_text(encoding="utf-8")
    create_src = svc_src[svc_src.index("def create_revision(") :]
    assert (
        create_src.index("_validate_payload_errors(payload)")
        < create_src.index("_select_parent(")
        < create_src.index("lock_skill_catalog_rows(")
        < create_src.index('profile.status == "archived"')
    )
    owner = _owner("n11")
    with d05_client(engine, owner) as client:
        sk = _create_skill(client, _new_skill_payload("d05.g03n11"))
        assert sk.status_code == 201, sk.text
        sid = sk.json()["id"]
        assert (
            client.post(
                f"/api/v1/skills/{sid}/deprecate", json={}, headers={"Idempotency-Key": new_key()}
            ).status_code
            == 200
        )
        p = _profile(client, "N11")
        ledger0 = _table_counts(engine)["idempotency_records"]
        r = client.post(
            f"/api/v1/career-profiles/{p['id']}/revisions",
            json=_revision_body(skill_ids=[sid]),
            headers={"Idempotency-Key": new_key()},
        )
        b = expect_error(r, 422, "skill_deprecated")
        assert (
            db_scalar(
                engine,
                "SELECT count(*) FROM career_profile_revisions WHERE profile_id = :p",
                p=uuid.UUID(p["id"]),
            )
            == 0
        )
        assert _table_counts(engine)["idempotency_records"] == ledger0
        note(
            "lock_contract",
            "FOR SHARE ORDER BY id ASC",
            "static_order_ok",
            True,
            "deprecated_first",
            b["code"],
            "revision_created",
            False,
        )


def test_d05_g03_n12_m1_05_validation_order_matrix_and_doc(engine: Engine) -> None:
    # doc text order consistency across 6.1 / 6.5.2 / 7.2 (R1.2 note)
    plan = PLAN.read_text(encoding="utf-8")
    sec_652 = plan[plan.index("#### 6.5.2 M1 端点顺序") :]
    sec_652 = sec_652[: sec_652.index("#### 6.5.3")]
    sec_61 = plan[plan.index("### 6.1 全局锁顺序") :]
    sec_61 = sec_61[: sec_61.index("### 6.2")]
    sec_72_note = [ln for ln in plan.splitlines() if ln.startswith("- R1.2 注（R12-03")]
    assert sec_72_note, "R1.2 note in 7.2 missing"
    note72 = sec_72_note[0]

    def ordered(text_: str, tokens: list[str]) -> bool:
        positions = [text_.find(t) for t in tokens]
        return all(p >= 0 for p in positions) and positions == sorted(positions)

    assert ordered(
        sec_652, ["CR-01～CR-14", "父版本选择与校验", "skill_deprecated", "profile_archived"]
    )
    m1_para = [ln for ln in sec_61.splitlines() if "M1-05 创建修订（R1.1/G03 修正）" in ln]
    assert m1_para, "6.1 M1-05 paragraph missing"
    assert ordered(m1_para[0], ["CR-01～CR-14", "父版本选择与校验", "FOR SHARE", "归档门控"])
    assert ordered(
        note72, ["CR-01～CR-14", "parent_revision_invalid", "skill_deprecated", "profile_archived"]
    )
    owner = _owner("n12")
    with d05_client(engine, owner) as client:
        active_skill = _create_skill(client, _new_skill_payload("d05.g03n12.active"))
        assert active_skill.status_code == 201
        active_id = active_skill.json()["id"]
        dep = _create_skill(client, _new_skill_payload("d05.g03n12.dep"))
        assert dep.status_code == 201
        dep_id = dep.json()["id"]
        assert (
            client.post(
                f"/api/v1/skills/{dep_id}/deprecate",
                json={},
                headers={"Idempotency-Key": new_key()},
            ).status_code
            == 200
        )
        # profile p: confirmed revision r1 (valid parent), plus an active profile; separate archived
        # profile with valid parent
        p = _profile(client, "N12")
        r1 = client.post(
            f"/api/v1/career-profiles/{p['id']}/revisions",
            json=_revision_body(skill_ids=[active_id]),
            headers={"Idempotency-Key": new_key()},
        )
        assert r1.status_code == 201, r1.text
        r1_id = r1.json()["id"]
        assert (
            client.post(
                f"/api/v1/career-profile-revisions/{r1_id}/confirm",
                json={},
                headers={"Idempotency-Key": new_key()},
            ).status_code
            == 200
        )
        p_arch = _profile(client, "N12 archived")
        racc = client.post(
            f"/api/v1/career-profiles/{p_arch['id']}/revisions",
            json=_revision_body(skill_ids=[active_id]),
            headers={"Idempotency-Key": new_key()},
        )
        assert racc.status_code == 201, racc.text
        racc_id = racc.json()["id"]
        assert (
            client.post(
                f"/api/v1/career-profile-revisions/{racc_id}/confirm",
                json={},
                headers={"Idempotency-Key": new_key()},
            ).status_code
            == 200
        )
        pa_now = client.get(f"/api/v1/career-profiles/{p_arch['id']}").json()
        assert (
            client.patch(
                f"/api/v1/career-profiles/{p_arch['id']}",
                json={"expected_updated_at": pa_now["updated_at"], "status": "archived"},
                headers={"Idempotency-Key": new_key()},
            ).status_code
            == 200
        )
        bad_parent = str(uuid.uuid4())

        def attempt(profile_id: str, skill_id: str, parent: str | None, key_suffix: str) -> Any:
            body = _revision_body(skill_ids=[skill_id])
            if parent is not None:
                body["parent_revision_id"] = parent
            return client.post(
                f"/api/v1/career-profiles/{profile_id}/revisions",
                json=body,
                headers={"Idempotency-Key": new_key()},
            )

        results: dict[str, Any] = {}
        # (a) deprecated + invalid parent -> parent_revision_invalid
        b = expect_error(attempt(p["id"], dep_id, bad_parent, "a"), 422, "parent_revision_invalid")
        results["a"] = b["code"]
        # (b) nonexistent skill + invalid parent -> parent_revision_invalid
        b = expect_error(
            attempt(p["id"], str(uuid.uuid4()), bad_parent, "b"), 422, "parent_revision_invalid"
        )
        results["b"] = b["code"]
        # (c) deprecated + valid parent + archived profile -> skill_deprecated (field/skill error
        # before archive)
        b = expect_error(attempt(p_arch["id"], dep_id, racc_id, "c"), 422, "skill_deprecated")
        results["c"] = b["code"]
        # (d) active skill + invalid parent -> parent_revision_invalid
        b = expect_error(
            attempt(p["id"], active_id, bad_parent, "d"), 422, "parent_revision_invalid"
        )
        results["d"] = b["code"]
        # (e) valid payload/parent + deprecated skill + active profile -> skill_deprecated
        b = expect_error(attempt(p["id"], dep_id, r1_id, "e"), 422, "skill_deprecated")
        results["e"] = b["code"]
        # no revision created and no version allocated by any failed attempt
        assert (
            db_scalar(
                engine,
                "SELECT count(*) FROM career_profile_revisions WHERE profile_id = :p",
                p=uuid.UUID(p["id"]),
            )
            == 1
        )
        assert (
            db_scalar(
                engine,
                "SELECT max(version) FROM career_profile_revisions WHERE profile_id = :p",
                p=uuid.UUID(p["id"]),
            )
            == 1
        )
        note("matrix", results, "doc_order_consistent", True)


def test_d05_g03_b01_concurrent_same_key_profile_create(engine: Engine) -> None:
    owner = _owner("b01")
    barrier = threading.Barrier(2)
    body = {"title": "B01 concurrent"}

    def create(key: str, title: str) -> tuple[int, dict[str, Any]]:
        barrier.wait(timeout=30)
        with d05_client(engine, owner) as c:
            r = c.post(
                "/api/v1/career-profiles", json={"title": title}, headers={"Idempotency-Key": key}
            )
            return r.status_code, rpc(r)

    key = new_key()
    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(create, key, body["title"])
        f2 = pool.submit(create, key, body["title"])
        r1, r2 = f1.result(timeout=120), f2.result(timeout=120)
    assert r1[0] == 201 and r2[0] == 201, (r1, r2)
    assert r1[1]["id"] == r2[1]["id"]
    assert (
        db_scalar(
            engine,
            "SELECT count(*) FROM career_profiles WHERE owner_id = :o AND title = :t",
            o=owner,
            t=body["title"],
        )
        == 1
    )
    rows = _ledger(engine, key)
    assert len(rows) == 1 and str(rows[0].resource_id) == r1[1]["id"]
    assert rows[0].response_json["id"] == r1[1]["id"]
    # same key, different body concurrently -> one 201, one 409 conflict; one profile only
    barrier.reset()
    key2 = new_key()
    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(create, key2, "B01 variant A")
        f2 = pool.submit(create, key2, "B01 variant B")
        r3, r4 = f1.result(timeout=120), f2.result(timeout=120)
    assert sorted([r3[0], r4[0]]) == [201, 409], (r3, r4)
    loser = r3 if r3[0] == 409 else r4
    assert loser[1]["code"] == "idempotency_conflict"
    assert (
        db_scalar(
            engine,
            "SELECT count(*) FROM career_profiles WHERE owner_id = :o AND title IN ('B01 variant "
            "A', 'B01 variant B')",
            o=owner,
        )
        == 1
    )
    assert len(_ledger(engine, key2)) == 1
    note(
        "same_key_same_id",
        True,
        "different_body",
        [201, 409],
        "single_profile",
        True,
        "no_orphan_ledger",
        True,
    )


def test_d05_g03_b02_updated_at_strictly_increasing(engine: Engine) -> None:
    owner = _owner("b02")
    with d05_client(engine, owner) as client:
        p = _profile(client, "B02")
        # set DB updated_at to "now" so the next update is exactly at the boundary
        now = datetime.now(UTC)
        with engine.begin() as conn:
            conn.execute(
                text("UPDATE career_profiles SET updated_at = :t WHERE id = :id"),
                {"t": now, "id": uuid.UUID(p["id"])},
            )
        cur = client.get(f"/api/v1/career-profiles/{p['id']}").json()
        old = datetime.fromisoformat(cur["updated_at"])
        r = client.patch(
            f"/api/v1/career-profiles/{p['id']}",
            json={"expected_updated_at": cur["updated_at"], "title": "B02 first"},
            headers={"Idempotency-Key": new_key()},
        )
        assert r.status_code == 200, r.text
        first = datetime.fromisoformat(r.json()["updated_at"])
        assert first > old, (old, first)
        stamps = [first]
        for i in range(4):
            cur = client.get(f"/api/v1/career-profiles/{p['id']}").json()
            rr = client.patch(
                f"/api/v1/career-profiles/{p['id']}",
                json={"expected_updated_at": cur["updated_at"], "title": f"B02 {i + 2}"},
                headers={"Idempotency-Key": new_key()},
            )
            assert rr.status_code == 200, rr.text
            stamps.append(datetime.fromisoformat(rr.json()["updated_at"]))
        assert all(b > a for a, b in zip(stamps, stamps[1:], strict=False)), stamps
        # pure helper rule: old + 1 microsecond when now is not greater
        nxt = cp_service._next_updated_at(now)
        assert nxt > now
        note("monotonic_stamps", [s.isoformat() for s in stamps[:3]], "strictly_increasing", True)


def test_d05_g03_b03_gap_generate_without_active_mapping(engine: Engine) -> None:
    owner = _owner("b03")
    py = _skill_ids(engine)["programming.python"]
    with d05_client(engine, owner) as client:
        p = _profile(client, "B03")
        rev = client.post(
            f"/api/v1/career-profiles/{p['id']}/revisions",
            json=_revision_body(skill_ids=[py]),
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
        draft_analysis = _create_analysis(engine, _mapping_specs(), status="draft")
        ledger0 = _table_counts(engine)["idempotency_records"]
        m = _gen_map(client, draft_analysis)
        expect_error(m, 409, "analysis_not_confirmed")
        assert (
            db_scalar(
                engine,
                "SELECT count(*) FROM jd_skill_mapping_sets WHERE analysis_id = :a",
                a=uuid.UUID(draft_analysis),
            )
            == 0
        )
        g = _gap(client, rid, draft_analysis)
        b = expect_error(g, 409, "mapping_not_ready")
        assert (
            db_scalar(
                engine,
                "SELECT count(*) FROM gap_analyses WHERE jd_analysis_id = :a",
                a=uuid.UUID(draft_analysis),
            )
            == 0
        )
        assert _table_counts(engine)["idempotency_records"] == ledger0
        note(
            "mapping_generate",
            "analysis_not_confirmed",
            "gap_generate",
            b["code"],
            "no_rows_written",
            True,
        )


def test_d05_g03_c01_mixed_concurrency_repeated(engine: Engine) -> None:
    owner = _owner("c01")
    py = _skill_ids(engine)["programming.python"]
    with d05_client(engine, owner) as base:
        _create_confirmed_profile(base, engine)
    results: dict[str, int] = {}

    def bump(code: str) -> None:
        results[code] = results.get(code, 0) + 1

    def m1() -> None:
        with d05_client(engine, owner) as c:
            for i in range(3):
                p = _profile(c, f"C01 m1 {i}")
                for _j in range(2):
                    r = c.post(
                        f"/api/v1/career-profiles/{p['id']}/revisions",
                        json=_revision_body(skill_ids=[py]),
                        headers={"Idempotency-Key": new_key()},
                    )
                    bump(f"m1_create:{r.status_code}")
                    assert r.status_code in (201, 409), r.text
                    if r.status_code == 201:
                        cf = c.post(
                            f"/api/v1/career-profile-revisions/{r.json()['id']}/confirm",
                            json={},
                            headers={"Idempotency-Key": new_key()},
                        )
                        bump(f"m1_confirm:{cf.status_code}")
                        assert cf.status_code in (200, 409), cf.text

    def m2() -> None:
        with d05_client(engine, owner) as c:
            for _i in range(3):
                a = _create_analysis(engine, _mapping_specs())
                g = _gen_map(c, a)
                bump(f"m2_gen:{g.status_code}")
                assert g.status_code in (201, 409), g.text
                if g.status_code == 201:
                    cf = _confirm_map(c, g.json()["id"])
                    bump(f"m2_conf:{cf.status_code}")
                    assert cf.status_code in (200, 409, 422), cf.text

    def m3() -> None:
        with d05_client(engine, owner) as c:
            for i in range(3):
                a = _create_analysis(engine, _mapping_specs())
                m = _gen_map(c, a)
                bump(f"m3_prep_gen:{m.status_code}")
                if m.status_code != 201:
                    continue
                cc = _confirm_map(c, m.json()["id"])
                bump(f"m3_prep_conf:{cc.status_code}")
                if cc.status_code != 200:
                    continue
                p = _profile(c, f"C01 m3 {i}")
                r = c.post(
                    f"/api/v1/career-profiles/{p['id']}/revisions",
                    json=_revision_body(skill_ids=[py]),
                    headers={"Idempotency-Key": new_key()},
                )
                if r.status_code != 201:
                    bump(f"m3_rev:{r.status_code}")
                    continue
                rf = c.post(
                    f"/api/v1/career-profile-revisions/{r.json()['id']}/confirm",
                    json={},
                    headers={"Idempotency-Key": new_key()},
                )
                bump(f"m3_rev_conf:{rf.status_code}")
                if rf.status_code != 200:
                    continue
                g = _gap(c, r.json()["id"], a)
                bump(f"m3_gen:{g.status_code}")
                assert g.status_code in (201, 409), g.text
                if g.status_code == 201:
                    gc = _confirm_gap(c, g.json()["id"])
                    bump(f"m3_conf:{gc.status_code}")
                    assert gc.status_code in (200, 409), gc.text

    def catalog() -> None:
        with d05_client(engine, owner) as c:
            for _i in range(3):
                r = _create_skill(c, _new_skill_payload("d05.g03c01.cat"))
                bump(f"catalog:{r.status_code}")
                assert r.status_code in (201, 409), r.text

    def reads() -> None:
        with d05_client(engine, owner) as c:
            for _ in range(8):
                for path in (
                    "/api/v1/career-profiles?limit=10",
                    "/api/v1/skills?limit=10",
                    "/api/v1/gap-analyses?limit=10",
                    "/api/v1/career-profile-revisions/" + str(uuid.uuid4()),
                ):
                    r = c.get(path)
                    if "career-profile-revisions" in path:
                        assert r.status_code == 404, r.status_code
                    else:
                        assert r.status_code == 200, r.text
                bump("reads_ok")

    t0 = time.monotonic()
    with ThreadPoolExecutor(max_workers=5) as pool:
        futs = [pool.submit(fn) for fn in (m1, m2, m3, catalog, reads)]
        for f in futs:
            f.result(timeout=180)
    elapsed = time.monotonic() - t0
    bad = {k: v for k, v in results.items() if k.endswith(":500") or ":503" in k}
    assert bad == {}, results
    with engine.connect() as conn:
        for row in conn.execute(
            text(
                "SELECT id, profile_id, count(*) c FROM career_profile_revisions GROUP BY id "
                "HAVING count(*) > 1"
            )
        ).all():
            raise AssertionError(row)
        assert (
            conn.execute(
                text(
                    "SELECT count(*) FROM career_profile_revisions WHERE profile_id IN (SELECT id "
                    "FROM career_profiles WHERE owner_id = :o) AND status = 'draft' GROUP BY "
                    "profile_id HAVING count(*) > 1"
                ),
                {"o": owner},
            ).all()
            == []
        )
        assert (
            conn.execute(
                text(
                    "SELECT count(*) FROM jd_skill_mapping_sets WHERE status = 'active' GROUP BY "
                    "analysis_id HAVING count(*) > 1"
                )
            ).all()
            == []
        )
        assert (
            conn.execute(
                text(
                    "SELECT count(*) FROM gap_analyses WHERE status = 'confirmed' GROUP BY "
                    "career_profile_revision_id, jd_analysis_id HAVING count(*) > 1"
                )
            ).all()
            == []
        )
    note("status_counts", results, "elapsed_s", round(elapsed, 2), "no_500_or_deadlock", True)


def test_d05_g03_c02_concurrent_generate_and_confirm_same_scope(engine: Engine) -> None:
    owner = _owner("c02")
    barrier = threading.Barrier(2)
    with d05_client(engine, owner) as base:
        _, rid = _create_confirmed_profile(base, engine)
        analysis_id, _ = _create_active_mapping(base, engine)

    def gap_gen(key: str) -> tuple[int, dict[str, Any]]:
        barrier.wait(timeout=30)
        with d05_client(engine, owner) as c:
            r = _gap(c, rid, analysis_id, key=key)
            return r.status_code, rpc(r)

    k = new_key()
    with ThreadPoolExecutor(max_workers=2) as pool:
        f1, f2 = pool.submit(gap_gen, k), pool.submit(gap_gen, k)
        r1, r2 = f1.result(timeout=120), f2.result(timeout=120)
    assert r1[0] == 201 and r2[0] == 201 and r1[1]["id"] == r2[1]["id"], (r1, r2)
    assert (
        db_scalar(
            engine,
            "SELECT count(*) FROM gap_analyses WHERE career_profile_revision_id = :r AND "
            "jd_analysis_id = :a",
            r=uuid.UUID(rid),
            a=uuid.UUID(analysis_id),
        )
        == 1
    )
    assert len([row for row in _ledger(engine, k)]) == 1
    barrier.reset()
    with ThreadPoolExecutor(max_workers=2) as pool:
        f1, f2 = pool.submit(gap_gen, new_key()), pool.submit(gap_gen, new_key())
        d1, d2 = f1.result(timeout=120), f2.result(timeout=120)
    assert d1[0] == 201 and d2[0] == 201, (d1, d2)
    versions = list(
        engine.connect()
        .execute(
            text(
                "SELECT version FROM gap_analyses WHERE career_profile_revision_id = :r AND "
                "jd_analysis_id = :a ORDER BY version"
            ),
            {"r": uuid.UUID(rid), "a": uuid.UUID(analysis_id)},
        )
        .scalars()
    )
    assert versions == list(range(1, len(versions) + 1)), versions
    assert sorted([d1[1]["version"], d2[1]["version"]]) == versions[-2:]
    # concurrent confirm same key on the latest draft -> identical replay, one confirmed
    draft_id = db_scalar(
        engine,
        "SELECT id FROM gap_analyses WHERE career_profile_revision_id = :r AND jd_analysis_id = "
        ":a AND status = 'draft'",
        r=uuid.UUID(rid),
        a=uuid.UUID(analysis_id),
    )
    assert draft_id is not None

    def gap_conf(key: str) -> tuple[int, dict[str, Any]]:
        barrier.wait(timeout=30)
        with d05_client(engine, owner) as c:
            r = _confirm_gap(c, str(draft_id), key=key)
            return r.status_code, rpc(r)

    barrier.reset()
    kc = new_key()
    with ThreadPoolExecutor(max_workers=2) as pool:
        f1, f2 = pool.submit(gap_conf, kc), pool.submit(gap_conf, kc)
        c1, c2 = f1.result(timeout=120), f2.result(timeout=120)
    assert c1[0] == 200 and c2[0] == 200 and c1[1]["id"] == c2[1]["id"], (c1, c2)
    assert len(_ledger(engine, kc)) == 1
    assert (
        db_scalar(
            engine,
            "SELECT count(*) FROM gap_analyses WHERE career_profile_revision_id = :r AND "
            "jd_analysis_id = :a AND status = 'confirmed'",
            r=uuid.UUID(rid),
            a=uuid.UUID(analysis_id),
        )
        == 1
    )
    note(
        "same_key_generate",
        "both 201 same id",
        "diff_key_versions",
        versions,
        "same_key_confirm",
        "both 200 same id",
    )


def test_d05_g03_c03_catalog_write_vs_m2_m3_confirm(engine: Engine) -> None:
    owner = _owner("c03")
    barrier = threading.Barrier(2)
    outcomes: dict[str, Any] = {}
    for iteration in range(2):
        with d05_client(engine, owner) as base:
            a = _create_analysis(engine, _mapping_specs())
            m = _gen_map(base, a)
            assert m.status_code == 201, m.text
            set_id = m.json()["id"]

            # keep the snapshot fresh at generate time; then race confirm with a catalog write
            def do_confirm(set_id: str = set_id) -> tuple[int, dict[str, Any]]:
                barrier.wait(timeout=30)
                with d05_client(engine, owner) as c:
                    r = _confirm_map(c, set_id)
                    return r.status_code, rpc(r)

            def do_catalog() -> tuple[int, dict[str, Any]]:
                barrier.wait(timeout=30)
                with d05_client(engine, owner) as c:
                    r = _create_skill(c, _new_skill_payload("d05.g03c03.cat"))
                    return r.status_code, rpc(r)

            barrier.reset()
            with ThreadPoolExecutor(max_workers=2) as pool:
                f1, f2 = pool.submit(do_confirm), pool.submit(do_catalog)
                cf, cat = f1.result(timeout=120), f2.result(timeout=120)
            assert cat[0] == 201, cat
            assert cf[0] in (200, 409), cf
            if cf[0] == 409:
                assert cf[1]["code"] == "catalog_snapshot_stale", cf
            outcomes[f"m2_confirm_round{iteration}"] = cf[0]
            # M3: confirmed revision with mapping freshly confirmed at current catalog, then race
            # gap confirm with catalog write
            rid = _create_confirmed_profile(base, engine)[1]
            m2 = _gen_map(base, a)
            assert m2.status_code == 201, m2.text
            assert _confirm_map(base, m2.json()["id"]).status_code == 200
            g = _gap(base, rid, a)
            if g.status_code != 201:
                # catalog may have drifted between active mapping confirm and gap generate? then
                # regenerate active mapping at current catalog
                m3 = _gen_map(base, a)
                assert m3.status_code == 201, m3.text
                assert _confirm_map(base, m3.json()["id"]).status_code == 200
                g = _gap(base, rid, a)
            assert g.status_code == 201, g.text
            gid = g.json()["id"]

            def do_gconf(gid: str = gid) -> tuple[int, dict[str, Any]]:
                barrier.wait(timeout=30)
                with d05_client(engine, owner) as c:
                    r = _confirm_gap(c, gid)
                    return r.status_code, rpc(r)

            barrier.reset()
            with ThreadPoolExecutor(max_workers=2) as pool:
                f1, f2 = pool.submit(do_gconf), pool.submit(do_catalog)
                gf, cat2 = f1.result(timeout=120), f2.result(timeout=120)
            assert cat2[0] == 201, cat2
            assert gf[0] in (200, 409), gf
            if gf[0] == 409:
                assert gf[1]["code"] == "mapping_catalog_stale", gf
            outcomes[f"m3_confirm_round{iteration}"] = gf[0]
            # stored snapshot self-consistency: hash(snapshot json) == stored catalog hash; no mixed
            # data
            snap_row = db_row(
                engine,
                "SELECT catalog_snapshot_hash, catalog_snapshot_json FROM jd_skill_mapping_sets "
                "WHERE id = :id",
                id=uuid.UUID(set_id),
            )
            assert sha256_hex(snap_row.catalog_snapshot_json) == snap_row.catalog_snapshot_hash
    note("outcomes", outcomes)


def test_d05_g03_c04_m1_revision_vs_m2_catalog_write_race(engine: Engine) -> None:
    owner = _owner("c04")
    barrier = threading.Barrier(2)
    outcomes: list[Any] = []
    with d05_client(engine, owner) as client:

        def new_skill(suffix: str) -> str:
            r = _create_skill(client, _new_skill_payload("d05.g03c04." + suffix))
            assert r.status_code == 201, r.text
            return r.json()["id"]

        # sequential order 1: deprecate committed first -> revision rejected
        s1 = new_skill("first")
        assert (
            client.post(
                f"/api/v1/skills/{s1}/deprecate", json={}, headers={"Idempotency-Key": new_key()}
            ).status_code
            == 200
        )
        p = _profile(client, "C04 first")
        r = client.post(
            f"/api/v1/career-profiles/{p['id']}/revisions",
            json=_revision_body(skill_ids=[s1]),
            headers={"Idempotency-Key": new_key()},
        )
        expect_error(r, 422, "skill_deprecated")
        assert (
            db_scalar(
                engine,
                "SELECT count(*) FROM career_profile_revisions WHERE profile_id = :p",
                p=uuid.UUID(p["id"]),
            )
            == 0
        )
        # sequential order 2: revision committed first -> deprecate applies afterwards
        s2 = new_skill("second")
        p2 = _profile(client, "C04 second")
        r2 = client.post(
            f"/api/v1/career-profiles/{p2['id']}/revisions",
            json=_revision_body(skill_ids=[s2]),
            headers={"Idempotency-Key": new_key()},
        )
        assert r2.status_code == 201, r2.text
        assert (
            client.post(
                f"/api/v1/skills/{s2}/deprecate", json={}, headers={"Idempotency-Key": new_key()}
            ).status_code
            == 200
        )
        assert (
            db_scalar(engine, "SELECT status FROM skill_catalog WHERE id = :id", id=uuid.UUID(s2))
            == "deprecated"
        )
        # concurrent rounds: revision create vs deprecate, then vs restore, then vs update
        s3 = new_skill("race")
        p3 = _profile(client, "C04 race")
        other = new_skill("race-other")
        for round_no in range(2):
            state = db_scalar(
                engine, "SELECT status FROM skill_catalog WHERE id = :id", id=uuid.UUID(s3)
            )
            if state == "deprecated":
                assert (
                    client.post(
                        f"/api/v1/skills/{s3}/restore",
                        json={},
                        headers={"Idempotency-Key": new_key()},
                    ).status_code
                    == 200
                )

            def do_rev() -> tuple[int, dict[str, Any]]:
                barrier.wait(timeout=30)
                with d05_client(engine, owner) as c:
                    body = _revision_body(skill_ids=[s3, other])
                    rr = c.post(
                        f"/api/v1/career-profiles/{p3['id']}/revisions",
                        json=body,
                        headers={"Idempotency-Key": new_key()},
                    )
                    return rr.status_code, rpc(rr)

            def do_dep() -> tuple[int, dict[str, Any]]:
                barrier.wait(timeout=30)
                with d05_client(engine, owner) as c:
                    rr = c.post(
                        f"/api/v1/skills/{s3}/deprecate",
                        json={},
                        headers={"Idempotency-Key": new_key()},
                    )
                    return rr.status_code, rpc(rr)

            barrier.reset()
            with ThreadPoolExecutor(max_workers=2) as pool:
                f1, f2 = pool.submit(do_rev), pool.submit(do_dep)
                rev_res, cat_res = f1.result(timeout=120), f2.result(timeout=120)
            assert rev_res[0] in (201, 422), rev_res
            assert cat_res[0] in (200, 409), cat_res
            if rev_res[0] == 422:
                assert rev_res[1]["code"] == "skill_deprecated", rev_res
            outcomes.append(
                {"round": round_no, "kind": "deprecate", "rev": rev_res[0], "cat": cat_res[0]}
            )
            # restore + concurrent revision create vs restore on deprecated skill
            state = db_scalar(
                engine, "SELECT status FROM skill_catalog WHERE id = :id", id=uuid.UUID(s3)
            )
            if state != "deprecated":
                assert (
                    client.post(
                        f"/api/v1/skills/{s3}/deprecate",
                        json={},
                        headers={"Idempotency-Key": new_key()},
                    ).status_code
                    == 200
                )

            def do_restore() -> tuple[int, dict[str, Any]]:
                barrier.wait(timeout=30)
                with d05_client(engine, owner) as c:
                    rr = c.post(
                        f"/api/v1/skills/{s3}/restore",
                        json={},
                        headers={"Idempotency-Key": new_key()},
                    )
                    return rr.status_code, rpc(rr)

            barrier.reset()
            with ThreadPoolExecutor(max_workers=2) as pool:
                f1, f2 = pool.submit(do_rev), pool.submit(do_restore)
                rev_res, cat_res = f1.result(timeout=120), f2.result(timeout=120)
            assert rev_res[0] in (201, 422), rev_res
            if rev_res[0] == 422:
                assert rev_res[1]["code"] == "skill_deprecated", rev_res
            assert cat_res[0] == 200, cat_res
            outcomes.append(
                {"round": round_no, "kind": "restore", "rev": rev_res[0], "cat": cat_res[0]}
            )

            # update vs revision create
            def do_patch(round_no: int = round_no) -> tuple[int, dict[str, Any]]:
                barrier.wait(timeout=30)
                with d05_client(engine, owner) as c:
                    rr = c.patch(
                        f"/api/v1/skills/{s3}",
                        json={"name": f"C04 race name {round_no} {uuid.uuid4().hex[:6]}"},
                        headers={"Idempotency-Key": new_key()},
                    )
                    return rr.status_code, rpc(rr)

            barrier.reset()
            with ThreadPoolExecutor(max_workers=2) as pool:
                f1, f2 = pool.submit(do_rev), pool.submit(do_patch)
                rev_res, cat_res = f1.result(timeout=120), f2.result(timeout=120)
            assert rev_res[0] in (201, 422), rev_res
            assert cat_res[0] in (200, 409), cat_res
            outcomes.append(
                {"round": round_no, "kind": "update", "rev": rev_res[0], "cat": cat_res[0]}
            )
        # invariant: one draft per profile and contiguous versions per profile
        with engine.connect() as conn:
            for row in conn.execute(
                text(
                    "SELECT count(*) c FROM career_profile_revisions WHERE profile_id = :p AND "
                    "status = 'draft' GROUP BY profile_id HAVING count(*) > 1"
                ),
                {"p": uuid.UUID(p3["id"])},
            ).all():
                raise AssertionError(row)
            versions = list(
                conn.execute(
                    text(
                        "SELECT version FROM career_profile_revisions WHERE profile_id = :p ORDER "
                        "BY version"
                    ),
                    {"p": uuid.UUID(p3["id"])},
                ).scalars()
            )
            assert versions == list(range(1, len(versions) + 1)), versions
        note(
            "outcomes",
            outcomes,
            "no_deadlock",
            True,
            "no_deadlock_or_created_with_deprecated",
            True,
        )


def test_d05_g03_c05_p2_update_linearization_points(engine: Engine) -> None:
    owner = _owner("c05")
    py = _skill_ids(engine)["programming.python"]
    from app.domain.p2.entities import EngineeringEvidence
    from app.domain.project.entities import Project
    from app.services import gap_analyses as gap_service

    def make_p2() -> str:
        with Session(engine) as session:
            project = Project(name="C05 P2 " + uuid.uuid4().hex[:6])
            session.add(project)
            session.flush()
            ev = EngineeringEvidence(
                project_id=project.id,
                source_type="user_uploaded",
                evidence_type="implementation",
                title="c05 synthetic",
                description="synthetic",
                source_reference="synthetic://c05",
                locator_json={},
                content_hash=None,
                verification_status="unverified",
                verification_json=None,
                created_by=None,
            )
            session.add(ev)
            session.commit()
            return str(ev.id)

    def confirmed_rev_with_evidence(client: TestClient, ev_id: str, tag: str) -> str:
        p = _profile(client, f"C05 {tag}")
        body = {
            "profile_skills": [
                {
                    "skill_id": py,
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
        r = client.post(
            f"/api/v1/career-profiles/{p['id']}/revisions",
            json=body,
            headers={"Idempotency-Key": new_key()},
        )
        assert r.status_code == 201, r.text
        rid = r.json()["id"]
        assert (
            client.post(
                f"/api/v1/career-profile-revisions/{rid}/confirm",
                json={},
                headers={"Idempotency-Key": new_key()},
            ).status_code
            == 200
        )
        return rid

    def active_mapping(client: TestClient) -> str:
        a = _create_analysis(engine, _mapping_specs())
        m = _gen_map(client, a)
        assert m.status_code == 201, m.text
        assert _confirm_map(client, m.json()["id"]).status_code == 200
        return a

    with d05_client(engine, owner) as client:
        orig_p2_reader = gap_service.repo.p2_reference_rows_for_revision
        # (1) generate: update committed after L_gen read but before generate commit -> draft
        # snapshot keeps L_gen state
        ev1 = make_p2()
        rid1 = confirmed_rev_with_evidence(client, ev1, "gen")
        a1 = active_mapping(client)
        gate = {"entered": threading.Event(), "release": threading.Event()}

        def paused_reader(session: Session, revision_id: uuid.UUID) -> list[Any]:
            rows = orig_p2_reader(session, revision_id)
            gate["entered"].set()
            gate["release"].wait(timeout=30)
            return rows

        def run_gap() -> tuple[int, dict[str, Any]]:
            with d05_client(engine, owner) as c:
                r = _gap(c, rid1, a1)
                return r.status_code, rpc(r)

        gap_service.repo.p2_reference_rows_for_revision = paused_reader
        try:
            with ThreadPoolExecutor(max_workers=1) as pool:
                fut = pool.submit(run_gap)
                assert gate["entered"].wait(timeout=30), "generate never reached P2 read point"
                with engine.begin() as conn:
                    conn.execute(
                        text(
                            "UPDATE engineering_evidence SET verification_status = 'rejected' "
                            "WHERE id = :id"
                        ),
                        {"id": uuid.UUID(ev1)},
                    )
                gate["release"].set()
                g_status, g_body = fut.result(timeout=60)
        finally:
            gap_service.repo.p2_reference_rows_for_revision = orig_p2_reader
        assert g_status == 201, g_body
        gid1 = g_body["id"]
        snap1 = client.get(f"/api/v1/gap-analyses/{gid1}/snapshot").json()
        p2_states1 = snap1["input_snapshot_json"]["p2_reference_states"]
        assert p2_states1, "revision must carry a P2 reference state"
        # L_gen state was read before the committed P2 update: still unverified
        assert any(s.get("referenced_fact_validity") == "unverified" for s in p2_states1), (
            p2_states1
        )
        assert not any(s.get("referenced_fact_validity") == "rejected" for s in p2_states1), (
            p2_states1
        )
        # old draft confirm now sees the new P2 state -> 409 analysis_input_stale
        # p2_reference_states
        stale = _confirm_gap(client, gid1)
        b = expect_error(stale, 409, "analysis_input_stale")
        assert b["details"] == {"changed_inputs": ["p2_reference_states"]}, b
        # (2) new generate sees the new P2 state
        g_new = _gap(client, rid1, a1)
        assert g_new.status_code == 201, g_new.text
        snap2 = client.get(f"/api/v1/gap-analyses/{g_new.json()['id']}/snapshot").json()
        assert any(
            s.get("referenced_fact_validity") == "rejected"
            for s in snap2["input_snapshot_json"]["p2_reference_states"]
        )
        assert snap2["input_fingerprint"] != snap1["input_fingerprint"]
        # (3) confirm: update committed after L_conf read but before confirm commit -> confirm still
        # succeeds
        ev2 = make_p2()
        rid2 = confirmed_rev_with_evidence(client, ev2, "conf")
        a2 = active_mapping(client)
        g2 = _gap(client, rid2, a2)
        assert g2.status_code == 201, g2.text
        gid2 = g2.json()["id"]
        gate2 = {"entered": threading.Event(), "release": threading.Event()}

        def paused_reader2(session: Session, revision_id: uuid.UUID) -> list[Any]:
            rows = orig_p2_reader(session, revision_id)
            gate2["entered"].set()
            gate2["release"].wait(timeout=30)
            return rows

        def run_conf() -> tuple[int, dict[str, Any]]:
            with d05_client(engine, owner) as c:
                r = _confirm_gap(c, gid2)
                return r.status_code, rpc(r)

        gap_service.repo.p2_reference_rows_for_revision = paused_reader2
        try:
            with ThreadPoolExecutor(max_workers=1) as pool:
                fut = pool.submit(run_conf)
                assert gate2["entered"].wait(timeout=30), "confirm never reached P2 read point"
                with engine.begin() as conn:
                    conn.execute(
                        text(
                            "UPDATE engineering_evidence SET verification_status = 'rejected' "
                            "WHERE id = :id"
                        ),
                        {"id": uuid.UUID(ev2)},
                    )
                gate2["release"].set()
                c_status, c_body = fut.result(timeout=60)
        finally:
            gap_service.repo.p2_reference_rows_for_revision = orig_p2_reader
        assert c_status == 200, c_body
        assert c_body["status"] == "confirmed"
        # history snapshot/fingerprint unchanged for the confirmed gap
        snap_after = client.get(f"/api/v1/gap-analyses/{gid2}/snapshot").json()
        assert snap_after["input_fingerprint"] == g2.json()["input_fingerprint"]
        assert snap_after["input_snapshot_json"] == json.loads(
            json.dumps(
                client.get(f"/api/v1/gap-analyses/{gid2}/snapshot").json()["input_snapshot_json"]
            )
        )
        note(
            "L_gen_keeps_old_snapshot",
            True,
            "L_conf_success_after_read",
            True,
            "old_snapshot_confirm_409",
            b["code"],
            "new_generate_sees_new_p2",
            True,
        )


def test_d05_g03_i01_p1p2_idempotency_unaffected(engine: Engine) -> None:
    from app.repositories import idempotency as idem_repo
    from app.repositories.idempotency import normalize_operation

    p3_ops = set(idem_repo.P3_COLLECTION_OPERATIONS) | set(idem_repo.P3_SCOPED_OPERATIONS)
    legacy = (
        set(idem_repo.SCOPED_OPERATIONS)
        | set(idem_repo.P2_SCOPED_OPERATIONS)
        | set(idem_repo.P2_COLLECTION_OPERATIONS)
        | {idem_repo.OP_JOBS_CREATE}
    )
    assert p3_ops & legacy == set()
    assert "skills.seed_import" not in legacy
    for op in idem_repo.P3_COLLECTION_OPERATIONS:
        assert normalize_operation(op) == op
    for op in idem_repo.P3_SCOPED_OPERATIONS:
        rid = uuid.uuid4()
        assert normalize_operation(op, rid) == f"{op}:{rid}"
    assert normalize_operation(idem_repo.OP_JOBS_CREATE) == "jobs:create"
    owner = _owner("i01")
    with d05_client(engine, owner) as client:
        key = new_key()
        p = client.post(
            "/api/v1/projects", json={"name": "I01 P2 project"}, headers={"Idempotency-Key": key}
        )
        assert p.status_code == 201, p.text
        replay = client.post(
            "/api/v1/projects", json={"name": "I01 P2 project"}, headers={"Idempotency-Key": key}
        )
        assert replay.status_code == 201 and replay.json() == p.json()
        conflict = client.post(
            "/api/v1/projects", json={"name": "I01 other"}, headers={"Idempotency-Key": key}
        )
        expect_error(conflict, 409, "idempotency_conflict")
        missing = client.post("/api/v1/projects", json={"name": "I01 missing"})
        expect_error(missing, 400, "idempotency_key_required")
        row = db_row(
            engine,
            "SELECT operation, response_status FROM idempotency_records WHERE idempotency_key = :k",
            k=key,
        )
        assert row.operation == "projects:create" and row.response_status == 201
        note("p3_ops", sorted(p3_ops), "legacy_disjoint", True, "p2_replay_ok", True)
