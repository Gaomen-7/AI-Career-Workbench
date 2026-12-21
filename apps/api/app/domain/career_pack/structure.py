"""Career Pack fail-closed structure validation (stored snapshot/sections)."""

from __future__ import annotations

from typing import Any

from app.core.canonical import is_sha256_hex, sha256_hex
from app.domain.career_pack.enums import (
    BLOCK_KIND_LABELS,
    CAREER_PACK_RULE_VERSION,
    CAREER_PACK_SECTIONS_SCHEMA_VERSION,
    CAREER_PACK_SNAPSHOT_SCHEMA_VERSION,
    CAREER_PACK_TEMPLATE_VERSION,
    GENERATED_BLOCK_KINDS,
    MAX_BLOCK_CONTENT_LENGTH,
    MAX_BLOCK_TITLE_LENGTH,
    PROVENANCE_REF_TYPES,
    SECTION_BLOCK_PREFIX,
    SECTION_ORDER,
)


class CareerPackIntegrityError(ValueError):
    """Stored career pack snapshot/sections violate the frozen structure."""


def _require_dict_keys(obj: object, keys: set[str], label: str) -> dict[str, Any]:
    if not isinstance(obj, dict):
        raise CareerPackIntegrityError(f"{label} must be an object")
    missing = keys - set(obj.keys())
    if missing:
        raise CareerPackIntegrityError(f"{label} missing keys: {sorted(missing)}")
    return dict(obj)


def _uuid_str(value: object) -> bool:
    import uuid

    if not isinstance(value, str):
        return False
    try:
        uuid.UUID(value)
    except ValueError:
        return False
    return True


def _pos_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def validate_source_snapshot(snapshot: object) -> dict[str, Any]:
    snap = _require_dict_keys(
        snapshot,
        {
            "schema_version",
            "gap_analysis",
            "career_profile_revision",
            "jd_analysis",
            "mapping_set",
            "template_version",
            "rule_version",
        },
        "source_snapshot_json",
    )
    if snap["schema_version"] != CAREER_PACK_SNAPSHOT_SCHEMA_VERSION:
        raise CareerPackIntegrityError("source snapshot schema_version mismatch")
    gap = _require_dict_keys(
        snap["gap_analysis"],
        {
            "id",
            "version",
            "status_at_generation",
            "input_fingerprint",
            "rule_version",
            "confirmed_at",
            "content_digest",
        },
        "source snapshot gap_analysis",
    )
    if not _uuid_str(gap["id"]):
        raise CareerPackIntegrityError("gap analysis id")
    if not _pos_int(gap["version"]):
        raise CareerPackIntegrityError("gap analysis version")
    if gap["status_at_generation"] != "confirmed":
        raise CareerPackIntegrityError("gap analysis status_at_generation")
    if not is_sha256_hex(str(gap["input_fingerprint"])):
        raise CareerPackIntegrityError("gap input_fingerprint")
    if not isinstance(gap["rule_version"], str) or not gap["rule_version"].strip():
        raise CareerPackIntegrityError("gap rule_version")
    if not isinstance(gap["confirmed_at"], str) or not gap["confirmed_at"]:
        raise CareerPackIntegrityError("gap confirmed_at")
    if not is_sha256_hex(str(gap["content_digest"])):
        raise CareerPackIntegrityError("gap content_digest")

    revision = _require_dict_keys(
        snap["career_profile_revision"],
        {"id", "profile_id", "version", "content_fingerprint"},
        "source snapshot career_profile_revision",
    )
    if not _uuid_str(revision["id"]) or not _uuid_str(revision["profile_id"]):
        raise CareerPackIntegrityError("career profile revision ids")
    if not _pos_int(revision["version"]):
        raise CareerPackIntegrityError("career profile revision version")
    if not is_sha256_hex(str(revision["content_fingerprint"])):
        raise CareerPackIntegrityError("career profile content_fingerprint")

    jd = _require_dict_keys(
        snap["jd_analysis"],
        {"id", "version", "content_digest"},
        "source snapshot jd_analysis",
    )
    if not _uuid_str(jd["id"]):
        raise CareerPackIntegrityError("jd analysis id")
    if not _pos_int(jd["version"]):
        raise CareerPackIntegrityError("jd analysis version")
    if not is_sha256_hex(str(jd["content_digest"])):
        raise CareerPackIntegrityError("jd analysis content_digest")

    mapping = _require_dict_keys(
        snap["mapping_set"],
        {"id", "version", "content_fingerprint"},
        "source snapshot mapping_set",
    )
    if not _uuid_str(mapping["id"]):
        raise CareerPackIntegrityError("mapping set id")
    if not _pos_int(mapping["version"]):
        raise CareerPackIntegrityError("mapping set version")
    if not is_sha256_hex(str(mapping["content_fingerprint"])):
        raise CareerPackIntegrityError("mapping content_fingerprint")

    job_raw = snap.get("job")
    if job_raw is not None:
        job = _require_dict_keys(
            job_raw,
            {"id", "revision_id", "revision_version", "title"},
            "source snapshot job",
        )
        if not _uuid_str(job["id"]) or not _uuid_str(job["revision_id"]):
            raise CareerPackIntegrityError("source snapshot job ids")
        if not _pos_int(job["revision_version"]):
            raise CareerPackIntegrityError("source snapshot job revision_version")
        if not isinstance(job["title"], str) or not job["title"].strip():
            raise CareerPackIntegrityError("source snapshot job title")
        if any(ord(ch) < 32 for ch in job["title"]):
            raise CareerPackIntegrityError("source snapshot job title control chars")

    if snap["template_version"] != CAREER_PACK_TEMPLATE_VERSION:
        raise CareerPackIntegrityError("source snapshot template_version")
    if snap["rule_version"] != CAREER_PACK_RULE_VERSION:
        raise CareerPackIntegrityError("source snapshot rule_version")
    return snap


def snapshot_fingerprint(snapshot: dict[str, Any]) -> str:
    """Stable input fingerprint over the validated source snapshot."""
    return sha256_hex(snapshot)


def _validate_provenance(entries: object, label: str) -> None:
    if not isinstance(entries, list) or not entries:
        raise CareerPackIntegrityError(f"{label} provenance must be a non-empty list")
    for entry in entries:
        item = _require_dict_keys(
            entry, {"ref_type", "ref_id", "label"}, f"{label} provenance entry"
        )
        if item["ref_type"] not in PROVENANCE_REF_TYPES:
            raise CareerPackIntegrityError(f"{label} provenance ref_type")
        ref_id = item["ref_id"]
        if item["ref_type"] in {"skill", "profile_skill"} and ref_id is None:
            pass
        elif not _uuid_str(ref_id):
            raise CareerPackIntegrityError(f"{label} provenance ref_id")
        if not isinstance(item["label"], str) or not item["label"].strip():
            raise CareerPackIntegrityError(f"{label} provenance label")
        detail = entry.get("detail")
        if detail is not None and not isinstance(detail, str):
            raise CareerPackIntegrityError(f"{label} provenance detail")


def _validate_block(block: object, section: str, index: int) -> str:
    label = f"section {section} block {index}"
    data = _require_dict_keys(
        block,
        {
            "block_id",
            "section",
            "kind",
            "origin_kind",
            "title",
            "generated_content",
            "content",
            "provenance",
            "evidence_summary",
            "edited",
            "edited_at",
        },
        label,
    )
    expected_id = f"{SECTION_BLOCK_PREFIX[section]}-{index:03d}"
    if data["block_id"] != expected_id:
        raise CareerPackIntegrityError(f"{label} block_id mismatch")
    if data["section"] != section:
        raise CareerPackIntegrityError(f"{label} section mismatch")
    if data["origin_kind"] not in GENERATED_BLOCK_KINDS:
        raise CareerPackIntegrityError(f"{label} origin_kind")
    if data["kind"] not in BLOCK_KIND_LABELS:
        raise CareerPackIntegrityError(f"{label} kind")
    edited = data["edited"]
    if not isinstance(edited, bool):
        raise CareerPackIntegrityError(f"{label} edited")
    if edited:
        if data["kind"] != "user_edited":
            raise CareerPackIntegrityError(f"{label} edited kind")
    elif data["kind"] != data["origin_kind"]:
        raise CareerPackIntegrityError(f"{label} unedited kind")
    edited_at = data["edited_at"]
    if edited and (not isinstance(edited_at, str) or not edited_at):
        raise CareerPackIntegrityError(f"{label} edited_at")
    if not edited and edited_at is not None:
        raise CareerPackIntegrityError(f"{label} edited_at on unedited block")
    for field in ("title", "generated_content", "content"):
        value = data[field]
        if not isinstance(value, str) or not value.strip():
            raise CareerPackIntegrityError(f"{label} {field}")
    if len(str(data["title"])) > MAX_BLOCK_TITLE_LENGTH:
        raise CareerPackIntegrityError(f"{label} title length")
    for field in ("generated_content", "content"):
        if len(str(data[field])) > MAX_BLOCK_CONTENT_LENGTH:
            raise CareerPackIntegrityError(f"{label} {field} length")
    _validate_provenance(data["provenance"], label)
    summary = data["evidence_summary"]
    if summary is not None:
        s = _require_dict_keys(
            summary,
            {"supporting_count", "total_evidence_count", "sufficient"},
            f"{label} evidence_summary",
        )
        for key in ("supporting_count", "total_evidence_count"):
            value = s[key]
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                raise CareerPackIntegrityError(f"{label} evidence_summary {key}")
        if not isinstance(s["sufficient"], bool):
            raise CareerPackIntegrityError(f"{label} evidence_summary sufficient")
    return str(data["block_id"])


def validate_sections(doc: object) -> dict[str, Any]:
    data = _require_dict_keys(
        doc, {"schema_version", "sections", "item_kind_counts"}, "sections_json"
    )
    if data["schema_version"] != CAREER_PACK_SECTIONS_SCHEMA_VERSION:
        raise CareerPackIntegrityError("sections schema_version mismatch")
    sections = data["sections"]
    if not isinstance(sections, list) or len(sections) != len(SECTION_ORDER):
        raise CareerPackIntegrityError("sections list")
    kind_counts = data["item_kind_counts"]
    if not isinstance(kind_counts, dict):
        raise CareerPackIntegrityError("item_kind_counts")
    seen_blocks: set[str] = set()
    for pos, section in enumerate(sections):
        sec = _require_dict_keys(section, {"code", "title", "blocks"}, f"sections[{pos}]")
        if sec["code"] != SECTION_ORDER[pos]:
            raise CareerPackIntegrityError("section order/code mismatch")
        if not isinstance(sec["title"], str) or not sec["title"].strip():
            raise CareerPackIntegrityError("section title")
        blocks = sec["blocks"]
        if not isinstance(blocks, list) or not blocks:
            raise CareerPackIntegrityError(f"section {sec['code']} blocks")
        for idx, block in enumerate(blocks, start=1):
            block_id = _validate_block(block, str(sec["code"]), idx)
            if block_id in seen_blocks:
                raise CareerPackIntegrityError("duplicate block_id")
            seen_blocks.add(block_id)
    # Every section must carry the same number of blocks (one per gap item).
    counts = {len(sec["blocks"]) for sec in sections}
    if len(counts) != 1:
        raise CareerPackIntegrityError("section block counts differ")
    total_items = sum(int(v) for v in kind_counts.values()) if kind_counts else 0
    if total_items != next(iter(counts)):
        raise CareerPackIntegrityError("item_kind_counts total mismatch")
    return data


def pack_summary_from_sections(sections_doc: dict[str, Any]) -> dict[str, Any]:
    """Read-only summary derived from stored sections (counts only)."""
    blocks = [block for sec in sections_doc["sections"] for block in sec["blocks"]]
    kind_counts: dict[str, int] = {key: 0 for key in BLOCK_KIND_LABELS}
    edited = 0
    for block in blocks:
        kind_counts[block["kind"]] = kind_counts.get(block["kind"], 0) + 1
        if block["edited"]:
            edited += 1
    item_counts = sections_doc.get("item_kind_counts") or {}
    return {
        "section_count": len(sections_doc["sections"]),
        "block_count": len(blocks),
        "edited_block_count": edited,
        "block_kind_counts": kind_counts,
        "item_kind_counts": dict(item_counts),
    }
