"""Shared helpers/evidence recorder for D05 ID-level acceptance nodes (workbench_test only)."""

from __future__ import annotations

import json
import os
import platform
import re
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
EVIDENCE_DIR = ROOT / "docs" / "p3" / "evidence" / "P3_1_v1.2" / "id_logs"
ID_RE = re.compile(r"test_d05_(g\d\d)_([pnbci])(\d\d)_")
KIND = {"p": "P", "n": "N", "b": "B", "c": "C", "i": "I"}
_STATE: dict[str, Any] = {"data": {}, "env": {}}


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


def record_db_env(engine: Engine) -> None:
    with engine.connect() as conn:
        _STATE["env"] = {
            "current_database": conn.execute(text("SELECT current_database()")).scalar_one(),
            "server_version": conn.execute(text("SHOW server_version")).scalar_one(),
        }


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


def make_d05_evidence(request: Any) -> Any:
    node = request.node.name
    d05_id = d05_id_from_node(node)
    _STATE["data"] = {}
    started = datetime.now(UTC)
    try:
        yield
    finally:
        rep = getattr(request.node, "rep_call", None) or getattr(request.node, "rep_setup", None)
        outcome = "PASS" if (rep is not None and rep.passed) else "FAIL"
        error = None if outcome == "PASS" else str(getattr(rep, "longrepr", "unknown"))[:3000]
        EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
        group = d05_id.split("-")[2].lower()
        rec = {
            "d05_id": d05_id,
            "node": node,
            "test_file": f"apps/api/tests/{Path(request.path).name}",
            "result": outcome,
            "exit_code": 0 if outcome == "PASS" else 1,
            "started_at": started.isoformat(),
            "finished_at": datetime.now(UTC).isoformat(),
            "environment": {
                **(_STATE["env"] or {}),
                "python": platform.python_version(),
                "pytest": pytest.__version__,
                "workbench_test_only": True,
            },
            "error": error,
            "data": _STATE["data"],
        }
        with (EVIDENCE_DIR / f"{group}.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")
        _STATE["data"] = {}
