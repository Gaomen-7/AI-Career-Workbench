"""MVP Resume service (AR-02 / AR-04).

Traceable targeted-resume generation from a confirmed and fresh Career Pack,
owner-scoped reads, user-selected content editing with optimistic concurrency
and server-side source-reference validation, confirmation lifecycle, freshness
detection, and minimal-disclosure Markdown/print projection.
"""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.canonical import SerializationError, sha256_hex
from app.core.errors import AppError
from app.domain.career_pack.entities import CareerPack
from app.domain.career_pack.enums import CareerPackStatus, SectionCode
from app.domain.profile.entities import (
    CareerSkillEvidence,
    EducationRecord,
    ProfileSkill,
    WorkExperienceRecord,
)
from app.domain.resume.document import (
    ResumeIntegrityError,
    ResumeReferenceError,
    build_external_document,
    check_reference_policy,
    render_markdown,
    resume_snapshot_fingerprint,
    validate_content,
    validate_source_snapshot,
)
from app.domain.resume.entities import Resume
from app.domain.resume.enums import (
    RESUME_CONTENT_SCHEMA_VERSION,
    RESUME_RULE_VERSION,
    RESUME_SNAPSHOT_SCHEMA_VERSION,
    RESUME_TEMPLATE_VERSION,
    ResumeStatus,
)
from app.domain.resume.schemas import ResumeCreate, ResumeUpdate
from app.repositories import career_packs as pack_repo
from app.repositories import career_profiles as career_repo
from app.repositories import gap_analyses as gap_repo
from app.repositories import resumes as resume_repo
from app.repositories import skill_catalog as catalog_repo
from app.repositories import skill_mappings as mapping_repo
from app.services import career_packs as pack_service
from app.services import p3_idempotency as idem

_MESSAGES = {
    "career_pack_not_found": "Career pack not found",
    "career_pack_not_confirmed": "Career pack must be confirmed before creating a resume",
    "career_pack_superseded": "Career pack was superseded; use the latest confirmed version",
    "career_pack_stale": "Career pack inputs changed; regenerate and confirm a new career pack",
    "career_pack_integrity_error": "Career pack integrity check failed",
    "resume_not_found": "Resume not found",
    "resume_not_confirmed": "Only a confirmed resume can be exported or printed",
    "resume_superseded": "Resume was superseded by a newer confirmed version",
    "resume_stale": "Resume inputs changed; generate and confirm a new resume draft",
    "resume_integrity_error": "Resume integrity check failed",
    "invalid_state_transition": "Current state does not allow this operation",
    "version_conflict": "Resume was modified by another request",
    "idempotency_conflict": "Idempotency-Key was already used with a different request",
    "validation_error": "Request validation failed",
    "internal_error": "Internal server error",
}

_FRESHNESS_ORDER = [
    "career_pack_status",
    "career_pack_fingerprint",
    "career_pack_content_digest",
    "career_pack_freshness",
    "template_version",
    "resume_rule_version",
]


def _err(code: str, status: int, details: dict[str, Any] | None = None) -> AppError:
    return AppError(code, _MESSAGES.get(code, "Request failed"), status, details=details)


def _integrity() -> AppError:
    return _err("resume_integrity_error", 422)


def _now() -> datetime:
    return datetime.now(UTC)


def _ts(value: datetime | None) -> str:
    if value is None:
        return ""
    return value.astimezone(UTC).isoformat()


def _next_updated_at(old: datetime) -> datetime:
    return max(_now(), old + timedelta(microseconds=1))


def _lookup_replay(
    session: Session, *, operation: str, idempotency_key: str, request_hash_value: str
) -> tuple[int, dict[str, Any]] | None:
    existing = idem.lookup(session, operation=operation, idempotency_key=idempotency_key)
    if existing is None:
        return None
    return idem.replay(existing, request_hash_value=request_hash_value)


def _date_out(value: date | None, precision: str | None) -> str | None:
    if value is None:
        return None
    if precision == "day":
        return value.strftime("%Y-%m-%d")
    return value.strftime("%Y-%m")


# ---------------------------------------------------------------------------
# Stored structure validation + DTO helpers
# ---------------------------------------------------------------------------


def _validated_resume(resume: Resume) -> tuple[dict[str, Any], dict[str, Any]]:
    try:
        snapshot = validate_source_snapshot(resume.source_snapshot_json)
        content = validate_content(resume.content_json)
        if resume_snapshot_fingerprint(snapshot) != resume.input_fingerprint:
            raise ResumeIntegrityError("input_fingerprint mismatch")
        if snapshot["career_pack"]["id"] != str(resume.career_pack_id):
            raise ResumeIntegrityError("career_pack id mismatch")
        if snapshot["gap_analysis"]["id"] != str(resume.gap_analysis_id):
            raise ResumeIntegrityError("gap_analysis id mismatch")
        if snapshot["career_profile_revision"]["id"] != str(resume.career_profile_revision_id):
            raise ResumeIntegrityError("career_profile_revision id mismatch")
        if snapshot["jd_analysis"]["id"] != str(resume.jd_analysis_id):
            raise ResumeIntegrityError("jd_analysis id mismatch")
        if snapshot["mapping_set"]["id"] != str(resume.mapping_set_id):
            raise ResumeIntegrityError("mapping_set id mismatch")
        if snapshot["job"]["revision_id"] != str(resume.job_revision_id):
            raise ResumeIntegrityError("job_revision id mismatch")
        if snapshot["template_version"] != resume.template_version:
            raise ResumeIntegrityError("template_version mismatch")
        if snapshot["rule_version"] != resume.rule_version:
            raise ResumeIntegrityError("rule_version mismatch")
    except ResumeIntegrityError as exc:
        raise _integrity() from exc
    return snapshot, content


def _pack_sections(session: Session, resume: Resume) -> dict[str, Any]:
    """Load the source pack's validated sections (used for candidate building)."""
    pack = session.get(CareerPack, resume.career_pack_id)
    if pack is None:
        raise _integrity()
    try:
        _snapshot, sections = pack_service.validated_pack_parts(pack)
    except AppError as exc:
        raise _integrity() from exc
    return sections


def _counts(content: dict[str, Any]) -> dict[str, int]:
    return {
        "skill_count": len(content["skills"]),
        "experience_count": len(content["experiences"]),
        "education_count": len(content["education"]),
        "filled_basics_count": sum(
            1
            for key in ("full_name", "email", "phone", "location")
            if content["basics"].get(key)
        )
        + len(content["basics"]["links"]),
    }


def _source_meta(snapshot: dict[str, Any]) -> dict[str, Any]:
    return {
        "career_pack_version": snapshot["career_pack"]["version"],
        "gap_analysis_version": snapshot["gap_analysis"]["version"],
        "profile_revision_version": snapshot["career_profile_revision"]["version"],
        "jd_analysis_version": snapshot["jd_analysis"]["version"],
        "job_revision_version": snapshot["job"]["revision_version"],
        "job_title": snapshot["job"]["title"],
    }


def _summary_dto(resume: Resume) -> dict[str, Any]:
    snapshot, content = _validated_resume(resume)
    return {
        "id": str(resume.id),
        "career_pack_id": str(resume.career_pack_id),
        "version": resume.version,
        "status": resume.status,
        "template_version": resume.template_version,
        "rule_version": resume.rule_version,
        "input_fingerprint": resume.input_fingerprint,
        "source": _source_meta(snapshot),
        "counts": _counts(content),
        "created_at": _ts(resume.created_at),
        "updated_at": _ts(resume.updated_at),
        "confirmed_at": _ts(resume.confirmed_at) or None,
    }


def _owner_resume(
    session: Session, *, owner_id: str, resume_id: uuid.UUID, for_update: bool = False
) -> Resume:
    resume = resume_repo.get_resume_for_owner(
        session, owner_id=owner_id, resume_id=resume_id, for_update=for_update
    )
    if resume is None:
        raise _err("resume_not_found", 404)
    return resume


# ---------------------------------------------------------------------------
# Candidates (internal, owner-only) + allowed source references
# ---------------------------------------------------------------------------


def _block_provenance_ref(block: dict[str, Any], ref_type: str) -> str | None:
    for entry in block.get("provenance", []):
        if isinstance(entry, dict) and entry.get("ref_type") == ref_type:
            ref_id = entry.get("ref_id")
            return ref_id if isinstance(ref_id, str) else None
    return None


def _snippet(text: str | None, limit: int = 160) -> str:
    cleaned = (text or "").strip()
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: limit - 1].rstrip() + "…"


def _build_candidates(
    session: Session,
    *,
    snapshot: dict[str, Any],
    revision_id: uuid.UUID,
    gap_analysis_id: uuid.UUID,
    sections: dict[str, Any],
) -> dict[str, Any]:
    analysis_id = uuid.UUID(str(snapshot["jd_analysis"]["id"]))
    requirements = mapping_repo.requirements_for_analysis(session, analysis_id)
    req_by_id = {str(req.id): req for req in requirements}
    items = gap_repo.items_for_analysis(session, gap_analysis_id)
    item_by_id = {str(item.id): item for item in items}
    children = career_repo.revision_children(session, revision_id)
    profile_skills: list[ProfileSkill] = list(children["profile_skills"])
    ps_by_id = {str(ps.id): ps for ps in profile_skills}
    evidence_by_id = {str(ev.id): ev for ev in children["career_skill_evidence"]}
    work_rows: list[WorkExperienceRecord] = list(children["work_experience_records"])
    edu_rows: list[EducationRecord] = list(children["education_records"])

    skill_ids: list[uuid.UUID] = [
        item.target_skill_id for item in items if item.target_skill_id is not None
    ]
    skill_ids.extend(ps.skill_id for ps in profile_skills)
    unique_skill_ids = list(dict.fromkeys(skill_ids))
    catalog_rows = catalog_repo.skills_by_ids(session, unique_skill_ids)
    skill_name_by_id = {key: row.name for key, row in catalog_rows.items()}

    rf_section = next(
        (
            sec
            for sec in sections.get("sections", [])
            if sec.get("code") == SectionCode.RESUME_FOCUS.value
        ),
        None,
    )
    rf_blocks: list[dict[str, Any]] = list(rf_section.get("blocks", [])) if rf_section else []

    skill_candidates: list[dict[str, Any]] = []
    experience_candidates: list[dict[str, Any]] = []
    summary_hints: list[dict[str, Any]] = []
    blocked: list[dict[str, Any]] = []
    matched_profile_skill_ids: set[str] = set()

    for block in rf_blocks:
        item_id = _block_provenance_ref(block, "gap_item")
        item = item_by_id.get(item_id or "")
        if item is None:
            raise _integrity()
        req = req_by_id.get(str(item.requirement_id))
        if req is None:
            raise _integrity()
        block_kind = str(block.get("kind") or "")
        item_kind = item.item_kind
        ps = ps_by_id.get(str(item.profile_skill_id)) if item.profile_skill_id else None
        if ps is not None:
            matched_profile_skill_ids.add(str(ps.id))
        skill_name = (
            skill_name_by_id.get(item.target_skill_id)
            if item.target_skill_id is not None
            else None
        )
        supporting: list[dict[str, Any]] = []
        ev_summary = item.evidence_summary_json
        ev_summary = ev_summary if isinstance(ev_summary, dict) else {}
        raw_items = ev_summary.get("evidence_items") or []
        if isinstance(raw_items, list):
            for state in raw_items:
                if not isinstance(state, dict) or not state.get("counts_as_capability_support"):
                    continue
                ev_row = evidence_by_id.get(str(state.get("career_skill_evidence_id")))
                if isinstance(ev_row, CareerSkillEvidence):
                    supporting.append(
                        {
                            "id": str(ev_row.id),
                            "evidence_kind": ev_row.evidence_kind,
                            "snippet": _snippet(ev_row.note or ev_row.source_reference or ""),
                        }
                    )

        alignment = {
            "item_kind": item_kind,
            "requirement_id": str(req.id),
            "requirement_name": req.name,
            "block_id": str(block.get("block_id") or ""),
            "block_kind": block_kind,
        }
        if (
        item_kind == "no_gap"
        and ps is not None
        and block_kind in ("existing_claim", "user_edited")
    ):
            origin = (
            "existing_claim" if block_kind == "existing_claim" else "user_edited_unverified"
        )
            skill_candidates.append(
                {
                    "candidate_key": f"skill:{item.id}",
                    "name": skill_name or req.name,
                    "source_ref": {"ref_type": "profile_skill", "ref_id": str(ps.id)},
                    "self_assessed_theory_level": ps.self_assessed_theory_level,
                    "self_assessed_practice_level": ps.self_assessed_practice_level,
                    "supporting_evidence_count": len(supporting),
                    "jd_alignment": alignment,
                    "origin": origin,
                    "selectable": True,
                }
            )
            summary_hints.append(
                {
                    "block_id": str(block.get("block_id") or ""),
                    "title": str(block.get("title") or ""),
                    "content": str(block.get("content") or ""),
                    "block_kind": block_kind,
                    "origin": origin,
                }
            )
            for ev in supporting:
                experience_candidates.append(
                    {
                        "candidate_key": f"evidence:{ev['id']}",
                        "kind": "project",
                        "organization": None,
                        "role_title": f"{skill_name or req.name} · 用户自述证据",
                        "start_date": None,
                        "end_date": None,
                        "is_current": False,
                        "description": ev["snippet"],
                        "highlights": [],
                        "source_ref": {"ref_type": "profile_evidence", "ref_id": ev["id"]},
                        "origin": "profile_evidence",
                        "selectable": True,
                        "related_block_id": str(block.get("block_id") or ""),
                    }
                )
        else:
            blocked.append(
                {
                    "block_id": str(block.get("block_id") or ""),
                    "title": str(block.get("title") or ""),
                    "content": str(block.get("content") or ""),
                    "block_kind": block_kind,
                    "item_kind": item_kind,
                    "requirement_name": req.name,
                    "reason": (
                        item_kind
                        if item_kind != "no_gap"
                        else "not_supported_by_declaration"
                    ),
                }
            )

    for ps in profile_skills:
        if str(ps.id) in matched_profile_skill_ids:
            continue
        name = skill_name_by_id.get(ps.skill_id)
        if not name:
            raise _integrity()
        supporting_count = sum(
            1
            for ev in children["career_skill_evidence"]
            if ev.profile_skill_id == ps.id and ev.support_role in ("primary", "supporting")
        )
        skill_candidates.append(
            {
                "candidate_key": f"skill-free:{ps.id}",
                "name": name,
                "source_ref": {"ref_type": "profile_skill", "ref_id": str(ps.id)},
                "self_assessed_theory_level": ps.self_assessed_theory_level,
                "self_assessed_practice_level": ps.self_assessed_practice_level,
                "supporting_evidence_count": supporting_count,
                "jd_alignment": None,
                "origin": "profile_declared",
                "selectable": True,
            }
        )

    for rec in work_rows:
        experience_candidates.append(
            {
                "candidate_key": f"work:{rec.id}",
                "kind": "work",
                "organization": rec.organization,
                "role_title": rec.role_title,
                "start_date": _date_out(rec.start_date, rec.start_date_precision),
                "end_date": _date_out(rec.end_date, rec.end_date_precision),
                "is_current": rec.is_current,
                "description": rec.description,
                "highlights": list(rec.highlights_json or []),
                "source_ref": {"ref_type": "work_experience_record", "ref_id": str(rec.id)},
                "origin": "profile_work",
                "selectable": True,
                "related_block_id": None,
            }
        )

    education_candidates: list[dict[str, Any]] = []
    for rec in edu_rows:
        education_candidates.append(
            {
                "candidate_key": f"education:{rec.id}",
                "institution": rec.institution,
                "degree": rec.degree,
                "field_of_study": rec.field_of_study,
                "start_date": _date_out(rec.start_date, rec.start_date_precision),
                "end_date": _date_out(rec.end_date, rec.end_date_precision),
                "is_current": rec.is_current,
                "description": rec.description,
                "highlights": list(rec.highlights_json or []),
                "source_ref": {"ref_type": "education_record", "ref_id": str(rec.id)},
                "origin": "profile_education",
                "selectable": True,
            }
        )

    return {
        "skills": skill_candidates,
        "experiences": experience_candidates,
        "education": education_candidates,
        "summary_hints": summary_hints,
        "blocked": blocked,
    }


def _allowed_refs(candidates: dict[str, Any]) -> dict[str, set[str]]:
    allowed: dict[str, set[str]] = {
        "profile_skill": set(),
        "work_experience_record": set(),
        "education_record": set(),
        "profile_evidence": set(),
    }
    for entry in candidates["skills"]:
        if entry.get("selectable"):
            allowed["profile_skill"].add(str(entry["source_ref"]["ref_id"]))
    for entry in candidates["experiences"]:
        if entry.get("selectable"):
            ref = entry["source_ref"]
            allowed[str(ref["ref_type"])].add(str(ref["ref_id"]))
    for entry in candidates["education"]:
        if entry.get("selectable"):
            allowed["education_record"].add(str(entry["source_ref"]["ref_id"]))
    return allowed


# ---------------------------------------------------------------------------
# Freshness
# ---------------------------------------------------------------------------


def _compute_resume_freshness(
    session: Session, *, resume: Resume, snapshot: dict[str, Any], owner_id: str
) -> dict[str, Any]:
    changed: list[str] = []
    pack = session.get(CareerPack, resume.career_pack_id)
    pack_confirmed = False
    if pack is None or pack.status != CareerPackStatus.CONFIRMED.value:
        changed.append("career_pack_status")
    else:
        newer = session.execute(
            select(CareerPack.id)
            .where(
                CareerPack.gap_analysis_id == pack.gap_analysis_id,
                CareerPack.status == CareerPackStatus.CONFIRMED.value,
                CareerPack.version > pack.version,
            )
            .limit(1)
        ).first()
        if newer is not None:
            changed.append("career_pack_status")
        else:
            pack_confirmed = True
    if pack is not None:
        snap_ref = snapshot["career_pack"]
        refs_match = (
            str(pack.id) == snap_ref["id"]
            and pack.version == snap_ref["version"]
            and str(pack.gap_analysis_id) == snapshot["gap_analysis"]["id"]
            and str(pack.career_profile_revision_id) == snapshot["career_profile_revision"]["id"]
            and str(pack.jd_analysis_id) == snapshot["jd_analysis"]["id"]
            and str(pack.mapping_set_id) == snapshot["mapping_set"]["id"]
            and str(pack.job_revision_id) == snapshot["job"]["revision_id"]
        )
        if not refs_match or pack.input_fingerprint != snap_ref["input_fingerprint"]:
            changed.append("career_pack_fingerprint")
        try:
            _snap, sections = pack_service.validated_pack_parts(pack)
            digest = sha256_hex(sections)
        except (AppError, SerializationError):
            changed.append("career_pack_content_digest")
        else:
            if digest != snap_ref["content_digest"]:
                changed.append("career_pack_content_digest")
        if pack_confirmed:
            try:
                pack_fresh = pack_service.compute_pack_freshness(
                    session, pack=pack, owner_id=owner_id
                )
            except AppError:
                changed.append("career_pack_freshness")
            else:
                if not pack_fresh["matches_current_inputs"]:
                    changed.append("career_pack_freshness")
    if (
        resume.template_version != snapshot["template_version"]
        or snapshot["template_version"] != RESUME_TEMPLATE_VERSION
    ):
        changed.append("template_version")
    if (
        resume.rule_version != snapshot["rule_version"]
        or snapshot["rule_version"] != RESUME_RULE_VERSION
    ):
        changed.append("resume_rule_version")
    deduped = sorted(set(changed), key=_FRESHNESS_ORDER.index)
    return {"matches_current_inputs": len(deduped) == 0, "changed_inputs": deduped}


def _detail_dto(
    session: Session,
    resume: Resume,
    *,
    owner_id: str,
    include_candidates: bool = True,
    include_freshness: bool = True,
) -> dict[str, Any]:
    snapshot, content = _validated_resume(resume)
    dto: dict[str, Any] = {
        "id": str(resume.id),
        "career_pack_id": str(resume.career_pack_id),
        "gap_analysis_id": str(resume.gap_analysis_id),
        "career_profile_revision_id": str(resume.career_profile_revision_id),
        "job_revision_id": str(resume.job_revision_id),
        "jd_analysis_id": str(resume.jd_analysis_id),
        "mapping_set_id": str(resume.mapping_set_id),
        "version": resume.version,
        "status": resume.status,
        "template_version": resume.template_version,
        "rule_version": resume.rule_version,
        "input_fingerprint": resume.input_fingerprint,
        "source": _source_meta(snapshot),
        "content": content,
        "counts": _counts(content),
        "created_at": _ts(resume.created_at),
        "updated_at": _ts(resume.updated_at),
        "confirmed_at": _ts(resume.confirmed_at) or None,
    }
    if include_candidates:
        sections = _pack_sections(session, resume)
        dto["candidates"] = _build_candidates(
            session,
            snapshot=snapshot,
            revision_id=resume.career_profile_revision_id,
            gap_analysis_id=resume.gap_analysis_id,
            sections=sections,
        )
    if include_freshness:
        dto["freshness"] = _compute_resume_freshness(
            session, resume=resume, snapshot=snapshot, owner_id=owner_id
        )
    return dto


# ---------------------------------------------------------------------------
# Service operations
# ---------------------------------------------------------------------------


def _empty_content(job_title: str | None) -> dict[str, Any]:
    return {
        "schema_version": RESUME_CONTENT_SCHEMA_VERSION,
        "basics": {"full_name": None, "email": None, "phone": None, "location": None, "links": []},
        "target_role": (job_title or "").strip() or None,
        "headline": None,
        "summary": None,
        "skills": [],
        "experiences": [],
        "education": [],
    }


def generate_resume(
    session: Session,
    *,
    owner_id: str,
    payload: ResumeCreate,
    idempotency_key: str,
    request_hash_value: str,
) -> tuple[int, dict[str, Any]]:
    operation = "resumes:create"
    replay = _lookup_replay(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
    )
    if replay is not None:
        return replay

    catalog_repo.acquire_catalog_advisory_lock(session)
    replay = _lookup_replay(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
    )
    if replay is not None:
        return replay

    pack = pack_repo.get_pack_for_owner(
        session, owner_id=owner_id, pack_id=payload.career_pack_id, for_update=True
    )
    if pack is None:
        raise _err("career_pack_not_found", 404)
    try:
        snapshot_raw, sections = pack_service.validated_pack_parts(pack)
    except AppError as exc:
        raise _err("career_pack_integrity_error", 422) from exc

    if pack.status == CareerPackStatus.DRAFT.value:
        raise _err("career_pack_not_confirmed", 409)
    if pack.status == CareerPackStatus.SUPERSEDED.value:
        raise _err("career_pack_superseded", 409)
    if pack.status != CareerPackStatus.CONFIRMED.value:
        raise _err("career_pack_integrity_error", 422)
    newer_confirmed = session.execute(
        select(CareerPack.id)
        .where(
            CareerPack.gap_analysis_id == pack.gap_analysis_id,
            CareerPack.status == CareerPackStatus.CONFIRMED.value,
            CareerPack.version > pack.version,
        )
        .limit(1)
    ).first()
    if newer_confirmed is not None:
        raise _err("career_pack_superseded", 409)
    pack_fresh = pack_service.compute_pack_freshness(session, pack=pack, owner_id=owner_id)
    if not pack_fresh["matches_current_inputs"]:
        raise _err(
            "career_pack_stale",
            409,
            {"changed_inputs": list(pack_fresh["changed_inputs"])},
        )

    try:
        sections_digest = sha256_hex(sections)
    except SerializationError as exc:
        raise _err("career_pack_integrity_error", 422) from exc
    snapshot: dict[str, Any] = {
        "schema_version": RESUME_SNAPSHOT_SCHEMA_VERSION,
        "career_pack": {
            "id": str(pack.id),
            "version": pack.version,
            "input_fingerprint": pack.input_fingerprint,
            "content_digest": sections_digest,
            "confirmed_at": _ts(pack.confirmed_at),
        },
        "gap_analysis": snapshot_raw["gap_analysis"],
        "career_profile_revision": snapshot_raw["career_profile_revision"],
        "jd_analysis": snapshot_raw["jd_analysis"],
        "mapping_set": snapshot_raw["mapping_set"],
        "job": snapshot_raw["job"],
        "template_version": RESUME_TEMPLATE_VERSION,
        "rule_version": RESUME_RULE_VERSION,
    }
    try:
        validate_source_snapshot(snapshot)
        fingerprint = resume_snapshot_fingerprint(snapshot)
    except (ResumeIntegrityError, SerializationError) as exc:
        raise _integrity() from exc

    existing = resume_repo.lock_resumes_for_pack(session, pack.id)
    version = max((row.version for row in existing), default=0) + 1
    now = _now()
    superseded_any = False
    for row in existing:
        if row.status == ResumeStatus.DRAFT.value:
            row.status = ResumeStatus.SUPERSEDED.value
            row.updated_at = _next_updated_at(row.updated_at)
            superseded_any = True
    if superseded_any:
        session.flush()

    content = _empty_content(snapshot["job"]["title"])
    validate_content(content)
    resume = Resume(
        id=uuid.uuid4(),
        career_pack_id=pack.id,
        gap_analysis_id=pack.gap_analysis_id,
        career_profile_revision_id=pack.career_profile_revision_id,
        job_revision_id=pack.job_revision_id,
        jd_analysis_id=pack.jd_analysis_id,
        mapping_set_id=pack.mapping_set_id,
        version=version,
        status=ResumeStatus.DRAFT.value,
        template_version=RESUME_TEMPLATE_VERSION,
        rule_version=RESUME_RULE_VERSION,
        input_fingerprint=fingerprint,
        source_snapshot_json=snapshot,
        content_json=content,
        created_at=now,
        updated_at=now,
        confirmed_at=None,
    )
    resume_repo.insert_resume(session, resume)
    result = _detail_dto(
        session,
        resume,
        owner_id=owner_id,
        include_candidates=True,
        include_freshness=True,
    )
    idem.record_success(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
        resource_type="resume",
        resource_id=resume.id,
        response_status=201,
        response_json=result,
    )
    return 201, result


def update_resume(
    session: Session,
    *,
    owner_id: str,
    resume_id: uuid.UUID,
    payload: ResumeUpdate,
    idempotency_key: str,
    request_hash_value: str,
) -> tuple[int, dict[str, Any]]:
    operation = f"resumes.update:{resume_id}"
    replay = _lookup_replay(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
    )
    if replay is not None:
        return replay

    catalog_repo.acquire_catalog_advisory_lock(session)
    replay = _lookup_replay(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
    )
    if replay is not None:
        return replay

    resume = _owner_resume(session, owner_id=owner_id, resume_id=resume_id, for_update=True)
    snapshot, _current = _validated_resume(resume)
    if resume.status != ResumeStatus.DRAFT.value:
        raise _err("invalid_state_transition", 409)
    if payload.expected_updated_at != resume.updated_at:
        raise _err("version_conflict", 409)

    content = payload.content.model_dump(mode="json")
    try:
        validate_content(content)
    except ResumeIntegrityError as exc:
        raise _err("validation_error", 422) from exc
    pack_sections = _pack_sections(session, resume)
    candidates = _build_candidates(
        session,
        snapshot=snapshot,
        revision_id=resume.career_profile_revision_id,
        gap_analysis_id=resume.gap_analysis_id,
        sections=pack_sections,
    )
    try:
        check_reference_policy(content, _allowed_refs(candidates))
    except ResumeReferenceError as exc:
        raise _err("validation_error", 422, {"reason": str(exc)}) from exc

    resume.content_json = content
    resume.updated_at = _next_updated_at(resume.updated_at)
    session.flush()
    result = _detail_dto(
        session,
        resume,
        owner_id=owner_id,
        include_candidates=True,
        include_freshness=True,
    )
    idem.record_success(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
        resource_type="resume",
        resource_id=resume.id,
        response_status=200,
        response_json=result,
    )
    return 200, result


def confirm_resume(
    session: Session,
    *,
    owner_id: str,
    resume_id: uuid.UUID,
    idempotency_key: str,
    request_hash_value: str,
) -> tuple[int, dict[str, Any]]:
    operation = f"resumes.confirm:{resume_id}"
    replay = _lookup_replay(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
    )
    if replay is not None:
        return replay

    catalog_repo.acquire_catalog_advisory_lock(session)
    replay = _lookup_replay(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
    )
    if replay is not None:
        return replay

    resume = _owner_resume(session, owner_id=owner_id, resume_id=resume_id, for_update=True)
    snapshot, _content = _validated_resume(resume)
    if resume.status != ResumeStatus.DRAFT.value:
        raise _err("invalid_state_transition", 409)
    scope_rows = resume_repo.lock_resumes_for_pack(session, resume.career_pack_id)
    freshness = _compute_resume_freshness(
        session, resume=resume, snapshot=snapshot, owner_id=owner_id
    )
    if not freshness["matches_current_inputs"]:
        raise _err("resume_stale", 409, {"changed_inputs": list(freshness["changed_inputs"])})
    now = _now()
    superseded_any = False
    for row in scope_rows:
        if row.id == resume.id:
            continue
        if row.status == ResumeStatus.CONFIRMED.value:
            row.status = ResumeStatus.SUPERSEDED.value
            row.updated_at = _next_updated_at(row.updated_at)
            superseded_any = True
    if superseded_any:
        session.flush()
    resume.status = ResumeStatus.CONFIRMED.value
    resume.confirmed_at = now
    resume.updated_at = _next_updated_at(resume.updated_at)
    session.flush()
    result = _detail_dto(
        session,
        resume,
        owner_id=owner_id,
        include_candidates=True,
        include_freshness=True,
    )
    idem.record_success(
        session,
        operation=operation,
        idempotency_key=idempotency_key,
        request_hash_value=request_hash_value,
        resource_type="resume",
        resource_id=resume.id,
        response_status=200,
        response_json=result,
    )
    return 200, result


def list_resumes(
    session: Session,
    *,
    owner_id: str,
    career_pack_id: uuid.UUID | None,
    status: str | None,
    limit: int,
    offset: int,
) -> dict[str, Any]:
    rows = resume_repo.list_resumes(
        session,
        owner_id=owner_id,
        career_pack_id=career_pack_id,
        status=status,
        limit=limit,
        offset=offset,
    )
    return {"items": [_summary_dto(row) for row in rows], "limit": limit, "offset": offset}


def get_resume_detail(
    session,
    *,
    owner_id: str,
    resume_id: uuid.UUID,
    include_freshness: bool,
) -> dict[str, Any]:
    resume = _owner_resume(session, owner_id=owner_id, resume_id=resume_id)
    return _detail_dto(
        session,
        resume,
        owner_id=owner_id,
        include_candidates=True,
        include_freshness=include_freshness,
    )


def _export_gate(
    session: Session, *, owner_id: str, resume_id: uuid.UUID
) -> tuple[Resume, dict[str, Any], dict[str, Any]]:
    resume = _owner_resume(session, owner_id=owner_id, resume_id=resume_id)
    snapshot, content = _validated_resume(resume)
    if resume.status == ResumeStatus.DRAFT.value:
        raise _err("resume_not_confirmed", 409)
    if resume.status == ResumeStatus.SUPERSEDED.value:
        raise _err("resume_superseded", 409)
    if resume.status != ResumeStatus.CONFIRMED.value:
        raise _integrity()
    newer_confirmed = session.execute(
        select(Resume.id)
        .where(
            Resume.career_pack_id == resume.career_pack_id,
            Resume.status == ResumeStatus.CONFIRMED.value,
            Resume.version > resume.version,
        )
        .limit(1)
    ).first()
    if newer_confirmed is not None:
        raise _err("resume_superseded", 409)
    freshness = _compute_resume_freshness(
        session, resume=resume, snapshot=snapshot, owner_id=owner_id
    )
    if not freshness["matches_current_inputs"]:
        raise _err("resume_stale", 409, {"changed_inputs": list(freshness["changed_inputs"])})
    return resume, snapshot, content


def resume_filename(resume: Resume) -> str:
    return f"resume-v{resume.version}-{str(resume.id)[:8]}"


def export_resume_markdown(
    session: Session, *, owner_id: str, resume_id: uuid.UUID
) -> tuple[str, str]:
    """Return (filename, markdown) for the current confirmed, fresh resume."""
    resume, _snapshot, content = _export_gate(session, owner_id=owner_id, resume_id=resume_id)
    document = build_external_document(content)
    markdown = render_markdown(document)
    return f"{resume_filename(resume)}.md", markdown


def get_resume_print_document(
    session: Session, *, owner_id: str, resume_id: uuid.UUID
) -> dict[str, Any]:
    """Filtered external DTO for the dedicated print view (confirmed + fresh only)."""
    resume, snapshot, content = _export_gate(session, owner_id=owner_id, resume_id=resume_id)
    document = build_external_document(content)
    return {
        "filename": resume_filename(resume),
        "version": resume.version,
        "confirmed_at": _ts(resume.confirmed_at),
        "target": snapshot["job"]["title"],
        "resume": document,
    }