# P3.0 — ADR Acceptance Register v1.1

- 文档版本：v1.1（直接前版：`docs/p3/P3_0_ADR_ACCEPTANCE_REGISTER_v1.0.md`，保留未改）
- 日期：2026-12-19
- 治理任务：`P3.0-GOV-FINAL-01 v1.1` / S0-R → S1～S5 → S6 GOV-04（执行角色：Governance Agent）
- 状态：**ADR-P3-001～010、012 = Accepted（11）；ADR-P3-011 = Proposed / DEFERRED / NON-BLOCKING / P3.0 Accepted Scope Excluded（1）**；共 12 份 ADR。本登记不构成 Freeze 批准、不构成编码授权。
- 仓库基线：`7e0a9bc7c82695f4c42f250d9170b1864f54d96c`（main）；数据库基线：P2 Migration `0006`；本轮未连接数据库
- 外部同名版本：`P3_0_ADR_ACCEPTANCE_REGISTER_v1.1～v1.4`（外部 v1.4 `8A721F5E…4DF1`）为外部并行历史版本，独立归档于 `docs/p3/governance_evidence/external_package_v1.14/extracted/docs/p3/`，**未作为 canonical**；canonical 直接前版为仓库 v1.0（`09F58064…FF26`）。

## 1. 依据与范围

- 依据：`P3.0-GOV-FINAL-01 v1.1` §2 / §4 / §5 / §14；S1～S5 归档文件；PO 正式治理决定 `P3_0_PO_GOVERNANCE_DECISION_RECORD.md`；PO Decision Record v1.0/v1.1 原件（外部隔离归档）；`P3_0_GOV_FINAL_PREFLIGHT_RECHECK_REPORT.md`（S0-R PASS）。
- 判定口径：ADR 状态以实际文件、正式裁决与已归档证据一致为准；不为了满足数量强行关闭证据不足的 ADR。
- 本轮未修改 ADR 实质决策；ADR-P3-007～012 仅治理状态/依据/历史元数据更新，差异证据见 `docs/p3/governance_evidence/adr_diffs/DIFF_EVIDENCE.md`。

## 2. 全量 ADR 决策与状态矩阵（ADR-P3-001～012）

| ADR | 正式状态 | 决策依据 / 审批版本 | 审批证据（canonical 路径） | 原件/候选 SHA-256 | 集成后 SHA-256 | 适用范围 / 延期说明 |
|---|---|---|---|---|---|---|
| ADR-P3-001 | **Accepted** | System Architect《P3.0 架构决策与任务拆解》Part I；PO 2026-12-17 接受方向；R1 归档 | `docs/p3/P3_ADR_INDEX_v1.4.md` §1；历史原件 `docs/adr/ADR-P3-001-*.md` | `3D0FB4F9…A827`（同集成后，未改） | `3D0FB4F9…A827` | P3.0 设计；M1/M2/M3 复用 P1 JD 领域 |
| ADR-P3-002 | **Accepted** | 同上 | 同上 | `AD5AA2D0…3F9A`（未改） | 同左 | P3.0 设计；职业能力与工程证据分离 |
| ADR-P3-003 | **Accepted** | 同上 | 同上 | `D7368618…BBDB`（未改） | 同左 | P3.0 设计；M3 版本化可复现差距分析 |
| ADR-P3-004 | **Accepted** | 同上 | 同上 | `EB94B557…8D5D`（未改） | 同左 | D04 / 前端简体中文默认 |
| ADR-P3-005 | **Accepted** | 同上 | 同上 | `DADCCD35…7FE5`（未改） | 同左 | 单用户范围；认证延后 |
| ADR-P3-006 | **Accepted** | 同上 | 同上 | `620CADF0…E734`（未改） | 同左 | P3.0 设计；保留 P2 证据信任模型 |
| ADR-P3-007 | **Accepted** | 架构师 R2 原则接受（2026-12-18）+ PO 2026-12-18 ACCEPT（精确 ADR-P3-007） | PO Record v1.0（外部隔离归档 `extracted/docs/p3/P3_0_ADR_PO_DECISION_RECORD_v1.0.md`）；S1/S5 治理状态归档 | 原件 `B162AF6F…CFBE` | `376F6DF3…3E54` | P3.0 设计；设计/执行职责分离；不建设 Coding Runtime |
| ADR-P3-008 | **Accepted** | 架构师 R2 原则接受 + PO 2026-12-18 ACCEPT | 同 PO Record v1.0 | 原件 `A089605C…9776` | `FB879CCA…E1F7` | P3.0；文件包优先外部 Agent 交接 |
| ADR-P3-009 | **Accepted** | 架构师 R2 原则接受 + PO 2026-12-18 ACCEPT | 同 PO Record v1.0 | 原件 `9824DE51…DA8B` | `4CD844D6…26EE` | P3.0 设计；Blueprint 与 P2 Project 分离（Blueprint 未来 M4） |
| ADR-P3-010 | **Accepted** | 架构师 R2 原则接受 + PO 2026-12-18 ACCEPT | 同 PO Record v1.0；不授权真实 LLM/不放宽 M2/M3 与 P2 fixture | 原件 `946D2450…1073` | `8970C888…2624` | P3.0 设计；Provider 可替换/可关闭；与 ADR-P3-012 兼容 |
| ADR-P3-011 | **Proposed / DEFERRED / NON-BLOCKING / P3.0 Accepted Scope Excluded** | 架构师 R2 原则接受 + PO 2026-12-18 DEFER（PO Record v1.0）+ Architecture Owner S5 正式分类 NON-BLOCKING/FUTURE M4（2026-12-19）+ PO-02 CLOSED（2026-12-19） | `P3_0_ADR_P3_011_ARCHITECTURE_SCOPE_CLASSIFICATION.md`；`P3_0_PO_GOVERNANCE_DECISION_RECORD.md`；PO Record v1.0 | 原件 `D060337C…D557` | `5F2297D6…9EF4` | 不改为 Accepted；不阻塞 P3.0 Freeze；延期未来 M4 治理；不授权 M4；见 M4 延期清单 |
| ADR-P3-012 | **Accepted** | 精确候选 v1.1；PO 2026-12-18 ACCEPT 精确 v1.1（PO Record v1.1）+ Architecture Owner 2026-12-19 正式 APPROVED（S3） | `P3_0_ADR_P3_012_ARCHITECTURE_APPROVAL.md`；PO Record v1.1（外部隔离归档）；候选原件独立保存 | 候选 v1.1 `84718065…8D3` | `B5610E07…5A67` | M2/M3 核心处理路径确定性边界；与 ADR-P3-010 兼容；D03 U-05 CLOSED |

以上完整哈希见 `docs/p3/P3_ADR_INDEX_v1.4.md` §1.1 与 GOV-04 集成报告；本表缩写仅为展示。

## 3. D01～D05 设计状态（本轮核验，原件哈希不变）

| 设计 | 状态 | 证据 / 哈希 |
|---|---|---|
| D01-R2.3 | **PASS**；F15/F16 CLOSED | `P3_0_D01_R2.3_ARCHITECTURE_REVIEW.md`；原件 129284 bytes / `1BFB1B20…1E8E`（未改） |
| D02-R1.4 | **PASS** | 原件 173153 bytes / `1EBAC388…D45F`（未改） |
| D03 v1.0 | **PASS**；U-05 CLOSED | 原件 135822 bytes / `9BC47688…6CF7`（未改）；U-05 由 ADR-P3-012 关闭登记 |
| D04-R2.3 | **PASS**；F15/F16 CLOSED | `P3_0_D04_R2.3_ARCHITECTURE_REVIEW.md`；原件 102043 bytes / `541BE905…3E7C`（未改） |
| D05 R1.4 | **PASS**；G01～G07 7/7 CLOSED；R14-01～R14-04 ACCEPTED | 原件 269454 bytes / `218FCA5F…593E`（未改）；S4 FINAL `7D756F1D…627F`（未改）；137 项测试 NOT RUN |

## 4. S1～S5 正式架构裁决归档

| 工作包 | 归档文件 | 状态 | 文件 SHA-256 |
|---|---|---|---|
| S1 | `docs/p3/P3_0_D01_R2.3_ARCHITECTURE_REVIEW.md` | DONE（归档） | `76F1AC85…52B6` |
| S2 | `docs/p3/P3_0_D04_R2.3_ARCHITECTURE_REVIEW.md` | DONE（归档） | `B73CD9EA…971B` |
| S3 | `docs/p3/P3_0_ADR_P3_012_ARCHITECTURE_APPROVAL.md` | DONE（归档） | `D8865301…51FB` |
| S4 | `docs/p3/P3_0_D05_R1.4_ARCHITECTURE_REVIEW_FINAL.md` | 已存在，仅核验，未改 | `7D756F1D…627F` |
| S5 | `docs/p3/P3_0_ADR_P3_011_ARCHITECTURE_SCOPE_CLASSIFICATION.md` | DONE（归档） | `186B3B91…6C97` |

## 5. PO 决定与数据治理政策

- PO-01 **CLOSED**：canonical 主版本线 = 仓库 Registry v1.10 → v1.11 → v1.12 → v1.13；外部同名版本独立归档、禁止覆盖（见 `P3_0_PO_GOVERNANCE_DECISION_RECORD.md` §1、`ARCHIVE_MAP.md`）。
- PO-02 **CLOSED**：ADR-P3-011 排除出 P3.0 Freeze 必须 Accepted 范围、延期 M4、保持 Proposed / DEFERRED、不授权 M4 编码（同上 §2）。
- PO Decision Record v1.0（`B227956C…CA95`）与 v1.1（`5A6A3274…46C6`）原件已隔离归档并引用；ADRs 007～010 接受、011 DEFER、012 精确 v1.1 ACCEPT。
- PO 数据治理七项政策 ACCEPT 保持有效（原始记录：`docs/p3/P3_0_D05_R1.3_REVIEW_SUBMISSION.md` §5、`docs/p3/P3_0_TASK_REGISTRY_v1.8.md`、D05 R1.4 计划 §10.7 第 5 条/§14.1.2）；逐项见 `P3_0_PO_GOVERNANCE_DECISION_RECORD.md` §4。

## 6. 外部 Acceptance Register 版本隔离映射

| 外部包文件（`extracted/docs/p3/`） | SHA-256 | 处置 |
|---|---|---|
| `P3_0_ADR_ACCEPTANCE_REGISTER_v1.1.md` | `F99A5B6C…A96A` | 独立历史证据；不作为 canonical |
| `P3_0_ADR_ACCEPTANCE_REGISTER_v1.2.md` | `BC6B9964…DD56` | 同上 |
| `P3_0_ADR_ACCEPTANCE_REGISTER_v1.3.md` | `F5F125C8…8529` | 同上 |
| `P3_0_ADR_ACCEPTANCE_REGISTER_v1.4.md` | `8A721F5E…4DF1` | 同上（外部 v1.4 记录当时 D01/D04 pending 与 AO 待审，已被本轮正式归档补全） |

## 7. 未执行与限制

- 未修改任何 ADR 实质决策、D01～D05 设计正文、P1/P2 文档与冻结契约、源码、依赖、锁文件或 Migration。
- 未连接数据库、未运行迁移或任何测试；D05 137 项测试设计全部 NOT RUN。
- 未执行 Git 写操作；未宣布 Freeze、未批准 GOV-05、未签署 GOV-06、未执行 GOV-07；P3.1 保持 PO AUTHORIZED / LOCKED。
- 历史文件均保留：Acceptance Register v1.0、ADR Index v1.3、Registry v1.10～v1.13、ADR-P3-001～011 修改前原件、ADR-P3-012 候选 v1.1。