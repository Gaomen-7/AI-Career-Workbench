"""P2-T1 migration 0003 tests (workbench_test ONLY, R2 §8 matrix).

Reuses the P1 guarded helpers (tests/test_migration_0002.py): every Alembic
operation asserts current_database() on the SAME connection that runs the
migration; the development database is never connected. Covers: incremental
upgrade 0002→0003, repeatability, downgrade/upgrade round trips, structure
introspection (columns/CHECK/UNIQUE/FK RESTRICT/indexes), no server_default,
ORM↔DB compare_metadata alignment for the three P2 tables, and frozen-file
git assertions for 0001/0002.
"""

import os
import subprocess
import sys
from collections.abc import Iterator

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import Engine, create_engine, inspect, text

from app.domain.base import Base
from app.domain.jd import entities as jd_entities  # noqa: F401  (P1 registration)
from app.domain.p2 import entities as p2_entities  # noqa: F401  (P2 T3-T5 registration)
from app.domain.project import entities as project_entities  # noqa: F401  (P2 registration)
from tests.conftest import API_ROOT
from tests.test_migration_0002 import (
    EXPECTED_TEST_DB,
    HEAD_VERSION,
    P1_TABLES,
    REPO_ROOT,
    _reset_public_schema,
    _table_names,
    _version_num,
    ensure_test_database,
    run_guarded_alembic,
    upgrade_head_guarded,
    upgrade_to_guarded,
)

P2_TABLES = {"projects", "git_repositories", "project_repositories"}
P2_T3_TABLES = {"git_snapshots", "git_snapshot_files"}
P2_T4_TABLES = {"engineering_evidence"}
P2_T5_TABLES = {"project_audits", "audit_evidence_links", "project_contributions"}
ALL_P2_TABLES = P2_TABLES | P2_T3_TABLES | P2_T4_TABLES | P2_T5_TABLES
# P3 (P3.1 WP0): env.py registers M1/M2/M3 entities alongside P1/P2, so the
# shared Base.metadata now holds all 30 business tables.
P3_TABLES = {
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
}
# MVP Career Pack (migration 0010): one new persisted table registered on Base.
MVP_CP_TABLES = {"career_packs"}
# MVP Application Ready: migration 0011 adds resumes; 0012 adds interview_practices.
MVP_AR_TABLES = {"resumes", "interview_practices"}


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
class TestMigration0003:
    def test_incremental_upgrade_0002_then_0003(self, test_db_url: str) -> None:
        _reset_public_schema(test_db_url)
        run_guarded_alembic(test_db_url, EXPECTED_TEST_DB, lambda cfg: command.upgrade(cfg, "0002"))
        assert _version_num(test_db_url) == "0002"
        assert P1_TABLES <= _table_names(test_db_url)
        assert not (P2_TABLES & _table_names(test_db_url))
        upgrade_to_guarded(test_db_url, "0006")
        assert _version_num(test_db_url) == HEAD_VERSION
        assert P1_TABLES | P2_TABLES <= _table_names(test_db_url)

    def test_upgrade_head_repeatable(self, test_db_url: str) -> None:
        upgrade_to_guarded(test_db_url, "0006")
        upgrade_to_guarded(test_db_url, "0006")  # second run must be a no-op
        assert _version_num(test_db_url) == HEAD_VERSION

    def test_downgrade_to_0002_and_upgrade_back(self, test_db_url: str) -> None:
        upgrade_to_guarded(test_db_url, "0006")
        run_guarded_alembic(
            test_db_url, EXPECTED_TEST_DB, lambda cfg: command.downgrade(cfg, "0002")
        )
        assert _version_num(test_db_url) == "0002"
        assert not (P2_TABLES & _table_names(test_db_url))
        assert P1_TABLES <= _table_names(test_db_url)  # P1 untouched by 0003 downgrade
        upgrade_to_guarded(test_db_url, "0006")
        assert _version_num(test_db_url) == HEAD_VERSION
        assert P2_TABLES <= _table_names(test_db_url)

    def test_full_roundtrip_to_0001_and_back(self, test_db_url: str) -> None:
        upgrade_to_guarded(test_db_url, "0006")
        run_guarded_alembic(
            test_db_url, EXPECTED_TEST_DB, lambda cfg: command.downgrade(cfg, "0001")
        )
        assert _version_num(test_db_url) == "0001"
        assert _table_names(test_db_url) == {"alembic_version"}
        upgrade_to_guarded(test_db_url, "0006")
        assert _version_num(test_db_url) == HEAD_VERSION
        assert P1_TABLES | P2_TABLES <= _table_names(test_db_url)

    def test_default_path_still_targets_test_database(self, test_db_url: str) -> None:
        # No connection injection: env.py default path must stay workbench_test.
        from tests.test_migration_0002 import alembic_config

        upgrade_to_guarded(test_db_url, "0006")
        cfg = alembic_config(test_db_url)
        command.upgrade(cfg, "head")
        assert _version_num(test_db_url) == HEAD_VERSION

    def test_frozen_migration_files_unchanged(self) -> None:
        for frozen in ("0001_baseline.py", "0002_jd_intelligence.py"):
            result = subprocess.run(
                [
                    "git",
                    "-C",
                    str(REPO_ROOT),
                    "diff",
                    "--quiet",
                    "HEAD",
                    "--",
                    f"apps/api/migrations/versions/{frozen}",
                ],
                capture_output=True,
                check=False,
            )
            assert result.returncode == 0, f"{frozen} must not be modified"


EXPECTED_P2_COLUMNS: dict[str, dict[str, tuple[str, int | None, bool]]] = {
    "projects": {
        "id": ("uuid", None, False),
        "name": ("str", 200, False),
        "goal": ("text", None, True),
        "description": ("text", None, True),
        "tech_stack": ("jsonb", None, False),
        "status": ("str", 20, False),
        "created_at": ("ts", None, False),
        "updated_at": ("ts", None, False),
    },
    "git_repositories": {
        "id": ("uuid", None, False),
        "name": ("str", 200, False),
        "path_normalized": ("text", None, False),
        "availability_status": ("str", 20, False),
        "created_at": ("ts", None, False),
        "updated_at": ("ts", None, False),
    },
    "project_repositories": {
        "id": ("uuid", None, False),
        "project_id": ("uuid", None, False),
        "repository_id": ("uuid", None, False),
        "created_at": ("ts", None, False),
    },
}


def _type_matches(col_type: object, token: str, length: int | None) -> bool:
    from sqlalchemy import CHAR, DateTime, Integer, String, Text, Uuid
    from sqlalchemy.dialects.postgresql import JSONB

    if token == "uuid":
        return isinstance(col_type, Uuid)
    if token == "str":
        return isinstance(col_type, String) and col_type.length == length
    if token == "char":
        return isinstance(col_type, CHAR) and col_type.length == length
    if token == "text":
        return isinstance(col_type, Text)
    if token == "int":
        return isinstance(col_type, Integer)
    if token == "ts":
        return isinstance(col_type, DateTime) and col_type.timezone is True
    if token == "jsonb":
        return isinstance(col_type, JSONB)
    return False


@pytest.mark.integration
class TestSchema0003Introspection:
    def test_columns_types_and_nullability(self, engine: Engine) -> None:
        insp = inspect(engine)
        for table, expected in EXPECTED_P2_COLUMNS.items():
            actual = {c["name"]: c for c in insp.get_columns(table)}
            assert set(actual) == set(expected), table
            for name, (token, length, nullable) in expected.items():
                col = actual[name]
                assert _type_matches(col["type"], token, length), f"{table}.{name} type"
                assert col["nullable"] is nullable, f"{table}.{name} nullable"

    def test_no_server_defaults(self, engine: Engine) -> None:
        # R2 §2: ALL defaults application-side; the DB carries none.
        insp = inspect(engine)
        for table in EXPECTED_P2_COLUMNS:
            for col in insp.get_columns(table):
                assert col["default"] is None, f"{table}.{col['name']} server default"

    def test_check_constraints(self, engine: Engine) -> None:
        expected = {
            "projects": {"ck_projects_status"},
            "git_repositories": {"ck_git_repositories_availability_status"},
            "project_repositories": set(),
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
                assert names <= set(rows), table
            status_def = conn.execute(
                text(
                    "SELECT pg_get_constraintdef(oid) FROM pg_constraint "
                    "WHERE conname = 'ck_projects_status'"
                )
            ).scalar_one()
            assert "active" in status_def and "archived" in status_def

    def test_unique_constraints(self, engine: Engine) -> None:
        insp = inspect(engine)
        repo_uniques = {c["name"] for c in insp.get_unique_constraints("git_repositories")}
        assert "uq_git_repositories_path_normalized" in repo_uniques
        assoc_uniques = {c["name"] for c in insp.get_unique_constraints("project_repositories")}
        assert "uq_project_repositories_project_repository" in assoc_uniques

    def test_foreign_keys_restrict(self, engine: Engine) -> None:
        insp = inspect(engine)
        fks = insp.get_foreign_keys("project_repositories")
        actual = {(fk["constrained_columns"][0], fk["referred_table"]) for fk in fks}
        assert actual == {("project_id", "projects"), ("repository_id", "git_repositories")}
        for fk in fks:
            assert fk["options"].get("ondelete") == "RESTRICT"
        with engine.connect() as conn:
            rows = conn.execute(
                text(
                    "SELECT confdeltype FROM pg_constraint "
                    "WHERE conrelid = 'public.project_repositories'::regclass AND contype = 'f'"
                )
            ).scalars()
            assert set(rows) == {"r"}  # RESTRICT at the catalog level

    def test_indexes(self, engine: Engine) -> None:
        insp = inspect(engine)
        project_indexes = {ix["name"] for ix in insp.get_indexes("projects")}
        assert "ix_projects_created_id" in project_indexes
        # R2 engineering detail 1: status composite index NOT created in 0003.
        assert "ix_projects_status_created_id" not in project_indexes
        repo_indexes = {ix["name"] for ix in insp.get_indexes("git_repositories")}
        assert "ix_git_repositories_created_id" in repo_indexes
        assoc_indexes = {ix["name"]: ix for ix in insp.get_indexes("project_repositories")}
        assert "ix_project_repositories_repository" in assoc_indexes
        assert not assoc_indexes["ix_project_repositories_repository"]["unique"]
        with engine.connect() as conn:
            for name in ("ix_projects_created_id", "ix_git_repositories_created_id"):
                indexdef = conn.execute(
                    text("SELECT indexdef FROM pg_indexes WHERE indexname = :n"), {"n": name}
                ).scalar_one()
                assert "created_at DESC" in indexdef

    def test_orm_metadata_matches_database(self, engine: Engine) -> None:
        # R2 §8.1: compare_metadata + catalog introspection. P2 tables must
        # have ZERO diff; P1 structure remains covered by the T1.4 tests.
        with engine.connect() as conn:
            ctx = MigrationContext.configure(conn, opts={"compare_type": True})
            diffs = compare_metadata(ctx, Base.metadata)
        p2_diffs = [d for d in diffs if _diff_touches_p2(d)]
        assert p2_diffs == [], f"ORM/DB drift on P2 tables: {p2_diffs}"


def _diff_touches_p2(diff: object) -> bool:
    """True when a compare_metadata diff entry concerns a P2 table."""
    text_repr = str(diff)
    return any(table in text_repr for table in P2_TABLES)


@pytest.mark.integration
def test_final_state_at_head(test_db_url: str) -> None:
    # Leave the test database at head for the downstream test modules.
    upgrade_to_guarded(test_db_url, "0006")
    assert _version_num(test_db_url) == HEAD_VERSION
    assert P1_TABLES | P2_TABLES <= _table_names(test_db_url)


@pytest.mark.integration
def test_standalone_alembic_metadata_registration(test_db_url: str) -> None:
    """Remediation Issue B: a STANDALONE Alembic process (fresh interpreter,
    no application imports) must register all ten business tables through
    env.py. `alembic check` runs compare_metadata against workbench_test at
    head via the DEFAULT env.py path: any missing P2 entity registration
    surfaces as removed-table drift and a non-zero exit. The frozen
    database target guard still asserts workbench_test on that connection
    (DATABASE_URL is overridden to the TEST url only; never the dev DB)."""
    # At head=0009 (P3.1): standalone alembic check must match the full
    # metadata, so this registration test runs at the real head; the earlier
    # P2-specific structural assertions in this module stay pinned at 0006.
    upgrade_head_guarded(test_db_url)
    assert P1_TABLES | ALL_P2_TABLES <= _table_names(test_db_url)
    assert set(Base.metadata.tables) == (
        P1_TABLES | ALL_P2_TABLES | P3_TABLES | MVP_CP_TABLES | MVP_AR_TABLES
    )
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
