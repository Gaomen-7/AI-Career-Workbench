"""P2-T3 migration 0004 tests (workbench_test ONLY, Schema R2.2 §2).

Covers incremental upgrade 0003->0004, repeatability, downgrade/upgrade,
structure introspection (columns/CHECK/UNIQUE/FK RESTRICT/index), DB-level
constraint behavior, ORM<->DB compare_metadata for the T3 tables, and the
standalone alembic check with all P2 entities registered.
"""

import os
import subprocess
import sys
from collections.abc import Iterator
from typing import Any
from uuid import uuid4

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
class TestMigration0004:
    def test_incremental_upgrade_0003_then_0004(self, test_db_url: str) -> None:
        _reset_public_schema(test_db_url)
        run_guarded_alembic(test_db_url, EXPECTED_TEST_DB, lambda cfg: command.upgrade(cfg, "0003"))
        assert _version_num(test_db_url) == "0003"
        assert P1_TABLES | P2_T1_TABLES <= _table_names(test_db_url)
        assert not (T3_TABLES & _table_names(test_db_url))
        upgrade_to_guarded(test_db_url, "0006")
        assert _version_num(test_db_url) == HEAD_VERSION
        assert T3_TABLES <= _table_names(test_db_url)

    def test_upgrade_head_repeatable(self, test_db_url: str) -> None:
        upgrade_to_guarded(test_db_url, "0006")
        upgrade_to_guarded(test_db_url, "0006")
        assert _version_num(test_db_url) == HEAD_VERSION

    def test_downgrade_to_0003_and_upgrade_back(self, test_db_url: str) -> None:
        upgrade_to_guarded(test_db_url, "0006")
        run_guarded_alembic(
            test_db_url, EXPECTED_TEST_DB, lambda cfg: command.downgrade(cfg, "0003")
        )
        assert _version_num(test_db_url) == "0003"
        assert not (T3_TABLES & _table_names(test_db_url))
        assert P1_TABLES | P2_T1_TABLES <= _table_names(test_db_url)
        upgrade_to_guarded(test_db_url, "0006")
        assert _version_num(test_db_url) == HEAD_VERSION
        assert T3_TABLES <= _table_names(test_db_url)


EXPECTED_T3_COLUMNS: dict[str, dict[str, tuple[str, int | None, bool]]] = {
    "git_snapshots": {
        "id": ("uuid", None, False),
        "repository_id": ("uuid", None, False),
        "commit_sha": ("str", 64, False),
        "tree_sha": ("str", 64, False),
        "parent_commit_shas": ("jsonb", None, False),
        "author_name": ("str", 500, False),
        "author_email": ("str", 320, False),
        "committer_name": ("str", 500, False),
        "committer_email": ("str", 320, False),
        "author_timestamp": ("bigint", None, False),
        "committer_timestamp": ("bigint", None, False),
        "author_tz": ("str", 6, False),
        "committer_tz": ("str", 6, False),
        "commit_message": ("text", None, False),
        "commit_message_raw_b64": ("text", None, False),
        "commit_encoding": ("str", 50, True),
        "imported_at": ("ts", None, False),
        "snapshot_status": ("str", 20, False),
        "integrity_status": ("str", 20, False),
        "last_verified_at": ("ts", None, True),
        "file_count": ("int", None, False),
        "metadata_bytes": ("bigint", None, False),
        "importer_version": ("str", 50, False),
        "created_at": ("ts", None, False),
        "updated_at": ("ts", None, False),
    },
    "git_snapshot_files": {
        "id": ("uuid", None, False),
        "snapshot_id": ("uuid", None, False),
        "path_raw_b64": ("text", None, False),
        "path_display": ("text", None, False),
        "mode": ("str", 6, False),
        "object_type": ("str", 10, False),
        "object_sha": ("str", 64, False),
        "size_bytes": ("bigint", None, True),
        "is_symlink": ("bool", None, False),
        "is_submodule": ("bool", None, False),
        "content_inspection_status": ("str", 30, False),
        "created_at": ("ts", None, False),
        "updated_at": ("ts", None, False),
    },
}


def _type_matches(col_type: object, token: str, length: int | None) -> bool:
    from sqlalchemy import BigInteger, Boolean, DateTime, Integer, String, Text, Uuid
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
    if token == "int":
        return isinstance(col_type, Integer) and not isinstance(col_type, BigInteger)
    if token == "bigint":
        return isinstance(col_type, BigInteger)
    if token == "bool":
        return isinstance(col_type, Boolean)
    if token == "ts":
        return isinstance(col_type, DateTime) and col_type.timezone is True
    if token == "jsonb":
        return isinstance(col_type, JSONB)
    return False


def _diff_touches_t3(diff: object) -> bool:
    text_repr = str(diff)
    return any(table in text_repr for table in T3_TABLES)


@pytest.mark.integration
class TestSchema0004Introspection:
    def test_columns_types_and_nullability(self, engine: Engine) -> None:
        insp = inspect(engine)
        for table, expected in EXPECTED_T3_COLUMNS.items():
            actual = {c["name"]: c for c in insp.get_columns(table)}
            assert set(actual) == set(expected), table
            for name, (token, length, nullable) in expected.items():
                col = actual[name]
                assert _type_matches(col["type"], token, length), f"{table}.{name} type"
                assert col["nullable"] is nullable, f"{table}.{name} nullable"

    def test_no_server_defaults(self, engine: Engine) -> None:
        insp = inspect(engine)
        for table in EXPECTED_T3_COLUMNS:
            for col in insp.get_columns(table):
                assert col["default"] is None, f"{table}.{col['name']} server default"

    def test_check_constraints(self, engine: Engine) -> None:
        expected = {
            "git_snapshots": {
                "ck_git_snapshots_snapshot_status",
                "ck_git_snapshots_integrity_status",
                "ck_git_snapshots_commit_sha",
                "ck_git_snapshots_tree_sha",
                "ck_git_snapshots_parent_commit_shas_array",
                "ck_git_snapshots_status_combination",
                "ck_git_snapshots_file_count",
                "ck_git_snapshots_metadata_bytes",
            },
            "git_snapshot_files": {
                "ck_git_snapshot_files_mode",
                "ck_git_snapshot_files_object_type",
                "ck_git_snapshot_files_object_sha",
                "ck_git_snapshot_files_size_bytes",
                "ck_git_snapshot_files_content_inspection_status",
                "ck_git_snapshot_files_mode_object_type",
                "ck_git_snapshot_files_mode_flags",
            },
        }
        with engine.connect() as conn:
            for table, names in expected.items():
                rows = conn.execute(
                    text(
                        "SELECT conname FROM pg_constraint "
                        "WHERE conrelid = CAST(:t AS regclass) AND contype = 'c'"
                    ),
                    {"t": f"public.{table}"},
                ).scalars()
                assert set(rows) == names, table

    def test_unique_constraints(self, engine: Engine) -> None:
        insp = inspect(engine)
        snapshot_uniques = {c["name"] for c in insp.get_unique_constraints("git_snapshots")}
        assert "uq_git_snapshots_repository_commit" in snapshot_uniques
        file_uniques = {c["name"] for c in insp.get_unique_constraints("git_snapshot_files")}
        assert "uq_git_snapshot_files_snapshot_path" in file_uniques

    def test_foreign_keys_restrict(self, engine: Engine) -> None:
        insp = inspect(engine)
        for table, referred in (
            ("git_snapshots", "git_repositories"),
            ("git_snapshot_files", "git_snapshots"),
        ):
            fks = insp.get_foreign_keys(table)
            assert len(fks) == 1
            assert fks[0]["referred_table"] == referred
            assert fks[0]["options"].get("ondelete") == "RESTRICT"
        with engine.connect() as conn:
            rows = conn.execute(
                text(
                    "SELECT confdeltype FROM pg_constraint "
                    "WHERE conrelid IN ('public.git_snapshots'::regclass, "
                    "'public.git_snapshot_files'::regclass) AND contype = 'f'"
                )
            ).scalars()
            assert set(rows) == {"r"}

    def test_indexes(self, engine: Engine) -> None:
        insp = inspect(engine)
        snapshot_indexes = {ix["name"] for ix in insp.get_indexes("git_snapshots")}
        assert "ix_git_snapshots_repository_created" in snapshot_indexes
        with engine.connect() as conn:
            indexdef = conn.execute(
                text(
                    "SELECT indexdef FROM pg_indexes "
                    "WHERE indexname = 'ix_git_snapshots_repository_created'"
                )
            ).scalar_one()
            assert "repository_id" in indexdef
            assert "created_at DESC" in indexdef
        # Unique constraint prefix covers snapshot_id file lookups; no
        # additional user-created index exists on git_snapshot_files.
        file_indexes = [
            ix["name"]
            for ix in insp.get_indexes("git_snapshot_files")
            if ix.get("duplicates_constraint") is None
        ]
        assert file_indexes == []

    def test_orm_metadata_matches_database(self, engine: Engine) -> None:
        with engine.connect() as conn:
            ctx = MigrationContext.configure(conn, opts={"compare_type": True})
            diffs = compare_metadata(ctx, Base.metadata)
        t3_diffs = [d for d in diffs if _diff_touches_t3(d)]
        assert t3_diffs == [], f"ORM/DB drift on T3 tables: {t3_diffs}"


_SHA = "a" * 40


def _seed_repo_and_snapshot(conn: Any) -> dict[str, Any]:
    repo_id = str(uuid4())
    snap_id = str(uuid4())
    conn.execute(
        text(
            "INSERT INTO git_repositories (id, name, path_normalized, availability_status, "
            "created_at, updated_at) VALUES (:id, 'r', :path, 'available', now(), now())"
        ),
        {"id": repo_id, "path": f"/tmp/{repo_id}"},
    )
    conn.execute(
        text(
            "INSERT INTO git_snapshots (id, repository_id, commit_sha, tree_sha, "
            "parent_commit_shas, author_name, author_email, committer_name, committer_email, "
            "author_timestamp, committer_timestamp, author_tz, committer_tz, commit_message, "
            "commit_message_raw_b64, commit_encoding, imported_at, snapshot_status, "
            "integrity_status, last_verified_at, file_count, metadata_bytes, importer_version, "
            "created_at, updated_at) VALUES (:id, :repo, :sha, :sha, '[]'::jsonb, 'a', 'a@e', "
            "'c', 'c@e', 0, 0, '+0000', '+0000', 'm', 'bQ==', NULL, now(), 'available', "
            "'verified', now(), 0, 0, 'p2-t3-1.0', now(), now())"
        ),
        {"id": snap_id, "repo": repo_id, "sha": _SHA},
    )
    return {"repo_id": repo_id, "snap_id": snap_id}


@pytest.mark.integration
class TestT3Constraints:
    def test_snapshot_status_combination_enforced(self, engine: Engine) -> None:
        with pytest.raises(IntegrityError):
            with engine.begin() as conn:
                seed = _seed_repo_and_snapshot(conn)
                conn.execute(
                    text(
                        "UPDATE git_snapshots SET snapshot_status='integrity_failed' WHERE id=:id"
                    ),
                    {"id": seed["snap_id"]},
                )

    def test_snapshot_status_integrity_failed_requires_failed(self, engine: Engine) -> None:
        with pytest.raises(IntegrityError):
            with engine.begin() as conn:
                seed = _seed_repo_and_snapshot(conn)
                conn.execute(
                    text(
                        "UPDATE git_snapshots SET snapshot_status='integrity_failed', "
                        "integrity_status='verified' WHERE id=:id"
                    ),
                    {"id": seed["snap_id"]},
                )

    def test_parent_commit_shas_must_be_array(self, engine: Engine) -> None:
        with pytest.raises(IntegrityError):
            with engine.begin() as conn:
                seed = _seed_repo_and_snapshot(conn)
                conn.execute(
                    text("UPDATE git_snapshots SET parent_commit_shas='{}'::jsonb WHERE id=:id"),
                    {"id": seed["snap_id"]},
                )

    @pytest.mark.parametrize(
        ("mode", "object_type", "size"),
        [
            ("100644", "tree", 0),
            ("040000", "blob", 0),
            ("040000", "tree", 0),
            ("160000", "commit", 0),
            ("100644", "blob", None),
            ("160000", "blob", None),
        ],
    )
    def test_mode_object_type_cross_check(
        self, engine: Engine, mode: str, object_type: str, size: int | None
    ) -> None:
        with pytest.raises(IntegrityError):
            with engine.begin() as conn:
                seed = _seed_repo_and_snapshot(conn)
                conn.execute(
                    text(
                        "INSERT INTO git_snapshot_files (id, snapshot_id, path_raw_b64, "
                        "path_display, mode, object_type, object_sha, size_bytes, is_symlink, "
                        "is_submodule, content_inspection_status, created_at, updated_at) VALUES "
                        "(gen_random_uuid(), :sid, 'YQ==', 'a', :mode, :otype, :sha, :size, "
                        ":sym, :sub, 'not_inspected', now(), now())"
                    ),
                    {
                        "sid": seed["snap_id"],
                        "mode": mode,
                        "otype": object_type,
                        "sha": _SHA,
                        "size": size,
                        "sym": mode == "120000",
                        "sub": mode == "160000",
                    },
                )

    def test_mode_flags_cross_check(self, engine: Engine) -> None:
        with pytest.raises(IntegrityError):
            with engine.begin() as conn:
                seed = _seed_repo_and_snapshot(conn)
                conn.execute(
                    text(
                        "INSERT INTO git_snapshot_files (id, snapshot_id, path_raw_b64, "
                        "path_display, mode, object_type, object_sha, size_bytes, is_symlink, "
                        "is_submodule, content_inspection_status, created_at, updated_at) VALUES "
                        "(gen_random_uuid(), :sid, 'YQ==', 'a', '100644', 'blob', :sha, 0, "
                        "true, false, 'not_inspected', now(), now())"
                    ),
                    {"sid": seed["snap_id"], "sha": _SHA},
                )

    def test_symlink_requires_true_flag(self, engine: Engine) -> None:
        with pytest.raises(IntegrityError):
            with engine.begin() as conn:
                seed = _seed_repo_and_snapshot(conn)
                conn.execute(
                    text(
                        "INSERT INTO git_snapshot_files (id, snapshot_id, path_raw_b64, "
                        "path_display, mode, object_type, object_sha, size_bytes, is_symlink, "
                        "is_submodule, content_inspection_status, created_at, updated_at) VALUES "
                        "(gen_random_uuid(), :sid, 'YQ==', 'a', '120000', 'blob', :sha, 0, "
                        "false, false, 'not_inspected', now(), now())"
                    ),
                    {"sid": seed["snap_id"], "sha": _SHA},
                )


@pytest.mark.integration
def test_final_state_at_head(test_db_url: str) -> None:
    upgrade_to_guarded(test_db_url, "0006")
    assert _version_num(test_db_url) == HEAD_VERSION
    assert P1_TABLES | P2_T1_TABLES | T3_TABLES <= _table_names(test_db_url)


@pytest.mark.integration
def test_standalone_alembic_check_matches_metadata(test_db_url: str) -> None:
    # P3.1: standalone check compares full ORM metadata, so run at real head.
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
    assert result.returncode == 0, (
        f"standalone alembic check failed (exit {result.returncode}):\n"
        f"{result.stdout}\n{result.stderr}"
    )
