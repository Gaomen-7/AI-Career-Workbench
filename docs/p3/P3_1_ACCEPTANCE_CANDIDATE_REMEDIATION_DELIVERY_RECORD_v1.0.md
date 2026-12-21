# P3.1 验收候选证据整改 — 交付索引 v1.0

- 交付时间：2026-12-21（Asia/Shanghai）
- 任务书：`D:/Download/P3_1_ACCEPTANCE_CANDIDATE_REMEDIATION_TASKBOOK_v1.0.md`（11248 bytes，SHA-256 `f7871373fad11fc4451eb60d6f96ca040842581ab208c9758e315b9213999638`）
- 审阅输入：`P3_1_FINAL_ACCEPTANCE_EVIDENCE_PACKAGE_v1.3_2026-12-21.zip`，SHA-256 `d86b4a36b0e9e9c988dfe0e0af587b6cb0bddd5e210ba5769731249d769ce23b`
- 执行起点：`fc9658be543a212922c4d563d5cc201a580f8dd5`（main）；本轮未执行 git 写操作。

## 主交付

| 文件 | bytes | SHA-256 |
|---|---:|---|
| `docs/p3/P3_1_REPAIR_EXECUTION_REPORT_v1.4.md` | 9386 | `d6e60cde5f6ce506b5dd94c2a7ef95b797c5a40b40559107ed20abca52e0d916` |
| `docs/p3/P3_1_IMPLEMENTATION_STATUS_v7.0.md` | 3624 | `b5f01f8d4546674d2221fd4516084c8de2bd2550f96e1aa724ad4ff5aafe92ab` |
| `docs/p3/P3_1_D05_EXECUTION_RECEIPT_v1.2.md` | 4619 | `721856fd8692f0ccae3c8e644949ce192f67b384906917279677035f6e3c7d66` |
| `docs/p3/P3_1_HANDOFF_UPDATE_v4.0.md` | 1962 | `1a06d1ca10103850052b69a35c5c57e1f30dc857f1fb7d3ad4057e93a3c3ff03` |
| `docs/p3/P3_1_D05_137_TEST_LEDGER_v1.4.md` | 60143 | `1fae1f4422e301538c6f06cca4158d886ef57412f8fd179615d625505263a979` |
| `docs/p3/P3_1_D03_94_TEST_LEDGER_v1.1.md` | 75219 | `928e21731c568ffaf773b552715f7fc80194c76b36dcaa7d21df07dc7ad5380b` |
| `docs/p3/P3_1_UPSTREAM_ACCEPTANCE_MATRIX_v1.1.md` | 320765 | `b66a1e3b259a3ebbc43518aecbc14d3c1c0a67ea53003835806d869246924b41` |
| `docs/p3/P3_1_ID_TRACEABILITY_GAP_TABLE_v1.0.md` | 3296 | `682e69f9e0500b52a8247759020ffb1d0f44aeb09800486b56e52d147d2a9a4a` |
| `docs/p3/P3_1_G07_N01_118_ROW_EVIDENCE_v2.0.md` | 2140 | `7b7e0b033a8b528031df1209bdaca8335e1a6f65260e505a90fc9b96448bf615` |
| `docs/p3/P3_1_AUTHORIZATION_RECORD_v1.0.md` | 2098 | `532750c964d8d7397735bbf8d172e806c1fe9d3a207e69552467f2e4b140d839` |
| `docs/p3/P3_1_ARCHIVE_HASH_VERIFICATION_v1.0.md` | 734 | `561ea5639cf108215cf6534f8d75884775563c5fe5905c44ddf234cc4a6ad12f` |
| `docs/p3/P3_1_CODE_IDENTITY_MANIFEST_v1.0.md` | 2626 | `3c536aa356ada97ac61b2cf527da37933e1c0b25f390f11415fc69b7d4c5ca9a` |
| `docs/p3/P3_1_CODE_IDENTITY_MANIFEST_v1.0.json` | 12767 | `9783fa91751feb3c5c8cfdb8edac18e2ecdce8196539fc5b3192427a37bd9975` |

## 证据包

- `P3_1_ACCEPTANCE_CANDIDATE_REMEDIATION_EVIDENCE_PACKAGE_v1.4_2026-12-21.zip` — 358936 bytes，SHA-256 `0e92a5029cb55cb1f3cbc8c0e181c73f47eb463c0cd6ed9f0d3047e2a5a5e5d6`
- 侧车：同名 `.zip.sha256`（与上值一致）、`.verify.txt`（testzip=None；69 entries；SHA256SUMS 68 lines / ok 68 / bad 0）。
- 包结构：69 entries = 66 载荷 + MANIFEST.md + SHA256SUMS.txt + git_log.txt + git_status.txt；MANIFEST 列载荷不含自身与 SUM 自身；SHA256SUMS 覆盖载荷 + MANIFEST 不含自身；最终 zip SHA 由外部侧车给出。
- 证据清单：`docs/p3/evidence/P3_1_v1.4/remediation_evidence_list_v1.4.md`（5504 bytes，`290eef102350bf248ba80fc9347f517b83dee32e940bb95fbcce5f529844330a`）；`remediation_sha256_v1.4.txt`（4747 bytes，`f0794e046137520b1de1b6f3ac2f4f9e37e5dcdb46cb81fe40757fce08fd1dad`）

## 口径更正

- **D01 63 + D02 69 + D04 53 = 185；D03 94 单列；四份设计合计 279**。旧版“四项相加=185”是算术混写，历史原件不改，以本版为准。

## 核心结果

- 全量 pytest 768 passed, 3 warnings, 178.85s, exit 0；质量门全 exit 0；node --test 18/18；D01/D02/D03 76/11/14 passed；v1.4 id_logs 108 PASS；归档 126 files zero drift。
- D05 137 = PASS 135 / FAIL 0 / BLOCKED 2 / NOT RUN 0（沿用 v1.3 终态，未改）。
- 残余：G07-B01/B02 BLOCKED；G07-N01 Service 逐行对应 OPEN；I01 授权时间 unknown；Web E2E 本轮未重跑。
- 下一停止点：提交 PO / Architecture Owner 复核；不宣布验收通过，不授权 M4。
