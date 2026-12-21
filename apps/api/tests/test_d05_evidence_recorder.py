"""Self-tests for the D05 evidence recorder v2.1 (no database, no archive writes)."""

from __future__ import annotations

import re
from pathlib import Path
from types import SimpleNamespace

import pytest

from tests import d05_support


def _rep(outcome: str) -> SimpleNamespace:
    return SimpleNamespace(
        outcome=outcome,
        passed=outcome == "passed",
        failed=outcome == "failed",
        skipped=outcome == "skipped",
        longrepr="boom" if outcome == "failed" else None,
    )


def test_default_target_is_temporary_and_outside_archive(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("D05_EVIDENCE_DIR", raising=False)
    monkeypatch.delenv("D05_RUN_ID", raising=False)
    path, run_id, mode = d05_support.resolve_evidence_target(None)
    assert mode == "temporary"
    assert "P3_1_v1.3" not in path.as_posix()
    assert run_id == "local-temp-unspecified"


def test_persistent_target_requires_explicit_run_id(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("D05_EVIDENCE_DIR", str(tmp_path / "new-run"))
    monkeypatch.delenv("D05_RUN_ID", raising=False)
    with pytest.raises(RuntimeError):
        d05_support.resolve_evidence_target(None)


def test_persistent_target_rejects_frozen_archive(monkeypatch: pytest.MonkeyPatch) -> None:
    frozen = d05_support.FROZEN_EVIDENCE_DIRS[2] / "id_logs"
    monkeypatch.setenv("D05_EVIDENCE_DIR", str(frozen))
    monkeypatch.setenv("D05_RUN_ID", "should-not-write")
    with pytest.raises(RuntimeError):
        d05_support.resolve_evidence_target(None)


def test_fresh_persistent_dir_and_actual_evidence_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = tmp_path / "fresh-run-1"
    monkeypatch.setenv("D05_EVIDENCE_DIR", str(target))
    monkeypatch.setenv("D05_RUN_ID", "P3.1-v1.4-SELFTEST-01")
    path, run_id, mode = d05_support.resolve_evidence_target(None)
    assert mode == "persistent" and run_id == "P3.1-v1.4-SELFTEST-01"
    assert path == target.resolve()
    shown = d05_support.evidence_path_for(path, "g01", "T-D05-G01-P01")
    assert shown.endswith("/fresh-run-1/g01.jsonl#T-D05-G01-P01")
    assert path == target.resolve()


def test_outcome_mapping_covers_all_phases() -> None:
    passed = SimpleNamespace(
        rep_setup=_rep("passed"), rep_call=_rep("passed"), rep_teardown=_rep("passed")
    )
    assert d05_support.classify_node_outcome(passed) == ("PASS", "PASS", "call")

    call_failed = SimpleNamespace(
        rep_setup=_rep("passed"), rep_call=_rep("failed"), rep_teardown=_rep("passed")
    )
    assert d05_support.classify_node_outcome(call_failed) == ("FAIL", "FAIL", "call")

    teardown_failed = SimpleNamespace(
        rep_setup=_rep("passed"), rep_call=_rep("passed"), rep_teardown=_rep("failed")
    )
    assert d05_support.classify_node_outcome(teardown_failed) == (
        "TEARDOWN_FAIL",
        "FAIL",
        "teardown",
    )

    skipped = SimpleNamespace(
        rep_setup=_rep("passed"), rep_call=_rep("skipped"), rep_teardown=_rep("passed")
    )
    assert d05_support.classify_node_outcome(skipped) == ("SKIP", "NOT RUN", "call")

    setup_failed = SimpleNamespace(rep_setup=_rep("failed"), rep_call=None, rep_teardown=None)
    assert d05_support.classify_node_outcome(setup_failed) == ("SETUP_ERROR", "BLOCKED", "setup")


def test_environment_state_does_not_leak_between_nodes() -> None:
    d05_support._STATE["env"] = {"current_database": "workbench_test"}
    d05_support._STATE["data"] = {"stale": True}
    d05_support.reset_node_state()
    assert d05_support._STATE["env"] is None
    assert d05_support._STATE["data"] == {}


def test_code_identity_has_full_head_and_stable_snapshot_digest() -> None:
    ident = d05_support.code_identity()
    assert re.fullmatch(r"[0-9a-f]{40}", ident["head"])
    assert re.fullmatch(r"[0-9a-f]{64}", ident["tracked_snapshot_sha256"])
    assert ident["tracked_file_count"] > 0


def test_evidence_path_is_not_hardcoded_to_v13() -> None:
    shown = d05_support.evidence_path_for(
        d05_support.ROOT / "docs" / "p3" / "evidence" / "P3_1_v1.4" / "id_logs",
        "g01",
        "T-D05-G01-P01",
    )
    assert "P3_1_v1.3" not in shown
    assert shown == "docs/p3/evidence/P3_1_v1.4/id_logs/g01.jsonl#T-D05-G01-P01"


# ---------------------------------------------------------------------------
# v2.1 boundary tests (真实 hook / 边界)
# ---------------------------------------------------------------------------

import json  # noqa: E402
import os  # noqa: E402
import subprocess  # noqa: E402
import sys  # noqa: E402

API_ROOT = Path(__file__).resolve().parents[1]

_PROBE_CONFTEST = """\
import pytest

from tests.d05_support import flush_d05_evidence, register_node


@pytest.hookimpl(hookwrapper=True, tryfirst=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    setattr(item, f"rep_{rep.when}", rep)
    return None


@pytest.hookimpl(tryfirst=True)
def pytest_runtest_setup(item):
    register_node(item)


def pytest_runtest_logfinish(nodeid, location):
    flush_d05_evidence(nodeid)
"""

_PROBE_DB = """\
from tests.d05_support import record_db_env


class _Res:
    def __init__(self, value):
        self._value = value

    def scalar_one(self):
        return self._value


class _Conn:
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def execute(self, sql, *a, **k):
        s = str(sql)
        if "current_database" in s:
            return _Res("workbench_test")
        return _Res("17.12")


class _Engine:
    def connect(self):
        return _Conn()


def test_d05_g01_p01_db_bound():
    record_db_env(_Engine())
    assert True


def test_d05_g01_p02_db_bound_next():
    record_db_env(_Engine())
    assert True
"""

_PROBE_OFFLINE = """\


def test_d05_g02_p01_offline():
    assert True
"""

_PROBE_BOUNDARY = """\
import pytest


@pytest.fixture
def bad_setup():
    raise RuntimeError("setup boom")


@pytest.fixture
def bad_teardown():
    yield
    raise RuntimeError("teardown boom")


def test_d05_g01_n01_setup_fail(bad_setup):
    assert True


def test_d05_g01_n02_skip_plus_teardown_fail(bad_teardown):
    pytest.skip("skip me")


def test_d05_g01_p03_simple_pass():
    assert True
"""


def _probe_run(tmp_path: Path, files: dict[str, str], tag: str):
    work = tmp_path / f"work-{tag}"
    work.mkdir()
    (work / "conftest.py").write_text(_PROBE_CONFTEST, encoding="utf-8")
    for name, body in files.items():
        (work / name).write_text(body, encoding="utf-8")
    ev = tmp_path / f"evidence-{tag}"
    env = dict(os.environ)
    env.update(
        {
            "D05_EVIDENCE_DIR": str(ev),
            "D05_RUN_ID": f"P3.1-v1.5-SELFTEST-{tag}",
            "D05_ATTEMPT_ID": "1",
            "PYTHONPATH": str(API_ROOT),
        }
    )
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "-p",
            "no:cacheprovider",
            str(work),
            f"--rootdir={tmp_path}",
            f"--confcutdir={tmp_path}",
            f"--basetemp={tmp_path / ('bt-' + tag)}",
        ],
        cwd=API_ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=180,
    )
    records = []
    for f in sorted(ev.glob("*.jsonl")):
        records.extend(json.loads(line) for line in f.read_text(encoding="utf-8").splitlines())
    return proc, records, ev


def test_hook_boundary_setup_fail_and_skip_teardown(tmp_path: Path) -> None:
    proc, records, ev = _probe_run(tmp_path, {"test_d05_g01_probe.py": _PROBE_BOUNDARY}, "boundary")
    assert proc.returncode == 1, proc.stdout[-2000:]
    by_id = {r["d05_id"]: r for r in records}
    setup = by_id["T-D05-G01-N01"]
    assert setup["pytest_outcome"] == "SETUP_ERROR" and setup["result"] == "BLOCKED"
    assert setup["phase_reports"]["setup"] == "failed"
    teardown = by_id["T-D05-G01-N02"]
    assert teardown["pytest_outcome"] == "TEARDOWN_FAIL" and teardown["result"] == "FAIL"
    assert teardown["phase_reports"] == {"setup": "passed", "call": "skipped", "teardown": "failed"}
    passed = by_id["T-D05-G01-P03"]
    assert passed["result"] == "PASS" and passed["phase_reports"]["call"] == "passed"
    assert all(r["evidence_paths"][0].split("#")[0].endswith("g01.jsonl") for r in records)


def test_hook_boundary_db_to_offline_cross_node(tmp_path: Path) -> None:
    proc, records, _ = _probe_run(
        tmp_path,
        {"test_d05_g01_probe.py": _PROBE_DB, "test_d05_g02_probe.py": _PROBE_OFFLINE},
        "dbtooffline",
    )
    assert proc.returncode == 0, proc.stdout[-2000:]
    by_id = {r["d05_id"]: r for r in records}
    assert by_id["T-D05-G01-P01"]["environment"]["mode"] == "db"
    assert by_id["T-D05-G01-P02"]["environment"]["mode"] == "db"
    assert by_id["T-D05-G02-P01"]["environment"]["mode"] == "offline"
    assert by_id["T-D05-G02-P01"]["environment"]["current_database"] is None


def test_hook_boundary_same_session_multinode_append(tmp_path: Path) -> None:
    proc, records, ev = _probe_run(tmp_path, {"test_d05_g01_probe.py": _PROBE_BOUNDARY}, "append")
    assert proc.returncode == 1
    assert len(records) == 3
    lines = (ev / "g01.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 3
    assert len({r["d05_id"] for r in records}) == 3


def test_resolve_evidence_target_refuses_existing_dir_reuse(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    existing = tmp_path / "existing-evidence"
    existing.mkdir()
    monkeypatch.setenv("D05_EVIDENCE_DIR", str(existing))
    monkeypatch.setenv("D05_RUN_ID", "P3.1-v1.5-REUSE-01")
    with pytest.raises(RuntimeError):
        d05_support.resolve_evidence_target(None)


def test_resolve_evidence_target_permits_same_process_append(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fresh = tmp_path / "fresh-process-run"
    monkeypatch.setenv("D05_EVIDENCE_DIR", str(fresh))
    monkeypatch.setenv("D05_RUN_ID", "P3.1-v1.5-APPEND-01")
    first = d05_support.resolve_evidence_target(None)
    second = d05_support.resolve_evidence_target(None)
    assert first == second and first[2] == "persistent"


def test_code_identity_v2_canonical_fields() -> None:
    ident = d05_support.code_identity()
    assert ident["schema"] == "p3.1-code-identity-v2"
    assert re.fullmatch(r"[0-9a-f]{64}", ident["canonical_snapshot_sha256"])
    assert ident["canonical_file_count"] >= ident["tracked_file_count"]
    assert "canonical_scope" in ident


def test_digest_changes_when_source_changes(tmp_path: Path) -> None:
    a = tmp_path / "a.py"
    a.write_text("x = 1\n", encoding="utf-8")
    d1 = d05_support._digest_of_paths([str(a)])
    a.write_text("x = 2\n", encoding="utf-8")
    d2 = d05_support._digest_of_paths([str(a)])
    assert d1 != d2
