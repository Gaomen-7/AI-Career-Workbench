# P3.0-D05 — API Contract & Implementation Design（实施设计 / Implementation Plan）— R1.4

- 文档版本：D05 R1.4（定向修订版；架构师 D05 R1.3 复审 FAIL 后的正式整改交付；基于 R1.3 全文增量修订，原文件 `docs/p3/P3_IMPLEMENTATION_PLAN_R1.3.md` 保留不覆盖，SHA-256 `F922F8ABE74DED5992447E301FE37BCA03AF8A79654D8BA6B09F96B54F84B64A`；R1.2 原文件 `docs/p3/P3_IMPLEMENTATION_PLAN_R1.2.md` 保留不覆盖，SHA-256 `59C5DD46379AA840511E3C81784EF1CA624E87E5D36CD7DCDB4BB05E68DA0A9A`；R1.1 原文件 `docs/p3/P3_IMPLEMENTATION_PLAN_R1.1.md` 保留不覆盖，SHA-256 `17FE70CB48631072567AB62C6FE6E392B14760620A7E14572ADDF7FDCE82CFD0`（R1.4 文档更正：此前抬头/回执曾把该值误记为 65 位字符串 `…14572ADD7F7FDCE82CFD0`，以本处 64 位实测值为准；历史文件未改）；v1.0 原文件 `docs/p3/P3_IMPLEMENTATION_PLAN.md` 亦保留不覆盖，SHA-256 `6C1569B0478651D8599BFF3211D7A18211084FA4322A6FBDD70DFF1B24F8FA6E`）
- 日期：2026-12-18
- 阶段：P3.0 Architecture & Design（仅设计文档；本轮只执行 D05 R1.4 定向整改 R14-01～R14-04，不实施编码）
- 执行角色：Coding Agent
- 仓库基线：`7e0a9bc7c82695f4c42f250d9170b1864f54d96c`（`main`）；数据库基线：P2 Migration `0006`（16 张业务表，`workbench_test` 核验）
- 当前授权依据：PO 正式授权 D05（2026-12-18，本会话）；架构师 D05 R1.3 正式复审裁决（**FAIL — R1.4 REQUIRED**，2026-12-18，本会话转达）与 D05 R1.4 最小整改任务 R14-01～R14-04；架构师已接受 R13-01（G04 CLOSED）、R13-03（G06 CLOSED）与 R13-04（PO 数据治理 ACCEPT），R13-02 主要设计已接受但 G07 因 §2.1 I-01 与 §10.8 冲突仍 OPEN；PO 对 P3 数据治理政策的正式决定：**ACCEPT**（2026-12-18，本会话；覆盖 7 项政策；记录见本文件 §10.7 第 5 条、§14.1.2、§14.1.3 与 R1.3 回执 §5）
- 当前状态：**D05 v1.0 FAIL；D05 R1.1 FAIL；D05 R1.2 FAIL（R1.3 REQUIRED）；D05 R1.3 FAIL（R1.4 REQUIRED）；D05 R1.4 已交付，等待架构师 R1.4 复审**；D05-G01、G02、G03、G05 维持 **CLOSED**；D05-G04、G06 已由架构师 R1.3 复审接受并 **CLOSED**；D05-G07 **OPEN**（R1.4 已按 R14-01～R14-03 修订 §2.1 I-01 并提交一致性证据，待架构师复核关闭）；PO 数据治理政策已正式确认（ACCEPT）；不宣布 D05 PASS、不宣布 P3.0 Design Freeze、不启动 P3.1
- 关联冻结输入：`docs/p3/P3_M1_CAREER_PROFILE_DESIGN_R2.3.md`（D01-R2.3 PASS）、`docs/p3/P3_M2_JD_SKILL_MAPPING_DESIGN_R1.4.md`（D02-R1.4 PASS）、`docs/p3/P3_M3_GAP_ANALYSIS_DESIGN.md`（D03 v1.0 PASS）、`docs/p3/P3_FRONTEND_ZH_CN_I18N_R2.3.md`（D04-R2.3 PASS）、P1 `docs/p1/P1_DESIGN.md`、P2 `docs/p2/API_CONTRACT_P2_V1_R2.3.md` 与 `docs/DATABASE_SCHEMA_P2_T3_T5_PROPOSAL_R2.2.md`、ADR-P3-001～011
- 交付物：本文件；`docs/p3/P3_0_D05_R1.4_REVIEW_SUBMISSION.md`；`docs/p3/P3_0_TASK_REGISTRY_v1.9.md`（v1.0/R1.1/R1.2/R1.3 计划与回执、v1.5～v1.8 登记均保留不覆盖）

## 0. R1.4 定向修订说明（对应架构师 D05 R1.3 复审）

- 架构师 D05 R1.3 复审结果：**D05 R1.3 FAIL — R1.4 REQUIRED**（2026-12-18，本会话转达）；接受 R13-01（M2 写响应统一）→ **G04 CLOSED**；接受 R13-03（日期完整匹配）→ **G06 CLOSED**；接受 R13-04（PO 数据治理 ACCEPT）→ 满足；接受 R13-02 的主要设计（默认保留＋M1/M3 §10.8 受控清除＋M2 共享保留），但 **G07 仍 OPEN / BLOCKING**：R1.3 §2.1 继承不变量 I-01 仍无条件写“M1/M2/M3 不物理删除”，与 §10.7.1/§10.8 允许经审批的 M1/M3 完整 owner 个人数据受控清除相矛盾。G01/G02/G03/G05 维持 CLOSED，不重开。
- 本轮整改范围（仅设计文档，不实施代码；逐条对应 R14-01～R14-04，基于 R1.3 增量修订，不推倒 R1.3；不修改 D01～D04、P1/P2、ADR 与历史文件）：
  1. R14-01（G07，BLOCKING）：修订 §2.1 I-01 —— M1/M2/M3 默认不物理删除，历史按状态流转保留；M1/M3 仅在满足 §10.8 全部审批、范围、事务、备份及审计条件时允许执行完整 owner 个人数据受控清除；M2 工作区共享数据不属于该清除范围；全部外键继续 `ON DELETE RESTRICT`，受控清除按明确顺序显式删除，不依赖级联。
  2. R14-02（G07）：全文一致性扫描并同步 I-01、§10.7、§10.8、§10.9 的生命周期语义（默认保留＝无 TTL、无自动清理/自动删除；唯一物理清除例外＝§10.8 受控清除；M2 共享数据保留；导出/备份按各自生命周期）；§10.7 第 1 条、§10.8 第 1 条、§13.1 Repository 行补交叉引用/限定语，不改其既定设计语义。
  3. R14-03（G07）：§10.9 新增静态交叉引用测试 **T-D05-G07-N13**（检查 I-01 不再无条件禁止全部物理清除、默认无 TTL/无自动清理、M1/M3 仅允许符合 §10.8 的受控清除、M2 共享数据不在 owner 清除范围、不使用级联删除、不提供公开 DELETE API 或普通 Repository 删除原语），覆盖 R14-03 的静态交叉引用检查。
  4. R14-04（G07）：更新本文件、R1.4 回执与 Registry v1.9，记录修订依据、测试 ID、门禁状态；R1.3 全部交付物与历史文件原样保留不覆盖。
- 上游核验：D01-R2.3 §14 第 1 条限制 P3.0 不提供物理删除端点/Repository delete 原语；第 5 条明确历史保留策略及受控清除边界设计由 D05-G07 给出正式设计结论，实际清除能力实施前仍需独立 ADR/授权与受控运维流程；D01 §14 未对离线受控清除作绝对禁止，无需提交上游冲突裁决（§14.1.3）。D01～D04 原文未修改。
- 修订原则：仅修订架构师 R1.3 复审退回的 G07 问题与受影响交叉引用（§2.1 I-01、§10.7、§10.8、§10.9、§12.1、§13.1、§14、§15 及头部版本信息）；其余章节保持 R1.3 原文语义不变。保留 R1.3 的 136 项测试设计并新增 1 项（G07 N13），合计 **137 项**，全部 NOT RUN。所有测试仍为待实施设计规格（NOT RUN），设计通过不替代 P3.1 的实际迁移、编译与自动化测试验收；未修改 D01～D04/P1/P2 冻结设计、未修改 ADR、未执行 Git 写操作、未连接数据库。


## 1. 文档控制、范围与裁决边界

### 1.1 本轮范围

1. D05 是**实施设计**，冻结 M1/M2/M3 的 HTTP API 契约、输入校验与错误码、owner 隔离、指纹重算、归档门控、事务/锁/幂等/并发、评价来源内部通道、日期序列化、Migration `0007+` 规划与个人数据治理结论。
2. D05 交付**章节、设计证据与验收测试设计**，并对 G01～G07 逐项给出关闭证据索引（§15）；是否 CLOSED 由架构师逐项复核决定。
3. D05 不创建 ORM、不创建 Migration 文件、不执行数据库迁移、不创建 HTTP 路由、不创建前端代码、不修改依赖/锁文件、不执行 Git 写操作；不提前启动 P3.1。

### 1.2 D05 禁止事项核对

| 禁止事项 | 本文件的处理 |
|---|---|
| 不创建实际 ORM | 仅在 §13 列出 P3.1 计划文件与模块职责；未写代码 |
| 不创建 Migration 0007 | 仅在 §10 规划 `0007`/`0008`/`0009` 的修订链、表集合、回滚与测试；未创建文件 |
| 不执行数据库迁移或数据库操作 | 未连接数据库；只读读取仓库文档/代码/测试以核对基线 |
| 不启动实际 HTTP API 或前端开发 | 仅冻结契约；§13 是工作包计划，非本轮实施 |
| 不修改 D01～D04 已通过设计 | 未修改任何 D01～D04 文件、P1/P2 文档、ADR、索引、历史版本 |
| 不修改 P1/P2 冻结契约 | 只读承接；仅在 §11 记录必须说明的差异，未改上游文本 |
| 不执行 Git Add / Commit / Push | 仅只读 git 命令核验基线与工作区 |
| 不提前启动 P3.1 | P3.1 保持 LOCKED；§13 计划不构成启动授权 |

### 1.3 冲突与解释规则

- 以上游已 PASS 版本为准：D01-R2.3、D02-R1.4、D03 v1.0、D04-R2.3、P1/P2 冻结契约与 ADR-P3-001～006 Accepted。D05 不改变已冻结语义；仅细化端点、字段、顺序、错误名与实现约束。
- 上游未指定而 D05 必须决定的事项，在 §2.3、§14 明确列为 **D05 冻结提案**；架构师可在复审中接受或要求以新版本整改，D05 不擅改上游阈值、规则或模型。
- 已发现上游表述差异（D03 §8.2 与 §9.4 末句校验顺序概括不同、P1/P2 与 D02/D03 缺失幂等键状态码不同、D01/D02 同 code 在不同上下文 HTTP 状态不同）统一在 §11 登记并给出 D05 采用口径；C1～C4 按架构师复审正式整改追踪表承接（§11.1：C1 等级 CHECK 1–4 且非 NULL（R1.2 修复 NULL 漏洞）、C2 严格 canonical JSON（R1.2 全部调用点统一）、C3 确认顺序、C4 D02 R10 测试交叉引用更正），P2 上传四项改独立编号 P2-UPLOAD-C1～C4（§11.1.1）；未修改上游原文。
- 本文件所有测试均为**待实施设计规格（NOT RUN）**，不声称通过；实测结果仅在本轮只读核验时报告。

## 2. 输入基线、不变量与 D05 冻结决策

### 2.1 继承不变量（实现不得违反）

| 编号 | 不变量 | 来源 |
|---|---|---|
| I-01 | **默认不物理删除＋§10.8 受控清除例外（R1.4 / R14-01）**：M1/M2/M3 默认不物理删除，历史按状态流转保留（无 TTL、无自动清理/自动删除）；M1/M3 仅在满足 §10.8 全部审批、范围、事务、备份及审计条件时，允许执行完整 owner 个人数据受控清除；M2 工作区共享数据（`skill_catalog`、`jd_skill_mapping_sets`、`jd_requirement_skill_mappings` 含 `review_note`、M2-09 幂等 ledger）不属于该清除范围；全部外键继续 `ON DELETE RESTRICT`，受控清除按 §10.8 明确顺序显式删除，不依赖级联 | D01 §14（第 1 条 P3.0 无物理删除端点/Repository delete 原语；第 5 条将受控清除边界设计交 D05-G07）、D02、D03 §3.5、§10.7/§10.8 |
| I-02 | 已确认分析/画像修订内容不可变；修改 = 新版本；历史只读冻结快照，不回查当前目录/P2 | D01 §8、D03 §7 |
| I-03 | M1 评价无 `system_verified` 来源；公开输入不含 `assessment_origin`/`rule_version`；不自动升级用户能力 | D01 §11 |
| I-04 | M2 只消费 confirmed 分析、active 目录；只消费 `active` 映射版本；有效映射/驳回历史/未解决三分 | D02 §4、§5.4 |
| I-05 | M3 只消费 active 映射版本 + 当前目录新鲜；阈值按 `m3-rules-1.0` 不修改；确定性、无 LLM、无总分/百分比 | D03 §4、§6 |
| I-06 | M3 两轴独立可见：`unknown_fact_validity` 与 `user_attribution_qualified=true` 可并存，不得合并 | D01 §6.5、D03 §6.2 |
| I-07 | 业务 DATE 年份 1000–9999，month 精度存当月 01 日并保留精度，NULL=未知，不折算 0 | D01 §10、D04 §8 |
| I-08 | 幂等记录复用 P1 `idempotency_records`；成功响应与业务写同事务原子提交/回滚；重放优先于状态/归档校验 | P1 §5.8、D01 §8.3、D02 §6.2、D03 §8.3 |
| I-09 | 公开 Schema 全部 `extra=forbid`；禁止客户端提供 owner/版本/指纹/规则版本/来源字段 | D01 §13、D02 §2、D03 §9.5 |
| I-10 | P3 不新增业务表除 D01 9 + D02 2 + D03 3；迁移后恰 30 张业务表（+`alembic_version`） | D01 §16、D02 §3、D03 §3.1 |
| I-11 | 测试与未来迁移仅使用 `workbench_test`；禁止复用/改写 `t1_6b_upgrade_head=True` 专用入口 | D01 §16、任务书 |
| I-12 | 隐私：不记录/不回显简历、JD、证据正文；写响应仅返回最小摘要 DTO（**M2-02～M2-05 固定返回 `SkillMutationSummary`：`id, skill_key, origin, status, updated_at`；不返回 `description`/`aliases`/`category`/`name`/`taxonomy_version`；完整目录详情仅经 M2-01 `GET /skills` 读取**，R1.3 / R13-01）；**唯一上游契约例外**：M2-09 review 按 D02-R1.4 §6.1 返回 `{rows, summary}`，rows 含 `review_note`/`candidates`/`match_basis`，R1.3）；完整个人内容仅经上游冻结契约的 GET 详情/快照/读取路径返回（M2-08、M3-05 `include_rejected_history=true`、M3-07 快照等；`review_note` 允许经 M3 快照及其副本读取，见 §3.6/§6.6） | D01 §13、D02 §6.1、D03 §9.5、D04 §9.2 |
| I-13 | 幂等 `response_json` 仅存响应 DTO（M2-02～M2-05 存 `SkillMutationSummary`，与首次成功响应结构一致；唯一例外：M2-09 review 的完整 `{rows, summary}`，R1.3），不存原始 JD/简历/证据正文；同 key 重放返回相同 DTO | P1 §5.8、P2 §1.10 |

### 2.2 上游输入的最小必要字段核对

- M1 表与字段：`career_profiles`、`career_profile_revisions`、`education_records`、`work_experience_records`、`career_goals`、`skill_catalog`、`profile_skills`、`skill_assessments`、`career_skill_evidence`（D01 §5，9 张）。
- M2 表与字段：`jd_skill_mapping_sets`、`jd_requirement_skill_mappings`（D02 §3.2/§3.3，2 张）；目录治理复用 M1 `skill_catalog`。
- M3 表与字段：`gap_analyses`、`gap_analysis_items`、`gap_recommendations`（D03 §3，3 张）。
- P1/P2 既有 16 张表名与迁移链：`0001`（空 baseline）→`0002`（7 张 P1）→`0003`/`0004`/`0005`/`0006`（9 张 P2），合计 16；D05 不改变既有迁移。

### 2.3 D05 冻结提案（上游未定或需 D05 落地）

| 编号 | 事项 | D05 冻结结论 | 依据/影响 |
|---|---|---|---|
| D05-A01 | owner 配置项名/默认值 | `p3_owner_id`，环境变量 `P3_OWNER_ID`；默认 `local-workspace`；服务端读取，非空、长度 ≤100、不得为空白或首尾空白；配置非法启动失败关闭 | D01 §13 明确要求 D05 冻结；不改变 P1/P2 |
| D05-A02 | `rule_based` 内部评价规则内容/版本 | `RuleAssessmentService` 采用确定性规则版本 `m1-assessments-1.0`：按维度镜像用户显式自评声明，不读取证据升级、不读取 P2、不改变自评；详见 §8.4 | D01 §11、D03 §6.3.2；保守、无自动升级 |
| D05-A03 | 业务日期 API 外形 | 平级 `*_date` + `*_precision`；教育/工作记录附派生 `date_order_status`/`date_order_reason`；职业目标只有 `target_date`/`target_date_precision`（不含顺序状态）。写入只接受完整 `YYYY-MM-DD`；`month` 精度必须为当月 01 日；响应日期 `YYYY-MM-DD` | D01 §10、D04 §8；详见 §9 |
| D05-A04 | M3 `freshness` 默认暴露 | 默认不暴露；仅详情支持 `include_freshness=true` 可选派生；列表不返回 `freshness`；不落库、不作废历史 | D03 §7.3 U-01；详见 §3.4 |
| D05-A05 | M3 分页/响应包裹 | 列表 `{items, limit, offset}`（沿用 P2 风格）；`limit` 1..200 默认 50，`offset` ≥0；详情 items 同样分页；`items`/`recommendations` 独立端点；快照单独端点完整返回 | D03 §9.3 U-06；详见 §3.4 |
| D05-A06 | 同一评价来源唯一性与选择 | 数据库 `UNIQUE(profile_skill_id, assessment_origin)` 为最终裁决；一次修订创建内每个 profile_skill 每个 origin 至多一行；消费按 D03 §6.3.2 逐维度首个非 NULL；重复/歧义数据 fail-closed | D01 §5.8/§11、D03 §6.3.2；详见 §8 |
| D05-A07 | 缺失/超长 Idempotency-Key 状态码 | P3 端点：缺失/空白 → 422 `validation_error`；超 128 字符 → 422 `idempotency_key_invalid`；P1/P2 既有行为不变（P2 缺失为 400 `idempotency_key_required`） | D02 §6.2、D03 §8.3；详见 §7、§11 |
| D05-A08 | C1～C4 的 D05 承接（R1.1 修正；架构师退回 v1.0 的 P2 上传解释） | 按架构师 D05 v1.0 复审正式整改追踪表承接：C1 M3 非 `requirement_unresolved` 项等级 CHECK 收紧到 1–4；C2 严格 canonical JSON（禁止 `default=str` 隐式转换）；C3 采用 D03 §8.2 确认校验顺序（已落实、架构师 CLOSED）；C4 D02 R10 测试交叉引用 B14/B13 在 D05 修订回执记录并更正为 B13，不覆盖 D02/D03；P2 上传四项改独立编号 P2-UPLOAD-C1～C4 作为非回归要求（§11.1/§11.1.1） | 架构师正式裁决；D05 v1.0 的 P2 上传解释作废（仅作为 P2-UPLOAD-C1～C4 保留）；不改 P2/P1 行为 |
| D05-A09 | D03 确认校验顺序差异 | 以 D03 §8.2 编号步骤为规范顺序；§9.4 末句概括不作为独立顺序；详见 §6.5 与 §11 差异 E-01 | D03 §8.2 明示“不得改变顺序/边界” |
| D05-A10 | P3 公开响应不返回 owner_id | 服务端仅在 `career_profiles.owner_id` 存储/过滤，不序列化到任何 P3 响应；客户端不可提交/查询该字段 | D01 §13、D03 §9.5；防止配置泄露/伪造 |
| D05-A11 | P3 列表分页风格 | P3 全部列表沿用 `{items, limit, offset}`，不新增 `total`；`limit` 1..200 默认 50（M1/M2/M3 一致） | P2 既有 API 风格、D03 允许 D05 冻结；详见 §3.1 |
| D05-A12 | P3 写响应最小化（R1.3 补充 SkillMutationSummary 与例外） | 除 M2-09 review 外，创建/确认/审核写接口只返回摘要 DTO（ID/版本/状态/指纹/计数）；**M2-02～M2-05 固定返回最小 `SkillMutationSummary`：`id, skill_key, origin, status, updated_at`**，不得返回 `description`/`aliases`/`category`/`name`/`taxonomy_version` 等完整目录详情字段，完整目录详情仅经 M2-01 `GET /skills` 读取；完整个人内容仅 GET 详情/快照返回；M2-02～M2-05 幂等 `response_json` 原样保存同一 `SkillMutationSummary`（与首次 HTTP 成功响应、同 key 重放逐字段一致）；**唯一上游契约例外**：M2-09 review 按 D02-R1.4 冻结契约返回 `{rows, summary}`（rows=受影响 Requirement 的全部行，含 `review_note`、候选与匹配依据），幂等 ledger 原样存该完整响应用于重放；`review_note` 的存储、允许读取路径（M2-08、M2-09 响应/重放、M3-07 快照、M3-05 `include_rejected_history=true` 等 D02/D03 冻结契约）与隐私/保留边界见 §3.6/§6.6/§10.7 第 5 条；M2 共享数据不在 owner 清除范围（§10.8）；**PO 已正式确认（R13-04，ACCEPT，2026-12-18，本会话）** | I-12/I-13；D02 已冻结不重开；架构师 A12 裁决补充例外；R1.3 统一 |

## 3. 全局 API 约定与端点总表

### 3.1 全局约定（P3 新增端点统一遵循）

1. Base path：`/api/v1`；JSON UTF-8；请求/响应 `application/json`（P3 无 multipart/上传端点）。
2. 资源 ID 为 UUID（小写字符串）；所有路径/查询 UUID 解析失败 → 422 `validation_error`（通过统一 `RequestValidationError` handler，不返回 FastAPI 默认 `detail` 数组）。
3. 所有公开请求模型 `ConfigDict(extra="forbid")`；P3 采用严格类型（字符串/整数/布尔不静默互转；布尔不被当作整数；枚举必须为契约字面值）；`null` 仅在字段声明可空处接受。
4. 所有状态化写操作（POST/PATCH，包括确认/废弃/恢复）必须携带 `Idempotency-Key` 头；GET 不需要。P3 缺失/空白 key → 422 `validation_error`；长度 >128 → 422 `idempotency_key_invalid`；有效 key 原样用于 `idempotency_records.idempotency_key`，不 trim、不改写。
5. `request_hash`：`SHA-256(canonical_json_strict(payload))`（P3 专用严格 canonical，见 §5.1）；P3 指纹与 `request_hash` 均禁止 `default=str`、禁止浮点/NaN/Infinity，未授权类型直接拒绝（`SerializationError` → fail-closed，不生成哈希、不写 ledger）；payload 的 JSON 输入边界见 §6.4。P1/P2 已冻结的既有 canonical/`request_hash` 行为保持原样（P3 独立 helper，不复用/不修改其行为）。响应重放返回原存储 `response_status`/`response_json`。
6. 分页：查询 `limit`（整数 1..200，默认 50）、`offset`（整数 ≥0，默认 0）；列表响应 `{items, limit, offset}`；确定性排序在端点定义中固定；无 `total` 字段（沿用 P2 风格）；过滤条件非法 → 422 `validation_error`。
7. 时间：`TIMESTAMPTZ` 以 UTC ISO-8601 带显式偏移输出（P3 统一 `+00:00`，如 `2026-12-18T00:00:00+00:00`）；业务 DATE 为 `YYYY-MM-DD`；`expected_updated_at` 必须为 tz-aware；naive 时间 → 422 `validation_error`。
8. 错误体：`{code, message, request_id}`；P3 端点可带结构化 `details` 对象（仅白名单字段，不回显简历/JD/证据正文）。`message` 固定英文开发提示，不面向用户；前端按 `code` 映射 D04 中文（§7.5）。响应头带 `X-Request-ID`。
9. 读操作 GET 不加行锁、不写库（`freshness` 也是只读派生）；可选新鲜度计算不改变任何历史/状态。
10. 日志：仅记录请求 ID、操作名、资源 ID、状态码、行数/耗时；禁止记录正文、简历、JD、证据、文件名、幂等请求体。
11. 响应不返回 `owner_id`、`created_by`、配置值、原始 P2 正文、内部堆叠、SQL 错误、密钥。
12. P3 端点不提供 `DELETE`、`PUT`、`PATCH` 修订内容、重新打开/恢复 superseded 等端点；不提供个人数据导出/清除 HTTP 端点。

### 3.2 完整端点总表

| # | 方法/路径 | 用途 | 幂等 operation | 成功 | 主要错误（详见 §7） |
|---|---|---|---|---|---|
| M1-01 | `POST /api/v1/career-profiles` | 创建职业画像（owner 服务端赋值） | `career_profiles:create` | 201 | 422 validation_error |
| M1-02 | `GET /api/v1/career-profiles` | owner 画像列表（可选 `status=active|archived`） | — | 200 | 422 validation_error |
| M1-03 | `GET /api/v1/career-profiles/{profile_id}` | 画像详情 | — | 200 | 404 career_profile_not_found |
| M1-04 | `PATCH /api/v1/career-profiles/{profile_id}` | 改 title / 归档 / 纯重激活 | `career_profiles.update:{profile_id}` | 200 | 404 career_profile_not_found；409 profile_archived/version_conflict |
| M1-05 | `POST /api/v1/career-profiles/{profile_id}/revisions` | 创建新 draft 修订（含全部子行/评价/证据） | `career_profiles.revisions.create:{profile_id}` | 201 | 404 career_profile_not_found；409 profile_archived；422 见 §7 |
| M1-06 | `GET /api/v1/career-profiles/{profile_id}/revisions` | 画像修订历史列表 | — | 200 | 404 career_profile_not_found |
| M1-07 | `GET /api/v1/career-profile-revisions/{revision_id}` | 修订完整详情（子行/评价/证据/日期派生） | — | 200 | 404 profile_revision_not_found |
| M1-08 | `POST /api/v1/career-profile-revisions/{revision_id}/confirm` | 确认 draft 修订 | `career_profiles.revisions.confirm:{revision_id}` | 200 | 404 profile_revision_not_found；409 invalid_state_transition/profile_archived/version_conflict |
| M2-01 | `GET /api/v1/skills` | 技能目录列表（默认 active） | — | 200 | 422 validation_error |
| M2-02 | `POST /api/v1/skills` | 创建 `user_created` 技能（立即 active） | `skills:create` | 201 `SkillMutationSummary` | 409 catalog_conflict/catalog_seed_conflict；422 |
| M2-03 | `PATCH /api/v1/skills/{skill_id}` | 编辑 `user_created` 技能 | `skills.update:{skill_id}` | 200 `SkillMutationSummary` | 403 seed_skill_immutable；404 skill_not_found；409 catalog_conflict/catalog_seed_conflict |
| M2-04 | `POST /api/v1/skills/{skill_id}/deprecate` | 废弃 `user_created` 技能 | `skills.deprecate:{skill_id}` | 200 `SkillMutationSummary` | 403 seed_skill_immutable；404；409 invalid_state_transition |
| M2-05 | `POST /api/v1/skills/{skill_id}/restore` | 恢复 `user_created` 技能 | `skills.restore:{skill_id}` | 200 `SkillMutationSummary` | 403；404；409 invalid_state_transition/catalog_conflict/catalog_seed_conflict |
| M2-06 | `POST /api/v1/jd-analyses/{analysis_id}/skill-mappings` | 为 confirmed 分析生成新 draft 映射版本 | `skill_mappings.generate:{analysis_id}` | 201 | 404 analysis_not_found；409 analysis_not_confirmed/analysis_superseded；422 mapping_integrity_error |
| M2-07 | `GET /api/v1/jd-analyses/{analysis_id}/skill-mappings` | 分析的全部映射版本（按 version DESC） | — | 200 | 404 analysis_not_found |
| M2-08 | `GET /api/v1/skill-mapping-sets/{set_id}` | 映射版本详情 + 行（分页，筛选） + summary | — | 200 | 404 skill_mapping_set_not_found |
| M2-09 | `POST /api/v1/skill-mapping-sets/{set_id}/rows/{row_id}/review` | 审核 draft 行 / 人工补映射 | `skill_mappings.review:{set_id}:{row_id}` | 200 `{rows, summary}`（D05-A12 唯一写响应例外） | 404；409 invalid_state_transition/catalog_integrity_anomaly/version_conflict；422 |
| M2-10 | `POST /api/v1/skill-mapping-sets/{set_id}/confirm` | 确认 draft → active；旧 active → superseded | `skill_mappings.confirm:{set_id}` | 200 | 404；409/422 见 §6.5 |
| M3-01 | `POST /api/v1/gap-analyses` | 生成新 draft 差距分析版本 | `gap_analyses:create` | 201 | 404 profile_revision_not_found/analysis_not_found；409 见 §7；422 |
| M3-02 | `POST /api/v1/gap-analyses/{gap_analysis_id}/confirm` | 确认 draft → confirmed | `gap_analyses.confirm:{gap_analysis_id}` | 200 | 404 gap_analysis_not_found；409/422 见 §6.5 |
| M3-03 | `GET /api/v1/gap-analyses` | 分析摘要列表（过滤 + 分页） | — | 200 | 422 validation_error |
| M3-04 | `GET /api/v1/gap-analyses/{gap_analysis_id}` | 详情：元数据 + summary + items 页 + recommendations；可选 freshness | — | 200 | 404 gap_analysis_not_found |
| M3-05 | `GET /api/v1/gap-analyses/{gap_analysis_id}/items` | 结论项分页列表；可选驳回历史 | — | 200 | 404 gap_analysis_not_found |
| M3-06 | `GET /api/v1/gap-analyses/{gap_analysis_id}/recommendations` | 建议分页列表 | — | 200 | 404 gap_analysis_not_found |
| M3-07 | `GET /api/v1/gap-analyses/{gap_analysis_id}/snapshot` | 完整冻结输入快照（审计/复现） | — | 200 | 404 gap_analysis_not_found |

端点约束：无 P3 的 DELETE/PUT；无公开评价创建端点；无公开 `SeedCatalogService` 端点；M2/M3 不提供修改已确认内容端点；M3 不提供重开/恢复端点。

### 3.3 M1 API 请求/响应冻结

#### 3.3.1 画像

- `POST /career-profiles` 请求：`{"title": str}`（1..200 字符，`strip()` 后非空；保存输入原文，不静默 trim）。响应 201：
  `{"id": uuid, "title": str, "status": "active", "created_at": ts, "updated_at": ts}`。owner_id 不在响应中。
- `GET /career-profiles` 查询：`status` 可选（`active|archived`）；排序 `created_at DESC, id DESC`；响应 `{items:[ProfileSummary], limit, offset}`。
- `GET /career-profiles/{profile_id}` 响应：ProfileSummary + `current_confirmed_revision_id: uuid|null` + `draft_revision_id: uuid|null`。
- `PATCH /career-profiles/{profile_id}` 请求必须含 `expected_updated_at`（tz-aware）；可选 `title: str|null`、`status: "active"|"archived"`（显式 `null` 对 title/status 均 422 `validation_error`）。语义：
  1. 持画像行锁后按 D01 §8.3 门控。active 画像：可改 title；`status=archived` 归档；`status=active` 或无 status 视为不改变状态；空业务 PATCH（仅 expected_updated_at）允许并刷新 `updated_at`（与 P2 风格一致）；title 与 status 可同时提交，先校验后写入。
  2. archived 画像：唯一合法写为纯重激活：请求业务字段恰为 `status="active"`（不得同时提供 title；空 PATCH、status=archived、无 status 均拒绝）→ 409 `profile_archived`；重激活后 `status=active`、刷新 `updated_at`，不因同一 owner 已有其他 active 画像而拒绝。
  3. 成功 PATCH `updated_at = max(now_utc, old_updated_at + 1µs)`，严格单调；`expected_updated_at` 不匹配 → 409 `version_conflict`。响应 200：ProfileSummary。

#### 3.3.2 修订创建与详情

- `POST /career-profiles/{profile_id}/revisions` 请求模型（`extra=forbid`；所有可选字段缺省为 null/[]）：
```json
{
  "parent_revision_id": "uuid|null",
  "headline": "str|null (<=300)",
  "summary": "str|null (<=20000)",
  "change_summary": "str|null (<=20000)",
  "education_records": [{
    "client_ref": "str (1..64, 本请求内唯一)",
    "institution": "str (1..300, strip 后非空)",
    "degree": "str|null (<=100)", "field_of_study": "str|null (<=200)",
    "start_date": "YYYY-MM-DD|null", "start_date_precision": "day|month|null",
    "end_date": "YYYY-MM-DD|null", "end_date_precision": "day|month|null",
    "is_current": "bool (默认 false)", "description": "str|null (<=20000)",
    "highlights": ["str (1..1000)"], "sort_order": "int >=0 (默认 0)"
  }],
  "work_experience_records": [{
    "client_ref": "str", "organization": "str (1..300, strip 后非空)", "role_title": "str (1..200, strip 后非空)",
    "employment_type": "full_time|part_time|internship|contract|freelance|volunteer|other|null",
    "start_date": "...", "start_date_precision": "...", "end_date": "...", "end_date_precision": "...",
    "is_current": "bool", "description": "str|null", "highlights": ["str"], "sort_order": "int >=0"
  }],
  "career_goals": [{
    "client_ref": "str", "title": "str (1..200, strip 后非空)", "target_role": "str|null (<=200)",
    "target_industry": "str|null (<=200)", "description": "str|null",
    "target_date": "YYYY-MM-DD|null", "target_date_precision": "day|month|null",
    "target_job_id": "uuid|null", "sort_order": "int >=0"
  }],
  "profile_skills": [{
    "skill_id": "uuid",
    "self_assessed_theory_level": "0..4|null", "self_assessed_practice_level": "0..4|null",
    "declaration_note": "str|null",
    "manual_review": {"assessed_theory_level": "0..4|null", "assessed_practice_level": "0..4|null", "summary": "str|null (<=20000)"} | null,
    "evidence": [{
      "evidence_kind": "self_declaration|education_record|work_experience_record|external_material|engineering_evidence|project_contribution",
      "support_role": "primary|supporting|context",
      "education_record_ref": "str|null", "work_experience_record_ref": "str|null",
      "engineering_evidence_id": "uuid|null", "project_contribution_id": "uuid|null",
      "source_reference": "str|null (<=500)", "note": "str|null (<=20000)"
    }]
  }]
}
```
- 关键约束：`client_ref` 仅用于请求内引用，不持久化、不进入指纹；服务端生成所有行 UUID。`profile_skills[].skill_id` 不得重复（→422 `duplicate_skill_declaration`）；`profile_skills[].evidence[]` 的 `education_record_ref`/`work_experience_record_ref` 必须指向本请求同列表内的 `client_ref`（→422 `cross_revision_reference`）。`evidence_kind` 与目标列严格互斥（§3.3.3）；`self_declaration` 必填 `note`；`external_material` 必填 `source_reference`。
- 公开 Schema **不含** `assessment_origin`、`rule_version`、`id`、`profile_skill_id`、`assessment_id`、`owner_id`、`created_at`、`updated_at`、`content_fingerprint`；出现即 `extra=forbid` →422 `validation_error`。`manual_review` 是显式人工复核动作名，不是 origin 字段；服务端据此置 `assessment_origin=manual_review`。
- 修订子行引用关系在请求内以嵌套结构表达：`profile_skills[].evidence[]` 属于该 `profile_skill`，服务端在生成 UUID 后建立 `profile_skill_id`；`assessment_id` 由服务端根据同技能的评价行生成：每条 evidence 可显式指定 `assessment_ref`？**冻结：P3 v1.0 不接受 evidence 指定 assessment_id；evidence 的 `assessment_id` 恒为 NULL**（D01 允许可空；不提供跨评价挂接输入，避免跨行歧义；如未来需要，新增修订版本契约）。`assessment_id` 仍出现在响应/指纹中（恒 NULL 时显式 null）。
- 创建修订响应 201（摘要 DTO，不含子行正文）：`{"id","profile_id","version","parent_revision_id","status":"draft","schema_version":"1.0","content_fingerprint","headline","created_at","updated_at","confirmed_at":null,"counts":{"education_records","work_experience_records","career_goals","profile_skills","skill_assessments","career_skill_evidence"}}`。完整内容通过 GET。
- `GET /career-profile-revisions/{revision_id}` 响应：完整修订字段（`id, profile_id, version, parent_revision_id, status, schema_version, headline, summary, change_summary, content_fingerprint, created_at, updated_at, confirmed_at`）+ `education_records[]`/`work_experience_records[]`（DB 字段 + `date_order_status`,`date_order_reason`）+ `career_goals[]` + `profile_skills[]`（每个含 `assessments[]` 按 `(origin priority, id)` 排序、`evidence[]` 按 `(evidence_kind, id)` 排序并含 D01 §6.4/§6.5 全部派生字段）。`skill_id` 可附带读时当前目录展示对象 `skill_display`（若目录存在），明确不作为修订内容/指纹；目录已废弃仍可展示。派生 `evidence` 字段为读时按当前 P2 状态计算（M1 不缓存 P2 状态）；M3 快照固化时点状态。
- `POST /career-profile-revisions/{revision_id}/confirm` 请求 body：省略或 `{}`（`extra=forbid`，任何字段 →422）；响应 200 为 RevisionSummary（含 `status="confirmed"`, `confirmed_at`）。
- **无** `PATCH/PUT/DELETE` 修订/子行端点；无单独创建 assessment/evidence 的端点。

#### 3.3.3 `career_skill_evidence` 的 kind/目标列互斥矩阵（实现 D01 §5.9）

| evidence_kind | 必填目标列（非 NULL） | 其余目标列必须 NULL | 通道/归属/事实轴（读时派生） |
|---|---|---|---|
| `self_declaration` | `note`（非空文案） | 所有记录/评价/P2 引用列为 NULL | `user_declaration`；归属 true（`self_declaration`）；事实 `not_applicable/fact_valid_for_support=true` |
| `education_record` | `education_record_id`（同请求本修订记录） | 其余 NULL | `user_provided_material`；归属 true（`profile_record`）；事实 `not_applicable` |
| `work_experience_record` | `work_experience_record_id`（同请求本修订记录） | 其余 NULL | `user_provided_material`；归属 true（`profile_record`）；事实 `not_applicable` |
| `external_material` | `source_reference`（1..500，非空） | 其余 NULL | `user_provided_material`；归属 true（`external_material`）；事实 `not_applicable` |
| `engineering_evidence` | `engineering_evidence_id`（P2 存在） | 其余 NULL | `engineering_record`；按 P2 `source_type`/`verification_status` 派生两轴（D01 §6.3–§6.5） |
| `project_contribution` | `project_contribution_id`（P2 存在） | 其余 NULL | `user_project_contribution`；`p2_source_type=user_declared`，归属 true（`project_contribution_declaration`）；事实 `not_applicable`/`fact_valid_for_support=true` |

- P2 引用 `engineering_evidence_id`/`project_contribution_id` 只读校验存在；不存在 →422 `evidence_not_found`/`contribution_not_found`（D01 CR-09/CR-10 的上下文状态码；直接 P2 路由仍按其冻结 404）。不做 P2 归属过滤（P2 无 owner 列；P2 `created_by` 不作授权/归属依据）。
- `assessment_id` 恒 NULL（见 §3.3.2）；由此 CR-06 在本契约下不会由公开输入产生跨评价引用；响应/存储仍保留列。

### 3.4 M3 API 响应冻结

- 摘要 DTO（M3-01/02/03 与列表 item）：`{"id","career_profile_revision_id","job_revision_id","jd_analysis_id","mapping_set_id","version","status","rule_version","gap_consumer_version","requirement_count","input_fingerprint","summary","created_at","updated_at","confirmed_at"}`。`summary` 为 `m3.summary.v1` 对象（D03 §6.8），不是 `summary_json` 字段名。
- 详情 M3-04：`{"analysis": <摘要 DTO>, "summary": <m3.summary.v1>, "items": [Item...], "recommendations": [Recommendation...], "limit": n, "offset": n, "freshness": optional}`。`items`/`recommendations` 默认第一页（limit 50，最大 200，按 item 稳定顺序）；`recommendations` 仅返回本页 items 对应的建议（无则为空数组），保持确定性排序 `(requirement stable order, target skill_key/id, recommendation id)`；`freshness` 仅当 `include_freshness=true` 时出现，形状 `{"matches_current_inputs": true|false, "changed_inputs": [...]}`，`changed_inputs` 取值见 D03 §7.3 第 3 条（`profile_revision_status`,`jd_analysis_status`,`mapping_version`,`catalog_snapshot`,`p2_reference_states`,`rule_version`,`gap_consumer_version`,`jd_analysis_content_digest`）；当前只读计算，不落库、不改状态。
- Item 响应字段（D03 §9.2）：`id`（仅读取输出；不进入指纹/历史识别），`requirement_id`, `target_skill_id`, `item_kind`, `requirement_type`, `importance`, `required_theory_level`, `required_practice_level`, `profile_skill_id`, `mapping_resolution_status`, `level_evaluation`, `evidence_summary`, `detail`, `rule_version`。`level_evaluation`/`evidence_summary`/`detail` 直接对应三 JSONB；`evidence_summary.evidence_items[]` 必须含 D03 §6.4 全部字段（含 `counts_as_capability_support` 与 `referenced_fact_validity`/`fact_valid_for_support`/`user_attribution_qualified`/`attribution_basis`/`support_limit_reason` 同时返回）；`requirement_unresolved` 项 `level_evaluation={}`, `evidence_summary={}`, `detail.reason_code="requirement_unresolved"`，并按 D03 在 `detail` 记录 `mapping_resolution_status` 与历史引用（完整历史从快照读取）。
- M3-05 `/items` 查询：`item_kind` 可选、`requirement_id` 可选、`include_rejected_history` 可选 bool 默认 false、`limit`/`offset`；排序按 `(requirement sort_order, requirement cap_key, requirement id, target_skill_id NULLS FIRST, item id)`；若 `include_rejected_history=true`，每个 item 附 `rejected_candidates`（该 requirement 的完整 D03 §4.3 字段，仅从 `input_snapshot_json` 读取，按 D03 排序）；不包含时不得返回该数组或返回空数组（冻结：省略字段）。响应 `{items, limit, offset}`。
- M3-06 `/recommendations` 查询：`recommendation_kind` 可选、`priority` 可选、`limit`/`offset`；排序按 `(requirement stable order, target_skill_id NULLS FIRST, item id, recommendation id)`；响应 `{items, limit, offset}`，字段 `id,item_id,requirement_id,target_skill_id,recommendation_kind,reason_code,priority,rule_version`。
- M3-07 `/snapshot` 响应：`{"gap_analysis_id": uuid, "input_fingerprint": "<64hex>", "input_snapshot_json": <完整 m3.input_snapshot.v1>}`；逐字节逻辑等价于存储 JSON（键顺序/格式除外），不返回当前目录/P2 实时内容。
- 所有 M3 GET 端点 owner 派生过滤（§4）；跨 owner 一律 404 `gap_analysis_not_found`。M3 无 PATCH/DELETE；不存在重新打开/内容修复端点。
- M3-01 请求：`{"career_profile_revision_id": uuid, "jd_analysis_id": uuid}`，`extra=forbid`；不得含 `mapping_set_id`/`input_fingerprint`/`rule_version`/`owner_id` 等；响应 201 摘要 DTO（不含 items；完整内容 GET）。M3-02 confirm 请求 body 省略或 `{}`（`extra=forbid`）；响应 200 摘要 DTO。

### 3.5 M2 API 请求/响应冻结（摘要；细节见 D02）

- `GET /skills` 查询：`status` 可选（`active|deprecated|all`，默认 `active`；`all` 为管理查询）、`category` 可选 12 值、`origin` 可选 `seed|user_created`、`q` 可选（1..100 字符；`normalize_text(q)` 对 `skill_key`/`normalize_text(name)`/各 `normalize_text(alias)` 做包含匹配；不做模糊/同义/拼音）、`limit`/`offset`；排序 `skill_key ASC, id ASC`；响应 `{items:[Skill], limit, offset}`，Skill 字段 `id,skill_key,name,description,category,aliases,taxonomy_version,origin,status,created_at,updated_at`。公开可选列表只返回 `active`？**冻结**：`status` 默认 active；`deprecated|all` 仅本机工作区管理查询同样可用（P3.0 无账号/权限隔离，ADR-P3-005），前端可选技能调用默认参数。
- `POST /skills` 请求 `{skill_key,name,description?,category,aliases?}`；`description` ≤2000；`aliases` ≤20 项、每项 1..100；字段边界/规范化/冲突严格按 D02-A §2.4–§2.6；服务端置 `origin=user_created`,`status=active`,`taxonomy_version=1.0`；**响应 201 `SkillMutationSummary`（R1.3 / R13-01：仅 `id, skill_key, origin, status, updated_at`；不返回 `description`/`aliases`/`category`/`name`/`taxonomy_version`；完整目录详情经 M2-01 `GET /skills` 获取）**；幂等 `response_json` 原样保存同一 `SkillMutationSummary`。
- `PATCH /skills/{skill_id}` 请求可含 `name`/`description`/`category`/`aliases` 至少一项（全缺省 →422 `validation_error`；`skill_key`/`origin`/`status`/`id`/`owner_id`/`created_by` 等出现 →422 `validation_error`）；`deprecated` 条目允许编辑但不改变状态；**响应 200 `SkillMutationSummary`（R1.3；`updated_at` 为本次写入后的值）**；幂等 `response_json` 原样保存同一摘要 DTO。
- `POST /skills/{skill_id}/deprecate` / `restore`：无业务 body（省略或 `{}`，其他字段 →422）；状态流转见 D02-A §2.4.3；重复动作 →409 `invalid_state_transition`；**响应 200 `SkillMutationSummary`（R1.3；`status` 分别为 `deprecated`/`active`）**；幂等 `response_json` 原样保存同一摘要 DTO。
- `SkillMutationSummary`（R1.3 冻结；M2-02～M2-05 唯一写响应 DTO）：`id`（UUID）、`skill_key`（string）、`origin`（`seed|user_created`）、`status`（`active|deprecated`）、`updated_at`（tz-aware UTC ISO-8601）；不含 `description`、`aliases`、`category`、`name`、`taxonomy_version`；首次 HTTP 成功响应、同 key 幂等重放与 `idempotency_records.response_json` 三处结构逐字段一致；不保存完整目录详情 DTO。
- M2-01 `GET /skills` 仍返回完整 `Skill`（`id, skill_key, name, description, category, aliases, taxonomy_version, origin, status, created_at, updated_at`）；读取契约不受 R1.3 影响；M2-02～M2-05 不得为保留旧响应擅自增加 A12 例外。
- `POST /jd-analyses/{analysis_id}/skill-mappings`：请求省略或 `{}`（`extra=forbid`）；响应 201 `MappingSetSummary`：`id,analysis_id,job_revision_id,version,status:"draft",mapping_rule_version,taxonomy_version,catalog_snapshot_hash,input_fingerprint,content_fingerprint,requirement_count,summary,created_at,updated_at,confirmed_at`；`summary` 按 D02 §4.4 口径（`matched_count,unresolved_count,rejected_count,ambiguous_count,unmapped_count,unresolved_requirement_ids,row_counts`；`row_counts` 键 `mapped_effective,mapped_rejected,ambiguous_rows,rejected_rows,unmapped_rows,needs_review_rows`；draft 可加 `needs_review_requirement_count`）；不得在摘要中返回原始 JD/Requirements 正文。
- `GET /jd-analyses/{analysis_id}/skill-mappings`：可选 `status`（`draft|active|superseded`）；按 `version DESC`；响应 `{items:[MappingSetSummary], limit, offset}`；无映射版本返回空 items（分析存在时）。
- `GET /skill-mapping-sets/{set_id}`：查询 `row_status` 可选（`mapped|unmapped|ambiguous`→过滤 `mapping_status`）、`review_status` 可选（`not_required|needs_review|approved|rejected`）、`limit`/`offset`（rows 分页，默认 50/最大 200）；响应：`{"id","analysis_id","job_revision_id","version","status","mapping_rule_version","taxonomy_version","catalog_snapshot_hash","input_fingerprint","content_fingerprint","requirement_count","summary":<全量 summary，不随页变化>,"created_at","updated_at","confirmed_at","rows":[Row...],"limit","offset"}`；Row 字段按 D02 §6.1：`id, requirement_id, requirement_name, skill_id, skill_key, mapping_status, match_method, confidence, review_status, taxonomy_version, mapping_rule_version, candidates, match_basis, review_note, reviewed_at, created_at, updated_at`（`candidates`/`match_basis` 对应 `candidates_json`/`match_basis_json`）。行排序 `(requirement stable order, skill_id NULLS FIRST, id)`。
- `POST /skill-mapping-sets/{set_id}/rows/{row_id}/review`：请求 `{action:"approve"|"reject"|"select", skill_ids?: [uuid], note?: str|null (<=500), expected_updated_at?: ts}`（`extra=forbid`）；`approve/reject` 必须不带 `skill_ids`（出现非空或显式 null? 显式 null 允许为缺省？冻结：`skill_ids` 仅 `select` 可提供且必须非空数组，其他 action 提供即 422）；`select` 必须非空数组、去重后每个合法；`note` ≤500；`expected_updated_at` 显式 NULL 拒绝（若提供必须 tz-aware）。规则严格按 D02 §6.1/R21：`unmapped/not_required` 仅允许 select；`ambiguous/needs_review` 允许 approve? D02 says `ambiguous` 行 approve →409 invalid_state_transition；reject/select 按状态机；`mapped/needs_review`（medium）approve/reject/select 替换等按 D02；`integrity_anomaly=true` 行任何动作 →409 `catalog_integrity_anomaly`（整份 draft 污染，优先于动作/状态；见 §6.5）；响应 200 `{rows:[受影响 Requirement 的全部行], summary: 全量 summary}`。**D05-A12 唯一写响应例外（R1.1）**：本端点按 D02-R1.4 §6.1 冻结契约返回非摘要 DTO `{rows, summary}`，rows 含 `review_note`/`candidates`/`match_basis`；`idempotency_records.response_json` 原样存储该完整响应（含 `review_note`）用于重放，其余写端点 ledger 只存摘要 DTO；隐私边界与允许读取路径（含 M3-07 快照 GET、M3-05 `include_rejected_history=true` 的 `review_note` 副本）见 §3.6/§6.6。
- `POST /skill-mapping-sets/{set_id}/confirm`：请求省略或 `{expected_updated_at?: ts}`（`extra=forbid`；显式 null 拒绝）；响应 200 `MappingSetSummary`（`status="active"`, `confirmed_at`, `content_fingerprint`, `catalog_snapshot_hash`, `summary`）。确认校验/提交顺序见 §6.5。
- M2 无删除/物理清理端点；不暴露 `SeedCatalogService` HTTP 路由；种子导入仅内部服务。

### 3.6 跨模块共享错误/响应约定

- 所有 P3 错误 `details` 只允许结构化白名单字段，例如 `changed_inputs`, `requirement_id`, `skill_id`, `existing_skill_ids`, `expected_catalog_snapshot_hash`, `current_catalog_snapshot_hash`, `anomaly_requirement_ids`, `anomaly_row_count`；不得包含原始 JD/简历/证据/备注正文、SQL、堆栈。
- 404 统一“不存在或不可访问”，不区分跨 owner 与不存在（防存在性探测）。
- P3 的 `message` 字段只作开发诊断固定文案，不返回用户输入/后端异常原文；D04 只消费 `code`/`request_id`。
- **A12 例外与 `review_note` 隐私边界（R1.3 统一，对应 R12-04/R12-05/R13-01/R13-02/R13-04）**：P3 写端点默认返回摘要 DTO；**M2-02～M2-05 固定返回最小 `SkillMutationSummary`（`id, skill_key, origin, status, updated_at`），不得返回完整 Skill 目录详情字段**；唯一上游契约例外为 M2-09 review 按 D02-R1.4 §6.1 冻结契约返回 `{rows, summary}`（rows 含受影响行 `review_note`、`candidates`、`match_basis`），该次成功操作的 `idempotency_records.response_json` 原样存储完整响应用于重放（与业务写同事务）。`review_note` 为用户输入 ≤500 字符自由文本，持久化/保存于：① `jd_requirement_skill_mappings.review_note`（M2 业务行）；② 该次成功 M2-09 操作的 `idempotency_records.response_json`；③ 按 D03 v1.0 冻结设计进入 `gap_analyses.input_snapshot_json` 的 `requirements_resolution[]`/`rejected_candidates[]` 副本（M3）。**允许读取路径（D02/D03 冻结契约，属合法读取，不视为泄露）**：M2-08 GET `/skill-mapping-sets/{set_id}` rows 的 `review_note`；M2-09 成功响应及其幂等重放；M3-07 GET `/gap-analyses/{id}/snapshot` 返回的完整 `input_snapshot_json`（含 `requirements_resolution[]`/`rejected_candidates[]` 副本）；M3-05 GET `/gap-analyses/{id}/items?include_rejected_history=true` 附带的 `rejected_candidates`（含 `review_note` 副本）；以及按 D03 冻结契约从快照读取的其他响应字段。**禁止路径**：应用日志、错误 `details`、`message`、D04 文案/枚举、非上述 D02/D03 冻结契约的响应字段。**保留/清除边界（R1.3 / R13-02；PO 于 2026-12-18 正式确认 ACCEPT，R13-04）**：默认保留（无 TTL、不自动清理，§10.7）；M2 映射（`jd_skill_mapping_sets`/`jd_requirement_skill_mappings` 及其 `review_note`）与 M2 相关 P3 幂等记录（含 M2-09 review 完整响应）属工作区共享数据，不属 owner 个人数据清除范围，owner 清除（§10.8）不删除；其后续删除/脱敏须经独立 ADR 与 PO 审批；M3 快照中的 `review_note` 副本属 owner 的 M3 派生数据，随 owner 的 M3 图一并清除（§10.8），M2 源行与 M2 幂等 ledger 不删除；个人数据导出按 §10.6 范围可包含上述副本，导出副本按导出包生命周期管理，处置导出副本不删除 M2 源行。

## 4. D05-G01 — 数据归属与服务端隔离

### 4.1 归属模型与配置

1. **唯一归属列**：`career_profiles.owner_id VARCHAR(100) NOT NULL`（D01 §5.1/§13）。M1 其余 8 表通过 `revision_id → career_profile_revisions.profile_id → career_profiles.owner_id` 派生作用域；M3 三表通过 `career_profile_revision_id → career_profile_revisions.profile_id → career_profiles.owner_id` 派生作用域；M3 不新增 owner 列。`skill_catalog` 与 M2 表没有 owner 列（工作区共享），D05 不新增列、不创建 owners 表。P1/P2 全部表不获得 owner 列、不改变其查询/权限语义。
2. **配置项（D05-A01）**：`Settings.p3_owner_id: str = "local-workspace"`，环境变量 `P3_OWNER_ID`。加载期校验：必须为 `str`；`len(value)` 1..100；`value.strip() == value`；`value.strip()` 非空；不得含 ASCII 控制字符（`ord(c) < 32` 或 DEL）。非法配置使 Settings 构造失败（fail-closed，应用不启动）；不得用空字符串/默认值回退掩盖非法 env。默认值仅用于本地/测试；**生产部署必须显式设置 `P3_OWNER_ID`，不得依赖 `local-workspace` 默认值**（架构师 G01 实施注意事项；部署清单固定 `P3_OWNER_ID`）。
3. **服务端解析**：`OwnerScope` 值对象在每次请求事务开始时从 `Settings` 读取，不接受请求体、查询参数、路径参数、HTTP 头、cookie 覆盖。所有公开 Pydantic 模型 `extra="forbid"`，永不声明 `owner_id`/`created_by` 字段；任何客户端传入 →422 `validation_error`，不执行写。
4. **不是认证**：owner 只是数据隔离作用域（ADR-P3-005）；服务绑定 127.0.0.1、无登录；不得把 `owner_id` 当账号或对外授权令牌。不得通过错误信息/响应/日志泄露配置值；P3 响应不返回 `owner_id`（D05-A10）。
5. **配置变更语义（必须文档化并测试）**：修改 `P3_OWNER_ID` **不会**迁移/改写既有 M1 行；既有画像仍属旧 owner。新配置作用域看不到旧 owner 的画像/修订/M1 派生记录及由其派生的 M3 分析（404/列表为空）；把配置改回旧值可再次访问。`skill_catalog` 与 M2 映射版本（含其分析引用）为工作区共享，不受 owner 配置变更隐藏；P1/P2 数据不受影响。不得自动回填、不得把旧 owner 数据赋给新 owner、不得用旧 owner 记录“认领”新配置。

### 4.2 端点隔离矩阵（M1/M2/M3 全端点）

| 端点 | 作用域主体 | Repository 过滤/赋权规则 | 跨 owner 行为 |
|---|---|---|---|
| M1-01 POST `/career-profiles` | `career_profiles.owner_id` | INSERT 时服务端写入当前 `OwnerScope.owner_id`；不接受输入 | 不适用 |
| M1-02 GET `/career-profiles` | `career_profiles.owner_id` | `WHERE owner_id = :owner ORDER BY created_at DESC, id DESC` | 仅返回本 owner；不泄露其他记录 |
| M1-03 GET `/career-profiles/{id}` | 同上 | `WHERE id = :id AND owner_id = :owner` | 404 `career_profile_not_found` |
| M1-04 PATCH `/career-profiles/{id}` | 同上 | 先按 `id AND owner_id` 查询并 `SELECT ... FOR UPDATE` 锁定目标行（带 owner 谓词）；锁内状态/归档/版本校验 | 404 `career_profile_not_found`（不加锁他 owner 行） |
| M1-05 POST `/career-profiles/{id}/revisions` | 同上 | 锁 `career_profiles` 行 `WHERE id=:id AND owner_id=:owner FOR UPDATE`；所有子行经该画像修订写入；父版本/引用只允许本请求/本修订；不得引用他 owner 的画像/修订 | 404 `career_profile_not_found` |
| M1-06 GET `/career-profiles/{id}/revisions` | 同上 | 先验证画像属于 owner；修订列表 `JOIN career_profiles ON ... WHERE profile_id=:id AND owner_id=:owner` | 404 `career_profile_not_found` |
| M1-07 GET `/career-profile-revisions/{revision_id}` | 派生 owner | `JOIN career_profiles` 条件 `owner_id=:owner`；子行仅按已授权 revision_id 查询 | 404 `profile_revision_not_found` |
| M1-08 POST `/career-profile-revisions/{revision_id}/confirm` | 派生 owner | 按 `revision JOIN profile` owner 过滤并锁画像行；他 owner 行不锁、不返回存在性 | 404 `profile_revision_not_found` |
| M2-01 GET `/skills` | 工作区共享（无 owner 列） | 无 owner 过滤；不接收/不返回 owner；返回全部匹配状态（默认 active）；P3.0 单用户工作区 | 不适用（无 owner 归属；不得宣称多租户隔离） |
| M2-02 POST `/skills` | 工作区共享 | 服务端写 `origin=user_created`；无 owner 列 | 不适用 |
| M2-03/04/05 PATCH/deprecate/restore `/skills/{id}` | 工作区共享 | 按 skill_id 直接定位；seed 403；无 owner 过滤 | 不适用 |
| M2-06 POST `/jd-analyses/{analysis_id}/skill-mappings` | 工作区共享（P1 分析无 owner） | 验证 P1 分析存在；不按 owner 过滤；不接收 owner | 不适用（P1 无 owner 归属） |
| M2-07 GET `/jd-analyses/{analysis_id}/skill-mappings` | 工作区共享 | 同上 | 不适用 |
| M2-08 GET `/skill-mapping-sets/{set_id}` | 工作区共享 | 按 set_id 定位；无 owner 过滤 | 不适用 |
| M2-09 POST `/skill-mapping-sets/{set_id}/rows/{row_id}/review` | 工作区共享 | 按 set/row 定位并锁定；无 owner 过滤 | 不适用 |
| M2-10 POST `/skill-mapping-sets/{set_id}/confirm` | 工作区共享 | 同上 | 不适用 |
| M3-01 POST `/gap-analyses` | 派生 owner（画像修订） | 先按 `revision JOIN profile WHERE revision_id=:rid AND owner_id=:owner` 定位，缺失/跨 owner →404 `profile_revision_not_found`；锁画像/修订行均带 owner 谓词；JD 分析为 P1 工作区共享资源，验证存在/状态 | 404 `profile_revision_not_found` |
| M3-02 POST `/gap-analyses/{id}/confirm` | 派生 owner | 先按 `gap_analysis JOIN revision JOIN profile WHERE id=:id AND owner_id=:owner` 定位；锁画像/修订均带 owner 谓词；他 owner 分析不锁定 | 404 `gap_analysis_not_found` |
| M3-03 GET `/gap-analyses` | 派生 owner | `SELECT ... FROM gap_analyses g JOIN career_profile_revisions r ... JOIN career_profiles p ... WHERE p.owner_id=:owner`；过滤条件叠加 | 仅本 owner |
| M3-04/05/06/07 GET `/gap-analyses/{id}...` | 派生 owner | 每个查询都以 `JOIN ... owner_id=:owner` 限制；快照/items/recommendations 仅从已授权 analysis 读取 | 404 `gap_analysis_not_found` |

### 4.3 Repository/Service 实现约束

1. M1/M3 Repository 的读原语必须显式接收 `owner_id`（由 Service 从 `OwnerScope` 传入，不提供“无 owner 查询”的公开 Service 方法）；列表查询 SQL 必须包含 owner 条件；详情/写操作先做带 owner 的存在性查询/锁定再返回 404。不得先按 ID 查询完整对象后再在 Python 比较 owner（防侧信道/误用）；统一 404 且消息相同。
2. 对 M1 PATCH/创建修订/确认，锁定语句本身带 `owner_id=:owner`（例如 `SELECT ... FROM career_profiles WHERE id=:id AND owner_id=:owner FOR UPDATE`）；若 0 行 →404，绝不锁定/读取他 owner 记录。M3 的 M1 引用锁（`FOR SHARE`）同样先经 owner 过滤的查询定位，再按已定位 ID 锁。
3. M3 的 P1 `jd_analyses` 与 M2 `jd_skill_mapping_sets` 不加 owner 条件（上游无 owner 列）；其“工作区共享”属性是冻结边界，不得在文档/UI 宣称为多用户隔离。若未来需要 owner 私有映射，须独立 ADR/设计变更。
4. 子行读取必须先验证父画像/修订 owner，再以父 ID 查询（不得提供全局子行按 ID 直查 API）。M3 snapshot 中不含 owner 配置值；`career_profile_revision_id` 本身不泄露 owner。
5. `owner_id` 只在 `career_profiles` 写入/读取参与过滤；任何审计日志不记录其值；错误 details 不含它。
6. P1/P2 端点保持原有行为（不新增 owner 过滤/请求字段/响应字段）；D05 不修改 P2 `created_by` 语义（仍仅为来源审计字段，不作授权）。

### 4.4 G01 验收测试设计（NOT RUN）

| 测试 ID | 类型 | 场景 | 预期 |
|---|---|---|---|
| T-D05-G01-P01 | 正向 | 默认/显式 `P3_OWNER_ID` 创建画像 | 数据库 `owner_id` = 配置值；响应不含 owner_id |
| T-D05-G01-P02 | 正向 | 同 owner 多个 active 画像 | 允许；无 `profile_conflict` |
| T-D05-G01-P03 | 正向 | 两个 owner 配置分别创建画像/修订/分析，切换配置读取 | 各自只见自己的 M1/M3；共享 skills 与 M2 映射仍可见 |
| T-D05-G01-N01 | 反向 | 请求体/查询/头/路径含 `owner_id`/`created_by` 任意 P3 端点 | 422 validation_error，不写库 |
| T-D05-G01-N02 | 反向 | 用 owner A 配置按 ID 读取/修改/确认 owner B 的 M1 画像、修订、M3 分析（GET/PATCH/confirm/items/snapshot） | 全部统一 404 对应资源码；不泄露存在性；不改/不锁 B 数据 |
| T-D05-G01-N03 | 反向 | 列表查询时数据库中混有多 owner 记录 | 仅返回当前 owner 的 M1/M3 项 |
| T-D05-G01-N04 | 反向 | P3 响应全文/错误 details/日志捕获检查 | 不出现 owner_id 配置值、不出现他人数据 |
| T-D05-G01-N05 | 反向 | `P3_OWNER_ID` 为空/纯空白/首尾空白/超 100/含控制字符 | Settings 加载失败；应用不启动 |
| T-D05-G01-N06 | 反向 | M3 请求引用另一 owner 的 `career_profile_revision_id` | 404 profile_revision_not_found；不创建分析 |
| T-D05-G01-N07 | 反向 | M1 子行引用跨修订/跨 owner（构造内部绕过请求或旧数据夹具） | 不可达；若历史脏数据被 Service 读到 fail-closed（见 §7.4） |
| T-D05-G01-N08 | 反向 | 变更 `P3_OWNER_ID` 后读取旧 owner M1/M3 | 新配置下不可见；数据库 owner_id 未迁移；恢复旧配置后可读 |
| T-D05-G01-B01 | 边界 | owner_id 长度 1、100、Unicode 字符（非控制） | 合法值按原样存储；101 字符启动失败 |
| T-D05-G01-B02 | 边界 | 默认值 `local-workspace` 与显式相同/不同值 | 行为符合配置；无隐式回填 |
| T-D05-G01-C01 | 并发 | 不同 owner 同时读取/写各自 M1/M3 | 无跨 owner 可见/阻塞；owner 锁仅锁目标行 |
| T-D05-G01-C02 | 并发 | 配置变更在运行中不发生（启动加载固定）；测试重启切换配置 | 不会动态改变当前作用域；旧数据保留 |

## 5. D05-G02 — M1 / M2 / M3 指纹契约与重算规则

### 5.1 共同规范化算法与实现边界

1. `canonical_json_strict(obj)`（P3 专用；供 M1/M2/M3 业务指纹、子摘要、M3 快照哈希与 `request_hash` 共用）：使用 `json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)` 生成 UTF-8 字节；**不得传入 `default=str` 或任何隐式字符串回退**；`sha256_hex = SHA-256(bytes).hexdigest()`（小写 64 位 hex）。输入必须是严格 JSON 类型树：`dict`（键必须为 `str`）、`list`、`str`、`int`（`bool` 作为布尔，不得当作整数混用）、`bool`、`None`；`float` 一律拒绝（含有限浮点、NaN、Infinity）；数组/对象内不得出现任何未授权类型。序列化前由共享 `validate_json_tree` 递归校验，遇到未授权类型立即抛 `SerializationError`（fail-closed：不生成哈希、不落库、不写 ledger；端点映射为 500 `internal_error`，M2/M3 完整性路径按其错误映射），绝不让错误输入得到合法 SHA-256 指纹。实现为单一共享纯函数；M1/M2/M3 指纹、子摘要、`request_hash` 复用同一 canonical 实现。
2. **显式投影与类型白名单**：所有进入指纹/哈希的对象必须由已持久化或事务内最终逻辑值显式构建（字段白名单投影），禁止 `json.dumps(row.__dict__)` 或依赖 ORM 列顺序/DB 返回顺序；允许的转换仅有：UUID → 小写标准字符串；业务 DATE → `YYYY-MM-DD` 字符串或 null；精度/枚举 → 字符串值；JSONB → 经 `validate_json_tree` 校验的 JSON 值（对象/数组/字符串/整数/布尔/null）；TIMESTAMPTZ 不进入业务指纹（除本文件明确列入的快照审计字段不进入指纹）。`datetime`、未投影 `date`、`UUID` 实例、`Decimal`、`bytes`、`set`、自定义对象、枚举实例等任何未列入转换白名单的运行时类型必须直接拒绝，禁止 `str()`/`repr()` 隐式转换；业务模型中不得存在浮点字段，若从内存投影/历史脏数据读到浮点（含 NaN/Infinity）同样拒绝；不得使用本地时区时间。`request_hash` 的 `body` 边界另见 §6.4：仅接受 Pydantic `model_dump(mode="json")` 产出的纯 JSON 类型。
3. **P1/P2 行为隔离**：P1/P2 已冻结的既有 canonical/`request_hash` 序列化行为（含其历史 `default=str` 行为）不得被 `canonical_json_strict` 修改或替换；P3 使用独立 strict helper，不复用/不改动 P1/P2 helper；P1/P2 端点回归必须保持原样（T-D05-G04-I02、T-D05-G03-I01）。
4. 列表排序：使用各指纹定义中明确的排序键；字符串比较按 Python Unicode 码点序（与 canonical 一致），不依赖数据库 collation、locale 或 `NULLS` 默认；`NULL` 在排序键中显式映射为 `""`/专用排序元组，规则在各定义中写明。
5. 内存中的 `row` 对象与最终 INSERT 的列必须一一对应且在 `session.flush()` 前构建完整字典；计算后与持久化列比较；`UPDATE` 不改写 M1/M3 内容指纹；M2 仅在行审核变更后重算 `content_fingerprint`。
6. 指纹校验失败的处理：M1 创建事务内自检失败 → 事务回滚 + 500 `internal_error`（绝不写入与指纹不一致的行）；M2 生成/审核后重算与写入值不一致 → 回滚 + 422 `mapping_integrity_error`；M2 确认时持久化 `content_fingerprint` 与重算不一致 → 409 `version_conflict`（D02 冻结）；M3 从快照重算与存储不一致/子摘要异常 → 422 `analysis_integrity_error`。不得返回部分成功或静默重算覆盖存储值。
7. **调用点唯一性（R1.2 / G02 / R12-02）**：全文所有 P3 哈希/指纹/子摘要/目录快照哈希/`request_hash` 调用点必须且只能调用 `canonical_json_strict`：M1 `content_fingerprint`；M2 `catalog_snapshot_hash`（§5.3 第 2 条改为 `sha256_hex(canonical_json_strict(catalog_snapshot_json))`）、`input_fingerprint`、`content_fingerprint`；M3 `input_fingerprint` 与 5 个子摘要（§5.4 第 4 条）；公开写端点 `request_hash`（§6.4）；内部种子导入 `skills.seed_import` 的 `request_hash`（§10.4 改为 `SHA-256(canonical_json_strict(包对象，skills 按 skill_key 排序))`）。P3 范围内不得出现未限定 strict 的 `canonical_json(` 调用；P1/P2 已冻结 helper 保持原名原行为，不受影响。实现验收见 T-D05-G02-P07。

### 5.2 M1 `content_fingerprint`（D01 §9.1 精确化）

`m1.revision.v1` 指纹对象（键集合固定，全部字段显式包含 null）：
```json
{
  "schema_version": "1.0",
  "profile_id": "<uuid>",
  "version": 1,
  "parent_revision_id": "<uuid|null>",
  "headline": "<str|null>",
  "summary": "<str|null>",
  "education_records": [{"id":"<uuid>","institution":"...","degree":null,"field_of_study":null,"start_date":"YYYY-MM-DD|null","start_date_precision":"day|month|null","end_date":"YYYY-MM-DD|null","end_date_precision":"day|month|null","is_current":false,"description":null,"highlights_json":[],"sort_order":0}],
  "work_experience_records": [{"id":"<uuid>","organization":"...","role_title":"...","employment_type":null,"start_date":null,"start_date_precision":null,"end_date":null,"end_date_precision":null,"is_current":false,"description":null,"highlights_json":[],"sort_order":0}],
  "career_goals": [{"id":"<uuid>","title":"...","target_role":null,"target_industry":null,"description":null,"target_date":null,"target_date_precision":null,"target_job_id":null,"sort_order":0}],
  "profile_skills": [{"id":"<uuid>","skill_id":"<uuid>","self_assessed_theory_level":null,"self_assessed_practice_level":null,"declaration_note":null}],
  "skill_assessments": [{"id":"<uuid>","profile_skill_id":"<uuid>","assessment_origin":"self_declared","rule_version":null,"assessed_theory_level":null,"assessed_practice_level":null,"summary":null}],
  "career_skill_evidence": [{"id":"<uuid>","profile_skill_id":"<uuid>","assessment_id":null,"evidence_kind":"...","education_record_id":null,"work_experience_record_id":null,"engineering_evidence_id":null,"project_contribution_id":null,"source_reference":null,"note":null,"support_role":"supporting"}]
}
```
- 子数组排序（与 D01 §9.1 完全一致）：`education_records`/`work_experience_records`/`career_goals` 按 `(sort_order, id)` 升序；`profile_skills` 按 `skill_id` 升序（同修订唯一）；`skill_assessments` 按 `(profile_skill_id, assessment_origin, id)` 升序；`career_skill_evidence` 按 `(profile_skill_id, assessment_id or "", evidence_kind, id)` 升序。
- `highlights_json` 是 JSON 数组原值（输入 `highlights` 经映射）；不把数组转字符串。显式 null 保留。
- **不进入**：`created_at`/`updated_at`/`confirmed_at`、`change_summary`、`status`、`confirmed_at`、catalog 行内容、P2 当前状态、JD/分析/映射/规则、owner_id、幂等键/request_hash。
- 计算/重算时机：创建修订事务内、全部子行与 `skill_assessments`（含 `rule_based`）内存生成之后、INSERT 前计算；写入后读取单行校验列值。确认/被替代不重算、不改写指纹；读取详情不重算写回；内部校验/测试可按持久化行重算比较（不一致视为数据完整性故障，只读请求返回 500 `internal_error`，不修复）。
- 首次生成规则导致 M1 指纹包含 `skill_assessments`（含 `rule_based` 的 `rule_version`）与所有子行 `id`；因此相同逻辑输入的新修订因新行 UUID 与新版本号而指纹不同（符合 D01 内容+身份快照语义）；相同修订重复读取指纹恒等。

### 5.3 M2 三个指纹（D02 §5.3/§5.4 精确重述与重算规则）

1. `catalog_snapshot_json`（`m2.catalog_snapshot.v1`）：生成事务内获取目录 advisory lock 后，读取当前 `skill_catalog.status='active'` 全部行，按 `(skill_key ASC, id ASC)` 排序，字段 `id,skill_key,name,aliases`（展示原文顺序、去重后）、`aliases_normalized`（`normalize_text` 后去重升序）、`category,origin,taxonomy_version,status`；固定对象 `{"schema_version":"m2.catalog_snapshot.v1","taxonomy_version":"1.0","skills":[...]}`；不含 `description`、时间戳。原样存 `catalog_snapshot_json`，不可变。
2. `catalog_snapshot_hash = sha256_hex(canonical_json_strict(catalog_snapshot_json))`（R1.2 / R12-02 统一 strict helper，§5.1 第 7 条）；生成时计算；确认时重新按当前 active 目录构建同结构快照并计算哈希与存储哈希比较（不一致 →409 `catalog_snapshot_stale`）；同时校验存储 `catalog_snapshot_json` 自身哈希 = 存储哈希（否则 422 `mapping_integrity_error`）。
3. `mapping.input_fingerprint`（`m2.input.v1`）：对象与 D02 §5.3 第 2 段完全一致，字段 `schema_version,analysis_id,job_revision_id,job_revision_version,job_revision_content_hash,analysis_version,analysis_schema_version,analysis_taxonomy_version,requirements[{id,capability_key,name,category,description,technologies,requirement_type,requirement_type_source,importance,source_type,reasoning_summary,sort_order}],requirements_sorted_by:["sort_order","capability_key","id"],catalog_snapshot_hash,catalog_snapshot_schema_version,mapping_rule_version,skill_taxonomy_version`。生成时从事务内读取的 P1 分析/requirements 与目录快照构建；不包含目录 `description`/时间戳/行 UUID。
4. `mapping.content_fingerprint`（`m2.mapping_set.v1`）：对象与 D02 §5.3 第 3 段完全一致，含 `schema_version,analysis_id,job_revision_id,version,mapping_rule_version,taxonomy_version,catalog_snapshot_hash,input_fingerprint,requirement_count,rows[],rows_sorted_by:["requirement_id","skill_id"]`；rows 字段 `requirement_id,skill_id,mapping_status,match_method,confidence,review_status,taxonomy_version,mapping_rule_version,candidates_json,match_basis_json,review_note`，不含行 UUID；`skill_id IS NULL` 排序用 `""`；行内 `match_basis_json` 键排序、`candidates_json` 保持 `(skill_key,id)` 原始排序。`version` 保留在指纹输入中（D02/R8）。
5. 重算时机：
   - 生成：读取/校验分析 → 构建目录快照 → 计算 `catalog_snapshot_hash` + `input_fingerprint` → 生成行 → 计算 `content_fingerprint` → 插入 set/rows；写入后事务内重算校验；一致才提交。失败全部回滚（无部分行、无幂等记录）。
   - review：行变更（插入/更新/删除行、重算 review 状态）后、写回前重算 `content_fingerprint`；同时确认 `catalog_snapshot_hash`/`input_fingerprint`/目录快照未改变（本操作不改它们）；不一致 →422 `mapping_integrity_error` 回滚。
   - confirm：先校验目录快照 JSON 哈希与当前目录新鲜度，确认前重算 `content_fingerprint` 与持久化值比较（不一致 →409 `version_conflict`，按 D02 确认顺序）；确认状态流转不改变行内容/指纹（`catalog_snapshot_json`/行/指纹保持）。
   - 读取：不重算写回；可提供内部校验/测试按需重算（不改变响应语义）。
6. M2 只消费/复制，不重定义 M1/M3 指纹；`input_fingerprint` 与 `content_fingerprint` 均不得用 M1 `content_fingerprint` 代替。

### 5.4 M3 `input_snapshot_json` 与 `input_fingerprint`（D03 §4.4/§5 精确重述）

1. `input_snapshot_json` 必须严格为 D03 §4.4 的 `m3.input_snapshot.v1` 完整对象，固定键集合、拒绝多余键；字段：`schema_version,gap_consumer_version,rule_version,career_profile{career_profile_revision_id,profile_id,revision_version,content_fingerprint,m1_schema_version,reference_kind},jd{...requirements[],requirements_sorted_by,requirements_evidence_sorted_by},mapping{mapping_set_id,mapping_set_version,mapping_set_status,mapping_content_fingerprint,mapping_rule_version,skill_taxonomy_version,catalog_snapshot_hash,catalog_snapshot_schema_version,catalog_snapshot_ref,catalog_skills_consumed[],requirements_resolution[],rejected_candidates[],requirements_resolution_sorted_by,rejected_candidates_sorted_by},p2_reference_states[],date_context[]`。具体字段与排序严格引用 D03 §4.4；M3 不增删字段。
2. 生成时在持有 §6.1 锁后：按 owner 过滤定位 M1 修订并读取不可变内容/修订指纹；读取 P1 `jd_analyses` + `requirements` + `requirement_evidence` 并按 D03 排序；读取 active 映射版本及其 `catalog_snapshot_json`（只读复制 `catalog_skills_consumed`）；按 D02 §4.4 计算 `requirements_resolution[]`/`rejected_candidates[]`（共用 M2 只读聚合器，不写 M2）；按 D01 §6.4/§6.5 从当前 P2 对象派生 `p2_reference_states[]`（全部 `career_skill_evidence` 行，非 P2 证据的 P2 字段为 null；`project_contribution` 的语义按 D01 §6.3/§6.5.1）；从 M1 修订计算 `date_context[]`（教育/工作/目标全部记录、四状态/原因按 D01 §10；目标顺序状态/null）。
3. `fingerprint_object` 严格为 D03 §5.2 `m3.input.v1`：`schema_version,gap_consumer_version,rule_version,career_profile{career_profile_revision_id,profile_id,revision_version,content_fingerprint,m1_schema_version},jd{job_revision_id,job_revision_version,job_revision_content_hash,jd_analysis_id,jd_analysis_version,jd_analysis_schema_version,jd_analysis_taxonomy_version,jd_analysis_content_digest},mapping{mapping_set_id,mapping_set_version,mapping_set_status,mapping_content_fingerprint,mapping_rule_version,skill_taxonomy_version,catalog_snapshot_hash,catalog_snapshot_schema_version,catalog_skills_consumed_digest,requirements_resolution_digest,rejected_candidates_digest},p2_reference_states[],p2_reference_states_sorted_by:["profile_skill_id","evidence_kind","career_skill_evidence_id"],date_context_digest`。`mapping` 不含 `catalog_snapshot_ref`/完整数组（由 digest 代表）；`career_profile`/`jd` 按上述字段白名单（不含 `reference_kind`）；`p2_reference_states` 按 D03 字段。
4. 子摘要（全部 `canonical_json_strict` + SHA-256；R1.2 / R12-02 统一，§5.1 第 7 条）：`jd_analysis_content_digest` 输入对象按 D03 §5.3；`catalog_skills_consumed_digest = hash(catalog_skills_consumed[])`；`requirements_resolution_digest = hash(requirements_resolution[])`；`rejected_candidates_digest = hash(每条删除 reviewed_at 后的 rejected_candidates[] 数组，顺序不变，保留完整 candidates_json/match_basis_json/review_note)`；`date_context_digest = hash(date_context[])`。不进入指纹的字段严格按 D03 §5.4（行 UUID、时间戳、owner 配置、当前目录 description/时间、D04 文案、reviewed_at 等）。
5. 生成时由内存快照投影计算 `input_fingerprint`；写入前再重算自检；持久化列与快照一致。确认时：从 `input_snapshot_json` 重算完整 `input_fingerprint` 与存储列比较（不一致 →422 `analysis_integrity_error`）；按 §6.5 顺序校验当前输入状态/相关性；不将当前目录/P2 内容写回快照或改指纹。`summary_json`/items/recommendations 的生成必须使用同一内存快照与 `rule_version`，不得在生成/保存之间重新查库导致快照与结果不一致。
6. 禁止复用 M1 指纹：M3 `input_fingerprint` 必须由 `m3.input.v1` 完整对象计算，即使输入相同也不得等于/直接填充 M1 `content_fingerprint`；测试 T-D05-G02-N06 校验字段与算法独立。

### 5.5 三模块指纹重算对照表

| 模块/指纹 | 写入/生成时 | 审核/状态流转时 | 确认时 | 读取时 | 不一致处理 |
|---|---|---|---|---|---|
| M1 `content_fingerprint` | 创建修订：全部子行（含 rule_based）确定后计算并写列 | 确认/替代不变 | 不重算（不提供重算接口；内部校验按需） | 不写回 | 创建自检失败 500 回滚；读取验算失败 500 `internal_error` |
| M2 `catalog_snapshot_hash` | 生成时计算并固化 | review 不变 | 重算当前目录快照哈希与存储比较 + 存储 JSON hash 自检 | 不重算 | 确认目录变 409 `catalog_snapshot_stale`；JSON 自检失败 422 `mapping_integrity_error` |
| M2 `input_fingerprint` | 生成时计算 | review 不变 | 不重新以当前目录/分析重算作为确认门槛（分析/目录快照不可变；完整性由存储行/哈希校验） | 不重算 | 生成自检失败 422 回滚 |
| M2 `content_fingerprint` | 生成时计算 | review 后重算写回；写回后自检 | 重算与存储比较 | 不重算 | review 自检失败 422 回滚；确认不一致 409 `version_conflict` |
| M3 `input_fingerprint` | 生成时计算并写列 | 不适用（draft 仅状态/新版本） | 从快照重算与存储比较 | 不重算 | 确认不一致 422 `analysis_integrity_error` |

### 5.6 G02 验收测试设计（NOT RUN）

| 测试 ID | 类型 | 场景 | 预期 |
|---|---|---|---|
| T-D05-G02-P01 | 正向 | 相同落库内容的 M1 修订内存投影重复计算 | `content_fingerprint` 完全相同；SHA-256 64 位小写 |
| T-D05-G02-P02 | 正向 | M2 同 confirmed 分析/同 active 目录重复生成（两次版本） | `catalog_snapshot_hash`、`input_fingerprint` 相同；内容逻辑行相同；`version` 不同使 `content_fingerprint` 不同 |
| T-D05-G02-P03 | 正向 | M3 同输入两次生成（不同 scope 版本） | 两 `input_fingerprint` 相同；items 结论逐项相同（除行 UUID/版本/时间） |
| T-D05-G02-P04 | 正向 | M3 快照确认重算 | 与存储 `input_fingerprint` 相同 |
| T-D05-G02-P05 | 正向 | M1 创建包含 rule_based/self_declared/various evidence | 指纹子行含全部评估行；同数据二次读详情指纹不变 |
| T-D05-G02-P06 | 正向 | 允许的显式投影（UUID→小写串、业务 DATE→YYYY-MM-DD、JSONB→JSON 值、null/Unicode/emoji）经 `canonical_json_strict` 计算 M1/M2/M3 指纹与子摘要 | 与 §5.2–§5.4 冻结对象一致；重复计算/进程重启后字节与 64 位 hex 完全稳定；不采用旧 `default=str` 行为（旧行为仅 P1/P2 保留） |
| T-D05-G02-P07 | 正向 | 调用点一致性静态/单元检查（R1.2 / R12-02）：M1 `content_fingerprint`、M2 `catalog_snapshot_hash`/`input_fingerprint`/`content_fingerprint`、M3 `input_fingerprint` 与 5 个子摘要、所有公开写端点 `request_hash`、内部种子导入 `skills.seed_import` `request_hash` | 全部调用同一 `canonical_json_strict`；P3 代码/设计无未限定 `canonical_json(` 调用点；同输入字节稳定；种子导入同 seed_version 同 hash 重放、不同 hash 422/409 冲突；未授权类型 → `SerializationError` fail-closed（不导入/不写 ledger）；P1/P2 既有 helper 行为不变 |
| T-D05-G02-N01 | 反向 | 分别改动 M1 headline/summary/子行任一字段/排序键/日期精度 | `content_fingerprint` 必须不同 |
| T-D05-G02-N02 | 反向 | 改动 `change_summary`/时间戳/owner_id/catalog 名称/P2 当前状态 | M1 `content_fingerprint` 不变 |
| T-D05-G02-N03 | 反向 | 修改 M2 目录 description（name/category/aliases/status 不变） | M2 `catalog_snapshot_hash`/`input_fingerprint`/`content_fingerprint` 不变（R10） |
| T-D05-G02-N04 | 反向 | 分别改 M2 行 `review_note`、`candidates_json`、`match_basis_json`、`reviewed_at` | 前三者（及逻辑行）改变 `content_fingerprint`；仅 `reviewed_at` 改变不进入任何指纹/不使内容指纹变化（按 D02 指纹字段不含 reviewed_at；行变更触发重算但值应同） |
| T-D05-G02-N05 | 反向 | 构造 M3 快照字段变化（profile 指纹、JD 内容摘要、mapping 内容指纹、catalog hash、P2 状态任一轴、日期状态、需求/有效映射、rejected 历史、rule_version） | `input_fingerprint` 必须不同；`rejected_candidates` 仅 `reviewed_at` 变化时 `rejected_candidates_digest` 不需变化但快照保留该字段 |
| T-D05-G02-N06 | 反向 | 尝试用 M1 `content_fingerprint` 填 M3 `input_fingerprint` | 校验不通过（`analysis_integrity_error`/测试断言不等）；实现不提供此捷径 |
| T-D05-G02-N07 | 反向 | M3 快照 JSONB 被篡改任一字段/删除多余键/改数组顺序 | 确认快照结构校验/重算失败 →422 `analysis_integrity_error`；不切换状态 |
| T-D05-G02-N08 | 反向 | M2 confirm 前篡改存储行或 `content_fingerprint` | 重算不一致 →409 `version_conflict`（或完整性失败按 §6.5 对应优先项） |
| T-D05-G02-N09 | 反向 | 未投影的 `datetime`/`date`/`UUID` 实例或自定义对象直接进入 M1/M2/M3 指纹对象/子摘要或 `request_hash` 输入 | strict helper 递归类型校验抛 `SerializationError`，不生成任何 SHA-256、不落库、不写 ledger（fail-closed）；仅显式投影后的字符串/JSON 类型被接受 |
| T-D05-G02-N10 | 反向 | `Decimal`/`bytes`/`set`/`tuple`/未知对象/有限浮点进入业务指纹或 `request_hash`（防御性夹具） | 全部拒绝（`allow_nan=False` 且严格类型白名单）；不存在 `default=str` 隐式回退；拒绝路径无部分写、无错误报告含原文 |
| T-D05-G02-B01 | 边界 | 空列表/全 null/显式 null/Unicode/emoji/长文本（≤字段上限）进入 M1/M3 指纹 | canonical 稳定、UTF-8 字节正确、显式 null 保留、无平台编码差异 |
| T-D05-G02-B02 | 边界 | `skill_id IS NULL` 的 M2 行排序在 `content_fingerprint` 中 | 空串排序在前；同需求最多一条 NULL 行；指纹稳定 |
| T-D05-G02-B03 | 边界 | 浮点/NaN/Infinity 进入哈希对象（防御性夹具） | 实现拒绝（allow_nan=False/类型校验），不生成不可复现哈希 |
| T-D05-G02-B04 | 边界 | `request_hash` JSON 输入边界：合法请求经 `model_dump(mode="json")`（UUID/枚举/datetime 显式转换、无浮点）计算 hash；注入非 JSON 类型（未投影 UUID/datetime/Decimal/自定义对象） | 合法请求 hash 稳定且与业务指纹 helper 共用 strict canonical；非法类型在哈希前拒绝（不进入业务、不写 ledger）；P1/P2 既有 request_hash 行为不受影响（T-D05-G03-I01 回归） |
| T-D05-G02-C01 | 并发 | 同 key/不同 key 并发生成/确认 | 指纹只在胜者事务落库；败者重放/冲突/状态冲突，不留半成品或错误指纹 |
| T-D05-G02-I01 | 集成 | M1→M2→M3 全链路用同一合成数据多次重放 | 各阶段指纹职责隔离；历史读取指纹恒等；目录/P2 变化不导致失败 |

## 6. D05-G03 — 归档门控、事务、锁顺序、幂等与并发

### 6.1 全局锁顺序（P1/P2 不改，P3 新增部分唯一规范）

1. **隔离级别**：`READ COMMITTED` + 显式行锁 + 唯一约束兜底；不使用 `REPEATABLE READ` 依赖跨语句快照；所有跨表一致性读取必须在同一事务、持所需锁后完成。
2. **全局锁序（部分序，所有 P3 写事务必须按此获取；不得逆序）**：
```
pg_advisory_xact_lock(hashtext('skill_catalog_governance'))   # 目录/M2/M3 写；M1 写不获取 advisory
  → career_profiles 行锁（M1 写 FOR UPDATE；M3 FOR SHARE；M2 不获取）
  → career_profile_revisions 行锁（M1 confirm FOR UPDATE；M3 FOR SHARE；M1 create 经 profile 锁串行化）
  → skill_catalog 行锁（仅 M2 目录写目标行 FOR UPDATE；M1-05 创建修订引用行 FOR SHARE：去重 skill_id 按 id ASC；M2 映射/M3 只读快照读取不取行锁）
  → jd_analyses 行锁（M2 FOR UPDATE；M3 FOR SHARE）
  → jd_skill_mapping_sets 行锁（M2/M3：同一 analysis_id 全部版本，version ASC；M2 FOR UPDATE，M3 FOR SHARE）
  → jd_requirement_skill_mappings 行锁（仅 M2 写：该 analysis_id 全部映射行，按 requirement_id, skill_id NULLS FIRST, id）
  → gap_analyses 行锁（仅 M3：目标作用域全部版本，version ASC，FOR UPDATE）
  → 当前 P2 引用对象状态读取 / 目录快照读取（在已持锁事务内完成）
```
3. **分模块路径**：
   - **目录写（skills create/update/deprecate/restore、Seed 导入）**：advisory → 锁目标 `skill_catalog` 行 FOR UPDATE（update/deprecate/restore 单行，先锁后校验；Seed 导入在 advisory 内新增或按 id ASC 锁定既有行）→ 读全目录/字段与全局 token 校验/写 → 提交；不获取画像/分析/映射锁。`skills create` 仅 INSERT（无需行锁）。
   - **M2 generate/review/confirm**：advisory → `jd_analyses` FOR UPDATE → 所有 `jd_skill_mapping_sets`（version ASC）FOR UPDATE → 该分析全部 `jd_requirement_skill_mappings` 行 FOR UPDATE（按 `requirement_id, skill_id NULLS FIRST, id`）→ 校验/写 → 提交。
   - **M3 generate/confirm**：advisory → `career_profiles` 目标行 FOR SHARE（带 owner 条件）→ `career_profile_revisions` 目标修订行 FOR SHARE（按 id ASC；锁定范围至少为目标修订，若需校验旧 confirmed 则同序）→ `jd_analyses` 目标行 FOR SHARE → 该分析全部 `jd_skill_mapping_sets` FOR SHARE（version ASC）→ 该 `(career_profile_revision_id, jd_analysis_id)` 作用域全部 `gap_analyses` FOR UPDATE（version ASC）→ 读取 P2（单条一致 SELECT，不取 P2 行锁）/目录 → 校验/写 → 提交。
   - **M1**：创建画像无行锁（幂等唯一约束兜底）；PATCH/确认：`career_profiles` FOR UPDATE（先锁画像）→（confirm 时）当前 draft 目标修订与旧 confirmed 修订按 `id ASC` FOR UPDATE → 校验/写 → 提交。**M1-05 创建修订（R1.1/G03 修正）**：`career_profiles` FOR UPDATE（owner 过滤）→ 锁内幂等复核 → 领域 payload/跨修订引用校验（CR-01～CR-14 非目录状态部分）→ 父版本选择与校验 → **按 `profile_skills[].skill_id` 去重、`id ASC` 对 `skill_catalog` 行执行 `SELECT ... FOR SHARE`，锁内校验存在/active（目录状态门控）** → 归档门控 → version/draft supersede/插入/指纹 → 提交。M1 不获取 advisory 锁；父版本选定/旧 draft supersede 在画像行锁内完成。**禁止仅用普通 SELECT 校验技能状态**（会漏掉与 M2 目录写的并发竞态）。
   - **GET**：不加锁、不写、不获取 advisory；`freshness` 仍为只读派生，不加锁。
4. **跨模块无逆序环说明（R1.1 含 skill_catalog 行锁）**：M1 在 profile 锁后取 `skill_catalog` 引用行 FOR SHARE（按 id ASC）；M3 先 advisory→profile FOR SHARE→revisions FOR SHARE→jd/mapping sets/gap（不取 skill_catalog 行锁，只做单条一致读取/快照）；M2 在 advisory→jd→mapping sets→rows（跳过 profile/revisions/gap；映射生成/确认只读目录快照，不取 catalog 行锁）；目录写 advisory→目标 `skill_catalog` 行 FOR UPDATE（跳过 profile/revision/jd）。不存在持有 `jd_analyses`/mapping/gap 锁后反向申请 profile/revision/advisory 的路径，也不存在目录写持有 skill 行后等待 profile 的路径。M1-05 与 M2 目录写的竞争只发生在同一 skill_catalog 行上：M2 目录先提交废弃 → M1 的 FOR SHARE 读到 deprecated 并 422 `skill_deprecated`；M1 先持 FOR SHARE → M2 的 UPDATE 等待 M1 提交后才废弃；无死锁。读取 P2 的状态查询在最后（不获取 P2 行锁；使用单条 SELECT 获取一致视图，不对 P2 写）；其线性化时点见 §6.5.4/§6.5.5。
5. **advisory 锁获取必须早于任何表行锁**，并在锁内重新查询幂等记录（§6.3）。M1 无 advisory；M1 的幂等锁内复核发生在取得画像行锁之后、任何领域校验/写入之前（M1-05 在获取 skill_catalog 行锁之前完成复核，重放/冲突不取技能锁）。
6. **锁内校验/失败回滚**：任何校验失败抛出 `AppError` → 外层事务回滚（释放锁）；不得捕获错误后继续写/提交。成功响应与 `idempotency_records` 在同一事务提交。
7. **唯一约束兜底**：`uq_idempotency_operation_key`、`uq_career_profiles...`（如 relevant）、`uq_career_profile_revisions_profile_version`、`uq_career_profile_revisions_active_draft`、`uq_career_profile_revisions_active_confirmed`、`uq_profile_skills_revision_skill`、`uq_skill_assessments_skill_origin`、`uq_skill_catalog_skill_key`、`uq_jd_skill_mapping_sets_analysis_version`、`uq_jd_skill_mapping_sets_active_per_analysis`、`uq_jd_skill_mapping_sets_draft_per_analysis`、`uq_jd_req_skill_map_set_req_skill`、`uq_jd_req_skill_map_set_req_unresolved`、`uq_gap_analyses_scope_version`、`uq_gap_analyses_active_draft`、`uq_gap_analyses_active_confirmed`、`uq_gap_analysis_items_analysis_req_skill`、`uq_gap_analysis_items_analysis_req_unresolved`、`uq_gap_recommendations_analysis_item`；所有唯一冲突由 Service 捕获映射为已定义 4xx（或幂等重放），不暴露 500。

### 6.2 归档/状态写入门控

| 模块/操作 | active 状态 | archived 状态 | 幂等重放 / 冲突 |
|---|---|---|---|
| M1 GET 画像/修订/列表 | 允许 | 允许（历史只读） | 不适用 |
| M1 PATCH 画像 title | 允许（expected_updated_at 匹配） | 409 `profile_archived` | 已存成功记录重放优先于归档门控 |
| M1 PATCH 归档 `status=archived` | 允许（刷新 updated_at） | 409 `profile_archived`（再归档不是纯重激活） | 同上 |
| M1 PATCH 纯重激活（仅 `status=active` + `expected_updated_at`） | 不适用（active 时 status=active 为空操作/允许，不构成重激活分支） | 允许 200，恢复 active | 同上；同 owner 可多个 active，无 `profile_conflict` |
| M1 PATCH archived 空业务/其他字段 | 不适用 | 409 `profile_archived` | 同上 |
| M1 创建修订 | 允许（字段/引用/目录校验优先于归档门控，D01 顺序） | 409 `profile_archived`（已存在的 draft 仍保留但不可确认） | 同上 |
| M1 确认修订 | 允许（目标须 draft） | 先做目标状态校验（非 draft →409 `invalid_state_transition`）；目标 draft →409 `profile_archived` | 同上 |
| M3 生成分析 | 允许（其他输入校验见 §6.5） | 409 `profile_archived` | 同上；画像 archived 后历史 confirmed/superseded 仍可 GET/复现 |
| M3 确认分析 | 允许（目标须 draft） | 目标非 draft →409 `invalid_state_transition`；目标 draft →409 `profile_archived`（按 D03 §8.2 步骤 5 顺序） | 同上 |
| M3 GET 列表/详情/items/快照 | 允许 | 允许（历史只读；不因归档隐藏历史） | 不适用 |
| M2 目录/映射 | P2 无画像归档门控；按 M2 状态机/目录门控 | 不适用（M2 表无 archived 状态；映射 active/draft/superseded 由自身状态校验） | 同 M2 D02 |

- 门控与写入同一事务、持行锁串行化：先归档后新写 →409；先写后归档 →写成功且随后归档生效。
- 幂等重放优先：已存在同 `(operation,key)` 且 `request_hash` 相同 →直接返回原存储成功响应（即使画像已归档/映射已被替代/目录已变/P2 状态已变）；不同 hash →409 `idempotency_conflict`，不进入领域/归档门控。
- 归档状态本身通过 `career_profiles` 行锁读取；不在锁外读取后做写决策。

### 6.3 P3 幂等 operation 白名单（追加，不改 P1/P2 原有项）

| operation 存储键（含 ID 作用域） | 方法/端点 | `resource_type` / `resource_id` | 成功状态 | 幂等 `response_json`（摘要 DTO；M2-02～M2-05 为 `SkillMutationSummary`，与首次响应一致；**唯一例外：M2-09 review 存完整 `{rows, summary}`**，R1.3，见 §6.6） |
|---|---|---|---|---|
| `career_profiles:create` | M1-01 | `career_profile` / 新画像 id | 201 | ProfileSummary |
| `career_profiles.update:{profile_id}` | M1-04 | `career_profile` / profile_id | 200 | ProfileSummary |
| `career_profiles.revisions.create:{profile_id}` | M1-05 | `profile_revision` / 新 revision id | 201 | RevisionSummary |
| `career_profiles.revisions.confirm:{revision_id}` | M1-08 | `profile_revision` / revision_id | 200 | RevisionSummary |
| `skills:create` | M2-02 | `skill` / 新 skill id | 201 | `SkillMutationSummary`（R1.3：`id, skill_key, origin, status, updated_at`；不含 `description`/`aliases`/`category`/`name`/`taxonomy_version`） |
| `skills.update:{skill_id}` | M2-03 | `skill` / skill_id | 200 | `SkillMutationSummary`（与首次响应、重放一致） |
| `skills.deprecate:{skill_id}` | M2-04 | `skill` / skill_id | 200 | `SkillMutationSummary`（与首次响应、重放一致） |
| `skills.restore:{skill_id}` | M2-05 | `skill` / skill_id | 200 | `SkillMutationSummary`（与首次响应、重放一致） |
| `skill_mappings.generate:{analysis_id}` | M2-06 | `skill_mapping_set` / 新 set id | 201 | MappingSetSummary（无原始 JD 正文） |
| `skill_mappings.review:{set_id}:{row_id}` | M2-09 | `skill_mapping_set` / set_id | 200 | **D05-A12 唯一例外（R1.3）**：按 D02-R1.4 §6.1 冻结契约原样存储完整 `{rows, summary}`（rows 含 `review_note`/`candidates`/`match_basis`），重放逐字段等价；不存原始 JD/简历/证据正文；其余写端点（含 M2-02～M2-05）ledger 仅存摘要 DTO |
| `skill_mappings.confirm:{set_id}` | M2-10 | `skill_mapping_set` / set_id | 200 | MappingSetSummary |
| `gap_analyses:create` | M3-01 | `gap_analysis` / 新 analysis id | 201 | M3 摘要 DTO（summary 计数） |
| `gap_analyses.confirm:{gap_analysis_id}` | M3-02 | `gap_analysis` / gap_analysis_id | 200 | M3 摘要 DTO（无快照/items 正文） |

- 实现：在 `repositories/idempotency.py` 追加 P3 collection/scoped 白名单与 P3 formatter；P1/P2 已有常量和 `normalize_operation` 对 P1/P2 输入的行为逐字保留。`skill_mappings.review:{set_id}:{row_id}` 是 P3 唯一双 ID 作用域，存储键由 P3 helper 显式格式化；其余单 ID 沿用 `<operation>:{id}`。
- `resource_type` 字符串均在 `idempotency_records.resource_type VARCHAR(50)` 内；`idempotency_key` 沿用 1..128，不新增列/表。`response_json` 不存简历/JD/证据原文、不存快照/items 正文；P3 写响应除 M2-09 review 的完整 `{rows, summary}` 外均为摘要 DTO；**M2-02～M2-05 的 ledger `response_json` 与首次 HTTP 成功响应、同 key 重放均为同一 `SkillMutationSummary`（`id, skill_key, origin, status, updated_at`），不保存完整 Skill 目录详情（R1.3 / R13-01）**；唯一例外见 §3.6/§6.6。
- 幂等 ledger 记录与业务写**同事务**：业务校验/冲突/DB 失败 → 整事务回滚，不写成功记录，允许同 key 重试；业务成功但提交失败 → 整体回滚（客户端可重试，可能重新执行）。

### 6.4 请求哈希（P3 精确化）

- 公式：`request_hash = sha256_hex(canonical_json_strict(payload))`（§5.1 P3 严格 canonical；**无 `default=str`、无隐式类型转换、拒绝浮点/NaN/Infinity**）；payload 由 `method`、`operation`（含作用域的存储键）、`path_params`（UUID 转小写字符串）与 `body` 组成；实现统一 helper，禁止各处自行拼装。
- **request_hash 的 JSON 输入边界（R1.1 / G02）**：`body` 只能来自 Pydantic `model_dump(mode="json")` 的纯 JSON 类型结果（UUID→小写字符串、`expected_updated_at` 的 tz-aware datetime→带偏移 ISO-8601 字符串、枚举→值字符串、无浮点/Decimal 字段）；`path_params` 中的 UUID 显式转小写字符串；payload 仅包含 dict/list/str/int/bool/null。不得把 ORM 对象、未投影的 datetime/date/UUID 实例、Decimal、bytes、set、自定义对象或任意未知类型直接放入 payload；strict helper 对未授权类型抛 `SerializationError` → 请求在哈希阶段 fail-closed（500 `internal_error`，不写 ledger、不调用业务 helper；正常公开请求经 L0 校验不应到达该分支）。`request_hash` 与业务指纹共用同一 `canonical_json_strict`，但不得复用 M1/M2/M3 业务对象接线或业务指纹值。
- `body` 规范化：
  * 创建/确认/动作类固定模型：`body.model_dump(mode="json")`（包含模型全部声明字段/默认值；例如省略 body 的 confirm 归一为 `{}`）。
  * PATCH/部分更新模型（M1-04、M2-09 等可选字段）：`body.model_dump(mode="json", exclude_unset=True)`（仅显式提供的字段进入哈希；显式 null 与省略不同；`expected_updated_at` 若省略不出现）。
  * M2 review 的 `skill_ids` 数组保持客户端顺序进入哈希（数组顺序是请求内容的一部分）；业务处理去重/排序另按 D02，但同请求身份按原文；同语义不同顺序视为不同 request_hash（同 key 不同顺序 →409 idempotency_conflict；客户端应保持请求稳定）。
- 各端点 payload 字段：
  * M1-01：`{"method":"POST","operation":"career_profiles:create","path_params":{},"body":<ProfileCreate>}`；M1-02/03 GET 不需哈希。
  * M1-04：`{"method":"PATCH","operation":"career_profiles.update:{profile_id}","path_params":{"profile_id":"<uuid>"},"body":<fields_set 模型>}`。
  * M1-05：`{"method":"POST","operation":"career_profiles.revisions.create:{profile_id}","path_params":{"profile_id":"<uuid>"},"body":<RevisionCreate 完整模型>}`。
  * M1-08：`{"method":"POST","operation":"career_profiles.revisions.confirm:{revision_id}","path_params":{"revision_id":"<uuid>"},"body":{}}`。
  * M2-02：`{"method":"POST","operation":"skills:create","path_params":{},"body":<SkillCreate 完整模型>}`；M2-03/04/05：`{"method":"PATCH|POST","operation":"skills.update|deprecate|restore:{skill_id}","path_params":{"skill_id":"<uuid>"},"body":<fields_set PATCH body 或 {}>}`。
  * M2-06：`{"method":"POST","operation":"skill_mappings.generate:{analysis_id}","path_params":{"analysis_id":"<uuid>"},"body":{}}`。
  * M2-09：`{"method":"POST","operation":"skill_mappings.review:{set_id}:{row_id}","path_params":{"set_id":"<uuid>","row_id":"<uuid>"},"body":<fields_set review body>}`。
  * M2-10：`{"method":"POST","operation":"skill_mappings.confirm:{set_id}","path_params":{"set_id":"<uuid>"},"body":<fields_set confirm body>}`。
  * M3-01：`{"method":"POST","operation":"gap_analyses:create","path_params":{},"body":<GapCreate>}`；M3-02：`{"method":"POST","operation":"gap_analyses.confirm:{gap_analysis_id}","path_params":{"gap_analysis_id":"<uuid>"},"body":{}}`。
- 不进入 request_hash：HTTP 头（除通过校验的 key 本身不进入 hash；key 是 lookup 维度）、Content-Type、User-Agent、由服务端补全的默认值（未声明字段）、路径 query 参数（GET 不需幂等；写端点的过滤查询不适用）。

### 6.5 统一幂等执行流程与端点事务步骤

#### 6.5.1 统一流程（P3 所有状态化写）

1. 解析并校验请求语法/Pydantic；缺失/非法 Idempotency-Key 按 §3.1 处理；计算 `request_hash`。语法/字段错误 →422，不查询/不写幂等记录，不加锁。
2. 在事务开始后、任何行锁之前，按 `(operation_storage_key, idempotency_key)` 只读查询 `idempotency_records`：存在且 `request_hash` 匹配 →直接返回存储的 `response_status`/`response_json`（不执行业务校验/归档/锁）；存在且 hash 不同 →409 `idempotency_conflict`；不存在 →继续。
3. 获取模块所需锁（按 §6.1；M1 为画像行锁；目录/M2/M3 先 advisory）。**在取得第一把业务锁（advisory 或画像行锁）之后、任何领域校验/写入之前，在锁内复核幂等记录**：命中按第 2 步重放/冲突；未命中才继续。M2/M3 的复核必须在 advisory 之后、`jd_analyses` 等表行锁之前完成（D02/D03 冻结）。
4. 在已持锁事务内执行领域/状态/归档/目录/版本/完整性校验，并写入业务行。校验失败 →整体回滚，不写幂等成功记录。
5. 写 `idempotency_records`（成功 DTO、状态码、resource_type/id）并与业务写同一事务提交。唯一约束 `uq_idempotency_operation_key` 冲突：捕获后读取已提交胜者：同 hash 重放，不同 hash →409 `idempotency_conflict`；若唯一冲突来自非幂等业务约束，按对应领域错误映射（不吞错误）。对无行锁创建（M1-01），用保存点包裹业务写 + ledger 插入以在唯一冲突后回滚子事务再读取胜者。
6. 任何数据库连接/提交失败：若确定未提交，整事务回滚 →503 `database_unavailable`（或按连接错误映射）；不返回部分成功。幂等记录不落库。
7. 重放不重新执行任何业务写/校验，也不因后续归档/状态变化改变；后端返回存储的原始状态码与 DTO。

#### 6.5.2 M1 端点顺序

- **M1-01 创建画像**：语法/idem key 校验 →计算 hash →幂等预查 →无行锁（INSERT 需 owner_id=当前配置、title 校验）→ 保存点内 INSERT `career_profiles` + ledger →唯一冲突处理 →201。无 `profile_conflict`；同一 owner 多 active 允许。
- **M1-04 PATCH 画像**：语法/hash →幂等预查 →`SELECT ... FROM career_profiles WHERE id=:id AND owner_id=:owner FOR UPDATE`（0 行 →404 `career_profile_not_found`）→锁内幂等复核 →读 status →领域校验（字段类型/非空/版本令牌）→归档门控（D01 §8.3；archived 仅纯重激活放行）→`expected_updated_at` 匹配（否则 409 `version_conflict`）→更新字段/updated_at 严格单调→写 ledger→提交。注意顺序：字段/引用错误先于归档错误；纯重激活校验在归档门控中。
- **M1-05 创建修订（R1.2 / R12-03 统一校验顺序；与 D01 §12 唯一执行顺序及 §6.1/§7.2 逐字一致）**：语法/hash →幂等预查 →锁画像 `FOR UPDATE`（owner 过滤；0 行 404 `career_profile_not_found`）→锁内复核（命中重放/冲突直接返回，不取技能锁）→**持锁领域校验**（payload/subrows、CR-01～CR-14 中非目录状态部分：client_ref、evidence、contributions 等跨修订引用）→**父版本选择与校验**（§8.1/§8.2；显式 parent 校验或默认 `confirmed → 最新 superseded → NULL`，绝不选 draft；无效 →422 `parent_revision_invalid`）→**目录状态门控（技能行锁，R1.1/G03 并发保护）**：对请求 `profile_skills[].skill_id` 去重后按 `id ASC` 执行 `SELECT id, status FROM skill_catalog WHERE id = ANY(:ids) ORDER BY id ASC FOR SHARE`（必须先锁定再校验，不得仅用普通 SELECT）→锁内校验技能存在/active（缺失 →422 `skill_not_found`；非 active/deprecated →422 `skill_deprecated`；错误口径与 §7.3 一致）→归档门控（archived →409 `profile_archived`）→`version = COALESCE(MAX(version),0)+1`（画像锁内）→旧 draft 置 superseded（`updated_at` 刷新，`confirmed_at` 保持 NULL）→插入新 revision（携带已选 parent）+ 全部子行（服务端生成 UUID）→生成 self/manual/rule 评价行 →计算 M1 指纹并校验 →刷新画像 `updated_at` 单调 →写 ledger→提交。失败全回滚。**错误优先级固定（R1.2）**：CR-01～CR-14 领域错误（422）> `parent_revision_invalid`（422）> `skill_not_found`/`skill_deprecated`（422）> `profile_archived`（409）——字段/跨修订引用/父版本/目录错误优先于归档错误（D01 §12 第 4 步既有优先级），同请求同时含 deprecated 技能与非法父版本时返回 `parent_revision_invalid`（T-D05-G03-N12）。并发语义见 §6.7 与 T-D05-G03-C04/N11。
- **M1-08 确认修订**：语法/hash →幂等预查 →按 owner 查询并定位目标修订（不可见 →404 `profile_revision_not_found`；不在锁前暴露状态）→锁画像 `FOR UPDATE` →锁目标修订与当前 confirmed（若存在且不同，按 id ASC FOR UPDATE）→锁内幂等复核 →目标存在/draft（非 draft →409 `invalid_state_transition`）→归档门控（archived →409 `profile_archived`）→旧 confirmed 置 superseded（保留 confirmed_at）→目标置 confirmed、`confirmed_at=now`→刷新画像 updated_at →写 ledger→提交。不重算/不改 M1 指纹。
- **M1-06/07/M1-02/03**：只读，无锁；按 owner 过滤；详情按父 owner 读取子行。

#### 6.5.3 M2 端点顺序（严格沿用 D02 §5.5/D02 §6.1）

- **目录 create/update/deprecate/restore**：语法/hash（PATCH exclude_unset）→幂等预查→advisory→锁内复核→**锁目标 `skill_catalog` 行 FOR UPDATE（update/deprecate/restore；不存在→404 `skill_not_found`）**→读取完整目录（全 origin/全状态）→D02-A 字段/规范化/全局 token 冲突/状态校验→写 `skill_catalog`（updated_at 单调；仅 user_created）→写 ledger（M2-02～M2-05 `response_json` 为与首次 HTTP 成功响应结构一致的 `SkillMutationSummary`：`id, skill_key, origin, status, updated_at`，R1.3 / R13-01）→提交。seed 操作先做 origin 校验并返回 403 `seed_skill_immutable`；`PATCH` 至少一字段；恢复时先做冲突校验。该行锁与 M1-05 的 `FOR SHARE` 相互排斥，确保 M1 校验时读到的是锁内最新已提交行状态（R1.1 / G03）。
- **M2-06 generate**：语法/hash →幂等预查→advisory→锁内复核→锁 `jd_analyses` FOR UPDATE→锁该分析全部 mapping sets（version ASC）→锁该分析全部 mapping rows（稳定序）→校验分析存在/confirmed（draft →409 `analysis_not_confirmed`；superseded →409 `analysis_superseded`）、job_revision 一致 →读取 active 目录，生成 `catalog_snapshot_json/hash` 与 `input_fingerprint` →将已有 draft 置 superseded、`version = MAX+1`、插入新 set 与行（旧 active 不动）→计算 `content_fingerprint`→写 ledger→提交。
- **M2-08 读取**：只读；按 set_id 取版本/行/全量 summary；按确定性顺序分页；不存在 →404 `skill_mapping_set_not_found`；不返回原始 JD/Requirements 正文。
- **M2-09 review**：语法/hash →幂等预查→advisory→锁内复核→锁 jd_analyses FOR UPDATE→锁所有 sets（version ASC）→锁 mapping rows→定位 set/row（不存在→404 `skill_mapping_set_not_found`/`mapping_row_not_found`）→set 必须 draft（否则 409 `invalid_state_transition`）→**整份 draft 完整性异常门控**：任一行 `integrity_anomaly===true` 或（`rule_id∈{R2,R3}` 且 `result="multiple"`）→409 `catalog_integrity_anomaly`（先于动作/状态流转）→`expected_updated_at`（若提供不匹配→409 `version_conflict`）→按 D02 §3.4 状态机与 R21 执行动作（校验动作与当前行状态、select skill_ids 全 active、unmapped 仅 select 等）→修改行/重算 content_fingerprint→写 ledger（**响应与 ledger `response_json` 均为受影响 Requirement 的全部行 + 全量 summary `{rows, summary}`**）→提交；失败全回滚。review 不修改目录快照/input_fingerprint。**A12 唯一例外（R1.1）**：本端点是 P3 唯一按上游 D02 冻结契约返回非摘要 DTO 的写端点，ledger 原样存该完整响应（含 `review_note`/`candidates`/`match_basis`）；隐私边界见 §3.6/§6.6。
- **M2-10 confirm**：语法/hash →幂等预查→advisory→锁内复核→锁 jd_analyses FOR UPDATE→锁所有 sets（version ASC）→锁 mapping rows→目标 set 存在且 draft（否则 409 `invalid_state_transition`）→`expected_updated_at`（若提供不匹配→409 `version_conflict`）→完整性异常门控（409 `catalog_integrity_anomaly`）→无 `needs_review` 行（否则 422 `mapping_review_incomplete`）→行覆盖完整性（否则 422 `mapping_integrity_error`）→存储 `catalog_snapshot_hash == hash(catalog_snapshot_json)` + 快照结构（否则 422 `mapping_integrity_error`）→重算当前 active 目录快照哈希 vs draft `catalog_snapshot_hash`（否则 409 `catalog_snapshot_stale`）→全部 mapped 目标技能当前 active（否则 422 `mapping_integrity_error`）→重算 `content_fingerprint` 与存储比较（否则 409 `version_conflict`）→同分析旧 active 置 superseded；目标置 active、`confirmed_at=now`、刷新 updated_at→写 ledger→提交。

#### 6.5.4 M3 生成（M3-01）顺序

1. 语法/Pydantic（仅两个 UUID 字段，extra=forbid；缺 key/超长按 §3.1）→request_hash→幂等预查（命中重放/冲突）。
2. 开启事务并获取 advisory 锁→锁内幂等复核。
3. 以 owner 过滤定位 profile revision（`JOIN career_profiles`；缺失/跨 owner →404 `profile_revision_not_found`）；锁 `career_profiles` FOR SHARE（owner 过滤）→锁 `career_profile_revisions` FOR SHARE（目标修订；按 id ASC）→锁 `jd_analyses` 目标行 FOR SHARE（不存在 →404 `analysis_not_found`；注意 P1 分析无 owner）→锁该分析全部 `jd_skill_mapping_sets` FOR SHARE（version ASC）→锁该 `(revision_id, jd_analysis_id)` 作用域全部 `gap_analyses` FOR UPDATE（version ASC）。
4. 持锁领域校验顺序：画像 `status=archived` →409 `profile_archived`；修订 `status=superseded` →409 `profile_revision_superseded`（draft/confirmed 可生成，draft 为临时预览）；JD 分析 `status=superseded` →409 `analysis_superseded`（draft 后续因无 active 映射 →`mapping_not_ready`，confirmed 正常）；定位当前 active 映射版本，若不存在（含 draft JD Analysis）→409 `mapping_not_ready`；校验 `jd_analysis.job_revision_id == mapping_set.job_revision_id == job_revision_id` 与 requirement 覆盖/计数（不一致 →422 `analysis_integrity_error`）；在 advisory 锁内按 D02 §5.3 重算当前 active 目录快照哈希并与选定 active mapping 的 `catalog_snapshot_hash` 比对，不一致 →409 `mapping_catalog_stale`；**P2 引用状态读取（R1.1）**：在持锁后、构建快照前，以**单条 SQL** 一致读取该修订全部 `career_skill_evidence` 关联的 P2 当前对象状态（READ COMMITTED statement snapshot = L_gen 线性化时点）；不取 P2 行锁、不得后续再发起第二条 P2 查询，P2 状态全部取自 L_gen。
5. 按 D03 §4/§6 在内存中构建完整 `input_snapshot_json`、`fingerprint_object`、`input_fingerprint`、items、recommendations、summary（用同一快照；P2 状态使用 L_gen 的单次读取结果；目录快照使用 advisory 锁内读取结果；不中途重查当前目录/P2）；校验覆盖/恒等式/规则版本。L_gen 之后提交的 P2 更新不回写本草稿/快照（后续 confirm 按 L_conf 重新派生并判定 stale）。
6. `version = COALESCE(MAX(version),0)+1`（已锁作用域行）；若同作用域已有 draft，将其置 superseded（`confirmed_at` 保持 NULL，`updated_at` 刷新）；既有 confirmed 保持不动。插入 `gap_analyses`（draft）+ 全部 items + recommendations。
7. 写 ledger（摘要 DTO）→提交。任何失败整事务回滚，不产生部分子行、不修改既有 draft/confirmed（除回滚）、不写成功 ledger。

#### 6.5.5 M3 确认（M3-02）顺序（D03 §8.2 为规范；D05-A09）

1. 语法/Pydantic（空 body 或 `{}`；extra=forbid；key 校验）→request_hash→幂等预查（命中重放/冲突）。
2. 开启事务并获取 advisory 锁→锁内幂等复核。
3. 以 owner 过滤定位目标 `gap_analyses`（`JOIN revision JOIN profile`；缺失/跨 owner →404 `gap_analysis_not_found`）；按 §6.1 锁顺序：`career_profiles` FOR SHARE（owner 过滤）→`career_profile_revisions` FOR SHARE（目标修订；id ASC）→`jd_analyses` FOR SHARE（目标分析）→`jd_skill_mapping_sets` FOR SHARE（该分析全部版本，version ASC）→`gap_analyses` 作用域全部版本 FOR UPDATE（version ASC）。锁内复核幂等（advisory 后、行锁前已在第 2 步完成；若实现为锁内后再复核，必须保持重放优先且不改变本步骤领域顺序）。
4. 持锁校验（D03 §8.2 第 5 步）：目标 `status` 非 `draft` →409 `invalid_state_transition`；画像 `status=archived` →409 `profile_archived`；引用修订 `status=draft` →409 `analysis_input_not_confirmed`，`status=superseded` 或不再是当前 confirmed →409 `analysis_input_stale`（`changed_inputs` 含 `profile_revision_status`）；JD 分析 `status=draft` →409 `analysis_input_not_confirmed`，`status=superseded` 或不再是当前 confirmed →409 `analysis_input_stale`（`jd_analysis_status`）；当前 active 映射不存在 →409 `mapping_not_ready`，当前 active 不是快照 `mapping_set_id` 或 `mapping_content_fingerprint`/状态不一致 →409 `analysis_input_stale`（`mapping_version`）；在 advisory 锁内重算当前目录快照哈希并比对（不一致 →409 `mapping_catalog_stale`）；**P2 状态重新派生（R1.1）**：以单条 SQL 一致读取全部相关 P2 当前对象状态（statement snapshot = L_conf 线性化时点；不取 P2 行锁、不再发第二条 P2 查询），并与快照 `p2_reference_states` 比较（不一致 →409 `analysis_input_stale`，`changed_inputs` 含 `p2_reference_states`）；当前服务端 `rule_version`/`gap_consumer_version` 与快照不同 →409 `analysis_input_stale`；重算当前 JD 分析内容摘要与快照 `jd_analysis_content_digest` 不同 →409 `analysis_input_stale`（`jd_analysis_content_digest`）。所有 `changed_inputs` 去重排序，按 D03 固定顺序（实现固定枚举顺序）返回。
5. 快照/指纹完整性校验（D03 §8.2 第 6 步）：从 `input_snapshot_json` 重算 `input_fingerprint` 与存储列一致；校验 items 覆盖/每 Requirement 项数/`gap_recommendations` 一一对应与 summary 恒等式/`requirement_count`（任一项失败 →422 `analysis_integrity_error`）。
6. 状态流转：同作用域旧 confirmed →superseded（保留 `confirmed_at`）；目标 draft→confirmed、`confirmed_at=now()`、刷新 `updated_at`；items/recommendations/snapshot 不改。
7. 写 ledger→提交。失败整事务回滚，目标 draft 与旧 confirmed 恢复原状，旧值不变，不遗留成功 ledger。

**P2 状态读取线性化（R1.1 / G03 整改）**：M3 generate 与 confirm 均不获取 P2 行锁；P2 当前状态的唯一读取方式为**单条 SQL 语句**完成全部相关对象读取，该语句在 `READ COMMITTED` 下的语句快照即线性化时点（generate 记 L_gen；confirm 记 L_conf）。语句内不得再发起第二条 P2 查询；快照/指纹/明细全部来自该次结果。L 之后提交的 P2 更新不改变本次操作：generate 草稿保持与 L_gen 一致（后续 confirm 按 L_conf 检测 stale）；confirm 在 L_conf 已校验一致时，之后、提交前提交的 P2 更新不使本次 confirm 失败或改变历史（本次按 L_conf 时点提交）；后续同输入 generate/confirm 看到新 P2 状态时返回 stale 错误（`analysis_input_stale`，`p2_reference_states`）。不修改 P1/P2 写入路径。由 T-D05-G03-C05 验证。

**顺序差异说明（E-01）**：D03 §9.4 末句概括为“完整性 → 状态/输入 → 指纹/目录”，与 D03 §8.2 明列的步骤顺序（目标状态/输入 → 完整性 → 状态流转）不一致。D05 采用 §8.2（该节标题明确“不得改变顺序/边界”且步骤逐一编号）；在 §11 记录为上游文档勘误建议，未修改 D03。若架构师裁定另一顺序，必须对 D03 出修订版本后再更新 D05，D05 不静默选择。

### 6.6 提交失败与幂等记录语义

| 场景 | 业务写 | 幂等记录 | 响应 | 后续同 key 重试 |
|---|---|---|---|---|
| 业务校验/冲突失败 | 回滚 | 不写 | 4xx | 可重试（若请求修正后 hash 变，则视为新请求） |
| 唯一约束失败（同 key 并发） | 子事务/整事务回滚 | 胜者已提交记录存在 | 读取胜者：同 hash 重放/不同 hash 409 | 同 hash 返回原响应；不同 hash 409 |
| DB 连接失败/回滚确定 | 无 | 无 | 503 `database_unavailable` | 可重试（可能重新执行） |
| 提交时连接中断且结果不确定（进程无法确认 COMMIT） | 不可知（数据库可能已提交） | 可能已随业务提交 | 按实现捕获数据库异常返回 503 `database_unavailable`（不返回成功 DTO） | 同 key 重试：若已提交则命中 ledger 重放；若未提交则执行一次；业务唯一约束防重复（`uq_*`），不得 500 |

- 说明：PostgreSQL 事务提交结果不确定时，应用不得在失败后补写“失败 ledger”或自行判定未执行；同 key 重试依靠唯一约束 + ledger 查询收敛。M1 创建画像无行锁，依赖 `uq_idempotency_operation_key` 与业务唯一约束兜底。
- 对于 `content_fingerprint` 等内部自检失败：按 §5.1 映射为 500/422，不写成功 ledger；错误响应不包含内部正文。
- **A12 唯一例外与 ledger 存储（R1.3 / R13-01）**：仅 M2-09 review 的成功响应不是摘要 DTO，而是 D02 冻结的 `{rows, summary}`（rows 为受影响 Requirement 的全部行，含 `review_note`/`candidates`/`match_basis`）；该端点的 `idempotency_records.response_json` 原样存储该完整响应，重放返回逐字段等价的原响应，与业务写同事务；其余写端点 ledger `response_json` 仅为摘要 DTO；**M2-02～M2-05 的首次成功响应、同 key 重放与 ledger `response_json` 三处均为同一 `SkillMutationSummary`（`id, skill_key, origin, status, updated_at`），不保存完整目录详情 DTO**。
- **`review_note` 隐私边界（R1.3 统一，与 §3.6 一致）**：用户输入 ≤500 字符；仅持久化于 `jd_requirement_skill_mappings.review_note`、该成功 ledger 的 `response_json`（用于原样重放）以及按 D03 冻结设计进入 M3 `input_snapshot_json` 的 `requirements_resolution[]`/`rejected_candidates[]` 副本；**允许经 M2-08 GET、M2-09 响应/重放、M3-07 快照 GET、M3-05 `include_rejected_history=true` 等 D02/D03 冻结契约路径读取（属合法读取，不视为泄露）**；不得进入应用日志、错误 `details`、`message`、D04 文案/枚举或非上述 D02/D03 冻结契约的其他响应字段；默认保留、不自动清理（§10.7）；M2 映射及其幂等记录为工作区共享，不属 owner 个人图清除范围（§10.8 只删 M1/M3 派生 P3 记录）；**PO 已正式确认该数据治理政策：ACCEPT（2026-12-18，本会话；R13-04，7 项政策见 §10.7 第 5 条与 R1.3 回执 §5）**。

### 6.7 并发结果矩阵（P3，设计预期；与 D01/D02/D03 一致）

| 并发场景 | 预期结果 |
|---|---|
| 同 owner 两不同 key PATCH 同画像 | 画像行锁串行；后到者若携带旧 expected_updated_at →409 `version_conflict`；否则成功且 updated_at 严格递增 |
| 同画像两个不同 key 创建修订并发 | 画像锁串行：先到先分配 version n+1，后到分配 n+2 并 supersede 前一个 draft；最终恰 1 个 draft；无重复版本/唯一约束 500 |
| 同 key 同 hash 创建修订并发 | 锁内复核/唯一约束：恰 1 个版本；另一请求重放原 201 响应 |
| 同 key 不同 hash 创建修订并发 | 败者 409 `idempotency_conflict`；胜者不受影响 |
| 创建修订与确认修订并发 | 画像行锁串行：若确认先，目标 confirmed，后续创建保留该 confirmed 并新建 draft；若创建先，旧 draft superseded，确认旧 draft →409 `invalid_state_transition` |
| 确认 vs 归档/重激活 | 画像行锁串行：归档先→确认 409 `profile_archived`；确认先→确认成功，随后归档生效；不产生 archived 下新 confirmed |
| 同 key 同 hash 并发 PATCH/确认 | 后到者在锁内复核重放；不二次写入/不改状态 |
| M2 同分析两个不同 key generate 并发 | advisory + jd_analyses 行锁串行：先到 n+1 draft，后到 n+2 draft（旧 draft superseded）；最终 1 draft；旧 active 不变 |
| M2 generate 与 confirm 并发 | jd_analyses 行锁串行：若 confirm 先成功，generate 随后保留 confirmed 并新建 draft；若 generate 先，confirm 见旧 draft superseded →409 `invalid_state_transition` |
| M2 同 draft 两不同 key confirm 并发 | 先到者置 active；后到者见非 draft →409 `invalid_state_transition`；最多 1 active |
| M2 审核 vs 确认并发 | sets 行锁；若确认先使 set active，review 见非 draft →409 `invalid_state_transition`；若 review 先提交，confirm 使用最新行/指纹；结果满足完整性 |
| 目录写（create/update/deprecate/restore/seed）与 M2/M3 生成/确认并发 | 共用 advisory 锁串行：目录写先则 M2 confirm →409 `catalog_snapshot_stale`、M3 generate/confirm →409 `mapping_catalog_stale`；M2/M3 先完成则使用一致快照 |
| M2 confirm 新 active 与 M3 confirm 并发 | M2 先提交：M3 锁内看到 active 已变 →409 `analysis_input_stale`；M3 先提交：M3 成功，M2 随后 supersede 旧 active，历史不变 |
| M1 确认新修订与 M3 confirm/generate 并发 | 画像行锁：M1 先使旧修订 superseded → M3 confirm `analysis_input_stale` / generate `profile_revision_superseded`；M3 先完成，M1 随后 supersede，历史不变 |
| M3 同作用域两不同 key generate 并发 | advisory + gap_analyses 作用域行锁串行：n+1、n+2 依次；旧 draft superseded；最终恰 1 draft |
| M3 generate 与 confirm 并发 | 锁串行：confirm 先则 generate 保留 confirmed 并新建 draft；generate 先使旧 draft superseded 则 confirm →409 `invalid_state_transition`；不会确认 superseded draft |
| M3 同一 draft 两不同 key confirm 并发 | 先到者成功；后到者见非 draft →409 `invalid_state_transition`；至多 1 confirmed |
| P2 状态变更与 M3 generate/confirm 并发 | generate 在锁内/单次一致查询读取并固化快照；若生成后 P2 状态变更，confirm 重新派生比较 →409 `analysis_input_stale`；不改已确认历史 |
| M1-05 创建修订 vs M2 废弃/更新目录技能并发 | M1 在画像锁后对引用技能行按 `id ASC` 取 `FOR SHARE` 并校验 active；M2 目录写 advisory 后 UPDATE 同一技能行：M2 先提交废弃 → M1 的 FOR SHARE 读到 deprecated →422 `skill_deprecated`、不创建修订；M1 先持 FOR SHARE → M2 的 UPDATE 等待 M1 提交，M1 以当时 active 成功创建修订，随后废弃生效；不会出现“创建时已废弃”的新修订、无死锁（T-D05-G03-C04） |
| P2 状态更新落在 M3 读取线性化时点之后、M3 提交之前 | M3 generate 的 L_gen：草稿与 L_gen 快照一致，更新不回写快照；M3 confirm 的 L_conf：在 L_conf 已校验一致时仍成功（不重读、不取 P2 行锁、无死锁）；后续新 generate/confirm 看到新 P2 状态 → 旧 confirmed 快照的 confirm 409 `analysis_input_stale`（`p2_reference_states`）；历史快照/指纹不变（T-D05-G03-C05） |
| M2 review/confirm 与 M3 generate/confirm 并发 | advisory + jd_analyses/sets 锁串行；M3 只读 active 快照；不读写混合 |
| M3 同 key 同 hash 并发 | 恰 1 版本/确认；败者重放 |
| 任意并发唯一冲突 | 由 Service 捕获映射为相应 4xx/重放，不暴露 500；失败事务无部分子行 |

### 6.8 G03 验收测试设计（NOT RUN）

| 测试 ID | 类型 | 场景 | 预期 |
|---|---|---|---|
| T-D05-G03-P01 | 正向 | 每个 P3 写端点首次请求带 key | 成功并写一条 ledger，response_status/response_json 与响应一致 |
| T-D05-G03-P02 | 正向 | 同 key 同 body 重试（在状态/归档/目录/P2 变化后） | 返回原状态码/原 DTO；不重新执行业务写/校验；资源数不变 |
| T-D05-G03-P03 | 正向 | 同 key 不同 body/hash（含 skill_ids 顺序不同） | 409 idempotency_conflict，不写入 |
| T-D05-G03-P04 | 正向 | M1 归档后重放旧成功 PATCH/确认 key | 重放原成功响应；新 key 写 →409 profile_archived（状态允许时） |
| T-D05-G03-N01 | 反向 | 缺失/空白 Idempotency-Key；超 128 字符 | P3：缺失/空白 422 validation_error；超长 422 idempotency_key_invalid；不写库 |
| T-D05-G03-N02 | 反向 | 业务校验失败后同 key 重试修正请求 | 首次不写 ledger；修正后同 key（hash 变化）可成功；若同 key 原 hash 未变则仍 4xx |
| T-D05-G03-N03 | 反向 | M1 对 archived 画像新 key 改 title/创建修订/确认 draft；空 PATCH | 409 profile_archived（确认目标非 draft 先 409 invalid_state_transition）；draft 保留 |
| T-D05-G03-N04 | 反向 | archived 画像纯重激活带 title 或空 body | 409 profile_archived；仅 status=active + expected_updated_at 成功 |
| T-D05-G03-N05 | 反向 | 锁定顺序回归：在持有 jd_analyses/mapping/gap 锁后尝试申请 advisory/profile/revision 的注入实现检查 | 架构静态检查/测试禁止逆序；并发混合负载无死锁 |
| T-D05-G03-N06 | 反向 | M2 integrity anomaly / needs_review / snapshot stale / content fingerprint mismatch 各触发条件 | 对应 409 catalog_integrity_anomaly / 422 mapping_review_incomplete / 409 catalog_snapshot_stale / 409 version_conflict；状态不变、无 ledger |
| T-D05-G03-N07 | 反向 | M3 confirm 各 stale 输入（profile/JD/mapping/P2/rule/catalog） | 409 analysis_input_stale 或 mapping_catalog_stale/mapping_not_ready/analysis_input_not_confirmed；状态不变、不写 ledger、details 无敏感正文 |
| T-D05-G03-N08 | 反向 | M3 confirm 快照篡改或 items 覆盖/summary 恒等式破坏 | 422 analysis_integrity_error；不切换状态、不写 ledger |
| T-D05-G03-N09 | 反向 | 两个不同 key 并发 confirm 同 draft、generate vs confirm、confirm vs archive | 结果符合 §6.7；无 500/死锁/双 active/双 confirmed |
| T-D05-G03-N10 | 反向 | 依赖数据库提交失败/连接中断模拟（注入） | 同 key 重试最终恰一次业务结果；不出现重复资源；返回 503 而非成功 DTO |
| T-D05-G03-N11 | 反向 | 实现契约检查：M1-05 未按 §6.1/§6.5.2 对引用技能行取 `FOR SHARE`（或锁序非 `id ASC`、仅用普通 SELECT）的注入变体 | 并发测试/静态检查拒绝：在 M2 废弃先提交时产生引用 deprecated 技能的新修订或死锁即失败；正确实现按锁内 active 校验拒绝（422 `skill_deprecated`） |
| T-D05-G03-N12 | 反向 | M1-05 校验顺序/错误优先级矩阵（R1.2 / R12-03；断言 §6.1/§6.5.2/§7.2 顺序文本逐字一致）：(a) 引用 deprecated 技能 + 非法 parent_revision_id；(b) 引用不存在技能 + 非法 parent_revision_id；(c) 引用 deprecated 技能 + 合法父版本 + archived 画像；(d) 引用 active 技能 + 非法 parent_revision_id；(e) 合法 payload/父版本/deprecated 技能且非归档 | (a) 422 `parent_revision_invalid`（先于目录状态门控）；(b) 422 `parent_revision_invalid`；(c) 422 `skill_deprecated`（领域错误优先于 409 `profile_archived`）；(d) 422 `parent_revision_invalid`；(e) 422 `skill_deprecated`；均不创建修订、不写 ledger、不分配版本号 |
| T-D05-G03-B01 | 边界 | 同 key 并发创建画像（无行锁） | 仅 1 个画像；另一请求重放或 409；无孤立 ledger |
| T-D05-G03-B02 | 边界 | updated_at 恰好等于 now 的情况 | 新值严格大于旧值（old+1µs 规则）；不倒退/不相等 |
| T-D05-G03-B03 | 边界 | M3 无 active 映射（draft JD Analysis）生成 | 409 mapping_not_ready；不因 draft 分析生成映射 |
| T-D05-G03-C01 | 并发 | 全模块混合并发（M1/M2/M3/目录/seed 写 + 读）重复运行 | 无死锁/超时环；所有结果满足状态机/唯一/恒等式；读只看到完整提交前或后 |
| T-D05-G03-C02 | 并发 | 同作用域/同 key 多请求并发 generate/confirm | 最终至多一个 draft/confirmed；版本连续无重复；败者重放/冲突/状态冲突 |
| T-D05-G03-C03 | 并发 | 目录写与 M2/M3 confirm 竞争 | 要么目录先致 stale 错误，要么分析先使用一致快照成功；无混用 |
| T-D05-G03-C04 | 并发 | M1-05 创建修订（引用 Skill A，可含多技能按 id ASC）与 M2 废弃/恢复/更新 Skill A 并发（两种提交顺序 + 多轮重复） | 无死锁：M2 先提交废弃 → M1 的 FOR SHARE 读到 deprecated → 422 `skill_deprecated`、不创建修订；M1 先持 FOR SHARE → M2 的 UPDATE 等待 M1 提交，M1 以当时 active 成功创建修订，随后废弃生效；任何结果都不存在“创建时已废弃”的新修订；旧 draft supersede/version 无重复 |
| T-D05-G03-C05 | 并发 | P2 更新落在 M3 P2 状态读取线性化时点之后、M3 提交之前（注入屏障：M3 generate 的 L_gen / confirm 的 L_conf 后暂停，提交 P2 状态更新，再提交 M3；覆盖两类 M3 操作；另测更新在 L_conf 之前提交） | M3 的 P2 状态取自单条语句快照 L_gen/L_conf：L_gen 后更新不改变草稿/快照；confirm 在 L_conf 已校验一致时仍成功（无 P2 行锁、无重读、无死锁）；若更新在 L_conf 之前提交 →409 `analysis_input_stale`（`p2_reference_states`）；随后新 generate/confirm 看到新 P2 状态时旧快照 confirm 409；历史快照/指纹不变 |
| T-D05-G03-I01 | 集成 | 验证 P1/P2 既有幂等操作未受影响 | P1/P2 既有 operation 名称/重放/状态码回归通过；P3 新操作不冲突 |

## 7. D05-G04 — 全局 API 校验矩阵、错误码与 D04 中文映射

### 7.1 通用校验分层与优先级

所有 P3 端点遵守以下由外到内的校验层级；同一层内按端点表（§7.2）顺序，命中即返回，不继续后续层级：

| 层级 | 校验内容 | 失败输出 | 是否写库/加锁 |
|---|---|---|---|
| L0 协议/语法 | Content-Type/JSON 可解析、路径 UUID 可解析、查询参数类型/边界、`Idempotency-Key` 头存在/非空/长度（写端点）、`extra=forbid`、必填/类型/枚举/长度/数值范围/日期语法/格式 | 422 `validation_error`（超长 key 为 `idempotency_key_invalid`） | 否；不查询/不写幂等记录、不加锁 |
| L1 请求哈希/幂等预查 | 计算 `request_hash`；按操作键查询幂等记录 | 重放原成功响应；hash 不同 409 `idempotency_conflict` | 只读查询，不加业务锁 |
| L2 资源存在/owner 作用域 | 路径资源是否存在且属于当前 owner（M1/M3）；P1 分析/映射/目录资源是否存在 | 404（统一“不存在或不可访问”）；P3 资源码见 §7.3 | 取锁查询本身失败则不加锁；锁内再验证 |
| L3 锁内幂等复核 | 取得第一把业务锁（advisory 或画像行，若适用）后复核幂等记录 | 重放/409 `idempotency_conflict` | 命中重放/冲突则不执行业务校验 |
| L4 领域/状态/引用校验 | 状态机、父子/跨修订/跨资源引用、目录/命名冲突、重复/唯一、日期年份/顺序、评价来源、映射完整性/指纹、M3 规则/快照完整性 | 4xx：409 状态冲突/归档；422 校验/完整性/引用；具体码按 §7.2/§7.3 | 失败回滚，不写成功 ledger |
| L5 版本令牌/目录新鲜度/输入一致性 | `expected_updated_at`、目录快照哈希、输入快照 vs 当前状态、内容指纹 | 409 `version_conflict`/`catalog_snapshot_stale`/`mapping_catalog_stale`/`analysis_input_stale` 等 | 失败回滚，状态不变 |
| L6 内部完整性自检 | 写入前指纹重算/快照结构/summary 恒等式/items 覆盖 | 500 `internal_error`（M1 自检）或 422 `mapping_integrity_error`/`analysis_integrity_error` 按契约 | 失败回滚，不写 ledger |
| L7 数据库/连接 | 连接/超时/语句失败 | 503 `database_unavailable` | 整事务回滚（若确定未提交）；结果不确定见 §6.6 |

- 同一错误场景不得因校验实现顺序不同而返回不同 code；§6.5 的顺序为权威。Pydantic/FastAPI 校验必须在进入 Service 前统一映射为 `validation_error`，不返回默认 `detail` 数组。
- 反向测试必须覆盖“更早层级优先”：例如 archived 画像 + 非法字段 →先 422（L0/L4 字段）还是 profile_archived 按 §6.5 端点明确顺序；M2 confirm 的 anomaly 优先于 needs_review/快照；M3 confirm 的 invalid_state_transition 优先于 profile_archived。
- L0 字段校验不得回显用户输入值；`details` 不出现 `input`/`msg`/`loc` 原文，只返回白名单结构化字段（如 `field` 名称/错误类型/ID）。

### 7.2 端点校验矩阵（摘要；与 §6.5 顺序一致）

| 端点 | L0 关键校验 | L2/L4 关键校验（按顺序） | L5/L6 关键校验 | 典型错误码 |
|---|---|---|---|---|
| M1-01 创建画像 | key；body `{title}` 仅允许字段；title 1..200/strip 非空 | owner 由配置写入；无 active 唯一限制 | 无 | 422 validation_error |
| M1-02 列表 | `status` 枚举、limit/offset 边界、extra 查询忽略? 冻结：未声明查询参数忽略（FastAPI 默认不接受也不会报错）**不改变**；无效已声明值→422 | owner 过滤 | — | 422 validation_error |
| M1-03 详情 | path UUID | owner + id 命中 | — | 404 career_profile_not_found |
| M1-04 PATCH 画像 | key；path UUID；body 仅 title/status/expected_updated_at；expected_updated_at tz-aware 必填；title 非空/≤200 或显式 null? 显式 null 拒绝；status 枚举或 null 拒绝 | 404 →锁内幂等 →title 合法性 →归档门控（archived 非纯重激活 409）→expected_updated_at 匹配 | updated_at 严格递增 | 404 career_profile_not_found；409 profile_archived/version_conflict；422 validation_error |
| M1-05 创建修订 | key；path UUID；RevisionCreate 全模型严格（字段长度/类型/枚举、client_ref 格式与唯一、日期格式与成对、年份 1000–9999、month 日 01、is_current/end 组合、日期确定非法、skill 重复、kind 目标互斥、note/source_reference 必填） | 404 profile →锁内幂等 →payload/跨修订引用（CR-01～CR-14 非目录状态部分：client_ref、evidence、contributions）→**父版本选择与有效**（422 `parent_revision_invalid`）→**skill_catalog 引用行按 id ASC FOR SHARE** →锁内 skill 存在/未废弃（不存在 422 `skill_not_found`；deprecated 422 `skill_deprecated`）→archive 门控→superseded 旧 draft/version | M1 指纹自检 | 422 validation_error/date_year_out_of_range/date_order_invalid/duplicate_skill_declaration/cross_revision_reference/skill_evidence_mismatch/skill_not_found/skill_deprecated/parent_revision_invalid/evidence_not_found/contribution_not_found；409 profile_archived；404 career_profile_not_found |
| M1-06 列表修订 | path UUID；status 过滤枚举（可选） | 404 →owner 过滤 | — | 404 career_profile_not_found；422 |
| M1-07 修订详情 | path UUID | owner派生过滤；子行按父读取 | — | 404 profile_revision_not_found |
| M1-08 确认修订 | key；path UUID；body 空/{}、extra=forbid | 404 →锁内幂等 →目标 draft（否则 409 invalid_state_transition）→archive 门控 | 无指纹重算；updated_at 单调 | 404 profile_revision_not_found；409 profile_archived/invalid_state_transition；422 validation_error |
| M2-01 技能列表 | status/category/origin/q/limit/offset 校验；q 1..100 | 无 owner；目录过滤/排序 | — | 422 validation_error |
| M2-02 创建技能 | key；body 字段/类型/长度/枚举/aliases；extra=forbid | 锁内幂等 →全局 token/key 冲突 →user_created active 写入 →成功响应 201 `SkillMutationSummary`（ledger 同结构，R1.3） | — | 409 catalog_conflict/catalog_seed_conflict；422 validation_error |
| M2-03 编辑技能 | key；path UUID；至少一可编辑字段；skill_key/origin/status/owner 等禁止；字段校验 | 404 →锁内幂等 →seed 403 →token 冲突 →写（deprecated 可编辑但不激活）→成功响应 200 `SkillMutationSummary`（ledger 同结构，R1.3） | — | 403 seed_skill_immutable；404 skill_not_found；409 catalog_conflict/catalog_seed_conflict；422 |
| M2-04/05 废弃/恢复 | key；path UUID；body 空/{} | 404 →锁内幂等 →seed 403 →状态流转（重复动作 409）→恢复前全局 token 冲突 →成功响应 200 `SkillMutationSummary`（ledger 同结构，R1.3） | — | 403；404；409 invalid_state_transition/catalog_conflict/catalog_seed_conflict |
| M2-06 生成映射 | key；path UUID；body 空/{} | 404 analysis_not_found →锁内幂等 →analysis confirmed（draft 409 analysis_not_confirmed；superseded 409 analysis_superseded）→job_revision 一致/requirements 覆盖（422 mapping_integrity_error）→生成 | 目录快照/input/content 指纹自检 | 404 analysis_not_found；409 analysis_not_confirmed/analysis_superseded；422 mapping_integrity_error |
| M2-07 分析映射列表 | path UUID；limit/offset/status 过滤 | 404 analysis_not_found →列表 | — | 404；422 |
| M2-08 映射详情 | path UUID；row_status/review_status 枚举；limit/offset | 404 skill_mapping_set_not_found →全量 summary + 行分页 | — | 404；422 |
| M2-09 审核行 | key；path 两 UUID；body action/字段组合/skill_ids 非空去重后合法/note≤500/expected_updated_at；extra=forbid | 404 set/row →set draft（否则 409 invalid_state_transition）→整份 draft 完整性异常门控（409 catalog_integrity_anomaly）→expected_updated_at（409 version_conflict）→动作/行状态合法性/skill active（422 skill_deprecated）→写 | content_fingerprint 重算 | 404 skill_mapping_set_not_found/mapping_row_not_found；409 invalid_state_transition/catalog_integrity_anomaly/version_conflict；422 validation_error/skill_deprecated/mapping_integrity_error |
| M2-10 确认映射 | key；path UUID；body `{}`/expected_updated_at；extra=forbid | 404 →set draft（否则 409 invalid_state_transition）→expected_updated_at（409 version_conflict）→异常门控（409 catalog_integrity_anomaly）→needs_review（422 mapping_review_incomplete）→行覆盖（422 mapping_integrity_error）→snapshot JSON/hash（422 mapping_integrity_error）→当前目录哈希（409 catalog_snapshot_stale）→mapped active（422 mapping_integrity_error）→content fingerprint（409 version_conflict） | 提交状态流转/ledger | 按前序列出 |
| M3-01 生成分析 | key；body 仅两 UUID、extra=forbid；UUID 格式 | L2 owner revision 404 →锁内幂等 →archive 409 →revision superseded 409 →analysis not found 404 / superseded 409 →active mapping missing 409 mapping_not_ready →job_revision/coverage 422 →catalog freshness 409 mapping_catalog_stale | 快照结构/fingerprint/规则/恒等式自检 | 404 profile_revision_not_found/analysis_not_found；409 profile_archived/profile_revision_superseded/analysis_superseded/mapping_not_ready/mapping_catalog_stale；422 validation_error/analysis_integrity_error |
| M3-02 确认分析 | key；path UUID；body 空/{}、extra=forbid | 404 →锁内幂等 →目标非 draft 409 invalid_state_transition →archive 409 profile_archived →profile rev draft 409 analysis_input_not_confirmed / superseded 409 analysis_input_stale →JD draft 409 analysis_input_not_confirmed / superseded 409 analysis_input_stale →active mapping missing 409 mapping_not_ready / changed 409 analysis_input_stale →catalog 409 mapping_catalog_stale →P2 changed/rule/version/JD digest 409 analysis_input_stale | 重算 input_fingerprint/items/summary/recommendations 完整性 422 analysis_integrity_error →状态流转/ledger | 按前序列出；无 profile_conflict |
| M3-03/04/05/06/07 读取 | path UUID；过滤/limit/offset/枚举；extra 查询参数按 FastAPI 忽略 | 404 →owner 派生过滤；快照/items 只从已授权 analysis 读取 | — | 404 gap_analysis_not_found；422 validation_error |
- R1.2 注（R12-03 统一）：M1-05 校验顺序在 §6.1、§6.5.2、§7.2 三处逐字一致：CR-01～CR-14 领域校验（不含目录状态）→ 父版本选择与校验 → `skill_catalog` 引用行按 id ASC 取 `FOR SHARE` 行锁并在锁内判定存在/active → 归档门控 → 版本/supersede/写入。错误优先级固定：字段/跨修订引用（422）> `parent_revision_invalid`（422）> `skill_not_found`/`skill_deprecated`（422）> `profile_archived`（409）；同请求同时含 deprecated 技能与非法父版本时返回 `parent_revision_invalid`（T-D05-G03-N12）。M2-09 review 的 200 响应按 D02 冻结契约返回 `{rows, summary}`，属于 D05-A12 唯一例外（非摘要 DTO），其他写端点均为摘要 DTO。**R1.3 注（R13-01）**：M2-02～M2-05 成功写响应固定为 `SkillMutationSummary`（`id, skill_key, origin, status, updated_at`；不返回 `description`/`aliases`/`category`/`name`/`taxonomy_version`），ledger 与首次响应、同 key 重放一致；M2-09 review 仍是 D05-A12 唯一非摘要写响应例外；`GET /skills` 完整目录读取契约不受影响。

### 7.3 错误码总表（P3 新增/重新上下文使用 + P3 可达继承码）

> 说明：`context` 列区分同一 code 在上游不同模块的 HTTP 状态（D01/P2 已如此；D04 只按 code 映射中文，不绑定状态）。P3 不发明 `profile_conflict`、不新增 `system_verified` 相关码。P1/P2 专属错误码保持其冻结状态码与文案（见 §7.4.2）；P3 端点不返回与其无关的 P1/P2 专属码。

| code | HTTP（P3 上下文） | 作用域/触发 | D04 `errors.codes` 中文安全文案 |
|---|---|---|---|
| `validation_error` | 422 | 全部 P3 L0/请求校验、extra 字段、缺/空白 key；日期语法错误（含非四位/非 ASCII 数字年份，如 `10000-01-01`；以及前导/尾随空白、末尾换行、CRLF、前导换行等未整串匹配输入，`re.fullmatch`，§9.2 步骤 1） | 提交内容未通过校验，请检查输入后重试。 |
| `idempotency_key_invalid` | 422 | 全部写端点 key 超 128/非法 | 幂等键格式无效，请检查后重试。 |
| `idempotency_conflict` | 409 | 全部写端点同 key 不同 hash | 该请求与已处理的请求冲突，请使用新的幂等键重试。 |
| `version_conflict` | 409 | M1 PATCH/映射审核/确认 expected_updated_at 或 content_fingerprint 过期 | 数据已被其他操作更新，请刷新后重试。 |
| `invalid_state_transition` | 409 | M1/M2/M3 非法状态流转/重复动作 | 当前状态不允许执行此操作。 |
| `database_unavailable` | 503 | 全部模块数据库不可用 | 数据库暂时不可用，请稍后重试。 |
| `internal_error` | 500 | 内部不变量/指纹自检/未预期异常（不含细节） | 操作失败，请稍后重试。 |
| `career_profile_not_found` | 404 | M1 画像不存在/跨 owner | 职业画像不存在或不可访问。 |
| `profile_archived` | 409 | M1 归档画像写/M3 生成确认 archived | 职业画像已归档，不能执行此操作。 |
| `profile_revision_not_found` | 404 | M1 修订不存在/跨 owner；M3 owner/修订缺失 | 画像修订不存在或不可访问。 |
| `profile_revision_superseded` | 409 | M3 生成引用 superseded 修订 | 画像修订已被替代，不能用于新的差距分析。 |
| `parent_revision_invalid` | 422 | M1 父版本跨画像/晚于/非 confirmed-superseded/draft | 父版本无效，请选择同一画像下较早的已确认版本。 |
| `cross_revision_reference` | 422 | M1 子行/evidence 引用另一修订或未解析 client_ref | 修订内引用不一致，请检查后重试。 |
| `skill_evidence_mismatch` | 422 | M1 evidence 与评价/技能不匹配（公开输入下防御性） | 技能证据与所选评价不匹配，请检查后重试。 |
| `duplicate_skill_declaration` | 422 | M1 同修订 profile_skills 重复 skill_id | 同一技能在画像修订中重复声明。 |
| `date_year_out_of_range` | 422 | M1 业务日期通过四位 ASCII 语法（§9.2 步骤 1）后年份 <1000（0000–0999），含 month 规范化后；`>9999` 在四位语法下经公开输入不可达（五位年如 `10000-01-01` 属步骤 1 格式错误 →422 `validation_error`，§9.2；`>9999` 分支仅作内部防御） | 日期年份必须在 1000 至 9999 之间。 |
| `date_order_invalid` | 422 | M1 起止日期确定非法（start_min > end_max） | 结束日期早于开始日期。 |
| `skill_not_found` | 404（M2 直接资源）/422（M1 引用不存在） | M2 技能不存在；M1 新修订引用不存在技能 | 技能不存在或不可访问。 |
| `skill_deprecated` | 422 | M1 新修订引用 deprecated；M2 select 目标 deprecated | 该技能已废弃，不能用于新的声明或映射。 |
| `evidence_not_found` | 404（P2 直接资源）/422（M1 引用缺失） | M1 evidence 引用的 P2 工程证据不存在 | 工程证据不存在或不可访问。 |
| `contribution_not_found` | 422（M1 引用缺失；P2 直接资源保持基线 404） | M1 evidence 引用的 P2 贡献声明不存在 | 贡献声明不存在或不可访问。 |
| `seed_skill_immutable` | 403 | M2 公开接口修改/废弃/恢复 seed 技能 | 受控种子技能不可通过公开接口修改。 |
| `catalog_conflict` | 409 | M2 技能 key/name/alias 与 user_created 冲突（含对称 token） | 技能与现有目录条目冲突，请选择已有技能或修改名称与别名。 |
| `catalog_seed_conflict` | 409 | M2 技能与 seed token 冲突 | 技能与受控种子技能冲突，请选择已有技能。 |
| `skill_mapping_set_not_found` | 404 | M2 映射版本不存在 | 技能映射版本不存在或不可访问。 |
| `mapping_row_not_found` | 404 | M2 映射行不存在 | 技能映射行不存在或不可访问。 |
| `analysis_not_found` | 404 | M2/M3 引用 P1 分析不存在 | 岗位分析不存在或不可访问。 |
| `analysis_not_confirmed` | 409 | M2 对 draft 分析生成映射 | 岗位分析尚未确认，无法生成技能映射。 |
| `analysis_superseded` | 409 | M2/M3 引用 superseded 岗位分析 | 岗位分析已被替代，无法用于生成技能映射或差距分析。 |
| `catalog_snapshot_stale` | 409 | M2 确认时当前目录哈希 ≠ draft 快照 | 技能目录已变化，请重新生成技能映射。 |
| `catalog_integrity_anomaly` | 409 | M2 draft 存在 integrity_anomaly 行时的任何 review/confirm | 技能目录存在完整性异常，请先修复目录后重新生成技能映射。 |
| `mapping_review_incomplete` | 422 | M2 确认时仍有 needs_review 行 | 技能映射仍有待审核项，无法确认。 |
| `mapping_integrity_error` | 422 | M2 行覆盖/快照 JSON/hash/指纹/映射行格式/目标 active 校验失败 | 技能映射数据完整性校验失败，请重新生成。 |
| `gap_analysis_not_found` | 404 | M3 分析不存在/跨 owner | 能力差距分析不存在或不可访问。 |
| `analysis_input_not_confirmed` | 409 | M3 确认时画像修订或 JD 分析为 draft | 画像修订或岗位分析尚未确认，无法确认差距分析。 |
| `analysis_input_stale` | 409 | M3 确认时输入/状态/指纹/规则/P2 与快照不一致 | 输入内容已变化，请重新生成差距分析。 |
| `mapping_not_ready` | 409 | M3 生成时无 active 映射版本（含 draft JD 分析） | 该岗位分析暂无生效的技能映射，请先生成并确认映射。 |
| `mapping_catalog_stale` | 409 | M3 生成/确认时当前 active 目录哈希 ≠ 映射快照 | 技能目录已变化，当前映射快照不再适用，请重新生成并确认映射。 |
| `analysis_integrity_error` | 422 | M3 映射覆盖/快照结构/指纹/items/建议/summary 恒等式失败 | 能力差距分析数据完整性校验失败，请重新生成。 |

### 7.4 D04 `errors.codes` 登记清单（P3 需新增/保留）

#### 7.4.1 本轮新增键（P3.1 前端实现时写入 `zh-CN.json`；本轮不改 D04 文件）

新增键集合（键名逐字等于 §7.3 code，值为 §7.3 中文文案）：`career_profile_not_found`、`profile_archived`、`profile_revision_not_found`、`profile_revision_superseded`、`parent_revision_invalid`、`cross_revision_reference`、`skill_evidence_mismatch`、`duplicate_skill_declaration`、`date_year_out_of_range`、`date_order_invalid`、`skill_deprecated`、`contribution_not_found`、`seed_skill_immutable`、`catalog_conflict`、`catalog_seed_conflict`、`skill_mapping_set_not_found`、`mapping_row_not_found`、`analysis_not_confirmed`、`analysis_superseded`、`catalog_snapshot_stale`、`catalog_integrity_anomaly`、`mapping_review_incomplete`、`mapping_integrity_error`、`gap_analysis_not_found`、`analysis_input_not_confirmed`、`analysis_input_stale`、`mapping_not_ready`、`mapping_catalog_stale`、`analysis_integrity_error`。

- 与 D04-R2.3 已有键重叠的 `validation_error`、`idempotency_conflict`、`version_conflict`、`database_unavailable`、`skill_not_found`、`evidence_not_found`、`analysis_not_found`、`skill_deprecated`、`idempotency_key_invalid` 等：沿用/合并为同一键，不重复定义；最终全部键以本表文案为准（D04 U-I18N-01 由 D05 关闭登记；D04 文件本身不被修改）。
- D04 既有 `errors.codes` 文案若与本表不同，P3.1 实施时仅按 D05 登记表补齐/校正 P3 相关键并保留 D04 冻结格式/回退/AST 规则；不得修改 D04 设计文档正文；如架构师要求，以 D04 新版本同步。

#### 7.4.2 P1/P2 专属错误码（D04 完整目录保留，P3 不改语义/状态码）

| code | 归属 | 中文安全文案（D04 目录补充/保留；不用于 P3 响应，除非文中明确继承） |
|---|---|---|
| `job_not_found` | P1 | 岗位不存在或不可访问。 |
| `revision_not_found` | P1 | 岗位修订不存在或不可访问。 |
| `analysis_not_found` | P1/P2/P3 | 岗位分析不存在或不可访问。 |
| `run_not_found` | P1 | 分析任务不存在或不可访问。 |
| `analysis_in_progress` | P1 | 该岗位修订已有进行中的分析任务。 |
| `invalid_evidence` | P1 | 引用证据与原文不一致或无法定位。 |
| `input_budget_exceeded` | P1 | 输入内容超出分析预算。 |
| `provider_unavailable` | P1 | 模型服务暂时不可用，请稍后重试。 |
| `project_not_found` | P2 | 项目不存在或不可访问。 |
| `repository_not_found` | P2 | 代码仓库不存在或不可访问。 |
| `association_not_found` | P2 | 项目与代码仓库的关联不存在。 |
| `project_archived` | P2 | 项目已归档，不能执行此操作。 |
| `workspace_root_unavailable` | P2 | 工作区根目录不可用。 |
| `path_validation_failed` | P2 | 本地路径未通过校验。 |
| `invalid_patch` | P2 | 提交的修改内容无效，请检查后重试。 |
| `idempotency_key_required` | P1/P2 | 请求缺少幂等键，请重试。 |
| `snapshot_not_found` | P2 | 仓库快照不存在或不可访问。 |
| `audit_not_found` | P2 | 工程审计不存在或不可访问。 |
| `repository_unavailable` | P2 | 代码仓库当前不可用。 |
| `audit_not_confirmable` | P2 | 当前审计状态不允许确认。 |
| `audit_already_confirmed` | P2 | 工程审计已确认。 |
| `commit_invalid` | P2 | 提交对象无效。 |
| `object_corrupt` | P2 | 仓库对象数据损坏。 |
| `commit_not_found` | P2 | 提交对象不存在。 |
| `gitdir_outside_workspace` | P2 | Git 目录位于允许的工作区之外。 |
| `boundary_unverifiable` | P2 | 无法确认仓库边界。 |
| `repository_not_git` | P2 | 该目录不是 Git 仓库。 |
| `output_limit_exceeded` | P2 | Git 输出超出允许上限。 |
| `object_limit_exceeded` | P2 | 仓库对象数量超出允许上限。 |
| `stderr_limit_exceeded` | P2 | Git 错误输出超出允许上限。 |
| `git_timeout` | P2 | Git 操作超时。 |
| `git_unavailable` | P2 | Git 服务暂时不可用。 |
| `invalid_verification_status` | P2 | 证据验证状态无效。 |
| `verification_record_required` | P2 | 该证据需要完整的验证记录。 |
| `cross_project_reference` | P2 | 引用不属于当前项目。 |
| `upload_too_large` | P2 | 上传文件超出大小限制。 |
| `upload_storage_full` | P2 | 上传存储空间不足。 |
| `duplicate_evidence_reference` | P2 | 证据引用重复。 |
| `rejected_binary` | P2 | 不允许上传二进制文件。 |
| `rejected_sensitive` | P2 | 文件包含不允许上传的敏感信息。 |
| `upload_commit_uncertain` | P2 | 上传提交结果尚未确认，请稍后重试。 |
| `upload_integrity_failed` | P2 | 上传文件完整性校验失败。 |
| `upload_storage_unavailable` | P2 | 上传存储暂时不可用。 |
| `object_store_outside_workspace` | P2 | 对象存储位置超出允许的工作区。 |
| `config_include_outside_workspace` | P2 | Git 配置引用位于允许的工作区之外。 |
| `object_sha_invalid` | P2 | 对象校验值无效。 |
| `object_type_invalid` | P2 | 对象类型无效。 |
| `metadata_too_long` | P2 | 元数据内容超出长度限制。 |
| `evidence_source_forbidden` | P2 | 当前接口不允许使用该证据来源。 |
| `internal_error` | 全部 | 操作失败，请稍后重试。 |

- 说明：以上 P1/P2 文案作为 D04 完整目录的登记内容；D04 已存在的键保持既有文案时以 D04 冻结目录为准，新增键及 P3 相关键按本表。D04 的 `errors.codes` 只能包含 `^[a-z][a-z0-9_]{0,63}$` 的键，全部符合；`http_<status>` 仅按 D04 模式由前端回退，不写入目录。

### 7.5 D04 错误展示对接约束

1. 前端 `ApiError` 仅使用 `{code,status,requestId}`；对 P3 新错误码通过 `formatApiError` 查 `errors.codes`，未知合法 code 回退 `errors.unknownWithCode`，非法/空 code 回退 `errors.unknown`；不展示后端 `message`、`details` 原文或用户输入。
2. `request_id` 仅当满足 D04 安全正则时在“技术信息”折叠区展示；错误摘要 `role=alert`。
3. P3 表单前端可做基础校验，但服务端为准；服务端 `date_year_out_of_range`/`date_order_invalid` 必须映射到相应中文字段级提示；不要解析/回显 Pydantic 原始 `loc/msg/input`。
4. `details` 不渲染为 UI 主文案；P3.1 前端仅可按白名单展示结构化提示（例如 `changed_inputs` 用对应枚举中文 label 组成“输入已变化”提示），不得展示哈希/ID 以外的敏感内容。

### 7.6 D04 枚举组登记（P3.1 实施时加入 `enums.*`；本轮不改 D04）

| 枚举组 | 值→中文 label（数组顺序即权威展示顺序） |
|---|---|
| `careerProfileStatus` | active→使用中；archived→已归档 |
| `profileRevisionStatus` | draft→草稿；confirmed→已确认；superseded→已被替代 |
| `skillOrigin` | seed→受控种子；user_created→用户自建 |
| `skillStatus` | active→可用；deprecated→已废弃 |
| `assessmentOrigin` | self_declared→用户自评；rule_based→规则评价；manual_review→人工复核 |
| `supportRole` | primary→主要支撑；supporting→辅助支撑；context→仅背景 |
| `evidenceChannel` | user_declaration→用户自述；user_provided_material→用户提供材料；user_project_contribution→用户项目贡献；engineering_record→工程记录 |
| `p2SourceType` | git_metadata→仓库元数据；user_uploaded→用户上传；user_declared→用户声明；agent_reported→Agent 报告；system_verified→系统验证 |
| `referencedFactValidity` | valid→有效；unverified→未验证；rejected→已拒绝；stale→已过期；not_applicable→不适用；unknown→未知 |
| `attributionBasis` | self_declaration→用户自述；profile_record→画像经历记录；external_material→外部材料；project_contribution_declaration→用户贡献声明；user_uploaded→用户上传；user_declared→用户声明；git_metadata_repository_fact_only→仅仓库事实；system_verified_fact_only→仅工程事实验证；agent_reported_not_user_attribution→Agent 报告不证明用户归属；unknown_source_not_attributed→来源未知无法归属 |
| `supportLimitReason` | context_only→仅背景；agent_reported_not_user_attribution→Agent 报告不证明用户归属；git_metadata_no_user_attribution→仓库事实不证明用户归属；system_verified_fact_only→仅证明工程事实；unknown_source_not_attributed→来源未知无法归属；evidence_rejected→证据已拒绝；evidence_stale→证据已过期；unknown_fact_validity→事实验证状态未知 |
| `dateOrderStatus` | definite_valid→顺序确定；indeterminate→精度不足无法确定；open_ended→至今；not_comparable→无法比较 |
| `dateOrderReason` | missing_start→开始日期未填写；end_unknown→结束日期未填写；current_no_end→至今；precision_overlap→精度重叠 |
| `mappingSetStatus` | draft→草稿；active→生效中；superseded→已被替代 |
| `mappingStatus` | mapped→已映射；unmapped→未映射；ambiguous→待审核候选 |
| `mappingMatchMethod` | exact_key→键精确匹配；exact_name→名称精确匹配；exact_alias→别名精确匹配；normalized_name→规范化名称匹配；normalized_alias→规范化别名匹配；technology_candidate→技术标签候选；manual_selection→人工选择；none→无 |
| `mappingConfidence` | high→高；medium→中；low→低；none→无 |
| `mappingReviewStatus` | not_required→无需审核；needs_review→待审核；approved→已通过；rejected→已驳回 |
| `mappingResolutionStatus` | matched→已匹配；rejected_only→仅驳回记录；ambiguous→候选未决；unmapped→未映射 |
| `gapAnalysisStatus` | draft→草稿；confirmed→已确认；superseded→已被替代 |
| `gapItemKind` | no_gap→无明显差距；skill_gap→技能差距；evidence_gap→证据差距；info_unknown→信息未知；requirement_unresolved→岗位要求未映射 |
| `recommendationKind` | develop_skill_and_evidence→提升技能并补充证据；provide_supporting_evidence→补充支撑证据；declare_or_assess_skill→补充技能声明或评价；complete_skill_mapping→补充岗位要求映射 |
| `gapPriority` | high→高；medium→中；low→低 |
| `levelStatus` | met→达到；below→低于；unknown→未知 |
| `requirementType` | required→必需；preferred→优先；unspecified→未指定 |
| `requirementImportance` | critical→关键；high→高；medium→中；low→低；unknown→未知 |

- 枚举值必须与后端/数据库代码逐字一致；不得在前端组件内另建 `*_LABELS` 映射或依赖 JSON 对象键顺序；未知枚举回退 `common.unknownValue`/`common.unknownValueWithCode`；以上组名如与 D04 已存在组冲突，以 D04 冻结组名/顺序为准，并在 D05 回执中登记映射，不存两套展示常量。

### 7.7 G04 验收测试设计（NOT RUN）

| 测试 ID | 类型 | 场景 | 预期 |
|---|---|---|---|
| T-D05-G04-P01 | 正向 | 每个 P3 成功响应/错误响应结构 | 成功含预期字段；错误体含 `{code,message,request_id}`（details 可选白名单）；无堆栈/用户输入原文 |
| T-D05-G04-P02 | 正向 | 所有 P3 新 code 在 D04 登记表有中文文案且键符合正则 | 无缺键、无重复键、无 `http_` 字面键；前端 `formatApiError` 均命中安全文案 |
| T-D05-G04-P03 | 正向 | A12 写响应矩阵：逐一调用 P3 写端点检查成功响应与幂等 `response_json` 形状 | 除 M2-09 review 外，全部写端点返回摘要 DTO（ID/版本/状态/指纹/计数），ledger 仅存该摘要；M2-09 是唯一例外，按 D02 返回 `{rows, summary}`，rows 含 `review_note`/`candidates`/`match_basis`，ledger 原样存该完整响应 |
| T-D05-G04-P04 | 正向 | M2-02～M2-05 写响应契约（R1.3 / R13-01）：四个端点成功响应与 `idempotency_records.response_json` 结构 | 201/200 响应均为 `SkillMutationSummary`（仅 `id, skill_key, origin, status, updated_at`）；ledger 保存相同 DTO；同 key 重放与首次响应逐字段一致；响应与 ledger 均不含 `description`/`aliases`/`category`/`name`/`taxonomy_version`；`GET /skills` 完整目录读取不受影响 |
| T-D05-G04-N01 | 反向 | 各写端点缺 key/空白 key/超长 key | 422 validation_error/idempotency_key_invalid；无库存变化 |
| T-D05-G04-N02 | 反向 | 请求体附加 owner_id/created_by/assessment_origin/rule_version/id/version/指纹/skill_key（PATCH）等 | 422 validation_error；extra=forbid；不写库 |
| T-D05-G04-N03 | 反向 | Pydantic/FastAPI 类型错误/缺字段/枚举非法/UUID 非法/limit 越界 | 统一 422 validation_error；不是默认 `{detail:[...]}`；不泄输入 |
| T-D05-G04-N04 | 反向 | 各端点校验优先级（§7.2）：如 archived + 非法字段、M2 anomaly + needs_review、M3 non-draft + archived | 返回 §7.2 指定优先错误；状态/ledger 不变 |
| T-D05-G04-N05 | 反向 | 同一 `skill_not_found`/`evidence_not_found` 在直接资源与 M1 引用上下文 | HTTP 状态与消息按 §7.3 context 返回；D04 文案一致且安全 |
| T-D05-G04-N06 | 反向 | 错误 details 注入含用户文本的触发场景 | details 仅白名单字段；无原始输入/正文/路径/哈希外泄 |
| T-D05-G04-N07 | 反向 | M2-09 review 响应/ledger/隐私边界：响应含 `review_note`；同 key 重放；检查应用日志、错误 details、D04 文案及其他写端点响应/ledger | 响应与重放原样返回 `{rows, summary}`（含 `review_note`）；仅 M2-09 ledger 含完整 rows；其他写端点 ledger 仅摘要；`review_note` 不出现在日志/错误 details/D04 文案；导出/清除按 §10.6–§10.8 边界 |
| T-D05-G04-N08 | 反向 | A12/`review_note` 允许路径与保留边界矩阵（R1.2 / R12-04、R12-05）：M2-09 review 写入含哨兵文本的 `note`，生成 M3 分析；枚举 M2-08 GET、M2-09 响应及同 key 重放、M3-07 GET `/snapshot`、M3-05 GET `/items?include_rejected_history=true`、M3-04/列表、M1/M3 写响应与 ledger、应用日志、错误 details、`message`、D04 文案；再按 §10.8 检查 owner 清除范围 | 仅 D02/D03 冻结契约允许路径出现哨兵文本（M2-08 rows、M2-09 响应/重放、M3-07 完整快照、M3-05 `include_rejected_history=true` 的 `rejected_candidates`）；M1/M3 摘要写响应与 ledger、日志、错误 details、`message`、D04 文案均不出现；owner 清除范围不含 M2 行与 M2-09 幂等记录（`skill_mapping_set` 记录保留），M3 快照副本随 owner M3 图删除；与 §3.6/§6.6/§10.7 第 5 条/§10.8 一致 |
| T-D05-G04-N09 | 反向 | P3 全部写端点 A12 唯一例外矩阵（R1.3 / R13-01）：逐一枚举 M1/M2/M3 写端点，比对成功响应与 ledger `response_json` | M2-09 review 返回 `{rows, summary}`（唯一非摘要写响应例外）；M2-02～M2-05 只返回 `SkillMutationSummary`；其他 M1/M2/M3 写端点只返回各自摘要 DTO；不存在其他未经批准的完整响应例外 |
| T-D05-G04-B01 | 边界 | 长度/范围边界（title 1/200、skill_key 正则、note 500、aliases 20、版本号、limit 200/201、offset 0） | 边界值通过/越界 422 |
| T-D05-G04-I01 | 集成 | 前端 API 客户端消费 P3 错误码（D04 设计实现后） | 已知码/未知安全码/非法码/`http_<status>` 回退符合 D04；不展示后端 message |
| T-D05-G04-I02 | 集成 | P1/P2 既有端点错误契约回归 | 状态码/code/消息行为不被 P3 helper 改变 |

## 8. D05-G05 — 评价来源权限、唯一性与 `RuleAssessmentService` 内部通道

### 8.1 评价来源权限矩阵（实现 D01 §11）

| assessment_origin | 允许创建者/通道 | 公开 HTTP 可否触发 | 写入时机 | rule_version | 语义与限制 |
|---|---|---|---|---|---|
| `self_declared` | 用户自评（服务端按修订内容派生） | 可以间接触发：请求仅提交 `profile_skills[].self_assessed_theory_level/practice_level`；服务端置 origin | 仅随创建修订事务 | NULL | 与 profile_skills 自评一致的快照；NULL=未知；不标为已验证 |
| `rule_based` | 仅进程内 `RuleAssessmentService`（无公开路由/无公开 endpoint） | 不可以；请求出现 `rule_based`/`assessment_origin`/`rule_version` 字段 →422 validation_error | 仅随创建修订事务由服务调用生成 | 必填，固定 `m1-assessments-1.0` | 确定性规则评价，**不是**系统验证用户能力；独立 origin 行与自评并存；不覆盖自评 |
| `manual_review` | 用户显式人工复核动作（服务端按 `manual_review` 对象标记 origin） | 可以仅通过修订创建内的显式 `manual_review` 动作；不接受 origin/rule_version 字段 | 仅随创建修订事务 | NULL | 人工复核结论仍属用户侧评价；不产生系统验证标记 |

- **不存在** `system_verified` 评价来源；数据库 CHECK `ck_skill_assessments_origin` 仅允许三值；`system_verified` 插入 →DB CHECK 失败；公开 API 不提供该值时 422。
- 评价行创建后不可更新/删除；修改评价 = 创建新修订（新 `profile_skill_id`/新行 UUID）；旧修订与旧评价永远保留供历史读取。
- 公开 Schema **永不**包含 `assessment_origin`、`rule_version`、`system_verified`、`profile_skill_id`、`assessment_id`；所有 Pydantic 模型 `extra=forbid`。`manual_review` 是动作对象，不含 origin/rule_version；对象内出现额外键（含 `assessment_origin`/`rule_version`）→422。

### 8.2 修订创建中的评价生成规则（服务端；同一事务）

1. 先根据请求 `profile_skills[]` 生成 `profile_skills` 行（UUID、同修订唯一 skill_id）。
2. **自评评价行（`self_declared`）**：若该 profile_skill 的 `self_assessed_theory_level` 或 `self_assessed_practice_level` 至少一个非 NULL，则服务端自动插入一条 `skill_assessments`：`assessment_origin=self_declared`，`rule_version=NULL`，`assessed_theory_level=self_assessed_theory_level`，`assessed_practice_level=self_assessed_practice_level`，`summary=NULL`。两个维度均 NULL 时不插入 self_declared 行（D03 消费候选仍把该来源视为 NULL）。
   - 不需要用户再提交 self_declared 分数；公开输入没有独立的 self_declared 评价字段，从根源消除 `assessment_mismatch`；不定义/不返回 `assessment_mismatch` 错误码。
3. **人工复核行（`manual_review`）**：若该 profile_skill 的 `manual_review` 对象非 null，则插入一条：`assessment_origin=manual_review`，`rule_version=NULL`，`assessed_theory_level`/`assessed_practice_level` 取对象值（可分别 null；两者均可 null 表示复核后仍未知），`summary` 取对象 `summary`（≤20000，可为 null）。没有 `manual_review` 对象则不插入。每次修订创建最多一个该对象（Schema 单值）。
4. **规则评价行（`rule_based`）**：调用内部 `RuleAssessmentService.evaluate(...)`（§8.4）得到 `(rule_theory, rule_practice)`；若两者至少一个非 NULL，则插入一条：`assessment_origin=rule_based`，`rule_version="m1-assessments-1.0"`，`assessed_*` 为规则输出，`summary=NULL`。两者均 NULL 不插入行。算法只读取该 profile_skill 的 `self_assessed_*`，不读取 evidence/P2/manual_review/catalog/时间/随机数。
5. 所有评价行与修订/子行在同一事务内写入；任何一条插入失败（含唯一冲突）→整事务回滚，不产生修订/子行/评价/证据；不写成功 ledger。生成完成后计算 M1 内容指纹（包含全部评估行，含 rule_based 的 rule_version）并自检。

### 8.3 同一来源评价记录的唯一性与选择规则（D05-A06）

1. **数据库唯一性**：`skill_assessments` 的唯一约束 `uq_skill_assessments_skill_origin UNIQUE(profile_skill_id, assessment_origin)`（D01 §5.8）是最终裁决：每个 `profile_skill` 在每个 `assessment_origin` 上至多 1 行。因 `profile_skill_id` 是修订内新行 UUID，唯一性作用域是“同一修订的同一技能声明”，不同修订之间各自独立、允许同来源各一行。
2. **请求层唯一性**：`profile_skills[].skill_id` 在同一修订请求内必须唯一 → 重复则 422 `duplicate_skill_declaration`；`manual_review` 只能是单个对象，结构上不会出现同来源多条；`self_declared` 与 `rule_based` 由服务端每技能至多生成一条（循环一次、无重复路径）。
3. **不存在“同来源多条取一条”的业务规则**：若数据异常/绕过约束导致同一 `(profile_skill_id, assessment_origin)` 出现多行，读到多条时 **fail-closed**：M1 读取返回 500 `internal_error`（不任意挑一行）；M3 生成/确认在评价候选构建阶段返回 422 `analysis_integrity_error`（不静默取最大值/第一条）。不得用 `ORDER BY ... LIMIT 1` 掩盖重复。
4. **跨来源选择规则（D03 §6.3.2 冻结，不修改）**：对每个 `profile_skill` 的**理论/实践维度分别、独立**按固定优先级取首个非 NULL 值并记录 `level_source`：
   1. `skill_assessments` where `assessment_origin='manual_review'` 且该维度 `assessed_*_level IS NOT NULL`；
   2. `assessment_origin='rule_based'` 且该维度非 NULL；
   3. `assessment_origin='self_declared'` 且该维度非 NULL；
   4. `profile_skills.self_assessed_*_level IS NOT NULL`；
   5. 全部无 → NULL（未知）。
   - 高优先级来源该维度为 NULL 时继续查更低优先级；一个维度选中不代表另一个维度选中；两个维度可来自不同来源。
   - 不取最大/平均/加权/总分；未选中来源的候选值仍必须全部进入 D03 `level_evaluation_json.candidates[]`（`manual_review`,`rule_based`,`self_declared`,`self_assessed`，缺失来源以 null 记录）。
   - NULL 不折算 0；`profile_skills` 行不存在或两维 NULL → unknown。
5. **自评行重复生成的可能性消除**：`RuleAssessmentService` 与 self_declared 生成只发生在修订创建循环内、每个 `profile_skill` 恰好调用一次；未来任何新通道/重新评价必须新修订，不得对既有修订行 `INSERT/UPDATE`；不允许新增 `system_verified`。
6. **跨修订选择注意**：M3 只读取快照引用的 `career_profile_revision_id` 内的 profile_skills/assessments/evidence；不得把同一画像其他修订的评价混入（M1 只读该修订）。

### 8.4 `RuleAssessmentService` 内部通道与规则版本（D05-A02）

1. **位置与形态**：计划位于 `apps/api/app/services/rule_assessment_service.py`，为进程内确定性纯函数（可注入于 `CareerProfileService.create_revision`），不注册 FastAPI router、不出现在 OpenAPI、不接受外部请求/文件/环境输入、不访问网络/LLM/P2 表。仅 Service 内部调用；公开 API 无法触达。
2. **接口（设计契约）**：
```python
class RuleAssessmentService:
    RULE_VERSION = "m1-assessments-1.0"
    def evaluate(
        self, *,
        self_assessed_theory_level: int | None,
        self_assessed_practice_level: int | None,
    ) -> tuple[int | None, int | None]: ...
```
   - 允许输入为 None 或 0..4（调用前已由 Schema/DB 校验；非法值视为内部错误，不静默修正）。
   - 返回 `(theory, practice)` 与输入逐维相同（0..4 或 None）。
3. **`m1-assessments-1.0` 规则内容（冻结提案，待架构师复审确认）**：
   - 只做“用户显式声明的保守规则化镜像”：`rule_theory = self_assessed_theory_level`；`rule_practice = self_assessed_practice_level`；不改写、不推导、不结合 evidence、不读取 manual_review、不根据 P2 对象状态、不使用时间/随机值/目录/顺序。
   - 若两维均为 NULL → 返回 `(None, None)`，不插入 rule_based 行；否则返回原值（0 是合法明确值，保留 0；NULL 不折算 0）。
   - 该规则不把证据、`system_verified`、`agent_reported` 或人工复核自动升级为规则评价；规则评价与 self_declared 值相同的意义是提供**独立 origin 的确定性留痕**、保证 M3 优先级链可审计，同时绝不提高声明等级。未来如需证据驱动规则，必须新建 `rule_version`（例如 `m1-assessments-2.0`）与设计变更，且不得违反 D01 §6/§11 不升级边界；不得原地修改 `m1-assessments-1.0` 语义。
4. **与 M3 优先级的关系**：由于 rule_based 与 self_declared 镜像同值，D03 选择 rule_based 不会改变等级；manual_review 若非 NULL 仍优先；`profile_skills.self_assessed_*` 仍作为兜底。此决策不改变 D03 阈值/优先级/`level_evaluation` 结构，只落地 D01 预留的 M1 内部规则内容/版本。
5. **测试直接调用边界**：测试可 import `RuleAssessmentService` 做纯函数断言（不通过 HTTP）；路由表/OpenAPI 断言无 rule assessment endpoint；公开请求尝试 `rule_based`/`assessment_origin`/`rule_version` 字段 →422。

### 8.5 与 P2 证据信任模型的关系

- M1 不创建/修改 P2 证据，不将 P2 `verification_status` 写成 `skill_assessments` 或升级 origin；`evidence` 引用只读 ID，派生视图按 D01 §6 当前读取（M1 详情）或消费时点固化（M3 快照）。
- `system_verified` 工程事实只能证明工程事实，不能生成/提升任何评价来源；`git_metadata`/`agent_reported` 归属不合格；`context` 不计充分性。M3 以 `counts_as_capability_support` 只统计可归属且事实有效的行，不读 `skill_assessments` 的来源伪造。
- M1 响应/日志/错误不得暗示“已系统验证用户能力”；界面中文标签按 D04 枚举（用户自评/规则评价/人工复核），不得出现“系统验证能力”标签。

### 8.6 G05 验收测试设计（NOT RUN）

| 测试 ID | 类型 | 场景 | 预期 |
|---|---|---|---|
| T-D05-G05-P01 | 正向 | 创建修订含自评两维非空 | 服务端生成 self_declared 行，值等于 profile 自评，rule_version NULL |
| T-D05-G05-P02 | 正向 | 创建修订含 manual_review 对象（含两个维度/单个维度/两维 NULL） | 生成 1 条 manual_review 行，origin/rule_version 正确，summary 正确 |
| T-D05-G05-P03 | 正向 | 自评非空触发 RuleAssessmentService | 生成 rule_based 行，rule_version=`m1-assessments-1.0`，值逐维等于自评；与 self_declared 并存 |
| T-D05-G05-P04 | 正向 | 两维均 NULL 的技能声明 | 不生成 self_declared/rule_based 行；若 manual_review 显式存在则仍可生成该行（两维 NULL） |
| T-D05-G05-P05 | 正向 | 同技能同时有 manual_review/rule_based/self_declared/self_assessed | 四条候选均保留；M3 每维按优先级选择 |
| T-D05-G05-N01 | 反向 | 公开请求体/嵌套 manual_review 出现 `assessment_origin`/`rule_version`/`system_verified` | 422 validation_error，extra=forbid，不落库 |
| T-D05-G05-N02 | 反向 | 直接 HTTP 猜测 `/rule-assessments` 等端点/调用任何公开端点创建 rule_based | 404/405；无对应路由；OpenAPI 无路径 |
| T-D05-G05-N03 | 反向 | 篡改/构造 DB 插入 `assessment_origin='system_verified'` | DB CHECK 拒绝 |
| T-D05-G05-N04 | 反向 | 构造同一 profile_skill 同 origin 两行（违反唯一约束） | DB 唯一约束拒绝；公开输入不可达；绕过夹具被 M3 读取时 fail-closed `analysis_integrity_error` |
| T-D05-G05-N05 | 反向 | 请求 `profile_skills[]` 重复 skill_id | 422 duplicate_skill_declaration；无修订/子行写入 |
| T-D05-G05-N06 | 反向 | 公开请求替用户设置 self_declared 高分/伪造 manual_review 以外来源 | 无字段可表达；额外字段 422；不能覆盖服务端生成值 |
| T-D05-G05-B01 | 边界 | 自评 0、4、NULL 各自组合；manual_review 两维 NULL/0/4 | 0 保留；NULL 不折算 0；规则返回 (None,None) 时不插入 rule_based；manual_review 空结论可插入 |
| T-D05-G05-B02 | 边界 | 修改 `m1-assessments-1.0` 规则输入外的任何证据/P2/时间/目录 | rule_based 输出不变（纯函数确定性）；无外部依赖 |
| T-D05-G05-I01 | 集成 | 新修订确认后 M3 读取 `level_evaluation_json.candidates[]` | 含四个来源候选（缺失为 null）；level_source/known_level 按优先级；阈值比较符合 D03 |
| T-D05-G05-I02 | 集成 | 仅 `git_metadata`/`system_verified`/`agent_reported`/`context` 证据的技能 | 不产生/不提升评价来源；M3 supporting_count=0（或按实际），不显示系统验证能力 |

## 9. D05-G06 — 日期精度、1000–9999 年份边界、序列化与展示契约

### 9.1 API 字段外形（D05-A03）

- **教育/工作记录**：输入/输出平级字段 `start_date`, `start_date_precision`, `end_date`, `end_date_precision`, `is_current`；输出额外派生字段 `date_order_status`, `date_order_reason`（均在记录对象层级）。
- **职业目标**：`target_date`, `target_date_precision`；不输出 `date_order_status`/`date_order_reason`（无起止比较；D03 `date_context` 中职业目标这两个字段为 null）。
- 日期输出格式统一 `YYYY-MM-DD`（4 位年、2 位月、2 位日）；`month` 精度存储/输出为当月 `01` 日但保留 `precision="month"`；前端只按 precision 展示 `YYYY/MM`，不把 01 日当精确日。NULL 日期必须与 precision 一起为 null，表示未填写/未知，禁止用 1970-01-01 或当前日期占位。
- 输入只接受完整 `YYYY-MM-DD`（4 位年，含前导零）；`month` 精度时日期必须为当月 01 日；输入不接受 `YYYY-MM`/`YYYY/MM/DD`/带时间/空白/无前导零/非公历日期；日格式不匹配或不存在（如 2026-02-30）→422 `validation_error`。**年份越界（含 `0000-01-01`、`0999-12-31`）→422 `date_year_out_of_range`，先于完整公历解析，见 §9.2（R1.1 / G06 修正）；年份非四位或含非 ASCII 数字（如 `10000-01-01`、全角/阿拉伯-印度数字）属语法/格式错误 →422 `validation_error`，不属于年份越界（R1.2 / R12-06）**。**R1.3 / R13-03：输入匹配采用完整字符串匹配 `re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value)`；前后空白、末尾 `\n`/`\r\n` 换行、前导换行、五位年份、Unicode 数字均拒绝 →422 `validation_error`；服务端不得在匹配前 `strip()` 静默接受；前端日期控件只提交规范化后的 `YYYY-MM-DD`（无首尾空白）**。P3.1 前端日期控件负责按精度拼出 `YYYY-MM-01` 后提交。

### 9.2 写入校验顺序与算法（服务端强制层）

对每个教育/工作记录（R1.1 / G06：年份范围检查先于完整公历解析；R1.2 / R12-06：ASCII 数字正则，明确 `10000-01-01` 属格式错误；R1.3 / R13-03：语法步骤采用完整字符串匹配 `re.fullmatch`，拒绝空白与换行）：

1. **语法（仅对非空日期；R1.3 完整字符串匹配）**：`re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value)`（仅 ASCII 数字 0–9、整串匹配；**不使用 `\d`**，因其匹配 Unicode 十进制数字如全角/阿拉伯-印度数字；**不得使用带 `$` 的 `re.match`/`re.search`**，因 Python 中 `$` 允许末尾换行；**不得在匹配前对输入 `strip()`/trim**；前导零必须）；不匹配（含 `10000-01-01` 五位年、非 ASCII 数字、`YYYY-MM`/`YYYY/MM/DD`/带时间/前导或尾随空白/末尾换行/CRLF/前导换行/非 4 位年）→422 `validation_error`。此步不解析日历；NULL 日期跳过步骤 1–3，仅由步骤 4 成对校验。
2. **年份范围（非空日期；必须先于完整公历解析；R1.2 仅对四位语法已通过的输入）**：从步骤 1 通过的四位 ASCII 年份提取整数；若 `year < 1000`（含 `0000`、`0999`）→422 `date_year_out_of_range`（例：`0000-01-01`、`0999-12-31` 必须返回 `date_year_out_of_range`，不得先被标准日期解析归为 `validation_error`；`1000-01-01`、`9999-12-31` 继续）；`year > 9999` 在四位语法下经公开输入不可达（`10000-01-01` 已在步骤 1 返回 `validation_error`），`>9999` 分支仅作内部防御保留。month 精度存 `YYYY-MM-01`，不改变年份，规范化后同样适用。
3. **完整公历解析（非空日期）**：按严格公历校验年月日与闰年（如 `2026-02-30`、非闰年 `02-29`、月份 `13` →422 `validation_error`；年份已在步骤 2 拒绝，不再回退为年份错误）。
4. **成对**：`(start_date IS NULL) == (start_date_precision IS NULL)`；`end` 同理；缺一/多一 →422 `validation_error`。
5. **精度值**：precision ∈ `{day, month}`；`month` 时日期日必须为 `01`，否则 →422 `validation_error`。
6. **至今/结束**：`is_current=true` 要求 `end_date` 与 `end_date_precision` 均为 NULL；否则 →422 `validation_error`。`is_current=false` 且 end 为 NULL 合法（end_unknown）。`is_current` 缺省 false。
7. **顺序（仅 start/end 均非空时）**：按 §9.3 区间比较；确定非法 →422 `date_order_invalid`；indeterminate 允许保存；缺失/至今按优先级直接给状态（不比较）。
8. 年份与顺序同时出问题时先返回 `date_year_out_of_range`（步骤 2 先于步骤 7）。年份越界与非法月日同时存在（如 `0000-13-01`）时按步骤 2 先返回 `date_year_out_of_range`（年份先于日历解析）；`10000-13-01` 因步骤 1 语法失败先返回 `validation_error`（格式错误先于年份/日历）。

职业目标：同样语法（仅 ASCII、整串匹配 `re.fullmatch`，R1.3）/年份范围/公历解析/成对/精度（越界 `date_year_out_of_range`）；无顺序比较、无 `is_current`。输入 `0000-01-01` → `date_year_out_of_range`；`2026-02-30`、`10000-01-01`、非 ASCII 数字、空白/换行输入 → `validation_error`。

### 9.3 日期顺序状态算法（D01 §10 第 4 条；派生不落库）

1. 区间映射：`day` → `[D, D]`；`month` → `[当月首日, 当月最后一日]`（使用公历月末，含闰年）。
2. 第一层（缺失/至今，优先级高于区间比较）：
   - `start_date IS NULL`（无论 is_current/end）→ `not_comparable` / `missing_start`；
   - 否则若 `is_current=true` → `open_ended` / `current_no_end`（end 必为 NULL 已校验）；
   - 否则若 `end_date IS NULL` → `not_comparable` / `end_unknown`；
   - 上述均不满足则进入第二层。
3. 第二层（start/end 均非空）：设开始区间 `[s_min,s_max]`、结束区间 `[e_min,e_max]`：
   - `s_min > e_max` → `definite_invalid`（仅校验拒绝，→422 `date_order_invalid`，不落库、不作为输出状态）；
   - `s_max <= e_min` → `definite_valid` / NULL；
   - 否则（`s_min <= e_max` 且 `s_max > e_min`）→ `indeterminate` / `precision_overlap`（允许保存，不伪造确定顺序）。
4. 状态/原因枚举全集（输出）：`date_order_status ∈ {definite_valid, indeterminate, open_ended, not_comparable}`；`date_order_reason ∈ {missing_start, end_unknown, current_no_end, precision_overlap, NULL}`；二者组合按上述唯一映射。`definite_invalid` 永不落库/输出。
5. 教育/工作响应、M3 `date_context[]` 均必须保存/输出该派生字段；职业目标目标日期在 date_context 中顺序状态/原因为 null。
6. 计算为纯函数（`date_rules.py`），不依赖当前日期/时区/本地化；DB CHECK 只拒绝确定非法（`start_min <= e_max` 等价表达式）并兜底年份/精度/当前约束；Service 校验为强制层。

### 9.4 D04 展示/格式化对接

1. `DATE` 仅交给 D04 `formatCalendarDate(date, precision)`；`month` 显示 `YYYY/MM`（不显示日）；`day` 显示 `YYYY/MM/DD`；null → `common.unknownDate`；非法/越界 → `common.invalidDate`。P3 API 返回的日期已是规范存储值，前端仍按 D04 防御解析。
2. 日期范围只能通过 D04 `formatDateRange(start, startPrecision, end, endPrecision, isCurrent)` 展示，模板全部来自 `common.dateRange*`；映射：
   - `open_ended/current_no_end`（start 存在，is_current=true）→ `common.dateRangeOpen`（`{start} 至今`）；
   - `definite_valid` 或 `indeterminate`（start/end 存在，isCurrent=false）→ `common.dateRange`（`{start} 至 {end}`）；`indeterminate` 与 `definite_valid` 展示形式相同但不附加顺序断言，不用作排序/推断；
   - `not_comparable/end_unknown`（start 存在，end 空，isCurrent=false）→ `common.dateRangeEndUnknown`（`{start} 至 结束日期未填写`），不得只显示开始日期；
   - `missing_start` → 按 D04 矩阵对应 `dateRangeStartUnknownOpen`/`dateRangeStartUnknown`/`dateRangeBothUnknown`；不生成虚假开始日期。
3. `date_order_status`/`date_order_reason` 作为可选徽章/说明由 D04 枚举组 `dateOrderStatus`/`dateOrderReason` 渲染；前端不得自行重新推导/覆盖服务端状态；`date_order_reason` 为 NULL 时不展示原因。
4. 职业目标无顺序状态，仅展示 `target_date`（按 precision）或“未填写”；不得用起止范围 formatter 渲染单个目标日期。
5. `TIMESTAMPTZ`（created_at/updated_at/confirmed_at/reviewed_at 等）使用 D04 `formatInstant` 按运行时本地时区展示；P3 统一返回带偏移 UTC ISO-8601（`+00:00`），前端不得用 `formatCalendarDate` 或裁剪字符串展示。Git 原始时间属于 P2，P3 不新增/不转换。
6. D04 formatter 年份范围 1000–9999；P3 服务端保证不输出越界日期；若读取到损坏数据越界，前端显示 `common.invalidDate` 而非崩溃。

### 9.5 M3 对四状态的消费（D03 §6.5 已冻结，D05 实现核对）

| 状态/原因 | M3 快照/API 处理 | 禁止推断 |
|---|---|---|
| `definite_valid` / null | 原样进入 `date_context[]` 与响应快照；可作确定先后（`m3-rules-1.0` 当前不依赖日期） | 不得把 month 01 日展示为精确日/推断具体日 |
| `indeterminate` / `precision_overlap` | 原样保存/展示；标记精度不足 | 不断言结束≥/＜开始；不用于严格排序/先后规则 |
| `open_ended` / `current_no_end` | 展示“至今”；end 保持 null | 不补结束日期；不推断结束早于开始 |
| `not_comparable` / `missing_start`、`end_unknown` | 显式缺失/未知；end_unknown 按 D04 模板 | 不推断先后、不补日期、不替换 1970-01-01/当前日期；不把 end_unknown 只显示开始日期 |

- `m3-rules-1.0` 判定不依赖经历先后/日期；四状态仍必须完整进入 `input_snapshot_json.date_context[]`、`date_context_digest`、M3 快照 API，不得因不影响 item_kind 就丢弃/折叠。M3 API 详情 item 的 `detail.date_context_ref` 按 D03 引用快照，不内联日期。
- 未来依赖日期的规则须新 `rule_version` 并按 D03 §6.5 全四状态定义+测试；D05 不修改 `m3-rules-1.0`。

### 9.6 G06 验收测试设计（NOT RUN）

| 测试 ID | 类型 | 场景 | 预期 |
|---|---|---|---|
| T-D05-G06-P01 | 正向 | 合法日期对/月份精度/至今/结束未知/开始未知/目标日期分别创建修订 | 落库规范化；响应含正确 precision/派生 state/reason；目标无顺序字段 |
| T-D05-G06-P02 | 正向 | 年份 1000-01-01 与 9999-12-31（day/month） | 接受；month 9999-12-01 接受；响应/展示正常 |
| T-D05-G06-P03 | 正向 | 四状态用例集（D01 §10 示例） | definite_valid/indeterminate/open_ended/not_comparable 及 reason 与 D01 完全一致 |
| T-D05-G06-N01 | 反向 | 年份 0999/0000/小于 1000 | 422 date_year_out_of_range；不落库；month 规范化后检查同样拒绝 |
| T-D05-G06-N02 | 反向 | 日期格式非法/不存在日期（2026-02-30、非闰年 2/29、月份 13）/month 非 01 日/带时间/`YYYY-MM` | 422 validation_error |
| T-D05-G06-N03 | 反向 | date/precision 不成对；is_current=true 带 end_date/precision | 422 validation_error；不落库 |
| T-D05-G06-N04 | 反向 | 确定非法（start_min > end_max）多种精度组合 | 422 date_order_invalid；DB CHECK 同样拒绝 |
| T-D05-G06-N05 | 反向 | 任意 M3 入口篡改 date_context 顺序/状态/补日期 | 确认完整性校验失败 422 analysis_integrity_error；不切换状态 |
| T-D05-G06-B01 | 边界 | 跨精度重叠（month-month 同月、day-month 同月、month-day 同月） | 判 indeterminate/precision_overlap，允许保存；输出不排序断言 |
| T-D05-G06-B02 | 边界 | 闰年 2024-02-29 / 非闰 2025-02-29；月末区间 2026-09-month [09-01,09-30] | 前者按精度合法/非法；区间比较正确 |
| T-D05-G06-B03 | 边界 | `start_date=NULL` + is_current=true/end 存在各组合 | 状态优先级 missing_start 优先；不推断 |
| T-D05-G06-B04 | 边界 | 年份优先校验顺序矩阵：`0000-01-01`、`0999-12-31`、`1000-01-01`、`9999-12-31`、`2026-02-30`、`0000-13-01` | `0000-01-01`/`0999-12-31`/`0000-13-01` → 422 `date_year_out_of_range`（先于完整公历解析，不是 validation_error）；`1000-01-01`/`9999-12-31` 接受；`2026-02-30` → 422 validation_error；均不落库 |
| T-D05-G06-B05 | 边界 | ASCII 与年份上界格式矩阵（R1.2 / R12-06）：`10000-01-01`、`10000-13-01`、全角数字 `２０２６-０１-０１`、阿拉伯-印度数字 `٢٠٢٦-٠١-٠١`、`+2026-01-01`、`2026-1-1`、`026-01-01`、正常 ASCII `2026-01-01`（含 `0000-01-01`、`0999-12-31` 对照） | `10000-01-01`/`10000-13-01`/全部非 ASCII 数字/非四位格式 → 422 `validation_error`（格式错误，**不走** `date_year_out_of_range`）；`0000-01-01`/`0999-12-31` → 422 `date_year_out_of_range`；`2026-01-01` 接受；均不落库；语法断言为 R1.3 完整匹配实现 `re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value)`（B05 全部场景与预期保留，仅正则断言表述随 R1.3 同步） |
| T-D05-G06-B06 | 边界 | 日期完整字符串匹配矩阵（R1.3 / R13-03）：`2026-01-01`、`2026-01-01\n`、`2026-01-01\r\n`、`\n2026-01-01`、` 2026-01-01`、`2026-01-01 `（经 API JSON 字符串与 Service 直接调用两条路径） | `2026-01-01` 接受；其余全部 422 `validation_error`（不 trim、不 strip、不落库、不写 ledger）；实现断言使用 `re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value)` |
| T-D05-G06-I01 | 集成 | 创建含全四状态的 M1 修订→M3 生成→确认→快照读取 | date_context 完整保留四状态/原因；input_fingerprint 覆盖 date_context_digest；历史复现一致 |
| T-D05-G06-I02 | 集成 | D04 格式化（实现后）对 P3 日期字段/四状态展示 | 年份 1000/9999 正常；end_unknown 显示“结束日期未填写”；open_ended 显示“至今”；indeterminate 不做顺序断言 |

## 10. D05-G07 — Migration `0007+` 规划与个人数据治理

### 10.1 迁移总体原则

1. 既有迁移 `0001`–`0006` 完全冻结，不修改/不重写；P3 新增迁移为手写 Alembic 修订，按依赖顺序增量建表；所有列默认值沿用仓库现有约定由应用侧生成（`_utcnow`/UUID/默认状态在 ORM/Service 赋值，迁移不添加 `server_default`）；枚举用 `VARCHAR + CHECK`，不创建 PostgreSQL 原生 ENUM 类型；所有外键 `ON DELETE RESTRICT`。
2. 迁移链：`0001`(baseline) → `0002`(P1 7 表) → `0003`(P2-T1 3 表) → `0004`(P2 git 2 表) → `0005`(P2 evidence 1 表) → `0006`(P2 audit/contribution 3 表) → **`0007_p3_career_profile`**（M1 9 表）→ **`0008_p3_skill_mapping`**（M2 2 表）→ **`0009_p3_gap_analysis`**（M3 3 表）。head = `0009`。
3. 迁移文件计划路径：`apps/api/migrations/versions/0007_p3_career_profile.py`、`0008_p3_skill_mapping.py`、`0009_p3_gap_analysis.py`（P3.1 实施创建；本轮不创建）。`0007` 的 `down_revision="0006"`，`0008`=`0007`，`0009`=`0008`；`revises` 单一线性链，不分支/不合并。
4. `apps/api/migrations/env.py` 在 P3.1 仅追加导入 M1/M2/M3 ORM entities（使 standalone Alembic run 的 `Base.metadata` 完整），**不得修改**数据库目标守卫、冻结常量 `ALLOWED_MIGRATION_DATABASE="workbench_test"`、`T1_6B_TARGET_DATABASE`、`t1_6b_upgrade_head` 分支与连接注入断言；禁止新增/改写其他专用入口；禁止用 `t1_6b_upgrade_head=True` 运行 P3 迁移或迁移测试。
5. 所有 P3 迁移测试/未来测试只连接 `workbench_test`；测试夹具 `ensure_test_database()` 必须保持 `TEST_DATABASE_URL` 数据库名断言；不得连接 `workbench` 开发库或生产库；不得为迁移测试绕过 `run_guarded_alembic` 守卫。

### 10.2 业务表分配与精确表集合（30 张）

| 迁移 | 表（创建顺序） | 数量 | 累计业务表 |
|---|---|---:|---:|
| 既有 0002 | `jobs`,`job_revisions`,`runs`,`jd_analyses`,`requirements`,`requirement_evidence`,`idempotency_records` | 7 | 7 |
| 既有 0003–0006 | `projects`,`git_repositories`,`project_repositories`,`git_snapshots`,`git_snapshot_files`,`engineering_evidence`,`project_audits`,`audit_evidence_links`,`project_contributions` | 9 | 16 |
| 新增 0007 | `career_profiles`, `career_profile_revisions`, `education_records`, `work_experience_records`, `career_goals`, `skill_catalog`, `profile_skills`, `skill_assessments`, `career_skill_evidence` | 9 | 25 |
| 新增 0008 | `jd_skill_mapping_sets`, `jd_requirement_skill_mappings` | 2 | 27 |
| 新增 0009 | `gap_analyses`, `gap_analysis_items`, `gap_recommendations` | 3 | 30 |

- 最终精确断言：`set(inspect(engine).get_table_names()) - {"alembic_version"} == 30 张 P1+P2+M1+M2+M3 业务表集合`（逐一枚举，不接受 `>=`、不接受仅计数）；`alembic_version` 恰为 `0009`。不创建额外业务表/视图/物化视图/序列表/审计表（导出/清除审计使用数据库外受控档案，见 §10.5）。
- 既有 16 张表的列/约束/索引/数据不被 P3 迁移修改（迁移测试用 introspection 快照对比）。

### 10.3 各迁移的创建顺序与关键 DDL 实现约束

#### 10.3.1 `0007_p3_career_profile`

- 创建顺序（满足 FK 依赖）：`career_profiles` → `career_profile_revisions` → `education_records` → `work_experience_records` → `career_goals` → `skill_catalog` → `profile_skills` → `skill_assessments` → `career_skill_evidence`。字段/类型/可空/约束/索引严格按 D01-R2.3 §5.1–§5.9 逐表实现；不得增删字段或改语义。
- 关键实现：`career_profiles.owner_id` VARCHAR(100) NOT NULL；`title/owner_id` 非空 CHECK（`length(btrim(col))>0`）；`career_profile_revisions` 唯一 `(profile_id, version)`、部分唯一 draft/confirmed（`WHERE status='draft'`/`status='confirmed'`）；`confirmed_at` 组合 CHECK；`status` 枚举 CHECK；`content_fingerprint` 正则 `^[0-9a-f]{64}$`；`parent_revision_id <> id` CHECK。
- 日期 CHECK：`start/end_date_precision` 成对/值/月首日 CHECK；年份范围 CHECK 用等价且 immutable 的日期边界表达式 `date >= DATE '1000-01-01' AND date <= DATE '9999-12-31'`（对 DATE 与 `EXTRACT(YEAR ...) BETWEEN 1000 AND 9999` 语义完全等价；避免依赖表达式不可变性问题；约束仍命名为 D01 指定的 `ck_education_records_date_year_range`、`ck_work_experience_records_date_year_range`、`ck_career_goals_target_year_range`）；`dates_order` 使用 D01 的 `start_min <= end_max`（month 精度 end 取月末）等价表达式；`is_current` 组合 CHECK；如目标 PostgreSQL 版本对某个表达式不允许作为 CHECK，按 D01 A-06 以等价 Service 校验 + 测试兜底并记录，不得放宽条件；P3.1 以 PostgreSQL 17 迁移测试验证。
- `skill_catalog`：`skill_key` 格式/唯一、category 12 值、origin/status 枚举、aliases JSON 数组 CHECK；不新增 owner/pending_review 字段/状态。`profile_skills` 唯一 `(revision_id, skill_id)`、等级 0..4 可空；`skill_assessments` 唯一 `(profile_skill_id, assessment_origin)`、origin 三值 CHECK、`rule_version` 必填/禁止 CHECK、等级 0..4 可空；`career_skill_evidence` 六 kind 与目标列互斥 CHECK `ck_career_skill_evidence_target`（按 §3.3.3 矩阵完整逐项写出，所有其他目标列必须 NULL）、note/source_reference 条件 CHECK、support_role 三值 CHECK；全部 FK RESTRICT，全部辅助索引按 D01 命名创建。
- 不写入任何种子数据；`skill_catalog` 为空表；种子由后续受控 `SeedCatalogService.import_seed` 导入（见 §10.4）。

#### 10.3.2 `0008_p3_skill_mapping`

- 创建顺序：`jd_skill_mapping_sets` → `jd_requirement_skill_mappings`。字段/类型/约束/索引严格按 D02-R1.4 §3.2/§3.3；`jd_skill_mapping_sets` FK `analysis_id`→`jd_analyses`、`job_revision_id`→`job_revisions`、字段/哈希/部分唯一（active/draft per analysis）按 D02；`jd_requirement_skill_mappings` FK set/requirement/skill_catalog 均 RESTRICT，约束包含 `ck_jd_req_skill_map_rule_tuple` **完整 21 个具体元组的 `(mapping_status,match_method,confidence,review_status)` 允许集合**（逐项列出，服务层使用同一 21 元组集合，禁止只写分组数量/漏项；D02 §3.3 表）及所有 D02 检查（shape/medium/consistency/reviewed_at/candidates JSON 等）与部分唯一索引（含 `(mapping_set_id, requirement_id) WHERE skill_id IS NULL` 保持 D02-R1.4 语义）。
- 不新增列/表/枚举值；不创建 seed 数据。

#### 10.3.3 `0009_p3_gap_analysis`

- 创建顺序：`gap_analyses` → `gap_analysis_items` → `gap_recommendations`；字段/约束/索引严格按 D03 v1.0 §3.2–§3.4。FK：`career_profile_revision_id`/`job_revision_id`/`jd_analysis_id`/`mapping_set_id` RESTRICT；items 的 analysis/requirement/target_skill/profile_skill RESTRICT；recommendations 的 analysis/item/requirement/target_skill RESTRICT。
- 关键 CHECK：`status`/`item_kind`/`requirement_type`/`importance`/`mapping_resolution_status`/`recommendation_kind`/`reason_code`/`priority` 枚举；input_snapshot/summary/四 JSON 对象 JSONB 类型与必要键；`confirmed_at` 组合；`requirement_count`/version/fingerprint 正则；items 的 target 与 kind 组合、required levels 组合、`rule_version` 非空；recommendations 的 `(reason_code, recommendation_kind)` 四元组 CHECK、`uq_gap_recommendations_analysis_item`；部分唯一索引：items `(analysis_id,requirement_id,target_skill_id) WHERE target_skill_id IS NOT NULL`、`(analysis_id,requirement_id) WHERE target_skill_id IS NULL`；analyses `(career_profile_revision_id,jd_analysis_id) WHERE status='draft'` 与 `status='confirmed'`；`uq_gap_analyses_scope_version`；辅助索引按 D03。
- **C1（架构师整改 / R1.2 修复 NULL 漏洞）等级 CHECK 收紧 — 实现层合法范围 1–4 且非 NULL**：`ck_gap_analysis_items_required_levels` 必须逐字写为：`(item_kind = 'requirement_unresolved' AND required_theory_level IS NULL AND required_practice_level IS NULL) OR (item_kind <> 'requirement_unresolved' AND required_theory_level IS NOT NULL AND required_theory_level BETWEEN 1 AND 4 AND required_practice_level IS NOT NULL AND required_practice_level BETWEEN 1 AND 4)`。**PostgreSQL CHECK 仅在表达式结果为 FALSE 时拒绝，结果为 NULL 时放行**；R1.1 表达式对 `item_kind='skill_gap'` 且某一等级为 NULL 的情况求值为 NULL 而错误放行（架构师 D05 R1.1 复审 BLOCKING），R1.2 显式加入 `IS NOT NULL` 修复：非 `requirement_unresolved` 项两项等级均必须非 NULL 且在 **1–4**（不是 0–4）；`requirement_unresolved` 项两项必须均为 NULL（任一非 NULL 即拒绝）；`m3-rules-1.0` 阈值表只产生 1–4，0/NULL/越界不得落库。DB CHECK 逐字实现；Service/生成器使用同一 1–4 非空集合并在写入前自检，出现 0/NULL/越界即完整性失败 422 `analysis_integrity_error`（不落库、不写 ledger）。此为实现层收紧（严格于 D03 v1.0 文字 0..4），按架构师 D05 R1.2 整改执行，不修改 D03 原文；T-D05-G07-P05 对 `ck_gap_analysis_items_required_levels` 的断言以本 R1.2 的表达式（含 `IS NOT NULL` 与 `BETWEEN 1 AND 4`）为准；T-D05-G07-P08/P09 与 N08～N12 验证 NULL/0/5 被 DB 与 Service 双重拒绝、`requirement_unresolved` (NULL,NULL) 合法。
- 不创建 owner 列/G07 审计表/触发器；不写入数据。


#### 10.3.4 降级（downgrade）顺序与边界

- `0009.downgrade` 仅逆序删除本迁移 3 表：`gap_recommendations` → `gap_analysis_items` → `gap_analyses`（不触碰 0008/0007 表）。
- `0008.downgrade` 仅逆序删除本迁移 2 表：`jd_requirement_skill_mappings` → `jd_skill_mapping_sets`（不触碰 0007 表）。
- `0007.downgrade` 仅逆序删除本迁移 9 表：`career_skill_evidence` → `skill_assessments` → `profile_skills` → `career_goals` → `education_records` → `work_experience_records` → `career_profile_revisions` → `career_profiles` → `skill_catalog`（M2/M3 已在 0009/0008 降级中删除，不存在跨迁移残留 FK）。
- 降级仅允许在 `workbench_test` 迁移测试/受控测试环境执行（env.py 守卫）；降级会 DROP TABLE 并丢失表内数据，禁止用于开发/生产业务数据；P3 不设计“保留数据降级”或数据迁移回滚脚本。升级/降级测试按 §10.5 逐级执行并重新升级验证。

### 10.4 种子目录与迁移边界

- 受控种子文件路径（D02 建议，D05 确认）：`apps/api/app/domain/skills/seed/skills_seed_v1.json`（`taxonomy_version="1.0"`，`seed_version="1.0"`；schema 按 D02-A §2.3）。种子内容不属于个人数据；版本化受控、经审查后由内部 `SeedCatalogService.import_seed` 导入，**不在任何 Alembic migration 中插入数据**。
- 种子导入使用 `operation="skills.seed_import"`、`idempotency_key="seed:1.0"`、`request_hash=SHA-256(canonical_json_strict(包对象，skills 按 skill_key 排序))`（R1.2 / R12-02：与公开端点 `request_hash` 共用同一 strict helper，§5.1 第 7 条 / §6.4；类型违规抛 `SerializationError` fail-closed，不导入、不写 ledger）；同一版本同 hash 重放，不同 hash →409 `idempotency_conflict`（内部 `seed_version_conflict`），新版本独立 key；全目录 token 冲突复检在目录 advisory 锁内整批事务；导入失败全回滚。P3.1 测试用合成种子（不得含个人数据/真实 JD）；生产种子发布单独审查。
- `0007` 空表迁移后测试可显式调用 `SeedCatalogService.import_seed` 导入测试种子；迁移测试不把种子当作 schema 断言的一部分。

### 10.5 既有迁移测试兼容与新增迁移测试

1. **兼容处理（P3.1 实施时）**：现有 P2 迁移测试（`test_migration_0002` 等）把 `HEAD_VERSION` 固定为 `"0006"` 并调用 `upgrade_head_guarded`/断言 head 版本/16 表集合。新增 `0007`–`0009` 后不能继续让这些断言在 head=0009 下失败，也不能删断言/降级测试。计划在 P3.1 重构测试 helper：新增 `upgrade_to_guarded(test_db_url, target)`（同一 `env.py` 守卫/`workbench_test` 断言）；P2 迁移测试改为显式 `upgrade_to_guarded(..., "0006")` 并保留其 `0006` 版本/16 表/列/约束断言；P3 迁移测试使用 `upgrade_to_guarded(..., "0009")`/head 断言。`upgrade_head_guarded` 可保留供“升级到当前 head”的通用测试；不得通过修改冻结迁移文件或弱化目标库守卫来绕过。
2. **新增测试文件**：`test_migration_0007.py`、`test_migration_0008.py`、`test_migration_0009.py`、`test_p3_schema_head.py`（可合并）；只读 introspection 断言表集合/列类型可空/无 server_default/CHECK/UNIQUE/部分唯一索引/FK RESTRICT/索引名称。
3. 每个迁移测试至少覆盖：incremental upgrade（前版本→新版本只增加本迁移表）、`upgrade head` 幂等重放、逐级 downgrade 到上一版本只删除本迁移表并保留既有 16 表、再 upgrade 回；head 精确 30 表；`compare_metadata(MigrationContext.configure(conn), Base.metadata)` 零差异；`workbench_test` 守卫（错误库失败、T1.6b marker 不被 P3 使用）；P1/P2 表结构/数据未被修改。

### 10.6 个人数据导出（正式设计结论；P3.0 不实现）

1. **结论**：P3.0 不提供个人数据导出 HTTP 端点、CLI 或 UI；完成 P3.1 实现也不新增导出/清除端点。未来导出须独立 ADR/PO 审批后，由受控离线运维工具执行，不属于公开 API 面。
2. **导出格式**：`p3_personal_export_v1.zip`（受控运维工具生成）包含：`manifest.json`（`format_version="p3.personal_export.v1"`, `generated_at`, `owner_id`（导出主体，按审批指定，不一定是当前配置值）, `source_schema_revision`, `table_counts`, 每个表文件的 `sha256`/`row_count`, `exclusions`）；`tables/<table_name>.jsonl`（每行一条表的规范 JSON 记录，键排序、列值原文、时间 UTC ISO-8601、顺序按表主键/稳定键）；`README.txt`（格式/字段/限制/不含密钥说明）。文件内容不得包含配置密钥、上传文件字节、日志。
3. **导出范围（按目标 owner_id 精确过滤）**：
   - **个人拥有（必须导出）**：`career_profiles`（`owner_id=目标`）、其全部 `career_profile_revisions` 及子表 `education_records`/`work_experience_records`/`career_goals`/`profile_skills`/`skill_assessments`/`career_skill_evidence`；由这些修订派生的全部 `gap_analyses` 及其 `gap_analysis_items`/`gap_recommendations`（派生 owner 过滤；**M3 三表必须全量纳入**）。
   - **引用上下文（只读、为可解释/可移植性导出）**：被上述个人记录引用的 `skill_catalog` 行（含被废弃/用户自建引用；不导出全部无关目录）；被导出 `gap_analyses` 引用的 `jd_skill_mapping_sets`/`jd_requirement_skill_mappings`（含其 `catalog_snapshot_json`）；被引用的 P1 `job_revisions`/`jd_analyses`/`requirements`/`requirement_evidence`；被 `career_goals.target_job_id` 引用的 `jobs` 最小行；P2 `engineering_evidence_id`/`project_contribution_id` 仅导出 **ID 引用清单**（`p2_refs`，不复制 P2 内容/文件/验证信息；P2 导出另行治理）。
   - **运营派生副本**：与导出 P3 资源相关的 P3 `idempotency_records`（`resource_type` ∈ `career_profile`/`profile_revision`/`skill_mapping_set`/`gap_analysis` 且 `resource_id` 属于上述导出集合）导出为 `tables/idempotency_records.jsonl`，但 `idempotency_key` 仅导出其 `SHA-256` 指纹（字段 `idempotency_key_sha256`，不导出原 key），其余 `operation,request_hash,resource_type,resource_id,response_status,response_json,created_at` 按存储值；`response_json` 按存储原样导出：除 M2-09 review 的完整 `{rows, summary}`（含 `review_note`/`candidates`/`match_basis`，R1.2 / R12-04）外均为摘要 DTO。导出包可能包含 `review_note` 副本（属 §3.6 允许路径的可导出内容，按个人敏感数据管理）：① 导出 M3 的 `gap_analyses.input_snapshot_json` 内 `requirements_resolution[]`/`rejected_candidates[]`；② 被导出 `gap_analyses` 引用的 M2 映射行 `jd_requirement_skill_mappings.review_note`；③ 相关 M2-09 幂等记录 `response_json`；M2 源行与 M2 幂等记录不因导出被修改或删除（R1.2 / R12-05）。**R1.3 / R13-02 导出边界**：导出可包含相关 M2 `review_note` 副本（M2 映射行、`gap_analyses.input_snapshot_json`、相关 M2-09 幂等记录 `response_json`）及必要共享引用上下文；导出副本的处置（删除/销毁）不代表删除 M2 源行或其幂等记录；导出包整体按个人敏感数据管理，按审批单确定的导出生命周期保留/销毁；导出范围、owner 过滤与 SHA-256 完整性要求不变。
   - **明确排除**：非目标 owner 的 M1/M3；与导出个人记录无关的目录/M2/P1/P2 数据；`P3_OWNER_ID`/环境变量/密钥/数据库连接串；上传文件内容/路径；P2 `created_by` 作为授权依据；日志/堆栈；运维审计档案中的原始附件（仅索引）。
4. **权限与审计**：导出只能由持 PO 审批单的运维人员在受控环境运行，使用只读数据库事务/专用只读角色（计划，不在 P3.0 创建）；禁止公开端点/普通前端触发；导出主体 `owner_id` 由审批单显式指定并二次核对，不能从请求参数推断。导出事件写入数据库外受控运维审计档案（操作员、审批单号、时间、目标 owner_id 的受保护标识、表/行计数、包 SHA-256、失败/重试），不写数据库业务表、不改业务数据、不更改任何 `updated_at`。导出包本身按个人敏感数据管理（受控存储/传输/留存期限由审批单确定），完成后按运维留存策略销毁。**R1.3 / R13-02：导出副本按导出包的个人数据导出生命周期（审批单确定的留存/销毁）处理；处置导出副本不代表删除 M2 源行或 M2-09 ledger。**
5. **一致性**：在可重复读/只读事务或导出窗口内使用一致性快照，导出记录需满足外键可解释性；导出期间若 P3 写并发，需在运维维护窗口或固定快照下执行；导出不获取/不删除上传 reservation（P2-UPLOAD-C1）。

### 10.7 历史保留策略（正式设计结论）

1. **默认保留（R1.3 / R13-02 统一）**：P3.0/P3.1 对 M1/M2/M3 业务行默认不设置 TTL，不执行自动删除、自动清理或自动物理归档删除；`superseded` 修订/映射/分析、`archived` 画像与 `confirmed` 历史默认保留；M1/M2/M3 不提供物理删除端点/普通 Repository 删除原语（与 §2.1 I-01 一致）；数据库外键 `ON DELETE RESTRICT` 兜底；唯一物理清除路径为经 PO 与架构师正式审批、满足 §10.8 全部条件的离线受控清除。**受控清除例外**：经 PO 与架构师正式审批，可按 §10.8 清除指定 owner 的完整 P3 个人数据集合（M1 画像图 + 修订及全部子行 + M3 `gap_analyses`/`gap_analysis_items`/`gap_recommendations` + 指向上述个人资源的 P3 幂等记录）；M2 工作区共享数据（`skill_catalog`、`jd_skill_mapping_sets`、`jd_requirement_skill_mappings` 含 `review_note`、M2-09 幂等 ledger）不在 owner 个人清除范围，默认保留（§10.7 第 5 条）。不得提供局部删除或通过 UPDATE 修改已确认历史内容实现隐式脱敏。
2. `skill_catalog` 仅 active/deprecated，无物理删除；用户自建条目废弃不等于删除，历史引用继续可读；`seed` 条目由受控种子流程维护不下架/删除。
3. P1 `idempotency_records` 沿用“不自动清理”；P3 幂等记录同样默认不设置 TTL、不自动清理；**例外**：经批准的 owner 个人数据受控清除（§10.8）删除指向该 owner M1/M3 个人资源的 P3 幂等记录（`resource_type`/`resource_id` 或 `operation` 前缀属于已删除资源）；M2 相关 P3 幂等记录（`resource_type=skill_mapping_set`，含 M2-09 review 完整 `{rows, summary}`）属工作区共享操作记录，不在清除范围、默认保留（§10.7 第 5 条）。P3 写响应 `response_json`：M2-09 review 原样存完整 `{rows, summary}`（含 `review_note`/`candidates`/`match_basis`，R1.2/R1.3），M2-02～M2-05 存 `SkillMutationSummary`（R1.3 / R13-01），其余均为摘要 DTO；不改变 P1 保留规则。未来任何清理/保留期变更须独立 ADR/审批，不得用迁移/脚本静默删除历史。
4. 备份/归档存储的保留期限与恢复后处理由部署运维策略定义（P3.0 不建立备份系统）；受控清除（§10.8）必须与备份留存及恢复政策联动：备份期间的残留副本按既定留存期限管理，备份恢复流程必须查询受控清除档案并重新应用尚未完成的清除记录（§10.8 第 5 条）；本设计不对未过期备份作“已物理销毁”的虚假承诺（§10.8 第 8 条）。
5. **工作区共享数据保留边界（R1.3 / R13-02；PO 已于 2026-12-18 正式确认 ACCEPT，R13-04）**：`skill_catalog`、`jd_skill_mapping_sets`、`jd_requirement_skill_mappings`（含 `review_note`）及 M2 相关 P3 幂等记录（含 M2-09 review 完整响应）为工作区共享数据，不属任何 owner 个人数据；owner 个人数据受控清除（§10.8）不删除、不改写上述 M2/目录行与其幂等记录；因此 owner 清除后，M2 共享映射中的 `review_note` 及该次 review 的幂等 ledger 继续保留（默认保留、无 TTL、不自动清理；后续删除/脱敏须经独立 ADR 与 PO 审批）。M3 快照 `input_snapshot_json` 中的 `review_note` 副本属该 owner 的 M3 派生数据，随 owner 的 M3 图一起受控清除；个人导出（§10.6）可按既定范围包含相关 `review_note` 副本与必要共享引用上下文，导出副本按导出包生命周期管理，处置导出副本不删除 M2 源行；备份残留按第 4 条。**PO 正式决定：ACCEPT（2026-12-18，本会话；决策主体=PO，依据=PO 本会话明确选择“ACCEPT（正式确认全部 7 项政策）”）**；覆盖 7 项政策：① M2 `review_note` 源行 owner 清除后保留；② M2-09 ledger 完整 `{rows, summary}` 保留；③ M3 快照 `review_note` 副本随 owner M3 图清除；④ 导出可含相关 `review_note` 副本及必要共享引用上下文；⑤ 导出包副本按个人数据导出生命周期处理；⑥ M2 共享源数据后续删除/脱敏须独立 ADR 与 PO 审批；⑦ 备份残留执行既定留存与恢复政策。

### 10.8 受控清除（正式设计结论；P3.0/P3.1 不实现）

1. **结论**：P3.0/P3.1 不提供个人数据物理清除 HTTP 端点/公开工具；默认保留（§10.7 第 1 条：无 TTL、无自动删除/清理）；未来物理清除必须独立 ADR + PO/架构师审批 + 受控运维流程，并满足本节全部约束；本节即 §2.1 I-01「默认不物理删除」的唯一受控例外（仅指定 owner 的完整 M1/M3 个人数据图与指向这些资源的 P3 幂等记录；M2 工作区共享数据不在清除范围），按第 4 条显式顺序删除、不依赖级联；禁止静默级联删除、禁止改写 P2 历史证据、禁止通过普通 ORM Repository 执行。
2. **清除范围与不可选择性**：受控清除仅支持按目标 `owner_id` 清除该 owner 的 **完整 P3 个人数据集合**（M1 画像图 + 由其派生的全部 M3 分析图；含引用上下文仅删除属于该 M1/M3 的行，不删除 P1/P2/M2/目录）。不支持“只删某条已确认分析/某修订/某字段”的部分清除：已确认快照、指纹、items/建议与修订内容存在不可变引用与审计链，部分重写会破坏历史完整性/指纹，必须拒绝；如未来法律要求局部删除，须独立设计版本化脱敏/删除标记 ADR，本设计不提供隐式变通（R1.3 / R13-02：M2 共享映射中的 `review_note` 及其 M2-09 幂等记录不属 owner 个人清除范围，按 §10.7 第 5 条默认保留，后续删除/脱敏须经独立 ADR 与 PO 审批；M3 快照中的 `review_note` 副本属 owner M3 派生数据，随本清除删除；PO 已于 2026-12-18 正式确认 ACCEPT，R13-04）。
3. **前置条件/审批**：PO 与架构师书面审批；明确 `owner_id`、审批范围、理由、时间窗口、执行人、复核人；完成影响分析报告（各表待删行数、引用关系、备份 ID、预计保留影响）；确认 P3 API 写入已停止（维护窗口/只读模式，至少确保无 P3 写事务与上传 reservation 活跃——P2-UPLOAD-C1：对账/清除不得清理活跃上传）；先完成可恢复备份并验证备份可用；记录审批单与备份 ID 到受控运维档案。
4. **受控清除只操作 P3 表（仅 M1/M3 个人数据集合与指向这些资源的 P3 幂等记录；禁止触碰 P1/P2/M2/目录）与顺序（单事务，显式 DELETE，每一表执行后校验影响行数；禁用手工关闭外键/级联/TRUNCATE）：**
   1. `gap_recommendations`（所属 analysis 属于该 owner 的 M3 集合）；
   2. `gap_analysis_items`（同上；先于 analyses）；
   3. `gap_analyses`（`career_profile_revision_id` 属于该 owner 的 M1 修订集合）；
   4. 删除关联 P3 `idempotency_records`（`resource_type`/id 指向已删 M3/M1 资源；按 `operation` 前缀 `gap_analyses%`、`career_profiles%` 及 resource_id 精确筛选；不得删除 M2/目录/P1/P2 相关记录（含 M2-09 review 完整响应 ledger，`resource_type=skill_mapping_set`，R1.2 / R12-05；R1.3 / R13-02 与 PO ACCEPT 决定一致，R13-04））；
   5. `career_skill_evidence`（revision 属于该 owner）；
   6. `skill_assessments`（revision 属于该 owner）；
   7. `profile_skills`（revision 属于该 owner）；
   8. `education_records`、`work_experience_records`、`career_goals`（revision 属于该 owner；三者无相互 FK，可依次删除）；
   9. `career_profile_revisions`（profile 属于该 owner）；
   10. `career_profiles`（`owner_id=目标 owner`，最后）。
   - 说明：M1 `career_skill_evidence` 外键指向 P2 `engineering_evidence`/`project_contributions` 是“子→父”，删除 M1 子行不删除/不改写 P2 父行；P2 历史证据/贡献声明/验证状态保持不变。M3→M1/P1/M2 是“子→父”，按上述先子后父即可；禁止删除 P1 `jobs`/`jd_analyses`/`requirements`/`jd_skill_mapping_sets`/`skill_catalog`（即使删除后可能释放引用，也不属于 M1/M3 owner 清除范围；它们由各自治理）。
   - 删除完成后校验：目标 owner 的 M1/M3 表计数按上述范围归零；M3 `gap_analyses` 无残留；P1/P2/M2/目录行数与内容哈希与清除前一致（证明未触碰）；P3 idempotency 关联记录已清；若任何断言失败→事务回滚/不提交。**R1.3 / R13-02 补充**：同时核对清除后 M2 共享数据（`skill_catalog`、映射行含 `review_note`、M2-09 幂等记录）计数与哈希不变；导出包副本不因本次清除而删除或改写。
5. **失败恢复**：任何 SQL/校验/连接失败 →整事务 ROLLBACK（无部分删除）；若事务提交前连接中断结果不确定 →运维按事务 ID/日志判定，必要时从已审批备份恢复整库到维护窗口前状态后重新执行；不得“继续删到成功”。提交后验证失败 →停止服务、从备份恢复、记录事件、重新审批/修正后重做。备份恢复可能复活已清除数据，恢复流程必须查询受控清除档案并重新应用未完成的清除记录，之后才允许对外服务。
6. **不可变历史与 P2 边界**：不得 UPDATE 修改已确认/历史行以“脱敏”代替删除（会破坏指纹/快照）；不得改/删 P2 历史；不得修改 M2 映射/目录；清除只删目标 owner 的 P3 派生个人图；M2 映射及其幂等 ledger 中的 `review_note` 不在清除范围（§10.7 第 5 条，R1.3 / R13-02，PO ACCEPT R13-04）；M2 共享源数据后续删除/脱敏须经独立 ADR 与 PO 审批。`skill_catalog` 中 `user_created` 为工作区共享非 owner 私有，不作为个人数据清除；如需下架走 D02-A `deprecate`（不删除，历史引用保留）。
7. **审计证据（数据库外受控档案；不新建业务表）**：清除提交后写不可变运维审计条目，字段至少：`erasure_id`（随机 UUID）、审批单号/审批人/执行人/复核人、开始/结束时间、目标 `owner_id`（受保护存储）、前置影响分析计数的哈希、各表删除前后计数、备份 ID、事务提交证明、状态（committed/rolled_back/restored）、失败原因码（脱敏）；不写入被删个人正文/简历/JD/证据。审计条目独立访问控制，保留期限按合规/运维策略；不得用 P3 业务表保存审计（保持 30 表）。
8. **残留风险**：备份/归档/日志副本在保留期内可能仍含数据（P3 日志不记录正文；备份按既定留存政策管理，等待过期或按审批对备份做同样受控清除；恢复流程按第 5 条重放清除记录）；运维必须记录残留备份列表与到期日；本设计承诺对当前数据库生效，不对未过期备份作“已物理销毁”的虚假承诺。导出包按 §10.6 导出生命周期管理。

### 10.9 G07 验收测试设计（NOT RUN）

| 测试 ID | 类型 | 场景 | 预期 |
|---|---|---|---|
| T-D05-G07-P01 | 正向 | 从 0006 逐级升级 0007→0008→0009 | 每级只新增本迁移表；版本正确；最终 30 表精确集合 + 仅 `alembic_version` 额外 |
| T-D05-G07-P02 | 正向 | `upgrade head` 连续执行两次 | 幂等成功；版本 0009；表/约束不重复 |
| T-D05-G07-P03 | 正向 | 逐级 downgrade 0009→0008→0007→0006 再 upgrade | 仅删除对应迁移表；P1/P2 16 表数据/结构保持；可重新升级 |
| T-D05-G07-P04 | 正向 | `compare_metadata` head 对比 `Base.metadata` | 零差异（无 missing/extra 表/列/索引/约束） |
| T-D05-G07-P05 | 正向 | 精确 introspection：30 表列类型/可空/无 server_default/FK RESTRICT/约束与索引名/部分唯一索引 | 与 D01/D02/D03 清单逐项一致；M2 CHECK 覆盖全部 21 元组；M3 `ck_gap_analysis_items_required_levels` 表达式逐字含 `required_theory_level IS NOT NULL`、`required_practice_level IS NOT NULL` 与 `BETWEEN 1 AND 4`（R1.2 / R12-01），非旧 R1.1 的无 `IS NOT NULL` 版本 |
| T-D05-G07-P06 | 正向 | 迁移只使用 `workbench_test`/统一守卫；尝试指向 workbench_other 或注入 t1_6b 路径 | 守卫拒绝（迁移不执行）；P3 不依赖/不设置 t1_6b marker |
| T-D05-G07-P07 | 正向 | 种子导入（内部）与空表迁移边界 | 迁移后目录为空；内部 SeedCatalogService 单独导入；重复同 seed_version 重放；版本冲突 409 |
| T-D05-G07-P08 | 正向 | 非 `requirement_unresolved` 项 `required_theory_level`/`required_practice_level` 取 1..4 边界值（1/4）；`requirement_unresolved` 两项 NULL | DB CHECK 接受；Service/生成器接受；introspection 的 `ck_gap_analysis_items_required_levels` 表达式含 `IS NOT NULL` 且 `BETWEEN 1 AND 4`（C1；R1.2 修复 NULL 漏洞），非 0–4 |
| T-D05-G07-P09 | 正向 | DB 直接 INSERT（绕过 Service）`requirement_unresolved` 项 `required_theory_level=NULL` 且 `required_practice_level=NULL`；同构造经 Service/生成器生成 `requirement_unresolved`；对照组 `requirement_unresolved` 理论=3 实践=NULL、理论=NULL 实践=3、理论=3 实践=3 | (NULL,NULL) 的 `requirement_unresolved` 项 DB 与 Service 均接受（合法）；其余三种 unresolved 组合 DB CHECK 拒绝、Service 拒绝（422 `analysis_integrity_error`）；不落库、不写 ledger |
| T-D05-G07-N01 | 反向 | 修改 0007–0009 任何 CHECK 允许/禁止值（系统日期越界/年份/rule tuple/kind target/重复唯一等） | DB 拒绝非法数据；服务层同一集合拒绝，不出现 DB 允许而服务拒绝不一致（严格按上游） |
| T-D05-G07-N02 | 反向 | 尝试在 P3 迁移中创建额外表/列/触发器或修改 P1/P2 表 | 精确表集合/列/约束断言失败；评审拒绝 |
| T-D05-G07-N03 | 反向 | 绕过公开输入直接构造 P2/P1/M3 FK 引用或删除父行 | `ON DELETE RESTRICT` 阻止；无级联；数据完整 |
| T-D05-G07-N04 | 反向 | 导出范围测试：多 owner 合成数据 | 只导出目标 owner M1/M3 + 允许的引用上下文/运营副本；无其他 owner/无关目录/M2/P1/P2 内容；不导出密钥/上传文件/原 idempotency_key |
| T-D05-G07-N05 | 反向 | 导出期间尝试调用公开导出端点 | 404/405（无端点）；导出仅离线受控工具设计 |
| T-D05-G07-N06 | 反向 | 受控清除顺序测试：先删父行/乱序/直接尝试 P2 删除 | RESTRICT/流程拒绝；不得删除/改写 P2、P1、M2、目录；不得关闭外键/级联 |
| T-D05-G07-N07 | 反向 | 清除事务中人为注入失败（中途 SQL 错/校验失败） | 整事务回滚；所有计数保持清除前；无部分删除；可重试 |
| T-D05-G07-N08 | 反向 | 直接 INSERT/UPDATE 非 `requirement_unresolved` 项等级为 0 / 5 / NULL；Service/生成器尝试输出 0 值 | DB `ck_gap_analysis_items_required_levels` 拒绝；Service/生成器同一 1–4 集合拒绝（完整性失败 422 `analysis_integrity_error`）；不落库、不写 ledger；`requirement_unresolved` 仅 (NULL,NULL) 合法（R1.2：NULL 为 DB 拒绝路径，NULL 变体细则见 N09～N11，0/5 矩阵见 N12） |
| T-D05-G07-N09 | 反向 | DB 直接 INSERT/UPDATE（绕过 Service）非 `requirement_unresolved` 项：`required_theory_level=NULL`、`required_practice_level=3`（其余字段合法） | DB `ck_gap_analysis_items_required_levels` 拒绝（CHECK 结果为 FALSE，不是 NULL 放行；R1.2 / R12-01）；Service/生成器同输入 422 `analysis_integrity_error`；行数不变、不写 ledger |
| T-D05-G07-N10 | 反向 | 直接 INSERT/UPDATE 非 `requirement_unresolved` 项：`required_theory_level=3`、`required_practice_level=NULL` | DB CHECK 拒绝；Service 同输入 422 `analysis_integrity_error`；不落库、不写 ledger |
| T-D05-G07-N11 | 反向 | 直接 INSERT/UPDATE 非 `requirement_unresolved` 项：`required_theory_level=NULL`、`required_practice_level=NULL` | DB CHECK 拒绝；Service 同输入 422 `analysis_integrity_error`；不落库、不写 ledger |
| T-D05-G07-N12 | 反向 | 0/5 数据库拒绝矩阵（R1.2 / R12-01）：非 `requirement_unresolved` 项 (theory,practice) ∈ {(0,3),(3,0),(5,3),(3,5),(0,0),(5,5)} 直接 INSERT/UPDATE（绕过 Service） | DB `ck_gap_analysis_items_required_levels` 逐项拒绝（FALSE）；Service/生成器同一 1–4 集合拒绝 422 `analysis_integrity_error`；不落库、不写 ledger；introspection 断言 CHECK 含两个 `IS NOT NULL` 与两个 `BETWEEN 1 AND 4` |
| T-D05-G07-B01 | 边界 | 30 表精确集合；空表/仅 M1/仅 M3/混合数据清除；多 active 画像 owner | 计数/范围准确；空范围可报告 0 行且不误删；备份/审计记录生成 |
| T-D05-G07-B02 | 边界 | 清除后 P1/P2/M2/目录内容哈希对比 | 完全一致；M3 快照/个人数据不再存在；运维审计不含个人正文 |
| T-D05-G07-B03 | 边界 | 数据生命周期矩阵（R1.3 / R13-02、R13-04）：正常运行观察自动清理；经 PO 与架构师批准清除 owner 后检查 M1/M3 个人数据图与对应 P3 幂等记录；再检查 M2 共享数据与 M2-09 ledger；检查 M3 快照 `review_note` 副本；比对 P1/P2/M2 源数据哈希与计数；检查导出副本 | 正常运行时 M1/M2/M3 均不自动清理（无 TTL/无自动任务）；批准清除后 M1/M3 个人数据图及指向这些资源的 P3 幂等记录清除、M3 快照 `input_snapshot_json` 中 `review_note` 副本删除；M2 共享映射、`skill_catalog`、M2-09 幂等 ledger（完整 `{rows, summary}`）保留；P1/P2/M2 源数据哈希与计数保持不变；导出副本按导出包生命周期处理，处置导出副本不删除 M2 源行 |
| T-D05-G07-N13 | 反向（静态交叉引用） | 静态交叉引用测试（R1.4 / R14-01～R14-03）：扫描 §2.1 I-01、§10.7、§10.8、§10.9 及 P3.1 静态交付物（路由表/Repository 接口/迁移 DDL 中的 DELETE/级联） | ① I-01 不再无条件禁止全部物理清除（文本须同时含“默认不物理删除”＋“M1/M3 §10.8 受控清除例外”＋“M2 共享不在清除范围”＋“FK RESTRICT 显式顺序删除不依赖级联”）；② 默认无 TTL、无自动删除/清理任务；③ M1/M3 仅允许符合 §10.8 审批/范围/事务/备份/审计的完整 owner 个人数据受控清除；④ M2 工作区共享数据（`skill_catalog`、映射行含 `review_note`、M2-09 ledger）不在 owner 清除范围；⑤ 不存在级联删除（`ON DELETE CASCADE`/`TRUNCATE`/手工关闭外键）；⑥ 不提供公开 DELETE API 或普通 Repository 删除原语；任一条不一致即失败 |
| T-D05-G07-I01 | 集成 | 合成数据全量迁移升级+种子导入+导出/清除设计演练（未来，不在 P3.0 执行） | 导出包 `manifest` 哈希/计数一致；清除审批/审计/验证链完整；恢复后按清除档案重放 |
| T-D05-G07-I02 | 集成 | 现有 P2 迁移测试在 0007–0009 加入后运行（P3.1 兼容重构后） | P2 原版本/16 表/约束断言全部保留通过；P3 迁移测试独立通过；无测试被删弱 |

## 11. C1～C4 承接（R1.1 修正）与上游差异登记

### 11.1 C1～C4 非阻断性架构修正承接（按架构师 D05 v1.0 复审正式整改追踪表）

架构师 D05 v1.0 复审明确：C1～C4 是此前 D03 复审提出的四项非阻断性架构修正，D05 v1.0 将其误认为 P2 API R2.3 §5.3 上传四项（D05-A08 退回修正）。R1.1 按架构师追踪表更正如下：

| 编号 | 此前架构师要求（D03 复审） | D05 R1.1 承接与落点 | 验证设计 |
|---|---|---|---|
| C1 | M3 非 `unresolved` 项等级 CHECK 收紧到 1–4 | §10.3.3 明确实现层 `ck_gap_analysis_items_required_levels` 对非 `requirement_unresolved` 项 `required_theory_level IS NOT NULL AND required_theory_level BETWEEN 1 AND 4 AND required_practice_level IS NOT NULL AND required_practice_level BETWEEN 1 AND 4`（R1.2 修复 NULL 漏洞：CHECK 结果为 NULL 会被 PostgreSQL 放行）；`requirement_unresolved` 两项 NULL；Service/生成器同一 1–4 非空集合；0/NULL/越界 → 完整性失败 422 `analysis_integrity_error`；不修改 D03 原文（实现层严格收紧） | T-D05-G07-P05（R1.2 表达式含 `IS NOT NULL`）、P08、P09、N01、N08、N09、N10、N11、N12 |
| C2 | 严格 canonical JSON，禁止 `default=str` 隐式转换 | §5.1 改为 P3 专用 `canonical_json_strict`：移除 `default=str`；严格 JSON 类型树，UUID/DATE 在显式投影阶段转换，datetime/Decimal/自定义对象/bytes/set/float 等未授权类型直接拒绝（`SerializationError` fail-closed）；保留 `allow_nan=False`；`request_hash` 输入边界见 §3.1/§6.4（`model_dump(mode="json")` 纯 JSON 类型）；P1/P2 冻结 serialization 不改；R1.2 进一步统一全部调用点（§5.1 第 7 条：§5.3 `catalog_snapshot_hash`、§10.4 种子导入 `request_hash` 均改用 `canonical_json_strict`，P3 无未限定 `canonical_json(` 调用） | T-D05-G02-P06、P07、N09、N10、B04；原 T-D05-G02-B03 保留 |
| C3 | 统一 D03 §8.2 与 §9.4 确认校验顺序 | 已落实；架构师 C3 裁决 **CLOSED**：接受 D05 选择 D03 §8.2 编号步骤为规范顺序；无需重开 D03；§6.5.5 与 E-01 保持 | 原 G03/G06/M3 相关测试保留 |
| C4 | 修正 D02 R10 测试交叉引用 B14/B13 | D02-R1.4 R10（`description` 不参与匹配/M3 语义/快照哈希/版本触发/指纹）的正确 M3 测试对应为 **T-D03-B13**（仅改 description：映射 `catalog_snapshot_hash` 不变、M3 不报 `mapping_catalog_stale`、`input_fingerprint` 不变）；**T-D03-B14** 是“M1 修订无任何 `profile_skills` 行”的边界测试（全 `info_unknown`/`requirement_unresolved`），与 R10 无对应关系。D03 v1.0 兼容性表中“D02-R1.4 R10 … 测试 B14”为错误交叉引用，正确应为 B13（D03 测试 T-D03-N28/I6 中的 B13 引用正确）。验证依据：D03 原文定义 T-D03-B13/B14、T-D03-N28/I6；D02-R1.4 §5.1/§5.3（R10 边界）、T-D02-N15、T-D02-I5；D05 T-D05-G02-N03、T-D05-G02-P02/P05。仅在 D05 本节与 R1.1 回执记录，不覆盖 D02/D03 历史文件 | T-D03-B13/B14（上游定义）、T-D02-N15/I5、T-D05-G02-N03 |

- R1.2 说明（架构师 D05 R1.1 复审后）：C1 的 CHECK 表达式按架构师 R1.2 要求加入 `IS NOT NULL`（R1.1 表达式对部分 NULL 求值为 NULL 而放行，属实质性缺陷，已修正，§10.3.3）；C2 的所有调用点统一 strict helper（§5.1 第 7 条、§5.3、§10.4）；C3/C4 结论与 R1.1 相同（架构师 R1.1 复审接受，未修改上游原文）。
- R1.3 说明（架构师 D05 R1.2 复审后）：C1 CHECK 的 `IS NOT NULL`、C2 调用点 strict、C3 §8.2 顺序、C4 B13/B14 更正均被架构师 R1.2 复审接受（G02/G03 CLOSED）；R1.3 未修改上述设计，C1 表达式保持 §10.3.3 原文。

### 11.1.1 P2 上传子系统非回归要求（原 v1.0 C1～C4 改编号为 P2-UPLOAD-C1～C4）

D05 v1.0 §11.1 所列 P2 API R2.3 §5.3 上传四项不属于架构师所指的 C1～C4 整改追踪；按架构师指令保留为独立 P2 非回归要求，改用独立编号：

| 编号 | 原始修正（P2 API R2.3 §5.3） | P3/D05 承接与不回归约束 | 验证设计 |
|---|---|---|---|
| P2-UPLOAD-C1 | 对账不得清理活跃上传：对账删除临时/最终文件前确认 reservation 锁未被任何进程持有（活跃上传跳过），且 final 删除还须 DB 无引用 | P3 不修改 P2 上传子系统/锁/对账；G07 导出为只读，不获取/不删除 reservation，不清上传文件；G07 受控清除前置条件要求无活跃上传 reservation，清除只删 P3 表，不删除 `data/uploads`/上传台账/文件；C1 语义保持 | T-D05-G07-N06（清除不触碰上传/活跃 reservation）；P2 既有 upload/reconciliation 测试回归作为 P3.1 集成门 |
| P2-UPLOAD-C2 | 配额重算与 finalize 重复/漏算：废除累加式 committed 账本；配额每次在 quota.lock 内经文件系统派生 `committed_bytes + Σ活跃预留`；finalize 只 rename→删除 reservation，不做加法；admission 与对账共用同一公式 | D05 不新增/不修改上传配置、配额、账本字段；P3 迁移/API 不读写上传目录或配额文件；G07 导出不改变配额；P3.1 不因新增 P3 配置把这些字段放入上传配置路径 | 同 P2-UPLOAD-C1：P2 upload/remediation 测试回归；D05 迁移表集合断言不包含上传文件表 |
| P2-UPLOAD-C3 | DB 提交结果不确定：保留 final 文件 + `pending` 台账并追加 `commit_uncertain`，不删除不写 aborted；返回 `503 upload_commit_uncertain`（同键重试可重放或由对账按 DB 引用裁决）；只有明确失败才走删除补偿 | P3 不修改 P2 上传事务/错误码；§7.4.2 保留 `upload_commit_uncertain` 的 D04 中文映射；§6.6 的 P3 提交不确定处理是独立模块（返回 503、同 key 重试收敛），不借用/改变上传台账语义 | P2 上传测试；D04 目录完整性测试；P3 幂等提交不确定测试 T-D05-G03-N10 |
| P2-UPLOAD-C4 | 读取返回同一已验证缓冲：文件完整读入单个有界缓冲（≤10 MiB，读取上限 size_bytes+1），哈希/大小校验后响应只返回同一缓冲，不得再打开/重读磁盘 | P3 不新增文件读取/上传/下载端点，不读取上传文件内容；G07 导出明确排除上传文件字节与路径；P2 单缓冲读逻辑保持 | P2 既有测试；G07 导出排除清单检查 T-D05-G07-N04 |

- **来源说明（R1.1）**：上述为 P2 上传子系统非回归约束，不构成本轮 C1～C4 的 D05 整改；D05-A08 已按架构师整改追踪表修正。D05 对 P2 上传四项是“核对不改”：不新增代码、不改 P2 契约/迁移；P3.1 集成回归必须保证 P2 上传/对账行为不回退。

### 11.2 上游表述差异与 D05 采用口径（未修改上游原文）

| 编号 | 上游差异 | D05 采用口径 | 对实现/测试影响 |
|---|---|---|---|
| E-01 | D03 §8.2 确认步骤：状态/输入（第 5 步）→快照/指纹完整性（第 6 步）→状态流转；D03 §9.4 末句概括“完整性→状态/输入→指纹/目录”顺序不同 | 以 D03 §8.2 编号步骤为规范（D05-A09、§6.5.5）；D03 保持原文未改 | 实现/测试按 §6.5.5；建议架构师对 D03 §9.4 末句作勘误；若裁定相反需 D03 新版本 |
| E-02 | 缺失 Idempotency-Key：P2 既有端点返回 400 `idempotency_key_required`；D02/D03 文本写“422 validation_error（或 D05 统一 400）”；D03 写缺失→422 validation_error | P3 端点按 D03/D05-A07：缺失/空白→422 `validation_error`；超长→422 `idempotency_key_invalid`；P1/P2 既有端点保持原 400/422 行为，不回归 | P3 helper 与 P2 helper 分离（P3 专用校验），D04 保留 `idempotency_key_required` 文案 |
| E-03 | 同一 code 不同上下文 HTTP：`skill_not_found`（M2 直接资源 404；M1 引用 422）、`evidence_not_found`/`contribution_not_found`（P2 直接 404；M1 引用按 D01 CR 422） | 按上下文返回（§7.3 `context` 列）；code 不重命名，D04 只映射 code 文案 | 错误表/测试按上下文断言；不要全局强制单状态 |
| E-04 | D02 文案“从 `review_status='rejected'` 的所有行”与 D03 `rejected_candidates[]` 排序/字段命名；D02 `review_note≤500`、D02 GET 摘要字段 | D05 采用 D02-R1.4 最终文本（含 review_note≤500、summary 口径、21 元组）；D03 快照字段严格按 D03；不再用早期版本 | 迁移 CHECK/review 校验/摘要/快照字段按各自最终版 |
| E-05 | D04 U-I18N-01 完整错误码/文案待 D05；D04 冻结不允许本轮修改 | D05 §7.4 形成完整登记表（P3 新码 + P1/P2 完整目录）；D04 文件不改，P3.1 前端实施时按表同步；架构师可要求 D04 新版本 | D04 检查器最终键表以 D05 表对齐；缺码会触发未知回退但需补全 |
| E-06 | D03 `U-01 freshness`、`U-06 分页/包裹` 留 D05；D03 `U-05 ADR-P3-012` 待架构师/PO | D05-A04/A05 冻结；D05 未新增/修改 ADR，不决定 ADR-P3-012；Freeze 前仍须完成 ADR 状态核验（registry v1.5 记录） | 前端 freshness 仅显式请求时展示；分页按 §3；Freeze 门禁保留 |
| E-07 | D02 catalog GET `status=all` 是否公开管理查询由 D05 决定；D02 `q` 语义未细定 | D05 §3.5：status 默认 active，可选 deprecated/all（单用户工作区本机可管理），q 用 `normalize_text` 包含匹配；不改 D02 冲突/规范化 | GET 测试按 §3.5；D04 展示按枚举 |
| E-08 | D03 v1.0 兼容性表把 D02-R1.4 R10 的验证测试写为 B14（实际应为 B13；B14 是 M1 无 `profile_skills` 行边界） | 以 D03 测试定义 T-D03-B13 为正确交叉引用；D02-R1.4 R10 边界由 T-D03-B13 与 T-D02-N15/I5 验证；不改 D02/D03 原文，在 §11.1 与 R1.1 回执记录（C4） | D05 T-D05-G02-N03 保留；P3.1 回归引用 B13/B14 按正确对应 |

- 上述差异均已在不修改上游文件的前提下给出 D05 采用口径；如架构师要求上游改文，应由架构师发布新版本（D01～D04 已 PASS 冻结，D05 无权修改）。

## 12. 测试设计总览（全部 NOT RUN）

### 12.1 D05 测试 ID 分布与覆盖

各章表格定义 D05 合同/实现测试；除另有说明，每个 ID 唯一、均为**待实施设计规格（未执行、未声称通过）**。编号前缀 `T-D05-`。覆盖关系：

| 门禁/章节 | 测试 ID 范围 | 说明 |
|---|---|---|
| G01（§4.4） | T-D05-G01-P/N/B/C | owner 配置、跨 owner 拒绝、无泄露、配置切换、共享边界 |
| G02（§5.6） | T-D05-G02-P/N/B/C/I | M1/M2/M3 指纹确定性/敏感字段/重算/篡改/边界 |
| G03（§6.8） | T-D05-G03-P/N/B/C/I | 幂等重放/冲突/归档门控/锁顺序/状态机/并发/提交失败 |
| G04（§7.7） | T-D05-G04-P/N/B/I | 统一校验/错误结构/D04 文案/优先级/旧端点回归 |
| G05（§8.6） | T-D05-G05-P/N/B/I | 评价来源权限/唯一性/内部规则无 HTTP/不升级/候选选择 |
| G06（§9.6） | T-D05-G06-P/N/B/I | 日期格式/年份边界/四状态/展示契约/快照保留 |
| G07（§10.9） | T-D05-G07-P/N/B/I | 迁移 0007–0009/精确 30 表/守卫/种子/导出/清除/旧测试兼容 |

- 精确测试 ID 数量以文件扫描统计为准（§15 给出最终计数）；同一 ID 不得在多个表重复定义。
- D05 测试不替代 D01/D02/D03/D04 已设计的 94 项 D03 测试及其他上游测试矩阵；P3.1 实施时 D03 94 项、D02 测试与 D04 测试全部仍需实现/执行；D05 增加的是实施契约/端点/迁移/隔离/幂等/个人数据设计的验收测试。
- 所有测试使用合成数据（合成画像/合成 JD/合成仓库），不提交真实简历/面试/个人数据；数据库测试只连 `workbench_test`。
- **R1.3 / R1.4 新增测试（NOT RUN）**：R1.2 的 132 项全部保留；R1.3 新增 4 项 — G04 P04（M2-02～05 `SkillMutationSummary` 响应/ledger/重放一致）、G04 N09（M2-09 是唯一非摘要写响应例外）、G06 B06（日期完整字符串匹配与空白/换行拒绝）、G07 B03（默认保留、owner 受控清除、M2 共享数据保留矩阵）；R1.4 新增 1 项 — G07 N13（I-01 与 §10.7/§10.8/§10.9 生命周期静态交叉引用一致：默认保留、受控清除例外、M2 共享保留、无级联、无公开 DELETE API/普通 Repository 删除原语）；合计 **137 项**（G01 15、G02 23、G03 25、G04 16、G05 15、G06 16、G07 27），全部 NOT RUN。

### 12.2 测试执行顺序（P3.1 计划，不是本轮）

1. 纯函数/单测：规范化、日期、M1 指纹、M2 目录规范化/规则、M3 规则/快照/fingerprint、RuleAssessmentService。
2. 迁移/schema：0007–0009 introspection/compare_metadata/guard/downgrade；P2 迁移测试兼容重构回归。
3. Service+SQL 集成：owner 隔离、幂等/锁/并发、目录治理、映射生成/审核/确认、M3 生成/确认/历史复现；使用真实 PostgreSQL `workbench_test`。
4. API 契约：HTTP 状态/错误/响应 Schema/分页/敏感信息/幂等重放。
5. 前端（D04 实施后）：i18n/错误目录/日期 formatter/API 客户端/端到端交互；不得在 D05 本轮执行。
6. 质量门：ruff/mypy/pytest、eslint/tsc/next build、E2E；实际结果另行留档，不以本文件代替测试报告。

## 13. P3.1 实施工作计划（仅计划；本轮不创建任何代码/ORM/迁移）

### 13.1 计划模块与文件（P3.1 授权后创建；本轮全部未创建）

| 层 | 计划文件/模块 | 职责 |
|---|---|---|
| 配置 | `apps/api/app/core/config.py`（仅追加 `p3_owner_id` 字段/校验，不改 P1/P2 配置） | owner 配置（D05-A01）；P2 配置原样 |
| 领域 M1 | `app/domain/profile/{enums,entities,schemas,validators,date_rules,fingerprints}.py` | M1 枚举/ORM 实体（P3.1 才创建）/Pydantic 输入/跨行校验/日期规则/M1 指纹 |
| 领域 M2 | `app/domain/skills/{enums,entities,schemas,normalization}.py`、`app/domain/skills/seed/skills_seed_v1.json`（受控种子，经审查） | 目录/映射实体/Schema/规范化/种子数据 |
| 领域 M2 规则 | `app/domain/mapping/{rules,aggregator,fingerprints}.py` | M2 确定性映射规则、聚合器、指纹（与 D02 一致） |
| 领域 M3 | `app/domain/gap/{enums,entities,schemas,rules,snapshot,fingerprints}.py` | M3 实体/Schema/`m3-rules-1.0` 规则/snapshot/fingerprint |
| 服务 | `app/services/{career_profiles,skill_catalog,skill_mappings,gap_analyses,rule_assessment_service}.py` | 事务编排、幂等/owner/归档/锁/校验/规则调用 |
| Repository | `app/repositories/{career_profiles,skill_catalog,skill_mappings,gap_analyses}.py`；`idempotency.py` 追加 P3 白名单 | owner 过滤、锁查询、读写原语；不提供物理删除原语（§10.8 受控清除为经审批的离线受控运维例外，非公开 API/普通 Repository；与 §2.1 I-01 一致） |
| API | `app/api/{career_profiles,skills,skill_mappings,gap_analyses}.py`；`main.py` 注册路由 | 严格 HTTP 模型/错误映射/路由；无 PATCH/DELETE 禁用路由 |
| 迁移 | `apps/api/migrations/versions/0007_p3_career_profile.py`、`0008_p3_skill_mapping.py`、`0009_p3_gap_analysis.py`；`migrations/env.py` 仅追加实体导入 | 按 §10 建表/索引/约束/守卫不变 |
| 测试 | `apps/api/tests/test_migration_0007.py`/`0008`/`0009`、`test_p3_schema_head.py`、`test_p3_fingerprints.py`、`test_p3_dates.py`、`test_p3_profiles*.py`、`test_p3_catalog*.py`、`test_p3_mappings*.py`、`test_p3_gap*.py`、`test_p3_owner_isolation.py`、`test_p3_idempotency_concurrency.py`、`test_p3_errors.py`；P2 迁移测试兼容 helper 调整 | 覆盖 §12/各章矩阵；合成数据；workbench_test |
| 前端（后续工作包） | `apps/web/src/i18n/messages/zh-CN.json`（按 §7.4/§7.6 登记新增键/枚举）、API 客户端类型、P3 页面交互（按 D04 设计） | 仅消费 D05 合同与 D04 文案；不改 P1/P2 页面/路由；本轮未做 |

### 13.2 工作包与顺序（依赖驱动）

| 工作包 | 内容 | 前置 | 完成判据 |
|---|---|---|---|
| WP0 迁移与测试基础设施 | 0007/0008/0009 + env 导入；P2 迁移测试兼容重构（显式 0006 断言，不删测试）；P3 schema/introspection/compare_metadata/守卫/种子边界测试 | D05 冻结、P3.1 授权 | head=0009、30 表精确、零漂移、守卫通过、P2 旧测试全保留通过 |
| WP1 M1 | 配置/领域/仓库/服务/路由；owner/日期/指纹/RuleAssessmentService/评价唯一性/幂等/归档；M1 测试 | WP0（schema） | M1 相关 D05 测试全通过；无公开 rule_based 端点；M1 指纹/日期/owner 测试通过 |
| WP2 M2 目录治理 | 种子导入服务/目录 CRUD/冲突/状态机/幂等/并发/错误 | WP0、WP1 目录表 | D02-A 规则与 G01/G03/G04/G05 相关测试通过；目录快照不含 description |
| WP2 M2 映射 | 生成/审核/确认/聚合器/指纹/锁/并发/API | WP2 目录治理、P1 分析基线 | 生成/审核/确认、R21 历史、21 元组、摘要、指纹、确认门控测试通过 |
| WP3 M3 | snapshot/fingerprint/m3-rules-1.0/items/recommendations/summary/API/历史复现/freshness | WP1、WP2 映射、WP3 schema | D03 94 项测试实现通过 + D05 G02/G03/G04/G06/G07 相关测试；无 LLM；阈值未改 |
| WP4 横切集成 | owner/幂等/错误处理/D04 键表同步/P2 回归/并发混合/提交不确定/敏感信息扫描 | WP1–WP3 | D05 §12 全部适用测试通过；P1/P2 回归通过；无 500 泄漏/无敏感正文 |
| WP5 Web（按 D04） | i18n 目录/类型/格式化/API 客户端/P3 UI 流程（基于 D04 设计） | WP1–WP4 API 稳定、D04 实现 | D04 测试（AST/format/错误回退）与 P3 前端交互/E2E 通过；不改变 P2 路由/契约 |

- 依赖顺序为建议执行序，不是自动授权：P3.1 Coding 仅在 P3.0 Design Freeze 正式通过后启动（当前 LOCKED）。
- WP0 必须先行解决现有 P2 迁移测试对新 head 的兼容（§10.5），否则新增迁移会误伤既有断言；不得通过删除/放宽 P2 测试规避。

### 13.3 P3.1 质量门（计划；本轮未运行）

- 后端：`ruff check .`、`mypy`（strict）、`pytest`（含 unit/integration，数据库仅 `workbench_test`）；前端：`npm run lint:web`、`npm run typecheck:web`、`npm run build:web`；按仓库既有命令/CI。
- 质量门不得通过删除测试断言/伪造结果/跳过数据库约束来通过；失败需定位修复或记录风险并经审批；AI 辅助范围/测试输出/commit 等按 AGENTS.md 记录。
- 本轮未执行任何编译/Lint/类型检查/测试/DB 操作；D05 测试矩阵仅设计。

## 14. 假设、待复审确认项与风险

### 14.1 架构师 D05 v1.0 复审裁决与 R1.1 对应（裁决日期：2026-12-18）

| 提案/事项 | 架构师裁决 | R1.1 处理/落点 |
|---|---|---|
| D05-A01 owner 配置 | 接受（G01 PASS/CLOSED）；生产部署必须显式设置 `P3_OWNER_ID`，不依赖默认值 | §4.1；无设计变更 |
| D05-A02 `m1-assessments-1.0` | 接受（G05 PASS/CLOSED） | 无变更 |
| D05-A03 日期 API 外形 | 接受，修正 `0000` 错误顺序 | §9.2 年份优先校验（G06 整改） |
| D05-A04 freshness | 接受 | 无变更 |
| D05-A05 M3 分页/包裹 | 接受 | 无变更 |
| D05-A06 同来源评价唯一性 | 接受 | 无变更 |
| D05-A07 幂等键错误码 | 接受 | 无变更 |
| D05-A08 C1～C4 来源 | 退回修正 | §11.1 正确 C1～C4 追踪；P2 上传四项改 §11.1.1 P2-UPLOAD-C1～C4 |
| D05-A09 确认校验顺序 | 接受 D03 §8.2（C3 CLOSED） | §6.5.5；无变更 |
| D05-A10 不返回 `owner_id` | 接受 | 无变更 |
| D05-A11 统一分页 | 接受 | 无变更 |
| D05-A12 写响应最小化 | 补充例外：M2 review 按 D02 原契约返回受影响行，其他写操作摘要 DTO，说明幂等 ledger 对 `review_note` 的处理 | §3.5/§3.6/§6.6；§7.7 新增 P03/N07 |

### 14.1.1 架构师 D05 R1.1 复审裁决与 R1.2 对应（裁决日期：2026-12-18）

| 提案/事项 | 架构师 R1.1 裁决 | R1.2 处理/落点 |
|---|---|---|
| D05 R1.1 整体 | **FAIL — R1.2 REQUIRED**；建议增量修订、不推倒 R1.1 | 本文件（基于 R1.1 增量修订）；v1.0/R1.1 历史文件保留 |
| C1～C4 追踪、P2-UPLOAD-C1～C4 编号、C2 总体方向、C3 §8.2、C4 B13/B14 | 接受 | 保留（§11.1/§11.1.1/§11 E-08）；C1 的 CHECK 表达式按 R12-01 加 `IS NOT NULL`（§10.3.3） |
| G01 owner 隔离 / G05 评价来源 | 维持原 PASS/CLOSED | 未改设计 |
| G07 Migration/数据治理（FAIL — BLOCKING：CHECK NULL 漏洞） | R12-01：加入非空约束并补 DB 拒绝测试 | §10.3.3 CHECK 逐字加 `IS NOT NULL`；§10.9 新增 P09、N09～N12，更新 P05/P08/N08；§11.1 C1 |
| G02 指纹契约（PARTIAL：strict 调用点未统一） | R12-02：全部 P3 哈希调用统一 strict helper；种子导入 request_hash 同样 strict；无含义不明确的 `canonical_json` 调用；P1/P2 行为保留 | §5.1 第 7 条（调用点唯一性清单）；§5.3 `catalog_snapshot_hash` 改 strict；§10.4 种子导入改 strict；§5.6 新增 P07 |
| G03 事务与并发（PARTIAL：M1-05 校验顺序不一致） | R12-03：统一 §6.5.2 与 §7.2 步骤，并新增错误优先级测试 | §6.1/§6.5.2/§7.2 三处统一（对齐 D01 §12：领域校验 → 父版本 → 目录状态门控（技能行锁）→ 归档门控）；§6.8 新增 N12 |
| G04 API 与错误码（PARTIAL：A12 跨章节矛盾与隐私边界） | R12-04：修订 I-12、幂等表、导出、保留策略的 A12 旧表述；R12-05：明确 `review_note` 在共享数据/个人清除/导出边界并取得 PO 确认 | §2.1 I-12/I-13、§2.3 A12、§3.5/§3.6、§6.3、§6.6、§10.6、§10.7 第 3/5 条、§10.8；§7.7 新增 N08；PO 确认登记为待办（未代 PO 确认） |
| G06 日期契约（PARTIAL：ASCII 正则与 10000 年边界） | R12-06：`^[0-9]{4}-[0-9]{2}-[0-9]{2}$`；明确 10000 年错误码并同步测试 | §9.1/§9.2 改 ASCII 正则并明确 `10000-01-01` → 422 `validation_error`（年份越界仅四位语法后 0000–0999）；§7.3 同步；§9.6 新增 B05 |
| R12-07 测试 | 保留原 123 项并新增针对性测试 | 保留 123 项 + 新增 9 项 = 132 项（全部 NOT RUN）；§12.1/§15.1 统计 |

### 14.1.2 架构师 D05 R1.2 复审裁决与 R1.3 对应（裁决日期：2026-12-18）

| 项目 | 架构师 R1.2 裁决 | R1.3 处理/落点 |
|---|---|---|
| D05 R1.2 整体 | **FAIL — R1.3 REQUIRED**；增量修订、不推倒 R1.2 | 本文件（基于 R1.2 增量修订）；v1.0/R1.1/R1.2 历史文件保留 |
| R12-01 CHECK NULL 修复 / R12-02 strict 调用点 / R12-03 M1-05 顺序与错误优先级 / R12-07 原 123 + 新增 9 = 132 项 | 接受 | 保留（§10.3.3、§5.1 第 7 条、§6.1/§6.5.2/§7.2、§12.1） |
| G01 / G02 / G03 / G05 | **CLOSED**（R1.2 复审） | R1.3 未改其设计；状态按架构师裁决 |
| D05-G04 API 与错误码（OPEN） | R13-01：M2-02～M2-05 写响应统一为最小 `SkillMutationSummary`，ledger 同结构；M2-09 唯一例外；不得擅自增加 A12 例外 | §2.1 I-12/I-13、§2.3 A12、§3.2、§3.5、§3.6、§6.3、§6.5.3、§6.6、§7.2、§7.7、§10.6、§10.7；§7.7 新增 P04/N09 |
| D05-G06 日期契约（OPEN） | R13-03：完整字符串匹配（`re.fullmatch`），拒绝前导/尾随空白、末尾换行、CRLF、Unicode 数字、五位年份；不得 `strip()` 静默接受 | §7.3、§9.1、§9.2、§9.6；新增 B06；B05 全部保留 |
| D05-G07 Migration/个人数据治理（OPEN） | R13-02：统一默认保留与受控清除表述；导出/清除/备份恢复三生命周期一致；不新增表/删除 API/ORM 删除原语 | §3.6、§6.6、§10.6、§10.7、§10.8、§10.9；§10.9 新增 B03 |
| R13-04 PO 数据治理决定（BLOCKING） | PO 正式确认 M2 共享 `review_note`/M2-09 ledger 保留政策 | **PO 决定：ACCEPT（2026-12-18，本会话）**；7 项政策记录见 §10.7 第 5 条与 R1.3 回执 §5；G04/G07 仍待架构师复核，本文件不自行关闭 |
| R1.3 测试 | 原 132 项全部保留，新增 4 项唯一 | 132 + 4 = **136 项**，全部 NOT RUN（§12.1/§15.1） |

### 14.1.3 架构师 D05 R1.3 复审裁决与 R1.4 对应（裁决日期：2026-12-18）

| 项目 | 架构师 R1.3 裁决 | R1.4 处理/落点 |
|---|---|---|
| D05 R1.3 整体 | **FAIL — R1.4 REQUIRED**；增量修订、不推倒 R1.3；不宣布 PASS/Freeze，不解锁 P3.1 | 本文件（基于 R1.3 增量修订）；v1.0/R1.1/R1.2/R1.3 历史文件保留 |
| R13-01（G04） | 接受 → **G04 CLOSED**（M2-02～05 统一 `SkillMutationSummary`；ledger/首次响应/重放一致；完整目录详情仅经 M2-01 `GET /skills`；M2-09 唯一例外） | 未改设计；保留（§2.1 I-12/I-13、§2.3 A12、§3.2/§3.5/§3.6、§6.3/§6.5.3/§6.6、§7.2/§7.7） |
| R13-03（G06） | 接受 → **G06 CLOSED**（`re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value)`；拒绝前导/尾随空白、末尾换行、CRLF、前导换行、Unicode 数字、五位年份；禁止 `strip()`；年份规则/四状态/`m3-rules-1.0` 不变；B05 保留+B06） | 未改设计；保留（§7.3、§9.1/§9.2、§9.6） |
| R13-04（PO 数据治理） | ACCEPT 已登记 → 满足；不再把 R12-05 标记为待 PO 决定 | 保留（§10.7 第 5 条、§14.1.2、R1.3 回执 §5） |
| G01 / G02 / G03 / G05 | 维持 **CLOSED**，不重开 | R1.4 未改其设计 |
| R13-02 主要设计 / G07（OPEN，BLOCKING） | 默认保留＋M1/M3 §10.8 受控清除＋M2 共享保留的三层治理设计接受；但 §2.1 I-01 仍无条件写“不物理删除”，与 §10.7.1/§10.8 冲突 → G07 仍 OPEN | 按 R14-01 修订 §2.1 I-01 为“默认不物理删除＋§10.8 受控清除例外＋M2 共享保留＋FK RESTRICT 显式顺序删除不依赖级联”；§10.7.1、§10.8.1 补交叉引用并保持原语义；§10.9 新增 N13；详见 §0/§15 |
| R14-01～R14-04 | R14-01 修订 I-01；R14-02 全文一致性扫描；R14-03 静态交叉引用测试；R14-04 回执与 Registry | 已完成并提交复审：R14-01 → §2.1 I-01；R14-02 → §2.1/§10.7/§10.8/§10.9/§12.1/§15 一致；R14-03 → §10.9 T-D05-G07-N13；R14-04 → 本文件、R1.4 回执、Registry v1.9 |
| 上游核验 | 若 D01 §14 或其他上游冻结条款对离线受控清除有绝对禁止，须先提交架构师裁决 | D01-R2.3 §14 第 1 条限制 P3.0 不提供物理删除端点/Repository delete 原语，第 5 条明确历史保留策略及受控清除边界设计交由 D05-G07 正式设计、实际清除能力实施前需独立 ADR/授权与受控运维流程；不存在对离线受控清除的绝对禁止，无需提交上游冲突裁决；D01 原文未改 |
| R1.4 测试 | 建议新增 T-D05-G07-N13（I-01 无条件禁止检查、默认无 TTL/无自动清理、M1/M3 仅 §10.8、M2 共享保留、不级联、无公开 DELETE API/普通 Repository 删除原语） | 原 136 项全部保留 + 新增 1 项 = **137 项**，全部 NOT RUN（§12.1/§15.1） |
| 文档更正（非设计变更） | — | R1.1 计划 SHA-256 的历史记录（R1.1/R1.2/R1.3 回执与 R1.2/R1.3 计划抬头）把实测值 `17FE70CB48631072567AB62C6FE6E392B14760620A7E14572ADDF7FDCE82CFD0` 误记为多一个字符的 65 位字符串（`…14572ADD7F7FDCE82CFD0`）；R1.4 起按 64 位实测值引用，历史文件原样保留未改 |

### 14.2 剩余风险（供复审/后续阶段）

1. **未执行测试**：本文件所有测试/迁移/API 均为设计，未编译/未运行/未连接数据库；不能以设计代替验收。P3.1 必须实际执行并记录。
2. **迁移兼容风险**：现有 P2 迁移测试依赖 head=0006；WP0 必须按 §10.5 做不删断言的兼容重构；否则新增 0007+ 会使旧测试失败。
3. **迁移表达式风险**：D01 的日期 CHECK 某些表达式可能受 PostgreSQL 版本/immutability 限制；§10.3.1 采用等价日期边界/区间表达式并保留 Service 兜底；P3.1 必须用 PostgreSQL 17 实测。
4. **大快照/性能风险**：M3 `input_snapshot_json` 可能很大；生成/确认同步事务内完成，列表不返回快照/全量 items；大快照写放大与分页性能需在 P3.1 压测/边界测试验证；D05 未引入异步 Worker（遵守 D03）。
5. **锁粒度风险**：M2 全分析级 sets/mapping rows 锁与 M3 多表锁在混合并发下需用 §6.7 测试验证无死锁；M1/M3 profile 行锁为串行化关键；不得为性能移除锁而不重新评审。
6. **隐私/运营风险**：导出/受控清除仅设计、未实现；未来实现前需独立 ADR/审批/运维控制，备份残留无法立即物理消除；数据库外审计档案需要独立访问控制。
7. **D04 同步风险**：D04-R2.3 已 PASS，P3 新错误码/枚举需在 P3.1 前端实现时同步写入 `zh-CN.json` 并通过 AST/类型检查；本轮未修改 D04；如架构师要求先更新 D04 设计再 Freeze，需走新版本。
8. **ADR/Freeze 风险**：ADR-P3-007～011 仍 Proposed（待 PO 正式接受核验）；是否新增 ADR-P3-012 未决定；P3.0 Design Freeze 需完成这些门禁，与 D05 代码无关。
9. **C1～C4 追踪风险（已解决）**：架构师 D05 v1.0 复审已明确 C1～C4 为 D03 复审四项；R1.1 已按追踪表落实（C1 CHECK 1–4、C2 strict canonical、C3 接受 §8.2 并 CLOSED、C4 B13/B14 更正记录），P2 上传四项改列 P2-UPLOAD-C1～C4（§11.1.1）；后续如架构师认为 C4 需 D03 勘误版本，另按治理流程处理，D05 不改 D03。
10. **单用户隔离边界风险**：owner 不过滤 M2/目录（无 owner 列），不是多用户安全模型；若未来多用户需求须独立设计，不能把 `p3_owner_id` 宣称为租户隔离。
11. **R1.2 并发/顺序统一验证风险**：M1-05 引入 `skill_catalog` 行锁（`FOR SHARE`, id ASC）与 M2 目录写行锁（`FOR UPDATE`）的串行化；P3.1 必须在 `workbench_test` 用真实 PostgreSQL 跑 T-D05-G03-C04/N11/N12 与混合并发 T-D05-G03-C01 验证无死锁/无陈旧引用/错误优先级与统一顺序一致；M3 P2 线性化语义由 T-D05-G03-C05 验证；若实现偏离锁序或统一顺序（§6.1/§6.5.2/§7.2），拒绝。
12. **R1.2 CHECK NULL 修复的实测风险**：`ck_gap_analysis_items_required_levels` 的 `IS NOT NULL` 语义必须在 P3.1 用真实 PostgreSQL 通过 T-D05-G07-P05/P08/P09 与 N08～N12 验证；Service 层校验不能替代数据库层保证（架构师 R1.1 复审明确）。
13. **PO 数据治理决定已取得（R1.3 / R13-04）**：PO 于 2026-12-18 本会话正式确认数据治理政策 **ACCEPT**（M2 共享映射 `review_note` 与 M2-09 幂等 ledger 在 owner 清除后保留；M3 快照 `review_note` 副本随 owner 清除；导出副本按导出包生命周期；M2 源数据后续删除/脱敏须独立 ADR 与 PO 审批；备份按既定留存/恢复政策）；记录见 §10.7 第 5 条、§14.1.2 与 R1.3 回执 §5。G04、G06 已由架构师 R1.3 复审接受 CLOSED；G07 仍 OPEN（R1.4 已按 R14-01～R14-03 修订 I-01 并提交证据，待架构师复核）；PO 确认不替代架构师复审，也不宣布 Freeze。
14. **测试总量**：D05 测试设计现为 137 项（R1.2 的 132 项全部保留 + R1.3 新增 4 项 + R1.4 新增 1 项 G07 N13），全部 NOT RUN。
15. **strict helper 调用点静态风险**：P3.1 实现必须通过 T-D05-G02-P07 的静态/单元检查确保无未限定 `canonical_json(` 调用；历史代码/新增种子导入代码都需走统一 helper，否则按 G02 整改失败处理。
16. **R1.3 响应契约统一验证风险**：M2-02～M2-05 写响应与 ledger 改为最小 `SkillMutationSummary` 后，P3.1 必须通过 T-D05-G04-P04/N09 验证四个端点的首次响应、同 key 重放与 `idempotency_records.response_json` 逐字段一致，且 M2-09 review 是唯一非摘要写响应例外；客户端完整目录读取走 M2-01 `GET /skills`，不依赖写响应。
17. **R1.3 生命周期与日期匹配实测风险**：默认保留/受控清除/M2 共享保留矩阵须在 P3.1 通过 T-D05-G07-B03 与 B02/N06/N07 在真实 PostgreSQL 验证；日期 `re.fullmatch` 的空白/换行/CRLF 拒绝矩阵须通过 T-D05-G06-B06 在 API 与 Service 两条路径验证；B05 用例集全部保留；R1.4 的 §2.1 I-01 与 §10.8 受控清除一致性由 T-D05-G07-N13 静态交叉引用测试验证（默认无 TTL/无自动清理、M1/M3 仅 §10.8 受控清除、M2 共享保留、不级联、无公开 DELETE API/普通 Repository 删除原语）。
18. **R1.4 上游委派边界风险**：D01-R2.3 §14 第 5 条已把历史保留策略与受控清除边界设计交由 D05-G07 正式设计；D05 §10.8 的受控清除是未来离线受控运维能力（P3.0/P3.1 不实现），实际实施前仍须独立 ADR/授权与受控运维流程；若未来上游冻结条款变更，按治理流程另行申请，不擅改 D01～D04。

## 15. 自检、门禁关闭证据索引与状态

### 15.1 D05-G01～G07 关闭证据索引（G01～G06 已 CLOSED；G07 待 R1.4 复审）

| 缺口 | 本文件章节/证据 | 验收测试设计 | 当前状态 |
|---|---|---|---|
| D05-G01 owner 配置与全端点隔离 | §2.3 D05-A01/A10；§4（§4.1–§4.3）；§11 E-01/E-03 相关 | §4.4 T-D05-G01-*（15 项） | **CLOSED**（架构师 D05 v1.0 复审 PASS；R1.1/R1.2/R1.3/R1.4 未改设计） |
| D05-G02 M1/M2/M3 指纹契约与重算 | §5（§5.1 严格 canonical + 第 7 条调用点唯一性；§5.3 `catalog_snapshot_hash` strict；§5.4 子摘要 strict；§5.2/§5.5 保持）；§10.4 种子导入 strict；§11 | §5.6 T-D05-G02-*（23 项 = 原 18 + R1.1 4 + R1.2 P07） | **CLOSED**（架构师 D05 R1.2 复审接受 R12-02；R1.3/R1.4 未改设计） |
| D05-G03 归档门控/事务/锁/幂等/并发 | §3.2；§6（§6.1 锁序 + M1-05 顺序；§6.5.2 统一校验顺序；§6.5.4/§6.5.5；§6.6/§6.7）；§7.2 同步；§11 | §6.8 T-D05-G03-*（25 项 = 原 21 + R1.1 3 + R1.2 N12） | **CLOSED**（架构师 D05 R1.2 复审接受 R12-03；R1.3/R1.4 未改设计） |
| D05-G04 校验矩阵/错误码/D04 中文映射 | §2.1 I-12/I-13；§2.3 A12；§3.1/§3.2/§3.5/§3.6；§6.3/§6.5.3/§6.6；§7（§7.1–§7.6）；§10.6/§10.7/§10.8；§11 E-02/E-03/E-05 | §7.7 T-D05-G04-*（16 项 = 原 11 + R1.1 2 + R1.2 N08 + R1.3 P04/N09） | **CLOSED**（架构师 D05 R1.3 复审接受 R13-01；R1.4 未改设计） |
| D05-G05 评价来源权限/RuleAssessmentService | §3.3.2–§3.3.3；§8（§8.1–§8.5）；§11 E-04 | §8.6 T-D05-G05-*（15 项） | **CLOSED**（架构师 D05 v1.0 复审 PASS；R1.1/R1.2/R1.3/R1.4 未改设计） |
| D05-G06 日期/年份边界/序列化/展示 | §2.3；§3.3.2；§7.3；§9（§9.1/§9.2 完整字符串匹配 `re.fullmatch`；§9.3–§9.5 保持）；D04 §8 对接 | §9.6 T-D05-G06-*（16 项 = 原 13 + R1.1 B04 + R1.2 B05 + R1.3 B06） | **CLOSED**（架构师 D05 R1.3 复审接受 R13-03；R1.4 未改设计） |
| D05-G07 迁移 0007+/导出/保留/清除 | §2.1 I-01（R1.4 修订：默认不物理删除＋§10.8 受控清除例外＋M2 共享保留）；§10（§10.1–§10.8，§10.3.3 CHECK 加 `IS NOT NULL` 已接受；§10.6 导出与 `review_note` 副本生命周期；§10.7 默认保留/共享数据边界；§10.8 受控清除范围、顺序与审计）；§11.1 C1～C4；§11.1.1 P2-UPLOAD-C1～C4 | §10.9 T-D05-G07-*（27 项 = 原 18 + R1.1 2 + R1.2 P09/N09/N10/N11/N12 + R1.3 B03 + R1.4 N13） | **OPEN — R1.4 已修订 §2.1 I-01 与 §10.8 冲突并提交一致性证据，待架构师复审** |

**D05 新增测试 ID 精确统计（按文件扫描去重；R1.4）**：G01 15 项、G02 23 项、G03 25 项、G04 16 项、G05 15 项、G06 16 项、G07 27 项，合计 **137 项**（其中 R1.2 的 132 项全部保留 + R1.3 新增 4 项：G04 P04/N09、G06 B06、G07 B03 + R1.4 新增 1 项：G07 N13；均为 NOT RUN；跨章节引用同一 ID 不计为新测试）。

### 15.2 任务书特别强制要求核对

| 要求 | 核对结果 | 落点 |
|---|---|---|
| 1. 承接 D01-R2.3、D02-R1.4、D03 v1.0、D04-R2.3 全部冻结契约 | 未修改上游；所有 API/表/规则/阈值/日期/文案映射承接；差异只登记不改文 | §2、§3、§5–§11 |
| 2. 预计 30 张业务表，迁移必须精确表集合断言 | 16+9+2+3=30；逐表枚举；迁移 0007/0008/0009；head=0009 | §10.2–§10.3、§10.5、§10.9 T-D05-G07-P01/P05 |
| 3. 只允许 `workbench_test` 作为未来测试数据库 | 迁移测试/所有 DB 测试只连 workbench_test；env.py 守卫不改 | §10.1、§10.5、§12.2、§13.3 |
| 4. 不得复用/改写 `t1_6b_upgrade_head=True` 专用迁移入口 | P3 不使用/不设置该 marker；不改 env.py 守卫分支；测试用统一 guarded helper | §10.1、§10.5、T-D05-G07-P06 |
| 5. D03 `m3-rules-1.0` 阈值不得擅自修改 | D05 只引用/消费，不改阈值表/优先级/规则版本；未来改动需新 rule_version | §2.1 I-05、§8.4、§9.5、§11 E-01 |
| 6. M3 三张表纳入 G07 个人数据治理 | 导出含 M3 三表；历史保留；受控清除按 owner 删除 M3 图并说明顺序/RESTRICT/P2 边界 | §10.6–§10.8、T-D05-G07-N04/N06/N07/B01/B02 |
| 7. 补齐此前 C1～C4 四项非阻断性架构修正 | R1.1 按架构师整改追踪表落实；R1.2：C1 等级 CHECK 加 `IS NOT NULL` 修复 NULL 漏洞（§10.3.3）；C2 全部调用点统一 strict（§5.1 第 7 条/§5.3/§10.4）；C3 确认顺序（§6.5.5/D03 §8.2，架构师 CLOSED）；C4 D02 R10 测试交叉引用 B13/B14 更正（§11.1，不改 D02/D03）；P2 上传四项另列 P2-UPLOAD-C1～C4（§11.1.1）；R1.3 未改 C1～C4 设计 | §11.1、§11.1.1、§5.1、§10.3.3、§10.9 |
| 8. 核实 M1 同来源评价记录的唯一性及选择规则 | `UNIQUE(profile_skill_id, assessment_origin)` 最终裁决；请求层/服务层生成；重复 fail-closed；D03 优先级逐维首个非 NULL；候选全留 | §8.3、T-D05-G05-N04/P05/I01 |
| 9. R1.2 定向整改 R12-01～R12-07（架构师 D05 R1.1 复审） | 全部落实：R12-01 CHECK NULL 修复 + DB 拒绝/合法测试；R12-02 strict helper 调用点统一；R12-03 M1-05 顺序统一 + 优先级测试；R12-04 I-12/§6.3/§10.6/§10.7 A12 例外一致；R12-05 `review_note` 允许路径与共享数据保留边界 + PO 确认（R1.3 已取得 PO ACCEPT）；R12-06 ASCII 正则与 10000 年格式错误；R12-07 原 123 项保留 + 新增 9 项 = 132 项 NOT RUN | §5.1/§5.3/§10.4；§6.1/§6.5.2/§7.2；§2.1/§3.6/§6.3/§6.6/§10.6/§10.7/§10.8；§9.1/§9.2/§7.3；§12.1 |
| 10. R1.3 定向整改 R13-01～R13-04（架构师 D05 R1.2 复审） | 全部落实：R13-01 M2-02～05 改 `SkillMutationSummary` 且 ledger 同结构、M2-09 唯一例外（§2.1/§2.3/§3.5/§3.6/§6.3/§6.5.3/§6.6/§7.2/§7.7/§10.6/§10.7；新增 T-D05-G04-P04/N09）；R13-02 默认保留 + 受控清除统一、M2 共享数据保留、导出/备份一致（§10.6/§10.7/§10.8/§10.9；新增 T-D05-G07-B03）；R13-03 日期完整字符串匹配 `re.fullmatch`（§7.3/§9.1/§9.2；新增 T-D05-G06-B06；B05 全部保留）；R13-04 PO 正式确认数据治理政策 ACCEPT（§10.7 第 5 条/§14.1.2/回执 §5） | §3.5–§3.6、§6.3–§6.6、§7.2、§7.7、§9、§10、§12.1、§14.1.2、§15.1 |
| 11. R1.4 定向整改 R14-01～R14-04（架构师 D05 R1.3 复审） | 全部落实：R14-01 §2.1 I-01 改为“默认不物理删除＋§10.8 受控清除例外＋M2 共享保留＋FK RESTRICT 显式顺序删除不依赖级联”；R14-02 全文一致性扫描同步 I-01/§10.7/§10.8/§10.9 与 §13.1 限定语；R14-03 §10.9 新增静态交叉引用测试 T-D05-G07-N13；R14-04 本文件、R1.4 回执、Registry v1.9；原 136 项保留＋新增 1 项＝137 项 NOT RUN | §2.1、§10.7～§10.9、§12.1、§13.1、§14.1.3、§15.1 |

### 15.3 自检结果（本轮实际执行范围）

- [x] R1.4 仅新增 `docs/p3/P3_IMPLEMENTATION_PLAN_R1.4.md`、`docs/p3/P3_0_D05_R1.4_REVIEW_SUBMISSION.md`、`docs/p3/P3_0_TASK_REGISTRY_v1.9.md`（均新增，不覆盖 v1.0/R1.1/R1.2/R1.3 与 v1.5～v1.8 及上游历史版本）；未创建 ORM/Migration/API/前端代码；未修改 D01～D04/P1/P2/ADR/索引/历史版本；未执行 Git 写操作；未连接数据库。
- [x] 架构师裁决登记：D05 v1.0 FAIL；D05 R1.1 FAIL（R1.2 REQUIRED）；D05 R1.2 FAIL（R1.3 REQUIRED）；D05 R1.3 FAIL（R1.4 REQUIRED）；G01/G02/G03/G05 维持 CLOSED；G04、G06 CLOSED（R1.3 复审接受 R13-01/R13-03）；G07 OPEN（R1.4 已提交整改证据，待架构师复审）；不自行宣布 D05 PASS/Freeze；P3.1 保持 LOCKED。
- [x] 已按 R14-01～R14-04 完成整改（§0、§14.1.3）；R1.4 仅修订架构师 R1.3 复审定向要求与受影响交叉引用，其余章节保持 R1.3 原文语义；未修改上游原文；D03 §8.2/§9.4 顺序差异（E-01）等既有登记保留。
- [x] 测试均为设计规格，**未执行、未声称通过**；R1.3 的 136 项全部保留 + R1.4 新增 1 项（T-D05-G07-N13）= 137 项；未运行编译/Lint/类型检查/单元/集成/并发/契约/迁移/DB 测试；未连接数据库。
- [x] `m3-rules-1.0` 阈值、两轴语义、rejected 历史、日期四状态、P2-UPLOAD-C1～C4、P1/P2 既有契约、C1～C4 追踪、M2 写响应与 M2-09 唯一例外、日期 `re.fullmatch`、默认保留与 §10.8 受控清除三层治理均未被 R1.4 修改（I-01 仅按 R14-01 与既定 §10.7/§10.8 对齐）；C1 的 CHECK 表达式（含 `IS NOT NULL`）、C2 strict 调用点、M1-05 顺序保持不变。
- [x] 自检未发现需要新增 ADR 的 D05 决策；未修改 ADR-P3-001～011；ADR-P3-007～011 仍 Proposed 的状态由 Registry v1.9 登记，Freeze 核验待办。
- [x] PO 数据治理政策已正式确认：**ACCEPT（2026-12-18，本会话）**，覆盖 7 项（§10.7 第 5 条、§14.1.2、R1.3 回执 §5）；R1.4 未改动；不代 PO 作决定、不以架构师意见代替 PO 决定；G07 仍待架构师复审。
- [x] 上游核验（R14 指令）：D01-R2.3 §14 第 1 条限制 P3.0 端点/Repository 物理删除，第 5 条将受控清除边界设计交 D05-G07 并明确实际清除前仍需独立 ADR/授权与受控运维流程，未对离线受控清除作绝对禁止，无需提交架构师上游冲突裁决；D01 原文未改。

### 15.4 本轮状态与下一步

- **D05 R1.4 已交付，等待架构师 R1.4 复审**；D05 v1.0、R1.1、R1.2、R1.3 架构师裁决均为 FAIL；本文件不构成 D05 PASS、不宣布 P3.0 Design Freeze、不授权 P3.1 启动。
- D05 门禁：G01/G02/G03/G05 维持 CLOSED；G04、G06 CLOSED（R1.3 复审接受 R13-01/R13-03）；G07 OPEN（R1.4 已按 R14-01～R14-03 修订 §2.1 I-01 并提交一致性证据，待架构师复核关闭）；PO 数据治理政策已确认 ACCEPT（R13-04，2026-12-18）。
- P3.0 Design Freeze：CONDITIONAL — 未完成（D05 未 PASS、G07 未 CLOSED、ADR 核验/最终一致性审查/PO+架构师确认未完成）；不宣布 Freeze。
- P3.1 Coding：PO AUTHORIZED / LOCKED — Freeze 正式通过前保持 LOCKED；D05 R1.4 交付后 Coding Agent 停止，不启动 P3.1。

