"""Offline unit tests for the P1 JD domain layer (no database involved).

T1.1 scope: enum value sets, ORM metadata alignment with the frozen design
(P1_DESIGN 1.3 §5 / P1_T1_PLAN R3b §2), and strict Pydantic schema behavior
(plan §6 unit item 2). T1.2 extends this file with the deterministic
validator tests (evidence slices, BR-05 rules, capability keys, hashing,
state transition tables). T1.1 tests are preserved unchanged.
"""

import hashlib
import uuid
from enum import StrEnum
from typing import Any

import pytest
from pydantic import ValidationError
from sqlalchemy import CheckConstraint, String, UniqueConstraint, Uuid

from app.domain.base import Base
from app.domain.career_pack import entities as career_pack_entities  # noqa: F401  (M4 registration)
from app.domain.gap import entities as gap_entities  # noqa: F401  (P3 registration)
from app.domain.jd import entities
from app.domain.jd.enums import (
    ANALYSIS_SCHEMA_VERSION,
    TAXONOMY_VERSION,
    AnalysisOrigin,
    AnalysisStatus,
    CapabilityCategory,
    Importance,
    JobStatus,
    RequirementType,
    RequirementTypeSource,
    RunStatus,
    SourceType,
)
from app.domain.jd.schemas import (
    AnalysisBundle,
    EvidenceIn,
    IdempotencyRecordIn,
    JobCreate,
    RequirementIn,
    RevisionCreate,
    RevisionMetadata,
    RunCreate,
)
from app.domain.jd.validators import (
    ANALYSIS_ALLOWED_TRANSITIONS,
    INFERRED_MISSING_REASONING,
    INFERRED_TYPE_SOURCE_REQUIRES_UNSPECIFIED,
    REQUIRED_NEEDS_EXPLICIT_TYPE_SOURCE,
    REQUIRED_NEEDS_VALID_EVIDENCE,
    RUN_ALLOWED_TRANSITIONS,
    content_hash,
    find_duplicate_capability_keys,
    is_valid_analysis_transition,
    is_valid_run_transition,
    validate_capability_key,
    validate_requirement_consistency,
    verify_evidence,
)
from app.domain.p2 import entities as p2_entities  # noqa: F401  (P2 T3-T5 registration)
from app.domain.profile import entities as profile_entities  # noqa: F401  (P3 registration)
from app.domain.project import entities as project_entities  # noqa: F401  (P2 registration)
from app.domain.skills import entities as skill_entities  # noqa: F401  (P3 registration)

# ---------------------------------------------------------------------------
# Fixtures/builders (synthetic data only, per AGENTS.md)
# ---------------------------------------------------------------------------


def _requirement_kwargs(**overrides: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "capability_key": "agent.workflow_design",
        "name": "Agent workflow design",
        "category": CapabilityCategory.AGENT_ENGINEERING,
        "description": "Design agent workflows with explicit state and control flow.",
        "technologies": ["LangGraph"],
        "requirement_type": RequirementType.UNSPECIFIED,
        "requirement_type_source": RequirementTypeSource.INFERRED,
        "importance": Importance.HIGH,
        "source_type": SourceType.INFERRED,
        "reasoning_summary": "Synthetic JD mentions building agent apps with LangGraph.",
        "sort_order": 0,
        "evidence": [],
    }
    base.update(overrides)
    return base


def _evidence_in() -> EvidenceIn:
    return EvidenceIn(
        segment_id="S001", source_quote="synthetic quote", start_offset=0, end_offset=15
    )


def _bundle_kwargs(**overrides: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "origin": AnalysisOrigin.LLM,
        "summary": {"role_summary": "Synthetic backend role."},
        "requirements": [RequirementIn(**_requirement_kwargs())],
        "unknowns": [],
        "provenance": {"origin": "llm", "provider": "jd_fixture"},
    }
    base.update(overrides)
    return base


P1_TABLES = {
    "jobs",
    "job_revisions",
    "runs",
    "jd_analyses",
    "requirements",
    "requirement_evidence",
    "idempotency_records",
}
P2_TABLES = {
    "projects",
    "git_repositories",
    "project_repositories",
    "git_snapshots",
    "git_snapshot_files",
    "engineering_evidence",
    "project_audits",
    "audit_evidence_links",
    "project_contributions",
}
P3_TABLES = {
    "career_profiles",
    "career_profile_revisions",
    "education_records",
    "work_experience_records",
    "career_goals",
    "skill_catalog",
    "profile_skills",
    "skill_assessments",
    "career_skill_evidence",
    "jd_skill_mapping_sets",
    "jd_requirement_skill_mappings",
    "gap_analyses",
    "gap_analysis_items",
    "gap_recommendations",
}
IMMUTABLE_TABLES = {"job_revisions", "requirements", "requirement_evidence", "idempotency_records"}
MUTABLE_TABLES = {"jobs", "jd_analyses", "runs"}


def _index(table_name: str, name: str) -> Any:
    table = Base.metadata.tables[table_name]
    matches = [ix for ix in table.indexes if ix.name == name]
    assert len(matches) == 1, f"index {name} missing on {table_name}"
    return matches[0]


def _constraint_names(table_name: str, kind: type) -> set[str]:
    table = Base.metadata.tables[table_name]
    return {c.name for c in table.constraints if isinstance(c, kind) and c.name is not None}


# ---------------------------------------------------------------------------
# Enums and version constants (plan §2.2, ADR-P1-006)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("enum_cls", "expected"),
    [
        (JobStatus, {"active", "archived"}),
        (RunStatus, {"queued", "running", "succeeded", "failed", "cancelled"}),
        (AnalysisStatus, {"draft", "confirmed", "superseded"}),
        (AnalysisOrigin, {"llm", "manual"}),
        (RequirementType, {"required", "preferred", "unspecified"}),
        (Importance, {"critical", "high", "medium", "low", "unknown"}),
        (SourceType, {"explicit", "inferred"}),
        (RequirementTypeSource, {"explicit", "inferred"}),
        (
            CapabilityCategory,
            {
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
            },
        ),
    ],
)
def test_enum_value_sets(enum_cls: type[StrEnum], expected: set[str]) -> None:
    assert {member.value for member in enum_cls} == expected


def test_version_constants() -> None:
    assert ANALYSIS_SCHEMA_VERSION == "1.1"
    assert TAXONOMY_VERSION == "1.0"


def test_enums_are_str_and_awaiting_review_not_persisted() -> None:
    assert JobStatus.ACTIVE == "active"
    assert isinstance(RunStatus.QUEUED, str)
    assert "awaiting_review" not in {member.value for member in RunStatus}


def test_provenance_enums_are_distinct_types() -> None:
    # ADR-P1-006: capability identification vs necessity classification sources
    # are separate enums even though their value sets coincide.
    assert SourceType is not RequirementTypeSource
    assert SourceType.EXPLICIT is not RequirementTypeSource.EXPLICIT


# ---------------------------------------------------------------------------
# ORM metadata alignment (offline introspection of Base.metadata, no DB)
# ---------------------------------------------------------------------------


def test_metadata_registers_exactly_the_p1_and_p2_tables() -> None:
    # Remediation Issue C (PO authorized): EXACT set equality over P1 ∪ P2 —
    # all ten business tables must be explicitly registered (not a subset
    # check). P2 entities are imported above so registration is deterministic
    # regardless of test collection order. P3.1 adds the frozen P3 tables to
    # the exact registered set (design freeze Registry v1.18).
    assert entities.Job.__tablename__ == "jobs"
    assert set(Base.metadata.tables) == (
        P1_TABLES | P2_TABLES | P3_TABLES | {"career_packs", "resumes", "interview_practices"}
    )


def test_timestamp_lifecycle_columns() -> None:
    for name in P1_TABLES:
        cols = Base.metadata.tables[name].columns
        assert "created_at" in cols, name
        if name in MUTABLE_TABLES:
            assert "updated_at" in cols, name
        else:
            assert name in IMMUTABLE_TABLES
            assert "updated_at" not in cols, name


def test_all_foreign_keys_are_restrict() -> None:
    for name in P1_TABLES:
        for fk in Base.metadata.tables[name].foreign_keys:
            assert fk.ondelete == "RESTRICT", f"{name}.{fk.parent.name}"


def test_uuid_primary_keys_with_python_uuid4_default() -> None:
    for name in P1_TABLES:
        pk = Base.metadata.tables[name].primary_key.columns
        assert len(pk) == 1, name
        col = next(iter(pk))
        assert isinstance(col.type, Uuid)
        assert col.server_default is None  # no reliance on a server-side extension
        assert col.default is not None
        assert col.default.is_callable
        # SQLAlchemy wraps zero-arg callables; assert behavior, not identity.
        assert isinstance(col.default.arg(None), uuid.UUID)


def test_unique_constraints_present() -> None:
    assert "uq_job_revisions_job_version" in _constraint_names("job_revisions", UniqueConstraint)
    assert "uq_jd_analyses_revision_version" in _constraint_names("jd_analyses", UniqueConstraint)
    assert "uq_requirements_analysis_capability" in _constraint_names(
        "requirements", UniqueConstraint
    )
    assert "uq_idempotency_operation_key" in _constraint_names(
        "idempotency_records", UniqueConstraint
    )


def test_partial_unique_indexes_have_predicates() -> None:
    partial = [
        ("runs", "uq_runs_active_per_revision"),
        ("jd_analyses", "uq_jd_analyses_run_id"),
        ("jd_analyses", "uq_jd_analyses_draft_per_revision"),
        ("jd_analyses", "uq_jd_analyses_confirmed_per_revision"),
    ]
    for table_name, index_name in partial:
        ix = _index(table_name, index_name)
        assert ix.unique is True
        assert ix.dialect_options["postgresql"]["where"] is not None


def test_plain_indexes_present() -> None:
    ix = _index("jobs", "ix_jobs_status_created_id")
    assert any("created_at DESC" in str(expr) for expr in ix.expressions)
    _index("runs", "ix_runs_revision_status_created")
    _index("runs", "ix_runs_retry_of_run_id")
    _index("jd_analyses", "ix_jd_analyses_parent_analysis_id")
    _index("requirement_evidence", "ix_requirement_evidence_requirement")


def test_check_constraints_present() -> None:
    expected = {
        "jobs": {"ck_jobs_status"},
        "job_revisions": {"ck_job_revisions_version_positive"},
        "runs": {"ck_runs_status", "ck_runs_attempt_count_non_negative"},
        "jd_analyses": {
            "ck_jd_analyses_version_positive",
            "ck_jd_analyses_status",
            "ck_jd_analyses_origin",
        },
        "requirements": {
            "ck_requirements_category",
            "ck_requirements_requirement_type",
            "ck_requirements_requirement_type_source",
            "ck_requirements_importance",
            "ck_requirements_source_type",
            "ck_requirements_sort_order_non_negative",
        },
        "requirement_evidence": {"ck_requirement_evidence_offsets"},
        "idempotency_records": {"ck_idempotency_records_response_status"},
    }
    for table_name, names in expected.items():
        assert names <= _constraint_names(table_name, CheckConstraint), table_name


def test_requirement_type_source_column_contract() -> None:
    cols = Base.metadata.tables["requirements"].columns
    rts = cols["requirement_type_source"]
    assert isinstance(rts.type, String)
    assert rts.type.length == 20
    assert rts.nullable is False
    assert rts.default is None  # ADR-P1-006: no default value
    # Independent column from source_type (capability identification source).
    assert "source_type" in cols
    assert cols["source_type"] is not rts


def test_analysis_version_column_defaults() -> None:
    cols = Base.metadata.tables["jd_analyses"].columns
    assert cols["schema_version"].default.arg == "1.1"
    assert cols["taxonomy_version"].default.arg == "1.0"


# ---------------------------------------------------------------------------
# Strict schemas (plan §6 unit item 2)
# ---------------------------------------------------------------------------


def test_job_create_valid_and_length_boundary() -> None:
    job = JobCreate(title="t" * 200, company="c" * 200, source_url="https://example.test/jd")
    assert job.title is not None and len(job.title) == 200
    assert JobCreate().title is None


def test_job_create_rejects_overlong_title() -> None:
    with pytest.raises(ValidationError):
        JobCreate(title="t" * 201)


def test_job_create_rejects_extra_field_and_non_str_title() -> None:
    with pytest.raises(ValidationError):
        JobCreate.model_validate({"title": "ok", "status": "archived"})
    with pytest.raises(ValidationError):
        JobCreate(title=123)  # type: ignore[arg-type]


def test_revision_create_valid_and_fixed_metadata_keys() -> None:
    rev = RevisionCreate(
        raw_jd="Synthetic JD text.", metadata=RevisionMetadata(title="AI Engineer")
    )
    assert rev.metadata.company is None  # missing keys are explicit null
    with pytest.raises(ValidationError):
        RevisionCreate(raw_jd="", metadata=RevisionMetadata())
    with pytest.raises(ValidationError):
        RevisionMetadata.model_validate({"title": "x", "location": "remote"})


def test_requirement_in_valid_dual_source_combination() -> None:
    # ADR-P1-006 legal combo: inferred capability + explicit necessity.
    req = RequirementIn(
        **_requirement_kwargs(
            requirement_type=RequirementType.REQUIRED,
            requirement_type_source=RequirementTypeSource.EXPLICIT,
            evidence=[_evidence_in()],
        )
    )
    assert req.source_type is SourceType.INFERRED
    assert req.requirement_type_source is RequirementTypeSource.EXPLICIT


def test_requirement_in_requires_requirement_type_source() -> None:
    kwargs = _requirement_kwargs()
    del kwargs["requirement_type_source"]
    with pytest.raises(ValidationError):
        RequirementIn(**kwargs)


def test_requirement_in_rejects_invalid_enum_and_extra_field() -> None:
    with pytest.raises(ValidationError):
        RequirementIn(**_requirement_kwargs(category="not_a_category"))
    with pytest.raises(ValidationError):
        RequirementIn(**_requirement_kwargs(unknown_field="x"))
    with pytest.raises(ValidationError):
        RequirementIn(**_requirement_kwargs(sort_order="0"))  # strict: no coercion


def test_evidence_in_bounds() -> None:
    assert _evidence_in().end_offset == 15
    with pytest.raises(ValidationError):
        EvidenceIn(segment_id="S001", source_quote="q", start_offset=-1, end_offset=2)
    with pytest.raises(ValidationError):
        EvidenceIn(segment_id="S001", source_quote="", start_offset=0, end_offset=1)
    with pytest.raises(ValidationError):
        EvidenceIn(segment_id="S" * 31, source_quote="q", start_offset=0, end_offset=1)


def test_analysis_bundle_schema_version_fixed() -> None:
    bundle = AnalysisBundle(**_bundle_kwargs())
    assert bundle.schema_version == "1.1"
    assert bundle.taxonomy_version == "1.0"
    assert bundle.unknowns == []
    with pytest.raises(ValidationError):
        AnalysisBundle(**_bundle_kwargs(schema_version="1.0"))
    with pytest.raises(ValidationError):
        AnalysisBundle(**_bundle_kwargs(extra_field=1))


def test_run_create_defaults_and_bounds() -> None:
    run = RunCreate(job_revision_id=uuid.uuid4())
    assert run.workflow == "jd_intelligence"
    assert run.retry_of_run_id is None
    with pytest.raises(ValidationError):
        RunCreate(job_revision_id=uuid.uuid4(), workflow="w" * 101)
    with pytest.raises(ValidationError):
        RunCreate(job_revision_id=str(uuid.uuid4()))  # strict: UUID instance required


def test_idempotency_record_in_bounds() -> None:
    valid: dict[str, Any] = {
        "operation": "jobs:create",
        "idempotency_key": "key-1",
        "request_hash": "a" * 64,
        "resource_type": "job",
        "resource_id": uuid.uuid4(),
        "response_status": 201,
        "response_json": {"job_id": "synthetic"},
    }
    assert IdempotencyRecordIn(**valid).response_status == 201
    for status in (99, 600):
        with pytest.raises(ValidationError):
            IdempotencyRecordIn(**{**valid, "response_status": status})
    with pytest.raises(ValidationError):
        IdempotencyRecordIn(**{**valid, "resource_type": "profile"})
    with pytest.raises(ValidationError):
        IdempotencyRecordIn(**{**valid, "request_hash": "a" * 63})


# ---------------------------------------------------------------------------
# T1.2 — Evidence Unicode offset validator (plan §6 item 1; P1_DESIGN §9.1)
# ---------------------------------------------------------------------------


def test_evidence_ascii_exact_slice() -> None:
    raw = "We need Python skills."
    start = raw.index("Python")
    assert verify_evidence(raw, "Python", start, start + 6)


def test_evidence_chinese_codepoint_offsets() -> None:
    raw = "岗位要求：熟悉数据仓库建模。"
    quote = "数据仓库建模"
    start = raw.index(quote)
    assert verify_evidence(raw, quote, start, start + len(quote))
    # Hand-computed code point offsets: "岗位要求：熟悉" is 7 characters.
    assert verify_evidence(raw, quote, 7, 13)


def test_evidence_emoji_non_bmp_offsets() -> None:
    raw = "Stack: 🚀 FastAPI"
    # 🚀 is ONE code point at index 7 (UTF-16 would need two units).
    assert verify_evidence(raw, "🚀", 7, 8)
    assert not verify_evidence(raw, "🚀", 7, 9)
    assert verify_evidence(raw, "FastAPI", 9, 16)


def test_evidence_crlf_preserved() -> None:
    raw = "line1\r\nline2"
    assert verify_evidence(raw, "line1\r\nline2", 0, 12)
    assert not verify_evidence(raw, "line1\nline2", 0, 11)


def test_evidence_consecutive_whitespace_preserved() -> None:
    raw = "a  b\t c"
    assert verify_evidence(raw, "a  b\t c", 0, 7)
    assert not verify_evidence(raw, "a b c", 0, 5)


def test_evidence_boundary_offsets() -> None:
    raw = "abc"
    assert verify_evidence(raw, "abc", 0, 3)
    assert verify_evidence(raw, "c", 2, 3)


def test_evidence_rejects_empty_quote() -> None:
    assert not verify_evidence("abc", "", 0, 1)


def test_evidence_rejects_negative_start() -> None:
    assert not verify_evidence("abc", "abc", -1, 3)


@pytest.mark.parametrize(("start", "end"), [(1, 1), (2, 1), (0, 0)])
def test_evidence_rejects_end_not_greater_than_start(start: int, end: int) -> None:
    assert not verify_evidence("abc", "x", start, end)


def test_evidence_rejects_mismatch() -> None:
    assert not verify_evidence("abc", "abd", 0, 3)


def test_evidence_start_beyond_length_rejected() -> None:
    assert not verify_evidence("abc", "abc", 5, 8)


def test_evidence_end_beyond_length_rejected() -> None:
    # R2 review correction: valid interval 0 <= start < end <= len(raw_jd).
    # Python slice clamping must never make an out-of-range end pass.
    assert not verify_evidence("abc", "abc", 0, 10)
    assert not verify_evidence("abc", "ab", 0, 10)
    assert not verify_evidence("abc", "abc", 0, 4)  # end == len + 1


def test_evidence_repeated_quote_positions() -> None:
    raw = "Python and Python"
    assert verify_evidence(raw, "Python", 0, 6)
    assert verify_evidence(raw, "Python", 11, 17)
    assert not verify_evidence(raw, "Python", 7, 13)


def test_evidence_no_trim() -> None:
    raw = "  Python  "
    assert verify_evidence(raw, "  Python  ", 0, 10)
    assert not verify_evidence(raw, "Python", 0, 6)
    assert verify_evidence(raw, "Python", 2, 8)


# ---------------------------------------------------------------------------
# T1.2 — BR-05 requirement consistency (plan §6 item 3; ADR-P1-006)
# ---------------------------------------------------------------------------

_RAW_JD = "Must know Python. LangGraph experience is a plus."


def _valid_evidence() -> EvidenceIn:
    return EvidenceIn(
        segment_id="S001", source_quote="Must know Python", start_offset=0, end_offset=16
    )


def _invalid_evidence() -> EvidenceIn:
    return EvidenceIn(
        segment_id="S001", source_quote="Must know Python", start_offset=1, end_offset=17
    )


@pytest.mark.parametrize(
    ("source_type", "requirement_type", "type_source"),
    [
        (SourceType.EXPLICIT, RequirementType.REQUIRED, RequirementTypeSource.EXPLICIT),
        (SourceType.EXPLICIT, RequirementType.PREFERRED, RequirementTypeSource.EXPLICIT),
        (SourceType.INFERRED, RequirementType.REQUIRED, RequirementTypeSource.EXPLICIT),
        (SourceType.INFERRED, RequirementType.UNSPECIFIED, RequirementTypeSource.INFERRED),
        (SourceType.EXPLICIT, RequirementType.UNSPECIFIED, RequirementTypeSource.INFERRED),
        (SourceType.EXPLICIT, RequirementType.UNSPECIFIED, RequirementTypeSource.EXPLICIT),
    ],
)
def test_requirement_legal_combinations(
    source_type: SourceType, requirement_type: RequirementType, type_source: RequirementTypeSource
) -> None:
    req = RequirementIn(
        **_requirement_kwargs(
            source_type=source_type,
            requirement_type=requirement_type,
            requirement_type_source=type_source,
            evidence=[_valid_evidence()],
        )
    )
    assert validate_requirement_consistency(req, _RAW_JD) == ()


@pytest.mark.parametrize("reasoning", [None, ""])
def test_requirement_inferred_missing_reasoning(reasoning: str | None) -> None:
    req = RequirementIn(**_requirement_kwargs(reasoning_summary=reasoning))
    assert INFERRED_MISSING_REASONING in validate_requirement_consistency(req, _RAW_JD)


@pytest.mark.parametrize("rt", [RequirementType.REQUIRED, RequirementType.PREFERRED])
def test_requirement_required_with_inferred_type_source_rejected(rt: RequirementType) -> None:
    req = RequirementIn(
        **_requirement_kwargs(
            requirement_type=rt,
            requirement_type_source=RequirementTypeSource.INFERRED,
            evidence=[_valid_evidence()],
        )
    )
    codes = validate_requirement_consistency(req, _RAW_JD)
    assert REQUIRED_NEEDS_EXPLICIT_TYPE_SOURCE in codes
    assert INFERRED_TYPE_SOURCE_REQUIRES_UNSPECIFIED in codes


@pytest.mark.parametrize("rt", [RequirementType.REQUIRED, RequirementType.PREFERRED])
def test_requirement_required_without_evidence_rejected(rt: RequirementType) -> None:
    req = RequirementIn(
        **_requirement_kwargs(
            requirement_type=rt, requirement_type_source=RequirementTypeSource.EXPLICIT, evidence=[]
        )
    )
    assert REQUIRED_NEEDS_VALID_EVIDENCE in validate_requirement_consistency(req, _RAW_JD)


def test_requirement_required_with_invalid_evidence_rejected() -> None:
    req = RequirementIn(
        **_requirement_kwargs(
            requirement_type=RequirementType.REQUIRED,
            requirement_type_source=RequirementTypeSource.EXPLICIT,
            evidence=[_invalid_evidence()],
        )
    )
    assert REQUIRED_NEEDS_VALID_EVIDENCE in validate_requirement_consistency(req, _RAW_JD)


def test_requirement_required_with_one_valid_evidence_passes() -> None:
    # BR-05 requires >=1 valid evidence; per-evidence persistence checks
    # (rejecting ANY invalid evidence) compose at the T1.5 bundle boundary.
    req = RequirementIn(
        **_requirement_kwargs(
            requirement_type=RequirementType.REQUIRED,
            requirement_type_source=RequirementTypeSource.EXPLICIT,
            evidence=[_invalid_evidence(), _valid_evidence()],
        )
    )
    assert validate_requirement_consistency(req, _RAW_JD) == ()


def test_requirement_explicit_capability_inferred_necessity_unspecified_ok() -> None:
    req = RequirementIn(
        **_requirement_kwargs(
            source_type=SourceType.EXPLICIT,
            requirement_type=RequirementType.UNSPECIFIED,
            requirement_type_source=RequirementTypeSource.INFERRED,
            reasoning_summary=None,
        )
    )
    assert validate_requirement_consistency(req, _RAW_JD) == ()


def test_requirement_importance_unknown_allowed() -> None:
    req = RequirementIn(
        **_requirement_kwargs(
            requirement_type=RequirementType.REQUIRED,
            requirement_type_source=RequirementTypeSource.EXPLICIT,
            importance=Importance.UNKNOWN,
            evidence=[_valid_evidence()],
        )
    )
    assert validate_requirement_consistency(req, _RAW_JD) == ()


def test_requirement_violation_order_deterministic() -> None:
    req = RequirementIn(
        **_requirement_kwargs(
            reasoning_summary=None,
            requirement_type=RequirementType.REQUIRED,
            requirement_type_source=RequirementTypeSource.INFERRED,
            evidence=[],
        )
    )
    assert validate_requirement_consistency(req, _RAW_JD) == (
        INFERRED_MISSING_REASONING,
        REQUIRED_NEEDS_EXPLICIT_TYPE_SOURCE,
        REQUIRED_NEEDS_VALID_EVIDENCE,
        INFERRED_TYPE_SOURCE_REQUIRES_UNSPECIFIED,
    )


# ---------------------------------------------------------------------------
# T1.2 — Capability key validation (plan §5; no invented normalization)
# ---------------------------------------------------------------------------


def test_capability_key_valid_and_length_boundary() -> None:
    assert validate_capability_key("agent.workflow_design")
    assert validate_capability_key("k" * 150)


def test_capability_key_rejects_empty_and_overlong() -> None:
    assert not validate_capability_key("")
    assert not validate_capability_key("k" * 151)


def test_capability_key_comparison_is_exact_no_normalization() -> None:
    assert find_duplicate_capability_keys(["Agent.Workflow", "agent.workflow"]) == ()
    assert find_duplicate_capability_keys(["a b", "a  b"]) == ()


def test_duplicate_capability_keys_first_appearance_order() -> None:
    assert find_duplicate_capability_keys(["b", "a", "b", "a", "c", "b"]) == ("b", "a")


def test_duplicate_capability_keys_none() -> None:
    assert find_duplicate_capability_keys(["a", "b", "c"]) == ()
    assert find_duplicate_capability_keys([]) == ()


# ---------------------------------------------------------------------------
# T1.2 — content_hash (plan §6 item 4; ADR-P1-007 definition unchanged)
# ---------------------------------------------------------------------------


def test_content_hash_known_vector() -> None:
    assert content_hash("abc") == hashlib.sha256(b"abc").hexdigest()
    assert content_hash("abc") == (
        "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    )


def test_content_hash_deterministic() -> None:
    raw = "中文 JD 🚀\r\nline2"
    assert content_hash(raw) == content_hash(raw)


def test_content_hash_utf8_unicode() -> None:
    # str.encode() defaults to UTF-8 — the frozen content_hash byte basis.
    assert content_hash("中文") == hashlib.sha256("中文".encode()).hexdigest()
    assert content_hash("🚀") == hashlib.sha256("🚀".encode()).hexdigest()


def test_content_hash_crlf_vs_lf_differ() -> None:
    assert content_hash("a\r\nb") != content_hash("a\nb")


def test_content_hash_whitespace_sensitive() -> None:
    base = content_hash("abc")
    assert content_hash(" abc") != base
    assert content_hash("abc ") != base
    assert content_hash("a bc") != base


def test_content_hash_no_unicode_normalization() -> None:
    nfc = "é"  # U+00E9
    nfd = "e\u0301"  # e + combining acute
    assert nfc != nfd
    assert content_hash(nfc) != content_hash(nfd)


# ---------------------------------------------------------------------------
# T1.2 — Run state transition table (plan §6 item 5; P1_DESIGN §6.1/§6.3)
# ---------------------------------------------------------------------------

_RUN_LEGAL_EDGES = {
    (RunStatus.QUEUED, RunStatus.RUNNING),
    (RunStatus.QUEUED, RunStatus.CANCELLED),
    (RunStatus.RUNNING, RunStatus.SUCCEEDED),
    (RunStatus.RUNNING, RunStatus.FAILED),
    (RunStatus.RUNNING, RunStatus.CANCELLED),
}


def test_run_transition_full_matrix() -> None:
    for current in RunStatus:
        for target in RunStatus:
            expected = (current, target) in _RUN_LEGAL_EDGES
            assert is_valid_run_transition(current, target) is expected, (current, target)


def test_run_failed_has_no_outgoing_no_rollback() -> None:
    for target in RunStatus:
        assert not is_valid_run_transition(RunStatus.FAILED, target)


def test_run_terminal_states_reject_cancel() -> None:
    for terminal in (RunStatus.SUCCEEDED, RunStatus.FAILED, RunStatus.CANCELLED):
        assert not is_valid_run_transition(terminal, RunStatus.CANCELLED)


def test_run_no_self_transitions() -> None:
    for status in RunStatus:
        assert not is_valid_run_transition(status, status)


def test_run_table_is_read_only() -> None:
    with pytest.raises(TypeError):
        RUN_ALLOWED_TRANSITIONS[RunStatus.QUEUED] = frozenset()  # type: ignore[index]


# ---------------------------------------------------------------------------
# T1.2 — Analysis state transition table (P1_DESIGN §6.2; independent of Run)
# ---------------------------------------------------------------------------

_ANALYSIS_LEGAL_EDGES = {
    (AnalysisStatus.DRAFT, AnalysisStatus.CONFIRMED),
    (AnalysisStatus.DRAFT, AnalysisStatus.SUPERSEDED),
    (AnalysisStatus.CONFIRMED, AnalysisStatus.SUPERSEDED),
}


def test_analysis_transition_full_matrix() -> None:
    for current in AnalysisStatus:
        for target in AnalysisStatus:
            expected = (current, target) in _ANALYSIS_LEGAL_EDGES
            assert is_valid_analysis_transition(current, target) is expected, (current, target)


def test_analysis_superseded_is_terminal() -> None:
    for target in AnalysisStatus:
        assert not is_valid_analysis_transition(AnalysisStatus.SUPERSEDED, target)


def test_analysis_no_self_transitions() -> None:
    for status in AnalysisStatus:
        assert not is_valid_analysis_transition(status, status)


def test_analysis_table_is_read_only() -> None:
    with pytest.raises(TypeError):
        ANALYSIS_ALLOWED_TRANSITIONS[AnalysisStatus.DRAFT] = frozenset()  # type: ignore[index]


# ---------------------------------------------------------------------------
# T1.2 — unknowns vs requirements boundary (BR-02/BR-07, structural level)
# ---------------------------------------------------------------------------


def test_unknown_is_not_a_valid_provenance_enum_value() -> None:
    with pytest.raises(ValueError):
        SourceType("unknown")
    with pytest.raises(ValueError):
        RequirementTypeSource("unknown")


def test_unknowns_belong_to_bundle_not_requirements() -> None:
    unknowns = [{"item": "deployment scale", "reason": "not stated in JD"}]
    bundle = AnalysisBundle(**_bundle_kwargs(unknowns=unknowns))
    assert bundle.unknowns == unknowns
    assert all(
        req.source_type in (SourceType.EXPLICIT, SourceType.INFERRED)
        for req in bundle.requirements
    )
