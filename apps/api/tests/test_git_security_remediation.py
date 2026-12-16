"""P2-T2 Security Remediation tests (architecture review blockers A/B + §2.4).

Blocker A: REAL subprocess over-output/timeout tests prove streaming hard caps
and process-tree cleanup (a synthetic fixed-executable stand-in writes controlled
stdout/stderr volumes; no imported repository code is involved).
Blocker B: REAL temporary repositories with external alternates, object-store
junctions, recursive alternates and external config includes prove rejection
BEFORE any external object read.
§2.4: negative timestamps, tree/parent/blob SHA gates, object-type gates,
metadata length limits, executable lifetime cache, discover scan caps/error
semantics, absolute deployment config caps.
"""

import os
import shutil
import subprocess
import sys
import time
from collections.abc import Iterator
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.providers.git import adapter as adapter_module
from app.providers.git.adapter import (
    BOUNDARY_UNVERIFIABLE,
    CONFIG_INCLUDE_OUTSIDE_WORKSPACE,
    GIT_TIMEOUT,
    METADATA_TOO_LONG,
    OBJECT_CORRUPT,
    OBJECT_SHA_INVALID,
    OBJECT_STORE_OUTSIDE_WORKSPACE,
    OBJECT_TYPE_INVALID,
    OUTPUT_LIMIT_EXCEEDED,
    STDERR_LIMIT_EXCEEDED,
    GitAdapterError,
    GitReadAdapter,
)
from app.services import git_import
from tests.test_git_import_integration import _git, _make_repo


@pytest.fixture(autouse=True)
def _clear_executable_cache() -> Iterator[None]:
    adapter_module._resolve_executable.cache_clear()
    yield
    adapter_module._resolve_executable.cache_clear()


@pytest.fixture
def workspace(tmp_path: Path) -> Iterator[Path]:
    root = tmp_path / "workspace"
    root.mkdir()
    yield root


def _adapter(**kwargs: object) -> GitReadAdapter:
    exe = shutil.which("git")
    assert exe is not None
    return GitReadAdapter(executable=exe, **kwargs)  # type: ignore[arg-type]


def _settings(root: Path, **overrides: object) -> Settings:
    return Settings(p2_workspace_root=str(root), **overrides)  # type: ignore[arg-type]


def _write_alternates(repo: Path, target_objects: Path) -> None:
    """Git alternates: LF line endings + posix path (CRLF/backslash combos
    make git warn or fail; the adapter parser tolerates both, fixtures use
    the canonical clean form)."""
    info = repo / ".git" / "objects" / "info"
    info.mkdir(exist_ok=True)
    with open(info / "alternates", "w", encoding="utf-8", newline="") as handle:
        handle.write(target_objects.as_posix() + "\n")


# ===========================================================================
# Blocker A — real subprocess streaming caps + process-tree cleanup
# ===========================================================================


def _fake_git_executable(
    tmp_path: Path, *, out: int = 0, err: int = 0, sleep: float = 0
) -> str:
    """Synthetic fixed executable (test infrastructure, NOT repository code):
    a .bat wrapper launching a python script that writes controlled volumes.
    R2.1: parameters are baked into the script — the adapter's allowlist
    environment passes NO custom variables through."""
    script = tmp_path / "fake_git.py"
    script.write_text(
        "import sys, time\n"
        f"time.sleep({sleep!r})\n"
        f"sys.stdout.buffer.write(b'x' * {out})\n"
        "sys.stdout.buffer.flush()\n"
        f"sys.stderr.buffer.write(b'y' * {err})\n"
        "sys.stderr.buffer.flush()\n",
        encoding="utf-8",
    )
    bat = tmp_path / "fake_git.bat"
    bat.write_text(f'@echo off\r\n"{sys.executable}" "{script}" %*\r\n', encoding="ascii")
    return str(bat)


@pytest.mark.skipif(os.name != "nt", reason="bat wrapper is Windows-specific")
def test_real_stdout_over_limit_kills_early(tmp_path: Path) -> None:
    exe = _fake_git_executable(tmp_path, out=2 * 1024 * 1024)
    adapter = GitReadAdapter(executable=exe, max_output_bytes=64 * 1024, timeout_seconds=15)
    started = time.monotonic()
    with pytest.raises(GitAdapterError) as exc:
        adapter._run(tmp_path, ["cat-file", "-t", "a" * 40])
    assert exc.value.code == OUTPUT_LIMIT_EXCEEDED
    # Killed mid-stream at 64 KiB — not after buffering the full 2 MiB.
    assert time.monotonic() - started < 5


@pytest.mark.skipif(os.name != "nt", reason="bat wrapper is Windows-specific")
def test_real_stderr_over_limit_kills_early(tmp_path: Path) -> None:
    exe = _fake_git_executable(tmp_path, err=2 * 1024 * 1024)
    adapter = GitReadAdapter(executable=exe, max_stderr_bytes=64 * 1024, timeout_seconds=15)
    started = time.monotonic()
    with pytest.raises(GitAdapterError) as exc:
        adapter._run(tmp_path, ["cat-file", "-t", "a" * 40])
    assert exc.value.code == STDERR_LIMIT_EXCEEDED
    assert time.monotonic() - started < 5


@pytest.mark.skipif(os.name != "nt", reason="bat wrapper is Windows-specific")
def test_real_timeout_kills_process_tree(tmp_path: Path) -> None:
    exe = _fake_git_executable(tmp_path, sleep=30)
    adapter = GitReadAdapter(executable=exe, timeout_seconds=0.5)
    started = time.monotonic()
    with pytest.raises(GitAdapterError) as exc:
        adapter._run(tmp_path, ["cat-file", "-t", "a" * 40])
    assert exc.value.code == GIT_TIMEOUT
    # The bat spawns a python child sleeping 30s; tree kill must return fast.
    assert time.monotonic() - started < 5


@pytest.mark.skipif(os.name != "nt", reason="bat wrapper is Windows-specific")
def test_real_small_output_passes(tmp_path: Path) -> None:
    exe = _fake_git_executable(tmp_path, out=10)
    adapter = GitReadAdapter(executable=exe, timeout_seconds=15)
    assert adapter._run(tmp_path, ["cat-file", "-t", "a" * 40]) == b"x" * 10


# ===========================================================================
# Blocker B — object store / alternates / config include boundary proofs
# ===========================================================================


def test_external_alternates_rejected_before_read(workspace: Path, tmp_path: Path) -> None:
    repo, sha = _make_repo(workspace, "demo")
    outside, _sha2 = _make_repo(tmp_path / "outside", "ext")
    _write_alternates(repo, outside / ".git" / "objects")
    with pytest.raises(GitAdapterError) as exc:
        git_import.inspect_commit(_settings(workspace), str(repo), sha)
    assert exc.value.code == OBJECT_STORE_OUTSIDE_WORKSPACE


def test_internal_alternates_allowed_and_functional(workspace: Path) -> None:
    repo_a, _sha_a = _make_repo(workspace, "alpha")
    repo_b, sha_b = _make_repo(workspace, "beta")
    _write_alternates(repo_a, repo_b / ".git" / "objects")
    adapter = _adapter()
    adapter.verify_repository_layout(repo_a, workspace.resolve())
    # sha_b exists ONLY in beta's store — readable through the proven alternate.
    assert adapter.resolve_commit(repo_a, sha_b) == sha_b


def test_recursive_alternates_inside_allowed(workspace: Path) -> None:
    repo_a, _ = _make_repo(workspace, "alpha")
    repo_b, _ = _make_repo(workspace, "beta")
    repo_c, sha_c = _make_repo(workspace, "gamma")
    for repo, target in ((repo_a, repo_b), (repo_b, repo_c)):
        _write_alternates(repo, target / ".git" / "objects")
    adapter = _adapter()
    adapter.verify_repository_layout(repo_a, workspace.resolve())
    assert adapter.resolve_commit(repo_a, sha_c) == sha_c


def test_recursive_alternates_external_rejected(workspace: Path, tmp_path: Path) -> None:
    repo_a, _ = _make_repo(workspace, "alpha")
    repo_b, _ = _make_repo(workspace, "beta")
    outside, _ = _make_repo(tmp_path / "outside", "ext")
    for repo, target in ((repo_a, repo_b), (repo_b, outside)):
        _write_alternates(repo, target / ".git" / "objects")
    with pytest.raises(GitAdapterError) as exc:
        _adapter().verify_repository_layout(repo_a, workspace.resolve())
    assert exc.value.code == OBJECT_STORE_OUTSIDE_WORKSPACE


def test_alternates_cycle_terminates(workspace: Path) -> None:
    repo_a, _ = _make_repo(workspace, "alpha")
    repo_b, _ = _make_repo(workspace, "beta")
    for repo, target in ((repo_a, repo_b), (repo_b, repo_a)):
        _write_alternates(repo, target / ".git" / "objects")
    _adapter().verify_repository_layout(repo_a, workspace.resolve())  # must not hang


@pytest.mark.parametrize("line", ["https://evil.example/objects", '"C:\\quoted path\\objects"'])
def test_alternates_url_or_quoted_rejected(workspace: Path, line: str) -> None:
    repo, _ = _make_repo(workspace, "demo")
    info = repo / ".git" / "objects" / "info"
    info.mkdir(exist_ok=True)
    with open(info / "alternates", "w", encoding="utf-8", newline="") as handle:
        handle.write(line + "\n")
    with pytest.raises(GitAdapterError) as exc:
        _adapter().verify_repository_layout(repo, workspace.resolve())
    assert exc.value.code == BOUNDARY_UNVERIFIABLE


def test_objects_junction_escape_rejected(workspace: Path, tmp_path: Path) -> None:
    import _winapi

    repo, sha = _make_repo(workspace, "demo")
    outside_objects = tmp_path / "outside-objects"
    shutil.move(str(repo / ".git" / "objects"), str(outside_objects))
    _winapi.CreateJunction(str(outside_objects), str(repo / ".git" / "objects"))
    with pytest.raises(GitAdapterError) as exc:
        git_import.inspect_commit(_settings(workspace), str(repo), sha)
    assert exc.value.code == OBJECT_STORE_OUTSIDE_WORKSPACE


def test_objects_pack_junction_escape_rejected(workspace: Path, tmp_path: Path) -> None:
    import _winapi

    repo, _ = _make_repo(workspace, "demo")
    pack = repo / ".git" / "objects" / "pack"
    outside_pack = tmp_path / "outside-pack"
    shutil.move(str(pack), str(outside_pack))
    _winapi.CreateJunction(str(outside_pack), str(pack))
    with pytest.raises(GitAdapterError) as exc:
        _adapter().verify_repository_layout(repo, workspace.resolve())
    assert exc.value.code == OBJECT_STORE_OUTSIDE_WORKSPACE


def test_config_include_outside_rejected_before_read(workspace: Path, tmp_path: Path) -> None:
    repo, sha = _make_repo(workspace, "demo")
    outside_inc = tmp_path / "evil.inc"
    outside_inc.write_text("[core]\n\tpager = evil\n", encoding="utf-8")
    config = repo / ".git" / "config"
    config.write_text(
        config.read_text(encoding="utf-8") + f'[include]\n\tpath = {outside_inc.as_posix()}\n',
        encoding="utf-8",
    )
    with pytest.raises(GitAdapterError) as exc:
        git_import.inspect_commit(_settings(workspace), str(repo), sha)
    assert exc.value.code == CONFIG_INCLUDE_OUTSIDE_WORKSPACE


def test_config_includeif_rejected(workspace: Path) -> None:
    repo, _ = _make_repo(workspace, "demo")
    config = repo / ".git" / "config"
    config.write_text(
        config.read_text(encoding="utf-8") + '[includeIf "gitdir:foo"]\n\tpath = bar\n',
        encoding="utf-8",
    )
    with pytest.raises(GitAdapterError) as exc:
        _adapter().verify_repository_layout(repo, workspace.resolve())
    assert exc.value.code == BOUNDARY_UNVERIFIABLE


def test_config_include_inside_allowed(workspace: Path) -> None:
    repo, sha = _make_repo(workspace, "demo")
    inside_inc = workspace / "benign.inc"
    inside_inc.write_text("[core]\n\trepositoryformatversion = 0\n", encoding="utf-8")
    config = repo / ".git" / "config"
    config.write_text(
        config.read_text(encoding="utf-8") + f'[include]\n\tpath = {inside_inc.as_posix()}\n',
        encoding="utf-8",
    )
    meta = git_import.inspect_commit(_settings(workspace), str(repo), sha)
    assert meta.commit_sha == sha


# ===========================================================================
# §2.4 — SHA gates, object-type gates, negative timestamps, length limits
# ===========================================================================


def test_blob_and_tree_sha_gates(workspace: Path) -> None:
    repo, sha = _make_repo(workspace, "demo")
    adapter = _adapter()
    meta = adapter.read_commit_metadata(repo, sha)
    with pytest.raises(GitAdapterError) as exc:
        adapter.blob_size(repo, "not-a-sha")
    assert exc.value.code == OBJECT_SHA_INVALID
    with pytest.raises(GitAdapterError) as exc:
        adapter.read_file_content(repo, "A" * 40)
    assert exc.value.code == OBJECT_SHA_INVALID
    with pytest.raises(GitAdapterError) as exc:
        adapter.list_tree_entries(repo, "z" * 40)
    assert exc.value.code == OBJECT_SHA_INVALID
    with pytest.raises(GitAdapterError) as exc:
        adapter.list_tree_entries(repo, sha)  # commit, not tree
    assert exc.value.code == OBJECT_TYPE_INVALID
    with pytest.raises(GitAdapterError) as exc:
        adapter.read_file_content(repo, meta.tree_sha)  # tree, not blob
    assert exc.value.code == OBJECT_TYPE_INVALID


def _commit_raw(
    *,
    tree: str = "a" * 40,
    parents: tuple[str, ...] = (),
    ts: str = "1700000000",
    name: str = "Ada Example",
    email: str = "ada@example.test",
    encoding: str | None = None,
) -> bytes:
    lines = [f"tree {tree}", *[f"parent {p}" for p in parents]]
    lines.append(f"author {name} <{email}> {ts} +0800")
    lines.append(f"committer {name} <{email}> {ts} +0800")
    if encoding is not None:
        lines.append(f"encoding {encoding}")
    return ("\n".join(lines) + "\n\nmessage\n").encode("utf-8")


def _fake_commit_adapter(monkeypatch: pytest.MonkeyPatch, raw: bytes) -> GitReadAdapter:
    adapter = _adapter()

    def _fake_run(repo: Path, args: list[str]) -> bytes:
        return b"commit\n" if args[:2] == ["cat-file", "-t"] else raw

    monkeypatch.setattr(adapter, "_run", _fake_run)
    return adapter


def test_negative_timestamp_accepted(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    adapter = _fake_commit_adapter(monkeypatch, _commit_raw(ts="-100"))
    meta = adapter.read_commit_metadata(tmp_path, "c" * 40)
    assert meta.author_timestamp == -100
    assert meta.committer_timestamp == -100


@pytest.mark.parametrize(
    ("kwargs", "code"),
    [
        ({"tree": "xyz"}, OBJECT_CORRUPT),
        ({"parents": ("xyz",)}, OBJECT_CORRUPT),
        ({"name": "n" * 501}, METADATA_TOO_LONG),
        ({"email": "e" * 321}, METADATA_TOO_LONG),
        ({"encoding": "x" * 51}, METADATA_TOO_LONG),
    ],
)
def test_commit_field_gates(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, kwargs: dict[str, object], code: str
) -> None:
    adapter = _fake_commit_adapter(monkeypatch, _commit_raw(**kwargs))  # type: ignore[arg-type]
    with pytest.raises(GitAdapterError) as exc:
        adapter.read_commit_metadata(tmp_path, "c" * 40)
    assert exc.value.code == code


def test_nested_directory_tree_manifest(workspace: Path) -> None:
    repo, sha = _make_repo(workspace, "demo")
    deep = repo / "a" / "b"
    deep.mkdir(parents=True)
    (deep / "c.txt").write_text("c\n", encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "deep")
    sha2 = _git(repo, "rev-parse", "HEAD")
    meta = _adapter().read_commit_metadata(repo, sha2)
    entries = _adapter().list_tree_entries(repo, meta.tree_sha)
    by_path = {e.path_display: e for e in entries}
    assert by_path["a"].mode == "040000"
    assert by_path["a/b"].mode == "040000"
    assert by_path["a/b/c.txt"].mode == "100644"
    assert sha != sha2


# ===========================================================================
# §2.4 — discover scan caps / error semantics; executable lifetime
# ===========================================================================


def test_discover_directory_cap(workspace: Path) -> None:
    _make_repo(workspace, "alpha")
    _make_repo(workspace, "beta")
    result = git_import.discover_repositories(_settings(workspace, p2_discover_max_directories=1))
    assert result["truncated"] is True
    assert result["scan_complete"] is False


def test_discover_time_cap(workspace: Path) -> None:
    _make_repo(workspace, "alpha")
    result = git_import.discover_repositories(
        _settings(workspace, p2_discover_timeout_seconds=0.0001)
    )
    assert result["truncated"] is True
    assert result["scan_complete"] is False


def test_discover_traversal_error_semantics(
    workspace: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def _walk_with_error(root: Path, followlinks: bool = False, onerror: object = None) -> Iterator[
        tuple[str, list[str], list[str]]
    ]:
        yield (str(root), [], [])
        if callable(onerror):
            onerror(OSError("simulated unreadable directory"))

    monkeypatch.setattr(git_import.os, "walk", _walk_with_error)
    result = git_import.discover_repositories(_settings(workspace))
    assert result["scan_error_count"] == 1
    assert result["scan_complete"] is False
    assert result["truncated"] is False


def test_executable_resolved_once_per_process(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []
    real_which = shutil.which

    def _counting_which(name: str) -> str | None:
        calls.append(name)
        return real_which(name)

    monkeypatch.setattr(adapter_module.shutil, "which", _counting_which)
    GitReadAdapter()
    GitReadAdapter()
    assert len(calls) == 1  # fixed for the process lifetime via lru_cache


# ===========================================================================
# Absolute deployment caps (fail-closed config validation)
# ===========================================================================


@pytest.mark.parametrize(
    "override",
    [
        {"p2_git_timeout_seconds": 61},
        {"p2_git_timeout_seconds": 0},
        {"p2_git_max_output_bytes": 64 * 1024 * 1024 + 1},
        {"p2_git_max_stderr_bytes": 4 * 1024 * 1024 + 1},
        {"p2_git_max_tree_entries": 200_001},
        {"p2_discover_max_depth": 9},
        {"p2_discover_max_repositories": 1001},
        {"p2_discover_max_directories": 100_001},
        {"p2_discover_timeout_seconds": 61},
    ],
)
def test_absolute_caps_reject_out_of_range(override: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        Settings(**override)  # type: ignore[arg-type]


def test_absolute_caps_accept_boundary_values() -> None:
    settings = Settings(
        p2_git_timeout_seconds=60,
        p2_git_max_output_bytes=64 * 1024 * 1024,
        p2_git_max_stderr_bytes=4 * 1024 * 1024,
        p2_git_max_tree_entries=200_000,
        p2_discover_max_depth=8,
        p2_discover_max_repositories=1000,
        p2_discover_max_directories=100_000,
        p2_discover_timeout_seconds=60,
    )
    assert settings.p2_git_timeout_seconds == 60


def test_subprocess_import_sanity() -> None:
    # The adapter never uses shell=True; guard against regressions.
    source = Path(adapter_module.__file__).read_text(encoding="utf-8")
    assert "shell=False" in source
    assert "shell=True" not in source
    assert subprocess is not None
