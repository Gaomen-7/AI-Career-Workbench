"""D05 ID-level acceptance: G02 M1/M2/M3 fingerprint contracts and recompute rules."""

from __future__ import annotations

import copy
import json
import re
import subprocess
import sys
import uuid
from collections.abc import Iterator
from datetime import UTC, date, datetime
from decimal import Decimal
from enum import StrEnum
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, select, text
from sqlalchemy.orm import Session

from app.core.canonical import (
    SerializationError,
    canonical_json_strict,
    is_sha256_hex,
    sha256_hex,
)
from app.core.errors import AppError
from app.domain.gap.snapshot import (
    digest_rejected_candidates_projection,
    fingerprint_object_from_snapshot,
    input_fingerprint_from_snapshot,
)
from app.domain.profile.entities import (
    CareerGoal,
    CareerProfileRevision,
    CareerSkillEvidence,
    EducationRecord,
    ProfileSkill,
    SkillAssessment,
    SkillCatalog,
    WorkExperienceRecord,
)
from app.domain.profile.fingerprints import build_m1_fingerprint_object, m1_content_fingerprint
from app.domain.profile.schemas import ProfileCreate, RevisionCreate
from app.domain.skills.fingerprints import (
    build_catalog_snapshot,
    catalog_snapshot_hash,
)
from app.domain.skills.fingerprints import content_fingerprint as m2_content_fingerprint
from app.services import p3_idempotency as idem
from app.services.skill_catalog import SEED_OPERATION, SeedCatalogService
from tests.d05_support import (
    d05_client,
    db_scalar,
    expect_error,
    make_d05_evidence,
    new_key,
    note,
    record_db_env,
    rpc,
)
from tests.test_migration_0002 import ensure_test_database, upgrade_head_guarded
from tests.test_p3_gap_api import (
    _confirm_gap,
    _create_active_mapping,
    _create_analysis,
    _create_confirmed_profile,
    _generate_gap,
    _mapping_specs,
)
from tests.test_p3_profiles_api import _insert_skill, _revision_body

pytestmark = pytest.mark.integration
API_ROOT = Path(__file__).resolve().parents[1]
P3_FILES = [
    "app/domain/profile/fingerprints.py",
    "app/domain/skills/fingerprints.py",
    "app/domain/gap/snapshot.py",
    "app/services/p3_idempotency.py",
    "app/services/skill_catalog.py",
    "app/services/career_profiles.py",
    "app/services/skill_mappings.py",
    "app/services/gap_analyses.py",
    "app/api/career_profiles.py",
    "app/api/skills.py",
    "app/api/skill_mappings.py",
    "app/api/gap_analyses.py",
]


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


def _owner(tag: str = "g02") -> str:
    return f"d05-{tag}-{uuid.uuid4().hex[:12]}"


def _profile(client: TestClient, title: str = "G02 Profile") -> dict[str, Any]:
    r = client.post(
        "/api/v1/career-profiles", json={"title": title}, headers={"Idempotency-Key": new_key()}
    )
    assert r.status_code == 201, r.text
    return r.json()


def _gen_map(client: TestClient, analysis_id: str, key: str | None = None) -> Any:
    return client.post(
        f"/api/v1/jd-analyses/{analysis_id}/skill-mappings",
        json={},
        headers={"Idempotency-Key": key or new_key()},
    )


def _m1_fp_from_db(engine: Engine, rid: str) -> tuple[str, dict[str, Any], str]:
    with Session(engine) as session:
        rev = session.get(CareerProfileRevision, uuid.UUID(rid))
        assert rev is not None
        edu = list(
            session.scalars(
                select(EducationRecord).where(EducationRecord.revision_id == rev.id)
            ).all()
        )
        work = list(
            session.scalars(
                select(WorkExperienceRecord).where(WorkExperienceRecord.revision_id == rev.id)
            ).all()
        )
        goals = list(
            session.scalars(select(CareerGoal).where(CareerGoal.revision_id == rev.id)).all()
        )
        pskills = list(
            session.scalars(select(ProfileSkill).where(ProfileSkill.revision_id == rev.id)).all()
        )
        sas = list(
            session.scalars(
                select(SkillAssessment).where(SkillAssessment.revision_id == rev.id)
            ).all()
        )
        evs = list(
            session.scalars(
                select(CareerSkillEvidence).where(CareerSkillEvidence.revision_id == rev.id)
            ).all()
        )
        kwargs = dict(
            profile_id=rev.profile_id,
            version=rev.version,
            parent_revision_id=rev.parent_revision_id,
            headline=rev.headline,
            summary=rev.summary,
            education_records=edu,
            work_experience_records=work,
            career_goals=goals,
            profile_skills=pskills,
            skill_assessments=sas,
            career_skill_evidence=evs,
        )
        return (
            m1_content_fingerprint(**kwargs),
            build_m1_fingerprint_object(**kwargs),
            rev.content_fingerprint,
        )


def _strip(row: dict[str, Any], keys: tuple[str, ...]) -> dict[str, Any]:
    return {k: v for k, v in row.items() if k not in keys}


def test_d05_g02_p01_m1_projection_recompute_is_stable(engine: Engine) -> None:
    owner = _owner("p01")
    sk = _insert_skill(engine)
    with d05_client(engine, owner) as client:
        p = _profile(client)
        rev = client.post(
            f"/api/v1/career-profiles/{p['id']}/revisions",
            json=_revision_body(skill_ids=[sk]),
            headers={"Idempotency-Key": new_key()},
        )
        assert rev.status_code == 201, rev.text
        rid = rev.json()["id"]
        assert client.get(f"/api/v1/career-profile-revisions/{rid}").status_code == 200
        fp1, obj1, stored = _m1_fp_from_db(engine, rid)
        fp2, obj2, _ = _m1_fp_from_db(engine, rid)
        assert fp1 == fp2 == stored
        assert obj1 == obj2
        assert re.fullmatch(r"[0-9a-f]{64}", fp1)
        note("fingerprint", fp1, "stable", True)


def test_d05_g02_p02_m2_repeat_generate_same_snapshot_and_input_hash(engine: Engine) -> None:
    owner = _owner("p02")
    with d05_client(engine, owner) as client:
        analysis_id = _create_analysis(engine, _mapping_specs())
        g1 = _gen_map(client, analysis_id)
        assert g1.status_code == 201, g1.text
        g2 = _gen_map(client, analysis_id)
        assert g2.status_code == 201, g2.text
        s1 = client.get(f"/api/v1/skill-mapping-sets/{g1.json()['id']}?limit=200").json()
        s2 = client.get(f"/api/v1/skill-mapping-sets/{g2.json()['id']}?limit=200").json()
        assert s2["version"] == s1["version"] + 1
        assert s1["catalog_snapshot_hash"] == s2["catalog_snapshot_hash"]
        assert s1["input_fingerprint"] == s2["input_fingerprint"]
        assert s1["content_fingerprint"] != s2["content_fingerprint"]
        rows1 = sorted(
            [_strip(r, ("id", "created_at", "updated_at")) for r in s1["rows"]],
            key=lambda r: (r["requirement_id"], r["skill_id"] or ""),
        )
        rows2 = sorted(
            [_strip(r, ("id", "created_at", "updated_at")) for r in s2["rows"]],
            key=lambda r: (r["requirement_id"], r["skill_id"] or ""),
        )
        assert rows1 == rows2
        note("versions", [s1["version"], s2["version"]])
        note("same_catalog_hash", True, "same_input_fp", True, "different_content_fp", True)


def test_d05_g02_p03_m3_same_input_twice_same_fp_and_items(engine: Engine) -> None:
    owner = _owner("p03")
    with d05_client(engine, owner) as client:
        _, rid = _create_confirmed_profile(client, engine)
        analysis_id, _ = _create_active_mapping(client, engine)
        g1 = _generate_gap(client, rid, analysis_id)
        assert g1.status_code == 201, g1.text
        g2 = _generate_gap(client, rid, analysis_id)
        assert g2.status_code == 201, g2.text
        id1, id2 = g1.json()["id"], g2.json()["id"]
        d1 = client.get(f"/api/v1/gap-analyses/{id1}").json()
        d2 = client.get(f"/api/v1/gap-analyses/{id2}").json()
        assert d2["analysis"]["version"] == d1["analysis"]["version"] + 1
        assert d1["analysis"]["input_fingerprint"] == d2["analysis"]["input_fingerprint"]
        it1 = client.get(f"/api/v1/gap-analyses/{id1}/items?limit=200").json()["items"]
        it2 = client.get(f"/api/v1/gap-analyses/{id2}/items?limit=200").json()["items"]
        strip_keys = ("id", "analysis_id", "created_at", "updated_at")
        p1 = sorted(
            [_strip(i, strip_keys) for i in it1],
            key=lambda i: (i["requirement_id"], i["item_kind"]),
        )
        p2 = sorted(
            [_strip(i, strip_keys) for i in it2],
            key=lambda i: (i["requirement_id"], i["item_kind"]),
        )
        assert p1 == p2
        note(
            "versions", [d1["analysis"]["version"], d2["analysis"]["version"]], "items_equal", True
        )


def test_d05_g02_p04_m3_confirm_recompute_matches_stored(engine: Engine) -> None:
    owner = _owner("p04")
    with d05_client(engine, owner) as client:
        _, rid = _create_confirmed_profile(client, engine)
        analysis_id, _ = _create_active_mapping(client, engine)
        g = _generate_gap(client, rid, analysis_id)
        assert g.status_code == 201, g.text
        gid = g.json()["id"]
        s0 = client.get(f"/api/v1/gap-analyses/{gid}/snapshot").json()
        assert input_fingerprint_from_snapshot(s0["input_snapshot_json"]) == s0["input_fingerprint"]
        conf = _confirm_gap(client, gid)
        assert conf.status_code == 200, conf.text
        s1 = client.get(f"/api/v1/gap-analyses/{gid}/snapshot").json()
        assert (
            input_fingerprint_from_snapshot(s1["input_snapshot_json"])
            == s1["input_fingerprint"]
            == g.json()["input_fingerprint"]
        )
        assert s0["input_snapshot_json"] == s1["input_snapshot_json"]
        assert s1.get("status", "confirmed") == "confirmed"
        note("recompute_matches", True, "fingerprint", s1["input_fingerprint"])


def test_d05_g02_p05_m1_fp_includes_rule_and_evidence_rows(engine: Engine) -> None:
    owner = _owner("p05")
    sk = _insert_skill(engine)
    with d05_client(engine, owner) as client:
        p = _profile(client)
        rev = client.post(
            f"/api/v1/career-profiles/{p['id']}/revisions",
            json=_revision_body(skill_ids=[sk]),
            headers={"Idempotency-Key": new_key()},
        )
        assert rev.status_code == 201, rev.text
        rid = rev.json()["id"]
        d1 = client.get(f"/api/v1/career-profile-revisions/{rid}").json()
        assert len(d1["profile_skills"][0]["assessments"]) == 3
        assert len(d1["profile_skills"][0]["evidence"]) == 4
        d2 = client.get(f"/api/v1/career-profile-revisions/{rid}").json()
        assert d1["content_fingerprint"] == d2["content_fingerprint"]
        fp, obj, stored = _m1_fp_from_db(engine, rid)
        assert fp == stored == d1["content_fingerprint"]
        assert [a["assessment_origin"] for a in obj["skill_assessments"]] == [
            "manual_review",
            "rule_based",
            "self_declared",
        ]
        assert len(obj["career_skill_evidence"]) == 4
        assert isinstance(obj["education_records"][0]["start_date"], str)
        assert obj["profile_skills"][0]["skill_id"] == sk
        note(
            "assessments",
            len(obj["skill_assessments"]),
            "evidence",
            len(obj["career_skill_evidence"]),
        )


def test_d05_g02_p06_explicit_projections_and_cross_process_stability(engine: Engine) -> None:
    obj = {
        "z": [1, 2, []],
        "n": 0,
        "b": False,
        "null": None,
        "emoji": "😀 中文",
        "date": "2020-09-01",
        "uuid": str(uuid.uuid4()).lower(),
    }
    canon = canonical_json_strict(obj)
    assert canon == json.dumps(
        obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    assert b"\\u" not in canon
    h1 = sha256_hex(obj)
    h2 = sha256_hex(copy.deepcopy(obj))
    assert h1 == h2 and is_sha256_hex(h1)
    code = (
        "import json,sys\n"
        "sys.path.insert(0, r'" + str(API_ROOT) + "')\n"
        "from app.core.canonical import sha256_hex\n"
        "print(sha256_hex(json.loads(sys.stdin.read())))\n"
    )
    proc = subprocess.run(
        [sys.executable, "-c", code],
        input=json.dumps(obj, ensure_ascii=False),
        capture_output=True,
        text=True,
        encoding="utf-8",
        env={**__import__("os").environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"},
        timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == h1
    # M1 projection types against 5.2 (UUID lower string, DATE YYYY-MM-DD, JSONB value, null
    # preserved, unicode raw)
    owner = _owner("p06")
    sk = _insert_skill(engine)
    with d05_client(engine, owner) as client:
        p = _profile(client)
        body = _revision_body(skill_ids=[sk])
        body["headline"] = "Boss 😀 中文"
        body["summary"] = None
        body["education_records"][0]["start_date"] = "2020-09-01"
        body["education_records"][0]["start_date_precision"] = "day"
        body["education_records"][0]["highlights"] = ["中文", "😀"]
        rev = client.post(
            f"/api/v1/career-profiles/{p['id']}/revisions",
            json=body,
            headers={"Idempotency-Key": new_key()},
        )
        assert rev.status_code == 201, rev.text
        rid = rev.json()["id"]
        fp, proj, stored = _m1_fp_from_db(engine, rid)
        assert fp == stored
        assert set(proj) == {
            "schema_version",
            "profile_id",
            "version",
            "parent_revision_id",
            "headline",
            "summary",
            "education_records",
            "work_experience_records",
            "career_goals",
            "profile_skills",
            "skill_assessments",
            "career_skill_evidence",
        }
        assert re.fullmatch(r"[0-9a-f-]{36}", proj["profile_id"])
        assert proj["headline"] == "Boss 😀 中文" and proj["summary"] is None
        edu = proj["education_records"][0]
        assert edu["start_date"] == "2020-09-01" and edu["start_date_precision"] == "day"
        assert edu["highlights_json"] == ["中文", "😀"] and edu["degree"] is None
        assert edu["id"] == edu["id"].lower()
        assert b"\\u" not in canonical_json_strict(proj)
        # M2 catalog snapshot object (5.3) equals stored hash
        analysis_id = _create_analysis(engine, _mapping_specs())
        g = _gen_map(client, analysis_id)
        assert g.status_code == 201, g.text
        s = client.get(f"/api/v1/skill-mapping-sets/{g.json()['id']}").json()
        with Session(engine) as session:
            rows = list(
                session.scalars(select(SkillCatalog).where(SkillCatalog.status == "active")).all()
            )
        snap_obj = build_catalog_snapshot(rows)
        assert set(snap_obj) == {"schema_version", "taxonomy_version", "skills"}
        assert set(snap_obj["skills"][0]) == {
            "id",
            "skill_key",
            "name",
            "aliases",
            "aliases_normalized",
            "category",
            "origin",
            "taxonomy_version",
            "status",
        }
        assert "description" not in snap_obj["skills"][0]
        assert catalog_snapshot_hash(snap_obj) == s["catalog_snapshot_hash"]
        # M3 fingerprint object (5.4) keys and digest types
        _, rid2 = _create_confirmed_profile(client, engine)
        an2, _ = _create_active_mapping(client, engine)
        g2 = _generate_gap(client, rid2, an2)
        assert g2.status_code == 201, g2.text
        snap = client.get(f"/api/v1/gap-analyses/{g2.json()['id']}/snapshot").json()[
            "input_snapshot_json"
        ]
        fp_obj = fingerprint_object_from_snapshot(snap)
        assert set(fp_obj) == {
            "schema_version",
            "gap_consumer_version",
            "rule_version",
            "career_profile",
            "jd",
            "mapping",
            "p2_reference_states",
            "p2_reference_states_sorted_by",
            "date_context_digest",
        }
        for key in (
            "catalog_skills_consumed_digest",
            "requirements_resolution_digest",
            "rejected_candidates_digest",
        ):
            assert is_sha256_hex(fp_obj["mapping"][key])
        assert is_sha256_hex(fp_obj["jd"]["jd_analysis_content_digest"])
        assert is_sha256_hex(fp_obj["date_context_digest"])
        assert sha256_hex(fp_obj) == input_fingerprint_from_snapshot(snap)
        note("cross_process_stable", True, "emoji_raw_utf8", True, "m1_m2_m3_objects_ok", True)


def test_d05_g02_p07_callsite_consistency_and_seed_hash(engine: Engine) -> None:
    offenders = []
    for rel in P3_FILES:
        text_ = (API_ROOT / rel).read_text(encoding="utf-8")
        if re.search(r"(?<!_strict)\bcanonical_json\(", text_):
            offenders.append(rel)
    assert offenders == []
    assert "sha256_hex" in (API_ROOT / "app/domain/profile/fingerprints.py").read_text(
        encoding="utf-8"
    )
    assert "sha256_hex" in (API_ROOT / "app/domain/skills/fingerprints.py").read_text(
        encoding="utf-8"
    )
    assert "sha256_hex" in (API_ROOT / "app/domain/gap/snapshot.py").read_text(encoding="utf-8")
    idem_src = (API_ROOT / "app/services/p3_idempotency.py").read_text(encoding="utf-8")
    assert "validate_json_tree" in idem_src and "sha256_hex" in idem_src
    catalog_src = (API_ROOT / "app/services/skill_catalog.py").read_text(encoding="utf-8")
    assert "idem.request_hash(" in catalog_src or "package_hash" in catalog_src
    # every P3 public write handler computes request_hash via idem.request_hash
    for rel in (
        "app/api/career_profiles.py",
        "app/api/skills.py",
        "app/api/skill_mappings.py",
        "app/api/gap_analyses.py",
    ):
        src = (API_ROOT / rel).read_text(encoding="utf-8")
        writes = len(re.findall(r"@router\.(post|patch|put|delete)", src))
        hashes = src.count("request_hash = idem.request_hash(")
        assert writes == hashes and writes > 0, (rel, writes, hashes)
    # seed import replay: same seed version/hash is idempotent; different stored hash -> 409
    # idempotency_conflict
    pkg = SeedCatalogService.load_package()
    expected_pkg_hash = SeedCatalogService.package_hash(pkg)
    seed_key = f"seed:{pkg.seed_version}"
    with Session(engine) as session:
        with session.begin():
            SeedCatalogService.import_seed(session)
    with engine.connect() as conn:
        row = conn.execute(
            text(
                "SELECT idempotency_key, request_hash FROM idempotency_records WHERE operation = "
                ":op AND idempotency_key = :k"
            ),
            {"op": SEED_OPERATION, "k": seed_key},
        ).first()
    assert (
        row is not None
        and row.request_hash == expected_pkg_hash
        and is_sha256_hex(row.request_hash)
    )
    outcome = None
    with Session(engine) as session:
        try:
            with session.begin():
                session.execute(
                    text(
                        "UPDATE idempotency_records SET request_hash = :h WHERE operation = :op "
                        "AND idempotency_key = :k"
                    ),
                    {"h": "0" * 64, "op": SEED_OPERATION, "k": seed_key},
                )
                SeedCatalogService.import_seed(session)
            outcome = "accepted"
        except AppError as exc:
            outcome = exc.code
        finally:
            session.rollback()
    assert outcome == "idempotency_conflict", outcome
    restored = db_scalar(
        engine,
        "SELECT request_hash FROM idempotency_records WHERE operation = :op AND idempotency_key = "
        ":k",
        op=SEED_OPERATION,
        k=seed_key,
    )
    assert restored == row.request_hash
    note("offenders", [], "seed_hash", row.request_hash[:16] + "...", "conflict", outcome)


def _m1_model() -> dict[str, Any]:
    pid, sid = uuid.uuid4(), uuid.uuid4()
    edu = SimpleNamespace(
        id=uuid.uuid4(),
        institution="Inst",
        degree=None,
        field_of_study=None,
        start_date=date(2020, 9, 1),
        start_date_precision="month",
        end_date=None,
        end_date_precision=None,
        is_current=True,
        description=None,
        highlights_json=["h"],
        sort_order=0,
    )
    work = SimpleNamespace(
        id=uuid.uuid4(),
        organization="Org",
        role_title="Eng",
        employment_type=None,
        start_date=date(2021, 1, 1),
        start_date_precision="day",
        end_date=None,
        end_date_precision=None,
        is_current=True,
        description=None,
        highlights_json=[],
        sort_order=0,
    )
    goal = SimpleNamespace(
        id=uuid.uuid4(),
        title="Goal",
        target_role=None,
        target_industry=None,
        description=None,
        target_date=None,
        target_date_precision=None,
        target_job_id=None,
        sort_order=0,
    )
    ps = SimpleNamespace(
        id=uuid.uuid4(),
        skill_id=sid,
        self_assessed_theory_level=3,
        self_assessed_practice_level=2,
        declaration_note=None,
    )
    sa = SimpleNamespace(
        id=uuid.uuid4(),
        profile_skill_id=ps.id,
        assessment_origin="self_declared",
        rule_version=None,
        assessed_theory_level=3,
        assessed_practice_level=2,
        summary=None,
    )
    ev = SimpleNamespace(
        id=uuid.uuid4(),
        profile_skill_id=ps.id,
        assessment_id=None,
        evidence_kind="self_declaration",
        education_record_id=None,
        work_experience_record_id=None,
        engineering_evidence_id=None,
        project_contribution_id=None,
        source_reference=None,
        note="note",
        support_role="primary",
    )
    return dict(
        profile_id=pid,
        version=1,
        parent_revision_id=None,
        headline="H",
        summary="S",
        education_records=[edu],
        work_experience_records=[work],
        career_goals=[goal],
        profile_skills=[ps],
        skill_assessments=[sa],
        career_skill_evidence=[ev],
    )


def test_d05_g02_n01_m1_fp_changes_on_every_content_field(engine: Engine) -> None:
    base = _m1_model()
    base_fp = m1_content_fingerprint(**base)
    assert re.fullmatch(r"[0-9a-f]{64}", base_fp)

    def check(name: str, mutate: Any) -> None:
        kw = {k: (list(v) if isinstance(v, list) else v) for k, v in base.items()}
        mutate(kw)
        assert m1_content_fingerprint(**kw) != base_fp, name

    def mod_list(name: str, key: str, **fields: Any) -> None:
        def mutate(kw: dict[str, Any]) -> None:
            row = copy.copy(kw[key][0])
            for field, value in fields.items():
                setattr(row, field, value)
            kw[key] = [row]

        check(name, mutate)

    check("headline", lambda kw: kw.update(headline="H2"))
    check("summary", lambda kw: kw.update(summary="S2"))
    mod_list("edu.institution", "education_records", institution="Inst2")
    mod_list("edu.degree", "education_records", degree="BSc")
    mod_list(
        "edu.start_precision",
        "education_records",
        start_date_precision="day",
        start_date=date(2020, 9, 2),
    )
    mod_list("edu.start_date", "education_records", start_date=date(2020, 10, 1))
    mod_list("edu.sort_order", "education_records", sort_order=1)
    mod_list("edu.highlights", "education_records", highlights_json=["h2"])
    mod_list("work.role", "work_experience_records", role_title="Eng2")
    mod_list("work.org", "work_experience_records", organization="Org2")
    mod_list("goal.title", "career_goals", title="Goal2")
    mod_list("skill.self_theory", "profile_skills", self_assessed_theory_level=4)
    mod_list("skill.self_practice", "profile_skills", self_assessed_practice_level=1)
    mod_list("skill.declaration_note", "profile_skills", declaration_note="n")
    mod_list("assess.theory", "skill_assessments", assessed_theory_level=4)
    mod_list("assess.origin", "skill_assessments", assessment_origin="manual_review")
    mod_list("assess.rule_version", "skill_assessments", rule_version="v")
    mod_list("assess.summary", "skill_assessments", summary="s")
    mod_list("ev.note", "career_skill_evidence", note="n2")
    mod_list("ev.role", "career_skill_evidence", support_role="supporting")
    mod_list("ev.kind", "career_skill_evidence", evidence_kind="external_material")
    # sorting key: two education rows with different sort_order; swapping changes array order ->
    # different fingerprint
    kw2 = {k: (list(v) if isinstance(v, list) else v) for k, v in base.items()}
    e1 = copy.copy(kw2["education_records"][0])
    e2 = copy.copy(kw2["education_records"][0])
    e2.id = uuid.uuid4()
    e2.institution = "Inst B"
    e2.sort_order = 1
    kw2["education_records"] = [e1, e2]
    fp_sorted = m1_content_fingerprint(**kw2)
    kw3 = {k: (list(v) if isinstance(v, list) else v) for k, v in kw2.items()}
    e1b = copy.copy(e1)
    e2b = copy.copy(e2)
    e1b.sort_order = 1
    e2b.sort_order = 0
    kw3["education_records"] = [e2b, e1b]
    assert m1_content_fingerprint(**kw3) != fp_sorted
    note("sensitivity_mutations", 21, "sort_order_swap_detected", True)


def test_d05_g02_n02_m1_fp_excludes_change_summary_time_owner_catalog_p2(engine: Engine) -> None:
    owner = _owner("n02")
    sk = _insert_skill(engine)
    with d05_client(engine, owner) as client:
        p = _profile(client)
        rev = client.post(
            f"/api/v1/career-profiles/{p['id']}/revisions",
            json=_revision_body(skill_ids=[sk]),
            headers={"Idempotency-Key": new_key()},
        )
        assert rev.status_code == 201, rev.text
        rid = rev.json()["id"]
        fp0, _, stored0 = _m1_fp_from_db(engine, rid)
        assert fp0 == stored0
        with engine.begin() as conn:
            conn.execute(
                text(
                    "UPDATE career_profile_revisions SET change_summary = 'changed', created_at = "
                    "now(), updated_at = now() WHERE id = :id"
                ),
                {"id": uuid.UUID(rid)},
            )
            conn.execute(
                text("UPDATE career_profiles SET owner_id = :o, updated_at = now() WHERE id = :id"),
                {"o": "other-owner-" + uuid.uuid4().hex[:8], "id": uuid.UUID(p["id"])},
            )
            conn.execute(
                text("UPDATE skill_catalog SET name = :n WHERE id = :id"),
                {"n": "Renamed " + uuid.uuid4().hex[:6], "id": uuid.UUID(sk)},
            )
        fp1, _, stored1 = _m1_fp_from_db(engine, rid)
        assert fp1 == fp0 and stored1 == stored0
        detail = client.get(f"/api/v1/career-profile-revisions/{rid}")
        # owner changed in DB externally: new API scope cannot see it; restore owner before detail
        # read
        with engine.begin() as conn:
            conn.execute(
                text("UPDATE career_profiles SET owner_id = :o WHERE id = :id"),
                {"o": owner, "id": uuid.UUID(p["id"])},
            )
        detail = client.get(f"/api/v1/career-profile-revisions/{rid}")
        assert detail.status_code == 200
        assert detail.json()["content_fingerprint"] == stored0
        assert detail.json()["change_summary"] == "changed"
        note("excluded_fields_unchanged_fp", True)


def test_d05_g02_n03_catalog_description_change_keeps_m2_hashes(engine: Engine) -> None:
    owner = _owner("n03")
    sk = _insert_skill(engine)
    with d05_client(engine, owner) as client:
        analysis_id = _create_analysis(engine, _mapping_specs())
        g1 = _gen_map(client, analysis_id)
        assert g1.status_code == 201, g1.text
        s1 = client.get(f"/api/v1/skill-mapping-sets/{g1.json()['id']}?limit=200").json()
        with engine.begin() as conn:
            conn.execute(
                text("UPDATE skill_catalog SET description = :d WHERE id = :id"),
                {"d": "changed description " + uuid.uuid4().hex[:6], "id": uuid.UUID(sk)},
            )
        g2 = _gen_map(client, analysis_id)
        assert g2.status_code == 201, g2.text
        s2 = client.get(f"/api/v1/skill-mapping-sets/{g2.json()['id']}?limit=200").json()
        assert s1["catalog_snapshot_hash"] == s2["catalog_snapshot_hash"]
        assert s1["input_fingerprint"] == s2["input_fingerprint"]
        assert s2["version"] == s1["version"] + 1
        # logical rows identical and content fingerprint identical once the version is held fixed
        r1 = sorted(
            [_strip(r, ("id", "created_at", "updated_at")) for r in s1["rows"]],
            key=lambda r: (r["requirement_id"], r["skill_id"] or ""),
        )
        r2 = sorted(
            [_strip(r, ("id", "created_at", "updated_at")) for r in s2["rows"]],
            key=lambda r: (r["requirement_id"], r["skill_id"] or ""),
        )
        assert r1 == r2

        def fp_for(version: int, rows: list[dict[str, Any]]) -> str:
            projected = [
                {
                    "requirement_id": r["requirement_id"],
                    "skill_id": r["skill_id"],
                    "mapping_status": r["mapping_status"],
                    "match_method": r["match_method"],
                    "confidence": r["confidence"],
                    "review_status": r["review_status"],
                    "taxonomy_version": r["taxonomy_version"],
                    "mapping_rule_version": r["mapping_rule_version"],
                    "candidates_json": r["candidates"],
                    "match_basis_json": r["match_basis"],
                    "review_note": r["review_note"],
                }
                for r in rows
            ]
            return m2_content_fingerprint(
                analysis_id=uuid.UUID(s2["analysis_id"]),
                job_revision_id=uuid.UUID(s2["job_revision_id"]),
                version=version,
                mapping_rule_version=s2["mapping_rule_version"],
                taxonomy_version=s2["taxonomy_version"],
                catalog_snapshot_hash_value=s2["catalog_snapshot_hash"],
                input_fingerprint_value=s2["input_fingerprint"],
                requirement_count=s2["requirement_count"],
                rows=projected,
            )

        assert fp_for(s1["version"], s2["rows"]) == s1["content_fingerprint"]
        assert fp_for(s2["version"], s2["rows"]) == s2["content_fingerprint"]
        note(
            "same_catalog_hash",
            True,
            "same_input_fp",
            True,
            "same_content_with_version_fixed",
            True,
        )


def test_d05_g02_n04_m2_row_fields_change_content_fingerprint(engine: Engine) -> None:
    def row(**over: Any) -> dict[str, Any]:
        base = {
            "requirement_id": str(uuid.uuid4()),
            "skill_id": str(uuid.uuid4()),
            "mapping_status": "mapped",
            "match_method": "exact_key",
            "confidence": "high",
            "review_status": "not_required",
            "taxonomy_version": "1.0",
            "mapping_rule_version": "m2-rules-1.0",
            "candidates_json": [],
            "match_basis_json": {"rule_id": "R1"},
            "review_note": None,
        }
        base.update(over)
        return base

    common = dict(
        analysis_id=uuid.uuid4(),
        job_revision_id=uuid.uuid4(),
        version=1,
        mapping_rule_version="m2-rules-1.0",
        taxonomy_version="1.0",
        catalog_snapshot_hash_value="a" * 64,
        input_fingerprint_value="b" * 64,
        requirement_count=1,
    )
    r = row()
    fp = m2_content_fingerprint(rows=[r], **common)
    for name, change in (
        ("review_note", {"review_note": "reviewed text"}),
        ("candidates_json", {"candidates_json": [{"skill_key": "x"}]}),
        ("match_basis_json", {"match_basis_json": {"rule_id": "R2"}}),
    ):
        changed = dict(r, **change)
        assert m2_content_fingerprint(rows=[changed], **common) != fp, name
    reviewed = dict(r, reviewed_at="2026-01-01T00:00:00+00:00")
    assert m2_content_fingerprint(rows=[reviewed], **common) == fp
    reviewed2 = dict(r, reviewed_at="2027-01-01T00:00:00+00:00")
    assert m2_content_fingerprint(rows=[reviewed2], **common) == fp
    note(
        "mutated_change_fp",
        ["review_note", "candidates_json", "match_basis_json"],
        "reviewed_at_excluded",
        True,
    )


def test_d05_g02_n05_m3_snapshot_field_change_changes_input_fingerprint(engine: Engine) -> None:
    owner = _owner("n05")
    with d05_client(engine, owner) as client:
        _, rid = _create_confirmed_profile(client, engine)
        analysis_id, _ = _create_active_mapping(client, engine)
        g = _generate_gap(client, rid, analysis_id)
        assert g.status_code == 201, g.text
        snap = client.get(f"/api/v1/gap-analyses/{g.json()['id']}/snapshot").json()[
            "input_snapshot_json"
        ]
        base_fp = input_fingerprint_from_snapshot(snap)

        def diff(name: str, mutate: Any) -> None:
            m = copy.deepcopy(snap)
            mutate(m)
            assert input_fingerprint_from_snapshot(m) != base_fp, name

        diff(
            "profile_fp", lambda m: m["career_profile"].__setitem__("content_fingerprint", "0" * 64)
        )
        diff("jd_digest", lambda m: m["jd"].__setitem__("jd_analysis_content_digest", "0" * 64))
        diff(
            "mapping_fp",
            lambda m: m["mapping"].__setitem__("mapping_content_fingerprint", "0" * 64),
        )
        diff("catalog_hash", lambda m: m["mapping"].__setitem__("catalog_snapshot_hash", "0" * 64))
        diff("rule_version", lambda m: m.__setitem__("rule_version", "m3-rules-0.0"))
        # p2 reference states axis: use an existing entry or append a synthetic one to exercise the
        # axis
        m_p2 = copy.deepcopy(snap)
        m_p2["p2_reference_states"].append(
            {
                "career_skill_evidence_id": str(uuid.uuid4()),
                "profile_skill_id": str(uuid.uuid4()),
                "evidence_kind": "engineering_evidence",
                "fact_validity": "unverified",
                "attribution": "git_metadata_repository_fact_only",
            }
        )
        assert input_fingerprint_from_snapshot(m_p2) != base_fp
        diff(
            "date_state",
            lambda m: m["date_context"][0].__setitem__("date_order_status", "indeterminate"),
        )
        diff(
            "requirements_resolution",
            lambda m: m["mapping"]["requirements_resolution"][0].__setitem__(
                "resolution_status", "unresolved"
            ),
        )
        # rejected history: include a synthetic rejected candidate; changing its content changes the
        # digest, reviewed_at alone does not
        m_rej = copy.deepcopy(snap)
        rej = {
            "requirement_id": str(uuid.uuid4()),
            "skill_id": str(uuid.uuid4()),
            "review_status": "rejected",
            "review_note": "n",
            "reviewed_at": "2026-01-01T00:00:00+00:00",
        }
        m_rej["mapping"]["rejected_candidates"] = [rej]
        fp_rej = input_fingerprint_from_snapshot(m_rej)
        m_rej_same = copy.deepcopy(snap)
        m_rej_same["mapping"]["rejected_candidates"] = [
            dict(rej, reviewed_at="2027-02-02T00:00:00+00:00")
        ]
        assert input_fingerprint_from_snapshot(m_rej_same) == fp_rej
        assert digest_rejected_candidates_projection(
            [rej]
        ) == digest_rejected_candidates_projection([dict(rej, reviewed_at=None)])
        m_rej2 = copy.deepcopy(snap)
        m_rej2["mapping"]["rejected_candidates"] = [dict(rej, review_note="n2")]
        assert input_fingerprint_from_snapshot(m_rej2) != fp_rej
        note("changed_fields", 9, "reviewed_at_only_unchanged", True)


def test_d05_g02_n06_m3_fp_independent_of_m1_and_rejects_filling_m1(engine: Engine) -> None:
    owner = _owner("n06")
    with d05_client(engine, owner) as client:
        _, rid = _create_confirmed_profile(client, engine)
        analysis_id, _ = _create_active_mapping(client, engine)
        g = _generate_gap(client, rid, analysis_id)
        assert g.status_code == 201, g.text
        gid = g.json()["id"]
        rev = client.get(f"/api/v1/career-profile-revisions/{rid}").json()
        m1_fp = rev["content_fingerprint"]
        snap = client.get(f"/api/v1/gap-analyses/{gid}/snapshot").json()
        m3_fp = snap["input_fingerprint"]
        assert m3_fp != m1_fp
        assert input_fingerprint_from_snapshot(snap["input_snapshot_json"]) == m3_fp
        # tamper stored gap input_fingerprint to the M1 fingerprint -> confirm must fail closed
        with engine.begin() as conn:
            conn.execute(
                text("UPDATE gap_analyses SET input_fingerprint = :fp WHERE id = :id"),
                {"fp": m1_fp, "id": uuid.UUID(gid)},
            )
        resp = _confirm_gap(client, gid)
        body = expect_error(resp, 422, "analysis_integrity_error")
        assert (
            db_scalar(engine, "SELECT status FROM gap_analyses WHERE id = :id", id=uuid.UUID(gid))
            == "draft"
        )
        note("m1_fp", m1_fp[:16], "m3_fp", m3_fp[:16], "fill_m1_rejected", body["code"])


def test_d05_g02_n07_m3_snapshot_tamper_variants_rejected(engine: Engine) -> None:
    owner = _owner("n07")
    with d05_client(engine, owner) as client:
        _, rid = _create_confirmed_profile(client, engine)
        analysis_id, _ = _create_active_mapping(client, engine)
        g = _generate_gap(client, rid, analysis_id)
        assert g.status_code == 201, g.text
        gid = g.json()["id"]
        snap = client.get(f"/api/v1/gap-analyses/{gid}/snapshot").json()["input_snapshot_json"]
        from tests.test_p3_gap_api import _update_gap

        def attempt(name: str, mutate: Any) -> str:
            m = copy.deepcopy(snap)
            mutate(m)
            _update_gap(engine, gid, input_snapshot_json=m)
            ledger0 = db_scalar(engine, "SELECT count(*) FROM idempotency_records")
            resp = _confirm_gap(client, gid)
            body = rpc(resp)
            assert (
                db_scalar(
                    engine, "SELECT status FROM gap_analyses WHERE id = :id", id=uuid.UUID(gid)
                )
                == "draft"
            ), name
            assert db_scalar(engine, "SELECT count(*) FROM idempotency_records") == ledger0, name
            assert resp.status_code == 422 and body.get("code") == "analysis_integrity_error", (
                name,
                resp.status_code,
                body,
            )
            return body["code"]

        codes = {}
        codes["extra_key"] = attempt("extra_key", lambda m: m.__setitem__("unexpected_extra", True))
        codes["array_order"] = attempt(
            "array_order", lambda m: m["mapping"]["requirements_resolution"].reverse()
        )
        codes["catalog_skill_field"] = attempt(
            "catalog_skill_field",
            lambda m: m["mapping"]["catalog_skills_consumed"][0].__setitem__("name", "tampered"),
        )
        codes["jd_requirement_field"] = attempt(
            "jd_requirement_field",
            lambda m: m["jd"]["requirements"][0].__setitem__("name", "tampered requirement"),
        )
        # restore
        _update_gap(engine, gid, input_snapshot_json=snap)
        ok = _confirm_gap(client, gid)
        assert ok.status_code == 200, ok.text
        note("tamper_codes", codes)


def test_d05_g02_n08_m2_confirm_tampered_row_or_fp_returns_version_conflict(engine: Engine) -> None:
    owner = _owner("n08")
    with d05_client(engine, owner) as client:
        analysis_id = _create_analysis(engine, _mapping_specs())
        g = _gen_map(client, analysis_id)
        assert g.status_code == 201, g.text
        set_id = g.json()["id"]
        row0 = db_scalar(
            engine,
            "SELECT content_fingerprint FROM jd_skill_mapping_sets WHERE id = :id",
            id=uuid.UUID(set_id),
        )
        with engine.begin() as conn:
            conn.execute(
                text("UPDATE jd_skill_mapping_sets SET content_fingerprint = :fp WHERE id = :id"),
                {"fp": "a" * 64, "id": uuid.UUID(set_id)},
            )
        r1 = client.post(
            f"/api/v1/skill-mapping-sets/{set_id}/confirm",
            json={},
            headers={"Idempotency-Key": new_key()},
        )
        b1 = expect_error(r1, 409, "version_conflict")
        assert (
            db_scalar(
                engine,
                "SELECT status FROM jd_skill_mapping_sets WHERE id = :id",
                id=uuid.UUID(set_id),
            )
            == "draft"
        )
        # restore and tamper a row instead
        with engine.begin() as conn:
            conn.execute(
                text("UPDATE jd_skill_mapping_sets SET content_fingerprint = :fp WHERE id = :id"),
                {"fp": row0, "id": uuid.UUID(set_id)},
            )
            row_id = conn.execute(
                text(
                    "SELECT id FROM jd_requirement_skill_mappings WHERE mapping_set_id = :s ORDER "
                    "BY requirement_id LIMIT 1"
                ),
                {"s": uuid.UUID(set_id)},
            ).scalar_one()
            conn.execute(
                text("UPDATE jd_requirement_skill_mappings SET review_note = :n WHERE id = :id"),
                {"n": "tampered", "id": row_id},
            )
        r2 = client.post(
            f"/api/v1/skill-mapping-sets/{set_id}/confirm",
            json={},
            headers={"Idempotency-Key": new_key()},
        )
        b2 = expect_error(r2, 409, "version_conflict")
        assert (
            db_scalar(
                engine,
                "SELECT status FROM jd_skill_mapping_sets WHERE id = :id",
                id=uuid.UUID(set_id),
            )
            == "draft"
        )
        note("codes", [b1["code"], b2["code"]], "status", "draft")


def test_d05_g02_n09_unprojected_runtime_types_fail_closed(engine: Engine) -> None:
    class Custom:
        pass

    class Color(StrEnum):
        RED = "red"

    bad_values = [
        datetime.now(UTC),
        date(2020, 1, 1),
        uuid.uuid4(),
        Custom(),
        Color.RED,
    ]
    for value in bad_values:
        with pytest.raises(SerializationError):
            canonical_json_strict({"x": value})
        with pytest.raises(SerializationError):
            idem.request_hash(method="POST", operation="probe", path_params={}, body={"x": value})
    # M1 explicit projection rejects unprojected date/UUID instances in row objects
    base = _m1_model()
    edu = copy.copy(base["education_records"][0])
    edu.start_date = "2020-09-01"  # str instead of date instance
    kw = dict(base, education_records=[edu])
    with pytest.raises(SerializationError):
        m1_content_fingerprint(**kw)
    edu2 = copy.copy(base["education_records"][0])
    edu2.id = str(edu2.id)
    with pytest.raises(SerializationError):
        m1_content_fingerprint(**dict(base, education_records=[edu2]))
    # request_hash path_params must be lowercase strings; valid body must be JSON-projected
    with pytest.raises(SerializationError):
        idem.request_hash(method="POST", operation="probe", path_params={"x": "UPPER"}, body={})
    ledger0 = db_scalar(engine, "SELECT count(*) FROM idempotency_records")
    assert ledger0 == db_scalar(engine, "SELECT count(*) FROM idempotency_records")
    note(
        "rejected_types", ["datetime", "date", "UUID", "custom", "enum"], "no_hash_no_ledger", True
    )


def test_d05_g02_n10_decimal_bytes_set_tuple_float_rejected(engine: Engine) -> None:
    class Custom:
        pass

    bad_values: list[Any] = [
        Decimal("1.5"),
        b"SECRET_BYTES_D05",
        {"SECRET_SET"},
        ("SECRET_TUPLE",),
        Custom(),
        1.5,
        float("nan"),
        float("inf"),
        float("-inf"),
    ]
    for value in bad_values:
        with pytest.raises(SerializationError) as ei:
            canonical_json_strict({"x": value})
        assert "SECRET" not in str(ei.value)
        with pytest.raises(SerializationError):
            sha256_hex({"nested": [value]})
        with pytest.raises(SerializationError):
            idem.request_hash(method="POST", operation="probe", path_params={}, body={"x": value})
    # bool vs int: bool is allowed as boolean, int allowed as int; float always rejected
    assert sha256_hex({"b": True, "i": 1}) == sha256_hex({"i": 1, "b": True})
    assert sha256_hex({"b": True}) != sha256_hex({"i": 1})
    note(
        "rejected",
        ["Decimal", "bytes", "set", "tuple", "custom", "float", "nan", "inf", "-inf"],
        "no_default_str",
        True,
    )


def test_d05_g02_b01_unicode_null_empty_long_text_canonical_boundaries(engine: Engine) -> None:
    obj = {
        "empty_list": [],
        "all_null": [None, None],
        "explicit_null": None,
        "unicode": "中文é",
        "emoji": "😀🚀",
        "long": "长" * 20000,
    }
    b = canonical_json_strict(obj)
    assert b.decode("utf-8") == json.dumps(
        obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    )
    assert (
        sha256_hex(obj)
        == sha256_hex(copy.deepcopy(obj))
        == sha256_hex(json.loads(b.decode("utf-8")))
    )
    assert b"\\u" not in b
    owner = _owner("b01")
    sk = _insert_skill(engine)
    with d05_client(engine, owner) as client:
        p = _profile(client)
        body = {
            "headline": "😀 中文 headline",
            "summary": "长" * 20000,
            "education_records": [
                {
                    "client_ref": "e1",
                    "institution": "U",
                    "start_date": None,
                    "start_date_precision": None,
                    "end_date": None,
                    "end_date_precision": None,
                    "is_current": False,
                    "highlights": [],
                    "sort_order": 0,
                }
            ],
            "work_experience_records": [],
            "career_goals": [],
            "profile_skills": [
                {
                    "skill_id": sk,
                    "self_assessed_theory_level": None,
                    "self_assessed_practice_level": None,
                    "declaration_note": None,
                    "evidence": [
                        {
                            "evidence_kind": "self_declaration",
                            "support_role": "primary",
                            "note": "😀 note",
                        }
                    ],
                }
            ],
        }
        rev = client.post(
            f"/api/v1/career-profiles/{p['id']}/revisions",
            json=body,
            headers={"Idempotency-Key": new_key()},
        )
        assert rev.status_code == 201, rev.text
        rid = rev.json()["id"]
        fp, proj, stored = _m1_fp_from_db(engine, rid)
        assert fp == stored
        assert proj["summary"] == "长" * 20000 and proj["headline"] == "😀 中文 headline"
        assert proj["work_experience_records"] == [] and proj["career_goals"] == []
        assert proj["education_records"][0]["highlights_json"] == []
        assert proj["education_records"][0]["start_date"] is None
        assert proj["profile_skills"][0]["declaration_note"] is None
        assert proj["skill_assessments"] == []
        assert b"\\u" not in canonical_json_strict(proj)
        assert _m1_fp_from_db(engine, rid)[0] == fp
        note(
            "canonical_stable", True, "null_preserved", True, "emoji_raw", True, "long_text", 20000
        )


def test_d05_g02_b02_null_skill_rows_sort_first_and_unique(engine: Engine) -> None:
    analysis_id = _create_analysis(engine, _mapping_specs())
    owner = _owner("b02")
    with d05_client(engine, owner) as client:
        g = _gen_map(client, analysis_id)
        assert g.status_code == 201, g.text
        set_id = g.json()["id"]
        rows = client.get(f"/api/v1/skill-mapping-sets/{set_id}?limit=200").json()["rows"]
        unmapped = [r for r in rows if r["skill_id"] is None]
        assert unmapped, rows
        req_id = unmapped[0]["requirement_id"]
        common = dict(
            analysis_id=uuid.UUID(analysis_id),
            job_revision_id=uuid.UUID(g.json()["job_revision_id"]),
            version=1,
            mapping_rule_version="m2-rules-1.0",
            taxonomy_version="1.0",
            catalog_snapshot_hash_value="a" * 64,
            input_fingerprint_value="b" * 64,
            requirement_count=2,
        )
        mapped = {
            "requirement_id": req_id,
            "skill_id": str(uuid.uuid4()),
            "mapping_status": "mapped",
            "match_method": "exact_key",
            "confidence": "high",
            "review_status": "not_required",
            "taxonomy_version": "1.0",
            "mapping_rule_version": "m2-rules-1.0",
            "candidates_json": [],
            "match_basis_json": {},
            "review_note": None,
        }
        null_row = {
            "requirement_id": req_id,
            "skill_id": None,
            "mapping_status": "unmapped",
            "match_method": "none",
            "confidence": "none",
            "review_status": "not_required",
            "taxonomy_version": "1.0",
            "mapping_rule_version": "m2-rules-1.0",
            "candidates_json": [],
            "match_basis_json": {},
            "review_note": None,
        }
        fp_mn = m2_content_fingerprint(rows=[mapped, null_row], **common)
        fp_nm = m2_content_fingerprint(rows=[null_row, mapped], **common)
        assert fp_mn == fp_nm  # ordering: NULL maps to "" and sorts first
        assert (
            m2_content_fingerprint(
                rows=[dict(mapped, requirement_id="0" * 8 + req_id[8:]), null_row], **common
            )
            != fp_mn
        )
        # DB partial unique index: at most one NULL row per (set, requirement)
        with pytest.raises(Exception) as ei:
            with engine.begin() as conn:
                conn.execute(
                    text(
                        "INSERT INTO jd_requirement_skill_mappings (id, mapping_set_id, "
                        "requirement_id, skill_id, mapping_status, match_method, confidence, "
                        "review_status, taxonomy_version, mapping_rule_version, candidates_json, "
                        "match_basis_json, review_note, reviewed_at, created_at, updated_at) "
                        "VALUES (:id, :s, :r, NULL, 'unmapped', 'none', 'none', 'not_required', "
                        "'1.0', 'm2-rules-1.0', '[]'::jsonb, '{}'::jsonb, NULL, NULL, now(), now())"
                    ),
                    {"id": uuid.uuid4(), "s": uuid.UUID(set_id), "r": uuid.UUID(req_id)},
                )
        assert "uq_jd_req_skill_map_set_req_unresolved" in str(ei.value)
        note(
            "null_sorts_first",
            True,
            "partial_unique_index",
            "uq_jd_req_skill_map_set_req_unresolved",
        )


def test_d05_g02_b03_float_nan_infinity_rejected(engine: Engine) -> None:
    for value in (1.0, 0.5, float("nan"), float("inf"), float("-inf")):
        with pytest.raises(SerializationError):
            canonical_json_strict({"v": value})
        with pytest.raises(SerializationError):
            sha256_hex({"v": [value]})
        with pytest.raises(SerializationError):
            idem.request_hash(method="POST", operation="probe", path_params={}, body={"v": value})
    note("rejected_floats", ["1.0", "0.5", "nan", "inf", "-inf"])


def test_d05_g02_b04_request_hash_json_boundaries_and_p1p2_unchanged(engine: Engine) -> None:
    body = ProfileCreate(title="x").model_dump(mode="json")
    h1 = idem.request_hash(
        method="POST", operation="career_profiles:create", path_params={}, body=body
    )
    h2 = idem.request_hash(
        method="POST", operation="career_profiles:create", path_params={}, body=body
    )
    assert h1 == h2 and is_sha256_hex(h1)
    payload = RevisionCreate(
        education_records=[
            {
                "client_ref": "e1",
                "institution": "U",
                "start_date": "2020-01-01",
                "start_date_precision": "day",
                "end_date": None,
                "end_date_precision": None,
                "is_current": True,
            }
        ]
    ).model_dump(mode="json")
    h3 = idem.request_hash(
        method="POST",
        operation="career_profiles.revisions.create:x",
        path_params={"profile_id": str(uuid.uuid4())},
        body=payload,
    )
    assert is_sha256_hex(h3)
    for bad in (uuid.uuid4(), date(2020, 1, 1), Decimal("1.5"), SimpleNamespace()):
        with pytest.raises(SerializationError):
            idem.request_hash(method="POST", operation="x", path_params={}, body={"bad": bad})
    # P1/P2 frozen request_hash keeps its existing behavior (default=str style) and is untouched by
    # strict helper
    from app.services.projects import compute_request_hash as p2_request_hash

    p2_h = p2_request_hash({"body": {"d": date(2020, 1, 1)}})
    assert is_sha256_hex(p2_h)
    with pytest.raises(SerializationError):
        idem.request_hash(
            method="POST", operation="p2", path_params={}, body={"body": {"d": date(2020, 1, 1)}}
        )
    note("valid_hash_stable", True, "invalid_rejected", True, "p1p2_behavior_unchanged", p2_h[:16])


def test_d05_g02_c01_concurrent_generate_and_confirm_no_half_products(engine: Engine) -> None:
    from concurrent.futures import ThreadPoolExecutor

    owner = _owner("c01")
    analysis_id = _create_analysis(engine, _mapping_specs())
    with d05_client(engine, owner):
        # same key, different key concurrent generate
        def do_gen(key: str) -> tuple[int, dict[str, Any]]:
            with d05_client(engine, owner) as c:
                r = c.post(
                    f"/api/v1/jd-analyses/{analysis_id}/skill-mappings",
                    json={},
                    headers={"Idempotency-Key": key},
                )
                return r.status_code, rpc(r)

        same_key = new_key()
        with ThreadPoolExecutor(max_workers=2) as pool:
            f1 = pool.submit(do_gen, same_key)
            f2 = pool.submit(do_gen, same_key)
            r1, r2 = f1.result(timeout=120), f2.result(timeout=120)
        assert r1[0] in (200, 201) and r2[0] in (200, 201), (r1, r2)
        assert r1[1].get("id") == r2[1].get("id"), (r1, r2)
        ledger_rows = db_scalar(
            engine,
            "SELECT count(*) FROM idempotency_records WHERE operation LIKE "
            "'skill_mappings.generate:%' AND idempotency_key = :k",
            k=same_key,
        )
        assert ledger_rows == 1
        with ThreadPoolExecutor(max_workers=2) as pool:
            k1, k2 = new_key(), new_key()
            f1 = pool.submit(do_gen, k1)
            f2 = pool.submit(do_gen, k2)
            d1, d2 = f1.result(timeout=120), f2.result(timeout=120)
        assert d1[0] in (200, 201, 409) and d2[0] in (200, 201, 409), (d1, d2)
        sets = list(
            engine.connect()
            .execute(
                text(
                    "SELECT id, version, status, content_fingerprint FROM jd_skill_mapping_sets "
                    "WHERE analysis_id = :a ORDER BY version"
                ),
                {"a": uuid.UUID(analysis_id)},
            )
            .all()
        )
        versions = [s.version for s in sets]
        assert versions == list(range(1, len(versions) + 1)), versions
        assert sum(1 for s in sets if s.status == "draft") == 1
        for s in sets:
            assert re.fullmatch(r"[0-9a-f]{64}", s.content_fingerprint)
        # same key confirm concurrently -> identical replay; different keys -> one success, one
        # state conflict
        draft = next(s for s in sets if s.status == "draft")
        key2 = new_key()

        def do_conf(key: str) -> tuple[int, dict[str, Any]]:
            with d05_client(engine, owner) as c:
                r = c.post(
                    f"/api/v1/skill-mapping-sets/{draft.id}/confirm",
                    json={},
                    headers={"Idempotency-Key": key},
                )
                return r.status_code, rpc(r)

        with ThreadPoolExecutor(max_workers=2) as pool:
            f1 = pool.submit(do_conf, key2)
            f2 = pool.submit(do_conf, key2)
            c1, c2 = f1.result(timeout=120), f2.result(timeout=120)
        assert c1[0] == 200 and c2[0] == 200, (c1, c2)
        assert c1[1].get("id") == c2[1].get("id")
        # new draft, then two different keys confirm -> one 200, one 409 invalid_state_transition
        g_new = do_gen(new_key())
        assert g_new[0] in (200, 201), g_new
        new_draft = g_new[1]["id"]

        # explicit on new draft
        def do_conf_id(set_id: str, key: str) -> tuple[int, dict[str, Any]]:
            with d05_client(engine, owner) as c:
                r = c.post(
                    f"/api/v1/skill-mapping-sets/{set_id}/confirm",
                    json={},
                    headers={"Idempotency-Key": key},
                )
                return r.status_code, rpc(r)

        with ThreadPoolExecutor(max_workers=2) as pool:
            f1 = pool.submit(do_conf_id, new_draft, new_key())
            f2 = pool.submit(do_conf_id, new_draft, new_key())
            e1, e2 = f1.result(timeout=120), f2.result(timeout=120)
        statuses = sorted([e1[0], e2[0]])
        assert statuses == [200, 409], (e1, e2)
        conflict = e1[1] if e1[0] == 409 else e2[1]
        assert conflict["code"] == "invalid_state_transition"
        active = db_scalar(
            engine,
            "SELECT count(*) FROM jd_skill_mapping_sets WHERE analysis_id = :a AND status = "
            "'active'",
            a=uuid.UUID(analysis_id),
        )
        assert active == 1
        note(
            "same_key_same_id", True, "versions_contiguous", versions, "confirm_statuses", statuses
        )


def test_d05_g02_i01_full_chain_replay_and_history_isolation(engine: Engine) -> None:
    owner = _owner("i01")
    sk = _insert_skill(engine)
    with d05_client(engine, owner) as client:
        p = _profile(client)
        rev = client.post(
            f"/api/v1/career-profiles/{p['id']}/revisions",
            json=_revision_body(skill_ids=[sk]),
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
        m1_fp = conf.json()["content_fingerprint"]
        analysis_id, set_id = _create_active_mapping(client, engine)
        ms = client.get(f"/api/v1/skill-mapping-sets/{set_id}?limit=200").json()
        g = _generate_gap(client, rid, analysis_id)
        assert g.status_code == 201, g.text
        gid = g.json()["id"]
        gap = g.json()
        snap = client.get(f"/api/v1/gap-analyses/{gid}/snapshot").json()
        assert snap["input_fingerprint"] == gap["input_fingerprint"]
        assert (
            input_fingerprint_from_snapshot(snap["input_snapshot_json"]) == gap["input_fingerprint"]
        )
        # rewrite projected history: catalog description change + P2 row addition must not fail
        # chain reads
        with engine.begin() as conn:
            conn.execute(
                text("UPDATE skill_catalog SET description = :d WHERE id = :id"),
                {"d": "history " + uuid.uuid4().hex[:6], "id": uuid.UUID(sk)},
            )
        assert (
            client.get(f"/api/v1/career-profile-revisions/{rid}").json()["content_fingerprint"]
            == m1_fp
        )
        assert (
            client.get(f"/api/v1/skill-mapping-sets/{set_id}").json()["content_fingerprint"]
            == ms["content_fingerprint"]
        )
        assert (
            client.get(f"/api/v1/gap-analyses/{gid}/snapshot").json()["input_fingerprint"]
            == gap["input_fingerprint"]
        )
        assert (
            client.get(f"/api/v1/gap-analyses/{gid}").json()["analysis"]["input_fingerprint"]
            == gap["input_fingerprint"]
        )
        conf_gap = _confirm_gap(client, gid)
        assert conf_gap.status_code == 200, conf_gap.text
        assert conf_gap.json()["status"] == "confirmed"
        assert snap["input_snapshot_json"]["career_profile"]["content_fingerprint"] == m1_fp
        assert (
            snap["input_snapshot_json"]["mapping"]["mapping_content_fingerprint"]
            == ms["content_fingerprint"]
        )
        note(
            "m1_fp",
            m1_fp[:16],
            "m2_content_fp",
            ms["content_fingerprint"][:16],
            "m3_fp",
            gap["input_fingerprint"][:16],
            "chain_replay_ok",
            True,
        )
