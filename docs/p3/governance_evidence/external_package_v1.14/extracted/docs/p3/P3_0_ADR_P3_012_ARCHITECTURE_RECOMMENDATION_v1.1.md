# P3.0 — ADR-P3-012 Architecture Technical Recommendation v1.1

- Date: 2026-12-18
- Governance: P3.0-GOV-01 / GOV-03
- Recommendation: **REQUIRED — create ADR-P3-012**
- Proposed ADR: v1.1
- Status: Technical recommendation prepared; PO ACCEPTED exact v1.1 text on 2026-12-18; formal Architecture Owner review pending.

## 1. Recommendation

Create ADR-P3-012 with a narrow scope covering the core processing paths of M2 JD Skill Mapping and M3 Gap Analysis. The ADR records existing constraints; it does not modify D02-R1.4, D03-v1.0, or D05-R1.4.

## 2. Evidence and rationale

- D02-R1.4 defines M2 as deterministic rule-based mapping: no LLM, embeddings/vector similarity, semantic guessing, numeric confidence, remote semantic provider, or external network calls in the core mapping path. Existing confidence values remain categorical (`high`, `medium`, `low`, `none`).
- D03-v1.0 U-05 explicitly asks whether the M2/M3 deterministic boundary should be formalized as ADR-P3-012.
- D03-v1.0 §6 requires deterministic/reproducible M3 analysis, no LLM/embedding model, no numeric confidence, weighted scoring, or ordinal total score; rule changes require a new `rule_version`.
- D05-R1.4 I-05 preserves active-mapping/current-catalog consumption and frozen `m3-rules-1.0` thresholds, with no LLM or total/percentage scoring.
- ADR-P3-010 Provider abstraction does not override the narrower M2/M3 core-processing restrictions.

## 3. Alternatives

| Option | Description | Assessment |
|---|---|---|
| A | Keep the boundary only in D02/D03/D05 | Leaves U-05 unresolved and the rule distributed |
| B | Create a narrowly scoped ADR-P3-012 | **Recommended**; adds traceability without changing passed contracts |
| C | Prohibit all AI assistance across every P3 module | Exceeds U-05 and overconstrains unrelated future capabilities |
| D | Defer | Leaves the ADR Freeze gate unresolved |

## 4. Required decision scope

1. M2 core mapping is deterministic and local-data-only.
2. M2 core mapping does not call LLMs, embeddings, vector similarity, semantic guessing, remote semantic providers, or external network services.
3. M2 does not generate or consume numeric confidence scores as authoritative mapping facts.
4. Existing categorical confidence labels remain permitted and are not converted into numeric scores.
5. M2 does not automatically assess or upgrade user skill levels.
6. M3 core analysis is deterministic and reproducible for the same frozen inputs and rule version.
7. M3 does not call LLMs or embedding models and does not use numeric confidence, weighted scoring, ordinal total scores, aggregate readiness scores, or percentage-based capability scores.
8. M3 does not automatically assess or upgrade user capability levels.
9. `m3-rules-1.0` thresholds and semantics remain unchanged; rule changes require a new `rule_version` and preservation of historical results.
10. ADR-P3-010 Provider abstraction does not authorize LLM use in M2/M3 core paths.
11. Any future relaxation requires a separate ADR, explicit PO approval, and formal design review.
12. Unrelated future AI-assisted capabilities outside M2/M3 are not blanket-prohibited; they remain subject to ADR-P3-010 and their own stage/security/privacy authorization.

## 5. Compatibility

| Baseline | Compatibility conclusion |
|---|---|
| D02-R1.4 | Additive recording of existing deterministic/no-network M2 constraints; no mapping rule/schema/API change |
| D03-v1.0 | Additive recording of existing M3 boundary; no `m3-rules-1.0` threshold or result change |
| D05-R1.4 | Consistent with I-05; no API, transaction, migration, or implementation-plan change |
| ADR-P3-003 | Consistent with versioned/reproducible gap analysis |
| ADR-P3-010 | Clarifies module-specific scope; Provider abstraction remains valid |
| P2 baseline | No change to `project_audits.provider_name='fixture'` or P2 trust boundaries |

## 6. Technical review result

**Provisional result: NO CONFLICT IDENTIFIED IN THE AVAILABLE EVIDENCE.**

The v1.1 clarification makes the M2 zero-network/provider requirement explicit. The proposed scope is narrow and additive. No upstream design modification is proposed.

Evidence limitation: the complete canonical D02-R1.4 source file was not uploaded in this turn. The review uses available D02-R1.4 clauses, D03 U-05 evidence, and D05-R1.4 I-05. The Architecture Owner must perform final source-level review against canonical D02/D03/D05 files.

## 7. Formal recommendation and approvals

- Architecture technical recommendation: **REQUIRED**.
- Architecture Owner review of exact v1.1 text: **PENDING**.
- PO acceptance of exact v1.1 text: **ACCEPTED — 2026-12-18**.
- Formal ADR status: **Proposed pending Architecture Owner approval**.
- P3.1 implementation authorization: not granted by this ADR; P3.1 remains LOCKED.

Architecture Owner signature: ____________________
Date: ____________________

PO decision on exact v1.1 text: ____________________
Date: ____________________
