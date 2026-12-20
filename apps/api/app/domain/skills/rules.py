"""M2 deterministic requirement -> skill mapping rules R1-R5 (D02 §4.2).

Operates only on an explicit catalog snapshot (never current catalog rows)
and returns plain strict JSON values ready for JSONB storage and fingerprint
input. No LLM, embeddings, fuzzy matching or numeric confidence scores.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from app.domain.skills.normalization import normalize_text

MATCH_BASIS_SCHEMA_VERSION = "m2.match_basis.v1"
MAPPING_RULE_VERSION = "m2-rules-1.0"
CATALOG_SNAPSHOT_SCHEMA_VERSION = "m2.catalog_snapshot.v1"
INPUT_FINGERPRINT_SCHEMA_VERSION = "m2.input.v1"
MAPPING_SET_SCHEMA_VERSION = "m2.mapping_set.v1"


@dataclass(frozen=True)
class SnapshotSkill:
    skill_id: str
    skill_key: str
    name: str
    aliases: tuple[str, ...]
    aliases_normalized: tuple[str, ...]
    category: str
    origin: str
    taxonomy_version: str
    status: str = "active"


@dataclass(frozen=True)
class RequirementInput:
    requirement_id: str
    capability_key: str
    name: str
    technologies: tuple[str, ...]


@dataclass(frozen=True)
class RuleRow:
    mapping_status: str
    skill_id: str | None
    match_method: str
    confidence: str
    review_status: str
    candidates_json: list[dict[str, Any]]
    match_basis_json: dict[str, Any]


def snapshot_skills_from_object(snapshot: dict[str, Any]) -> list[SnapshotSkill]:
    skills: list[SnapshotSkill] = []
    for item in snapshot.get("skills", []):
        skills.append(
            SnapshotSkill(
                skill_id=str(item["id"]),
                skill_key=str(item["skill_key"]),
                name=str(item["name"]),
                aliases=tuple(str(a) for a in item["aliases"]),
                aliases_normalized=tuple(str(a) for a in item["aliases_normalized"]),
                category=str(item["category"]),
                origin=str(item["origin"]),
                taxonomy_version=str(item["taxonomy_version"]),
                status=str(item["status"]),
            )
        )
    return skills


def _candidate(
    *,
    skill: SnapshotSkill,
    matched_field: str,
    matched_value: str,
    matched_values: Sequence[str],
) -> dict[str, Any]:
    return {
        "skill_id": skill.skill_id,
        "skill_key": skill.skill_key,
        "name": skill.name,
        "matched_field": matched_field,
        "matched_value": matched_value,
        "matched_values": list(matched_values),
    }


def _sorted(skills: Sequence[SnapshotSkill]) -> list[SnapshotSkill]:
    return sorted(skills, key=lambda s: (s.skill_key, s.skill_id))


def map_requirement(req: RequirementInput, skills: Sequence[SnapshotSkill]) -> RuleRow:
    """Fixed priority R1 -> R2 -> R3 -> R4 -> R5, first hit wins."""
    active = [s for s in skills if s.status == "active"]

    # R1 exact key (normalized capability_key == skill_key)
    key_normalized = req.capability_key.strip().lower()
    r1_hits = _sorted([s for s in active if s.skill_key == key_normalized])
    if len(r1_hits) == 1:
        skill = r1_hits[0]
        return RuleRow(
            mapping_status="mapped",
            skill_id=skill.skill_id,
            match_method="exact_key",
            confidence="high",
            review_status="not_required",
            candidates_json=[],
            match_basis_json={
                "schema_version": MATCH_BASIS_SCHEMA_VERSION,
                "rule_id": "R1",
                "result": "unique",
                "input": {"capability_key_normalized": key_normalized},
                "matched": {"skill_id": skill.skill_id, "skill_key": skill.skill_key},
            },
        )

    # R2 exact raw name/alias match (case/full-width sensitive)
    name_raw = req.name.strip()
    r2_candidates: list[tuple[SnapshotSkill, str, str]] = []
    for skill in active:
        if skill.name.strip() == name_raw:
            r2_candidates.append((skill, "name", skill.name.strip()))
        else:
            for alias in skill.aliases:
                if alias.strip() == name_raw:
                    r2_candidates.append((skill, "alias", alias.strip()))
                    break
    r2_candidates = sorted(r2_candidates, key=lambda t: (t[0].skill_key, t[0].skill_id))
    if len(r2_candidates) == 1:
        skill, field, value = r2_candidates[0]
        return RuleRow(
            mapping_status="mapped",
            skill_id=skill.skill_id,
            match_method="exact_name" if field == "name" else "exact_alias",
            confidence="high",
            review_status="not_required",
            candidates_json=[],
            match_basis_json={
                "schema_version": MATCH_BASIS_SCHEMA_VERSION,
                "rule_id": "R2",
                "result": "unique",
                "input": {"name_raw": name_raw},
                "matches": [
                    {
                        "skill_id": skill.skill_id,
                        "skill_key": skill.skill_key,
                        "matched_field": field,
                        "matched_value": value,
                    }
                ],
            },
        )
    if len(r2_candidates) > 1:
        method = (
            "exact_name" if any(field == "name" for _, field, _ in r2_candidates) else "exact_alias"
        )
        return RuleRow(
            mapping_status="ambiguous",
            skill_id=None,
            match_method=method,
            confidence="low",
            review_status="needs_review",
            candidates_json=[
                _candidate(
                    skill=skill, matched_field=field, matched_value=value, matched_values=[value]
                )
                for skill, field, value in r2_candidates
            ],
            match_basis_json={
                "schema_version": MATCH_BASIS_SCHEMA_VERSION,
                "rule_id": "R2",
                "result": "multiple",
                "input": {"name_raw": name_raw},
                "matches": [
                    {
                        "skill_id": skill.skill_id,
                        "skill_key": skill.skill_key,
                        "matched_field": field,
                        "matched_value": value,
                    }
                    for skill, field, value in r2_candidates
                ],
                "integrity_anomaly": True,
            },
        )

    # R3 normalized name/alias match
    name_normalized = normalize_text(req.name)
    r3_candidates: list[tuple[SnapshotSkill, str, str, str]] = []
    if name_normalized:
        for skill in active:
            if normalize_text(skill.name) == name_normalized:
                r3_candidates.append((skill, "name", skill.name.strip(), name_normalized))
            else:
                matched_alias_display: str | None = None
                for alias, alias_norm in zip(
                    skill.aliases, (normalize_text(a) for a in skill.aliases), strict=False
                ):
                    if alias_norm == name_normalized:
                        matched_alias_display = alias.strip()
                        break
                if matched_alias_display is not None:
                    r3_candidates.append((skill, "alias", matched_alias_display, name_normalized))
    r3_candidates = sorted(r3_candidates, key=lambda t: (t[0].skill_key, t[0].skill_id))
    if len(r3_candidates) == 1:
        skill, field, display_value, _ = r3_candidates[0]
        return RuleRow(
            mapping_status="mapped",
            skill_id=skill.skill_id,
            match_method="normalized_name" if field == "name" else "normalized_alias",
            confidence="medium",
            review_status="needs_review",
            candidates_json=[],
            match_basis_json={
                "schema_version": MATCH_BASIS_SCHEMA_VERSION,
                "rule_id": "R3",
                "result": "unique",
                "input": {"name_normalized": name_normalized},
                "matches": [
                    {
                        "skill_id": skill.skill_id,
                        "skill_key": skill.skill_key,
                        "matched_field": field,
                        "matched_value_normalized": name_normalized,
                    }
                ],
            },
        )
    if len(r3_candidates) > 1:
        method = (
            "normalized_name"
            if any(field == "name" for _, field, _, _ in r3_candidates)
            else "normalized_alias"
        )
        return RuleRow(
            mapping_status="ambiguous",
            skill_id=None,
            match_method=method,
            confidence="low",
            review_status="needs_review",
            candidates_json=[
                _candidate(
                    skill=skill,
                    matched_field=field,
                    matched_value=display_value,
                    matched_values=[display_value],
                )
                for skill, field, display_value, _ in r3_candidates
            ],
            match_basis_json={
                "schema_version": MATCH_BASIS_SCHEMA_VERSION,
                "rule_id": "R3",
                "result": "multiple",
                "input": {"name_normalized": name_normalized},
                "matches": [
                    {
                        "skill_id": skill.skill_id,
                        "skill_key": skill.skill_key,
                        "matched_field": field,
                        "matched_value_normalized": normalized_value,
                    }
                    for skill, field, _, normalized_value in r3_candidates
                ],
                "integrity_anomaly": True,
            },
        )

    # R4 technology candidates (never auto-mapped)
    tech_normalized = sorted({norm for tech in req.technologies if (norm := normalize_text(tech))})
    r4_candidates: list[dict[str, Any]] = []
    r4_matches: list[dict[str, Any]] = []
    for skill in _sorted(active):
        skill_tokens = {skill.skill_key, normalize_text(skill.name), *skill.aliases_normalized}
        matched = sorted({tag for tag in tech_normalized if tag in skill_tokens})
        if not matched:
            continue
        r4_candidates.append(
            {
                "skill_id": skill.skill_id,
                "skill_key": skill.skill_key,
                "name": skill.name,
                "matched_field": "technology",
                "matched_value": matched[0],
                "matched_values": matched,
            }
        )
        r4_matches.append(
            {
                "skill_id": skill.skill_id,
                "skill_key": skill.skill_key,
                "matched_field": "technology",
                "matched_values": matched,
            }
        )
    if r4_candidates:
        return RuleRow(
            mapping_status="ambiguous",
            skill_id=None,
            match_method="technology_candidate",
            confidence="low",
            review_status="needs_review",
            candidates_json=r4_candidates,
            match_basis_json={
                "schema_version": MATCH_BASIS_SCHEMA_VERSION,
                "rule_id": "R4",
                "result": "candidate",
                "input": {"technologies_normalized": tech_normalized},
                "matches": r4_matches,
            },
        )

    # R5 no active candidate
    return RuleRow(
        mapping_status="unmapped",
        skill_id=None,
        match_method="none",
        confidence="none",
        review_status="not_required",
        candidates_json=[],
        match_basis_json={
            "schema_version": MATCH_BASIS_SCHEMA_VERSION,
            "rule_id": "R5",
            "reason": "no_active_candidate",
        },
    )


def candidate_object_valid(candidate: object) -> bool:
    if not isinstance(candidate, dict) or set(candidate) != {
        "skill_id",
        "skill_key",
        "name",
        "matched_field",
        "matched_value",
        "matched_values",
    }:
        return False
    if not all(
        isinstance(candidate[key], str)
        for key in ("skill_id", "skill_key", "name", "matched_field", "matched_value")
    ):
        return False
    values = candidate["matched_values"]
    if not isinstance(values, list) or not values or not all(isinstance(v, str) for v in values):
        return False
    try:
        uuid.UUID(str(candidate["skill_id"]))
    except ValueError:
        return False
    return candidate["matched_field"] in ("name", "alias", "technology")


def has_integrity_anomaly(basis: object) -> bool:
    if not isinstance(basis, dict):
        return True
    if basis.get("integrity_anomaly") is True:
        return True
    return basis.get("rule_id") in ("R2", "R3") and basis.get("result") == "multiple"
