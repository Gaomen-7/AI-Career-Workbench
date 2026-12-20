# P3.0 Design Freeze Manifest — DRAFT

- Freeze ID: `P3.0-DF-001`
- Version: v0.1-draft
- Prepared: 2026-12-18
- Status: **DRAFT — NOT APPROVED / NOT SIGNED**
- Repository baseline: `7e0a9bc7c82695f4c42f250d9170b1864f54d96c`

## 1. Proposed frozen design baseline

| Design | Version | SHA-256 |
|---|---|---|
| D01 M1 Career Profile | R2.3 | `1BFB1B208AD2751283D882EBE26FE77F12A250508068E8FFFC3F5BBAA1C91E8E` |
| D02 JD Skill Mapping | R1.4 | `1EBAC38896D50B621E9D436AC4250DE4455167F5C3A750026371E2F6EDD4745F` |
| D03 Gap Analysis | v1.0 | `9BC47688498A0ED7E2AA0E6B790CCAC2F627514728511B3F40B0F4389E3F6CF7` |
| D04 Frontend i18n | R2.3 | `541BE905C844F40086BBA11A49B2EC57FA82EF6B986EDB13585C479273173E7C` |
| D05 Implementation Design | R1.4 | `218FCA5F67680D4AE18B045859A5999AE3E666DBEB0A945675FB62855C4D593E` |

Hashes are carried forward from supplied GOV-01 evidence and must be remeasured against the actual repository immediately before approval.

## 2. ADR baseline

| ADR | Disposition | Freeze treatment |
|---|---|---|
| ADR-P3-001～006 | Accepted | Included |
| ADR-P3-007 | Accepted by PO 2026-12-18 | Include after canonical repository sync |
| ADR-P3-008 | Accepted by PO 2026-12-18 | Include after canonical repository sync |
| ADR-P3-009 | Accepted by PO 2026-12-18 | Include after canonical repository sync |
| ADR-P3-010 | Accepted by PO 2026-12-18 | Include after canonical repository sync; M2/M3 boundary remains separate |
| ADR-P3-011 | Proposed / PO DEFER | **Not cleared; impact assessment required** |
| ADR-P3-012 | Proposed; PO approved creation | **Not cleared; exact-text review/acceptance required** |

## 3. Exclusions

P3.1 implementation, ORM, migrations, API/frontend code, database writes, execution of 137 test designs, real LLM enablement, changes to `m3-rules-1.0`, and M4 implementation authorization are outside this proposed Freeze.

## 4. Known constraints and blockers

- D05 tests: 137 total, all NOT RUN.
- ADR-P3-011 DEFER impact on D01/D04 references unresolved.
- ADR-P3-012 exact text remains Proposed.
- Full D01/D02/D04 source verification and D05 original architect review evidence remain pending.
- P3.1 remains PO AUTHORIZED / LOCKED.

## 5. Approval

PO approval: **PENDING** — signer: ____________________ — date: ____________________

Architecture Owner approval: **PENDING** — signer: ____________________ — date: ____________________

Manifest SHA-256: calculate after finalization; do not self-embed.
