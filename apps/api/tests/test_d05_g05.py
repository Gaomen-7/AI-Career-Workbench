"""D05 ID-level acceptance: G05 assessment origin permissions and RuleAssessmentService."""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.domain.p2.entities import EngineeringEvidence
from app.domain.project.entities import Project
from app.services import gap_analyses as gap_service
from app.services.rule_assessment_service import RuleAssessmentService
from app.services.skill_catalog import SeedCatalogService
from tests.d05_support import (
    d05_client,
    db_scalar,
    expect_error,
    make_d05_evidence,
    new_key,
    note,
    record_db_env,
)
from tests.test_migration_0002 import ensure_test_database, upgrade_head_guarded
from tests.test_p3_gap_api import (
    _create_active_mapping,
    _generate_gap,
    _skill_ids,
)
from tests.test_p3_gap_api import _revision_body as _gap_revision_body
from tests.test_p3_profiles_api import _insert_skill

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
    yield eng
    eng.dispose()


@pytest.fixture(autouse=True)
def _d05_evidence(request: pytest.FixtureRequest) -> Iterator[None]:
    yield from make_d05_evidence(request)


def _owner(tag: str = "g05") -> str:
    return f"d05-{tag}-{uuid.uuid4().hex[:12]}"


def _profile(client: TestClient, title: str = "G05 Profile") -> dict[str, Any]:
    r = client.post(
        "/api/v1/career-profiles", json={"title": title}, headers={"Idempotency-Key": new_key()}
    )
    assert r.status_code == 201, r.text
    return r.json()


def _skill_entry(
    skill_id: str,
    *,
    self_t: int | None = None,
    self_p: int | None = None,
    manual: dict[str, Any] | None = None,
    evidence: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    entry: dict[str, Any] = {
        "skill_id": skill_id,
        "self_assessed_theory_level": self_t,
        "self_assessed_practice_level": self_p,
    }
    if manual is not None:
        entry["manual_review"] = manual
    entry["evidence"] = (
        evidence
        if evidence is not None
        else [
            {
                "evidence_kind": "self_declaration",
                "support_role": "primary",
                "note": "synthetic declaration",
            }
        ]
    )
    return entry


def _post_rev(
    client: TestClient, profile_id: str, skills: list[dict[str, Any]], key: str | None = None
) -> Any:
    return client.post(
        f"/api/v1/career-profiles/{profile_id}/revisions",
        json={"profile_skills": skills},
        headers={"Idempotency-Key": key or new_key()},
    )


def _detail(client: TestClient, revision_id: str) -> dict[str, Any]:
    r = client.get(f"/api/v1/career-profile-revisions/{revision_id}")
    assert r.status_code == 200, r.text
    return r.json()


def _assessments_by_origin(ps: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {a["assessment_origin"]: a for a in ps["assessments"]}


def test_d05_g05_p01_self_assessed_generates_self_declared(engine: Engine) -> None:
    owner = _owner("p01")
    sk = _insert_skill(engine)
    with d05_client(engine, owner) as client:
        p = _profile(client)
        rev = _post_rev(client, p["id"], [_skill_entry(sk, self_t=3, self_p=2)])
        assert rev.status_code == 201, rev.text
        d = _detail(client, rev.json()["id"])
        ps = d["profile_skills"][0]
        by = _assessments_by_origin(ps)
        assert "self_declared" in by
        sd = by["self_declared"]
        assert (sd["assessed_theory_level"], sd["assessed_practice_level"]) == (3, 2)
        assert sd["rule_version"] is None and sd["summary"] is None
        assert "manual_review" not in by
        assert ps["self_assessed_theory_level"] == 3 and ps["self_assessed_practice_level"] == 2
        note("origins", sorted(by), "self_declared_levels", [3, 2])


def test_d05_g05_p02_manual_review_variants_generate_one_row(engine: Engine) -> None:
    owner = _owner("p02")
    s1, s2, s3 = (_insert_skill(engine) for _ in range(3))
    with d05_client(engine, owner) as client:
        p = _profile(client)
        rev = _post_rev(
            client,
            p["id"],
            [
                _skill_entry(
                    s1,
                    manual={
                        "assessed_theory_level": 4,
                        "assessed_practice_level": 3,
                        "summary": "both dims",
                    },
                ),
                _skill_entry(s2, manual={"assessed_theory_level": 2, "summary": "single dim"}),
                _skill_entry(s3, manual={"summary": "empty conclusion"}),
            ],
        )
        assert rev.status_code == 201, rev.text
        d = _detail(client, rev.json()["id"])
        by_skill = {ps["skill_id"]: ps for ps in d["profile_skills"]}
        m1 = _assessments_by_origin(by_skill[s1])
        m2 = _assessments_by_origin(by_skill[s2])
        m3 = _assessments_by_origin(by_skill[s3])
        assert set(m1) == {"manual_review"} and sorted(
            m1["manual_review"]["assessed_theory_level"] for _ in [0]
        ) == [4]
        assert (
            m1["manual_review"]["assessed_theory_level"],
            m1["manual_review"]["assessed_practice_level"],
        ) == (4, 3)
        assert (
            m1["manual_review"]["rule_version"] is None
            and m1["manual_review"]["summary"] == "both dims"
        )
        assert (
            m2["manual_review"]["assessed_theory_level"],
            m2["manual_review"]["assessed_practice_level"],
        ) == (2, None)
        assert m2["manual_review"]["summary"] == "single dim"
        assert (
            m3["manual_review"]["assessed_theory_level"],
            m3["manual_review"]["assessed_practice_level"],
        ) == (None, None)
        assert m3["manual_review"]["summary"] == "empty conclusion"
        for ps in by_skill.values():
            assert (
                sum(1 for a in ps["assessments"] if a["assessment_origin"] == "manual_review") == 1
            )
        note("manual_review_variants", ["both", "single", "null"], "one_row_each", True)


def test_d05_g05_p03_self_assessment_triggers_rule_assessment_service(engine: Engine) -> None:
    owner = _owner("p03")
    sk = _insert_skill(engine)
    with d05_client(engine, owner) as client:
        p = _profile(client)
        rev = _post_rev(client, p["id"], [_skill_entry(sk, self_t=3, self_p=2)])
        assert rev.status_code == 201, rev.text
        ps = _detail(client, rev.json()["id"])["profile_skills"][0]
        by = _assessments_by_origin(ps)
        assert "rule_based" in by and "self_declared" in by
        rb = by["rule_based"]
        assert rb["rule_version"] == "m1-assessments-1.0"
        assert (rb["assessed_theory_level"], rb["assessed_practice_level"]) == (3, 2)
        assert rb["summary"] is None
        assert (
            by["self_declared"]["assessed_theory_level"],
            by["self_declared"]["assessed_practice_level"],
        ) == (3, 2)
        note("rule_version", rb["rule_version"], "coexists_with", sorted(by))


def test_d05_g05_p04_both_null_self_assessment_generates_no_rows(engine: Engine) -> None:
    owner = _owner("p04")
    s1, s2 = (_insert_skill(engine) for _ in range(2))
    with d05_client(engine, owner) as client:
        p = _profile(client)
        rev = _post_rev(
            client,
            p["id"],
            [
                _skill_entry(s1, self_t=None, self_p=None),
                _skill_entry(s2, self_t=None, self_p=None, manual={"summary": "explicit empty"}),
            ],
        )
        assert rev.status_code == 201, rev.text
        d = _detail(client, rev.json()["id"])
        by_skill = {ps["skill_id"]: ps for ps in d["profile_skills"]}
        assert by_skill[s1]["assessments"] == []
        m = _assessments_by_origin(by_skill[s2])
        assert set(m) == {"manual_review"}
        assert (
            m["manual_review"]["assessed_theory_level"],
            m["manual_review"]["assessed_practice_level"],
        ) == (None, None)
        note("no_rows_for_null_self", True, "manual_review_null_row", True)


def test_d05_g05_p05_four_sources_preserved_and_m3_priority(engine: Engine) -> None:
    owner = _owner("p05")
    skills = _skill_ids(engine)
    py = skills["programming.python"]
    body = _gap_revision_body(engine)
    body["profile_skills"] = [
        _skill_entry(
            py,
            self_t=2,
            self_p=3,
            manual={
                "assessed_theory_level": 4,
                "assessed_practice_level": None,
                "summary": "review",
            },
        )
    ]
    with d05_client(engine, owner) as client:
        p = _profile(client, "G05 P05")
        rev = client.post(
            f"/api/v1/career-profiles/{p['id']}/revisions",
            json=body,
            headers={"Idempotency-Key": new_key()},
        )
        assert rev.status_code == 201, rev.text
        rid = rev.json()["id"]
        d = _detail(client, rid)
        ps = d["profile_skills"][0]
        by = _assessments_by_origin(ps)
        assert set(by) == {"manual_review", "rule_based", "self_declared"}
        conf = client.post(
            f"/api/v1/career-profile-revisions/{rid}/confirm",
            json={},
            headers={"Idempotency-Key": new_key()},
        )
        assert conf.status_code == 200, conf.text
        analysis_id, _ = _create_active_mapping(client, engine)
        gap = _generate_gap(client, rid, analysis_id)
        assert gap.status_code == 201, gap.text
        gid = gap.json()["id"]
        items = client.get(f"/api/v1/gap-analyses/{gid}/items?limit=200")
        assert items.status_code == 200, items.text
        item = next(i for i in items.json()["items"] if i["target_skill_id"] == py)
        lv = item["level_evaluation"]
        expected_sources = ["manual_review", "rule_based", "self_declared", "self_assessed"]
        theory = lv["theory"]
        practice = lv["practice"]
        assert [c["source"] for c in theory["candidates"]] == expected_sources
        assert [(c["source"], c["level"]) for c in theory["candidates"]] == [
            ("manual_review", 4),
            ("rule_based", 2),
            ("self_declared", 2),
            ("self_assessed", 2),
        ]
        assert [(c["source"], c["level"]) for c in practice["candidates"]] == [
            ("manual_review", None),
            ("rule_based", 3),
            ("self_declared", 3),
            ("self_assessed", 3),
        ]
        assert (theory["known_level"], theory["level_source"]) == (4, "manual_review")
        assert (practice["known_level"], practice["level_source"]) == (3, "rule_based")
        assert theory["required_level"] == 3 and practice["required_level"] == 3
        note("candidates_theory", [(c["source"], c["level"]) for c in theory["candidates"]])
        note(
            "known",
            {
                "theory": [theory["known_level"], theory["level_source"]],
                "practice": [practice["known_level"], practice["level_source"]],
            },
        )


def test_d05_g05_n01_public_request_cannot_forge_assessment_origin(engine: Engine) -> None:
    owner = _owner("n01")
    sk = _insert_skill(engine)
    variants = {
        "skill_level_origin": {"assessment_origin": "manual_review"},
        "manual_origin": {
            "manual_review": {"assessed_theory_level": 4, "assessment_origin": "manual_review"}
        },
        "manual_rule_version": {
            "manual_review": {"assessed_theory_level": 4, "rule_version": "m1-assessments-1.0"}
        },
        "manual_system_verified": {
            "manual_review": {"assessed_theory_level": 4, "system_verified": True}
        },
        "skill_rule_based": {"rule_based": {"assessed_theory_level": 4}},
    }
    with d05_client(engine, owner) as client:
        p = _profile(client)
        for name, extra in variants.items():
            entry = _skill_entry(sk, self_t=3, self_p=2)
            for key, value in extra.items():
                if key == "manual_review" and isinstance(value, dict):
                    entry.setdefault("manual_review", {}).update(value)
                else:
                    entry[key] = value
            resp = _post_rev(client, p["id"], [entry], key=new_key())
            expect_error(resp, 422, "validation_error")
            note(f"case_{name}", 422)
        assert (
            db_scalar(
                engine,
                "SELECT count(*) FROM career_profile_revisions WHERE profile_id = :p",
                p=uuid.UUID(p["id"]),
            )
            == 0
        )
        note("revisions_written", 0)


def test_d05_g05_n02_no_public_rule_assessment_route_or_creation(engine: Engine) -> None:
    owner = _owner("n02")
    with d05_client(engine, owner) as client:
        r1 = client.post("/api/v1/rule-assessments", json={})
        b1 = expect_error(r1, 404, "http_404")
        r2 = client.get("/api/v1/rule-assessments")
        expect_error(r2, 404, "http_404")
        r3 = client.post("/api/v1/rule-assessments/evaluate", json={})
        expect_error(r3, 404, "http_404")
        paths = list(client.get("/openapi.json").json()["paths"].keys())
        assert not [p for p in paths if "rule" in p.lower()], paths
        assert not [p for p in paths if p.endswith("/seed-import") or "seed" in p.lower()], paths
        # public write endpoints cannot create rule_based rows
        before = db_scalar(
            engine, "SELECT count(*) FROM skill_assessments WHERE assessment_origin = 'rule_based'"
        )
        _insert_skill(engine)
        _profile(client)
        # only M1 revision creation (with non-null self assessment) yields rule_based; no direct
        # path exists
        note("rule_assessments_codes", [b1["code"]], "openapi_rule_paths", [])
        assert before == db_scalar(
            engine, "SELECT count(*) FROM skill_assessments WHERE assessment_origin = 'rule_based'"
        )


def test_d05_g05_n03_db_check_rejects_system_verified_origin(engine: Engine) -> None:
    owner = _owner("n03")
    sk = _insert_skill(engine)
    with d05_client(engine, owner) as client:
        p = _profile(client)
        rev = _post_rev(client, p["id"], [_skill_entry(sk, self_t=3, self_p=2)])
        assert rev.status_code == 201, rev.text
        rid = rev.json()["id"]
        ps = db_scalar(
            engine, "SELECT id FROM profile_skills WHERE revision_id = :r", r=uuid.UUID(rid)
        )
        assert ps is not None
        count0 = db_scalar(
            engine,
            "SELECT count(*) FROM skill_assessments WHERE revision_id = :r",
            r=uuid.UUID(rid),
        )
        with pytest.raises(IntegrityError) as ei:
            with engine.begin() as conn:
                conn.execute(
                    text(
                        "INSERT INTO skill_assessments (id, revision_id, profile_skill_id, "
                        "assessment_origin, rule_version, assessed_theory_level, "
                        "assessed_practice_level, summary, created_at) "
                        "VALUES (:id, :rev, :ps, 'system_verified', NULL, 4, 4, NULL, now())"
                    ),
                    {"id": uuid.uuid4(), "rev": uuid.UUID(rid), "ps": ps},
                )
        assert "ck_skill_assessments_origin" in str(ei.value)
        assert (
            db_scalar(
                engine,
                "SELECT count(*) FROM skill_assessments WHERE revision_id = :r",
                r=uuid.UUID(rid),
            )
            == count0
        )
        note("db_check", "ck_skill_assessments_origin rejected system_verified")


def test_d05_g05_n04_duplicate_origin_unique_and_m3_fail_closed(engine: Engine) -> None:
    owner = _owner("n04")
    skills = _skill_ids(engine)
    py = skills["programming.python"]
    with d05_client(engine, owner) as client:
        p = _profile(client)
        rev = _post_rev(client, p["id"], [_skill_entry(py, self_t=3, self_p=2)])
        assert rev.status_code == 201, rev.text
        rid = rev.json()["id"]
        ps = db_scalar(
            engine, "SELECT id FROM profile_skills WHERE revision_id = :r", r=uuid.UUID(rid)
        )
        count0 = db_scalar(
            engine,
            "SELECT count(*) FROM skill_assessments WHERE revision_id = :r",
            r=uuid.UUID(rid),
        )
        # DB unique constraint rejects a second row for the same (profile_skill, origin)
        with pytest.raises(IntegrityError) as ei:
            with engine.begin() as conn:
                conn.execute(
                    text(
                        "INSERT INTO skill_assessments (id, revision_id, profile_skill_id, "
                        "assessment_origin, rule_version, assessed_theory_level, "
                        "assessed_practice_level, summary, created_at) "
                        "VALUES (:id, :rev, :ps, 'self_declared', NULL, 4, 4, NULL, now())"
                    ),
                    {"id": uuid.uuid4(), "rev": uuid.UUID(rid), "ps": ps},
                )
        assert "uq_skill_assessments_skill_origin" in str(ei.value)
        assert (
            db_scalar(
                engine,
                "SELECT count(*) FROM skill_assessments WHERE revision_id = :r",
                r=uuid.UUID(rid),
            )
            == count0
        )
        # public input cannot produce two declarations of the same skill
        dup = _post_rev(
            client,
            p["id"],
            [_skill_entry(py, self_t=1, self_p=1), _skill_entry(py, self_t=2, self_p=2)],
        )
        expect_error(dup, 422, "duplicate_skill_declaration")
        # M3 read of bypassed duplicate assessments must fail closed (analysis_integrity_error)
        conf = client.post(
            f"/api/v1/career-profile-revisions/{rid}/confirm",
            json={},
            headers={"Idempotency-Key": new_key()},
        )
        assert conf.status_code == 200, conf.text
        analysis_id, _ = _create_active_mapping(client, engine)
        orig_children = gap_service.career_repo.revision_children

        def dup_children(session: Session, revision_id: uuid.UUID) -> dict[str, list[Any]]:
            children = orig_children(session, revision_id)
            extra = list(children["skill_assessments"])
            if children["skill_assessments"]:
                children["skill_assessments"] = extra + [children["skill_assessments"][0]]
            return children

        gap_service.career_repo.revision_children = dup_children
        try:
            from app.core.canonical import sha256_hex
            from app.domain.gap.schemas import GapAnalysisCreate

            payload = GapAnalysisCreate(
                career_profile_revision_id=uuid.UUID(rid), jd_analysis_id=uuid.UUID(analysis_id)
            )
            with Session(engine) as session:
                try:
                    with session.begin():
                        gap_service.generate_gap_analysis(
                            session,
                            owner_id=owner,
                            payload=payload,
                            idempotency_key=new_key(),
                            request_hash_value=sha256_hex({"n04": "inject"}),
                        )
                    outcome = "accepted"
                except AppError as exc:
                    outcome = exc.code
                finally:
                    session.rollback()
        finally:
            gap_service.career_repo.revision_children = orig_children
        assert outcome == "analysis_integrity_error", outcome
        note("unique_constraint", "uq_skill_assessments_skill_origin", "m3_outcome", outcome)


def test_d05_g05_b01_zero_four_null_boundaries(engine: Engine) -> None:
    owner = _owner("b01")
    s1, s2, s3, s4 = (_insert_skill(engine) for _ in range(4))
    with d05_client(engine, owner) as client:
        p = _profile(client)
        rev = _post_rev(
            client,
            p["id"],
            [
                _skill_entry(s1, self_t=0, self_p=0),
                _skill_entry(s2, self_t=4, self_p=None),
                _skill_entry(s3, self_t=None, self_p=None, manual={"summary": "empty"}),
                _skill_entry(
                    s4,
                    self_t=None,
                    self_p=None,
                    manual={
                        "assessed_theory_level": 0,
                        "assessed_practice_level": 4,
                        "summary": "zeros",
                    },
                ),
            ],
        )
        assert rev.status_code == 201, rev.text
        d = _detail(client, rev.json()["id"])
        by_skill = {ps["skill_id"]: ps for ps in d["profile_skills"]}
        a1 = _assessments_by_origin(by_skill[s1])
        assert (
            a1["self_declared"]["assessed_theory_level"],
            a1["self_declared"]["assessed_practice_level"],
        ) == (0, 0)
        assert (
            a1["rule_based"]["assessed_theory_level"],
            a1["rule_based"]["assessed_practice_level"],
        ) == (0, 0)
        a2 = _assessments_by_origin(by_skill[s2])
        assert (
            a2["self_declared"]["assessed_theory_level"],
            a2["self_declared"]["assessed_practice_level"],
        ) == (4, None)
        assert (
            a2["rule_based"]["assessed_theory_level"],
            a2["rule_based"]["assessed_practice_level"],
        ) == (4, None)
        a3 = _assessments_by_origin(by_skill[s3])
        assert set(a3) == {"manual_review"}
        assert (
            a3["manual_review"]["assessed_theory_level"],
            a3["manual_review"]["assessed_practice_level"],
        ) == (None, None)
        a4 = _assessments_by_origin(by_skill[s4])
        assert set(a4) == {"manual_review"}
        assert (
            a4["manual_review"]["assessed_theory_level"],
            a4["manual_review"]["assessed_practice_level"],
        ) == (0, 4)
        # direct pure rule: NULL stays NULL, 0 stays 0
        svc = RuleAssessmentService()
        assert svc.evaluate(self_assessed_theory_level=0, self_assessed_practice_level=0) == (0, 0)
        assert svc.evaluate(self_assessed_theory_level=None, self_assessed_practice_level=4) == (
            None,
            4,
        )
        assert svc.evaluate(self_assessed_theory_level=None, self_assessed_practice_level=None) == (
            None,
            None,
        )
        note(
            "zero_preserved",
            True,
            "null_not_zero",
            True,
            "empty_rule_no_row",
            "rule_based" not in a3,
        )


def test_d05_g05_b02_rule_output_independent_of_other_inputs(engine: Engine) -> None:
    matrix = [
        (0, 0),
        (0, None),
        (None, 0),
        (None, None),
        (4, 4),
        (4, None),
        (None, 4),
        (2, 3),
    ]
    svc = RuleAssessmentService()
    first = {
        str(pair): svc.evaluate(
            self_assessed_theory_level=pair[0], self_assessed_practice_level=pair[1]
        )
        for pair in matrix
    }
    # mutate unrelated data: new skills, P2 rows, catalog description change
    _insert_skill(engine)
    with Session(engine) as session:
        project = Project(name="G05 B02 P2 " + uuid.uuid4().hex[:6])
        session.add(project)
        session.flush()
        session.add(
            EngineeringEvidence(
                project_id=project.id,
                source_type="user_uploaded",
                evidence_type="implementation",
                title="synthetic",
                description="synthetic",
                source_reference="synthetic://b02",
                locator_json={},
                content_hash=None,
                verification_status="unverified",
                verification_json=None,
                created_by=None,
            )
        )
        session.commit()
    second = {
        str(pair): svc.evaluate(
            self_assessed_theory_level=pair[0], self_assessed_practice_level=pair[1]
        )
        for pair in matrix
    }
    assert first == second
    source = Path("app/services/rule_assessment_service.py").read_text(encoding="utf-8")
    assert "from app" not in source and "sqlalchemy" not in source and "requests" not in source
    note("matrix_stable", first)
    note("no_external_imports", True)


def test_d05_g05_i01_m3_reads_four_source_candidates_and_thresholds(engine: Engine) -> None:
    owner = _owner("i01")
    skills = _skill_ids(engine)
    py = skills["programming.python"]
    body = _gap_revision_body(engine)
    body["profile_skills"] = [
        _skill_entry(
            py,
            self_t=2,
            self_p=3,
            manual={
                "assessed_theory_level": 4,
                "assessed_practice_level": None,
                "summary": "review",
            },
        ),
    ]
    with d05_client(engine, owner) as client:
        p = _profile(client, "G05 I01")
        rev = client.post(
            f"/api/v1/career-profiles/{p['id']}/revisions",
            json=body,
            headers={"Idempotency-Key": new_key()},
        )
        assert rev.status_code == 201, rev.text
        rid = rev.json()["id"]
        conf = client.post(
            f"/api/v1/career-profile-revisions/{rid}/confirm",
            json={},
            headers={"Idempotency-Key": new_key()},
        )
        assert conf.status_code == 200, conf.text
        analysis_id, _ = _create_active_mapping(client, engine)
        gap = _generate_gap(client, rid, analysis_id)
        assert gap.status_code == 201, gap.text
        items = client.get(f"/api/v1/gap-analyses/{gap.json()['id']}/items?limit=200")
        assert items.status_code == 200
        all_items = items.json()["items"]
        py_items = [i for i in all_items if i["target_skill_id"] == py]
        assert py_items, all_items
        met_item = next(
            i for i in py_items if i["requirement_type"] == "required" and i["importance"] == "high"
        )
        lv = met_item["level_evaluation"]
        for dim, expected_known, expected_source, expected_status in (
            ("theory", 4, "manual_review", "met"),
            ("practice", 3, "rule_based", "met"),
        ):
            d = lv[dim]
            assert [c["source"] for c in d["candidates"]] == [
                "manual_review",
                "rule_based",
                "self_declared",
                "self_assessed",
            ]
            assert (d["known_level"], d["level_source"], d["status"]) == (
                expected_known,
                expected_source,
                expected_status,
            )
        # threshold comparison: preferred/medium python requirement uses (1,1) and is met
        pref_item = next(
            i
            for i in py_items
            if i["requirement_type"] == "preferred" and i["importance"] == "medium"
        )
        assert pref_item["required_theory_level"] == 1 and pref_item["required_practice_level"] == 1
        assert pref_item["level_evaluation"]["theory"]["status"] == "met"
        assert pref_item["level_evaluation"]["practice"]["status"] == "met"
        assert pref_item["level_evaluation"]["theory"]["required_level"] == 1
        # below-threshold check: required item with theory=2 against required 3 would be below;
        # verify mapping of status rule directly
        from app.domain.gap.rules import evaluate_levels, thresholds_for

        assert thresholds_for("required", "high") == (3, 3, "hard")
        assert thresholds_for("preferred", "medium") == (1, 1, "soft")
        low = evaluate_levels(
            has_profile_skill=True,
            assessments=[],
            self_assessed_theory=2,
            self_assessed_practice=2,
            required_theory=3,
            required_practice=3,
            profile_skill_id="ps",
        )
        assert low["theory"]["status"] == "below" and low["practice"]["status"] == "below"
        note(
            "item_level",
            {
                "theory": [lv["theory"]["known_level"], lv["theory"]["level_source"]],
                "practice": [lv["practice"]["known_level"], lv["practice"]["level_source"]],
            },
        )
        note("thresholds", {"required_high": [3, 3], "preferred_medium": [1, 1]})


def test_d05_g05_i02_non_user_evidence_does_not_promote_levels(engine: Engine) -> None:
    owner = _owner("i02")
    skills = _skill_ids(engine)
    py = skills["programming.python"]
    with Session(engine) as session:
        project = Project(name="G05 I02 P2 " + uuid.uuid4().hex[:6])
        session.add(project)
        session.flush()
        ids: dict[str, str] = {}
        for source_type, verification, verification_json in (
            ("git_metadata", "unverified", None),
            ("agent_reported", "unverified", None),
            ("system_verified", "system_verified", {"method": "synthetic"}),
        ):
            row = EngineeringEvidence(
                project_id=project.id,
                source_type=source_type,
                evidence_type="implementation",
                title=f"synthetic {source_type}",
                description="synthetic",
                source_reference=f"synthetic://{source_type}",
                locator_json={},
                content_hash=None,
                verification_status=verification,
                verification_json=verification_json,
                created_by=None,
            )
            session.add(row)
            session.flush()
            ids[source_type] = str(row.id)
        session.commit()
    evidence = [
        {
            "evidence_kind": "engineering_evidence",
            "support_role": "primary",
            "engineering_evidence_id": ids["git_metadata"],
        },
        {
            "evidence_kind": "engineering_evidence",
            "support_role": "primary",
            "engineering_evidence_id": ids["system_verified"],
        },
        {
            "evidence_kind": "engineering_evidence",
            "support_role": "primary",
            "engineering_evidence_id": ids["agent_reported"],
        },
        {"evidence_kind": "self_declaration", "support_role": "context", "note": "context only"},
    ]
    body = _gap_revision_body(engine)
    body["profile_skills"] = [
        _skill_entry(py, self_t=None, self_p=None, manual=None, evidence=evidence)
    ]
    with d05_client(engine, owner) as client:
        p = _profile(client, "G05 I02")
        rev = client.post(
            f"/api/v1/career-profiles/{p['id']}/revisions",
            json=body,
            headers={"Idempotency-Key": new_key()},
        )
        assert rev.status_code == 201, rev.text
        rid = rev.json()["id"]
        d = _detail(client, rid)
        ps = d["profile_skills"][0]
        assert ps["assessments"] == [], ps["assessments"]
        conf = client.post(
            f"/api/v1/career-profile-revisions/{rid}/confirm",
            json={},
            headers={"Idempotency-Key": new_key()},
        )
        assert conf.status_code == 200, conf.text
        analysis_id, _ = _create_active_mapping(client, engine)
        gap = _generate_gap(client, rid, analysis_id)
        assert gap.status_code == 201, gap.text
        items = client.get(f"/api/v1/gap-analyses/{gap.json()['id']}/items?limit=200")
        assert items.status_code == 200
        py_items = [i for i in items.json()["items"] if i["target_skill_id"] == py]
        assert py_items
        req_item = next(
            i for i in py_items if i["requirement_type"] == "required" and i["importance"] == "high"
        )
        lv = req_item["level_evaluation"]
        assert lv["theory"]["known_level"] is None and lv["theory"]["level_source"] is None
        assert lv["practice"]["known_level"] is None and lv["practice"]["level_source"] is None
        assert all(c["level"] is None for c in lv["theory"]["candidates"])
        ev = req_item["evidence_summary"]
        assert ev["supporting_count"] == 0, ev
        assert ev["total_evidence_count"] == 4
        reasons = {e["evidence_kind"]: e["support_limit_reason"] for e in ev["evidence_items"]}
        assert reasons["self_declaration"] == "context_only"
        for e in ev["evidence_items"]:
            if e["evidence_kind"] == "engineering_evidence":
                assert e["counts_as_capability_support"] is False
                assert e["support_limit_reason"] is not None
        note(
            "assessments",
            0,
            "supporting_count",
            ev["supporting_count"],
            "total",
            ev["total_evidence_count"],
        )
        note("limit_reasons", reasons)


def test_d05_g05_n05_duplicate_skill_id_rejected_without_writes(engine: Engine) -> None:
    owner = _owner("n05")
    sk = _insert_skill(engine)
    with d05_client(engine, owner) as client:
        p = _profile(client)
        resp = _post_rev(
            client,
            p["id"],
            [_skill_entry(sk, self_t=1, self_p=1), _skill_entry(sk, self_t=2, self_p=2)],
        )
        body = expect_error(resp, 422, "duplicate_skill_declaration")
        assert (
            db_scalar(
                engine,
                "SELECT count(*) FROM career_profile_revisions WHERE profile_id = :p",
                p=uuid.UUID(p["id"]),
            )
            == 0
        )
        assert (
            db_scalar(
                engine,
                "SELECT count(*) FROM profile_skills ps JOIN career_profile_revisions r ON r.id = "
                "ps.revision_id WHERE r.profile_id = :p",
                p=uuid.UUID(p["id"]),
            )
            == 0
        )
        assert (
            db_scalar(
                engine,
                "SELECT count(*) FROM skill_assessments sa JOIN career_profile_revisions r ON "
                "r.id = sa.revision_id WHERE r.profile_id = :p",
                p=uuid.UUID(p["id"]),
            )
            == 0
        )
        note("duplicate_code", body["code"], "writes", 0)


def test_d05_g05_n06_public_input_cannot_override_server_generated_levels(engine: Engine) -> None:
    owner = _owner("n06")
    sk = _insert_skill(engine)
    extra_variants = {
        "self_declared_object": {
            "self_declared": {"assessed_theory_level": 4, "assessed_practice_level": 4}
        },
        "assessed_level_field": {"assessed_theory_level": 4},
        "self_declared_level_field": {"self_declared_assessed_theory_level": 4},
        "manual_review_origin": {
            "manual_review": {
                "assessed_theory_level": 4,
                "assessed_practice_level": 4,
                "assessment_origin": "self_declared",
            }
        },
    }
    with d05_client(engine, owner) as client:
        p = _profile(client)
        for name, extra in extra_variants.items():
            entry = _skill_entry(sk, self_t=1, self_p=1)
            for key, value in extra.items():
                if key == "manual_review":
                    entry["manual_review"] = value
                else:
                    entry[key] = value
            resp = _post_rev(client, p["id"], [entry])
            expect_error(resp, 422, "validation_error")
            note(f"extra_{name}", 422)
        # out-of-range self assessment (cannot set self_declared high by faking an out-of-domain
        # value)
        oob = _post_rev(client, p["id"], [_skill_entry(sk, self_t=5, self_p=1)])
        expect_error(oob, 422, "validation_error")
        # valid input: server-generated self_declared/rule_based mirror the request self value
        # exactly
        rev = _post_rev(
            client,
            p["id"],
            [
                _skill_entry(
                    sk,
                    self_t=1,
                    self_p=1,
                    manual={
                        "assessed_theory_level": 4,
                        "assessed_practice_level": 4,
                        "summary": "manual higher",
                    },
                )
            ],
        )
        assert rev.status_code == 201, rev.text
        ps = _detail(client, rev.json()["id"])["profile_skills"][0]
        by = _assessments_by_origin(ps)
        assert (
            by["self_declared"]["assessed_theory_level"],
            by["self_declared"]["assessed_practice_level"],
        ) == (1, 1)
        assert (
            by["rule_based"]["assessed_theory_level"],
            by["rule_based"]["assessed_practice_level"],
        ) == (1, 1)
        assert (
            by["manual_review"]["assessed_theory_level"],
            by["manual_review"]["assessed_practice_level"],
        ) == (4, 4)
        assert ps["self_assessed_theory_level"] == 1 and ps["self_assessed_practice_level"] == 1
        note(
            "server_generated",
            {"self_declared": [1, 1], "rule_based": [1, 1], "manual_review": [4, 4]},
        )
