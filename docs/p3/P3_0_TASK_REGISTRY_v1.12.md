# P3.0 任务登记（Task Registry）v1.12

- 文档版本：1.12（P3.0-GOV-RECOVERY-01 恢复登记：治理基线按 PO 确认更正；PO 裁决证据自附件包恢复；S0-R 未执行；S1～S9 保持暂停；保留 `P3_0_TASK_REGISTRY_v1.11.md` 及更早版本原文件，不覆盖）
- 日期：2026-12-19
- 阶段：P3.0 Architecture & Design — Governance Closure（P3.0-GOV-RECOVERY-01；仅治理文档，不实施编码）
- 仓库基线：`7e0a9bc7c82695f4c42f250d9170b1864f54d96c`（main）；数据库基线：P2 Migration `0006`（16 张业务表，`workbench_test`）；本轮未连接数据库
- 登记依据：PO 于 2026-12-19 本会话明确授权执行 P3.0-GOV-RECOVERY-01，并确认 REC-01～REC-06 前置问题；`docs/p3/P3_0_GOV_BASELINE_RECONCILIATION_REPORT.md`（20598 bytes / 179 行 / SHA-256 `DAD355914171D22CA0BF582B55C6BDA70233FD58E7182412A79291A9CFBE6A19`）
- 关联文档：`P3_0_GOV_FINAL_PREFLIGHT_REPORT.md`（未改，`B718C499…DA06`）、`P3_0_TASK_REGISTRY_v1.10.md`（历史，`EB922562…D05B`）、`P3_0_TASK_REGISTRY_v1.11.md`（历史，`93EF3D47…F3F2`）、`P3_ADR_INDEX.md`（v1.3，未改）、`P3_0_ADR_ACCEPTANCE_REGISTER_v1.0.md`（未改）、`P3_0_ADR_P3_012_DECISION_RECORD.md`（PENDING，未改）；附件包 v1.14 仅作为恢复证据来源登记，**未集成**

## 1. 当前裁决与阶段状态

| 项目 | 当前状态 | 说明 |
|---|---|---|
| D01 — M1 Career Profile | **PASS (HISTORICAL) / FORMAL APPROVAL EVIDENCE PENDING**（D01-R2.3） | 保留既有历史 PASS 登记，不自动撤销；Architecture Owner 正式复审签署证据缺失；设计未改 |
| D02 — JD Skill Mapping（含 D02-A） | **PASS**（D02-R1.4；R21 CLOSED） | 未重开；未改 |
| D03 — Gap Analysis | **PASS**（D03 v1.0） | 未重开；未改 |
| D04 — Frontend zh-CN i18n | **PASS (HISTORICAL) / FORMAL APPROVAL EVIDENCE PENDING**（D04-R2.3） | 保留既有历史 PASS 登记，不自动撤销；Architecture Owner 正式复审签署证据缺失；设计未改 |
| D05 — API Contract & Implementation Design | **v1.0/R1.1/R1.2/R1.3 FAIL（历史保留）；R1.4 PASS（当前唯一有效通过版本）** | 治理归档 `P3_0_D05_R1.4_ARCHITECTURE_REVIEW.md`（`A9803F5A…FF91`）为治理登记，非架构师原始签署；G01～G07 7/7 CLOSED；137 项测试全部 NOT RUN；REC-03 仍待补证 |
| D05-G01～G07 | **7/7 CLOSED** | 未改 |
| ADR-P3-001～006 | **Accepted** | 既有基线，未改 |
| ADR-P3-007～010 | 仓库文件仍 **Proposed**；恢复证据：PO Decision Record v1.0 = ACCEPT（`B227956C…CA95`），PO 本会话确认真实来源 | 未在 S6 前改仓库 ADR 状态；正式集成待 S5/S6 |
| ADR-P3-011 | 仓库文件仍 **Proposed**；恢复证据：PO Decision Record v1.0 = DEFER；附件技术建议 P3.0 非阻塞、M4 后续治理 | 不登记 Accepted；不正式登记 DEFERRED/M4/non-blocking；Architecture Owner 正式分类与 PO 范围排除确认仍待 |
| ADR-P3-012 | 仓库无该 ADR（**未创建/未裁决**）；附件包恢复候选 v1.1（`84718065…538D3`），PO ACCEPT 精确 v1.1（Decision Record v1.1 `5A6A3274…46C6`，PO 确认真实来源） | Architecture Owner 正式审查/批准 **PENDING**；仓库状态保持 PENDING；不登记 Accepted |
| P3.0 Design Freeze | **CONDITIONAL / NOT APPROVED — 未宣布** | S0-R 未执行；S1～S9 未执行；本 Registry 不代表 Freeze 完成 |
| P3.1 Coding | **PO AUTHORIZED / LOCKED** | 未解锁；本轮未启动 P3.1 工作 |

## 2. P3.0-GOV-RECOVERY-01 执行登记

| 项 | 状态 | 说明 |
|---|---|---|
| REC-01 治理基线来源确认 | **DONE（PO 确认）** | PO 确认 Registry v1.15、ADR Index v1.8、Acceptance Register v1.5、Consistency Review v1.4、Manifest Draft v0.5、PO Decision Record v1.2 未生成，按 NOT CREATED/PENDING；有效基线更正为仓库现状（Registry v1.10 历史 / v1.11 上轮 / v1.12 本轮；Index v1.3；Register v1.0） |
| REC-02 D01/D04 状态澄清 | **DONE（按 PO 确认口径）** | 统一记为 `PASS (HISTORICAL) / FORMAL APPROVAL EVIDENCE PENDING`；保留既有 PASS；正式签署证据仍待 Architecture Owner；附件包 v1.14 的 `SUBMITTED / ARCHITECTURE REVIEW PENDING` 口径差异已登记 |
| REC-03 D05 R1.4 原始审查证据归档 | **PARTIAL / OPEN** | 附件包仅含治理归档（`A9803F5A…FF91`，与仓库原件一致），无独立签发架构师原文；D05 R1.4 PASS、G01～G07 CLOSED、137 NOT RUN 保留；待 Architecture Owner 提供原文或补签 |
| REC-04 ADR-P3-007～011 决策证据恢复 | **PARTIAL** | 附件包恢复 PO Decision Record v1.0/v1.1；PO 本会话确认真实来源；仓库 ADR 文件未改；正式集成待 S5/S6 |
| REC-05 ADR-P3-012 精确文本恢复 | **PARTIAL** | 附件包恢复候选 v1.1 文本（7273 bytes / 111 行 / `84718065…538D3`）；PO 确认来源及精确文本哈希；Architecture Owner 正式审查/批准待完成；仓库未创建 ADR-P3-012 |
| REC-06 治理流程顺序更正 | **DONE（勘误登记）** | 确认顺序 `S0-R → S1～S5 → S6 GOV-04 → S7 GOV-05 → S8 GOV-06 → S9 GOV-07`；勘误登记在恢复报告 §11，未覆盖 Preflight Report |
| REC-07 恢复结果报告 | **DONE** | 新增 `P3_0_GOV_BASELINE_RECONCILIATION_REPORT.md` 与本 Registry v1.12；完成恢复报告后停止，等待 PO 与 Architecture Owner 确认 |
| S0-R / S1～S9 | **NOT RUN / PAUSED** | 等待 PO 与 Architecture Owner 对恢复结果确认及继续执行授权；不得提前进入 |

## 3. PO 确认后的有效治理基线

| 对象 | 有效基线 | 状态 |
|---|---|---|
| Task Registry | `P3_0_TASK_REGISTRY_v1.10.md`（历史输入）、`v1.11`（上轮执行状态）、本 `v1.12`（本轮恢复状态） | 有效；历史保留 |
| ADR Index | `P3_ADR_INDEX.md` v1.3（`DD4870DF…7A00E`） | 有效；未改 |
| Acceptance Register | `P3_0_ADR_ACCEPTANCE_REGISTER_v1.0.md`（`09F58064…FF26`） | 有效；未改 |
| Preflight Report | `P3_0_GOV_FINAL_PREFLIGHT_REPORT.md`（`B718C499…DA06`） | 有效；未改 |
| 恢复报告 | `P3_0_GOV_BASELINE_RECONCILIATION_REPORT.md`（`DAD35591…6A19`） | 本轮新增 |
| Registry v1.15 / ADR Index v1.8 / Acceptance Register v1.5 / Consistency Review v1.4 / Manifest Draft v0.5 / PO Decision Record v1.2 | — | **NOT CREATED / PENDING**（PO 确认），不得补造 |
| 附件包 v1.14 外部治理文档 | `D:\Download\P3_0_GOV_04_07_EXECUTION_PACKAGE_v1.14.zip`（423,964 bytes / SHA-256 `D6023CA798FB35DA59830288E0A7CE027E723F650925A0897081FE8945BD3009`） | 恢复证据来源；65/65 校验通过；**未集成仓库** |

## 4. 恢复证据与冲突登记（摘要）

- 附件包已核验：`sha256sum -c SHA256SUMS.txt` 65/65 OK；`archive_originals/` 中 ADR-P3-007～011、ADR Index v1.3、Registry v1.10、Register v1.0 等与仓库原件哈希一致。
- 已恢复 PO 决策证据：PO Decision Record v1.0（`B227956C…CA95`）、v1.1（`5A6A3274…46C6`）；PO 本会话确认可作为恢复依据；无外部签名（记录自述证据为 2026-12-18 会话 PO 明确指令）。
- 已恢复 ADR-P3-012 候选 v1.1：`docs/adr/ADR-P3-012-deterministic-m2-m3-no-llm-embeddings-numeric-confidence.md`（包内，7273 bytes / 111 行 / `84718065…538D3`）。
- **版本序列冲突**：附件包内 Registry v1.11～v1.14（包内 v1.11 `C4937002…B241`、v1.12 `CFDC0997…7EDA`、v1.13 `60607FB1…0099`、v1.14 `C7CAB505…C21F`）与仓库版本线（上轮 v1.11 `93EF3D47…F3F2`、本轮 v1.12）**同名不同内容**；附件包 ADR Index v1.7、Acceptance Register v1.4、Consistency Review v1.3、Manifest/Approval Draft v0.4 均未集成。S6 前须由 PO + Architecture Owner 确定 canonical 序列。
- **D01/D04 口径差异**：附件包 v1.14 README/Registry 记载为 `SUBMITTED / ARCHITECTURE REVIEW PENDING` 且称 v1.13 的 PASS 标签被取代；按 PO 确认，本恢复记录采用 `PASS (HISTORICAL) / FORMAL APPROVAL EVIDENCE PENDING`。后续需统一表述。
- **缺失仍存在**：D01/D04 正式架构复审签署、D05 R1.4 原始独立复审原文/补签、ADR-P3-012 Architecture Owner 正式批准、GOV-05 最终一致性审查、GOV-06 双签；均未补齐。

## 5. B1～B6 处理结果

| 编号 | 处理结果 | 状态 |
|---|---|---|
| B1 原基线文件缺失 | PO 确认按未生成处理；有效基线更正为仓库现状；不补造 | **CLOSED（基线更正）** |
| B2 ADR-P3-012 不存在 | 候选 v1.1 已恢复，PO 确认来源；Architecture Owner 批准仍待 | **PARTIALLY RESOLVED** |
| B3 ADR-007～011 状态/PO 决策证据 | PO Decision Record v1.0/v1.1 已恢复，PO 确认；仓库 ADR 文件仍 Proposed | **PARTIALLY RESOLVED** |
| B4 架构师签署证据缺失 | 附件包无原始签署，仍需 Architecture Owner 提供/补签 | **OPEN** |
| B5 D01/D04 状态冲突 | 按 PO 确认统一记为 `PASS (HISTORICAL) / FORMAL APPROVAL EVIDENCE PENDING`，不撤销既有 PASS | **CLOSED（口径登记）** |
| B6 前置 PO 裁决记录缺失 | 附件包恢复 PO Decision Record；PO 确认真实来源；集成待 S5/S6 | **PARTIALLY RESOLVED** |

## 6. Freeze 门禁（F01～F12）

| 编号 | 条件 | 当前状态 | 说明 |
|---|---|---|---|
| F01 | D01～D04 PASS | **PARTIALLY SATISFIED** | D02/D03 PASS；D01/D04 为 PASS (HISTORICAL) / FORMAL APPROVAL EVIDENCE PENDING，正式签署证据缺失 |
| F02 | D05 R1.4 PASS | 满足（既有治理登记） | 原始独立复审原文/补签仍缺（REC-03） |
| F03 | D05-G01～G07 CLOSED | 满足（7/7） | 未改 |
| F04 | ADR-P3-007～011 PO 决策正式核验/登记 | **NOT SATISFIED** | PO 决策证据已恢复，但仓库 ADR 仍 Proposed、未在 S5/S6 集成 |
| F05 | ADR-P3-012 正式批准/接受 | **NOT SATISFIED** | PO 接受证据已恢复；Architecture Owner 审查/批准 PENDING；仓库未创建 ADR |
| F06 | ADR Index 完整同步 | **NOT SATISFIED** | 仍为 v1.3，未集成附件 Index v1.7 |
| F07 | 架构师最终一致性审查 PASS | **NOT SATISFIED** | GOV-05 未执行 |
| F08 | 137 项测试状态如实保留 NOT RUN | 满足（已登记） | 137 项全部 NOT RUN |
| F09 | PO 正式 Freeze 确认 | **NOT SATISFIED** | 未进行 |
| F10 | 架构师正式 Freeze 确认 | **NOT SATISFIED** | 未进行 |
| F11 | Freeze Manifest 最终清单 | **NOT SATISFIED** | 只有附件 Draft v0.4（未集成）；FINAL 未创建 |
| F12 | Registry 正式 Freeze 登记 | **NOT SATISFIED** | 本 v1.12 为恢复状态登记，不是 Freeze 完成登记 |

- 任一未满足，P3.0 Design Freeze 保持 CONDITIONAL / NOT APPROVED，P3.1 保持 LOCKED。

## 7. 本轮交付物

| 文件 | 规模 | SHA-256 |
|---|---|---|
| `docs/p3/P3_0_GOV_BASELINE_RECONCILIATION_REPORT.md` | 20598 bytes / 179 行 | `DAD355914171D22CA0BF582B55C6BDA70233FD58E7182412A79291A9CFBE6A19` |
| `docs/p3/P3_0_TASK_REGISTRY_v1.12.md`（本文件，自哈希不内嵌） | — | — |

## 8. 历史保护与未执行事项

- 保留未改：`P3_0_TASK_REGISTRY_v1.5`～`v1.11` 及更早版本；D01～D05 全部设计版本与回执；`P3_0_GOV_FINAL_PREFLIGHT_REPORT.md`；`P3_ADR_INDEX.md` v1.3；`P3_0_ADR_ACCEPTANCE_REGISTER_v1.0.md`；`P3_0_ADR_P3_012_DECISION_RECORD.md`；`P3_0_D05_R1.4_ARCHITECTURE_REVIEW.md`；ADR-P3-001～011 原文；P1/P2 文档与冻结契约；应用源码/依赖/锁文件。
- 未集成：附件包任何文档未复制进 `docs/`；`docs/adr/` 仍无 ADR-P3-012；ADR-P3-007～011 仍为 Proposed。
- 未执行：ORM/Migration/API/前端代码；数据库连接/迁移/写入；编译/Lint/类型检查/测试；D05 137 项测试（NOT RUN）；Git Add/Commit/Push 或其他 Git 写操作；S1～S9；P3.1 工作。
- 未代签：PO 与 Architecture Owner 的签署/批准均未由本会话代替。

## 9. 下一步（完成恢复后停止）

1. PO 与 Architecture Owner 对恢复报告及本 Registry v1.12 作出确认；确认是否继续授权进入下一步。
2. Architecture Owner 补充/补签：D01-R2.3、D04-R2.3 正式复审；D05 R1.4 原始复审证据或补签；ADR-P3-012 v1.1 正式批准；完成 ADR-P3-011 正式分类；PO 确认范围排除（如仍未完成）。
3. PO + Architecture Owner 确定附件包 v1.14 与仓库版本线的 canonical 处理及 S6 集成范围。
4. 前置齐备后执行 **S0-R** 重新核验；通过后再按 `S0-R → S1～S5 → S6 GOV-04 → S7 GOV-05 → S8 GOV-06 → S9 GOV-07` 推进。
5. 仅当 F01～F12 全部满足且 PO 与 Architecture Owner 对同一最终 Manifest SHA-256 双签后，才可登记 Freeze；P3.1 在其后按既有 PO 授权解锁。

## 10. 变更记录

| 2026-12-19 | 1.12 | **P3.0-GOV-RECOVERY-01 恢复登记**：PO 授权并确认 REC-01～REC-06 前置问题；有效基线按 PO 确认更正（Registry v1.10/v1.11/v1.12、Index v1.3、Register v1.0）；确认 v1.15/v1.8/v1.5/v1.4/v0.5/v1.2 未生成（NOT CREATED/PENDING）；附件包 v1.14 65/65 校验通过，仅作恢复证据来源（未集成）；PO Decision Record v1.0/v1.1 与 ADR-P3-012 候选 v1.1 已恢复并由 PO 确认真实来源；D01/D04 记为 PASS (HISTORICAL) / FORMAL APPROVAL EVIDENCE PENDING；B1/B5 CLOSED（基线/口径）、B2/B3/B6 PARTIALLY RESOLVED、B4 OPEN；REC-01/02/06/07 DONE、REC-03 PARTIAL/OPEN、REC-04/05 PARTIAL；S0-R 与 S1～S9 未执行；新增恢复报告；未改任何历史版本/设计/ADR/Index/Register；Freeze 保持 CONDITIONAL / NOT APPROVED；P3.1 保持 PO AUTHORIZED / LOCKED；保留 v1.11 及更早原文件 |
