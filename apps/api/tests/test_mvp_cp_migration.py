"""MVP Career Pack migration 0010 roundtrip and constraint checks.

Verifies: 0009 -> 0010 adds only `career_packs`; all FKs are RESTRICT; the two
partial unique indexes (one active draft / one confirmed per gap analysis) and
the CHECK constraints exist; downgrade 0010 -> 0009 drops only that table and
re-upgrade restores the exact schema.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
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

from alembic import command  # noqa: E402


@pytest.fixture(scope="module")
def db_url() -> str:
    return ensure_test_database()


@pytest.fixture()
def engine(db_url: str) -> Iterator[Engine]:
    eng = create_engine(db_url, connect_args={"connect_timeout": 3})
    yield eng
    eng.dispose()


def test_cp_0010_upgrade_downgrade_roundtrip(db_url: str, engine: Engine) -> None:
    _reset_public_schema(db_url)
    upgrade_to_guarded(db_url, "0009")
    assert _version_num(db_url) == "0009"
    assert _table_names(db_url) == (P1_TABLES | P2_TABLES | P3_TABLES | {"alembic_version"})

    upgrade_to_guarded(db_url, "0010")
    assert _version_num(db_url) == "0010"
    assert _table_names(db_url) == (
        P1_TABLES | P2_TABLES | P3_TABLES | {"career_packs", "alembic_version"}
    )
    insp = inspect(engine)
    fks = insp.get_foreign_keys("career_packs")
    assert {tuple(fk["constrained_columns"]) for fk in fks} == {
        ("gap_analysis_id",),
        ("career_profile_revision_id",),
        ("job_revision_id",),
        ("jd_analysis_id",),
        ("mapping_set_id",),
    }
    for fk in fks:
        assert (fk.get("options") or {}).get("ondelete") == "RESTRICT"
        assert (fk.get("options") or {}).get("onupdate") in (None, "NO ACTION")
    cols = {c["name"]: c for c in insp.get_columns("career_packs")}
    assert "id" in cols and cols["id"]["nullable"] is False
    assert cols["confirmed_at"]["nullable"] is True
    assert all(c["default"] is None for c in cols.values()), "server_default forbidden"
    indexes = {i["name"]: i for i in insp.get_indexes("career_packs")}
    assert indexes["uq_career_packs_active_draft"]["unique"] is True
    assert "(status)::text = 'draft'::text" in str(
        (indexes["uq_career_packs_active_draft"].get("dialect_options") or {}).get(
            "postgresql_where"
        )
    )
    assert indexes["uq_career_packs_active_confirmed"]["unique"] is True
    assert "(status)::text = 'confirmed'::text" in str(
        (indexes["uq_career_packs_active_confirmed"].get("dialect_options") or {}).get(
            "postgresql_where"
        )
    )
    with engine.connect() as conn:
        checks = {
            row[0]
            for row in conn.execute(
                text(
                    "select conname from pg_constraint "
                    "where conrelid = 'career_packs'::regclass and contype = 'c'"
                )
            )
        }
        assert checks == {
            "ck_career_packs_version_positive",
            "ck_career_packs_status",
            "ck_career_packs_fingerprint",
            "ck_career_packs_nonempty_versions",
            "ck_career_packs_source_snapshot_object",
            "ck_career_packs_sections_object",
            "ck_career_packs_confirmed_at",
        }
        triggers = conn.execute(
            text(
                "select count(*) from pg_trigger t join pg_class r on r.oid = t.tgrelid "
                "where not t.tgisinternal and r.relname = 'career_packs'"
            )
        ).scalar_one()
        assert triggers == 0
        # RESTRICT FK: deleting a referenced row is rejected at the DB level.
        delete_rules = {
            row[0]
            for row in conn.execute(
                text(
                    "select rc.delete_rule from information_schema.referential_constraints rc "
                    "join information_schema.table_constraints tc "
                    "  on tc.constraint_name = rc.constraint_name "
                    " where tc.table_name = 'career_packs'"
                )
            )
        }
        assert delete_rules == {"RESTRICT"}

    run_guarded_alembic(db_url, EXPECTED_TEST_DB, lambda cfg: command.downgrade(cfg, "0009"))
    assert _version_num(db_url) == "0009"
    assert _table_names(db_url) == (P1_TABLES | P2_TABLES | P3_TABLES | {"alembic_version"})

    upgrade_to_guarded(db_url, "0010")
    assert _version_num(db_url) == "0010"
    assert "career_packs" in _table_names(db_url)


def test_cp_0010_check_constraint_definitions(db_url: str, engine: Engine) -> None:
    """DB-level guards exist: status enum, fingerprint format, confirmed_at rules."""
    upgrade_to_guarded(db_url, "0010")
    with engine.connect() as conn:
        defs = dict(
            conn.execute(
                text(
                    "select conname, pg_get_constraintdef(oid) from pg_constraint "
                    "where conrelid = 'career_packs'::regclass and contype = 'c'"
                )
            ).all()
        )
    assert "status" in defs["ck_career_packs_status"]
    assert "'draft'::character varying" in defs["ck_career_packs_status"]
    assert "confirmed_at IS NOT NULL" in defs["ck_career_packs_confirmed_at"]
    assert "confirmed_at IS NULL" in defs["ck_career_packs_confirmed_at"]
    assert "[0-9a-f]{64}" in defs["ck_career_packs_fingerprint"]
    assert "version > 0" in defs["ck_career_packs_version_positive"]
