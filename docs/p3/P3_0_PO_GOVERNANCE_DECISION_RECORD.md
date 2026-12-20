# P3.0 — PO 正式治理决定记录（PO-01 / PO-02 及七项数据治理政策）

- 文档版本：v1.0
- 日期：2026-12-19（Asia/Shanghai）
- 决策主体：Product Owner（PO）
- 证据来源：`P3.0-GOV-FINAL-01 v1.1` §2.3 / §2.4 / §14 及本会话 PO 正式决定；七项数据治理政策原始决定见 `docs/p3/P3_0_D05_R1.3_REVIEW_SUBMISSION.md` §5、`docs/p3/P3_0_TASK_REGISTRY_v1.8.md`、D05 R1.4 计划 §10.7 第 5 条/§14.1.2
- 性质：PO 正式决定记录；不伪造外部签名或密码学数字签名

## 1. PO-01 — 主治理版本线（CLOSED）

**正式决定（原文摘录，任务书 §2.3）：**

> CLOSED。
> 采用实际仓库 Registry v1.10 → v1.11 → v1.12 → v1.13 为 canonical 主治理版本线。
> 外部同名版本独立归档，禁止覆盖。

- 状态：**CLOSED**。
- canonical 历史版本：v1.10（`EB922562…D05B`）、v1.11（`93EF3D47…F3F2`）、v1.12（`88F9608C…3D6C`）、v1.13（`D1A593D0…475D0`），均保留未改。
- 外部执行包 `P3_0_GOV_04_07_EXECUTION_PACKAGE_v1.14.zip`（`D6023CA7…3009`）内的同名 Registry v1.11/v1.12/v1.13/v1.14 与 canonical 同名不同内容，**独立归档**于 `docs/p3/governance_evidence/external_package_v1.14/`，不替换 canonical、不直接作为当前仓库最终登记。
- 本轮新增 canonical Registry v1.14 由本任务书授权，仅承接本轮真实集成登记，不采用外部同名 v1.14。

## 2. PO-02 — ADR-P3-011 范围（CLOSED）

**正式决定（原文摘录，任务书 §2.4）：**

> CLOSED。
> ADR-P3-011 正式排除出当前 P3.0 Freeze 必须 Accepted 的范围，延期至未来 M4 治理。
> 状态保持 Proposed / DEFERRED。
> 本决定不授权 M4 编码。

- 状态：**CLOSED**。
- 与 Architecture Owner 正式分类 **NON-BLOCKING / FUTURE M4** 合并登记（见 `P3_0_ADR_P3_011_ARCHITECTURE_SCOPE_CLASSIFICATION.md`）。
- ADR-P3-011 保持 Proposed / DEFERRED；不改为 Accepted、不删除；M4 后续事项见 `P3_0_M4_DEFERRED_GOVERNANCE_ITEMS.md`。

## 3. 恢复的 PO Decision Record v1.0 / v1.1（原始证据）

以下两份 PO 正式决定原件已在附件包中恢复，并由 PO 于恢复流程确认为真实来源；本轮原样隔离归档于 `docs/p3/governance_evidence/external_package_v1.14/extracted/docs/p3/`，不修改：

| 文件 | 大小 / 行数 | SHA-256 | 内容摘要 |
|---|---|---|---|
| `P3_0_ADR_PO_DECISION_RECORD_v1.0.md` | 2723 bytes / 40 行 | `B227956C7994DBFD63402A991BEB55D509F0D02BE7E7FD377670190F381CCA95` | GOV-02：ADR-P3-007～010 ACCEPT；ADR-P3-011 DEFER；GOV-03：ADR-P3-012 REQUIRED |
| `P3_0_ADR_PO_DECISION_RECORD_v1.1.md` | 2966 bytes / 56 行 | `5A6A3274BB131342EE45CFF4E2A6FCD2D865578D00B467D9B071DBCCDCB546C6` | ADR-P3-012 精确 v1.1 文本 ACCEPT；无实质变更；D02/D03/D05 契约不变 |

- 两份记录记载的决策日期为 2026-12-18（按原始记录保留，不重写）；本轮归档引用日期为 2026-12-19。
- 外部包中 `P3_0_ADR_Acceptance_Register_v1.1～v1.4`、`P3_ADR_INDEX` v1.7、Consistency Review 等为并行历史草案/技术输入，不作为本节正式 PO 决定，不采用为 canonical。

## 4. PO 数据治理七项政策（ACCEPT 保持有效）

PO 于 2026-12-18 本会话（问题 ID `po_r13_04`）正式选择 **ACCEPT（正式确认全部 7 项政策）**；本轮核验记录一致并保持有效，未改动任何政策内容。逐项如下（来源：`docs/p3/P3_0_D05_R1.3_REVIEW_SUBMISSION.md` §5）：

1. M2 `jd_requirement_skill_mappings.review_note` 源行在 owner 个人清除后继续保留；
2. M2-09 `idempotency_records.response_json` 中的完整 `{rows, summary}` 在 owner 清除后继续保留；
3. M3 `gap_analyses.input_snapshot_json` 中的 `review_note` 副本随 owner M3 图清除；
4. 个人导出可以包含相关 `review_note` 副本及必要共享引用上下文；
5. 导出包副本按个人数据导出生命周期处理；
6. M2 共享源数据后续删除/脱敏必须经过独立 ADR 与 PO 审批；
7. 备份残留继续执行既定留存和恢复政策。

补充边界（R1.3 回执 §5）：接受 M2 源行及 M2-09 ledger 在 owner 清除后保留；接受 M3 快照副本随 owner 清除；处置导出副本不代表删除 M2 源行或 M2-09 ledger；备份恢复流程必须查询受控清除档案并重新应用未完成的清除记录。

## 5. 效力与后果

- PO-01、PO-02 正式决定已归档并 CLOSED；用于 S6 GOV-04 的版本隔离与 ADR-P3-011 状态登记。
- 本记录不宣布 P3.0 Design Freeze、不批准 GOV-05、不签署 GOV-06、不授权 P3.1 解锁或 M4 编码。
- 本记录不修改 D01～D05、不修改 ADR-P3-011 实质决策；历史治理文件均保留未覆盖。