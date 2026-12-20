"""M2 catalog snapshot and mapping fingerprints (D05 §5.3 / D02 §5.3)."""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from typing import Any

from app.core.canonical import sha256_hex
from app.domain.skills.normalization import TAXONOMY_VERSION, normalized_aliases
from app.domain.skills.rules import (
    CATALOG_SNAPSHOT_SCHEMA_VERSION,
    INPUT_FINGERPRINT_SCHEMA_VERSION,
    MAPPING_RULE_VERSION,
    MAPPING_SET_SCHEMA_VERSION,
)


def build_catalog_snapshot(skills: Sequence[Any]) -> dict[str, Any]:
    """Build m2.catalog_snapshot.v1 from active skill_catalog ORM rows.

    Rows must already be filtered to active and sorted by (skill_key, id);
    the function sorts defensively.
    """
    ordered = sorted(skills, key=lambda row: (row.skill_key, str(row.id)))
    return {
        "schema_version": CATALOG_SNAPSHOT_SCHEMA_VERSION,
        "taxonomy_version": TAXONOMY_VERSION,
        "skills": [
            {
                "id": str(row.id),
                "skill_key": row.skill_key,
                "name": row.name,
                "aliases": list(row.aliases_json),
                "aliases_normalized": normalized_aliases(list(row.aliases_json)),
                "category": row.category,
                "origin": row.origin,
                "taxonomy_version": row.taxonomy_version,
                "status": row.status,
            }
            for row in ordered
        ],
    }


def catalog_snapshot_hash(snapshot: dict[str, Any]) -> str:
    return sha256_hex(snapshot)


def input_fingerprint(
    *,
    analysis_id: uuid.UUID,
    job_revision_id: uuid.UUID,
    job_revision_version: int,
    job_revision_content_hash: str,
    analysis_version: int,
    analysis_schema_version: str,
    analysis_taxonomy_version: str,
    requirements: Sequence[dict[str, Any]],
    catalog_snapshot_hash_value: str,
    skill_taxonomy_version: str = "1.0",
    mapping_rule_version: str = MAPPING_RULE_VERSION,
) -> str:
    obj = {
        "schema_version": INPUT_FINGERPRINT_SCHEMA_VERSION,
        "analysis_id": str(analysis_id),
        "job_revision_id": str(job_revision_id),
        "job_revision_version": job_revision_version,
        "job_revision_content_hash": job_revision_content_hash,
        "analysis_version": analysis_version,
        "analysis_schema_version": analysis_schema_version,
        "analysis_taxonomy_version": analysis_taxonomy_version,
        "requirements": list(requirements),
        "requirements_sorted_by": ["sort_order", "capability_key", "id"],
        "catalog_snapshot_hash": catalog_snapshot_hash_value,
        "catalog_snapshot_schema_version": CATALOG_SNAPSHOT_SCHEMA_VERSION,
        "mapping_rule_version": mapping_rule_version,
        "skill_taxonomy_version": skill_taxonomy_version,
    }
    return sha256_hex(obj)


def content_fingerprint(
    *,
    analysis_id: uuid.UUID,
    job_revision_id: uuid.UUID,
    version: int,
    mapping_rule_version: str,
    taxonomy_version: str,
    catalog_snapshot_hash_value: str,
    input_fingerprint_value: str,
    requirement_count: int,
    rows: Sequence[dict[str, Any]],
) -> str:
    ordered = sorted(
        rows,
        key=lambda row: (str(row["requirement_id"]), str(row["skill_id"] or "")),
    )
    projected = [
        {
            "requirement_id": str(row["requirement_id"]),
            "skill_id": str(row["skill_id"]) if row["skill_id"] is not None else None,
            "mapping_status": row["mapping_status"],
            "match_method": row["match_method"],
            "confidence": row["confidence"],
            "review_status": row["review_status"],
            "taxonomy_version": row["taxonomy_version"],
            "mapping_rule_version": row["mapping_rule_version"],
            "candidates_json": row["candidates_json"],
            "match_basis_json": row["match_basis_json"],
            "review_note": row["review_note"],
        }
        for row in ordered
    ]
    obj = {
        "schema_version": MAPPING_SET_SCHEMA_VERSION,
        "analysis_id": str(analysis_id),
        "job_revision_id": str(job_revision_id),
        "version": version,
        "mapping_rule_version": mapping_rule_version,
        "taxonomy_version": taxonomy_version,
        "catalog_snapshot_hash": catalog_snapshot_hash_value,
        "input_fingerprint": input_fingerprint_value,
        "requirement_count": requirement_count,
        "rows": projected,
        "rows_sorted_by": ["requirement_id", "skill_id"],
    }
    return sha256_hex(obj)
