"""API test-suite pytest configuration (AR-01 environment hardening).

On Windows, when pytest collects a path outside the project root (for example
the system TEMP directory), it walks every parent up to the drive root and
scans ``C:\\Documents and Settings`` — a legacy junction that raises
``PermissionError`` for unprivileged users. Keeping the temp root inside the
repository (below the project root, git-ignored) keeps collection confined to
this project and stops tests that call ``tempfile`` directly from writing
artifacts into the source tree.

Each pytest invocation gets its own ``run-<id>`` directory, so a previous
run's leftover files can never block the next run. An explicit ``--basetemp``
or the ``ACW_PYTEST_TEMPROOT`` environment variable still takes precedence.
"""

from __future__ import annotations

import os
import tempfile
import uuid
from pathlib import Path

import pytest

API_ROOT = Path(__file__).resolve().parent
DEFAULT_TEMPROOT = API_ROOT / ".pytest-tmp"


def pytest_configure(config: pytest.Config) -> None:
    override = os.environ.get("ACW_PYTEST_TEMPROOT", "").strip()
    root = Path(override) if override else DEFAULT_TEMPROOT
    root.mkdir(parents=True, exist_ok=True)
    run_dir = root / f"run-{uuid.uuid4().hex[:12]}"
    tmp_dir = run_dir / "tmp"
    tmp_dir.mkdir(parents=True)
    if config.option.basetemp is None:
        config.option.basetemp = str(run_dir / "basetemp")
    os.environ["TMP"] = str(tmp_dir)
    os.environ["TEMP"] = str(tmp_dir)
    # Point tempfile at the run directory directly so it never probes candidate
    # directories (probing in a read-only/detached temp root can leave zero-byte
    # ``tmp*`` files behind when the sandbox blocks unlink).
    tempfile.tempdir = str(tmp_dir)