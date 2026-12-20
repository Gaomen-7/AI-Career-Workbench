# P3.0 — ADR-P3-012 Decision Record v1.2

- Date: 2026-12-18
- Base: v1.1 (preserved unchanged)
- PO decision: **REQUIRED — approved creation**
- Proposed ADR: `ADR-P3-012-deterministic-m2-m3-no-llm-embeddings-numeric-confidence.md` v1.1
- Status: **Proposed — exact-text review and PO acceptance pending**

## 1. Decision status

| Item | Status |
|---|---|
| D03 U-05 fact verification | DONE |
| Existing Accepted ADR coverage analysis | DONE |
| PO authorization to create ADR-P3-012 | REQUIRED — approved |
| Technical recommendation | REQUIRED — issued v1.1 |
| Proposed ADR text | v1.1 prepared |
| Technical consistency review | Provisionally consistent on available evidence |
| Architecture Owner review of exact v1.1 text | PENDING |
| PO acceptance of exact v1.1 text | PENDING |
| Formal ADR status | Proposed |
| Freeze gate F05 | NOT SATISFIED |

## 2. v1.1 clarification

The M2 core mapping boundary explicitly includes zero external network calls and no remote semantic provider calls, in addition to no LLM, embeddings, vector similarity, semantic guessing, or numeric confidence. Existing categorical confidence labels remain unchanged.

No D02/D03/D05 schema, API, threshold, fingerprint, rule-version, or migration contract is changed.

## 3. Review evidence

- `P3_0_ADR_P3_012_ARCHITECTURE_RECOMMENDATION_v1.1.md`
- `P3_0_ADR_P3_012_TECHNICAL_CONSISTENCY_REVIEW_v1.0.md`
- D03 v1.0 U-05 review evidence
- D05 R1.4 I-05

## 4. Formal review and acceptance

Architecture Owner review of exact v1.1 text: pending.
Architecture Owner signature: ____________________
Date: ____________________

PO decision on exact v1.1 text: pending.
PO signature: ____________________
Date: ____________________

## 5. Result

GOV-03 remains IN PROGRESS until Architecture Owner review and PO acceptance of exact v1.1 text are recorded. ADR-P3-012 remains Proposed. P3.0 Freeze is not approved; P3.1 remains LOCKED.
