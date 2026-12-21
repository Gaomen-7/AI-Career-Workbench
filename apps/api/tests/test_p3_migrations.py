"""P3.1 WP0 migration & schema acceptance tests (D05 G07 P01-P06, P08/P09, N01-N03, N08-N12, N13).

Every DB test runs only against workbench_test via the shared guarded helpers.
"""

from __future__ import annotations

import json
import uuid
from collections import Counter
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.dialects import postgresql
from sqlalchemy.engine import Connection, Engine
from sqlalchemy.exc import IntegrityError

from app.domain.base import Base
from app.domain.gap.entities import REQUIRED_LEVELS_CONDITION
from app.domain.gap.enums import (
    GAP_CONSUMER_VERSION,
    M3_RULE_VERSION,
)
from app.domain.profile.enums import PROFILE_SCHEMA_VERSION, SKILL_TAXONOMY_VERSION
from app.domain.skills.entities import MAP_RULE_TUPLES_SQL
from app.domain.skills.enums import M2_RULE_VERSION, RULE_TUPLES
from tests.test_migration_0002 import (
    API_ROOT,
    EXPECTED_TEST_DB,
    DatabaseTargetError,
    _reset_public_schema,
    _table_names,
    _version_num,
    assert_migration_target,
    ensure_test_database,
    run_guarded_alembic,
    upgrade_head_guarded,
    upgrade_to_guarded,
)

P1_TABLES = {
    "jobs",
    "job_revisions",
    "runs",
    "jd_analyses",
    "requirements",
    "requirement_evidence",
    "idempotency_records",
}
P2_TABLES = {
    "projects",
    "git_repositories",
    "project_repositories",
    "git_snapshots",
    "git_snapshot_files",
    "engineering_evidence",
    "project_audits",
    "audit_evidence_links",
    "project_contributions",
}
P3_0007_TABLES = {
    "career_profiles",
    "career_profile_revisions",
    "education_records",
    "work_experience_records",
    "career_goals",
    "skill_catalog",
    "profile_skills",
    "skill_assessments",
    "career_skill_evidence",
}
P3_0008_TABLES = {"jd_skill_mapping_sets", "jd_requirement_skill_mappings"}
P3_0009_TABLES = {"gap_analyses", "gap_analysis_items", "gap_recommendations"}
CP_0010_TABLES = {"career_packs"}
# MVP Application Ready: migration 0011 adds resumes; 0012 adds interview_practices.
RESUME_0011_TABLES = {"resumes"}
INTERVIEW_0012_TABLES = {"interview_practices"}
ALL_BUSINESS_TABLES = (
    P1_TABLES
    | P2_TABLES
    | P3_0007_TABLES
    | P3_0008_TABLES
    | P3_0009_TABLES
    | CP_0010_TABLES
    | RESUME_0011_TABLES
    | INTERVIEW_0012_TABLES
)
P3_TABLES = P3_0007_TABLES | P3_0008_TABLES | P3_0009_TABLES
MVP_CP_TABLES = CP_0010_TABLES
MVP_AR_TABLES = RESUME_0011_TABLES | INTERVIEW_0012_TABLES

PARTIAL_UNIQUE_INDEXES = {
    "career_profile_revisions": {
        "uq_career_profile_revisions_active_draft": "'draft'",
        "uq_career_profile_revisions_active_confirmed": "'confirmed'",
    },
    "jd_skill_mapping_sets": {
        "uq_jd_skill_mapping_sets_active_per_analysis": "'active'",
        "uq_jd_skill_mapping_sets_draft_per_analysis": "'draft'",
    },
    "jd_requirement_skill_mappings": {
        "uq_jd_req_skill_map_set_req_skill": "skill_id IS NOT NULL",
        "uq_jd_req_skill_map_set_req_unresolved": "skill_id IS NULL",
    },
    "gap_analyses": {
        "uq_gap_analyses_active_draft": "'draft'",
        "uq_gap_analyses_active_confirmed": "'confirmed'",
    },
    "gap_analysis_items": {
        "uq_gap_analysis_items_analysis_req_skill": "target_skill_id IS NOT NULL",
        "uq_gap_analysis_items_analysis_req_unresolved": "target_skill_id IS NULL",
    },
    "career_packs": {
        "uq_career_packs_active_draft": "'draft'",
        "uq_career_packs_active_confirmed": "'confirmed'",
    },
}


def _engine(url: str) -> Engine:
    return create_engine(url, connect_args={"connect_timeout": 3})


@pytest.fixture(scope="module")
def db_url() -> str:
    return ensure_test_database()


@pytest.fixture()
def head_url(db_url: str) -> Iterator[str]:
    _reset_public_schema(db_url)
    upgrade_head_guarded(db_url)
    yield db_url


def _constraint_names(engine: Engine) -> dict[str, set[str]]:
    out: dict[str, set[str]] = {}
    with engine.connect() as conn:
        rows = conn.execute(
            text(
                "select rel.relname, con.conname from pg_constraint con "
                "join pg_class rel on rel.oid = con.conrelid "
                "join pg_namespace ns on ns.oid = rel.relnamespace "
                "where ns.nspname = 'public'"
            )
        ).fetchall()
    for table, name in rows:
        out.setdefault(table, set()).add(name)
    return out


def _index_names(engine: Engine) -> dict[str, set[str]]:
    out: dict[str, set[str]] = {}
    insp = inspect(engine)
    for table in _table_names_from_inspector(insp):
        out[table] = {i["name"] for i in insp.get_indexes(table)}
    return out


def _table_names_from_inspector(insp: object) -> list[str]:
    return list(insp.get_table_names())


# ---------------------------------------------------------------------------
# P01: stepwise upgrade 0006 -> 0007 -> 0008 -> 0009
# ---------------------------------------------------------------------------


def test_p01_stepwise_upgrade_exact_tables(db_url: str) -> None:
    _reset_public_schema(db_url)
    upgrade_to_guarded(db_url, "0006")
    assert _version_num(db_url) == "0006"
    assert _table_names(db_url) == (P1_TABLES | P2_TABLES | {"alembic_version"})
    upgrade_to_guarded(db_url, "0007")
    assert _version_num(db_url) == "0007"
    assert _table_names(db_url) == (P1_TABLES | P2_TABLES | P3_0007_TABLES | {"alembic_version"})
    upgrade_to_guarded(db_url, "0008")
    assert _version_num(db_url) == "0008"
    assert _table_names(db_url) == (
        P1_TABLES | P2_TABLES | P3_0007_TABLES | P3_0008_TABLES | {"alembic_version"}
    )
    upgrade_to_guarded(db_url, "0009")
    assert _version_num(db_url) == "0009"
    assert _table_names(db_url) == (
        P1_TABLES | P2_TABLES | P3_TABLES | {"alembic_version"}
    )
    assert len(P1_TABLES | P2_TABLES | P3_TABLES) == 30
    upgrade_to_guarded(db_url, "0010")
    assert _version_num(db_url) == "0010"
    assert _table_names(db_url) == (
        P1_TABLES | P2_TABLES | P3_TABLES | CP_0010_TABLES | {"alembic_version"}
    )
    assert len(P1_TABLES | P2_TABLES | P3_TABLES | CP_0010_TABLES) == 31
    upgrade_to_guarded(db_url, "0011")
    assert _version_num(db_url) == "0011"
    assert _table_names(db_url) == (
        P1_TABLES | P2_TABLES | P3_TABLES | CP_0010_TABLES | RESUME_0011_TABLES
        | {"alembic_version"}
    )
    upgrade_to_guarded(db_url, "0012")
    assert _version_num(db_url) == "0012"
    assert _table_names(db_url) == (ALL_BUSINESS_TABLES | {"alembic_version"})
    assert len(ALL_BUSINESS_TABLES) == 33


# ---------------------------------------------------------------------------
# P02: upgrade head twice is idempotent
# ---------------------------------------------------------------------------


def test_p02_upgrade_head_twice_idempotent(db_url: str) -> None:
    _reset_public_schema(db_url)
    upgrade_head_guarded(db_url)
    first_tables = _table_names(db_url)
    engine = _engine(db_url)
    try:
        first_checks = _constraint_names(engine)
        first_indexes = _index_names(engine)
    finally:
        engine.dispose()
    upgrade_head_guarded(db_url)
    assert _version_num(db_url) == "0012"
    assert _table_names(db_url) == first_tables
    engine = _engine(db_url)
    try:
        assert _constraint_names(engine) == first_checks
        assert _index_names(engine) == first_indexes
    finally:
        engine.dispose()


# ---------------------------------------------------------------------------
# P03: stepwise downgrade 0009 -> 0008 -> 0007 -> 0006 and re-upgrade; data kept
# ---------------------------------------------------------------------------


def _schema_snapshot(engine: Engine, tables: set[str]) -> dict[str, object]:
    insp = inspect(engine)
    snap: dict[str, object] = {}
    for table in sorted(tables):
        snap[table] = {
            "columns": [
                (c["name"], str(c["type"].compile(dialect=postgresql.dialect())), c["nullable"])
                for c in insp.get_columns(table)
            ],
            "pk": insp.get_pk_constraint(table),
            "fks": sorted(
                (
                    tuple(fk["constrained_columns"]),
                    tuple(fk["referred_columns"]),
                    (fk.get("options") or {}).get("ondelete"),
                )
                for fk in insp.get_foreign_keys(table)
            ),
            "indexes": sorted(
                (i["name"], tuple(i["column_names"]), bool(i["unique"]))
                for i in insp.get_indexes(table)
            ),
        }
    return snap


def test_p03_stepwise_downgrade_roundtrip_keeps_p1_p2(db_url: str) -> None:
    _reset_public_schema(db_url)
    upgrade_to_guarded(db_url, "0006")
    sentinel_id = str(uuid.uuid4())
    now = "2026-12-19T00:00:00+00:00"
    with _engine(db_url).begin() as conn:
        conn.execute(
            text(
                "insert into jobs(id,title,company,source_url,status,created_at,updated_at) "
                "values (:id,'sentinel','c','u','active',:n,:n)"
            ),
            {"id": sentinel_id, "n": now},
        )
    engine = _engine(db_url)
    try:
        before = _schema_snapshot(engine, P1_TABLES | P2_TABLES)
    finally:
        engine.dispose()
    upgrade_head_guarded(db_url)
    assert _version_num(db_url) == "0012"
    assert _table_names(db_url) == (ALL_BUSINESS_TABLES | {"alembic_version"})
    run_guarded_alembic(db_url, EXPECTED_TEST_DB, lambda cfg: command.downgrade(cfg, "0009"))
    assert _version_num(db_url) == "0009"
    assert _table_names(db_url) == (
        P1_TABLES | P2_TABLES | P3_TABLES | {"alembic_version"}
    )
    run_guarded_alembic(db_url, EXPECTED_TEST_DB, lambda cfg: command.downgrade(cfg, "0008"))
    assert _version_num(db_url) == "0008"
    assert _table_names(db_url) == (
        P1_TABLES | P2_TABLES | P3_0007_TABLES | P3_0008_TABLES | {"alembic_version"}
    )
    run_guarded_alembic(db_url, EXPECTED_TEST_DB, lambda cfg: command.downgrade(cfg, "0007"))
    assert _version_num(db_url) == "0007"
    assert _table_names(db_url) == (P1_TABLES | P2_TABLES | P3_0007_TABLES | {"alembic_version"})
    assert not (P3_0008_TABLES & _table_names(db_url))
    run_guarded_alembic(db_url, EXPECTED_TEST_DB, lambda cfg: command.downgrade(cfg, "0006"))
    assert _version_num(db_url) == "0006"
    assert _table_names(db_url) == (P1_TABLES | P2_TABLES | {"alembic_version"})
    engine = _engine(db_url)
    try:
        assert _schema_snapshot(engine, P1_TABLES | P2_TABLES) == before
        with engine.connect() as conn:
            row = conn.execute(
                text("select title, status from jobs where id = :id"), {"id": sentinel_id}
            ).one()
            assert tuple(row) == ("sentinel", "active")
    finally:
        engine.dispose()
    upgrade_head_guarded(db_url)
    assert _version_num(db_url) == "0012"
    assert _table_names(db_url) == (ALL_BUSINESS_TABLES | {"alembic_version"})


# ---------------------------------------------------------------------------
# P04: compare_metadata zero diff
# ---------------------------------------------------------------------------


def test_p04_compare_metadata_zero_diff(head_url: str) -> None:
    engine = _engine(head_url)
    try:
        with engine.connect() as conn:
            mc = MigrationContext.configure(conn)
            diff = compare_metadata(mc, Base.metadata)
            assert diff == []
    finally:
        engine.dispose()


# ---------------------------------------------------------------------------
# P05: exact introspection of all P3 tables against ORM metadata + frozen design
# ---------------------------------------------------------------------------


def _orm_check_names(table_name: str) -> set[str]:
    table = Base.metadata.tables[table_name]
    return {
        c.name for c in table.constraints if c.__class__.__name__ == "CheckConstraint" and c.name
    }


def _orm_unique_names(table_name: str) -> set[str]:
    table = Base.metadata.tables[table_name]
    return {
        c.name for c in table.constraints if c.__class__.__name__ == "UniqueConstraint" and c.name
    }


def test_p05_exact_introspection(head_url: str) -> None:
    engine = _engine(head_url)
    insp = inspect(engine)
    try:
        assert set(insp.get_table_names()) == ALL_BUSINESS_TABLES | {"alembic_version"}
        assert len(ALL_BUSINESS_TABLES) == 33
        check_names = _constraint_names(engine)
        dialect = postgresql.dialect()
        for table_name in sorted(P3_TABLES | MVP_CP_TABLES | MVP_AR_TABLES):
            orm_table = Base.metadata.tables[table_name]
            db_cols = {c["name"]: c for c in insp.get_columns(table_name)}
            orm_cols = {c.name: c for c in orm_table.columns}
            assert set(db_cols) == set(orm_cols), table_name
            for name, orm_col in orm_cols.items():
                db_col = db_cols[name]
                assert str(db_col["type"].compile(dialect=dialect)) == str(
                    orm_col.type.compile(dialect=dialect)
                ), f"{table_name}.{name} type"
                assert db_col["nullable"] == orm_col.nullable, f"{table_name}.{name} nullable"
                assert db_col["default"] is None, f"{table_name}.{name} server_default forbidden"
            pk = insp.get_pk_constraint(table_name)
            assert tuple(pk["constrained_columns"]) == tuple(
                c.name for c in orm_table.primary_key.columns
            ), table_name
            for fk in insp.get_foreign_keys(table_name):
                assert (fk.get("options") or {}).get("ondelete") == "RESTRICT", (
                    table_name,
                    fk,
                )
                assert (fk.get("options") or {}).get("onupdate") in (None, "NO ACTION"), (
                    table_name,
                    fk,
                )
            assert _orm_unique_names(table_name) <= {
                u["name"] for u in insp.get_unique_constraints(table_name)
            } | {i["name"] for i in insp.get_indexes(table_name) if i["unique"]}
            assert _orm_check_names(table_name) <= check_names.get(table_name, set())
            assert _orm_check_names(table_name) == {
                n for n in check_names.get(table_name, set()) if n.startswith("ck_")
            }, f"{table_name} check names drift"
            orm_indexes = {i.name for i in orm_table.indexes if i.name}
            db_indexes = {i["name"] for i in insp.get_indexes(table_name)} - {
                u["name"] for u in insp.get_unique_constraints(table_name)
            }
            assert orm_indexes == db_indexes, f"{table_name} index names drift"
            for index_name, predicate in PARTIAL_UNIQUE_INDEXES.get(table_name, {}).items():
                idx = next(i for i in insp.get_indexes(table_name) if i["name"] == index_name)
                assert idx["unique"] is True, index_name
                where = (idx.get("dialect_options") or {}).get("postgresql_where")
                assert where is not None and predicate in str(where), (index_name, where)
        with engine.connect() as conn:
            trigger_count = conn.execute(
                text(
                    "select count(*) from pg_trigger t join pg_class r on r.oid=t.tgrelid "
                    "where not t.tgisinternal and r.relname = any(:t)"
                ),
                {"t": sorted(P3_TABLES | MVP_CP_TABLES | MVP_AR_TABLES)},
            ).scalar_one()
            assert trigger_count == 0
            rule_def = conn.execute(
                text(
                    "select pg_get_constraintdef(oid) from pg_constraint "
                    "where conname = 'ck_jd_req_skill_map_rule_tuple'"
                )
            ).scalar_one()
            levels_def = conn.execute(
                text(
                    "select pg_get_constraintdef(oid) from pg_constraint "
                    "where conname = 'ck_gap_analysis_items_required_levels'"
                )
            ).scalar_one()
    finally:
        engine.dispose()
    # 21 tuples = 20 ORs; every column value appears exactly the expected number of times.
    assert len(RULE_TUPLES) == 21
    assert rule_def.count(" OR ") == 20
    expected_counts: Counter[str] = Counter()
    for tup in RULE_TUPLES:
        for value in tup:
            expected_counts[value] += 1
    for value, count in expected_counts.items():
        assert rule_def.count(f"'{value}'::text") == count, value
    # R1.2 / R12-01 tightened CHECK: PostgreSQL normalizes BETWEEN to >= 1 AND <= 4;
    # the source literal keeps BETWEEN 1 AND 4 (asserted below and in migration 0009).
    assert levels_def.count("IS NOT NULL") == 2
    assert levels_def.count("required_theory_level IS NOT NULL") == 1
    assert levels_def.count("required_practice_level IS NOT NULL") == 1
    assert "(required_theory_level >= 1) AND (required_theory_level <= 4)" in levels_def
    assert "(required_practice_level >= 1) AND (required_practice_level <= 4)" in levels_def
    assert REQUIRED_LEVELS_CONDITION.count("BETWEEN 1 AND 4") == 2
    assert "required_theory_level IS NOT NULL" in REQUIRED_LEVELS_CONDITION
    assert "required_practice_level IS NOT NULL" in REQUIRED_LEVELS_CONDITION
    migration_0009 = (
        Path(API_ROOT) / "migrations" / "versions" / "0009_p3_gap_analysis.py"
    ).read_text(encoding="utf-8")
    assert migration_0009.count("BETWEEN 1 AND 4") == 2
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "migration_0009_module",
        Path(API_ROOT) / "migrations" / "versions" / "0009_p3_gap_analysis.py",
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.REQUIRED_LEVELS_CONDITION == REQUIRED_LEVELS_CONDITION
    assert MAP_RULE_TUPLES_SQL in (
        "(mapping_status, match_method, confidence, review_status) IN " + MAP_RULE_TUPLES_SQL
    )


# ---------------------------------------------------------------------------
# P06: guard rejects other databases before executing; P3 never uses t1_6b marker
# ---------------------------------------------------------------------------


def test_p06_guard_rejects_other_database(db_url: str) -> None:
    admin = _engine(db_url.replace("/workbench_test", "/postgres"))
    try:
        with admin.connect() as conn:
            with pytest.raises(DatabaseTargetError):
                assert_migration_target(conn, EXPECTED_TEST_DB)
    finally:
        admin.dispose()
    called: list[bool] = []

    def _operation(cfg: object) -> None:
        called.append(True)

    with pytest.raises(DatabaseTargetError):
        run_guarded_alembic(db_url, "workbench_other", _operation)
    assert called == []
    env_src = (Path(API_ROOT) / "migrations" / "env.py").read_text(encoding="utf-8")
    assert 'ALLOWED_MIGRATION_DATABASE = "workbench_test"' in env_src
    for migration in (
        "0007_p3_career_profile.py",
        "0008_p3_skill_mapping.py",
        "0009_p3_gap_analysis.py",
    ):
        src = (Path(API_ROOT) / "migrations" / "versions" / migration).read_text(encoding="utf-8")
        assert "t1_6b" not in src, migration
        assert "DROP TABLE" not in src.upper().replace("OP.DROP_TABLE", "")
        assert 'ondelete="CASCADE"' not in src
        assert 'ondelete="SET NULL"' not in src


# ---------------------------------------------------------------------------
# N02: P3 migrations only create P3 tables and never alter P1/P2 tables
# ---------------------------------------------------------------------------


def test_n02_p3_migrations_scope_static() -> None:
    import re

    versions = Path(API_ROOT) / "migrations" / "versions"
    created: list[str] = []
    dropped: list[str] = []
    for migration in (
        "0007_p3_career_profile.py",
        "0008_p3_skill_mapping.py",
        "0009_p3_gap_analysis.py",
    ):
        src = (versions / migration).read_text(encoding="utf-8")
        created += re.findall(r'op\.create_table\(\s*"([a-z_]+)"', src)
        dropped += re.findall(r'op\.drop_table\(\s*"([a-z_]+)"', src)
        assert "op.add_column" not in src
        assert "op.alter_column" not in src
        assert "op.create_trigger" not in src
        assert "op.execute" not in src
    assert set(created) == P3_TABLES
    assert set(dropped) == P3_TABLES
    assert len(created) == 14


# ---------------------------------------------------------------------------
# Shared synthetic SQL fixtures for DB-constraint tests (rolled back)
# ---------------------------------------------------------------------------


@contextmanager
def _rolled_back(engine: Engine) -> Iterator[Connection]:
    conn = engine.connect()
    trans = conn.begin()
    try:
        yield conn
    finally:
        trans.rollback()
        conn.close()


def _new_id() -> str:
    return str(uuid.uuid4())


def _insert_chain(conn: Connection) -> dict[str, str]:
    ids = {
        k: _new_id()
        for k in (
            "job",
            "rev",
            "run",
            "ana",
            "req",
            "skill",
            "prof",
            "prev",
            "mset",
            "gap",
        )
    }
    now = "2026-12-19T00:00:00+00:00"
    h = "a" * 64
    conn.execute(
        text(
            "insert into jobs(id,title,company,source_url,status,created_at,updated_at) "
            "values (:id,'t','c','u','active',:n,:n)"
        ),
        {"id": ids["job"], "n": now},
    )
    conn.execute(
        text(
            "insert into job_revisions(id,job_id,version,raw_jd,content_hash,"
            "metadata_json,created_at) values (:id,:j,1,'raw',:h,'{}'::jsonb,:n)"
        ),
        {"id": ids["rev"], "j": ids["job"], "h": "b" * 64, "n": now},
    )
    conn.execute(
        text(
            "insert into runs(id,job_revision_id,workflow,status,attempt_count,"
            "created_at,updated_at) values (:id,:r,'x','succeeded',1,:n,:n)"
        ),
        {"id": ids["run"], "r": ids["rev"], "n": now},
    )
    conn.execute(
        text(
            "insert into jd_analyses(id,job_revision_id,version,status,origin,schema_version,"
            "taxonomy_version,summary_json,unknowns_json,provenance_json,created_at,updated_at) "
            "values (:id,:r,1,'confirmed','manual','1.1','1.0','{}'::jsonb,"
            "'[]'::jsonb,'{}'::jsonb,:n,:n)"
        ),
        {"id": ids["ana"], "r": ids["rev"], "n": now},
    )
    conn.execute(
        text(
            "insert into requirements(id,analysis_id,capability_key,name,category,description,"
            "technologies,requirement_type,requirement_type_source,importance,source_type,"
            "sort_order,created_at) values (:id,:a,'cap','n','programming','',"
            "'[]'::jsonb,'required','explicit','high','explicit',0,:n)"
        ),
        {"id": ids["req"], "a": ids["ana"], "n": now},
    )
    conn.execute(
        text(
            "insert into skill_catalog(id,skill_key,name,category,aliases_json,"
            "taxonomy_version,origin,status,created_at,updated_at) values (:id,:k,'n',"
            "'programming','[]'::jsonb,'1.0','seed','active',:n,:n)"
        ),
        {"id": ids["skill"], "k": "skill_" + ids["skill"][:8], "n": now},
    )
    conn.execute(
        text(
            "insert into career_profiles(id,owner_id,title,status,created_at,updated_at) "
            "values (:id,'owner-1','t','active',:n,:n)"
        ),
        {"id": ids["prof"], "n": now},
    )
    conn.execute(
        text(
            "insert into career_profile_revisions(id,profile_id,version,status,schema_version,"
            "content_fingerprint,created_at,updated_at) values (:id,:p,1,'draft',:sv,:h,:n,:n)"
        ),
        {"id": ids["prev"], "p": ids["prof"], "sv": PROFILE_SCHEMA_VERSION, "h": h, "n": now},
    )
    conn.execute(
        text(
            "insert into jd_skill_mapping_sets(id,analysis_id,job_revision_id,version,status,"
            "mapping_rule_version,taxonomy_version,catalog_snapshot_hash,catalog_snapshot_json,"
            "input_fingerprint,content_fingerprint,requirement_count,created_at,updated_at,"
            "confirmed_at) values (:id,:a,:jr,1,'active',:mr,:tv,:h,cast(:s as jsonb),:h,:h,"
            "1,:n,:n,:n)"
        ),
        {
            "id": ids["mset"],
            "a": ids["ana"],
            "jr": ids["rev"],
            "mr": M2_RULE_VERSION,
            "tv": SKILL_TAXONOMY_VERSION,
            "h": h,
            "s": json.dumps({"schema_version": "m2.catalog_snapshot.v1", "skills": []}),
            "n": now,
        },
    )
    snap = {
        "schema_version": "m3.input_snapshot.v1",
        "career_profile": {},
        "jd": {},
        "mapping": {},
        "p2_reference_states": {},
        "date_context": {},
    }
    conn.execute(
        text(
            "insert into gap_analyses(id,career_profile_revision_id,job_revision_id,"
            "jd_analysis_id,mapping_set_id,version,status,rule_version,gap_consumer_version,"
            "requirement_count,input_fingerprint,input_snapshot_json,summary_json,created_at,"
            "updated_at) values (:id,:pr,:jr,:a,:m,1,'draft',:rv,:cv,1,:h,cast(:s as jsonb), "
            "'{}'::jsonb,:n,:n)"
        ),
        {
            "id": ids["gap"],
            "pr": ids["prev"],
            "jr": ids["rev"],
            "a": ids["ana"],
            "m": ids["mset"],
            "rv": M3_RULE_VERSION,
            "cv": GAP_CONSUMER_VERSION,
            "h": h,
            "s": json.dumps(snap),
            "n": now,
        },
    )
    return ids


def _insert_item(
    conn: Connection,
    ids: dict[str, str],
    *,
    kind: str,
    theory: int | None,
    practice: int | None,
    req_id: str | None = None,
    skill_id: str | None = None,
    resolution: str | None = None,
) -> str:
    req_id = req_id or ids["req"]
    skill_id = skill_id or ids["skill"]
    if kind == "requirement_unresolved":
        skill_id_val = None
        resolution = resolution or "unmapped"
    else:
        skill_id_val = skill_id
        resolution = resolution or "matched"
    item_id = _new_id()
    conn.execute(
        text(
            "insert into gap_analysis_items(id,analysis_id,requirement_id,target_skill_id,"
            "item_kind,requirement_type,importance,required_theory_level,required_practice_level,"
            "mapping_resolution_status,level_evaluation_json,evidence_summary_json,detail_json,"
            "rule_version,created_at) values (:id,:g,:r,:s,:k,'required','high',:t,:p,:ms,"
            "'{}'::jsonb,'{}'::jsonb,'{}'::jsonb,:rv,:n)"
        ),
        {
            "id": item_id,
            "g": ids["gap"],
            "r": req_id,
            "s": skill_id_val,
            "k": kind,
            "t": theory,
            "p": practice,
            "ms": resolution,
            "rv": M3_RULE_VERSION,
            "n": "2026-12-19T00:00:00+00:00",
        },
    )
    return item_id


def _fresh_requirement(conn: Connection, ids: dict[str, str]) -> str:
    req = _new_id()
    conn.execute(
        text(
            "insert into requirements(id,analysis_id,capability_key,name,category,description,"
            "technologies,requirement_type,requirement_type_source,importance,source_type,"
            "sort_order,created_at) values (:id,:a,:k,'n','programming','',"
            "'[]'::jsonb,'required','explicit','high','explicit',0,:n)"
        ),
        {"id": req, "a": ids["ana"], "k": "cap-" + req[:8], "n": "2026-12-19T00:00:00+00:00"},
    )
    return req


def _assert_rejected(conn: Connection, sql: str, params: dict[str, object]) -> None:
    with pytest.raises(IntegrityError):
        with conn.begin_nested():
            conn.execute(text(sql), params)


def _item_count(conn: Connection) -> int:
    return conn.execute(text("select count(*) from gap_analysis_items")).scalar_one()


# ---------------------------------------------------------------------------
# P08 / P09 / N08-N12: M3 required-level CHECK (R1.2 tightened to 1..4 NOT NULL)
# ---------------------------------------------------------------------------


def test_p08_p09_and_n08_n12_required_levels_matrix(head_url: str) -> None:
    engine = _engine(head_url)
    try:
        with _rolled_back(engine) as conn:
            ids = _insert_chain(conn)
            now = "2026-12-19T00:00:00+00:00"
            # P08: non-unresolved 1..4 boundary values accepted for every item kind.
            accepted = 0
            for kind in ("no_gap", "skill_gap", "evidence_gap", "info_unknown"):
                for theory, practice in ((1, 1), (1, 4), (4, 1), (4, 4), (3, 3)):
                    req = _fresh_requirement(conn, ids)
                    _insert_item(conn, ids, kind=kind, theory=theory, practice=practice, req_id=req)
                    accepted += 1
            assert accepted == 20
            assert _item_count(conn) == 20
            # P09: requirement_unresolved accepts only (NULL, NULL).
            _insert_item(
                conn,
                ids,
                kind="requirement_unresolved",
                theory=None,
                practice=None,
                req_id=_fresh_requirement(conn, ids),
                skill_id=None,
            )
            assert _item_count(conn) == 21
            before = _item_count(conn)
            for theory, practice in ((3, None), (None, 3), (3, 3)):
                _assert_rejected(
                    conn,
                    "insert into gap_analysis_items(id,analysis_id,requirement_id,target_skill_id,"
                    "item_kind,requirement_type,importance,required_theory_level,"
                    "required_practice_level,mapping_resolution_status,level_evaluation_json,"
                    "evidence_summary_json,detail_json,rule_version,created_at) "
                    "values (:id,:g,:r,null,'requirement_unresolved','required','high',"
                    ":t,:p,'unmapped','{}'::jsonb,'{}'::jsonb,'{}'::jsonb,:rv,:n)",
                    {
                        "id": _new_id(),
                        "g": ids["gap"],
                        "r": _fresh_requirement(conn, ids),
                        "t": theory,
                        "p": practice,
                        "rv": M3_RULE_VERSION,
                        "n": now,
                    },
                )
            assert _item_count(conn) == before
            # N08-N12: non-unresolved 0 / 5 / NULL combinations rejected for all kinds.
            bad = (
                (0, 3),
                (3, 0),
                (5, 3),
                (3, 5),
                (0, 0),
                (5, 5),
                (None, 3),
                (3, None),
                (None, None),
            )
            for kind in ("no_gap", "skill_gap", "evidence_gap", "info_unknown"):
                for theory, practice in bad:
                    req = _fresh_requirement(conn, ids)
                    _assert_rejected(
                        conn,
                        "insert into gap_analysis_items(id,analysis_id,requirement_id,"
                        "target_skill_id,item_kind,requirement_type,importance,"
                        "required_theory_level,required_practice_level,"
                        "mapping_resolution_status,level_evaluation_json,evidence_summary_json,"
                        "detail_json,rule_version,created_at) values (:id,:g,:r,:s,:k,"
                        "'required','high',:t,:p,'matched','{}'::jsonb,'{}'::jsonb,"
                        "'{}'::jsonb,:rv,:n)",
                        {
                            "id": _new_id(),
                            "g": ids["gap"],
                            "r": req,
                            "s": ids["skill"],
                            "k": kind,
                            "t": theory,
                            "p": practice,
                            "rv": M3_RULE_VERSION,
                            "n": now,
                        },
                    )
            assert _item_count(conn) == before
            # UPDATE path: a valid skill_gap row cannot be mutated to 0 / NULL levels.
            req = _fresh_requirement(conn, ids)
            item_id = _insert_item(conn, ids, kind="skill_gap", theory=1, practice=4, req_id=req)
            for theory, practice in ((0, 4), (5, 4), (None, 4), (4, None), (None, None)):
                _assert_rejected(
                    conn,
                    "update gap_analysis_items set required_theory_level = :t, "
                    "required_practice_level = :p where id = :id",
                    {"t": theory, "p": practice, "id": item_id},
                )
                with conn.begin_nested():
                    row = conn.execute(
                        text(
                            "select required_theory_level, required_practice_level "
                            "from gap_analysis_items where id = :id"
                        ),
                        {"id": item_id},
                    ).one()
                    assert tuple(row) == (1, 4)
    finally:
        engine.dispose()


# ---------------------------------------------------------------------------
# N03: FK RESTRICT prevents deleting P1/P2/M3 parents; no cascade
# ---------------------------------------------------------------------------


def test_n03_fk_restrict_blocks_parent_deletes(head_url: str) -> None:
    engine = _engine(head_url)
    try:
        with _rolled_back(engine) as conn:
            ids = _insert_chain(conn)
            now = "2026-12-19T00:00:00+00:00"
            req = _fresh_requirement(conn, ids)
            item_id = _insert_item(conn, ids, kind="skill_gap", theory=3, practice=3, req_id=req)
            rec_id = _new_id()
            conn.execute(
                text(
                    "insert into gap_recommendations(id,analysis_id,item_id,requirement_id,"
                    "target_skill_id,recommendation_kind,reason_code,priority,rule_version,"
                    "created_at) values (:id,:g,:i,:r,:s,'develop_skill_and_evidence',"
                    "'skill_gap','high',:rv,:n)"
                ),
                {
                    "id": rec_id,
                    "g": ids["gap"],
                    "i": item_id,
                    "r": req,
                    "s": ids["skill"],
                    "rv": M3_RULE_VERSION,
                    "n": now,
                },
            )
            targets = {
                "skill_catalog": ids["skill"],
                "requirements": req,
                "gap_analysis_items": item_id,
                "gap_analyses": ids["gap"],
                "career_profile_revisions": ids["prev"],
                "career_profiles": ids["prof"],
                "jd_skill_mapping_sets": ids["mset"],
                "jd_analyses": ids["ana"],
                "job_revisions": ids["rev"],
                "jobs": ids["job"],
            }
            before = {
                table: conn.execute(text(f"select count(*) from {table}")).scalar_one()
                for table in targets
            }
            for table, row_id in targets.items():
                _assert_rejected(conn, f"delete from {table} where id = :id", {"id": row_id})
            after = {
                table: conn.execute(text(f"select count(*) from {table}")).scalar_one()
                for table in targets
            }
            assert after == before
            assert after["gap_analyses"] == 1 and after["gap_analysis_items"] == 1
    finally:
        engine.dispose()


# ---------------------------------------------------------------------------
# N01: representative CHECK enforcement on every P3 table (DB rejects bad values)
# ---------------------------------------------------------------------------


def test_n01_check_constraints_reject_invalid_values(head_url: str) -> None:
    engine = _engine(head_url)
    try:
        with _rolled_back(engine) as conn:
            ids = _insert_chain(conn)
            now = "2026-12-19T00:00:00+00:00"
            h = "a" * 64
            profile_id = _new_id()
            # career_profiles
            for title, owner, status in (
                ("   ", "owner-1", "active"),
                ("t", "   ", "active"),
                ("t", "owner-1", "paused"),
            ):
                _assert_rejected(
                    conn,
                    "insert into career_profiles(id,owner_id,title,status,created_at,updated_at) "
                    "values (:id,:o,:t,:s,:n,:n)",
                    {"id": profile_id, "o": owner, "t": title, "s": status, "n": now},
                )
            # career_profile_revisions (FK to ids["prof"])
            revision_id = _new_id()
            for version, status, fingerprint, schema in (
                (0, "draft", h, PROFILE_SCHEMA_VERSION),
                (2, "active", h, PROFILE_SCHEMA_VERSION),
                (2, "draft", "z" * 64, PROFILE_SCHEMA_VERSION),
                (2, "draft", h, "2.0"),
            ):
                _assert_rejected(
                    conn,
                    "insert into career_profile_revisions(id,profile_id,version,status,"
                    "schema_version,content_fingerprint,created_at,updated_at) "
                    "values (:id,:p,:v,:s,:sv,:h,:n,:n)",
                    {
                        "id": revision_id,
                        "p": ids["prof"],
                        "v": version,
                        "s": status,
                        "sv": schema,
                        "h": fingerprint,
                        "n": now,
                    },
                )
            # education_records (FK to ids["prev"])
            edu_id = _new_id()
            edu_base = {
                "id": edu_id,
                "rev": ids["prev"],
                "inst": "Synthetic University",
                "n": now,
            }
            edu_sql = (
                "insert into education_records(id,revision_id,institution,start_date,"
                "start_date_precision,end_date,end_date_precision,is_current,highlights_json,"
                "sort_order,created_at) values (:id,:rev,:inst,:sd,:sdp,:ed,:edp,false,"
                "'[]'::jsonb,0,:n)"
            )
            # valid baseline accepted
            with conn.begin_nested():
                conn.execute(
                    text(edu_sql),
                    {**edu_base, "sd": "2020-01-01", "sdp": "month", "ed": None, "edp": None},
                )
            for sd, sdp, ed, edp in (
                ("2020-01-02", "month", None, None),
                ("2020-01-01", None, None, None),
                ("0999-01-01", "day", None, None),
                ("2020-01-02", "day", "2020-01-01", "day"),
                (None, "day", None, None),
            ):
                _assert_rejected(
                    conn,
                    edu_sql,
                    {**edu_base, "id": _new_id(), "sd": sd, "sdp": sdp, "ed": ed, "edp": edp},
                )
            # work_experience_records
            work_sql = (
                "insert into work_experience_records(id,revision_id,organization,role_title,"
                "employment_type,start_date,start_date_precision,is_current,highlights_json,"
                "sort_order,created_at) values (:id,:rev,'Org','Role',:et,:sd,:sdp,false,"
                "'[]'::jsonb,0,:n)"
            )
            with conn.begin_nested():
                conn.execute(
                    text(work_sql),
                    {
                        "id": _new_id(),
                        "rev": ids["prev"],
                        "et": "full_time",
                        "sd": "2020-01-01",
                        "sdp": "day",
                        "n": now,
                    },
                )
            for et, sd, sdp in (
                ("permanent", "2020-01-01", "day"),
                ("full_time", "2020-01-02", "month"),
                ("full_time", "10000-01-01", "day"),
            ):
                _assert_rejected(
                    conn,
                    work_sql,
                    {
                        "id": _new_id(),
                        "rev": ids["prev"],
                        "et": et,
                        "sd": sd,
                        "sdp": sdp,
                        "n": now,
                    },
                )
            # career_goals
            goal_sql = (
                "insert into career_goals(id,revision_id,title,target_date,target_date_precision,"
                "sort_order,created_at) values (:id,:rev,'Goal',:td,:tdp,0,:n)"
            )
            with conn.begin_nested():
                conn.execute(
                    text(goal_sql),
                    {
                        "id": _new_id(),
                        "rev": ids["prev"],
                        "td": "2026-01-01",
                        "tdp": "day",
                        "n": now,
                    },
                )
            for td, tdp in (("2026-01-02", "month"), ("0999-01-01", "day"), (None, "day")):
                _assert_rejected(
                    conn,
                    goal_sql,
                    {"id": _new_id(), "rev": ids["prev"], "td": td, "tdp": tdp, "n": now},
                )
            # skill_catalog
            for skill_key, name, category, origin, status in (
                ("Bad Key", "n", "programming", "seed", "active"),
                ("good_key", "   ", "programming", "seed", "active"),
                ("good_key", "n", "unknown", "seed", "active"),
                ("good_key", "n", "programming", "imported", "active"),
                ("good_key", "n", "programming", "seed", "bogus"),
            ):
                _assert_rejected(
                    conn,
                    "insert into skill_catalog(id,skill_key,name,category,aliases_json,"
                    "taxonomy_version,origin,status,created_at,updated_at) values (:id,:k,:nm,"
                    ":c,'[]'::jsonb,'1.0',:o,:s,:n,:n)",
                    {
                        "id": _new_id(),
                        "k": skill_key,
                        "nm": name,
                        "c": category,
                        "o": origin,
                        "s": status,
                        "n": now,
                    },
                )
            # profile_skills / skill_assessments / career_skill_evidence
            skill_id = ids["skill"]
            _assert_rejected(
                conn,
                "insert into profile_skills(id,revision_id,skill_id,self_assessed_theory_level,"
                "created_at) values (:id,:rev,:s,5,:n)",
                {"id": _new_id(), "rev": ids["prev"], "s": skill_id, "n": now},
            )
            ps_id = _new_id()
            with conn.begin_nested():
                conn.execute(
                    text(
                        "insert into profile_skills(id,revision_id,skill_id,created_at) "
                        "values (:id,:rev,:s,:n)"
                    ),
                    {"id": ps_id, "rev": ids["prev"], "s": skill_id, "n": now},
                )
            for origin, rule_version, note in (
                ("rule_based", None, None),
                ("rule_based", "   ", None),
                ("self_declared", "m1-assessments-1.0", None),
                ("manual_review", "m1-assessments-1.0", None),
                ("bogus", None, None),
            ):
                _assert_rejected(
                    conn,
                    "insert into skill_assessments(id,revision_id,profile_skill_id,"
                    "assessment_origin,assessed_theory_level,rule_version,summary,created_at) "
                    "values (:id,:rev,:ps,:o,2,:rv,:note,:n)",
                    {
                        "id": _new_id(),
                        "rev": ids["prev"],
                        "ps": ps_id,
                        "o": origin,
                        "rv": rule_version,
                        "note": note,
                        "n": now,
                    },
                )
            ev_sql = (
                "insert into career_skill_evidence(id,revision_id,profile_skill_id,"
                "evidence_kind,support_role,source_reference,note,created_at) values "
                "(:id,:rev,:ps,:k,:role,:ref,:note,:n)"
            )
            for kind, role, ref, note in (
                ("self_declaration", "primary", None, None),
                ("self_declaration", "primary", "ref", "note"),
                ("external_material", "primary", None, None),
                ("bogus", "primary", "ref", ""),
                ("external_material", "owner", "ref", None),
            ):
                _assert_rejected(
                    conn,
                    ev_sql,
                    {
                        "id": _new_id(),
                        "rev": ids["prev"],
                        "ps": ps_id,
                        "k": kind,
                        "role": role,
                        "ref": ref,
                        "note": note,
                        "n": now,
                    },
                )
            # jd_requirement_skill_mappings / jd_skill_mapping_sets
            map_id = _new_id()
            map_sql = (
                "insert into jd_requirement_skill_mappings(id,mapping_set_id,requirement_id,"
                "skill_id,mapping_status,match_method,confidence,review_status,"
                "taxonomy_version,mapping_rule_version,candidates_json,match_basis_json,"
                "reviewed_at,created_at,updated_at) values (:id,:ms,:r,:s,:st,:mm,:cf,:rs,"
                ":tv,:rv,'[]'::jsonb,'{}'::jsonb,:ra,:n,:n)"
            )
            valid_map = {
                "id": map_id,
                "ms": ids["mset"],
                "r": ids["req"],
                "s": skill_id,
                "st": "mapped",
                "mm": "manual_selection",
                "cf": "high",
                "rs": "approved",
                "tv": SKILL_TAXONOMY_VERSION,
                "rv": M2_RULE_VERSION,
                "ra": now,
                "n": now,
            }
            # baseline manual_selection row (approved + reviewed_at) is accepted
            with conn.begin_nested():
                conn.execute(text(map_sql), valid_map)
            for st, mm, cf, rs, sid in (
                ("mapped", "manual_selection", "high", "not_required", skill_id),
                ("mapped", "none", "high", "not_required", skill_id),
                ("mapped", "exact_key", "low", "not_required", skill_id),
                ("unmapped", "exact_key", "high", "not_required", None),
                ("ambiguous", "exact_key", "low", "not_required", None),
                ("mapped", "exact_key", "high", "not_required", None),
            ):
                _assert_rejected(
                    conn,
                    map_sql,
                    {
                        **valid_map,
                        "id": _new_id(),
                        "r": _fresh_requirement(conn, ids),
                        "st": st,
                        "mm": mm,
                        "cf": cf,
                        "rs": rs,
                        "s": sid,
                    },
                )
            # gap_analyses invalid status / fingerprint / snapshot shape
            for status, fingerprint, snap in (
                ("active", h, "{}"),
                ("draft", "z" * 64, "{}"),
                ("draft", h, "[]"),
                ("draft", h, '{"schema_version":"x"}'),
            ):
                _assert_rejected(
                    conn,
                    "insert into gap_analyses(id,career_profile_revision_id,job_revision_id,"
                    "jd_analysis_id,mapping_set_id,version,status,rule_version,"
                    "gap_consumer_version,requirement_count,input_fingerprint,"
                    "input_snapshot_json,summary_json,created_at,updated_at) values (:id,:pr,"
                    ":jr,:a,:m,2,:st,:rv,:cv,1,:h,cast(:s as jsonb),'[]'::jsonb,:n,:n)",
                    {
                        "id": _new_id(),
                        "pr": ids["prev"],
                        "jr": ids["rev"],
                        "a": ids["ana"],
                        "m": ids["mset"],
                        "st": status,
                        "rv": M3_RULE_VERSION,
                        "cv": GAP_CONSUMER_VERSION,
                        "h": fingerprint,
                        "s": snap,
                        "n": now,
                    },
                )
            # gap_analysis_items invalid kinds/resolution constraints
            req2 = _fresh_requirement(conn, ids)
            for kind, skill, resolution, theory, practice in (
                ("bogus", skill_id, "matched", 3, 3),
                ("requirement_unresolved", skill_id, "unmapped", None, None),
                ("skill_gap", None, "matched", 3, 3),
                ("skill_gap", skill_id, "unmapped", 3, 3),
                ("requirement_unresolved", None, "matched", None, None),
            ):
                _assert_rejected(
                    conn,
                    "insert into gap_analysis_items(id,analysis_id,requirement_id,target_skill_id,"
                    "item_kind,requirement_type,importance,required_theory_level,"
                    "required_practice_level,mapping_resolution_status,level_evaluation_json,"
                    "evidence_summary_json,detail_json,rule_version,created_at) values (:id,"
                    ":g,:r,:s,:k,'required','high',:t,:p,:ms,'{}'::jsonb,'{}'::jsonb,"
                    "'{}'::jsonb,:rv,:n)",
                    {
                        "id": _new_id(),
                        "g": ids["gap"],
                        "r": req2,
                        "s": skill,
                        "k": kind,
                        "t": theory,
                        "p": practice,
                        "ms": resolution,
                        "rv": M3_RULE_VERSION,
                        "n": now,
                    },
                )
            # gap_recommendations kind/reason tuple mismatch
            item_id = _insert_item(conn, ids, kind="skill_gap", theory=3, practice=3, req_id=req2)
            for kind, reason, priority in (
                ("complete_skill_mapping", "skill_gap", "high"),
                ("develop_skill_and_evidence", "skill_gap", "urgent"),
                ("unknown_kind", "skill_gap", "high"),
                ("develop_skill_and_evidence", "unknown_reason", "high"),
            ):
                _assert_rejected(
                    conn,
                    "insert into gap_recommendations(id,analysis_id,item_id,requirement_id,"
                    "target_skill_id,recommendation_kind,reason_code,priority,rule_version,"
                    "created_at) values (:id,:g,:i,:r,:s,:k,:rc,:pr,:rv,:n)",
                    {
                        "id": _new_id(),
                        "g": ids["gap"],
                        "i": item_id,
                        "r": req2,
                        "s": skill_id,
                        "k": kind,
                        "rc": reason,
                        "pr": priority,
                        "rv": M3_RULE_VERSION,
                        "n": now,
                    },
                )
    finally:
        engine.dispose()
