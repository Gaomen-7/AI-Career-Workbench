# ADR-P3-012 — Deterministic M2/M3 Processing; No LLM, Embeddings or Numeric Confidence

- Status: **Accepted**
- Date: 2026-12-18
- Stage: P3.0 Architecture & Design
- Repository baseline: `7e0a9bc7c82695f4c42f250d9170b1864f54d96c`
- Database baseline: P2 Migration `0006`
- Source: D03 v1.0 §12.2 U-05; D02-R1.4 §0.1(7); D03-v1.0 §1/§6; D05-R1.4 I-05
- Scope: M2 JD Skill Mapping and M3 Gap Analysis core processing paths only
- Approval references: PO ACCEPT exact v1.1 text on 2026-12-18 (`docs/p3/governance_evidence/external_package_v1.14/extracted/docs/p3/P3_0_ADR_PO_DECISION_RECORD_v1.1.md`); Architecture Owner formal APPROVED archived 2026-12-19 (`docs/p3/P3_0_ADR_P3_012_ARCHITECTURE_APPROVAL.md`)
- Original candidate v1.1 SHA-256: `847180654B72812F8C61B0C4C726DCDAF8E88DC2E0CAE330BFF7BCFF51A538D3`
- Governance integration date: 2026-12-19

## Context

D02-R1.4 and D03-v1.0 define M2 and M3 as deterministic and reproducible processing capabilities. D03 U-05 asks whether the strict deterministic boundary—no LLM, embeddings, or numeric confidence—should be formalized as ADR-P3-012. ADR-P3-010 establishes replaceable Provider architecture and deterministic priority but does not fully specify the module-specific M2/M3 restrictions. ADR-P3-003 covers versioned/reproducible gap analysis but not the complete boundary.

This ADR records existing constraints for cross-stage traceability. It does not modify D02-R1.4, D03-v1.0 or D05-R1.4.

## Decision drivers

- Preserve deterministic, reproducible M2/M3 results.
- Prevent model inference from becoming authoritative mapping or capability evidence.
- Separate Provider extensibility from module-specific authorization.
- Preserve explainability, auditability and historical reproducibility.
- Avoid changing passed design contracts.

## Decision

### 1. M2 — JD Skill Mapping

1. M2 core mapping MUST use deterministic rules and explicitly defined matching/review decisions.
2. M2 core mapping MUST NOT call an LLM.
3. M2 core mapping MUST NOT use embedding vectors, vector similarity, semantic guessing, or model-generated semantic matches as mapping facts.
4. M2 core mapping MUST NOT generate or consume numeric confidence scores as authoritative mapping evidence.
5. M2 core mapping MUST NOT make external network calls or invoke remote semantic services/providers; mapping results MUST be produced from the frozen deterministic rules and local data only.
6. M2 MUST NOT automatically assess or upgrade a user's skill level.
7. Existing categorical confidence labels defined by D02 (for example `high`, `medium`, `low`, `none`) remain permitted. They are categorical values, not numeric scores or probabilistic guarantees.
8. Future model-assisted mapping requires a separate ADR and formal D02 design-change/review process. Model output MUST NOT be written directly as deterministic mapping fact.

### 2. M3 — Gap Analysis

1. M3 core analysis MUST be deterministic and reproducible for the same frozen inputs and rule version.
2. M3 MUST NOT call LLMs or embedding models.
3. M3 MUST NOT use embeddings, vector similarity, semantic guessing, or model-derived scores in core gap classification.
4. M3 MUST NOT use numeric confidence, weighted scoring, ordinal total scores, aggregate readiness scores, or percentage-based capability scores.
5. M3 MUST NOT automatically assess or upgrade a user's capability level.
6. M3 MUST continue to follow existing `m3-rules-1.0` thresholds, classification order and semantics. This ADR does not change those rules or thresholds.
7. Future rule/threshold changes MUST introduce a new `rule_version`, preserve prior snapshots and historical results, and undergo required architecture/product review. Historical conclusions MUST NOT be silently rewritten.

### 3. Relationship to ADR-P3-010

1. ADR-P3-010 Provider abstraction does not grant permission for LLM use in M2 or M3 core processing.
2. ADR-P3-010 governs Provider architecture and separately authorized future AI-assisted capabilities; this ADR governs the stricter M2/M3 module boundary.
3. Any proposed relaxation must be resolved through a new ADR and formal design review before implementation.

### 4. Scope boundary

1. This ADR applies only to M2 JD Skill Mapping and M3 Gap Analysis core processing paths.
2. It does not establish a blanket prohibition on unrelated future AI-assisted capabilities in other P3 modules.
3. Such unrelated capabilities remain subject to ADR-P3-010, explicit stage authorization, security/privacy review, and their own design contract.
4. This ADR does not authorize implementation, external model access, or P3.1 work.

## Alternatives considered

- **A. Keep the restriction only in D02/D03/D05:** not selected; leaves U-05 unresolved and the rule distributed.
- **B. Create a narrowly scoped ADR-P3-012:** selected; provides traceability without changing passed contracts.
- **C. Extend the prohibition to every P3 module:** not selected; exceeds U-05 and overconstrains unrelated future capabilities.
- **D. Defer:** not selected; leaves U-05 and the embedding/numeric-confidence boundary unresolved.

## Consequences

Positive: one traceable M2/M3 rule; Provider abstraction cannot be misread as M2/M3 permission; historical reproducibility remains protected; future relaxation requires formal governance.

Trade-offs: future M2/M3 processing changes require ADR and design review; categorical labels must remain distinct from numeric confidence; index and cross-references must be maintained.

## Compatibility and impact

| Artifact | Impact |
|---|---|
| D02-R1.4 | No schema/API/rule change; records existing deterministic mapping boundary |
| D03-v1.0 | No schema/API/fingerprint/threshold/result change |
| D05-R1.4 | No API/transaction/migration change |
| ADR-P3-003 | Consistent with versioned/reproducible gap analysis |
| ADR-P3-010 | Clarifies module-specific restriction; Provider abstraction remains valid |
| P2 baseline | No change to `project_audits.provider_name='fixture'` |

If any revision requires changing a passed D02/D03/D05 contract, stop and use the formal upstream design-change/re-review process.

## Acceptance and implementation status

- PO decision to create ADR-P3-012: **REQUIRED — approved 2026-12-18**.
- Architecture technical recommendation: **REQUIRED — prepared; Architecture Owner formal approval of exact v1.1 text APPROVED (archived 2026-12-19; see `docs/p3/P3_0_ADR_P3_012_ARCHITECTURE_APPROVAL.md`)**.
- PO acceptance of exact ADR text/version: **ACCEPTED — v1.1, 2026-12-18 (explicit PO instruction in current conversation)**.
- Formal Architecture Owner approval of exact v1.1 text: **APPROVED — archived 2026-12-19**.
- Formal ADR status: **Accepted** — PO acceptance of exact v1.1 text (2026-12-18) and Architecture Owner formal approval (archived 2026-12-19); governance integration recorded 2026-12-19.
- Implementation authorization: **Not granted**.
- P3.1: **LOCKED until P3.0 Design Freeze is formally approved**.

## References

- D02-R1.4, especially §0.1(7) and deterministic mapping sections.
- D03-v1.0, especially §1, §6 and §12.2 U-05.
- D05-R1.4, I-05 and M3 rule-version contracts.
- ADR-P3-003 and ADR-P3-010.
- `P3_0_ADR_P3_012_ARCHITECTURE_RECOMMENDATION.md`.

## Change history

- 2026-12-18: Initial Proposed draft created following PO authorization (REQUIRED).
- v1.1: Clarified the M2 zero-external-network/provider-call boundary from D02-R1.4; no D02/D03/D05 schema, API, threshold, or rule contract changed.
- 2026-12-19: Governance status integrated to Accepted based on PO exact-text acceptance and Architecture Owner formal approval; decision content unchanged; duplicate v1.1 line retained as accepted non-blocking erratum.
- PO decision: exact v1.1 text ACCEPTED on 2026-12-18.
- Architecture Owner formal approval of exact v1.1 text: APPROVED — archived 2026-12-19.
- v1.1: Clarified the M2 zero-external-network/provider-call boundary from D02-R1.4; no D02/D03/D05 schema, API, threshold, or rule contract changed.
