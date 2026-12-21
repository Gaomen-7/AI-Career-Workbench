"""T1.3 migration tests + the reusable database target guard.

Database target protection (P1_T1_PLAN R3b §3, highest-priority safety rule):
every Alembic operation in T1.3–T1.6a targets ONLY workbench_test, and the
current_database() assertion runs on the SAME connection that actually
executes the migration (via config.attributes["connection"] injection into
migrations/env.py). A mismatch stops immediately — no fallback, no retry
against another database. The pure decision is offline-unit-testable with a
fake connection; no test here ever connects to the development database.

Offline guard tests run without PostgreSQL; migration tests are marked
integration and skip when PostgreSQL is unreachable (P0 policy).
"""

import io
import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Connection, create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import OperationalError

from app.core.config import Settings
from tests.conftest import API_ROOT

EXPECTED_TEST_DB = "workbench_test"
REPO_ROOT = Path(API_ROOT).parents[1]
# P2 migration chain head asserted by P2 migration tests. P3 adds 0007-0009,
# MVP Career Pack adds 0010, MVP Application Ready adds 0011 (resumes) and 0012
# (interview_practices); the true head (0012) is asserted by the migration tests.
HEAD_VERSION = "0006"
P3_HEAD_VERSION = "0012"


class DatabaseTargetError(RuntimeError):
    """Raised when the migration connection is not the expected database."""


def check_database_target(actual: str | None, expected: str) -> None:
    """Pure decision: fail fast on any mismatch (offline-testable)."""
    if actual != expected:
        raise DatabaseTargetError(
            f"database target guard: expected {expected!r}, got {actual!r}; stopping"
        )


def assert_migration_target(connection: Connection, expected: str) -> None:
    """SELECT current_database() on the connection that will run the migration."""
    actual = connection.execute(text("SELECT current_database()")).scalar_one()
    check_database_target(actual, expected)


def alembic_config(url: str) -> Config:
    cfg = Config(str(Path(API_ROOT) / "alembic.ini"))
    cfg.set_main_option("script_location", str(Path(API_ROOT) / "migrations"))
    cfg.set_main_option("sqlalchemy.url", url)
    return cfg


def run_guarded_alembic(url: str, expected: str, operation: Callable[[Config], None]) -> None:
    """One guarded Alembic operation: assert target on the SAME connection,
    inject it into env.py, run, commit. Any guard failure aborts before the
    operation executes."""
    engine = create_engine(url, connect_args={"connect_timeout": 3})
    try:
        with engine.connect() as conn:
            assert_migration_target(conn, expected)
            cfg = alembic_config(url)
            cfg.attributes["connection"] = conn
            operation(cfg)
            conn.commit()
    finally:
        engine.dispose()


def ensure_test_database() -> str:
    """Return TEST_DATABASE_URL after asserting isolation and creating the
    test database on demand via the postgres admin DB (P0 mechanism).
    Never touches the development database beyond reading its name."""
    settings = Settings()
    test_url = make_url(settings.test_database_url)
    dev_url = make_url(settings.database_url)
    assert test_url.database == EXPECTED_TEST_DB, "TEST_DATABASE_URL must target workbench_test"
    assert test_url.database != dev_url.database, "test DB must differ from dev DB"
    admin_engine = create_engine(
        test_url.set(database="postgres"),
        isolation_level="AUTOCOMMIT",
        connect_args={"connect_timeout": 3},
    )
    try:
        with admin_engine.connect() as conn:
            exists = conn.execute(
                text("SELECT 1 FROM pg_database WHERE datname = :name"),
                {"name": test_url.database},
            ).scalar()
            if not exists:
                conn.execute(text(f'CREATE DATABASE "{test_url.database}"'))
    except OperationalError:
        pytest.skip("PostgreSQL not reachable; integration tests skipped")
    finally:
        admin_engine.dispose()
    return settings.test_database_url


def upgrade_head_guarded(url: str) -> None:
    run_guarded_alembic(url, EXPECTED_TEST_DB, lambda cfg: command.upgrade(cfg, "head"))


def upgrade_to_guarded(url: str, target: str) -> None:
    run_guarded_alembic(url, EXPECTED_TEST_DB, lambda cfg: command.upgrade(cfg, target))


@pytest.fixture(scope="module")
def test_db_url() -> str:
    return ensure_test_database()


def _reset_public_schema(url: str) -> None:
    """Empty the TEST database schema (guarded; never the dev database)."""
    engine = create_engine(url, connect_args={"connect_timeout": 3})
    try:
        with engine.connect() as conn:
            assert_migration_target(conn, EXPECTED_TEST_DB)
            conn.execute(text("DROP SCHEMA public CASCADE"))
            conn.execute(text("CREATE SCHEMA public"))
            conn.commit()
    finally:
        engine.dispose()


def _version_num(url: str) -> Any:
    engine = create_engine(url, connect_args={"connect_timeout": 3})
    try:
        with engine.connect() as conn:
            assert_migration_target(conn, EXPECTED_TEST_DB)
            return conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
    finally:
        engine.dispose()


def _table_names(url: str) -> set[str]:
    engine = create_engine(url, connect_args={"connect_timeout": 3})
    try:
        with engine.connect() as conn:
            assert_migration_target(conn, EXPECTED_TEST_DB)
            rows = conn.execute(
                text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
            ).scalars()
            return set(rows)
    finally:
        engine.dispose()


P1_TABLES = {
    "jobs",
    "job_revisions",
    "runs",
    "jd_analyses",
    "requirements",
    "requirement_evidence",
    "idempotency_records",
}

# P2-T1 (remediation Issue C, PO authorized): the three P2 tables share the
# test database at head 0003; P1 structure and semantics are unchanged.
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


# ---------------------------------------------------------------------------
# Offline guard unit tests (fake connection; plan §6 item 7)
# ---------------------------------------------------------------------------


class _FakeResult:
    def __init__(self, value: str | None) -> None:
        self._value = value

    def scalar_one(self) -> str | None:
        return self._value


class _FakeConnection:
    def __init__(self, database: str | None) -> None:
        self._database = database
        self.executed_sql: list[str] = []

    def execute(self, statement: Any) -> _FakeResult:
        self.executed_sql.append(str(statement))
        return _FakeResult(self._database)


def test_guard_accepts_matching_target() -> None:
    conn = _FakeConnection("workbench_test")
    assert_migration_target(conn, EXPECTED_TEST_DB)  # type: ignore[arg-type]
    assert conn.executed_sql == ["SELECT current_database()"]


def test_guard_rejects_development_database() -> None:
    conn = _FakeConnection("workbench")
    with pytest.raises(DatabaseTargetError):
        assert_migration_target(conn, EXPECTED_TEST_DB)  # type: ignore[arg-type]


def test_guard_rejects_unknown_or_missing_database() -> None:
    for value in ("postgres", "other_db", None):
        conn = _FakeConnection(value)
        with pytest.raises(DatabaseTargetError):
            assert_migration_target(conn, EXPECTED_TEST_DB)  # type: ignore[arg-type]


def test_guard_pure_decision() -> None:
    check_database_target("workbench_test", "workbench_test")
    with pytest.raises(DatabaseTargetError):
        check_database_target("workbench", "workbench_test")
    with pytest.raises(DatabaseTargetError):
        check_database_target(None, "workbench_test")


# ---------------------------------------------------------------------------
# Integration: migration behavior on workbench_test only
# ---------------------------------------------------------------------------


@pytest.mark.integration
class TestMigration0002:
    def test_empty_database_upgrade_0001_then_0002(self, test_db_url: str) -> None:
        _reset_public_schema(test_db_url)
        run_guarded_alembic(test_db_url, EXPECTED_TEST_DB, lambda cfg: command.upgrade(cfg, "0001"))
        assert _version_num(test_db_url) == "0001"
        assert _table_names(test_db_url) == {"alembic_version"}
        # Remediation Issue C: this test targets the 0002 migration itself,
        # so pin the upgrade to 0002 (not head) — it keeps verifying the P1
        # chain while head advances to 0003.
        run_guarded_alembic(test_db_url, EXPECTED_TEST_DB, lambda cfg: command.upgrade(cfg, "0002"))
        assert _version_num(test_db_url) == "0002"
        assert P1_TABLES <= _table_names(test_db_url)

    def test_upgrade_head_repeatable(self, test_db_url: str) -> None:
        upgrade_to_guarded(test_db_url, "0006")
        upgrade_to_guarded(test_db_url, "0006")  # second run must be a no-op
        assert _version_num(test_db_url) == HEAD_VERSION

    def test_downgrade_to_0001_and_upgrade_back(self, test_db_url: str) -> None:
        upgrade_to_guarded(test_db_url, "0006")
        run_guarded_alembic(
            test_db_url, EXPECTED_TEST_DB, lambda cfg: command.downgrade(cfg, "0001")
        )
        assert _version_num(test_db_url) == "0001"
        assert not (P1_TABLES & _table_names(test_db_url))
        upgrade_to_guarded(test_db_url, "0006")
        assert _version_num(test_db_url) == HEAD_VERSION
        assert P1_TABLES <= _table_names(test_db_url)

    def test_alembic_current_reports_head_revision(self, test_db_url: str) -> None:
        # Remediation Issue C: assert the ACTUAL database revision, not a
        # substring of the verbose output (the verbose revision chain also
        # contains historical ids, which let the old "0002" string check
        # pass spuriously after head advanced).
        upgrade_to_guarded(test_db_url, "0006")
        buffer = io.StringIO()

        def operation(cfg: Config) -> None:
            cfg.print_stdout = lambda text, *args: buffer.write(
                (str(text) % args if args else str(text)) + "\n"
            )
            command.current(cfg, verbose=True)

        run_guarded_alembic(test_db_url, EXPECTED_TEST_DB, operation)
        assert _version_num(test_db_url) == HEAD_VERSION
        assert HEAD_VERSION in buffer.getvalue()

    def test_guard_stops_before_migration_on_mismatch(self, test_db_url: str) -> None:
        upgrade_to_guarded(test_db_url, "0006")
        ran: list[str] = []

        def operation(cfg: Config) -> None:
            ran.append("executed")

        with pytest.raises(DatabaseTargetError):
            run_guarded_alembic(test_db_url, "some_other_db", operation)
        assert ran == []  # fail-fast: the operation never executed
        assert _version_num(test_db_url) == HEAD_VERSION  # database untouched

    def test_0001_baseline_file_unchanged(self) -> None:
        # git assertion (plan §6 item 8): the committed 0001 file is untouched.
        result = subprocess.run(
            [
                "git",
                "-C",
                str(REPO_ROOT),
                "diff",
                "--quiet",
                "HEAD",
                "--",
                "apps/api/migrations/versions/0001_baseline.py",
            ],
            capture_output=True,
            check=False,
        )
        assert result.returncode == 0, "0001_baseline.py must not be modified"


@pytest.mark.integration
class TestDefaultPathTargetGuard:
    """env.py unified online guard on the DEFAULT engine_from_config path
    (no connection injection) — T1.6a review Issue 1. Rejection is proven
    against the postgres admin DB, never the workbench development database."""

    def test_default_path_upgrade_workbench_test_allowed(self, test_db_url: str) -> None:
        upgrade_to_guarded(test_db_url, "0006")
        cfg = alembic_config(test_db_url)  # NO connection attribute injected
        command.upgrade(cfg, "head")  # default path; env.py guard must allow
        assert _version_num(test_db_url) == HEAD_VERSION

    def test_default_path_rejects_non_target_database(self, test_db_url: str) -> None:
        admin_url = make_url(test_db_url).set(database="postgres")
        cfg = alembic_config(str(admin_url.render_as_string(hide_password=False)))
        with pytest.raises(RuntimeError, match="database target guard"):
            command.upgrade(cfg, "head")
        engine = create_engine(admin_url, connect_args={"connect_timeout": 3})
        try:
            with engine.connect() as conn:
                tables = set(
                    conn.execute(
                        text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
                    ).scalars()
                )
        finally:
            engine.dispose()
        assert "alembic_version" not in tables  # admin DB never migrated
        assert not (P1_TABLES & tables)

    def test_env_guard_ignores_caller_expected_override(self, test_db_url: str) -> None:
        # A caller-supplied "expected" targeting the dev DB must be ignored:
        # env.py's frozen constant still rejects a non-target connection.
        admin_url = make_url(test_db_url).set(database="postgres")
        cfg = alembic_config(str(admin_url.render_as_string(hide_password=False)))
        cfg.attributes["expected"] = "workbench"  # attempted override — ignored
        with pytest.raises(RuntimeError, match="database target guard"):
            command.upgrade(cfg, "head")


@pytest.mark.integration
class TestT1_6bGuardControl:
    """T1.6b controlled entry guard semantics. These tests NEVER connect to
    the workbench development database: rejection is proven on workbench_test
    and postgres connections only."""

    def test_t1_6b_marker_on_test_connection_rejected(self, test_db_url: str) -> None:
        # The dedicated marker switches the frozen target to workbench, so an
        # injected workbench_test connection must be rejected by env.py.
        upgrade_to_guarded(test_db_url, "0006")
        engine = create_engine(test_db_url, connect_args={"connect_timeout": 3})
        try:
            with engine.connect() as conn:
                assert_migration_target(conn, EXPECTED_TEST_DB)
                cfg = alembic_config(test_db_url)
                cfg.attributes["connection"] = conn
                cfg.attributes["t1_6b_upgrade_head"] = True
                with pytest.raises(RuntimeError, match="database target guard"):
                    command.upgrade(cfg, "head")
        finally:
            engine.dispose()
        assert _version_num(test_db_url) == HEAD_VERSION  # nothing executed

    def test_t1_6b_marker_ignored_on_default_path(self, test_db_url: str) -> None:
        # Default engine_from_config path stays workbench_test-only even with
        # the marker set (no injected connection).
        admin_url = make_url(test_db_url).set(database="postgres")
        cfg = alembic_config(str(admin_url.render_as_string(hide_password=False)))
        cfg.attributes["t1_6b_upgrade_head"] = True
        with pytest.raises(RuntimeError, match="database target guard"):
            command.upgrade(cfg, "head")

    def test_t1_6b_marker_non_boolean_not_honored(self, test_db_url: str) -> None:
        # Only the exact boolean True enables the dedicated target; a string
        # value keeps the normal workbench_test target (upgrade is a no-op).
        upgrade_to_guarded(test_db_url, "0006")
        engine = create_engine(test_db_url, connect_args={"connect_timeout": 3})
        try:
            with engine.connect() as conn:
                assert_migration_target(conn, EXPECTED_TEST_DB)
                cfg = alembic_config(test_db_url)
                cfg.attributes["connection"] = conn
                cfg.attributes["t1_6b_upgrade_head"] = "workbench"  # not True
                command.upgrade(cfg, "head")
                conn.commit()
        finally:
            engine.dispose()
        # Non-boolean marker keeps the normal workbench_test target, so head
        # upgrade proceeds on workbench_test to the current head (0009).
        assert _version_num(test_db_url) == P3_HEAD_VERSION
