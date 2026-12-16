"""Deterministic domain validators and state transition tables (P1-T1.2).

Contract: docs/dev-log/P1_T1_PLAN.md R3b §5, docs/p1/P1_DESIGN.md 1.3
§2.4 (BR-05), §5.7, §6.1/§6.2, §9.1; ADR-P1-006 / ADR-P1-007.

Scope boundary (frozen): T1 performs STRUCTURAL / deterministic validation
only. Whether a quote semantically supports a capability conclusion is
validated by the T3 workflow and human review (P1-07), never here. Passing
these validators must never be described as semantic verification.

All functions are pure Python: no database, no network, no LLM, no I/O.
State transition tables are implemented but NOT wired to any Worker,
Service or HTTP layer (T3/T4 reuse them).
"""

import hashlib
from collections.abc import Iterable, Mapping
from types import MappingProxyType
from typing import Final

from app.domain.jd.enums import (
    AnalysisStatus,
    RequirementType,
    RequirementTypeSource,
    RunStatus,
    SourceType,
)
from app.domain.jd.schemas import RequirementIn

# Stable BR-05 violation codes (deterministic order of evaluation below;
# T2+ Services map them to HTTP 422 responses).
INFERRED_MISSING_REASONING: Final = "inferred_missing_reasoning_summary"
REQUIRED_NEEDS_EXPLICIT_TYPE_SOURCE: Final = "required_needs_explicit_type_source"
REQUIRED_NEEDS_VALID_EVIDENCE: Final = "required_needs_valid_evidence"
INFERRED_TYPE_SOURCE_REQUIRES_UNSPECIFIED: Final = "inferred_type_source_requires_unspecified"

# Aligned with requirements.capability_key VARCHAR(150) (P1_DESIGN §5.6).
MAX_CAPABILITY_KEY_LENGTH: Final = 150


def verify_evidence(
    raw_jd: str, source_quote: str, start_offset: int, end_offset: int
) -> bool:
    """Verbatim evidence check (P1_DESIGN §5.7/§9.1; T1.2 review R2).

    Offsets are Python Unicode code point half-open intervals. Valid
    interval: 0 <= start_offset < end_offset <= len(raw_jd); the slice
    raw_jd[start_offset:end_offset] must equal source_quote exactly.
    Rejects empty quotes, negative start, end <= start, end beyond the
    text length (explicitly, never via Python slice clamping), and any
    mismatch. No trimming, no Unicode normalization, no offset
    auto-correction, no modification of raw_jd.
    """
    if not source_quote:
        return False
    if start_offset < 0:
        return False
    if end_offset <= start_offset:
        return False
    if end_offset > len(raw_jd):
        return False
    return raw_jd[start_offset:end_offset] == source_quote


def validate_requirement_consistency(requirement: RequirementIn, raw_jd: str) -> tuple[str, ...]:
    """BR-05 deterministic structural rules (ADR-P1-006).

    The three fields are validated independently and never conflated:
    source_type (capability identification provenance), requirement_type
    (necessity classification), requirement_type_source (necessity
    classification provenance). The legal combination source_type=inferred
    + requirement_type=required + requirement_type_source=explicit passes.

    Returns violation codes in fixed rule order; empty tuple means valid.
    "Valid evidence" means passing verify_evidence against raw_jd. Whether
    ANY provided evidence may be persisted is checked per-evidence at the
    bundle write boundary (T1.5) via verify_evidence; this function only
    enforces the BR-05 rules themselves.
    """
    violations: list[str] = []
    if requirement.source_type is SourceType.INFERRED and (
        requirement.reasoning_summary is None or requirement.reasoning_summary == ""
    ):
        violations.append(INFERRED_MISSING_REASONING)
    if requirement.requirement_type in (RequirementType.REQUIRED, RequirementType.PREFERRED):
        if requirement.requirement_type_source is not RequirementTypeSource.EXPLICIT:
            violations.append(REQUIRED_NEEDS_EXPLICIT_TYPE_SOURCE)
        if not any(
            verify_evidence(raw_jd, ev.source_quote, ev.start_offset, ev.end_offset)
            for ev in requirement.evidence
        ):
            violations.append(REQUIRED_NEEDS_VALID_EVIDENCE)
    if (
        requirement.requirement_type_source is RequirementTypeSource.INFERRED
        and requirement.requirement_type is not RequirementType.UNSPECIFIED
    ):
        violations.append(INFERRED_TYPE_SOURCE_REQUIRES_UNSPECIFIED)
    return tuple(violations)


def validate_capability_key(capability_key: str) -> bool:
    """Non-empty and within the DB length bound (plan §5).

    No case folding, whitespace replacement, character normalization or
    format rewriting: the frozen design fixes no charset/format rule beyond
    non-emptiness, length and per-report uniqueness, so none is invented.
    """
    return 0 < len(capability_key) <= MAX_CAPABILITY_KEY_LENGTH


def find_duplicate_capability_keys(capability_keys: Iterable[str]) -> tuple[str, ...]:
    """Per-report uniqueness (P1_DESIGN §5.6 UNIQUE(analysis_id, capability_key)).

    Returns keys occurring more than once, in first-appearance order of the
    duplicate occurrence; exact string comparison, no normalization.
    """
    seen: set[str] = set()
    duplicates: list[str] = []
    for key in capability_keys:
        if key in seen and key not in duplicates:
            duplicates.append(key)
        seen.add(key)
    return tuple(duplicates)


def content_hash(raw_jd: str) -> str:
    """SHA-256 of raw_jd UTF-8 bytes only (ADR-P1-007, definition unchanged).

    No trimming, no newline rewriting, no Unicode normalization; metadata
    never enters this hash (metadata dedup is a separate normalized
    comparison performed by the revisions Repository, T1.5).
    """
    return hashlib.sha256(raw_jd.encode("utf-8")).hexdigest()


# Run state machine — exactly the legal edges frozen in P1_DESIGN §6.1:
#   queued -> running -> succeeded | failed | cancelled
#   queued -> cancelled
# failed creates a NEW retry Run (retry_of_run_id); it never transitions
# back. succeeded/failed/cancelled are terminal (§6.3: no late cancellation).
# awaiting_review is a derived display state, NOT a persisted state
# (ADR-P1-003) and therefore absent from this table.
RUN_ALLOWED_TRANSITIONS: Final[Mapping[RunStatus, frozenset[RunStatus]]] = MappingProxyType(
    {
        RunStatus.QUEUED: frozenset({RunStatus.RUNNING, RunStatus.CANCELLED}),
        RunStatus.RUNNING: frozenset(
            {RunStatus.SUCCEEDED, RunStatus.FAILED, RunStatus.CANCELLED}
        ),
        RunStatus.SUCCEEDED: frozenset(),
        RunStatus.FAILED: frozenset(),
        RunStatus.CANCELLED: frozenset(),
    }
)


def is_valid_run_transition(current: RunStatus, target: RunStatus) -> bool:
    """Deterministic Run transition predicate; no implicit edges, no
    self-transitions. Pure table lookup — no Worker, no database update."""
    return target in RUN_ALLOWED_TRANSITIONS[current]


# Analysis state machine — exactly the edges frozen in P1_DESIGN §6.2:
#   draft -> superseded   (rule 2/4: a newer draft supersedes the old draft)
#   draft -> confirmed    (rule 3/5: user confirms the latest draft)
#   confirmed -> superseded (rule 3: confirming a new draft supersedes the
#                            previously confirmed report)
# superseded is terminal history (rule 5: stale reports never overwrite
# newer versions). Independent from the Run state machine (ADR-P1-003);
# the two are never merged.
ANALYSIS_ALLOWED_TRANSITIONS: Final[Mapping[AnalysisStatus, frozenset[AnalysisStatus]]] = (
    MappingProxyType(
        {
            AnalysisStatus.DRAFT: frozenset(
                {AnalysisStatus.CONFIRMED, AnalysisStatus.SUPERSEDED}
            ),
            AnalysisStatus.CONFIRMED: frozenset({AnalysisStatus.SUPERSEDED}),
            AnalysisStatus.SUPERSEDED: frozenset(),
        }
    )
)


def is_valid_analysis_transition(current: AnalysisStatus, target: AnalysisStatus) -> bool:
    """Deterministic Analysis transition predicate; no implicit edges, no
    self-transitions. Pure table lookup — no Service/HTTP orchestration."""
    return target in ANALYSIS_ALLOWED_TRANSITIONS[current]
