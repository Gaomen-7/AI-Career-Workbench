# P3.0 任务登记（Task Registry）v1.9

- 文档版本：1.9（登记架构师 D05 R1.3 复审 FAIL 裁决与 D05 R1.4 定向整改交付；保留 `P3_0_TASK_REGISTRY_v1.8.md` 及更早版本原文件，不覆盖）
- 日期：2026-12-18
- 阶段：P3.0 Architecture & Design（仅设计文档；本轮只执行 D05 R1.4 定向整改 R14-01～R14-04，不实施编码）
- 仓库基线：`7e0a9bc7c82695f4c42f250d9170b1864f54d96c`（main）；数据库基线：P2 Migration `0006`（16 张业务表，`workbench_test`）
- 登记依据：架构师《P3.0 Architecture Review — D05 R1.3 正式复审裁决》（架构师正式裁决：D05 R1.3 **FAIL — R1.4 REQUIRED**，2026-12-18，本会话转达）与 R1.4 最小整改任务 R14-01～R14-04；PO 对 P3 数据治理政策的正式决定 **ACCEPT**（2026-12-18，本会话）继续有效
- 关联文档：`docs/p3/P3_M1_CAREER_PROFILE_DESIGN_R2.3.md`（D01-R2.3 PASS）、`docs/p3/P3_M2_JD_SKILL_MAPPING_DESIGN_R1.4.md`（D02-R1.4 PASS）、`docs/p3/P3_M3_GAP_ANALYSIS_DESIGN.md`（D03 v1.0 PASS）、`docs/p3/P3_FRONTEND_ZH_CN_I18N_R2.3.md`（D04-R2.3 PASS）；D05 历史：`docs/p3/P3_IMPLEMENTATION_PLAN.md`（v1.0，FAIL 历史）、`docs/p3/P3_IMPLEMENTATION_PLAN_R1.1.md`（R1.1，FAIL 历史）、`docs/p3/P3_IMPLEMENTATION_PLAN_R1.2.md`（R1.2，FAIL 历史）、`docs/p3/P3_IMPLEMENTATION_PLAN_R1.3.md`（R1.3，FAIL 历史）、`docs/p3/P3_0_D05_REVIEW_SUBMISSION.md`、`docs/p3/P3_0_D05_R1.1_REVIEW_SUBMISSION.md`、`docs/p3/P3_0_D05_R1.2_REVIEW_SUBMISSION.md`、`docs/p3/P3_0_D05_R1.3_REVIEW_SUBMISSION.md`（均历史保留）；D05 R1.4：`docs/p3/P3_IMPLEMENTATION_PLAN_R1.4.md`（实施设计）、`docs/p3/P3_0_D05_R1.4_REVIEW_SUBMISSION.md`（回执）；`docs/p3/P3_ADR_INDEX.md`（v1.3，未改）

## 1. 当前裁决与阶段状态（以架构师正式复审裁决/PO 正式授权与决定为准）

| 项目 | 当前状态 | 说明 |
|---|---|---|
| ADR 归档 | ADR-P3-001～006 `Accepted`；**ADR-P3-007～011 仍 `Proposed`（待 PO 正式接受核验）**；ADR-P3-012 暂不新增（未决定） | 本轮未修改任何 ADR/索引；P3.0 Design Freeze 前仍须完成 ADR 归档及接受状态核验。Proposed 不自动转为 Accepted。 |
| D01 — M1 Career Profile | **PASS**（D01-R2.3 最新通过版本；历史保留） | 已冻结设计，不重开；本轮未修改。 |
| D02 — JD Skill Mapping（含 D02-A） | **PASS**（D02-R1.4 最新通过版本；R21 CLOSED） | 已冻结设计，不重开；本轮未修改（C4 仅记录交叉引用更正，不改 D02）。 |
| D03 — Gap Analysis | **PASS**（D03 v1.0 正式通过；已冻结，不重开） | D05 按 D03 §8.2 顺序（C3 架构师 CLOSED），未修改 D03 原文。 |
| D04 — Frontend zh-CN i18n | **PASS**（D04-R2.3 最新通过版本；历史保留） | 已冻结设计，不重开；本轮未修改 D04。 |
| D05 — API Contract & Implementation Design | **D05 v1.0：FAIL；D05 R1.1：FAIL（R1.2 REQUIRED）；D05 R1.2：FAIL（R1.3 REQUIRED）；D05 R1.3：FAIL（R1.4 REQUIRED，2026-12-18）；D05 R1.4 已交付，待架构师 R1.4 复审** | 执行角色 Coding Agent；本轮只执行 D05 R1.4（仅设计文档定向整改，R14-01～R14-04，增量修订）；v1.0/R1.1/R1.2/R1.3 历史文件保留不覆盖；不得自行宣布 D05 PASS。 |
| D05-G01 owner 隔离 | **CLOSED**（架构师 D05 v1.0 复审 PASS；R1.1/R1.2/R1.3/R1.4 未改设计） | 归属派生/25 端点隔离边界明确；架构师实施注意事项：生产部署必须显式设置 `P3_OWNER_ID`，不依赖默认值（已在计划 §4.1）。 |
| D05-G02 指纹契约 | **CLOSED**（架构师 D05 R1.2 复审接受 R12-02；R1.3/R1.4 未改设计） | strict helper 调用点唯一性（计划 §5.1 第 7 条、§5.3、§5.4、§10.4）；P1/P2 行为保留；§5.6 P07。 |
| D05-G03 事务与并发 | **CLOSED**（架构师 D05 R1.2 复审接受 R12-03；R1.3/R1.4 未改设计） | 计划 §6.1/§6.5.2/§7.2 统一 M1-05 顺序与错误优先级；§6.8 N12；P2 线性化与并发由 P3.1 真实 PostgreSQL 测试验证（T-D05-G03-C04/N11/C01/C05）。 |
| D05-G04 API 与错误码 | **CLOSED**（架构师 D05 R1.3 复审接受 R13-01；R1.4 未改设计） | R1.3（R13-01/R13-04）：M2-02～M2-05 改最小 `SkillMutationSummary`（`id, skill_key, origin, status, updated_at`），首次响应/幂等 ledger/同 key 重放一致，完整目录详情仅经 M2-01 `GET /skills`；M2-09 保持唯一非摘要写响应例外；未增加未经批准的 A12 例外；§7.7 新增 P04/N09（16 项）；PO 数据治理 ACCEPT 已记录。 |
| D05-G05 评价来源 | **CLOSED**（架构师 D05 v1.0 复审 PASS；R1.1/R1.2/R1.3/R1.4 未改设计） | 来源权限、唯一性、内部规则通道完整。 |
| D05-G06 日期契约 | **CLOSED**（架构师 D05 R1.3 复审接受 R13-03；R1.4 未改设计） | R1.3（R13-03）：§9.2 语法 `re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value)`（仅 ASCII、整串匹配；拒绝前导/尾随空白、末尾换行、CRLF、前导换行、Unicode 数字、五位年份；禁止 `strip()` 静默接受）；0000–0999 → `date_year_out_of_range`、10000 → `validation_error` 不变；§9.6 新增 B06（B05 全部保留，16 项）。 |
| D05-G07 迁移与个人数据治理 | **OPEN — R1.4 已修订 §2.1 I-01 与 §10.8 冲突并提交一致性证据，待架构师复审** | 架构师 R1.3 复审接受 R13-02 主要设计（默认保留＋§10.8 受控清除＋M2 共享保留三层治理），但指出 §2.1 I-01 仍无条件“不物理删除”，与 §10.7.1/§10.8 冲突；R1.4（R14-01～R14-03）：§2.1 I-01 改为“M1/M2/M3 默认不物理删除＋M1/M3 仅在满足 §10.8 全部审批/范围/事务/备份/审计条件时执行完整 owner 受控清除＋M2 共享数据不在清除范围＋FK RESTRICT 显式顺序删除不依赖级联”；§10.7.1/§10.8.1/§13.1 补交叉引用；§10.9 新增 T-D05-G07-N13；§12.1/§14.1.3/§15 同步；30 表设计不变、无公开 DELETE API/普通 Repository 删除原语。 |
| PO 数据治理决定（R13-04 / R12-05） | **已取得：ACCEPT（2026-12-18，本会话）** | PO 正式确认 7 项政策（见计划 §10.7 第 5 条与 R1.3 回执 §5）；架构师 R1.3 复审接受（R13-04 满足，不再标记 R12-05 待 PO 决定）；R1.4 未改动。Coding Agent 未代 PO 决定。 |
| P3.0 Design Freeze | **CONDITIONAL** — PO 已授权推进；门禁未完成，**当前不宣布 Freeze** | 必须满足：D01～D04 全部 PASS（已满足）；D05 正式 PASS（未满足：v1.0/R1.1/R1.2/R1.3 均 FAIL，R1.4 待复审）；D05-G01～G07 全部 CLOSED（未满足：G01～G06 CLOSED，G07 OPEN）；ADR 归档及接受状态核验（未满足）；架构师最终一致性审查（未满足）；PO 与架构师正式确认冻结（未满足）；ADR-P3-012 是否新增裁决（未决定）。PO 数据治理确认已满足（ACCEPT 已记录）。 |
| P3.1 Coding | **PO AUTHORIZED / LOCKED** — PO 独立授权继续有效，P3.0 Design Freeze 正式通过后生效，无需重复申请；当前保持 LOCKED | Freeze 前不创建业务代码/ORM/Migration 0007、不连接开发或生产业务库写、不启动 P3.1 工作；所有 137 项测试仍为 NOT RUN。 |

## 2. 架构师 D05 R1.3 复审裁决登记（2026-12-18）

| 项目 | 架构师裁决 |
|---|---|
| D05 R1.3 整体 | **FAIL — R1.4 REQUIRED**；增量修订、不推倒 R1.3；不宣布 PASS/Freeze，不解锁 P3.1 |
| R13-01（G04） | 接受 → **G04 CLOSED**：M2-02～M2-05 统一最小 `SkillMutationSummary`（`id, skill_key, origin, status, updated_at`），首次响应/幂等 ledger/同 key 重放一致；完整目录详情仅经 M2-01 `GET /skills`；M2-09 review 的 `{rows, summary}` 为唯一非摘要写响应例外；未增加未经批准的 A12 例外 |
| R13-02（G07） | 主要设计接受（默认保留＋§10.8 受控清除＋M2 共享保留三层治理；不新增表/删除 API/ORM 删除原语）；但 §2.1 I-01 仍写“M1/M2/M3 不物理删除；……全部外键 ON DELETE RESTRICT”，与 §10.7.1/§10.8 已允许的 M1/M3 完整 owner 个人数据受控清除冲突 → **G07 维持 OPEN / BLOCKING**，要求 R14-01 修订 I-01 |
| R13-03（G06） | 接受 → **G06 CLOSED**：`re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value)`；拒绝 Unicode 数字/首尾空白/尾随换行/CRLF/五位年份；禁止 `strip()`；年份规则（0000–0999 → `date_year_out_of_range`、10000 → `validation_error`）、四状态、`m3-rules-1.0` 不变；B05 保留+B06 |
| R13-04（PO 决策） | ACCEPT 已登记 → 满足；不再将 R12-05 标记为待 PO 决定 |
| G01 / G02 / G03 / G05 | 维持 **CLOSED**，不重开 |
| R1.4 最小整改任务 | R14-01 修订 §2.1 I-01（默认不物理删除＋§10.8 受控清除例外＋M2 共享保留＋FK RESTRICT 显式顺序不级联）；R14-02 全文一致性扫描（I-01/§10.7/§10.8/§10.9）；R14-03 新增静态交叉引用测试 T-D05-G07-N13；R14-04 更新回执与 Registry |
| R1.4 测试 | 保留 R1.3 的 136 项并新增 1 项 T-D05-G07-N13，合计 137 项（G01 15、G02 23、G03 25、G04 16、G05 15、G06 16、G07 27），全部 NOT RUN |
| 治理 | D01～D04 PASS；D05 v1.0/R1.1/R1.2/R1.3 FAIL；D05 R1.4 已交付待复审；G01～G06 CLOSED；G07 OPEN；P3.0 Design Freeze CONDITIONAL；P3.1 PO AUTHORIZED / LOCKED |

## 3. 任务清单（依赖与范围）

| 任务 ID | 名称 | 状态 | 依赖 | 交付物/说明 |
|---|---|---|---|---|
| D01 | M1 Career Profile 数据模型设计 | **PASS**（D01-R2.3；历史保留） | 无（P1/P2 基线） | `docs/p3/P3_M1_CAREER_PROFILE_DESIGN_R2.3.md` |
| D02 | JD Skill Mapping 设计（含 D02-A） | **PASS**（D02-R1.4；R21 CLOSED） | D01-R2.3 PASS；P1；ADR-P3-001 | `docs/p3/P3_M2_JD_SKILL_MAPPING_DESIGN_R1.4.md` |
| D03 | Gap Analysis 设计 | **PASS**（D03 v1.0） | D01-R2.3、D02-R1.4、ADR-P3-003 | `docs/p3/P3_M3_GAP_ANALYSIS_DESIGN.md` |
| D04 | Frontend 简体中文与国际化设计 | **PASS**（D04-R2.3） | ADR-P3-004、D01 术语 | `docs/p3/P3_FRONTEND_ZH_CN_I18N_R2.3.md` |
| D05 | API 契约与实施设计 | **v1.0 FAIL；R1.1 FAIL；R1.2 FAIL；R1.3 FAIL；R1.4 已交付，待架构师复审**（G01～G06 CLOSED；G07 OPEN；PO 数据治理 ACCEPT 已记录） | D01～D04 PASS；PO 授权；架构师 D05 R1.3 复审（R1.4 REQUIRED）与 R14-01～R14-04 | `docs/p3/P3_IMPLEMENTATION_PLAN_R1.4.md`；`docs/p3/P3_0_D05_R1.4_REVIEW_SUBMISSION.md`；本登记 v1.9 |
| P3.0 Design Freeze | 设计冻结 | **CONDITIONAL** — 未宣布 | D05 PASS、G01～G07 全部 CLOSED、ADR 核验、最终一致性审查、PO+架构师确认、ADR-P3-012 裁决（PO 数据治理确认已满足：ACCEPT） | 由架构师/PO 按门禁决定；本登记不宣布 Freeze |
| P3.1 Coding | 编码实施 | **PO AUTHORIZED / LOCKED** | P3.0 Design Freeze 正式通过；PO 授权已记录 | Freeze 前禁止启动编码/ORM/Migration/DB 写 |

## 4. D05 缺口登记（按架构师 D05 R1.3 复审更新）

| 缺口 ID | 主题 | 当前状态 | 最新证据/整改落点（待架构师复核） |
|---|---|---|---|
| **D05-G01** | owner 配置与全端点隔离 | **CLOSED** | 架构师 D05 v1.0 复审 PASS；`P3_IMPLEMENTATION_PLAN_R1.4.md` §4（未改）；生产部署必须显式设置 `P3_OWNER_ID`（§4.1）；R1.1/R1.2/R1.3/R1.4 未改设计 |
| **D05-G02** | M1/M2/M3 指纹契约与重算规则 | **CLOSED** | 架构师 D05 R1.2 复审接受 R12-02；计划 R1.4 §5.1（`canonical_json_strict` + 第 7 条调用点唯一性清单）、§5.3/§5.4/§10.4 统一 strict、§5.6 P07（23 项）；R1.3/R1.4 未改设计 |
| **D05-G03** | 归档门控、事务、锁顺序、幂等、并发 | **CLOSED** | 架构师 D05 R1.2 复审接受 R12-03；计划 R1.4 §6.1/§6.5.2/§7.2 三处统一 M1-05 校验顺序与错误优先级、§6.8 N12（25 项）；R1.3/R1.4 未改设计；并发/线性化实现层面由 P3.1 真实 PostgreSQL 测试验证 |
| **D05-G04** | 校验矩阵、错误码、D04 中文映射 | **CLOSED**（架构师 D05 R1.3 复审接受 R13-01） | 计划 R1.4 §2.1 I-12/I-13、§2.3 A12、§3.2、§3.5（`SkillMutationSummary` 201/200/200/200；`description`/`aliases`/`category`/`name`/`taxonomy_version` 不返回）、§3.6、§6.3（M2-02～05 ledger 摘要）、§6.5.3、§6.6、§7.2、§7.7（P04/N09，现 16 项）、§10.6、§10.7；PO 数据治理 ACCEPT 已记录（R13-04）；R1.4 未改设计 |
| **D05-G05** | 评价来源权限与内部规则通道 | **CLOSED** | 架构师 D05 v1.0 复审 PASS；R1.1/R1.2/R1.3/R1.4 未改设计 |
| **D05-G06** | 日期精度/年份边界/序列化/展示 | **CLOSED**（架构师 D05 R1.3 复审接受 R13-03） | 计划 R1.4 §7.3、§9.1、§9.2：语法 `re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value)`（仅 ASCII、整串匹配；拒绝前导/尾随空白、末尾换行、CRLF、前导换行、Unicode 数字、五位年份；禁止 `strip()` 静默接受）；`10000-01-01` → 422 `validation_error`、`0000-01-01`/`0999-12-31` → `date_year_out_of_range` 不变；§9.6 B06（B05 全部保留，16 项）；R1.4 未改设计 |
| **D05-G07** | Migration 0007+ 与个人数据治理 | **OPEN — R1.4 已修订 §2.1 I-01 与 §10.8 冲突，待架构师复审** | 计划 R1.4 §2.1 I-01（R14-01：默认不物理删除＋§10.8 受控清除例外＋M2 共享不在清除范围＋FK RESTRICT 显式顺序删除不依赖级联；来源注明 D01 §14 第 1/5 条）；§10.7.1/§10.8.1/§13.1 补交叉引用/限定语（默认保留、唯一物理清除路径为 §10.8 离线受控清除、无公开删除 API/普通 Repository 原语）；§10.9 新增 T-D05-G07-N13 静态交叉引用测试（G07 现 27 项）；§12.1/§14.1.3/§15.1～§15.4 同步；§10.3.3 CHECK `IS NOT NULL`（R12-01 已接受）未改；30 表设计不变；待架构师复审 |

- D05 R1.4 提交整改证据不等于已 CLOSED；G07 须架构师复核后才能关闭。G01～G06 已按架构师裁决 CLOSED，本轮未改其设计。
- 架构师明确：R1.3 的 136 项测试仍全部 NOT RUN；R1.4 保留 136 项并新增 1 项（T-D05-G07-N13）后共 137 项（G01 15、G02 23、G03 25、G04 16、G05 15、G06 16、G07 27），全部 NOT RUN。
- PO 数据治理决定：M2 共享映射 `review_note` 源行与 M2-09 幂等 ledger 完整 `{rows, summary}` 在 owner 清除后保留；M3 快照 `review_note` 副本随 owner M3 图清除；导出副本按导出包生命周期；M2 源数据后续删除/脱敏须独立 ADR 与 PO 审批；备份残留按既定留存/恢复政策。**PO 已正式确认：ACCEPT（2026-12-18，本会话）**；架构师 R1.3 复审接受（R13-04 满足）；不再是待办。
- 文档更正（非设计变更）：R1.1 计划 SHA-256 的历史记录（R1.1/R1.2/R1.3 回执与 R1.2/R1.3 计划抬头）把实测值 `17FE70CB48631072567AB62C6FE6E392B14760620A7E14572ADDF7FDCE82CFD0` 误记为多一个字符的 65 位字符串（`…14572ADD7F7FDCE82CFD0`）；自 R1.4 起按 64 位实测值引用，历史文件原样保留未改。

## 5. P3.0 Design Freeze 门禁（全部满足前不得宣布 Freeze）

| 门禁 | 当前状态 | 证据/说明 |
|---|---|---|
| D01～D04 全部 PASS | **已满足** | 历史版本保留，未重开 |
| D05 正式 PASS | **未满足** | D05 v1.0/R1.1/R1.2/R1.3 均 FAIL；D05 R1.4 已交付待架构师复审；不得自行宣布 PASS |
| D05-G01～G07 全部 CLOSED | **未满足** | G01～G06 CLOSED；G07 OPEN，待 R1.4 复审 |
| ADR 归档及接受状态完成核验 | **未满足** | ADR-P3-007～011 仍 Proposed，待 PO 正式接受核验；ADR-P3-012 暂不新增（待裁决）；本轮未改 ADR/索引 |
| 架构师完成最终一致性审查 | **未满足** | 待完成 |
| PO 与架构师正式确认冻结 | **未满足** | 待完成 |
| PO 对 M2 共享数据保留边界确认 | **已满足** | PO 于 2026-12-18 本会话正式确认 ACCEPT（R13-04；7 项政策见计划 §10.7 第 5 条与 R1.3 回执 §5） |

- 以上任一未满足，P3.0 Design Freeze 保持 **CONDITIONAL / 未宣布**，P3.1 保持 **LOCKED**。

## 6. 状态流转规则

- 本轮唯一执行任务为 **D05 R1.4（仅设计文档定向整改 R14-01～R14-04）**；交付后 Coding Agent 停止，等待架构师 R1.4 复审裁决；不得启动 P3.1、不得重开 D01～D04、不得自行宣布 D05 PASS / Design Freeze、不得自行关闭 G07。
- 若 R1.4 复审 **PASS** 且 D05-G01～G07 全部 CLOSED、Freeze 全部门禁满足：由架构师/PO 按治理流程正式确认 Design Freeze；P3.1 PO 授权在 Freeze 正式通过后生效，无需重复申请；此后按 D05 计划 WP0→WP5 推进（迁移/ORM/API 依次实施，仍仅用 `workbench_test`、不改 `t1_6b_upgrade_head=True`、不改 `m3-rules-1.0` 阈值、测试用合成数据）。
- 若 R1.4 复审仍有 FAIL/整改项：新增下一修订版本（不覆盖 v1.0/R1.1/R1.2/R1.3 与 v1.5～v1.9 历史文件），按架构师反馈整改后重新提交；Freeze/P3.1 仍锁定。
- 若 R1.4 复审通过但 Freeze 门禁未全部满足：保持 P3.1 LOCKED，仅按新的正式授权范围推进（不得自行进入编码）。
- D01/D02/D03/D04 已 PASS 不重开；D05 只承接实施契约，不修改上游设计/冻结契约/ADR；如需修改上游须按治理流程另行申请并获架构师/PO 批准。
- PO 数据治理决定：ACCEPT 已记录（2026-12-18，本会话）；该决定以 PO 正式确认为准，不由 Coding Agent/架构师意见/Registry 待办代替；若未来 PO 变更决定须重新登记。

## 7. D05 R1.4 交付登记（仅登记交付事实，不是验收结论）

- 交付日期：2026-12-18；执行轮次：D05 R1.3 复审 FAIL 后的 D05 R1.4 定向修订轮（R14-01～R14-04，增量修订，不推倒 R1.3）。
- 新增交付文件：`docs/p3/P3_IMPLEMENTATION_PLAN_R1.4.md`（D05 R1.4 实施设计，269454 bytes，1412 行，SHA-256 `218FCA5F67680D4AE18B045859A5999AE3E666DBEB0A945675FB62855C4D593E`）、`docs/p3/P3_0_D05_R1.4_REVIEW_SUBMISSION.md`（R1.4 复审回执）、`docs/p3/P3_0_TASK_REGISTRY_v1.9.md`（本文件）。
- 保留未改：`docs/p3/P3_IMPLEMENTATION_PLAN_R1.3.md`（R1.3，FAIL 历史保留；261254 bytes，1392 行，SHA-256 `F922F8ABE74DED5992447E301FE37BCA03AF8A79654D8BA6B09F96B54F84B64A`）、`docs/p3/P3_0_D05_R1.3_REVIEW_SUBMISSION.md`（R1.3 复审回执，历史保留；18260 bytes，121 行，SHA-256 `BDCBF1285370E3482E0DC6043C9443B46DFD498E39AD9544E048D92CB147CF0A`）、`docs/p3/P3_0_TASK_REGISTRY_v1.8.md`（历史保留；22143 bytes，116 行，SHA-256 `F2EB25AB8C36E1F9E4176B5D7060D8CB2AF954C840A123D74A9DA62E567C29A4`）、`docs/p3/P3_IMPLEMENTATION_PLAN_R1.2.md`、`docs/p3/P3_0_D05_R1.2_REVIEW_SUBMISSION.md`、`docs/p3/P3_IMPLEMENTATION_PLAN_R1.1.md`（SHA-256 以 64 位实测值 `17FE70CB48631072567AB62C6FE6E392B14760620A7E14572ADDF7FDCE82CFD0` 为准；历史记录中的 65 位值为笔误，未改历史文件）、`docs/p3/P3_0_D05_R1.1_REVIEW_SUBMISSION.md`、`docs/p3/P3_IMPLEMENTATION_PLAN.md`、`docs/p3/P3_0_D05_REVIEW_SUBMISSION.md`、`docs/p3/P3_0_TASK_REGISTRY_v1.5.md`/`v1.6.md`/`v1.7.md` 及更早版本、D01～D04 全部通过/历史文件、P1/P2 文档、ADR 文件、`P3_ADR_INDEX.md`、源码/依赖/锁文件、历史回执。
- 本轮未执行：ORM/迁移/API/前端代码创建；Migration 0007/0008/0009；数据库迁移/连接/写操作；编译/Lint/类型检查/单元/集成/并发/契约/迁移测试；Git Add/Commit/Push 或其他 Git 写操作；P3.1 启动。测试设计 137 项全部为待实施规格（未执行、未声称通过）。
- 交付后状态：等待架构师 D05 R1.4 正式复审；Coding Agent 停止，不启动其他阶段。

## 8. 变更记录

| 日期 | 版本 | 变更 |
|---|---|---|
| 2026-12-18 | 1.0 | 新建 P3.0 任务登记（D01/D04 R2 待复审；D02/D03/D05 Blocked 等） |
| 2026-12-18 | 1.1 | R2.1 同步：D01/D04 R2 FAIL → R2.1 待复审；ADR 007～011 原则接受、状态 Proposed 待 PO 核验；D02 Blocked 等待 D01-R2.1；D05-G01 收紧 O-01 CLOSED 范围；D05-G03 对齐 R2.1 校验/幂等顺序；D05-G04 移除 `profile_conflict`；D05-G07 扩展个人数据导出/历史保留/受控清除；Freeze NOT READY；P3.1 LOCKED |
| 2026-12-18 | 1.2 | R2.2 同步：D01/D04 均 FAIL → R2.2 待复审；ADR-P3-007～011 仍 Proposed；D02/D02-A 保持 Blocked 并新增 D01-R2.2 §5.6 作用域原则；D03 须分别消费工程事实有效性与归属资格并处理全部日期顺序状态；D05-G02/G03/G06 对齐 R2.2；Freeze NOT READY；P3.1 LOCKED |
| 2026-12-18 | 1.3 | R2.3 同步：D01/D04 均 FAIL → D01-R2.3/D04-R2.3 待复审；ADR-P3-007～011 仍 Proposed；D02-A 补充恢复权限与待审核隔离验收项；D05-G01/G06 同步日期 1000–9999、`date_year_out_of_range`、`end_unknown` 展示契约；Freeze NOT READY；P3.1 LOCKED |
| 2026-12-18 | 1.4 | D02-R1.4 PASS（D02-A PASS、R21 CLOSED）；D01/D04 PASS；D03 AUTHORIZED/IN PROGRESS 并交付 v1.0 待复审；D05 QUEUED/WAITING FOR D03；D05-G01～G07 OPEN；Freeze NOT READY；P3.1 LOCKED |
| 2026-12-18 | 1.5 | PO 正式授权登记：D05 正式授权启动；D03 登记 PASS（D01～D04 全部 PASS）；P3.0 Design Freeze CONDITIONAL；P3.1 Coding PO AUTHORIZED / LOCKED；D05-G01～G07 OPEN 待架构师逐项复核；ADR-P3-007～011 仍 Proposed；D05 v1.0 已交付待复审 |
| 2026-12-18 | 1.6 | 架构师 D05 v1.0 复审登记：D05 v1.0 FAIL（R1.1 REQUIRED）；G01/G05 CLOSED；G02/G03/G04/G06/G07 OPEN；D05 R1.1 已交付；C1～C4 按架构师追踪表整改，P2 上传四项改编号 P2-UPLOAD-C1～C4；P3.0 Design Freeze CONDITIONAL 未宣布；P3.1 保持 PO AUTHORIZED / LOCKED；保留 v1.5 原文件 |
| 2026-12-18 | 1.7 | 架构师 D05 R1.1 复审登记：D05 R1.1 FAIL（R1.2 REQUIRED）；G01/G05 CLOSED；G02/G03/G04/G06/G07 OPEN；D05 R1.2 已交付（计划 R1.2 + R1.2 回执 + 本登记 v1.7），等待架构师 R1.2 复审；R12-01 CHECK NULL 修复、R12-02 调用点 strict、R12-03 M1-05 顺序统一、R12-04 A12 跨章节、R12-05 `review_note` 边界+PO 确认待办、R12-06 ASCII/10000 年、R12-07 保留 123+新增 9=132 项 NOT RUN；P3.0 Design Freeze CONDITIONAL 未宣布；P3.1 保持 PO AUTHORIZED / LOCKED；保留 v1.6 原文件 |
| 2026-12-18 | 1.8 | **架构师 D05 R1.2 复审登记 + PO 数据治理决定 + D05 R1.3 交付**：D05 R1.2 FAIL（R1.3 REQUIRED）；R12-01/R12-02/R12-03/R12-07 接受；G01/G02/G03/G05 CLOSED；G04/G06/G07 OPEN；PO 数据治理政策正式确认 **ACCEPT**（R13-04，7 项，2026-12-18 本会话）；D05 R1.3 已交付（计划 R1.3 + R1.3 回执 + 本登记 v1.8），等待架构师 R1.3 复审；R13-01 `SkillMutationSummary`（M2-02～05 写响应与 ledger 一致，M2-09 唯一例外）、R13-02 默认保留+受控清除统一（M2 共享保留、M3 快照副本随 owner 清除、导出/备份生命周期）、R13-03 日期 `re.fullmatch` 完整匹配、R13-04 PO ACCEPT 记录；保留原 132 项+新增 4 项=136 项 NOT RUN；P3.0 Design Freeze CONDITIONAL 未宣布；P3.1 保持 PO AUTHORIZED / LOCKED；保留 v1.7 原文件 |
| 2026-12-18 | 1.9 | **架构师 D05 R1.3 复审登记 + D05 R1.4 交付**：D05 R1.3 FAIL（R1.4 REQUIRED）；R13-01（G04）接受 → G04 CLOSED；R13-03（G06）接受 → G06 CLOSED；R13-04 PO ACCEPT 接受；R13-02 主要设计接受但 G07 因 §2.1 I-01 与 §10.8 冲突保持 OPEN；R14-01 §2.1 I-01 改为默认不物理删除＋§10.8 受控清除例外＋M2 共享保留＋FK RESTRICT 显式顺序删除不依赖级联；R14-02 全文一致性扫描同步 §10.7.1/§10.8.1/§13.1；R14-03 §10.9 新增 T-D05-G07-N13；R14-04 回执/Registry 更新并更正 R1.1 计划哈希记录笔误（历史文件未改）；原 136 项+新增 1 项=137 项 NOT RUN；P3.0 Design Freeze CONDITIONAL 未宣布；P3.1 保持 PO AUTHORIZED / LOCKED；保留 v1.8 原文件 |
