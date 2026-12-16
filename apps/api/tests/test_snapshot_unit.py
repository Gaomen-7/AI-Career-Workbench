"""Offline unit tests for P2-T3 snapshot pure helpers (Schema R2.2 §2.1)."""

import base64

from app.providers.git.adapter import CommitMetadata, TreeEntry
from app.services.snapshots import compute_metadata_bytes, sort_entries


def _entry(path: bytes, mode: str = "100644", otype: str = "blob", sha: str = "a" * 40,
           size: int | None = 3) -> TreeEntry:
    return TreeEntry(
        path_raw_b64=base64.b64encode(path).decode("ascii"),
        path_display=path.decode("utf-8", errors="replace"),
        mode=mode,
        object_type=otype,
        object_sha=sha,
        size_bytes=size,
        is_symlink=mode == "120000",
        is_submodule=mode == "160000",
    )


def _meta(raw_size: int = 100) -> CommitMetadata:
    return CommitMetadata(
        commit_sha="c" * 40,
        tree_sha="d" * 40,
        parent_shas=(),
        author_name="A",
        author_email="a@e",
        author_timestamp=0,
        author_tz="+0000",
        committer_name="C",
        committer_email="c@e",
        committer_timestamp=0,
        committer_tz="+0000",
        message_display="m",
        message_raw_b64="bQ==",
        encoding=None,
        raw_object_size=raw_size,
    )


def test_metadata_bytes_formula() -> None:
    entries = [
        _entry(b"README.md"),
        _entry(b"src", mode="040000", otype="tree", sha="b" * 40, size=None),
    ]
    expected = 100
    for entry in entries:
        raw = base64.b64decode(entry.path_raw_b64)
        expected += (
            len(raw)
            + len(entry.mode)
            + len(entry.object_type)
            + len(entry.object_sha)
            + 9
        )
    assert compute_metadata_bytes(_meta(100), entries) == expected


def test_sort_entries_uses_raw_bytes_not_base64_text() -> None:
    z = _entry(b"z")
    high = _entry(b"\xf0")
    # Base64 text: "8A==" (high byte) < "eg==" ('z') — the opposite order.
    assert z.path_raw_b64 == "eg=="
    assert high.path_raw_b64 == "8A=="
    assert high.path_raw_b64 < z.path_raw_b64
    ordered = sort_entries([z, high])
    assert [e.path_raw_b64 for e in ordered] == ["eg==", "8A=="]


def test_sort_entries_prefix_shorter_first() -> None:
    a = _entry(b"a")
    ab = _entry(b"a/b")
    ordered = sort_entries([ab, a])
    assert [e.path_display for e in ordered] == ["a", "a/b"]
