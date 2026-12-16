"""Dedicated controlled T1.6b entry — `alembic upgrade head` on workbench ONLY.

Separately authorized by the Product Owner (T1.6b). This runner is the ONLY
place that sets config.attributes["t1_6b_upgrade_head"] = True, which lets
migrations/env.py switch its frozen target constant to "workbench" for an
INJECTED connection. The marker carries no database name; no expected-style
override exists. This entry exposes no downgrade / stamp / reset / schema
rebuild operation and accepts no CLI arguments.

Safety sequence (all on the SAME connection that runs the migration):
1. Settings URLs: DATABASE_URL must target workbench, TEST_DATABASE_URL must
   target workbench_test, and they must differ.
2. SELECT current_database() must return workbench.
3. alembic_version must be exactly ['0001']; ['0002'] means already complete
   (report and exit without migrating); anything else stops.
4. Structural sanity: public schema must contain only alembic_version
   (0001 is an empty baseline); unexpected tables stop the run.
5. env.py re-asserts current_database() on this connection before migrating.
6. upgrade head, commit, then READ-ONLY post-verification (database name,
   revision 0002, seven business tables). No DROP / TRUNCATE / data changes
   beyond the migration itself.

Run from apps/api:  .venv/Scripts/python.exe migrations/t1_6b_upgrade_head.py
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
P1_TABLES = {
    "jobs",
    "job_revisions",
    "runs",
    "jd_analyses",
    "requirements",
    "requirement_evidence",
    "idempotency_records",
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
    try:
        with engine.connect() as conn:
            actual = conn.execute(text("SELECT current_database()")).scalar_one()
            print(f"pre-migration current_database(): {actual}")
            if actual != DEV_DATABASE:
                return _stop("migration connection is not workbench")
            versions = conn.execute(
                text("SELECT version_num FROM alembic_version")
            ).scalars().all()
            print(f"pre-migration alembic_version: {versions}")
            if versions == ["0002"]:
                print("ALREADY COMPLETE: workbench is at 0002; no migration executed")
                return 0
            if versions != ["0001"]:
                return _stop(f"unexpected alembic_version state: {versions}")
            tables = set(
                conn.execute(
                    text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
                ).scalars()
            )
            print(f"pre-migration public tables: {sorted(tables)}")
            if not tables <= {"alembic_version"}:
                return _stop(f"unexpected pre-existing tables: {sorted(tables)}")

            # The dedicated marker: exact boolean True, no database name.
            cfg.attributes["connection"] = conn
            cfg.attributes["t1_6b_upgrade_head"] = True
            print("executing: alembic upgrade head (target=workbench, guarded)")
            command.upgrade(cfg, "head")
            conn.commit()

            # Read-only post-verification on the same connection.
            post_db = conn.execute(text("SELECT current_database()")).scalar_one()
            post_versions = conn.execute(
                text("SELECT version_num FROM alembic_version")
            ).scalars().all()
            post_tables = set(
                conn.execute(
                    text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
                ).scalars()
            )
            print(f"post-migration current_database(): {post_db}")
            print(f"post-migration alembic_version: {post_versions}")
            print(f"post-migration public tables: {sorted(post_tables)}")
            if post_db != DEV_DATABASE or post_versions != ["0002"]:
                return _stop("post-migration verification failed")
            if not P1_TABLES <= post_tables:
                return _stop(f"missing business tables: {sorted(P1_TABLES - post_tables)}")
    finally:
        engine.dispose()
    print("T1.6b MIGRATION COMPLETE: workbench upgraded 0001 -> 0002")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
