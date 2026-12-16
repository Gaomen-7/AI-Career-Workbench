"""Read-only delivery integrity verification for the P2-T2-T6 remediation round.

Compares: git HEAD/status change-set vs manifest vs patch file sets; patch sha256;
`git apply --stat` parseability; zip members sha256 vs workspace files; outer zip sha256.
Writes nothing except (when redirected by the caller) its stdout.
"""

import hashlib
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
GATE = Path(__file__).resolve().parent
MANIFEST = GATE / "RE_delivery_manifest.json"
COMPLETE = REPO / "P2_T2_T6_COMPLETE_diff.patch"
TARGETED = REPO / "P2_T2_T6_REMEDIATION_R1_diff.patch"
ZIP_PATH = REPO / "P2_T2_T6_Remediation_Submission_2026-12-16.zip"
ZIP_SHA = REPO / (ZIP_PATH.name + ".sha256")
ZIP_ROOT = "P2_T2_T6_Remediation_Submission_2026-12-16"
EXPECTED_HEAD = "cebe8d48dd5447a88b91a57680e25bf2ea3307b2"
FROZEN = [
    "docs/p2/API_CONTRACT_P2_V1_R2.3.md",
    "docs/DATABASE_SCHEMA_P2_T3_T5_PROPOSAL_R2.2.md",
]
# Files created after RE_delivery_manifest.json was generated (delivery build artifacts only).
POST_MANIFEST_ARTIFACTS = {
    "P2_T2_T6_Remediation_Submission_2026-12-16.zip",
    "P2_T2_T6_Remediation_Submission_2026-12-16.zip.sha256",
    "docs/dev-log/P2_T2_T6_REMEDIATION_GATE/RE_README_E2E.md",
    "docs/dev-log/P2_T2_T6_REMEDIATION_GATE/RE_build_zip.py",
    "docs/dev-log/P2_T2_T6_REMEDIATION_GATE/RE_delivery_verify.txt",
    "docs/dev-log/P2_T2_T6_REMEDIATION_GATE/verify_delivery.py",
}

failures: list[str] = []
checks = 0


def check(ok: bool, label: str, detail: str = "") -> None:
    global checks
    checks += 1
    print(f"[{'PASS' if ok else 'FAIL'}] {label}" + (f" :: {detail}" if detail else ""))
    if not ok:
        failures.append(label)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def git(*args: str) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True)


def patch_paths(patch: Path) -> list[str]:
    paths: list[str] = []
    for line in patch.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^diff --git a/(.+) b/(.+)$", line)
        if m:
            if m.group(1) != m.group(2):
                failures.append(f"patch path mismatch: {line}")
            paths.append(m.group(2))
    return paths


def main() -> int:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))

    # 1. Git baseline
    head = git("rev-parse", "HEAD").stdout.decode().strip()
    branch = git("branch", "--show-current").stdout.decode().strip()
    check(head == EXPECTED_HEAD, "git HEAD unchanged", f"HEAD={head} branch={branch}")
    status_proc = git("status", "--porcelain", "-z", "--untracked-files=all")
    records = status_proc.stdout.split(b"\x00")
    status_paths: list[str] = []
    i = 0
    while i < len(records):
        rec = records[i]
        if not rec:
            i += 1
            continue
        st = rec[:2].decode("ascii")
        status_paths.append(rec[3:].decode("utf-8"))
        if st[0] in ("R", "C"):
            i += 1
        i += 1
    known = set(manifest["complete_patch_paths"]) | {
        e["path"] for e in manifest["complete_excluded"]
    }
    drift = sorted(set(status_paths) - known)
    unexplained = [p for p in drift if p not in POST_MANIFEST_ARTIFACTS]
    check(
        not unexplained,
        "workspace drift since manifest is limited to post-manifest delivery artifacts",
        f"live={len(status_paths)} manifest={manifest['status_total']} drift={len(drift)} unexplained={unexplained}",
    )
    for p in drift:
        print(f"[INFO] post-manifest artifact: {p}")
    vanished = sorted(known - set(status_paths))
    check(not vanished, "no manifest-path disappeared from git status", f"vanished={vanished[:5]}")

    # 2. Patch path sets vs manifest and vs current change set
    comp_set = set(patch_paths(COMPLETE))
    targ_set = set(patch_paths(TARGETED))
    man_comp = set(manifest["complete_patch_paths"])
    man_targ = set(manifest["targeted_patch_paths"])
    check(comp_set == man_comp, "COMPLETE patch path set == manifest.complete_patch_paths",
          f"patch={len(comp_set)} manifest={len(man_comp)}")
    check(targ_set == man_targ, "REMEDIATION patch path set == manifest.targeted_patch_paths",
          f"patch={len(targ_set)} manifest={len(man_targ)}")
    print(f"[INFO] complete_paths_in_patch={len(comp_set)} targeted_paths_in_patch={len(targ_set)}")

    # 3. Patch hashes/bytes
    check(sha256_file(COMPLETE) == manifest["complete_sha256"],
          "COMPLETE patch sha256 == manifest", sha256_file(COMPLETE))
    check(COMPLETE.stat().st_size == manifest["complete_bytes"],
          "COMPLETE patch bytes == manifest", str(COMPLETE.stat().st_size))
    check(sha256_file(TARGETED) == manifest["targeted_sha256"],
          "REMEDIATION patch sha256 == manifest", sha256_file(TARGETED))
    check(TARGETED.stat().st_size == manifest["targeted_bytes"],
          "REMEDIATION patch bytes == manifest", str(TARGETED.stat().st_size))

    # 4. git apply --stat parseability
    for name, patch in (("COMPLETE", COMPLETE), ("REMEDIATION_R1", TARGETED)):
        proc = git("apply", "--stat", str(patch))
        out = proc.stdout.decode("utf-8", "replace").strip().splitlines()
        tail = out[-1] if out else ""
        check(proc.returncode == 0 and bool(out), f"git apply --stat {name}", tail or proc.stderr.decode().strip())

    # 5. Excluded artifacts exist and are not in patch sets
    excluded_paths = {e["path"] for e in manifest["complete_excluded"]}
    overlap = excluded_paths & comp_set
    check(not overlap, "excluded artifacts absent from COMPLETE patch", f"overlap={sorted(overlap)[:5]}")
    print(f"[INFO] excluded_count={len(excluded_paths)} status_total={manifest['status_total']}")

    # 6. Frozen contracts unchanged vs HEAD
    for rel in FROZEN:
        proc = git("diff", "--name-only", "HEAD", "--", rel)
        check(proc.returncode == 0 and proc.stdout.decode().strip() == "",
              f"frozen contract unchanged vs HEAD: {rel}")

    # 7. Zip outer sha256
    digest = sha256_file(ZIP_PATH)
    sha_line = ZIP_SHA.read_text(encoding="utf-8").strip()
    check(sha_line.startswith(digest), "outer .sha256 matches zip", f"{digest}")
    check(ZIP_SHA.stat().st_mtime >= ZIP_PATH.stat().st_mtime - 1, "sha256 file generated with zip")

    # 8. Zip member hashes vs workspace
    def resolve(member: str) -> Path | None:
        rel = member[len(ZIP_ROOT) + 1:] if member.startswith(ZIP_ROOT + "/") else member
        if rel == "README.md":
            return None  # embedded constant
        folder, _, fname = rel.partition("/")
        if folder == "01_diff":
            cands = [REPO / fname, GATE / fname]
        elif folder == "02_contracts":
            cands = [REPO / "docs" / "p2" / fname, REPO / "docs" / fname]
        elif folder in ("03_report", "04_p2_log"):
            cands = [REPO / "docs" / "dev-log" / fname]
        elif folder == "07_ui_screenshots":
            cands = [GATE / "screenshots" / fname]
        elif folder == "06_e2e":
            cands = [GATE / fname] if fname != "README.md" else [GATE / "RE_README_E2E.md"]
        elif folder in ("05_quality_gates", "08_database_safety", "09_git_status", "10_delivery_verification"):
            cands = [GATE / fname]
        else:
            cands = []
        for c in cands:
            if c.exists():
                return c
        return cands[0] if cands else None

    mismatch: list[str] = []
    missing: list[str] = []
    embedded = 0
    with zipfile.ZipFile(ZIP_PATH) as zf:
        names = zf.namelist()
        check(zf.testzip() is None, "zip CRC test (testzip)", f"members={len(names)}")
        for name in names:
            if name == ZIP_ROOT + "/README.md" or name.endswith("/"):
                embedded += 1
                continue
            target = resolve(name)
            if target is None or not target.exists():
                missing.append(name)
                continue
            zdata = zf.read(name)
            if sha256_bytes(zdata) != sha256_file(target):
                mismatch.append(name)
    check(not missing, "all zip members map to existing workspace files", f"missing={missing[:5]}")
    check(not mismatch, "zip member sha256 == workspace file sha256", f"mismatch={mismatch[:5]}")

    # 9. Manifest itself inside zip equals gate manifest
    with zipfile.ZipFile(ZIP_PATH) as zf:
        member = ZIP_ROOT + "/01_diff/RE_delivery_manifest.json"
        in_zip = zf.read(member)
    check(sha256_bytes(in_zip) == sha256_file(MANIFEST), "zip copy of manifest == workspace manifest")

    # 10. Headline log lines
    pytest_tail = (GATE / "RE_pytest.log").read_text(encoding="utf-8", errors="replace").strip().splitlines()[-1]
    check("514 passed" in pytest_tail and "failed" not in pytest_tail and "skipped" not in pytest_tail,
          "RE_pytest.log headline", pytest_tail)
    check(Path(REPO / "docs/dev-log/P2_T2_T6_FINAL_REPORT_R2.md").exists(), "report R2 exists",
          "docs/dev-log/P2_T2_T6_FINAL_REPORT_R2.md")

    print(f"SUMMARY checks={checks} failures={len(failures)}")
    if failures:
        print("FAILED: " + "; ".join(failures))
        return 1
    print("DELIVERY_VERIFY_ALL_PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())