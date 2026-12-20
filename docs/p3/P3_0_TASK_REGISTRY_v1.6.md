# P3.0 任务登记（Task Registry）v1.6

- 文档版本：1.6（登记架构师 D05 v1.0 复审 FAIL 裁决与 D05 R1.1 整改交付；保留 `P3_0_TASK_REGISTRY_v1.5.md` 与更早版本原文件，不覆盖）
- 日期：2026-12-18
- 阶段：P3.0 Architecture & Design（仅设计文档；本轮只执行 D05 R1.1，不实施编码）
- 仓库基线：`7e0a9bc7c82695f4c42f250d9170b1864f54d96c`（main）；数据库基线：P2 Migration `0006`（16 张业务表，`workbench_test`）
- 登记依据：架构师《P3.0 Architecture Review — D05 v1.0 正式复审》（REVIEW IN PROGRESS — NOT YET PASS → 正式裁决 D05 v1.0 FAIL — R1.1 REQUIRED，AUTHORIZED — D05 R1.1 REVISION）；架构师正式整改任务书
- 关联文档：`docs/p3/P3_M1_CAREER_PROFILE_DESIGN_R2.3.md`（D01-R2.3 PASS）、`docs/p3/P3_M2_JD_SKILL_MAPPING_DESIGN_R1.4.md`（D02-R1.4 PASS）、`docs/p3/P3_M3_GAP_ANALYSIS_DESIGN.md`（D03 v1.0 PASS）、`docs/p3/P3_FRONTEND_ZH_CN_I18N_R2.3.md`（D04-R2.3 PASS）、`docs/p3/P3_IMPLEMENTATION_PLAN.md`（D05 v1.0，FAIL 历史保留）、`docs/p3/P3_IMPLEMENTATION_PLAN_R1.1.md`（D05 R1.1 整改交付）、`docs/p3/P3_0_D05_REVIEW_SUBMISSION.md`（v1.0 回执，历史保留）、`docs/p3/P3_0_D05_R1.1_REVIEW_SUBMISSION.md`（R1.1 回执）、`docs/p3/P3_ADR_INDEX.md`（v1.3，未改）

## 1. 当前裁决与阶段状态（以架构师正式复审裁决/PO 正式授权为准）

| 项目 | 当前状态 | 说明 |
|---|---|---|
| ADR 归档 | ADR-P3-001～006 `Accepted`；**ADR-P3-007～011 仍 `Proposed`（待 PO 正式接受核验）**；ADR-P3-012 暂不新增（未决定） | 本轮未修改任何 ADR/索引；P3.0 Design Freeze 前仍须完成 ADR 归档及接受状态核验。Proposed 不自动转为 Accepted。 |
| D01 — M1 Career Profile | **PASS**（D01-R2.3 最新通过版本；历史保留） | 已冻结设计，不重开；本轮未修改。 |
| D02 — JD Skill Mapping（含 D02-A） | **PASS**（D02-R1.4 最新通过版本；R21 CLOSED） | 已冻结设计，不重开；本轮未修改（C4 仅记录交叉引用更正，不改 D02）。 |
| D03 — Gap Analysis | **PASS**（D03 v1.0 正式通过；已冻结，不重开） | 已冻结设计，不重开；D05 按 D03 §8.2 顺序（C3 架构师 CLOSED），未修改 D03 原文。 |
| D04 — Frontend zh-CN i18n | **PASS**（D04-R2.3 最新通过版本；历史保留） | 已冻结设计，不重开；本轮未修改 D04。 |
| D05 — API Contract & Implementation Design | **D05 v1.0：FAIL（架构师正式复审，2026-12-18）**；**D05 R1.1（治理表称 v1.1）已交付，待架构师 R1.1 复审** | 执行角色 Coding Agent；本轮只执行 D05 R1.1（仅设计文档）；v1.0 历史文件保留不覆盖；不得自行宣布 D05 PASS。 |
| D05-G01 owner 隔离 | **CLOSED**（架构师 D05 v1.0 复审 PASS） | 归属派生/25 端点隔离边界明确；架构师实施注意事项：生产部署必须显式设置 `P3_OWNER_ID`，不依赖默认值（已写入计划 §4.1）。 |
| D05-G02 指纹契约 | **OPEN — R1.1 已整改，待架构师复审** | 架构师 v1.0 裁决 FAIL（canonical JSON 严格性）；R1.1 计划 §5.1/§6.4、§5.6 新增 P06/N09/N10/B04。 |
| D05-G03 事务与并发 | **OPEN — R1.1 已整改，待架构师复审** | 架构师 v1.0 裁决 FAIL（M1 技能目录并发竞态；P2 线性化时点）；R1.1 计划 §6.1/§6.5.2 M1-05 `FOR SHARE` + M2 目录行锁、§6.5.4/§6.5.5/§6.7、§6.8 新增 N11/C04/C05。 |
| D05-G04 API 与错误码 | **OPEN — R1.1 已整改，待架构师复审** | 架构师 v1.0 裁决 PARTIAL（A12 响应摘要例外未明确）；R1.1 计划 §3.5/§3.6/§6.5.3/§6.6/§7.2 注、§7.7 新增 P03/N07。 |
| D05-G05 评价来源 | **CLOSED**（架构师 D05 v1.0 复审 PASS） | 来源权限、唯一性、内部规则通道完整；R1.1 未改设计。 |
| D05-G06 日期契约 | **OPEN — R1.1 已整改，待架构师复审** | 架构师 v1.0 裁决 PARTIAL（年份 0000 校验顺序矛盾）；R1.1 计划 §9.2 年份先于完整公历解析、§9.6 新增 B04。 |
| D05-G07 迁移与个人数据治理 | **OPEN — R1.1 已整改，待架构师复审** | 架构师 v1.0 裁决 PARTIAL（既定 C1～C4 未完整承接、等级 CHECK 未落实）；R1.1 计划 §10.3.3 C1 CHECK 1–4、§11.1 正确 C1～C4 追踪、§11.1.1 P2-UPLOAD-C1～C4、§10.9 新增 P08/N08。 |
| P3.0 Design Freeze | **CONDITIONAL** — PO 已授权推进；门禁未完成，**当前不宣布 Freeze** | 必须满足：D01～D04 全部 PASS（已满足）；D05 正式 PASS（未满足：v1.0 FAIL、R1.1 待复审）；D05-G01～G07 全部 CLOSED（未满足：G01/G05 CLOSED，其余 5 项 OPEN）；ADR 归档及接受状态完成核验（未满足）；架构师最终一致性审查（未满足）；PO 与架构师正式确认冻结（未满足）。 |
| P3.1 Coding | **PO AUTHORIZED / LOCKED** — PO 独立授权继续有效，P3.0 Design Freeze 正式通过后生效，无需重复申请；当前保持 LOCKED | Freeze 前不创建业务代码/ORM/Migration 0007、不连接开发或生产业务库写、不启动 P3.1 工作；所有 123 项测试仍为 NOT RUN。 |

## 2. 架构师 D05 v1.0 复审裁决登记（2026-12-18）

| 项目 | 架构师裁决 |
|---|---|
| D05 v1.0 整体 | **FAIL — R1.1 REQUIRED**；D05 整体设计主体保留，不推倒重来；退回定向修订，不接受直接冻结 |
| G01 / G05 | PASS → **CLOSED**；不要求重新设计 |
| G02 / G03 | FAIL → **OPEN**（canonical JSON 严格性；M1 技能目录引用并发竞态） |
| G04 / G06 / G07 | PARTIAL → **OPEN**（A12 例外未明确；年份 0000 错误顺序矛盾；C1～C4 未完整承接、等级 CHECK 未落实） |
| D05-A01～A07、A09～A11 | 接受（A03 接受并修正 0000 错误顺序；A09 接受 D03 §8.2） |
| D05-A08 | **退回修正**（C1～C4 为 D03 复审四项，不是 P2 上传四项） |
| D05-A12 | 接受并补充例外：M2 review 按 D02 原契约返回受影响行，其他写操作使用摘要 DTO，说明幂等记录对 `review_note` 的处理 |
| P3.0 / P3.1 治理 | P3.0 Design Freeze：不宣布（CONDITIONAL）；P3.1 Coding：继续 LOCKED；ADR-P3-001～006 Accepted、007～011 Proposed、012 暂不新增 |

## 3. 任务清单（依赖与范围）

| 任务 ID | 名称 | 状态 | 依赖 | 交付物/说明 |
|---|---|---|---|---|
| D01 | M1 Career Profile 数据模型设计 | **PASS**（D01-R2.3；历史保留） | 无（P1/P2 基线） | `docs/p3/P3_M1_CAREER_PROFILE_DESIGN_R2.3.md` |
| D02 | JD Skill Mapping 设计（含 D02-A） | **PASS**（D02-R1.4；R21 CLOSED） | D01-R2.3 PASS；P1；ADR-P3-001 | `docs/p3/P3_M2_JD_SKILL_MAPPING_DESIGN_R1.4.md` |
| D03 | Gap Analysis 设计 | **PASS**（D03 v1.0） | D01-R2.3、D02-R1.4、ADR-P3-003 | `docs/p3/P3_M3_GAP_ANALYSIS_DESIGN.md` |
| D04 | Frontend 简体中文与国际化设计 | **PASS**（D04-R2.3） | ADR-P3-004、D01 术语 | `docs/p3/P3_FRONTEND_ZH_CN_I18N_R2.3.md` |
| D05 | API 契约与实施设计 | **v1.0 FAIL；R1.1 已交付，待架构师复审**（G01/G05 CLOSED；G02/G03/G04/G06/G07 OPEN） | D01～D04 PASS；PO 授权；架构师 R1.1 整改任务书 | `docs/p3/P3_IMPLEMENTATION_PLAN_R1.1.md`；`docs/p3/P3_0_D05_R1.1_REVIEW_SUBMISSION.md`；本登记 v1.6 |
| P3.0 Design Freeze | 设计冻结 | **CONDITIONAL** — 未宣布 | D05 PASS、G01～G07 全部 CLOSED、ADR 核验、最终一致性审查、PO+架构师确认 | 由架构师/PO 按门禁决定；本登记不宣布 Freeze |
| P3.1 Coding | 编码实施 | **PO AUTHORIZED / LOCKED** | P3.0 Design Freeze 正式通过；PO 授权已记录 | Freeze 前禁止启动编码/ORM/Migration/DB 写 |

## 4. D05 缺口登记（按架构师复审更新）

| 缺口 ID | 主题 | 当前状态 | 最新证据/整改落点（待架构师复核） |
|---|---|---|---|
| **D05-G01** | owner 配置与全端点隔离 | **CLOSED** | 架构师 D05 v1.0 复审 PASS；`P3_IMPLEMENTATION_PLAN_R1.1.md` §4；生产部署必须显式设置 `P3_OWNER_ID`（§4.1） |
| **D05-G02** | M1/M2/M3 指纹契约与重算规则 | **OPEN — R1.1 已整改** | `P3_IMPLEMENTATION_PLAN_R1.1.md` §5.1（`canonical_json_strict`，移除 `default=str`，UUID/DATE 显式投影，未授权类型拒绝，`allow_nan=False`）、§5.6 新增 P06/N09/N10/B04、§6.4 request_hash 边界 |
| **D05-G03** | 归档门控、事务、锁顺序、幂等、并发 | **OPEN — R1.1 已整改** | 计划 §6.1（全局锁序含 skill_catalog 行锁；M2 目录行锁 FOR UPDATE）、§6.5.2 M1-05 按 id ASC `FOR SHARE`、§6.5.4/§6.5.5 P2 单语句线性化（L_gen/L_conf）、§6.7 新增并发行、§6.8 新增 N11/C04/C05 |
| **D05-G04** | 校验矩阵、错误码、D04 中文映射 | **OPEN — R1.1 已整改** | 计划 §3.5/§3.6/§6.5.3/§6.6/§7.2 注（A12 唯一例外 M2-09 review `{rows,summary}` 与 `review_note` 隐私/ledger 边界）、§7.7 新增 P03/N07 |
| **D05-G05** | 评价来源权限与内部规则通道 | **CLOSED** | 架构师 D05 v1.0 复审 PASS；R1.1 未改设计 |
| **D05-G06** | 日期精度/年份边界/序列化/展示 | **OPEN — R1.1 已整改** | 计划 §9.2 年份范围先于完整公历解析（`0000-01-01`/`0999-12-31`→`date_year_out_of_range`；`2026-02-30`→`validation_error`）、§9.6 新增 B04 |
| **D05-G07** | Migration 0007+ 与个人数据治理 | **OPEN — R1.1 已整改** | 计划 §10.3.3 C1 等级 CHECK 1–4、§10.9 新增 P08/N08、§11.1 C1～C4 正确追踪、§11.1.1 P2-UPLOAD-C1～C4、§11 E-08 |

- D05 R1.1 提交关闭证据不等于已 CLOSED；G02/G03/G04/G06/G07 须架构师逐项复核后才能关闭。
- 架构师明确：所有 111 项测试仍为 NOT RUN；设计通过不能代替 P3.1 的实际迁移、编译和自动化测试验收。R1.1 新增 12 项后共 123 项，全部 NOT RUN。

## 5. P3.0 Design Freeze 门禁（全部满足前不得宣布 Freeze）

| 门禁 | 当前状态 | 证据/说明 |
|---|---|---|
| D01～D04 全部 PASS | **已满足** | 历史版本保留，未重开 |
| D05 正式 PASS | **未满足** | D05 v1.0 FAIL；D05 R1.1 已交付待架构师复审；不得自行宣布 PASS |
| D05-G01～G07 全部 CLOSED | **未满足** | G01/G05 CLOSED；G02/G03/G04/G06/G07 OPEN，待 R1.1 复审 |
| ADR 归档及接受状态完成核验 | **未满足** | ADR-P3-007～011 仍 Proposed，待 PO 正式接受核验；ADR-P3-012 暂不新增；本轮未改 ADR/索引 |
| 架构师完成最终一致性审查 | **未满足** | 待完成 |
| PO 与架构师正式确认冻结 | **未满足** | 待完成 |

- 以上任一未满足，P3.0 Design Freeze 保持 **CONDITIONAL / 未宣布**，P3.1 保持 **LOCKED**。

## 6. 状态流转规则

- 本轮唯一执行任务为 **D05 R1.1（仅设计文档整改）**；交付后 Coding Agent 停止，等待架构师 R1.1 复审裁决；不得启动 P3.1、不得重开 D01～D04、不得自行宣布 D05 PASS / Design Freeze。
- 若 R1.1 复审 **PASS** 且 D05-G01～G07 全部 CLOSED、Freeze 全部门禁满足：由架构师/PO 按治理流程正式确认 Design Freeze；P3.1 PO 授权在 Freeze 正式通过后生效，无需重复申请；此后按 D05 计划 WP0→WP5 推进（迁移/ORM/API 依次实施，仍仅用 `workbench_test`、不改 `t1_6b_upgrade_head=True`、不改 `m3-rules-1.0` 阈值、测试用合成数据）。
- 若 R1.1 复审仍有 FAIL/整改项：新增下一修订版本（不覆盖 v1.0/v1.5/R1.1 历史文件），按架构师反馈整改后重新提交；Freeze/P3.1 仍锁定。
- 若 R1.1 复审通过但 Freeze 门禁未全部满足：保持 P3.1 LOCKED，仅按新的正式授权范围推进（不得自行进入编码）。
- D01/D02/D03/D04 已 PASS 不重开；D05 只承接实施契约，不修改上游设计/冻结契约/ADR；如需修改上游须按治理流程另行申请并获架构师/PO 批准。

## 7. D05 R1.1 交付登记（仅登记交付事实，不是验收结论）

- 交付日期：2026-12-18；执行轮次：D05 v1.0 复审 FAIL 后的 D05 R1.1 定向修订轮。
- 新增交付文件：`docs/p3/P3_IMPLEMENTATION_PLAN_R1.1.md`（D05 R1.1 实施设计）、`docs/p3/P3_0_D05_R1.1_REVIEW_SUBMISSION.md`（R1.1 复审回执）、`docs/p3/P3_0_TASK_REGISTRY_v1.6.md`（本文件）。
- 保留未改：`docs/p3/P3_IMPLEMENTATION_PLAN.md`（v1.0）、`docs/p3/P3_0_D05_REVIEW_SUBMISSION.md`（v1.0 回执）、`docs/p3/P3_0_TASK_REGISTRY_v1.5.md` 及更早版本、D01～D04 全部通过/历史文件、D03 交付稿/回执、P1/P2 文档、ADR 文件、`P3_ADR_INDEX.md`、源码/依赖/锁文件、历史回执。
- 本轮未执行：ORM/迁移/API/前端代码创建；Migration 0007；数据库迁移/连接/写操作；编译/Lint/类型检查/单元/集成/并发/契约/迁移测试；Git Add/Commit/Push 或其他 Git 写操作；P3.1 启动。测试设计 123 项全部为待实施规格（未执行、未声称通过）。
- 交付后状态：等待架构师 D05 R1.1 正式复审；Coding Agent 停止，不启动其他阶段。

## 8. 变更记录

| 日期 | 版本 | 变更 |
|---|---|---|
| 2026-12-18 | 1.0 | 新建 P3.0 任务登记（D01/D04 R2 待复审；D02/D03/D05 Blocked 等） |
| 2026-12-18 | 1.1 | R2.1 同步：D01/D04 R2 FAIL → R2.1 待复审；ADR 007～011 原则接受、状态 Proposed 待 PO 核验；D02 Blocked 等待 D01-R2.1；D05-G01 收紧 O-01 CLOSED 范围；D05-G03 对齐 R2.1 校验/幂等顺序；D05-G04 移除 `profile_conflict`；D05-G07 扩展个人数据导出/历史保留/受控清除；Freeze NOT READY；P3.1 LOCKED |
| 2026-12-18 | 1.2 | R2.2 同步：D01/D04 均 FAIL → R2.2 待复审；ADR-P3-007～011 仍 Proposed；D02/D02-A 保持 Blocked 并新增 D01-R2.2 §5.6 作用域原则；D03 须分别消费工程事实有效性与归属资格并处理全部日期顺序状态；D05-G02/G03/G06 对齐 R2.2；Freeze NOT READY；P3.1 LOCKED |
| 2026-12-18 | 1.3 | R2.3 同步：D01/D04 均 FAIL → D01-R2.3/D04-R2.3 待复审；ADR-P3-007～011 仍 Proposed；D02-A 补充恢复权限与待审核隔离验收项；D05-G01/G06 同步日期 1000–9999、`date_year_out_of_range`、`end_unknown` 展示契约；Freeze NOT READY；P3.1 LOCKED |
| 2026-12-18 | 1.4 | D02-R1.4 PASS（D02-A PASS、R21 CLOSED）；D01/D04 PASS；D03 AUTHORIZED/IN PROGRESS 并交付 v1.0 待复审；D05 QUEUED/WAITING FOR D03；D05-G01～G07 OPEN；Freeze NOT READY；P3.1 LOCKED |
| 2026-12-18 | 1.5 | PO 正式授权登记：D05 正式授权启动；D03 登记 PASS（D01～D04 全部 PASS）；P3.0 Design Freeze CONDITIONAL；P3.1 Coding PO AUTHORIZED / LOCKED；D05-G01～G07 OPEN 待架构师逐项复核；ADR-P3-007～011 仍 Proposed；D05 v1.0 已交付待复审 |
| 2026-12-18 | 1.6 | **架构师 D05 v1.0 复审登记**：D05 v1.0 FAIL（R1.1 REQUIRED）；G01/G05 CLOSED；G02/G03/G04/G06/G07 OPEN；D05 R1.1 已交付（计划 R1.1 + R1.1 回执 + 本登记 v1.6），等待架构师 R1.1 复审；C1～C4 按架构师追踪表整改（C1 CHECK 1–4、C2 strict canonical、C3 接受 §8.2、C4 B13/B14 更正），P2 上传四项改编号 P2-UPLOAD-C1～C4；P3.0 Design Freeze CONDITIONAL 未宣布；P3.1 保持 PO AUTHORIZED / LOCKED；保留 v1.5 原文件 |
