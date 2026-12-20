# P3.0 — Architecture Technical Recommendation: ADR-P3-012

- Version: v1.0
- Governance task: P3.0-GOV-01 / GOV-03
- Recommendation: **REQUIRED — create ADR-P3-012**
- Date: 2026-12-18
- Evidence: D02-R1.4, D03-v1.0 U-05 and §6, D05-R1.4 I-05, ADR-P3-003 and ADR-P3-010
- Status: technical recommendation prepared; designated Architecture Owner countersignature pending
- PO disposition: REQUIRED approved; exact ADR text acceptance pending

## 1. Recommendation

Create ADR-P3-012 with a narrow scope covering the **core processing paths of M2 JD Skill Mapping and M3 Gap Analysis**. The ADR should record existing constraints, not change D02-R1.4, D03-v1.0 or D05-R1.4.

## 2. Why a separate ADR is required

D03 v1.0 §12.2 U-05 explicitly asks whether the M2/M3 boundary—strict determinism, no LLM, no embeddings, no numeric confidence—should be formalized. D02-R1.4 already requires deterministic M2 mapping and prohibits LLM, embeddings/vector similarity/semantic guessing, numeric confidence and automatic skill-level assessment. D03-v1.0 requires deterministic/reproducible M3 analysis, no LLM/embedding models, no numeric confidence, weighted scores or ordinal total scores, and requires a new `rule_version` for rule changes. D05-R1.4 I-05 inherits the M3 deterministic rule boundary.

Accepted ADR-P3-001～006 do not fully cover this module-specific boundary. ADR-P3-010 defines a replaceable Provider architecture and deterministic priority but does not expressly define the M2/M3 embedding and numeric-confidence prohibitions. A separate ADR improves cross-stage traceability and prevents Provider extensibility from being mistaken as permission to relax M2/M3 rules.

## 3. Alternatives

| Alternative | Assessment |
|---|---|
| A. Keep constraints only in D02/D03/D05 | Not recommended: leaves U-05 unresolved and the rule distributed across design documents. |
| B. Add narrowly scoped ADR-P3-012 | **Recommended:** creates one traceable architectural decision without changing existing contracts. |
| C. Ban all AI/LLM capability across all P3 modules | Not recommended: exceeds U-05 and conflicts with the intentionally replaceable Provider architecture for separately authorized future capabilities. |
| D. Defer | Not recommended: leaves the Freeze gate and the embeddings/numeric-confidence boundary unresolved. |

## 4. Required decision scope

1. M2 core mapping is deterministic; no LLM, embeddings, vector similarity, semantic guessing, or numeric confidence scores.
2. Existing categorical labels such as `high`, `medium`, `low`, `none` remain permitted where D02 already defines them; they are not numeric scores or probabilistic guarantees.
3. M3 core analysis is deterministic and reproducible; no LLM, embedding models, vector similarity, numeric confidence, weighted scoring, ordinal total scores, or automated user skill-level assessment.
4. Preserve `m3-rules-1.0` thresholds and semantics. Any future rule change requires a new `rule_version` and preservation of historical results.
5. ADR-P3-010 Provider abstraction does not authorize LLM use in M2/M3 core processing.
6. Any relaxation requires a separate ADR, explicit PO approval, and formal design review of affected D02/D03/D05 contracts.
7. This is not a blanket ban on unrelated future AI-assisted capabilities outside M2/M3; those remain subject to ADR-P3-010 and their own authorization/security/privacy controls.

## 5. Compatibility

| Baseline | Conclusion |
|---|---|
| D02-R1.4 | Additive clarification only; no schema/API/mapping rule change; categorical labels preserved |
| D03-v1.0 | Additive clarification only; no schema/API/fingerprint/threshold/result change |
| D05-R1.4 | No API, transaction, migration, or implementation-plan change |
| ADR-P3-003 | Consistent with versioned/reproducible gap analysis |
| ADR-P3-010 | Clarifies module-specific restriction; Provider abstraction remains valid |
| P2 | Preserves `project_audits.provider_name='fixture'` |

If the ADR is expanded to require any change to a passed D01～D05 contract, stop and initiate a formal upstream design-change/re-review process.

## 6. Risks and controls

- Provider abstraction mistaken for M2/M3 LLM permission → explicit scope/precedence statement.
- Categorical confidence labels accidentally removed → expressly preserve existing D02 categories.
- Numeric scores introduced under another name → prohibit numeric confidence, weighted/aggregate readiness scores in M2/M3 core processing.
- Historical M3 outputs silently change → require new `rule_version` and immutable historical snapshots.
- Scope expands to every P3 module → keep ADR narrowly scoped to M2/M3.

## 7. Formal recommendation

**Architecture technical recommendation: REQUIRED.** Create `ADR-P3-012-deterministic-m2-m3-no-llm-embeddings-numeric-confidence.md` as Proposed. Architecture Owner review of the exact draft and PO acceptance of that exact version remain pending. This recommendation is not a human signature and does not approve Freeze.
