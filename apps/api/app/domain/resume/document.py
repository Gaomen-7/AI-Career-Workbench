"""MVP Resume stored-document validation, reference policy, external projection
and deterministic Markdown rendering.

The stored ``content_json`` is user-authored, so every read re-validates its
shape fail-closed (tamper -> integrity error). External projection strips all
internal identifiers/provenance so the print view and Markdown export share one
minimal-disclosure source.
"""

from __future__ import annotations

import re
import uuid
from typing import Any, cast

from app.core.canonical import SerializationError, sha256_hex
from app.domain.resume.enums import (
    DATE_TOKEN_PATTERN,
    EXPERIENCE_REF_TYPES,
    MAX_RESUME_EDUCATION,
    MAX_RESUME_EXPERIENCES,
    MAX_RESUME_HIGHLIGHTS,
    MAX_RESUME_LINKS,
    MAX_RESUME_SKILLS,
    RESUME_CONTENT_SCHEMA_VERSION,
    RESUME_RULE_VERSION,
    RESUME_SNAPSHOT_SCHEMA_VERSION,
    RESUME_TEMPLATE_VERSION,
    ResumeExperienceKind,
)

_HEX64 = re.compile(r"^[0-9a-f]{64}$")
_DATE_RE = re.compile(DATE_TOKEN_PATTERN)
_CONTENT_KEYS = {
    "schema_version",
    "basics",
    "target_role",
    "headline",
    "summary",
    "skills",
    "experiences",
    "education",
}
_BASICS_KEYS = {"full_name", "email", "phone", "location", "links"}
_SKILL_KEYS = {"name", "source_ref", "user_declared"}
_EXPERIENCE_KEYS = {
    "kind",
    "organization",
    "role_title",
    "start_date",
    "end_date",
    "is_current",
    "description",
    "highlights",
    "source_ref",
    "user_declared",
}
_EDUCATION_KEYS = {
    "institution",
    "degree",
    "field_of_study",
    "start_date",
    "end_date",
    "is_current",
    "description",
    "highlights",
    "source_ref",
    "user_declared",
}
_REF_KEYS = {"ref_type", "ref_id"}


class ResumeIntegrityError(ValueError):
    """Stored resume snapshot/content failed structural validation."""


class ResumeReferenceError(ValueError):
    """Content references a source that is not allowed by the resume policy."""


def _is_uuid_str(value: object) -> bool:
    if not isinstance(value, str):
        return False
    try:
        parsed = uuid.UUID(value)
    except (ValueError, TypeError):
        return False
    return str(parsed) == value


def _opt_text(value: object, *, max_len: int) -> bool:
    return value is None or (isinstance(value, str) and len(value) <= max_len)


def _text(value: object, *, max_len: int, nonblank: bool = False) -> bool:
    if not isinstance(value, str) or len(value) > max_len:
        return False
    return (not nonblank) or bool(value.strip())


def _date_token(value: object) -> bool:
    return value is None or (isinstance(value, str) and _DATE_RE.fullmatch(value) is not None)


def _highlights(value: object) -> bool:
    if not isinstance(value, list) or len(value) > MAX_RESUME_HIGHLIGHTS:
        return False
    for item in value:
        if not isinstance(item, str) or not item.strip() or len(item) > 400:
            return False
    return True


def _source_ref(ref: object, *, allowed_types: tuple[str, ...]) -> bool:
    if ref is None:
        return True
    if not isinstance(ref, dict):
        return False
    if set(ref.keys()) != _REF_KEYS:
        return False
    return ref["ref_type"] in allowed_types and _is_uuid_str(ref["ref_id"])


def resume_snapshot_fingerprint(snapshot: dict[str, Any]) -> str:
    try:
        return sha256_hex(snapshot)
    except SerializationError as exc:
        raise ResumeIntegrityError("snapshot is not strict JSON") from exc


def content_digest(content: dict[str, Any]) -> str:
    try:
        return sha256_hex(content)
    except SerializationError as exc:
        raise ResumeIntegrityError("content is not strict JSON") from exc


def validate_source_snapshot(snapshot: object) -> dict[str, Any]:
    if not isinstance(snapshot, dict):
        raise ResumeIntegrityError("snapshot must be an object")
    doc = cast(dict[str, Any], snapshot)
    if doc.get("schema_version") != RESUME_SNAPSHOT_SCHEMA_VERSION:
        raise ResumeIntegrityError("snapshot schema_version mismatch")
    if doc.get("template_version") != RESUME_TEMPLATE_VERSION:
        raise ResumeIntegrityError("snapshot template_version mismatch")
    if doc.get("rule_version") != RESUME_RULE_VERSION:
        raise ResumeIntegrityError("snapshot rule_version mismatch")
    pack = doc.get("career_pack")
    if not isinstance(pack, dict):
        raise ResumeIntegrityError("career_pack missing")
    if not _is_uuid_str(pack.get("id")):
        raise ResumeIntegrityError("career_pack id invalid")
    version = pack.get("version")
    if not isinstance(version, int) or isinstance(version, bool) or version < 1:
        raise ResumeIntegrityError("career_pack version invalid")
    for key in ("input_fingerprint", "content_digest"):
        value = pack.get(key)
        if not isinstance(value, str) or _HEX64.fullmatch(value) is None:
            raise ResumeIntegrityError(f"career_pack {key} invalid")
    if not _text(pack.get("confirmed_at"), max_len=64, nonblank=True):
        raise ResumeIntegrityError("career_pack confirmed_at invalid")
    for name in ("gap_analysis", "jd_analysis"):
        part = doc.get(name)
        if not isinstance(part, dict) or not _is_uuid_str(part.get("id")):
            raise ResumeIntegrityError(f"{name} invalid")
        part_version = part.get("version")
        if not isinstance(part_version, int) or isinstance(part_version, bool) or part_version < 1:
            raise ResumeIntegrityError(f"{name} version invalid")
        digest = part.get("content_digest")
        if not isinstance(digest, str) or _HEX64.fullmatch(digest) is None:
            raise ResumeIntegrityError(f"{name} content_digest invalid")
    for name in ("career_profile_revision", "mapping_set"):
        part = doc.get(name)
        if not isinstance(part, dict) or not _is_uuid_str(part.get("id")):
            raise ResumeIntegrityError(f"{name} invalid")
        part_version = part.get("version")
        if not isinstance(part_version, int) or isinstance(part_version, bool) or part_version < 1:
            raise ResumeIntegrityError(f"{name} version invalid")
        fp = part.get("content_fingerprint")
        if not isinstance(fp, str) or _HEX64.fullmatch(fp) is None:
            raise ResumeIntegrityError(f"{name} content_fingerprint invalid")
    job = doc.get("job")
    if not isinstance(job, dict) or not _is_uuid_str(job.get("id")):
        raise ResumeIntegrityError("job invalid")
    if not _is_uuid_str(job.get("revision_id")):
        raise ResumeIntegrityError("job revision invalid")
    job_rev_version = job.get("revision_version")
    if (
        not isinstance(job_rev_version, int)
        or isinstance(job_rev_version, bool)
        or job_rev_version < 1
    ):
        raise ResumeIntegrityError("job revision_version invalid")
    if not _text(job.get("title"), max_len=200):
        raise ResumeIntegrityError("job title invalid")
    return doc


def validate_content(content: object) -> dict[str, Any]:
    if not isinstance(content, dict):
        raise ResumeIntegrityError("content must be an object")
    doc = cast(dict[str, Any], content)
    if set(doc.keys()) != _CONTENT_KEYS:
        raise ResumeIntegrityError("content keys mismatch")
    if doc.get("schema_version") != RESUME_CONTENT_SCHEMA_VERSION:
        raise ResumeIntegrityError("content schema_version mismatch")
    basics = doc.get("basics")
    if not isinstance(basics, dict) or set(basics.keys()) != _BASICS_KEYS:
        raise ResumeIntegrityError("basics invalid")
    if not _opt_text(basics["full_name"], max_len=120):
        raise ResumeIntegrityError("basics.full_name invalid")
    if not _opt_text(basics["email"], max_len=200):
        raise ResumeIntegrityError("basics.email invalid")
    if not _opt_text(basics["phone"], max_len=60):
        raise ResumeIntegrityError("basics.phone invalid")
    if not _opt_text(basics["location"], max_len=200):
        raise ResumeIntegrityError("basics.location invalid")
    links = basics["links"]
    if not isinstance(links, list) or len(links) > MAX_RESUME_LINKS:
        raise ResumeIntegrityError("basics.links invalid")
    for link in links:
        if not isinstance(link, str) or not link.strip() or len(link) > 300:
            raise ResumeIntegrityError("basics.links invalid")
    for key, max_len in (("target_role", 200), ("headline", 200), ("summary", 2000)):
        if not _opt_text(doc[key], max_len=max_len):
            raise ResumeIntegrityError(f"{key} invalid")

    skills = doc["skills"]
    if not isinstance(skills, list) or len(skills) > MAX_RESUME_SKILLS:
        raise ResumeIntegrityError("skills invalid")
    for entry in skills:
        if not isinstance(entry, dict) or set(entry.keys()) != _SKILL_KEYS:
            raise ResumeIntegrityError("skill entry invalid")
        if not _text(entry["name"], max_len=200, nonblank=True):
            raise ResumeIntegrityError("skill name invalid")
        if not isinstance(entry["user_declared"], bool):
            raise ResumeIntegrityError("skill user_declared invalid")
        if not _source_ref(entry["source_ref"], allowed_types=("profile_skill",)):
            raise ResumeIntegrityError("skill source_ref invalid")
        if (entry["source_ref"] is None) != entry["user_declared"]:
            raise ResumeIntegrityError("skill origin mismatch")

    experiences = doc["experiences"]
    if not isinstance(experiences, list) or len(experiences) > MAX_RESUME_EXPERIENCES:
        raise ResumeIntegrityError("experiences invalid")
    for entry in experiences:
        if not isinstance(entry, dict) or set(entry.keys()) != _EXPERIENCE_KEYS:
            raise ResumeIntegrityError("experience entry invalid")
        if entry["kind"] not in tuple(m.value for m in ResumeExperienceKind):
            raise ResumeIntegrityError("experience kind invalid")
        if not _opt_text(entry["organization"], max_len=300):
            raise ResumeIntegrityError("experience organization invalid")
        if not _opt_text(entry["role_title"], max_len=200):
            raise ResumeIntegrityError("experience role_title invalid")
        if not _date_token(entry["start_date"]) or not _date_token(entry["end_date"]):
            raise ResumeIntegrityError("experience dates invalid")
        if not isinstance(entry["is_current"], bool) or not isinstance(
            entry["user_declared"], bool
        ):
            raise ResumeIntegrityError("experience flags invalid")
        if entry["is_current"] and entry["end_date"] is not None:
            raise ResumeIntegrityError("experience current with end_date")
        if not _opt_text(entry["description"], max_len=2000) or not _highlights(
            entry["highlights"]
        ):
            raise ResumeIntegrityError("experience text invalid")
        if not _source_ref(entry["source_ref"], allowed_types=EXPERIENCE_REF_TYPES):
            raise ResumeIntegrityError("experience source_ref invalid")
        if (entry["source_ref"] is None) != entry["user_declared"]:
            raise ResumeIntegrityError("experience origin mismatch")

    education = doc["education"]
    if not isinstance(education, list) or len(education) > MAX_RESUME_EDUCATION:
        raise ResumeIntegrityError("education invalid")
    for entry in education:
        if not isinstance(entry, dict) or set(entry.keys()) != _EDUCATION_KEYS:
            raise ResumeIntegrityError("education entry invalid")
        if not _text(entry["institution"], max_len=300, nonblank=True):
            raise ResumeIntegrityError("education institution invalid")
        if not _opt_text(entry["degree"], max_len=100):
            raise ResumeIntegrityError("education degree invalid")
        if not _opt_text(entry["field_of_study"], max_len=200):
            raise ResumeIntegrityError("education field_of_study invalid")
        if not _date_token(entry["start_date"]) or not _date_token(entry["end_date"]):
            raise ResumeIntegrityError("education dates invalid")
        if not isinstance(entry["is_current"], bool) or not isinstance(
            entry["user_declared"], bool
        ):
            raise ResumeIntegrityError("education flags invalid")
        if entry["is_current"] and entry["end_date"] is not None:
            raise ResumeIntegrityError("education current with end_date")
        if not _opt_text(entry["description"], max_len=2000) or not _highlights(
            entry["highlights"]
        ):
            raise ResumeIntegrityError("education text invalid")
        if not _source_ref(entry["source_ref"], allowed_types=("education_record",)):
            raise ResumeIntegrityError("education source_ref invalid")
        if (entry["source_ref"] is None) != entry["user_declared"]:
            raise ResumeIntegrityError("education origin mismatch")
    return doc


def check_reference_policy(content: dict[str, Any], allowed: dict[str, set[str]]) -> None:
    """Reject source refs outside the pack's revision or non-supported gap items."""
    for entry in content["skills"]:
        ref = entry["source_ref"]
        if ref is not None and ref["ref_id"] not in allowed["profile_skill"]:
            raise ResumeReferenceError("skill reference is not an eligible declared skill")
    for entry in content["experiences"]:
        ref = entry["source_ref"]
        if ref is None:
            continue
        ref_type = ref["ref_type"]
        if ref_type not in EXPERIENCE_REF_TYPES or ref["ref_id"] not in allowed[ref_type]:
            raise ResumeReferenceError("experience reference is not eligible")
        if ref_type == "work_experience_record" and entry["kind"] != "work":
            raise ResumeReferenceError("work record requires kind=work")
        if ref_type == "profile_evidence" and entry["kind"] != "project":
            raise ResumeReferenceError("evidence reference requires kind=project")
    for entry in content["education"]:
        ref = entry["source_ref"]
        if ref is not None and ref["ref_id"] not in allowed["education_record"]:
            raise ResumeReferenceError("education reference is not eligible")


def build_external_document(content: dict[str, Any]) -> dict[str, Any]:
    """Minimal-disclosure projection shared by print view and Markdown export."""
    basics = content["basics"]
    return {
        "basics": {
            "full_name": basics["full_name"],
            "email": basics["email"],
            "phone": basics["phone"],
            "location": basics["location"],
            "links": list(basics["links"]),
        },
        "target_role": content["target_role"],
        "headline": content["headline"],
        "summary": content["summary"],
        "skills": [entry["name"] for entry in content["skills"]],
        "experiences": [
            {
                "kind": entry["kind"],
                "organization": entry["organization"],
                "role_title": entry["role_title"],
                "start_date": entry["start_date"],
                "end_date": entry["end_date"],
                "is_current": entry["is_current"],
                "description": entry["description"],
                "highlights": list(entry["highlights"]),
            }
            for entry in content["experiences"]
        ],
        "education": [
            {
                "institution": entry["institution"],
                "degree": entry["degree"],
                "field_of_study": entry["field_of_study"],
                "start_date": entry["start_date"],
                "end_date": entry["end_date"],
                "is_current": entry["is_current"],
                "description": entry["description"],
                "highlights": list(entry["highlights"]),
            }
            for entry in content["education"]
        ],
    }


def _one_line(value: str | None) -> str:
    if value is None:
        return ""
    return " ".join(value.replace("\r", "\n").splitlines()).strip()


def _multi_line(value: str | None) -> str:
    if value is None:
        return ""
    lines = [line.rstrip() for line in value.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    return "\n".join(lines).strip()


def _date_range(start: str | None, end: str | None, is_current: bool) -> str:
    if is_current and start:
        return f"{start} – 至今"
    if is_current:
        return "至今"
    if start and end:
        return f"{start} – {end}"
    return start or end or ""


def render_markdown(document: dict[str, Any]) -> str:
    """Deterministic UTF-8 Markdown; never invents content beyond a structural note."""
    basics = document["basics"]
    name = _one_line(basics["full_name"]) or "个人简历"
    lines: list[str] = [f"# {name}"]

    contact_parts: list[str] = []
    for key in ("email", "phone", "location"):
        value = _one_line(basics[key])
        if value:
            contact_parts.append(value)
    for link in basics["links"]:
        cleaned = _one_line(link)
        if cleaned:
            contact_parts.append(cleaned)
    if contact_parts:
        lines.append(" ｜ ".join(contact_parts))
    headline = _one_line(document["headline"])
    if headline:
        lines.append(headline)
    target_role = _one_line(document["target_role"])
    if target_role:
        lines.append(f"目标岗位：{target_role}")

    summary = _multi_line(document["summary"])
    skills = [_one_line(skill) for skill in document["skills"] if _one_line(skill)]
    experiences = document["experiences"]
    education = document["education"]

    if not (summary or skills or experiences or education):
        lines.extend(["", "（简历内容尚未填写）"])
        return "\n".join(lines).rstrip() + "\n"

    if summary:
        lines.extend(["", "## 个人概述", "", summary])
    if skills:
        lines.extend(["", "## 技能", ""])
        lines.extend(f"- {skill}" for skill in skills)
    if experiences:
        lines.extend(["", "## 经历", ""])
        for entry in experiences:
            title_parts = [
                part
                for part in (_one_line(entry["role_title"]), _one_line(entry["organization"]))
                if part
            ]
            if not title_parts:
                title_parts = ["本人自述经历" if entry["kind"] == "self_declared" else "经历"]
            lines.append(f"### {' · '.join(title_parts)}")
            period = _date_range(entry["start_date"], entry["end_date"], entry["is_current"])
            if period:
                lines.extend(["", f"时间：{period}"])
            description = _multi_line(entry["description"])
            if description:
                lines.extend(["", description])
            highlights = [_one_line(item) for item in entry["highlights"] if _one_line(item)]
            if highlights:
                lines.append("")
                lines.extend(f"- {item}" for item in highlights)
            lines.append("")
        if lines[-1] == "":
            lines.pop()
    if education:
        lines.extend(["", "## 教育经历", ""])
        for entry in education:
            lines.append(f"### {_one_line(entry['institution'])}")
            detail_parts = [
                part
                for part in (_one_line(entry["degree"]), _one_line(entry["field_of_study"]))
                if part
            ]
            if detail_parts:
                lines.extend(["", " · ".join(detail_parts)])
            period = _date_range(entry["start_date"], entry["end_date"], entry["is_current"])
            if period:
                lines.extend(["", f"时间：{period}"])
            description = _multi_line(entry["description"])
            if description:
                lines.extend(["", description])
            highlights = [_one_line(item) for item in entry["highlights"] if _one_line(item)]
            if highlights:
                lines.append("")
                lines.extend(f"- {item}" for item in highlights)
            lines.append("")
        if lines[-1] == "":
            lines.pop()

    return "\n".join(lines).rstrip() + "\n"
