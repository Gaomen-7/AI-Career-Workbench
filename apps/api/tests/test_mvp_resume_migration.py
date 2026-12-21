"""MVP Resume migration 0011 roundtrip and constraint checks."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from alembic import command
from sqlalchemy import Engine, create_engine, inspect, text

from tests.test_migration_0002 import (
    EXPECTED_TEST_DB,
    _reset_public_schema,
    _table_names,
    _version_num,
    ensure_test_database,
    run_guarded_alembic,
    upgrade_to_guarded,
)
from tests.test_p3_migrations import P1_TABLES, P2_TABLES, P3_TABLES

pytestmark = pytest.mark.integration

BASE_TABLES = P1_TABLES | P2_TABLES | P3_TABLES


@pytest.fixture(scope="module")
def db_url() -> str:
    return ensure_test_database()


@pytest.fixture()
def engine(db_url: str) -> Iterator[Engine]:
    eng = create_engine(db_url, connect_args={"connect_timeout": 3})
    yield eng
    eng.dispose()


def test_resume_0011_upgrade_downgrade_roundtrip(db_url: str, engine: Engine) -> None:
    _reset_public_schema(db_url)
    upgrade_to_guarded(db_url, "0010")
    assert _version_num(db_url) == "0010"
    assert _table_names(db_url) == (BASE_TABLES | {"career_packs", "alembic_version"})

    upgrade_to_guarded(db_url, "0011")
    assert _version_num(db_url) == "0011"
    assert _table_names(db_url) == (
        BASE_TABLES | {"career_packs", "resumes", "alembic_version"}
    )
    insp = inspect(engine)
    fks = insp.get_foreign_keys("resumes")
    assert {tuple(fk["constrained_columns"]) for fk in fks} == {
        ("career_pack_id",),
        ("gap_analysis_id",),
        ("career_profile_revision_id",),
        ("job_revision_id",),
        ("jd_analysis_id",),
        ("mapping_set_id",),
    }
    for fk in fks:
        assert (fk.get("options") or {}).get("ondelete") == "RESTRICT"
        assert (fk.get("options") or {}).get("onupdate") in (None, "NO ACTION")
    cols = {c["name"]: c for c in insp.get_columns("resumes")}
    assert cols["id"]["nullable"] is False
    assert cols["confirmed_at"]["nullable"] is True
    assert "content_json" in cols and "source_snapshot_json" in cols
    assert all(c["default"] is None for c in cols.values()), "server_default forbidden"
    indexes = {i["name"]: i for i in insp.get_indexes("resumes")}
    assert indexes["uq_resumes_active_draft"]["unique"] is True
    assert "(status)::text = 'draft'::text" in str(
        (indexes["uq_resumes_active_draft"].get("dialect_options") or {}).get(
            "postgresql_where"
        )
    )
    assert indexes["uq_resumes_active_confirmed"]["unique"] is True
    assert "(status)::text = 'confirmed'::text" in str(
        (indexes["uq_resumes_active_confirmed"].get("dialect_options") or {}).get(
            "postgresql_where"
        )
    )
    with engine.connect() as conn:
        checks = {
            row[0]
            for row in conn.execute(
                text(
                    "select conname from pg_constraint "
                    "where conrelid = 'resumes'::regclass and contype = 'c'"
                )
            )
        }
        assert checks == {
            "ck_resumes_version_positive",
            "ck_resumes_status",
            "ck_resumes_fingerprint",
            "ck_resumes_nonempty_versions",
            "ck_resumes_source_snapshot_object",
            "ck_resumes_content_object",
            "ck_resumes_confirmed_at",
        }
        triggers = conn.execute(
            text(
                "select count(*) from pg_trigger t join pg_class r on r.oid = t.tgrelid "
                "where not t.tgisinternal and r.relname = 'resumes'"
            )
        ).scalar_one()
        assert triggers == 0
        delete_rules = {
            row[0]
            for row in conn.execute(
                text(
                    "select rc.delete_rule from information_schema.referential_constraints rc "
                    "join information_schema.table_constraints tc "
                    "  on tc.constraint_name = rc.constraint_name "
                    " where tc.table_name = 'resumes'"
                )
            )
        }
        assert delete_rules == {"RESTRICT"}

    run_guarded_alembic(db_url, EXPECTED_TEST_DB, lambda cfg: command.downgrade(cfg, "0010"))
    assert _version_num(db_url) == "0010"
    assert _table_names(db_url) == (BASE_TABLES | {"career_packs", "alembic_version"})

    upgrade_to_guarded(db_url, "0011")
    assert _version_num(db_url) == "0011"
    assert "resumes" in _table_names(db_url)


def test_resume_0011_check_constraint_definitions(db_url: str, engine: Engine) -> None:
    upgrade_to_guarded(db_url, "0011")
    with engine.connect() as conn:
        defs = dict(
            conn.execute(
                text(
                    "select conname, pg_get_constraintdef(oid) from pg_constraint "
                    "where conrelid = 'resumes'::regclass and contype = 'c'"
                )
            ).all()
        )
    assert "'draft'::character varying" in defs["ck_resumes_status"]
    assert "confirmed_at IS NOT NULL" in defs["ck_resumes_confirmed_at"]
    assert "confirmed_at IS NULL" in defs["ck_resumes_confirmed_at"]
    assert "[0-9a-f]{64}" in defs["ck_resumes_fingerprint"]
    assert "version > 0" in defs["ck_resumes_version_positive"]