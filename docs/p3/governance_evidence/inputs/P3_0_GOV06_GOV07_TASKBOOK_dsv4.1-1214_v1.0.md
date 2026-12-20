# P3.0 GOV-06 / GOV-07 执行任务书 v1.0

- 受领方：`dsv4.1-1214`（Governance Agent）
- 工作目录：`D:/Project/AI Career Workbench`
- Freeze ID：`P3.0-DF-001`
- 执行起点：S7 GOV-05 **PASS** 已归档，GOV05-01／02 已关闭。F01～F08 已满足（8/12），F09～F12 待完成。P3.0 Design Freeze 为 **CONDITIONAL / NOT APPROVED**，P3.1 为 **PO AUTHORIZED / LOCKED**。
- 任务范围：复核仓库基线、准备最终 Manifest、查验 PO 与 Architecture Owner 各自的正式确认，按门禁完成 S8 和 S9 登记。本任务书的签发不计入任何 Freeze 确认。

## 1. 核对交接输入

以下路径均相对于仓库根目录。以此次交付的 canonical Registry v1.16 和候选 Manifest 为准。

| 编号 | 文件 | 字节 / 行 | SHA-256 |
|---|---|---|---|
| C1 | `docs/p3/P3_0_GOV05_ARCHITECTURE_CONSISTENCY_REVIEW_v1.1.md` | 6171 / 104 | `EB7CD9A52B055ECD65F890991C75D4A3B4B7D09F748F64370D857D5CA032E7BF` |
| C2 | `docs/p3/P3_0_TASK_REGISTRY_v1.16.md` | 24361 / 166 | `09902D028381A1AE9E8D960953B2A95D0F804CB9E22E5FEDEB17449E3E1E1D04` |
| C3 | `docs/p3/P3_0_DESIGN_FREEZE_MANIFEST_CANDIDATE_v1.0.md` | 10899 / 120 | `7AEEB84B4D19A55817AA892C572879DC3AAE3B0C235A535B633FBDFD8F8E8FA7` |
| C4 | `docs/p3/P3_0_GOV06_PREPARATION_TASKBOOK_v1.0.md` | 7556 / 79 | `DC084D0F69D18467AEB9EC96E31A4E5633F9963F196325017C0639EFE1CF05D2` |
| C5 | `docs/p3/P3_0_GOV05_PASS_REGISTRATION_DELIVERY_RECORD.md` | 9021 / 93 | `1BE953582925E283C627487ECAC0A8D7CF94149A0C1D9B0DEFCE814105FDBF71` |

S7 证据包为 `P3_0_GOV05_CORRECTION_EVIDENCE_PACKAGE_v1.1.zip`，1,451,593 字节，SHA-256 为 `C0C00E020EDF1D9850C0B748C3CC6078437A97B68227B0BF6D479340B6325745`。交付登记中的仓库基线为 `main` / `7e0a9bc7c82695f4c42f250d9170b1864f54d96c`，数据库设计基线为 P2 Migration `0006`。

## 2. S8 签署前准备

1. 在实际项目工作树核对 C1～C5 和 S7 证据包的完整 SHA-256。记录当前分支、HEAD 和工作树状态。按候选清单逐项核对 43 份输入的文件身份和摘要，包括可能未被 Git 跟踪的治理归档件。任一输入缺失或摘要不符时，记录路径、预期值、实测值及影响，暂停受影响的定稿与登记。
2. 核对 D01～D05 的版本和裁决，确认 ADR 001～010、012 共 11 份 Accepted，ADR-P3-011 保持 Proposed / DEFERRED / NON-BLOCKING / Excluded。沿用 ADR Index v1.4、Acceptance Register v1.1、P1/P2 冻结输入和 Migration 0001～0006。D05 的 137 项测试继续登记为 **NOT RUN**。
3. 将候选 Manifest 交 PO 和 Architecture Owner 审阅定稿。双方确认沿用原字节时，以完整候选摘要作为最终件摘要。若改动正文、标题、换行或元数据，先形成最终字节，再重新测量字节数、行数和完整 SHA-256，提交双方重新确认。
4. 以新文件归档双方确认采用的最终文本，保持候选文件原样。将最终路径、字节数、行数和完整 SHA-256 记录在 Manifest 外部。已有同名且内容不同的归档件时，使用新版本路径。任一方尚未确认定稿时，回传待审文本及其摘要，停在签署前。

## 3. GOV-06 双签与登记

| 门禁 | 通过条件 |
|---|---|
| F09 | 收到 PO 本人或其明确授权主体出具的正式 Freeze 确认。 |
| F10 | 收到 Architecture Owner 本人或其明确授权主体出具的独立正式 Freeze 确认。 |
| F11 | 最终 Manifest 已归档，两份确认均指向该最终件的同一完整 64 位 SHA-256，与归档字节实测值一致。 |

每份确认记录应载明角色与签署主体或授权会话、明确决定、实际日期及其时区、最终 Manifest 路径与字节数、完整 SHA-256，以及 P3.0 设计冻结范围。确认仅覆盖该设计基线，D05 的 137 项测试仍为 NOT RUN，M4 授权另行处理。确认记录自身的字节数、行数和 SHA-256 登记在外部交付记录中。

dsv4.1-1214 负责准备、收件、核验和登记。最终确认须分别来自 PO 与 Architecture Owner。候选审阅意见、S7 PASS、任务书及模板均不能计入双签。

实际收到两份有效确认后，重算最终件摘要并逐份比对。双签齐备且摘要一致时，新增 Registry **v1.17**（若该编号已使用，则取下一可用增量版本），登记 S8 完成、F09～F11 满足，合计 **11/12**。F12 此时仍为 PENDING。缺少任一确认或两份摘要不同，则回报缺项，沿用最后有效登记并暂停后续步骤。

## 4. GOV-07 正式 Freeze 登记

S8 登记完成后，复核 F01～F11、最终 Manifest 和两份确认记录，确保最终归档件摘要仍一致。新增下一 Registry 增量版本（按预定编号为 **v1.18**），登记 S9 GOV-07 完成、F12 SATISFIED 和 **12/12**，并记录 Freeze ID、最终 Manifest 完整 SHA-256、双签证据路径和实际生效日期。

仅在上述记录齐备后宣布 P3.0 Design Freeze，并按既有 PO 授权登记 P3.1 解锁状态。本次执行范围止于治理登记，P3.1 实施另行派发。

## 5. 回传与停止条件

- **待定稿或待签时**，回传核验结果、新增文件路径、待确认文本的完整 SHA-256、缺失项、已满足门禁和当前停止点。
- **S8 完成时**，回传最终 Manifest、两份正式确认及 Registry 增量路径，附完整摘要和 11/12 登记结果。
- **S9 完成时**，回传正式 Freeze 登记、最终 Manifest 完整 SHA-256、12/12 门禁结果、Freeze 生效时间和 P3.1 解锁登记。

保留全部历史与候选文件。仓库写入范围限于新增治理交付物。设计正文、ADR 决议、业务代码、依赖、Migration 和数据库均不在本任务范围内；不运行测试、不执行 Git 写操作、不启动 P3.1 实施、不授权 M4 编码。
