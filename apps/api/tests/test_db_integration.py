"""Integration tests against a real PostgreSQL, using an ISOLATED test database.

Isolation mechanism:
- TEST_DATABASE_URL must point to a database different from DATABASE_URL.
- The test database is created on demand via the server's 'postgres' admin DB.
- Alembic and the app engine only ever connect to the test database here.
- If PostgreSQL is unreachable, tests are skipped with an explicit reason
  (unit tests remain fully offline and repeatable).
"""

from collections.abc import Iterator

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import OperationalError

from app.core.config import Settings
from app.core.db import build_engine
from app.main import create_app
from tests.conftest import API_ROOT
from tests.test_migration_0002 import P3_HEAD_VERSION

pytestmark = pytest.mark.integration


def _alembic_config(url: str) -> Config:
    cfg = Config(str(API_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(API_ROOT / "migrations"))
    cfg.set_main_option("sqlalchemy.url", url)
    return cfg


@pytest.fixture(scope="module")
def test_engine() -> Iterator[Engine]:
    settings = Settings()
    test_url = make_url(settings.test_database_url)
    dev_url = make_url(settings.database_url)
    assert test_url.database is not None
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
                # Database name comes from our own settings, not user input.
                conn.execute(text(f'CREATE DATABASE "{test_url.database}"'))
    except OperationalError:
        pytest.skip("PostgreSQL not reachable; integration tests skipped")
    finally:
        admin_engine.dispose()

    command.upgrade(_alembic_config(settings.test_database_url), "head")
    engine = build_engine(settings.test_database_url, settings.db_connect_timeout_seconds)
    yield engine
    engine.dispose()


def test_health_db_ok(test_engine: Engine) -> None:
    client = TestClient(create_app(engine=test_engine))
    resp = client.get("/api/v1/health/db")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok", "database": "ok"}


def test_alembic_upgrade_repeatable(test_engine: Engine) -> None:
    url = str(test_engine.url.render_as_string(hide_password=False))
    cfg = _alembic_config(url)
    command.upgrade(cfg, "head")  # second run must be a no-op, not an error
    with test_engine.connect() as conn:
        version = conn.execute(text("SELECT version_num FROM alembic_version")).scalar()
    # head at the current authorized head (P3 migrations 0007-0009 are now in the chain)
    assert version == P3_HEAD_VERSION


def test_integration_uses_test_database(test_engine: Engine) -> None:
    settings = Settings()
    assert test_engine.url.database == make_url(settings.test_database_url).database
    assert test_engine.url.database != make_url(settings.database_url).database
