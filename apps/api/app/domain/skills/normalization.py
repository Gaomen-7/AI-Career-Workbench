"""M2/D02-A text normalization and global catalog token namespace.

Pure functions only; D02-R1.4 §2.5 freezes NFKC -> strip -> whitespace
collapse -> casefold for comparison and a display cleanup for stored names
and aliases. No fuzzy matching, punctuation stripping or synonym expansion.
"""

from __future__ import annotations

import re
import unicodedata
import uuid
from collections.abc import Sequence
from dataclasses import dataclass

SKILL_KEY_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_.+-]{0,149}$")
CATEGORIES: tuple[str, ...] = (
    "programming",
    "llm_application",
    "agent_engineering",
    "retrieval",
    "backend",
    "data_engineering",
    "infrastructure",
    "quality_assurance",
    "observability",
    "system_design",
    "professional",
    "other",
)
TAXONOMY_VERSION = "1.0"

_WHITESPACE_RE = re.compile(r"\s+")


def normalize_text(value: str) -> str:
    """D02 §2.5 frozen comparison key."""
    normalized = unicodedata.normalize("NFKC", value).strip()
    collapsed = _WHITESPACE_RE.sub(" ", normalized)
    return collapsed.casefold()


def display_text(value: str) -> str:
    """Alias storage shape: NFKC + trim + internal whitespace collapse."""
    normalized = unicodedata.normalize("NFKC", value).strip()
    return _WHITESPACE_RE.sub(" ", normalized)


def prepare_aliases(*, name: str, skill_key: str, aliases: Sequence[str]) -> list[str]:
    """Clean, dedupe by normalized key, drop self-name/self-key aliases."""
    self_tokens = {skill_key, normalize_text(name)}
    seen: set[str] = set()
    result: list[str] = []
    for alias in aliases:
        display = display_text(alias)
        normalized = normalize_text(display)
        if not display or not normalized:
            raise ValueError("blank_alias")
        if normalized in self_tokens or normalized in seen:
            continue
        seen.add(normalized)
        result.append(display)
    return result


def normalized_aliases(aliases: Sequence[str]) -> list[str]:
    return sorted({normalize_text(alias) for alias in aliases if normalize_text(alias)})


@dataclass(frozen=True)
class CatalogEntry:
    skill_id: uuid.UUID
    skill_key: str
    name: str
    aliases: tuple[str, ...]
    origin: str
    status: str


def entry_tokens(entry: CatalogEntry) -> set[str]:
    tokens = {entry.skill_key, normalize_text(entry.name)}
    for alias in entry.aliases:
        normalized = normalize_text(alias)
        if normalized:
            tokens.add(normalized)
    return tokens


def find_conflicts_with_target(
    entries: Sequence[CatalogEntry], target_id: uuid.UUID
) -> tuple[bool, list[CatalogEntry]]:
    """Return (skill_key collision, other entries sharing any token).

    Entries must include the target entry itself exactly once. Comparison is
    over the entire catalog (all origins and statuses).
    """
    target = next((entry for entry in entries if entry.skill_id == target_id), None)
    if target is None:
        return False, []
    target_tokens = entry_tokens(target)
    key_collision = False
    conflicts: list[CatalogEntry] = []
    for entry in entries:
        if entry.skill_id == target_id:
            continue
        if entry.skill_key == target.skill_key:
            key_collision = True
        if entry_tokens(entry) & target_tokens and entry not in conflicts:
            conflicts.append(entry)
    return key_collision, conflicts
