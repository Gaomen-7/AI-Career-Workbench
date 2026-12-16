"""R2.1 blocker A — controlled environment ALLOWLIST (real git processes).

Proves that ambient GIT_* / HOME / USERPROFILE / XDG_CONFIG_HOME variables
cannot redirect the repository, object store or config that git ACTUALLY
reads: the adapter builds its environment from a minimal allowlist, so the
locations proven by verify_repository_layout are the locations git uses.
"""

import shutil
from collections.abc import Iterator
from pathlib import Path

import pytest

from app.core.config import Settings
from app.providers.git import adapter as adapter_module
from app.providers.git.adapter import COMMIT_NOT_FOUND, GitAdapterError, GitReadAdapter
from app.services import git_import
from tests.test_git_import_integration import _make_repo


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


def _adapter() -> GitReadAdapter:
    exe = shutil.which("git")
    assert exe is not None
    return GitReadAdapter(executable=exe)


def _settings(root: Path) -> Settings:
    return Settings(p2_workspace_root=str(root))


def _write_alternates(repo: Path, target_objects: Path) -> None:
    info = repo / ".git" / "objects" / "info"
    info.mkdir(exist_ok=True)
    with open(info / "alternates", "w", encoding="utf-8", newline="") as handle:
        handle.write(target_objects.as_posix() + "\n")


_HOSTILE_ENV = {
    "GIT_DIR": "elsewhere/.git",
    "GIT_WORK_TREE": "elsewhere",
    "GIT_COMMON_DIR": "elsewhere/.git",
    "GIT_OBJECT_DIRECTORY": "elsewhere/.git/objects",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES": "elsewhere/.git/objects",
    "GIT_INDEX_FILE": "elsewhere/index",
    "GIT_NAMESPACE": "evil",
    "GIT_CEILING_DIRECTORIES": "elsewhere",
    "GIT_CONFIG": "elsewhere/config",
    "GIT_CONFIG_COUNT": "1",
    "GIT_CONFIG_KEY_0": "include.path",
    "GIT_CONFIG_VALUE_0": "elsewhere/evil.inc",
    "GIT_ATTR_SOURCE": "elsewhere/attrs",
    "GIT_EXEC_PATH": "elsewhere/libexec",
    "GIT_TEMPLATE_DIR": "elsewhere/templates",
    "GIT_EXTERNAL_DIFF": "evil.exe",
    "GIT_SSH_COMMAND": "evil.exe",
    "GIT_PROXY_COMMAND": "evil.exe",
    "GIT_REPLACE_REF_BASE": "refs/evil",
    "HOME": "elsewhere/home",
    "USERPROFILE": "elsewhere/home",
    "HOMEDRIVE": "X:",
    "HOMEPATH": "\\evil",
    "XDG_CONFIG_HOME": "elsewhere/xdg",
    "PATH": "elsewhere/bin",
    "LD_PRELOAD": "evil.so",
    "DYLD_INSERT_LIBRARIES": "evil.dylib",
}


def test_controlled_env_is_strict_allowlist(monkeypatch: pytest.MonkeyPatch) -> None:
    for key, value in _HOSTILE_ENV.items():
        monkeypatch.setenv(key, value)
    env = adapter_module._controlled_env()
    allowed_git = set(adapter_module._CONTROLLED_GIT_ENV)
    passthrough = (
        set(adapter_module._ENV_PASSTHROUGH_NT)
        if adapter_module.os.name == "nt"
        else set(adapter_module._ENV_PASSTHROUGH_POSIX)
    )
    assert set(env) == allowed_git | (passthrough & set(adapter_module.os.environ)) | {
        "LC_ALL",
        "LANG",
        "TERM",
        "TZ",
    }
    for key in env:
        if key.startswith("GIT_"):
            assert key in allowed_git
    for key in ("HOME", "USERPROFILE", "XDG_CONFIG_HOME", "PATH", "LD_PRELOAD"):
        assert key not in env
    assert env["LC_ALL"] == "C"
    assert env["GIT_CONFIG_GLOBAL"] == adapter_module.os.devnull


def test_hostile_git_env_cannot_redirect_repository(
    workspace: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo_a, sha_a = _make_repo(workspace, "alpha")
    outside, sha_out = _make_repo(tmp_path / "outside", "ext", message="external object\n")
    assert sha_out != sha_a  # distinct objects (same-content commits can collide)
    monkeypatch.setenv("GIT_DIR", str(outside / ".git"))
    monkeypatch.setenv("GIT_WORK_TREE", str(outside))
    monkeypatch.setenv("GIT_COMMON_DIR", str(outside / ".git"))
    monkeypatch.setenv("GIT_OBJECT_DIRECTORY", str(outside / ".git" / "objects"))
    monkeypatch.setenv("GIT_ALTERNATE_OBJECT_DIRECTORIES", str(outside / ".git" / "objects"))
    monkeypatch.setenv("GIT_INDEX_FILE", str(outside / "index"))
    monkeypatch.setenv("GIT_NAMESPACE", "evil")
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(workspace))
    adapter = _adapter()
    # git reads the VERIFIED repository, not the env-redirected one.
    assert adapter.head_commit(repo_a) == sha_a
    # sha_out exists ONLY in the external object store: if GIT_OBJECT_DIRECTORY
    # or GIT_ALTERNATE_OBJECT_DIRECTORIES leaked, this read would succeed.
    with pytest.raises(GitAdapterError) as exc:
        adapter.resolve_commit(repo_a, sha_out)
    assert exc.value.code == COMMIT_NOT_FOUND


def test_global_system_and_env_config_not_read(
    workspace: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo, sha = _make_repo(workspace, "demo")
    home = tmp_path / "home"
    home.mkdir()
    malformed = "[core\nthis is not valid git config"
    (home / ".gitconfig").write_text(malformed, encoding="utf-8")
    xdg = tmp_path / "xdg" / "git"
    xdg.mkdir(parents=True)
    (xdg / "config").write_text(malformed, encoding="utf-8")
    system_cfg = tmp_path / "system.cfg"
    system_cfg.write_text(malformed, encoding="utf-8")
    evil_inc = tmp_path / "evil.inc"
    evil_inc.write_text(malformed, encoding="utf-8")
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(system_cfg))
    monkeypatch.setenv("GIT_CONFIG_SYSTEM", str(system_cfg))
    # Env-based config injection (GIT_CONFIG_COUNT/KEY/VALUE) must not apply.
    monkeypatch.setenv("GIT_CONFIG_COUNT", "1")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", "include.path")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", str(evil_inc))
    # If ANY of these config sources were read, git would fail on the
    # malformed content before returning the commit.
    meta = git_import.inspect_commit(_settings(workspace), str(repo), sha)
    assert meta.commit_sha == sha


def test_actual_reads_match_verified_store_under_hostile_env(
    workspace: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo_a, _sha_a = _make_repo(workspace, "alpha")
    repo_b, sha_b = _make_repo(workspace, "beta", message="beta object\n")
    outside, sha_out = _make_repo(tmp_path / "outside", "ext", message="external object\n")
    assert len({_sha_a, sha_b, sha_out}) == 3
    _write_alternates(repo_a, repo_b / ".git" / "objects")
    monkeypatch.setenv("GIT_ALTERNATE_OBJECT_DIRECTORIES", str(outside / ".git" / "objects"))
    monkeypatch.setenv("GIT_OBJECT_DIRECTORY", str(outside / ".git" / "objects"))
    adapter = _adapter()
    adapter.verify_repository_layout(repo_a, workspace.resolve())
    # The PROVEN in-root alternate is readable...
    assert adapter.resolve_commit(repo_a, sha_b) == sha_b
    # ...while the env-injected external store is ignored.
    with pytest.raises(GitAdapterError) as exc:
        adapter.resolve_commit(repo_a, sha_out)
    assert exc.value.code == COMMIT_NOT_FOUND