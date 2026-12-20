# P3.0 Design Freeze Manifest — DRAFT v0.4

- Freeze ID: `P3.0-DF-001`
- Date prepared: 2026-12-18
- Status: **DRAFT — NOT APPROVED / NOT SIGNED**
- Base: Manifest v0.3 (preserved unchanged)
- Repository baseline: `7e0a9bc7c82695f4c42f250d9170b1864f54d96c`

## 1. Proposed design baseline

| Design | Version | Current review state | SHA-256 |
|---|---|---|---|
| D01 M1 Career Profile | R2.3 | SUBMITTED / ARCHITECTURE REVIEW PENDING | `1BFB1B208AD2751283D882EBE26FE77F12A250508068E8FFFC3F5BBAA1C91E8E` |
| D02 JD Skill Mapping | R1.4 | PASS (prior governance record) | `1EBAC38896D50B621E9D436AC4250DE4455167F5C3A750026371E2F6EDD4745` |
| D03 Gap Analysis | v1.0 | PASS (prior governance record) | `9BC47688498A0ED7E2AA0E6B790CCAC2F627514728511B3F40B0F4389E3F6CF7` |
| D04 Frontend i18n | R2.3 | SUBMITTED / ARCHITECTURE REVIEW PENDING | `541BE905C844F40086BBA11A49B2EC57FA82EF6B986EDB13585C479273173E7C` |
| D05 Implementation Design | R1.4 | PASS by governance record | `218FCA5F67680D4AE18B045859A5999AE3E666DBEB0A945675FB62855C4D593E` |

Remeasure every hash against the actual repository before final signature.

## 2. ADR baseline

| ADR | Current disposition | Freeze treatment |
|---|---|---|
| ADR-P3-001～006 | Accepted | Include |
| ADR-P3-007～010 | Accepted by PO | Include |
| ADR-P3-011 | Proposed / PO DEFER | Technical recommendation: non-blocking P3.0/future M4; Architecture Owner classification and PO scope-exclusion confirmation pending |
| ADR-P3-012 | Proposed — PO ACCEPTED exact v1.1 | Architecture Owner formal approval pending; not yet Accepted |

## 3. D05 gate state

D05 R1.4 PASS; D05-G01～G07 7/7 CLOSED; R14-01～R14-04 ACCEPT. The 137 D05 test designs remain NOT RUN.

## 4. Exclusions

- P3.1 implementation, ORM, migrations, API/frontend code.
- Database writes and production operations.
- Execution of the 137 D05 test designs.
- Real LLM enablement.
- Any change to `m3-rules-1.0`.
- M4 implementation authorization.

## 5. Outstanding conditions

1. Architecture Owner formally reviews D01-R2.3 and D04-R2.3.
2. Architecture Owner classifies the D01-R2.3 ADR-P3-011 reference.
3. PO confirms the explicit P3.0 scope exclusion for ADR-P3-011 if classified as future-M4/contextual.
4. Architecture Owner formally approves ADR-P3-012 v1.1 unchanged, or returns it for revision.
5. Integrate ADR Index v1.7 and canonical ADR status metadata into the repository and verify hashes.
6. GOV-05 reaches final PASS.
7. PO and Architecture Owner sign this same finalized Manifest.

## 6. Approval

PO approval: **PENDING**
PO signer: ____________________
Date: ____________________

Architecture Owner approval: **PENDING**
Architecture Owner signer: ____________________
Date: ____________________

Manifest SHA-256: calculate after finalization; do not self-embed.
