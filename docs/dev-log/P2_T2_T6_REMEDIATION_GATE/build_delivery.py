"""Build remediation diffs (complete vs HEAD, targeted vs pre-fix baseline) and manifests."""

import difflib
import hashlib
import json
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
GATE = Path(__file__).resolve().parent
COMPLETE_PATCH = REPO / "P2_T2_T6_COMPLETE_diff.patch"
TARGET_PATCH = REPO / "P2_T2_T6_REMEDIATION_R1_diff.patch"
MANIFEST = GATE / "RE_delivery_manifest.json"


def _git_status_paths() -> list[tuple[str, str]]:
    out = subprocess.run(
        ["git", "status", "--porcelain", "-z", "--untracked-files=all"],
        cwd=REPO,
        capture_output=True,
        check=True,
    ).stdout
    records = out.split(b"\x00")
    result: list[tuple[str, str]] = []
    i = 0
    while i < len(records):
        rec = records[i]
        if not rec:
            i += 1
            continue
        status = rec[:2].decode("ascii")
        path = rec[3:].decode("utf-8")
        if status[0] in ("R", "C"):
            i += 1
        result.append((status, path))
        i += 1
    return result


def _excluded(path: str) -> bool:
    if path.startswith(".scratch/"):
        return True
    if "/" not in path and (
        path.endswith(".zip") or path.endswith(".zip.sha256") or path.endswith(".patch")
    ):
        return True
    if path.startswith("docs/dev-log/P2_T2_T6_REMEDIATION_GATE/") and (
        path.rsplit("/", 1)[-1].startswith("RE_")
        or "/screenshots/" in path
        or path.endswith("/e2e_ids.json")
    ):
        return True
    if path.startswith("docs/dev-log/P2_T2_T6_GATE/") and (
        "/screenshots/" in path
        or path.endswith("/e2e_ids.json")
        or path.endswith("/FINAL_db_check.txt")
        or path.endswith("/FINAL_git_status.txt")
    ):
        return True
    return path.startswith("docs/dev-log/P2_R23_GATE/") and path.endswith(".txt")


def _head_file(path: str) -> bytes | None:
    proc = subprocess.run(
        ["git", "show", f"HEAD:{path}"], cwd=REPO, capture_output=True
    )
    if proc.returncode != 0:
        return None
    return proc.stdout


def _make_diff(path: str, old: bytes | None, new: bytes | None) -> str:
    if new is None:
        raise ValueError(f"unexpected deletion in change set: {path}")
    if old is not None and old == new:
        return ""
    if (old is not None and b"\x00" in old[:8000]) or b"\x00" in new[:8000]:
        raise ValueError(f"binary file in text diff: {path}")
    old_text = "" if old is None else old.decode("utf-8")
    new_text = new.decode("utf-8")
    old_lines = old_text.splitlines(keepends=True) if old is not None else []
    new_lines = new_text.splitlines(keepends=True)
    ud = list(
        difflib.unified_diff(
            old_lines,
            new_lines,
            fromfile="/dev/null" if old is None else f"a/{path}",
            tofile=f"b/{path}",
            n=3,
        )
    )
    if not ud:
        return ""
    parts = [f"diff --git a/{path} b/{path}\n"]
    if old is None:
        parts.append("new file mode 100644\n")
    for line in ud:
        if line.endswith("\n"):
            parts.append(line)
        else:
            parts.append(line + "\n")
            parts.append("\\ No newline at end of file\n")
    return "".join(parts)


def build_complete() -> list[str]:
    status = _git_status_paths()
    selected: list[tuple[str, str]] = []
    excluded: list[tuple[str, str]] = []
    for st, path in status:
        if _excluded(path):
            excluded.append((st, path))
        else:
            selected.append((st, path))
    selected.sort(key=lambda item: item[1])
    chunks: list[str] = []
    paths: list[str] = []
    for st, path in selected:
        full = REPO / path
        new = full.read_bytes()
        old = None if st == "??" else _head_file(path)
        diff = _make_diff(path, old, new)
        if diff:
            chunks.append(diff)
            paths.append(path)
    COMPLETE_PATCH.write_text("".join(chunks), encoding="utf-8", newline="\n")
    manifest = {
        "complete_patch": COMPLETE_PATCH.name,
        "complete_patch_paths": paths,
        "complete_excluded": [
            {"status": st, "path": path, "reason": _exclusion_reason(path)}
            for st, path in sorted(excluded, key=lambda item: item[1])
        ],
        "status_total": len(status),
    }
    return manifest


def _exclusion_reason(path: str) -> str:
    if path.startswith(".scratch/"):
        return "workspace scratch handoff notes"
    if "/" not in path:
        return "root submission artifact (zip/sha256/patch)"
    if "REMEDIATION_GATE" in path:
        return "remediation gate evidence output (logs/screenshots/ids; included in submission zip)"
    if "P2_T2_T6_GATE" in path:
        return "prior gate evidence output (included in prior submission zip)"
    return "prior gate evidence output"


def build_targeted() -> dict[str, object]:
    baseline = REPO / ".pytest_cache" / "remediation_baseline"
    mapping = [
        ("app", "apps/api/app"),
        ("tests", "apps/api/tests"),
        ("migrations", "apps/api/migrations"),
        ("web_src", "apps/web/src"),
    ]
    pairs: list[tuple[str, Path | None, Path]] = []
    for base_name, repo_prefix in mapping:
        base_root = baseline / base_name
        curr_root = REPO / repo_prefix
        rels: set[Path] = set()
        for root in (base_root, curr_root):
            if root.exists():
                for p in root.rglob("*"):
                    if p.is_file() and "__pycache__" not in p.parts:
                        rels.add(p.relative_to(root))
        for rel in sorted(rels):
            old = (base_root / rel) if (base_root / rel).exists() else None
            new = curr_root / rel
            if not new.exists():
                raise ValueError(f"file deleted in targeted set: {repo_prefix}/{rel}")
            pairs.append((f"{repo_prefix}/{rel.as_posix()}", old, new))
    log_md = baseline / "docs" / "dev-log" / "P2_LOG.md"
    pairs.append(
        ("docs/dev-log/P2_LOG.md", log_md if log_md.exists() else None, REPO / "docs/dev-log/P2_LOG.md")
    )
    extras = [
        REPO / "docs/dev-log/P2_T2_T6_FINAL_REPORT_R2.md",
        REPO / "docs/dev-log/P2_T2_T6_REMEDIATION_GATE/db_check_remediation.py",
        REPO / "docs/dev-log/P2_T2_T6_REMEDIATION_GATE/e2e_seed.py",
        REPO / "docs/dev-log/P2_T2_T6_REMEDIATION_GATE/e2e_server.py",
        REPO / "docs/dev-log/P2_T2_T6_REMEDIATION_GATE/run_remediation_e2e.ps1",
        REPO / "docs/dev-log/P2_T2_T6_REMEDIATION_GATE/ui_e2e_dom_screens.mjs",
        REPO / "docs/dev-log/P2_T2_T6_REMEDIATION_GATE/ui_e2e_interactions.mjs",
        REPO / "docs/dev-log/P2_T2_T6_REMEDIATION_GATE/ui_e2e_writes.mjs",
    ]
    for p in extras:
        pairs.append((p.relative_to(REPO).as_posix(), None, p))
    chunks: list[str] = []
    paths: list[str] = []
    for relpath, old_path, new_path in pairs:
        old = old_path.read_bytes() if old_path is not None else None
        new = new_path.read_bytes()
        diff = _make_diff(relpath, old, new)
        if diff:
            chunks.append(diff)
            paths.append(relpath)
    TARGET_PATCH.write_text("".join(chunks), encoding="utf-8", newline="\n")
    return {
        "targeted_patch": TARGET_PATCH.name,
        "targeted_patch_paths": paths,
        "targeted_sha256": hashlib.sha256(TARGET_PATCH.read_bytes()).hexdigest(),
    }


def main() -> None:
    manifest_a = build_complete()
    manifest_b = build_targeted()
    manifest = {**manifest_a, **manifest_b}
    manifest["complete_sha256"] = hashlib.sha256(COMPLETE_PATCH.read_bytes()).hexdigest()
    manifest["complete_bytes"] = COMPLETE_PATCH.stat().st_size
    manifest["targeted_bytes"] = TARGET_PATCH.stat().st_size
    MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        f"complete: {len(manifest['complete_patch_paths'])} files, "
        f"{manifest['complete_bytes']} bytes; excluded={len(manifest['complete_excluded'])}; "
        f"targeted: {len(manifest['targeted_patch_paths'])} files, "
        f"{manifest['targeted_bytes']} bytes"
    )
    for p in manifest["targeted_patch_paths"]:
        print("T", p)


if __name__ == "__main__":
    main()
