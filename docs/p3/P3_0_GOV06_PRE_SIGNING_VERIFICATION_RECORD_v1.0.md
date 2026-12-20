# P3.0 GOV-06 / GOV-07 签署前核验记录（S8 准备回传）— v1.0

- 文档版本：v1.0；日期：2026-12-19 22:10（Asia/Shanghai）
- 受领方：dsv4.1-1214（Governance Agent）
- 任务来源：`D:\Download\P3_0_GOV06_GOV07_TASKBOOK_dsv4.1-1214_v1.0.md`（5790 bytes / 56 行 / `ab4e9e2f23f4c8b012c406d9f9678fa08ae223769c11742bb0f6c1b181737148`）；归档副本 `docs/p3/governance_evidence/inputs/P3_0_GOV06_GOV07_TASKBOOK_dsv4.1-1214_v1.0.md`（与来源逐字节一致，`cmp` IDENTICAL；同一 SHA-256）
- 性质：S8 签署前核验与回传；非裁决、非签署、非最终 Freeze Manifest、非 Freeze 批准；不改变任何既有状态
- 结论：**STOPPED AT PRE-SIGNING（签署前停止）**。F09 / F10 / F11 / F12 仍 PENDING，门禁 **8/12**（F01～F08）；P3.0 Design Freeze 保持 **CONDITIONAL / NOT APPROVED**；P3.1 保持 **PO AUTHORIZED / LOCKED**
- 权威状态依据：`docs/p3/P3_0_TASK_REGISTRY_v1.16.md`（24361 / 166 / `09902D028381A1AE9E8D960953B2A95D0F804CB9E22E5FEDEB17449E3E1E1D04`）

## 1. 仓库基线与 C1～C5 / S7 证据包核验（全部 MATCH）

| 编号 | 文件 | 预期 bytes / 行 | 实测 bytes / 行 | SHA-256（实测一致） |
|---|---|---|---|---|
| C1 | `docs/p3/P3_0_GOV05_ARCHITECTURE_CONSISTENCY_REVIEW_v1.1.md` | 6171 / 104 | 6171 / 104 | `EB7CD9A52B055ECD65F890991C75D4A3B4B7D09F748F64370D857D5CA032E7BF` |
| C2 | `docs/p3/P3_0_TASK_REGISTRY_v1.16.md` | 24361 / 166 | 24361 / 166 | `09902D028381A1AE9E8D960953B2A95D0F804CB9E22E5FEDEB17449E3E1E1D04` |
| C3 | `docs/p3/P3_0_DESIGN_FREEZE_MANIFEST_CANDIDATE_v1.0.md` | 10899 / 120 | 10899 / 120 | `7AEEB84B4D19A55817AA892C572879DC3AAE3B0C235A535B633FBDFD8F8E8FA7` |
| C4 | `docs/p3/P3_0_GOV06_PREPARATION_TASKBOOK_v1.0.md` | 7556 / 79 | 7556 / 79 | `DC084D0F69D18467AEB9EC96E31A4E5633F9963F196325017C0639EFE1CF05D2` |
| C5 | `docs/p3/P3_0_GOV05_PASS_REGISTRATION_DELIVERY_RECORD.md` | 9021 / 93 | 9021 / 93 | `1BE953582925E283C627487ECAC0A8D7CF94149A0C1D9B0DEFCE814105FDBF71` |
| S7 证据包 | `P3_0_GOV05_CORRECTION_EVIDENCE_PACKAGE_v1.1.zip` | 1451593 | 1451593 | `C0C00E020EDF1D9850C0B748C3CC6078437A97B68227B0BF6D479340B6325745` |

- Git 基线：分支 `main`；HEAD `7e0a9bc7c82695f4c42f250d9170b1864f54d96c`；单工作树；`git diff --stat` 与 `git diff --cached --stat` 均为空；`git status --porcelain` 实测 62 条（本轮新增两个治理文件之前；全部为未跟踪条目，含 `docs/p3/`、`docs/adr/` 全部治理文件与根级证据包/交接材料）；本轮未执行任何 Git 写操作。
- 实测命令：`sha256sum <file>`、`wc -c <file>`、`wc -l <file>`、`git rev-parse HEAD`、`git status --porcelain`、`git diff --stat`、`git diff --cached --stat`。

## 2. 候选 Manifest 43 项输入逐项核验（43/43 MATCH，0 缺失，0 摘要不符）

- 候选 Manifest 自身：`docs/p3/P3_0_DESIGN_FREEZE_MANIFEST_CANDIDATE_v1.0.md`，10899 bytes / 120 行 / `7AEEB84B4D19A55817AA892C572879DC3AAE3B0C235A535B633FBDFD8F8E8FA7`；状态 `CANDIDATE — NOT SIGNED / F11 PENDING`。
- 按候选 Manifest §1～§4 的 43 条登记（含未跟踪治理归档件），在项目工作树实测文件身份、字节数、行数与完整 SHA-256：**43/43 一致**。
  - §1 D01～D05 设计基线：5/5 MATCH。
  - §2 ADR-P3-001～012：12/12 MATCH（11 份 Accepted 文件身份一致；011 文件一致且状态仍为排除）。
  - §3 治理基线：16/16 MATCH（Registry v1.16、Index v1.4、Register v1.1、S7 复审 v1.1、S0-R、S1～S5 归档、PO 记录、M4 清单、GOV-04 报告 v1.1、勘误、勘误交付记录、证据包 v1.1 ZIP）。
  - §4 上游冻结输入与 Migration：10/10 MATCH（P1/P2 设计、P2 API 合同 R2.3、数据库提案 R2.2、Migration 0001～0006）。
- 候选 Manifest 内 64 位哈希均为有效值；`65` 位以上十六进制残留扫描（`[0-9A-Fa-f]{65}`）命中 **0 处**。
- 未发现输入缺失或摘要不符；未触发「暂停定稿与登记」条件。

## 3. 版本、裁决与治理状态核对（与 Registry v1.16 一致）

- D01 R2.3：PASS（F15/F16 CLOSED；S1 归档）；D02 R1.4：PASS；D03 v1.0：PASS（U-05 CLOSED）；D04 R2.3：PASS（F15/F16 CLOSED；S2 归档）；D05 R1.4：PASS（G01～G07 7/7 CLOSED；R14-01～R14-04 ACCEPTED；S4 FINAL 补签）。
- ADR 合计 12 份：Accepted 11（001～010、012）；ADR-P3-011 保持 Proposed / DEFERRED / NON-BLOCKING / P3.0 Accepted Scope: Excluded（未升级为 Accepted，不授权 M4）。
- Canonical：Registry v1.16 / ADR Index v1.4 / Acceptance Register v1.1；数据库设计基线为 P2 Migration `0006`；本轮未连接数据库、未执行迁移或写库。
- D05 的 137 项测试继续登记为 **全部 NOT RUN**（未运行任何测试，未声称通过；F08 仅为状态如实登记）。

## 4. 正式确认收件情况（GOV-06 双签）

| 门禁 | 要求 | 收件结果 | 状态 |
|---|---|---|---|
| F09 | PO 本人或其明确授权主体的正式 Freeze 确认 | **未收到**（来源目录与仓库内均未发现独立确认记录；仅有任务书本身） | PENDING |
| F10 | Architecture Owner 本人或其明确授权主体的独立正式 Freeze 确认 | **未收到** | PENDING |
| F11 | 最终 Manifest 已归档，两份确认指向同一完整 64 位 SHA-256 且与实测一致 | 最终 Manifest 未定稿归档；候选 v1.0 不满足 F11 | PENDING |
| F12 | S9 GOV-07 Registry 正式 Freeze 登记 | 未执行；待 S8 完成后进行 | PENDING |

- 任务书签发、S7 PASS、候选 Manifest 与模板均不计入双签，本文档亦不计入。
- 因缺少任一确认，**未**创建 Registry v1.17、**未**归档最终 Manifest、**未**进入 S9。

## 5. 待审文本与其完整摘要（交付 PO 与 Architecture Owner 审阅定稿）

- 待审文本：`docs/p3/P3_0_DESIGN_FREEZE_MANIFEST_CANDIDATE_v1.0.md`
- 字节数：10899；行数：120；完整 SHA-256：`7AEEB84B4D19A55817AA892C572879DC3AAE3B0C235A535B633FBDFD8F8E8FA7`
- 二者确认**沿用原字节**时，以上完整摘要即最终件摘要；若改动正文、标题、换行或元数据，须先形成最终字节，再重新测量字节数、行数和完整 SHA-256 并提交双方重新确认；旧确认失效。
- 最终文本归档时另存新文件（不覆盖候选），最终路径、字节数、行数与完整 SHA-256 记录在候选之外。
- 每份正式确认记录应载明：角色与签署主体或授权会话、明确决定、实际日期及时区（Asia/Shanghai）、最终 Manifest 路径与字节数、完整 64 位 SHA-256、P3.0 设计冻结范围（D01～D05、ADR 状态、治理基线、P1/P2 冻结输入与 Migration 0006 基线）、D05 137 项测试仍为 NOT RUN、M4 授权另行处理；确认记录自身的字节数、行数与 SHA-256 登记于外部交付记录；不得代签。

## 6. Freeze 门禁与停止点

| 门禁 | 状态 | 说明 |
|---|---|---|
| F01～F08 | **SATISFIED** | 与候选 Manifest §5、Registry v1.16 一致（F08 仅状态登记） |
| F09 | PENDING | 未收到 PO 正式 Freeze 确认 |
| F10 | PENDING | 未收到 Architecture Owner 正式 Freeze 确认 |
| F11 | PENDING | 最终 Manifest 未定稿归档 |
| F12 | PENDING | S9 GOV-07 未执行 |

**当前合计：8/12 SATISFIED（F01～F08）；4 项 PENDING（F09～F12）。**

- 停止点：**签署前**（依任务书 §2.4、§5）。等待 PO 与 Architecture Owner 审阅定稿并各自出具正式确认。
- 在双签齐备且摘要一致前：不执行 S9 GOV-07，不新增 Registry v1.17，不宣布 P3.0 Design Freeze，不解锁 P3.1，不授权 M4 编码。

## 7. 本轮新增文件与未执行事项

- 新增（仓库写入范围限于新增治理交付物）：
  1. `docs/p3/governance_evidence/inputs/P3_0_GOV06_GOV07_TASKBOOK_dsv4.1-1214_v1.0.md`（任务书原文归档，5790 / 56 / `ab4e9e2f23f4c8b012c406d9f9678fa08ae223769c11742bb0f6c1b181737148`）
  2. 本记录 `docs/p3/P3_0_GOV06_PRE_SIGNING_VERIFICATION_RECORD_v1.0.md`（自身大小 / 行数 / 完整 SHA-256 登记于外部交付回传，避免自引用环）
- 未修改：候选 Manifest v1.0、Registry v1.16 及全部历史治理文件、D01～D05 设计正文、ADR 决议、P1/P2 文档与冻结契约、业务代码、依赖、锁文件、Migration。
- 未执行：Git add/commit/push/merge 或其他 Git 写操作；数据库连接/迁移/写入；编译/Lint/类型检查/任何测试；P3.1 实施；M4 授权。
