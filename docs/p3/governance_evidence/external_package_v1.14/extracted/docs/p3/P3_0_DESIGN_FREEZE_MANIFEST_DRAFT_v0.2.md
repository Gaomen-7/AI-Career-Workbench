# P3.0 Design Freeze Manifest — DRAFT v0.2

- Freeze ID: `P3.0-DF-001`
- Date prepared: 2026-12-18
- Status: **DRAFT — NOT APPROVED / NOT SIGNED**
- Baseline: `7e0a9bc7c82695f4c42f250d9170b1864f54d96c`

## 1. Frozen design baseline proposed

| Design | Version | SHA-256 |
|---|---|---|
| D01 M1 Career Profile | R2.3 | `1BFB1B208AD2751283D882EBE26FE77F12A250508068E8FFFC3F5BBAA1C91E8E` |
| D02 JD Skill Mapping | R1.4 | `1EBAC38896D50B621E9D436AC4250DE4455167F5C3A750026371E2F6EDD4745F` |
| D03 Gap Analysis | v1.0 | `9BC47688498A0ED7E2AA0E6B790CCAC2F627514728511B3F40B0F4389E3F6CF7` |
| D04 Frontend i18n | R2.3 | `541BE905C844F40086BBA11A49B2EC57FA82EF6B986EDB13585C479273173E7C` |
| D05 Implementation Design | R1.4 | `218FCA5F67680D4AE18B045859A5999AE3E666DBEB0A945675FB62855C4D593E` |

Hashes are carried forward from supplied governance records; remeasure against the actual repository before final signature.

## 2. ADR baseline

| ADR | Current disposition | Freeze treatment |
|---|---|---|
| ADR-P3-001～006 | Accepted | Include |
| ADR-P3-007 | Accepted by PO | Include |
| ADR-P3-008 | Accepted by PO | Include |
| ADR-P3-009 | Accepted by PO | Include |
| ADR-P3-010 | Accepted by PO | Include; M2/M3 boundary remains subject to ADR-P3-012 |
| ADR-P3-011 | Proposed / PO DEFER | Not Accepted; D01 reference impact must be classified |
| ADR-P3-012 | Proposed v1.1 | Not Accepted; exact-text Architecture Owner review and PO acceptance required |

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

1. Architecture Owner classifies the D01-R2.3 reference to ADR-P3-011; PO confirms any P3.0 scope exclusion.
2. Architecture Owner reviews ADR-P3-012 v1.1; PO accepts the exact reviewed version.
3. Integrate Index v1.5 and canonical ADR updates into the repository and verify hashes.
4. GOV-05 must reach final PASS.
5. PO and Architecture Owner must sign this same finalized Manifest.

## 6. Approval

PO approval: **PENDING**
PO signer: ____________________
Date: ____________________

Architecture Owner approval: **PENDING**
Architecture Owner signer: ____________________
Date: ____________________

Manifest SHA-256: calculate after finalization; do not self-embed.
