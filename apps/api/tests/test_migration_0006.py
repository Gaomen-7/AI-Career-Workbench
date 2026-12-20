"""P2-T5 migration 0006 tests (workbench_test ONLY, Schema R2.2 §4/§5)."""

import os
import subprocess
import sys
from collections.abc import Iterator
from datetime import UTC, datetime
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
T4_TABLES = {"engineering_evidence"}
T5_TABLES = {"project_audits", "audit_evidence_links", "project_contributions"}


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
class TestMigration0006:
    def test_incremental_upgrade_0005_then_0006(self, test_db_url: str) -> None:
        _reset_public_schema(test_db_url)
        run_guarded_alembic(test_db_url, EXPECTED_TEST_DB, lambda cfg: command.upgrade(cfg, "0005"))
        assert _version_num(test_db_url) == "0005"
        assert P1_TABLES | P2_T1_TABLES | T3_TABLES | T4_TABLES <= _table_names(test_db_url)
        assert not (T5_TABLES & _table_names(test_db_url))
        upgrade_to_guarded(test_db_url, "0006")
        assert _version_num(test_db_url) == HEAD_VERSION
        assert T5_TABLES <= _table_names(test_db_url)

    def test_upgrade_head_repeatable(self, test_db_url: str) -> None:
        upgrade_to_guarded(test_db_url, "0006")
        upgrade_to_guarded(test_db_url, "0006")
        assert _version_num(test_db_url) == HEAD_VERSION

    def test_downgrade_to_0005_and_upgrade_back(self, test_db_url: str) -> None:
        upgrade_to_guarded(test_db_url, "0006")
        run_guarded_alembic(
            test_db_url, EXPECTED_TEST_DB, lambda cfg: command.downgrade(cfg, "0005")
        )
        assert _version_num(test_db_url) == "0005"
        assert not (T5_TABLES & _table_names(test_db_url))
        assert P1_TABLES | P2_T1_TABLES | T3_TABLES | T4_TABLES <= _table_names(test_db_url)
        upgrade_to_guarded(test_db_url, "0006")
        assert _version_num(test_db_url) == HEAD_VERSION
        assert T5_TABLES <= _table_names(test_db_url)

    def test_final_table_set_is_sixteen_business_tables(self, test_db_url: str) -> None:
        upgrade_to_guarded(test_db_url, "0006")
        business = _table_names(test_db_url) - {"alembic_version"}
        assert len(business) == 16
        assert business == P1_TABLES | P2_T1_TABLES | T3_TABLES | T4_TABLES | T5_TABLES

    def test_downgrade_full_to_0002_keeps_p1_only(self, test_db_url: str) -> None:
        upgrade_to_guarded(test_db_url, "0006")
        run_guarded_alembic(
            test_db_url, EXPECTED_TEST_DB, lambda cfg: command.downgrade(cfg, "0002")
        )
        names = _table_names(test_db_url)
        assert _version_num(test_db_url) == "0002"
        assert P1_TABLES <= names
        assert not (P2_T1_TABLES | T3_TABLES | T4_TABLES | T5_TABLES) & names
        upgrade_to_guarded(test_db_url, "0006")


EXPECTED_AUDIT_COLUMNS: dict[str, tuple[str, int | None, bool]] = {
    "id": ("uuid", None, False),
    "project_id": ("uuid", None, False),
    "version_number": ("int", None, False),
    "parent_audit_id": ("uuid", None, True),
    "status": ("str", 20, False),
    "provider_name": ("str", 50, False),
    "provider_version": ("str", 50, False),
    "template_version": ("str", 50, False),
    "input_manifest_json": ("jsonb", None, False),
    "input_fingerprint": ("str", 64, False),
    "output_json": ("jsonb", None, True),
    "generated_at": ("ts", None, True),
    "confirmed_at": ("ts", None, True),
    "created_at": ("ts", None, False),
    "updated_at": ("ts", None, False),
}

EXPECTED_LINK_COLUMNS: dict[str, tuple[str, int | None, bool]] = {
    "id": ("uuid", None, False),
    "audit_id": ("uuid", None, False),
    "evidence_id": ("uuid", None, False),
    "link_role": ("str", 30, False),
    "claim_key": ("str", 200, False),
    "created_at": ("ts", None, False),
}

EXPECTED_CONTRIBUTION_COLUMNS: dict[str, tuple[str, int | None, bool]] = {
    "id": ("uuid", None, False),
    "project_id": ("uuid", None, False),
    "version_number": ("int", None, False),
    "parent_contribution_id": ("uuid", None, True),
    "responsibility_area": ("str", 200, False),
    "claimed_tasks": ("jsonb", None, False),
    "claimed_design_decisions": ("jsonb", None, False),
    "claimed_implementation": ("jsonb", None, False),
    "claimed_testing": ("jsonb", None, False),
    "claimed_reviews": ("jsonb", None, False),
    "ai_assistance_level": ("str", 20, False),
    "self_assessed_proficiency": ("str", 20, True),
    "notes": ("text", None, True),
    "related_evidence_ids": ("jsonb", None, False),
    "created_at": ("ts", None, False),
    "updated_at": ("ts", None, False),
}

EXPECTED_T5_COLUMNS = {
    "project_audits": EXPECTED_AUDIT_COLUMNS,
    "audit_evidence_links": EXPECTED_LINK_COLUMNS,
    "project_contributions": EXPECTED_CONTRIBUTION_COLUMNS,
}


def _type_matches(col_type: object, token: str, length: int | None) -> bool:
    from sqlalchemy import DateTime, Integer, String, Text, Uuid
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
        return isinstance(col_type, Integer)
    if token == "ts":
        return isinstance(col_type, DateTime) and col_type.timezone is True
    if token == "jsonb":
        return isinstance(col_type, JSONB)
    return False


@pytest.mark.integration
class TestSchema0006Introspection:
    def test_columns_types_and_nullability(self, engine: Engine) -> None:
        insp = inspect(engine)
        for table, expected in EXPECTED_T5_COLUMNS.items():
            actual = {c["name"]: c for c in insp.get_columns(table)}
            assert set(actual) == set(expected), table
            for name, (token, length, nullable) in expected.items():
                col = actual[name]
                assert _type_matches(col["type"], token, length), f"{table}.{name} type"
                assert col["nullable"] is nullable, f"{table}.{name} nullable"

    def test_no_server_defaults(self, engine: Engine) -> None:
        insp = inspect(engine)
        for table in EXPECTED_T5_COLUMNS:
            for col in insp.get_columns(table):
                assert col["default"] is None, f"{table}.{col['name']} server default"

    def test_check_constraints(self, engine: Engine) -> None:
        expected = {
            "project_audits": {
                "ck_project_audits_status",
                "ck_project_audits_version_number",
                "ck_project_audits_provider_name",
                "ck_project_audits_input_fingerprint",
                "ck_project_audits_input_manifest_object",
                "ck_project_audits_output_object",
                "ck_project_audits_status_output_required",
                "ck_project_audits_confirmed_at_required",
            },
            "audit_evidence_links": {
                "ck_audit_evidence_links_link_role",
                "ck_audit_evidence_links_claim_key_format",
            },
            "project_contributions": {
                "ck_project_contributions_version_number",
                "ck_project_contributions_ai_assistance_level",
                "ck_project_contributions_self_assessed_proficiency",
                "ck_project_contributions_related_array",
                "ck_project_contributions_claimed_tasks_array",
                "ck_project_contributions_claimed_design_decisions_array",
                "ck_project_contributions_claimed_implementation_array",
                "ck_project_contributions_claimed_testing_array",
                "ck_project_contributions_claimed_reviews_array",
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

    def test_unique_constraints_and_revised_link_key(self, engine: Engine) -> None:
        insp = inspect(engine)
        audit_uniques = {
            c["name"]: tuple(c["column_names"])
            for c in insp.get_unique_constraints("project_audits")
        }
        assert audit_uniques["uq_project_audits_project_version"] == (
            "project_id",
            "version_number",
        )
        link_uniques = {
            c["name"]: tuple(c["column_names"])
            for c in insp.get_unique_constraints("audit_evidence_links")
        }
        assert link_uniques == {
            "uq_audit_evidence_links_audit_claim_evidence": (
                "audit_id",
                "claim_key",
                "evidence_id",
            )
        }
        assert "uq_audit_evidence_links_audit_evidence" not in link_uniques
        contrib_uniques = {
            c["name"]: tuple(c["column_names"])
            for c in insp.get_unique_constraints("project_contributions")
        }
        assert contrib_uniques == {
            "uq_project_contributions_project_version": (
                "project_id",
                "version_number",
            )
        }

    def test_foreign_keys_restrict(self, engine: Engine) -> None:
        insp = inspect(engine)
        audit_fks = {
            (fk["constrained_columns"][0], fk["referred_table"])
            for fk in insp.get_foreign_keys("project_audits")
        }
        assert audit_fks == {
            ("project_id", "projects"),
            ("parent_audit_id", "project_audits"),
        }
        link_fks = {
            (fk["constrained_columns"][0], fk["referred_table"])
            for fk in insp.get_foreign_keys("audit_evidence_links")
        }
        assert link_fks == {
            ("audit_id", "project_audits"),
            ("evidence_id", "engineering_evidence"),
        }
        contrib_fks = {
            (fk["constrained_columns"][0], fk["referred_table"])
            for fk in insp.get_foreign_keys("project_contributions")
        }
        assert contrib_fks == {
            ("project_id", "projects"),
            ("parent_contribution_id", "project_contributions"),
        }
        with engine.connect() as conn:
            rows = conn.execute(
                text(
                    "SELECT confdeltype FROM pg_constraint WHERE contype = 'f' "
                    "AND conrelid IN ('public.project_audits'::regclass, "
                    "'public.audit_evidence_links'::regclass, "
                    "'public.project_contributions'::regclass)"
                )
            ).scalars()
            assert set(rows) == {"r"}

    def test_indexes(self, engine: Engine) -> None:
        insp = inspect(engine)
        audit_indexes = {ix["name"] for ix in insp.get_indexes("project_audits")}
        assert {
            "ix_project_audits_project_created",
            "ix_project_audits_parent",
        } <= audit_indexes
        link_indexes = {
            ix["name"]
            for ix in insp.get_indexes("audit_evidence_links")
            if ix.get("duplicates_constraint") is None
        }
        assert link_indexes == {"ix_audit_evidence_links_evidence"}
        contrib_indexes = {ix["name"] for ix in insp.get_indexes("project_contributions")}
        assert {
            "ix_project_contributions_project_created",
            "ix_project_contributions_parent",
        } <= contrib_indexes

    def test_orm_metadata_matches_database(self, engine: Engine) -> None:
        with engine.connect() as conn:
            ctx = MigrationContext.configure(conn, opts={"compare_type": True})
            diffs = compare_metadata(ctx, Base.metadata)
        t5_diffs = [d for d in diffs if _diff_touches_t5(d)]
        assert t5_diffs == [], f"ORM/DB drift on T5 tables: {t5_diffs}"


def _diff_touches_t5(diff: object) -> bool:
    if isinstance(diff, tuple) and len(diff) == 2 and diff[0] in ("add_table", "remove_table"):
        return getattr(diff[1], "name", None) in T5_TABLES
    if isinstance(diff, tuple) and len(diff) == 2 and diff[0] in ("add_index", "drop_index"):
        return getattr(getattr(diff[1], "table", None), "name", None) in T5_TABLES
    return any(name in str(diff) for name in T5_TABLES)


_SHA = "a" * 40
_SHA256 = "b" * 64


def _seed_project(conn: Any) -> str:
    project_id = conn.execute(
        text(
            "INSERT INTO projects (id, name, goal, description, tech_stack, status, "
            "created_at, updated_at) VALUES (gen_random_uuid(), 'p', NULL, NULL, "
            "'[]'::jsonb, 'active', now(), now()) RETURNING id"
        )
    ).scalar_one()
    return str(project_id)


def _seed_snapshot_and_evidence(conn: Any, project_id: str) -> dict[str, str]:
    repo_id = conn.execute(
        text(
            "INSERT INTO git_repositories (id, name, path_normalized, availability_status, "
            "created_at, updated_at) VALUES (gen_random_uuid(), 'r', :p, 'available', "
            "now(), now()) RETURNING id"
        ),
        {"p": f"/tmp/{uuid4()}"},
    ).scalar_one()
    snap_id = conn.execute(
        text(
            "INSERT INTO git_snapshots (id, repository_id, commit_sha, tree_sha, "
            "parent_commit_shas, author_name, author_email, committer_name, committer_email, "
            "author_timestamp, committer_timestamp, author_tz, committer_tz, commit_message, "
            "commit_message_raw_b64, commit_encoding, imported_at, snapshot_status, "
            "integrity_status, last_verified_at, file_count, metadata_bytes, importer_version, "
            "created_at, updated_at) VALUES (gen_random_uuid(), :repo, :sha, :sha, '[]'::jsonb, "
            "'a', 'a@e', 'c', 'c@e', 0, 0, '+0000', '+0000', 'm', 'bQ==', NULL, now(), "
            "'available', 'verified', now(), 0, 0, 'p2-t3-1.0', now(), now()) RETURNING id"
        ),
        {"repo": repo_id, "sha": _SHA},
    ).scalar_one()
    ev_id = conn.execute(
        text(
            "INSERT INTO engineering_evidence (id, project_id, source_type, evidence_type, "
            "title, source_reference, locator_json, verification_status, created_at, updated_at) "
            "VALUES (gen_random_uuid(), :pid, 'user_declared', 'design', 'ev', 'ref', "
            "'{}'::jsonb, 'unverified', now(), now()) RETURNING id"
        ),
        {"pid": project_id},
    ).scalar_one()
    return {"repo_id": str(repo_id), "snap_id": str(snap_id), "ev_id": str(ev_id)}


def _insert_audit(conn: Any, project_id: str, **overrides: Any) -> str:
    params: dict[str, Any] = {
        "project_id": project_id,
        "version_number": 1,
        "status": "failed",
        "provider_name": "fixture",
        "input_fingerprint": _SHA256,
        "output": None,
        "confirmed_at": None,
    }
    params.update(overrides)
    return str(
        conn.execute(
            text(
                "INSERT INTO project_audits (id, project_id, version_number, parent_audit_id, "
                "status, provider_name, provider_version, template_version, "
                "input_manifest_json, input_fingerprint, output_json, generated_at, "
                "confirmed_at, created_at, updated_at) "
                "VALUES (gen_random_uuid(), :project_id, :version_number, NULL, :status, "
                ":provider_name, 'fixture-1.0.0', 'p2-audit-template-1.0.0', '{}'::jsonb, "
                ":input_fingerprint, CAST(:output AS jsonb), NULL, :confirmed_at, now(), now()) "
                "RETURNING id"
            ),
            params,
        ).scalar_one()
    )


@pytest.mark.integration
class TestT5Constraints:
    @pytest.mark.parametrize(
        "overrides",
        [
            {"provider_name": "openai"},
            {"input_fingerprint": "XYZ"},
            {"status": "review_required", "output": None},
            {"status": "confirmed", "output": '{"a":1}', "confirmed_at": None},
            {"status": "bogus"},
            {"output": "[]", "status": "failed"},
            {"version_number": 0},
        ],
    )
    def test_invalid_audit_rows_rejected(self, engine: Engine, overrides: dict[str, Any]) -> None:
        with pytest.raises(IntegrityError):
            with engine.begin() as conn:
                pid = _seed_project(conn)
                _insert_audit(conn, pid, **overrides)

    def test_valid_audit_rows_accepted(self, engine: Engine) -> None:
        with engine.begin() as conn:
            pid = _seed_project(conn)
            _insert_audit(conn, pid, status="failed", output=None)
            _insert_audit(
                conn,
                pid,
                version_number=2,
                status="confirmed",
                output='{"a":1}',
                confirmed_at=datetime.now(UTC),
            )

    def test_link_claim_key_format_and_revised_uniqueness(self, engine: Engine) -> None:
        with engine.begin() as conn:
            pid = _seed_project(conn)
            snap = _seed_snapshot_and_evidence(conn, pid)
            audit_id = _insert_audit(conn, pid, status="failed", output=None)
            # invalid claim_key format
            with pytest.raises(IntegrityError):
                with conn.begin_nested():
                    conn.execute(
                        text(
                            "INSERT INTO audit_evidence_links (id, audit_id, evidence_id, "
                            "link_role, claim_key, created_at) VALUES (gen_random_uuid(), "
                            ":aid, :eid, 'supports', 'bad-key', now())"
                        ),
                        {"aid": audit_id, "eid": snap["ev_id"]},
                    )
            conn.execute(
                text(
                    "INSERT INTO audit_evidence_links (id, audit_id, evidence_id, link_role, "
                    "claim_key, created_at) VALUES (gen_random_uuid(), :aid, :eid, 'supports', "
                    "'testing_summary[0]', now())"
                ),
                {"aid": audit_id, "eid": snap["ev_id"]},
            )
            # same evidence on a DIFFERENT claim_key is allowed (R2.2 revision)
            conn.execute(
                text(
                    "INSERT INTO audit_evidence_links (id, audit_id, evidence_id, link_role, "
                    "claim_key, created_at) VALUES (gen_random_uuid(), :aid, :eid, 'context', "
                    "'project_overview[0]', now())"
                ),
                {"aid": audit_id, "eid": snap["ev_id"]},
            )
            # same (audit, claim_key, evidence) duplicate rejected
            with pytest.raises(IntegrityError):
                with conn.begin_nested():
                    conn.execute(
                        text(
                            "INSERT INTO audit_evidence_links (id, audit_id, evidence_id, "
                            "link_role, claim_key, created_at) VALUES (gen_random_uuid(), "
                            ":aid, :eid, 'supports', 'testing_summary[0]', now())"
                        ),
                        {"aid": audit_id, "eid": snap["ev_id"]},
                    )

    @pytest.mark.parametrize(
        "overrides",
        [
            {"ai_assistance_level": "extreme"},
            {"self_assessed_proficiency": "master"},
            {"claimed_tasks": '"not-array"'},
            {"related_evidence_ids": '"not-array"'},
            {"version_number": 0},
        ],
    )
    def test_invalid_contribution_rows_rejected(
        self, engine: Engine, overrides: dict[str, Any]
    ) -> None:
        with pytest.raises(IntegrityError):
            with engine.begin() as conn:
                pid = _seed_project(conn)
                params: dict[str, Any] = {
                    "pid": pid,
                    "version_number": 1,
                    "ai": "none",
                    "prof": None,
                    "related": "[]",
                    "tasks": "[]",
                }
                if "ai_assistance_level" in overrides:
                    params["ai"] = overrides["ai_assistance_level"]
                if "self_assessed_proficiency" in overrides:
                    params["prof"] = overrides["self_assessed_proficiency"]
                if "related_evidence_ids" in overrides:
                    params["related"] = overrides["related_evidence_ids"]
                if "claimed_tasks" in overrides:
                    params["tasks"] = overrides["claimed_tasks"]
                if "version_number" in overrides:
                    params["version_number"] = overrides["version_number"]
                conn.execute(
                    text(
                        "INSERT INTO project_contributions (id, project_id, version_number, "
                        "responsibility_area, claimed_tasks, claimed_design_decisions, "
                        "claimed_implementation, claimed_testing, claimed_reviews, "
                        "ai_assistance_level, self_assessed_proficiency, notes, "
                        "related_evidence_ids, created_at, updated_at) VALUES "
                        "(gen_random_uuid(), :pid, :version_number, 'area', CAST(:tasks AS jsonb), "
                        "'[]'::jsonb, '[]'::jsonb, '[]'::jsonb, '[]'::jsonb, :ai, :prof, NULL, "
                        "CAST(:related AS jsonb), now(), now())"
                    ),
                    params,
                )

    def test_valid_contribution_row_accepted(self, engine: Engine) -> None:
        with engine.begin() as conn:
            pid = _seed_project(conn)
            conn.execute(
                text(
                    "INSERT INTO project_contributions (id, project_id, version_number, "
                    "responsibility_area, claimed_tasks, claimed_design_decisions, "
                    "claimed_implementation, claimed_testing, claimed_reviews, "
                    "ai_assistance_level, self_assessed_proficiency, notes, "
                    "related_evidence_ids, created_at, updated_at) VALUES "
                    "(gen_random_uuid(), :pid, 1, 'area', '[]'::jsonb, '[]'::jsonb, "
                    "'[]'::jsonb, '[]'::jsonb, '[]'::jsonb, 'limited', 'competent', 'n', "
                    "'[]'::jsonb, now(), now())"
                ),
                {"pid": pid},
            )


@pytest.mark.integration
def test_final_state_at_head(test_db_url: str) -> None:
    upgrade_to_guarded(test_db_url, "0006")
    assert _version_num(test_db_url) == HEAD_VERSION == "0006"


@pytest.mark.integration
def test_standalone_alembic_check_16_tables(test_db_url: str) -> None:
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
