"""P2-T5 deterministic Fixture/Rule audit provider (offline, no LLM).

Contract: API R2.3 §6.1 + Schema R2.2 §4.3. Fixed provider/template versions;
output has exactly 12 sections; claims only reference input evidences, no
fabricated metrics; rejected evidence becomes contradicts links; background
evidence (not referenced by any conclusion) becomes context links attached to
project_overview[0]; evidence without verified support enters unverified_claims.
"""

from typing import Any, Final

from app.domain.p2.entities import EngineeringEvidence

PROVIDER_NAME: Final = "fixture"
PROVIDER_VERSION: Final = "fixture-1.0.0"
TEMPLATE_VERSION: Final = "p2-audit-template-1.0.0"

CONTENT_SECTIONS: Final[tuple[str, ...]] = (
    "project_overview",
    "goals",
    "architecture_summary",
    "implementation_summary",
    "engineering_decisions",
    "testing_summary",
    "issues_and_resolutions",
    "contribution_summary",
    "limitations",
    "risks",
)
ALL_SECTIONS: Final[tuple[str, ...]] = (
    *CONTENT_SECTIONS,
    "evidence_links",
    "unverified_claims",
)

_SECTION_EVIDENCE_TYPES: Final[dict[str, frozenset[str]]] = {
    "project_overview": frozenset({"release"}),
    "goals": frozenset({"decision"}),
    "architecture_summary": frozenset({"design"}),
    "implementation_summary": frozenset({"implementation"}),
    "engineering_decisions": frozenset({"decision"}),
    "testing_summary": frozenset({"test"}),
    "issues_and_resolutions": frozenset({"issue"}),
    "contribution_summary": frozenset({"contribution", "review"}),
    "limitations": frozenset(),
    "risks": frozenset(),
}

_VERIFIED_STATUSES: Final = frozenset({"system_verified", "source_checked"})


def _sort_key(evidence: EngineeringEvidence) -> tuple[str, str]:
    return (evidence.created_at.isoformat(), str(evidence.id))


def generate_fixture_output(evidences: list[EngineeringEvidence]) -> dict[str, Any]:
    ordered = sorted(evidences, key=_sort_key)
    output: dict[str, Any] = {}
    referenced: set[str] = set()
    unverified_items: list[dict[str, str]] = []
    claim_items: list[dict[str, Any]] = []

    for section in CONTENT_SECTIONS:
        allowed_types = _SECTION_EVIDENCE_TYPES[section]
        selected = [
            ev
            for ev in ordered
            if ev.verification_status != "rejected" and ev.evidence_type in allowed_types
        ]
        claim_key = f"{section}[0]"
        if selected:
            titles = sorted(ev.title for ev in selected)
            evidence_ids = sorted({str(ev.id) for ev in selected})
            claim = f"{section}: {len(selected)} 条关联证据（" + "; ".join(titles) + "）"
            if all(ev.verification_status in _VERIFIED_STATUSES for ev in selected):
                marker = "evidence_linked"
            elif any(ev.source_type == "user_declared" for ev in selected):
                marker = "user_declared"
            else:
                marker = "needs_review"
            missing: list[str] = []
            referenced.update(evidence_ids)
        else:
            evidence_ids = []
            claim = f"{section}: 缺少可关联证据，未形成结论"
            marker = "unverified"
            missing = [f"{section}: 缺少关联证据"]
        item: dict[str, Any] = {
            "claim_key": claim_key,
            "claim": claim,
            "evidence_ids": evidence_ids,
            "verification_marker": marker,
        }
        claim_items.append(item)
        output[section] = {"items": [item], "missing_information": missing}
        if marker != "evidence_linked":
            reason = (
                "缺少关联证据"
                if not evidence_ids
                else ("仅有用户声明证据" if marker == "user_declared" else "证据尚未系统验证")
            )
            unverified_items.append({"claim_key": claim_key, "reason": reason})

    links: list[dict[str, str]] = []
    for item in claim_items:
        for evidence_id in item["evidence_ids"]:
            links.append(
                {
                    "claim_key": item["claim_key"],
                    "evidence_id": evidence_id,
                    "link_role": "supports",
                }
            )
    rejected_ids = sorted(
        {str(ev.id) for ev in ordered if ev.verification_status == "rejected"}
    )
    for evidence_id in rejected_ids:
        links.append(
            {
                "claim_key": "project_overview[0]",
                "evidence_id": evidence_id,
                "link_role": "contradicts",
            }
        )
    all_input_ids = {str(ev.id) for ev in ordered}
    context_ids = sorted(all_input_ids - referenced - set(rejected_ids))
    for evidence_id in context_ids:
        links.append(
            {
                "claim_key": "project_overview[0]",
                "evidence_id": evidence_id,
                "link_role": "context",
            }
        )
    links.sort(key=lambda link: (link["claim_key"], link["link_role"], link["evidence_id"]))

    output["evidence_links"] = {"items": links, "missing_information": []}
    output["unverified_claims"] = {"items": unverified_items, "missing_information": []}
    return output


def links_from_output(output_json: dict[str, Any]) -> list[dict[str, str]]:
    """Extract DB link rows (claim_key, evidence_id, link_role) deterministically."""
    evidence_links = output_json.get("evidence_links", {})
    items = evidence_links.get("items", []) if isinstance(evidence_links, dict) else []
    return [
        {
            "claim_key": str(item["claim_key"]),
            "evidence_id": str(item["evidence_id"]),
            "link_role": str(item["link_role"]),
        }
        for item in items
    ]


def validate_audit_links(output_json: dict[str, Any], input_evidence_ids: set[str]) -> None:
    """Per-conclusion consistency check (Schema R2.2 §4.3), enforced in the
    same transaction before the audit + links are committed. Raises ValueError
    on any inconsistency."""
    claim_map: dict[str, dict[str, Any]] = {}
    for section in CONTENT_SECTIONS:
        section_obj = output_json.get(section)
        if not isinstance(section_obj, dict):
            raise ValueError(f"missing section {section}")
        for item in section_obj.get("items", []):
            claim_map[str(item["claim_key"])] = item
    if set(output_json.keys()) != set(ALL_SECTIONS):
        raise ValueError("output_json must have exactly the 12 frozen sections")
    links = output_json.get("evidence_links", {}).get("items", [])
    seen_pairs: set[tuple[str, str]] = set()
    supports: set[tuple[str, str]] = set()
    contradicts: set[tuple[str, str]] = set()
    context: set[tuple[str, str]] = set()
    for link in links:
        claim_key = str(link["claim_key"])
        evidence_id = str(link["evidence_id"])
        role = str(link["link_role"])
        if claim_key not in claim_map:
            raise ValueError(f"link claim_key missing from output: {claim_key}")
        pair = (claim_key, evidence_id)
        if pair in seen_pairs:
            raise ValueError(f"duplicate audit link pair: {pair}")
        seen_pairs.add(pair)
        if role == "supports":
            supports.add(pair)
        elif role == "contradicts":
            contradicts.add(pair)
        elif role == "context":
            context.add(pair)
        else:
            raise ValueError(f"invalid link role: {role}")
    referenced: set[str] = set()
    for claim_key, item in claim_map.items():
        for evidence_id in item.get("evidence_ids", []):
            evidence_id = str(evidence_id)
            referenced.add(evidence_id)
            if (claim_key, evidence_id) not in supports:
                raise ValueError(f"missing supports link for {claim_key}/{evidence_id}")
            if any(
                (claim_key, evidence_id) in collection
                for collection in (contradicts, context)
            ):
                raise ValueError(
                    f"contradicts/context must not enter evidence_ids: {claim_key}/{evidence_id}"
                )
    expected_context = {
        ("project_overview[0]", eid)
        for eid in input_evidence_ids - referenced
        if all(eid != pair[1] for pair in contradicts)
    }
    if context != expected_context:
        raise ValueError("context link set does not match unreferenced input evidence")
