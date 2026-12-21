"""Alembic environment.

URL resolution order (unchanged from P0):
1. sqlalchemy.url already set on the Config (tests set the isolated test DB URL).
2. App settings (DATABASE_URL env var / root .env).

P1 (T1.3): target_metadata is bound to the ORM Base.metadata (entities are
imported for registration). An externally supplied connection may be passed
via config.attributes["connection"] (standard Alembic sharing pattern) so a
caller can assert current_database() on the SAME connection that actually
runs the migration — the database target guard required by P1_T1_PLAN §3.

P1 (T1.6a review, Issue 1): the database target guard is enforced HERE, at
the unified online-migration connection entry (_run_on_connection), for BOTH
the injected-connection path and the default engine_from_config path. The
allowed target is a frozen module constant (workbench_test for T1.3–T1.6a);
it is NOT caller-configurable — no config.attributes / expected parameter can
retarget it to the development database. A mismatch raises before any
migration runs.

P1 (T1.6b, separately authorized by the Product Owner): a dedicated controlled
entry may target the development database `workbench`, and ONLY that fixed
constant. It requires BOTH an injected connection AND the exact boolean marker
config.attributes["t1_6b_upgrade_head"] is True (set only by the dedicated
runner migrations/t1_6b_upgrade_head.py, which performs `upgrade head` only).
The marker carries no database name and cannot express any other target; the
default engine_from_config path ignores it entirely and stays workbench_test.
The guard still re-asserts current_database() on the actual migration
connection. No downgrade/stamp/reset/schema-rebuild entry is opened.

P2-T1 (final remediation Issue B, Product Owner authorized): the P2 project
entities are imported alongside the P1 jd entities so a STANDALONE Alembic
run registers all ten business tables on Base.metadata (previously the P2
tables were only registered when the application imported them). The
database target guard, connection injection, frozen targets and the T1.6b
dedicated entry are unchanged.

MVP Career Pack (CP-02, Product Owner authorized): a second dedicated
controlled entry (migrations/mvp_cp_upgrade_workbench.py) may upgrade the
development database `workbench` from its verified prior revision (0006..0009)
to head. It requires an injected connection AND the exact boolean marker
config.attributes["mvp_cp_upgrade_workbench"] is True; the marker carries no
database name and can only switch the frozen target to "workbench". The
default engine_from_config path ignores it and stays workbench_test-only.
"""

from alembic import context
from sqlalchemy import Connection, engine_from_config, pool, text

from app.core.config import get_settings
from app.domain.base import Base
from app.domain.career_pack import entities as career_pack_entities  # noqa: F401  (registers MVP CP table)
from app.domain.gap import entities as gap_entities  # noqa: F401  (registers M3 tables)
from app.domain.interview import entities as interview_entities  # noqa: F401  (registers MVP interview_practices table)
from app.domain.jd import entities  # noqa: F401  (registers tables on Base.metadata)
from app.domain.p2 import entities as p2_entities  # noqa: F401  (registers T3-T5 P2 tables)
from app.domain.profile import entities as profile_entities  # noqa: F401  (registers M1 tables)
from app.domain.project import entities as project_entities  # noqa: F401  (registers P2 tables)
from app.domain.resume import entities as resume_entities  # noqa: F401  (registers MVP resumes table)
from app.domain.skills import entities as skills_entities  # noqa: F401  (registers M2 tables)

config = context.config

if not config.get_main_option("sqlalchemy.url"):
    config.set_main_option("sqlalchemy.url", get_settings().database_url)

target_metadata = Base.metadata

# Frozen migration targets. Intentionally module constants, never read from
# config.attributes or any caller-supplied "expected" value (review Issue 1).
ALLOWED_MIGRATION_DATABASE = "workbench_test"
T1_6B_TARGET_DATABASE = "workbench"


class DatabaseTargetError(RuntimeError):
    """The migration connection is not the allowed target database."""


def _assert_migration_target(connection: Connection, allowed: str) -> None:
    """SELECT current_database() on the connection that will run the migration;
    fail fast on any mismatch, before configure/run_migrations. `allowed` is
    only ever one of the two frozen constants above."""
    actual = connection.execute(text("SELECT current_database()")).scalar_one()
    if actual != allowed:
        raise DatabaseTargetError(
            f"database target guard: expected {allowed!r}, "
            f"got {actual!r}; stopping before any migration"
        )


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(url=url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def _run_on_connection(connection: Connection, allowed: str) -> None:
    # Unified online entry for BOTH injected and default paths: the guard runs
    # on the SAME connection that actually executes the migration.
    _assert_migration_target(connection, allowed)
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    injected: Connection | None = config.attributes.get("connection", None)
    if injected is not None:
        # Caller owns this connection/transaction; env.py still re-asserts the
        # target on it (defense in depth, review Issue 1). The dedicated T1.6b
        # marker (exact boolean True) switches the frozen target to workbench;
        # any other value keeps the normal workbench_test target.
        t1_6b = config.attributes.get("t1_6b_upgrade_head") is True
        mvp_cp = config.attributes.get("mvp_cp_upgrade_workbench") is True
        allowed = T1_6B_TARGET_DATABASE if (t1_6b or mvp_cp) else ALLOWED_MIGRATION_DATABASE
        _run_on_connection(injected, allowed)
        return
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        # Default path: ALWAYS workbench_test; the T1.6b marker is ignored here.
        _run_on_connection(connection, ALLOWED_MIGRATION_DATABASE)


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
