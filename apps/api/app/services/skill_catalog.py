"""M2 skill catalog services: public catalog governance + internal seed import.

Implements D02-A (D05 §6.3 unique 9-step order): request hash/idempotency
precheck -> advisory catalog lock -> in-lock idempotency recheck -> full
catalog token namespace precheck -> atomic write + ledger. Seed import is
internal only (no HTTP route) with versioned package idempotency.
"""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.canonical import sha256_hex
from app.core.errors import AppError
from app.domain.profile.entities import SkillCatalog
from app.domain.skills.normalization import (
    TAXONOMY_VERSION,
    CatalogEntry,
    display_text,
    find_conflicts_with_target,
    normalize_text,
    prepare_aliases,
)
from app.domain.skills.schemas import SeedPackage, SkillCreate, SkillUpdate
from app.repositories import skill_catalog as repo
from app.services import p3_idempotency as idem

SEED_OPERATION = "skills.seed_import"
SEED_PATH = (
    Path(__file__).resolve().parents[1] / "domain" / "skills" / "seed" / "skills_seed_v1.json"
)

_MESSAGES = {
    "validation_error": "Request validation failed",
    "skill_not_found": "Skill not found",
    "seed_skill_immutable": "Seed skills are read-only through public endpoints",
    "catalog_conflict": "Skill conflicts with an existing catalog entry",
    "catalog_seed_conflict": "Skill conflicts with a controlled seed skill",
    "invalid_state_transition": "Current state does not allow this operation",
    "idempotency_conflict": "Idempotency-Key was already used with a different request",
    "internal_error": "Internal server error",
}


def _err(code: str, status: int, details: dict[str, Any] | None = None) -> AppError:
    return AppError(code, _MESSAGES.get(code, "Request failed"), status, details=details)


def _now() -> datetime:
    return datetime.now(UTC)


def _ts(value: datetime) -> str:
    return value.astimezone(UTC).isoformat()


def _next_updated_at(old: datetime) -> datetime:
    now = _now()
    return max(now, old + timedelta(microseconds=1))


def _skill_dto(row: SkillCatalog) -> dict[str, Any]:
    return {
        "id": str(row.id),
        "skill_key": row.skill_key,
        "name": row.name,
        "description": row.description,
        "category": row.category,
        "aliases": list(row.aliases_json),
        "taxonomy_version": row.taxonomy_version,
        "origin": row.origin,
        "status": row.status,
        "created_at": _ts(row.created_at),
        "updated_at": _ts(row.updated_at),
    }


def _summary_dto(row: SkillCatalog) -> dict[str, Any]:
    return {
        "id": str(row.id),
        "skill_key": row.skill_key,
        "origin": row.origin,
        "status": row.status,
        "updated_at": _ts(row.updated_at),
    }


def _row_entry(row: SkillCatalog) -> CatalogEntry:
    return CatalogEntry(
        skill_id=row.id,
        skill_key=row.skill_key,
        name=row.name,
        aliases=tuple(str(a) for a in row.aliases_json),
        origin=row.origin,
        status=row.status,
    )


def _alias_list_or_validation_error(name: str, skill_key: str, aliases: list[str]) -> list[str]:
    try:
        return prepare_aliases(name=name, skill_key=skill_key, aliases=aliases)
    except ValueError as exc:
        raise _err("validation_error", 422) from exc


def _check_target_conflicts(
    rows: list[SkillCatalog],
    *,
    target_id: uuid.UUID,
    target_skill_key: str,
    target_name: str,
    target_aliases: list[str],
    target_origin: str,
    target_status: str,
) -> None:
    entries = [_row_entry(row) for row in rows if row.id != target_id]
    entries.append(
        CatalogEntry(
            skill_id=target_id,
            skill_key=target_skill_key,
            name=target_name,
            aliases=tuple(target_aliases),
            origin=target_origin,
            status=target_status,
        )
    )
    key_collision, conflicts = find_conflicts_with_target(entries, target_id)
    if key_collision:
        raise _err(
            "catalog_conflict",
            409,
            details={
                "reason": "skill_key",
                "existing_skill_ids": sorted(
                    str(entry.skill_id)
                    for entry in entries
                    if entry.skill_id != target_id and entry.skill_key == target_skill_key
                ),
            },
        )
    if conflicts:
        seed_conflicts = [entry for entry in conflicts if entry.origin == "seed"]
        code = "catalog_seed_conflict" if seed_conflicts else "catalog_conflict"
        raise _err(
            code,
            409,
            details={
                "reason": "name_or_alias",
                "existing_skill_ids": sorted(str(entry.skill_id) for entry in conflicts),
            },
        )


def list_skills(
    session: Session,
    *,
    status: str | None,
    category: str | None,
    origin: str | None,
    q: str | None,
    limit: int,
    offset: int,
) -> dict[str, Any]:
    status_filter = None if status in (None, "all") else status
    if status is None:
        status_filter = "active"
    if q is not None:
        normalized_q = normalize_text(q)
        if not normalized_q:
            raise _err("validation_error", 422)
    rows = repo.list_skills_filtered(
        session, status=status_filter, category=category, origin=origin
    )
    if q is not None:
        normalized_q = normalize_text(q)
        rows = [
            row
            for row in rows
            if normalized_q in row.skill_key
            or normalized_q in normalize_text(row.name)
            or any(normalized_q in normalize_text(str(alias)) for alias in row.aliases_json)
        ]
    page = rows[offset : offset + limit]
    return {
        "items": [_skill_dto(row) for row in page],
        "limit": limit,
        "offset": offset,
    }


def _lookup_replay(
    session: Session, *, operation: str, idempotency_key: str, request_hash_value: str
) -> tuple[int, dict[str, Any]] | None:
    existing = idem.lookup(session, operation=operation, idempotency_key=idempotency_key)
    if existing is None:
        return None
    return idem.replay(existing, request_hash_value=request_hash_value)


def create_skill(
    session: Session,
    *,
    payload: SkillCreate,
    idempotency_key: str,
    request_hash_value: str,
) -> tuple[int, dict[str, Any]]:
    operation = "skills:create"
    replayed = _lookup_replay(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
    )
    if replayed is not None:
        return replayed
    repo.acquire_catalog_advisory_lock(session)
    replayed = _lookup_replay(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
    )
    if replayed is not None:
        return replayed
    rows = repo.list_all_skills(session)
    name = display_text(payload.name)
    if not name:
        raise _err("validation_error", 422)
    aliases = _alias_list_or_validation_error(name, payload.skill_key, list(payload.aliases))
    skill_id = uuid.uuid4()
    _check_target_conflicts(
        rows,
        target_id=skill_id,
        target_skill_key=payload.skill_key,
        target_name=name,
        target_aliases=aliases,
        target_origin="user_created",
        target_status="active",
    )
    now = _now()
    skill = SkillCatalog(
        id=skill_id,
        skill_key=payload.skill_key,
        name=name,
        description=payload.description,
        category=payload.category,
        aliases_json=aliases,
        taxonomy_version=TAXONOMY_VERSION,
        origin="user_created",
        status="active",
        created_at=now,
        updated_at=now,
    )
    repo.insert_skill(session, skill)
    response = _summary_dto(skill)
    idem.record_success(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
        resource_type="skill",
        resource_id=skill.id,
        response_status=201,
        response_json=response,
    )
    return 201, response


def update_skill(
    session: Session,
    *,
    skill_id: uuid.UUID,
    payload: SkillUpdate,
    idempotency_key: str,
    request_hash_value: str,
) -> tuple[int, dict[str, Any]]:
    operation = f"skills.update:{skill_id}"
    replayed = _lookup_replay(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
    )
    if replayed is not None:
        return replayed
    repo.acquire_catalog_advisory_lock(session)
    replayed = _lookup_replay(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
    )
    if replayed is not None:
        return replayed
    skill = repo.get_skill_for_update(session, skill_id=skill_id)
    if skill is None:
        raise _err("skill_not_found", 404)
    if skill.origin == "seed":
        raise _err("seed_skill_immutable", 403)
    provided = payload.model_fields_set
    new_name = (
        display_text(payload.name)
        if "name" in provided and payload.name is not None
        else skill.name
    )
    if not new_name:
        raise _err("validation_error", 422)
    new_description = payload.description if "description" in provided else skill.description
    new_category = (
        payload.category
        if "category" in provided and payload.category is not None
        else skill.category
    )
    new_aliases = (
        _alias_list_or_validation_error(new_name, skill.skill_key, list(payload.aliases))
        if "aliases" in provided and payload.aliases is not None
        else _alias_list_or_validation_error(new_name, skill.skill_key, list(skill.aliases_json))
    )
    rows = repo.list_all_skills(session)
    _check_target_conflicts(
        rows,
        target_id=skill.id,
        target_skill_key=skill.skill_key,
        target_name=new_name,
        target_aliases=new_aliases,
        target_origin=skill.origin,
        target_status=skill.status,
    )
    skill.name = new_name
    skill.description = new_description
    skill.category = new_category
    skill.aliases_json = new_aliases
    skill.updated_at = _next_updated_at(skill.updated_at)
    session.flush()
    response = _summary_dto(skill)
    idem.record_success(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
        resource_type="skill",
        resource_id=skill.id,
        response_status=200,
        response_json=response,
    )
    return 200, response


def _set_status(
    session: Session,
    *,
    skill_id: uuid.UUID,
    target_status: str,
    idempotency_key: str,
    request_hash_value: str,
) -> tuple[int, dict[str, Any]]:
    verb = "deprecate" if target_status == "deprecated" else "restore"
    operation = f"skills.{verb}:{skill_id}"
    replayed = _lookup_replay(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
    )
    if replayed is not None:
        return replayed
    repo.acquire_catalog_advisory_lock(session)
    replayed = _lookup_replay(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
    )
    if replayed is not None:
        return replayed
    skill = repo.get_skill_for_update(session, skill_id=skill_id)
    if skill is None:
        raise _err("skill_not_found", 404)
    if skill.origin == "seed":
        raise _err("seed_skill_immutable", 403)
    expected = "active" if target_status == "deprecated" else "deprecated"
    if skill.status != expected:
        raise _err("invalid_state_transition", 409)
    if target_status == "active":
        rows = repo.list_all_skills(session)
        _check_target_conflicts(
            rows,
            target_id=skill.id,
            target_skill_key=skill.skill_key,
            target_name=skill.name,
            target_aliases=list(skill.aliases_json),
            target_origin=skill.origin,
            target_status="active",
        )
    skill.status = target_status
    skill.updated_at = _next_updated_at(skill.updated_at)
    session.flush()
    response = _summary_dto(skill)
    idem.record_success(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
        resource_type="skill",
        resource_id=skill.id,
        response_status=200,
        response_json=response,
    )
    return 200, response


def deprecate_skill(
    session: Session,
    *,
    skill_id: uuid.UUID,
    idempotency_key: str,
    request_hash_value: str,
) -> tuple[int, dict[str, Any]]:
    return _set_status(
        session,
        skill_id=skill_id,
        target_status="deprecated",
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
    )


def restore_skill(
    session: Session,
    *,
    skill_id: uuid.UUID,
    idempotency_key: str,
    request_hash_value: str,
) -> tuple[int, dict[str, Any]]:
    return _set_status(
        session,
        skill_id=skill_id,
        target_status="active",
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
    )


class SeedCatalogService:
    """Internal controlled seed import (no HTTP route; D02-A §2.3)."""

    @staticmethod
    def load_package(path: Path | None = None) -> SeedPackage:
        package_path = path or SEED_PATH
        try:
            raw = json.loads(package_path.read_text(encoding="utf-8"))
            return SeedPackage.model_validate(raw)
        except (OSError, ValueError, ValidationError) as exc:
            raise _err("internal_error", 500) from exc

    @staticmethod
    def canonical_package(package: SeedPackage) -> dict[str, Any]:
        skills = sorted(package.skills, key=lambda s: s.skill_key)
        return {
            "taxonomy_version": package.taxonomy_version,
            "seed_version": package.seed_version,
            "skills": [
                {
                    "skill_key": skill.skill_key,
                    "name": skill.name,
                    "description": skill.description,
                    "category": skill.category,
                    "aliases": list(skill.aliases),
                }
                for skill in skills
            ],
        }

    @staticmethod
    def package_hash(package: SeedPackage) -> str:
        return sha256_hex(SeedCatalogService.canonical_package(package))

    @staticmethod
    def _seed_conflict(*, conflicting_entries: list[CatalogEntry], reason: str) -> AppError:
        code = (
            "catalog_conflict"
            if any(entry.origin == "user_created" for entry in conflicting_entries)
            else "catalog_seed_conflict"
        )
        return _err(
            code,
            409,
            details={
                "reason": reason,
                "conflicting_skill_keys": sorted(
                    {entry.skill_key for entry in conflicting_entries}
                ),
                "existing_skill_ids": sorted(str(entry.skill_id) for entry in conflicting_entries),
            },
        )

    @staticmethod
    def _all_token_conflicts(entries: list[CatalogEntry]) -> list[CatalogEntry]:
        seen: dict[str, uuid.UUID] = {}
        conflicted_ids: set[uuid.UUID] = set()
        by_id: dict[uuid.UUID, CatalogEntry] = {entry.skill_id: entry for entry in entries}
        for entry in entries:
            tokens = {entry.skill_key, normalize_text(entry.name)}
            tokens.update(normalize_text(alias) for alias in entry.aliases if normalize_text(alias))
            for token in tokens:
                owner = seen.get(token)
                if owner is not None and owner != entry.skill_id:
                    conflicted_ids.add(owner)
                    conflicted_ids.add(entry.skill_id)
                else:
                    seen[token] = entry.skill_id
        return [by_id[entry_id] for entry_id in conflicted_ids]

    @staticmethod
    def _replay_or_conflict(
        session: Session,
        *,
        operation: str,
        idempotency_key: str,
        package_hash: str,
    ) -> tuple[int, dict[str, Any]] | None:
        existing = idem.lookup(session, operation=operation, idempotency_key=idempotency_key)
        if existing is None:
            return None
        if existing.request_hash != package_hash:
            raise _err(
                "idempotency_conflict",
                409,
                details={"reason": "seed_version_conflict"},
            )
        return idem.replay(existing, request_hash_value=package_hash)

    @staticmethod
    def import_seed(
        session: Session,
        *,
        package: SeedPackage | dict[str, Any] | None = None,
    ) -> tuple[int, dict[str, Any]]:
        if package is None:
            pkg = SeedCatalogService.load_package()
        elif isinstance(package, SeedPackage):
            pkg = package
        else:
            try:
                pkg = SeedPackage.model_validate(package)
            except ValidationError as exc:
                raise _err("validation_error", 422) from exc
        package_hash = SeedCatalogService.package_hash(pkg)
        idempotency_key = f"seed:{pkg.seed_version}"
        operation = SEED_OPERATION
        replayed = SeedCatalogService._replay_or_conflict(
            session,
            operation=operation,
            idempotency_key=idempotency_key,
            package_hash=package_hash,
        )
        if replayed is not None:
            return replayed
        repo.acquire_catalog_advisory_lock(session)
        replayed = SeedCatalogService._replay_or_conflict(
            session,
            operation=operation,
            idempotency_key=idempotency_key,
            package_hash=package_hash,
        )
        if replayed is not None:
            return replayed
        rows = repo.list_all_skills(session)
        by_key = {row.skill_key: row for row in rows}
        prepared: list[tuple[str, str, str | None, str, list[str]]] = []
        for seed_skill in sorted(pkg.skills, key=lambda s: s.skill_key):
            name = display_text(seed_skill.name)
            if not name:
                raise _err("validation_error", 422)
            aliases = _alias_list_or_validation_error(
                name, seed_skill.skill_key, list(seed_skill.aliases)
            )
            prepared.append(
                (
                    seed_skill.skill_key,
                    name,
                    seed_skill.description,
                    seed_skill.category,
                    aliases,
                )
            )
        # Full-directory mirror after applying this package (atomic precheck).
        mirror_entries = [_row_entry(row) for row in rows]
        for skill_key, name, _description, _category, aliases in prepared:
            existing = by_key.get(skill_key)
            if existing is not None:
                if existing.origin != "seed":
                    raise _err(
                        "catalog_conflict",
                        409,
                        details={
                            "reason": "seed_conflict_user_created",
                            "conflicting_skill_keys": [skill_key],
                            "existing_skill_ids": [str(existing.id)],
                        },
                    )
                mirror_entries = [
                    entry for entry in mirror_entries if entry.skill_id != existing.id
                ]
                mirror_entries.append(
                    CatalogEntry(
                        skill_id=existing.id,
                        skill_key=existing.skill_key,
                        name=name,
                        aliases=tuple(aliases),
                        origin=existing.origin,
                        status=existing.status,
                    )
                )
            else:
                mirror_entries.append(
                    CatalogEntry(
                        skill_id=uuid.uuid4(),
                        skill_key=skill_key,
                        name=name,
                        aliases=tuple(aliases),
                        origin="seed",
                        status="active",
                    )
                )
        conflicts = SeedCatalogService._all_token_conflicts(mirror_entries)
        if conflicts:
            seed_only = all(entry.origin == "seed" for entry in conflicts)
            reason = "seed_conflict_seed" if seed_only else "seed_conflict_user_created"
            raise SeedCatalogService._seed_conflict(conflicting_entries=conflicts, reason=reason)
        now = _now()
        inserted = 0
        updated = 0
        for skill_key, name, description, category, aliases in prepared:
            existing = by_key.get(skill_key)
            if existing is None:
                repo.insert_skill(
                    session,
                    SkillCatalog(
                        id=uuid.uuid4(),
                        skill_key=skill_key,
                        name=name,
                        description=description,
                        category=category,
                        aliases_json=aliases,
                        taxonomy_version=TAXONOMY_VERSION,
                        origin="seed",
                        status="active",
                        created_at=now,
                        updated_at=now,
                    ),
                )
                inserted += 1
            else:
                existing.name = name
                existing.description = description
                existing.category = category
                existing.aliases_json = aliases
                existing.updated_at = _next_updated_at(existing.updated_at)
                updated += 1
        session.flush()
        report = {
            "seed_version": pkg.seed_version,
            "taxonomy_version": pkg.taxonomy_version,
            "seed_package_hash": package_hash,
            "inserted": inserted,
            "updated": updated,
            "total": len(prepared),
        }
        resource_id = uuid.uuid5(uuid.NAMESPACE_URL, f"seed:{pkg.seed_version}")
        idem.record_success(
            session,
            operation=operation,
            idempotency_key=idempotency_key,
            request_hash_value=package_hash,
            resource_type="seed_import",
            resource_id=resource_id,
            response_status=201,
            response_json=report,
        )
        return 201, report

    @staticmethod
    def _set_seed_status(session: Session, *, skill_key: str, target_status: str) -> SkillCatalog:
        repo.acquire_catalog_advisory_lock(session)
        rows = repo.list_all_skills(session)
        target = next((row for row in rows if row.skill_key == skill_key), None)
        if target is None:
            raise _err("skill_not_found", 404)
        if target.origin != "seed":
            raise _err("seed_skill_immutable", 403)
        if target.status == target_status:
            raise _err("invalid_state_transition", 409)
        if target_status == "active":
            entries = [_row_entry(row) for row in rows]
            conflicts = SeedCatalogService._all_token_conflicts(entries)
            conflicts = [entry for entry in conflicts if entry.skill_id != target.id]
            if conflicts:
                raise SeedCatalogService._seed_conflict(
                    conflicting_entries=conflicts, reason="seed_conflict_seed"
                )
        target.status = target_status
        target.updated_at = _next_updated_at(target.updated_at)
        session.flush()
        return target

    @staticmethod
    def deprecate_seed(session: Session, *, skill_key: str) -> SkillCatalog:
        return SeedCatalogService._set_seed_status(
            session, skill_key=skill_key, target_status="deprecated"
        )

    @staticmethod
    def restore_seed(session: Session, *, skill_key: str) -> SkillCatalog:
        return SeedCatalogService._set_seed_status(
            session, skill_key=skill_key, target_status="active"
        )
