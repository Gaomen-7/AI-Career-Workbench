# P3.0 任务登记（Task Registry）v1.5

- 文档版本：1.5（登记 PO 正式授权 D05 启动、P3.0 Design Freeze 条件授权、P3.1 Coding 独立授权但门禁锁定；同步 D03 PASS；保留 `P3_0_TASK_REGISTRY_v1.4.md` 与 `P3_0_TASK_REGISTRY.md` v1.3 原文件作为历史，不覆盖）
- 日期：2026-12-18
- 阶段：P3.0 Architecture & Design（仅设计文档；本轮仅执行 D05，不实施编码）
- 仓库基线：`7e0a9bc7c82695f4c42f250d9170b1864f54d96c`（main）；数据库基线：P2 Migration `0006`（16 张业务表，`workbench_test`）
- 登记依据（本版新增）：PO 正式授权裁决（2026-12-18，本会话转达）与《P3.0-D05 — API Contract & Implementation Design》正式启动任务书；架构师最终指令（D05 现在正式启动；Design Freeze 授权推进、等待 D05 完成和最终验收；P3.1 PO 已明确授权但必须等 Freeze 正式通过）
- 关联文档：`docs/p3/P3_M1_CAREER_PROFILE_DESIGN_R2.3.md`（D01-R2.3 PASS）、`docs/p3/P3_M2_JD_SKILL_MAPPING_DESIGN_R1.4.md`（D02-R1.4 PASS）、`docs/p3/P3_M3_GAP_ANALYSIS_DESIGN.md`（D03 v1.0 PASS）、`docs/p3/P3_FRONTEND_ZH_CN_I18N_R2.3.md`（D04-R2.3 PASS）、`docs/p3/P3_IMPLEMENTATION_PLAN.md`（D05 v1.0 交付稿）、`docs/p3/P3_0_D05_REVIEW_SUBMISSION.md`（D05 回执）、`docs/p3/P3_ADR_INDEX.md`（v1.3，未改）

## 1. 当前裁决与阶段状态（以 PO 正式授权/架构师复审裁决为准）

| 项目 | 当前状态 | 说明 |
|---|---|---|
| ADR 归档 | ADR-P3-001～006 `Accepted`；**ADR-P3-007～011 仍 `Proposed`（待 PO 正式接受核验）**；ADR-P3-012 是否新增未决定 | 本轮未修改任何 ADR/索引；P3.0 Design Freeze 前仍须完成 ADR 归档及接受状态核验。Proposed 不自动转为 Accepted。 |
| D01 — M1 Career Profile | **PASS**（D01-R2.3 最新通过版本；R1～R2.2 历史保留） | 已冻结设计，不重开；本轮未修改。 |
| D02 — JD Skill Mapping（含 D02-A） | **PASS**（D02-R1.4 最新通过版本；R1～R1.3 历史保留；R21 CLOSED） | 已冻结设计，不重开；D02-A 随 D02 冻结；本轮未修改。 |
| D03 — Gap Analysis | **PASS**（D03 v1.0 正式通过；已冻结，不重开） | 本轮按 PO 裁决登记 D03 PASS；D05 只承接/细化实施契约，不修改 D03 设计；已记录 D03 §8.2/§9.4 顺序表述差异（D05 采用 §8.2，建议勘误，不改 D03 原文）。 |
| D04 — Frontend zh-CN i18n | **PASS**（D04-R2.3 最新通过版本；R1～R2.2 历史保留） | 已冻结设计，不重开；D05 只登记 P3 错误码/枚举映射，不改 D04 文件。 |
| D05 — API Contract & Implementation Design | **AUTHORIZED / IN PROGRESS** — D05 v1.0 已交付（`P3_IMPLEMENTATION_PLAN.md` + `P3_0_D05_REVIEW_SUBMISSION.md`），**等待架构师 D05 正式复审**；本轮交付后停止 | 执行角色 Coding Agent；D05 仅实施设计，不创建 ORM/Migration/API/前端代码；不得自行宣布 D05 PASS。 |
| D05-G01～G07 | **OPEN**（本版 D05 交付已给出逐项章节/设计证据/验收测试，待架构师逐项复核后才能 CLOSED） | 不因 D05 交付自动关闭；由架构师复审裁决。 |
| P3.0 Design Freeze | **CONDITIONAL** — PO 已授权进入冻结阶段/推进，但门禁未完成，**当前不宣布 Freeze** | 必须满足：D01～D04 全部 PASS（已满足）；D05 正式 PASS（待）；D05-G01～G07 全部 CLOSED（待）；ADR 归档及接受状态完成核验（待）；架构师完成最终一致性审查（待）；PO 与架构师正式确认冻结（待）。 |
| P3.1 Coding | **PO AUTHORIZED / LOCKED** — PO 已记录独立正式授权；该授权在 P3.0 Design Freeze 正式通过后生效，无需重复申请；**Freeze 前保持 LOCKED** | Freeze 前不创建业务代码/ORM/Migration 0007/不连接开发或生产业务库写/不提前启动 P3.1 工作。 |

## 2. 本轮 PO 授权登记（记录授权，不写成验收结果）

### 2.1 PO 正式授权原文要点（2026-12-18）

1. **D05 — Implementation Design**：正式授权启动（AUTHORIZED — START NOW）；任务名 P3.0-D05 — API Contract & Implementation Design；执行角色 Coding Agent；正式交付物为 `docs/p3/P3_IMPLEMENTATION_PLAN.md`、`docs/p3/P3_0_D05_REVIEW_SUBMISSION.md`、`docs/p3/P3_0_TASK_REGISTRY_v1.5.md`（均按任务书/本登记落实）。
2. **P3.0 Design Freeze**：PO 接受/授权进入 Design Freeze 阶段意向；正式宣布 Freeze 必须完成冻结验收（见 §5 门禁）；当前不得将 Freeze 视为已通过。
3. **P3.1 Coding**：PO 记录独立授权意向/本次授权；授权在 P3.0 Design Freeze 正式通过后生效，不需重复申请；Freeze 前 P3.1 仍保持 LOCKED；不得提前创建业务代码/ORM/Migration/数据库写/启动 P3.1 工作。
4. **任务边界**：本轮只执行 D05。D05 交付后 Coding Agent 停止，等待架构师正式复审；不启动 D05 以外的设计/编码任务，不自行宣布 D05 PASS 或 Design Freeze。

### 2.2 五步路线（登记，不跨门禁）

| 步骤 | 内容 | 当前状态 |
|---|---|---|
| 1 | D01 / D02 / D03 / D04 全部 PASS | 已完成（全部 PASS；历史版本保留） |
| 2 | D05 — Implementation Design：正式授权启动，关闭 G01～G07，交付设计文档 | **已授权启动 / IN PROGRESS**；v1.0 已交付，G01～G07 仍 OPEN 待复核 |
| 3 | D05 架构师复审：全部七项缺口逐项验收 | **待完成**（架构师尚未复审） |
| 4 | P3.0 Design Freeze：已授权，等待门禁 | **CONDITIONAL / 未宣布 Freeze** |
| 5 | P3.1 Coding：PO 已授权，等待 Freeze 生效 | **PO AUTHORIZED / LOCKED UNTIL FREEZE** |

## 3. 任务清单（依赖与范围）

| 任务 ID | 名称 | 状态 | 依赖 | 交付物/说明 |
|---|---|---|---|---|
| D01 | M1 Career Profile 数据模型设计 | **PASS**（D01-R2.3；历史保留） | 无（P1/P2 基线） | `docs/p3/P3_M1_CAREER_PROFILE_DESIGN_R2.3.md`（已通过） |
| D02 | JD Skill Mapping 设计（含 D02-A） | **PASS**（D02-R1.4；R21 CLOSED；不重开） | D01-R2.3 PASS；P1 JD Intelligence；ADR-P3-001 | `docs/p3/P3_M2_JD_SKILL_MAPPING_DESIGN_R1.4.md`；D02-A 随 D02 冻结 |
| D03 | Gap Analysis 设计 | **PASS**（D03 v1.0；不重开） | D01-R2.3 PASS、D02-R1.4 PASS、ADR-P3-003 | `docs/p3/P3_M3_GAP_ANALYSIS_DESIGN.md`（v1.0 已通过）；`P3_0_D03_REVIEW_SUBMISSION.md` |
| D04 | Frontend 简体中文与国际化设计 | **PASS**（D04-R2.3；历史保留） | ADR-P3-004、D01 术语 | `docs/p3/P3_FRONTEND_ZH_CN_I18N_R2.3.md`（已通过） |
| D05 | API 契约与实施设计（含迁移/错误码/幂等/个人数据治理） | **AUTHORIZED / IN PROGRESS** — v1.0 已交付，等待架构师复审；D05-G01～G07 OPEN | D01～D04 设计冻结（已全部 PASS）；须 PO 授权（已获）；D03 已 PASS | `docs/p3/P3_IMPLEMENTATION_PLAN.md`（D05 v1.0）；`docs/p3/P3_0_D05_REVIEW_SUBMISSION.md`；本登记 v1.5 |
| P3.0 Design Freeze | 设计冻结 | **CONDITIONAL** — 已授权推进，等待 §5 全部门禁；当前不宣布 | D05 PASS、G01～G07 CLOSED、ADR 核验、最终一致性审查、PO+架构师确认 | 由架构师/PO 按门禁决定；本登记不宣布 Freeze |
| P3.1 Coding | 编码实施 | **PO AUTHORIZED / LOCKED UNTIL FREEZE** | P3.0 Design Freeze 正式通过；PO 授权已在本次记录 | 授权待 Freeze 生效；当前禁止启动编码/ORM/Migration/DB 写 |

## 4. D05 缺口登记（D05-G01～D05-G07，全部 OPEN — 待架构师逐项复核）

> 以下 7 项按 P3.0-REVIEW-R1 §5 与 D05 正式任务书要求登记；编号固定，全部 `OPEN — 待 D05 架构师复核`。D02/D03 PASS 与 D05 交付不自动关闭任何缺口；D05 文档已给出逐项章节/设计证据/验收测试（见 `P3_IMPLEMENTATION_PLAN.md` §15.1），经架构师逐项复核后才能 CLOSED。

| 缺口 ID | 主题 | 当前状态 | D05 交付落点（待复核；不视为 CLOSED） |
|---|---|---|---|
| **D05-G01** | owner 配置、M1/M2/M3 全端点隔离矩阵、服务端隔离落地 | **OPEN — 待复核** | `P3_IMPLEMENTATION_PLAN.md` §2.3 D05-A01/A10、§4（§4.1–§4.3）、§4.4 测试、§7 错误、§11 差异登记 |
| **D05-G02** | M1、M2、M3 指纹契约与重算规则（含字段边界/输入清单/规范化/rule_version 来源/不复用 M1 指纹） | **OPEN — 待复核** | `P3_IMPLEMENTATION_PLAN.md` §5（§5.1–§5.5）、§5.6 测试、§11 |
| **D05-G03** | 归档门控、事务、锁顺序、幂等 operation 登记、并发/重放语义 | **OPEN — 待复核** | `P3_IMPLEMENTATION_PLAN.md` §3.2、§6（§6.1–§6.7）、§6.8 测试、§11 E-01/E-02 |
| **D05-G04** | 全局 API 校验矩阵、错误码及 D04 中文映射（含端点校验表、错误码总表、与 D04 映射） | **OPEN — 待复核** | `P3_IMPLEMENTATION_PLAN.md` §7（§7.1–§7.6）、§7.7 测试、§11 E-02/E-03/E-05 |
| **D05-G05** | 评价来源权限与内部规则通道边界（公开 Schema 禁 origin/rule_version、`rule_based` 仅 `RuleAssessmentService` 无公开端点、无 `system_verified`、不自动升级、`m1-assessments-1.0` 规则内容/版本） | **OPEN — 待复核** | `P3_IMPLEMENTATION_PLAN.md` §3.3.2/§3.3.3、§8（§8.1–§8.5）、§8.6 测试；D05-A02 待确认 |
| **D05-G06** | 日期精度、1000–9999 年份边界 API 校验/序列化/展示、`date_order_status`/`reason`、D04 中文文案来源 | **OPEN — 待复核** | `P3_IMPLEMENTATION_PLAN.md` §2.3 D05-A03、§3.3.2、§9（§9.1–§9.5）、§9.6 测试、D04 §8 对接 |
| **D05-G07** | Migration `0007+` 规划、精确表集合（30 表）、个人数据导出/历史保留/受控清除（含 M3 三表） | **OPEN — 待复核** | `P3_IMPLEMENTATION_PLAN.md` §10（§10.1–§10.8）、§10.9 测试、§11 C1～C4 |

- D05 交付不关闭任何缺口；D05 回执只是提交证据，不是架构师验收结论。
- D05 特别强制要求（承接 D01～D04、30 表精确断言、仅 `workbench_test`、不复用/改写 `t1_6b_upgrade_head=True`、不擅改 `m3-rules-1.0` 阈值、M3 三表纳入 G07、补齐 C1～C4、核实 M1 同来源评价唯一性/选择规则）已在 `P3_IMPLEMENTATION_PLAN.md` §15.2 逐项核对；其中 C1～C4 的来源解释与 D05-A02/A07/A09 等 D05 提案待架构师复审确认（§14）。

## 5. P3.0 Design Freeze 门禁（全部满足前不得宣布 Freeze）

| 门禁 | 当前状态 | 证据/说明 |
|---|---|---|
| D01～D04 全部 PASS | **已满足** | 本表 §1；历史版本保留，未重开 |
| D05 正式 PASS | **未满足**（待架构师复审） | D05 v1.0 已交付；不得自行宣布 PASS |
| D05-G01～G07 全部 CLOSED | **未满足** | 当前全部 OPEN；待架构师逐项复核 |
| ADR 归档及接受状态完成核验 | **未满足** | ADR-P3-007～011 仍 Proposed，待 PO 正式接受核验；ADR-P3-012 是否新增未决定；本轮未改 ADR/索引 |
| 架构师完成最终一致性审查 | **未满足** | 待完成 |
| PO 与架构师正式确认冻结 | **未满足** | 待完成 |

- PO 对 Design Freeze 的授权推进不等于 Freeze 已通过；以上任一未满足，P3.0 Design Freeze 保持 **CONDITIONAL / 未宣布**，P3.1 保持 **LOCKED**。

## 6. 状态流转规则

- 本轮唯一正式执行任务为 **D05**；D05 交付后停止，等待架构师 D05 复审裁决；不得自行推进 P3.1、不得重开 D01～D04、不得自行宣布 D05 PASS / Design Freeze。
- **D05 复审 PASS 且 D05-G01～G07 全部 CLOSED、Freeze 全部门禁满足后**：PO/架构师正式确认 P3.0 Design Freeze；P3.1 的 PO 授权随即生效，无需重复申请；在此之前 P3.1 保持 LOCKED。
- 若 D05 复审 FAIL/提出整改项：新增 D05 修订版本（不覆盖本 v1.0 与历史回执），按 review 反馈整改后重新提交；不得在未复审通过前启动 P3.1。
- D01/D02/D03/D04 已 PASS 不重开；D05 只承接实施契约，不修改上游设计/冻结契约/ADR；如需要修改上游，须按治理流程另行申请并经架构师/PO 批准。
- P3.1 Coding（Freeze 后）：必须先完成 P3.0 Design Freeze 正式确认，再按 D05 实施计划 WP0→WP5 推进；仍禁止提交密钥/个人简历/真实面试记录，测试只用合成数据，数据库测试只连 `workbench_test`。

## 7. D05 v1.0 交付登记（仅登记交付事实，不是验收结论）

- 交付日期：2026-12-18；执行轮次：P3.0 D05 正式执行轮（本轮只执行 D05）。
- 新增交付文件：`docs/p3/P3_IMPLEMENTATION_PLAN.md`（D05 v1.0 实施设计）、`docs/p3/P3_0_D05_REVIEW_SUBMISSION.md`（D05 复审回执）、`docs/p3/P3_0_TASK_REGISTRY_v1.5.md`（本文件）。
- 保留未改：`docs/p3/P3_0_TASK_REGISTRY_v1.4.md` 及 v1.3 原文件、D01～D04 全部通过/历史文件、D03 交付稿/回执、P1/P2 文档、ADR 文件、`P3_ADR_INDEX.md`、源码/依赖/锁文件、历史回执。
- 本轮未执行：ORM/迁移/API/前端代码创建；Migration 0007；数据库迁移/连接/写操作；编译/Lint/类型检查/单元/集成/并发/契约/迁移测试；Git Add/Commit/Push 或其他 Git 写操作；P3.1 启动。测试设计全部为待实施规格（未执行、未声称通过）。
- 交付后状态：等待架构师 D05 正式复审；Coding Agent 停止，不启动其他阶段。

## 8. 变更记录

| 日期 | 版本 | 变更 |
|---|---|---|
| 2026-12-18 | 1.0 | 新建 P3.0 任务登记（D01/D04 R2 待复审；D02/D03/D05 Blocked 等） |
| 2026-12-18 | 1.1 | R2.1 同步：D01/D04 R2 FAIL → R2.1 待复审；ADR 007～011 原则接受、状态 Proposed 待 PO 核验；D02 Blocked 等待 D01-R2.1；D05-G01 收紧 O-01 CLOSED 范围；D05-G03 对齐 R2.1 校验/幂等顺序；D05-G04 移除 `profile_conflict`；D05-G07 扩展个人数据导出/历史保留/受控清除；Freeze NOT READY；P3.1 LOCKED |
| 2026-12-18 | 1.2 | R2.2 同步：D01/D04 均 FAIL → R2.2 待复审；ADR-P3-007～011 仍 Proposed；D02/D02-A 保持 Blocked 并新增 D01-R2.2 §5.6 作用域原则；D03 须分别消费工程事实有效性与归属资格并处理全部日期顺序状态；D05-G02/G03/G06 对齐 R2.2；Freeze NOT READY；P3.1 LOCKED |
| 2026-12-18 | 1.3 | R2.3 同步：D01/D04 均 FAIL → D01-R2.3/D04-R2.3 待复审；ADR-P3-007～011 仍 Proposed；D02-A 补充恢复权限与待审核隔离验收项；D05-G01/G06 同步日期 1000–9999、`date_year_out_of_range`、`end_unknown` 展示契约；Freeze NOT READY；P3.1 LOCKED（原文件保留，不覆盖） |
| 2026-12-18 | 1.4 | D02-R1.4 PASS（D02-A PASS、R21 CLOSED、D02 冻结）；D01/D04 PASS；D03 AUTHORIZED/IN PROGRESS 并交付 v1.0 待复审；D05 QUEUED/WAITING FOR D03；D05-G01～G07 OPEN；Freeze NOT READY；P3.1 LOCKED；保留 v1.3 原文件 |
| 2026-12-18 | 1.5 | **PO 正式授权登记**：D05 正式授权启动（AUTHORIZED / IN PROGRESS，v1.0 已交付，等待架构师复审）；D03 登记 **PASS**（D01～D04 全部 PASS）；P3.0 Design Freeze **CONDITIONAL**（授权推进，门禁未完成，不宣布 Freeze）；P3.1 Coding **PO AUTHORIZED / LOCKED**（PO 独立授权记录，Freeze 后生效，无需重复申请）；D05-G01～G07 仍 **OPEN** 待架构师逐项复核；ADR-P3-007～011 仍 Proposed、ADR 核验待办；记录 D05-Q01～Q07/E-01～E-07 待复审确认；本轮只执行 D05、交付后停止；保留 v1.4 原文件 |

