"""Shared helpers/evidence recorder for D05 ID-level acceptance nodes (workbench_test only).

Recorder v2.1 (2026-12-21 final closure):
- Default: never writes to a delivered archive. Without D05_EVIDENCE_DIR the
  record goes to pytest's own session temp directory only.
- A persistent run needs D05_EVIDENCE_DIR (a fresh directory outside the frozen
  P3_1_v1.1..v1.4 archive roots) plus a matching D05_RUN_ID marker and a unique
  D05_ATTEMPT_ID. Existing directories are refused; the same process may append
  further nodes to the same run.
- A node is registered in pytest_runtest_setup before any fixture setup starts,
  so setup failures are recorded. The DB engine is bound to the current node's
  module fixture and cleared per node; offline nodes never inherit a previous
  node's engine.
- The node verdict is finalised by pytest_runtest_logfinish after the complete
  setup/call/teardown protocol; raw phase outcomes are preserved and teardown
  failures are never masked by skips or DB probe failures.
- Code identity is a content digest over the canonical source set (git tracked
  files + untracked apps/ sources and lock files); the worktree status hash is
  registered separately and never treated as a content hash.
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import subprocess
import sys
import tempfile
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from app.core.config import Settings
from app.main import create_app

ROOT = Path(__file__).resolve().parents[3]
FROZEN_EVIDENCE_DIRS = (
    ROOT / "docs" / "p3" / "evidence" / "P3_1_v1.1",
    ROOT / "docs" / "p3" / "evidence" / "P3_1_v1.2",
    ROOT / "docs" / "p3" / "evidence" / "P3_1_v1.3",
    ROOT / "docs" / "p3" / "evidence" / "P3_1_v1.4",
)
ID_RE = re.compile(r"test_d05_(g\d\d)_([pnbci])(\d\d)_")
KIND = {"p": "P", "n": "N", "b": "B", "c": "C", "i": "I"}
_STATE: dict[str, Any] = {"data": {}, "env": None}
_GUARD: dict[str, Any] = {"checked": set(), "code_identity": None}
_PENDING: dict[str, dict[str, Any]] = {}
_LAST_ENGINE: dict[str, Any] = {"engine": None}
_CURRENT: dict[str, Any] = {"item": None}
_MODULE_ENGINES: dict[str, Any] = {}
_NODE_ENGINES: dict[str, Any] = {}
_SKIP_DIRS = {
    "__pycache__",
    ".venv",
    "node_modules",
    "pytest-of-admin",
    ".mypy_cache",
    ".ruff_cache",
}
_LOCK_NAMES = {
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
    "uv.lock",
    "requirements.lock",
    "requirements.txt",
}


def d05_id_from_node(node: str) -> str:
    m = ID_RE.match(node)
    assert m, f"not a D05 acceptance node: {node}"
    return f"T-D05-{m.group(1).upper()}-{KIND[m.group(2)]}{m.group(3)}"


def note(*args: Any) -> None:
    if len(args) == 2 and isinstance(args[0], str):
        _STATE["data"][args[0]] = args[1]
    else:
        _STATE["data"].setdefault("notes", []).append(list(args))


def note_many(**values: Any) -> None:
    _STATE["data"].update(values)


def _read_db_env(engine: Engine) -> dict[str, Any]:
    with engine.connect() as conn:
        return {
            "current_database": conn.execute(text("SELECT current_database()")).scalar_one(),
            "server_version": conn.execute(text("SHOW server_version")).scalar_one(),
        }


def _module_key(item: Any) -> str:
    module = getattr(item, "module", None)
    path = getattr(module, "__file__", None) or str(getattr(item, "path", ""))
    return str(path)


def record_db_env(engine: Engine) -> None:
    info = _read_db_env(engine)
    if info["current_database"] != "workbench_test":
        raise RuntimeError(f"workbench_test only, got {info['current_database']!r}")
    _STATE["env"] = info
    _LAST_ENGINE["engine"] = engine
    item = _CURRENT.get("item")
    if item is not None:
        _MODULE_ENGINES[_module_key(item)] = engine
        _NODE_ENGINES[getattr(item, "nodeid", "")] = engine


def db_scalar(engine: Engine, sql: str, **params: Any) -> Any:
    with engine.connect() as conn:
        return conn.execute(text(sql), params).scalar_one_or_none()


def db_row(engine: Engine, sql: str, **params: Any) -> Any:
    with engine.connect() as conn:
        return conn.execute(text(sql), params).first()


def db_exec(engine: Engine, sql: str, **params: Any) -> None:
    with engine.begin() as conn:
        conn.execute(text(sql), params)


def d05_client(engine: Engine, owner: str) -> TestClient:
    settings = Settings(_env_file=None, p3_owner_id=owner)
    return TestClient(create_app(settings=settings, engine=engine))


def new_key() -> str:
    return str(uuid.uuid4())


def rpc(resp: Any) -> dict[str, Any]:
    try:
        return resp.json()
    except Exception:
        return {"raw": resp.text}


def expect_error(resp: Any, status: int, code: str) -> dict[str, Any]:
    assert resp.status_code == status, (resp.status_code, resp.text)
    body = rpc(resp)
    assert set(body) <= {"code", "message", "request_id", "details"}, body
    assert body["code"] == code, body
    assert isinstance(body.get("message"), str) and body["message"]
    assert isinstance(body.get("request_id"), str) and body["request_id"]
    return body


def assert_no_keys(obj: Any, forbidden: tuple[str, ...] = ("owner_id", "created_by")) -> None:
    if isinstance(obj, dict):
        for key, value in obj.items():
            assert key not in forbidden, key
            assert_no_keys(value, forbidden)
    elif isinstance(obj, list):
        for item in obj:
            assert_no_keys(item, forbidden)


def _git(args: list[str]) -> bytes:
    try:
        proc = subprocess.run(["git", *args], cwd=str(ROOT), capture_output=True, check=False)
    except OSError:
        return b""
    return proc.stdout if proc.returncode == 0 else b""


def _digest_of_paths(paths: list[str]) -> str:
    """Content digest over a sorted path list; path + full SHA-256 per file."""
    digest = hashlib.sha256()
    for rel in sorted(paths):
        p = Path(rel)
        if not p.is_absolute():
            p = ROOT / rel
        try:
            data = p.read_bytes()
        except OSError:
            data = b""
        digest.update(str(rel).replace("\\", "/").encode("utf-8"))
        digest.update(b"\0")
        digest.update(hashlib.sha256(data).hexdigest().encode("ascii"))
        digest.update(b"\n")
    return digest.hexdigest()


def _canonical_paths() -> list[str]:
    tracked = [p for p in _git(["ls-files", "-z"]).decode("utf-8", "replace").split("\0") if p]
    untracked = [
        p
        for p in _git(["ls-files", "-z", "--others", "--exclude-standard"])
        .decode("utf-8", "replace")
        .split("\0")
        if p
    ]
    selected: set[str] = set(tracked)
    for rel in untracked:
        parts = Path(rel).parts
        if any(part in _SKIP_DIRS for part in parts) or rel.endswith(".pyc"):
            continue
        if rel.startswith("apps/") or Path(rel).name in _LOCK_NAMES:
            selected.add(rel)
    return sorted(selected)


def code_identity(fresh: bool = False) -> dict[str, Any]:
    """Content-based code identity: full HEAD + canonical content snapshot digest."""
    if not fresh:
        cached = _GUARD.get("code_identity")
        if cached is not None:
            return dict(cached)
    head = _git(["rev-parse", "HEAD"]).strip().decode("utf-8", "replace")
    branch = _git(["branch", "--show-current"]).strip().decode("utf-8", "replace")
    status = _git(["status", "--porcelain"]).decode("utf-8", "replace")
    tracked = sorted(
        p for p in _git(["ls-files", "-z"]).decode("utf-8", "replace").split("\0") if p
    )
    canonical = _canonical_paths()
    info = {
        "schema": "p3.1-code-identity-v2",
        "head": head,
        "branch": branch,
        "tracked_file_count": len(tracked),
        "tracked_snapshot_sha256": _digest_of_paths(tracked),
        "canonical_file_count": len(canonical),
        "canonical_snapshot_sha256": _digest_of_paths(canonical),
        "canonical_scope": (
            "git ls-files + untracked apps/ source files + lock files (content SHA-256)"
        ),
        "worktree_dirty": bool(status.strip()),
        "worktree_status_sha256": hashlib.sha256(status.encode("utf-8")).hexdigest(),
    }
    _GUARD["code_identity"] = info
    return dict(info)


def _code_identity_manifest() -> dict[str, Any]:
    files = []
    for rel in _canonical_paths():
        p = ROOT / rel
        try:
            data = p.read_bytes()
        except OSError:
            data = b""
        files.append(
            {"path": rel, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
        )
    return {
        "schema": "p3.1-code-identity-files-v1",
        "head": _git(["rev-parse", "HEAD"]).strip().decode("utf-8", "replace"),
        "canonical_file_count": len(files),
        "canonical_snapshot_sha256": _digest_of_paths([f["path"] for f in files]),
        "files": files,
    }


def _temp_base(request: Any = None) -> Path:
    if request is not None:
        try:
            return Path(request.config._tmp_path_factory.getbasetemp())
        except Exception:
            pass
    return Path(tempfile.gettempdir()) / f"d05-evidence-temp-{os.getpid()}"


def resolve_evidence_target(request: Any = None) -> tuple[Path, str, str]:
    """Return (evidence_dir, run_id, mode); mode is persistent or temporary."""
    raw = os.environ.get("D05_EVIDENCE_DIR", "").strip()
    if raw:
        path = Path(raw).resolve()
        for frozen in FROZEN_EVIDENCE_DIRS:
            if path == frozen or frozen in path.parents:
                raise RuntimeError(f"D05_EVIDENCE_DIR points into frozen archive: {path}")
        run_id = os.environ.get("D05_RUN_ID", "").strip()
        if not run_id:
            raise RuntimeError("D05_EVIDENCE_DIR requires an explicit D05_RUN_ID")
        attempt_id = os.environ.get("D05_ATTEMPT_ID", "").strip() or "1"
        key = str(path)
        if key not in _GUARD["checked"]:
            if path.exists():
                raise RuntimeError(
                    f"evidence dir already exists (fresh directory required): {path}"
                )
            path.mkdir(parents=True, exist_ok=False)
            marker = path / "_run_id.txt"
            marker.write_text(run_id, encoding="utf-8")
            (path / "_attempt_id.txt").write_text(attempt_id, encoding="utf-8")
            _GUARD["checked"].add(key)
            _write_session_manifest(path, run_id, "persistent", attempt_id)
        return path, run_id, "persistent"
    default_run = os.environ.get("D05_RUN_ID", "").strip() or "local-temp-unspecified"
    return _temp_base(request) / "d05-evidence-default", default_run, "temporary"


def display_path(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return path.resolve().as_posix()


def evidence_path_for(evidence_dir: Path, group: str, d05_id: str) -> str:
    return f"{display_path(evidence_dir)}/{group}.jsonl#{d05_id}"


def _write_session_manifest(
    path: Path, run_id: str, mode: str, attempt_id: str = "1"
) -> None:
    session_path = path / "_session.json"
    if session_path.exists():
        return
    path.mkdir(parents=True, exist_ok=True)
    session = {
        "schema_version": "2.1",
        "run_id": run_id,
        "attempt_id": attempt_id,
        "mode": mode,
        "evidence_dir": str(path),
        "started_at": datetime.now(UTC).isoformat(),
        "pid": os.getpid(),
        "argv": sys.argv,
        "cwd": os.getcwd(),
        "python": platform.python_version(),
        "pytest": pytest.__version__,
        "code_identity": code_identity(fresh=True),
        "code_identity_files": "_code_identity_files.json",
    }
    session_path.write_text(
        json.dumps(session, ensure_ascii=False, default=str, indent=2), encoding="utf-8"
    )
    (path / "_code_identity_files.json").write_text(
        json.dumps(_code_identity_manifest(), ensure_ascii=False, indent=2), encoding="utf-8"
    )


def finalize_session() -> None:
    """After the session, verify code identity is unchanged and record it."""
    raw = os.environ.get("D05_EVIDENCE_DIR", "").strip()
    if not raw:
        return
    path = Path(raw).resolve()
    session_path = path / "_session.json"
    if not session_path.exists():
        return
    session = json.loads(session_path.read_text(encoding="utf-8"))
    before = session.get("code_identity", {})
    after = code_identity(fresh=True)
    session["code_identity_end"] = after
    session["code_identity_consistent"] = (
        before.get("canonical_snapshot_sha256") == after.get("canonical_snapshot_sha256")
        and before.get("head") == after.get("head")
    )
    session["finished_at"] = datetime.now(UTC).isoformat()
    session_path.write_text(
        json.dumps(session, ensure_ascii=False, default=str, indent=2), encoding="utf-8"
    )


def _phase_outcome(rep: Any) -> str:
    if rep is None:
        return "missing"
    if getattr(rep, "failed", False):
        return "failed"
    if getattr(rep, "skipped", False):
        return "skipped"
    if getattr(rep, "passed", False):
        return "passed"
    return "unknown"


def classify_node_outcome(item: Any) -> tuple[str, str, str]:
    """Map pytest setup/call/teardown reports to (pytest_outcome, ledger_state, phase)."""
    rep_setup = getattr(item, "rep_setup", None)
    rep_call = getattr(item, "rep_call", None)
    rep_teardown = getattr(item, "rep_teardown", None)
    if rep_setup is not None and bool(getattr(rep_setup, "failed", False)):
        return "SETUP_ERROR", "BLOCKED", "setup"
    if rep_setup is not None and bool(getattr(rep_setup, "skipped", False)):
        return "SKIP", "NOT RUN", "setup"
    if rep_call is not None and bool(getattr(rep_call, "failed", False)):
        return "FAIL", "FAIL", "call"
    if rep_teardown is not None and bool(getattr(rep_teardown, "failed", False)):
        return "TEARDOWN_FAIL", "FAIL", "teardown"
    if rep_call is not None and bool(getattr(rep_call, "skipped", False)):
        return "SKIP", "NOT RUN", "call"
    if rep_call is None:
        return "NOT_RUN", "NOT RUN", "setup"
    if rep_call is not None and bool(getattr(rep_call, "passed", False)):
        return "PASS", "PASS", "call"
    return "NOT_RUN", "NOT RUN", "unknown"


def _node_environment(item: Any = None) -> dict[str, Any]:
    base: dict[str, Any] = {"python": platform.python_version(), "pytest": pytest.__version__}
    engine = None
    if item is not None and not bool(getattr(getattr(item, "rep_setup", None), "failed", False)):
        engine = _NODE_ENGINES.get(getattr(item, "nodeid", "")) or _MODULE_ENGINES.get(
            _module_key(item)
        )
    if engine is None:
        return {
            **base,
            "mode": "offline",
            "current_database": None,
            "server_version": None,
            "workbench_test_only": False,
        }
    try:
        info = _read_db_env(engine)
    except Exception as exc:
        return {**base, "mode": "error", "error": str(exc)[:500], "workbench_test_only": False}
    return {
        **base,
        **info,
        "mode": "db",
        "workbench_test_only": info["current_database"] == "workbench_test",
    }


def register_node(item: Any) -> None:
    """Register a D05 evidence node before fixture setup starts."""
    node = getattr(item, "name", "")
    if not ID_RE.match(node):
        return
    if item.nodeid in _PENDING:
        return
    _CURRENT["item"] = item
    reset_node_state()
    started = datetime.now(UTC)
    evidence_dir, run_id, mode = resolve_evidence_target(item)
    attempt_id = os.environ.get("D05_ATTEMPT_ID", "").strip() or "1"
    _write_session_manifest(evidence_dir, run_id, mode, attempt_id)
    _PENDING[item.nodeid] = {
        "item": item,
        "d05_id": d05_id_from_node(node),
        "node": node,
        "test_file": f"apps/api/tests/{Path(str(item.path)).name}",
        "started_at": started.isoformat(),
        "evidence_dir": evidence_dir,
        "run_id": run_id,
        "attempt_id": attempt_id,
        "mode": mode,
    }


def flush_d05_evidence(nodeid: str) -> None:
    """Finalise one D05 node record after setup/call/teardown (called by logfinish hook)."""
    pending = _PENDING.pop(nodeid, None)
    if pending is None:
        return
    item = pending["item"]
    pytest_outcome, ledger_state, phase = classify_node_outcome(item)
    environment = _node_environment(item)
    phase_reports = {
        "setup": _phase_outcome(getattr(item, "rep_setup", None)),
        "call": _phase_outcome(getattr(item, "rep_call", None)),
        "teardown": _phase_outcome(getattr(item, "rep_teardown", None)),
    }
    error = None
    skip_reason = None
    report_name = {"setup": "rep_setup", "call": "rep_call", "teardown": "rep_teardown"}.get(phase)
    rep = getattr(item, report_name, None) if report_name else None
    if ledger_state != "PASS":
        error = str(getattr(rep, "longrepr", "unknown"))[:3000] if rep is not None else "unknown"
    if pytest_outcome == "SKIP":
        skip_reason = str(getattr(rep, "longrepr", "skipped"))[:500]
    if environment.get("mode") == "error":
        if ledger_state != "FAIL":
            ledger_state = "BLOCKED"
        db_error = str(environment.get("error", "db environment error"))
        error = (str(error or "") + " | " + db_error)[:3000]
    group = pending["d05_id"].split("-")[2].lower()
    evidence_dir: Path = pending["evidence_dir"]
    record = {
        "schema_version": "2.1",
        "run_id": pending["run_id"],
        "attempt_id": pending["attempt_id"],
        "d05_id": pending["d05_id"],
        "node": pending["node"],
        "nodeid": nodeid,
        "test_file": pending["test_file"],
        "result": ledger_state,
        "pytest_outcome": pytest_outcome,
        "pytest_phase": phase,
        "phase_reports": phase_reports,
        "exit_code": None,
        "started_at": pending["started_at"],
        "finished_at": datetime.now(UTC).isoformat(),
        "environment": environment,
        "code_identity": code_identity(),
        "evidence_paths": [
            evidence_path_for(evidence_dir, group, pending["d05_id"]),
            f"{display_path(evidence_dir)}/_session.json",
        ],
        "error": error,
        "skip_reason": skip_reason,
        "data": dict(_STATE["data"] or {}),
    }
    evidence_dir.mkdir(parents=True, exist_ok=True)
    with (evidence_dir / f"{group}.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")
    _STATE["data"] = {}


def reset_node_state() -> None:
    """Clear per-node state so no environment or data leaks across nodes."""
    _STATE["data"] = {}
    _STATE["env"] = None
    _LAST_ENGINE["engine"] = None
    item = _CURRENT.get("item")
    if item is not None:
        _NODE_ENGINES.pop(getattr(item, "nodeid", ""), None)


def make_d05_evidence(request: Any) -> Any:
    node = request.node.name
    d05_id = d05_id_from_node(node)
    if request.node.nodeid not in _PENDING:
        register_node(request.node)
    started = datetime.now(UTC)
    evidence_dir, run_id, mode = resolve_evidence_target(request)
    attempt_id = os.environ.get("D05_ATTEMPT_ID", "").strip() or "1"
    _write_session_manifest(evidence_dir, run_id, mode, attempt_id)
    pending = _PENDING.get(request.node.nodeid)
    if pending is None:
        _PENDING[request.node.nodeid] = {
            "item": request.node,
            "d05_id": d05_id,
            "node": node,
            "test_file": f"apps/api/tests/{Path(request.path).name}",
            "started_at": started.isoformat(),
            "evidence_dir": evidence_dir,
            "run_id": run_id,
            "attempt_id": attempt_id,
            "mode": mode,
        }
    yield
