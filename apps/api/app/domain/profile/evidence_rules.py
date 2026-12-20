"""M1 evidence derivation (D01 §6.2-§6.5.2): read-time derived fields, never stored."""

from __future__ import annotations

EVIDENCE_CHANNEL_BY_KIND = {
    "self_declaration": "user_declaration",
    "education_record": "user_provided_material",
    "work_experience_record": "user_provided_material",
    "external_material": "user_provided_material",
    "project_contribution": "user_project_contribution",
    "engineering_evidence": "engineering_record",
}

_FACT_VALIDITY = {
    "system_verified": "valid",
    "source_checked": "valid",
    "unverified": "unverified",
    "rejected": "rejected",
    "stale": "stale",
}

_ENGINEERING_ATTRIBUTION = {
    "user_uploaded": ("user_uploaded", True),
    "user_declared": ("user_declared", True),
    "git_metadata": ("git_metadata_repository_fact_only", False),
    "system_verified": ("system_verified_fact_only", False),
    "agent_reported": ("agent_reported_not_user_attribution", False),
}

_ATTRIBUTION_LIMIT = {
    "agent_reported_not_user_attribution": "agent_reported_not_user_attribution",
    "git_metadata_repository_fact_only": "git_metadata_no_user_attribution",
    "system_verified_fact_only": "system_verified_fact_only",
    "unknown_source_not_attributed": "unknown_source_not_attributed",
    "self_declaration": None,
    "profile_record": None,
    "external_material": None,
    "project_contribution_declaration": None,
    "user_uploaded": None,
    "user_declared": None,
}


def derive_evidence_view(
    *,
    evidence_kind: str,
    support_role: str,
    p2_source_type: str | None = None,
    p2_verification_status: str | None = None,
) -> dict[str, object]:
    """Combined read-time derivation (D01 §6.5.2), keeps both axes separate."""
    channel = EVIDENCE_CHANNEL_BY_KIND[evidence_kind]
    p2_source: str | None = None
    if evidence_kind == "engineering_evidence":
        p2_source = p2_source_type
        verification = p2_verification_status if p2_verification_status is not None else "unknown"
        validity = _FACT_VALIDITY.get(verification, "unknown")
        fact_valid = validity in ("valid", "unverified")
        attribution_basis, qualified = _ENGINEERING_ATTRIBUTION.get(
            p2_source_type or "", ("unknown_source_not_attributed", False)
        )
    elif evidence_kind == "project_contribution":
        p2_source = "user_declared"
        verification = "not_applicable"
        validity = "not_applicable"
        fact_valid = True
        attribution_basis, qualified = "project_contribution_declaration", True
    elif evidence_kind == "self_declaration":
        verification = "not_applicable"
        validity = "not_applicable"
        fact_valid = True
        attribution_basis, qualified = "self_declaration", True
    elif evidence_kind == "external_material":
        verification = "not_applicable"
        validity = "not_applicable"
        fact_valid = True
        attribution_basis, qualified = "external_material", True
    else:  # education_record / work_experience_record
        verification = "not_applicable"
        validity = "not_applicable"
        fact_valid = True
        attribution_basis, qualified = "profile_record", True

    counts = support_role in ("primary", "supporting") and qualified and fact_valid
    if support_role == "context":
        limit_reason: str | None = "context_only"
    elif not qualified:
        limit_reason = _ATTRIBUTION_LIMIT.get(attribution_basis, "unknown_source_not_attributed")
    elif validity == "rejected":
        limit_reason = "evidence_rejected"
    elif validity == "stale":
        limit_reason = "evidence_stale"
    elif validity == "unknown":
        limit_reason = "unknown_fact_validity"
    else:
        limit_reason = None
    return {
        "evidence_channel": channel,
        "p2_source_type": p2_source,
        "referenced_fact_verification": verification,
        "referenced_fact_validity": validity,
        "fact_valid_for_support": fact_valid,
        "user_attribution_qualified": qualified,
        "attribution_basis": attribution_basis,
        "counts_as_capability_support": counts,
        "support_limit_reason": limit_reason,
    }
