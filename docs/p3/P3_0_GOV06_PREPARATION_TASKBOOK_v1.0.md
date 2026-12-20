# P3.0-GOV-06（S8）准备任务书 — PO 与 Architecture Owner 对最终 Freeze Manifest 完整 SHA-256 双签

- 文档版本：v1.0；日期：2026-12-19（Asia/Shanghai）
- 出具：Governance Agent（依 Architecture Owner 2026-12-19 的 S7 GOV-05 PASS 复审记录 §7 与 PO 指示）
- 性质：**S8 准备材料**（非裁决、非签署、非最终 Freeze Manifest、非 Freeze Approval）；不改变任何既有裁决与状态
- 当前状态：**S8 GOV-06 = PENDING（未开始、未签署）**；F09 / F10 / F11 PENDING；F12 PENDING；Freeze 未宣布；P3.1 仍 LOCKED
- 权威状态依据：`docs/p3/P3_0_TASK_REGISTRY_v1.16.md`（24361 / 166 / `09902D028381A1AE9E8D960953B2A95D0F804CB9E22E5FEDEB17449E3E1E1D04`）

## 1. 前置状态（S7 PASS 完成后）

| 项目 | 状态 | 证据 |
|---|---|---|
| S7 GOV-05 复审 | **PASS** | `docs/p3/P3_0_GOV05_ARCHITECTURE_CONSISTENCY_REVIEW_v1.1.md`（6171 / 104 / `EB7CD9A52B055ECD65F890991C75D4A3B4B7D09F748F64370D857D5CA032E7BF`） |
| GOV05-01 / GOV05-02 | **CLOSED** | 同上复审记录 §3；Registry v1.16 §5.1 |
| F07 | **SATISFIED** | 同上复审记录 §5；Registry v1.16 §7 |
| Freeze 门禁合计 | **8/12 SATISFIED（F01～F08）** | F09、F10、F11、F12 PENDING |
| Canonical Registry / Index / Register | Registry **v1.16** / Index **v1.4** / Register **v1.1** | Registry v1.16 §1 |
| S7 复审输入证据包 | `P3_0_GOV05_CORRECTION_EVIDENCE_PACKAGE_v1.1.zip`（1451593 bytes / `C0C00E020EDF1D9850C0B748C3CC6078437A97B68227B0BF6D479340B6325745`） | 复审记录 §2～§4 |
| Freeze Manifest 候选 | `docs/p3/P3_0_DESIGN_FREEZE_MANIFEST_CANDIDATE_v1.0.md`（10899 / 120 / `7AEEB84B4D19A55817AA892C572879DC3AAE3B0C235A535B633FBDFD8F8E8FA7`）；**CANDIDATE — NOT SIGNED / F11 PENDING** | 本任务书 §2 |
| P3.0 Design Freeze | **CONDITIONAL / NOT APPROVED** | 未宣布 |
| P3.1 Coding | **PO AUTHORIZED / LOCKED** | 未解锁 |
| D05 137 项测试 | **全部 NOT RUN** | 未声称通过；F08 仅为状态如实登记 |

## 2. S8 输入与材料

1. **候选 Freeze Manifest**：`docs/p3/P3_0_DESIGN_FREEZE_MANIFEST_CANDIDATE_v1.0.md`，SHA-256 `7AEEB84B4D19A55817AA892C572879DC3AAE3B0C235A535B633FBDFD8F8E8FA7`（10899 bytes / 120 行）。
2. **Registry v1.16**：`docs/p3/P3_0_TASK_REGISTRY_v1.16.md`，SHA-256 `09902D028381A1AE9E8D960953B2A95D0F804CB9E22E5FEDEB17449E3E1E1D04`。
3. **S7 PASS 复审记录 v1.1**：`docs/p3/P3_0_GOV05_ARCHITECTURE_CONSISTENCY_REVIEW_v1.1.md`，SHA-256 `EB7CD9A52B055ECD65F890991C75D4A3B4B7D09F748F64370D857D5CA032E7BF`。
4. **包外登记**：`docs/p3/P3_0_GOV05_PASS_REGISTRATION_DELIVERY_RECORD.md`（本轮交付物哈希、实测命令与停止点）。
5. **S7 复审输入证据包 v1.1**：`P3_0_GOV05_CORRECTION_EVIDENCE_PACKAGE_v1.1.zip`（`C0C00E02…5745`），含 D01～D05 原件、ADR、S1～S5 审批证据、canonical 治理文件与 P1/P2 冻结输入。
6. **治理基线**：ADR Index v1.4（`9D603A13…05D4`）、Acceptance Register v1.1（`AA336504…F37`）、ADR-P3-001～012（11 Accepted；011 保持 Proposed/DEFERRED/NON-BLOCKING/Excluded）。

## 3. S8 目标与门禁对应

- **F09 — PO 正式 Freeze 确认**：PO 对最终 Freeze Manifest 完整 SHA-256 的正式确认记录（未签署）。
- **F10 — Architecture Owner 正式 Freeze 确认**：Architecture Owner 对**同一**最终 Freeze Manifest 完整 SHA-256 的正式确认记录（未签署）。
- **F11 — 最终 Freeze Manifest**：最终 Manifest 文本经双方确认并冻结；**候选 v1.0 本身不满足 F11**。
- **F12 — GOV-07 Registry 正式 Freeze 登记**：属于 S9 执行结果，**不是启动 S8 双签的前置条件**；S8 完成后再执行 S9。
- 双签硬条件：两份确认必须引用**同一**最终 Freeze Manifest 的**完整 64 位 SHA-256**（实际值，不得只写缩写或不同哈希）。

## 4. 建议执行顺序（尚未执行）

1. **审阅**：PO 与 Architecture Owner 审阅候选 Manifest 内容及候选哈希 `7AEEB84B4D19A55817AA892C572879DC3AAE3B0C235A535B633FBDFD8F8E8FA7`。
2. **定稿**：双方确认最终 Manifest 文本。若无修改，候选文本可直接冻结为最终 Manifest（内容相同则 SHA-256 相同）；若有任何修改（含标点、日期、元数据），必须重新计算完整 SHA-256，并重新确认；不得沿用旧哈希。
3. **最终 Manifest 归档**：由 Governance Agent 归档最终文本、记录大小 / 行数 / 完整 SHA-256（最终件不得自嵌自身哈希）。
4. **独立双签**：PO 与 Architecture Owner 各自出具 Freeze 确认记录（F09 / F10），分别引用同一最终 Manifest 的完整 SHA-256；可由人工或授权 AI 角色签署，但不伪造签名、不代签、非密码学数字签名。
5. **S8 登记**：Governance Agent 核验两份记录引用同一哈希后，生成下一 Registry 增量版本（如 v1.17），登记 S8 完成、F09/F10/F11 = SATISFIED；此时合计 11/12，F12 仍 PENDING。
6. **S9 GOV-07**：S8 完成后执行 Registry 正式 Freeze 登记（F12 SATISFIED，12/12）。
7. **宣布与解锁**：仅当 F01～F12 全部满足且 PO 与 Architecture Owner 确认同一最终 Manifest 完整 SHA-256 后，才可宣布 P3.0 Design Freeze 并按既有 PO 授权解锁 P3.1。

## 5. Freeze 确认记录的最低字段要求

- 角色（PO / Architecture Owner）与决定（确认 / 不确认）；
- 最终 Freeze Manifest 的路径、字节数、完整 SHA-256（64 位）；
- 日期与时区；签署主体或授权会话标识；
- 范围声明：仅确认 P3.0 Design Freeze 基线（D01～D05、ADR 状态、治理基线、P1/P2 冻结输入与 Migration 0006 基线）；
- 明确声明：不授权 M4 编码、不表示 137 项测试通过、不构成密码学数字签名；
- 记录自身的大小、行数与完整 SHA-256（另行登记，避免自引用环）。

## 6. 双签前核验清单（建议）

1. 实测最终 Manifest：`wc -c`、`wc -l`、`sha256sum`；与包外登记及两份确认记录中的完整 SHA-256 三方一致。
2. 核对最终 Manifest 内的 D01～D05、ADR 001～012、治理基线、P1/P2 与 Migration 哈希与仓库实际文件一致（可直接抽取 64 位哈希逐一 `sha256sum -c`）。
3. 确认候选 Manifest 中任何 64 位哈希均有效、无 65 位以上十六进制残留；候选与最终若不同，确认差异仅来自双方同意的定稿修改。
4. 确认 ADR-P3-011 仍为 Proposed / DEFERRED / NON-BLOCKING / Excluded，未被升级为 Accepted。
5. 确认 F09～F12 在双签前仍为 PENDING；F12 不提前操作；Freeze 未提前宣布。
6. 确认 D05 137 项测试仍为全部 NOT RUN，未被虚报为通过。

## 7. 禁止事项与边界

- 不得代签 PO 或 Architecture Owner；不得伪造签署时间、身份或数字签名。
- 不得在 S8 完成前执行 S9 GOV-07、宣布 Freeze、解锁 P3.1；不得授权 M4 编码。
- 不得修改 D01～D05 设计正文、ADR 实质决策或既有裁决；不得覆盖任何历史治理文件。
- 不得虚报测试结果；本轮未运行任何测试、未连接数据库、未执行 Git 写操作。
- 任何对最终 Manifest 的修改都会改变其 SHA-256；修改后必须重新双签确认，旧确认失效。

## 8. 停止边界

本任务书仅为 **S8 准备**：不构成 S8 开始或完成，不构成任何签署或 Freeze 批准；本轮停止于 S7 PASS 登记与 S8 准备材料，F09～F12 维持 PENDING，P3.0 Design Freeze 维持 CONDITIONAL / NOT APPROVED，P3.1 维持 PO AUTHORIZED / LOCKED。
