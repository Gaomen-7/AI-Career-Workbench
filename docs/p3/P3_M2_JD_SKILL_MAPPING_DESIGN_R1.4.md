# P3.0-D02 — M2 JD Skill Mapping 设计（含 D02-A Skill Catalog Governance）

- 任务：P3.0-D02（M2 JD Skill Mapping Design）— **R1.4 定向修订稿（DRAFT FOR ARCHITECT D02-R1.4 REVIEW）**
- 修订依据：架构师 2026-12-18 D02-R1.3 复审 FAIL（R17/R19/R20 PASS、R18 部分通过），仅要求 D02-R1.4 定向修订关闭 **D02-R21（P1）**：R18 的 matched + ambiguous/rejected 混合审核历史与跨行完整性约束、状态机冲突；D02-A 已 PASS，不重开；两表模型及已通过的其他架构决定全部保留
- 历史版本（受保护，不覆盖不改名）：R1 `docs/p3/P3_M2_JD_SKILL_MAPPING_DESIGN.md` 与 `docs/p3/P3_0_D02_REVIEW_SUBMISSION.md`；R1.1 `docs/p3/P3_M2_JD_SKILL_MAPPING_DESIGN_R1.1.md` 与 `docs/p3/P3_0_D02_R11_REVIEW_SUBMISSION.md`；R1.2 `docs/p3/P3_M2_JD_SKILL_MAPPING_DESIGN_R1.2.md` 与 `docs/p3/P3_0_D02_R12_REVIEW_SUBMISSION.md`；R1.3 `docs/p3/P3_M2_JD_SKILL_MAPPING_DESIGN_R1.3.md` 与 `docs/p3/P3_0_D02_R13_REVIEW_SUBMISSION.md`
- 修订摘要（R1.4 仅关闭 D02-R21）：① 将 `ambiguous/rejected` 明确定义为**独立的历史审核记录**（非与有效映射互斥的未决占位行），允许与 `mapped` 行共存；② §3.3 跨行完整性允许 mapped + ambiguous/rejected 共存，仍禁止 mapped 与 `unmapped` 占位行或 `ambiguous/needs_review` 未决行混存；③ 定义 R4 技术候选行的**部分选择**状态转换与 API 行为：`select` 选中的技能转为 `mapped/high/manual_selection/approved`，未被选中的原始候选作为独立 `ambiguous/low/rejected` 历史行保留（整行 `reject` 保留全部原始候选）；④ 限制正常可达来源：R2/R3 完整性异常行仍受 R17 门控、永不可进入 active，正常 `ambiguous/rejected` 历史只来自非异常的 R4 技术候选；⑤ 复核 `uq_jd_req_skill_map_set_req_unresolved`（保持不变，语义明确）、21 个 CHECK 元组（不变，元组 #11 已覆盖）、summary 与 `resolution_status` 聚合（不变，仍按优先级）；⑥ T-D02-I6/I7 改为经正常合法状态转换构造，新增部分选择/部分驳回的正向、反向、边界用例。R1.3 已关闭的 R17/R19/R20 与 R1.2 已通过项全部保留
- 子任务：P3.0-D02-A（Skill Catalog Governance，纳入 D02；已 PASS，不重开）
- 日期：2026-12-18
- 阶段：P3.0 Architecture & Design（仅设计文档；**不创建 ORM、Migration 0007、HTTP API 或前端代码**）
- 授权依据：Product Owner 2026-12-18 正式授权启动 P3.0-D02（含 D02-A）；架构师 D02 首轮、R1.1、R1.2 复审 FAIL 并依次要求 R1.1/R1.2/R1.3 定向修订；架构师 2026-12-18 D02-R1.3 复审裁决 **FAIL**（R17 CLOSED、R18 PARTIAL、R19 CLOSED、R20 CLOSED、D02-A PASS），D02-R1.4 REQUIRED，仅关闭 D02-R21；依据 D01-R2.3 PASS、D04-R2.3 PASS、ADR-P3-001 Accepted、Task Registry v1.3 前置依赖满足
- 仓库基线：`7e0a9bc7c82695f4c42f250d9170b1864f54d96c`（main）；数据库基线：P2 Migration `0006`（16 张业务表；P1 已含 7 张 JD 领域表）
- 关联设计：
  - `docs/p3/P3_M1_CAREER_PROFILE_DESIGN_R2.3.md`（D01-R2.3：`skill_catalog`、M1 九表、§5.6 作用域原则、§9 指纹职责）
  - `docs/p3/P3_FRONTEND_ZH_CN_I18N_R2.3.md`（D04-R2.3：zh-CN 展示、枚举与错误码目录规则）
  - `docs/p1/P1_DESIGN.md`（P1 JD Intelligence 冻结设计：`jobs`、`job_revisions`、`jd_analyses`、`requirements`、`requirement_evidence`、`idempotency_records`）
  - `docs/adr/ADR-P3-001-reuse-p1-jd-intelligence.md`（Accepted：复用 P1 JD 领域，新增 `jd_requirement_skill_mappings`）
  - `docs/p3/P3_0_TASK_REGISTRY.md`（v1.3，D02/D02-A 范围与 D05-G06 等登记）
- 本文档状态：D02-R1.3 复审 FAIL（R17/R19/R20 正式关闭，R18 部分通过，新增 R21 P1）→ R1.4 REQUIRED（本文件为定向修订稿，待架构师 R1.4 复审）；**不宣布 D02 PASS，不宣布 P3.0 Design Freeze，不启动 D03/D05/P3.1**

---

## 0. 摘要与不可突破边界

### 0.1 设计摘要

1. **D02-A 技能目录治理**：完全继承 D01-R2.3 `skill_catalog` 表结构与 §5.6 作用域原则，**不新增表、不改九表结构、不新增列/状态**；受控种子（`seed`）+ 用户自建（`user_created`）共存；单用户工作区共享目录，无 `owner_id`/`created_by`；`status` 仅 `active`/`deprecated`；**不引入 `pending_review` 目录持久化状态**；用户自建仅可操作 `user_created`，不得覆盖/改名/改分类/废弃 `seed`。
   **统一审核政策（P3.0 唯一流程）**：创建时同步执行字段与全目录冲突校验，校验通过立即以 `status='active'` 落库并可进入 M2 候选；**不提供创建前审核/先审后上架**；事后质量审查不通过时通过 `deprecate` 隔离；任何可选列表/M2 候选/M3 消费均强制 `status='active'`。
2. **D02 映射领域模型**：新增两张 M2 表——`jd_skill_mapping_sets`（映射版本容器，承载版本/状态/指纹/规则与词表版本、**完整历史目录快照 `catalog_snapshot_json`**）与 `jd_requirement_skill_mappings`（Requirement ↔ Skill 关系与审核状态）。**不重建 P1 的 `jobs`/`job_revisions`/`jd_analyses`/`requirements`**，只读引用 P1 冻结实体。
3. **确定性映射**：仅消费 P1 `jd_analyses.status='confirmed'` 的分析；仅从 `skill_catalog.status='active'` 生成候选；按固定优先级（`skill_key` 精确 → 名称/别名原始精确 → 规范化名称/别名 → 技术标签候选）与固定排序执行；同一确认分析 + 同一 active 目录快照 + 同一 `mapping_rule_version` 必须产生逐字节一致的逻辑映射行与输入/目录指纹。
4. **低置信度与人工审核**：规范化唯一命中标记 `medium` 并进入 `needs_review`；多候选冲突/技术标签候选标记 `low`/`ambiguous` 并进入 `needs_review`，需人工批准、驳回或选择一个及以上 active 技能；**R4 技术候选行 `select` 支持部分选择**：选中的 active 技能转为 `mapped/high/manual_selection/approved`，未被选中的原始候选作为**独立历史审核记录** `ambiguous/low/rejected` 保留（不是未决占位、不阻塞确认）；整行 `reject` 保留全部原始候选（R21）；**R5 `unmapped + not_required` 允许在 draft 中通过 `select` 人工补映射**；**确认（confirm→active）前必须清空所有 `needs_review` 行**。**R2/R3 跨技能多候选防御分支产生的 `integrity_anomaly=true` 行属于目录完整性异常而非普通人工审核**：禁止 approve/reject/select 清除，confirm 一律 `409 catalog_integrity_anomaly`，必须先修复目录 token 冲突并重新 generate（R17）。
5. **未映射保留与 M3 未解决语义**：无任何候选的 Requirement 在映射版本中保留一行 `mapping_status='unmapped'`、`skill_id=NULL`、`confidence='none'`、`review_status='not_required'`，不得静默丢弃；`ambiguous/rejected` 是独立的历史审核记录（非未决占位行），可与有效 `mapped` 行共存于同一 Requirement（R21）；active 版本中若某 Requirement 无任何“可消费 mapped 行”（含被人工驳回的 `mapped/medium/rejected`、`ambiguous/rejected`、`unmapped` 或目标技能已废弃），M3 必须将其作为未解决 Requirement 保留并统计，被驳回候选历史不得丢弃；**所有 rejected 行均须以完整行级逻辑记录（含 `mapping_status`、`candidates_json` 完整候选快照、`match_basis_json` 规则依据快照、`reviewed_at`、`review_note`）进入 M3 `rejected_candidates[]`，`ambiguous/rejected` 不得只保留 `skill_id=NULL` 而丢失候选技能（R18）**。
6. **版本与可复现**：映射版本每次生成/确认形成不可变 active 快照；确认时必须在目录治理锁内重算当前 active 目录快照并与 draft 的 `catalog_snapshot_hash` 比对，不一致即 `409 catalog_snapshot_stale`；`mapping_set_id + version + content_fingerprint + mapping_rule_version + taxonomy_version + catalog_snapshot_hash`（及历史快照不可变标识）必须进入 D03 `input_fingerprint` 输入清单。目录/规则变化必须产生新的映射版本，旧版本保留；历史映射消费**只读映射版本内保存的目录快照**，不得用当前 `skill_catalog` 反推历史名称/分类/别名。
7. **禁止 LLM 越界**：M2 映射全程为**确定性规则**，不调用 LLM、不做向量相似度/语义猜测、不生成数值置信度分数、不自动评定用户能力等级；任何未来 LLM 辅助映射须独立 ADR/设计变更，且其输出不得直接作为确定性映射事实写入。

### 0.2 不可突破边界（本设计遵守）

| 边界 | 本设计做法 |
|---|---|
| 不修改 D01 九表结构 | `skill_catalog` 字段/CHECK 全部沿用 D01-R2.3 §5.6；M2 只新增自己的 2 张表 |
| 不新增归属字段 | `skill_catalog` 与 M2 新表均不设 `owner_id`/`created_by`/`created_by_user_id`；P3.0 单用户工作区共享 |
| 目录状态仅 `active`/`deprecated` | `ck_skill_catalog_status` 不变；不引入 `pending_review` 等目录持久化状态；若未来需要中间态，走 D01 设计变更，本文档不提前实现 |
| 未 active 不可消费 | M2 候选生成、M3 消费、可选技能列表全部强制 `skill_catalog.status='active'`；`deprecated` 条目一律排除 |
| 不覆盖 seed | 公开目录服务禁止修改/废弃/恢复 `seed`；seed 仅由内部受控流程维护 |
| 不重建 P1 实体 | 仅新增 `jd_skill_mapping_sets`、`jd_requirement_skill_mappings`；只读引用 `jd_analyses`/`requirements` |
| 不调用 LLM | 规则矩阵纯确定性；无模型调用、无外部 provider、无嵌入向量 |
| 不改代码/迁移/API | 仅设计文档；ORM、Migration 0007、HTTP 实现均留待授权 |

---

## 1. 输入基线与前置约束

### 1.1 P1 JD Intelligence 事实源（只读）

| P1 实体 | 本设计使用字段（只读） | 约束 |
|---|---|---|
| `jobs` | `id`、`status` | 不修改；归档岗位的历史分析仍可读取其历史映射 |
| `job_revisions` | `id`、`job_id`、`version`、`content_hash`、`raw_jd`（仅由 P1 负责） | 映射版本绑定 `job_revision_id`；`content_hash` 进入输入指纹 |
| `jd_analyses` | `id`、`job_revision_id`、`version`、`status`、`origin`、`schema_version`、`taxonomy_version`、`confirmed_at` | **只有 `status='confirmed'` 可生成新映射**；`draft` 不可映射；`superseded` 仅保留历史，不可新生成 |
| `requirements` | `id`、`analysis_id`、`capability_key`、`name`、`category`、`description`、`technologies`、`requirement_type`、`requirement_type_source`、`importance`、`source_type`、`reasoning_summary`、`sort_order`、`created_at` | 只读；映射不按 `requirement_type`/`importance` 过滤（所有已识别技能要求均映射/保留）；`unknowns_json` 中未知项不属于 requirements，不伪造为 Requirement |
| `requirement_evidence` | 不直接用于规则匹配 | 证据仍由 P1 报告展示 |

> P1 `jd_analyses` 的 `taxonomy_version` 为 P1 能力分类版本 `1.0`；`skill_catalog.taxonomy_version` 为技能词表版本 `1.0`。二者语义不同但当前字符串值相同，M2 分别记录为 `analysis_taxonomy_version`（进输入指纹）与 `skill_taxonomy_version`（映射版本字段，对外简称 `taxonomy_version`，与 D01 §5.6 和 ADR-P3-001 对齐），不得混为一列。

### 1.2 D01-R2.3 `skill_catalog` 硬约束（继承，不改表）

- 字段：`id`、`skill_key`（UNIQUE，正则 `^[a-z0-9][a-z0-9_.+-]{0,149}$`、创建后不可变）、`name`（中文显示名，非空）、`description`（可空）、`category`（P1 12 值之一）、`aliases_json`（JSONB 字符串数组，默认 `'[]'`）、`taxonomy_version`（常量 `"1.0"`）、`origin`（`seed`/`user_created`）、`status`（`active`/`deprecated`）、`created_at`/`updated_at`。
- 权限主体：`user_created` 的创建、编辑、废弃、恢复仅通过本文档 §2 定义的目录服务在服务端执行，操作权限主体为当前工作区；无按条目创建者所有权。
- 未 `active` 条目不可被 M2 映射、M3 消费或出现在可选技能列表。

### 1.3 ADR-P3-001 对齐

- 新增关联能力，复用 P1 JD Intelligence 为唯一岗位领域事实源。
- 映射实体 `jd_requirement_skill_mappings` 保留名称并落地；支持一 Requirement 对多 Skill、一 Skill 对多 Requirement。
- 映射来源与依据（`match_method` + `match_basis_json`）、置信度（离散等级 `high`/`medium`/`low`/`none`，**非虚假数值分数**）、Taxonomy Version、人工审核状态（`review_status`）全部显式建模。

---

## 2. D02-A — Skill Catalog Governance（完成顺序第一）

### 2.1 目标与范围

D02-A 负责：受控种子技能目录规范、`user_created` 治理、创建/编辑/废弃/恢复权限与流程、与 `seed` 的同键/同名/别名冲突处理、审核与未 `active` 条目隔离、可选技能列表过滤。**不新增 D01 表结构**。

### 2.2 词表与 `taxonomy_version`

- `taxonomy_version`：`"1.0"`，对应 P1 taxonomy v1 的 12 个 `CapabilityCategory`：`programming`、`llm_application`、`agent_engineering`、`retrieval`、`backend`、`data_engineering`、`infrastructure`、`quality_assurance`、`observability`、`system_design`、`professional`、`other`。
- D02-A **不改变** 12 类枚举；`skill_catalog.category` 必须为上述 12 值之一（D01 `ck_skill_catalog_category`）。
- P3.0 期间 `skill_catalog.taxonomy_version` 固定 `"1.0"`（每行 NOT NULL，非空）。若未来升级词表（新增分类/修改语义），必须：① 新 `taxonomy_version`；② 新映射版本引用新版本；③ 历史映射版本保留旧 `taxonomy_version`；④ 独立设计变更/迁移，不在本轮。
- `skill_key` 命名建议：`<domain>.<capability>`（如 `backend.api_design`、`agent.workflow_design`），符合 D01 正则、全小写可读、一次创建永不变更。D02-A 不强制特定前缀白名单，仅强制正则与唯一性；`seed` 键建议按域分层以稳定匹配 P1 `requirements.capability_key`。

### 2.3 受控种子（`origin='seed'`）设计

1. **维护主体**：仅内部受控种子/导入流程（如 `SeedCatalogService`）维护；**不暴露**公开创建/编辑/废弃/恢复接口给 `seed` 条目；公开 API 触碰 `seed` 返回 `403 seed_skill_immutable`。
2. **种子数据来源**：版本化受控文件（建议 `apps/api/app/domain/skills/seed/skills_seed_v1.json`，实施阶段由 D05 确认路径），结构：
   ```json
   {
     "taxonomy_version": "1.0",
     "seed_version": "1.0",
     "skills": [
       {
         "skill_key": "agent.workflow_design",
         "name": "Agent 工作流设计",
         "description": "设计和构建具备明确状态与控制流的 Agent 工作流",
         "category": "agent_engineering",
         "aliases": ["Agent Workflow Design", "Agent 工作流"]
       }
     ]
   }
   ```
3. **种子导入语义（内部，版本化幂等、整批原子；R11 冻结）**：
   - **导入身份与幂等键（冻结，不跨 seed_version 复用）**：
     - `operation = 'skills.seed_import'`；`idempotency_key = 'seed:{seed_version}'`（例：`seed:1.0`）；`request_hash = seed_package_hash = SHA-256(canonical_json(包对象))`。
     - 包对象规范化：将 `skills` 数组按 `skill_key` 升序排序后对整个对象（`taxonomy_version`、`seed_version`、`skills[*].skill_key/name/description/category/aliases`）做 canonical JSON；`aliases` 顺序纳入内容，改变顺序视为不同包内容。
     - **同一 `seed_version` + 同一 `seed_package_hash`**：命中已有幂等记录 → 直接重放原导入结果（原 status/报告），不重复读取/修改目录，不产生新 `updated_at`。
     - **同一 `seed_version` + 不同 `seed_package_hash`**：视为同版本内容变更/篡改 → 拒绝，返回/记录 `409 idempotency_conflict`（内部 `details.reason='seed_version_conflict'`），不写入任何目录行；必须发布新 `seed_version`。
     - **新 `seed_version`**：使用独立 `idempotency_key='seed:{新版本}'` 与独立的首次导入身份，允许合法升级；仍必须通过完整的导入后全目录冲突检查与整批原子提交。
   - **统一执行顺序（引用 §6.3 唯一规范）**：请求解析/计算 `request_hash` → 幂等预查询（按 `operation='skills.seed_import'` + `idempotency_key='seed:{seed_version}'`）→ 获取目录治理事务级 advisory lock → **锁内复核幂等记录**（同 hash 重放；不同 hash 拒绝）→ 跳过 `jd_analyses`/映射表行锁（种子导入不获取）→ 读取当前完整 `skill_catalog`（全部 origin、全部状态）并构建“应用种子包更新后的完整目录镜像”→ 校验 → 全量写入/更新 + 写 `idempotency_records`（同事务）→ 原子提交。
   - 输入校验：按 `skill_key` 排序逐条校验 `skill_key` 正则与包内唯一、`name` 非空、`category` 12 值、`aliases` 数组类型/长度、`taxonomy_version` 与当前一致；包内自身任何重复 token 直接拒绝。
   - 新键：插入 `origin='seed'`、`status='active'`。
   - 已存在同 `skill_key` 且 `origin='seed'`：按受控种子内容更新 `name`/`description`/`category`/`aliases_json`（允许受控改名/改分类/增删别名），但不改 `id`、`taxonomy_version`（除非词表升级单独变更）、**不改 `status`**、不物理删除。
   - **包内缺席条目的生命周期语义（R20 冻结，不允许静默改变旧目录生命周期）**：种子包 `skills` 数组中**不再出现**某个既有 `seed` 的 `skill_key` 时，仅为“该次导入不对该条目执行更新”——**不代表删除，不代表下架/`deprecate`，也不触发恢复/`active`**；该既有 `seed` 行保持其当前 `status`（`active` 或 `deprecated`）与全部字段、`updated_at` 不变。既有 `deprecated` seed 即使重新出现在 `skills` 数组中，也只更新受控元数据而不自动恢复为 `active`。任何 `seed` 生命周期状态变化（下架或恢复）只能由**显式受控声明/操作**触发（`SeedCatalogService` 的受控 `deprecate`/`restore` 种子流程，不得由“条目缺席/出现”隐式推断），仍须在目录 advisory lock 内执行导入后/变更后全目录复检与整批原子提交；不新增数据库字段。
   - 已存在同 `skill_key` 且 `origin='user_created'`：**导入拒绝并报告冲突**（`catalog_conflict` / 内部报告 `seed_conflict_user_created`），不得把 `user_created` 改写为 `seed` 或静默覆盖。
   - **导入后全目录冲突复检（冻结规则）**：在**同一事务、同一锁内**，对“应用本种子包全部新增与更新后的完整目录（包含全部 `seed` 与 `user_created`、全部 `active` 与 `deprecated` 条目）”重新计算全局 token 命名空间（§2.5：每个条目的 `skill_key` + `normalize_text(name)` + 全部 `normalize_text(alias)` 属于同一条目；不同条目之间 token 集合不得相交）。
     - `seed`（含新增/更新）与现有 `user_created` 的名称或别名规范化冲突 → 整批拒绝回滚；
     - 不同 `seed` 条目之间的名称/别名规范化冲突 → 整批拒绝回滚；
     - `seed` 更新后与 `user_created` 的 `skill_key` 冲突或 `seed` 的 `skill_key` 与 `user_created` 名称/别名规范化值冲突 → 整批拒绝回滚；
     - 同一 `seed` 条目自身 `skill_key`/`name`/别名之间允许内部一致（别名与自身 name/skill_key 规范化相同则按 §2.5 自动剔除）。
   - **失败语义**：任何一项冲突/校验失败均导致整批事务回滚（无部分插入、无部分更新、已有 seed/user_created 行名称/状态/`updated_at` 不变，且不写幂等记录），返回/记录冲突清单（`conflicting_skill_keys`、`existing_skill_ids`、`reason`），不提供“跳过冲突项继续导入”。幂等重放是唯一不重新执行校验的路径。
   - 种子条目的下架/恢复只能由受控种子流程的显式操作（非包内条目缺席）将 `status` 置为 `deprecated`/`active`（R20），同样在目录 advisory lock 内做全目录复检并原子提交（下架不释放 token 命名空间，`deprecated` 仍参与冲突检测）；恢复前必须复检名称/别名冲突。
4. **种子条目运行时只读**：任何 HTTP 目录写接口不得修改/废弃/恢复 `seed` 行；M2 映射只读引用。

### 2.4 `user_created` 治理规则

#### 2.4.1 输入字段与校验

| 字段 | 创建 | 编辑 | 规则 |
|---|---|---|---|
| `skill_key` | 必填 | **不可编辑** | 符合 D01 正则 `^[a-z0-9][a-z0-9_.+-]{0,149}$`；同键全局唯一（含所有 origin/status）；同时作为所属条目 token 参与全局名称/别名冲突命名空间（§2.5），新键不得等于其他条目的规范化 name/alias |
| `name` | 必填 | 可编辑 | 1–200 字符，trim 后非空；不得仅空白；简体中文显示名优先（允许英文技术名） |
| `description` | 可选 | 可编辑 | 可空；≤ 2000 字符 |
| `category` | 必填 | 可编辑 | 必须属于 P1 taxonomy 12 值之一 |
| `aliases` | 可选，默认 `[]` | 可编辑（替换集合） | 数组，≤ 20 项；每项字符串 1–100 字符（trim 后非空）；服务端按 §2.5 规范化、去重（按规范化比较键）；空串/纯空白拒绝 |
| `origin` | 服务端固定 `user_created` | 不可改 | 客户端禁止传入；传入按 `extra=forbid` 拒绝 |
| `status` | 服务端固定 `active` | 仅经废弃/恢复动作改变 | 仅 `active`/`deprecated`；客户端请求体不得直接设置 |
| `taxonomy_version` | 服务端固定 `"1.0"` | 不可改 | 客户端禁止覆盖 |
| `id`、`created_at`、`updated_at` | 服务端生成 | — | 不接受客户端赋值 |

#### 2.4.2 权限矩阵（P3.0 单用户工作区共享，无按条目创建者）

| 操作 | `seed` | `user_created` | 权限主体 / 入口 |
|---|---|---|---|
| 读取/列出（可选技能） | 允许（仅 `active`） | 允许（仅 `active`） | 公共读接口；管理查询可显式返回全部状态（实施由 D05 冻结） |
| 创建 | 内部种子流程 | **允许**（仅同步校验；校验通过即 active） | 目录服务 `POST /api/v1/skills`；服务端写 `origin='user_created'`、`status='active'`；**无创建前审核/待审队列** |
| 编辑 name/description/category/aliases | **拒绝**（内部种子流程除外） | **允许** | `PATCH /api/v1/skills/{skill_id}`（仅 `user_created`） |
| 废弃 `active → deprecated` | **拒绝**（内部种子流程除外） | **允许** | `POST /api/v1/skills/{skill_id}/deprecate` |
| 恢复 `deprecated → active` | **拒绝**（内部种子流程除外） | **允许** | `POST /api/v1/skills/{skill_id}/restore`；前置条件：当前 `deprecated` 且无名称/别名冲突（§2.6） |
| 物理删除 | 禁止 | 禁止 | 任何接口均不提供物理删除 |

> 权限主体说明：P3.0 无账号体系/多用户隔离（ADR-P3-005），当前工作区即权限主体；`user_created` 条目状态变更全部由服务端目录服务在事务中执行。不得把"工作区共享"理解为未来多用户隔离已就绪；无 `owner_id`/`created_by` 列，D02-A 不新增。

#### 2.4.3 生命周期状态机（`skill_catalog.status`）

```mermaid
stateDiagram-v2
    [*] --> active: 创建 user_created（同步校验，立即生效）/ 种子导入 seed
    active --> deprecated: 废弃（仅 user_created 公开接口；seed 内部流程）
    deprecated --> active: 恢复（仅 user_created 公开接口；前置校验；seed 内部流程）
    active --> active: 编辑 name/description/category/aliases（仅 user_created）
    deprecated --> deprecated: 仅可编辑（user_created，仍保持 deprecated）
    note right of deprecated: 无物理删除；无 pending_review 目录状态
```

- 允许的编辑：`user_created` 在 `active` 或 `deprecated` 状态均可编辑元数据（`deprecated` 条目编辑不会使其生效；恢复时再校验冲突）。
- 非法流转：`active → active` 的废弃/恢复重复调用返回 `409 invalid_state_transition`（幂等重放由 `idempotency_records` 处理）；`deprecated` 再次废弃、`active` 恢复同理。
- 无状态：目录不存在 `pending_review`/`draft`/`deleted` 等数据库状态（映射行的 `needs_review` 是另一张表的审核状态，与目录状态无关）。

### 2.5 规范化规则（目录与映射共用，冻结）

服务端统一实现（纯函数，无外部依赖）：

```
normalize_text(s: str) -> str:
  1. Unicode NFKC 规范化
  2. 去除首尾空白（strip）
  3. 内部连续空白折叠为单个 ASCII 空格
  4. 大小写折叠：Python str.casefold()
```

- **存储形态**：
  - `skill_catalog.name`：保存 trim 后原文（不强制小写，保留中文/英文展示形态），但内部冲突比较使用 `normalize_text(name)`。
  - `skill_catalog.aliases_json`：服务端对输入别名逐项 NFKC + trim + 空白折叠（保留大小写展示形态），按 `normalize_text` 比较去重；丢弃与自身 `name` 或 `skill_key` 规范化后相同的别名；按输入顺序保留稳定列表。
  - `skill_key`：仅允许小写字符与 `. + - _`，创建时不做大小写转换（必须已符合正则；大写直接 422 拒绝）。
- **比较键**：所有冲突检测使用 `normalize_text` 结果做全等比较，**不做**模糊匹配、拼音转换、同义词扩展、词干提取、编辑距离或标点剔除（避免误合并；如需同义词请显式登记为别名）。
- **全局 token 命名空间（冻结，R1 统一规则）**：每个目录条目拥有唯一 token 集合
  `tokens(entry) = { entry.skill_key, normalize_text(entry.name) } ∪ { normalize_text(a) | a ∈ entry.aliases_json }`
  （`skill_key` 本身为全小写合法字符，`normalize_text(skill_key) == skill_key`）。比较范围为**整个目录的全部条目**（`origin ∈ {seed, user_created}`、`status ∈ {active, deprecated}`）：
  - 任意两个不同条目的 token 集合不得相交；相交即冲突，不因原始大小写/全半角/空白或 origin/status 差异放行；
  - `skill_key` 还受数据库 UNIQUE 约束（全局唯一，含 deprecated）；
  - 新 `user_created` 必须同时检查：新 `skill_key` 不撞任何已有条目的 `skill_key`/规范化 name/alias；新 name/aliases 不撞任何已有条目的 `skill_key`/规范化 name/alias（**双向对称**）；
  - 编辑/恢复/种子导入同样对“变更后完整目录”应用同一规则；别名与自身 name/skill_key 规范化相同则自动从别名中剔除，不算跨条目冲突。
- **规范化碰撞**：规范化后相同视为同一 token 冲突，不因原始大小写/全半角不同而放行。

### 2.6 冲突处理矩阵（D02-A 必答）

| 场景 | 检测层 | 结果 | 说明/提示 |
|---|---|---|---|
| 新 `user_created` 的 `skill_key` 等于任意已有条目的 `skill_key`（`seed` 或 `user_created`，任何状态） | 唯一约束 + 服务端持锁预检 | `409 catalog_conflict`，`details.reason='skill_key'`，`existing_skill_ids` | `skill_key` 永久唯一，不复用；若已有条目为 `deprecated`，提示恢复而非重复创建 |
| 新 `user_created` 的 `skill_key` 等于已有条目的规范化 `name`/任一别名（对称 token 冲突） | 服务端持锁预检（全局 token 命名空间，§2.5） | 撞 `seed` → `409 catalog_seed_conflict`；撞 `user_created` → `409 catalog_conflict`；`details.reason='name_or_alias'` + `existing_skill_ids` | 新键也须让出既有名称/别名 token；不因冲突字段是 `skill_key` 而放行 |
| 新 `user_created` 的规范化 `name` 或任一别名等于 `seed` 条目的规范化 `name`/别名/`skill_key` | 服务端持锁预检（全局 token 命名空间） | `409 catalog_seed_conflict`，`existing_skill_ids`（seed 条目） | **不得覆盖/并入/改写 seed**；提示选择既有 seed 条目；响应仅返回既有条目引用与展示名 |
| 新 `user_created` 的规范化 `name` 或别名等于另一 `user_created` 条目（任何状态）的规范化 `name`/别名/`skill_key` | 服务端持锁预检（全局 token 命名空间） | `409 catalog_conflict`，`details.reason='name_or_alias'`，`existing_skill_ids` | 若既有条目为 `deprecated`，提示通过恢复接口恢复既有条目（不自动恢复） |
| 内部种子导入（新增/更新）或受控种子下架/恢复操作后完整目录存在任意跨条目 token 冲突（seed↔user_created 名称/别名/key，或 seed↔seed 名称/别名/key） | 同一事务、同一目录 advisory lock 内对导入后完整目录复检 | 整批拒绝并回滚；报告 `catalog_seed_conflict`/`catalog_conflict` 与冲突清单 | **无部分提交**；现有 seed 与 user_created 行完全不变；不得跳过冲突项 |
| Seed v2 的 `skills` 数组缺少某既有 seed 的 `skill_key`（或重新列出 deprecated seed） | Seed 导入对包内条目遍历（R20） | 对缺席条目**无任何操作**：不删除、不 deprecated、不恢复/active，保持当前 status/字段/`updated_at` | 缺席不代表下架；生命周期仅显式受控 `deprecate`/`restore` 操作改变；不新增字段 |
| 同一请求内别名彼此重复（规范化后） | 服务端规范化 | 自动去重（保留首次出现） | 不视为冲突；去重后为空则按空数组 |
| 别名与自身 `name`/`skill_key` 规范化相同 | 服务端规范化 | 自动剔除该别名 | 不视为冲突 |
| 编辑 `user_created` 使 name/alias 与任何其他条目（含 `seed`）冲突 | 服务端持锁预检 | `409 catalog_seed_conflict`（撞 seed）或 `409 catalog_conflict`（撞 user_created） | 原子拒绝，原条目不变 |
| 编辑/废弃/恢复 `seed` 条目 | 服务端 origin 校验 | `403 seed_skill_immutable` | 仅内部种子流程可维护 seed |
| 恢复 `user_created`（`deprecated → active`）时与当前其他条目冲突 | 服务端持锁预检 | `409 catalog_conflict`/`catalog_seed_conflict` | 恢复保持 `deprecated` 不变（原子回滚） |
| 客户端提交 `origin`/`status`/`id`/`owner_id`/`created_by` 等未允许字段 | Pydantic `extra=forbid` | `422 validation_error` | 公开 Schema 不暴露归属字段；禁止客户端伪造 |
| 并发两个请求创建相同 `skill_key` 或规范化同名/别名 | DB UNIQUE/服务端事务锁 | 一个成功；另一个 `409 catalog_conflict`（或串行化后冲突） | 目录治理写事务先取事务级 advisory lock（`pg_advisory_xact_lock(hashtext('skill_catalog_governance'))`）后预检；UNIQUE 约束最终兜底 |

**并发、锁顺序与幂等（目录治理，R1.2 统一引用 §6.3 唯一规范）**：严格执行 §6.3 的 9 步顺序——步骤 1 请求解析与 `Idempotency-Key` 必填校验、`request_hash = SHA-256(canonical{method, operation, path_params, normalized_body})`（不保存原文）；步骤 2 事务开始后按 `(operation, idempotency_key)` 做幂等预查询（同 hash → 重放原 `response_status`/`response_json` 含 201/200；不同 hash → `409 idempotency_conflict`；未命中继续）；步骤 3 获取 `pg_advisory_xact_lock(hashtext('skill_catalog_governance'))`；步骤 4 **在 advisory lock 之后、任何表行锁之前**锁内复核幂等记录（命中按步骤 2 同样重放/冲突）；跳过步骤 5–7（不获取分析/映射锁）；步骤 8 读取当前完整目录（全 origin/全状态）→ 按 §2.5/§2.6 做全局 token 命名空间冲突预检（含种子导入“导入后完整目录”复检）→ 业务校验；步骤 9 执行业务写入并在**同一事务**写入 `idempotency_records`（目录 `operation` 例：`skills:create`、`skills.update:{skill_id}`、`skills.deprecate:{skill_id}`、`skills.restore:{skill_id}`；Seed 导入 `operation='skills.seed_import'`、`idempotency_key='seed:{seed_version}'`；`resource_type='skill'`/`'seed_import'`、`resource_id`、`response_status`、`response_json`）→ 原子提交。
- 业务校验失败/冲突/DB 失败时整事务回滚（不写幂等记录；客户端可用同一 key 重试已修正/相同请求）；成功响应与幂等记录原子提交；UNIQUE `(operation, idempotency_key)` 兜底。该顺序同时避免“创建成功但客户端重试得到 409 catalog_conflict”的伪冲突。

### 2.7 审核语义、未通过条目隔离与“不引入 pending_review”

1. **持久化状态边界**：`skill_catalog.status` 严格只有 `active`/`deprecated`。**本设计不新增 `pending_review`、`draft`、`rejected` 等目录状态/列**，因此当前数据模型下不存在"待审目录条目"这一持久化对象。
2. **P3.0 唯一审核政策（冻结，不允许双轨语义）**：
   - **采用“创建时同步校验 + 创建成功立即 active”**：`POST /api/v1/skills` 在同一事务内完成字段校验、全局 token 冲突校验、权威写入，成功后响应 201 且 `status='active'`；条目自创建成功起即可出现在可选技能列表与 M2 候选生成中。
   - **不提供“创建前审核/先审后上架”流程**：文档、API、服务实现均不得暗示存在草稿态、待审队列、预审后再 active 的第二条路径；无目录 `pending_review` 持久化状态。
   - **后续质量审查为事后流程且不改持久化状态机**：若发现条目质量不合规/误建/重复，只能通过目录服务 `deprecate`（`active → deprecated`）隔离；不存在“审核通过才 active”的步骤；若产品后续要求先审后上架，须提交 D01 设计变更（新增状态/列/CHECK/迁移影响）并由架构师+PO 批准，本轮不预留隐式状态。
3. **审核未通过/不合规条目的隔离机制**：发现用户自建条目不应继续使用（如质量/误建/重复）时，通过目录服务将其置为 `deprecated`；此后：
   - **可选技能列表**（`GET /api/v1/skills` 默认/仅 `status='active'`）不返回该条目；
   - **M2 映射**：新生成的映射版本只从 `status='active'` 目录条目取候选，`deprecated` 条目绝不作为候选；若历史映射行引用该条目，映射版本保持历史只读，原行不变；
   - **M3 消费**：D03/M3 必须只消费 `mapping_set.status='active'` 且 `skill_catalog.status='active'` 的映射行；`deprecated` 条目的映射行不可计入差距分析，D03 必须读取 D02 输出中的 `skill_status`/`consumable` 派生标识或在分析时按 `skill_id` 过滤 `active`。
4. **与 D01 §5.6 的一致性**：D01 规定"未处于 `status='active'` 的条目一律不得被 M2 映射或 M3 使用"；本设计所有查询/生成/消费入口均强制 `status='active'` 过滤，并在测试中覆盖 `deprecated` 排除（`T-D02-A-N*`）。若未来 D01 变更引入 `pending_review`，只需在过滤谓词中继续只放行 `active`，本设计接口与隔离语义保持兼容。

### 2.8 D02-A 错误码（建议名，D05 冻结最终总表）

| HTTP | 错误码 | 场景 |
|---|---|---|
| 403 | `seed_skill_immutable` | 公开接口尝试编辑/废弃/恢复 `seed` 条目 |
| 404 | `skill_not_found` | 目录条目不存在 |
| 409 | `catalog_conflict` | `skill_key` 冲突，或 `user_created` 名称/别名冲突（`details.reason='skill_key'|'name_or_alias'`） |
| 409 | `catalog_seed_conflict` | 与 `seed` 条目同键/同名/别名冲突 |
| 409 | `invalid_state_transition` | 重复废弃、重复恢复、对错误状态调用动作 |
| 409 | `idempotency_conflict` | 同 `Idempotency-Key` 不同 `request_hash`（复用 P1/P3 幂等约定） |
| 422 | `validation_error` | 字段缺失/格式非法/枚举非法/长度越界/未允许字段（`extra=forbid`） |
| 503 | `database_unavailable` | 数据库不可用（沿用平台错误码） |

### 2.9 D02-A API 契约草案（仅草案，D05 最终冻结）

| 方法与路径 | 说明 | 请求要点 | 成功响应要点 |
|---|---|---|---|
| `GET /api/v1/skills` | 可消费/可选技能目录查询 | `status`（默认 `active`；可选 `deprecated` 或 `all` 仅管理查询，实施由 D05 冻结）、`category`、`q`、`origin`；公开可选列表仅返回 `active` | 按 `skill_key` 排序：`id, skill_key, name, description, category, aliases, taxonomy_version, origin, status` |
| `POST /api/v1/skills` | 创建 `user_created` | `Idempotency-Key` 必填；body `{skill_key, name, description?, category, aliases?}`；`extra=forbid` | 201：新条目（`origin='user_created'`、`status='active'`） |
| `PATCH /api/v1/skills/{skill_id}` | 编辑 `user_created` | `Idempotency-Key` 必填；可改 `name/description/category/aliases`；`skill_key` 不可改 | 200：更新后条目 |
| `POST /api/v1/skills/{skill_id}/deprecate` | 废弃 `user_created` | `Idempotency-Key` 必填；无业务 body | 200：`status='deprecated'` |
| `POST /api/v1/skills/{skill_id}/restore` | 恢复 `user_created`（`deprecated → active`） | `Idempotency-Key` 必填；无业务 body | 200：`status='active'` |
| 内部（无 HTTP） | `SeedCatalogService.import_seed(...)` | 版本化种子包；整批事务 | 导入/更新/拒绝报告（内部日志） |

字段错误统一 `{code, message, request_id}`（message 不承载用户原文/敏感数据）；响应体不出现后端英文原句给用户（D04 按码映射中文）。

---

## 3. D02 映射领域模型

### 3.1 实体总览与关系

- 新增 2 张 M2 业务表：`jd_skill_mapping_sets`、`jd_requirement_skill_mappings`；Migration `0007+` 由 D05 规划，本轮不创建。
- P1 只读引用：`jd_analyses(id)`、`job_revisions(id)`、`requirements(id)`；P3 目录只读引用：`skill_catalog(id)`。
- 基数：
  - 1 个 `jd_analyses` → N 个 `jd_skill_mapping_sets`（版本 1..N；至多 1 个 `active`，至多 1 个 `draft`）。
  - 1 个 `jd_skill_mapping_sets` → N 个 `jd_requirement_skill_mappings`。
  - 1 个 `requirements`（同一分析内）→ 0..N 个 `mapped` 映射行（**支持一对多技能**）+ 0..N 条 `rejected` 历史行（`mapped/rejected`、`ambiguous/rejected`）；有效映射行与历史行可共存（R21）。未决/未映射占位行（`unmapped/not_required`、`ambiguous/needs_review`）每 Requirement 至多 1 条，且不得与任何 mapped 行或历史行共存；每个 Requirement 在映射版本中至少保留 1 行（保证未映射保留）。
  - 1 个 `skill_catalog` → N 个 `jd_requirement_skill_mappings`（**一技能对多 Requirement**）；仅 `status='active'` 可被新映射引用。

```mermaid
erDiagram
    JD_ANALYSES ||--o{ JD_SKILL_MAPPING_SETS : "versions"
    JOB_REVISIONS ||--o{ JD_SKILL_MAPPING_SETS : "scope"
    JD_SKILL_MAPPING_SETS ||--o{ JD_REQUIREMENT_SKILL_MAPPINGS : "contains"
    REQUIREMENTS ||--o{ JD_REQUIREMENT_SKILL_MAPPINGS : "referenced"
    SKILL_CATALOG ||--o{ JD_REQUIREMENT_SKILL_MAPPINGS : "target(active only at write/consume)"
```

### 3.2 `jd_skill_mapping_sets`（映射版本容器）

| 字段 | 类型 | 可空 | 默认/来源 | 说明 |
|---|---|---|---|---|
| id | UUID | NOT NULL | 服务端生成 | PK |
| analysis_id | UUID | NOT NULL | FK `jd_analyses.id` RESTRICT | 来源 P1 确认分析（只读引用） |
| job_revision_id | UUID | NOT NULL | FK `job_revisions.id` RESTRICT | 冗余作用域；服务端校验等于 `analysis.job_revision_id` |
| version | INTEGER | NOT NULL | 服务端递增 | 同一 `analysis_id` 内从 1 单调递增；`version > 0` |
| status | VARCHAR(20) | NOT NULL | `'draft'` | `draft` / `active` / `superseded` |
| mapping_rule_version | VARCHAR(30) | NOT NULL | 服务端常量 | 当前 `"m2-rules-1.0"`（非空） |
| taxonomy_version | VARCHAR(30) | NOT NULL | 目录快照 | 技能词表版本 `"1.0"`（非空） |
| catalog_snapshot_hash | CHAR(64) | NOT NULL | 服务端计算 | active 目录语义快照 SHA-256（小写 hex）；定义见 §5.3，不含 `description` |
| catalog_snapshot_json | JSONB | NOT NULL | 服务端计算并固化 | **完整历史目录快照**（`m2.catalog_snapshot.v1`；生成时所用全部 active 条目的 id/skill_key/name/aliases 原文与规范化值/category/origin/taxonomy_version；不含 `description`），用于历史映射与 M3 可复现追溯；确认后不可变；`catalog_snapshot_hash = hash(语义视图(catalog_snapshot_json))` |
| input_fingerprint | CHAR(64) | NOT NULL | 服务端计算 | P1 分析/requirements + 目录快照 + 规则版本指纹 |
| content_fingerprint | CHAR(64) | NOT NULL | 服务端计算 | 本映射版本内容指纹（含全部行逻辑内容；审核/确认时重算校验） |
| requirement_count | INTEGER | NOT NULL | 服务端计算 | 分析内 requirements 总数；`>= 0`；确认前核对行覆盖完整性 |
| created_at / updated_at | TIMESTAMPTZ | NOT NULL | `_utcnow` | 时间戳 |
| confirmed_at | TIMESTAMPTZ | NULL | 确认时写入 | `active` 必非空；`draft` 必为 NULL；`superseded` 若曾确认则保留原确认时间 |

约束与索引：

- `pk_jd_skill_mapping_sets`：PK(id)
- `uq_jd_skill_mapping_sets_analysis_version`：UNIQUE(`analysis_id`, `version`)
- `ck_jd_skill_mapping_sets_version_positive`：`version > 0`
- `ck_jd_skill_mapping_sets_status`：`status IN ('draft','active','superseded')`
- `ck_jd_skill_mapping_sets_requirement_count`：`requirement_count >= 0`
- `ck_jd_skill_mapping_sets_hashes`：`catalog_snapshot_hash ~ '^[0-9a-f]{64}$' AND input_fingerprint ~ '^[0-9a-f]{64}$' AND content_fingerprint ~ '^[0-9a-f]{64}$'`
- `ck_jd_skill_mapping_sets_catalog_snapshot_object`：`jsonb_typeof(catalog_snapshot_json)='object' AND catalog_snapshot_json ? 'schema_version' AND catalog_snapshot_json ? 'skills'`（结构完整性由服务层校验并在确认时与 `catalog_snapshot_hash` 交叉验证）
- `ck_jd_skill_mapping_sets_nonempty_versions`：`length(btrim(mapping_rule_version)) > 0 AND length(btrim(taxonomy_version)) > 0`
- `ck_jd_skill_mapping_sets_active_confirmed`：`status <> 'active' OR confirmed_at IS NOT NULL`
- `uq_jd_skill_mapping_sets_active_per_analysis`：部分唯一索引 UNIQUE(`analysis_id`) WHERE `status='active'`
- `uq_jd_skill_mapping_sets_draft_per_analysis`：部分唯一索引 UNIQUE(`analysis_id`) WHERE `status='draft'`
- `ix_jd_skill_mapping_sets_analysis_status`：(`analysis_id`, `status`)
- `ix_jd_skill_mapping_sets_job_revision`：(`job_revision_id`)

### 3.3 `jd_requirement_skill_mappings`（Requirement ↔ Skill 映射行）

| 字段 | 类型 | 可空 | 默认/来源 | 说明 |
|---|---|---|---|---|
| id | UUID | NOT NULL | 服务端生成 | PK |
| mapping_set_id | UUID | NOT NULL | FK `jd_skill_mapping_sets.id` RESTRICT | 所属映射版本 |
| requirement_id | UUID | NOT NULL | FK `requirements.id` RESTRICT | 被映射的 P1 Requirement |
| skill_id | UUID | NULL | FK `skill_catalog.id` RESTRICT | 目标技能；仅 `mapping_status='mapped'` 非空；必须为 active（写入时校验） |
| mapping_status | VARCHAR(20) | NOT NULL | 规则生成/审核 | `mapped` / `unmapped` / `ambiguous`；`ambiguous` 行在 `needs_review` 时为未决占位，在 `rejected` 时为独立历史审核记录（R21） |
| match_method | VARCHAR(30) | NOT NULL | 规则生成/审核 | `exact_key` / `exact_name` / `exact_alias` / `normalized_name` / `normalized_alias` / `technology_candidate` / `manual_selection` / `none` |
| confidence | VARCHAR(10) | NOT NULL | 规则生成/审核 | `high` / `medium` / `low` / `none`（离散等级，无数值分） |
| review_status | VARCHAR(20) | NOT NULL | 规则生成/审核 | `not_required` / `needs_review` / `approved` / `rejected`；`rejected` 行是终态历史记录，不构成未决占位、不参与消费（R21） |
| taxonomy_version | VARCHAR(30) | NOT NULL | 生成时复制 | 技能词表版本（与所属映射版本一致） |
| mapping_rule_version | VARCHAR(30) | NOT NULL | 生成时复制 | 规则版本（与所属映射版本一致） |
| candidates_json | JSONB | NOT NULL | `'[]'` | 候选快照数组：`ambiguous` 行必为非空数组（`needs_review` 时为全部原始候选；`rejected` 时为该历史行保留的全部被驳回原始候选——整行 `reject` 为当时全部原始候选，R4 部分选择为全部未被选中的原始候选，见 §3.4.2/§4.4/R21）；其余行（`mapped`/`unmapped`）为 `[]`。元素 Schema 与 §3.5 `m2.candidate.v1` **完全一致**：`{skill_id, skill_key, name, matched_field, matched_value, matched_values}`，六字段均必填，按 `(skill_key, id)` 排序；name/alias 命中时 `matched_values` 为单元素数组，technology 命中时保存全部去重升序的规范化技术标签，`matched_value` 为确定展示代表值（R19） |
| match_basis_json | JSONB | NOT NULL | `'{}'` | 规则依据追踪（命中的规则 ID、字段名、规范化值、技能键、原候选/人工审核说明）；禁止写入用户敏感正文/完整 JD |
| review_note | TEXT | NULL | 审核动作 | 人工审核备注（≤ 500 字符，可选；不参与敏感数据回显） |
| reviewed_at | TIMESTAMPTZ | NULL | 审核动作 | 人工审核时间（仅 `approved`/`rejected` 非空） |
| created_at / updated_at | TIMESTAMPTZ | NOT NULL | `_utcnow` | 时间戳 |

约束与索引：

- `pk_jd_requirement_skill_mappings`：PK(id)
- `ck_jd_req_skill_map_status`：`mapping_status IN ('mapped','unmapped','ambiguous')`
- `ck_jd_req_skill_map_method`：`match_method IN ('exact_key','exact_name','exact_alias','normalized_name','normalized_alias','technology_candidate','manual_selection','none')`
- `ck_jd_req_skill_map_confidence`：`confidence IN ('high','medium','low','none')`
- `ck_jd_req_skill_map_review`：`review_status IN ('not_required','needs_review','approved','rejected')`
- `ck_jd_req_skill_map_skill_id_by_status`：
  `(mapping_status='mapped' AND skill_id IS NOT NULL) OR (mapping_status IN ('unmapped','ambiguous') AND skill_id IS NULL)`
- `ck_jd_req_skill_map_unmapped_shape`：
  `mapping_status <> 'unmapped' OR (match_method='none' AND confidence='none' AND review_status='not_required' AND candidates_json = '[]'::jsonb)`
- `ck_jd_req_skill_map_ambiguous_shape`：
  `mapping_status <> 'ambiguous' OR (skill_id IS NULL AND confidence='low' AND review_status IN ('needs_review','rejected') AND jsonb_typeof(candidates_json)='array' AND candidates_json <> '[]'::jsonb)`
- `ck_jd_req_skill_map_mapped_shape`：
  `mapping_status <> 'mapped' OR (skill_id IS NOT NULL AND match_method <> 'none' AND confidence IN ('high','medium') AND review_status IN ('not_required','needs_review','approved','rejected'))`
- `ck_jd_req_skill_map_medium_review`：`mapping_status <> 'mapped' OR confidence <> 'medium' OR review_status IN ('needs_review','approved','rejected')`（`medium` 规范化唯一命中不得直接 `not_required` 自动消费，必须经人工审核）
- `ck_jd_req_skill_map_review_consistency`：
  - `review_status <> 'needs_review' OR mapping_status IN ('mapped','ambiguous')`
  - `review_status <> 'approved' OR mapping_status='mapped'`
  - `mapping_status <> 'mapped' OR confidence <> 'low'`
- **`ck_jd_req_skill_map_rule_tuple`（冻结的 (mapping_status, match_method, confidence, review_status) 允许集合，R1.2 修正为 21 个具体元组）**：**数据库 CHECK 必须完整覆盖下表按枚举展开后的 21 个具体元组；服务层与数据库约束使用同一允许集合；其余组合一律拒绝**（服务层与数据库 CHECK 双重执行；SQL 可用 `((mapping_status, match_method, confidence, review_status)) IN (...)` 列出全部 21 元组，或等价的 OR 展开；分组表仅为可读性展示，不得只实现分组数量）。

  | # | mapping_status | match_method | confidence | review_status | 说明 |
  |---|---|---|---|---|---|
  | 1 | `mapped` | `exact_key` | `high` | `not_required` | R1 |
  | 2 | `mapped` | `exact_name` | `high` | `not_required` | R2 唯一（name） |
  | 3 | `mapped` | `exact_alias` | `high` | `not_required` | R2 唯一（alias） |
  | 4 | `mapped` | `normalized_name` | `medium` | `needs_review` | R3 唯一（待审） |
  | 5 | `mapped` | `normalized_name` | `medium` | `approved` | R3 唯一（审核通过） |
  | 6 | `mapped` | `normalized_name` | `medium` | `rejected` | R3 唯一（审核驳回；保留 `skill_id` 作历史） |
  | 7 | `mapped` | `normalized_alias` | `medium` | `needs_review` / `approved` / `rejected` | 同 4–6，alias 命中（拆为三组合计） |
  | 8 | `mapped` | `manual_selection` | `high` | `approved` | 人工 `select`（含 `unmapped` 补映射、`ambiguous` 选择、medium 替换） |
  | 9 | `unmapped` | `none` | `none` | `not_required` | R5 保留；可通过 `select` 转为组合 8（不会停留为 mapped） |
  | 10 | `ambiguous` | `exact_name`/`exact_alias`/`normalized_name`/`normalized_alias`/`technology_candidate` | `low` | `needs_review` | R2/R3 多候选仅防御性异常、R4 技术候选（待审） |
  | 11 | `ambiguous` | 同 10 | `low` | `rejected` | 人工驳回，保留候选 |

  > 注：表内 11 行为等价分组，按枚举展开共 **21 个具体元组**（`1+1+1+1+1+1+3+1+1+5+5=21`）；数据库 CHECK 与服务层允许集合必须逐项覆盖这 21 个元组，不得遗漏或额外放行。`approved` 仅出现于 `mapped`；`manual_selection` 只能 `high/approved` 且 `skill_id` 非空；`medium` 不得 `not_required`；`ambiguous` 只能 `low` 且 `needs_review`/`rejected`；`unmapped` 只能 `none/not_required`。
- `ck_jd_req_skill_map_candidates_array`：`jsonb_typeof(candidates_json)='array' AND jsonb_typeof(match_basis_json)='object'`
- `ck_jd_req_skill_map_nonempty_versions`：`length(btrim(taxonomy_version)) > 0 AND length(btrim(mapping_rule_version)) > 0`
- `ck_jd_req_skill_map_reviewed_at`：`(review_status IN ('approved','rejected') AND reviewed_at IS NOT NULL) OR (review_status IN ('not_required','needs_review') AND reviewed_at IS NULL)`
- `uq_jd_req_skill_map_set_req_skill`：部分唯一索引 UNIQUE(`mapping_set_id`, `requirement_id`, `skill_id`) WHERE `skill_id IS NOT NULL`（同版本同 Requirement 不可重复映射同一 Skill）
- `uq_jd_req_skill_map_set_req_unresolved`：部分唯一索引 UNIQUE(`mapping_set_id`, `requirement_id`) WHERE `skill_id IS NULL`（**保持不变，R21 复核语义明确**：同版本同 Requirement 至多 1 条 `skill_id IS NULL` 的行——可能是未映射载体 `unmapped/not_required`、未决占位 `ambiguous/needs_review`，或独立历史审核记录 `ambiguous/rejected`；mapped 行 `skill_id` 非空不受此索引约束，因此 `mapped` 行可与 1 条 `ambiguous/rejected` 历史行合法共存，无需新增索引）
- `ix_jd_req_skill_map_set_status`：(`mapping_set_id`, `mapping_status`, `review_status`)
- `ix_jd_req_skill_map_requirement`：(`requirement_id`)
- `ix_jd_req_skill_map_skill`：(`skill_id`)

**跨行完整性（服务层校验，确认时强制；R21 修订）**：对映射版本内每个 `requirements` 行：
- `skill_id IS NULL` 的行每 Requirement 至多 1 条（`uq_jd_req_skill_map_set_req_unresolved`）：按 `(mapping_status, review_status)` 区分语义——`unmapped/not_required` 为未映射载体；`ambiguous/needs_review` 为未决占位（阻塞 confirm）；`ambiguous/rejected` 为**独立历史审核记录**（非未决占位、不阻塞 confirm、不可消费、不可再审核）；
- 若存在 ≥1 条 `mapping_status='mapped'` 行，则该 Requirement **不得**同时存在 `unmapped/not_required` 占位行或 `ambiguous/needs_review` 未决行；**允许**同时存在至多 1 条 `ambiguous/rejected` 历史行（R21：由非异常 R4 部分选择产生，见 §3.4.2）。即 `mapped` 行可与独立历史行共存，但不得与任何未决/未映射占位行混存；
- 若不存在任何 `mapped` 行，则该 Requirement 必须恰有 1 条未解决载体行，且只能是 `unmapped/not_required`、`ambiguous/needs_review` 或 `ambiguous/rejected` 之一（整行 `reject` 后的 `ambiguous/rejected` 作为唯一未解决载体，归 `resolution_status='ambiguous'`）；
- 所有行 `requirement_id` 必须属于 `analysis_id` 对应的 requirements；`mapping_set.analysis_id` 的 `job_revision_id` 必须与 `job_revision_id` 一致；所有 `mapping_set.requirement_count` 等于该分析 requirements 总数；
- 确认时必须先通过目录快照一致性校验（§5.5）：若目录相对 draft 生成时发生变化（包括 mapped 目标被废弃、目录新增条目等）→ `409 catalog_snapshot_stale`，要求重新生成；快照一致前提下所有 `mapped` 行目标必须为 `active`（若不一致视为完整性异常 → `422 mapping_integrity_error`）。

### 3.4 状态机

#### 3.4.1 映射版本状态机

```mermaid
stateDiagram-v2
    [*] --> draft: generate（仅 confirmed 分析）
    draft --> draft: review row（approve/reject/select）
    draft --> draft: 重新 generate（旧 draft → superseded，新建下一 version）
    draft --> superseded: 被新 draft 取代（confirmed_at 保持 NULL）
    draft --> active: confirm（无 needs_review；无 integrity_anomaly；校验完整性/active 技能；写 confirmed_at）
    active --> superseded: 同一分析确认新 active 版本时
    active --> active: 只读（不可编辑）
    note right of active: active 对 M3 可消费；历史版本永久保留
```

- `draft`：可生成、可审核；**不可被 M3 消费**；`catalog_snapshot_json`/`catalog_snapshot_hash`/`input_fingerprint` 固定在生成时点，目录之后变化不会修改 draft，但会导致 confirm 过期拒绝（§5.5）。
- `active`：确认后不可变（含 `catalog_snapshot_json`、行、指纹）；M3 唯一可消费状态；同一 `analysis_id` 至多一个。
- `superseded`：被新版本取代；只读保留；不可消费、不可再确认、不可审核。
- 不允许 `active → draft`、`superseded → active/draft`；不存在物理删除。
- 生成新版本（`generate`）时：严格按 §6.3 唯一 9 步顺序（请求解析/request_hash → 幂等预查询 → advisory 目录锁 → 锁内复核幂等 → `jd_analyses` 行锁 → `mapping_sets` 行锁 → `mapping_rows` 行锁 → 校验 → 写入并原子提交）→ 校验分析 `confirmed` → 锁内读取 active 目录并生成/固化 `catalog_snapshot_json` 与 `catalog_snapshot_hash` → 若存在旧 `draft` 将其置 `superseded` → 计算下一 `version = COALESCE(MAX(version),0)+1` → 写新 `draft`（含行与快照）。若存在旧 `active`，**保持 active 不动**直到新版本 confirm。
- **并发安全（R6）**：`generate`/`review`/`confirm` 对同一 `analysis_id` 全部先取 `jd_analyses` 行锁，再取该分析映射版本锁（按 `version ASC`）与行锁；确认时锁内复核 set 仍为 `draft`，并在**同一事务**完成“旧 active → superseded + 当前 draft → active”。`generate` 若在 `confirm` 之后取得锁，会话看到原 draft 已 `active`，不会把刚确认的 active 再次 supersede，而是保留该 active 并新建下一 draft；任何合法串行顺序结果只能是：旧 active 保持且新 draft 待确认，或旧 active → superseded 且新 draft → active；**绝不出现两个 active，也绝不意外清空 active**。

#### 3.4.2 映射行审核状态机（仅所属映射版本为 `draft` 时可操作）

```mermaid
stateDiagram-v2
    [*] --> not_required: 规则自动 high 命中（mapped/high）
    [*] --> needs_review: 规则 medium 唯一（mapped/medium）或 R4 low 多候选（ambiguous/low）
    [*] --> not_required: 无候选（unmapped/none/not_required）
    needs_review --> approved: approve（mapped/medium 保留技能）
    needs_review --> rejected: reject（mapped/medium 标记不采用，保留 skill_id）
    needs_review --> approved: select（选中技能→mapped/high/manual_selection/approved）
    needs_review --> rejected: reject（ambiguous 整行驳回→ambiguous/low/rejected，保留全部原始候选）
    needs_review --> rejected: select 部分选择（未选中原始候选→新增独立 ambiguous/low/rejected 历史行）
    not_required --> approved: select/manual_map（仅 unmapped 行可执行；选择一个及以上 active 技能；mapped/high/manual_selection）
    rejected --> [*]: 终态（确认后保留历史；不参与消费）
    approved --> [*]: 终态（可消费——mapped 且目标技能 active 且映射版本 active）
    not_required --> [*]: 确认后终态（unmapped 保留为未映射，不参与消费）
    note right of needs_review: integrity_anomaly=true 行不属于普通人工审核；approve/reject/select 均 409 catalog_integrity_anomaly（R17）
```

> 上图中 R4 `ambiguous/low/needs_review` 的 `select` 在一次请求内可同时产生 mapped 行与未选中候选的 `ambiguous/rejected` 历史行（部分选择，R21，详见下方规则）；整行 `reject` 只产生 1 条保留全部原始候选的 `ambiguous/rejected` 行，不产生 mapped 行。

- `mapped + not_required`（high 精确命中）与 `unmapped + not_required` 无需人工操作即可确认。
- `needs_review` 行必须全部处理（批准/驳回/选择技能）后才能确认映射版本；确认时仍有 `needs_review` → `422 mapping_review_incomplete`。
- **完整性异常门控（R17 冻结，不可通过人工审核绕过）**：凡 `match_basis_json.integrity_anomaly === true`（且 R2/R3 `result="multiple"`；两者必须同时成立，服务层 Schema 校验）的映射行，属于**目录完整性异常行**，不属于普通人工审核对象：
  - 对其调用 `approve` / `reject` / `select`（或任何审核动作）一律返回 **`409 catalog_integrity_anomaly`**，不改变行状态、`review_status`、`reviewed_at`、`review_note`、`match_basis_json`、`candidates_json` 或 `content_fingerprint`；不得通过任何审核动作清除 `integrity_anomaly` 标记或把异常行转为 `approved`/`rejected`/`mapped`。
  - **containment（整份 draft 不可确认）**：只要 draft 中存在任一完整性异常行，无论是否仍有 `needs_review`、无论人工之后如何编辑，`confirm` 必须在领域校验阶段优先返回 **`409 catalog_integrity_anomaly`**（检测谓词见 §5.5 / §6.1；不得被 `mapping_review_incomplete` 等其他错误掩盖或放行）；不得置 `active`、不得 supersede 旧 active。
  - **唯一恢复路径**：先修复目录 token 冲突（移除/改名冲突技能或按 §2 修复目录完整性，使 active 目录恢复全局 token 唯一不变量），随后对该 confirmed 分析**重新 `generate`**（新 `version`，新健康目录快照与正常 R2/R3 结果）；旧异常 draft 由新 generate 置 `superseded`，**永不允许 confirm**。不得在旧异常 draft 上“先人工选一个技能再确认”。
  - 正常 R4 多技术标签候选（无 `integrity_anomaly`）仍按普通 `needs_review` 行处理，可 approve/reject/select，不受本门控影响。
- **R3：人工补映射路径（冻结）**：`unmapped + not_required` 行保持 R5 初始形态（不自动改成 `needs_review`，不阻塞 confirm）；在 draft 阶段允许对该行调用 `POST .../rows/{row_id}/review` 且 `action='select'`（等价语义名 `manual_map`，API 统一使用 `action='select'`）：
  - 仅允许 `action='select'`；对 `unmapped` 行调用 `approve`/`reject` → `409 invalid_state_transition`；
  - `skill_ids` 非空、去重、全部存在且 `status='active'`（否则 `404 skill_not_found` / `422 skill_deprecated` / `422 validation_error`）；
  - 占位行更新为第一条 `mapped/high/manual_selection/approved` 行，其余所选技能插入为同形态 mapped 行（同版本同需求多技能，受 `uq_jd_req_skill_map_set_req_skill` 约束）；`match_basis_json` 保留原 R5 规则标识与人工选择信息；覆盖后不留 `unmapped` 占位行；重算 `content_fingerprint`；
  - 该路径同样支持“多选”；若不执行补映射，确认后仍保留 `unmapped`（符合原产品语义）。
- `select` 规则（其余待审行）：目标 `skill_id`s 必须非空、去重后全部存在且 `status='active'`（否则 `404 skill_not_found` / `422 skill_deprecated` / `422 validation_error`）；可多选（支持一 Requirement 多 Skill）；对 `mapped+medium` 选择即替换其技能（原 `skill_id` 行更新或按唯一约束替换为 `mapped/high/manual_selection/approved`，`MANUAL.original` 记录原 R3 `mapped/medium/normalized_*` 状态与规则、`candidates_snapshot=[]`）。
- **R4 `ambiguous/low/needs_review` 技术候选行的 `select` = 部分选择（R21 冻结）**：仅适用于**非**完整性异常的普通 R4 行（`match_method='technology_candidate'` 且 `match_basis_json` 无 `integrity_anomaly:true`；R2/R3 `result="multiple"` 的异常行受 R17 门控，`select` 一律 `409 catalog_integrity_anomaly`，不得选择/不得进入 active）。设原始候选集合 `C` 为该行 `candidates_json` 的全部 `m2.candidate.v1` 元素（按原 `(skill_key, skill_id)` 排序），本次选择集合 `S` 为去重后的 `skill_ids`（可多选；不要求 `S⊆C`，人工可改选任意其他 active 技能），未被选中的原始候选集合 `U = C \ S`（保留 `C` 中的原始顺序/快照）：
  1. **选中技能转为有效 mapped 行**：`S` 中每个技能各得到一条 `mapped/high/manual_selection/approved` 行（同版本同需求多技能，受 `uq_jd_req_skill_map_set_req_skill` 约束）；实现上原 `ambiguous` 占位行更新为 `S` 中首个（按 `skill_id` 升序）技能的 mapped 行，其余 `S` 插入为同形态 mapped 行（与 R5 人工补映射一致）。每条 mapped 行的 `candidates_json=[]`，`match_basis_json` 为 §3.5 `m2.match_basis.v1` 人工选择 `MANUAL`：`original` 记录被替换的 `ambiguous/technology_candidate/low/R4` 与**替换前完整原始 `candidates_json`（集合 `C` 全部候选）** 作为 `candidates_snapshot`；`selected.skill_ids` 为 `S`（按 `skill_id` 升序），`selected.requirement_id` 为稳定逻辑标识（非行 UUID）；全部写同一 `reviewed_at` 与同一 `review_note`（可空）。
  2. **未被选中的原始候选 `U` 作为独立历史行保留**：仅当 `U` 非空时，另插入**恰一条** `ambiguous/low/rejected` 历史行：`skill_id=NULL`、`mapping_status='ambiguous'`、`match_method='technology_candidate'`、`confidence='low'`、`review_status='rejected'`、`taxonomy_version`/`mapping_rule_version` 与原行一致；`candidates_json` 为 `U` 的全部原始元素（完整 `m2.candidate.v1` 六字段原样保留，按原 `(skill_key, skill_id)` 顺序，不含已选中的 `S`）；`match_basis_json` 原样保留原 R4 行的完整规则依据快照（`rule_id='R4'`、原 `input` 与全部 `matches`，不改写）；`reviewed_at` 为本次审核时间、`review_note` 为同一备注。该行是**独立历史审核记录**（非未决占位）：不阻塞 confirm、不参与有效映射、不可再审核；与同一 Requirement 的 mapped 行共存合法（§3.3 跨行完整性）。
  3. **若 `U` 为空**（原始候选全部被选中）：不插入 `ambiguous/rejected` 历史行，原占位行完全被 mapped 行替代；完整原始候选快照仍保留在每条 mapped 行 `match_basis_json.original.candidates_snapshot` 中。
  4. 原占位行更新后 `skill_id` 非空，仅当插入 `U` 历史行时才存在 1 条 `skill_id IS NULL` 行；`uq_jd_req_skill_map_set_req_unresolved` 保证每 Requirement 至多 1 条历史/占位空技能行，无需新增索引、列或 CHECK 元组。上述更新/插入与 `content_fingerprint` 重算在同一事务、同一 §6.3 锁顺序内原子完成；任一所选技能非法则整笔回滚（原 `ambiguous/needs_review` 行、候选快照、指纹均不变，不写幂等成功记录）。
  5. 行级计数：`row_counts.mapped_effective` 计入 `S` 的各行，`row_counts.rejected_rows` 计入 `U` 历史行，`row_counts.ambiguous_rows` 也计入该 `mapping_status='ambiguous'` 历史行；Requirement 级 `resolution_status` 仍按 §4.4 优先级聚合（存在有效 mapped 行 → `matched`，历史行不使该 Requirement 变为未解决，见 §4.4）。
- `reject` 对 `mapped+medium`：保留 `skill_id` 与 `mapping_status='mapped'`、`confidence='medium'`、`review_status='rejected'`、`reviewed_at`；**不可消费**，但该行作为被驳回历史保留在 active 版本中，M3 必须见其历史并按 §4.4 归为未解决 Requirement。
- `reject` 对 `ambiguous`（仅限**非**完整性异常的普通 R4 技术候选行；`integrity_anomaly=true` 行禁止 reject，见 R17 门控）：整行转为 `ambiguous/low`、`skill_id=NULL`、`review_status='rejected'`，**完整保留当时全部原始候选快照 `candidates_json`（集合 `C`，非空、六字段齐全）与完整原 R4 `match_basis_json`**，写 `reviewed_at`/`review_note`，不可消费。整行 reject 不产生 mapped 行也不另插历史行；该行成为该 Requirement 的唯一未解决载体，归 `resolution_status='ambiguous'`。
- R4 部分选择/整行驳回后：若存在有效 mapped 行，即使同时保留 `ambiguous/rejected` 历史行，该 Requirement 也归 `matched`（历史行仅计入行级 `rejected_rows`/`ambiguous_rows`，不计入 `unresolved_count`；`matched_count + unresolved_count = requirement_count` 恒等式不变）；若整行 reject 或被驳回的 `mapped/medium` 无有效 mapped 行，则按 §4.4 归未解决。R5 `unmapped` 人工补映射后不留 `unmapped` 占位行，也不产生历史行（原候选为空）；若不执行 select，则确认后保留 `unmapped`。

### 3.5 `candidates_json` 与 `match_basis_json` 规则 Schema（R1.2 冻结）

**`candidates_json` 元素（`m2.candidate.v1`，数组元素统一为 object，按 `(skill_key, skill_id)` 升序）**：

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `skill_id` | UUID string | 是 | active 技能 ID |
| `skill_key` | string | 是 | 技能键（排序主键） |
| `name` | string | 是 | 快照中的技能展示名 |
| `matched_field` | enum | 是 | `name` / `alias` / `technology`（R4 固定 `technology`） |
| `matched_value` | string | 是 | name/alias 命中时为命中的展示值（strip 后原文）；technology 命中时为字典序最小的规范化技术标签 |
| `matched_values` | string[] | 是 | 全部命中值：name/alias 为单元素数组；technology 为去重后升序的规范化技术标签数组（非空） |

- `candidates_json` 仅用于 `ambiguous` 行（非空）与审核追溯；`mapped`/`unmapped` 行为 `[]`。其内容按行状态确定：`ambiguous/needs_review` 与整行 `reject` 后的 `ambiguous/rejected` 为当时全部原始候选；R4 部分选择产生的 `ambiguous/rejected` 历史行为全部未被选中的原始候选（`C \ S`，非空、按原排序）；已选中的原始候选不进入历史行 `candidates_json`，其完整原始候选集合 `C` 保留在该 mapped 行的 `MANUAL.original.candidates_snapshot` 中（R21）。禁止写入 `requirement.description`、`raw_jd`、用户隐私文本。**§3.3 表字段说明与本 Schema 是同一份契约（R19）**：六字段 `skill_id`、`skill_key`、`name`、`matched_field`、`matched_value`、`matched_values` 全部必填；`name`/`alias` 命中时 `matched_values=[matched_value]`（单元素数组）；`technology` 命中时 `matched_values` 为全部去重升序的规范化技术标签数组（非空），`matched_value` 固定取其中字典序最小者作为展示代表值。ORM/Pydantic/数据库校验必须使用同一元素模型，不得出现缺 `matched_values` 的第二套理解。

**`match_basis_json` 固定结构（`schema_version:"m2.match_basis.v1"`）**：

| 来源 | 固定键与值 | 说明 |
|---|---|---|
| R1 `exact_key` | `{schema_version, rule_id:"R1", result:"unique", input:{capability_key_normalized}, matched:{skill_id, skill_key}}` | `capability_key_normalized = capability_key.strip().lower()` |
| R2 唯一/多命中（多命中仅防御性异常可达，见 §4.2/R12） | `{schema_version, rule_id:"R2", result:"unique"|"multiple", input:{name_raw}, matches:[{skill_id, skill_key, matched_field:"name"|"alias", matched_value}], integrity_anomaly?:true}` | `matches` 按 `(skill_key, skill_id)` 排序；`name_raw = requirement.name.strip()`；`unique` 时 `matches` 长度 1 且不得有 `integrity_anomaly`；`multiple` 时**必须**有 `integrity_anomaly:true` 且仅由目录完整性异常/历史脏数据触发；`match_method` 取 name 优先于 alias |
| R3 唯一/多命中（多命中仅防御性异常可达，见 §4.2/R12） | `{schema_version, rule_id:"R3", result:"unique"|"multiple", input:{name_normalized}, matches:[{skill_id, skill_key, matched_field:"name"|"alias", matched_value_normalized}], integrity_anomaly?:true}` | `name_normalized = normalize_text(requirement.name)`；`matches` 排序同上；`unique` 时长度 1 且无 `integrity_anomaly`；`multiple` 时必须 `integrity_anomaly:true`；`match_method` 取 name 优先于 alias |
| R4 候选 | `{schema_version, rule_id:"R4", result:"candidate", input:{technologies_normalized:[...]}, matches:[{skill_id, skill_key, matched_field:"technology", matched_values:[...]}]}` | `technologies_normalized` 去重升序；`matches` 每技能一条、按 `(skill_key, skill_id)` 排序；`matched_values` 去重升序；R4 多候选可由多个不同 technology 标签分别命中不同技能正常产生 |
| R5 无候选 | `{schema_version, rule_id:"R5", reason:"no_active_candidate"}` | 固定对象 |
| 人工选择 `manual_selection` | `{schema_version, rule_id:"MANUAL", action:"select", original:{mapping_status, match_method, confidence, rule_id, candidates_snapshot}, selected:{skill_ids:[...], requirement_id}}` | `selected.skill_ids` 按 `skill_id` 升序（R21 部分选择时为本次选中集合 `S` 全部）；`selected.requirement_id` 为稳定逻辑标识（**不得使用行 UUID / `source_row_id` 等随机标识**，R15）；`original` 记录被替换行（R5、R4 ambiguous 或 mapped/medium）的规则与候选快照：`original.mapping_status/match_method/confidence/rule_id` 为替换前原行值，`original.candidates_snapshot` 为替换前该行 `candidates_json` 的完整副本（R5 与 mapped/medium 为 `[]`；R4 ambiguous 为全部原始候选 `C` 的完整 `m2.candidate.v1` 数组，即使部分选择也不得裁掉已选中候选，R21）；不含 `description`/`raw_jd` |

- `approve`/`reject` 不改写原规则生成的 `match_basis_json`；审核人、时间、备注由 `reviewed_at`/`review_note` 记录。R21：整行 `reject` 的 `ambiguous/rejected` 行与部分选择产生的 `ambiguous/rejected` 历史行均原样保留原 R4 `match_basis_json`（原 `input` 与全部 `matches` 不裁剪）；`select` 转换的 mapped 行按上表写入 `MANUAL`，被替换行的原候选集合完整保存在 `original.candidates_snapshot`。
- 服务层对 `match_basis_json` 做严格键集合校验（禁止额外字段；`integrity_anomaly` 仅允许在 R2/R3 `result="multiple"` 时取 `true`），并在生成/审核/确认时重算 `content_fingerprint` 覆盖其 canonical JSON。
- **禁止行 UUID 进入任何指纹输入（R15）**：`match_basis_json`、`candidates_json` 与 `content_fingerprint` 均不得包含映射行 `id`、`source_row_id` 或任何随机生成标识；人工选择仅记录 `requirement_id` 与所选 active `skill_ids`。

---

## 4. Requirement → Skill 映射规则矩阵（确定性）

### 4.1 输入筛选（强制）

1. 仅允许 `jd_analyses.status='confirmed'` 的分析生成映射；`draft` → `409 analysis_not_confirmed`；`superseded` → `409 analysis_superseded`；不存在 → `404 analysis_not_found`。
2. 分析内全部 `requirements` 都是映射对象（包括 `source_type='inferred'`、`requirement_type='unspecified'` 等），**不**按 `requirement_type`/`importance`/`source_type` 过滤；`unknowns_json` 不是 Requirement，不生成行。
3. 目录候选集：`skill_catalog.status='active'` 的全部条目；`deprecated` 条目不进入任何匹配阶段（即使名称完全一致）。
4. 规则版本固定为服务端常量 `mapping_rule_version`（当前 `m2-rules-1.0`）；不接受客户端指定/覆盖规则版本或注入候选。
5. 全程零 LLM、零嵌入/相似度、零网络调用；所有匹配只基于字符串规范化全等与数组精确比较。
6. **目录完整性前提（R12/R17）**：正常写入路径（公开目录 API + 受控 Seed 导入）强制 §2.5 全局 token 命名空间不变量，因此健康目录中**不同技能的 `skill_key`/规范化 name/规范化 alias 两两不相交**；正常业务路径永远不能产生 R2/R3 的跨技能多命中。若运行时仍检测到跨条目 token 交集（仅可能来自历史脏数据、外部 import 异常或绕过目录服务的直接数据库写入），generate 必须按 §4.2 的**防御性异常分支**处理并标记 `integrity_anomaly:true`，不得静默任选一个技能，且不得把该异常当作正常可复现业务路径。**此类异常行及所在 draft 受 R17 门控**：禁止任何人工审核动作清除异常、禁止 confirm（`409 catalog_integrity_anomaly`）；只能修复目录冲突后重新 generate。

### 4.2 单 Requirement 匹配算法（固定优先级，命中即停）

对每个 Requirement 按固定顺序执行；`norm()` 为 §2.5 的 `normalize_text`。候选收集均按 `skill_key` 升序（再 `id` 升序）稳定排序。

| 规则 ID | 匹配方式 | 输入 | 命中条件 | 唯一命中结果 | 多命中结果 | 零命中 |
|---|---|---|---|---|---|---|
| **R1** | `exact_key` | `requirement.capability_key.strip().lower()` | 存在 active `skill.skill_key` 与规范化后的 capability_key **完全相等** | `mapped` / `exact_key` / `high` / `not_required` | 不可能（`skill_key` 全局唯一） | 进入 R2 |
| **R2** | `exact_name` 或 `exact_alias` | `requirement.name.strip()` | active skill 的 `name.strip()` 或任一 `alias`（存储规范化前的展示形态 `strip()` 后）与之**逐字符完全相等**（区分大小写/全半角） | 若仅 1 个技能命中：`mapped` / `exact_name`（name 命中优先于 alias）或 `exact_alias` / `high` / `not_required` | **仅防御性异常可达（R12，正常写入路径不可达）**：仅历史脏数据/外部导入异常/目录完整性被破坏时出现跨技能多命中 → `ambiguous` / `low` / `needs_review`，`candidates_json` 记录全部命中技能与命中字段（`name`/`alias`），`match_basis_json.result="multiple"` 且必须写 `integrity_anomaly:true`，`match_method` 取命中的最高优先级字段（name 优先），不得自动任选 | 进入 R3 |
| **R3** | `normalized_name` 或 `normalized_alias` | `norm(requirement.name)` | active skill 的 `norm(name)` 或 `norm(alias)` 与之完全相等 | 若仅 1 个技能命中：`mapped` / `normalized_name`（name 命中优先）或 `normalized_alias` / `medium` / `needs_review` | **仅防御性异常可达（R12，正常写入路径不可达）**：同 R2，`ambiguous` / `low` / `needs_review` + `match_basis_json.result="multiple"` + `integrity_anomaly:true`，`candidates_json` 记录全部命中技能与字段（`name`/`alias`） | 进入 R4 |
| **R4** | `technology_candidate` | `requirement.technologies` 数组逐项 `norm()` | 任一非空技术标签与 active skill 的 `norm(skill_key)`、`norm(name)` 或 `norm(alias)` 完全相等 | 所有命中技能去重后按 `skill_key` 排序，**不自动映射**，统一生成 `ambiguous` / `technology_candidate` / `low` / `needs_review`，`candidates_json` 记录全部命中技能与对应技术标签（matched_field=`technology`） | 同左（多候选仍 `ambiguous/low`） | 进入 R5 |
| **R5** | `none` | — | 无任何候选 | `unmapped` / `none` / `none` / `not_required`，`skill_id=NULL`，`candidates_json=[]`，`match_basis_json = {"schema_version":"m2.match_basis.v1","rule_id":"R5","reason":"no_active_candidate"}` | 不可能 | — |

说明：

- **R1/R2 优先于 R3**：避免已有精确键/名称命中的能力被规范化误伤；R3 只在无精确命中时兜底。
- **R2 名称与别名同分命中（防御分支，R12）**：健康目录下因全局 token 唯一性（§2.5）不可能发生；若历史脏数据/外部导入异常使 requirement.name 精确等于两个不同技能的 name/alias，则走防御分支 → `ambiguous/low/needs_review` + `integrity_anomaly:true`，不猜测优先级，不自动挑一个；正常 API/Seed 写入必须拒绝构造此状态。
- **R3 同技能多处命中**：同一技能既有 name 命中又有 alias 命中，去重为 1 个候选；`matched_field` 记录 `name`（优先）或 `alias`。
- **R3 跨技能多命中（防御分支，R12）**：健康目录下因全局 token 唯一性不可能发生；若历史脏数据/外部导入异常导致不同技能规范化同名/别名命中同一 requirement.name，则走防御分支 → `ambiguous/low/needs_review` + `integrity_anomaly:true`；测试须用直接数据库/受控故障注入夹具构造（见 T-D02-N2/N3），不得经由公开 API 或 Seed 导入构造。
- **R4 仅生成候选**：技术标签匹配易误判（如 `Python` 可能对应多个技能），因此**永不自动 `mapped`**；必须经人工审核 `select` 或 `reject`；`select` 支持部分选择（选中技能→`mapped/high/manual_selection/approved`，未选中原始候选→独立 `ambiguous/low/rejected` 历史行；选中全部候选则无历史行；整行 `reject` 保留全部原始候选，R21，详见 §3.4.2）。若技术标签为空数组/全空串/无匹配，直接 R5。**注意 R4 多候选是正常可达路径**：Requirement 的 technologies 含多个不同技术标签，分别命中不同技能的 token（单一标签因全局唯一性最多命中一个技能），因此仍可正常生成多候选 `ambiguous/low/needs_review`。
- **无模糊匹配**：不做编辑距离、前缀/子串匹配、拼音/同义词/LLM 语义匹配；如需扩展别名，只能由目录治理显式新增别名（seed 或 user_created），并通过新映射版本生效。
- **置信度不是分数**：`confidence` 仅表示规则确定性等级（`high`/`medium`/`low`/`none`），不生成百分比/概率/排序分，符合 P1 BR-08 精神。

### 4.3 每条 Requirement 的产物形态

| 规则结果 | mapping_status | skill_id | match_method | confidence | review_status | 是否可确认 | 是否可消费（active 后） |
|---|---|---|---|---|---|---|---|
| R1 命中 | `mapped` | 技能 ID | `exact_key` | `high` | `not_required` | 是 | 是 |
| R2 唯一 | `mapped` | 技能 ID | `exact_name`/`exact_alias` | `high` | `not_required` | 是 | 是 |
| R2 多命中（仅完整性异常防御分支） | `ambiguous` | NULL | 命中字段（name 优先） | `low` | `needs_review` | 否（完整性异常门控 R17：禁止 approve/reject/select；须修复目录冲突并重新 generate） | 否 |
| R3 唯一 | `mapped` | 技能 ID | `normalized_name`/`normalized_alias` | `medium` | `needs_review` | 否（须审核） | 批准后是 |
| R3 多命中（仅完整性异常防御分支） | `ambiguous` | NULL | 命中字段（name 优先） | `low` | `needs_review` | 否（完整性异常门控 R17：禁止 approve/reject/select；须修复目录冲突并重新 generate） | 否 |
| R4 有候选 | `ambiguous` | NULL | `technology_candidate` | `low` | `needs_review` | 否（须审核） | 选择后是 |
| R5 无候选 | `unmapped` | NULL | `none` | `none` | `not_required` | 是（保留未映射） | 否（展示为未映射，不得计入能力匹配） |

### 4.4 未映射 Requirement 保留机制与 M3 未解决语义（R1.2 冻结；R1.3/R18 补齐被驳回行完整候选快照；R1.4/R21 明确部分选择与混合历史）

- **行保留**：R5 生成 `unmapped` 行；非异常 R4 `ambiguous → reject`（整行驳回）保留 1 条 `ambiguous + rejected` 行并保存全部原始候选；异常 R2/R3 行不得 reject（R17）；`mapped/medium → reject` 保留 `mapped + rejected` 行（`skill_id` 保留作历史审查依据，但不可消费）；**非异常 R4 `ambiguous → select` 部分选择（R21）**：选中技能转为 `mapped/high/manual_selection/approved` 有效行，未被选中的原始候选 `U=C\S` 作为**独立** `ambiguous/low/rejected` 历史行保留（`candidates_json` 为 `U` 的完整 `m2.candidate.v1` 快照；`match_basis_json` 为原 R4 完整依据；选中全部候选 `U=∅` 时不产生历史行）；以上行在 active 映射版本中永久保留，不删除、不合并、不伪造技能。`ambiguous/rejected` 是独立历史审核记录而非未决占位行，可与有效 mapped 行共存；正常合法路径下可达的 `ambiguous/rejected` 仅来自**非完整性异常的 R4 技术候选行**（`integrity_anomaly=true` 的 R2/R3 行受 R17 门控，永不能成为 `rejected` 或进入 active）。
- **有效映射（可消费）判定**：仅同时满足以下条件的行才计为有效映射：映射版本 `status='active'` AND `mapping_status='mapped'` AND `review_status IN ('not_required','approved')` AND 目标技能在**该映射版本的 `catalog_snapshot_json` 中为 active**（确认后新 M3 还须满足目录新鲜度 §5.4/§5.5）。`mapped/rejected`、`ambiguous/rejected`、`unmapped`、目标技能在快照中不可用的行一律不计入有效映射。
- **M3 对每个 Requirement 的聚合规则（冻结）**：M3 必须对 active 映射版本内**每个 P1 `requirements` 行**计算唯一派生状态 `resolution_status`（按以下优先级取首个匹配，恰好一个）：
  1. `matched`：存在 ≥1 条有效映射行；
  2. `rejected_only`：无有效映射行，但存在 ≥1 条 `mapped + review_status='rejected'` 行（如被驳回的 medium 唯一映射；或被人工替换前驳回后保留的历史）；
  3. `ambiguous`：无上述行，但存在 ≥1 条 `ambiguous` 行（含 `ambiguous/rejected`）；
  4. `unmapped`：无上述行，且存在唯一 `unmapped + not_required` 占位行。
  - 其中 `rejected_only` / `ambiguous` / `unmapped` 统一归入 **未解决 Requirement（unresolved）**，`unresolved_count = rejected_count + ambiguous_count + unmapped_count`；`matched_count + unresolved_count = mapping_set.requirement_count`（恒等式，summary 必须校验）。
  - **统计口径（summary，按 Requirement 计数，互斥）**：`matched_count`、`unresolved_count`、`rejected_count`（`resolution_status='rejected_only'`）、`ambiguous_count`（`resolution_status='ambiguous'`）、`unmapped_count`（`resolution_status='unmapped'`）、`unresolved_requirement_ids[]`（按 requirements 稳定顺序）；**行级计数另放 `row_counts`**（`mapped_effective`/`mapped_rejected`/`ambiguous_rows`/`rejected_rows`/`unmapped_rows`/`needs_review_rows`，仅 draft 可出现 `needs_review`），不与 Requirement 级计数混用。`rejected_rows` 统计 active 映射版本中所有 `review_status='rejected'` 的映射行（无论所属 Requirement 最终 `resolution_status` 是 `matched` 还是未解决）；`ambiguous_rows` 统计 active 映射版本中所有 `mapping_status='ambiguous'` 的行（含 `ambiguous/rejected` 历史行，包括 R4 部分选择保留下来的历史行）。R21 口径示例：R4 原始候选 B、C、D，`select [B,C]` 后 `matched_count` 计入该 Requirement，`row_counts.mapped_effective=2`、`rejected_rows=1`、`ambiguous_rows=1`，`unresolved_count` 不因 D 的历史行增加；整行 `reject` 该 R4 行（无 mapped 行）则 `ambiguous_count=1`、`unresolved_count=1`、`row_counts.rejected_rows=1`、`ambiguous_rows=1`。draft 阶段未决行存在时，draft summary 额外返回 `needs_review_requirement_count`，不参与上述 active 口径恒等式。
- **M3 输入必须保留被驳回历史（R14/R18 冻结）**：
  - **概念分离**：`resolution_status` 是 **Requirement 级别的互斥聚合状态**；`rejected_candidates[]` 是 **行级历史记录集合**，**所有 `review_status='rejected'` 的映射行**（`mapped + rejected` 与 `ambiguous + rejected`）都必须进入 M3 输入快照，**不受所属 Requirement 最终 `resolution_status` 影响**——即使该 Requirement 因另有 `approved`/`not_required` 有效行而归为 `matched`，其被驳回的 Skill 仍必须保留在 `rejected_candidates[]`。
  - `requirements_resolution[]`：每个 Requirement 的 `requirement_id`、`resolution_status`、有效映射行列表 `effective_mappings[]`（skill_id、skill_key、name、category、taxonomy_version、match_method、confidence、review_status）；
  - **`rejected_candidates[]`（行级完整逻辑记录，R18）**：按 requirement 稳定顺序 + `(skill_id NULLS FIRST, match_method, skill_key NULLS FIRST)` 排序；每个元素对应 active 版本中**一条** `review_status='rejected'` 的映射行，必须是该行的完整历史快照，字段固定包含（不得省略 `mapping_status`、`candidates_json`、`match_basis_json`）：

    | 字段 | 类型/约束 | `mapped/rejected` | `ambiguous/rejected` |
    |---|---|---|---|
    | `requirement_id` | UUID | 必填 | 必填 |
    | `resolution_status` | 枚举 | 该 Requirement 最终聚合状态（正常 `mapped/rejected` 唯一行时为 `rejected_only`；若异常/历史数据与有效 mapped 并存则为 `matched`，仍须保留本行记录） | 同左（R4 部分选择与有效 mapped 共存时为 `matched`；整行 `reject` 无 mapped 行时为 `ambiguous`） |
    | `mapping_status` | `mapped` \| `ambiguous` | `'mapped'` | `'ambiguous'` |
    | `skill_id` | UUID \| null | 被驳回的具体技能 ID（非空） | `null` |
    | `skill_key` / `name` | string \| null | 被驳回技能在 `catalog_snapshot_json` 中的键与展示名（非空） | `null`（候选技能信息完整保存在 `candidates_json`） |
    | `match_method` | 枚举 | 原匹配方法（如 `normalized_name`/`normalized_alias`） | 原匹配方法；正常可达仅 `technology_candidate`（非异常 R4 整行 `reject` 或部分选择历史）；R2/R3 异常多命中的 `exact_*`/`normalized_*` 行受 R17 门控永不出现在 active 的 `rejected_candidates[]`（R21） |
    | `confidence` | 枚举 | 原等级（如 `medium`） | `'low'` |
    | `review_status` | 常量 | `'rejected'` | `'rejected'` |
    | `taxonomy_version` / `mapping_rule_version` | string | 原行版本字段 | 原行版本字段 |
    | `candidates_json` | array | 原行候选快照（`[]`） | **该历史行所记录的全部被驳回原始候选技能的完整 `m2.candidate.v1` 快照**（非空，六字段齐全：`skill_id`/`skill_key`/`name`/`matched_field`/`matched_value`/`matched_values`，按原 `(skill_key, skill_id)` 排序；整行 `reject` = 当时全部原始候选 `C`；R4 部分选择 = 全部未被选中的原始候选 `U=C\S`，已选中的候选只在 mapped 行及 `MANUAL.original.candidates_snapshot` 中；不得只保留 `skill_id=NULL` 而丢失任何被驳回候选，R21） |
    | `match_basis_json` | object | 原行规则依据完整快照（含 `schema_version`/`rule_id`/`result`/`input`/`matches` 等原键，不删除） | 原行规则依据完整快照（正常可达为非异常 R4：`rule_id='R4'`、原 `input` 与全部原始 `matches`（整行驳回与部分选择历史行均不裁剪、不改写））；历史/异常数据中若存在其他规则依据原样保留供审计；不含 `integrity_anomaly=true`（R2/R3 异常行被 R17 门控永不进入 active） |
    | `reviewed_at` | ISO-8601 UTC string | 必填（原行驳回时间） | 必填（原行驳回时间） |
    | `review_note` | string \| null | 原人工备注；不存在时为 `null` | 原人工备注；不存在时为 `null` |

  - **R18 × R21 合法构造与可达性**：正常合法状态转换下可达的混合历史为 `mapped 有效行 + ambiguous/rejected 历史行`（且至多 1 条历史行），来源仅为**非异常 R4 技术候选行的部分选择**（§3.4.2）：`select` 选中集合 `S` 产生 `mapped/high/manual_selection/approved` 行，`U=C\S` 非空时另存独立 `ambiguous/low/rejected` 历史行；`U` 中每个被驳回候选均以完整 `m2.candidate.v1` 快照进入该历史行 `candidates_json` 与本表 `rejected_candidates[]`。整行 `reject` 时仅 1 条 `ambiguous/rejected` 行（无 mapped 行），`candidates_json` 为全部原始候选 `C`。`mapped/rejected` 正常合法路径为 R3 唯一 medium 行整行 `reject`（该 Requirement 无其他 mapped 行，归 `rejected_only`；若历史/异常数据中与有效 mapped 行并存，仍按 §4.4 优先级归 `matched` 且不丢弃其记录）。R2/R3 完整性异常行被 R17 门控，正常不会进入 active，也不会出现在 `rejected_candidates[]`。不得为构造混合历史而直接写库或绕过 R17。
  - **语义**：`rejected_candidates[]` 供 D03 展示“曾被匹配/曾为候选但被人工驳回/未被人工选中”的完整历史（含部分选择后 `U` 中所有被驳回的原始候选技能）；**不得**计入有效匹配或能力命中，不得改写历史审核内容，不得因 Requirement 最终为 `matched` 而丢弃任一行记录；`rejected_candidates[]` 不包含行 UUID（与 R15 一致），其唯一行身份由 `(requirement_id, mapping_status, skill_id, match_method, candidates_json)` 逻辑内容确定（同版本同 Requirement 的 rejected 行逻辑唯一）。
  - 未解决 Requirement 不因驳回被删除，D03 必须将其作为“未映射的岗位要求”保留并呈现；不得由 M3 自行猜技能或把驳回映射计为匹配；是否计为差距由 D03 规则决定。D03 保存的 `rejected_candidates[]` 消费时点快照必须完整包含上述字段，不得删减为摘要。
- **可选人工补映射（R3 闭环）**：在 draft 阶段，`unmapped + not_required` 行可通过 `action='select'`（等价 `manual_map`）选一个及以上 active 技能，变为 `mapped/high/manual_selection/approved`；`needs_review` 行照常 approve/reject/select（`ambiguous` 的 `select` 按 §3.4.2 部分选择规则产生 mapped 行与可能的独立 `ambiguous/rejected` 历史行；完整性异常行除外，见 R17）。不做补映射则确认后保留 `unmapped`；active 后不可修改，只能生成新版本。

### 4.5 确定性算法（冻结）

生成顺序与排序：

1. 事务内读取 `analysis`、`job_revision`、全部 `requirements`（按 `sort_order ASC, capability_key ASC, id ASC`）与 active `skill_catalog`（按 `skill_key ASC, id ASC`）。
2. 计算 `catalog_snapshot_hash`、`input_fingerprint`（§5）。
3. 按 requirements 排序顺序逐个执行 R1–R5；每个候选集合按 `(skill_key, id)` 排序后写入 `candidates_json`；`match_basis_json` 固定键集合。
4. 插入映射行；行排序与指纹不依赖 UUID 生成顺序，指纹内按 `(requirement_id, skill_id)` 排序（`skill_id IS NULL` 视为空串排前；同需求同技能唯一，未决占位最多 1 行）。
5. 计算并写入 `catalog_snapshot_json`/`catalog_snapshot_hash`；若已存在同 `analysis_id` 的 draft 先将其置 `superseded`（同事务），再插入新 draft（version 递增）；计算 `content_fingerprint`。
6. 相同输入（确认分析 + 同一 active 目录快照 + 同一 `mapping_rule_version`）重新执行，必须得到相同行集合、相同排序、相同 `catalog_snapshot_hash`/`input_fingerprint`，逻辑行内容相同；因新版本的 `version` 不同，`content_fingerprint` 按 §5.3 定义**必然不同**（见 T-D02-P8）。不依赖字典/数组/DB 无序迭代、不依赖当前时间或随机值（时间戳不参与指纹）。

---

## 5. 版本管理、指纹与 M3 可复现性

### 5.1 版本标识契约

- `mapping_set_id`（UUID）+ `version`（同分析内递增）+ `mapping_rule_version` + `taxonomy_version` + `catalog_snapshot_hash` + `content_fingerprint` 构成映射版本完整标识；`input_fingerprint` 标识输入快照；`catalog_snapshot_json` 保存生成时实际消费的完整目录快照（不可变历史依据）。
- 任何影响映射语义与结果的变化——P1 新 analysis、目录 active 集合变化（新增/编辑 name 或 category/废弃/恢复/别名变更）、规则版本升级——都必须生成新的 `version`；旧 active 在新版本确认前保持可用，确认后置 `superseded`；历史版本（含 `catalog_snapshot_json`）与其行永久保留，不覆盖、不物理删除。
- **R10 `description` 边界（冻结）**：`skill_catalog.description` **不参与** M2 匹配、不参与 M3 差距分析语义、**不进入** `catalog_snapshot_hash`、`catalog_snapshot_json` 的语义视图、版本触发条件与 `content_fingerprint`。仅修改 `description`（name/category/aliases/status 均未变）**不要求**生成新映射版本、不使 draft 过期；当前 `description` 可由目录 API 读取用于非历史展示，但历史映射/M3 展示只能使用快照中的 `name`/`skill_key`/`category`/`aliases`/`taxonomy_version`，不得用当前 `description` 替代历史。若未来 M3 需要消费 `description`，必须通过 D01/D03 设计变更并纳入新快照版本。

### 5.2 规范化算法（与 P1/D01 一致）

`canonical_json(obj) = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)` 的 UTF-8 字节 → SHA-256（小写 hex 64 位）。UUID 转字符串；时间戳不进入指纹；列表按本文档规定排序。

### 5.3 三个指纹的精确定义

1. **`catalog_snapshot_json` 与 `catalog_snapshot_hash`（R9/R10）**：
   - `catalog_snapshot_json` 在 generate 事务内（持有目录治理 advisory lock）读取当时 `skill_catalog.status='active'` 全部行，按 `skill_key ASC, id ASC` 排序，固化为：
     ```json
     {
       "schema_version": "m2.catalog_snapshot.v1",
       "taxonomy_version": "1.0",
       "skills": [
         {
           "id": "<uuid>",
           "skill_key": "...",
           "name": "...",
           "aliases": ["原始展示别名（去重后按输入顺序）"],
           "aliases_normalized": ["规范化别名（升序）"],
           "category": "...",
           "origin": "seed|user_created",
           "taxonomy_version": "1.0",
           "status": "active"
         }
       ]
     }
     ```
     不包含 `description`、`updated_at`/`created_at` 等可变无关字段（R10；description 不参与映射语义）。该 JSON 原样持久化在 `jd_skill_mapping_sets.catalog_snapshot_json`，确认后作为不可变历史快照，**历史映射/M3 不得查询当前 `skill_catalog` 用名称/分类/别名替代本快照**。
   - `catalog_snapshot_hash`：对上述快照的语义视图（即 `catalog_snapshot_json` 的 canonical JSON，含 `schema_version`/`taxonomy_version`/`skills` 全部字段）做 SHA-256（小写 hex）。若快照结构/字段有未来升级，必须升 `schema_version` 与对应映射规则/设计版本。
2. **`input_fingerprint`**：对以下对象做 canonical JSON + SHA-256（增加 `catalog_snapshot_schema_version`；不新增 version，version 是映射版本身份变量，不属于输入指纹）：
   ```json
   {
     "schema_version": "m2.input.v1",
     "analysis_id": "<uuid>",
     "job_revision_id": "<uuid>",
     "job_revision_version": 1,
     "job_revision_content_hash": "<64hex>",
     "analysis_version": 1,
     "analysis_schema_version": "1.1",
     "analysis_taxonomy_version": "1.0",
     "requirements": [
       {"id":"<uuid>","capability_key":"...","name":"...","category":"...","description":"...","technologies":["..."],"requirement_type":"...","requirement_type_source":"...","importance":"...","source_type":"...","reasoning_summary":null,"sort_order":0}
     ],
     "requirements_sorted_by": ["sort_order","capability_key","id"],
     "catalog_snapshot_hash": "<64hex>",
     "catalog_snapshot_schema_version": "m2.catalog_snapshot.v1",
     "mapping_rule_version": "m2-rules-1.0",
     "skill_taxonomy_version": "1.0"
   }
   ```
3. **`content_fingerprint`**：对映射版本逻辑内容做 canonical JSON + SHA-256（**保留 `version`、`catalog_snapshot_hash`**）：
   ```json
   {
     "schema_version": "m2.mapping_set.v1",
     "analysis_id": "<uuid>",
     "job_revision_id": "<uuid>",
     "version": 1,
     "mapping_rule_version": "m2-rules-1.0",
     "taxonomy_version": "1.0",
     "catalog_snapshot_hash": "<64hex>",
     "input_fingerprint": "<64hex>",
     "requirement_count": 12,
     "rows": [
       {"requirement_id":"<uuid>","skill_id":"<uuid或null>","mapping_status":"mapped","match_method":"exact_key","confidence":"high","review_status":"not_required","taxonomy_version":"1.0","mapping_rule_version":"m2-rules-1.0","candidates_json":[],"match_basis_json":{...},"review_note":null}
     ],
     "rows_sorted_by": ["requirement_id","skill_id"]
   }
   ```
   - 行内 `match_basis_json` 按键排序；`candidates_json` 已按 `(skill_key, id)` 排序；行对象不包含行 UUID；排序键为 `(requirement_id, skill_id)`，`skill_id IS NULL` 用空串 `""` 参与排序（空串排在 UUID 前；同需求未决占位最多 1 行、同需求同技能唯一由部分唯一索引保证，无并列）。
   - `version`（映射版本号）属于本版本身份，保留在 `content_fingerprint` 输入中：重新生成得到新 `version` 时，即使输入/逻辑行完全相同，`content_fingerprint` 也必然不同（T-D02-P8 预期据此修正）。
   - 生成后、每次审核变更后与确认前重算 `content_fingerprint` 并持久化；确认事务中重算比对，不一致 → `409 version_conflict`（读写竞态保护）。

### 5.4 M3 分析输入指纹与消费快照（D03/D05 必须承接，R1.2 冻结；R1.3/R18 补齐 rejected_candidates 完整历史字段；R1.4/R21 明确部分选择历史消费口径）

D01-R2.3 §9.2 规定 M3 `input_fingerprint` 必须包含"所用 Skill Mapping 版本/结果标识"。D02 冻结以下最小输入契约（D03 设计时写进其输入清单）：

```json
{
  "mapping_set_id": "<uuid>",
  "mapping_set_version": 1,
  "mapping_set_status": "active",
  "mapping_content_fingerprint": "<64hex>",
  "mapping_rule_version": "m2-rules-1.0",
  "skill_taxonomy_version": "1.0",
  "catalog_snapshot_hash": "<64hex>",
  "catalog_snapshot_schema_version": "m2.catalog_snapshot.v1",
  "analysis_id": "<uuid>",
  "jd_analysis_taxonomy_version": "1.0",
  "gap_consumer_version": "m3-input.v1"
}
```

- M3 生成分析时**必须**选定一个 `status='active'` 映射版本（按 `analysis_id` 取当前 active）；无 active 映射版本 → 不可生成（D03/D05 决定错误码，建议 `409 mapping_not_ready`）。
- **目录新鲜度检查（R5/R9）**：新 M3 分析生成前，D03 必须在持有 `pg_advisory_xact_lock(hashtext('skill_catalog_governance'))` 的同一事务内，按 §5.3 算法重算**当前** active 目录快照哈希，与选定 active 映射版本的 `catalog_snapshot_hash` 比对：
  - 不一致（目录在此前确认后又新增/编辑/废弃/恢复/改别名）→ 不得消费旧 active 映射，返回 `409 mapping_catalog_stale`（D03/D05 可以此码冻结；或由 M2 重新生成并确认新版本后再消费），**不静默使用新目录或旧快照混算**；
  - 一致 → 可消费；消费时固定使用映射版本的 `catalog_snapshot_json`，不得查询当前 `skill_catalog` 的 `name`/`category`/`aliases` 替代快照；当前 `description` 不参与 M3 语义（R10）。
- M3 消费行过滤：按 §4.4 的有效映射判定与 `resolution_status` 聚合；`mapping_set.status='active'` AND `mapping_status='mapped'` AND `review_status IN ('not_required','approved')` AND 该技能在该映射版本 `catalog_snapshot_json` 中 `status='active'`；`needs_review` 不得出现在 active 版本中（确认门控保证，且 `integrity_anomaly=true` 的 draft 永远不能确认进入 active，R17）；`mapped/rejected`、`ambiguous`（含 `ambiguous/rejected` 历史行）、`unmapped` 均不得计入有效映射；**所有 `review_status='rejected'` 的映射行（无论所属 Requirement 最终 `resolution_status` 为 `matched` 还是未解决）均必须按 §4.4 R18 行级完整逻辑记录（含 `mapping_status`、`skill_id`/`skill_key`/`name`（ambiguous 为 null）、`match_method`、`confidence`、`review_status='rejected'`、`taxonomy_version`、`mapping_rule_version`、完整 `candidates_json` 候选快照、完整 `match_basis_json` 规则依据快照、`reviewed_at`、`review_note`）作为 `rejected_candidates[]` 历史保留在 M3 输入快照**：`mapped/rejected` 保留被驳回具体 Skill；`ambiguous/rejected` 必须保留该历史行 `candidates_json` 中全部被驳回原始候选技能（整行 `reject` = 当时全部原始候选 `C`；R4 部分选择 = 全部未被选中的原始候选 `U=C\S`，均为完整 `m2.candidate.v1` 六字段），不得只保留 `skill_id=NULL` 或丢失任一被驳回候选；R4 部分选择后，有效映射 `effective_mappings[]` 仅含被选中的 mapped 行，未被选中的候选仅在 `rejected_candidates[]` 历史中保留，二者不得混算；未解决 Requirement 亦按 §4.4 保留，不得丢弃。
- **历史可复现（R9）**：D03 一旦生成 `gap_analyses`，其输入快照必须固定保存（或按不可变引用指向）实际消费的：
  - `mapping_set_id`、`version`、`mapping_content_fingerprint`、`mapping_rule_version`、`skill_taxonomy_version`；
  - `catalog_snapshot_hash` 与 `catalog_snapshot_json`（至少包含实际消费的 active 技能快照字段：id/skill_key/name/aliases/category/origin/taxonomy_version；可直接复制或持久化不可变标识；映射版本永久不可变，引用有效）；
  - `requirements_resolution[]` 与 `rejected_candidates[]` 的消费时点完整内容（不可删减为摘要；或按不可变引用指向包含上述 R18 全部字段的完整快照）。
  历史分析展示/重算必须只读上述冻结快照，**不得**回查当前 `skill_catalog`；技能后续改名、改分类、改别名或缺席废弃均不改变历史结果。
- 同一 M1 指纹、同一 JD 分析、同一映射版本/规则/词表/目录快照版本、同一 P2 引用状态 → 同一 `input_fingerprint` 与确定性结果（ADR-P3-003）；变更任一输入（含实际消费快照内容或其 hash）必须产生不同指纹。

### 5.5 Draft 确认时的目录快照有效性（R5 冻结）

- draft 的 `catalog_snapshot_json`/`catalog_snapshot_hash` 在 generate 时固化，目录后续变化**不改写** draft；confirm 在事务内严格执行 §6.3 唯一规范（**请求解析/request_hash → 幂等预查询 → advisory 目录锁 → 锁内复核幂等 → `jd_analyses` 行锁 → `jd_skill_mapping_sets` 行锁（按 `version ASC`）→ `mapping_rows` 行锁 → 领域校验与快照校验 → 写入并原子提交**），具体校验如下：
  1. 完成 §6.3 步骤 1–7（幂等预查询在锁外，锁内复核幂等在 advisory lock 之后、任何表行锁之前进行；不得把锁内复核放在 mapping rows 行锁之后）；
  2. 复核 set 仍为 `draft`（若已被并发 generate 置 `superseded` 或已 `active` → `409 invalid_state_transition`）；
  3. **目录完整性异常门控（R17，优先于 `needs_review` 与快照校验）**：扫描该 draft 全部映射行的 `match_basis_json`，若存在任一行满足 `integrity_anomaly === true` **或**（`rule_id ∈ {R2,R3}` 且 `result="multiple"`；后者为 Schema 异常的兜底谓词），立即返回 **`409 catalog_integrity_anomaly`**（`details` 可含 `anomaly_requirement_ids`/`anomaly_row_count`），不切换 active、不修改 draft；即使该行已被人工 `select`/approve/reject 或 `needs_review` 已清空，只要异常标记/异常规则结果仍在就一律拒绝（且 R17 规定异常行本身禁止任何审核动作）；
  4. 校验无 `needs_review` 行（→ `422 mapping_review_incomplete`）与跨行完整性（→ `422 mapping_integrity_error`；按 §3.3/R21，`mapped` 与 1 条独立 `ambiguous/rejected` 历史行共存合法且不阻塞确认，`mapped` 与 `unmapped`/`ambiguous/needs_review` 占位混存仍拒绝）；
  5. 校验持久化 `catalog_snapshot_hash == hash(catalog_snapshot_json)`（防篡改/内部不一致 → `422 mapping_integrity_error`）；
  6. **重算当前 active 目录快照哈希（与 §5.3 同算法）并与 draft 的 `catalog_snapshot_hash` 比对；不一致 → `409 catalog_snapshot_stale`**（不切换 active、不改 draft，要求重新 generate 生成新版本；错误 `details` 可带 `expected_catalog_snapshot_hash`、`current_catalog_snapshot_hash`，不返回目录全文）。修复目录 token 冲突后目录快照必然变化或需重新 generate；即使快照巧合一致，步骤 3 仍阻止旧异常 draft 确认；
  7. 校验全部 `mapped` 行目标技能在当前目录仍为 active（快照一致前提下理论必成立；不一致视为完整性问题 → `422 mapping_integrity_error`）；
  8. 重算 `content_fingerprint` 比对（→ `409 version_conflict`）；
  9. 步骤 9 原子提交：同一事务将旧 `active` 置 `superseded`，当前 set 置 `active`、`confirmed_at=now`，写幂等记录并提交（失败全回滚，draft 与旧 active 保持原状）。
- **事务一致性说明**：M2 的 generate/confirm 不依赖 READ COMMITTED 的跨语句自动快照；所有目录写操作（创建/编辑/废弃/恢复/种子导入/种子下架恢复）与 M2 generate/confirm 都在事务开始阶段获取同一 `pg_advisory_xact_lock(hashtext('skill_catalog_governance'))`，从而在目录写入与目录快照读取/哈希计算之间形成串行化；M2 读取目录多张/多行语句在同一事务内不会看到并发目录写提交。M2 review 同样先取该 advisory lock 再锁分析与映射行，避免 `select` 校验 active 技能与并发 deprecate 竞态。

---

## 6. API 契约草案（M2，D05 最终冻结）

### 6.1 映射接口

| 方法与路径 | 说明 | 请求要点 | 成功响应要点 |
|---|---|---|---|
| `POST /api/v1/jd-analyses/{analysis_id}/skill-mappings` | 为 confirmed 分析生成新 draft 映射版本 | `Idempotency-Key` 必填；body 可为空对象 `{}`（不接受规则版本/候选覆盖；`extra=forbid`）；服务端取 `mapping_rule_version` 常量 | 201：新 draft 版本摘要（`id, analysis_id, version, status='draft', mapping_rule_version, taxonomy_version, catalog_snapshot_hash, input_fingerprint, requirement_count, summary`） |
| `GET /api/v1/skill-mapping-sets/{set_id}` | 读取映射版本及行 | 无 body；支持 `row_status`/`review_status` 过滤（可选） | 200：版本元数据 + `rows[]`（含 `requirement_id`、`requirement_name`、`skill_id`、`skill_key`、`mapping_status`、`match_method`、`confidence`、`review_status`、`candidates`、`match_basis`、`review_note`、`reviewed_at`）+ `summary`（计数与未映射 requirement 列表） |
| `GET /api/v1/jd-analyses/{analysis_id}/skill-mappings` | 查询该分析的所有版本/当前 active | 可选 `status=active|draft|superseded` | 200：版本列表（按 `version DESC`） |
| `POST /api/v1/skill-mapping-sets/{set_id}/rows/{row_id}/review` | 审核 draft 中 `needs_review` 行，或对 `unmapped + not_required` 行执行人工补映射；**非异常 R4 `ambiguous/low/technology_candidate/needs_review` 行的 `select` 为部分选择（R21）** | `Idempotency-Key` 必填；body `{action: "approve"|"reject"|"select", skill_ids?: [UUID], note?: string, expected_updated_at?: string}`；`select` 必须非空 `skill_ids`（去重前非空、去重后均须合法）且全部 active；**`unmapped + not_required` 仅允许 `action='select'`（等价 `manual_map` 语义）**；**`integrity_anomaly=true` 行禁止 approve/reject/select（一律 `409 catalog_integrity_anomaly`，R17）**；`ambiguous` 行 `approve` → `409 invalid_state_transition`；`reject` 整行保留全部原始候选；`select`：`S` 中每个技能生成/转为 `mapped/high/manual_selection/approved`，`U=C\S` 非空时同事务另插入 1 条 `ambiguous/low/technology_candidate/rejected` 历史行（`skill_id=NULL`、`candidates_json` 仅含 `U` 完整快照、原 R4 `match_basis_json` 不变、`reviewed_at`/`review_note` 同本次）；`U=∅` 不插历史行；`extra=forbid` | 200：该 Requirement 本次审核后的全部受影响行——`rows[]`（`select` 时含全部 mapped 行；R4 部分选择另含独立 `ambiguous/rejected` 历史行；各含 `reviewed_at`/`review_note`）与更新后的 `summary`（`row_counts`）；任一所选技能不存在/非 active → 整笔回滚无部分写入；含完整性异常行的 draft 任何 review 均返回 409 |
| `POST /api/v1/skill-mapping-sets/{set_id}/confirm` | 确认 draft → active，旧 active → superseded | `Idempotency-Key` 必填；body `{expected_updated_at?: string}`；`extra=forbid` | 200：active 版本（`confirmed_at`、`content_fingerprint`、`catalog_snapshot_hash`、`summary`）；409/422 见下 |

**审核校验（事务内，严格按 §6.3 唯一 9 步顺序；R17）**：

1. **步骤 1–4**：同全部 M2 写接口（解析/request_hash → 幂等预查询 → advisory 目录锁 → 锁内复核幂等并重放/冲突）。
2. **步骤 5–7 取锁**：`jd_analyses` 行锁 → 该分析全部 `jd_skill_mapping_sets` 行锁（`version ASC`）→ `mapping_rows` 行锁（`requirement_id, skill_id NULLS FIRST, id`）。
3. **步骤 8 领域校验**：目标 set 必须 `status='draft'`（否则 `409 invalid_state_transition`）；目标行必须存在（否则 `404 mapping_row_not_found`）。
4. **步骤 8 完整性异常门控（先于任何动作与状态流转）**：若目标 draft 的任一行满足 `integrity_anomaly === true` 或（`rule_id ∈ {R2,R3}` 且 `result="multiple"`），则**整份 draft 处于目录完整性异常污染状态**：对其中任何行调用 `approve`/`reject`/`select` 一律返回 **`409 catalog_integrity_anomaly`**，不写入、不改变行状态/`review_status`/`reviewed_at`/`review_note`/`match_basis_json`/`candidates_json`/`content_fingerprint`、不写幂等成功记录（失败事务回滚）。必须修复目录 token 冲突后重新 `generate` 新版本。
5. 门控通过后按 §3.4.2 普通审核状态机执行 `approve`/`reject`/`select`（含 R5 `unmapped` 人工补映射、medium 替换、**非异常 R4 `ambiguous` 部分选择：原占位行按 `S` 升序转为/拆为 mapped 行，`U=C\S` 非空时同事务插入 1 条独立 `ambiguous/low/rejected` 历史行，`reviewed_at`/`review_note` 同写；`U=∅` 不插历史行**）；全部行修改、指纹重算与步骤 9 原子写回在同一事务；失败全部回滚（原行及指纹不变、不写幂等记录）。

**确认校验（事务内，严格按 §6.3 唯一 9 步顺序）**：

1. **步骤 1–4**：请求解析 + `Idempotency-Key` 必填 + 计算 `request_hash` → 幂等预查询 → 获取 `pg_advisory_xact_lock(hashtext('skill_catalog_governance'))` → **锁内复核幂等记录**（命中同 hash 直接重放原响应；不同 hash → `409 idempotency_conflict`）；不得将锁内复核延后到任何表行锁之后（见 §6.3）。
2. **步骤 5–7 取锁**：`jd_analyses` 行锁 → 该分析全部 `jd_skill_mapping_sets` 行锁（按 `version ASC`）→ `mapping_rows` 行锁（按 `requirement_id, skill_id NULLS FIRST, id`）。
3. **步骤 8 领域/快照校验**：校验目标 set 仍为 `status='draft'`（否则 `409 invalid_state_transition`）；校验 `expected_updated_at`（若提供，不一致 `409 version_conflict`）。
4. **目录完整性异常门控（R17，先于 `needs_review` 与快照校验）**：扫描该 draft 全部行，若任一行 `integrity_anomaly === true` 或（`rule_id ∈ {R2,R3}` 且 `result="multiple"`），返回 **`409 catalog_integrity_anomaly`**，不切换 active、不 supersede 旧 active、不修改 draft；即使该行已被人工 `select`/approve/reject（或测试篡改清除了 `needs_review`），只要异常谓词成立就一律拒绝。必须先修复目录冲突并重新 `generate`。
5. 校验不存在 `review_status='needs_review'` 行（存在 → `422 mapping_review_incomplete`）。
6. 校验行覆盖完整性（§3.3 跨行完整性；失败 → `422 mapping_integrity_error`）。
7. 校验 `catalog_snapshot_hash == hash(catalog_snapshot_json)` 且快照结构合法（失败 → `422 mapping_integrity_error`）。
8. **重算当前 active 目录快照哈希并与 `catalog_snapshot_hash` 比对；不一致 → `409 catalog_snapshot_stale`**（目录在 draft 生成后变更；不切换 active；要求重新生成映射版本）。
9. 校验全部 `mapped` 行引用在当前目录为 `status='active'`（若快照一致则必然成立；失败视为完整性异常 `422 mapping_integrity_error`）；重算 `content_fingerprint` 与持久化值比对（不一致 → `409 version_conflict`）。
10. **步骤 9 原子提交**：将同一 `analysis_id` 现有 `active` 置 `superseded`；当前 set 置 `active`、`confirmed_at=now`、刷新 `updated_at`（`catalog_snapshot_json` 不变）；写幂等记录；提交（失败全部回滚，draft 与旧 active 保持原状；任何合法并发顺序下同一分析始终至多一个 `active`）。

**生成校验/并发（事务内，严格按 §6.3 唯一 9 步顺序）**：

1. **步骤 1–4**：解析请求 + `Idempotency-Key` 必填 + 计算 `request_hash` → 幂等预查询（命中同 hash 直接重放，不同 hash → `409 idempotency_conflict`）→ 获取 `pg_advisory_xact_lock(hashtext('skill_catalog_governance'))` → **锁内复核幂等记录**（不得延后至表行锁之后）。
2. **步骤 5–7 取锁**：取 `jd_analyses` 行锁 → 取该分析 `jd_skill_mapping_sets` 行锁（按 `version ASC`）→ 取该分析既有 mapping rows 行锁（按 `requirement_id, skill_id NULLS FIRST, id`）。
3. **步骤 8 领域/快照校验与计算**：校验分析存在且 `status='confirmed'`（draft → `409 analysis_not_confirmed`；superseded → `409 analysis_superseded`）；校验 `job_revision` 一致；锁内读取当前 active 目录，生成并固化 `catalog_snapshot_json`/`catalog_snapshot_hash`/`input_fingerprint`。
4. **步骤 9 原子写入**：将已有 `draft` 置 `superseded`；分配 `version=COALESCE(MAX(version),0)+1`；插入新 set 与映射行（旧 `active` 保持不动）；计算 `content_fingerprint`；写幂等记录（同事务）；原子提交。若同分析 confirm 先取得锁并将旧 draft 置 active，则本事务锁内重新读取后按“无 draft、存在 active”处理：保持该 active，新建下一 draft；绝不 supersede 刚确认的 active。失败全部回滚，不写幂等记录。

### 6.2 幂等语义（目录与映射统一继承 P1，R7 冻结）

- 复用 P1 `idempotency_records`（`operation` + `idempotency_key` UNIQUE；`request_hash`；`resource_type`/`resource_id`；`response_status`；`response_json`；`created_at`；不保存原始请求体），不新建幂等表；P1 暂不自动清理的约定不变。
- 适用于全部有状态写接口：目录 `POST /api/v1/skills`、`PATCH /api/v1/skills/{id}`、`POST .../deprecate`、`POST .../restore`；映射 `POST /api/v1/jd-analyses/{analysis_id}/skill-mappings`、`POST .../rows/{row_id}/review`、`POST .../confirm`。`GET` 不需要 `Idempotency-Key`。
- 统一流程（与 §2.6 目录步骤一致）：
  1. 缺失 `Idempotency-Key` → `422 validation_error`（或 D05 统一 400，不执行写）。
  2. `request_hash = SHA-256(canonical{method, operation, path_params, normalized_pydantic_body})`；`operation` 必须包含目标资源 ID（如 `skills.update:{skill_id}`、`skill_mappings.generate:{analysis_id}`、`skill_mappings.review:{set_id}:{row_id}`、`skill_mappings.confirm:{set_id}`）。
  3. 事务开始后先查询 `(operation, idempotency_key)`：同 `request_hash` → 原样重放持久化的 `response_status`/`response_json`（**包括原始 201/200**），不再次执行任何业务写入或冲突检查；不同 `request_hash` → `409 idempotency_conflict`。
  4. 未命中则继续按 §6.3 唯一 9 步顺序：获取对应范围所需锁后（目录写仅 advisory lock；M2 为 advisory lock → `jd_analyses` → `mapping_sets` → `mapping_rows`），**在 advisory lock 之后、任何表行锁之前**再次查询幂等记录（即 §6.3 步骤 3→4）：若等待期间已被并发同 key 请求写入，则执行第 3 步重放/冲突；否则继续步骤 5–9。不得把锁内复核延后到获取分析与映射行锁之后。
  5. 步骤 8–9：业务校验、业务写入、幂等记录写入（同事务）与提交原子完成；若业务校验失败/冲突/DB 失败，事务整体回滚且不写幂等记录，客户端可用同 key 重试修正后的请求；成功后的客户端重试必须得到原响应而非 409 冲突。
- 幂等记录 `response_json` 不得包含敏感 JD/简历正文；只存响应 DTO。

### 6.3 并发与锁顺序（目录 + M2 全局统一，R5/R6/R7 冻结）

所有目录写操作、Seed 导入与 M2 写操作（generate/review/confirm）使用**同一事务级目录锁** `pg_advisory_xact_lock(hashtext('skill_catalog_governance'))`，并遵守以下**唯一规范 9 步全局执行顺序（R13 冻结；其他章节一律引用本节，不得另写不同顺序）**：

```
1. 请求解析、计算 request_hash
2. 幂等预查询（事务开始后，无锁读）
3. 事务级目录 advisory lock：pg_advisory_xact_lock(hashtext('skill_catalog_governance'))
4. 锁内复核幂等记录（命中同 hash → 重放原响应并结束；不同 hash → 409 idempotency_conflict）
5. jd_analyses 行锁（仅 M2；目录写入与 Seed 导入跳过）
6. jd_skill_mapping_sets 行锁（仅 M2；同分析按 version ASC 全量锁定）
7. jd_requirement_skill_mappings 行锁（仅 M2；按 requirement_id, skill_id NULLS FIRST, id）
8. 领域校验与快照校验（目录：全目录 token 冲突/种子后完整目录复检；M2：状态/版本/完整性异常门控 `409 catalog_integrity_anomaly`/目录快照/指纹等；`review select` 部分选择时在此步校验目标行仍为 `ambiguous/needs_review`、所选技能全部 active、集合差 `U=C\S` 计算正确）
9. 业务写入 + idempotency_records 写入，同事务原子提交
```

- 目录写入（创建/编辑/废弃/恢复）与 Seed 导入引用同一规范：执行 `1 → 2 → 3 → 4 → 8(全目录 token 冲突/种子包版本化幂等与导入后完整目录复检) → 9`，跳过步骤 5–7，不获取分析/映射锁。
- M2 generate/confirm/review 引用同一规范：执行 `1 → 2 → 3 → 4 → 5 → 6 → 7 → 8(领域/快照校验) → 9`；`review` 也必须先锁分析与 set/行，保证 `select` 校验 active 技能与并发目录 deprecate 串行。
- 任何事务不得在持有 `jd_analyses`/映射表锁之后再反向申请 advisory 目录锁；P1/P2 其他事务不获取该 advisory 锁，不存在交叉锁序死锁。
- 该顺序保证：同分析 generate 与 confirm 并发时只能串行执行；confirm 锁内复核 draft 状态与目录快照；generate 不会 supersede 已由 confirm 激活的版本；不会出现两个 active 或意外清空 active。
- **明确说明**：目录快照读取与哈希计算的一致性由“所有目录写 + M2 目录读取都在同一 advisory 事务锁下串行”保证，**不依赖** PostgreSQL 默认 `READ COMMITTED` 的跨语句自动快照；M2 不需要改用 `REPEATABLE READ`。

### 6.4 错误码（M2，建议名，D05 冻结）

| HTTP | 错误码 | 场景 |
|---|---|---|
| 403 | `seed_skill_immutable` | 见 D02-A §2.8 |
| 404 | `analysis_not_found` / `skill_mapping_set_not_found` / `mapping_row_not_found` / `skill_not_found` | 资源不存在 |
| 409 | `analysis_not_confirmed` | 对 draft 分析生成映射 |
| 409 | `analysis_superseded` | 对 superseded 分析生成映射 |
| 409 | `invalid_state_transition` | 审核/确认非 draft 版本、对 `unmapped` 调 approve/reject、对 `ambiguous` 调 approve、对已 `rejected` 历史行（含 `ambiguous/rejected`）或已 `approved` mapped 行再次审核、确认非 draft 映射版本、重复动作等 |
| 409 | `version_conflict` | `expected_updated_at` 过期或确认前 `content_fingerprint` 不一致 |
| 409 | `catalog_snapshot_stale` | 确认时当前 active 目录快照哈希与 draft 的 `catalog_snapshot_hash` 不一致（目录在生成后发生变化）；需重新生成映射版本（R5） |
| 409 | `catalog_integrity_anomaly` | draft 存在 `integrity_anomaly=true`（或 R2/R3 `result="multiple"`）的目录完整性异常行：对该 draft 任何行 review 或 confirm 一律拒绝；禁止人工 approve/reject/select 绕过；须先修复目录 token 冲突并重新 generate（R17） |
| 409 | `idempotency_conflict` | 同 key 不同 request_hash（R7） |
| 422 | `validation_error` | 请求字段非法/未允许字段/行参数非法/缺少 `Idempotency-Key` |
| 422 | `mapping_review_incomplete` | 确认时仍有 `needs_review` 行 |
| 422 | `mapping_integrity_error` | 行覆盖不完整/`mapped` 行与 `unmapped` 或 `ambiguous/needs_review` 未决/未映射占位行混存/需求不属于该分析/快照 JSON 与 hash 不一致/快照一致但目标非 active（注意：`mapped` 与 1 条独立 `ambiguous/rejected` 历史行共存合法，不触发本错误，R21） |
| 422 | `skill_deprecated` | `review select`（含 `unmapped` 人工补映射）目标技能为 `deprecated` |
| 503 | `database_unavailable` | 数据库不可用 |

> 错误码命名需在 D05 错误码总表统一冻结，并同步 D04 `errors.codes` 中文文案；`detail` 只返回结构化字段（如 `existing_skill_ids`、`requirement_id`、`skill_id`、`current_version`），不返回原始 JD/简历正文。

---

## 7. 权限、隐私与安全

- P3.0 单用户工作区，无认证/多用户权限；目录写与映射审核/确认均由服务端服务执行，客户端只能通过受控接口操作；公开 Schema `extra=forbid`，禁止客户端注入 `origin`/`status`/`owner_id`/`created_by`/`mapping_rule_version`/`review_status` 等字段。
- 不新增依赖、不调用 LLM/外部服务、不读取 P2 工程证据；M2 只处理 P1 分析结果与 P3 技能目录。
- 敏感数据：映射表不复制 JD 原文/Requirement 大段正文；仅引用 `requirements.id` 与必要快照键（`capability_key`/`name` 可出现在 `match_basis_json` 中用于确定性追溯，但不得写 `description`/`raw_jd`/用户隐私全文）；日志只记录 ID、版本、状态、计数与规则版本，不记录请求正文。
- 数据库约束兜底：FK 全 `RESTRICT`；软枚举 `VARCHAR + CHECK`；UUID 主键；`created_at/updated_at` 由服务端赋值，无 `server_default`（与 D01 约定一致）；不物理删除任何目录/映射历史。

---

## 8. 与 D01、P1、P2、ADR-P3-001 的兼容性检查

| 检查项 | 结论 | 说明 |
|---|---|---|
| D01 九表不变 | ✅ | `skill_catalog` 不改列/约束/状态；M2 仅新增 2 张表；未改 `profile_skills`/`career_skill_evidence` |
| D01 §5.6 作用域硬约束 | ✅ | 工作区共享、无 `owner_id`/`created_by`、`status` 仅 `active`/`deprecated`、目录无 `pending_review`、不覆盖 seed、未 active 不可消费；恢复权限已设计 |
| D01 数据/命名约定 | ✅ | UUID PK、VARCHAR 软枚举+CHECK、JSONB 数组/对象断言、CHAR(64) 指纹、TIMESTAMPTZ、FK RESTRICT、无 server_default、索引/约束命名模式一致 |
| D01 §9 指纹职责 | ✅ | M2 不写 M1 `content_fingerprint`；M3 `input_fingerprint` 输入清单新增映射版本/规则/词表/目录快照；M1 指纹不引入映射字段 |
| D01 日期/年份规则 | N/A（不新增业务 DATE） | M2 仅 `TIMESTAMPTZ` 审计时间 |
| P1 实体复用 | ✅ | 不新建 jobs/job_revisions/jd_analyses/requirements/requirement_evidence/idempotency_records；只读引用 P1；不修改 P1 表/状态/错误码语义 |
| P1 确认分析语义 | ✅ | 仅 `jd_analyses.status='confirmed'` 可映射；draft/superseded 拒绝；不修改 P1 analysis 状态 |
| P1 证据/原文规范 | ✅ | 不复制 `raw_jd`/证据正文；不修改 P1 `requirement_evidence` |
| ADR-P3-001 | ✅ | 新增 `jd_requirement_skill_mappings`（并配套版本容器表）；支持多对多、来源依据、离散置信度、Taxonomy Version、人工审核状态 |
| ADR-P3-003（可复现/版本化） | ✅（R1.1 补强） | 版本不可变、指纹/规则/词表/目录快照入输入；`catalog_snapshot_json` 持久化完整历史目录快照，历史 M3 只读快照不查当前目录；同输入确定性输出 |
| R10 `description` 边界 | ✅ | `description` 不参与 M2 匹配/M3 语义/快照哈希/版本触发；修改 description 不产生新映射版本（§5.1） |
| R1.1 新表字段增量 | ✅（仅 M2 表） | 仅在新增的 `jd_skill_mapping_sets` 增加 `catalog_snapshot_json JSONB NOT NULL`；不触碰 D01 九表/P1/P2 表；不新增第三张表 |
| R1.1 错误码增量 | ✅（接口预留） | 新增 `409 catalog_snapshot_stale`、`409 catalog_integrity_anomaly`（R17）；M3 契约预留 `409 mapping_catalog_stale`/`mapping_not_ready`（D03/D05 冻结并登记 D04），本轮不改 D04 |
| R17 完整性异常门控 | ✅ | `integrity_anomaly=true` 行禁止 approve/reject/select（409 catalog_integrity_anomaly）；含异常行的 draft 任何 review/confirm 均 409；只能修复目录冲突后重新 generate；不新增表/列/状态 |
| R18 M3 驳回历史完整性 | ✅ | `rejected_candidates[]` 为行级完整逻辑记录（含 mapping_status、candidates_json、match_basis_json、reviewed_at、review_note 等）；`ambiguous/rejected` 保留该历史行全部被驳回原始候选技能（整行 `reject` = 当时全部原始候选 `C`；R4 部分选择 = 全部未被选中的原始候选 `U=C\S`，均为完整 `m2.candidate.v1`）；`mapped/rejected` 保留被驳回具体技能；来源仅为 active 映射版本既有字段，不新增表/列 |
| R19/R20 Schema 与 Seed 生命周期 | ✅ | §3.3 与 §3.5 `candidates_json` 统一六字段（含必填 matched_values）；Seed 包缺席条目 = 无操作，不删除/不自动下架/不自动恢复，生命周期仅显式受控操作改变；不新增数据库字段 |
| R21 mapped + ambiguous/rejected 混合历史与状态机 | ✅（R1.4） | `ambiguous/rejected` 定义为独立历史审核记录（非未决占位、不阻塞 confirm、不可消费/不可再审核）；§3.3 跨行完整性允许 `mapped` + 1 条 `ambiguous/rejected` 共存，仍禁止 `mapped` 与 `unmapped`/`ambiguous-needs_review` 占位混存；§3.4.2/§4.4/§5.4/§6.1 冻结非异常 R4 部分选择：`select` 选中集合 `S` → `mapped/high/manual_selection/approved`，`U=C\S` 非空 → 独立 `ambiguous/low/technology_candidate/rejected` 历史行（`candidates_json` 为 `U` 完整快照、原 R4 `match_basis_json` 不裁剪；`U=∅` 无历史行）；整行 `reject` 保留全部原始候选且无 mapped 行；R2/R3 `integrity_anomaly=true` 行仍受 R17 门控永不可达 rejected/active；`uq` 索引、21 CHECK 元组、summary/`resolution_status` 优先级不新增/不变；§9 新增 T-D02-P12/P13/N17/B9/I8 并改写 I4/I6/I7/N6/N9；不新增表/列/状态 |
| ADR-P3-005（单用户） | ✅ | 无账号/多用户隔离，不新增归属字段 |
| ADR-P3-006（P2 证据信任模型） | ✅ | 不修改 P2 任何表/状态/信任模型；M2 不消费 P2 工程证据 |
| ADR-P3-010（可替换 LLM Provider） | ✅ | M2 不使用 LLM；未来若用须独立设计，不影响本规则确定性 |
| D04 展示/枚举/错误码 | ✅（接口预留） | 目录枚举/错误码由 D04 `errors.codes` 与 `enums.*` 目录承接；映射状态/方法/置信度/审核状态需在实施时登记中文枚举标签；本轮不改 D04 |
| P2 冻结契约/迁移 0001–0006 | ✅ | 未修改任何 P1/P2 代码、契约、迁移；未创建 0007/ORM/HTTP |
| Git/DB 边界 | ✅ | 仅新增 `docs/p3/` 的 R1.4 文档与 R1.4 回执；保留 R1/R1.1/R1.2/R1.3 全部历史文件未改；不执行 Git 写操作/数据库操作 |

> 与 D01 的一处边界说明：D01 §5.6 写明若审核流程确需中间态须先提交 D01 设计变更；D02 据此**不引入目录 `pending_review` 状态**，同时通过"用户自建写入即 active + 审核不通过走 deprecate + 全链路 active 过滤 + 未来新增状态仍只放行 active"满足"审核未通过条目隔离/未 active 不可消费"要求。若架构师认为产品必须"先审后上架"，需在复审意见中要求 D01 变更提案，D02 不擅自扩展状态。

---

## 9. 测试设计矩阵（正向 / 反向 / 边界；均为待实施设计，未执行）

### 9.1 D02-A 技能目录治理测试

| 用例 ID | 类型 | 场景 | 预期结果 |
|---|---|---|---|
| T-D02-A-P1 | 正向 | 创建 `user_created`：合法 `skill_key`、中文名称、12 类之一、别名含大小写/全半角重复项 | 201；`origin='user_created'`、`status='active'`、`taxonomy_version='1.0'`；别名按 §2.5 去重且不与自身 name/skill_key 重复；读回按 `skill_key` 排序 |
| T-D02-A-P2 | 正向 | 编辑 `user_created` 的 name/description/category/aliases；编辑不改变 `id`/`skill_key`/`origin`/`status`/`created_at` | 200；更新字段生效；不可变字段不变；其他条目不受影响 |
| T-D02-A-P3 | 正向 | `user_created` active → deprecate → restore（改名/别名清理后仍不冲突） | 废弃后 `status='deprecated'`，列举默认 active 不返回；恢复后 `status='active'` 重新可被 M2 候选与可选列表返回；全程 `origin='user_created'`、无新列 |
| T-D02-A-P4 | 正向 | 内部种子导入：新 seed 条目、重复导入幂等、按 `skill_key` 更新 name/category/aliases，且更新后全目录无冲突 | 首次插入 `origin='seed'`、`status='active'`；重复导入不重复插入/不产生新 id；受控字段更新；导入后全目录 token 复检通过；整批原子 |
| T-D02-A-P5 | 正向 | 目录写接口同一 `Idempotency-Key` 同 body 重放：`POST /skills` 成功创建后重试；`PATCH`/`deprecate`/`restore` 成功重试 | 首次 201/200；重试返回完全相同的原 status/原响应（含同一 `id`/`status`/`updated_at`），不产生重复条目、不误报 `409 catalog_conflict`；`idempotency_records` 各仅 1 条 |
| T-D02-A-P6 | 正向 | Seed v1 导入成功（`operation='skills.seed_import'`、`idempotency_key='seed:1.0'`、`request_hash=seed_package_hash`）后，同 `seed_version=1.0` 同包内容重复导入（R11） | 幂等命中同 hash：直接重放原导入结果/响应；不重复读取/修改目录、不触发冲突检查；seed 条目 `updated_at` 不变；`idempotency_records` 仅 1 条 |
| T-D02-A-P7 | 正向 | Seed v1 导入后发布 Seed v2（合法改名/别名/分类变更，且与当前目录无冲突）导入（R11） | 使用新幂等身份 `idempotency_key='seed:2.0'`，不与 v1 记录冲突；导入后全目录复检通过；目录按 v2 更新且原子提交；新增 v2 幂等记录；v1 幂等记录保留 |
| T-D02-A-B4 | 边界（生命周期，R20） | Seed v1 含 `skill.a`（active）与 `skill.d`（此前显式受控下架为 deprecated）；Seed v2 的 `skills` 数组仅含 `skill.b`、不含 `skill.a` 与 `skill.d`；另一用例 v2 重新列出 `skill.d` 但未显式 restore；另执行显式受控 deprecate/restore `skill.a`/`skill.d` | 缺席的 `skill.a` **不删除、不自动 deprecated**：保持 `active` 且全部字段/`updated_at` 不变；`skill.d` 保持 `deprecated`，即使重新出现在 `skills` 数组也只按需更新受控元数据而不自动恢复 active；Seed 导入绝不静默改变任何既有条目生命周期；只有显式受控 deprecate/restore 操作才改变 `status`，且仍在目录锁内全目录复检并原子提交 |
| T-D02-A-N1 | 反向 | 公开接口 PATCH/deprecate/restore `seed` 条目；请求体携带 `origin='seed'`/`status='pending_review'`/`owner_id`/`created_by` | `403 seed_skill_immutable`（seed 写）；`422 validation_error`（未允许字段，`extra=forbid`）；无任何状态/列被创建或修改 |
| T-D02-A-N2 | 反向 | 新 `user_created` 的 `skill_key` 与已有 seed/user_created（含 deprecated）相同 | `409 catalog_conflict`，`details.reason='skill_key'`，返回 `existing_skill_ids`；不写入、不自动恢复旧条目 |
| T-D02-A-N3 | 反向 | 新 `user_created` 规范化 name/alias 撞 seed（大小写/全半角/多余空白变体） | `409 catalog_seed_conflict`；seed 行完全未变（name/category/aliases/status/updated_at）；不静默合并 |
| T-D02-A-N4 | 反向 | 新 `user_created` 规范化 name/alias 撞另一 `user_created`（active 或 deprecated） | `409 catalog_conflict`，`details.reason='name_or_alias'`；提示恢复既有 deprecated 条目但不自动恢复 |
| T-D02-A-N4b | 反向 | 对称冲突（R1）：新 `user_created` 的 `skill_key` 等于已有 active/deprecated `seed` 或 `user_created` 的规范化 name/alias | 撞 `seed` → `409 catalog_seed_conflict`；撞 `user_created` → `409 catalog_conflict`；`details.reason='name_or_alias'`；不写入；与“name/alias 撞 key”规则对称 |
| T-D02-A-N5 | 反向 | 非法输入：大写/空格 `skill_key`、超长 key（151）、空/纯空白 name、category 不在 12 值、aliases 非数组/超 20 项/含空串、description 超 2000、重复状态动作 | `422 validation_error` 或 `409 invalid_state_transition`；不产生部分写入 |
| T-D02-A-N6 | 反向 | 废弃 `user_created` 后被排除在所有可消费入口：`GET /api/v1/skills` 默认列表、M2 生成候选、`select` 审核目标、M3 消费过滤 | 均不包含该 `deprecated` 条目；M2 不生成其映射行；对 deprecated 技能 `select` 返回 `422 skill_deprecated`；若 draft 生成后某 mapped 技能被 deprecated，confirm 因目录快照哈希不一致返回 `409 catalog_snapshot_stale`（要求重新生成） |
| T-D02-A-N7 | 反向 | 尝试物理删除接口（DELETE /api/v1/skills/{id}）或数据库物理删除 | 无该接口（404/405）；设计/迁移不提供删除；目录历史保留 |
| T-D02-A-N8 | 反向 | 并发创建相同 `skill_key` 或规范化同名/别名（两请求并行） | 事务级 advisory lock 串行化 + UNIQUE 兜底：一个成功、另一个 `409 catalog_conflict`；无重复条目 |
| T-D02-A-B1 | 边界 | 别名恰好与自身 name 规范化相同、别名列表全为空/全重复、name 全角/半角混合、别名 1 字符/100 字符、skill_key 1 字符/150 字符边界 | 按规则去重/剔除后合法保存；边界长度按规则接受/拒绝；规范化碰撞全部拦截 |
| T-D02-A-B2 | 边界 | 目录中新增 active 条目后重新生成映射：旧 active 映射版本不变且仍可读；新 draft 的 candidates/hash 包含新条目；确认后旧 active → superseded | 旧版本行/指纹完全不变；新版本 `catalog_snapshot_hash` 不同、`version=旧+1`；active 唯一 |
| T-D02-A-N9 | 反向 | 同 `Idempotency-Key` 不同 body/hash 调用创建/编辑/废弃/恢复；或两个并发同 key 创建请求 | 不同 hash → `409 idempotency_conflict`；并发同 key 同 hash：事务串行/锁内复核后恰好 1 次写入，另一请求重放原始 201/200（不出现 409 catalog_conflict）；失败事务不写幂等记录 |
| T-D02-A-N10 | 反向 | 同 `seed_version=1.0` 但包内容不同（名称/别名/分类/description/别名顺序等任一变化）再次导入；或并发同版本一包成功一包不同（R11） | 同版不同 `seed_package_hash` → `409 idempotency_conflict`（`details.reason='seed_version_conflict'`）；整批不写入、不更新目录、不覆盖原幂等记录；目录所有字段/`updated_at` 不变；要求发布新 `seed_version` |
| T-D02-A-B3 | 边界 | 种子包内同名/别名冲突、重复 `skill_key`；种子新增/更新 `name` 或别名与现有 `user_created`（active/deprecated）冲突；种子更新与另一 `seed` 名称/别名冲突；`seed` 更新撞 `user_created` `skill_key` | 一律整批拒绝并回滚（原子）：报告冲突清单；现有 `seed` 与 `user_created` 的所有字段/`updated_at`/状态完全不变；无部分插入/更新；不提供跳过冲突项选项 |

### 9.2 D02 映射规则测试

| 用例 ID | 类型 | 场景 | 预期结果 |
|---|---|---|---|
| T-D02-P1 | 正向 | confirmed 分析含 1 个 Requirement：`capability_key` 与 active skill `skill_key` 精确相等 | 生成 draft：`mapped/exact_key/high/not_required`，`skill_id` 正确，`match_basis_json` 记录 R1 与键值；无需审核即可确认 |
| T-D02-P2 | 正向 | Requirement.name 精确等于唯一 active skill 的 name（区分大小写/全半角） | `mapped/exact_name/high/not_required`；`match_basis_json` 记录 R2/name |
| T-D02-P3 | 正向 | Requirement.name 精确等于唯一 active skill 的 alias（大小写不同但落在 R2 原始精确不命中？构造原始 exact alias 用例与规范化 alias 用例分别断言） | 原始精确 alias → `mapped/exact_alias/high/not_required`；仅规范化后命中 → `normalized_alias/medium/needs_review` |
| T-D02-P4 | 正向 | Requirement.name 经全半角/大小写/空白折叠后唯一命中 active skill name | `mapped/normalized_name/medium/needs_review`；审核 approve 后 `approved`，确认 → active，可消费 |
| T-D02-P5 | 正向 | Requirement.technologies 含 `LangGraph` 且唯一/多 active skill 别名含该技术 | `ambiguous/technology_candidate/low/needs_review`，`candidates_json` 含全部候选与 `matched_field='technology'`、`matched_value`（去重升序标签中字典序最小者）、`matched_values`（全部去重升序规范化技术标签数组，R19）；不自动 mapped；审核 select 一个或多个 active 技能 → 对应 mapped/approved/manual_selection/high；若原始候选未全部选中，按 R21 另保留未选中原始候选的独立 `ambiguous/low/rejected` 历史行（见 T-D02-P12/P13） |
| T-D02-P6 | 正向 | 人工 `select` 多选（同一 Requirement 选 2 个 active 技能；含 R4 原始候选恰为这 2 个且全部选中、以及 R5 人工补映射多选）与多 Requirement 选中同一技能 | 同一版本生成 2 条 mapped 行（`uq(set,req,skill)` 不冲突）；同一 skill 被多个 requirement 引用允许（多对多成立）；全部 `manual_selection/high/approved`；R4 原始候选全部选中时 `U=∅`、不产生 `ambiguous/rejected` 历史行（R21） |
| T-D02-P7 | 正向 | 确认 draft：无 `needs_review`、无 `deprecated` 技能、覆盖完整；旧 active 自动 `superseded` | 新版本 `active`、`confirmed_at` 非空；旧 active `superseded`；每分析 active 唯一；响应含完整 `content_fingerprint` |
| T-D02-P8 | 正向 | 相同 confirmed 分析 + 未变 active 目录 + 相同规则版本，重复生成（两次不同事务/先 supersede 旧 draft），R8 修正 | 两次 `catalog_snapshot_hash`、`catalog_snapshot_json`、`input_fingerprint` 完全相同；逻辑映射行内容（需求→技能/方法/置信度/审核状态/候选/依据）及排序完全相同；`version` 分别为 1、2（不同）；因 `content_fingerprint` 输入包含 `version`，两次 `content_fingerprint` **不同**；行 UUID 不参与哈希 |
| T-D02-P9 | 正向 | 重新生成新版本后新草案包含新分析的 requirements；旧 active 版本保留历史 | 旧版本行完全不变可读；新版本 `version=2`；新分析 `analysis_id` 独立版本序列从 1 开始 |
| T-D02-P10 | 正向 | R5 `unmapped + not_required` 行在 draft 中调用 `review` 的 `action='select'`（含单选与多选 active 技能），R3/R15 | 占位行转为 `mapped/high/manual_selection/approved`；多选时首技能更新占位行、其余插入；`match_basis_json.rule_id='MANUAL'` 保留原 R5 信息，`selected` 只含 `skill_ids` 与 `requirement_id`（**不含 `source_row_id` 或行 UUID**）；不再有 `unmapped` 占位；`content_fingerprint` 重算且不受行 UUID 影响；可确认并 M3 消费；不调用 select 则保持 `unmapped` 可确认 |
| T-D02-P11 | 正向 | 映射 generate/ review / confirm 同一 `Idempotency-Key` 同 body 成功重试（R7） | 首次 201/200 后重试返回原 status/原响应体（含同一 set/row 内容），不新建版本/行、不重复审核/确认；幂等记录 1 条；`409 idempotency_conflict` 仅在同 key 不同 hash 时出现 |
| T-D02-N1 | 反向 | 对 `draft` 或 `superseded` 的 P1 analysis 生成映射 | `409 analysis_not_confirmed` / `409 analysis_superseded`；无 mapping set/行写入 |
| T-D02-N2 | 反向（防御性异常夹具，R12/R17） | **R12 防御分支夹具**：健康写入路径无法构造；通过直接数据库写入/受控历史脏数据夹具（绕过公开目录 API 与 Seed 导入）制造两个不同 active 技能 token 规范化交集，使 R1 无命中但 R2 命中两个技能同名/别名 | `ambiguous/low/needs_review`，`skill_id=NULL`，`candidates_json` 含全部候选（按 skill_key 排序），`match_basis_json.result='multiple'` 且 `integrity_anomaly=true`；不自动任选；不生成 mapped 行；未审核时 confirm → **`409 catalog_integrity_anomaly`**（先于 needs_review 门控）；对该 draft 行 select/approve/reject → `409 catalog_integrity_anomaly` 且原行不变；同时正常 API/Seed 尝试写入该夹具必须被 409 拒绝（证明正常路径不可达） |
| T-D02-N3 | 反向（防御性异常夹具，R12/R17） | **R12 防御分支夹具**：直接数据库/受控历史脏数据制造两个 active 技能规范化同名/别名交集，使 R3 规范化多候选冲突；另验证正常路径无法产生 | `ambiguous/low/needs_review`，候选齐全且稳定排序，`integrity_anomaly=true`；不得仅取第一个；未审核 confirm → `409 catalog_integrity_anomaly`；人工 select 该行 → `409 catalog_integrity_anomaly` 且不被清除；正常公开 API/Seed 导入构造同 token 冲突一律 `409` 拒绝 |
| T-D02-N16 | 反向（R17 绕过防护） | 完整性异常 draft 上：① 对异常行执行 approve/reject/select；② 对同一 draft 普通行执行 review；③ 模拟/直接数据库篡改清除该行 `needs_review`（改为 `approved`/`mapped` 或尝试改写 `match_basis_json` 但保留 `result="multiple"`/`integrity_anomaly=true` 谓词）后调用 confirm；④ 修复目录 token 冲突后对**旧异常 draft** 调用 confirm；⑤ 再重新 generate 新版本 | ① ② 均 `409 catalog_integrity_anomaly`，行状态/`review_status`/`match_basis_json`/`candidates_json`/`reviewed_at`/`content_fingerprint` 与 draft `updated_at` 完全不变，不写幂等成功记录；③ confirm 仍 **`409 catalog_integrity_anomaly`**（不切换 active、不 supersede 旧 active、不改 draft），证明人工 select/篡改不能绕过门控；④ 旧异常 draft 仍 409；⑤ 修复后重新 generate 得健康目录快照与正常 R2/R3 结果（无 integrity_anomaly），旧异常 draft 已 superseded，新 draft 才可正常审核/确认 |
| T-D02-N4 | 反向 | R4 技术标签命中多个技能、或命中 1 个技能 | 均为 `ambiguous/low/needs_review`（技术标签永不自动映射）；候选正确；无 mapped 自动行 |
| T-D02-N5 | 反向 | R5 无任何命中；Requirement 的 `source_type='inferred'`、`requirement_type='unspecified'`、重要性 `unknown` | 仍生成 `unmapped/none/none/not_required` 行（不因类型/重要性跳过）；`candidates_json=[]`；active 版本中保留该行；summary 含未映射 requirement ID；不得静默丢弃 |
| T-D02-N6 | 反向（R18/R21） | 整行审核 `reject`：`mapped/medium`（R3 唯一）reject 与非异常 R4 `ambiguous`（原始候选 B、C）整行 reject；另对 R2/R3 `integrity_anomaly=true` 的 ambiguous 行尝试 reject（R17 对照） | `mapped/medium` → `mapped/medium/rejected`（保留 `skill_id` 作历史，`reviewed_at` 非空），该 Requirement 无其他行 → `resolution_status='rejected_only'`；非异常 R4 `ambiguous` → 1 条 `ambiguous/low/technology_candidate/rejected`（`skill_id=NULL`，`candidates_json` 完整保留**全部原始候选 B、C**的 `m2.candidate.v1` 快照，原 R4 `match_basis_json` 完整不变，`reviewed_at` 非空），不产生 mapped 行、不另插历史行，该 Requirement 无 mapped 行 → `resolution_status='ambiguous'`；两者 confirm 后均保留在 active 版本，`rejected_candidates[]` 完整进入 M3，`row_counts.rejected_rows` 分别 +1、`unresolved_count` 正确 +1，不得静默删除或计为 matched；R17 异常行 reject → `409 catalog_integrity_anomaly` 且行/指纹不变 |
| T-D02-N7 | 反向（含 R21 部分选择非法输入） | 审核 `select` 传入不存在/已 `deprecated` 的技能；或空 `skill_ids`；或 `needs_review` 行上调用 `approve` 对 ambiguous；或 R4 `ambiguous` 部分选择 `skill_ids` 同时含 1 个 active 与 1 个 deprecated/不存在技能 | `404 skill_not_found` / `422 skill_deprecated` / `422 validation_error` / `409 invalid_state_transition`；原行状态、`candidates_json`、`match_basis_json`、`updated_at`/`content_fingerprint` 不变；非法部分选择整笔回滚，不产生任何 mapped 行或 `ambiguous/rejected` 历史行，不写幂等成功记录 |
| T-D02-N8 | 反向 | 对 `active`/`superseded` 映射版本调用 review 或 confirm；对 `confirmed` 后尝试修改行 | `409 invalid_state_transition`（或 `mapping_set_not_draft` 语义统一为 `invalid_state_transition`）；active/superseded 行不可变 |
| T-D02-N9 | 反向（跨行完整性，R21 对照） | 确认前映射版本内某 Requirement 同时存在 mapped 行与 `unmapped/not_required` 占位行，或 mapped 行与 `ambiguous/needs_review` 未决行；或某 Requirement 完全无行；或行 requirements 不属于该分析（对照合法：mapped 行 + 至多 1 条独立 `ambiguous/rejected` 历史行，见 T-D02-P12/I6） | 完整性校验失败 `422 mapping_integrity_error`；确认回滚；draft 保留可修正/重新生成；`mapped` + `ambiguous/rejected` 历史行共存不触发本错误、不阻塞 confirm |
| T-D02-N10 | 反向 | 客户端在生成/审核/确认请求体夹带 `mapping_rule_version`、`status`、`confidence`、`owner_id` 等字段；或尝试直接设置 `review_status='approved'` | `422 validation_error`（`extra=forbid`）；服务端不信任客户端审核/置信度/规则版本覆盖 |
| T-D02-N11 | 反向 | 映射生成/审核/确认请求未带 `Idempotency-Key`；同 key 不同 body | 缺少 key → 422/400（按 D05 统一，建议 `422 validation_error`）；同 key 不同 hash → `409 idempotency_conflict`；同 key 同 hash → 重放原响应，不重复建版本/行 |
| T-D02-N12 | 反向 | 确认后某 mapped 技能被 deprecated；随后新 M3 消费 / 新 generate / 历史分析读取（R5/R9） | 旧 active 映射版本行与 `catalog_snapshot_json` 不变；新 M3 因当前目录快照哈希 != active 映射 `catalog_snapshot_hash` → `409 mapping_catalog_stale`（不得消费旧映射/不得混用当前目录）；旧历史 gap 分析仍只读其冻结快照可复现；新 generate 不再把 deprecated 作为候选，生成并确认新版本后旧版本保留 superseded |
| T-D02-N14 | 反向 | `unmapped + not_required` 行调用 `approve`/`reject`；`mapped+medium` 行调用 `select` 空 `skill_ids` 或已 deprecated 技能；R3 路径非法动作 | `unmapped` 行 approve/reject → `409 invalid_state_transition`；其余分别 `422 validation_error` / `422 skill_deprecated`；原行与 `content_fingerprint` 不变 |
| T-D02-N15 | 反向 | Draft 生成后目录发生变化（新增匹配原未映射需求的新 active 技能 / 编辑已有技能 name/alias / 废弃某 mapped 技能 / 恢复 deprecated 技能），随后尝试 confirm（R5） | confirm 重算当前目录快照 != draft `catalog_snapshot_hash` → `409 catalog_snapshot_stale`；不切换 active、不改 draft；要求重新 generate；新 draft 反映新目录；仅修改 `description` 的目录编辑不使 draft 过期（R10 `description` 不参与哈希） |
| T-D02-N13 | 反向 | 任何代码/规则路径尝试调用 LLM/外部嵌入/相似度；请求/响应非法注入映射候选 | 设计无此类依赖/接口（静态检查无 LLM 调用）；API Schema 无候选覆盖字段；规则结果仅由 R1–R5 产生 |
| T-D02-B1 | 边界 | 空 requirements 的分析（P1 分析无已识别能力）生成映射 | 生成 draft `requirement_count=0`、0 行；`content_fingerprint` 稳定；confirm 允许（摘要显示 0 未映射）；不得报错崩溃 |
| T-D02-B2 | 边界 | 候选排序边界：同分多候选、中文/英文/符号 skill_key、别名大小写/全半角；requirements 乱序 `sort_order` 与同序 `capability_key` | 候选按 `(skill_key, id)`、requirements 按 `(sort_order, capability_key, id)` 稳定排序；不同输入顺序输出一致指纹 |
| T-D02-B3 | 边界 | 并发：同分析两个 generate；**同分析 generate 与 confirm 同时执行**（已有 D1 draft + A1 active，C 确认 D1、G 重新生成并发）；并发 review 与 confirm（R6） | 分析行锁 + advisory 锁串行：版本号不重复；任何合法串行结果只能是 (a) G 先：D1→superseded、新建 D2 draft、A1 保持 active、C 对 D1 返回 `409 invalid_state_transition`；或 (b) C 先：D1→active、A1→superseded、G 随后保留 D1 active 并新建 D2 draft；始终至多 1 active、不会意外清空 active、不会出现 2 active；review 与 confirm 不并发修改同集合 |
| T-D02-B4 | 边界 | `content_fingerprint` 在审核修改后重算、确认时比对：篡改/陈旧指纹夹具 | 确认检测不一致 → `409 version_conflict`，回滚不改 active；正常审核后指纹与最终内容一致 |
| T-D02-B5 | 边界 | P1 `requirements` 边界：capability_key 150 字符、name 200 字符、technologies 空数组/多项、requirement.name 与别名完全一致但分母为未 active skill（deprecated seed） | 输入长度边界按 P1 约束正常读取；deprecated 技能不进入候选，若仅 deprecated 命中则 R5 `unmapped`（不得映射 deprecated）；空技术标签不触发 R4 |
| T-D02-B6 | 边界 | 目录更新与 M2 快照读取/generate 并发（目录写新增技能 B 同时 M2 generate；目录编辑别名同时 confirm）（R5/R6） | 统一 advisory lock 串行：要么目录写先提交 → generate 读取到含 B 的新快照；要么 generate 先提交 → 目录写后完成，随后 confirm 因快照不一致 `409 catalog_snapshot_stale`；generate 永不读到“事务中途部分目录”；无死锁 |
| T-D02-B7 | 边界 | `match_basis_json`/`candidates_json` Schema 冻结校验：缺字段（含候选缺 `matched_values`）、额外字段（含 `source_row_id`）、错误 rule_id、错误 matched_field、非规范类型（如 number）；name/alias 命中 `matched_values` 非单元素或与 `matched_value` 不一致、technology 命中 `matched_values` 未去重排序/`matched_value` 非字典序最小；`integrity_anomaly` 仅允许 R2/R3 multiple=true；CHECK 组合约束非法元组（如 `mapped/normalized_name/high/not_required`、`manual_selection/medium`、`unmapped/needs_review`、`ambiguous/approved`、`mapped/exact_key/rejected`） | 服务层按 §3.5 与 §3.3 同一 Schema（六字段必填 `skill_id/skill_key/name/matched_field/matched_value/matched_values`）生成/校验，非法 JSON Schema 拒绝（`422 validation_error`/内部异常）；数据库 CHECK 拒绝所有非 §3.3 表内允许组合；**§3.3 允许的 21 个具体元组全部逐一通过**；非法组合全部拒绝；确认前内容指纹覆盖 JSON canonical 形式且不含行 UUID/`source_row_id` |
| T-D02-B8 | 边界 | 锁顺序与幂等复核位置验证（R13）：对目录写、Seed 导入、generate、review、confirm 分别以事务日志/锁等待测试断言执行顺序 | 均严格按 §6.3 步骤 1→2→3→4→5→6→7→8→9（目录/Seed 跳过 5–7）；**锁内幂等复核发生在 advisory lock 之后、任何 `jd_analyses`/mapping 表行锁之前**；不存在先锁表再复核幂等的路径；并发同 key 请求等待后由步骤 4 命中重放/冲突 |
| T-D02-P12 | 正向（R21 部分选择） | 非异常 R4 技术候选行（`ambiguous/technology_candidate/low/needs_review`，原始候选为 B、C、D 三个 active 技能，`candidates_json` 按 `(skill_key, id)` 排序）；`action='select'`、`skill_ids=[B,C]`、带 `note` | 原占位行转为 mapped 行并插入另一 mapped 行：共 2 条 `mapped/high/manual_selection/approved`（`skill_id` 分别 B、C，`candidates_json=[]`，`reviewed_at` 非空且 `review_note=note`），每条 `match_basis_json.rule_id='MANUAL'`、`action='select'`、`original` 保存原 `ambiguous/technology_candidate/low/R4` 与**完整原始候选快照 B/C/D**（`candidates_snapshot`，六字段齐全）、`selected.skill_ids` 为升序 `[B,C]`、`selected.requirement_id` 为稳定逻辑标识（无行 UUID）；另恰有 1 条独立历史行 `ambiguous/low/technology_candidate/rejected`、`skill_id=NULL`、`candidates_json` **仅含未被选中的 D** 的完整 `m2.candidate.v1` 六字段快照（按原顺序）、`match_basis_json` 原样保留原 R4 完整依据（原 `input` 与 B/C/D 全部 `matches`，不裁剪）、`reviewed_at` 与 mapped 行同为本次审核时间、`review_note=note`；无任何 `needs_review` 行；`content_fingerprint` 重算且不受行 UUID 影响；confirm 成功 → active；summary `matched_count=1`、`unresolved_count=0`，`row_counts.mapped_effective=2`/`ambiguous_rows=1`/`rejected_rows=1`；M3 `resolution_status='matched'`、`effective_mappings[]` 仅 B、C、`rejected_candidates[]` 含 D 的完整历史记录（D 不计入有效匹配） |
| T-D02-P13 | 正向/边界（R21 全部选中） | 非异常 R4 行原始候选 B、C；`action='select'`、`skill_ids=[X,B,C]`（X 为不在原候选中的另一 active 技能）或 `skill_ids=[B,C]` | 每个选中技能各得 1 条 `mapped/high/manual_selection/approved`（B、C、必要时 X；各行 `MANUAL.original.candidates_snapshot` 均为替换前原始候选 B/C 的完整快照，`selected.skill_ids` 为升序全部所选、`reviewed_at`/`review_note` 同写）；未被选中的原始候选集合 `U=C\S=∅`，**不插入** `ambiguous/rejected` 历史行，无 `skill_id IS NULL` 行；confirm 成功 → active，`row_counts.rejected_rows=0`、`ambiguous_rows=0`；M3 `rejected_candidates[]` 为空、该 Requirement 为 `matched`；X 若被选亦为人工选择有效映射（不要求 `S⊆C`） |
| T-D02-N17 | 反向/边界（R21 部分选择结果状态机与原子性） | ① 对 T-D02-P12 产生的独立 `ambiguous/low/rejected` 历史行再次调用 `approve`/`reject`/`select`（含传入 active 技能）；② 对部分选择产生的 `mapped/high/manual_selection/approved` 行再次调用任何审核动作；③ 对 T-D02-N6 整行 reject 后的 `ambiguous/rejected` 行调用 `select`；④ 部分选择请求的 `skill_ids` 混入 1 个有效 active 与 1 个 deprecated/不存在技能；⑤ 对 T-D02-P12 成功部分选择的同一 draft 调用 confirm | ①②③ 均 `409 invalid_state_transition`，行状态/`candidates_json`/`match_basis_json`/`reviewed_at`/`review_note`/`content_fingerprint`/draft `updated_at` 均不变，不写幂等成功记录；④ `422 skill_deprecated`/`404 skill_not_found`，整笔事务回滚：原 `ambiguous/needs_review` 行、`candidates_json`、`match_basis_json`、`updated_at`/`content_fingerprint` 不变，无任何 mapped 行或历史行写入，不写幂等记录；⑤ confirm 成功（历史行 `review_status='rejected'` 非未决、不阻塞；跨行完整性允许 mapped + 1 条 ambiguous/rejected 历史行共存），不出现 `mapping_review_incomplete`/`mapping_integrity_error` |
| T-D02-B9 | 边界（R21 部分选择集合差 `U=C\S` 与唯一索引） | 非异常 R4 原始候选集合 `C` 大小 1/2/3：① `C={B}` 且 `select [B]`；② `C={B,C,D}` 且 `select [B,C]`；③ `C={B,C,D}` 且 `select [D,B]`（乱序）；④ `skill_ids=[B,B,C]`（重复，`C={B,C,D}`）；⑤ 选中的技能均不属于 `C`（如 X、Y，均 active）；⑥ 对同一 R4 行先整行 `reject` 后尝试再 `select`（终态）；⑦ 同 Requirement 映射多行后用数据库直接插入第二条 `skill_id NULL` 行（仅约束核验设计） | ①②③④：`S` 去重且与 `skill_ids` 顺序无关，mapped 行数等于 `S` 的去重元素个数；仅当 `U=C\S` 非空时恰插入 1 条 `ambiguous/rejected` 历史行，`candidates_json` 恰为 `U` 的全部原始元素（数量等于 `U` 元素个数、每个六字段完整、按原 `(skill_key, id)` 顺序、不含已选中的 `S`、无重复/无额外字段）；① `U=∅` 无历史行；② `U={D}`；③ `U={C}`；④ `U={D}` 且 mapped 仍 2 条；⑤ `S∩C=∅`、`U=C`，mapped 为 X/Y、历史行 `candidates_json` 完整保留 B/C/D；⑥ `409 invalid_state_transition`，原整行 reject 历史行/全部原始候选不变；⑦ `uq_jd_req_skill_map_set_req_unresolved` 拒绝第二条 `skill_id IS NULL` 行（保持每 Requirement 至多 1 条，无需新增索引）；所有合法路径不新增列/状态/CHECK 元组，21 个元组仍足够 |

### 9.3 D02 × D01 × D03 集成契约测试（设计）

| 用例 ID | 场景 | 预期 |
|---|---|---|
| T-D02-I1 | 目录新增 active 用户自建技能后，生成新映射版本并确认；检查 M3 输入清单 | `catalog_snapshot_hash` 变化、`version` 递增、`content_fingerprint` 变化；M3 输入契约含 mapping_set_id/version/content_fingerprint/rule_version/taxonomy_version/catalog_snapshot_hash；旧指纹与新指纹不同 |
| T-D02-I2 | M1 修订 `content_fingerprint` 不因目录/映射变化而改变；M3 `input_fingerprint` 因映射版本变化而改变 | M1 指纹不变（D01 §9.1 不纳入目录/映射）；同一 M1+JD 分析换映射版本后 M3 输入指纹必不同（D03 落地验证） |
| T-D02-I3 | 未映射 Requirement 在 active 映射版本中保留并进入 M3 输入快照 | D03 snapshot 含该 requirement 的 `resolution_status='unmapped'`；M3 不把它计为已匹配技能，也不得删掉该 Requirement；`matched_count + unresolved_count = requirement_count` 恒等 |
| T-D02-I4 | 被驳回的唯一 medium 映射（`mapped/medium/rejected`）进入 M3 未解决语义与历史（R4/R18；经正常合法转换构造） | 正常状态转换：R3 唯一 `mapped/medium/normalized_name` 或 `mapped/medium/normalized_alias`（`needs_review`）行整行 `reject` → 该 Requirement 仅 1 条 `mapped/medium/.../rejected`（保留 skill_id、`reviewed_at`），无有效 mapped 行、无其他行；confirm 进入 active 后 M3 输入快照 `resolution_status='rejected_only'`、`rejected_candidates[]` 保留该技能/方法/置信度/原 `match_basis_json`/时间等完整行记录；`unresolved_count` 与 `rejected_count`/`rejected_rows` 正确 +1，`matched_count` 不增；D03 不得删除该 Requirement 或将其计为有效匹配。正常合法路径下该行不与有效 mapped 行共存（matched + 驳回历史混合仅来自非异常 R4 部分选择，见 T-D02-I6/I7）；若异常历史数据中另有有效 mapped 行，则仍按 §4.4 优先级归 `matched` 并保留其 rejected 记录 |
| T-D02-I5 | 历史映射可复现（R9/R10）：确认 active 后目录技能改名、改分类、改别名、改 description、废弃；读取旧映射与历史 M3 快照 | 旧映射版本仍通过 `catalog_snapshot_json` 还原旧 `name`/`aliases`/`category`/`skill_key`/`taxonomy_version`；历史 M3 结果与 `input_fingerprint` 不变；不得读取当前 `skill_catalog` 的改名后属性替代旧快照；仅改 description 不触发新版本，也不影响任何历史/当前指纹 |
| T-D02-I6 | 同一 Requirement 同时存在有效映射与被驳回历史（R14/R18/R21；**经正常合法部分选择构造**）：完整 R4 技术候选行原始候选 A、B（`ambiguous/low/technology_candidate/needs_review`），执行 `action='select'`、`skill_ids=[A]` 后 confirm | 合法状态转换结果：A 为 `mapped/high/manual_selection/approved`（`MANUAL.original.candidates_snapshot` 含完整 A/B，`selected.skill_ids=[A]`），B 为独立历史行 `ambiguous/low/technology_candidate/rejected`（`skill_id=NULL`、`candidates_json` 仅含 B 的完整 `m2.candidate.v1` 六字段快照、原 R4 `match_basis_json` 保留原 `input` 与 A/B 全部 `matches`、`reviewed_at`/`review_note` 为本次审核）；confirm 无 `needs_review` 成功进入 active。M3 `resolution_status='matched'`（存在 ≥1 有效映射），`matched_count` 计入该 Requirement；`effective_mappings[]` 仅含 A；**`rejected_candidates[]` 必须包含 B 的完整行级逻辑记录**（`requirement_id`、`resolution_status='matched'`、`mapping_status='ambiguous'`、`skill_id=null`、`skill_key=null`、`name=null`、`match_method='technology_candidate'`、`confidence='low'`、`review_status='rejected'`、`taxonomy_version`、`mapping_rule_version`、完整 `candidates_json` 含 B、完整 `match_basis_json`、`reviewed_at`、`review_note`）；B 不计入有效匹配或能力命中；`row_counts.mapped_effective=1`、`ambiguous_rows=1`、`rejected_rows=1`；D03 不得因 Requirement 最终 matched 或 `skill_id=NULL` 而丢弃 B 历史 |
| T-D02-I7 | 部分选择保留多候选被驳回历史（R18/R21；**经正常合法部分选择构造**）：完整 R4 技术候选行原始候选 A、B、C（`ambiguous/low/technology_candidate/needs_review`），执行 `action='select'`、`skill_ids=[A]` 后 confirm | 结果：1 条 `mapped/high/manual_selection/approved`（A；`MANUAL.original.candidates_snapshot` 为替换前完整 A/B/C，`selected.skill_ids=[A]`）+ 1 条独立历史行 `ambiguous/low/technology_candidate/rejected`（`skill_id=NULL`、`skill_key=null`、`name=null`、`match_method`/`confidence='low'`、`candidates_json` **完整包含未被选中的 B 与 C** 两个候选的 `m2.candidate.v1` 六字段 `skill_id/skill_key/name/matched_field/matched_value/matched_values`，按原 `(skill_key, id)` 排序，不含已选中的 A；`match_basis_json` 原样保留原 R4 完整 `input` 与 A/B/C 全部 `matches`；`reviewed_at`/`review_note` 非空）；confirm → active 成功，`resolution_status='matched'`，`effective_mappings[]` 仅含 A、有效行只计 A，`row_counts.mapped_effective=1`/`ambiguous_rows=1`/`rejected_rows=1`；M3 `rejected_candidates[]` 完整保留该历史行，D03 可据其完整还原被驳回的 B、C，且 B、C 均不计入能力匹配或有效命中，A 不出现在 `rejected_candidates[]` |
| T-D02-I8 | 整行驳回 R4 的多候选历史（R18/R21 对照；正常合法转换）：R4 原始候选 B、C，`action='reject'` 整行（不 select） | 仅 1 条 `ambiguous/low/technology_candidate/rejected`（`skill_id=NULL`，`candidates_json` 完整保留 B、C 两者，原 R4 `match_basis_json` 原样不改写，`reviewed_at`/`review_note` 已写）；无 mapped 行；confirm 成功进入 active（`rejected` 非 `needs_review`）；M3 `resolution_status='ambiguous'`、`matched_count` 不增、`unresolved_count`/`ambiguous_count`/`row_counts.rejected_rows` +1；`rejected_candidates[]` 完整保留 B、C，不得丢弃任一候选或只留 `skill_id=NULL` |

---

## 10. 假设、未决与设计决策提案

### 10.1 假设

- H-01：P1 `jd_analyses.status='confirmed'` 的分析内容（`requirements`）在创建后不被修改（P1 历史不可覆盖原则），因此映射可基于 `analysis_id` 稳定复现。
- H-02：P3.0 `skill_catalog.taxonomy_version` 固定 `"1.0"`，与 P1 taxonomy v1 对齐；未来词表升级独立设计。
- H-03：目录体量/映射体量在单用户工作区下较小，目录写事务使用 advisory lock 串行化可接受。
- H-04：D05 实施 M2 时复用既有 `idempotency_records` 表与幂等/错误响应约定（`{code,message,request_id}`），不新建幂等表。
- H-05：D03/M3 会按 §5.4 契约将映射版本标识与目录快照/哈希纳入 `input_fingerprint` 与输入快照，并按 active 与有效映射过滤消费；新 M3 分析前执行目录新鲜度校验。
- H-06：目录体量较小，所有目录写与 M2 generate/confirm/review 统一通过事务级 `pg_advisory_xact_lock(hashtext('skill_catalog_governance'))` 串行，在单用户工作区下可接受；不依赖 READ COMMITTED 自动跨语句快照。
- H-07：R1.1 仅新增 M2 表 `jd_skill_mapping_sets.catalog_snapshot_json` 一列，不新增第三张表；不修改 D01 九表/P1/P2 表结构。历史快照恢复由 `catalog_snapshot_json` 与 D03 输入快照引用保证。

### 10.2 剩余未决（供架构师 D02 复审确认，非擅改项）

- U-01：M2 新表命名/字段（`jd_skill_mapping_sets`、`jd_requirement_skill_mappings`）及 `mapping_rule_version` 常量名称，最终以架构师复审与 D05 迁移设计为准。
- U-02：是否需要为目录写入/映射审核增加额外审计表或仅结构化日志；本轮不新增审计表（单用户工作区最小化）；如架构师要求可另行设计。
- U-03：种子包具体路径/格式与初始种子条目清单（D02-A 提案），由架构师复审；本文档给结构规范与示例，不提交真实业务词表全集。
- U-04：若产品要求"先审后上架"的目录流程，须提交 D01 设计变更（新增 `pending_review` 状态/字段/迁移影响）并由架构师+PO 批准；本轮**不引入**。
- U-05：是否需要 `DELETE`/作废映射版本？本轮设计为不物理删除、仅 `superseded`；D05 确认是否需要"放弃 draft"动作（当前可用重新生成自动 supersede 旧 draft，不新增删除）。
- U-06：前端 M2/M3 展示中文枚举标签（`mapping_status`/`match_method`/`confidence`/`review_status`）需在实施时登记 D04 消息目录 `enums.*` 与错误码 `errors.codes`；本轮不改 D04。

### 10.3 设计决策提案（供架构师归档参考；本轮不修改 ADR 文件）

- 建议后续可由架构师决定是否将"**M2 映射严格确定性、无 LLM 参与**"固化为新的 ADR（下一个可用编号 `ADR-P3-012`），内容可引用本设计 §4 与 §0.1 第 7 条；当前不创建/不改 `docs/adr/`，由架构师复审决定。
- 建议将"映射版本容器 `jd_skill_mapping_sets` 与关系实体 `jd_requirement_skill_mappings` 的双表结构"作为 D02 设计决策记录（ADR-P3-001 已授权独立映射实体，本设计补充版本容器以实现可复现与 active 唯一）。

---

## 11. 自检结果（R1.4）

- [x] 读取并对齐架构师 2026-12-18 D02-R1.3 复审裁决（**FAIL**；R17/R19/R20 CLOSED、**R18 PARTIAL**、D02-A PASS；新增 **D02-R21（P1）**：R18 的 matched + ambiguous/rejected 混合审核历史与跨行完整性约束、状态机冲突；仅要求 D02-R1.4 定向修订关闭 R21；D02-A 不重开；两表模型及已通过决定全部保留）。
- [x] **关闭 D02-R21 ① 独立历史记录定义**：`ambiguous/rejected` 明确为**独立历史审核记录**（终态、不可消费、不可再审核、不再是未决占位），不阻塞 confirm，可与有效 `mapped` 行共存于同一 Requirement；`needs_review` 才是未决占位。§0.1 摘要第 4/5 条、§3.3 字段说明、§3.4.2、§4.4、§5.4、§6.1 已对齐。
- [x] **关闭 D02-R21 ② 跨行完整性约束**：§3.3 跨行完整性改为——存在 ≥1 条 `mapping_status='mapped'` 行时，仅禁止 `unmapped/not_required` 与 `ambiguous/needs_review` 占位行混存；允许至多 1 条 `ambiguous/rejected` 历史行共存（R21）；不存在任何 mapped 行时必须恰有 1 条未解决载体行（`unmapped/not_required`、`ambiguous/needs_review` 或 `ambiguous/rejected`）。§5.5/§6.1/§6.4 错误语义同步（mapped + 独立历史行合法、不触发 `422 mapping_integrity_error`）。
- [x] **关闭 D02-R21 ③ R4 部分选择状态转换与 API 行为**：§3.4.2 及其状态机注释/§3.5/§4.4/§6.1/§6.3 冻结——非异常 R4 `ambiguous/low/technology_candidate/needs_review` 行 `select`：选中集合 `S`（去重、非空、全部 active）中各技能转为/拆为 `mapped/high/manual_selection/approved` 行（原占位行按 `skill_id` 升序更新为首个 mapped，其余插入；`MANUAL.original` 保存完整原始候选 `C` 与 `selected.skill_ids`）；未被选中的原始候选 `U=C\S` 非空时同事务另插入恰 1 条独立 `ambiguous/low/technology_candidate/rejected` 历史行（`skill_id=NULL`、`candidates_json` 为 `U` 的完整 `m2.candidate.v1` 六字段快照、原 R4 `match_basis_json` 原样保留、`reviewed_at`/`review_note` 同写）；`U=∅` 不插历史行；整行 `reject` 保留全部原始候选 `C` 且无 mapped 行；任何非法输入整笔回滚。`content_fingerprint` 重算，行 UUID 不入指纹。
- [x] **关闭 D02-R21 ④ 正常可达来源限制**：正常合法路径下可达的 `ambiguous/rejected` 只来自**非完整性异常**的 R4 技术候选行（`match_method='technology_candidate'`）；R2/R3 `result="multiple"` 且 `integrity_anomaly=true` 的行仍受 R17 门控（approve/reject/select 均 `409 catalog_integrity_anomaly`，confirm 一律 `409 catalog_integrity_anomaly`，永不进入 active/`rejected_candidates[]`）。§4.4 `rejected_candidates[]` 表的 `match_method`/`match_basis_json`/可达性说明已更新。`mapped/rejected` 正常合法路径为 R3 唯一 medium 行整行 reject（归 `rejected_only`）。
- [x] **关闭 D02-R21 ⑤ 约束/聚合复核**：`uq_jd_req_skill_map_set_req_unresolved`（`(mapping_set_id, requirement_id) WHERE skill_id IS NULL`）保持不变，语义更新为“至多 1 条未映射载体/未决占位/独立 `ambiguous/rejected` 历史行”，mapped 行 `skill_id` 非空不受约束，故 mapped + 1 条历史行合法；21 个 CHECK 元组不增不减（元组 #11 `ambiguous + technology_candidate + low + rejected` 已覆盖）；summary 与 `resolution_status` 优先级不变（matched > rejected_only > ambiguous > unmapped），并明确 `ambiguous_rows` 计入 `ambiguous/rejected` 历史行、`rejected_rows` 计入所有 rejected 行、部分选择后 Requirement 归 `matched` 且 `unresolved_count` 不因未选中候选历史增加；不新增表/列/索引/状态/错误码。
- [x] **关闭 D02-R21 ⑥ 测试设计**：T-D02-P5/P6、N6/N7/N9 更新；新增正向 T-D02-P12（B/C/D 选 B,C → 2 mapped + D 完整历史）、T-D02-P13（全部选中/含额外 active → 无历史行）、反向/边界 T-D02-N17（历史行与已 mapped 行不可再审核、非法部分选择原子回滚、混合 draft 可确认）、边界 T-D02-B9（`U=C\S` 大小 0/1/多、顺序/重复/非候选选择/终态/唯一索引）；T-D02-I4/I6/I7 改为经正常合法状态转换构造并新增 T-D02-I8（整行 reject R4 的多候选历史）。
- [x] 保留 R1.3 已关闭结论（R17 完整性异常门控、R19 `candidates_json` 六字段统一、R20 Seed 缺席生命周期）及 R1.2/R1.1/R1 已通过项与全部历史文件；D01 九表、P1 领域实体、两张 M2 表总体模型（`jd_skill_mapping_sets` + `jd_requirement_skill_mappings`、`catalog_snapshot_json`）、Skill Catalog 全局 token 命名空间、创建即 active 政策、R1–R5 优先级、无 LLM/Embedding 边界均未改变。
- [x] 边界遵守：仅新增/修订 `docs/p3/` 的 R1.4 设计文档与 R1.4 回执；未修改 P1/P2 代码与冻结契约、D01 九表、迁移 0001–0006、ADR、Task Registry、ADR Index；未创建 ORM/Migration 0007/HTTP API/前端代码；未执行 Git 写操作或数据库操作；未启动 D03/D05/P3.1；不自行宣布 D02 PASS。
- [x] 测试声明：§9 全部测试（含 R1.4 新增/更新的 T-D02-P12/P13/N17/B9/I8 与改写 I4/I6/I7/N6/N7/N9/P5/P6）均为待实施设计规格，本轮**未执行、未声称通过**。

> 本文件为 D02（含 D02-A）R1.4 定向修订交付，等待架构师 D02-R1.4 复审；不构成 D03/D05/P3.1 授权，不宣布 P3.0 Design Freeze。
