# P3.0 — ADR Acceptance Register v1.1

- Date: 2026-12-18
- Governance task: P3.0-GOV-01 / GOV-02～GOV-04
- Status: **GOV-02 PO decisions recorded; GOV-03 creation authorized; GOV-04 package prepared**
- Previous register v1.0 preserved unchanged.
- Decision evidence: `P3_0_ADR_PO_DECISION_RECORD_v1.0.md`.

## 1. PO decision matrix

| ADR | PO decision | ADR status | Remaining action |
|---|---|---|---|
| ADR-P3-007 | ACCEPT | Accepted | Include in final consistency review |
| ADR-P3-008 | ACCEPT | Accepted | Include in final consistency review |
| ADR-P3-009 | ACCEPT | Accepted | Include in final consistency review |
| ADR-P3-010 | ACCEPT | Accepted | Preserve M2/M3 boundary; ADR-P3-012 clarifies |
| ADR-P3-011 | DEFER | Proposed | Define retention, controlled deletion, personal data, export/audit copies and backup lifecycle |
| ADR-P3-012 | REQUIRED (creation approved) | Proposed | Architecture Owner review of exact text + PO acceptance of exact version |

## 2. Updated canonical ADR file hashes

| `ADR-P3-007-design-execution-separation-no-coding-runtime.md` | FD3346202B0E9755F385E7BEBD88CF57C6684B06B2BDE67529DF34C041F5637A |
| `ADR-P3-008-file-package-first-agent-handoff.md` | F70F9663D6F9F2C4E169490BD1BF60BCB75FF36D7D78501E28F7BD48EE7C5E90 |
| `ADR-P3-009-blueprint-project-lifecycle-separation.md` | 2C5DA04FF2356AE624DC65A3288817C55EC764C969CA53C232829FB6B8FD2BED |
| `ADR-P3-010-replaceable-llm-provider.md` | 33B500F916D965CA222FC05B6683D67FE3089E52AB76235C537E278F142C6870 |
| `ADR-P3-011-published-blueprints-task-packages-immutable.md` | 62A949EFC5BF6CBD09E78998FB96421C985BC31C8433792AB0FE5405AFD03E7C |
| `ADR-P3-012-deterministic-m2-m3-no-llm-embeddings-numeric-confidence.md` | 65C18E56A975ABF7664E470AA4B485145BF1ECAC3CB92D281387DCF09FCE231B |

## 3. ADR-P3-011 deferred matters

1. Published artifact immutability versus physical deletion are separate policy dimensions.
2. Define indefinite, time-bounded, or legally required retention.
3. Define controlled erasure and approval requirements for personal data.
4. Define lifecycle for source artifacts, published versions, exported packages, audit copies, and backups.
5. Define treatment of external copies already delivered to third-party agents.
6. Define lineage and integrity evidence after authorized erasure.
7. Determine whether the deferred policy is required for current P3.0 scope or can be excluded to a later M4 decision.

## 4. Alternatives-format note

ADR-P3-007～011 follow the repository's established Context / Decision / Consequences format and have no separate Alternatives heading. GOV-01 recorded this fact. GOV-05 must confirm whether the inherited format is sufficient and document alternatives in the review artifact. Historical ADR bodies are not rewritten for this purpose.

## 5. ADR-P3-012 technical recommendation

Recommendation: **REQUIRED** — create a narrowly scoped ADR-P3-012 for M2/M3 deterministic core processing. See `P3_0_ADR_P3_012_ARCHITECTURE_RECOMMENDATION.md`. The proposed ADR remains Proposed pending Architecture Owner review and PO acceptance of exact text.

## 6. Evidence boundary

The supplied D03 review submission contains U-05 and D03 design summary; D05 R1.4 plan and review submission were supplied. Full D01-R2.3, D02-R1.4 and D04-R2.3 source files were not included in this execution package; their hashes/statuses are available in the supplied register/index, but a full-text cross-document review remains required for unconditional final architecture PASS.

## 7. Freeze status

- GOV-02: DONE — PO decisions recorded.
- GOV-03: IN PROGRESS — recommendation and Proposed draft prepared; exact text acceptance pending.
- GOV-04: PREPARED — ADR Index v1.4 and canonical ADR metadata copies included; local repository integration pending.
- GOV-05: CONDITIONAL / NOT READY.
- GOV-06: BLOCKED — Freeze signatures pending.
- GOV-07: BLOCKED — no final Freeze registration.

P3.0 Design Freeze remains CONDITIONAL / NOT READY. P3.1 remains LOCKED.
