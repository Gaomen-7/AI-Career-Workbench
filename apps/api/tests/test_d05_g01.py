"""D05 ID-level acceptance: G01 owner configuration and endpoint isolation."""

from __future__ import annotations

import logging
import uuid
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.main import create_app
from app.services.skill_catalog import SeedCatalogService
from tests.d05_support import (
    assert_no_keys,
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
from tests.test_migration_0002 import ensure_test_database, upgrade_head_guarded
from tests.test_p3_gap_api import _create_active_mapping
from tests.test_p3_profiles_api import _insert_skill, _revision_body

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def engine() -> Iterator[Engine]:
    url = ensure_test_database()
    upgrade_head_guarded(url)
    eng = create_engine(url, connect_args={"connect_timeout": 3})
    with Session(eng) as session:
        with session.begin():
            SeedCatalogService.import_seed(session)
    record_db_env(eng)
    _DEFAULT_SKILL.append(_insert_skill(eng))
    yield eng
    eng.dispose()


@pytest.fixture(autouse=True)
def _d05_evidence(request: pytest.FixtureRequest) -> Iterator[None]:
    yield from make_d05_evidence(request)


_DEFAULT_SKILL: list[str] = []


def _owner(tag: str = "owner") -> str:
    return f"d05-{tag}-{uuid.uuid4().hex[:12]}"


def _create_profile(
    client: TestClient, title: str = "D05 Profile", key: str | None = None
) -> dict[str, Any]:
    resp = client.post(
        "/api/v1/career-profiles",
        json={"title": title},
        headers={"Idempotency-Key": key or new_key()},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def _create_revision(
    client: TestClient,
    engine: Engine,
    profile_id: str,
    *,
    body: dict[str, Any] | None = None,
    skill_ids: list[str] | None = None,
    key: str | None = None,
) -> Any:
    if body is None:
        if skill_ids is None:
            skill_ids = [_DEFAULT_SKILL[0]]
        body = _revision_body(skill_ids=skill_ids)
    return client.post(
        f"/api/v1/career-profiles/{profile_id}/revisions",
        json=body,
        headers={"Idempotency-Key": key or new_key()},
    )


def _confirm(client: TestClient, revision_id: str, key: str | None = None) -> Any:
    return client.post(
        f"/api/v1/career-profile-revisions/{revision_id}/confirm",
        json={},
        headers={"Idempotency-Key": key or new_key()},
    )


def _gap(client: TestClient, revision_id: str, analysis_id: str, key: str | None = None) -> Any:
    return client.post(
        "/api/v1/gap-analyses",
        json={"career_profile_revision_id": revision_id, "jd_analysis_id": analysis_id},
        headers={"Idempotency-Key": key or new_key()},
    )


def test_d05_g01_p01_owner_config_written_on_create(
    engine: Engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("P3_OWNER_ID", raising=False)
    owner = _owner("p01")
    with d05_client(engine, owner) as client:
        resp = client.post(
            "/api/v1/career-profiles",
            json={"title": "P01 explicit"},
            headers={"Idempotency-Key": new_key()},
        )
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert "owner_id" not in body and "created_by" not in body
        row = db_row(
            engine,
            "SELECT owner_id FROM career_profiles WHERE id = :id",
            id=uuid.UUID(body["id"]),
        )
        assert row.owner_id == owner
        note("explicit_db_owner_id", row.owner_id)
        note("explicit_response_keys", sorted(body))
    settings = Settings(_env_file=None)
    assert settings.p3_owner_id == "local-workspace"
    with TestClient(create_app(settings=settings, engine=engine)) as default_client:
        resp = default_client.post(
            "/api/v1/career-profiles",
            json={"title": "P01 default"},
            headers={"Idempotency-Key": new_key()},
        )
        assert resp.status_code == 201, resp.text
        body = resp.json()
        row = db_row(
            engine,
            "SELECT owner_id FROM career_profiles WHERE id = :id",
            id=uuid.UUID(body["id"]),
        )
        assert row.owner_id == "local-workspace"
        note("default_db_owner_id", row.owner_id)


def test_d05_g01_p02_multiple_active_profiles_same_owner(engine: Engine) -> None:
    owner = _owner("p02")
    with d05_client(engine, owner) as client:
        p1 = _create_profile(client, "P02 A")
        resp2 = client.post(
            "/api/v1/career-profiles",
            json={"title": "P02 B"},
            headers={"Idempotency-Key": new_key()},
        )
        p2 = rpc(resp2)
        assert resp2.status_code == 201, p2
        assert p1["id"] != p2["id"]
        assert p1["status"] == "active" and p2["status"] == "active"
        assert "profile_conflict" not in resp2.text
        count = db_scalar(
            engine,
            "SELECT count(*) FROM career_profiles WHERE owner_id = :owner AND status = :s",
            owner=owner,
            s="active",
        )
        assert count == 2
        note("ids", [p1["id"], p2["id"]])
        note("active_count", count)


def test_d05_g01_p03_two_owners_scope_and_shared_catalog(engine: Engine) -> None:
    sk = _DEFAULT_SKILL[0]
    owner_a, owner_b = _owner("p03a"), _owner("p03b")
    with d05_client(engine, owner_a) as ca, d05_client(engine, owner_b) as cb:
        pa = _create_profile(ca, "P03 A")
        pb = _create_profile(cb, "P03 B")
        ra_resp = _create_revision(ca, engine, pa["id"], skill_ids=[sk])
        rb_resp = _create_revision(cb, engine, pb["id"], skill_ids=[sk])
        assert ra_resp.status_code == 201 and rb_resp.status_code == 201
        ra, rb = ra_resp.json()["id"], rb_resp.json()["id"]
        assert _confirm(ca, ra).status_code == 200
        assert _confirm(cb, rb).status_code == 200
        analysis_id, set_id = _create_active_mapping(ca, engine)
        ga_resp = _gap(ca, ra, analysis_id)
        gb_resp = _gap(cb, rb, analysis_id)
        assert ga_resp.status_code == 201, ga_resp.text
        assert gb_resp.status_code == 201, gb_resp.text
        ga, gb = ga_resp.json()["id"], gb_resp.json()["id"]
        a_gaps = {i["id"] for i in ca.get("/api/v1/gap-analyses?limit=200").json()["items"]}
        b_gaps = {i["id"] for i in cb.get("/api/v1/gap-analyses?limit=200").json()["items"]}
        assert ga in a_gaps and gb not in a_gaps
        assert gb in b_gaps and ga not in b_gaps
        a_profiles = {i["id"] for i in ca.get("/api/v1/career-profiles?limit=200").json()["items"]}
        b_profiles = {i["id"] for i in cb.get("/api/v1/career-profiles?limit=200").json()["items"]}
        assert pa["id"] in a_profiles and pb["id"] not in a_profiles
        assert pb["id"] in b_profiles and pa["id"] not in b_profiles

        def _all_skill_ids(c: TestClient) -> set[str]:
            ids: set[str] = set()
            offset = 0
            while True:
                resp = c.get(f"/api/v1/skills?status=all&limit=200&offset={offset}")
                assert resp.status_code == 200, resp.text
                items = resp.json()["items"]
                ids |= {i["id"] for i in items}
                if len(items) < 200:
                    break
                offset += 200
            return ids

        for c in (ca, cb):
            assert sk in _all_skill_ids(c)
            ms = c.get(f"/api/v1/skill-mapping-sets/{set_id}")
            assert ms.status_code == 200, ms.text
        note("owner_a_visible_gaps", sorted(a_gaps))
        note("owner_b_visible_gaps", sorted(b_gaps))
        note("shared_mapping_set_visible", True)


def test_d05_g01_n01_owner_fields_never_accepted_as_scope(engine: Engine) -> None:
    """D05 4.4 N01: public body extras -> 422; query/header cannot override owner.

    D05 7.2 freezes undeclared query params as ignored (FastAPI default) and the
    owner always comes from server settings; the node asserts the frozen
    behavior for query/header and 422 for every public model (body).
    """
    owner = _owner("n01")
    intruder = "intruder-owner-0001"
    with d05_client(engine, owner) as client:
        p = _create_profile(client, "N01 existing")
        profiles0 = db_scalar(engine, "SELECT count(*) FROM career_profiles")
        revisions0 = db_scalar(engine, "SELECT count(*) FROM career_profile_revisions")
        skills0 = db_scalar(engine, "SELECT count(*) FROM skill_catalog")
        expected = {}
        expected["profile_body_owner_id"] = expect_error(
            client.post(
                "/api/v1/career-profiles",
                json={"title": "x", "owner_id": intruder},
                headers={"Idempotency-Key": new_key()},
            ),
            422,
            "validation_error",
        )["code"]
        expected["profile_body_created_by"] = expect_error(
            client.post(
                "/api/v1/career-profiles",
                json={"title": "x", "created_by": intruder},
                headers={"Idempotency-Key": new_key()},
            ),
            422,
            "validation_error",
        )["code"]
        expected["patch_body_owner_id"] = expect_error(
            client.patch(
                f"/api/v1/career-profiles/{p['id']}",
                json={"expected_updated_at": p["updated_at"], "title": "t", "owner_id": intruder},
                headers={"Idempotency-Key": new_key()},
            ),
            422,
            "validation_error",
        )["code"]
        rev_body = _revision_body(skill_ids=[str(uuid.uuid4())])
        rev_body["owner_id"] = intruder
        expected["revision_body_owner_id"] = expect_error(
            client.post(
                f"/api/v1/career-profiles/{p['id']}/revisions",
                json=rev_body,
                headers={"Idempotency-Key": new_key()},
            ),
            422,
            "validation_error",
        )["code"]
        expected["skill_body_created_by"] = expect_error(
            client.post(
                "/api/v1/skills",
                json={
                    "skill_key": f"d05.n01.{uuid.uuid4().hex[:8]}",
                    "name": "N01 skill",
                    "category": "other",
                    "aliases": [],
                    "created_by": intruder,
                },
                headers={"Idempotency-Key": new_key()},
            ),
            422,
            "validation_error",
        )["code"]
        expected["gap_body_owner_id"] = expect_error(
            client.post(
                "/api/v1/gap-analyses",
                json={
                    "career_profile_revision_id": str(uuid.uuid4()),
                    "jd_analysis_id": str(uuid.uuid4()),
                    "owner_id": intruder,
                },
                headers={"Idempotency-Key": new_key()},
            ),
            422,
            "validation_error",
        )["code"]
        assert db_scalar(engine, "SELECT count(*) FROM career_profiles") == profiles0
        assert db_scalar(engine, "SELECT count(*) FROM career_profile_revisions") == revisions0
        assert db_scalar(engine, "SELECT count(*) FROM skill_catalog") == skills0
        # Query params: frozen as ignored by D05 7.2; owner stays server-side.
        q = client.get(f"/api/v1/career-profiles?owner_id={intruder}&created_by={intruder}")
        assert q.status_code == 200, q.text
        assert intruder not in q.text
        # Header injection: ignored; created row still belongs to configured owner.
        h = client.post(
            "/api/v1/career-profiles",
            json={"title": "N01 header"},
            headers={"Idempotency-Key": new_key(), "owner_id": intruder, "created_by": intruder},
        )
        assert h.status_code == 201, h.text
        header_id = h.json()["id"]
        assert (
            db_scalar(
                engine,
                "SELECT owner_id FROM career_profiles WHERE id = :id",
                id=uuid.UUID(header_id),
            )
            == owner
        )
        assert intruder not in h.text
        # Path segment owner injection: no such route, no write.
        pth = client.post(
            f"/api/v1/career-profiles/{intruder}/revisions",
            json=_revision_body(skill_ids=[str(uuid.uuid4())]),
            headers={"Idempotency-Key": new_key()},
        )
        expect_error(pth, 422, "validation_error")
        assert db_scalar(engine, "SELECT count(*) FROM career_profile_revisions") == revisions0
        note("body_extra_codes", expected)
        note("query_status", q.status_code)
        note("header_created_owner", owner)
        note("path_status", pth.status_code)
        note(
            "query_header_interpretation",
            "D05 7.2: undeclared query params ignored; owner never overridden",
        )


def test_d05_g01_n02_cross_owner_m1_m3_uniform_404(engine: Engine) -> None:
    owner_a, owner_b = _owner("n02a"), _owner("n02b")
    with d05_client(engine, owner_a) as ca, d05_client(engine, owner_b) as cb:
        pa = _create_profile(ca, "N02 A profile SECRET-A-TITLE")
        ra_resp = _create_revision(ca, engine, pa["id"])
        assert ra_resp.status_code == 201, ra_resp.text
        ra = ra_resp.json()
        analysis_id, _ = _create_active_mapping(ca, engine)
        codes: dict[str, str] = {}
        codes["get_profile"] = expect_error(
            cb.get(f"/api/v1/career-profiles/{pa['id']}"), 404, "career_profile_not_found"
        )["code"]
        codes["patch_profile"] = expect_error(
            cb.patch(
                f"/api/v1/career-profiles/{pa['id']}",
                json={"expected_updated_at": pa["updated_at"], "title": "hacked"},
                headers={"Idempotency-Key": new_key()},
            ),
            404,
            "career_profile_not_found",
        )["code"]
        codes["list_revisions"] = expect_error(
            cb.get(f"/api/v1/career-profiles/{pa['id']}/revisions"), 404, "career_profile_not_found"
        )["code"]
        codes["create_revision"] = expect_error(
            _create_revision(
                cb, engine, pa["id"], body=_revision_body(skill_ids=[str(uuid.uuid4())])
            ),
            404,
            "career_profile_not_found",
        )["code"]
        codes["get_revision"] = expect_error(
            cb.get(f"/api/v1/career-profile-revisions/{ra['id']}"),
            404,
            "profile_revision_not_found",
        )["code"]
        codes["confirm_revision"] = expect_error(
            _confirm(cb, ra["id"]), 404, "profile_revision_not_found"
        )["code"]
        assert _confirm(ca, ra["id"]).status_code == 200
        gap_resp = _gap(ca, ra["id"], analysis_id)
        assert gap_resp.status_code == 201, gap_resp.text
        gid = gap_resp.json()["id"]
        codes["get_gap"] = expect_error(
            cb.get(f"/api/v1/gap-analyses/{gid}"), 404, "gap_analysis_not_found"
        )["code"]
        codes["get_items"] = expect_error(
            cb.get(f"/api/v1/gap-analyses/{gid}/items"), 404, "gap_analysis_not_found"
        )["code"]
        codes["get_recommendations"] = expect_error(
            cb.get(f"/api/v1/gap-analyses/{gid}/recommendations"), 404, "gap_analysis_not_found"
        )["code"]
        codes["get_snapshot"] = expect_error(
            cb.get(f"/api/v1/gap-analyses/{gid}/snapshot"), 404, "gap_analysis_not_found"
        )["code"]
        codes["confirm_gap"] = expect_error(
            cb.post(
                f"/api/v1/gap-analyses/{gid}/confirm",
                json={},
                headers={"Idempotency-Key": new_key()},
            ),
            404,
            "gap_analysis_not_found",
        )["code"]
        # B data unchanged / no cross writes
        row = db_row(
            engine,
            "SELECT title, status, updated_at FROM career_profiles WHERE id = :id",
            id=uuid.UUID(pa["id"]),
        )
        assert row.title == "N02 A profile SECRET-A-TITLE" and row.status == "active"
        assert (
            db_scalar(engine, "SELECT status FROM gap_analyses WHERE id = :id", id=uuid.UUID(gid))
            == "draft"
        )
        assert gid not in {
            i["id"] for i in cb.get("/api/v1/gap-analyses?limit=200").json()["items"]
        }
        # A rows were not locked: A can still patch immediately.
        fresh = ca.get(f"/api/v1/career-profiles/{pa['id']}").json()
        upd = ca.patch(
            f"/api/v1/career-profiles/{pa['id']}",
            json={"expected_updated_at": fresh["updated_at"], "title": "N02 A renamed"},
            headers={"Idempotency-Key": new_key()},
        )
        assert upd.status_code == 200, upd.text
        note("codes", codes)


def test_d05_g01_n03_lists_only_return_current_owner(engine: Engine) -> None:
    owner_a, owner_b = _owner("n03a"), _owner("n03b")
    with d05_client(engine, owner_a) as ca, d05_client(engine, owner_b) as cb:
        a_ids = [_create_profile(ca, f"N03 A {i}")["id"] for i in range(2)]
        b_ids = [_create_profile(cb, f"N03 B {i}")["id"] for i in range(2)]
        analysis_id, _ = _create_active_mapping(ca, engine)
        gaps: dict[str, list[str]] = {"a": [], "b": []}
        for client, ids, bucket in ((ca, a_ids, "a"), (cb, b_ids, "b")):
            for pid in ids[:1]:
                r = _create_revision(client, engine, pid)
                assert r.status_code == 201, r.text
                assert _confirm(client, r.json()["id"]).status_code == 200
                g = _gap(client, r.json()["id"], analysis_id)
                assert g.status_code == 201, g.text
                gaps[bucket].append(g.json()["id"])
        a_list = [i["id"] for i in ca.get("/api/v1/career-profiles?limit=200").json()["items"]]
        b_list = [i["id"] for i in cb.get("/api/v1/career-profiles?limit=200").json()["items"]]
        assert set(a_ids) <= set(a_list) and not set(b_ids) & set(a_list)
        assert set(b_ids) <= set(b_list) and not set(a_ids) & set(b_list)
        a_gaps = [i["id"] for i in ca.get("/api/v1/gap-analyses?limit=200").json()["items"]]
        b_gaps = [i["id"] for i in cb.get("/api/v1/gap-analyses?limit=200").json()["items"]]
        assert set(gaps["a"]) <= set(a_gaps) and not set(gaps["b"]) & set(a_gaps)
        assert set(gaps["b"]) <= set(b_gaps) and not set(gaps["a"]) & set(b_gaps)
        # pagination still owner-scoped
        page = ca.get("/api/v1/career-profiles?limit=1").json()
        assert len(page["items"]) == 1 and page["items"][0]["id"] in a_list
        note("a_profiles", len(a_list), "b_profiles", len(b_list))


def test_d05_g01_n04_no_owner_or_foreign_data_leak(
    engine: Engine, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    owner = f"d05leakowner{uuid.uuid4().hex[:12]}"
    other_owner = _owner("n04other")
    secret_title = f"OTHER-SECRET-{uuid.uuid4().hex[:10]}"
    with d05_client(engine, other_owner) as co:
        other_profile = _create_profile(co, secret_title)
    texts: list[str] = []
    bodies: list[dict[str, Any]] = []
    with d05_client(engine, owner) as client:
        r = client.post(
            "/api/v1/career-profiles",
            json={"title": "N04 own"},
            headers={"Idempotency-Key": new_key()},
        )
        assert r.status_code == 201
        p = r.json()
        texts.append(r.text)
        bodies.append(p)
        rr = _create_revision(client, engine, p["id"])
        assert rr.status_code == 201, rr.text
        texts.append(rr.text)
        bodies.append(rr.json())
        rid = rr.json()["id"]
        cf = _confirm(client, rid)
        assert cf.status_code == 200
        texts.append(cf.text)
        bodies.append(cf.json())
        detail = client.get(f"/api/v1/career-profiles/{p['id']}")
        texts.append(detail.text)
        bodies.append(detail.json())
        rev_detail = client.get(f"/api/v1/career-profile-revisions/{rid}")
        texts.append(rev_detail.text)
        bodies.append(rev_detail.json())
        err404 = client.get(f"/api/v1/career-profiles/{other_profile['id']}")
        texts.append(err404.text)
        bodies.append(rpc(err404))
        err422 = client.post(
            "/api/v1/career-profiles", json={"title": ""}, headers={"Idempotency-Key": new_key()}
        )
        texts.append(err422.text)
        bodies.append(rpc(err422))
        err_bad = client.post(
            "/api/v1/career-profiles", json={"title": "x"}, headers={"Idempotency-Key": new_key()}
        )
        # valid 201 is fine; skip
        texts.append(err_bad.text)
        bodies.append(rpc(err_bad))
    joined = "\n".join(texts)
    assert owner not in joined
    assert other_owner not in joined
    assert secret_title not in joined
    assert other_profile["id"] not in joined
    for body in bodies:
        assert_no_keys(body)
    log_text = caplog.text
    assert owner not in log_text
    assert other_owner not in log_text
    assert secret_title not in log_text
    note("responses_checked", len(texts), "owner_leaked", False, "foreign_leaked", False)


def test_d05_g01_n05_invalid_owner_config_fails_settings_load(engine: Engine) -> None:
    bad_values = [
        "",
        "   ",
        " leading",
        "trailing ",
        "x" * 101,
        "a\x00b",
        "a\tb",
        "a\nb",
        "a\x7fb",
        "\x01abc",
    ]
    rejected = []
    for value in bad_values:
        with pytest.raises(ValidationError):
            Settings(_env_file=None, p3_owner_id=value)
        rejected.append(repr(value))
    assert Settings(_env_file=None, p3_owner_id="valid-owner").p3_owner_id == "valid-owner"
    note("rejected_values", rejected)


def test_d05_g01_n06_gap_with_foreign_owner_revision_rejected(engine: Engine) -> None:
    owner_a, owner_b = _owner("n06a"), _owner("n06b")
    with d05_client(engine, owner_a) as ca, d05_client(engine, owner_b) as cb:
        pa = _create_profile(ca, "N06 A")
        ra = _create_revision(ca, engine, pa["id"])
        assert ra.status_code == 201, ra.text
        rid = ra.json()["id"]
        assert _confirm(ca, rid).status_code == 200
        analysis_id, _ = _create_active_mapping(ca, engine)
        gaps0 = db_scalar(engine, "SELECT count(*) FROM gap_analyses")
        resp = _gap(cb, rid, analysis_id)
        body = expect_error(resp, 404, "profile_revision_not_found")
        assert db_scalar(engine, "SELECT count(*) FROM gap_analyses") == gaps0
        assert (
            db_scalar(
                engine,
                "SELECT count(*) FROM gap_analyses WHERE career_profile_revision_id = :r",
                r=uuid.UUID(rid),
            )
            == 0
        )
        note("cross_revision_gap", body["code"], "gaps_unchanged", True)


def test_d05_g01_n07_cross_revision_and_cross_owner_m1_references(engine: Engine) -> None:
    owner = _owner("n07")
    with d05_client(engine, owner) as client:
        p = _create_profile(client, "N07")
        # (1) Public payload cannot express row ids/revision ids (extra=forbid).
        body1 = _revision_body(skill_ids=[str(uuid.uuid4())])
        body1["education_records"][0]["id"] = str(uuid.uuid4())
        r1 = _create_revision(client, engine, p["id"], body=body1)
        b1 = expect_error(r1, 422, "validation_error")
        # (2) Unknown client_ref in evidence -> 422 cross_revision_reference.
        body2 = _revision_body(skill_ids=[str(uuid.uuid4())])
        body2["profile_skills"][0]["evidence"][1]["education_record_ref"] = "does-not-exist"
        r2 = _create_revision(client, engine, p["id"], body=body2)
        assert r2.status_code == 422, r2.text
        b2 = rpc(r2)
        assert b2["code"] in ("cross_revision_reference", "validation_error"), b2
        # (3) Historical dirty data fixture: re-point an evidence row to another revision-owned
        # education row.
        sk = _insert_skill(engine)
        rev1 = _create_revision(client, engine, p["id"], skill_ids=[sk])
        assert rev1.status_code == 201, rev1.text
        rev1_id = rev1.json()["id"]
        rev2 = _create_revision(client, engine, p["id"], skill_ids=[sk])
        assert rev2.status_code == 201, rev2.text
        rev2_id = rev2.json()["id"]
        other_edu = db_scalar(
            engine,
            "SELECT id FROM education_records WHERE revision_id = :r LIMIT 1",
            r=uuid.UUID(rev2_id),
        )
        assert other_edu is not None
        with engine.begin() as conn:
            from sqlalchemy import text as _text

            conn.execute(
                _text(
                    "UPDATE career_skill_evidence SET education_record_id = :edu WHERE revision_id "
                    "= :rev AND evidence_kind = 'education_record'"
                ),
                {"edu": other_edu, "rev": uuid.UUID(rev1_id)},
            )
        dirty = client.get(f"/api/v1/career-profile-revisions/{rev1_id}")
        dirty_body = rpc(dirty)
        note("dirty_fixture_status", dirty.status_code)
        note("dirty_fixture_code", dirty_body.get("code"))
        # fail-closed: the Service must not serve a revision whose child references another
        # revision.
        assert dirty.status_code >= 400, dirty_body
        assert dirty_body.get("code") in ("internal_error", "cross_revision_reference"), dirty_body
        note("public_id_extra", b1["code"], "unknown_ref", b2["code"])


def test_d05_g01_n08_owner_change_hides_old_data_until_restored(engine: Engine) -> None:
    owner_a, owner_b = _owner("n08a"), _owner("n08b")
    with d05_client(engine, owner_a) as ca:
        pa = _create_profile(ca, "N08 A")
        ra = _create_revision(ca, engine, pa["id"])
        assert ra.status_code == 201
        rid = ra.json()["id"]
        assert _confirm(ca, rid).status_code == 200
        analysis_id, _ = _create_active_mapping(ca, engine)
        gr = _gap(ca, rid, analysis_id)
        assert gr.status_code == 201, gr.text
        gid = gr.json()["id"]
    with d05_client(engine, owner_b) as cb:
        assert expect_error(
            cb.get(f"/api/v1/career-profiles/{pa['id']}"), 404, "career_profile_not_found"
        )
        assert expect_error(cb.get(f"/api/v1/gap-analyses/{gid}"), 404, "gap_analysis_not_found")
        assert pa["id"] not in {
            i["id"] for i in cb.get("/api/v1/career-profiles?limit=200").json()["items"]
        }
        assert gid not in {
            i["id"] for i in cb.get("/api/v1/gap-analyses?limit=200").json()["items"]
        }
    assert (
        db_scalar(
            engine, "SELECT owner_id FROM career_profiles WHERE id = :id", id=uuid.UUID(pa["id"])
        )
        == owner_a
    )
    assert (
        db_scalar(
            engine, "SELECT owner_id FROM career_profiles WHERE id = :id", id=uuid.UUID(pa["id"])
        )
        != owner_b
    )
    with d05_client(engine, owner_a) as ca2:
        assert ca2.get(f"/api/v1/career-profiles/{pa['id']}").status_code == 200
        assert ca2.get(f"/api/v1/gap-analyses/{gid}").status_code == 200
        assert pa["id"] in {
            i["id"] for i in ca2.get("/api/v1/career-profiles?limit=200").json()["items"]
        }
    note("hidden_after_switch", True, "db_owner_unchanged", True, "readable_after_restore", True)


def test_d05_g01_b01_owner_length_and_unicode_boundaries(engine: Engine) -> None:
    owners = ["a", "o" * 100, "用户-αβγ-owner"]
    stored = {}
    for owner in owners:
        with d05_client(engine, owner) as client:
            p = _create_profile(client, f"B01 len {len(owner)}")
            row = db_row(
                engine,
                "SELECT owner_id FROM career_profiles WHERE id = :id",
                id=uuid.UUID(p["id"]),
            )
            assert row.owner_id == owner
            stored[owner[:12]] = row.owner_id
    with pytest.raises(ValidationError):
        Settings(_env_file=None, p3_owner_id="x" * 101)
    note("accepted_lengths", [len(o) for o in owners], "101_rejected", True)


def test_d05_g01_b02_default_owner_value_and_no_backfill(
    engine: Engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("P3_OWNER_ID", raising=False)
    settings = Settings(_env_file=None)
    assert settings.p3_owner_id == "local-workspace"
    explicit_other = _owner("b02other")
    with TestClient(create_app(settings=settings, engine=engine)) as default_client:
        p_default = _create_profile(default_client, "B02 default profile")
        assert (
            db_row(
                engine,
                "SELECT owner_id FROM career_profiles WHERE id = :id",
                id=uuid.UUID(p_default["id"]),
            ).owner_id
            == "local-workspace"
        )
        # Explicit same value reads the same data
        with d05_client(engine, "local-workspace") as same:
            same_ids = {
                i["id"] for i in same.get("/api/v1/career-profiles?limit=200").json()["items"]
            }
            assert p_default["id"] in same_ids
        # Explicit different value cannot see default owner rows and stores its own value (no
        # backfill)
        with d05_client(engine, explicit_other) as other:
            other_ids = {
                i["id"] for i in other.get("/api/v1/career-profiles?limit=200").json()["items"]
            }
            assert p_default["id"] not in other_ids
            p_other = _create_profile(other, "B02 explicit other")
            assert (
                db_row(
                    engine,
                    "SELECT owner_id FROM career_profiles WHERE id = :id",
                    id=uuid.UUID(p_other["id"]),
                ).owner_id
                == explicit_other
            )
        # default owner list unaffected by explicit owner row
        d_ids = {
            i["id"] for i in default_client.get("/api/v1/career-profiles?limit=200").json()["items"]
        }
        assert p_default["id"] in d_ids
        assert (
            db_row(
                engine,
                "SELECT owner_id FROM career_profiles WHERE id = :id",
                id=uuid.UUID(p_default["id"]),
            ).owner_id
            == "local-workspace"
        )
    note("default_value", "local-workspace", "no_implicit_backfill", True)


def test_d05_g01_c01_concurrent_owners_isolated_without_blocking(engine: Engine) -> None:
    owner_a, owner_b = _owner("c01a"), _owner("c01b")
    with d05_client(engine, owner_a) as ca:
        analysis_id, _ = _create_active_mapping(ca, engine)
    sk = _DEFAULT_SKILL[0]

    def worker(owner: str, tag: str) -> dict[str, Any]:
        with d05_client(engine, owner) as c:
            p = _create_profile(c, f"C01 {tag}")
            r = _create_revision(c, engine, p["id"], skill_ids=[sk])
            assert r.status_code == 201, r.text
            rid = r.json()["id"]
            assert _confirm(c, rid).status_code == 200
            g = _gap(c, rid, analysis_id)
            assert g.status_code == 201, g.text
            gid = g.json()["id"]
            own_profiles = {
                i["id"] for i in c.get("/api/v1/career-profiles?limit=200").json()["items"]
            }
            own_gaps = {i["id"] for i in c.get("/api/v1/gap-analyses?limit=200").json()["items"]}
            return {
                "owner": owner,
                "profile": p["id"],
                "gap": gid,
                "rev": rid,
                "profiles": own_profiles,
                "gaps": own_gaps,
            }

    with ThreadPoolExecutor(max_workers=2) as pool:
        fa = pool.submit(worker, owner_a, "A")
        fb = pool.submit(worker, owner_b, "B")
        ra, rb = fa.result(timeout=120), fb.result(timeout=120)
    assert ra["profile"] in ra["profiles"] and rb["profile"] not in ra["profiles"]
    assert rb["profile"] in rb["profiles"] and ra["profile"] not in rb["profiles"]
    assert ra["gap"] in ra["gaps"] and rb["gap"] not in ra["gaps"]
    assert rb["gap"] in rb["gaps"] and ra["gap"] not in rb["gaps"]
    assert (
        db_scalar(
            engine,
            "SELECT owner_id FROM career_profiles WHERE id = :id",
            id=uuid.UUID(ra["profile"]),
        )
        == owner_a
    )
    assert (
        db_scalar(
            engine,
            "SELECT owner_id FROM career_profiles WHERE id = :id",
            id=uuid.UUID(rb["profile"]),
        )
        == owner_b
    )
    note("concurrent_owners_ok", True, "cross_visible", False)


def test_d05_g01_c02_runtime_config_fixed_restart_switches_scope(
    engine: Engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    owner_a, owner_b = _owner("c02a"), _owner("c02b")
    monkeypatch.setenv("P3_OWNER_ID", owner_a)
    settings_a = Settings(_env_file=None)
    assert settings_a.p3_owner_id == owner_a
    app_a = create_app(settings=settings_a, engine=engine)
    with TestClient(app_a) as ca:
        p = _create_profile(ca, "C02 runtime fixed")
        # Changing the env var does not change the running app scope.
        monkeypatch.setenv("P3_OWNER_ID", owner_b)
        assert app_a.state.settings.p3_owner_id == owner_a
        assert ca.get(f"/api/v1/career-profiles/{p['id']}").status_code == 200
        # Restart-like new Settings picks up the new env value.
        settings_b = Settings(_env_file=None)
        assert settings_b.p3_owner_id == owner_b
        with TestClient(create_app(settings=settings_b, engine=engine)) as cb:
            assert cb.get(f"/api/v1/career-profiles/{p['id']}").status_code == 404
            assert p["id"] not in {
                i["id"] for i in cb.get("/api/v1/career-profiles?limit=200").json()["items"]
            }
            assert (
                db_scalar(
                    engine,
                    "SELECT owner_id FROM career_profiles WHERE id = :id",
                    id=uuid.UUID(p["id"]),
                )
                == owner_a
            )
        # Restoring the old config makes the data readable again.
        monkeypatch.setenv("P3_OWNER_ID", owner_a)
        with TestClient(create_app(settings=Settings(_env_file=None), engine=engine)) as ca2:
            assert ca2.get(f"/api/v1/career-profiles/{p['id']}").status_code == 200
    note("runtime_scope_fixed", True, "restart_switches", True, "old_data_preserved", True)
