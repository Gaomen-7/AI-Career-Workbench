"""Controlled seed import for the normal development database `workbench`.

Runs the existing versioned, idempotent SeedCatalogService.import_seed against
Settings().database_url after verifying the connection targets `workbench`.
The seed import is idempotent by seed version: re-running reports the same
package replay and writes no duplicate skills. No CLI arguments, no arbitrary
database override, no fake business data.

Run from apps/api:  .venv\\Scripts\\python.exe scripts/seed_skill_catalog.py
"""

import sys
from pathlib import Path

API_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(API_ROOT))

from sqlalchemy import create_engine, text  # noqa: E402
from sqlalchemy.engine import make_url  # noqa: E402

from app.core.config import Settings  # noqa: E402
from app.services.skill_catalog import SeedCatalogService  # noqa: E402

DEV_DATABASE = "workbench"


def main() -> int:
    settings = Settings()
    url = make_url(settings.database_url)
    if url.database != DEV_DATABASE:
        print("STOP: DATABASE_URL does not target workbench")
        return 1
    engine = create_engine(settings.database_url, connect_args={"connect_timeout": 3})
    try:
        with engine.begin() as conn:
            actual = conn.execute(text("SELECT current_database()")).scalar_one()
            if actual != DEV_DATABASE:
                print("STOP: seed connection is not workbench")
                return 1
        from sqlalchemy.orm import Session

        with Session(engine) as session:
            with session.begin():
                status, report = SeedCatalogService.import_seed(session)
                count = session.execute(text("SELECT count(*) FROM skill_catalog")).scalar_one()
        print(f"seed import status={status} report={report} skill_catalog_count={count}")
    finally:
        engine.dispose()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
