"""Shared fixtures.

Unit tests run fully offline against an unreachable database URL.
Integration tests (marker: integration) use an isolated test database and
never touch the development database.
"""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app

API_ROOT = Path(__file__).resolve().parents[1]

# Port 1 on loopback: connection refused immediately, no real DB involved.
UNREACHABLE_DB_URL = "postgresql+psycopg://u:p@127.0.0.1:1/none"


@pytest.fixture()
def unit_settings() -> Settings:
    return Settings(
        _env_file=None,
        database_url=UNREACHABLE_DB_URL,
        db_connect_timeout_seconds=1,
    )


@pytest.fixture()
def client(unit_settings: Settings) -> TestClient:
    return TestClient(create_app(settings=unit_settings))


@pytest.hookimpl(hookwrapper=True, tryfirst=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo[object]) -> object:
    """Stash each phase report on the item so autouse evidence fixtures can read the outcome."""
    outcome = yield
    rep = outcome.get_result()
    setattr(item, f"rep_{rep.when}", rep)
    return None