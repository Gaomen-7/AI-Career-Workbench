"""P2-T6 E2E API server launcher (workbench_test ONLY; never workbench).

Loads deployment settings from the root .env via Settings, asserts the test
database name, overrides workspace/upload roots from ACW_E2E_WS/ACW_E2E_UPLOADS,
and serves the real FastAPI app on 127.0.0.1:8000.
"""

import os
import sys
from pathlib import Path

API_ROOT = Path(__file__).resolve().parents[3] / "apps" / "api"
sys.path.insert(0, str(API_ROOT))

from sqlalchemy.engine import make_url  # noqa: E402
import uvicorn  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.core.db import build_engine  # noqa: E402
from app.main import create_app  # noqa: E402


def main() -> None:
    base = get_settings()
    test_url = make_url(base.test_database_url)
    assert test_url.database == "workbench_test", "E2E must target workbench_test"
    workspace = os.environ["ACW_E2E_WS"]
    uploads = os.environ["ACW_E2E_UPLOADS"]
    settings = base.model_copy(
        update={"p2_workspace_root": workspace, "p2_upload_root": uploads}
    )
    engine = build_engine(base.test_database_url, base.db_connect_timeout_seconds)
    app = create_app(settings=settings, engine=engine)
    print(f"E2E API starting: database={test_url.database} workspace={workspace}", flush=True)
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="info")


if __name__ == "__main__":
    main()
