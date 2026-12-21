"""Dedicated controlled MVP-AR entry — `alembic upgrade head` on workbench ONLY.

Authorized by P3_MVP_APPLICATION_READY_EXECUTION_TASKBOOK_v1.0 (AR-02/AR-05).
This runner upgrades the normal development database `workbench` from a
verified P3 MVP state at a known prior revision (0010..0011) to the current
head (0012). It exposes NO downgrade / stamp / reset / schema rebuild and
accepts NO CLI arguments.

Safety sequence (all on the SAME connection that runs the migration):
1. Settings URLs: DATABASE_URL must target workbench, TEST_DATABASE_URL must
   target workbench_test, and they must differ.
2. SELECT current_database() must return workbench.
3. alembic_version must be exactly one of the known prior revisions
   ('0010' or '0011'); ['0012'] means already complete (read-only verify + exit).
4. Structural sanity: the pre-migration table set must equal the exact expected
   table set for that prior revision (no unexpected / missing tables).
5. env.py re-asserts current_database() on this connection and only accepts
   the dedicated boolean marker config.attributes["mvp_cp_upgrade_workbench"].
6. upgrade head, commit, then READ-ONLY post-verification (database name,
   revision 0012, exact expected 33-table set including resumes and
   interview_practices).

Run from apps/api:  .venv\\Scripts\\python.exe migrations/mvp_ar_upgrade_workbench.py
"""

import sys
from pathlib import Path

API_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(API_ROOT))

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from sqlalchemy import create_engine, text  # noqa: E402
from sqlalchemy.engine import make_url  # noqa: E402

from app.core.config import Settings  # noqa: E402

DEV_DATABASE = "workbench"
TEST_DATABASE = "workbench_test"
TARGET_REVISION = "0012"

BASE_TABLES = {
    "alembic_version",
    "audit_evidence_links",
    "engineering_evidence",
    "git_repositories",
    "git_snapshot_files",
    "git_snapshots",
    "idempotency_records",
    "jd_analyses",
    "job_revisions",
    "jobs",
    "project_audits",
    "project_contributions",
    "project_repositories",
    "projects",
    "requirement_evidence",
    "requirements",
    "runs",
}
M1_TABLES = {
    "career_goals",
    "career_profile_revisions",
    "career_profiles",
    "career_skill_evidence",
    "education_records",
    "profile_skills",
    "skill_assessments",
    "work_experience_records",
}
M2_TABLES = {
    "jd_requirement_skill_mappings",
    "jd_skill_mapping_sets",
    "skill_catalog",
}
M3_TABLES = {
    "gap_analyses",
    "gap_analysis_items",
    "gap_recommendations",
}
CP_TABLES = {"career_packs"}
RESUME_TABLES = {"resumes"}
INTERVIEW_TABLES = {"interview_practices"}

EXPECTED_BY_VERSION: dict[str, set[str]] = {
    "0010": BASE_TABLES | M1_TABLES | M2_TABLES | M3_TABLES | CP_TABLES,
    "0011": BASE_TABLES | M1_TABLES | M2_TABLES | M3_TABLES | CP_TABLES | RESUME_TABLES,
    "0012": (
        BASE_TABLES
        | M1_TABLES
        | M2_TABLES
        | M3_TABLES
        | CP_TABLES
        | RESUME_TABLES
        | INTERVIEW_TABLES
    ),
}


def _stop(reason: str) -> int:
    print(f"STOP: {reason}")
    return 1


def main() -> int:
    settings = Settings()
    dev_url = make_url(settings.database_url)
    test_url = make_url(settings.test_database_url)
    print(f"DATABASE_URL database: {dev_url.database}")
    print(f"TEST_DATABASE_URL database: {test_url.database}")
    if dev_url.database != DEV_DATABASE:
        return _stop("DATABASE_URL does not target workbench")
    if test_url.database != TEST_DATABASE:
        return _stop("TEST_DATABASE_URL does not target workbench_test")
    if dev_url.database == test_url.database:
        return _stop("dev and test URLs must differ")

    cfg = Config(str(API_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(API_ROOT / "migrations"))
    cfg.set_main_option("sqlalchemy.url", settings.database_url)

    engine = create_engine(settings.database_url, connect_args={"connect_timeout": 3})
    version = "unknown"
    try:
        with engine.connect() as conn:
            actual = conn.execute(text("SELECT current_database()")).scalar_one()
            print(f"pre-migration current_database(): {actual}")
            if actual != DEV_DATABASE:
                return _stop("migration connection is not workbench")
            versions = conn.execute(text("SELECT version_num FROM alembic_version")).scalars().all()
            print(f"pre-migration alembic_version: {versions}")
            if len(versions) != 1 or versions[0] not in EXPECTED_BY_VERSION:
                return _stop(f"unexpected alembic_version state: {versions}")
            version = versions[0]
            tables = set(
                conn.execute(
                    text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
                ).scalars()
            )
            print(f"pre-migration public tables ({len(tables)}): {sorted(tables)}")
            expected = EXPECTED_BY_VERSION[version]
            if tables != expected:
                unexpected = sorted(tables - expected)
                missing = sorted(expected - tables)
                return _stop(
                    f"pre-migration table set mismatch: unexpected={unexpected} missing={missing}"
                )
            if version == TARGET_REVISION:
                print(f"ALREADY COMPLETE: workbench is at {TARGET_REVISION}; no migration executed")
                return 0

            # The dedicated marker: exact boolean True, no database name.
            cfg.attributes["connection"] = conn
            cfg.attributes["mvp_cp_upgrade_workbench"] = True
            print(
                "executing: alembic upgrade head "
                f"(target=workbench, {version} -> {TARGET_REVISION})"
            )
            command.upgrade(cfg, "head")
            conn.commit()

            # Read-only post-verification on the same connection.
            post_db = conn.execute(text("SELECT current_database()")).scalar_one()
            post_versions = (
                conn.execute(text("SELECT version_num FROM alembic_version")).scalars().all()
            )
            post_tables = set(
                conn.execute(
                    text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
                ).scalars()
            )
            print(f"post-migration current_database(): {post_db}")
            print(f"post-migration alembic_version: {post_versions}")
            print(f"post-migration public tables ({len(post_tables)}): {sorted(post_tables)}")
            if post_db != DEV_DATABASE or post_versions != [TARGET_REVISION]:
                return _stop("post-migration verification failed")
            if post_tables != EXPECTED_BY_VERSION[TARGET_REVISION]:
                return _stop(
                    "post-migration table set mismatch: "
                    f"{sorted(post_tables ^ EXPECTED_BY_VERSION[TARGET_REVISION])}"
                )
    finally:
        engine.dispose()
    print(f"MVP-AR MIGRATION COMPLETE: workbench upgraded {version} -> {TARGET_REVISION}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
