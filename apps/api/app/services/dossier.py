"""P2-T5 Dossier bounded aggregation + deterministic truncation (API R2.3 §6.3).

All partition reads are bounded SQL queries (LIMIT / COUNT / GROUP BY).
Truncation is a pure function of the assembled bounded lists with fixed
priority P1-P7, single-item steps, re-measuring compact UTF-8 JSON bytes until
<= p2_dossier_max_bytes (2 MiB absolute cap). Same database state => byte-
identical response.
"""

import json
from datetime import datetime
from typing import Any, Final
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import AppError
from app.domain.p2.entities import (
    EngineeringEvidence,
    GitSnapshot,
    ProjectAudit,
    ProjectContribution,
)
from app.domain.p2.enums import EvidenceSourceType
from app.domain.project.entities import GitRepository, ProjectRepository
from app.repositories import projects as projects_repo
from app.services.audits import _audit_payload
from app.services.contributions import _contribution_payload
from app.services.evidence_rules import evidence_payload
from app.services.projects import ProjectNotFoundError, _project_payload, _repository_payload

SNAPSHOTS_PER_REPOSITORY: Final = 20
EVIDENCE_LIMIT: Final = 200
HISTORY_LIMIT: Final = 20
REPOSITORY_LIMIT: Final = 50
TRUNCATION_POLICY: Final = "p2-dossier-truncation-v1"


class _KeyedItem:
    __slots__ = ("created_at", "id_str", "payload")

    def __init__(self, created_at: datetime, id_str: str, payload: dict[str, Any]) -> None:
        self.created_at = created_at
        self.id_str = id_str
        self.payload = payload


def _snapshot_summary(snapshot: GitSnapshot) -> dict[str, Any]:
    return {
        "id": str(snapshot.id),
        "repository_id": str(snapshot.repository_id),
        "commit_sha": snapshot.commit_sha,
        "tree_sha": snapshot.tree_sha,
        "snapshot_status": snapshot.snapshot_status,
        "integrity_status": snapshot.integrity_status,
        "file_count": snapshot.file_count,
        "metadata_bytes": snapshot.metadata_bytes,
        "importer_version": snapshot.importer_version,
        "imported_at": snapshot.imported_at.isoformat(),
        "created_at": snapshot.created_at.isoformat(),
    }


def _audit_summary(audit: ProjectAudit) -> dict[str, Any]:
    return {
        "id": str(audit.id),
        "version_number": audit.version_number,
        "status": audit.status,
        "created_at": audit.created_at.isoformat(),
    }


def _contribution_summary(item: ProjectContribution) -> dict[str, Any]:
    return {
        "id": str(item.id),
        "version_number": item.version_number,
        "responsibility_area": item.responsibility_area,
        "created_at": item.created_at.isoformat(),
    }


def _serialize(body: dict[str, Any]) -> bytes:
    return json.dumps(
        body, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")


def _pop_oldest(items: list[_KeyedItem]) -> bool:
    if not items:
        return False
    oldest_index = min(
        range(len(items)),
        key=lambda i: (items[i].created_at, items[i].id_str),
    )
    items.pop(oldest_index)
    return True


def build_dossier(
    session: Session, settings: Settings, project_id: UUID
) -> bytes:
    project = projects_repo.get_project(session, project_id)
    if project is None:
        raise ProjectNotFoundError()

    # repositories: linked set, deterministic (link.created_at ASC, repo_id ASC),
    # bounded by a hard aggregation cap (LIMIT n+1 detects truncation without
    # fetching the full set). Snapshots queries are bounded by the same cap.
    repo_rows = list(
        session.execute(
            select(GitRepository, ProjectRepository)
            .join(
                ProjectRepository,
                ProjectRepository.repository_id == GitRepository.id,
            )
            .where(ProjectRepository.project_id == project_id)
            .order_by(ProjectRepository.created_at.asc(), GitRepository.id.asc())
            .limit(REPOSITORY_LIMIT + 1)
        )
    )
    repositories_truncated = len(repo_rows) > REPOSITORY_LIMIT
    if repositories_truncated:
        repo_rows = repo_rows[:REPOSITORY_LIMIT]
    repositories_payload: list[dict[str, Any]] = []
    repository_ids: list[UUID] = []
    for repository, link in repo_rows:
        item = _repository_payload(repository)
        item["link"] = {
            "id": str(link.id),
            "created_at": link.created_at.isoformat(),
        }
        repositories_payload.append(item)
        repository_ids.append(repository.id)

    # snapshots: per repository latest 20 + true total_count
    snapshot_groups: list[dict[str, Any]] = []
    snapshot_items_by_group: list[list[_KeyedItem]] = []
    for rid in repository_ids:
        rows = list(
            session.scalars(
                select(GitSnapshot)
                .where(GitSnapshot.repository_id == rid)
                .order_by(GitSnapshot.created_at.desc(), GitSnapshot.id.desc())
                .limit(SNAPSHOTS_PER_REPOSITORY)
            )
        )
        total = int(
            session.scalar(
                select(func.count())
                .select_from(GitSnapshot)
                .where(GitSnapshot.repository_id == rid)
            )
            or 0
        )
        keyed = [_KeyedItem(row.created_at, str(row.id), _snapshot_summary(row)) for row in rows]
        snapshot_items_by_group.append(keyed)
        snapshot_groups.append(
            {
                "repository_id": str(rid),
                "items": [item.payload for item in keyed],
                "total_count": total,
            }
        )

    # evidence: latest 200 + true total_count + per-source-type counts
    evidence_rows = list(
        session.scalars(
            select(EngineeringEvidence)
            .where(EngineeringEvidence.project_id == project_id)
            .order_by(EngineeringEvidence.created_at.desc(), EngineeringEvidence.id.desc())
            .limit(EVIDENCE_LIMIT)
        )
    )
    evidence_keyed = [
        _KeyedItem(row.created_at, str(row.id), evidence_payload(row))
        for row in evidence_rows
    ]
    evidence_total = int(
        session.scalar(
            select(func.count())
            .select_from(EngineeringEvidence)
            .where(EngineeringEvidence.project_id == project_id)
        )
        or 0
    )
    source_type_counts: dict[str, int] = {
        member.value: 0 for member in EvidenceSourceType
    }
    count_rows = session.execute(
        select(EngineeringEvidence.source_type, func.count())
        .where(EngineeringEvidence.project_id == project_id)
        .group_by(EngineeringEvidence.source_type)
    )
    for source_type, count_value in count_rows:
        source_type_counts[str(source_type)] = int(count_value)
    evidence_partition = {
        "items": [item.payload for item in evidence_keyed],
        "total_count": evidence_total,
        "source_type_counts": source_type_counts,
        "pagination": {
            "endpoint": f"/api/v1/projects/{project_id}/evidence",
            "limit": EVIDENCE_LIMIT,
            "offset": 0,
        },
    }

    # audit: latest confirmed full output + history summaries (20)
    latest_confirmed_row = session.scalars(
        select(ProjectAudit)
        .where(
            ProjectAudit.project_id == project_id,
            ProjectAudit.status == "confirmed",
        )
        .order_by(ProjectAudit.created_at.desc(), ProjectAudit.id.desc())
        .limit(1)
    ).one_or_none()
    audit_rows = list(
        session.scalars(
            select(ProjectAudit)
            .where(ProjectAudit.project_id == project_id)
            .order_by(ProjectAudit.created_at.desc(), ProjectAudit.id.desc())
            .limit(HISTORY_LIMIT)
        )
    )
    audit_history = [
        _KeyedItem(row.created_at, str(row.id), _audit_summary(row))
        for row in audit_rows
    ]
    audit_partition: dict[str, Any] = {
        "latest_confirmed": (
            _audit_payload(latest_confirmed_row) if latest_confirmed_row is not None else None
        ),
        "history": [item.payload for item in audit_history],
    }

    # contributions: latest full declaration + history summaries (20)
    latest_contribution_row = session.scalars(
        select(ProjectContribution)
        .where(ProjectContribution.project_id == project_id)
        .order_by(
            ProjectContribution.version_number.desc(),
            ProjectContribution.id.desc(),
        )
        .limit(1)
    ).one_or_none()
    contribution_rows = list(
        session.scalars(
            select(ProjectContribution)
            .where(ProjectContribution.project_id == project_id)
            .order_by(
                ProjectContribution.created_at.desc(),
                ProjectContribution.id.desc(),
            )
            .limit(HISTORY_LIMIT)
        )
    )
    contribution_history = [
        _KeyedItem(row.created_at, str(row.id), _contribution_summary(row))
        for row in contribution_rows
    ]
    contribution_partition: dict[str, Any] = {
        "latest": (
            _contribution_payload(latest_contribution_row)
            if latest_contribution_row is not None
            else None
        ),
        "history": [item.payload for item in contribution_history],
    }

    truncation: dict[str, Any] = {
        "snapshots": False,
        "evidence": False,
        "audit": False,
        "contributions": False,
        "repositories": repositories_truncated,
        "policy": TRUNCATION_POLICY,
    }

    def _body() -> dict[str, Any]:
        for index, group in enumerate(snapshot_groups):
            group["items"] = [item.payload for item in snapshot_items_by_group[index]]
        evidence_partition["items"] = [item.payload for item in evidence_keyed]
        audit_partition["history"] = [item.payload for item in audit_history]
        contribution_partition["history"] = [
            item.payload for item in contribution_history
        ]
        return {
            "project": _project_payload(project),
            "repositories": repositories_payload,
            "snapshots": snapshot_groups,
            "evidence": evidence_partition,
            "audit": audit_partition,
            "contributions": contribution_partition,
            "truncation": truncation,
        }

    raw = _serialize(_body())
    budget = settings.p2_dossier_max_bytes
    while len(raw) > budget:
        # P1: remove globally oldest snapshot summary across repositories
        candidates = [
            item
            for group_items in snapshot_items_by_group
            for item in group_items
        ]
        if candidates:
            oldest = min(candidates, key=lambda i: (i.created_at, i.id_str))
            for group_items in snapshot_items_by_group:
                if oldest in group_items:
                    group_items.remove(oldest)
                    break
            truncation["snapshots"] = True
        elif _pop_oldest(contribution_history):
            truncation["contributions"] = True
        elif _pop_oldest(audit_history):
            truncation["audit"] = True
        elif _pop_oldest(evidence_keyed):
            truncation["evidence"] = True
        elif contribution_partition["latest"] is not None:
            contribution_partition["latest"] = None
            truncation["contributions"] = True
        elif audit_partition["latest_confirmed"] is not None:
            audit_partition["latest_confirmed"] = None
            truncation["audit"] = True
        elif repositories_payload:
            repositories_payload.pop()
            truncation["repositories"] = True
        else:
            raise AppError(
                "internal_error", "Dossier exceeds size budget", 500
            )
        raw = _serialize(_body())
    return raw
