"""MVP Interview Practice migration 0012 roundtrip and constraint checks."""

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

BASE_TABLES = P1_TABLES | P2_TABLES | P3_TABLES | {"career_packs", "resumes"}


@pytest.fixture(scope="module")
def db_url() -> str:
    return ensure_test_database()


@pytest.fixture()
def engine(db_url: str) -> Iterator[Engine]:
    eng = create_engine(db_url, connect_args={"connect_timeout": 3})
    yield eng
    eng.dispose()


def test_practice_0012_upgrade_downgrade_roundtrip(db_url: str, engine: Engine) -> None:
    _reset_public_schema(db_url)
    upgrade_to_guarded(db_url, "0011")
    assert _version_num(db_url) == "0011"
    assert _table_names(db_url) == (BASE_TABLES | {"alembic_version"})

    upgrade_to_guarded(db_url, "0012")
    assert _version_num(db_url) == "0012"
    assert _table_names(db_url) == (BASE_TABLES | {"interview_practices", "alembic_version"})
    insp = inspect(engine)
    fks = insp.get_foreign_keys("interview_practices")
    assert {tuple(fk["constrained_columns"]) for fk in fks} == {("career_pack_id",)}
    for fk in fks:
        assert (fk.get("options") or {}).get("ondelete") == "RESTRICT"
    cols = {c["name"]: c for c in insp.get_columns("interview_practices")}
    assert cols["id"]["nullable"] is False
    assert cols["owner_id"]["nullable"] is False
    assert cols["requirement_name"]["nullable"] is True
    assert all(c["default"] is None for c in cols.values()), "server_default forbidden"
    uniques = {u["name"]: u for u in insp.get_unique_constraints("interview_practices")}
    assert set(uniques["uq_interview_practices_pack_question"]["column_names"]) == {
        "career_pack_id",
        "question_key",
    }
    indexes = {i["name"] for i in insp.get_indexes("interview_practices")}
    assert {"ix_interview_practices_owner_pack", "ix_interview_practices_pack"} <= indexes
    with engine.connect() as conn:
        checks = {
            row[0]
            for row in conn.execute(
                text(
                    "select conname from pg_constraint "
                    "where conrelid = 'interview_practices'::regclass and contype = 'c'"
                )
            )
        }
        assert checks == {
            "ck_interview_practices_question_key",
            "ck_interview_practices_owner_nonempty",
            "ck_interview_practices_status",
            "ck_interview_practices_answer_object",
        }

    run_guarded_alembic(db_url, EXPECTED_TEST_DB, lambda cfg: command.downgrade(cfg, "0011"))
    assert _version_num(db_url) == "0011"
    assert _table_names(db_url) == (BASE_TABLES | {"alembic_version"})

    upgrade_to_guarded(db_url, "0012")
    assert _version_num(db_url) == "0012"
    assert "interview_practices" in _table_names(db_url)


def test_practice_0012_check_constraint_definitions(db_url: str, engine: Engine) -> None:
    upgrade_to_guarded(db_url, "0012")
    with engine.connect() as conn:
        defs = dict(
            conn.execute(
                text(
                    "select conname, pg_get_constraintdef(oid) from pg_constraint "
                    "where conrelid = 'interview_practices'::regclass and contype = 'c'"
                )
            ).all()
        )
    assert "'practiced'::character varying" in defs["ck_interview_practices_status"]
    assert "needs_improvement" in defs["ck_interview_practices_status"]
    assert "ip-[0-9]{3}" in defs["ck_interview_practices_question_key"]
    for field in ("situation", "task", "action", "result", "free_text", "notes"):
        assert f"answer_json ? '{field}'" in defs["ck_interview_practices_answer_object"]