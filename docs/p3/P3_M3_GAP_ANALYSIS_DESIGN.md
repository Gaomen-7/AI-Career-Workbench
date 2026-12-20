# P3.0-D03 — M3 Gap Analysis 设计（Gap Analysis Design）

- 文档版本：D03 v1.0（首版）
- 文档状态：**P3.0-D03 AUTHORIZED / IN PROGRESS**；本文件为 D03 交付稿，等待架构师 D03 复审；**不自行宣布 D03 PASS，不宣布 P3.0 Design Freeze，不启动 D05/P3.1**
- 日期：2026-12-18
- 阶段：P3.0 Architecture & Design（仅设计文档）
- 仓库基线：`7e0a9bc7c82695f4c42f250d9170b1864f54d96c`（main）；数据库基线：P2 Migration `0006`（16 张业务表）
- 依据：架构师《P3.0 架构治理 — Task Registry v1.3 依赖核验与解阻裁决》与《P3.0-D03 正式执行任务书》（2026-12-18）
- 必须继承：`docs/p3/P3_M1_CAREER_PROFILE_DESIGN_R2.3.md`（D01-R2.3 PASS）、`docs/p3/P3_M2_JD_SKILL_MAPPING_DESIGN_R1.4.md`（D02-R1.4 PASS）、`docs/adr/ADR-P3-003-versioned-gap-analysis.md`（Accepted）、`docs/adr/ADR-P3-004-simplified-chinese-default.md`、`docs/adr/ADR-P3-005-single-user-authentication-deferred.md`、`docs/adr/ADR-P3-006-preserve-p2-evidence-trust-model.md`、P1 `docs/p1/P1_DESIGN.md`、P2 冻结契约 `docs/p2/API_CONTRACT_P2_V1_R2.3.md` 与 `docs/DATABASE_SCHEMA_P2_T3_T5_PROPOSAL_R2.2.md`。
- 本文件不重复上游工件正文；字段名、状态枚举与规则编号以上游原文为准，冲突时以上游已 PASS 的冻结契约为准并在 §12 登记。

## 0. 摘要与不可突破边界

### 0.1 设计摘要

1. M3 Gap Analysis 是**版本化、确定性、可复现、可追溯**的能力差距分析：输入为 M1 已确认画像修订、P1 已确认 JD Analysis、M2 active 映射版本及其目录快照、P2 引用对象的消费时点状态；不调用 LLM、嵌入模型或数值置信度，不自动评定用户能力等级。
2. 新增 3 张 M3 业务表：`gap_analyses`（分析版本容器与不可变输入快照）、`gap_analysis_items`（每个 Requirement / 有效映射技能的确定性结论项）、`gap_recommendations`（由结论项确定性派生的改进建议）；Migration `0007+` 仅由 D05 规划，本轮不创建。
3. M3 严格区分四类结论：`no_gap`（满足）、`skill_gap`（技能不足）、`evidence_gap`（证据不足）、`info_unknown`（信息未知/未知等级不折算为 0）；对未解决 Requirement 额外生成 `requirement_unresolved` 项，保留为“未映射的岗位要求”，不虚构技能差距。
4. M3 严格分别消费并展示 D01-R2.3 §6.4 工程事实有效性与 §6.5 用户能力归属资格；`referenced_fact_validity='unknown'` 与 `user_attribution_qualified=true` 可并存，不得合并为单一“不支持”或“无归属”状态。
5. M3 完整承接 D01-R2.3 §10 四种日期顺序状态（`definite_valid` / `indeterminate` / `open_ended` / `not_comparable`）并在快照与结论详情中保留；`m3-rules-1.0` 的差距判定不依赖经历先后，任何未来依赖时间顺序的规则必须按四种状态分别定义。
6. `gap_analyses.input_fingerprint` 由 D03 按本文 §5 冻结的完整输入清单与 canonical JSON + SHA-256 规则计算；不得复用 M1 `content_fingerprint` 或 M2 的任一指纹替代。
7. M3 **只消费** active 映射版本及其不可变 `catalog_snapshot_json`/`requirements_resolution[]`/`rejected_candidates[]`；未映射、驳回历史、有效映射三者概念分离、分别保留，历史分析只读冻结快照，不回查当前 `skill_catalog`。
8. 已确认（`confirmed`）分析不可原地修改；输入变化产生新的分析版本，历史版本永久保留；版本“失效”仅作为读取时的新鲜度提示，不自动废除历史结论。

### 0.2 不可突破边界（本设计遵守）

- 不修改 D01 九表、D02 两张表、P1/P2 冻结设计、冻结契约、Migration `0001`–`0006`、ADR 文件。
- 不创建 ORM、Migration `0007`、HTTP API 或前端代码；不连接或修改数据库；不执行 Git Add/Commit/Push 或其他 Git 写操作。
- 不启动 D05、不启动 P3.1；不自行宣布 D03 PASS、不宣布 P3.0 Design Freeze。
- 不引入 LLM/Embedding/数值置信度/自动能力等级提升；不把用户声明、用户材料、贡献声明或 `agent_reported` 报告呈现为“系统验证的用户能力”；不存在 `system_verified` 评价来源。
- P3.0 不提供物理删除；M3 三表不实现 DELETE 原语，全部外键 `ON DELETE RESTRICT`。
- 测试仅使用合成数据与 `workbench_test`（未来实施阶段）；本轮 §11 全部为待实施设计规格，**未执行、未声称通过**。

## 1. 输入基线与前置约束

### 1.1 继承 D01-R2.3（M1 Career Profile）

| 继承项 | 对 M3 的硬约束 | 落点 |
|---|---|---|
| 修订可用性（§8.1） | 仅 `confirmed` 修订可被正式 Gap Analysis 引用；`draft` 仅临时预览（生成的 Gap Analysis 为 `draft`，不可确认）；`superseded` 仅历史追溯，不得新分析 | §4.1、§8、§11 |
| 修订不可变与 `content_fingerprint`（§9.1） | M1 修订内容与指纹创建后不变；M3 引用 `career_profile_revision_id` + `content_fingerprint`，不得回写或修改 | §5、§7 |
| 指纹职责（§9.2/§9.3） | M3 `input_fingerprint` 覆盖全部外部输入（M1 + P1 + M2 + P2 状态 + rule_version），不得复用 M1 指纹；不得回写 M1 指纹 | §5 |
| 工程事实有效性轴（§6.4） | `referenced_fact_verification` / `referenced_fact_validity` / `fact_valid_for_support` 仅表达工程事实维度；`unknown` fail-closed（`fact_valid_for_support=false`） | §6.2、§6.4 |
| 用户能力归属资格轴（§6.5） | `user_attribution_qualified` / `attribution_basis` 独立表达；`git_metadata` / `system_verified` / `agent_reported` 恒为 `false`；`context` 不计入充分性 | §6.2、§6.4、§11 |
| 组合输出（§6.5.2） | `counts_as_capability_support = support_role IN ('primary','supporting') AND user_attribution_qualified AND fact_valid_for_support`；`support_limit_reason` 按冻结优先级；不变量：false 必非 NULL、true 必 NULL | §6.4 |
| 必需消费规则（§6.5.3） | 不得只消费 `counts_as_capability_support` 单布尔；必须分别消费并展示两轴字段、`support_role`、`support_limit_reason`；`unknown_fact_validity` 与 `user_attribution_qualified=true` 并存时分别可见、不得合并 | §6.2、§6.4、§9.2、§11 |
| 等级模型（§7） | 理论/实践维度独立；等级 0–4；NULL = 未知/未声明/未评价，**禁止 `COALESCE(level,0)`**；无 `profile_skills` 行 = 未知，不是等级 0 | §6.3 |
| 日期与时间精度（§10） | 业务日期为 DATE + `precision`（`day`/`month`）；`is_current` 区分至今/未填写；`date_order_status` 仅四值输出；`definite_invalid` 仅校验拒绝、不落库；年份 1000–9999 | §6.5 |
| 评价来源权限（§11） | 不存在 `system_verified` 评价来源；M3 只读消费 `self_declared` / `rule_based` / `manual_review` 的 `skill_assessments`，不创建评价 | §6.3 |
| 数据归属与隐私（§13/§14） | owner 范围由 `career_profiles.owner_id` 经修订派生，公开 M3 API 不接受 `owner_id`/`created_by`；M3 不提供物理删除/导出接口；日志不写正文 | §9、§10 |
| 三表边界（§3.2） | M1 不建 Gap Analysis 表；M3 新增三表仅引用 M1/P1/P2/M2，不重建/不改写其状态机 | §3、§10 |

### 1.2 继承 D02-R1.4（M2 JD Skill Mapping）

| 继承项 | 对 M3 的硬约束 | 落点 |
|---|---|---|
| 映射版本状态（§3.4.1） | 仅 `status='active'` 的映射版本可被 M3 消费；`draft`/`superseded` 不可消费；同一 `analysis_id` 至多一个 active | §4.2、§8 |
| 有效映射判定（§4.4） | 有效映射仅：映射版本 active AND `mapping_status='mapped'` AND `review_status IN ('not_required','approved')` AND 目标技能在映射版本 `catalog_snapshot_json` 中为 active；`mapped/rejected`、`ambiguous/rejected`、`unmapped`、快照中非 active 均不算有效映射 | §4.3、§6.1 |
| Requirement 聚合（§4.4） | `resolution_status` 互斥：`matched` > `rejected_only` > `ambiguous` > `unmapped`；`matched_count + unresolved_count = requirement_count`；M3 必须原样承接该聚合，不重算、不改变 | §4.3、§9.3 |
| 驳回历史完整性（§4.4/R18/R21） | 所有 `review_status='rejected'` 行进入 M3 输入快照 `rejected_candidates[]` 完整行级逻辑记录，不受 Requirement 最终状态影响；`ambiguous/rejected` 完整保留 `candidates_json`（部分选择为 `U=C\S`、整行 reject 为 `C`）与 `match_basis_json`（原 R4 完整 `input`/`matches`）、`reviewed_at`、`review_note`；不得删减为摘要 | §4.4、§5、§11 |
| 部分选择混合历史（§3.4.2/R21） | `mapped` 有效行 + 至多 1 条 `ambiguous/rejected` 历史行可共存于同一 Requirement，Requirement 归 `matched`；历史行不参与有效映射、不计入能力命中或充分性支持 | §4.3、§6.1、§11 |
| 目录快照（§5.3/R9/R10） | M3 在持有 `pg_advisory_xact_lock(hashtext('skill_catalog_governance'))` 的同一事务内重算当前 active 目录快照哈希并与映射版本 `catalog_snapshot_hash` 比对，不一致 → `409 mapping_catalog_stale`；消费时固定使用映射版本的 `catalog_snapshot_json`，不得查询当前 `skill_catalog` 的 name/category/aliases/description 替代快照；`description` 不参与 M3 语义 | §4.2、§5、§7 |
| M3 输入最小契约（§5.4） | 必须包含 `mapping_set_id`、`mapping_set_version`、`mapping_content_fingerprint`、`mapping_rule_version`、`skill_taxonomy_version`、`catalog_snapshot_hash`、`catalog_snapshot_schema_version`、`jd_analysis_id`、`jd_analysis_taxonomy_version`、`gap_consumer_version='m3-input.v1'` | §5 |
| 历史可复现（§5.4/R9） | M3 快照固定保存/不可变引用映射版本标识、`catalog_snapshot_hash` 与目录快照、消费时点完整 `requirements_resolution[]` 与 `rejected_candidates[]`；历史展示不得回查当前目录 | §4.4、§7 |
| 错误码预留（§6.4/§8） | `409 mapping_not_ready`、`409 mapping_catalog_stale` 由 D03/D05 冻结并登记 D04 | §9.4 |

### 1.3 继承 P1/P2 与 ADR

- **P1 JD Intelligence（只读）**：`jobs`/`job_revisions`/`jd_analyses`/`requirements`/`requirement_evidence` 为事实源。M3 不重建 Job/JD/Requirement、不改 P1 状态机/`schema_version`/`taxonomy_version`；JD Analysis 必须 `status='confirmed'`（预览语义见 §4.1），其内容不可变；`requirements` 全量进入分析（不按 `requirement_type`/`importance`/`source_type` 过滤），`unknowns_json` 不是 Requirement，不生成 item。
- **P2 冻结契约（只读）**：`engineering_evidence`/`project_contributions` 仅通过 M1 `career_skill_evidence` 的 UUID 引用；M3 生成时读取其当时状态并冻结派生结果，不复制 P2 内容/标题/状态到 M1/M3 可变列，不写 P2；P2 状态变化不影响历史分析，只影响新分析指纹（并可使未确认 draft 在确认时 `analysis_input_stale`）。
- **ADR-P3-003**：版本化分析快照；候选实体 `gap_analyses`、`gap_analysis_items`、`gap_recommendations`；每次分析记录 `career_profile_revision_id`、`job_revision_id`、`jd_analysis_id`、`version`、`status`、`input_fingerprint`、`created_at`、`confirmed_at`；已确认分析不可原地修改；输入变化生成新版本；保留历史；区分技能不足、证据不足、信息未知；未确认 JD Analysis 仅临时预览；结论可追溯至输入与证据；M3 不直接创建 M4 Blueprint。
- **ADR-P3-004**：本文件中的枚举/错误码为英文机器键，简体中文展示文案与 `errors.codes` 映射由 D04 登记、D05 冻结；本轮不修改 D04 文件。
- **ADR-P3-005**：P3.0 单用户工作区，不引入登录/注册/多租户；owner 范围由服务端按当前工作区派生并过滤，不是认证。
- **ADR-P3-006**：保留 P2 证据信任模型，不修改 P2 验证状态/证据模型。
- **ADR-P3-007/009/010/011（Proposed）**：M3 只产生差距分析与改进建议，不创建 Blueprint 或任务包；M3 不使用 LLM Provider（确定性规则），未来若引入 LLM 必须替换 Provider 且不得作为确定性事实。

## 2. 目标、范围与验收标准

### 2.1 目标与非目标

**目标**：为 M3 差距分析提供可验收的设计：M3 三表模型与约束；确定性输入筛选与快照冻结；`input_fingerprint` 完整输入清单与算法；差距判定规则 `m3-rules-1.0`（含等级/证据/未解决 Requirement/两轴分离/四种日期状态）；版本、历史复现与失效规则；并发/幂等/锁顺序；API 契约草案与错误码建议；完整测试矩阵（正向/反向/边界/并发/集成）。

**非目标**：不实现 ORM/Migration `0007`/HTTP API/前端；不定义 D05 的实施契约总表（owner 配置名/默认值、全部端点隔离矩阵、错误码总表由 D05 冻结）；不定义 M1 `rule_based` 评价规则内容（由 D05-G05 落地，D03 只定义消费口径）；不创建 M4 Blueprint；不提供导出或物理删除端点（D05-G07）。

### 2.2 验收标准（对照任务书）

| 编号 | 任务书要求 | 本文件落点 |
|---|---|---|
| D03-A1 | 完整继承 D01-R2.3、D02-R1.4、ADR-P3-003 | §1、§10、§11 集成测试 |
| D03-A2 | 明确 M1 事实有效性与用户能力归属资格是两个独立维度 | §6.2、§6.4、§9.2、T-D03-P12/B7/I7 |
| D03-A3 | `unknown_fact_validity` 与 `user_attribution_qualified=true` 可同时成立，不能合并为单一“不支持”状态 | §6.2、§6.4、§9.2、T-D03-P12/B7 |
| D03-A4 | 完整处理四种日期顺序状态 | §6.5、§4.4、T-D03-B8/I8 |
| D03-A5 | 冻结 M3 `input_fingerprint` 输入清单及确定性计算规则 | §5、T-D03-P11/N16/I1/I10 |
| D03-A6 | 保留 D02 未映射、驳回历史、有效映射之间区别 | §4.3、§4.4、§6.1、T-D03-P7～P9/B9/I2～I5 |
| D03-A7 | 明确分析快照、历史复现和版本失效规则 | §4.4、§7、T-D03-P10/P11/I6/I11 |
| D03-A8 | 完整正向、反向、边界、并发及集成测试矩阵 | §11 |

## 3. 领域模型（新增 3 张 M3 表）

### 3.1 实体总览与关系

- 新增 3 张 M3 业务表：`gap_analyses`、`gap_analysis_items`、`gap_recommendations`；不新增第四张表/Lookup 表；预计 D05 迁移后业务表总数 16（P1/P2）+ 9（M1）+ 2（M2）+ 3（M3）= **30 张**（另有 `alembic_version`）；实际迁移与断言由 D05-G07 规划。
- 只读引用：M1 `career_profile_revisions`（经 `career_profile_revisions.profile_id` 关联 `career_profiles.owner_id` 做归属范围）、`profile_skills`；P1 `job_revisions`、`jd_analyses`、`requirements`；M2 `jd_skill_mapping_sets`；目录 `skill_catalog`。
- 基数：
  - 1 个 `(career_profile_revision_id, jd_analysis_id)` 范围 → N 个 `gap_analyses` 版本（`version` 1..N；至多 1 个 `draft`、至多 1 个 `confirmed`）。
  - 1 个 `gap_analyses` → N 个 `gap_analysis_items`（每个 Requirement：有效映射每个技能 1 项；无有效映射则该 Requirement 1 项 `requirement_unresolved`）。
  - 1 个 `gap_analysis_items` → 0..1 个 `gap_recommendations`（`no_gap` 不产生建议；其余项恰 1 条）。
  - 1 个 `gap_analysis_items` 可引用 0..1 个 `profile_skills`、0..1 个 `target_skill_id`；所有项引用 1 个 P1 `requirements` 行。
- M3 不新增 `owner_id`/`created_by` 列：归属范围由 `career_profile_revision_id → career_profile_revisions.profile_id → career_profiles.owner_id` 派生并在服务端/Repository 过滤；配置项名、默认值与全部端点隔离策略矩阵仍由 D05-G01 冻结。

```mermaid
erDiagram
    CAREER_PROFILE_REVISIONS ||--o{ GAP_ANALYSES : "input profile revision"
    JD_ANALYSES ||--o{ GAP_ANALYSES : "input jd analysis"
    JD_SKILL_MAPPING_SETS ||--o{ GAP_ANALYSES : "consumed active mapping version"
    REQUIREMENTS ||--o{ GAP_ANALYSIS_ITEMS : "assessed requirement"
    GAP_ANALYSES ||--o{ GAP_ANALYSIS_ITEMS : "contains items"
    GAP_ANALYSIS_ITEMS ||--o| GAP_RECOMMENDATIONS : "deterministic recommendation"
    SKILL_CATALOG ||--o{ GAP_ANALYSIS_ITEMS : "target skill(snapshot)"
    PROFILE_SKILLS ||--o{ GAP_ANALYSIS_ITEMS : "declared skill trace"
```

### 3.2 `gap_analyses`（分析版本容器与不可变输入快照）

| 字段 | 类型 | 可空 | 默认/来源 | 说明 |
|---|---|---|---|---|
| id | UUID | NOT NULL | 服务端生成 | PK |
| career_profile_revision_id | UUID | NOT NULL | FK `career_profile_revisions.id` RESTRICT | 输入 M1 画像修订 |
| job_revision_id | UUID | NOT NULL | FK `job_revisions.id` RESTRICT | P1 岗位修订（冗余作用域；服务端校验等于 `jd_analysis.job_revision_id`） |
| jd_analysis_id | UUID | NOT NULL | FK `jd_analyses.id` RESTRICT | 输入 P1 JD Analysis |
| mapping_set_id | UUID | NOT NULL | FK `jd_skill_mapping_sets.id` RESTRICT | 消费的 active 映射版本 |
| version | INTEGER | NOT NULL | 服务端递增 | 同一 `(career_profile_revision_id, jd_analysis_id)` 内从 1 单调递增；`> 0` |
| status | VARCHAR(20) | NOT NULL | `'draft'` | `draft` / `confirmed` / `superseded` |
| rule_version | VARCHAR(30) | NOT NULL | 服务端常量 | 当前 `"m3-rules-1.0"`（非空） |
| gap_consumer_version | VARCHAR(30) | NOT NULL | 服务端常量 | 当前 `"m3-input.v1"`（D02 §5.4 契约字段，非空） |
| requirement_count | INTEGER | NOT NULL | 服务端计算 | 输入 JD Analysis 的 requirements 总数；`>= 0` |
| input_fingerprint | CHAR(64) | NOT NULL | 服务端按 §5 计算 | M3 分析输入指纹（小写 hex） |
| input_snapshot_json | JSONB | NOT NULL | 服务端按 §4.4 固化 | `m3.input_snapshot.v1` 完整输入快照；生成后不可变（含 draft） |
| summary_json | JSONB | NOT NULL | 服务端计算 | 聚合计数（§9.3），不存任何推测性评分 |
| created_at / updated_at | TIMESTAMPTZ | NOT NULL | `_utcnow` | 仅状态流转刷新 `updated_at`；内容不可变 |
| confirmed_at | TIMESTAMPTZ | NULL | 确认时写入 | `confirmed` 必非空；`draft` 必为 NULL；`superseded` 可保留原确认时间或为 NULL（被替代 draft） |

约束与索引：

- `pk_gap_analyses`：PK(`id`)
- `uq_gap_analyses_scope_version`：UNIQUE(`career_profile_revision_id`, `jd_analysis_id`, `version`)
- `ck_gap_analyses_version_positive`：`version > 0`
- `ck_gap_analyses_status`：`status IN ('draft','confirmed','superseded')`
- `ck_gap_analyses_requirement_count`：`requirement_count >= 0`
- `ck_gap_analyses_fingerprint`：`input_fingerprint ~ '^[0-9a-f]{64}$'`
- `ck_gap_analyses_nonempty_versions`：`length(btrim(rule_version)) > 0 AND length(btrim(gap_consumer_version)) > 0`
- `ck_gap_analyses_input_snapshot_object`：`jsonb_typeof(input_snapshot_json)='object' AND input_snapshot_json ? 'schema_version' AND input_snapshot_json ? 'career_profile' AND input_snapshot_json ? 'jd' AND input_snapshot_json ? 'mapping' AND input_snapshot_json ? 'p2_reference_states' AND input_snapshot_json ? 'date_context'`（结构完整性由服务层严格校验）
- `ck_gap_analyses_summary_object`：`jsonb_typeof(summary_json)='object'`
- `ck_gap_analyses_confirmed_at`：`(status='confirmed' AND confirmed_at IS NOT NULL) OR (status='draft' AND confirmed_at IS NULL) OR (status='superseded')`
- `uq_gap_analyses_active_draft`：部分唯一索引 UNIQUE(`career_profile_revision_id`, `jd_analysis_id`) WHERE `status='draft'`
- `uq_gap_analyses_active_confirmed`：部分唯一索引 UNIQUE(`career_profile_revision_id`, `jd_analysis_id`) WHERE `status='confirmed'`
- `ix_gap_analyses_profile_created`：(`career_profile_revision_id`, `created_at DESC`, `id`)
- `ix_gap_analyses_jd_status`：(`jd_analysis_id`, `status`)
- `ix_gap_analyses_mapping_set`：(`mapping_set_id`)

不变式（服务层在同事务内校验；确认时强制）：

- `job_revision_id = jd_analysis.job_revision_id`；`mapping_set_id.analysis_id = jd_analysis_id`；`mapping_set_id.job_revision_id = job_revision_id`。
- `mapping_set_id` 必须是生成时该 `jd_analysis_id` 的当前 `active` 版本，且 `catalog_snapshot_hash` 与当时重算的当前 active 目录快照哈希一致（§4.2）。
- `requirement_count` 等于输入 JD Analysis 的 requirements 总数；items 覆盖完整性由确认时校验：每个 Requirement 恰有 1 条 `requirement_unresolved` 项，或当且仅当存在有效映射时每个有效映射技能恰 1 条项。
- `input_fingerprint` 按 §5 从 `input_snapshot_json` 确定性投影计算；`confirmed` 时存储值与快照投影重算值必须一致。
- `confirmed` 版本在确认后内容（含快照、指纹、items、recommendations）不可更新；不存在 `confirmed → draft`。

### 3.3 `gap_analysis_items`（确定性结论项，创建后不可变）

| 字段 | 类型 | 可空 | 默认/来源 | 说明 |
|---|---|---|---|---|
| id | UUID | NOT NULL | 服务端生成 | PK |
| analysis_id | UUID | NOT NULL | FK `gap_analyses.id` RESTRICT | 所属分析版本 |
| requirement_id | UUID | NOT NULL | FK `requirements.id` RESTRICT | 被评估的 P1 Requirement |
| target_skill_id | UUID | NULL | FK `skill_catalog.id` RESTRICT | 有效映射目标技能；仅 `item_kind='requirement_unresolved'` 时为 NULL，其余项非空 |
| item_kind | VARCHAR(30) | NOT NULL | 规则计算 | `no_gap` / `skill_gap` / `evidence_gap` / `info_unknown` / `requirement_unresolved` |
| requirement_type | VARCHAR(30) | NOT NULL | 复制 P1 | `required` / `preferred` / `unspecified`（规则适用性标识） |
| importance | VARCHAR(20) | NOT NULL | 复制 P1 | `critical` / `high` / `medium` / `low` / `unknown` |
| required_theory_level | SMALLINT | NULL | 规则阈值 | `requirement_unresolved` 为 NULL；其余为 `0..4`（当前规则表为 1..4） |
| required_practice_level | SMALLINT | NULL | 规则阈值 | 同上 |
| profile_skill_id | UUID | NULL | FK `profile_skills.id` RESTRICT | 命中的画像技能声明（同一 M1 修订内）；无声明时为 NULL |
| mapping_resolution_status | VARCHAR(20) | NOT NULL | 复制 M2 聚合 | `matched` / `rejected_only` / `ambiguous` / `unmapped` |
| level_evaluation_json | JSONB | NOT NULL | `'{}'` | 分别记录理论/实践：已知等级、来源、阈值、`met`/`below`/`unknown`（§6.3） |
| evidence_summary_json | JSONB | NOT NULL | `'{}'` | 证据充分性计数、两轴派生逐条明细与限制原因计数（§6.4） |
| detail_json | JSONB | NOT NULL | `'{}'` | 规则追踪、原因码、日期上下文、未解决历史引用、展示所需字段 |
| rule_version | VARCHAR(30) | NOT NULL | 复制分析 | 当前 `"m3-rules-1.0"` |
| created_at | TIMESTAMPTZ | NOT NULL | `_utcnow` | 创建后不可变 |

约束与索引：

- `pk_gap_analysis_items`：PK(`id`)
- `ck_gap_analysis_items_kind`：`item_kind IN ('no_gap','skill_gap','evidence_gap','info_unknown','requirement_unresolved')`
- `ck_gap_analysis_items_requirement_type`：`requirement_type IN ('required','preferred','unspecified')`
- `ck_gap_analysis_items_importance`：`importance IN ('critical','high','medium','low','unknown')`
- `ck_gap_analysis_items_resolution`：`mapping_resolution_status IN ('matched','rejected_only','ambiguous','unmapped')`
- `ck_gap_analysis_items_target_by_kind`：`(item_kind='requirement_unresolved' AND target_skill_id IS NULL) OR (item_kind IN ('no_gap','skill_gap','evidence_gap','info_unknown') AND target_skill_id IS NOT NULL)`
- `ck_gap_analysis_items_resolution_by_kind`：`(item_kind='requirement_unresolved' AND mapping_resolution_status IN ('rejected_only','ambiguous','unmapped')) OR (item_kind <> 'requirement_unresolved' AND mapping_resolution_status='matched')`
- `ck_gap_analysis_items_required_levels`：`(item_kind='requirement_unresolved' AND required_theory_level IS NULL AND required_practice_level IS NULL) OR (item_kind <> 'requirement_unresolved' AND required_theory_level BETWEEN 0 AND 4 AND required_practice_level BETWEEN 0 AND 4)`
- `ck_gap_analysis_items_json_objects`：`jsonb_typeof(level_evaluation_json)='object' AND jsonb_typeof(evidence_summary_json)='object' AND jsonb_typeof(detail_json)='object'`
- `ck_gap_analysis_items_rule_version_nonempty`：`length(btrim(rule_version)) > 0`
- `uq_gap_analysis_items_analysis_req_skill`：部分唯一索引 UNIQUE(`analysis_id`, `requirement_id`, `target_skill_id`) WHERE `target_skill_id IS NOT NULL`
- `uq_gap_analysis_items_analysis_req_unresolved`：部分唯一索引 UNIQUE(`analysis_id`, `requirement_id`) WHERE `target_skill_id IS NULL`
- `ix_gap_analysis_items_analysis_kind`：(`analysis_id`, `item_kind`)
- `ix_gap_analysis_items_requirement`：(`requirement_id`)
- `ix_gap_analysis_items_skill`：(`target_skill_id`)

不变式（服务层校验；创建与确认时强制）：

- `profile_skill_id` 非空时必须属于 `gap_analyses.career_profile_revision_id` 同一 M1 修订，且 `profile_skills.skill_id = target_skill_id`（`target_skill_id` 非空时）；跨修订/跨技能引用 → 不生成并按 `422 analysis_integrity_error` 处理。
- `requirement_id` 必须属于 `gap_analyses.jd_analysis_id` 对应的 P1 分析 requirements；`target_skill_id` 必须存在于快照 `catalog_skills_consumed[]` 且为 active（来自映射版本快照）。
- `gap_recommendations.item_id` 必须属于同一 `analysis_id`（`item.analysis_id = recommendation.analysis_id`），`requirement_id`/`target_skill_id` 与 item 一致。

### 3.4 `gap_recommendations`（确定性建议，创建后不可变）

| 字段 | 类型 | 可空 | 默认/来源 | 说明 |
|---|---|---|---|---|
| id | UUID | NOT NULL | 服务端生成 | PK |
| analysis_id | UUID | NOT NULL | FK `gap_analyses.id` RESTRICT | 所属分析版本 |
| item_id | UUID | NOT NULL | FK `gap_analysis_items.id` RESTRICT | 来源结论项（须属于同一 analysis） |
| requirement_id | UUID | NOT NULL | FK `requirements.id` RESTRICT | 冗余追溯 |
| target_skill_id | UUID | NULL | FK `skill_catalog.id` RESTRICT | 同 item；未解决 Requirement 为 NULL |
| recommendation_kind | VARCHAR(40) | NOT NULL | 规则派生 | `develop_skill_and_evidence` / `provide_supporting_evidence` / `declare_or_assess_skill` / `complete_skill_mapping` |
| reason_code | VARCHAR(40) | NOT NULL | 规则派生 | `skill_gap` / `evidence_gap` / `info_unknown` / `requirement_unresolved` |
| priority | VARCHAR(20) | NOT NULL | 规则派生 | `high` / `medium` / `low`（仅由 `requirement_type`+`importance` 决定，§6.7） |
| rule_version | VARCHAR(30) | NOT NULL | 复制分析 | 当前 `"m3-rules-1.0"` |
| created_at | TIMESTAMPTZ | NOT NULL | `_utcnow` | 创建后不可变 |

约束与索引：

- `pk_gap_recommendations`：PK(`id`)
- `ck_gap_recommendations_kind`：`recommendation_kind IN ('develop_skill_and_evidence','provide_supporting_evidence','declare_or_assess_skill','complete_skill_mapping')`
- `ck_gap_recommendations_reason`：`reason_code IN ('skill_gap','evidence_gap','info_unknown','requirement_unresolved')`
- `ck_gap_recommendations_priority`：`priority IN ('high','medium','low')`
- `ck_gap_recommendations_kind_reason_tuple`：`(reason_code, recommendation_kind) IN (('skill_gap','develop_skill_and_evidence'), ('evidence_gap','provide_supporting_evidence'), ('info_unknown','declare_or_assess_skill'), ('requirement_unresolved','complete_skill_mapping'))`
- `ck_gap_recommendations_rule_version_nonempty`：`length(btrim(rule_version)) > 0`
- `uq_gap_recommendations_analysis_item`：UNIQUE(`analysis_id`, `item_id`)
- `ix_gap_recommendations_analysis`：(`analysis_id`)
- `ix_gap_recommendations_target_skill`：(`target_skill_id`)

### 3.5 不可变性与删除边界

1. `gap_analyses` 仅允许：INSERT（`draft`）、状态流转 UPDATE（`draft → confirmed`、`confirmed → superseded`、`draft → superseded`）与 `updated_at`/`confirmed_at` 刷新；不允许 UPDATE `input_snapshot_json`/`input_fingerprint`/`summary_json`/`version`/`career_profile_revision_id`/`jd_analysis_id`/`mapping_set_id`/`rule_version`/`gap_consumer_version`/`requirement_count`。不存在 `confirmed → draft`、`superseded → confirmed`。
2. `gap_analysis_items`、`gap_recommendations` 创建后不可 UPDATE/DELETE；修改分析 = 生成新版本。
3. 三表不提供 DELETE 端点或 Repository delete 原语；外键全部 `RESTRICT`（含 M3 → M1/P1/M2 的引用），防止静默级联删除破坏历史；个人数据导出/受控清除结论由 D05-G07 承接（M3 三表纳入导出与清除影响分析）。

## 4. 输入筛选、消费与快照

### 4.1 生成前置与输入资格（`POST /gap-analyses`，契约草案）

生成操作必须携带 `Idempotency-Key`；请求体仅包含 `career_profile_revision_id` 与 `jd_analysis_id` 两个 UUID（`mapping_set_id` 由服务端按 JD Analysis 解析当前 active 版本，不接受客户端指定；公开 Schema `extra=forbid`）。生成始终创建 `draft` 版本；正式性由确认时的输入状态与指纹校验决定。

| 输入 | 允许生成 | 说明与错误（建议码，D05 冻结） |
|---|---|---|
| 职业画像修订 | 存在、归属当前工作区、所属 `career_profiles.status='active'`；`status IN ('draft','confirmed')` | 不存在或跨 owner → `404 profile_revision_not_found`（不泄露存在性）；画像 archived → `409 profile_archived`；修订 `superseded` → `409 profile_revision_superseded`。`draft` 修订仅生成临时预览草稿（`gap_analyses.status='draft'`），不得确认。 |
| JD Analysis | 存在；`status IN ('draft','confirmed')` | 不存在 → `404 analysis_not_found`；`superseded` → `409 analysis_superseded`。`draft` JD Analysis 允许进入生成前置检查，但按 D02 冻结约束其不存在 active 映射版本（M2 只对 confirmed 分析生成映射），因此实际返回 `409 mapping_not_ready`；M3 **不**绕过 D02 对 draft JD Analysis 生成映射或伪造预览。临时预览的合法路径 = `draft` 画像修订 + `confirmed` JD Analysis + active 映射版本。 |
| 映射版本 | 当前 `jd_analysis_id` 存在 `status='active'` 的映射版本 | 无 active → `409 mapping_not_ready`（D02 预留，D03/D05 冻结）；映射版本 `draft`/`superseded` 不可被直接指定或消费。 |
| 目录新鲜度 | 当前 active 目录快照哈希 = 映射版本 `catalog_snapshot_hash` | 不一致 → `409 mapping_catalog_stale`；不创建 gap analysis、不修改任何既有行。 |
| 规则/契约版本 | 当前服务端常量 `rule_version`、`gap_consumer_version` | 与请求无关，不接受客户端覆盖；生成时固化进 snapshot 与列。 |
| P1 要求覆盖 | 映射版本 `requirement_count` = 输入分析 requirements 总数且映射行覆盖全部 requirements | 不一致 → `422 analysis_integrity_error`（完整性异常；不生成）。 |

**正式分析 vs 临时预览**：

- `gap_analyses.status='draft'` 的任何版本均为未确认草稿/临时预览，不构成正式结论，不供 M4/下游消费；只有 `confirmed` 为正式分析版本（ADR-P3-003）。
- 确认（`POST /gap-analyses/{id}/confirm`）要求：`career_profile_revision.status='confirmed'` 且仍为当前 confirmed（未被 superseded）、`jd_analyses.status='confirmed'` 且仍为当前 confirmed（未被 superseded）、画像 `status='active'`、`mapping_set_id` 仍是该 `jd_analysis_id` 的当前 active 版本、目录新鲜度校验通过、P2 引用状态与规则版本与快照一致；否则按 §9.4 返回 `409 analysis_input_not_confirmed` / `409 analysis_input_stale` / `409 mapping_catalog_stale` / `409 mapping_not_ready` / `409 profile_archived`，不改变状态、不写幂等成功记录。

### 4.2 目录新鲜度与快照消费（继承 D02 §5.4）

1. 生成与确认事务开始时，先获取 `pg_advisory_xact_lock(hashtext('skill_catalog_governance'))`，与所有目录写操作及 M2 generate/confirm 使用同一 advisory lock 串行化；随后按 §9.5 锁顺序加锁。
2. 在持锁事务内按 D02 §5.3 算法读取**当前** `skill_catalog.status='active'` 全部行、按 `(skill_key ASC, id ASC)` 排序、计算 `catalog_snapshot_hash`。该哈希与选定映射版本的 `catalog_snapshot_hash` 不一致 → `409 mapping_catalog_stale`；不得使用当前目录内容继续计算，也不得静默混用旧快照与新目录。
3. 一致时，M3 消费**映射版本固化**的 `catalog_snapshot_json`（`m2.catalog_snapshot.v1`），并据此取得技能 `id`/`skill_key`/`name`/`aliases`/`aliases_normalized`/`category`/`origin`/`taxonomy_version`/`status`；**禁止**回查当前 `skill_catalog` 的 `name`/`category`/`aliases` 替代快照，`description` 完全不参与 M3 语义与指纹。
4. 消费的目录技能快照 `catalog_skills_consumed[]`（§4.4）必须从该映射版本的 `catalog_snapshot_json` 复制，至少包含本分析实际引用到的全部技能：有效映射目标技能、`requirements_resolution[].effective_mappings[].skill_id`、`rejected_candidates[].skill_id`（非空）及 `rejected_candidates[].candidates_json[].skill_id`、以及 `mapped/rejected` 行 `skill_id`；按 `(skill_key, id)` 排序。
5. 确认事务执行与生成相同的目录新鲜度校验；不一致 → `409 mapping_catalog_stale`，draft 保持原状、不置 active/confirmed。

### 4.3 消费 D02 聚合结果与三类概念分离（冻结）

1. **M3 不重新实现 M2 的映射聚合算法**：生成时在事务内按 D02-R1.4 §4.4 读取当前 active 映射版本全部行，计算并固化 `requirements_resolution[]` 与 `rejected_candidates[]`（与 D02 §4.4 完全同定义；服务层可共用 M2 的只读聚合器，但不得修改 M2 状态/行）。
2. `requirements_resolution[]` 每个 P1 `requirements` 行恰有一条，字段：`requirement_id`、`resolution_status`（`matched`/`rejected_only`/`ambiguous`/`unmapped`）、`effective_mappings[]`（每条含 `skill_id`、`skill_key`、`name`、`category`、`taxonomy_version`、`match_method`、`confidence`、`review_status`，按 `(skill_key, skill_id)` 排序；仅 `mapping_status='mapped'` 且 `review_status IN ('not_required','approved')` 且目标技能在该映射版本快照中 active 的行）。
3. `rejected_candidates[]` 是**行级完整历史记录集合**，包含 active 版本中所有 `review_status='rejected'` 的行（`mapped/rejected` 与 `ambiguous/rejected`），**不受 Requirement 最终 `resolution_status` 影响**；字段为 D02 §4.4 冻结的完整字段：`requirement_id`、`resolution_status`、`mapping_status`、`skill_id`、`skill_key`、`name`、`match_method`、`confidence`、`review_status`（常量 `rejected`）、`taxonomy_version`、`mapping_rule_version`、完整 `candidates_json`（`m2.candidate.v1` 六字段原样、原排序）、完整 `match_basis_json`（原规则依据，不裁剪不改写）、`reviewed_at`、`review_note`；按 D02 §4.4 稳定顺序排序。M3 快照**不得删减为摘要**。
4. **概念分离（冻结）**：`effective_mappings[]`（有效可消费）与 `rejected_candidates[]`（驳回历史）与未解决载体（`resolution_status` 为 `rejected_only`/`ambiguous`/`unmapped`）三者分别存储/展示；`rejected_candidates[]` 永不计入有效映射、能力命中或证据充分性支持；`ambiguous/rejected` 历史行存在时 Requirement 仍可因有效 mapped 行归 `matched`；`mapped/rejected`、`ambiguous/rejected`、`unmapped` 均不得被 M3 计为有效匹配技能。
5. **不虚构技能差距**：对 `resolution_status IN ('rejected_only','ambiguous','unmapped')` 的 Requirement，M3 只生成 1 条 `requirement_unresolved` 项，保留为“未映射的岗位要求”；不得由 M3 自行猜技能、不得把驳回候选计为已匹配、不得据此虚构 `skill_gap`/`no_gap`；是否补充映射由用户回到 M2 处理，M3 的 `complete_skill_mapping` 建议仅提示该路径。
6. **未确认 M2 draft 不消费**：若 `jd_analysis_id` 仅有 draft/superseded 映射版本 → `409 mapping_not_ready`；若生成后当前 active 被新版本替代 → 确认时 `409 analysis_input_stale`（映射版本已变化）。

### 4.4 输入快照 `m3.input_snapshot.v1`（`gap_analyses.input_snapshot_json`，生成后不可变）

快照在生成事务内固化，结构固定；所有列表按声明排序，所有对象使用固定键集合（严格 Schema 校验，拒绝多余键）。**快照是确认重算与历史复现的唯一 M3 依据**。

```json
{
  "schema_version": "m3.input_snapshot.v1",
  "gap_consumer_version": "m3-input.v1",
  "rule_version": "m3-rules-1.0",
  "career_profile": {
    "career_profile_revision_id": "<uuid>",
    "profile_id": "<uuid>",
    "revision_version": 1,
    "content_fingerprint": "<64hex>",
    "m1_schema_version": "1.0",
    "reference_kind": "immutable_revision"
  },
  "jd": {
    "job_revision_id": "<uuid>",
    "job_revision_version": 1,
    "job_revision_content_hash": "<64hex>",
    "jd_analysis_id": "<uuid>",
    "jd_analysis_version": 1,
    "jd_analysis_schema_version": "1.1",
    "jd_analysis_taxonomy_version": "1.0",
    "jd_analysis_content_digest": "<64hex>",
    "requirements": [
      {
        "id": "<uuid>",
        "capability_key": "...",
        "name": "...",
        "category": "...",
        "description": "...",
        "technologies": ["..."],
        "requirement_type": "required|preferred|unspecified",
        "requirement_type_source": "explicit|inferred",
        "importance": "critical|high|medium|low|unknown",
        "source_type": "explicit|inferred",
        "reasoning_summary": null,
        "sort_order": 0,
        "evidence": [
          {"segment_id": "S003", "source_quote": "...", "start_offset": 0, "end_offset": 0}
        ]
      }
    ],
    "requirements_sorted_by": ["sort_order", "capability_key", "id"],
    "requirements_evidence_sorted_by": ["requirement_id", "segment_id", "start_offset", "end_offset"]
  },
  "mapping": {
    "mapping_set_id": "<uuid>",
    "mapping_set_version": 1,
    "mapping_set_status": "active",
    "mapping_content_fingerprint": "<64hex>",
    "mapping_rule_version": "m2-rules-1.0",
    "skill_taxonomy_version": "1.0",
    "catalog_snapshot_hash": "<64hex>",
    "catalog_snapshot_schema_version": "m2.catalog_snapshot.v1",
    "catalog_snapshot_ref": {
      "mapping_set_id": "<uuid>",
      "mapping_set_version": 1,
      "catalog_snapshot_hash": "<64hex>"
    },
    "catalog_skills_consumed": [
      {
        "id": "<uuid>",
        "skill_key": "...",
        "name": "...",
        "aliases": ["..."],
        "aliases_normalized": ["..."],
        "category": "...",
        "origin": "seed|user_created",
        "taxonomy_version": "1.0",
        "status": "active"
      }
    ],
    "requirements_resolution": [
      {
        "requirement_id": "<uuid>",
        "resolution_status": "matched|rejected_only|ambiguous|unmapped",
        "effective_mappings": [
          {
            "skill_id": "<uuid>",
            "skill_key": "...",
            "name": "...",
            "category": "...",
            "taxonomy_version": "1.0",
            "match_method": "exact_key|exact_name|exact_alias|normalized_name|normalized_alias|technology_candidate|manual_selection",
            "confidence": "high|medium",
            "review_status": "not_required|approved"
          }
        ]
      }
    ],
    "rejected_candidates": [
      {
        "requirement_id": "<uuid>",
        "resolution_status": "matched|rejected_only|ambiguous|unmapped",
        "mapping_status": "mapped|ambiguous",
        "skill_id": "<uuid|null>",
        "skill_key": "...|null",
        "name": "...|null",
        "match_method": "...",
        "confidence": "medium|low",
        "review_status": "rejected",
        "taxonomy_version": "1.0",
        "mapping_rule_version": "m2-rules-1.0",
        "candidates_json": [],
        "match_basis_json": {},
        "reviewed_at": "2026-12-18T00:00:00Z",
        "review_note": null
      }
    ],
    "requirements_resolution_sorted_by": ["jd.requirements stable order"],
    "rejected_candidates_sorted_by": ["requirement stable order", "skill_id NULLS FIRST", "match_method", "skill_key NULLS FIRST"]
  },
  "p2_reference_states": [
    {
      "career_skill_evidence_id": "<uuid>",
      "profile_skill_id": "<uuid>",
      "evidence_kind": "engineering_evidence|project_contribution|self_declaration|education_record|work_experience_record|external_material",
      "engineering_evidence_id": "<uuid|null>",
      "project_contribution_id": "<uuid|null>",
      "support_role": "primary|supporting|context",
      "evidence_channel": "engineering_record|user_project_contribution|user_declaration|user_provided_material",
      "p2_source_type": "git_metadata|user_uploaded|user_declared|agent_reported|system_verified|null",
      "referenced_fact_verification": "system_verified|source_checked|unverified|rejected|stale|not_applicable|unknown",
      "referenced_fact_validity": "valid|unverified|rejected|stale|not_applicable|unknown",
      "fact_valid_for_support": true,
      "user_attribution_qualified": true,
      "attribution_basis": "...",
      "counts_as_capability_support": true,
      "support_limit_reason": "context_only|agent_reported_not_user_attribution|git_metadata_no_user_attribution|system_verified_fact_only|unknown_source_not_attributed|evidence_rejected|evidence_stale|unknown_fact_validity|null"
    }
  ],
  "date_context": [
    {
      "record_type": "education_record|work_experience_record|career_goal",
      "record_id": "<uuid>",
      "start_date": "YYYY-MM-DD|null",
      "start_date_precision": "day|month|null",
      "end_date": "YYYY-MM-DD|null",
      "end_date_precision": "day|month|null",
      "is_current": false,
      "target_date": "YYYY-MM-DD|null",
      "target_date_precision": "day|month|null",
      "date_order_status": "definite_valid|indeterminate|open_ended|not_comparable|null",
      "date_order_reason": "missing_start|end_unknown|current_no_end|precision_overlap|null"
    }
  ]
}
```

字段规则与引用边界：

- `career_profile`：按不可变引用指向 M1 修订（M1 修订内容与 `content_fingerprint` 创建后不变，D01 §5.2/§9.1）；M3 不复制 M1 子表内容到 M3 可变列；历史读取按修订 ID + 指纹逐字还原当时画像。
- `jd`：`requirements[]` 为规则实际消费的全部 P1 requirements（含 `evidence` 引用与原文 quote），字段与 P1 §5.6/§5.7 一致、按 P1 稳定顺序（`sort_order, capability_key, id`）排序；`evidence` 按 `(requirement_id, segment_id, start_offset, end_offset)` 排序；`jd_analysis_content_digest` 为 P1 分析完整内容的内容标识（§5.3）；P1 分析不可变并可只读引用，快照保留规则所需的要求与证据引用。
- `mapping`：`catalog_skills_consumed[]` 是从映射版本 `catalog_snapshot_json` 复制的消费时点技能快照（非当前目录查询）；`requirements_resolution[]` 与 `rejected_candidates[]` 是 D02 §4.4 消费时点完整内容，不可删减；`catalog_snapshot_ref` 指向不可变映射版本的完整目录快照（`mapping_set_id`/`version`/hash；映射版本永久保留且外键 RESTRICT）。
- `p2_reference_states`：包含该 M1 修订全部 `career_skill_evidence` 行（每种 evidence_kind 一行；非 P2 证据的 `engineering_evidence_id`/`project_contribution_id` 为 NULL、`p2_source_type` 为 NULL），按 `(profile_skill_id, evidence_kind, career_skill_evidence_id)` 排序；每个 P2 引用对象（`engineering_evidence_id`/`project_contribution_id`）所在元素保存消费时点的 `source_type`/`verification_status` 及 D01 §6.4/§6.5 全部派生输出；`project_contribution` 继承 P2 贡献声明语义（`p2_source_type='user_declared'`、`user_attribution_qualified=true`、`attribution_basis='project_contribution_declaration'`，D01 §6.3/§6.5.1），仍不得呈现为系统验证能力；派生字段按 D01 冻结定义计算，**不重新定义、不改写、不归一化 P2 枚举**。
- `date_context`：包含该 M1 修订全部教育经历、工作经历与职业目标记录，按 `(record_type, sort_order, id)` 排序；教育/工作记录按 D01 §10 第 4 条计算（由 M1 派生函数给出）`date_order_status`/`date_order_reason`；职业目标无起止比较，`date_order_status`/`date_order_reason` 均为 NULL（仅保留 `target_date`/precision）。
- 快照不含：数据库时间戳（`reviewed_at` 除外，作为 D02 历史审核记录字段保留）、owner 配置值、当前 `skill_catalog` 的 `description`/`updated_at`/`created_at`、HTTP 元数据、幂等键/请求 hash、M3 行 UUID。

## 5. `input_fingerprint` 输入清单与确定性计算规则（冻结）

### 5.1 规范化算法（与 P1/D01/D02 一致）

- `canonical_json(obj)`：`json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)` 的 UTF-8 字节；NULL 显式输出 `null`；整数/布尔不转字符串；日期为 ISO `YYYY-MM-DD`；UUID 转小写字符串；字符串不做静默 trim/改写。
- `sha256_hex(bytes)`：SHA-256 小写 hex 64 位。
- 列表按本文/上游声明排序键稳定排序；禁止依赖数据库无序迭代、Python dict 插入顺序、当前时间或随机值。
- `input_fingerprint = sha256_hex(canonical_json(fingerprint_object))`，其中 `fingerprint_object` 为下列固定对象（Schema `m3.input.v1`），从 `input_snapshot_json` 确定性投影得到。

### 5.2 冻结的 `fingerprint_object`（`m3.input.v1`）

```json
{
  "schema_version": "m3.input.v1",
  "gap_consumer_version": "m3-input.v1",
  "rule_version": "m3-rules-1.0",
  "career_profile": {
    "career_profile_revision_id": "<uuid>",
    "profile_id": "<uuid>",
    "revision_version": 1,
    "content_fingerprint": "<64hex>",
    "m1_schema_version": "1.0"
  },
  "jd": {
    "job_revision_id": "<uuid>",
    "job_revision_version": 1,
    "job_revision_content_hash": "<64hex>",
    "jd_analysis_id": "<uuid>",
    "jd_analysis_version": 1,
    "jd_analysis_schema_version": "1.1",
    "jd_analysis_taxonomy_version": "1.0",
    "jd_analysis_content_digest": "<64hex>"
  },
  "mapping": {
    "mapping_set_id": "<uuid>",
    "mapping_set_version": 1,
    "mapping_set_status": "active",
    "mapping_content_fingerprint": "<64hex>",
    "mapping_rule_version": "m2-rules-1.0",
    "skill_taxonomy_version": "1.0",
    "catalog_snapshot_hash": "<64hex>",
    "catalog_snapshot_schema_version": "m2.catalog_snapshot.v1",
    "catalog_skills_consumed_digest": "<64hex>",
    "requirements_resolution_digest": "<64hex>",
    "rejected_candidates_digest": "<64hex>"
  },
  "p2_reference_states": [
    {
      "career_skill_evidence_id": "<uuid>",
      "profile_skill_id": "<uuid>",
      "evidence_kind": "...",
      "engineering_evidence_id": "<uuid|null>",
      "project_contribution_id": "<uuid|null>",
      "support_role": "...",
      "evidence_channel": "...",
      "p2_source_type": "...|null",
      "referenced_fact_verification": "...",
      "referenced_fact_validity": "...",
      "fact_valid_for_support": true,
      "user_attribution_qualified": true,
      "attribution_basis": "...",
      "counts_as_capability_support": true,
      "support_limit_reason": "...|null"
    }
  ],
  "p2_reference_states_sorted_by": ["profile_skill_id", "evidence_kind", "career_skill_evidence_id"],
  "date_context_digest": "<64hex>"
}
```

- 该对象**显式包含** D01-R2.3 §9.2 要求的全部最小项：`career_profile_revision_id` + M1 `content_fingerprint`；`job_revision_id` + `job_revision_content_hash` + `job_revision_version`；`jd_analysis_id` + 版本/schema_version/taxonomy_version + 内容标识 `jd_analysis_content_digest`；`skill_taxonomy_version`；所用 Skill Mapping 版本/结果标识（`mapping_set_id`/版本/`mapping_content_fingerprint`/规则版本/目录快照 hash/结果摘要）；`rule_version`；分析引用到的 P2 对象 ID 与当时状态摘要（含 `source_type`/`verification_status` 对应字段与全部派生输出）。
- `p2_reference_states` 数组与 `input_snapshot_json.p2_reference_states` 同构、同排序；该数组是 P2 状态摘要的规范化投影（不含 `reviewed_at` 等审阅时间；D01 §6 派生字段全部原样保留，布尔值原样保留，NULL 显式保留）。
- `date_context_digest = sha256_hex(canonical_json(input_snapshot_json.date_context))`（字段见 §4.4；包含四状态/原因与日期/精度；不含时间戳）。M1 修订不可变，但显式纳入以保证规则消费口径可复现。

### 5.3 子摘要定义（全部为 canonical JSON + SHA-256）

| 摘要 | 输入对象 | 说明 |
|---|---|---|
| `jd_analysis_content_digest` | `{schema_version, taxonomy_version, summary_json, unknowns_json, requirements: [{id, capability_key, name, category, description, technologies, requirement_type, requirement_type_source, importance, source_type, reasoning_summary, sort_order, evidence: [{segment_id, source_quote, start_offset, end_offset}]}], requirements_sorted_by, requirements_evidence_sorted_by}` | 覆盖 P1 分析全部内容（requirements + evidence + summary + unknowns）；列表排序同 §4.4；不包含数据库时间戳、`provenance_json`（运行来源快照非分析内容）；P1 confirmed 后不可变。 |
| `catalog_skills_consumed_digest` | `mapping.catalog_skills_consumed[]` 完整数组（§4.4 字段、排序） | 消费的技能快照内容（含 `aliases` 原文与规范化值、`category`、`origin`、`taxonomy_version`、`status`）；不含 `description`。 |
| `requirements_resolution_digest` | `mapping.requirements_resolution[]` 完整数组（含 `effective_mappings[]` 全部字段、排序） | 消费时点有效映射与 Requirement 聚合；不包含任何时间戳/UUID 行标识（`skill_id` 是逻辑技能 ID，非映射行 UUID）。 |
| `rejected_candidates_digest` | `mapping.rejected_candidates[]` 的**指纹投影**：每条记录删除 `reviewed_at` 字段，其余字段（含完整 `candidates_json`、完整 `match_basis_json`、`review_note`）原样保留；数组顺序不变 | 驳回历史的完整逻辑内容；`reviewed_at` 属于审核时间审计字段，不进入指纹，但在快照中保留用于展示与追溯。`review_note` 属于人工审核逻辑内容，进入指纹（与 D02 `content_fingerprint` 覆盖 `review_note` 一致）。 |
| `date_context_digest` | `date_context[]` 完整数组 | 日期顺序状态与原因/日期/精度；按 §4.4 固定顺序 `(record_type ASC, sort_order ASC, id ASC)` 排序；包含四状态/原因与日期/精度，不含时间戳。 |

### 5.4 明确不进入 `input_fingerprint` 的字段

- `gap_analyses.id`、`gap_analysis_items.id`、`gap_recommendations.id` 等 M3 行 UUID；任何随机生成标识。
- `created_at`/`updated_at`/`confirmed_at` 及 D02 `rejected_candidates[].reviewed_at` 等审计时间戳（`reviewed_at` 仍保存在快照中用于展示，但不进入指纹投影）。
- 数据库 `owner_id` 配置值、`career_profiles.status`/`updated_at`、请求头/路径/幂等键/`request_hash`、HTTP 响应元信息。
- 当前 `skill_catalog` 的 `description`、`updated_at`、`created_at`，以及任何未固化进映射版本 `catalog_snapshot_json` 的当前目录字段（R10 冻结）。
- 展示层本地化文案/中文枚举标签（D04 消息目录）、`preview`/请求参数等非输入状态。
- M1 的 `content_fingerprint` 不得被直接填充为 `gap_analyses.input_fingerprint`；M3 必须按本节完整对象计算（§11 T-D03-N16）。

### 5.5 确定性不变量（冻结）

1. 相同输入（同一 M1 修订 + 同一 JD Analysis + 同一 active 映射版本/目录快照 + 同一 P2 引用状态 + 同一 `rule_version`/`gap_consumer_version`）→ 相同 `input_fingerprint`、相同 `summary_json`、相同 items/recommendations 结论（不依赖时间、随机值、字典顺序）。
2. 任一外部输入变化（M1 修订、JD Analysis、映射版本/目录快照、rule_version、P2 引用对象状态（含两轴派生结果变化）、日期上下文变化）→ 必须产生不同 `input_fingerprint`；新生成版本才可反映新输入（§7）。
3. 指纹不因 `input_fingerprint` 之外的历史展示字段（如 `reviewed_at`）变化而变化；不因当前 `skill_catalog` 改名/改分类/改别名/废弃而变（目录已固化在映射版本快照，且目录变化首先由目录新鲜度检查拦截新分析）。
4. 确认时从 `input_snapshot_json` 重算 `input_fingerprint`，与存储列不一致 → `422 analysis_integrity_error`；当前输入与快照不一致 → `409 analysis_input_stale`（§9.4）。

## 6. 差距判定确定性规则（`m3-rules-1.0`，冻结）

> 本节定义 M3 的确定性判定规则：不调用 LLM、不使用嵌入、不使用数值置信度/加权评分/序数总分；相同输入与相同 `rule_version` 必须产生相同结论。规则内容或阈值变化必须升级 `rule_version` 并生成新分析版本，不得静默修改历史结论。

### 6.1 Requirement 覆盖与结论项生成

1. 输入 JD Analysis 的**全部** `requirements` 行均生成结论项：不按 `requirement_type`、`importance`、`source_type`、`requirement_type_source` 过滤；`unknowns_json` 不是 Requirement，不生成项。
2. `resolution_status='matched'` 的 Requirement：对其 `effective_mappings[]` 中**每个**有效映射技能生成 1 条结论项（`item_kind IN ('no_gap','skill_gap','evidence_gap','info_unknown')`，`target_skill_id` 非空，`mapping_resolution_status='matched'`）。一个 Requirement 映射多个技能时生成多项，分别判定；不得合并为单项。
3. `resolution_status IN ('rejected_only','ambiguous','unmapped')` 的 Requirement：生成**恰 1 条** `item_kind='requirement_unresolved'` 项（`target_skill_id=NULL`，`mapping_resolution_status` 为对应聚合状态）；保留为“未映射的岗位要求”，不生成任何技能级 `skill_gap`/`evidence_gap`/`no_gap`/`info_unknown` 项，不自行猜测技能，不把 `rejected_candidates[]` 计为匹配或有效技能命中。
4. `rejected_candidates[]` 与部分选择历史完整保存在快照中（§4.3/§4.4）；`requirement_unresolved` 项必须能追溯该 Requirement 的完整驳回历史（`detail_json` 记录 `mapping_resolution_status` 与历史引用；读取 API 返回快照中的完整 `rejected_candidates[]`）。即使 Requirement 因另有有效映射行归 `matched`，其被驳回的 Skill 仍完整保留在快照 `rejected_candidates[]`，但**不计入**有效映射、能力命中或证据充分性支持。
5. 每个 Requirement 的 items 覆盖规则：`matched` → items 数 = `effective_mappings[]` 数（≥1）；未解决 → items 数 = 1；`sum(item_counts)` = Σ匹配 Requirement 的有效技能数 + 未解决 Requirement 数。条目完整性在创建与确认时校验（§9.4 `422 analysis_integrity_error`）。

### 6.2 两个独立维度：工程事实有效性与用户能力归属资格（强制）

M3 **不得**只消费 `counts_as_capability_support` 单个布尔值，必须分别消费并展示：

1. **工程事实维度**：`evidence_channel`（`engineering_record` 时适用）、`p2_source_type`（工程记录）、`referenced_fact_verification`（P2 原始 `verification_status` 透传）、`referenced_fact_validity`（`valid`/`unverified`/`rejected`/`stale`/`not_applicable`/`unknown`）、`fact_valid_for_support`。`unknown` 取值 fail-closed（`fact_valid_for_support=false`）。
2. **用户能力归属维度**：`user_attribution_qualified` 与 `attribution_basis`（`self_declaration`/`profile_record`/`external_material`/`project_contribution_declaration`/`user_uploaded`/`user_declared`/`git_metadata_repository_fact_only`/`system_verified_fact_only`/`agent_reported_not_user_attribution`/`unknown_source_not_attributed`）。
3. **组合输出仅作汇总指示**：`counts_as_capability_support = support_role IN ('primary','supporting') AND user_attribution_qualified AND fact_valid_for_support`；`support_limit_reason` 按 D01-R2.3 §6.5.2 冻结优先级（`context_only` → 归属限制 → `evidence_rejected` → `evidence_stale` → `unknown_fact_validity` → `NULL`）；不变量：false 必非 NULL、true 必 NULL。M3 不得用 `counts_as_capability_support` 替代两个维度字段，不得生成新的合并布尔字段隐藏两轴。
4. **`unknown_fact_validity` 与 `user_attribution_qualified=true` 并存（关键）**：当 `referenced_fact_validity='unknown'`、`fact_valid_for_support=false`、`support_limit_reason='unknown_fact_validity'` 且 `user_attribution_qualified=true`（如 `user_uploaded` 工程证据的验证状态为未知/非法取值）时，M3 必须在 `evidence_summary_json.evidence_items[]` 与 API 序列化中**分别**保留：①工程事实验证状态未知（`fact_valid_for_support=false`、`support_limit_reason='unknown_fact_validity'`）；②用户侧归属依据成立（`user_attribution_qualified=true`、`attribution_basis`）。该证据 `counts_as_capability_support=false`，不计入充分性支持；但不得据此声称“用户能力不成立”或“无归属”。`support_limit_reason` 只解释工程事实维度，不否定归属资格。
5. **禁止来源语义升级**：`git_metadata`、`system_verified`、`agent_reported` 工程证据即使 `verification_status='system_verified'`、`referenced_fact_validity='valid'`，`user_attribution_qualified` 恒为 `false`、`counts_as_capability_support=false`，M3 输出必须显式展示限制说明，不得省略限制后显示为有效支撑；`user_uploaded`/`user_declared`/用户侧材料即使归属为 `true`，也不得呈现为“系统验证的用户能力”。
6. **`support_role=context`**：只作为背景/上下文展示，`counts_as_capability_support=false`、`support_limit_reason='context_only'`，不得计入证据充分性计数或任何汇总规则。
7. **P2 状态消费**：生成时读取当前 P2 引用对象状态派生上述字段并固化进 `p2_reference_states`（§4.4）；历史分析只读快照，不回查当前 P2；后续 P2 状态变化只影响新分析指纹与未确认 draft 的确认结果。

### 6.3 要求阈值与画像等级比较（`m3-rules-1.0` 冻结）

#### 6.3.1 要求最低等级表（由 `requirement_type` 与 `importance` 确定性派生）

| requirement_type | importance | required_theory_level | required_practice_level | 规则适用性 |
|---|---|---|---|---|
| `required` | `critical` | 3 | 4 | hard |
| `required` | `high` | 3 | 3 | hard |
| `required` | `medium` | 2 | 2 | hard |
| `required` | `low` | 1 | 1 | hard |
| `required` | `unknown` | 2 | 2 | hard |
| `preferred` | `critical` | 2 | 3 | soft |
| `preferred` | `high` | 2 | 2 | soft |
| `preferred` | `medium` | 1 | 1 | soft |
| `preferred` | `low` | 1 | 1 | soft |
| `preferred` | `unknown` | 1 | 1 | soft |
| `unspecified` | 任意（`critical`/`high`/`medium`/`low`/`unknown`） | 1 | 1 | informational |

- 阈值取值域 1–4；理论维度与实践维度独立比较，**不互相推导、不平均、不加权、不取总分**；允许实践高于理论或理论高于实践。
- `requirement_type` 与 `importance` 原样复制到 `gap_analysis_items`，并在 `detail_json.rule_applicability` 写入 `hard`/`soft`/`informational`；`soft`/`informational` 仍生成确定性结论，不阻塞其他项；展示与筛选由前端/D04 处理，M3 不静默丢弃任何项。
- 阈值只定义“要求的最低等级”，不是用户能力评价；`no_gap` 不代表“系统验证用户能力”。

#### 6.3.2 画像等级来源优先级（按维度独立）

对每个 `profile_skills` 行，分别计算理论维度与实践维度的已知等级；每个维度按以下**固定优先级**取首个非 NULL 值，并记录 `level_source`：

1. `skill_assessments` 中 `assessment_origin='manual_review'` 且对应 `assessed_*_level IS NOT NULL`；
2. `skill_assessments` 中 `assessment_origin='rule_based'` 且对应 `assessed_*_level IS NOT NULL`；
3. `skill_assessments` 中 `assessment_origin='self_declared'` 且对应 `assessed_*_level IS NOT NULL`；
4. `profile_skills.self_assessed_*_level IS NOT NULL`；
5. 以上均无 → `NULL`（未知）。

- `manual_review`/`rule_based`/`self_declared` 均为用户侧评价/声明来源，**不是系统验证的用户能力**；M3 不新造评价来源、不创建/修改 `skill_assessments`。
- 两个候选值不一致时不得取最大值/平均值；固定优先级结果与全部候选值（`candidates[]`）都写入 `level_evaluation_json` 供审计；未选中的低优先级值不丢弃。
- **NULL 语义**：`profile_skills` 行不存在、两个维度均为 NULL、或高优先级来源为 NULL 且无更低优先级非空值 → 该维度 `status='unknown'`；**禁止 `COALESCE(level, 0)`**；等级 0 是“明确未接触/无实践”，与未知严格区分。

#### 6.3.3 `level_evaluation_json` 固定结构

```json
{
  "theory": {
    "known_level": 2,
    "level_source": "self_declared",
    "required_level": 3,
    "status": "met|below|unknown",
    "candidates": [
      {"source": "manual_review", "level": null},
      {"source": "rule_based", "level": null},
      {"source": "self_declared", "level": 2},
      {"source": "self_assessed", "level": 2}
    ]
  },
  "practice": {
    "known_level": null,
    "level_source": null,
    "required_level": 3,
    "status": "unknown",
    "candidates": []
  },
  "profile_skill_ref": "<uuid|null>"
}
```

- `status` 判定：`known_level IS NULL` → `unknown`；否则 `known_level < required_level` → `below`；否则 `met`。
- `requirement_unresolved` 项不计算等级：`level_evaluation_json={}`。

### 6.4 证据充分性与两轴明细（`m3-rules-1.0` 冻结）

对命中 `profile_skill_id` 的技能，读取该 M1 修订内该 `profile_skill_id` 的全部 `career_skill_evidence` 行及其派生输出（§6.2、§4.4）：

- `supporting_count` = `counts_as_capability_support=true` 的证据行数（**唯一**计入充分性的计数）；`evidence_sufficient = (supporting_count >= 1)`。
- `total_evidence_count` = 该 `profile_skill_id` 下全部 `career_skill_evidence` 行数（含 `context`、归属不合格、事实无效/过期/未知等行）。
- `fact_validity_counts`：按 `referenced_fact_validity` 分别计数（`valid`/`unverified`/`rejected`/`stale`/`not_applicable`/`unknown`）。
- `attribution_qualified_counts`：`{ "true": n, "false": n }` 分别计数（不合并两轴）。
- `support_limit_reason_counts`：按非空 `support_limit_reason` 分别计数（`context_only`/`agent_reported_not_user_attribution`/`git_metadata_no_user_attribution`/`system_verified_fact_only`/`unknown_source_not_attributed`/`evidence_rejected`/`evidence_stale`/`unknown_fact_validity`）。
- `evidence_items[]`：按 `(evidence_kind, career_skill_evidence_id)` 升序，逐条包含：`career_skill_evidence_id`、`evidence_kind`、`evidence_channel`、`engineering_evidence_id`、`project_contribution_id`、`support_role`、`p2_source_type`、`referenced_fact_verification`、`referenced_fact_validity`、`fact_valid_for_support`、`user_attribution_qualified`、`attribution_basis`、`counts_as_capability_support`、`support_limit_reason`。

固定结构：

```json
{
  "supporting_count": 0,
  "total_evidence_count": 2,
  "sufficient": false,
  "fact_validity_counts": {"valid": 1, "unverified": 0, "rejected": 0, "stale": 0, "not_applicable": 1, "unknown": 0},
  "attribution_qualified_counts": {"true": 1, "false": 1},
  "support_limit_reason_counts": {"context_only": 0, "agent_reported_not_user_attribution": 0, "git_metadata_no_user_attribution": 0, "system_verified_fact_only": 0, "unknown_source_not_attributed": 0, "evidence_rejected": 0, "evidence_stale": 0, "unknown_fact_validity": 0},
  "evidence_items": []
}
```

- 证据充分性**只**由 `supporting_count >= 1` 决定；`evidence_gap` 仅表示“技能等级达到阈值但缺少 `counts_as_capability_support=true` 的用户侧支持证据”，**不**表示技能不存在或等级不足。
- 当 `referenced_fact_validity='unknown'` 且 `user_attribution_qualified=true` 并存时，`evidence_items[]` 必须同时出现 `fact_valid_for_support=false`、`support_limit_reason='unknown_fact_validity'` 与 `user_attribution_qualified=true`、`attribution_basis`（例如 `user_uploaded`）；`fact_validity_counts.unknown` 与 `attribution_qualified_counts.true` 分别计数，不得互相抵消或合并。
- `profile_skill_id` 为空（画像无声明）时，`evidence_summary_json` 为空结构（所有计数 0、`evidence_items=[]`），因为不存在可引用的 `profile_skill_id`；**不得**把证据不足等同于信息未知；无声明项一律 `info_unknown`。
- 不得把 `system_verified` 工程事实、`git_metadata` 仓库事实、`agent_reported` 报告或 `context` 背景行计为能力充分性支持；若仅有这些行，`supporting_count=0`、`sufficient=false`，`support_limit_reason_counts` 如实显示原因。

### 6.5 四种日期顺序状态的 M3 消费规则（强制完整处理）

`input_snapshot_json.date_context[]` 完整保存 M1 修订全部教育/工作/职业目标记录的日期、精度与派生顺序状态（§4.4）。M3 对四种状态的处理如下（不得只区分 `indeterminate`）：

| date_order_status | date_order_reason | 语义 | M3 允许的消费 | M3 禁止的推断 |
|---|---|---|---|---|
| `definite_valid` | `NULL` | 区间确定合法（任意可能日期均 `start <= end`） | 可在需要时间先后的规则中使用为确定先后；展示为已知起止范围（按原精度） | 不得把 `month` 精度的 01 日展示为精确日；不得推断具体日 |
| `indeterminate` | `precision_overlap` | 因精度不足无法确定先后（区间重叠） | 显式展示“精度不足，先后不确定”；保留原日期/精度 | 不得断言 `end >= start` 或 `end < start` 作为确定顺序；不得用于严格时间排序/先后规则 |
| `open_ended` | `current_no_end` | 开始非空且 `is_current=true`，语义“至今/尚未结束” | 按“至今”处理；结束日期未知且无具体结束日期；可与开始日期一起展示 | 不得补出结束日期；不得用于“结束早于开始”或任何确定结束日期推断 |
| `not_comparable` | `missing_start` 或 `end_unknown` | 开始缺失，或开始存在但结束未填写（`is_current=false` 且 `end_date NULL`） | 按缺失/未知显式呈现（`end_unknown` 展示为“`{起始} 至 结束日期未填写`”口径，文案由 D04 维护）；保留原样 | 不得推断先后、不得补全缺失日期、不得替换为 1970-01-01 或当前日期、不得把 `end_unknown` 展示为仅开始日期 |

- `m3-rules-1.0` 的差距判定（等级比较、证据充分性、item_kind、recommendation_kind/priority）**不依赖经历先后或日期**；因此四种状态不会改变 item_kind 或证据计数，但必须完整进入快照、API 与历史复现，不得丢弃或折叠。
- 对 `education_record`/`work_experience_record` 证据：其支持资格由 D01 §6 派生（`user_attribution_qualified`、`fact_valid_for_support`、`support_role`）决定，与日期顺序状态无关；日期状态只影响时间语义的展示与任何未来依赖时间的规则，不得因 `indeterminate`/`not_comparable` 错误否定证据或把证据当成“时间有效”。
- 未来若升级规则（新 `rule_version`）需要依赖经历先后，必须按上表分别定义四种状态的处理，并新增对应测试；不得以“只处理 `indeterminate`”替代。

### 6.6 结论项分类算法（冻结）

对每个 `resolution_status='matched'` 的有效映射技能，按以下唯一决策顺序判定（命中即停止）：

| 顺序 | 条件 | item_kind | `detail_json.reason_code` |
|---|---|---|---|
| 1 | 画像中不存在该技能声明（无 `profile_skills` 行，`profile_skill_id=NULL`） | `info_unknown` | `info_unknown_no_declaration` |
| 2 | 理论或实践任一维度 `status='below'`（已知等级低于阈值） | `skill_gap` | `skill_gap_below_threshold` |
| 3 | 无 `below`，但理论或实践任一维度 `status='unknown'`（含两个维度均 NULL 或一个未知） | `info_unknown` | `info_unknown_level_missing` |
| 4 | 两个维度均 `met` 且 `evidence_summary_json.sufficient=false` | `evidence_gap` | `evidence_gap_no_supporting_evidence` |
| 5 | 两个维度均 `met` 且 `evidence_summary_json.sufficient=true` | `no_gap` | `no_gap_sufficient` |

- 判定顺序不可调换：存在明确等级不足即 `skill_gap`（即使另一个维度未知，detail 仍分别保留未知）；证据充分性不用于否定等级不足；`no_gap` 需要等级与证据两个条件同时成立。
- `requirement_unresolved` 项不计算等级与证据：`level_evaluation_json={}`、`evidence_summary_json={}`、`detail_json.reason_code='requirement_unresolved'`，并记录 `mapping_resolution_status` 与驳回历史引用（完整历史在快照 `rejected_candidates[]`）。
- 所有项的 `detail_json` 固定包含：`reason_code`、`profile_skill_id`、`thresholds`（未解决项为 null）、`rule_applicability`（`hard`/`soft`/`informational`）、`level_evaluation`（或指向 `level_evaluation_json`）、`mapping_resolution_status`、`rule_trace`（如 `["m3-rules-1.0/ITEM-CLASS/STEP-1"]`）、`date_context_ref`（快照引用，不内联复制）。
- `gap_analysis_items` 的 `item_kind` 只取五值；不引入 `not_supported`、`capable`、`verified`、`rank` 等未定义状态。

### 6.7 `gap_recommendations` 确定性派生（冻结）

1. 仅对 `item_kind <> 'no_gap'` 的项生成建议；`no_gap` 不生成建议行；每个项至多 1 条（`uq_gap_recommendations_analysis_item`）。
2. 固定映射（`reason_code = item_kind`）：

| item_kind | recommendation_kind | 说明 |
|---|---|---|
| `skill_gap` | `develop_skill_and_evidence` | 针对低于阈值的知识/实践等级补齐并补充用户侧支持证据（不指定具体课程/项目，不调用 LLM） |
| `evidence_gap` | `provide_supporting_evidence` | 等级已满足但缺少 `counts_as_capability_support=true` 的用户侧支持；补充用户可归属材料/声明/贡献，不承诺系统验证 |
| `info_unknown` | `declare_or_assess_skill` | 画像未声明该技能或等级未知；补充声明/评价，不把未知当 0 |
| `requirement_unresolved` | `complete_skill_mapping` | 岗位要求未映射/仅驳回历史；回到 M2 补充映射或重新生成并确认新映射版本，不在 M3 猜技能 |

3. `priority` 仅由 `requirement_type` + `importance` 确定：

| 条件 | priority |
|---|---|
| `requirement_type='required'` AND `importance IN ('critical','high')` | `high` |
| `requirement_type='required'` AND `importance IN ('medium','low','unknown')` | `medium` |
| `requirement_type='preferred'` AND `importance IN ('critical','high')` | `medium` |
| 其余（`preferred` 的 `medium`/`low`/`unknown`；`unspecified` 任意） | `low` |

4. 建议文本（若 API 返回）为固定中文模板/枚举键，文案由 D04 维护；M3 不生成自由文本、不调用 LLM、不产生学习路径/资源推荐；`gap_recommendations` 不含用户敏感正文。

### 6.8 `summary_json` 聚合口径（冻结）

```json
{
  "schema_version": "m3.summary.v1",
  "requirement_count": 10,
  "matched_requirement_count": 6,
  "unresolved_requirement_count": 4,
  "rejected_only_count": 1,
  "ambiguous_count": 1,
  "unmapped_count": 2,
  "item_counts": {
    "no_gap": 3,
    "skill_gap": 2,
    "evidence_gap": 1,
    "info_unknown": 1,
    "requirement_unresolved": 4
  },
  "item_total": 11,
  "recommendation_counts": {
    "develop_skill_and_evidence": 2,
    "provide_supporting_evidence": 1,
    "declare_or_assess_skill": 1,
    "complete_skill_mapping": 4
  },
  "recommendation_total": 8,
  "requirements_with_gap_item_count": 4
}
```

- 恒等式（创建与确认时校验）：`matched_requirement_count + unresolved_requirement_count = requirement_count`；`unresolved_requirement_count = rejected_only_count + ambiguous_count + unmapped_count`；`item_counts.requirement_unresolved = unresolved_requirement_count`；`item_total = Σ item_counts`；`recommendation_total = Σ recommendation_counts = item_total - item_counts.no_gap`；`requirements_with_gap_item_count` = 存在至少一条 `item_kind IN ('skill_gap','evidence_gap','info_unknown')` 的 Requirement 去重数（未解决 Requirement 不重复计入）。
- `matched_requirement_count` 等 Requirement 级计数与原样承接 D02 §4.4 聚合；`item_counts` 为项级计数；两者不可混用。
- 不产生“总体能力分”“匹配度百分比”“加权就绪度”等派生标量；除上述整数计数与固定字符串外无其他统计。

## 7. 分析快照、历史复现与版本失效规则

### 7.1 版本与状态

- **版本作用域**：`(career_profile_revision_id, jd_analysis_id)`；同一作用域内 `version` 从 1 单调递增（`uq_gap_analyses_scope_version`）。不同画像修订或不同 JD Analysis 属于不同作用域，各自从 version 1 起。
- **生成**：每次 `POST /gap-analyses` 创建新 `draft`，`version = COALESCE(MAX(version),0)+1`；若同作用域已有 `draft` → 旧 draft 置 `superseded`（`confirmed_at` 保持 NULL）；若已有 `confirmed` → 保持该 confirmed 不变，直到新 draft 确认。
- **确认**：仅 `draft` 可确认；同一事务内：目标 `draft → confirmed` 写 `confirmed_at=now()`；同作用域既有 `confirmed` 置 `superseded`（保留其原 `confirmed_at`）；未解决 items/recommendations 不变。任何失败整事务回滚，旧 confirmed 与目标 draft 原状。
- **状态机**：`draft → confirmed`；`draft → superseded`（被新 draft 取代）；`confirmed → superseded`（同作用域新 confirmed 产生）；`confirmed`/`superseded` 只读。不允许 `confirmed → draft`、`superseded → confirmed`、`superseded → draft`；无物理删除。
- **无 PATCH**：不提供对 `gap_analyses` 内容或 items/recommendations 的修改端点/Repository 更新原语；修改输入或规则后需要新分析 = 新版本/新作用域。

### 7.2 历史复现（冻结）

1. `confirmed` 分析读取（详情/列表/items/建议）**只能**使用该分析的 `input_snapshot_json`、`input_fingerprint`、`summary_json`、`gap_analysis_items`、`gap_recommendations` 与不可变引用（M1 修订 ID+指纹、P1 分析 ID+内容摘要、M2 映射版本 ID+版本+指纹）；**不得**回查当前 `skill_catalog`、当前 P2 引用对象状态或当前 P1/M1 状态替代冻结快照。
2. 历史分析响应中的 `input_fingerprint`、item 分类、证据两轴字段、日期上下文在外部目录改名/改分类/改别名/废弃、P2 状态变化、M1 新修订、P1 新分析、M2 新映射版本、规则版本变化后均保持不变；即使 M1 修订后续被 `superseded`、映射版本被 `superseded`、画像被归档，历史记录仍可只读复现。
3. 复现所需冻结数据：M2 `catalog_snapshot_json`（经 `catalog_snapshot_ref` 不可变引用及 `catalog_skills_consumed[]` 副本）、`requirements_resolution[]`、`rejected_candidates[]`（完整字段）；M1 修订（不可变引用，含 `content_fingerprint`）；P1 JD Analysis（不可变引用，含 `content_digest`）；P2 引用状态（快照内 `p2_reference_states[]`）；`rule_version`/`gap_consumer_version`。
4. 确认时执行一致性校验：从 `input_snapshot_json` 重算 `input_fingerprint` 必须等于存储列（否则 `422 analysis_integrity_error`）；items/recommendations 覆盖与 summary 恒等式必须成立（否则 `422 analysis_integrity_error`）。

### 7.3 版本失效与新鲜度（非破坏性）

1. **不自动作废**：已确认分析是针对其输入快照的历史事实；任何后续输入变化都不会修改、删除或将其标为“失效/过期”；历史分析始终可按原快照复现与解释。
2. **需要新版本**：输入变化后要得到反映新输入的分析，必须生成新版本（同作用域 `version+1`；若 M1 新修订或新的 JD Analysis 则是新作用域）。不允许原地更新旧版本。
3. **未确认 draft 的失效**：确认时若检测到当前输入与快照不一致，返回 `409 analysis_input_stale`（`details.changed_inputs[]`，如 `mapping_set`/`mapping_content_fingerprint`/`catalog_snapshot_hash`/`p2_reference_states`/`rule_version`/`jd_analysis_content_digest`/`profile_revision_status`），draft 保持原状但不可确认，必须重新生成新版本。变更检测项：
   - `profile_revision_status`：修订不再 `confirmed`（被 superseded）或画像 archived；
   - `jd_analysis_status`：JD Analysis 不再 `confirmed`（被 superseded）；
   - `mapping_version`：当前 active 映射版本不再是快照 `mapping_set_id`，或 `mapping_content_fingerprint` 变化；
   - `catalog_snapshot`：当前 active 目录快照哈希与快照 `catalog_snapshot_hash` 不一致（`409 mapping_catalog_stale`，独立错误码，优先按 D02 契约返回）；
   - `p2_reference_states`：重算任一 P2 引用对象的 `source_type`/`verification_status`/两轴派生输出与快照不一致；
   - `rule_version`/`gap_consumer_version`：服务端当前常量与快照不一致。
4. **读取时新鲜度提示（非存储、非状态）**：详情/列表 API 可返回可选派生字段 `freshness={ "matches_current_inputs": true|false, "changed_inputs": [...] }`（只读计算，不落库、不改变 `status`、不影响历史结果）；仅供 UI 提示“输入已变化，可生成新版本”。D05 决定是否暴露及查询参数；无论是否暴露，均不构成对历史的修改或作废。
5. **归档边界**：画像 archived 后不得生成新分析或确认 draft（`409 profile_archived`）；既有 `confirmed`/`superseded` 分析继续只读可查、可按快照复现。

## 8. 状态机、并发、幂等与锁顺序

### 8.1 状态机

```mermaid
stateDiagram-v2
    [*] --> draft: generate（当前 active 映射 + 目录新鲜）
    draft --> draft: 仅重新 generate 产生新版本（旧 draft → superseded）
    draft --> confirmed: confirm（输入全部 confirmed/active + 指纹/目录/P2/规则校验通过）
    draft --> superseded: 被同作用域新 draft 取代（confirmed_at NULL）
    confirmed --> superseded: 同作用域新 confirmed 产生
    confirmed --> confirmed: 只读（不可编辑）
    note right of confirmed: 不可原地修改；历史永久保留可复现
```

### 8.2 确认事务步骤（与 M2 §5.5 风格一致，D05 可细化错误字段但不得改变顺序/边界）

1. 请求语法解析与 `request_hash` 计算（请求体不可解析 → 422；不写业务表、不加锁）。
2. 加锁前按 `(operation, Idempotency-Key)` 只读查询 `idempotency_records`：已完成且 `request_hash` 匹配 → 直接返回原存储成功响应（即使输入之后已变化）；hash 不同 → `409 idempotency_conflict`；无记录 → 进入步骤 3。
3. `pg_advisory_xact_lock(hashtext('skill_catalog_governance'))`；锁内复核幂等记录（并发同 key 胜者已提交 → 重放或冲突；胜者回滚 → 继续）。
4. 按 §8.4 唯一锁顺序获取画像行/修订/`jd_analyses`/映射版本/`gap_analyses` 锁，并读取当前状态（范围归属过滤在取得锁前/后均按 owner 范围校验，跨 owner → 404）。
5. 持锁领域校验：目标存在且 `status='draft'`（否则 `409 invalid_state_transition`）；画像 `status='active'`（否则 `409 profile_archived`）；引用修订 `status='draft'` → `409 analysis_input_not_confirmed`；`status='superseded'`（或不再是当前 confirmed）→ `409 analysis_input_stale`（`details.changed_inputs` 含 `profile_revision_status`）；JD Analysis `status='draft'` → `409 analysis_input_not_confirmed`，`status='superseded'` → `409 analysis_input_stale`；当前 active 映射版本 = `mapping_set_id` 且 `mapping_set.status='active'`：无 active → `409 mapping_not_ready`，当前 active 已被其他版本替代或映射标识/内容指纹不一致 → `409 analysis_input_stale`；目录新鲜度校验（`409 mapping_catalog_stale`）；P2 引用状态、`rule_version`、`gap_consumer_version` 与快照一致（否则 `409 analysis_input_stale`）。
6. 快照/指纹完整性校验：从 `input_snapshot_json` 重算 `input_fingerprint` 与存储列一致；items 完整性、recommendations 覆盖、summary 恒等式与 `requirement_count` 成立（否则 `422 analysis_integrity_error`）。
7. 状态流转：同作用域旧 `confirmed` → `superseded`（保留原 `confirmed_at`）；目标 `draft → confirmed`、`confirmed_at=now()`、刷新 `updated_at`。
8. 写 `idempotency_records`（成功响应）并与业务写同事务原子提交；任何失败整事务回滚，不改变目标 draft/旧 confirmed，不遗留幂等记录。

### 8.3 幂等（继承 P1/P2/D01）

- 生成与确认均为带状态写操作，必须携带 `Idempotency-Key`（缺失 → `422 validation_error`）；复用 `idempotency_records`，不新建幂等表。
- 建议 operation 名（D05 冻结最终名）：`gap_analyses:create`（创建类集合级；`request_hash` 覆盖 `career_profile_revision_id` + `jd_analysis_id`）、`gap_analyses.confirm:{gap_analysis_id}`（确认含目标 ID）。
- 幂等重放优先于输入状态/领域校验：同 key 同 `request_hash` 且已完成 → 返回原存储成功响应（即使之后画像归档、映射版本被取代、P2 状态变化、目录变化）；同 key 不同 hash → `409 idempotency_conflict`。
- 幂等记录与业务写入同事务提交/回滚；业务失败不写幂等成功记录，允许后续重试。

### 8.4 唯一锁顺序（全 M3 统一，防止死锁）

所有 M3 写操作（generate、confirm）严格按以下顺序获取锁并持有至事务结束；不得先锁后续对象再锁前序对象；隔离级别 READ COMMITTED + 行锁 + 唯一约束兜底：

1. `pg_advisory_xact_lock(hashtext('skill_catalog_governance'))`（与目录写、M2 generate/confirm 共用；必须在任何表行锁之前）。
2. `career_profiles` 目标行 `SELECT ... FOR SHARE`（读取 `status` 与 owner 范围；与 D01 写操作的 `FOR UPDATE` 行锁兼容且保持 D01 的“先锁画像行”边界；M3 不写画像）。
3. `career_profile_revisions` 目标行 `SELECT ... FOR SHARE`（按 `id` 升序；M1 修订内容不可变，仅稳定状态/存在性）。
4. `jd_analyses` 目标行 `SELECT ... FOR SHARE`（与 D02/M2 先锁 `jd_analyses` 的顺序一致；M2 使用 `FOR UPDATE`，M3 只读）。
5. `jd_skill_mapping_sets` 该 `analysis_id` 下所有版本行 `SELECT ... FOR SHARE`，按 `version ASC` 加锁（与 D02 §6.3 的版本升序一致），定位当前 active 版本。
6. `gap_analyses` 该 `(career_profile_revision_id, jd_analysis_id)` 作用域内既有版本行 `SELECT ... FOR UPDATE`，按 `version ASC` 加锁（用于计算下一 version、supersede 旧 draft/旧 confirmed、确认目标行）。
7. 持锁读 P2 引用对象当前状态（单条/单次查询取得一致快照）与目录快照（advisory 锁已保护）。

- M1 写操作（创建修订/确认修订）不获取 advisory 锁，仅先锁 `career_profiles` 行；M2 写操作顺序为 advisory → `jd_analyses` → `jd_skill_mapping_sets` → 映射行；M3 顺序为 advisory → `career_profiles` → `career_profile_revisions` → `jd_analyses` → `jd_skill_mapping_sets` → `gap_analyses`。三条路径均无逆向获取，不形成死锁环。
- 读操作（GET）不加锁、不写；不得因读操作阻塞写或产生状态变化。
- 唯一约束作为并发最终兜底：`uq_gap_analyses_scope_version`、`uq_gap_analyses_active_draft`、`uq_gap_analyses_active_confirmed`、`uq_gap_analysis_items_analysis_req_skill`、`uq_gap_analysis_items_analysis_req_unresolved`、`uq_gap_recommendations_analysis_item`；唯一冲突由 Service 捕获后按幂等/状态冲突映射，不暴露 500。

### 8.5 并发结果矩阵（设计预期）

| 并发场景 | 预期结果 |
|---|---|
| 同作用域两个不同 key 的 generate 并发 | 经 advisory 锁与 `gap_analyses` 作用域行锁串行：先到者版本 n+1 为 `draft`，后到者读 max 得 n+2 并将 n+1 置 `superseded`；最终恰 1 个 `draft`（n+2），无两个 draft |
| 同 key 同 hash 并发 generate | 胜者创建；败者在锁内复核读取已完成记录并按 hash 重放原响应；不产生第二个版本 |
| 同 key 不同 hash 并发 | 败者 `409 idempotency_conflict` |
| generate 与 confirm 并发 | 行锁串行：若 confirm 先提交，generate 看到旧 draft 已 `confirmed`，保留该 confirmed 并新建下一 draft；若 generate 先提交，confirm 看到原 draft 已 `superseded` 返回 `409 invalid_state_transition`；不会确认被 superseded 的 draft |
| 同一 draft 两个不同 key 的 confirm 并发 | 先到者成功置 `confirmed`；后到者见目标非 `draft` → `409 invalid_state_transition`（或同 key 重放成功）；同作用域始终恰 1 个 `confirmed` |
| 同作用域旧 confirmed + 新 draft 并发 confirm | 只能有一个事务成功：成功者将旧 confirmed 置 `superseded` 并确认新 draft；另一事务看到状态已变并返回 `409 invalid_state_transition`；不出现两个 `confirmed` |
| 目录写（新增/编辑/废弃/恢复）与 M3 generate/confirm 并发 | advisory 锁串行：要么目录写先提交导致 M3 重算哈希不一致 → `409 mapping_catalog_stale`；要么 M3 先完成并使用一致快照；绝不混用 |
| M2 confirm（新 active 映射版本）与 M3 confirm 并发 | 经 `jd_analyses` 行锁 + 映射版本行锁串行：若 M2 先提交，M3 看到 `mapping_set_id` 非当前 active → `409 analysis_input_stale`；若 M3 先提交，M3 成功，M2 随后 supersede 旧 active，历史不变 |
| M1 confirm（新 confirmed 修订）与 M3 confirm 并发 | 经 `career_profiles` 行锁串行：若 M1 先提交，目标修订变 `superseded` → M3 `409 analysis_input_stale`；若 M3 先提交，M3 成功，历史不变 |
| P2 状态变更与 M3 generate/confirm 并发 | 生成读取一致快照并固化；若在生成后、确认前 P2 状态变化，确认时重算派生结果与快照不一致 → `409 analysis_input_stale`；P2 状态变化不修改已确认历史 |

## 9. API 契约草案（D05 最终冻结）与错误码、权限边界

### 9.1 端点清单（草案）

| 方法与路径 | 用途 | 幂等 | 请求/响应要点 |
|---|---|---|---|
| `POST /api/v1/gap-analyses` | 生成新的 `draft` 分析版本 | 必须带 `Idempotency-Key` | 请求体 `{career_profile_revision_id, jd_analysis_id}`（`extra=forbid`）；不接受 `owner_id`/`created_by`/`mapping_set_id`/`input_fingerprint`/`rule_version`；返回 `201` 分析摘要（含 `id`、`version`、`status='draft'`、`input_fingerprint`、`summary`） |
| `POST /api/v1/gap-analyses/{gap_analysis_id}/confirm` | 确认 `draft` 为 `confirmed` | 必须带 `Idempotency-Key` | 空请求体或 `{}`（`extra=forbid`）；返回 `200` 确认后的分析摘要；重放返回原存储响应 |
| `GET /api/v1/gap-analyses` | 列表（摘要） | 只读 | 可按 `career_profile_revision_id`、`jd_analysis_id`、`status` 过滤；按 owner 范围过滤；默认按 `created_at DESC, id`；分页；不返回完整快照/敏感正文 |
| `GET /api/v1/gap-analyses/{gap_analysis_id}` | 详情（摘要 + items + recommendations） | 只读 | 返回元数据、`input_fingerprint`、`summary`、`items[]`、`recommendations[]`、可选派生 `freshness`（不落库）；items 的 `evidence_summary.evidence_items[]` 必须分别返回两轴字段；`requirement_unresolved` 项返回 `mapping_resolution_status` 与历史引用 |
| `GET /api/v1/gap-analyses/{gap_analysis_id}/items` | 结论项列表 | 只读 | 可按 `item_kind`、`requirement_id` 过滤；可按 `include_rejected_history=true` 附带该 Requirement 的完整 `rejected_candidates[]`（仅从快照读取） |
| `GET /api/v1/gap-analyses/{gap_analysis_id}/snapshot` | 只读完整输入快照（审计/复现） | 只读 | 返回 `input_snapshot_json`（完整 `requirements_resolution[]`/`rejected_candidates[]`/`catalog_skills_consumed[]`/`p2_reference_states[]`/`date_context[]`）；owner 范围过滤 |

- 不提供 `PATCH`、`PUT`、`DELETE`、重新打开、内容修复、`active`/`archived` 切换等端点；不存在物理删除端点。
- 所有端点须经 owner 范围过滤（§9.5）；不存在跨 owner 访问或通过 ID 猜测访问（统一 404，不泄露存在性）。
- D05 可调整路径前缀/分页/响应包裹结构，但不得改变：生成仅接受两个输入 ID、不接受客户端指纹/规则版本/owner 字段、确认无内容修改、历史只读、快照可审计、两轴字段完整可序列化。

### 9.2 响应结构草案（关键字段）

- 分析摘要：`id`、`career_profile_revision_id`、`job_revision_id`、`jd_analysis_id`、`mapping_set_id`、`version`、`status`、`rule_version`、`gap_consumer_version`、`input_fingerprint`、`summary_json`、`created_at`、`confirmed_at`。
- 结论项：`id`、`requirement_id`、`target_skill_id`、`item_kind`、`requirement_type`、`importance`、`required_theory_level`、`required_practice_level`、`profile_skill_id`、`mapping_resolution_status`、`level_evaluation`、`evidence_summary`、`detail`、`rule_version`。
- 证据项（`evidence_summary.evidence_items[]`）必须含 §6.4 全部字段：`counts_as_capability_support` 与 `referenced_fact_validity`/`fact_valid_for_support`/`user_attribution_qualified`/`attribution_basis`/`support_limit_reason` 同时返回，不允许只返回 `counts_as_capability_support`。
- 建议项：`id`、`item_id`、`requirement_id`、`target_skill_id`、`recommendation_kind`、`reason_code`、`priority`、`rule_version`；不返回自由文本/LLM 内容。
- 中文展示：枚举键的简体中文标签、错误文案、提示语由 D04 消息目录维护（`enums.*`/`errors.codes`）；本文不修改 D04 文件，新增 M3 枚举/错误码待 D05 登记 D04。

### 9.3 列表与性能/边界（设计级）

- 列表仅返回摘要（不返回 `input_snapshot_json`、完整 items、完整 `rejected_candidates[]`），避免大载荷；详情分页返回 items/recommendations（D05 冻结分页参数）。
- 快照大小随 M1 修订规模与 M2 目录/映射规模增长；生成与确认在事务内同步完成（不引入异步任务/队列；不引入 Worker）；D05 可规定请求体/响应体大小上限与超时处理（`503 database_unavailable`）。
- 读取历史分析不触发任何重算/写操作；`freshness` 为可选只读派生，不落库。

### 9.4 错误码（M3 建议名，D05 冻结总表并登记 D04）

| HTTP | 错误码 | 场景 |
|---|---|---|
| 404 | `gap_analysis_not_found` | 分析不存在、跨 owner 范围（统一 404） |
| 404 | `profile_revision_not_found` | M1 修订不存在或跨 owner 范围 |
| 404 | `analysis_not_found` | P1 JD Analysis 不存在（沿用 P1/D02 码） |
| 409 | `invalid_state_transition` | 确认非 `draft`（已 `confirmed`/`superseded`）；重复确认；任何非法状态流转；尝试修改已确认/被取代分析 |
| 409 | `profile_archived` | 画像 `status='archived'` 时生成或确认新分析（沿用 M1 码） |
| 409 | `profile_revision_superseded` | 生成时引用 `superseded` 修订（仅历史追溯，不得新分析） |
| 409 | `analysis_superseded` | 生成时引用 `superseded` JD Analysis（沿用 D02 码） |
| 409 | `analysis_input_not_confirmed` | 确认时画像修订不是 `confirmed`（仍为 `draft`）或 JD Analysis 不是 `confirmed` |
| 409 | `analysis_input_stale` | 确认时当前输入与快照不一致（映射版本被取代/内容指纹变化、P2 引用状态变化、rule_version/gap_consumer_version 变化、画像修订/JD Analysis 被 superseded、job/requirement 内容摘要变化）；`details.changed_inputs[]` 给出变化项；draft 保持原状，需重新生成 |
| 409 | `mapping_not_ready` | 生成时该 JD Analysis 无 `active` 映射版本（含 draft JD Analysis 无 active 映射的预览场景）；D02 预留码，D03/D05 冻结 |
| 409 | `mapping_catalog_stale` | 生成或确认时当前 active 目录快照哈希与映射版本 `catalog_snapshot_hash` 不一致；D02 预留码，D03/D05 冻结 |
| 409 | `idempotency_conflict` | 同 key 不同 `request_hash`（沿用 P1/D02 幂等语义） |
| 422 | `validation_error` | 请求字段非法、缺 `Idempotency-Key`、出现不允许字段（含 `owner_id`/`created_by`/`input_fingerprint`/`mapping_set_id`/`rule_version`）、UUID/日期/枚举非法等 |
| 422 | `analysis_integrity_error` | 内部完整性失败：映射版本 `requirement_count`/行覆盖与输入分析不一致、快照结构与校验失败、快照重算指纹与存储不一致、items/recommendations 覆盖或 summary 恒等式不成立、引用 job_revision 不一致等；不返回原始 JD/简历正文 |
| 503 | `database_unavailable` | 数据库不可用（沿用 P1/D02 码） |

- 错误响应保持 P1/P2 风格 `{code, message, request_id}`；`details` 仅结构化字段（如 `changed_inputs`、`requirement_id`、`skill_id`、`expected_catalog_snapshot_hash`、`current_catalog_snapshot_hash`），不返回完整简历/JD 文本、不返回用户敏感输入。
- M3 不新增 `profile_conflict`、`mapping_review_incomplete` 等 M2 错误语义；确认验证顺序见 §8.2（完整性 → 状态/输入 → 指纹/目录）。

### 9.5 数据归属、隐私与权限边界

1. **归属范围派生**：`gap_analyses` 不新增 `owner_id`/`created_by` 列；owner 范围由 `career_profile_revision_id → career_profile_revisions.profile_id → career_profiles.owner_id` 派生；M3 全部读/写端点与 Repository 查询必须按该 owner 过滤，任何跨 owner 访问统一 404/拒绝。
2. **公开 Schema**：所有公开输入 Schema `extra=forbid`，永不包含 `owner_id`/`created_by`/`assessment_origin`/`rule_version`/`input_fingerprint`/`mapping_set_id` 等客户端可伪造字段；`owner_id` 配置项名/默认值/全部端点隔离策略矩阵仍由 D05-G01 冻结（本节仅冻结 M3 派生归属边界）。
3. **不是认证**：owner 范围不是账号/身份认证（ADR-P3-005）；P2 `created_by` 不作为授权依据。
4. **隐私**：M3 快照/items 含个人职业画像与 JD 内容（敏感）；日志只记录 ID、状态码、操作名、计数，不记录正文；错误消息不回显原始文本；列表只返回摘要；详情/快照按需完整返回但不得写入日志；导出/清除由 D05-G07 统一设计。
5. **只读 P2/M1/P1/M2**：M3 不写 P2/M1/P1/M2 任何表；不修改 P2 验证状态/来源；不反向同步；不复制 P2 内容到 M3 可变列（仅消费时点状态摘要进入不可变快照）。
6. **个人数据治理衔接**：M3 三表是个人数据派生记录，纳入 D05-G07 的导出范围、历史保留与受控清除影响分析（受 `gap_analyses` → M1/P1/M2 的 RESTRICT 外键约束）；P3.0 不实现清除/导出端点；D05-G07 必须给出正式结论，不得只写“未来另行讨论”。

### 9.6 与 D05-G01～G07 的衔接（D03 不关闭任何 D05 缺口）

| D05 缺口 | D03 提供的接口/约束 | 仍待 D05 关闭的内容 |
|---|---|---|
| D05-G01 | M3 不新增 owner 列；owner 由画像派生；公开 Schema 禁客户端归属字段 | owner 配置项名/默认值；全部 M1+ M2 + M3 端点/Repository 隔离策略矩阵；跨 owner 测试落地 |
| D05-G02 | 本文件 §5 冻结 M3 `input_fingerprint` 完整输入清单/算法；M1 `content_fingerprint` 只读引用；禁止复用 M1 指纹 | API/Service 字段边界、重算规则、A05 跨外部状态测试落地、两轴并存序列化测试 |
| D05-G03 | 本文件 §8 的 operation 建议名、唯一锁顺序、幂等重放与并发矩阵（M3 部分） | 合并 M1/M2 的完整门控/并发/幂等总表与端点逐项表 |
| D05-G04 | 本文件 §9.4 M3 错误码建议与验证顺序 | 错误码总表、端点校验表、与 D04 中文映射一一对应 |
| D05-G05 | M3 只读消费 M1 评价来源；不创建评价；`rule_based` 仅内部 Service 生成（D01 §11） | 评价来源权限实现表、`rule_based` 评价规则内容/版本、越权/伪造测试 |
| D05-G06 | 本文件 §6.5 冻结 M3 对四状态的消费规则；保留 D01 日期语义 | 业务日期 API 外形与序列化、`date_order_status`/`reason` 输出、错误码总表与 D04 表单 |
| D05-G07 | M3 三表模型、不可变/无物理删除/RESTRICT 外键、快照与历史保留边界、个人数据派生记录 | 迁移 `0007+` 顺序/回滚/精确表集合（30 张业务表）、个人数据导出/历史保留/受控清除的正式设计结论与验收标准 |

## 10. 与 D01/D02/P1/P2/ADR 的兼容性检查

| 上游 | 检查项 | 结论 |
|---|---|---|
| D01-R2.3 | 是否修改 D01 九表/约束/状态机 | 否；M3 三表只读外键引用 `career_profile_revisions`、`profile_skills`，不修改 D01 表；M3 不引入 `system_verified` 评价、不新增评估来源 |
| D01-R2.3 | 两轴分离与 `unknown_fact_validity` + `user_attribution_qualified=true` | 遵守：§6.2/§6.4 分别保存/展示两轴字段与派生值；`evidence_items[]` 保留双方；不合并 |
| D01-R2.3 | 等级 NULL 不折算 0 | 遵守：§6.3 未知等级 → `info_unknown`；不 `COALESCE`；无声明 ≠ 0 |
| D01-R2.3 | 四种日期顺序状态 | 遵守：§6.5 完整四状态/原因处理；快照与 API 保留；不推断/不补日期 |
| D01-R2.3 | 指纹职责 | 遵守：M3 `input_fingerprint` 独立计算，包含 M1 指纹；不写 M1 指纹；不复用 M1 指纹 |
| D01-R2.3 | 归档门控/隐私/无物理删除 | 遵守：archived 画像禁止新分析/确认；历史只读；M3 无 DELETE；日志脱敏 |
| D02-R1.4 | 只消费 active 映射版本、目录新鲜度、`catalog_snapshot_hash` | 遵守：§4.1/§4.2；`mapping_catalog_stale`/`mapping_not_ready` |
| D02-R1.4 | 有效映射/未映射/驳回历史区分；`rejected_candidates[]` 完整字段 | 遵守：§4.3/§4.4 完整保存；未解决项不猜技能；历史不计有效命中 |
| D02-R1.4 | M3 最小输入契约（§5.4） | 遵守：§5.2 fingerprint_object 显式包含全部字段（含 `gap_consumer_version='m3-input.v1'`） |
| D02-R1.4 | R10 `description` 不参与语义 | 遵守：快照与指纹不包含目录 `description`；测试 B14 |
| D02-R1.4 | R17/R18/R21 混合历史可达性 | 遵守：M3 不构造/不重写历史；仅消费 active 行；部分选择历史完整保留 |
| P1 | 不重建 Job/JD/Requirement、不改 Analysis 状态机 | 遵守：只读引用 `job_revisions`/`jd_analyses`/`requirements`/`requirement_evidence`；全量 requirements |
| P2 | 不写 P2、不复制 P2 内容/状态到可变列、保留 P2 信任模型 | 遵守：仅消费时点状态摘要进不可变快照；`source_type`/`verification_status` 原样透传 |
| ADR-P3-003 | 版本化快照、三候选实体、状态/指纹/确认、不原地修改、区分三类差距 | 遵守：§3、§7、§6；不创建 M4 Blueprint |
| ADR-P3-004 | 简体中文默认；枚举/错误码由 D04 登记 | 遵守：本文件定义机器键；不改 D04；不硬编码中文文案 |
| ADR-P3-005/006 | 单用户无认证；保留 P2 证据模型 | 遵守：owner 派生范围、非认证；不写 P2 |
| ADR-P3-007/009/010/011（Proposed） | 设计执行分离、Blueprint/Project 分离、可替换 LLM、不可静默覆盖 | 遵守：M3 不创建 Blueprint/任务包；无 LLM；历史不可覆盖；不改 ADR 文件 |
| 表集合/迁移 | 不创建 ORM/Migration `0007`；未来 D05 规划三表 | 遵守：三表为设计；预计业务表总数 30（16+9+2+3）；迁移顺序/回滚由 D05-G07 |

- 兼容性结论：M3 设计未改变任何上游冻结模型、表、约束、状态机、枚举、错误语义或边界；所有新增规则均为 M3 内部确定性规则/三表模型，供 D05 落地与后续实现；不存在对 P1/P2 证据信任模型的破坏。

## 11. 测试设计矩阵（全部为待实施设计规格，**未执行、未声称通过**）

> 全部使用合成数据与 `workbench_test`（未来实施阶段）；预期结果列定义验收口径。测试须覆盖正向、反向、边界、并发与跨模块集成；不得为通过测试删除断言或伪造结果。

### 11.1 正向测试（T-D03-P）

| 用例 ID | 场景 | 预期 |
|---|---|---|
| T-D03-P1 | 合成 confirmed M1 修订 + confirmed P1 JD Analysis + active M2 映射版本（目录新鲜）+ 合规 P2 证据，调用生成 | 返回 `201` `draft`，`version=1`，`status='draft'`，`input_fingerprint` 为 64 位小写 hex 且不等于 M1 `content_fingerprint`；`input_snapshot_json` 符合 `m3.input_snapshot.v1`（含 career_profile/jd/mapping/p2_reference_states/date_context）；`summary` 恒等式成立；items 覆盖全部 requirements |
| T-D03-P2 | 画像技能等级达到阈值且存在至少一条 `counts_as_capability_support=true` 证据（如 `user_uploaded` + `valid` + `primary`） | 对应有效映射技能生成 `item_kind='no_gap'`；`evidence_summary.supporting_count>=1`、`sufficient=true`；不生成 recommendation；`no_gap` 不表示系统验证用户能力 |
| T-D03-P3 | 画像技能等级已知且低于阈值（如 theory 1/required 3，practice 2/required 3） | 生成 `skill_gap`、`reason_code='skill_gap_below_threshold'`；`level_evaluation` 两维度分别记录 `below` 与阈值；生成建议 `develop_skill_and_evidence` |
| T-D03-P4 | 等级均达到阈值但仅有 `support_role='context'` 或 `git_metadata`/`system_verified`/`agent_reported` 证据（`counts_as_capability_support=false`） | 生成 `evidence_gap`、`supporting_count=0`、`sufficient=false`；建议 `provide_supporting_evidence`；`evidence_items[]` 分别展示限制原因，不呈现为有效能力支撑 |
| T-D03-P5 | 画像修订中不存在该有效映射技能的 `profile_skills` 行 | 生成 `info_unknown`、`reason_code='info_unknown_no_declaration'`、`profile_skill_id=null`；不把未知当 0；建议 `declare_or_assess_skill` |
| T-D03-P6 | `profile_skills` 行存在但理论或实践等级为 NULL（两者均 NULL 或一个 NULL）且无低于阈值的已知维度 | 生成 `info_unknown`、`reason_code='info_unknown_level_missing'`；`level_evaluation` 保留 NULL 与候选值；建议 `declare_or_assess_skill` |
| T-D03-P7 | 映射版本中某 Requirement 为 `resolution_status='unmapped'`（R5 无候选） | 生成恰 1 条 `requirement_unresolved` 项（`target_skill_id=null`）；不生成任何技能项；快照保留该 requirement 的 `resolution_status='unmapped'`；建议 `complete_skill_mapping`；不虚构技能差距 |
| T-D03-P8 | R3 唯一 medium 行被整行 reject → `rejected_only`；映射版本 active | 快照 `requirements_resolution` 中该 Requirement 为 `rejected_only`，`rejected_candidates[]` 完整保留该 `mapped/medium/.../rejected` 行（skill_id/skill_key/name/match_method/confidence/review_status/reviewed_at/review_note/match_basis_json/candidates_json=[]）；生成 1 条 `requirement_unresolved`；不生成技能项/不计有效命中 |
| T-D03-P9 | 非异常 R4 行整行 reject → `ambiguous`（候选 B、C） | 快照 `rejected_candidates[]` 保留该 `ambiguous/low/technology_candidate/rejected` 完整行：`skill_id=null`、`skill_key=null`、`name=null`、`candidates_json` 完整含 B、C 的 `m2.candidate.v1` 六字段、`match_basis_json` 原 R4 完整 `input`/`matches`；生成 1 条 `requirement_unresolved`；不将 B/C 计为有效映射 |
| T-D03-P10 | 非异常 R4 原始候选 A、B、C，`select [A]` 后 confirm 得到有效 mapped A + 独立 `ambiguous/rejected` 历史行（B、C）；M3 使用该 active 映射生成 | `requirements_resolution` 中该 Requirement 为 `matched`、`effective_mappings[]` 仅含 A；快照 `rejected_candidates[]` 完整保留历史行（`candidates_json` 仅 B、C，原 R4 `match_basis_json` 完整不裁剪，`reviewed_at`/`review_note` 保留）；items 仅对 A 生成 1 条（按 A 的画像等级/证据判定）；B、C 不出现在任何有效映射/能力命中/证据计数；不因 Requirement 为 matched 丢弃 B、C 历史 |
| T-D03-P11 | 对 P1 生成的 draft 执行 confirm（输入全部 confirmed/active、目录新鲜、指纹一致） | 返回 `200`，目标 `draft → confirmed`、`confirmed_at` 非空；同作用域旧 confirmed（若有）置 `superseded`；items/recommendations 内容不变；再次读取详情/快照，`input_fingerprint` 与确认前一致 |
| T-D03-P12 | 构造 P2 `engineering_evidence(source_type='user_uploaded', verification_status='unknown'（防御性夹具）, support_role='primary')`，画像等级达标 | 生成 `evidence_gap`（`supporting_count=0`）；`evidence_summary.evidence_items[]` **同时**包含：`referenced_fact_validity='unknown'`、`fact_valid_for_support=false`、`counts_as_capability_support=false`、`support_limit_reason='unknown_fact_validity'`，以及 `user_attribution_qualified=true`、`attribution_basis='user_uploaded'`；`fact_validity_counts.unknown=1` 与 `attribution_qualified_counts.true=1` 分别计数；输出不得写成“无归属”或“用户能力不成立”；建议 `provide_supporting_evidence` |
| T-D03-P13 | M1 修订包含四类日期状态记录（`definite_valid`、`indeterminate`、`open_ended`、`not_comparable` 含 `missing_start` 与 `end_unknown`），生成分析 | `date_context[]` 完整包含所有记录、原始日期/精度与对应 `date_order_status`/`date_order_reason`；四类状态均出现在快照/API 中；`item_kind` 与证据计数不因日期状态改变；不补全/不推断日期 |
| T-D03-P14 | 穷举 §6.3.1 的 11 组 `requirement_type` + `importance` 组合生成对应 Requirement（画像等级/证据固定） | 每个组合的 `required_theory_level`/`required_practice_level` 与 §6.3.1 表逐项一致；`detail.rule_applicability` 为 `hard`/`soft`/`informational`；`unspecified` 任意 importance 阈值均为 1/1 且建议优先级为 `low` |
| T-D03-P15 | 对每个非 `no_gap` 的 item_kind 与 `requirement_type`/`importance` 优先级分支生成 | `recommendation_kind`/`reason_code` 符合 §6.7 固定映射；`priority` 符合 §6.7 三分支表；`no_gap` 不产生 recommendation；每个 item 至多 1 条 recommendation |

### 11.2 反向测试（T-D03-N）

| 用例 ID | 场景 | 预期 |
|---|---|---|
| T-D03-N1 | 使用 `draft` 画像修订 + confirmed JD Analysis + active 映射生成 draft，尝试直接 confirm | 生成成功（临时预览 draft）；confirm 返回 `409 analysis_input_not_confirmed`，状态仍 `draft`，不写幂等成功记录 |
| T-D03-N2 | 仅存在 `draft` P1 JD Analysis（按 D02 无 active 映射版本），调用 generate | 返回 `409 mapping_not_ready`；不得跳过 D02 生成映射或伪造预览；不创建 gap analysis |
| T-D03-N3 | 使用 `superseded` JD Analysis 调用 generate | 返回 `409 analysis_superseded`；不创建 |
| T-D03-N4 | 使用 `superseded` M1 修订调用 generate | 返回 `409 profile_revision_superseded`；不创建 |
| T-D03-N5 | confirmed JD Analysis 但无任何 active 映射版本 | 返回 `409 mapping_not_ready`；不创建 |
| T-D03-N6 | 映射版本 active 但生成前目录新增/编辑/废弃/恢复/改别名导致当前 active 目录快照哈希变化 | 返回 `409 mapping_catalog_stale`；不创建 gap analysis；不混用旧快照/新目录 |
| T-D03-N7 | draft 生成后目录发生变化（未恢复一致），调用 confirm | 返回 `409 mapping_catalog_stale`；draft 保持原状、不 supersede 旧 confirmed；不写幂等成功记录 |
| T-D03-N8 | draft 生成后 M2 确认了新 active 映射版本（原映射版本变 superseded），调用 confirm | 返回 `409 analysis_input_stale`，`details.changed_inputs` 含 `mapping_version`；不确认、不修改历史 |
| T-D03-N9 | draft 生成后引用 P2 工程的 `verification_status` 变化（如 user_uploaded 从 unverified → source_checked），调用 confirm | 重算派生结果与快照不一致 → `409 analysis_input_stale`，`details.changed_inputs` 含 `p2_reference_states`；不确认 |
| T-D03-N10 | 服务端 `rule_version`/`gap_consumer_version` 常量变化后确认旧 draft | 返回 `409 analysis_input_stale`（changed_inputs 含 `rule_version`/`gap_consumer_version`）；不确认；旧 confirmed 历史不变 |
| T-D03-N11 | draft 生成后同画像产生并确认新修订，原修订变 `superseded`；调用 confirm | 返回 `409 analysis_input_stale`（changed_inputs 含 `profile_revision_status`）；不确认 |
| T-D03-N12 | 画像归档（`archived`）后调用 generate 或 confirm draft；同时读取既有 confirmed 分析 | 生成/确认返回 `409 profile_archived`；既有 confirmed 分析详情/快照仍可只读返回且内容/指纹不变 |
| T-D03-N13 | 对已 `confirmed` 或 `superseded` 分析再次 confirm；对 `draft` 重复确认（不同 key） | 返回 `409 invalid_state_transition`；状态不变；同 key 同 hash 重放按幂等返回原响应 |
| T-D03-N14 | 尝试调用 PATCH/PUT/DELETE 修改/删除分析、items、recommendations | 路由不存在/405；Repository 无更新/删除原语；数据库内容与指纹不变 |
| T-D03-N15 | 请求体传入 `input_fingerprint`（如填 M1 `content_fingerprint`）、`mapping_set_id`、`rule_version` 试图覆盖 | 公开 Schema `extra=forbid` → `422 validation_error`；服务端始终按 §5 重算；M1 指纹不得作为 M3 指纹；T-F04-N3 对应契约成立 |
| T-D03-N16 | 请求体/查询参数/头传入 `owner_id`/`created_by` 或额外未知字段 | `422 validation_error`；服务端不读取/不覆盖归属配置 |
| T-D03-N17 | 用其他 owner 的画像修订/分析 ID 访问 M3 generate/详情/快照/items | 统一 `404`（`profile_revision_not_found` / `analysis_not_found` / `gap_analysis_not_found`）；不泄露存在性、不返回数据 |
| T-D03-N18 | 仅存在 `context`/`git_metadata`/`system_verified`/`agent_reported`/`rejected`/`stale` 证据（均 `counts_as_capability_support=false`），画像等级达标 | 生成 `evidence_gap`、`supporting_count=0`；`evidence_items[]` 逐条展示 `support_limit_reason` 与两轴字段；不得呈现为“有效支撑”或“系统验证能力” |
| T-D03-N19 | `unknown_fact_validity` + `user_attribution_qualified=true` 并存时尝试仅按 `counts_as_capability_support` 汇总输出 | 序列化结果仍分别含两轴字段；不存在“无归属/用户能力不成立”结论；测试断言两字段同时可见（对应 D01 T-F01-N8 的 M3 侧） |
| T-D03-N20 | 构造四类日期状态并试图用于时间推断/展示（尤其 `indeterminate`、`open_ended`、`not_comparable`） | `indeterminate` 不得断言先后；`open_ended` 不得补结束日期；`not_comparable`（`missing_start`/`end_unknown`）不得推断先后/补日期/用默认日期替代；`end_unknown` 展示为“`{起始} 至 结束日期未填写`”口径（文案由 D04）；不产生错误结论 |
| T-D03-N21 | 未解决 Requirement（unmapped/rejected_only/ambiguous）下试图让 M3 生成技能级结论或猜技能 | 仅产生 `requirement_unresolved` 项；不产生 `skill_gap`/`no_gap`/`evidence_gap`/`info_unknown` 技能项；不把 rejected candidates 计为有效命中 |
| T-D03-N22 | 直接使用 M2 `draft` 或 `superseded` 映射版本（或请求指定 mapping_set_id）调用 M3 | 客户端指定 mapping_set_id → `422 validation_error`；无 active → `409 mapping_not_ready`；不消费 draft/superseded |
| T-D03-N23 | 生成/确认缺少 `Idempotency-Key` | `422 validation_error`；不写业务表/幂等记录 |
| T-D03-N24 | 同 operation 同 key 不同 `request_hash` 调用生成/确认 | `409 idempotency_conflict`；不执行、不改变状态 |
| T-D03-N25 | 直接篡改（合成夹具）存储的 `input_snapshot_json` 或 `summary_json` 使快照重算指纹/恒等式/items 覆盖不一致，调用 confirm | `422 analysis_integrity_error`；不置 confirmed；错误不返回原始 JD/简历正文 |
| T-D03-N26 | 构造映射版本 `requirement_count` 或行覆盖与输入 JD Analysis requirements 不一致（合成完整性夹具） | 生成/确认返回 `422 analysis_integrity_error`（或映射完整性错误按 D02 码）；不创建/不确认 |
| T-D03-N27 | 映射版本 `job_revision_id` 与 `jd_analysis.job_revision_id` 不一致（合成夹具） | `422 analysis_integrity_error`；不创建 |
| T-D03-N28 | 确认 active 后修改目录名称/分类/别名/废弃技能及 P2 状态，读取旧历史分析 | 历史详情/快照/items/`input_fingerprint` 完全不变；不得回查当前 `skill_catalog` 或当前 P2 状态替代冻结快照（`description` 边界见 B13） |
| T-D03-N29 | 生成/确认后修改当前目录 `description`（仅 description 变化），检查 M2 active 映射仍可用、M3 指纹不变 | 不触发 `mapping_catalog_stale`；M3 `input_fingerprint` 与历史不变（R10 冻结） |

### 11.3 边界测试（T-D03-B）

| 用例 ID | 场景 | 预期 |
|---|---|---|
| T-D03-B1 | 等级恰好等于阈值、低于阈值 1、等级 0、等级 4（各维度） | 等于 → `met`；低于 → `below`；0 为已知等级（低于阈值时为 `skill_gap`，不是未知）；4 为最高已知等级；阈值与等级比较不使用平均/总分 |
| T-D03-B2 | 一个维度 `below`、另一个维度 `unknown` | 仍为 `skill_gap`；`level_evaluation` 分别保留 `below` 与 `unknown`；不丢弃未知维度 |
| T-D03-B3 | 一个维度 `met`、另一个维度 `unknown` | 为 `info_unknown`（`info_unknown_level_missing`），不是 `no_gap` 也不是 `skill_gap` |
| T-D03-B4 | `profile_skills` 行存在但理论/实践均为 NULL；以及两行同技能不同修订 | 该修订内为 `info_unknown`；NULL 不折算 0；不同修订内容互不影响；跨修订引用被结构拒绝 |
| T-D03-B5 | `supporting_count` 分别为 0、1、>1（其余证据为 context/归属 false/事实无效/未知） | 0 → `sufficient=false`；1 与 >1 → `sufficient=true`；仅 `counts_as_capability_support=true` 计数；证据项排序/计数确定 |
| T-D03-B6 | `unknown_fact_validity` 与 `user_attribution_qualified=true` 并存，同时另有一条有效证据 | `supporting_count` 仅计有效证据（≥1 则 `sufficient=true`，不因未知事实行降级）；`evidence_items[]` 仍分别保留未知事实行两轴字段；计数分离 |
| T-D03-B7 | 四种日期状态穷举（含 `missing_start` 与 `end_unknown`、`current_no_end`、`precision_overlap`、跨精度示例） | `date_context` 输出四状态+五原因精确匹配 D01 §10；`end_unknown` 展示口径为“`{起始} 至 结束日期未填写`”；`open_ended` 展示“至今”；`indeterminate` 不以确定顺序展示；`not_comparable` 不补日期；`definite_valid` 可用于确定先后（若规则依赖），其余按 §6.5 禁止 |
| T-D03-B8 | R4 部分选择 `U=C\S` 为空（全部选中）与 `U` 非空（部分选中）两种边界 | `U=∅`：无 `ambiguous/rejected` 历史行，快照 `rejected_candidates[]` 不含该行；`U` 非空：恰 1 条历史行且 `candidates_json` 仅含 `U` 全部原始元素（六字段、原排序、不含已选中）；已选中技能在 `effective_mappings[]`；部分选择历史不计能力命中 |
| T-D03-B9 | 同一 Requirement 有效映射 1 个、2 个、多个技能 | 每个有效技能恰 1 条结论项；item 总数 = 有效映射技能数；`summary.item_counts` 与 items 一致；`matched_requirement_count` 仍按 Requirement 计 1 |
| T-D03-B10 | 输入 JD Analysis requirements 为 0（合成空分析，映射版本 `requirement_count=0`） | 生成成功；items/recommendations 为空；`summary` 全 0 且恒等式成立；`input_fingerprint` 仍按完整对象计算且稳定；不报除零/空列表错误 |
| T-D03-B11 | 同一输入（M1/JD/映射/P2/规则不变）连续两次 generate（不同 key） | 两个 `draft` 版本：`version` 递增（n+1、n+2，旧 draft superseded）；`input_fingerprint` 相同（version 不在指纹对象中）；items 结论/计数相同；仅 `id`/version/时间戳不同 |
| T-D03-B12 | 新 M1 修订（新 `career_profile_revision_id`）或新 JD Analysis（新 `jd_analysis_id`） | 作用域变化：`version` 从 1 起；`input_fingerprint` 因 M1/JD 输入变化而不同（新修订 `content_fingerprint`/分析内容摘要不同） |
| T-D03-B13 | 仅修改当前目录 `description`（name/category/aliases/status 不变） | 映射版本 `catalog_snapshot_hash` 不变（R10）；M3 生成/确认不报 `mapping_catalog_stale`；`input_fingerprint` 不含 description，不变化 |
| T-D03-B14 | M1 修订无任何 `profile_skills` 行，但 JD 有多个 matched Requirement | 所有有效映射技能项均为 `info_unknown`（`info_unknown_no_declaration`）及对未解决 Requirement 生成 `requirement_unresolved`；不因无技能声明判 0；建议全部对应 `declare_or_assess_skill`/`complete_skill_mapping` |
| T-D03-B15 | 对 11 组 threshold 组合边界（等级等于/低于阈值、`unspecified` importance 为 critical 等） | 阈值/等级状态/建议优先级精确匹配 §6.3.1/§6.7；`unspecified` 任意 importance 阈值 1/1、priority `low`；`required` critical 阈值 3/4、priority `high` |
| T-D03-B16 | 打乱数据库插入顺序/查询顺序，重新生成相同输入 | 快照数组顺序、`candidates_json`/`match_basis_json` 顺序、items/recommendations 顺序、`input_fingerprint` 均确定一致（不依赖无序迭代） |
| T-D03-B17 | `rejected_candidates[].reviewed_at` 在快照中保留但改变审计时间（合成夹具）与保持不变 | `input_fingerprint` 不因 `reviewed_at` 变化而变化（时间戳不进入指纹）；快照仍保留 `reviewed_at` 用于展示；`review_note` 进入指纹（按 D02 内容指纹口径） |
| T-D03-B18 | R4 整行 reject 多候选与部分选择历史多条候选的完整字段/排序 | 快照 `rejected_candidates[]` 按 D02 §4.4 稳定顺序；每条含全部字段（含完整 `candidates_json` 六字段与完整 `match_basis_json`）；不截断、不丢候选、不把 `ambiguous/rejected` 合并入有效映射 |
| T-D03-B19 | 证据行仅含 `p2_source_type` 缺失/未知（合成防御性夹具） | D01 fail-closed：`user_attribution_qualified=false`、`attribution_basis='unknown_source_not_attributed'`、`counts_as_capability_support=false`；`evidence_gap` 与限制原因可见；M3 不补全/不猜测来源 |
| T-D03-B20 | 业务日期年份边界 1000/9999 与 month→01 规范化记录进入 M3 快照 | 快照/时间上下文原样保留 M1 已接受日期与精度；不重新解释 01 日为精确日；`1000`/`9999` 正常；M3 不引入前端 formatter 作为唯一拒绝层 |
| T-D03-B21 | `draft` 画像修订作为临时预览生成 draft；随后该修订被确认（内容不变）且其他输入不变，再 confirm | 预览草稿生成成功；修订确认后 confirm 成功（若未过期）；若确认过程中内容/指纹变化或产生新修订 → `409 analysis_input_stale`；不把 draft 预览当正式结论 |
| T-D03-B22 | confirmed 分析之后同作用域生成新 draft 但尚未确认；读取旧 confirmed | 旧 confirmed 保持不变、仍可读/可复现；新 draft 不 supersede 旧 confirmed 直到新 draft 确认；确认后旧 confirmed → superseded |
| T-D03-B23 | 边界：规则快照中 `rejected_candidates[]` 为空与多条并存；`requirements_resolution[]` 含全部四种状态 | 快照结构完整；`rejected_candidates[]=[]` 时不报错；各状态对应 items/recommendations 正确；summary 恒等式成立 |

### 11.4 并发测试（T-D03-C）

| 用例 ID | 场景 | 预期 |
|---|---|---|
| T-D03-C1 | 同作用域两个不同 `Idempotency-Key` 的 generate 并行 | 串行化：版本 n+1 与 n+2 依次创建；旧 draft 被 superseded；最终仅 1 个 `draft`；无重复版本/唯一约束 500；items 不混合 |
| T-D03-C2 | 同作用域同 `Idempotency-Key` 同请求体并行 generate | 恰创建 1 个版本；另一请求重放原响应；无第二个版本/第二条幂等记录冲突 |
| T-D03-C3 | 同 `Idempotency-Key` 不同请求体并行 generate | 败者 `409 idempotency_conflict`；不影响胜者 |
| T-D03-C4 | 同作用域 generate 与 confirm 并行 | 行锁串行：合法结果只有“confirm 先成功，generate 新建下一 draft”或“generate 先成功，confirm 对已 superseded draft 返回 `409 invalid_state_transition`”；不确认 superseded draft；无死锁 |
| T-D03-C5 | 同一 draft 两个不同 key 的 confirm 并行 | 恰 1 个成功置 confirmed；另一个返回 `409 invalid_state_transition`（或同 key 重放）；无两个 confirmed |
| T-D03-C6 | 同作用域旧 confirmed + 新 draft 的 confirm 并行 | 恰 1 个事务成功：旧 confirmed → superseded、新 draft → confirmed；另一事务看到状态变化返回冲突；任何时刻无两个 confirmed；旧 confirmed 历史仍可读 |
| T-D03-C7 | 目录写（create/update/deprecate/restore/seed import）与 M3 generate/confirm 并行 | advisory 锁串行；要么 M3 重算哈希不一致 → `409 mapping_catalog_stale`，要么 M3 使用一致快照；不出现旧映射+新目录混算/部分写入 |
| T-D03-C8 | M2 confirm（新 active 映射版本）与 M3 confirm 并行 | `jd_analyses`/映射版本行锁串行：M2 先 → M3 `409 analysis_input_stale`；M3 先 → M3 成功，随后旧映射 superseded、历史不变；不确认已非当前 active 的映射 |
| T-D03-C9 | M1 confirm（新 confirmed 修订）与 M3 confirm 并行 | `career_profiles` 行锁串行：M1 先 → M3 `409 analysis_input_stale`；M3 先 → M3 成功，历史不变；不出现两个 confirmed 或 deadlock |
| T-D03-C10 | P2 引用对象状态并发变更（事务提交）与 M3 generate/confirm 并行 | 生成读取一致快照；确认时若 P2 状态已变 → `409 analysis_input_stale`；无部分/混合状态写入 items；已确认历史不变 |
| T-D03-C11 | 混合负载并发（M1 写 + M2 generate/confirm + M3 generate/confirm + 目录写 + 读）重复运行 | 无死锁/超时环；所有写结果满足状态机/唯一约束/恒等式；读请求只看到完整提交前或完整提交后数据（不出现半成品 items） |
| T-D03-C12 | 并发重复触发唯一约束（同版本/同 item/同 recommendation） | Service 捕获唯一冲突按幂等/状态冲突映射（4xx），不暴露 500；失败事务完全回滚、无部分子行 |

### 11.5 集成测试（T-D03-I）

| 用例 ID | 场景 | 预期 |
|---|---|---|
| T-D03-I1 | 对应 T-D02-I2：同一 M1 修订+JD 分析，切换 M2 active 映射版本（目录新增/规则变化）后生成新 M3 分析 | M1 `content_fingerprint` 不变；M3 `input_fingerprint` 必不同；M3 快照 `mapping` 指向新映射版本/目录快照；旧 M3 历史不变 |
| T-D03-I2 | 对应 T-D02-I3：active 映射版本含 `unmapped` Requirement | M3 快照 `requirements_resolution` 含 `unmapped`；生成 `requirement_unresolved`；不把该 Requirement 计为已匹配技能；Requirement 计数恒等式与 D02 一致 |
| T-D03-I3 | 对应 T-D02-I4：R3 medium 唯一行整行 reject → active `mapped/medium/rejected` | M3 快照 `resolution_status='rejected_only'`、`rejected_candidates[]` 完整保留被驳回行；生成 `requirement_unresolved`；不计有效匹配/能力命中；不删除该 Requirement |
| T-D03-I4 | 对应 T-D02-I6/I7：非异常 R4 部分选择构造 `matched` + 独立 `ambiguous/rejected` 历史（选中 A，未选 B/C） | M3 `requirements_resolution` 为 `matched`、`effective_mappings[]` 仅 A；`rejected_candidates[]` 完整含 B/C 历史；items 仅对 A 生成；B/C 不计能力命中；不因 matched 丢弃历史；`mapped_effective`/有效命中与 D02 口径一致 |
| T-D03-I5 | 对应 T-D02-I8：R4 整行 reject（候选 B、C）→ `ambiguous` | M3 快照 `resolution_status='ambiguous'`、`rejected_candidates[]` 完整含 B/C；生成 `requirement_unresolved`；不生成技能项；计数正确 |
| T-D03-I6 | 对应 T-D02-I5：active 映射确认后目录改名/改分类/改别名/改 description/废弃，读取旧 M3 分析；再尝试新 M3 生成 | 旧 M3 快照/指纹/items 完全不变（只读冻结目录快照，不回查当前目录）；新 M3 生成因当前目录哈希 != active 映射 `catalog_snapshot_hash` → `409 mapping_catalog_stale`，需新映射版本；仅改 description 不触发 stale（B13） |
| T-D03-I7 | 对应 D01 T-F01-N8 / D01 §6.5.3：`user_uploaded` 工程证据 + `verification_status='unknown'` 防御性夹具，用户归属 `true`，等级达标 | M3 `evidence_gap`；`evidence_items[]` 同时含 `referenced_fact_validity='unknown'`/`fact_valid_for_support=false`/`support_limit_reason='unknown_fact_validity'` 与 `user_attribution_qualified=true`/`attribution_basis='user_uploaded'`；两项分别计数/展示；不计充分性；不合并为“不支持/无归属” |
| T-D03-I8 | 对应 D01 §10：M1 修订含 `definite_valid`/`indeterminate`/`open_ended`/`not_comparable`（两种 reason）记录 | M3 快照 `date_context[]` 与 API 完整保留四状态/原因；规则结论不依赖日期；不推断/不补日期；显示口径符合 D04 契约 |
| T-D03-I9 | 画像归档后：既有 confirmed M3 分析读取；新 M3 generate/confirm | 既有分析可读且指纹/快照不变；新写操作 `409 profile_archived`；不修改历史 |
| T-D03-I10 | 规则版本从 `m3-rules-1.0` 升级到新常量（合成配置）后：生成新分析；读取旧 confirmed | 新分析 `input_fingerprint` 不同、items 按新规则；旧 confirmed 保持原规则/原指纹/原 items；不改写历史；旧 draft 确认时 `409 analysis_input_stale` |
| T-D03-I11 | 预览路径：draft 画像修订 + confirmed JD Analysis + active 映射生成 draft；随后修订确认（内容不变）再 confirm；另测修订确认后内容变化/产生新修订 | 首次生成成功为临时预览；输入不变时 confirm 成功；若内容/指纹或修订状态变化 → `409 analysis_input_stale` 或 `analysis_input_not_confirmed`；不把预览当正式 |
| T-D03-I12 | P1 JD Analysis 被新版本 supersede；旧 M3 历史读取；对新分析生成 M3（需新 active 映射） | 旧 M3 历史只读快照可复现；引用旧 analysis 的 draft 确认 → `409 analysis_input_stale`；新分析无 active 映射 → `409 mapping_not_ready`，需先 M2 生成/确认新映射；不跨 analysis 复用旧映射 |
| T-D03-I13 | 对应 D02-R10：active 映射确认后仅修改目录 `description`，再生成 M3 / 读取旧 M3 | 映射版本仍 active 且 `catalog_snapshot_hash` 不变；M3 生成成功（不 stale）；`input_fingerprint` 不含 description、与未修改时相同；历史不变 |
| T-D03-I14 | 集成计数：D02 active 映射 summary 与 M3 `summary.requirement_count`/`matched_requirement_count`/`unresolved_requirement_count`/各 resolution 计数对比 | M3 计数与原样承接的 D02 聚合一致；`matched + unresolved = requirement_count`；`item_counts.requirement_unresolved = unresolved_count`；`item_total`/recommendation 恒等式成立 |
| T-D03-I15 | 对应 D01/M2 全链路：P2 证据被拒绝/过期/未知、context、git_metadata、agent_reported 分别引用并生成 M3 | M3 均不计入有效支持；分别显示 `support_limit_reason` 与两轴字段；`user_uploaded/user_declared` 归属 true 但不显示为系统验证能力；建议为 `provide_supporting_evidence`；不升级来源语义 |

### 11.6 测试覆盖对照（简要）

| 架构要求/用例组 | 覆盖用例 |
|---|---|
| 两轴独立 + `unknown_fact_validity` 并存 | T-D03-P12、N18、N19、B6、B19、I7、I15 |
| 四种日期顺序状态 | T-D03-P13、N20、B7、B20、I8 |
| `input_fingerprint` 输入清单/确定性 | T-D03-P1、P11、B11、B13、B16、B17、N10、N15、N28、N29、I1、I6、I10、I13 |
| D02 未映射/驳回历史/有效映射区分 | T-D03-P7～P10、N21、N28、B8、B9、B18、B23、I2～I6、I14 |
| 快照/历史复现/版本失效 | T-D03-P11、N7～N12、B21、B22、I6、I9、I11、I12 |
| 并发/幂等/锁顺序 | T-D03-C1～C12、N23、N24 |
| 完整正向/反向/边界/集成 | §11.1～§11.5 全部 |

## 12. 假设、未决与设计决策提案

### 12.1 假设（设计前提）

- **A-01**：D02-R1.4 冻结“M2 只对 confirmed JD Analysis 生成映射”；因此 draft JD Analysis 无 active 映射版本，M3 不能绕过 D02 生成预览。M3 的临时预览路径为 `draft` M1 修订 + confirmed JD Analysis + active 映射版本。若架构师希望支持 draft JD Analysis 预览，必须通过 D02/D03 设计变更增加预览映射例外，D03 不擅自引入。
- **A-02**：M3 三表不新增 `owner_id`/`created_by`，归属范围从 `career_profiles.owner_id` 经修订派生；若 D05-G01 认为需要物化 owner 列，须提交设计变更并经架构师批准，不在 D03 默认引入。
- **A-03**：§6.3.1 的阈值表是 `m3-rules-1.0` 的确定性规则选择（由 `requirement_type` + `importance` 派生 1–4 阈值）；如需调整产品阈值，必须升级 `rule_version` 并生成新分析版本，不得改写历史结论。
- **A-04**：M1 `rule_based` 评价规则的内容/版本由 D05-G05 落地（D01 A-04）；D03 只规定 M3 消费优先级（§6.3.2）与“不自动升级/不视为系统验证”；若 D05 变更优先级语义，须回溯评审本设计。
- **A-05**：`m3-rules-1.0` 的差距判定不依赖经历先后；四种日期状态完整保存/展示，未来时间依赖规则必须新 `rule_version` 并按 §6.5 表定义。
- **A-06**：M3 不定义 `content_fingerprint`；`input_fingerprint` 标识输入快照，items/recommendations 由确定性规则生成并由确认时完整性校验（指纹/覆盖/恒等式）保护；若未来需要分析结果内容指纹，须设计变更并升级版本。
- **A-07**：P3.0 不提供导出/物理删除端点；M3 三表纳入 D05-G07 的个人数据治理结论（导出范围/历史保留/受控清除影响分析）；M3 只提供无删除/RESTRICT 外键边界。
- **A-08**：本轮仅设计文档，不对应任何 ORM/Migration/API/前端/测试执行；实现与迁移由 D05 规划、P3.1 单独授权后执行。

### 12.2 剩余未决（供架构师 D03 复审确认，非擅改项）

| 编号 | 未决项 | 当前设计处置 |
|---|---|---|
| U-01 | M3 详情/列表是否默认暴露只读派生 `freshness`（`matches_current_inputs`/`changed_inputs`） | §7.3 定义为可选、非存储、非状态；是否默认暴露与查询参数由 D05 冻结 |
| U-02 | M3 错误码最终名（`analysis_input_stale`、`analysis_input_not_confirmed`、`profile_revision_superseded`、`profile_revision_not_found`、`analysis_integrity_error` 等） | §9.4 为建议名；D05-G04 冻结总表并登记 D04 `errors.codes`；D03 不修改 D04 |
| U-03 | 阈值表（§6.3.1）是否需 PO/产品确认后冻结为 `m3-rules-1.0` | 作为规则版本内容提交架构师/PO 复审；调整走新 `rule_version` |
| U-04 | D05-G01～G07 与 M3 的最终端点/隔离/幂等/错误码实施契约 | 全部保持 OPEN；本文件 §9.6 提供衔接；由 D05 关闭，D03 不标记 CLOSED |
| U-05 | 是否将“M2/M3 严格确定性、无 LLM/嵌入/数值置信度”固化为 `ADR-P3-012` | 当前未修改 ADR；建议架构师/PO 决定是否新增 ADR；本设计遵守无 LLM 边界 |
| U-06 | M3 列表/详情分页、快照大小上限、响应包裹结构 | D05 冻结；不影响 §4～§7 的语义与快照内容 |
| U-07 | 未来是否允许 draft JD Analysis 临时预览（需要 D02 预览映射例外） | 当前按 D02 冻结约束不支持；若需要须独立设计变更，不擅自放宽 |

### 12.3 设计决策提案（供架构师归档/复审参考）

1. 新增 3 张 M3 业务表（`gap_analyses`、`gap_analysis_items`、`gap_recommendations`），不新增第四表/列/索引以外的实体；`gap_analyses` 承担快照+版本状态，items 承担每 Requirement/有效技能结论，recommendations 承担确定性建议。
2. `input_snapshot_json` 自包含规则所需全部输入（M1 不可变引用、P1 requirements+证据引用、M2 消费快照、P2 两轴状态、日期上下文）；历史复现只读快照，不回查当前目录/P2。
3. 结论项五值（`no_gap`/`skill_gap`/`evidence_gap`/`info_unknown`/`requirement_unresolved`）严格区分技能不足、证据不足、信息未知与未解决 Requirement；不产生“未知=0”、不虚构技能差距。
4. `m3-rules-1.0` 阈值表与等级来源优先级、证据充分性判定、建议派生、summary 口径全部确定性、可版本化；无 LLM、无嵌入、无加权分数。
5. M3 不新增 owner 列，owner 由画像派生；全部公开 Schema 禁客户端归属/指纹/规则/映射版本字段；D05-G01 冻结配置与端点矩阵。

## 13. 自检结果（D03 v1.0）

- [x] 仅新增 `docs/p3/P3_M3_GAP_ANALYSIS_DESIGN.md`（本文件）与 `docs/p3/P3_0_D03_REVIEW_SUBMISSION.md`（回执），并新增 `docs/p3/P3_0_TASK_REGISTRY_v1.4.md`（任务登记 v1.4，保留 v1.3 原文件）；未修改 D01/D02/P1/P2 冻结设计、冻结契约、ADR、迁移 `0001`–`0006`、历史版本文件、D04 文件、前端源码/依赖/锁文件。
- [x] 未创建 ORM、Migration `0007`、HTTP API、前端代码或任何检查脚本/依赖；未连接或修改数据库；未执行 Git Add/Commit/Push 或任何 Git 写操作；未启动 D05/P3.1；未自行宣布 D03 PASS 或 P3.0 Design Freeze。
- [x] 未引入 LLM/Embedding/数值置信度/自动能力等级提升；未新增 `system_verified` 评价来源；未把 `agent_reported`/`git_metadata`/`system_verified` 呈现为用户能力证明；未把 `context` 计为支持；两轴字段分别保留。
- [x] 完整承接 D01-R2.3（两轴分离/未知等级不折算 0/四种日期状态/M1 指纹职责）、D02-R1.4（active 消费/目录新鲜度/有效映射与未映射/驳回历史完整/部分选择历史/R10 description 边界）、ADR-P3-003（三实体/版本快照/确认不可变/历史保留）。
- [x] 所有 §11 测试为待实施设计规格，**未执行、未声称通过**；未运行编译/静态检查/自动化测试/PostgreSQL CHECK/ORM/Migration/API；未执行数据库操作。
- [x] 未提交密钥、真实简历、真实工作/面试记录；测试设计仅使用合成数据与 `workbench_test`（未来实施阶段）。
- [x] 未修改 `P3_0_TASK_REGISTRY.md`（v1.3 原文件保留）；新增 v1.4 仅登记本轮授权 D03 与状态，不覆盖历史记录。
- [x] 本文件所有金额/等级/计数/日期均为确定性规则，不含推测性 AI 推荐或真实个人数据。

> 本文件为 P3.0-D03 首版设计交付，等待架构师 D03 复审；不构成 D05/P3.1 或 P3.0 Design Freeze 的授权。