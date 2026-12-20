# P3.0 — PO Formal Decision Record: ADR-P3-007～011 and ADR-P3-012

- Version: v1.0
- Governance task: P3.0-GOV-01 / GOV-02 and GOV-03
- Authority: Product Owner (PO)
- Decision date: 2026-12-18 (current conversation date)
- Evidence: explicit PO instruction in the current conversation approving the listed dispositions and authorizing GOV-04～07
- Status: **PO DECISIONS RECORDED — CONVERSATION APPROVAL**
- Boundary: this record does not approve the exact ADR-P3-012 text or P3.0 Design Freeze.

## 1. GOV-02 decisions

| ADR | PO decision | Formal treatment | Rationale / conditions |
|---|---|---|---|
| ADR-P3-007 | **ACCEPT** | Accepted | Accept design/execution separation, no Coding Runtime, and P2 Never Execute boundary. No additional condition. |
| ADR-P3-008 | **ACCEPT** | Accepted | Accept file-package-first external handoff, integrity checks, sensitive-data filtering, and evidence return. No additional condition. |
| ADR-P3-009 | **ACCEPT** | Accepted | Accept Blueprint/P2 Project lifecycle separation; no automatic Project creation or evidence conflation. No additional condition. |
| ADR-P3-010 | **ACCEPT** | Accepted | Accept replaceable/disableable Provider abstraction and deterministic fallback. Does not authorize real LLM use in P3.0 or relax M2/M3 constraints or P2 fixture constraints. |
| ADR-P3-011 | **DEFER** | Remains Proposed; not Accepted | Defer pending definition of long-term retention, controlled deletion, personal-data erasure, history, exports, audit copies, and backups. |

## 2. GOV-03 decision

**ADR-P3-012: REQUIRED.** The PO authorizes creation and technical review of an ADR to freeze the strict deterministic boundary for M2 JD Skill Mapping and M3 Gap Analysis. This is approval to create the ADR, not acceptance of its exact text. The ADR remains Proposed until Architecture Owner review and PO acceptance of the exact version.

## 3. Alternatives-format note

ADR-P3-007～011 follow the repository's Context / Decision / Consequences structure and do not contain a separate Alternatives heading. This PO decision does not rewrite historical ADR bodies. GOV-05 must record alternatives and assess whether the inherited format is sufficient.

## 4. Signature/evidence

Decision authority: PO. Decision date: 2026-12-18. Evidence: current conversation PO instruction. External signer name or cryptographic signature was not supplied and is not invented.

## 5. Consequences

- GOV-02 decision event is complete.
- ADR-P3-007～010 may be synchronized to Accepted.
- ADR-P3-011 remains Proposed / Deferred.
- ADR-P3-012 may be created as Proposed; exact-text acceptance is pending.
- GOV-04～07 are authorized.
- P3.0 Freeze is not approved; P3.1 remains LOCKED.
