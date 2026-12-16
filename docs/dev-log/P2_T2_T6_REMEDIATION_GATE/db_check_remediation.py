"""Read-only final DB safety check for remediation (workbench_test only)."""
import sys
from pathlib import Path

API_ROOT = Path(__file__).resolve().parents[3] / "apps" / "api"
sys.path.insert(0, str(API_ROOT))

from sqlalchemy import create_engine, text  # noqa: E402
from sqlalchemy.engine import make_url  # noqa: E402
from app.core.config import get_settings  # noqa: E402

base = get_settings()
url = make_url(base.test_database_url)
assert url.database == "workbench_test", "must target workbench_test"
engine = create_engine(base.test_database_url, connect_args={"connect_timeout": 3})
with engine.connect() as conn:
    rev = conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one_or_none()
    tables_all = [r[0] for r in conn.execute(text(
        "SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename"
    ))]
    tables = [t for t in tables_all if t != "alembic_version"]
    activity = [tuple(r) for r in conn.execute(text(
        "SELECT datname, count(*) FROM pg_stat_activity WHERE datname IS NOT NULL GROUP BY datname ORDER BY datname"
    ))]
print(f"database={url.database}")
print(f"alembic_revision={rev}")
print(f"business_table_count={len(tables)}")
print("tables=" + ",".join(tables))
print("pg_stat_activity=" + ";".join(f"{name}:{count}" for name, count in activity))
engine.dispose()
