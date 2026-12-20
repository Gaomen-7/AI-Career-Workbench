"""P2-T4 migration 0005 tests (workbench_test ONLY, Schema R2.2 §3)."""

import os
import subprocess
import sys
from collections.abc import Iterator
from typing import Any

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import Engine, create_engine, inspect, text
from sqlalchemy.exc import IntegrityError

from app.domain.base import Base
from app.domain.jd import entities as jd_entities  # noqa: F401
from app.domain.p2 import entities as p2_entities  # noqa: F401
from app.domain.project import entities as project_entities  # noqa: F401
from tests.conftest import API_ROOT
from tests.test_migration_0002 import (
    EXPECTED_TEST_DB,
    HEAD_VERSION,
    P1_TABLES,
    _reset_public_schema,
    _table_names,
    _version_num,
    ensure_test_database,
    run_guarded_alembic,
    upgrade_head_guarded,
    upgrade_to_guarded,
)

P2_T1_TABLES = {"projects", "git_repositories", "project_repositories"}
T3_TABLES = {"git_snapshots", "git_snapshot_files"}
T4_TABLES = {"engineering_evidence"}


@pytest.fixture(scope="module")
def test_db_url() -> str:
    return ensure_test_database()


@pytest.fixture()
def engine(test_db_url: str) -> Iterator[Engine]:
    upgrade_to_guarded(test_db_url, "0006")
    eng = create_engine(test_db_url, connect_args={"connect_timeout": 3})
    yield eng
    eng.dispose()


@pytest.mark.integration
class TestMigration0005:
    def test_incremental_upgrade_0004_then_0005(self, test_db_url: str) -> None:
        _reset_public_schema(test_db_url)
        run_guarded_alembic(test_db_url, EXPECTED_TEST_DB, lambda cfg: command.upgrade(cfg, "0004"))
        assert _version_num(test_db_url) == "0004"
        assert P1_TABLES | P2_T1_TABLES | T3_TABLES <= _table_names(test_db_url)
        assert not (T4_TABLES & _table_names(test_db_url))
        upgrade_to_guarded(test_db_url, "0006")
        assert _version_num(test_db_url) == HEAD_VERSION
        assert T4_TABLES <= _table_names(test_db_url)

    def test_upgrade_head_repeatable(self, test_db_url: str) -> None:
        upgrade_to_guarded(test_db_url, "0006")
        upgrade_to_guarded(test_db_url, "0006")
        assert _version_num(test_db_url) == HEAD_VERSION

    def test_downgrade_to_0004_and_upgrade_back(self, test_db_url: str) -> None:
        upgrade_to_guarded(test_db_url, "0006")
        run_guarded_alembic(
            test_db_url, EXPECTED_TEST_DB, lambda cfg: command.downgrade(cfg, "0004")
        )
        assert _version_num(test_db_url) == "0004"
        assert not (T4_TABLES & _table_names(test_db_url))
        assert P1_TABLES | P2_T1_TABLES | T3_TABLES <= _table_names(test_db_url)
        upgrade_to_guarded(test_db_url, "0006")
        assert _version_num(test_db_url) == HEAD_VERSION
        assert T4_TABLES <= _table_names(test_db_url)


EXPECTED_T4_COLUMNS: dict[str, tuple[str, int | None, bool]] = {
    "id": ("uuid", None, False),
    "project_id": ("uuid", None, False),
    "repository_id": ("uuid", None, True),
    "snapshot_id": ("uuid", None, True),
    "commit_sha": ("str", 64, True),
    "source_type": ("str", 20, False),
    "evidence_type": ("str", 20, False),
    "title": ("str", 300, False),
    "description": ("text", None, True),
    "source_reference": ("text", None, False),
    "locator_json": ("jsonb", None, False),
    "content_hash": ("str", 64, True),
    "verification_status": ("str", 20, False),
    "verification_json": ("jsonb", None, True),
    "created_by": ("str", 100, True),
    "created_at": ("ts", None, False),
    "updated_at": ("ts", None, False),
}


def _type_matches(col_type: object, token: str, length: int | None) -> bool:
    from sqlalchemy import DateTime, String, Text, Uuid
    from sqlalchemy.dialects.postgresql import JSONB

    if token == "uuid":
        return isinstance(col_type, Uuid)
    if token == "str":
        return (
            isinstance(col_type, String)
            and not isinstance(col_type, Text)
            and col_type.length == length
        )
    if token == "text":
        return isinstance(col_type, Text)
    if token == "ts":
        return isinstance(col_type, DateTime) and col_type.timezone is True
    if token == "jsonb":
        return isinstance(col_type, JSONB)
    return False


@pytest.mark.integration
class TestSchema0005Introspection:
    def test_columns_types_and_nullability(self, engine: Engine) -> None:
        insp = inspect(engine)
        actual = {c["name"]: c for c in insp.get_columns("engineering_evidence")}
        assert set(actual) == set(EXPECTED_T4_COLUMNS)
        for name, (token, length, nullable) in EXPECTED_T4_COLUMNS.items():
            col = actual[name]
            assert _type_matches(col["type"], token, length), f"engineering_evidence.{name} type"
            assert col["nullable"] is nullable, f"engineering_evidence.{name} nullable"

    def test_no_server_defaults(self, engine: Engine) -> None:
        for col in inspect(engine).get_columns("engineering_evidence"):
            assert col["default"] is None, f"engineering_evidence.{col['name']} server default"

    def test_check_constraints(self, engine: Engine) -> None:
        expected = {
            "ck_engineering_evidence_source_type",
            "ck_engineering_evidence_evidence_type",
            "ck_engineering_evidence_commit_sha",
            "ck_engineering_evidence_locator_object",
            "ck_engineering_evidence_content_hash",
            "ck_engineering_evidence_verification_status",
            "ck_engineering_evidence_verification_json_object",
            "ck_engineering_evidence_system_verified_policy",
            "ck_engineering_evidence_source_checked_policy",
            "ck_engineering_evidence_user_source_status_policy",
        }
        with engine.connect() as conn:
            rows = conn.execute(
                text(
                    "SELECT conname FROM pg_constraint "
                    "WHERE conrelid = 'public.engineering_evidence'::regclass AND contype = 'c'"
                )
            ).scalars()
            assert set(rows) == expected

    def test_foreign_keys_restrict(self, engine: Engine) -> None:
        fks = inspect(engine).get_foreign_keys("engineering_evidence")
        actual = {(fk["constrained_columns"][0], fk["referred_table"]) for fk in fks}
        assert actual == {
            ("project_id", "projects"),
            ("repository_id", "git_repositories"),
            ("snapshot_id", "git_snapshots"),
        }
        for fk in fks:
            assert fk["options"].get("ondelete") == "RESTRICT"

    def test_indexes(self, engine: Engine) -> None:
        insp = inspect(engine)
        names = {ix["name"] for ix in insp.get_indexes("engineering_evidence")}
        assert {
            "ix_engineering_evidence_project_created",
            "ix_engineering_evidence_snapshot",
            "ix_engineering_evidence_repository",
        } <= names
        with engine.connect() as conn:
            indexdef = conn.execute(
                text(
                    "SELECT indexdef FROM pg_indexes "
                    "WHERE indexname = 'ix_engineering_evidence_project_created'"
                )
            ).scalar_one()
            assert "project_id" in indexdef and "created_at DESC" in indexdef

    def test_orm_metadata_matches_database(self, engine: Engine) -> None:
        with engine.connect() as conn:
            ctx = MigrationContext.configure(conn, opts={"compare_type": True})
            diffs = compare_metadata(ctx, Base.metadata)
        t4_diffs = [d for d in diffs if _diff_touches_t4(d)]
        assert t4_diffs == [], f"ORM/DB drift on T4 table: {t4_diffs}"


_INSERT_SQL = """
INSERT INTO engineering_evidence (
  id, project_id, repository_id, snapshot_id, commit_sha, source_type, evidence_type,
  title, description, source_reference, locator_json, content_hash, verification_status,
  verification_json, created_by, created_at, updated_at
) VALUES (
  gen_random_uuid(), :project_id, NULL, NULL, NULL, :source_type, :evidence_type,
  'title', NULL, 'ref', CAST(:locator AS jsonb), :content_hash, :verification_status,
  CAST(:verification_json AS jsonb), 'local_user', now(), now()
)
"""


def _diff_touches_t4(diff: object) -> bool:
    if isinstance(diff, tuple) and len(diff) == 2 and diff[0] in ("add_table", "remove_table"):
        return getattr(diff[1], "name", None) in T4_TABLES
    if isinstance(diff, tuple) and len(diff) == 2 and diff[0] in ("add_index", "drop_index"):
        return getattr(getattr(diff[1], "table", None), "name", None) in T4_TABLES
    return any(name in str(diff) for name in T4_TABLES)


def _seed_project(conn: Any) -> str:
    project_id = conn.execute(
        text(
            "INSERT INTO projects (id, name, goal, description, tech_stack, status, "
            "created_at, updated_at) VALUES (gen_random_uuid(), 'p', NULL, NULL, "
            "'[]'::jsonb, 'active', now(), now()) RETURNING id"
        )
    ).scalar_one()
    return str(project_id)


def _insert_evidence(conn: Any, project_id: str, **overrides: Any) -> None:
    params: dict[str, Any] = {
        "project_id": project_id,
        "source_type": "user_declared",
        "evidence_type": "design",
        "locator": "{}",
        "content_hash": None,
        "verification_status": "unverified",
        "verification_json": None,
    }
    params.update(overrides)
    conn.execute(text(_INSERT_SQL), params)


@pytest.mark.integration
class TestT4Constraints:
    @pytest.mark.parametrize(
        "overrides",
        [
            {
                "source_type": "user_declared",
                "verification_status": "system_verified",
                "verification_json": '{"a":"b"}',
            },
            {
                "source_type": "agent_reported",
                "verification_status": "system_verified",
                "verification_json": '{"a":"b"}',
            },
            {
                "source_type": "agent_reported",
                "verification_status": "source_checked",
                "verification_json": (
                    '{"check_action":"x","checked_at":"t","tool":"t","result":"r"}'
                ),
            },
            {
                "source_type": "user_declared",
                "verification_status": "source_checked",
                "verification_json": (
                    '{"check_action":"x","checked_at":"t","tool":"t","result":"r"}'
                ),
            },
            {
                "source_type": "git_metadata",
                "verification_status": "source_checked",
                "verification_json": None,
            },
            {
                "source_type": "system_verified",
                "verification_status": "system_verified",
                "verification_json": None,
            },
            {"source_type": "other", "verification_status": "unverified"},
            {
                "evidence_type": "bad",
                "source_type": "user_declared",
                "verification_status": "unverified",
            },
            {"content_hash": "XYZ"},
            {"locator": "[]"},
            {"verification_json": "[]"},
        ],
    )
    def test_invalid_rows_rejected(self, engine: Engine, overrides: dict[str, Any]) -> None:
        with pytest.raises(IntegrityError):
            with engine.begin() as conn:
                project_id = _seed_project(conn)
                _insert_evidence(conn, project_id, **overrides)

    @pytest.mark.parametrize(
        "overrides",
        [
            {"source_type": "user_declared", "verification_status": "unverified"},
            {"source_type": "agent_reported", "verification_status": "unverified"},
            {"source_type": "user_uploaded", "verification_status": "unverified"},
            {
                "source_type": "git_metadata",
                "verification_status": "source_checked",
                "verification_json": (
                    '{"check_action":"x","checked_at":"t","tool":"t","result":"r"}'
                ),
            },
            {
                "source_type": "system_verified",
                "verification_status": "system_verified",
                "verification_json": '{"action":"a","verified_at":"t","tool":"t",'
                '"tool_version":"1","input":"i","result":"r"}',
            },
        ],
    )
    def test_valid_rows_accepted(self, engine: Engine, overrides: dict[str, Any]) -> None:
        with engine.begin() as conn:
            project_id = _seed_project(conn)
            _insert_evidence(conn, project_id, **overrides)


@pytest.mark.integration
def test_final_state_at_head(test_db_url: str) -> None:
    upgrade_to_guarded(test_db_url, "0006")
    assert _version_num(test_db_url) == HEAD_VERSION
    assert P1_TABLES | P2_T1_TABLES | T3_TABLES | T4_TABLES <= _table_names(test_db_url)


@pytest.mark.integration
def test_standalone_alembic_check(test_db_url: str) -> None:
    # P3.1: standalone check compares full ORM metadata at the real head.
    upgrade_head_guarded(test_db_url)
    env = {**os.environ, "DATABASE_URL": test_db_url}
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "check"],
        cwd=str(API_ROOT),
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    assert result.returncode == 0, f"{result.stdout}\n{result.stderr}"
