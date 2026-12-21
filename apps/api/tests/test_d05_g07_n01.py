"""D05 G07-N01: full Service/generator <-> DB CHECK/UNIQUE consistency matrix.

Migrations 0007-0009.
"""

from __future__ import annotations

import copy
import json
import re
import uuid
from collections.abc import Iterator
from datetime import UTC, date, datetime
from typing import Any

import pytest
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.services import gap_analyses as gap_service
from app.services.skill_catalog import SeedCatalogService
from tests.d05_support import (
    ROOT,
    d05_client,
    db_scalar,
    make_d05_evidence,
    new_key,
    note,
    record_db_env,
    rpc,
)
from tests.test_migration_0002 import ensure_test_database, upgrade_head_guarded
from tests.test_p3_gap_api import (
    _create_active_mapping,
    _create_analysis,
    _create_confirmed_profile,
    _generate_gap,
    _mapping_specs,
    _skill_ids,
)
from tests.test_p3_profiles_api import _revision_body

pytestmark = pytest.mark.integration

TABLES = [
    "career_profiles",
    "career_profile_revisions",
    "education_records",
    "work_experience_records",
    "career_goals",
    "skill_catalog",
    "profile_skills",
    "skill_assessments",
    "career_skill_evidence",
    "jd_skill_mapping_sets",
    "jd_requirement_skill_mappings",
    "gap_analyses",
    "gap_analysis_items",
    "gap_recommendations",
]
MIGRATION_FILES = [
    "apps/api/migrations/versions/0007_p3_career_profile.py",
    "apps/api/migrations/versions/0008_p3_skill_mapping.py",
    "apps/api/migrations/versions/0009_p3_gap_analysis.py",
]
NAME_RE = re.compile(r"['\"](ck_[a-z0-9_]+|uq_[a-z0-9_]+)['\"]")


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


def _qrow(conn: Any, table: str, where: str, **params: Any) -> dict[str, Any]:
    row = (
        conn.execute(text(f"SELECT * FROM {table} WHERE {where} LIMIT 1"), params)
        .mappings()
        .first()
    )
    assert row is not None, (table, where, params)
    return dict(row)


def _insert_stmt(conn: Any, table: str, values: dict[str, Any]) -> tuple[Any, dict[str, Any]]:
    json_cols = {
        r[0]
        for r in conn.execute(
            text(
                "SELECT column_name FROM information_schema.columns WHERE table_name = :t AND "
                "data_type = 'jsonb'"
            ),
            {"t": table},
        )
    }
    cols = list(values)
    ph: list[str] = []
    params: dict[str, Any] = {}
    for col in cols:
        if col in json_cols:
            ph.append(f"CAST(:{col} AS jsonb)")
            v = values[col]
            params[col] = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
        else:
            ph.append(f":{col}")
            params[col] = values[col]
    stmt = text(f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join(ph)})")
    return stmt, params


def _run_case(conn: Any, table: str, steps: list[dict[str, Any]]) -> tuple[str | None, bool]:
    """Run insert steps in one savepoint; all but last must succeed, last must fail.

    Returns (reported_error, last_succeeded)."""
    sp = conn.begin_nested()
    err: str | None = None
    last_ok = False
    try:
        for idx, values in enumerate(steps):
            stmt, params = _insert_stmt(conn, table, values)
            is_last = idx == len(steps) - 1
            try:
                conn.execute(stmt, params)
                if is_last:
                    last_ok = True
            except IntegrityError as ei:
                if is_last:
                    err = str(ei.orig)
                    break
                err = f"VALID_STEP_FAILED: {ei.orig}"
                break
    finally:
        sp.rollback()
    if err is None and not last_ok:
        err = "NO_EXECUTION"
    return err, last_ok


def _clone(row: dict[str, Any], **overrides: Any) -> dict[str, Any]:
    out = dict(row)
    out["id"] = uuid.uuid4()
    out.update(overrides)
    return out


def _d(base: dict[str, Any], **overrides: Any) -> dict[str, Any]:
    out = dict(base)
    out.update(overrides)
    return out


def _dup(base: dict[str, Any], **overrides: Any) -> dict[str, Any]:
    out = dict(base)
    out["id"] = uuid.uuid4()
    out.update(overrides)
    return out


def _support(conn: Any, table: str, values: dict[str, Any]) -> None:
    stmt, params = _insert_stmt(conn, table, values)
    conn.execute(stmt, params)


def test_d05_g07_n01_service_and_db_check_consistency_matrix(engine: Engine) -> None:
    # ---------------------------------------------------------------- inventory
    mig_names: set[str] = set()
    for rel in MIGRATION_FILES:
        mig_names |= set(NAME_RE.findall((ROOT / rel).read_text(encoding="utf-8")))
    db_constraints: dict[str, tuple[str, str, str]] = {}
    with engine.connect() as conn:
        assert conn.execute(text("SELECT current_database()")).scalar_one() == "workbench_test"
        for table in TABLES:
            for name, ctype, cdef in conn.execute(
                text(
                    "SELECT conname, contype, pg_get_constraintdef(oid) FROM pg_constraint "
                    "WHERE conrelid = to_regclass(:t) AND contype IN ('c','u')"
                ),
                {"t": table},
            ):
                db_constraints[name] = (table, "check" if ctype == "c" else "unique", cdef)
            for name, idef in conn.execute(
                text(
                    "SELECT indexname, indexdef FROM pg_indexes WHERE tablename = :t "
                    "AND indexdef ILIKE '%UNIQUE%' AND indexname NOT LIKE '%_pkey'"
                ),
                {"t": table},
            ):
                db_constraints.setdefault(name, (table, "unique", idef))
    db_names = set(db_constraints)
    assert db_names == mig_names, {
        "db_only": sorted(db_names - mig_names),
        "migration_only": sorted(mig_names - db_names),
    }

    owner = f"d05-g07n01-{uuid.uuid4().hex[:12]}"
    with d05_client(engine, owner) as client:
        profile_id, revision_id = _create_confirmed_profile(client, engine)
        analysis_id, set_id = _create_active_mapping(client, engine)
        gap_resp = _generate_gap(client, revision_id, analysis_id)
        assert gap_resp.status_code == 201, gap_resp.text
        gap_id = gap_resp.json()["id"]
        fresh_analysis_id = _create_analysis(engine, _mapping_specs())

        problems: list[dict[str, Any]] = []
        targets: dict[str, list[str]] = {}
        reported_names: set[str] = set()
        executed = 0

        conn = engine.connect()
        trans = conn.begin()
        try:
            assert conn.execute(text("SELECT current_database()")).scalar_one() == "workbench_test"
            prof = _qrow(conn, "career_profiles", "id = :id", id=uuid.UUID(profile_id))
            rev = _qrow(conn, "career_profile_revisions", "id = :id", id=uuid.UUID(revision_id))
            edu = _qrow(
                conn,
                "education_records",
                "revision_id = :r AND start_date IS NOT NULL AND end_date IS NOT NULL ORDER BY "
                "sort_order, id",
                r=uuid.UUID(revision_id),
            )
            work = _qrow(
                conn,
                "work_experience_records",
                "revision_id = :r ORDER BY sort_order, id",
                r=uuid.UUID(revision_id),
            )
            goal = _qrow(
                conn,
                "career_goals",
                "revision_id = :r ORDER BY sort_order, id",
                r=uuid.UUID(revision_id),
            )
            skill = _qrow(
                conn,
                "skill_catalog",
                "status = 'active' AND aliases_json = '[]'::jsonb ORDER BY id",
            )
            ps = _qrow(
                conn, "profile_skills", "revision_id = :r ORDER BY id", r=uuid.UUID(revision_id)
            )
            ass_self = _qrow(
                conn,
                "skill_assessments",
                "revision_id = :r AND assessment_origin = 'self_declared' ORDER BY id",
                r=uuid.UUID(revision_id),
            )
            ass_rule = _qrow(
                conn,
                "skill_assessments",
                "revision_id = :r AND assessment_origin = 'rule_based' ORDER BY id",
                r=uuid.UUID(revision_id),
            )
            ev_self = _qrow(
                conn,
                "career_skill_evidence",
                "revision_id = :r AND evidence_kind = 'self_declaration' ORDER BY id",
                r=uuid.UUID(revision_id),
            )
            mset = _qrow(conn, "jd_skill_mapping_sets", "id = :id", id=uuid.UUID(set_id))
            mrows = [
                dict(r)
                for r in conn.execute(
                    text("SELECT * FROM jd_requirement_skill_mappings WHERE mapping_set_id = :s"),
                    {"s": uuid.UUID(set_id)},
                )
                .mappings()
                .all()
            ]
            mapped_rows = [r for r in mrows if r["mapping_status"] == "mapped"]
            assert mapped_rows, "mapping world has no mapped rows"
            mrow_mapped = sorted(mapped_rows, key=lambda r: (r["match_method"], str(r["id"])))[0]
            null_reqs = {r["requirement_id"] for r in mrows if r["skill_id"] is None}
            mapped_reqs: list[uuid.UUID] = []
            for row in mapped_rows:
                if (
                    row["requirement_id"] not in null_reqs
                    and row["requirement_id"] not in mapped_reqs
                ):
                    mapped_reqs.append(row["requirement_id"])
            assert len(mapped_reqs) >= 4, mapped_reqs
            req0 = mrow_mapped["requirement_id"]
            if req0 not in mapped_reqs:
                mapped_reqs.insert(0, req0)
            req0, req1, req2, _req3 = mapped_reqs[0], mapped_reqs[1], mapped_reqs[2], mapped_reqs[3]
            gap = _qrow(conn, "gap_analyses", "id = :id", id=uuid.UUID(gap_id))
            item_matched = _qrow(
                conn,
                "gap_analysis_items",
                "analysis_id = :a AND target_skill_id IS NOT NULL ORDER BY id",
                a=uuid.UUID(gap_id),
            )
            item_unresolved = _qrow(
                conn,
                "gap_analysis_items",
                "analysis_id = :a AND item_kind = 'requirement_unresolved' ORDER BY id",
                a=uuid.UUID(gap_id),
            )
            assert item_unresolved is not None
            rec_row = _qrow(
                conn, "gap_recommendations", "analysis_id = :a ORDER BY id", a=uuid.UUID(gap_id)
            )

            def max_version(sql: str, **params: Any) -> int:
                return int(conn.execute(text(sql), params).scalar_one())

            rev_next = max_version(
                "SELECT max(version) + 1 FROM career_profile_revisions WHERE profile_id = :p",
                p=uuid.UUID(profile_id),
            )
            gap_next = max_version(
                "SELECT max(version) + 1 FROM gap_analyses WHERE career_profile_revision_id = :r "
                "AND jd_analysis_id = :a",
                r=uuid.UUID(revision_id),
                a=uuid.UUID(analysis_id),
            )
            mset_next = max_version(
                "SELECT max(version) + 1 FROM jd_skill_mapping_sets WHERE analysis_id = :a",
                a=uuid.UUID(analysis_id),
            )

            # support rows
            fresh_profile = _clone(prof, title="N01 fresh profile")
            _support(conn, "career_profiles", fresh_profile)
            fresh_rev = _clone(
                rev,
                profile_id=fresh_profile["id"],
                version=1,
                status="draft",
                confirmed_at=None,
                parent_revision_id=None,
            )
            _support(conn, "career_profile_revisions", fresh_rev)
            fresh_skills: list[dict[str, Any]] = []
            for _i in range(6):
                sk = _clone(
                    skill,
                    skill_key=f"n01.matrix.{uuid.uuid4().hex[:16]}",
                    name=f"N01 skill {uuid.uuid4().hex[:8]}",
                    aliases_json=[],
                    origin="user_created",
                    status="active",
                )
                _support(conn, "skill_catalog", sk)
                fresh_skills.append(sk)
            fresh_ps: list[dict[str, Any]] = []
            for sk in fresh_skills[:3]:
                ps_row = _clone(ps, revision_id=uuid.UUID(revision_id), skill_id=sk["id"])
                _support(conn, "profile_skills", ps_row)
                fresh_ps.append(ps_row)
            fresh_item = _clone(
                item_matched,
                analysis_id=uuid.UUID(gap_id),
                requirement_id=req0,
                target_skill_id=fresh_skills[4]["id"],
                profile_skill_id=None,
            )
            _support(conn, "gap_analysis_items", fresh_item)

            cases: list[tuple[str, str, list[dict[str, Any]]]] = []

            # --- career_profiles
            cases += [
                ("ck_career_profiles_status", "career_profiles", [_clone(prof, status="bogus")]),
                (
                    "ck_career_profiles_owner_nonempty",
                    "career_profiles",
                    [_clone(prof, owner_id="   ")],
                ),
                (
                    "ck_career_profiles_title_nonempty",
                    "career_profiles",
                    [_clone(prof, title="   ")],
                ),
            ]
            # --- career_profile_revisions
            cases += [
                (
                    "ck_career_profile_revisions_confirmed_at",
                    "career_profile_revisions",
                    [
                        _clone(
                            rev,
                            profile_id=uuid.UUID(profile_id),
                            version=rev_next,
                            status="draft",
                            confirmed_at=datetime.now(UTC),
                            parent_revision_id=None,
                        )
                    ],
                ),
                (
                    "ck_career_profile_revisions_fingerprint",
                    "career_profile_revisions",
                    [
                        _clone(
                            rev,
                            profile_id=uuid.UUID(profile_id),
                            version=rev_next,
                            status="superseded",
                            confirmed_at=None,
                            content_fingerprint="xyz",
                            parent_revision_id=None,
                        )
                    ],
                ),
            ]
            self_parent = _clone(
                rev,
                profile_id=uuid.UUID(profile_id),
                version=rev_next,
                status="superseded",
                confirmed_at=None,
                parent_revision_id=None,
            )
            self_parent["parent_revision_id"] = self_parent["id"]
            cases += [
                (
                    "ck_career_profile_revisions_parent_not_self",
                    "career_profile_revisions",
                    [self_parent],
                ),
                (
                    "ck_career_profile_revisions_schema_version_nonempty",
                    "career_profile_revisions",
                    [
                        _clone(
                            rev,
                            profile_id=uuid.UUID(profile_id),
                            version=rev_next,
                            status="superseded",
                            confirmed_at=None,
                            schema_version="   ",
                            parent_revision_id=None,
                        )
                    ],
                ),
                (
                    "ck_career_profile_revisions_status",
                    "career_profile_revisions",
                    [
                        _clone(
                            rev,
                            profile_id=uuid.UUID(profile_id),
                            version=rev_next,
                            status="bogus",
                            confirmed_at=None,
                            parent_revision_id=None,
                        )
                    ],
                ),
                (
                    "ck_career_profile_revisions_version_positive",
                    "career_profile_revisions",
                    [
                        _clone(
                            rev,
                            profile_id=uuid.UUID(profile_id),
                            version=0,
                            status="superseded",
                            confirmed_at=None,
                            parent_revision_id=None,
                        )
                    ],
                ),
                (
                    "uq_career_profile_revisions_profile_version",
                    "career_profile_revisions",
                    [
                        _clone(
                            rev,
                            profile_id=uuid.UUID(profile_id),
                            version=rev["version"],
                            status="superseded",
                            confirmed_at=None,
                            parent_revision_id=None,
                        )
                    ],
                ),
                (
                    "uq_career_profile_revisions_active_confirmed",
                    "career_profile_revisions",
                    [
                        _clone(
                            rev,
                            profile_id=uuid.UUID(profile_id),
                            version=rev_next,
                            status="confirmed",
                            confirmed_at=datetime.now(UTC),
                            parent_revision_id=None,
                        )
                    ],
                ),
                (
                    "uq_career_profile_revisions_active_draft",
                    "career_profile_revisions",
                    [
                        _clone(
                            rev,
                            profile_id=fresh_profile["id"],
                            version=2,
                            status="draft",
                            confirmed_at=None,
                            parent_revision_id=None,
                        )
                    ],
                ),
            ]
            # --- education_records
            edu_cases = {
                "ck_education_records_current": {"is_current": True},
                "ck_education_records_date_year_range": {
                    "start_date": date(999, 12, 31),
                    "start_date_precision": "day",
                },
                "ck_education_records_dates_order": {
                    "start_date": date(2024, 1, 1),
                    "start_date_precision": "day",
                    "end_date": date(2020, 1, 1),
                    "end_date_precision": "day",
                    "is_current": False,
                },
                "ck_education_records_end_precision_pair": {
                    "end_date": date(2024, 6, 1),
                    "end_date_precision": None,
                },
                "ck_education_records_end_precision_values": {
                    "end_date": date(2024, 6, 1),
                    "end_date_precision": "year",
                },
                "ck_education_records_highlights_array": {"highlights_json": {"a": 1}},
                "ck_education_records_institution_nonempty": {"institution": "   "},
                "ck_education_records_month_first_day": {
                    "start_date": date(2020, 9, 2),
                    "start_date_precision": "month",
                },
                "ck_education_records_sort_order": {"sort_order": -1},
                "ck_education_records_start_precision_pair": {
                    "start_date": date(2020, 9, 1),
                    "start_date_precision": None,
                },
                "ck_education_records_start_precision_values": {
                    "start_date": date(2020, 9, 1),
                    "start_date_precision": "year",
                },
            }
            for cname, overrides in edu_cases.items():
                cases.append((cname, "education_records", [_clone(edu, **overrides)]))
            # --- work_experience_records
            work_cases = {
                "ck_work_experience_records_current": {
                    "is_current": True,
                    "end_date": date(2025, 1, 1),
                    "end_date_precision": "day",
                },
                "ck_work_experience_records_date_year_range": {
                    "is_current": False,
                    "start_date": date(999, 1, 1),
                    "start_date_precision": "day",
                    "end_date": None,
                    "end_date_precision": None,
                },
                "ck_work_experience_records_dates_order": {
                    "is_current": False,
                    "start_date": date(2024, 7, 1),
                    "start_date_precision": "day",
                    "end_date": date(2020, 1, 1),
                    "end_date_precision": "day",
                },
                "ck_work_experience_records_employment_type": {"employment_type": "bogus"},
                "ck_work_experience_records_end_precision_pair": {
                    "is_current": False,
                    "end_date": date(2025, 1, 1),
                    "end_date_precision": None,
                },
                "ck_work_experience_records_end_precision_values": {
                    "is_current": False,
                    "end_date": date(2025, 1, 1),
                    "end_date_precision": "year",
                },
                "ck_work_experience_records_highlights_array": {"highlights_json": {"a": 1}},
                "ck_work_experience_records_month_first_day": {
                    "is_current": False,
                    "start_date": date(2024, 7, 2),
                    "start_date_precision": "month",
                    "end_date": None,
                    "end_date_precision": None,
                },
                "ck_work_experience_records_organization_nonempty": {"organization": "  "},
                "ck_work_experience_records_role_nonempty": {"role_title": "  "},
                "ck_work_experience_records_sort_order": {"sort_order": -1},
                "ck_work_experience_records_start_precision_pair": {
                    "is_current": False,
                    "start_date": date(2024, 7, 1),
                    "start_date_precision": None,
                    "end_date": None,
                    "end_date_precision": None,
                },
                "ck_work_experience_records_start_precision_values": {
                    "is_current": False,
                    "start_date": date(2024, 7, 1),
                    "start_date_precision": "year",
                    "end_date": None,
                    "end_date_precision": None,
                },
            }
            for cname, overrides in work_cases.items():
                cases.append((cname, "work_experience_records", [_clone(work, **overrides)]))
            # --- career_goals
            goal_cases = {
                "ck_career_goals_sort_order": {"sort_order": -1},
                "ck_career_goals_target_month_first_day": {
                    "target_date": date(2026, 12, 2),
                    "target_date_precision": "month",
                },
                "ck_career_goals_target_precision_pair": {
                    "target_date": date(2026, 12, 1),
                    "target_date_precision": None,
                },
                "ck_career_goals_target_precision_values": {
                    "target_date": date(2026, 12, 1),
                    "target_date_precision": "year",
                },
                "ck_career_goals_target_year_range": {
                    "target_date": date(999, 12, 31),
                    "target_date_precision": "day",
                },
                "ck_career_goals_title_nonempty": {"title": "  "},
            }
            for cname, overrides in goal_cases.items():
                cases.append((cname, "career_goals", [_clone(goal, **overrides)]))
            # --- skill_catalog
            sk_base = _clone(
                skill,
                skill_key=f"n01.case.{uuid.uuid4().hex[:16]}",
                name=f"N01 case {uuid.uuid4().hex[:8]}",
                aliases_json=[],
                origin="user_created",
                status="active",
            )
            sk_cases = {
                "ck_skill_catalog_aliases_array": {"aliases_json": {"x": 1}},
                "ck_skill_catalog_category": {"category": "bogus"},
                "ck_skill_catalog_name_nonempty": {"name": "  "},
                "ck_skill_catalog_origin": {"origin": "bogus"},
                "ck_skill_catalog_skill_key_format": {"skill_key": "Bad Key!"},
                "ck_skill_catalog_status": {"status": "bogus"},
                "ck_skill_catalog_taxonomy_version_nonempty": {"taxonomy_version": "  "},
            }
            for cname, overrides in sk_cases.items():
                cases.append((cname, "skill_catalog", [dict(sk_base, **overrides)]))
            cases.append(
                (
                    "uq_skill_catalog_skill_key",
                    "skill_catalog",
                    [_clone(skill, skill_key=skill["skill_key"])],
                )
            )
            # --- profile_skills
            ps_base = _clone(ps, revision_id=uuid.UUID(revision_id), skill_id=fresh_skills[3]["id"])
            cases += [
                (
                    "ck_profile_skills_practice_level",
                    "profile_skills",
                    [_d(ps_base, self_assessed_practice_level=5)],
                ),
                (
                    "ck_profile_skills_theory_level",
                    "profile_skills",
                    [_d(ps_base, self_assessed_theory_level=-1)],
                ),
                (
                    "uq_profile_skills_revision_skill",
                    "profile_skills",
                    [_d(ps_base), _dup(ps_base)],
                ),
            ]
            # --- skill_assessments
            ass_self_base = _clone(ass_self, profile_skill_id=fresh_ps[0]["id"])
            ass_rule_base = _clone(ass_rule, profile_skill_id=fresh_ps[1]["id"])
            cases += [
                (
                    "ck_skill_assessments_origin",
                    "skill_assessments",
                    [_d(ass_self_base, assessment_origin="bogus")],
                ),
                (
                    "ck_skill_assessments_practice_level",
                    "skill_assessments",
                    [_d(ass_self_base, assessed_practice_level=-1)],
                ),
                (
                    "ck_skill_assessments_theory_level",
                    "skill_assessments",
                    [_d(ass_self_base, assessed_theory_level=5)],
                ),
                (
                    "ck_skill_assessments_rule_version_forbidden",
                    "skill_assessments",
                    [_d(ass_self_base, assessment_origin="self_declared", rule_version="r1")],
                ),
                (
                    "ck_skill_assessments_rule_version_required",
                    "skill_assessments",
                    [_d(ass_rule_base, rule_version=None)],
                ),
                (
                    "ck_skill_assessments_rule_version_required",
                    "skill_assessments",
                    [_d(ass_rule_base, rule_version="   ")],
                ),
                (
                    "uq_skill_assessments_skill_origin",
                    "skill_assessments",
                    [_d(ass_self_base), _dup(ass_self_base)],
                ),
            ]
            # --- career_skill_evidence
            ev_base = _clone(ev_self, profile_skill_id=ps["id"], revision_id=uuid.UUID(revision_id))
            cases += [
                (
                    "ck_career_skill_evidence_external_reference",
                    "career_skill_evidence",
                    [
                        _d(
                            ev_base,
                            evidence_kind="external_material",
                            note=None,
                            source_reference="   ",
                        )
                    ],
                ),
                (
                    "ck_career_skill_evidence_kind",
                    "career_skill_evidence",
                    [_d(ev_base, evidence_kind="bogus", note=None)],
                ),
                (
                    "ck_career_skill_evidence_self_declaration_note",
                    "career_skill_evidence",
                    [_d(ev_base, note=None)],
                ),
                (
                    "ck_career_skill_evidence_support_role",
                    "career_skill_evidence",
                    [_d(ev_base, support_role="bogus")],
                ),
                (
                    "ck_career_skill_evidence_target",
                    "career_skill_evidence",
                    [_d(ev_base, education_record_id=edu["id"])],
                ),
            ]
            # --- jd_skill_mapping_sets
            mset_fresh = _clone(
                mset,
                analysis_id=uuid.UUID(fresh_analysis_id),
                version=1,
                status="draft",
                confirmed_at=None,
            )
            mset_next_row = _clone(
                mset,
                analysis_id=uuid.UUID(analysis_id),
                version=mset_next,
                status="draft",
                confirmed_at=None,
            )
            cases += [
                (
                    "ck_jd_skill_mapping_sets_active_confirmed",
                    "jd_skill_mapping_sets",
                    [_d(mset_fresh, status="active", confirmed_at=None)],
                ),
                (
                    "ck_jd_skill_mapping_sets_catalog_snapshot_object",
                    "jd_skill_mapping_sets",
                    [_d(mset_next_row, catalog_snapshot_json={"schema_version": "x"})],
                ),
                (
                    "ck_jd_skill_mapping_sets_hashes",
                    "jd_skill_mapping_sets",
                    [_d(mset_next_row, catalog_snapshot_hash="zz")],
                ),
                (
                    "ck_jd_skill_mapping_sets_nonempty_versions",
                    "jd_skill_mapping_sets",
                    [_d(mset_next_row, mapping_rule_version="  ")],
                ),
                (
                    "ck_jd_skill_mapping_sets_requirement_count",
                    "jd_skill_mapping_sets",
                    [_d(mset_next_row, requirement_count=-1)],
                ),
                (
                    "ck_jd_skill_mapping_sets_status",
                    "jd_skill_mapping_sets",
                    [_d(mset_next_row, status="bogus")],
                ),
                (
                    "ck_jd_skill_mapping_sets_version_positive",
                    "jd_skill_mapping_sets",
                    [_d(mset_next_row, status="superseded", version=0, confirmed_at=None)],
                ),
                (
                    "uq_jd_skill_mapping_sets_analysis_version",
                    "jd_skill_mapping_sets",
                    [
                        _d(mset_fresh, status="draft", confirmed_at=None),
                        _dup(mset_fresh, status="superseded", confirmed_at=None),
                    ],
                ),
                (
                    "uq_jd_skill_mapping_sets_active_per_analysis",
                    "jd_skill_mapping_sets",
                    [
                        _d(mset_fresh, status="active", confirmed_at=datetime.now(UTC)),
                        _dup(
                            mset_fresh, status="active", version=2, confirmed_at=datetime.now(UTC)
                        ),
                    ],
                ),
                (
                    "uq_jd_skill_mapping_sets_draft_per_analysis",
                    "jd_skill_mapping_sets",
                    [
                        _d(mset_fresh, status="draft", confirmed_at=None),
                        _dup(mset_fresh, status="draft", version=2, confirmed_at=None),
                    ],
                ),
            ]
            # --- jd_requirement_skill_mappings
            base_mapped = _clone(
                mrow_mapped,
                mapping_set_id=uuid.UUID(set_id),
                requirement_id=req0,
                skill_id=fresh_skills[5]["id"],
                mapping_status="mapped",
                match_method="exact_key",
                confidence="high",
                review_status="not_required",
                reviewed_at=None,
                review_note=None,
                candidates_json=[],
                match_basis_json={},
                taxonomy_version="t1",
                mapping_rule_version="r1",
            )
            ambiguous_base = _clone(
                base_mapped,
                requirement_id=req1,
                skill_id=None,
                mapping_status="ambiguous",
                match_method="exact_name",
                confidence="low",
                review_status="needs_review",
                candidates_json=[{"skill_id": str(fresh_skills[5]["id"])}],
            )
            unmapped_base = _clone(
                base_mapped,
                requirement_id=req2,
                skill_id=None,
                mapping_status="unmapped",
                match_method="none",
                confidence="none",
                review_status="not_required",
                candidates_json=[],
            )
            mr_cases = [
                (
                    "ck_jd_req_skill_map_ambiguous_shape",
                    "jd_requirement_skill_mappings",
                    [_d(ambiguous_base, candidates_json=[])],
                ),
                (
                    "ck_jd_req_skill_map_candidates_array",
                    "jd_requirement_skill_mappings",
                    [_d(base_mapped, candidates_json={"k": 1})],
                ),
                (
                    "ck_jd_req_skill_map_confidence",
                    "jd_requirement_skill_mappings",
                    [_d(base_mapped, confidence="bogus")],
                ),
                (
                    "ck_jd_req_skill_map_mapped_shape",
                    "jd_requirement_skill_mappings",
                    [_d(base_mapped, skill_id=None)],
                ),
                (
                    "ck_jd_req_skill_map_medium_review",
                    "jd_requirement_skill_mappings",
                    [
                        _d(
                            base_mapped,
                            match_method="normalized_name",
                            confidence="medium",
                            review_status="not_required",
                        )
                    ],
                ),
                (
                    "ck_jd_req_skill_map_method",
                    "jd_requirement_skill_mappings",
                    [_d(base_mapped, match_method="bogus")],
                ),
                (
                    "ck_jd_req_skill_map_nonempty_versions",
                    "jd_requirement_skill_mappings",
                    [_d(base_mapped, taxonomy_version="  ")],
                ),
                (
                    "ck_jd_req_skill_map_review",
                    "jd_requirement_skill_mappings",
                    [_d(base_mapped, review_status="bogus")],
                ),
                (
                    "ck_jd_req_skill_map_review_consistency",
                    "jd_requirement_skill_mappings",
                    [
                        _d(
                            base_mapped,
                            match_method="manual_selection",
                            review_status="not_required",
                        )
                    ],
                ),
                (
                    "ck_jd_req_skill_map_reviewed_at",
                    "jd_requirement_skill_mappings",
                    [
                        _d(
                            base_mapped,
                            match_method="manual_selection",
                            review_status="approved",
                            reviewed_at=None,
                        )
                    ],
                ),
                (
                    "ck_jd_req_skill_map_reviewed_at",
                    "jd_requirement_skill_mappings",
                    [
                        _d(
                            base_mapped,
                            match_method="normalized_name",
                            confidence="medium",
                            review_status="needs_review",
                            reviewed_at=datetime.now(UTC),
                        )
                    ],
                ),
                (
                    "ck_jd_req_skill_map_rule_tuple",
                    "jd_requirement_skill_mappings",
                    [_d(base_mapped, review_status="approved", reviewed_at=datetime.now(UTC))],
                ),
                (
                    "ck_jd_req_skill_map_skill_id_by_status",
                    "jd_requirement_skill_mappings",
                    [_d(unmapped_base, skill_id=fresh_skills[5]["id"])],
                ),
                (
                    "ck_jd_req_skill_map_status",
                    "jd_requirement_skill_mappings",
                    [_d(base_mapped, mapping_status="bogus")],
                ),
                (
                    "ck_jd_req_skill_map_unmapped_shape",
                    "jd_requirement_skill_mappings",
                    [_d(unmapped_base, candidates_json=[{"skill_id": "x"}])],
                ),
                (
                    "uq_jd_req_skill_map_set_req_skill",
                    "jd_requirement_skill_mappings",
                    [_d(base_mapped), _dup(base_mapped)],
                ),
                (
                    "uq_jd_req_skill_map_set_req_unresolved",
                    "jd_requirement_skill_mappings",
                    [_d(ambiguous_base), _dup(ambiguous_base)],
                ),
            ]
            cases += mr_cases
            # --- gap_analyses
            gap_super = _clone(gap, version=gap_next, status="superseded", confirmed_at=None)
            cases += [
                (
                    "ck_gap_analyses_confirmed_at",
                    "gap_analyses",
                    [_d(gap_super, status="confirmed", confirmed_at=None)],
                ),
                (
                    "ck_gap_analyses_fingerprint",
                    "gap_analyses",
                    [_d(gap_super, input_fingerprint="xyz")],
                ),
                (
                    "ck_gap_analyses_input_snapshot_object",
                    "gap_analyses",
                    [_d(gap_super, input_snapshot_json={"schema_version": "x"})],
                ),
                (
                    "ck_gap_analyses_nonempty_versions",
                    "gap_analyses",
                    [_d(gap_super, gap_consumer_version="  ")],
                ),
                (
                    "ck_gap_analyses_requirement_count",
                    "gap_analyses",
                    [_d(gap_super, requirement_count=-1)],
                ),
                (
                    "ck_gap_analyses_status",
                    "gap_analyses",
                    [_d(gap_super, status="bogus", confirmed_at=None)],
                ),
                (
                    "ck_gap_analyses_summary_object",
                    "gap_analyses",
                    [_d(gap_super, summary_json=[1, 2])],
                ),
                ("ck_gap_analyses_version_positive", "gap_analyses", [_d(gap_super, version=0)]),
                (
                    "uq_gap_analyses_scope_version",
                    "gap_analyses",
                    [_clone(gap, version=gap["version"], status="superseded", confirmed_at=None)],
                ),
                (
                    "uq_gap_analyses_active_confirmed",
                    "gap_analyses",
                    [
                        _d(gap_super, status="confirmed", confirmed_at=datetime.now(UTC)),
                        _dup(
                            gap_super,
                            version=gap_next + 1,
                            status="confirmed",
                            confirmed_at=datetime.now(UTC),
                        ),
                    ],
                ),
                (
                    "uq_gap_analyses_active_draft",
                    "gap_analyses",
                    [_d(gap_super, status="draft", confirmed_at=None)],
                ),
            ]
            # --- gap_analysis_items
            base_match = _clone(
                item_matched,
                analysis_id=uuid.UUID(gap_id),
                requirement_id=req0,
                target_skill_id=fresh_skills[5]["id"],
                profile_skill_id=None,
                mapping_resolution_status="matched",
            )
            base_unres = _clone(
                item_matched,
                analysis_id=uuid.UUID(gap_id),
                requirement_id=req1,
                target_skill_id=None,
                profile_skill_id=None,
                item_kind="requirement_unresolved",
                required_theory_level=None,
                required_practice_level=None,
                mapping_resolution_status="rejected_only",
                level_evaluation_json={},
                evidence_summary_json={},
            )
            item_cases = [
                ("ck_gap_analysis_items_importance", [_d(base_match, importance="bogus")]),
                ("ck_gap_analysis_items_json_objects", [_d(base_match, level_evaluation_json=[1])]),
                ("ck_gap_analysis_items_kind", [_d(base_match, item_kind="bogus")]),
                (
                    "ck_gap_analysis_items_required_levels",
                    [_d(base_match, required_theory_level=0)],
                ),
                (
                    "ck_gap_analysis_items_required_levels",
                    [_d(base_match, required_theory_level=5)],
                ),
                (
                    "ck_gap_analysis_items_required_levels",
                    [_d(base_match, required_practice_level=5)],
                ),
                (
                    "ck_gap_analysis_items_required_levels",
                    [_d(base_match, required_theory_level=None)],
                ),
                (
                    "ck_gap_analysis_items_required_levels",
                    [_d(base_match, required_practice_level=None)],
                ),
                (
                    "ck_gap_analysis_items_required_levels",
                    [_d(base_unres, required_theory_level=1)],
                ),
                (
                    "ck_gap_analysis_items_required_levels",
                    [_d(base_unres, required_practice_level=2)],
                ),
                (
                    "ck_gap_analysis_items_requirement_type",
                    [_d(base_match, requirement_type="bogus")],
                ),
                (
                    "ck_gap_analysis_items_resolution",
                    [_d(base_match, mapping_resolution_status="bogus")],
                ),
                (
                    "ck_gap_analysis_items_resolution_by_kind",
                    [_d(base_match, mapping_resolution_status="unmapped")],
                ),
                (
                    "ck_gap_analysis_items_resolution_by_kind",
                    [_d(base_unres, mapping_resolution_status="matched")],
                ),
                (
                    "ck_gap_analysis_items_rule_version_nonempty",
                    [_d(base_match, rule_version="  ")],
                ),
                (
                    "ck_gap_analysis_items_target_by_kind",
                    [_d(base_unres, target_skill_id=fresh_skills[4]["id"])],
                ),
                ("ck_gap_analysis_items_target_by_kind", [_d(base_match, target_skill_id=None)]),
                (
                    "uq_gap_analysis_items_analysis_req_skill",
                    [_d(base_match), _dup(base_match)],
                ),
                (
                    "uq_gap_analysis_items_analysis_req_unresolved",
                    [_d(base_unres), _dup(base_unres)],
                ),
            ]
            for cname, steps in item_cases:
                cases.append((cname, "gap_analysis_items", steps))
            # --- gap_recommendations
            base_rec = _clone(
                rec_row,
                analysis_id=uuid.UUID(gap_id),
                item_id=fresh_item["id"],
                requirement_id=req0,
                target_skill_id=fresh_skills[4]["id"],
                recommendation_kind="develop_skill_and_evidence",
                reason_code="skill_gap",
                priority="high",
                rule_version="m3-rules-1.0",
            )
            cases += [
                (
                    "ck_gap_recommendations_kind",
                    "gap_recommendations",
                    [_d(base_rec, recommendation_kind="bogus")],
                ),
                (
                    "ck_gap_recommendations_kind_reason_tuple",
                    "gap_recommendations",
                    [
                        _d(
                            base_rec,
                            recommendation_kind="provide_supporting_evidence",
                            reason_code="skill_gap",
                        )
                    ],
                ),
                (
                    "ck_gap_recommendations_priority",
                    "gap_recommendations",
                    [_d(base_rec, priority="urgent")],
                ),
                (
                    "ck_gap_recommendations_reason",
                    "gap_recommendations",
                    [_d(base_rec, reason_code="bogus")],
                ),
                (
                    "ck_gap_recommendations_rule_version_nonempty",
                    "gap_recommendations",
                    [_d(base_rec, rule_version="  ")],
                ),
                (
                    "uq_gap_recommendations_analysis_item",
                    "gap_recommendations",
                    [_d(base_rec), _dup(base_rec)],
                ),
            ]

            # run all cases
            for conname, table, steps in cases:
                err, last_ok = _run_case(conn, table, steps)
                executed += 1
                rep_match = re.search(r'constraint "([a-z0-9_]+)"', err or "")
                rep = rep_match.group(1) if rep_match else None
                if err is not None and rep:
                    reported_names.add(rep)
                targets.setdefault(conname, []).append(rep or (err or "NO_ERROR"))
                if rep == conname:
                    continue
                if err is None:
                    problems.append(
                        {"target": conname, "table": table, "result": "NO_ERROR_LAST_SUCCEEDED"}
                    )
                elif not last_ok and err.startswith("VALID_STEP_FAILED"):
                    problems.append({"target": conname, "table": table, "result": err[:200]})
                elif rep in db_constraints:
                    # different constraint reported (usually implied by another CHECK)
                    pass
                else:
                    problems.append(
                        {"target": conname, "table": table, "result": (err or "")[:300]}
                    )

        finally:
            trans.rollback()
            conn.close()
        assert not problems, problems[:20]
        direct = reported_names & db_names
        missing = db_names - direct
        subsumed = {m: targets[m] for m in sorted(missing)}
        # every missing target must have been attempted and blocked by a reported, known constraint
        for m, reps in subsumed.items():
            assert reps, f"constraint never attempted: {m}"
            for r in reps:
                assert r in direct, {
                    "constraint": m,
                    "blocked_by": r,
                    "known_direct": sorted(direct)[:5],
                }

        # ---------------------------------------------------- Service / API matrix
        svc_profile = client.post(
            "/api/v1/career-profiles",
            json={"title": "N01 svc"},
            headers={"Idempotency-Key": new_key()},
        )
        assert svc_profile.status_code == 201, svc_profile.text
        svc_profile_id = svc_profile.json()["id"]
        py = _skill_ids(engine)["programming.python"]
        base_body = _revision_body(skill_ids=[py])
        svc_results: list[dict[str, Any]] = []

        def _invalid(conn_: Any, body: dict[str, Any]) -> dict[str, Any]:
            key = new_key()
            rev_before = db_scalar(engine, "SELECT count(*) FROM career_profile_revisions")
            led_before = db_scalar(engine, "SELECT count(*) FROM idempotency_records")
            resp = client.post(
                f"/api/v1/career-profiles/{svc_profile_id}/revisions",
                json=body,
                headers={"Idempotency-Key": key},
            )
            rbody = rpc(resp)
            assert resp.status_code == 422, (resp.status_code, resp.text[:400])
            assert rbody.get("code") in (
                "validation_error",
                "date_year_out_of_range",
                "date_order_invalid",
                "skill_evidence_mismatch",
                "cross_revision_reference",
                "duplicate_skill_declaration",
                "skill_not_found",
            ), rbody
            assert db_scalar(engine, "SELECT count(*) FROM career_profile_revisions") == rev_before
            assert db_scalar(engine, "SELECT count(*) FROM idempotency_records") == led_before
            assert (
                db_scalar(
                    engine,
                    "SELECT count(*) FROM idempotency_records WHERE idempotency_key = :k",
                    k=key,
                )
                == 0
            )
            return {"status": resp.status_code, "code": rbody.get("code")}

        def _case(name: str, mutate: Any) -> None:
            body = copy.deepcopy(base_body)
            mutate(body)
            res = _invalid(None, body)
            svc_results.append({"case": name, **res})

        def _mut(path: str, value: Any) -> Any:
            def apply(body: dict[str, Any]) -> None:
                parts = path.split(".")
                target: Any = body
                for part in parts[:-1]:
                    target = target[int(part)] if part.isdigit() else target[part]
                target[parts[-1]] = value

            return apply

        _case("date_year_edu_low", _mut("education_records.0.start_date", "0999-01-01"))
        _case("date_year_work_low", _mut("work_experience_records.0.start_date", "0001-01-01"))
        _case("date_year_goal_low", _mut("career_goals.0.target_date", "0999-12-31"))

        def _m_edu_order(b: dict[str, Any]) -> None:
            b["education_records"][0].update(
                start_date="2024-06-02",
                start_date_precision="day",
                end_date="2024-06-01",
                end_date_precision="day",
                is_current=False,
            )

        def _m_month_day(b: dict[str, Any]) -> None:
            b["education_records"][0].update(
                start_date="2020-09-02",
                start_date_precision="month",
                end_date=None,
                end_date_precision=None,
                is_current=False,
            )

        def _m_precision_pair(b: dict[str, Any]) -> None:
            b["education_records"][0]["start_date_precision"] = None

        def _m_precision_bad(b: dict[str, Any]) -> None:
            b["education_records"][0]["start_date_precision"] = "year"

        def _m_current_end(b: dict[str, Any]) -> None:
            b["education_records"][0].update(
                is_current=True, end_date="2024-06-01", end_date_precision="month"
            )

        _case("date_order_invalid", _m_edu_order)
        _case("month_precision_not_first_day", _m_month_day)
        _case("precision_pair_mismatch", _m_precision_pair)
        _case("precision_enum_invalid", _m_precision_bad)
        _case("current_with_end_date", _m_current_end)
        _case("highlights_not_array", _mut("education_records.0.highlights", "notalist"))
        _case("sort_order_negative", _mut("education_records.0.sort_order", -1))
        _case("institution_blank", _mut("education_records.0.institution", "   "))
        _case("organization_blank", _mut("work_experience_records.0.organization", "  "))
        _case("role_blank", _mut("work_experience_records.0.role_title", "  "))
        _case("goal_title_blank", _mut("career_goals.0.title", "  "))
        _case("goal_sort_order_negative", _mut("career_goals.0.sort_order", -1))
        _case(
            "goal_target_month_not_first_day",
            _mut("career_goals.0.target_date", "2026-12-02"),
        )
        _case(
            "goal_target_precision_pair_mismatch",
            _mut("career_goals.0.target_date_precision", None),
        )
        _case(
            "goal_target_precision_values_invalid",
            _mut("career_goals.0.target_date_precision", "year"),
        )
        _case("employment_type_invalid", _mut("work_experience_records.0.employment_type", "bogus"))
        _case("self_theory_5", _mut("profile_skills.0.self_assessed_theory_level", 5))
        _case("self_practice_neg", _mut("profile_skills.0.self_assessed_practice_level", -1))
        _case("manual_theory_5", _mut("profile_skills.0.manual_review.assessed_theory_level", 5))
        _case(
            "manual_practice_neg",
            _mut("profile_skills.0.manual_review.assessed_practice_level", -1),
        )
        _case(
            "manual_rule_version_extra", _mut("profile_skills.0.manual_review.rule_version", "r1")
        )

        def _m_self_no_note(b: dict[str, Any]) -> None:
            b["profile_skills"][0]["evidence"][0].pop("note", None)

        def _m_external_no_ref(b: dict[str, Any]) -> None:
            b["profile_skills"][0]["evidence"][3].pop("source_reference", None)

        def _m_edu_no_ref(b: dict[str, Any]) -> None:
            b["profile_skills"][0]["evidence"][1].pop("education_record_ref", None)

        def _m_edu_with_work_ref(b: dict[str, Any]) -> None:
            b["profile_skills"][0]["evidence"][1] = {
                "evidence_kind": "education_record",
                "support_role": "supporting",
                "work_experience_record_ref": "work-1",
            }

        def _m_evidence_kind_bad(b: dict[str, Any]) -> None:
            b["profile_skills"][0]["evidence"][0]["evidence_kind"] = "bogus"

        def _m_support_bad(b: dict[str, Any]) -> None:
            b["profile_skills"][0]["evidence"][0]["support_role"] = "bogus"

        def _m_self_with_source(b: dict[str, Any]) -> None:
            b["profile_skills"][0]["evidence"][0]["source_reference"] = "https://example.invalid/x"

        def _m_dup_skill(b: dict[str, Any]) -> None:
            b["profile_skills"].append(copy.deepcopy(b["profile_skills"][0]))

        def _m_unknown_skill(b: dict[str, Any]) -> None:
            b["profile_skills"][0]["skill_id"] = str(uuid.uuid4())

        _case("self_declaration_missing_note", _m_self_no_note)
        _case("external_missing_reference", _m_external_no_ref)
        _case("education_missing_ref", _m_edu_no_ref)
        _case("education_kind_with_work_ref", _m_edu_with_work_ref)
        _case("evidence_kind_bogus", _m_evidence_kind_bad)
        _case("support_role_bogus", _m_support_bad)
        _case("self_declaration_with_source_reference", _m_self_with_source)
        _case("duplicate_skill_declaration", _m_dup_skill)
        _case("unknown_skill_id", _m_unknown_skill)
        _case("unknown_root_field", _mut("extra_field", 1))

        # valid boundary accepted (date year lower/upper legal bounds, 0/NULL levels)
        def _m_valid_boundary(b: dict[str, Any]) -> None:
            b["education_records"][0].update(
                start_date="1000-01-01",
                start_date_precision="day",
                end_date="9999-12-31",
                end_date_precision="day",
                is_current=False,
            )
            b["career_goals"][0].update(target_date="9999-12-31", target_date_precision="day")
            b["profile_skills"][0]["self_assessed_theory_level"] = 0
            b["profile_skills"][0]["self_assessed_practice_level"] = None

        ok_body = copy.deepcopy(base_body)
        _m_valid_boundary(ok_body)
        ok_key = new_key()
        ok_resp = client.post(
            f"/api/v1/career-profiles/{svc_profile_id}/revisions",
            json=ok_body,
            headers={"Idempotency-Key": ok_key},
        )
        assert ok_resp.status_code == 201, ok_resp.text
        assert (
            db_scalar(
                engine,
                "SELECT count(*) FROM idempotency_records WHERE idempotency_key = :k",
                k=ok_key,
            )
            == 1
        )
        note("service_valid_boundary_201", True)

        # M2 review invalid input matrix (service validation, no ledger, no row change)
        review_analysis = _create_analysis(engine, _mapping_specs())

        def _m2_review_case(name: str, mutate: Any) -> None:
            gen = client.post(
                f"/api/v1/jd-analyses/{review_analysis}/skill-mappings",
                json={},
                headers={"Idempotency-Key": new_key()},
            )
            assert gen.status_code == 201, gen.text
            set_id2 = gen.json()["id"]
            row = db_scalar(
                engine,
                "SELECT id FROM jd_requirement_skill_mappings WHERE mapping_set_id = :s AND "
                "mapping_status = 'mapped' LIMIT 1",
                s=uuid.UUID(set_id2),
            )
            assert row is not None
            row_before = db_scalar(
                engine,
                "SELECT row_to_json(x)::text FROM jd_requirement_skill_mappings x WHERE id = :id",
                id=row,
            )
            led_before = db_scalar(engine, "SELECT count(*) FROM idempotency_records")
            body = {"action": "approve"}
            mutate(body)
            resp = client.post(
                f"/api/v1/skill-mapping-sets/{set_id2}/rows/{row}/review",
                json=body,
                headers={"Idempotency-Key": new_key()},
            )
            rb = rpc(resp)
            assert resp.status_code in (409, 422), (name, resp.status_code, resp.text[:300])
            assert db_scalar(engine, "SELECT count(*) FROM idempotency_records") == led_before
            assert (
                db_scalar(
                    engine,
                    "SELECT row_to_json(x)::text FROM jd_requirement_skill_mappings x WHERE id = "
                    ":id",
                    id=row,
                )
                == row_before
            )
            svc_results.append(
                {"case": f"m2_review_{name}", "status": resp.status_code, "code": rb.get("code")}
            )

        _m2_review_case("action_bogus", _mut("action", "bogus"))
        _m2_review_case("note_too_long", _mut("note", "x" * 501))
        _m2_review_case(
            "select_empty_skills", lambda b: b.update({"action": "select", "skill_ids": []})
        )
        _m2_review_case(
            "select_invalid_uuid",
            lambda b: b.update({"action": "select", "skill_ids": ["not-a-uuid"]}),
        )

        # M3 generator self-checks: required levels 0/5/NULL/incomplete + unresolved NULL,NULL legal
        def _item(kind: str, t: Any, p: Any) -> dict[str, Any]:
            return {"item_kind": kind, "required_theory_level": t, "required_practice_level": p}

        for kind, t, p in (
            ("requirement_unresolved", None, None),
            ("no_gap", 1, 1),
            ("skill_gap", 4, 4),
            ("info_unknown", 1, 4),
        ):
            gap_service._validate_generated_item_levels([_item(kind, t, p)])
        gen_bad: list[dict[str, Any]] = []
        for kind, t, p in (
            ("skill_gap", 0, 2),
            ("skill_gap", 5, 2),
            ("skill_gap", 2, 5),
            ("skill_gap", None, 2),
            ("skill_gap", 2, None),
            ("skill_gap", True, 2),
            ("evidence_gap", 0, None),
            ("no_gap", 2, None),
            ("requirement_unresolved", 1, 1),
            ("requirement_unresolved", None, 2),
        ):
            with pytest.raises(AppError) as ei:
                gap_service._validate_generated_item_levels([_item(kind, t, p)])
            assert ei.value.status_code == 422 and ei.value.code == "analysis_integrity_error"
            gen_bad.append([kind, t, p, ei.value.code])

        # service confirm integrity: tamper a non-unresolved item to another valid-within-CHECK
        # level
        item_id = db_scalar(
            engine,
            "SELECT id FROM gap_analysis_items WHERE analysis_id = :a AND item_kind <> "
            "'requirement_unresolved' ORDER BY id LIMIT 1",
            a=uuid.UUID(gap_id),
        )
        orig_theory = db_scalar(
            engine,
            "SELECT required_theory_level FROM gap_analysis_items WHERE id = :id",
            id=item_id,
        )
        tampered = 4 if orig_theory != 4 else 1
        with engine.begin() as conn:
            conn.execute(
                text("UPDATE gap_analysis_items SET required_theory_level = :l WHERE id = :id"),
                {"l": tampered, "id": item_id},
            )
        tamper_resp = client.post(
            f"/api/v1/gap-analyses/{gap_id}/confirm",
            json={},
            headers={"Idempotency-Key": new_key()},
        )
        tb = rpc(tamper_resp)
        assert tamper_resp.status_code == 422 and tb.get("code") == "analysis_integrity_error", tb
        assert (
            db_scalar(
                engine, "SELECT status FROM gap_analyses WHERE id = :id", id=uuid.UUID(gap_id)
            )
            == "draft"
        )
        with engine.begin() as conn:
            conn.execute(
                text("UPDATE gap_analysis_items SET required_theory_level = :l WHERE id = :id"),
                {"l": orig_theory, "id": item_id},
            )
        # DB direct rejection of 0/5/NULL on the same item
        db_direct_rejections: list[str] = []
        for bad_level in (0, 5, None):
            try:
                with engine.begin() as conn:
                    conn.execute(
                        text(
                            "UPDATE gap_analysis_items SET required_theory_level = :l WHERE id = "
                            ":id"
                        ),
                        {"l": bad_level, "id": item_id},
                    )
                db_direct_rejections.append(f"{bad_level}:ACCEPTED")
            except IntegrityError as exc:
                assert "ck_gap_analysis_items_required_levels" in str(exc.orig)
                db_direct_rejections.append(f"{bad_level}:ck_gap_analysis_items_required_levels")
        assert (
            db_scalar(
                engine,
                "SELECT required_theory_level FROM gap_analysis_items WHERE id = :id",
                id=item_id,
            )
            == orig_theory
        )

        # legal requirement_unresolved (NULL,NULL) path: confirm base gap that has such an item
        unres_row = db_scalar(
            engine,
            "SELECT count(*) FROM gap_analysis_items WHERE analysis_id = :a AND item_kind = "
            "'requirement_unresolved' AND required_theory_level IS NULL AND "
            "required_practice_level IS NULL",
            a=uuid.UUID(gap_id),
        )
        assert unres_row and unres_row >= 1
        conf_resp = client.post(
            f"/api/v1/gap-analyses/{gap_id}/confirm",
            json={},
            headers={"Idempotency-Key": new_key()},
        )
        assert conf_resp.status_code == 200, conf_resp.text
        assert (
            db_scalar(
                engine, "SELECT status FROM gap_analyses WHERE id = :id", id=uuid.UUID(gap_id)
            )
            == "confirmed"
        )

    note(
        "db_inventory_total",
        len(db_names),
        "migration_inventory_total",
        len(mig_names),
        "db_check_count",
        sum(1 for v in db_constraints.values() if v[1] == "check"),
        "db_unique_count",
        sum(1 for v in db_constraints.values() if v[1] == "unique"),
        "db_cases_executed",
        executed,
        "db_direct_constraints_reported",
        len(direct),
        "db_subsumed_constraints",
        subsumed,
        "service_cases",
        svc_results,
        "generator_level_rejections",
        gen_bad,
        "db_item_level_direct_rejections",
        db_direct_rejections,
        "legal_unresolved_null_null_confirmed",
        True,
    )
