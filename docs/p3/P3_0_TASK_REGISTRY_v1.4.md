# P3.0 任务登记（Task Registry）v1.4

- 文档版本：1.4（同步 D02-R1.4 PASS / D03 正式授权 / D05 条件解阻排队；保留 `P3_0_TASK_REGISTRY.md` v1.3 原文件作为历史，不覆盖）
- 日期：2026-12-18
- 阶段：P3.0 Architecture & Design（仅设计文档；P3.1 编码未授权，P3.1 LOCKED）
- 仓库基线：`7e0a9bc7c82695f4c42f250d9170b1864f54d96c`（main）；数据库基线：P2 Migration `0006`（16 张业务表）
- 登记依据（本版新增）：架构师《P3.0 Architecture Review — D02-R1.4 正式复审裁决》（D02-R1.4 **PASS**、D02-A PASS、R21 CLOSED；D02 正式通过，R1～R1.4 全部历史保留）；架构师《P3.0 架构治理 — Task Registry v1.3 依赖核验与解阻裁决》（D03 正式启动，D05 条件解阻/排队等待 D03）
- 关联文档：`docs/p3/P3_M1_CAREER_PROFILE_DESIGN_R2.3.md`（D01-R2.3 PASS）、`docs/p3/P3_FRONTEND_ZH_CN_I18N_R2.3.md`（D04-R2.3 PASS）、`docs/p3/P3_M2_JD_SKILL_MAPPING_DESIGN_R1.4.md`（D02-R1.4 PASS，最新通过版本）、`docs/p3/P3_M3_GAP_ANALYSIS_DESIGN.md`（D03 交付稿）、`docs/p3/P3_0_D03_REVIEW_SUBMISSION.md`（D03 回执）、`docs/p3/P3_ADR_INDEX.md`（v1.3）；R1～R1.4 等历史版本保留为审查历史

## 1. 当前裁决与阶段状态

| 任务 | 当前状态（以最新架构师复审裁决为准） | 说明 |
|---|---|---|
| ADR 归档 | ADR-P3-001～006 `Accepted`；**ADR-P3-007～011 保持 `Proposed`（待 PO 正式接受核验）**；`P3_ADR_INDEX.md` v1.3 | 本轮未修改任何 ADR；D02 PASS 不自动接受 Proposed ADR；建议的 ADR-P3-012（M2/M3 确定性）尚未否决/新增 |
| D01（M1 Career Profile 数据模型设计） | **PASS**（D01-R2.3 为最新通过版本；R1/R2/R2.1/R2.2 为历史） | 已冻结设计不再重开；D01 九表/约束/状态机/术语为 D03/D05 输入基线 |
| D04（Frontend 简体中文与国际化设计） | **PASS**（D04-R2.3 为最新通过版本；R1/R2/R2.1/R2.2 为历史） | 已冻结设计不再重开；M3 枚举/错误码中文文案待 D05 登记 D04（本轮不改 D04） |
| D02（JD Skill Mapping 设计，含 D02-A） | **PASS**（D02-R1.4 正式通过；R21 **CLOSED**；R1～R1.3 保留历史；复审结束，不再修改 D02） | 架构师确认 D02-R21 六项全部 PASS；三项设计取舍（历史行 candidates_json=U、S 不必为 C 子集、正常混合历史仅来自非异常 R4 部分选择）接受；非阻断实施说明：`ambiguous/rejected` 不得作为有效 Skill Mapping 消费、不得计入有效技能匹配或能力命中，必须作为完整审核历史进入 M3 `rejected_candidates[]` |
| D02-A（Skill Catalog Governance，纳入 D02） | **PASS**（随 D02 PASS；不重开） | 受控种子 + 用户自建目录治理与初映射规则随 D02-R1.4 冻结 |
| D03（Gap Analysis 设计） | **AUTHORIZED / IN PROGRESS** — 本轮已交付 D03 v1.0 设计稿与回执，等待架构师 D03 复审 | 依赖 D01-R2.3 PASS、D02 PASS、ADR-P3-003 Accepted 均满足；交付 `docs/p3/P3_M3_GAP_ANALYSIS_DESIGN.md`、`docs/p3/P3_0_D03_REVIEW_SUBMISSION.md`；交付后停止，不得自行推进 D05 |
| D05（API 契约 / 持久化 / 迁移与错误码等实施设计） | **QUEUED / WAITING FOR D03**（条件解阻：D02 前置已解除；仍须等待 D03 设计完成并冻结） | 依赖 D01～D04 设计冻结并须另行授权；**D05-G01～G07 全部保持 OPEN**（§3）；本轮不启动 D05 |
| P3.0 Design Freeze | **NOT READY** | 待 D03 复审及后续 D05、架构师/PO 门禁决定 |
| P3.1（编码实施） | **LOCKED / 未授权** | 须 P3.0 Design Freeze 与 PO 单独授权；本轮禁止启动 |

> 本轮（P3.0 D03 正式执行轮）仅新增/修改设计文档（`docs/p3/`）：新增 `P3_M3_GAP_ANALYSIS_DESIGN.md`、`P3_0_D03_REVIEW_SUBMISSION.md`、本登记 v1.4；未修改 D01/D02/D04/P1/P2 冻结设计、冻结契约、ADR、历史版本文件、D04 文件、前端源码/依赖/锁文件；未创建 ORM/Migration 0007/HTTP API/前端代码；未执行 Git Add/Commit/Push 或数据库操作；未启动 D05/P3.1；未自行宣布 D03 PASS 或 P3.0 Design Freeze。

## 2. 任务清单（依赖与范围）

| 任务 ID | 名称 | 状态 | 依赖 | 交付物 |
|---|---|---|---|---|
| D01 | M1 Career Profile 数据模型设计 | **PASS**（D01-R2.3；R1/R2/R2.1/R2.2 历史） | 无（P1/P2 基线） | `docs/p3/P3_M1_CAREER_PROFILE_DESIGN_R2.3.md`（已通过） |
| D04 | Frontend 简体中文与国际化设计 | **PASS**（D04-R2.3；R1/R2/R2.1/R2.2 历史） | ADR-P3-004、D01 术语 | `docs/p3/P3_FRONTEND_ZH_CN_I18N_R2.3.md`（已通过） |
| D02 | JD Skill Mapping 设计（**含 D02-A**） | **PASS**（D02-R1.4 正式通过；R21 CLOSED；不重开） | D01-R2.3 PASS；P1 JD Intelligence（ADR-P3-001） | `docs/p3/P3_M2_JD_SKILL_MAPPING_DESIGN_R1.4.md`（最新通过版本）；R1～R1.3 保留 |
| D02-A | 技能目录种子、用户自建治理与确定性初映射规则子任务（纳入 D02） | **PASS**（随 D02 PASS；不单独启动） | 随 D02；D01-R2.3 §5.6、§6、§17 O-03 等 | 作为 D02-R1.4 的必需章节/附录，已冻结 |
| D03 | Gap Analysis 设计 | **AUTHORIZED / IN PROGRESS**（本轮交付，等待 D03 复审） | D01-R2.3 PASS、D02-R1.4 PASS；ADR-P3-003；须分别消费 D01-R2.3 §6.4 工程事实有效性与 §6.5 用户能力归属资格（`unknown_fact_validity` 不得抹掉归属资格）；处理 §10 全部日期顺序状态；须保留 D02 未映射/驳回历史/有效映射区别 | `docs/p3/P3_M3_GAP_ANALYSIS_DESIGN.md`（已交付 v1.0）；`docs/p3/P3_0_D03_REVIEW_SUBMISSION.md`（已交付） |
| D05 | API 契约与实施设计（含迁移/错误码/幂等） | **QUEUED / WAITING FOR D03**（D02 前置已解除；D05-G01～G07 OPEN） | D01～D04 设计冻结；须另获授权；D03 冻结后进入正式执行 | `docs/p3/P3_IMPLEMENTATION_PLAN.md` 或架构师指定文件；关闭 D05-G01～G07 |

### 2.1 D02-A 历史登记（v1.3 原登记保留于原文件）

- D02-A 已随 D02-R1.4 PASS 冻结；不再单独拆任务、不单独启动。其范围/作用域原则/验收项以 `P3_0_TASK_REGISTRY.md` v1.3 §2.1 与 `P3_M2_JD_SKILL_MAPPING_DESIGN_R1.4.md` 原文为准。

## 3. D05 缺口登记（D05-G01～D05-G07，全部 OPEN）

> 以下 7 项按 P3.0-REVIEW-R1 §5 要求登记为 D05 必须关闭的缺口；编号固定，全部 `OPEN — 待 D05`。D02 PASS / D03 交付不自动关闭任何缺口；D05 文档中须逐项有章节/证据/验收测试，经架构师核验后 CLOSED。

| 缺口 ID | 主题 | 当前状态 | 与 D03 的衔接（不改变缺口内容） |
|---|---|---|---|
| D05-G01 | 数据归属方案与服务端隔离落地（owner 配置项名/默认值、全部 M1/M2/M3 端点与 Repository 的 owner 过滤/写入赋权与隔离策略矩阵、配置变更不影响 P1/P2；业务 DATE 年份 1000–9999 按 D05-G06 统一执行） | OPEN | D03 §9.5：M3 不新增 owner 列，owner 由画像修订派生；公开 Schema 禁客户端归属字段；D05 冻结配置与端点矩阵 |
| D05-G02 | M1 修订指纹与 M3 分析输入指纹的契约衔接（字段边界、输入清单/规范化、`rule_version` 来源；分别保留两轴与 `support_limit_reason='unknown_fact_validity'`；禁止复用 M1 指纹） | OPEN | D03 §5 已给出 M3 `input_fingerprint` 完整输入清单/算法、两轴字段与 `unknown_fact_validity`+归属并存口径；D05 在 API/Service 契约落地并补测试设计 |
| D05-G03 | 归档门控、并发控制与幂等 operation 登记（含 M1 唯一执行顺序、幂等重放优先、行锁顺序、operation 命名、同 key 并发语义） | OPEN | D03 §8 给出 M3 operation 建议名、唯一锁顺序（advisory → career_profiles → career_profile_revisions → jd_analyses → jd_skill_mapping_sets → gap_analyses）、幂等与并发矩阵；D05 合并冻结 |
| D05-G04 | 跨修订/父版本引用校验与错误码契约（错误码总表、端点校验表、CR-01～CR-14、无 `profile_conflict`、`http_<三位>` 模式等） | OPEN | D03 §9.4 给出 M3 建议错误码（`mapping_not_ready`/`mapping_catalog_stale` 等）与验证顺序；D05 冻结总表并登记 D04 |
| D05-G05 | 评价来源权限与内部规则通道边界（公开 Schema 禁 `assessment_origin`/`rule_version`、`rule_based` 仅内部 `RuleAssessmentService`、无 `system_verified` 评价、不自动升级） | OPEN | D03 §6.3.2 只读消费 M1 评价优先级；不创建评价/不新增来源；M1 `rule_based` 规则内容仍由 D05 落地 |
| D05-G06 | 日期精度/年份边界 API 校验、序列化、展示契约与错误码中文目录来源（含 `date_order_status`/`reason`、`end_unknown` 展示口径、M3 对四状态处理） | OPEN | D03 §6.5 冻结 M3 对 `definite_valid`/`indeterminate`/`open_ended`/`not_comparable` 四状态的消费与禁止推断；D05 冻结 API 序列化/校验 |
| **D05-G07（R2.1 扩展）** | **迁移计划、受控入口与个人数据治理（导出、历史保留、受控清除）**：迁移 `0007+` 顺序/回滚/`compare_metadata` 零漂移/精确表集合断言（P1/P2 16 + M1 9 + M2 2 + M3 3 = **30 张业务表**）；测试仅用 `workbench_test`；禁止复用/改写 `t1_6b_upgrade_head=True` 专用入口；个人数据导出/历史保留/受控清除正式设计结论（导出范围含 M3 三表；M3 引用纳入历史保留与清除影响分析；P3.0 不提供导出/物理删除接口；如未来实现须独立 ADR/审批） | OPEN | D03 §3/§7/§9.5：M3 三表不可变/无 DELETE/RESTRICT 外键/快照历史保留/个人数据派生记录纳入 D05-G07 影响分析；D03 不关闭 D05-G07 |

## 4. 状态流转规则

- 本轮唯一正式执行任务为 **D03**；D03 交付后停止，等待架构师 D03 复审裁决；不得自行推进 D05、D02 重开、P3.1 或 P3.0 Design Freeze。
- **D03 PASS/冻结后**：D05 方可进入正式执行（QUEUED → 授权启动）；D05 启动前仍须检查依赖（D01～D04 设计冻结）、ADR 归档与授权；D05 须在文档/回执中逐项给出 D05-G01～G07 落点与关闭证据，由架构师核验后 CLOSED。
- 已 PASS 的 D01/D04/D02/D02-A 不重开；D02 不再修改；ADR-P3-007～011 保持 Proposed，除非 PO 正式接受并核验；ADR-P3-012 若新增须独立审查。
- P3.0 Design Freeze 由架构师/PO 按门禁决定；本登记不宣布 Freeze，不授权 P3.1。

## 5. 变更记录

| 日期 | 版本 | 变更 |
|---|---|---|
| 2026-12-18 | 1.0 | 新建 P3.0 任务登记：D01/D04 R2 待复审；D02-A 纳入 D02；登记 D05-G01～G07；D02 Blocked 等待 D01-R2 复审；D03、D05 保持 Blocked；P3.1 LOCKED |
| 2026-12-18 | 1.1 | R2.1 同步：D01/D04 状态为 R2 FAIL → R2.1 待复审；ADR 007～011 原则接受、状态 Proposed 待 PO 核验；D02 Blocked 等待 D01-R2.1，D02-A 范围更正为受控种子 + 用户自建目录治理；D05-G01 收紧 O-01 CLOSED 范围；D05-G03 对齐 R2.1 校验/幂等顺序；D05-G04 移除 `profile_conflict`；D05-G07 扩展为正式承接个人数据导出/历史保留/受控清除设计结论；P3.0 Design Freeze NOT READY；P3.1 LOCKED |
| 2026-12-18 | 1.2 | R2.2 同步：D01/D04 均 FAIL → 已提交 R2.2 待复审；ADR-P3-007～011 仍 Proposed；D02/D02-A 保持 Blocked 并新增 D01-R2.2 §5.6 作用域原则；D03 须分别消费工程事实有效性与归属资格并处理全部日期顺序状态；D05-G02/G03/G06 对齐 R2.2；D05-G01/G04/G05/G07 保持 OPEN；P3.0 Design Freeze NOT READY；P3.1 LOCKED |
| 2026-12-18 | 1.3 | R2.3 同步：D01/D04 均 FAIL → 已提交 D01-R2.3、D04-R2.3 待复审；ADR-P3-007～011 仍 Proposed；D02-A 补充恢复权限与待审核隔离验收项；D05-G01/G06 同步日期 1000–9999、`date_year_out_of_range` 与 `end_unknown` 展示契约；P3.0 Design Freeze NOT READY；P3.1 LOCKED（原文件保留，不覆盖） |
| 2026-12-18 | 1.4 | D02-R1.4 PASS（D02-A PASS、R21 CLOSED、D02 冻结不再修改）；D01/D04 登记 PASS；D03 解除 BLOCKED 并 **AUTHORIZED / IN PROGRESS**（本轮已交付 D03 v1.0 与回执，等待复审）；D05 条件解阻为 **QUEUED / WAITING FOR D03**（D05-G01～G07 全部 OPEN）；P3.0 Design Freeze NOT READY；P3.1 LOCKED；保留 v1.3 原文件 |