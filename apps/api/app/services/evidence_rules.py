"""P2-T4 Evidence shared validation rules (API R2.3 §5.2/§5.3)."""

import unicodedata
from typing import Any

from app.core.errors import AppError
from app.domain.p2.entities import EngineeringEvidence

# Keys reserved for server-owned upload/agent provenance. Public clients
# submitting any of these in locator_json (at any nesting level) are rejected,
# never silently overwritten.
RESERVED_LOCATOR_KEYS: frozenset[str] = frozenset(
    {
        "storage_id",
        "storage_path",
        "display_filename",
        "size_bytes",
        "content_hash",
        "agent_integration_id",
        "agent_name",
        "agent_run_id",
    }
)

REJECTED_BINARY_EXTENSIONS: frozenset[str] = frozenset(
    {
        ".exe",
        ".dll",
        ".sys",
        ".com",
        ".bat",
        ".cmd",
        ".ps1",
        ".msi",
        ".so",
        ".dylib",
        ".class",
        ".jar",
        ".bin",
        ".o",
        ".obj",
        ".a",
        ".lib",
    }
)

REJECTED_SENSITIVE_EXTENSIONS: frozenset[str] = frozenset(
    {
        ".key",
        ".pem",
        ".p12",
        ".pfx",
        ".jks",
        ".keystore",
        ".kdbx",
        ".gpg",
        ".asc",
        ".env",
    }
)

REJECTED_SENSITIVE_BASENAMES: frozenset[str] = frozenset(
    {"id_rsa", "id_ed25519", "id_ecdsa", "id_dsa"}
)

_BIDI_CONTROLS: frozenset[int] = frozenset(
    [*range(0x202A, 0x202F), *range(0x2066, 0x206A)]
)
_ASCII_WHITESPACE = " \t\n\r\x0b\x0c"


def validation_error(message: str = "Request validation failed") -> AppError:
    return AppError("validation_error", message, 422)


def evidence_payload(evidence: EngineeringEvidence) -> dict[str, Any]:
    return {
        "id": str(evidence.id),
        "project_id": str(evidence.project_id),
        "repository_id": (
            str(evidence.repository_id) if evidence.repository_id is not None else None
        ),
        "snapshot_id": (
            str(evidence.snapshot_id) if evidence.snapshot_id is not None else None
        ),
        "commit_sha": evidence.commit_sha,
        "source_type": evidence.source_type,
        "evidence_type": evidence.evidence_type,
        "title": evidence.title,
        "description": evidence.description,
        "source_reference": evidence.source_reference,
        "locator_json": evidence.locator_json,
        "content_hash": evidence.content_hash,
        "verification_status": evidence.verification_status,
        "verification_json": evidence.verification_json,
        "created_by": evidence.created_by,
        "created_at": evidence.created_at.isoformat(),
        "updated_at": evidence.updated_at.isoformat(),
    }


def find_reserved_locator_key(value: object) -> str | None:
    """Recursively detect any reserved key in a JSON-like value."""
    if isinstance(value, dict):
        for key, nested in value.items():
            if isinstance(key, str) and key in RESERVED_LOCATOR_KEYS:
                return key
            found = find_reserved_locator_key(nested)
            if found is not None:
                return found
    elif isinstance(value, list):
        for item in value:
            found = find_reserved_locator_key(item)
            if found is not None:
                return found
    return None


def validate_locator_json(value: object) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise validation_error()
    if find_reserved_locator_key(value) is not None:
        raise validation_error()
    return value


def sanitize_display_filename(raw_filename: str | None) -> str:
    """Frozen algorithm (API R2.3 §5.3):
    1 missing/empty -> unnamed; 2 basename on '/' and '\\';
    3 remove Unicode Cc + bidi overrides; 4 strip ASCII whitespace and
    trailing '.', empty/'.'/'..' -> unnamed; 5 NFC + 255 code-point cap.
    """
    if raw_filename is None or raw_filename == "":
        return "unnamed"
    basename = raw_filename.replace("\\", "/").split("/")[-1]
    cleaned_chars: list[str] = []
    for ch in basename:
        if unicodedata.category(ch) == "Cc":
            continue
        if ord(ch) in _BIDI_CONTROLS:
            continue
        cleaned_chars.append(ch)
    cleaned = "".join(cleaned_chars)
    cleaned = cleaned.strip(_ASCII_WHITESPACE).rstrip(".")
    if cleaned in ("", ".", ".."):
        return "unnamed"
    cleaned = unicodedata.normalize("NFC", cleaned)
    return cleaned[:255]


def ensure_display_filename_allowed(display_filename: str) -> None:
    lowered = display_filename.lower()
    for ext in REJECTED_BINARY_EXTENSIONS:
        if lowered.endswith(ext):
            raise AppError("rejected_binary", "File type rejected as binary/executable", 422)
    for ext in REJECTED_SENSITIVE_EXTENSIONS:
        if lowered.endswith(ext):
            raise AppError("rejected_sensitive", "File type rejected as sensitive", 422)
    if lowered in REJECTED_SENSITIVE_BASENAMES:
        raise AppError("rejected_sensitive", "File type rejected as sensitive", 422)
