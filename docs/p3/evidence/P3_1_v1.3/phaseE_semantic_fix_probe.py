"""Phase E 后端语义修复复核探针：经真实 HTTP 8000 + workbench_test 验证 G01-N07 与 G02-N07. 仅测试库。"""

from __future__ import annotations

import copy
import json
import sys
import uuid
from pathlib import Path

import httpx
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

ROOT = Path(r"D:/Project/AI Career Workbench")
sys.path.insert(0, str(ROOT / "apps" / "api"))

from app.core.config import Settings  # noqa: E402
from tests.test_p3_gap_api import (  # noqa: E402
    _confirm_gap,
    _create_active_mapping,
    _create_confirmed_profile,
    _generate_gap,
    _update_gap,
)
from tests.test_p3_profiles_api import _revision_body  # noqa: E402

BASE = "http://127.0.0.1:8000"
RESULTS: list[dict[str, object]] = []


def chk(name: str, cond: bool, detail: str = "") -> None:
    RESULTS.append({"check": name, "pass": bool(cond), "detail": detail})
    print(("PASS " if cond else "FAIL ") + name + ((" :: " + detail) if detail else ""), flush=True)


def main() -> None:
    s = Settings()
    u = make_url(s.test_database_url)
    assert u.database == "workbench_test", u.database
    eng = create_engine(s.test_database_url, connect_args={"connect_timeout": 3})
    with eng.connect() as conn:
        chk("current_database == workbench_test", conn.execute(text("select current_database()")).scalar_one() == "workbench_test")
    c = httpx.Client(base_url=BASE, timeout=120)

    # ---- Fix 1: career_profiles.get_revision_detail cross-revision ownership fail-closed ----
    with eng.connect() as conn:
        skill_id = str(conn.execute(text("select id from skill_catalog where status = 'active' order by id limit 1")).scalar_one())
    r = c.post("/api/v1/career-profiles", json={"title": "P3.1 阶段E 语义探针 跨修订"}, headers={"Idempotency-Key": str(uuid.uuid4())})
    chk("G01-N07 create profile 201", r.status_code == 201, str(r.status_code))
    pid = r.json()["id"]
    body = _revision_body(skill_ids=[skill_id])
    r1 = c.post(f"/api/v1/career-profiles/{pid}/revisions", json=body, headers={"Idempotency-Key": str(uuid.uuid4())})
    r2 = c.post(f"/api/v1/career-profiles/{pid}/revisions", json=body, headers={"Idempotency-Key": str(uuid.uuid4())})
    chk("G01-N07 create two revisions 201", r1.status_code == 201 and r2.status_code == 201, f"{r1.status_code},{r2.status_code}")
    rev1, rev2 = r1.json()["id"], r2.json()["id"]
    legal = c.get(f"/api/v1/career-profile-revisions/{rev1}")
    chk("G01-N07 legal GET revision detail 200", legal.status_code == 200, str(legal.status_code))
    with eng.connect() as conn:
        edu2 = conn.execute(text("select id from education_records where revision_id = :r limit 1"), {"r": uuid.UUID(rev2)}).scalar_one()
        old = conn.execute(text("select education_record_id from career_skill_evidence where revision_id = :r and evidence_kind = 'education_record' limit 1"), {"r": uuid.UUID(rev1)}).scalar_one_or_none()
    with eng.begin() as conn:
        n = conn.execute(text("update career_skill_evidence set education_record_id = :edu where revision_id = :r and evidence_kind = 'education_record'"), {"edu": edu2, "r": uuid.UUID(rev1)}).rowcount
    chk("G01-N07 dirty fixture applied", n >= 1, f"rows={n}")
    dirty = c.get(f"/api/v1/career-profile-revisions/{rev1}")
    try: db = dirty.json()
    except Exception: db = {}
    chk("G01-N07 dirty revision GET is 500 internal_error (fail closed)", dirty.status_code == 500 and db.get("code") == "internal_error", f"{dirty.status_code} {db.get('code')}")
    with eng.begin() as conn:
        conn.execute(text("update career_skill_evidence set education_record_id = :old where revision_id = :r and evidence_kind = 'education_record'"), {"old": old, "r": uuid.UUID(rev1)})
    restored = c.get(f"/api/v1/career-profile-revisions/{rev1}")
    chk("G01-N07 restore then GET 200 (legal path back)", restored.status_code == 200, str(restored.status_code))

    # ---- Fix 2: gap_analyses jd_analysis_content_digest recompute on confirm ----
    _pid2, rid2 = _create_confirmed_profile(c, eng)
    analysis_id, _set_id = _create_active_mapping(c, eng)
    g = _generate_gap(c, rid2, analysis_id)
    chk("G02-N07 generate gap 201", g.status_code == 201, str(g.status_code))
    gid = g.json()["id"]
    snap = c.get(f"/api/v1/gap-analyses/{gid}/snapshot").json()["input_snapshot_json"]
    m = copy.deepcopy(snap)
    m["jd"]["requirements"][0]["name"] = "tampered requirement"
    _update_gap(eng, gid, input_snapshot_json=m)
    bad = _confirm_gap(c, gid)
    try: bb = bad.json()
    except Exception: bb = {}
    chk("G02-N07 tampered snapshot confirm 422 analysis_integrity_error", bad.status_code == 422 and bb.get("code") == "analysis_integrity_error", f"{bad.status_code} {bb.get('code')}")
    _update_gap(eng, gid, input_snapshot_json=snap)
    ok = _confirm_gap(c, gid)
    chk("G02-N07 restore snapshot confirm 200 (legal path)", ok.status_code == 200, str(ok.status_code))

    print(json.dumps({"total": len(RESULTS), "failed": sum(1 for x in RESULTS if not x["pass"]), "results": RESULTS}, ensure_ascii=False))
    sys.exit(0 if all(x["pass"] for x in RESULTS) else 1)


if __name__ == "__main__":
    main()
