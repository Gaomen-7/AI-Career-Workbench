# P3.0 任务登记（Task Registry）v1.15

- 文档版本：**1.15**（承接 canonical `P3_0_TASK_REGISTRY_v1.14.md`；S0-R PASS；S1～S5 归档；S6 GOV-04 仓库集成已提交并登记为 CONDITIONALLY ACCEPTED；S7 GOV-05 审查裁决 BLOCKED / CORRECTION REQUIRED + GOV05-01/GOV05-02 哈希勘误闭环；历史版本均保留未覆盖）
- 日期：2026-12-19（Asia/Shanghai）
- 阶段：P3.0 Architecture & Design — Governance Closure（仅治理文档，不实施编码）
- 仓库基线：`7e0a9bc7c82695f4c42f250d9170b1864f54d96c`（main）；数据库基线：P2 Migration `0006`；**本轮未连接数据库**；D05 137 项测试全部 **NOT RUN**
- 执行依据：`P3.0-GOV-FINAL-01 v1.1`（PO 授权的 AI Architecture Owner 于本会话签发；§2/§14 正式裁决）；PO-01/PO-02 正式决定；PO Decision Record v1.0/v1.1；S0-R 核验结果；GOV-05 审查记录 `docs/p3/P3_0_GOV05_ARCHITECTURE_CONSISTENCY_REVIEW.md`（2026-12-19，BLOCKED / CORRECTION REQUIRED）§6 闭环要求
- 性质：本 Registry 仅登记真实集成结果、GOV-05 审查裁决与哈希勘误闭环，**不代表 P3.0 Design Freeze 正式完成**，不构成编码授权或密码学数字签名

## 1. 当前权威阶段状态

| 项目 | 状态 | 说明 / 证据 |
|---|---|---|
| S0-R 恢复后基线完整性核验 | **PASS** | `P3_0_GOV_FINAL_PREFLIGHT_RECHECK_REPORT.md`（17330 bytes / 167 行 / `CBD5F45C…108A`）；全部预期哈希与外部包 65/65 校验 MATCH |
| D01-R2.3 | **PASS**；F15/F16 CLOSED | S1 `P3_0_D01_R2.3_ARCHITECTURE_REVIEW.md`（`76F1AC85…52B6`）；原件未改 `1BFB1B20…1E8E` |
| D02-R1.4 | **PASS** | 原件未改 `1EBAC388…D45F` |
| D03 v1.0 | **PASS**；U-05 CLOSED | 原件未改 `9BC47688…6CF7`；U-05 由 ADR-P3-012 关闭登记 |
| D04-R2.3 | **PASS**；F15/F16 CLOSED | S2 `P3_0_D04_R2.3_ARCHITECTURE_REVIEW.md`（`B73CD9EA…971B`）；原件未改 `541BE905…3E7C` |
| D05 R1.4 | **PASS**；G01～G07 7/7 CLOSED；R14-01～R14-04 ACCEPTED | S4 FINAL 补签 `P3_0_D05_R1.4_ARCHITECTURE_REVIEW_FINAL.md`（`7D756F1D…627F`，未改）；原件未改 `218FCA5F…593E`；不要求 R1.5 |
| D05 测试规格 | **137 项全部 NOT RUN** | 未执行、未声称通过；如实登记即 F08 满足，不代表测试通过 |
| ADR-P3-001～006 | **Accepted**（6） | 未改；与 Index v1.4 / Register v1.1 一致 |
| ADR-P3-007～010 | **Accepted**（4，2026-12-19 集成） | PO Record v1.0 ACCEPT + 架构 R2 原则接受；仅治理状态/接受依据更新，实质正文未改 |
| ADR-P3-011 | **Proposed / DEFERRED / NON-BLOCKING / P3.0 Accepted Scope: Excluded**（1） | PO DEFER（2026-12-18）+ PO-02 CLOSED（2026-12-19）+ S5 架构分类 NON-BLOCKING / FUTURE M4（2026-12-19）；不授权 M4 |
| ADR-P3-012 | **Accepted**（1，精确 v1.1，2026-12-19 集成） | PO ACCEPT 精确 v1.1（2026-12-18）+ S3 架构正式 APPROVED（2026-12-19）；候选 `84718065…538D3`，集成后 `B5610E07…5A67`；不要求 v1.2 |
| S1～S5 正式审批证据归档 | **DONE** | S1/S2/S3/S5 新增归档；S4 只核验未覆盖；见 §4 |
| S6 GOV-04 正式仓库集成 | **CONDITIONALLY ACCEPTED（待勘误闭环确认）** | 2026-12-19 完成版本隔离归档、ADR 状态集成、Index v1.4、Register v1.1；GOV-05 审查独立核验证据包完整性通过（ZIP `C8FFBFD8…7D3D`，`140/140` OK），因 GOV05-01/GOV05-02 哈希文本错误登记为 CONDITIONALLY ACCEPTED；勘误已补正（§5.1），待 Architecture Owner 确认闭环 |
| S7 GOV-05 最终独立一致性审查 | **BLOCKED / CORRECTION REQUIRED** | 2026-12-19 Architecture Owner 已审查并出 `P3_0_GOV05_ARCHITECTURE_CONSISTENCY_REVIEW.md`（5933 bytes / 138 行 / `6D10DE07…6C45`）；阻断项 GOV05-01/GOV05-02 已按 §5.1 补正，**待 Architecture Owner 重新执行 S7**；不进入 S8/S9 |
| S8 GOV-06 PO + Architecture Owner 双签 | **PENDING** | 未签署；须同一最终 Manifest 完整 SHA-256 |
| S9 GOV-07 Freeze 登记 | **PENDING** | 未执行；F12 为 S9 最终结果，不作为 S8 前置 |
| PO-01 主治理版本线 | **CLOSED** | 采用仓库 Registry v1.10 → v1.11 → v1.12 → v1.13 为 canonical；外部同名版本独立归档、禁止覆盖 |
| PO-02 ADR-P3-011 范围 | **CLOSED** | 排除出当前 P3.0 Freeze 必须 Accepted 的范围；延期 M4；保持 Proposed / DEFERRED；不授权 M4 |
| P3.0 Design Freeze | **CONDITIONAL / NOT APPROVED** | 未宣布；F01～F12 中 7/12 满足，F07/F09/F10/F11/F12 PENDING |
| P3.1 Coding | **PO AUTHORIZED / LOCKED** | Freeze 正式通过前保持锁定；未启动 P3.1 工作 |

## 2. 本轮正式裁决与治理决定登记

1. **设计状态**：D01-R2.3 PASS / F15/F16 CLOSED；D02-R1.4 PASS；D03 v1.0 PASS / U-05 CLOSED；D04-R2.3 PASS / F15/F16 CLOSED；D05 R1.4 PASS / G01～G07 CLOSED / R14-01～R14-04 ACCEPTED / 137 NOT RUN；不要求 D01/D04 R2.4 或 D05 R1.5。
2. **ADR 裁决**：001～006 维持 Accepted；007～010 Accepted；011 NON-BLOCKING / FUTURE M4 且 PO DEFERRED / P3.0 范围排除；012 v1.1 经 PO 接受精确文本 + Architecture Owner 正式 APPROVED 后 Accepted；Change history 重复行为非阻断勘误、本轮未修正。
3. **PO-01 CLOSED**：canonical 主治理版本线 = 仓库 v1.10（`EB922562…D05B`）、v1.11（`93EF3D47…F3F2`）、v1.12（`88F9608C…3D6C`）、v1.13（`D1A593D0…475D0`）；外部包同名 Registry v1.11～v1.14（`C4937002…B241`、`CFDC0997…7EDA`、`60607FB1…0099`、`C7CAB505…C21F`）均为同名不同内容的并行版本，独立归档于 `docs/p3/governance_evidence/external_package_v1.14/`，不替换、不直接作为当前最终登记。
4. **PO-02 CLOSED**：ADR-P3-011 正式排除出 P3.0 Freeze 必须 Accepted 范围，延期未来 M4 治理；状态保持 Proposed / DEFERRED；不授权 M4 编码。
5. **PO 数据治理七项政策**：ACCEPT 保持有效（R13-04，2026-12-18；来源：D05 R1.3 回执 §5、Registry v1.8、D05 计划 §10.7 第 5 条/§14.1.2）；逐项见 `P3_0_PO_GOVERNANCE_DECISION_RECORD.md` §4，本轮未改任何政策。
6. **归档主体与日期**：S1～S5 归档日期 2026-12-19；审查主体记为「PO 授权的 AI Architecture Owner（本会话）」；不伪造外部签名、历史原始签署件或密码学数字签名。
7. **GOV-05 正式裁决（2026-12-19）**：**BLOCKED / CORRECTION REQUIRED**。证据包完整性独立核验 PASS（ZIP `C8FFBFD8…7D3D`；`SHA256SUMS` 140/140 OK、0 缺失、0 错误；ADR 状态、Freeze 门禁与未越权声明一致）；阻断项 GOV05-01（D04-R2.3 归档哈希多 1 个 `D`）、GOV05-02（P2 API Contract 归档哈希多 1 个 `A`）。审查记录 `docs/p3/P3_0_GOV05_ARCHITECTURE_CONSISTENCY_REVIEW.md`（5933 / 138 / `6D10DE0772FAF46CC77C4203A61D1037FBEED68CAD08D5D656564366B5056C45`），由 Architecture Owner 于 2026-12-19 生成；本轮仅登记，未代签、未改写。
8. **哈希勘误整改（2026-12-19）**：按审查记录 §6 新增 `docs/p3/P3_0_GOV05_CORRECTION_ERRATA.md`；生成修订版 `docs/p3/P3_0_GOV04_REPOSITORY_INTEGRATION_REPORT_v1.1.md`（仅勘误两处哈希字符串）；本 Registry v1.15 承继全部状态并更正哈希登记；重建 GOV-05 复审输入证据包 `P3_0_GOV05_CORRECTION_EVIDENCE_PACKAGE_v1.1.zip`（整包大小与 SHA-256 登记于包外 `docs/p3/P3_0_GOV05_CORRECTION_DELIVERY_RECORD.md`）；原交付文件、Registry v1.14、报告 v1.0、交付记录 v1.0、证据包 v1.0 全部保留未改。

## 3. S0-R 核验结果摘要

- Git：`main` / HEAD `7e0a9bc7c82695f4c42f250d9170b1864f54d96c` / 单工作树；`docs/p3` 与 `docs/adr` 未跟踪；`git diff --stat` 与 `git diff --cached --stat` 为空（不等同于未跟踪文件已入库）；本轮无 Git 写操作。
- 正式设计原件 D01～D05 全部大小、行数、SHA-256 与预期一致（见 §1 与 S0-R 报告 §1.2），无修改。
- Registry v1.10～v1.13 历史文件哈希全部 MATCH，未被覆盖或替换。
- 外部执行包 ZIP 423964 bytes / `D6023CA7…3009` MATCH；解压 65 文件 `SHA256SUMS.txt` 65/65 OK、0 FAIL；`archive_originals/` 13 文件与仓库原件 13/13 MATCH。
- 关键证据：S4 FINAL `7D756F1D…627F`、ADR-P3-011 原件 `D060337C…D557`、ADR-P3-012 候选 v1.1 `84718065…538D3`、PO Record v1.0 `B227956C…CA95`、PO Record v1.1 `5A6A3274…46C6` 全部 MATCH。
- 结论：**S0-R PASS**；无新阻断项。详见 `docs/p3/P3_0_GOV_FINAL_PREFLIGHT_RECHECK_REPORT.md`。

## 4. S1～S5 归档结果

| 工作包 | 文件 | 结果 | 大小 / 行数 | SHA-256 |
|---|---|---|---|---|
| S1 | `docs/p3/P3_0_D01_R2.3_ARCHITECTURE_REVIEW.md` | DONE（新增） | 2290 / 43 | `76F1AC85D3F479D41C9FA34C01672CDBA406D0369C8871FD1B791EE2A70452B6` |
| S2 | `docs/p3/P3_0_D04_R2.3_ARCHITECTURE_REVIEW.md` | DONE（新增） | 2280 / 43 | `B73CD9EAFFFE78A3934116F3BF7FF0DF58A4BE72FDDFC99721B932EEEBFC971B` |
| S3 | `docs/p3/P3_0_ADR_P3_012_ARCHITECTURE_APPROVAL.md` | DONE（新增） | 3624 / 48 | `D88653017D02003504F7374C592A54A012FE7DFC6923E82138066E70062151FB` |
| S4 | `docs/p3/P3_0_D05_R1.4_ARCHITECTURE_REVIEW_FINAL.md` | 已存在，仅核验，未改 | 3863 / 118 | `7D756F1D52CFC358BC7C3C0BE9C35857BA3CC9EFE3F79A92C70AC57BB27C627F` |
| S5 | `docs/p3/P3_0_ADR_P3_011_ARCHITECTURE_SCOPE_CLASSIFICATION.md` | DONE（新增） | 3056 / 55 | `186B3B912C9187B862FC0DEECF9382ACAA61D92C499F15D6E43CA20168D26C97` |

配套新增：`P3_0_PO_GOVERNANCE_DECISION_RECORD.md`（4752 / 64 / `D46CBB50…12DD`）；`P3_0_M4_DEFERRED_GOVERNANCE_ITEMS.md`（2299 / 36 / `56B574BB…8CD5`）；任务书原文归档 `docs/p3/governance_evidence/inputs/P3_0_GOV_FINAL_01_v1.1_TASKBOOK.md`（18166 / 679 / `BCE3EBC6…49B9`，非外部签名件）。

## 5. GOV-04 集成结果摘要

- **外部包独立归档**：`docs/p3/governance_evidence/external_package_v1.14/`，含原始 ZIP（423964 bytes / `D6023CA7…3009`）、`extracted/` 65 文件解压树（66 文件含 SHA256SUMS，65/65 通过）、`ARCHIVE_MAP.md`（7133 / 68 / `F0D51146…9C41`）。未修改包内文件，未替换任何 canonical 同名文件。
- **修改前原件保存**：`docs/p3/governance_evidence/adr_preintegration_v1/` 保存 ADR-P3-007～011 原件、ADR-P3-012 候选 v1.1、Index v1.3、Register v1.0、ADR-P3-012 决策记录；哈希与修改前一致。
- **ADR 集成**：001～006 未改；007～010 仅状态行 + PO 接受登记区块；011 保持 Proposed 仅状态行 + 治理状态登记区块；012 从候选 v1.1 创建，仅治理状态/接受依据/历史元数据更新，实质决策正文与 Change history 重复行均未改；差异证据见 `docs/p3/governance_evidence/adr_diffs/DIFF_EVIDENCE.md`（4563 / 41 / `8B39529A…E4D`）。
- **Index v1.4**：`docs/p3/P3_ADR_INDEX_v1.4.md`（12062 / 101 / `9D603A13…05D4`）；原 `docs/p3/P3_ADR_INDEX.md` v1.3（`DD4870DF…A00E`）未改。
- **Acceptance Register v1.1**：`docs/p3/P3_0_ADR_ACCEPTANCE_REGISTER_v1.1.md`（8286 / 75 / `AA336504…F37`）；原 v1.0（`09F58064…FF26`）未改；外部同名 v1.1～v1.4 隔离归档、不作为 canonical。
- **ADR 目标状态**：总数 12；Accepted 11（001～010、012）；Proposed / DEFERRED / NON-BLOCKING 1（011）。
- **设计原件哈希不变**：D01 `1BFB1B208AD2751283D882EBE26FE77F12A250508068E8FFFC3F5BBAA1C91E8E`；D02 `1EBAC38896D50B621E9D436AC4250DE4455167F5C3A750026371E2F6EDD4745F`；D03 `9BC47688498A0ED7E2AA0E6B790CCAC2F627514728511B3F40B0F4389E3F6CF7`；D04 `541BE905C844F40086BBA11A49B2EC57FA82EF6B986EDB13585C479273173E7C`；D05 `218FCA5F67680D4AE18B045859A5999AE3E666DBEB0A945675FB62855C4D593E`。
- **GOV-04 集成报告**：`docs/p3/P3_0_GOV04_REPOSITORY_INTEGRATION_REPORT.md`（报告自身哈希与证据包 ZIP 哈希登记于包外 `P3_0_GOV04_DELIVERY_RECORD.md`）。

### 5.1 GOV-05 审查与哈希勘误闭环（2026-12-19）

- 审查记录：`docs/p3/P3_0_GOV05_ARCHITECTURE_CONSISTENCY_REVIEW.md`（5933 bytes / 138 行 / `6D10DE0772FAF46CC77C4203A61D1037FBEED68CAD08D5D656564366B5056C45`）；裁决 **GOV-05：BLOCKED / CORRECTION REQUIRED**；证据包完整性独立核验 PASS（ZIP `C8FFBFD866A9BD812F749B4ECB015FAA513895176AF3CDAC1B35648E754A7D3D`，`SHA256SUMS` 140/140 OK）。
- **GOV05-01（已勘误）**：`docs/p3/P3_0_D04_R2.3_ARCHITECTURE_REVIEW.md` 实测 SHA-256 为 `B73CD9EAFFFE78A3934116F3BF7FF0DF58A4BE72FDDFC99721B932EEEBFC971B`（64 位）；历史文件误记为 65 位字符串（多 1 个 `D`）：Registry v1.14 第 58/121 行、GOV-04 报告 v1.0 第 35/112 行、交付记录 v1.0 第 15 行。历史文件按原字节保留；本 Registry 与报告 v1.1 已更正。
- **GOV05-02（已勘误）**：`docs/p2/API_CONTRACT_P2_V1_R2.3.md` 实测 SHA-256 为 `064C372C780E9E0DEC137A4FEA7793C9B194F3B114E0FD6AA035A2EE130F7354`（64 位）；GOV-04 报告 v1.0 第 258 行误记为 65 位字符串（多 1 个 `A`）；报告 v1.1 已更正；证据包 `SHA256SUMS.txt` 原即使用正确值，包内载荷未受影响。
- 勘误记录：`docs/p3/P3_0_GOV05_CORRECTION_ERRATA.md`（错误值、正确值、实测命令与日期）；修订版报告：`docs/p3/P3_0_GOV04_REPOSITORY_INTEGRATION_REPORT_v1.1.md`（`BCEBD27DC3D3A0335F9F9CD540E1C7CB6EF1209661C676AA29399100E1656726`；原 v1.0 `C75581A6…B916` 保留未改）。
- 重建 GOV-05 复审输入证据包：`P3_0_GOV05_CORRECTION_EVIDENCE_PACKAGE_v1.1.zip`（复审输入，非 Freeze Manifest / 批准包；整包大小与 SHA-256 登记于包外 `docs/p3/P3_0_GOV05_CORRECTION_DELIVERY_RECORD.md`）。
- 未执行：未宣布 S7 通过、未进入 S8 GOV-06、未执行 S9 GOV-07、未宣布 Freeze、未解锁 P3.1、未运行业务测试、未连接数据库、未执行 Git 写操作。

## 6. B1～B6 治理阻断复核

| 编号 | 验收要求 | 最新状态 | 证据 |
|---|---|---|---|
| B1 | 有效基线更正及 PO-01 正式归档 | **CLOSED** | S0-R 报告 §1/§3；PO-01 CLOSED 记录；外部版本隔离归档 |
| B2 | ADR-P3-012 精确文本及双方批准完成集成 | **CLOSED** | PO Record v1.1（`5A6A3274…46C6`）；S3（`D8865301…51FB`）；ADR-P3-012 集成文件（`B5610E07…5A67`）；Index/Register 同步 |
| B3 | ADR-P3-007～011 状态与正式决策一致 | **CLOSED** | ADR 状态：007～010 Accepted、011 Proposed/DEFERRED/NON-BLOCKING/Excluded；Index v1.4 / Register v1.1 / 本 Registry 一致 |
| B4 | S1～S5 正式架构审批证据真实归档 | **CLOSED**（S1～S5 部分已归档）；GOV-05/GOV-06 未执行，单列待办 | S1/S2/S3/S4/S5 文件（§4）；GOV-05 见 F07、GOV-06 见 F09/F10 |
| B5 | D01/D04 正式 PASS 口径统一 | **CLOSED** | S1/S2 归档；本 Registry §1；Index v1.4 / Register v1.1 统一为 PASS |
| B6 | 全部恢复 PO 决策及新增 PO-01/02 正式归档 | **CLOSED** | PO Record v1.0/v1.1 原件隔离归档并引用；PO-01/PO-02 CLOSED 记录；七项数据治理政策记录引用 |

**独立待办（不因 B4 关闭而消除）**：GOV-05 最终独立一致性审查（S7）未执行；GOV-06 双签（S8）未签署；GOV-07（S9）未执行；不得虚报已批准。

## 7. Freeze 门禁 F01～F12

| 编号 | 条件 | 最新状态 | 证据 / 说明 |
|---|---|---|---|
| F01 | D01～D04 PASS 及证据齐备 | **SATISFIED** | D01/D02/D03/D04 PASS；S1/S2 归档；F15/F16 CLOSED；U-05 CLOSED |
| F02 | D05 R1.4 PASS 及证据齐备 | **SATISFIED** | S4 FINAL（`7D756F1D…627F`）；D05 R1.4 PASS；原治理登记保留 |
| F03 | D05-G01～G07 CLOSED | **SATISFIED**（7/7） | 未改 |
| F04 | ADR-P3-007～011 决策集成 | **SATISFIED** | 007～010 Accepted；011 PO DEFER + 架构 NON-BLOCKING/FUTURE M4 + PO-02 范围排除；Index/Register 已同步 |
| F05 | ADR-P3-012 正式批准集成 | **SATISFIED** | PO 精确 v1.1 ACCEPT + AO APPROVED；ADR-P3-012 Accepted；S3 归档 |
| F06 | ADR Index 同步 | **SATISFIED** | canonical Index v1.4（`9D603A13…05D4`）同步 001～012 状态与哈希 |
| F07 | GOV-05 最终一致性审查 PASS | **PENDING** | 2026-12-19 审查裁决 **BLOCKED / CORRECTION REQUIRED**（GOV05-01/02）；勘误已补正（§5.1），待 Architecture Owner 重新执行 S7；PASS 前 F07 不得标 SATISFIED |
| F08 | 137 项测试状态如实保留 NOT RUN | **SATISFIED（仅状态如实登记）** | 137 项全部 NOT RUN；不表示测试通过 |
| F09 | PO 正式 Freeze 确认 | **PENDING** | 未进行 |
| F10 | Architecture Owner 正式 Freeze 确认 | **PENDING** | 未进行 |
| F11 | 最终 Freeze Manifest | **PENDING** | 仅外部 Draft v0.4（隔离归档、草案参考）；FINAL 未创建 |
| F12 | GOV-07 Registry 正式 Freeze 登记 | **PENDING** | S9 未执行；F12 为 S9 最终结果，不作为 S8 双签前置 |

**合计：7/12 SATISFIED（F01～F06、F08）；5 项 PENDING（F07、F09、F10、F11、F12）。** Freeze 保持 **CONDITIONAL / NOT APPROVED**，P3.1 保持 **LOCKED**。

## 8. 未执行 / 未修改声明

- 未执行：业务代码/依赖/锁文件/Migration 修改；数据库连接/迁移/写入；编译/Lint/类型检查/测试；D05 137 项测试全部 NOT RUN；Git add/commit/push/merge 或其他 Git 写操作；P3.1 工作。
- GOV-05 已由 Architecture Owner 于 2026-12-19 执行并裁决 BLOCKED / CORRECTION REQUIRED；本 Registry 仅登记，未代改裁决。未执行：GOV-06 双签、GOV-07 Freeze 登记；未创建正式 Freeze Manifest/Approval/Decision/Closeout；未宣布 Freeze；未解锁 P3.1。
- 未修改：D01～D05 所有设计版本与回执；Registry v1.10～v1.14；Index v1.3；Register v1.0；S4 FINAL；Preflight Report；Recovery Report；GOV-04 报告 v1.0；GOV-04 交付记录；GOV-05 审查记录；外部包内全部文件；P1/P2 文档与冻结契约；ADR-P3-001～012 集成件；GOV-04 证据包 v1.0。
- 未代签：未替 PO 或 Architecture Owner 签署；未伪造历史时间、外部身份签名或数字签名。

## 9. 本轮交付物（不含自身；报告/ZIP 哈希见交付记录）

| 文件 | 规模（bytes / 行） | SHA-256 |
|---|---|---|
| `docs/p3/P3_0_GOV_FINAL_PREFLIGHT_RECHECK_REPORT.md` | 17330 / 167 | `CBD5F45C645F382417707863F996E0637326199F5CDC2791C18F15B19795108A` |
| `docs/p3/P3_0_D01_R2.3_ARCHITECTURE_REVIEW.md` | 2290 / 43 | `76F1AC85D3F479D41C9FA34C01672CDBA406D0369C8871FD1B791EE2A70452B6` |
| `docs/p3/P3_0_D04_R2.3_ARCHITECTURE_REVIEW.md` | 2280 / 43 | `B73CD9EAFFFE78A3934116F3BF7FF0DF58A4BE72FDDFC99721B932EEEBFC971B` |
| `docs/p3/P3_0_ADR_P3_012_ARCHITECTURE_APPROVAL.md` | 3624 / 48 | `D88653017D02003504F7374C592A54A012FE7DFC6923E82138066E70062151FB` |
| `docs/p3/P3_0_ADR_P3_011_ARCHITECTURE_SCOPE_CLASSIFICATION.md` | 3056 / 55 | `186B3B912C9187B862FC0DEECF9382ACAA61D92C499F15D6E43CA20168D26C97` |
| `docs/p3/P3_0_M4_DEFERRED_GOVERNANCE_ITEMS.md` | 2299 / 36 | `56B574BB2288368B5EEFD961EA2862A6C44242B905FD7974EFFDD94162398CD5` |
| `docs/p3/P3_0_PO_GOVERNANCE_DECISION_RECORD.md` | 4752 / 64 | `D46CBB50CEEA9919FD652ECDF5F90474BD1EAD6D485DE1B7F42726B3B29612DD` |
| `docs/p3/P3_ADR_INDEX_v1.4.md` | 12062 / 101 | `9D603A13C6836D5B3567E4421891EC11490FBDAFD91DA8ACDEAFFCCC423105D4` |
| `docs/p3/P3_0_ADR_ACCEPTANCE_REGISTER_v1.1.md` | 8286 / 75 | `AA3365046E1CA404E191A27A65F73512A14EA4D9F6A3BE3C4D58B66F4D5B4F37` |
| `docs/p3/governance_evidence/adr_diffs/DIFF_EVIDENCE.md` | 4563 / 41 | `8B39529AAC13AB2F06885E6E4EAFAB08C3366A1CC157687CCEA76E1DBFE35E4D` |
| `docs/p3/governance_evidence/external_package_v1.14/ARCHIVE_MAP.md` | 7133 / 68 | `F0D5114660474C2709E19E67F16C40718BFBDE6BBB23C74E1A2749AA26D89C41` |
| `docs/p3/governance_evidence/inputs/P3_0_GOV_FINAL_01_v1.1_TASKBOOK.md` | 18166 / 679 | `BCE3EBC6AFC8C0A43BD5D3DE993F89B934D9E551CDFB978C6E6EBBB6A9E349B9` |
| `docs/adr/ADR-P3-007-design-execution-separation-no-coding-runtime.md` | 4024 / 39 | `376F6DF381DBB0FC26E579B1E4D4CE5E887AE703C47747326710EAF5B12A3E54` |
| `docs/adr/ADR-P3-008-file-package-first-agent-handoff.md` | 3858 / 39 | `FB879CCAC751BF085E6DC7962F329F106814F58305CBE25B23B2B92B0F72E1F7` |
| `docs/adr/ADR-P3-009-blueprint-project-lifecycle-separation.md` | 3890 / 39 | `4CD844D6AE0D5AAB7F2D81D5FA452BD63D82368F189090E29CA4626190A726EE` |
| `docs/adr/ADR-P3-010-replaceable-llm-provider.md` | 4268 / 39 | `8970C8885A06356EDB7DA3DD8040F597C1D16AF869C7F51DAA2B9AE2E3572624` |
| `docs/adr/ADR-P3-011-published-blueprints-task-packages-immutable.md` | 4299 / 42 | `5F2297D6CA8C552B6A9095582CBFAB1755CCB66CCE4569F2CBD46FE331029EF4` |
| `docs/adr/ADR-P3-012-deterministic-m2-m3-no-llm-embeddings-numeric-confidence.md` | 8040 / 115 | `B5610E078F5CD99883C2903CDBE3D3C097305ABE803CB91A03F762F6F1515A67` |
| `docs/p3/P3_0_GOV05_ARCHITECTURE_CONSISTENCY_REVIEW.md` | 5933 / 138 | `6D10DE0772FAF46CC77C4203A61D1037FBEED68CAD08D5D656564366B5056C45` |
| `docs/p3/P3_0_GOV04_REPOSITORY_INTEGRATION_REPORT_v1.1.md` | 27552 / 273 | `BCEBD27DC3D3A0335F9F9CD540E1C7CB6EF1209661C676AA29399100E1656726` |

另交付：`docs/p3/P3_0_GOV04_REPOSITORY_INTEGRATION_REPORT.md`（v1.0，保留未改）、`P3_0_GOV04_INTEGRATION_EVIDENCE_PACKAGE_v1.0.zip`（保留未改）、`docs/p3/P3_0_GOV04_DELIVERY_RECORD.md`（保留未改）、`docs/p3/P3_0_GOV05_CORRECTION_ERRATA.md`、`P3_0_GOV05_CORRECTION_EVIDENCE_PACKAGE_v1.1.zip`、`docs/p3/P3_0_GOV05_CORRECTION_DELIVERY_RECORD.md`（路径/大小/SHA-256 统一登记于 `docs/p3/P3_0_GOV05_CORRECTION_DELIVERY_RECORD.md`）；外部隔离归档目录与 `adr_preintegration_v1/` 原始件目录均保留。

## 10. 历史保护与下一步

- 历史保护：Registry v1.10～v1.13 及更早版本全部保留；`P3_0_GOV_FINAL_PREFLIGHT_REPORT.md`、`P3_0_GOV_BASELINE_RECONCILIATION_REPORT.md`、S0 原报告、Index v1.3、Register v1.0、ADR-P3-011 原治理登记、ADR-P3-012 决策记录 v1.0、D01～D05 原件、P1/P2 冻结文档均未覆盖。
- 下一步：Architecture Owner 验收本轮哈希勘误闭环 → **Architecture Owner 重新执行 S7 GOV-05 最终独立一致性审查**（输入：`P3_0_GOV05_CORRECTION_EVIDENCE_PACKAGE_v1.1.zip`；整包 SHA-256 见交付记录）→ PASS 后依次 S8 GOV-06 双签（同一最终 Manifest 完整 SHA-256，F09/F10/F11）、S9 GOV-07 Freeze 登记（F12）。仅当 F01～F12 全部满足且双方确认同一最终 Manifest SHA-256 后，才可宣布 Freeze 并解锁 P3.1。
- 本轮在 S6 GOV-04 完成后停止；未提前批准 GOV-05、未签署 GOV-06、未执行 GOV-07。

## 11. 变更记录

| 日期 | 版本 | 变更摘要 |
|---|---|---|
| 2026-12-19 | 1.15 | **GOV-05 裁决登记 + 哈希勘误闭环**：GOV-05 = BLOCKED / CORRECTION REQUIRED（GOV05-01 D04 哈希多 1 个 `D`、GOV05-02 P2 API 哈希多 1 个 `A`）；新增勘误记录、修订版报告 v1.1、重建复审证据包 v1.1；S6 登记 CONDITIONALLY ACCEPTED；F07 仍 PENDING；Freeze CONDITIONAL / NOT APPROVED；P3.1 PO AUTHORIZED / LOCKED；历史文件未覆盖。 |
| 2026-12-19 | 1.14 | **S0-R PASS + S1～S5 归档 + S6 GOV-04 集成**：新增 S1/S2/S3/S5 归档、PO 治理决定记录、M4 延期清单；ADR-P3-007～010 集成 Accepted、011 登记 Proposed/DEFERRED/NON-BLOCKING/Excluded、012 集成 Accepted（精确 v1.1）；Index v1.4、Register v1.1；外部包 v1.14 独立归档；B1～B6 CLOSED；F01～F06/F08 SATISFIED（7/12），F07/F09～F12 PENDING；137 项测试全部 NOT RUN；Freeze CONDITIONAL / NOT APPROVED；P3.1 PO AUTHORIZED / LOCKED；历史文件均未覆盖。 |
| 2026-12-19 | 1.13 | （历史）GOV-RECOVERY-01 验收；D05 R1.4 补签归档；S4 DONE；历史保留 |