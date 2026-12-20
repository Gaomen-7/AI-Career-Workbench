"""Snapshot repository primitives (P2-T3, Schema R2.2 §2).

Explicit Session; caller owns the transaction. Snapshot + all File rows are
written in one transaction (no half snapshot). File ordering for API output
is the decoded raw-path byte unsigned lexicographic order; PostgreSQL
decode(path_raw_b64, 'base64') yields the same bytea order, and is the
bounded SQL ordering (base64 text ordering is forbidden by the schema).
"""

from uuid import UUID

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.domain.p2.entities import GitSnapshot, GitSnapshotFile


def get_snapshot(session: Session, snapshot_id: UUID) -> GitSnapshot | None:
    return session.get(GitSnapshot, snapshot_id)


def get_snapshot_by_repository_commit(
    session: Session, repository_id: UUID, commit_sha: str
) -> GitSnapshot | None:
    stmt = select(GitSnapshot).where(
        GitSnapshot.repository_id == repository_id,
        GitSnapshot.commit_sha == commit_sha,
    )
    return session.scalars(stmt).one_or_none()


def list_snapshots(
    session: Session, repository_id: UUID, limit: int = 50, offset: int = 0
) -> list[GitSnapshot]:
    """Stable ordering: created_at DESC, id (ix_git_snapshots_repository_created)."""
    stmt = (
        select(GitSnapshot)
        .where(GitSnapshot.repository_id == repository_id)
        .order_by(GitSnapshot.created_at.desc(), GitSnapshot.id)
        .limit(limit)
        .offset(offset)
    )
    return list(session.scalars(stmt))


def list_snapshot_files(
    session: Session, snapshot_id: UUID, limit: int = 50, offset: int = 0
) -> list[GitSnapshotFile]:
    """Bounded page ordered by decoded RAW PATH BYTES ascending (unsigned
    byte lexicographic; shorter prefix first), tie-break id. Never order by
    path_raw_b64 text."""
    stmt = (
        select(GitSnapshotFile)
        .where(GitSnapshotFile.snapshot_id == snapshot_id)
        .order_by(text("decode(path_raw_b64, 'base64') ASC"), GitSnapshotFile.id.asc())
        .limit(limit)
        .offset(offset)
    )
    return list(session.scalars(stmt))


def list_all_snapshot_files(
    session: Session, snapshot_id: UUID, *, max_entries: int
) -> list[GitSnapshotFile]:
    """All entries of one snapshot for manifest verification, with a hard
    upper bound (absolute tree entry cap + 1) instead of an unbounded fetch."""
    stmt = (
        select(GitSnapshotFile)
        .where(GitSnapshotFile.snapshot_id == snapshot_id)
        .order_by(text("decode(path_raw_b64, 'base64') ASC"), GitSnapshotFile.id.asc())
        .limit(max_entries)
    )
    return list(session.scalars(stmt))


def count_snapshot_files(session: Session, snapshot_id: UUID) -> int:
    stmt = (
        select(func.count())
        .select_from(GitSnapshotFile)
        .where(GitSnapshotFile.snapshot_id == snapshot_id)
    )
    return int(session.scalar(stmt) or 0)


def add_snapshot_with_files(
    session: Session, snapshot: GitSnapshot, files: list[GitSnapshotFile]
) -> GitSnapshot:
    """Add snapshot + files and flush (no commit; caller owns transaction)."""
    session.add(snapshot)
    session.flush()
    session.add_all(files)
    session.flush()
    return snapshot
