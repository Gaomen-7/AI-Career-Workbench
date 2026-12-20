# P3.0-D02 — M2 JD Skill Mapping 设计（含 D02-A Skill Catalog Governance）

- 任务：P3.0-D02（M2 JD Skill Mapping Design）— **R1 初稿（DRAFT FOR ARCHITECT D02 REVIEW）**
- 子任务：P3.0-D02-A（Skill Catalog Governance，纳入 D02）
- 日期：2026-12-18
- 阶段：P3.0 Architecture & Design（仅设计文档；**不创建 ORM、Migration 0007、HTTP API 或前端代码**）
- 授权依据：Product Owner 2026-12-18 正式授权启动 P3.0-D02（含 D02-A）；依据 D01-R2.3 PASS、D04-R2.3 PASS、ADR-P3-001 Accepted、Task Registry v1.3 前置依赖满足
- 仓库基线：`7e0a9bc7c82695f4c42f250d9170b1864f54d96c`（main）；数据库基线：P2 Migration `0006`（16 张业务表；P1 已含 7 张 JD 领域表）
- 关联设计：
  - `docs/p3/P3_M1_CAREER_PROFILE_DESIGN_R2.3.md`（D01-R2.3：`skill_catalog`、M1 九表、§5.6 作用域原则、§9 指纹职责）
  - `docs/p3/P3_FRONTEND_ZH_CN_I18N_R2.3.md`（D04-R2.3：zh-CN 展示、枚举与错误码目录规则）
  - `docs/p1/P1_DESIGN.md`（P1 JD Intelligence 冻结设计：`jobs`、`job_revisions`、`jd_analyses`、`requirements`、`requirement_evidence`、`idempotency_records`）
  - `docs/adr/ADR-P3-001-reuse-p1-jd-intelligence.md`（Accepted：复用 P1 JD 领域，新增 `jd_requirement_skill_mappings`）
  - `docs/p3/P3_0_TASK_REGISTRY.md`（v1.3，D02/D02-A 范围与 D05-G06 等登记）
- 本文档状态：D02 AUTHORIZED / IN PROGRESS；**不宣布 D02 PASS，不宣布 P3.0 Design Freeze，不启动 D03/D05/P3.1**

---

## 0. 摘要与不可突破边界

### 0.1 设计摘要

1. **D02-A 技能目录治理**：完全继承 D01-R2.3 `skill_catalog` 表结构与 §5.6 作用域原则，**不新增表、不改九表结构、不新增列/状态**；受控种子（`seed`）+ 用户自建（`user_created`）共存；单用户工作区共享目录，无 `owner_id`/`created_by`；`status` 仅 `active`/`deprecated`；**不引入 `pending_review` 目录持久化状态**；用户自建仅可操作 `user_created`，不得覆盖/改名/改分类/废弃 `seed`；提供创建、编辑、废弃、恢复（`deprecated → active`）的服务端目录服务与冲突处理。
2. **D02 映射领域模型**：新增两张 M2 表——`jd_skill_mapping_sets`（映射版本容器，承载版本/状态/指纹/规则与词表版本）与 `jd_requirement_skill_mappings`（Requirement ↔ Skill 关系与审核状态）。**不重建 P1 的 `jobs`/`job_revisions`/`jd_analyses`/`requirements`**，只读引用 P1 冻结实体。
3. **确定性映射**：仅消费 P1 `jd_analyses.status='confirmed'` 的分析；仅从 `skill_catalog.status='active'` 生成候选；按固定优先级（`skill_key` 精确 → 名称/别名原始精确 → 规范化名称/别名 → 技术标签候选）与固定排序执行；同一确认分析 + 同一 active 目录快照 + 同一 `mapping_rule_version` 必须产生逐字节一致的映射结果与指纹。
4. **低置信度与人工审核**：规范化唯一命中标记 `medium` 并进入 `needs_review`；多候选冲突/技术标签候选标记 `low`/`ambiguous` 并进入 `needs_review`，需人工批准、驳回或选择一个及以上 active 技能；**确认（confirm→active）前必须清空所有 `needs_review` 行**。
5. **未映射保留**：无任何候选的 Requirement 在映射版本中保留一行 `mapping_status='unmapped'`、`skill_id=NULL`、`confidence='none'`，不得静默丢弃；确认后的 active 映射版本中未映射 Requirement 仍完整可见，供 D03/M3 使用与展示。
6. **版本与可复现**：映射版本每次生成/确认形成不可变 active 快照；`mapping_set_id + version + content_fingerprint + mapping_rule_version + taxonomy_version + catalog_snapshot_hash` 必须进入 D03 `input_fingerprint` 输入清单。目录/规则变化必须产生新的映射版本，旧版本保留。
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
3. **种子导入语义（内部，幂等）**：
   - 仅处理 `skills` 数组，按 `skill_key` 排序后逐条校验：`skill_key` 正则与唯一、`name` 非空、`category` 12 值、`aliases` 数组类型/长度、`taxonomy_version` 与当前一致。
   - 新键：插入 `origin='seed'`、`status='active'`。
   - 已存在同 `skill_key` 且 `origin='seed'`：按受控种子内容更新 `name`/`description`/`category`/`aliases_json`（受控维护，允许受控改名/改分类/增删别名），但不改 `id`、`taxonomy_version`（除非词表升级单独变更）、不物理删除。
   - 已存在同 `skill_key` 且 `origin='user_created'`：**导入拒绝并报告冲突**（`seed_conflict_user_created`），不得把 `user_created` 改写为 `seed` 或静默覆盖；需人工在种子发布前解决（重命名种子键或按变更流程处理）。
   - 种子内名称/别名冲突：种子包自身校验失败，整批拒绝（原子事务回滚），不得部分导入。
   - 种子条目的下架由受控种子流程将 `status` 置为 `deprecated`（仍仅 `active`/`deprecated`），不物理删除；恢复由受控种子流程处理。
4. **种子条目运行时只读**：任何 HTTP 目录写接口不得修改/废弃/恢复 `seed` 行；M2 映射只读引用。

### 2.4 `user_created` 治理规则

#### 2.4.1 输入字段与校验

| 字段 | 创建 | 编辑 | 规则 |
|---|---|---|---|
| `skill_key` | 必填 | **不可编辑** | 符合 D01 正则 `^[a-z0-9][a-z0-9_.+-]{0,149}$`；同键全局唯一（含所有 origin/status） |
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
| 创建 | 内部种子流程 | **允许** | 目录服务 `POST /api/v1/skills`；服务端写 `origin='user_created'`、`status='active'` |
| 编辑 name/description/category/aliases | **拒绝**（内部种子流程除外） | **允许** | `PATCH /api/v1/skills/{skill_id}`（仅 `user_created`） |
| 废弃 `active → deprecated` | **拒绝**（内部种子流程除外） | **允许** | `POST /api/v1/skills/{skill_id}/deprecate` |
| 恢复 `deprecated → active` | **拒绝**（内部种子流程除外） | **允许** | `POST /api/v1/skills/{skill_id}/restore`；前置条件：当前 `deprecated` 且无名称/别名冲突（§2.6） |
| 物理删除 | 禁止 | 禁止 | 任何接口均不提供物理删除 |

> 权限主体说明：P3.0 无账号体系/多用户隔离（ADR-P3-005），当前工作区即权限主体；`user_created` 条目状态变更全部由服务端目录服务在事务中执行。不得把"工作区共享"理解为未来多用户隔离已就绪；无 `owner_id`/`created_by` 列，D02-A 不新增。

#### 2.4.3 生命周期状态机（`skill_catalog.status`）

```mermaid
stateDiagram-v2
    [*] --> active: 创建 user_created / 种子导入 seed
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
- **规范化碰撞**：规范化后相同视为同一名称/别名冲突，不因原始大小写/全半角不同而放行。

### 2.6 冲突处理矩阵（D02-A 必答）

| 场景 | 检测层 | 结果 | 说明/提示 |
|---|---|---|---|
| 新 `user_created` 的 `skill_key` 等于任意已有条目（`seed` 或 `user_created`，任何状态） | 唯一约束 + 服务端预检 | `409 catalog_conflict`，`details.reason='skill_key'`，`existing_skill_ids` | `skill_key` 永久唯一，不复用；若已有条目为 `deprecated`，提示恢复而非重复创建 |
| 新 `user_created` 的规范化 `name` 或任一别名等于 `seed` 条目的规范化 `name`/别名/`skill_key` | 服务端持锁预检 | `409 catalog_seed_conflict`，`existing_skill_ids`（seed 条目） | **不得覆盖/并入/改写 seed**；提示选择既有 seed 条目；响应仅返回既有条目引用与展示名 |
| 新 `user_created` 的规范化 `name` 或别名等于另一 `user_created` 条目（任何状态）的规范化 `name`/别名/`skill_key` | 服务端持锁预检 | `409 catalog_conflict`，`details.reason='name_or_alias'`，`existing_skill_ids` | 若既有条目为 `deprecated`，提示通过恢复接口恢复既有条目（不自动恢复） |
| 同一请求内别名彼此重复（规范化后） | 服务端规范化 | 自动去重（保留首次出现） | 不视为冲突；去重后为空则按空数组 |
| 别名与自身 `name`/`skill_key` 规范化相同 | 服务端规范化 | 自动剔除该别名 | 不视为冲突 |
| 编辑 `user_created` 使 name/alias 与任何其他条目（含 `seed`）冲突 | 服务端持锁预检 | `409 catalog_seed_conflict`（撞 seed）或 `409 catalog_conflict`（撞 user_created） | 原子拒绝，原条目不变 |
| 编辑/废弃/恢复 `seed` 条目 | 服务端 origin 校验 | `403 seed_skill_immutable` | 仅内部种子流程可维护 seed |
| 恢复 `user_created`（`deprecated → active`）时与当前其他条目冲突 | 服务端持锁预检 | `409 catalog_conflict`/`catalog_seed_conflict` | 恢复保持 `deprecated` 不变（原子回滚） |
| 客户端提交 `origin`/`status`/`id`/`owner_id`/`created_by` 等未允许字段 | Pydantic `extra=forbid` | `422 validation_error` | 公开 Schema 不暴露归属字段；禁止客户端伪造 |
| 并发两个请求创建相同 `skill_key` 或规范化同名/别名 | DB UNIQUE/服务端事务锁 | 一个成功；另一个 `409 catalog_conflict`（或串行化后冲突） | 目录治理写事务先取事务级 advisory lock（`pg_advisory_xact_lock(hashtext('skill_catalog_governance'))`）后预检；UNIQUE 约束最终兜底 |

**并发与锁顺序（目录治理）**：写事务顺序固定为：`获取 catalog 治理事务级 advisory lock` → 读取/预检规范化冲突（含 `seed` 与 `user_created` 全状态）→ 执行业务写入 → 写 `idempotency_records`（若为 HTTP 写操作）→ 提交。单用户工作区下所有目录写操作串行化，避免名称/别名冲突竞态；不修改 P1/P2 表锁顺序。

### 2.7 审核语义、未通过条目隔离与“不引入 pending_review”

1. **持久化状态边界**：`skill_catalog.status` 严格只有 `active`/`deprecated`。**本设计不新增 `pending_review`、`draft`、`rejected` 等目录状态/列**，因此当前数据模型下不存在"待审目录条目"这一持久化对象。
2. **用户自建写入即 `active`**：通过全部字段校验与冲突校验后，`user_created` 以 `status='active'` 落库（运营/审核若存在只能作为不改持久化状态的事后质量流程；不得用未定义字段模拟状态）。若架构师/PO 要求"先审后上架"，必须先提交 D01 设计变更（新增状态/列/CHECK/迁移影响）并获批；本文档不预留隐式状态。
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
  - 1 个 `requirements`（同一分析内）→ 0..N 个 `mapped` 映射行（**支持一对多技能**）；若最终无任何映射行，则必须恰有 1 行 `unmapped` 或 `ambiguous` 占位行（保证未映射保留）。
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
| catalog_snapshot_hash | CHAR(64) | NOT NULL | 服务端计算 | active 目录快照 SHA-256（小写 hex） |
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
| mapping_status | VARCHAR(20) | NOT NULL | 规则生成/审核 | `mapped` / `unmapped` / `ambiguous` |
| match_method | VARCHAR(30) | NOT NULL | 规则生成/审核 | `exact_key` / `exact_name` / `exact_alias` / `normalized_name` / `normalized_alias` / `technology_candidate` / `manual_selection` / `none` |
| confidence | VARCHAR(10) | NOT NULL | 规则生成/审核 | `high` / `medium` / `low` / `none`（离散等级，无数值分） |
| review_status | VARCHAR(20) | NOT NULL | 规则生成/审核 | `not_required` / `needs_review` / `approved` / `rejected` |
| taxonomy_version | VARCHAR(30) | NOT NULL | 生成时复制 | 技能词表版本（与所属映射版本一致） |
| mapping_rule_version | VARCHAR(30) | NOT NULL | 生成时复制 | 规则版本（与所属映射版本一致） |
| candidates_json | JSONB | NOT NULL | `'[]'` | 未决候选快照数组（`ambiguous` 非空，其余可为空数组）；元素 `{skill_id, skill_key, name, matched_field, matched_value}`，按 `(skill_key, id)` 排序 |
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
  - `match_method <> 'manual_selection' OR (mapping_status='mapped' AND confidence='high' AND review_status='approved')`
- `ck_jd_req_skill_map_candidates_array`：`jsonb_typeof(candidates_json)='array' AND jsonb_typeof(match_basis_json)='object'`
- `ck_jd_req_skill_map_nonempty_versions`：`length(btrim(taxonomy_version)) > 0 AND length(btrim(mapping_rule_version)) > 0`
- `ck_jd_req_skill_map_reviewed_at`：`(review_status IN ('approved','rejected') AND reviewed_at IS NOT NULL) OR (review_status IN ('not_required','needs_review') AND reviewed_at IS NULL)`
- `uq_jd_req_skill_map_set_req_skill`：部分唯一索引 UNIQUE(`mapping_set_id`, `requirement_id`, `skill_id`) WHERE `skill_id IS NOT NULL`（同版本同 Requirement 不可重复映射同一 Skill）
- `uq_jd_req_skill_map_set_req_unresolved`：部分唯一索引 UNIQUE(`mapping_set_id`, `requirement_id`) WHERE `skill_id IS NULL`（同版本同 Requirement 至多 1 条未决/未映射占位行）
- `ix_jd_req_skill_map_set_status`：(`mapping_set_id`, `mapping_status`, `review_status`)
- `ix_jd_req_skill_map_requirement`：(`requirement_id`)
- `ix_jd_req_skill_map_skill`：(`skill_id`)

**跨行完整性（服务层校验，确认时强制）**：对映射版本内每个 `requirements` 行：
- 若存在 ≥1 条 `mapping_status='mapped'` 行，则该 Requirement 不得同时存在 `unmapped`/`ambiguous` 占位行；
- 若不存在任何 `mapped` 行，则必须恰有 1 条 `unmapped` 或 `ambiguous` 占位行（未映射保留）；
- 所有行 `requirement_id` 必须属于 `analysis_id` 对应的 requirements；`mapping_set.analysis_id` 的 `job_revision_id` 必须与 `job_revision_id` 一致；所有 `mapping_set.requirement_count` 等于该分析 requirements 总数；
- 所有 `mapped` 行的 `skill_id` 在确认事务中必须是 `status='active'`（若草稿期间被废弃，确认返回 422 `skill_deprecated`，要求恢复或改为驳回/新版本）。

### 3.4 状态机

#### 3.4.1 映射版本状态机

```mermaid
stateDiagram-v2
    [*] --> draft: generate（仅 confirmed 分析）
    draft --> draft: review row（approve/reject/select）
    draft --> draft: 重新 generate（旧 draft → superseded，新建下一 version）
    draft --> superseded: 被新 draft 取代（confirmed_at 保持 NULL）
    draft --> active: confirm（无 needs_review；校验完整性/active 技能；写 confirmed_at）
    active --> superseded: 同一分析确认新 active 版本时
    active --> active: 只读（不可编辑）
    note right of active: active 对 M3 可消费；历史版本永久保留
```

- `draft`：可生成、可审核；**不可被 M3 消费**。
- `active`：确认后不可变；M3 唯一可消费状态；同一 `analysis_id` 至多一个。
- `superseded`：被新版本取代；只读保留；不可消费、不可再确认、不可审核。
- 不允许 `active → draft`、`superseded → active/draft`；不存在物理删除。
- 生成新版本（`generate`）时：持锁读取分析（要求 `status='confirmed'`）→ 若存在旧 `draft` 将其置 `superseded` → 计算下一 `version = COALESCE(MAX(version),0)+1` → 写新 `draft`（含行）。若存在旧 `active`，**保持 active 不动**直到新版本 confirm。

#### 3.4.2 映射行审核状态机（仅所属映射版本为 `draft` 时可操作）

```mermaid
stateDiagram-v2
    [*] --> not_required: 规则自动 high 命中（mapped/high）
    [*] --> needs_review: 规则 medium 唯一（mapped/medium）或 low 多候选（ambiguous/low）
    [*] --> not_required: 无候选（unmapped/none）
    needs_review --> approved: approve（mapped/medium 保留技能）
    needs_review --> rejected: reject（mapped/medium 标记不采用）
    needs_review --> approved: select（选择一个及以上 active 技能；mapped/high/manual_selection）
    needs_review --> rejected: reject（ambiguous 无技能，保留未解决拒绝记录）
    rejected --> [*]: 终态（确认后保留历史；不参与消费）
    approved --> [*]: 终态（可消费，需映射版本 active）
    not_required --> [*]: 确认后终态
```

- `mapped + not_required`（high 精确命中）与 `unmapped + not_required` 无需人工操作即可确认。
- `needs_review` 行必须全部处理（批准/驳回/选择技能）后才能确认映射版本；确认时仍有 `needs_review` → `422 mapping_review_incomplete`。
- `select` 规则：目标 `skill_id`s 必须存在且 `status='active'`（否则 422 `skill_deprecated` / 404 `skill_not_found`）；可多选（支持一 Requirement 多 Skill）；对 `mapped+medium` 选择即替换其技能；对 `ambiguous`/`unmapped` 选择则把占位行更新为首个 mapped 行并插入其余 mapped 行（均 `match_method='manual_selection'`、`confidence='high'`、`review_status='approved'`、`reviewed_at` 写入、`match_basis_json` 记录原始规则与候选快照）。
- `reject` 对 `mapped+medium`：保留 `skill_id` 与 `mapping_status='mapped'`、`confidence='medium'`、`review_status='rejected'`、`reviewed_at`；不可消费。对 `ambiguous`：保持 `ambiguous/low`、`skill_id=NULL`、`review_status='rejected'`，保留候选快照便于追溯，不可消费。
- 人工选择后若需求原本无任何 mapped 行，则不留占位行；若仍希望保留“未映射”需通过驳回处理（不能既 mapped 又 unresolved）。

---

## 4. Requirement → Skill 映射规则矩阵（确定性）

### 4.1 输入筛选（强制）

1. 仅允许 `jd_analyses.status='confirmed'` 的分析生成映射；`draft` → `409 analysis_not_confirmed`；`superseded` → `409 analysis_superseded`；不存在 → `404 analysis_not_found`。
2. 分析内全部 `requirements` 都是映射对象（包括 `source_type='inferred'`、`requirement_type='unspecified'` 等），**不**按 `requirement_type`/`importance`/`source_type` 过滤；`unknowns_json` 不是 Requirement，不生成行。
3. 目录候选集：`skill_catalog.status='active'` 的全部条目；`deprecated` 条目不进入任何匹配阶段（即使名称完全一致）。
4. 规则版本固定为服务端常量 `mapping_rule_version`（当前 `m2-rules-1.0`）；不接受客户端指定/覆盖规则版本或注入候选。
5. 全程零 LLM、零嵌入/相似度、零网络调用；所有匹配只基于字符串规范化全等与数组精确比较。

### 4.2 单 Requirement 匹配算法（固定优先级，命中即停）

对每个 Requirement 按固定顺序执行；`norm()` 为 §2.5 的 `normalize_text`。候选收集均按 `skill_key` 升序（再 `id` 升序）稳定排序。

| 规则 ID | 匹配方式 | 输入 | 命中条件 | 唯一命中结果 | 多命中结果 | 零命中 |
|---|---|---|---|---|---|---|
| **R1** | `exact_key` | `requirement.capability_key.strip().lower()` | 存在 active `skill.skill_key` 与规范化后的 capability_key **完全相等** | `mapped` / `exact_key` / `high` / `not_required` | 不可能（`skill_key` 全局唯一） | 进入 R2 |
| **R2** | `exact_name` 或 `exact_alias` | `requirement.name.strip()` | active skill 的 `name.strip()` 或任一 `alias`（存储规范化前的展示形态 `strip()` 后）与之**逐字符完全相等**（区分大小写/全半角） | 若仅 1 个技能命中：`mapped` / `exact_name`（name 命中优先于 alias）或 `exact_alias` / `high` / `not_required` | `ambiguous` / `low` / `needs_review`，`candidates_json` 记录全部命中技能与命中字段（`name`/`alias`），`match_method` 取命中的最高优先级字段（name 优先） | 进入 R3 |
| **R3** | `normalized_name` 或 `normalized_alias` | `norm(requirement.name)` | active skill 的 `norm(name)` 或 `norm(alias)` 与之完全相等 | 若仅 1 个技能命中：`mapped` / `normalized_name`（name 命中优先）或 `normalized_alias` / `medium` / `needs_review` | `ambiguous` / `low` / `needs_review`，`candidates_json` 记录全部命中技能与字段（`name`/`alias`） | 进入 R4 |
| **R4** | `technology_candidate` | `requirement.technologies` 数组逐项 `norm()` | 任一非空技术标签与 active skill 的 `norm(skill_key)`、`norm(name)` 或 `norm(alias)` 完全相等 | 所有命中技能去重后按 `skill_key` 排序，**不自动映射**，统一生成 `ambiguous` / `technology_candidate` / `low` / `needs_review`，`candidates_json` 记录全部命中技能与对应技术标签（matched_field=`technology`） | 同左（多候选仍 `ambiguous/low`） | 进入 R5 |
| **R5** | `none` | — | 无任何候选 | `unmapped` / `none` / `none` / `not_required`，`skill_id=NULL`，`candidates_json=[]`，`match_basis_json` 记录 `{rule_id:"R5", reason:"no_active_candidate"}` | 不可能 | — |

说明：

- **R1/R2 优先于 R3**：避免已有精确键/名称命中的能力被规范化误伤；R3 只在无精确命中时兜底。
- **R2 名称与别名同分命中**：若 requirement.name 精确等于某技能 name 且同时精确等于另一技能 alias，视为多命中 → `ambiguous`；不猜测优先级，不自动挑一个。
- **R3 同技能多处命中**：同一技能既有 name 命中又有 alias 命中，去重为 1 个候选；`matched_field` 记录 `name`（优先）或 `alias`。
- **R4 仅生成候选**：技术标签匹配易误判（如 `Python` 可能对应多个技能），因此**永不自动 `mapped`**；必须经人工审核 `select` 或 `reject`。若技术标签为空数组/全空串/无匹配，直接 R5。
- **无模糊匹配**：不做编辑距离、前缀/子串匹配、拼音/同义词/LLM 语义匹配；如需扩展别名，只能由目录治理显式新增别名（seed 或 user_created），并通过新映射版本生效。
- **置信度不是分数**：`confidence` 仅表示规则确定性等级（`high`/`medium`/`low`/`none`），不生成百分比/概率/排序分，符合 P1 BR-08 精神。

### 4.3 每条 Requirement 的产物形态

| 规则结果 | mapping_status | skill_id | match_method | confidence | review_status | 是否可确认 | 是否可消费（active 后） |
|---|---|---|---|---|---|---|---|
| R1 命中 | `mapped` | 技能 ID | `exact_key` | `high` | `not_required` | 是 | 是 |
| R2 唯一 | `mapped` | 技能 ID | `exact_name`/`exact_alias` | `high` | `not_required` | 是 | 是 |
| R2 多命中 | `ambiguous` | NULL | 命中字段 | `low` | `needs_review` | 否（须审核） | 否 |
| R3 唯一 | `mapped` | 技能 ID | `normalized_name`/`normalized_alias` | `medium` | `needs_review` | 否（须审核） | 批准后是 |
| R3 多命中 | `ambiguous` | NULL | 命中字段 | `low` | `needs_review` | 否（须审核） | 选择后是 |
| R4 有候选 | `ambiguous` | NULL | `technology_candidate` | `low` | `needs_review` | 否（须审核） | 选择后是 |
| R5 无候选 | `unmapped` | NULL | `none` | `none` | `not_required` | 是（保留未映射） | 否（展示为未映射，不得计入能力匹配） |

### 4.4 未映射 Requirement 保留机制与 M3 语义

- **保留**：R5 生成 `unmapped` 行；`ambiguous → reject` 生成 `ambiguous + rejected` 行；两者在 active 映射版本中永久保留，不删除、不合并、不伪造技能。`mapping_sets.summary`（API 计算视图）必须返回 `unmapped_requirement_ids`/`unmapped_count`、`ambiguous_count`、`needs_review_count`（draft）。
- **M3 消费**：D03/M3 必须把 `unmapped`/`ambiguous(rejected)` 作为"未映射的岗位要求"呈现/保留在输入快照中，**不得**错误归并为已匹配，也不得据此虚构技能差距；是否计为差距由 D03 规则决定，但映射事实必须如实为未映射。M3 不得对未映射 Requirement 自行猜一个技能。
- **可选人工补映射**：用户在 draft 阶段可把 `unmapped` 行 `select` 为 active 技能（变为 mapped/approved/manual_selection）；若不做，确认后仍保留 `unmapped`。active 后不可修改，只能生成新版本（例如新增目录条目后重新生成）。

### 4.5 确定性算法（冻结）

生成顺序与排序：

1. 事务内读取 `analysis`、`job_revision`、全部 `requirements`（按 `sort_order ASC, capability_key ASC, id ASC`）与 active `skill_catalog`（按 `skill_key ASC, id ASC`）。
2. 计算 `catalog_snapshot_hash`、`input_fingerprint`（§5）。
3. 按 requirements 排序顺序逐个执行 R1–R5；每个候选集合按 `(skill_key, id)` 排序后写入 `candidates_json`；`match_basis_json` 固定键集合。
4. 插入映射行（按 `requirement_id` + 候选顺序生成 UUID；UUID 由服务端生成，但行排序与指纹不依赖 UUID 生成顺序，按 `(requirement_id, skill_id or "", id)` 排序）。
5. 计算 `content_fingerprint`；若已存在同 `analysis_id` 的 draft 先将其置 `superseded`（同事务），再插入新 draft。
6. 相同输入（确认分析 + 同一 active 目录快照 + 同一 `mapping_rule_version`）重新执行，必须得到相同行集合、相同排序、相同 `catalog_snapshot_hash`/`input_fingerprint`/`content_fingerprint`；不依赖字典/数组/DB 无序迭代、不依赖当前时间或随机值（时间戳不参与指纹）。

---

## 5. 版本管理、指纹与 M3 可复现性

### 5.1 版本标识契约

- `mapping_set_id`（UUID）+ `version`（同分析内递增）+ `mapping_rule_version` + `taxonomy_version` + `catalog_snapshot_hash` + `content_fingerprint` 构成映射版本完整标识；`input_fingerprint` 标识输入快照。
- 任何影响映射结果的变化——P1 新 analysis、目录 active 集合变化（新增/编辑/废弃/恢复/别名变更）、规则版本升级——都必须生成新的 `version`；旧 active 在新版本确认前保持可用，确认后置 `superseded`；历史版本与其行永久保留，不覆盖、不物理删除。

### 5.2 规范化算法（与 P1/D01 一致）

`canonical_json(obj) = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)` 的 UTF-8 字节 → SHA-256（小写 hex 64 位）。UUID 转字符串；时间戳不进入指纹；列表按本文档规定排序。

### 5.3 三个指纹的精确定义

1. **`catalog_snapshot_hash`**：对当前 `skill_catalog.status='active'` 全部行按 `skill_key` 升序构造：
   ```json
   [{"id":"<uuid>","skill_key":"...","name":"...","aliases_normalized":["..."],"category":"...","taxonomy_version":"1.0"}]
   ```
   - `aliases_normalized`：按 §2.5 规范化去重后的别名，按升序排序（比较键排序）。
   - 不含 `description`、`status`（全为 active）、`origin`、时间戳（避免无关变更扰动；active 集合/名称/别名/分类变化必须改变哈希）。
2. **`input_fingerprint`**：对以下对象做 canonical JSON + SHA-256：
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
     "mapping_rule_version": "m2-rules-1.0",
     "skill_taxonomy_version": "1.0"
   }
   ```
3. **`content_fingerprint`**：对映射版本逻辑内容做 canonical JSON + SHA-256：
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
     "rows_sorted_by": ["requirement_id","skill_id","id"]
   }
   ```
   - 行内 `match_basis_json` 按键排序；`candidates_json` 已按 `(skill_key, id)` 排序；`id`（行 UUID）参与排序仅用于同需求多技能稳定；**若希望跨重新生成完全同哈希，行 UUID 不参与哈希值本身、仅用于稳定排序**（即行对象不包含 `id`，以 `(requirement_id, skill_id)` 去重排序；未决占位行以 `(requirement_id, "")` 排序）。
   - 生成后、每次审核变更后与确认前重算 `content_fingerprint` 并持久化；确认事务中重算比对，不一致 → `409 version_conflict`（读写竞态保护）。

### 5.4 M3 分析输入指纹（D03/D05 必须承接）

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
  "analysis_id": "<uuid>",
  "jd_analysis_taxonomy_version": "1.0"
}
```

- M3 生成分析时**必须**选定一个 `status='active'` 映射版本（按 `analysis_id` 取当前 active）；无 active 映射版本 → 不可生成（D03/D05 决定错误码，建议 `409 mapping_not_ready`）。
- M3 消费行过滤：`mapping_set.status='active'` AND 行 `mapping_status='mapped'` AND `review_status IN ('not_required','approved')` AND 目标 `skill_catalog.status='active'`；`needs_review` 不得出现在 active 版本中（确认门控保证），`rejected`/`unmapped`/`ambiguous` 不计入已映射支持。
- 若目录条目在映射确认后被废弃，历史 `gap_analyses` 保留其当时快照（含 catalog snapshot hash 与 mapping content fingerprint）；**新** M3 分析不得把 `deprecated` 技能视为 active 匹配，须生成新映射版本后再分析；D03 的输入快照应记录消费时各技能 `status` 摘要（D03 设计冻结字段形态）。
- 同一 M1 指纹、同一 JD 分析、同一映射版本/规则/词表版本、同一 P2 引用状态 → 同一 `input_fingerprint` 与确定性结果（ADR-P3-003）；变更任一输入必须产生不同指纹。

---

## 6. API 契约草案（M2，D05 最终冻结）

### 6.1 映射接口

| 方法与路径 | 说明 | 请求要点 | 成功响应要点 |
|---|---|---|---|
| `POST /api/v1/jd-analyses/{analysis_id}/skill-mappings` | 为 confirmed 分析生成新 draft 映射版本 | `Idempotency-Key` 必填；body 可为空对象 `{}`（不接受规则版本/候选覆盖；`extra=forbid`）；服务端取 `mapping_rule_version` 常量 | 201：新 draft 版本摘要（`id, analysis_id, version, status='draft', mapping_rule_version, taxonomy_version, catalog_snapshot_hash, input_fingerprint, requirement_count, summary`） |
| `GET /api/v1/skill-mapping-sets/{set_id}` | 读取映射版本及行 | 无 body；支持 `row_status`/`review_status` 过滤（可选） | 200：版本元数据 + `rows[]`（含 `requirement_id`、`requirement_name`、`skill_id`、`skill_key`、`mapping_status`、`match_method`、`confidence`、`review_status`、`candidates`、`match_basis`、`review_note`、`reviewed_at`）+ `summary`（计数与未映射 requirement 列表） |
| `GET /api/v1/jd-analyses/{analysis_id}/skill-mappings` | 查询该分析的所有版本/当前 active | 可选 `status=active|draft|superseded` | 200：版本列表（按 `version DESC`） |
| `POST /api/v1/skill-mapping-sets/{set_id}/rows/{row_id}/review` | 审核 draft 中的 `needs_review` 行 | `Idempotency-Key` 必填；body `{action: "approve"|"reject"|"select", skill_ids?: [UUID], note?: string, expected_updated_at?: string}`；`select` 必须非空 `skill_ids` 且全部 active；`extra=forbid` | 200：更新后的行（若 `select` 多选则返回该 requirement 的全部 mapped 行） |
| `POST /api/v1/skill-mapping-sets/{set_id}/confirm` | 确认 draft → active，旧 active → superseded | `Idempotency-Key` 必填；body `{expected_updated_at?: string}`；`extra=forbid` | 200：active 版本（`confirmed_at`、`content_fingerprint`、`summary`）；409/422 见下 |

**确认校验（事务内，固定顺序）**：

1. 取 `mapping_set` 行锁（`SELECT ... FOR UPDATE`），校验 `status='draft'`（否则 `409 invalid_state_transition`）；校验 `expected_updated_at`（若提供，不一致 `409 version_conflict`）。
2. 校验不存在 `review_status='needs_review'` 行（存在 → `422 mapping_review_incomplete`）。
3. 校验行覆盖完整性（§3.3 跨行完整性；失败 → `422 validation_error`/`mapping_integrity_error` 建议码 `mapping_integrity_error`）。
4. 校验全部 `mapped` 行引用的 `skill_catalog.status='active'`（任一 `deprecated` → `422 skill_deprecated`，要求先恢复/调整或重新生成）。
5. 重算 `content_fingerprint` 与持久化值比对（不一致 → `409 version_conflict`）。
6. 将同一 `analysis_id` 现有 `active` 置 `superseded`；当前 set 置 `active`、`confirmed_at=now`、刷新 `updated_at`；写幂等记录；提交。
7. 失败全部回滚，draft 与旧 active 保持原状。

**生成校验/并发（事务内，固定顺序）**：

1. 语法解析 + `request_hash` → 幂等记录查询/锁内复核（沿用 P1/P3 幂等约定；`idempotency_records` 复用，不新建）。
2. 取 `jd_analyses` 行锁（只读锁 `SELECT ... FOR UPDATE`）校验存在且 `status='confirmed'`（draft → `409 analysis_not_confirmed`；superseded → `409 analysis_superseded`）；校验 `job_revision` 一致。
3. 计算 `catalog_snapshot_hash`/`input_fingerprint`；将已有 draft 置 `superseded`；分配 `version=MAX+1`；插入 set 与行；计算 `content_fingerprint`。
4. 写幂等记录；原子提交。锁顺序：`jd_analyses` 行锁 → `jd_skill_mapping_sets` 行（同分析串行；目录写不获取分析锁，避免交叉死锁；目录快照读取使用同一事务快照）。

### 6.2 错误码（M2，建议名，D05 冻结）

| HTTP | 错误码 | 场景 |
|---|---|---|
| 403 | `seed_skill_immutable` | 見 D02-A §2.8 |
| 404 | `analysis_not_found` / `skill_mapping_set_not_found` / `mapping_row_not_found` / `skill_not_found` | 资源不存在 |
| 409 | `analysis_not_confirmed` | 对 draft 分析生成映射 |
| 409 | `analysis_superseded` | 对 superseded 分析生成映射 |
| 409 | `invalid_state_transition` | 审核/确认非 draft 版本、重复动作等 |
| 409 | `version_conflict` | `expected_updated_at` 过期或确认前指纹不一致 |
| 409 | `idempotency_conflict` | 同 key 不同 request_hash |
| 422 | `validation_error` | 请求字段非法/未允许字段/行参数非法 |
| 422 | `mapping_review_incomplete` | 确认时仍有 `needs_review` 行 |
| 422 | `mapping_integrity_error` | 行覆盖不完整/混用占位行与 mapped 行/需求不属于该分析 |
| 422 | `skill_deprecated` | 审核 `select` 或确认时目标技能为 `deprecated` |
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
| ADR-P3-003（可复现/版本化） | ✅ | 版本不可变、指纹/规则/词表/目录快照入输入；同输入确定性输出 |
| ADR-P3-005（单用户） | ✅ | 无账号/多用户隔离，不新增归属字段 |
| ADR-P3-006（P2 证据信任模型） | ✅ | 不修改 P2 任何表/状态/信任模型；M2 不消费 P2 工程证据 |
| ADR-P3-010（可替换 LLM Provider） | ✅ | M2 不使用 LLM；未来若用须独立设计，不影响本规则确定性 |
| D04 展示/枚举/错误码 | ✅（接口预留） | 目录枚举/错误码由 D04 `errors.codes` 与 `enums.*` 目录承接；映射状态/方法/置信度/审核状态需在实施时登记中文枚举标签；本轮不改 D04 |
| P2 冻结契约/迁移 0001–0006 | ✅ | 未修改任何 P1/P2 代码、契约、迁移；未创建 0007/ORM/HTTP |
| Git/DB 边界 | ✅ | 仅新增 `docs/p3/` 两个文件（D02 文档 + 回执）；不执行 Git 写操作/数据库操作 |

> 与 D01 的一处边界说明：D01 §5.6 写明若审核流程确需中间态须先提交 D01 设计变更；D02 据此**不引入目录 `pending_review` 状态**，同时通过"用户自建写入即 active + 审核不通过走 deprecate + 全链路 active 过滤 + 未来新增状态仍只放行 active"满足"审核未通过条目隔离/未 active 不可消费"要求。若架构师认为产品必须"先审后上架"，需在复审意见中要求 D01 变更提案，D02 不擅自扩展状态。

---

## 9. 测试设计矩阵（正向 / 反向 / 边界；均为待实施设计，未执行）

### 9.1 D02-A 技能目录治理测试

| 用例 ID | 类型 | 场景 | 预期结果 |
|---|---|---|---|
| T-D02-A-P1 | 正向 | 创建 `user_created`：合法 `skill_key`、中文名称、12 类之一、别名含大小写/全半角重复项 | 201；`origin='user_created'`、`status='active'`、`taxonomy_version='1.0'`；别名按 §2.5 去重且不与自身 name/skill_key 重复；读回按 `skill_key` 排序 |
| T-D02-A-P2 | 正向 | 编辑 `user_created` 的 name/description/category/aliases；编辑不改变 `id`/`skill_key`/`origin`/`status`/`created_at` | 200；更新字段生效；不可变字段不变；其他条目不受影响 |
| T-D02-A-P3 | 正向 | `user_created` active → deprecate → restore（改名/别名清理后仍不冲突） | 废弃后 `status='deprecated'`，列举默认 active 不返回；恢复后 `status='active'` 重新可被 M2 候选与可选列表返回；全程 `origin='user_created'`、无新列 |
| T-D02-A-P4 | 正向 | 内部种子导入：新 seed 条目、重复导入幂等、按 `skill_key` 更新 name/category/aliases | 首次插入 `origin='seed'`、`status='active'`；重复导入不重复插入/不产生新 id；受控字段更新；整批原子 |
| T-D02-A-N1 | 反向 | 公开接口 PATCH/deprecate/restore `seed` 条目；请求体携带 `origin='seed'`/`status='pending_review'`/`owner_id`/`created_by` | `403 seed_skill_immutable`（seed 写）；`422 validation_error`（未允许字段，`extra=forbid`）；无任何状态/列被创建或修改 |
| T-D02-A-N2 | 反向 | 新 `user_created` 的 `skill_key` 与已有 seed/user_created（含 deprecated）相同 | `409 catalog_conflict`，`details.reason='skill_key'`，返回 `existing_skill_ids`；不写入、不自动恢复旧条目 |
| T-D02-A-N3 | 反向 | 新 `user_created` 规范化 name/alias 撞 seed（大小写/全半角/多余空白变体） | `409 catalog_seed_conflict`；seed 行完全未变（name/category/aliases/status/updated_at）；不静默合并 |
| T-D02-A-N4 | 反向 | 新 `user_created` 规范化 name/alias 撞另一 `user_created`（active 或 deprecated） | `409 catalog_conflict`，`details.reason='name_or_alias'`；提示恢复既有 deprecated 条目但不自动恢复 |
| T-D02-A-N5 | 反向 | 非法输入：大写/空格 `skill_key`、超长 key（151）、空/纯空白 name、category 不在 12 值、aliases 非数组/超 20 项/含空串、description 超 2000、重复状态动作 | `422 validation_error` 或 `409 invalid_state_transition`；不产生部分写入 |
| T-D02-A-N6 | 反向 | 废弃 `user_created` 后被排除在所有可消费入口：`GET /api/v1/skills` 默认列表、M2 生成候选、`select` 审核目标、M3 消费过滤 | 均不包含该 `deprecated` 条目；M2 不生成其映射行；对 deprecated 技能 `select` 返回 `422 skill_deprecated`；确认映射版本时若 mapped 行技能已 deprecated → `422 skill_deprecated` |
| T-D02-A-N7 | 反向 | 尝试物理删除接口（DELETE /api/v1/skills/{id}）或数据库物理删除 | 无该接口（404/405）；设计/迁移不提供删除；目录历史保留 |
| T-D02-A-N8 | 反向 | 并发创建相同 `skill_key` 或规范化同名/别名（两请求并行） | 事务级 advisory lock 串行化 + UNIQUE 兜底：一个成功、另一个 `409 catalog_conflict`；无重复条目 |
| T-D02-A-B1 | 边界 | 别名恰好与自身 name 规范化相同、别名列表全为空/全重复、name 全角/半角混合、别名 1 字符/100 字符、skill_key 1 字符/150 字符边界 | 按规则去重/剔除后合法保存；边界长度按规则接受/拒绝；规范化碰撞全部拦截 |
| T-D02-A-B2 | 边界 | 目录中新增 active 条目后重新生成映射：旧 active 映射版本不变且仍可读；新 draft 的 candidates/hash 包含新条目；确认后旧 active → superseded | 旧版本行/指纹完全不变；新版本 `catalog_snapshot_hash` 不同、`version=旧+1`；active 唯一 |
| T-D02-A-B3 | 边界 | 种子包内同名冲突、种子与 user_created 同 skill_key、重复 skill_key | 种子导入整批拒绝回滚并报告冲突；不覆盖 user_created；其他条目无部分写入 |

### 9.2 D02 映射规则测试

| 用例 ID | 类型 | 场景 | 预期结果 |
|---|---|---|---|
| T-D02-P1 | 正向 | confirmed 分析含 1 个 Requirement：`capability_key` 与 active skill `skill_key` 精确相等 | 生成 draft：`mapped/exact_key/high/not_required`，`skill_id` 正确，`match_basis_json` 记录 R1 与键值；无需审核即可确认 |
| T-D02-P2 | 正向 | Requirement.name 精确等于唯一 active skill 的 name（区分大小写/全半角） | `mapped/exact_name/high/not_required`；`match_basis_json` 记录 R2/name |
| T-D02-P3 | 正向 | Requirement.name 精确等于唯一 active skill 的 alias（大小写不同但落在 R2 原始精确不命中？构造原始 exact alias 用例与规范化 alias 用例分别断言） | 原始精确 alias → `mapped/exact_alias/high/not_required`；仅规范化后命中 → `normalized_alias/medium/needs_review` |
| T-D02-P4 | 正向 | Requirement.name 经全半角/大小写/空白折叠后唯一命中 active skill name | `mapped/normalized_name/medium/needs_review`；审核 approve 后 `approved`，确认 → active，可消费 |
| T-D02-P5 | 正向 | Requirement.technologies 含 `LangGraph` 且唯一/多 active skill 别名含该技术 | `ambiguous/technology_candidate/low/needs_review`，`candidates_json` 含全部候选与 `matched_field='technology'`；不自动 mapped；审核 select 一个或多个 active 技能 → 对应 mapped/approved/manual_selection/high |
| T-D02-P6 | 正向 | 人工 `select` 多选（同一 Requirement 选 2 个 active 技能）与多 Requirement 选中同一技能 | 同一版本生成 2 条 mapped 行（`uq(set,req,skill)` 不冲突）；同一 skill 被多个 requirement 引用允许（多对多成立）；全部 `manual_selection/high/approved` |
| T-D02-P7 | 正向 | 确认 draft：无 `needs_review`、无 `deprecated` 技能、覆盖完整；旧 active 自动 `superseded` | 新版本 `active`、`confirmed_at` 非空；旧 active `superseded`；每分析 active 唯一；响应含完整 `content_fingerprint` |
| T-D02-P8 | 正向 | 相同 confirmed 分析 + 未变 active 目录 + 相同规则版本，重复生成（两次不同事务/先 supersede 旧 draft） | 两次生成的所有映射行（需求→技能/方法/置信度/审核状态/候选/依据）、`input_fingerprint`、`catalog_snapshot_hash`、`content_fingerprint` 完全一致；`version` 递增但内容指纹相同 |
| T-D02-P9 | 正向 | 重新生成新版本后新草案包含新分析的 requirements；旧 active 版本保留历史 | 旧版本行完全不变可读；新版本 `version=2`；新分析 `analysis_id` 独立版本序列从 1 开始 |
| T-D02-N1 | 反向 | 对 `draft` 或 `superseded` 的 P1 analysis 生成映射 | `409 analysis_not_confirmed` / `409 analysis_superseded`；无 mapping set/行写入 |
| T-D02-N2 | 反向 | R1 无命中但 R2 命中 seed 与 user_created 各一个同名技能（或一个技能 name 与另一个 alias 同名） | `ambiguous/low/needs_review`，`skill_id=NULL`，`candidates_json` 含全部候选（按 skill_key 排序）；不自动任选；不生成 mapped 行；未审核时 confirm → `422 mapping_review_incomplete` |
| T-D02-N3 | 反向 | R3 规范化多候选冲突（全角/大小写/空白变体导致 2 个技能规范化同名） | `ambiguous/low/needs_review`，候选齐全且稳定排序；不得仅取第一个 |
| T-D02-N4 | 反向 | R4 技术标签命中多个技能、或命中 1 个技能 | 均为 `ambiguous/low/needs_review`（技术标签永不自动映射）；候选正确；无 mapped 自动行 |
| T-D02-N5 | 反向 | R5 无任何命中；Requirement 的 `source_type='inferred'`、`requirement_type='unspecified'`、重要性 `unknown` | 仍生成 `unmapped/none/none/not_required` 行（不因类型/重要性跳过）；`candidates_json=[]`；active 版本中保留该行；summary 含未映射 requirement ID；不得静默丢弃 |
| T-D02-N6 | 反向 | 审核 reject：`mapped/medium` reject 与 `ambiguous` reject | mapped/medium → `mapped/medium/rejected`（保留 skill_id，`reviewed_at` 非空），不可消费；ambiguous → `ambiguous/low/rejected`（skill_id NULL，保留候选），不可消费；confirm 后均保留在 active 版本但 M3 过滤排除 |
| T-D02-N7 | 反向 | 审核 `select` 传入不存在/已 `deprecated` 的技能；或空 `skill_ids`；或 `needs_review` 行上调用 `approve` 对 ambiguous | `404 skill_not_found` / `422 skill_deprecated` / `422 validation_error` / `409 invalid_state_transition`；原行状态与 `updated_at` 不变 |
| T-D02-N8 | 反向 | 对 `active`/`superseded` 映射版本调用 review 或 confirm；对 `confirmed` 后尝试修改行 | `409 invalid_state_transition`（或 `mapping_set_not_draft` 语义统一为 `invalid_state_transition`）；active/superseded 行不可变 |
| T-D02-N9 | 反向 | 确认前映射版本内某 Requirement 同时存在 mapped 行与 unmapped 占位行；或某 Requirement 完全无行；或行 requirements 不属于该分析 | 完整性校验失败 `422 mapping_integrity_error`；确认回滚；draft 保留可修正/重新生成 |
| T-D02-N10 | 反向 | 客户端在生成/审核/确认请求体夹带 `mapping_rule_version`、`status`、`confidence`、`owner_id` 等字段；或尝试直接设置 `review_status='approved'` | `422 validation_error`（`extra=forbid`）；服务端不信任客户端审核/置信度/规则版本覆盖 |
| T-D02-N11 | 反向 | 映射生成/审核/确认请求未带 `Idempotency-Key`；同 key 不同 body | 缺少 key → 422/400（按 D05 统一，建议 `422 validation_error`）；同 key 不同 hash → `409 idempotency_conflict`；同 key 同 hash → 重放原响应，不重复建版本/行 |
| T-D02-N12 | 反向 | 确认后某 mapped 技能被 deprecated，随后调用 M3 消费契约检查 | active 映射版本行不变；M3 消费过滤排除该行（不得计入能力匹配）；新生成映射不会再把该 deprecated 技能作为候选；重新生成新版本后旧版本保留 |
| T-D02-N13 | 反向 | 任何代码/规则路径尝试调用 LLM/外部嵌入/相似度；请求/响应非法注入映射候选 | 设计无此类依赖/接口（静态检查无 LLM 调用）；API Schema 无候选覆盖字段；规则结果仅由 R1–R5 产生 |
| T-D02-B1 | 边界 | 空 requirements 的分析（P1 分析无已识别能力）生成映射 | 生成 draft `requirement_count=0`、0 行；`content_fingerprint` 稳定；confirm 允许（摘要显示 0 未映射）；不得报错崩溃 |
| T-D02-B2 | 边界 | 候选排序边界：同分多候选、中文/英文/符号 skill_key、别名大小写/全半角；requirements 乱序 `sort_order` 与同序 `capability_key` | 候选按 `(skill_key, id)`、requirements 按 `(sort_order, capability_key, id)` 稳定排序；不同输入顺序输出一致指纹 |
| T-D02-B3 | 边界 | 映射版本 version 并发生成（同分析两并发 generate） | 分析行锁串行化：版本号不重复（`uq(analysis_id, version)` 兜底）；至多 1 draft、至多 1 active；无丢失更新；并发 confirm 由 set 行锁 + partial unique 保证仅一 active |
| T-D02-B4 | 边界 | `content_fingerprint` 在审核修改后重算、确认时比对：篡改/陈旧指纹夹具 | 确认检测不一致 → `409 version_conflict`，回滚不改 active；正常审核后指纹与最终内容一致 |
| T-D02-B5 | 边界 | P1 `requirements` 边界：capability_key 150 字符、name 200 字符、technologies 空数组/多项、requirement.name 与别名完全一致但分母为未 active skill（deprecated seed） | 输入长度边界按 P1 约束正常读取；deprecated 技能不进入候选，若仅 deprecated 命中则 R5 `unmapped`（不得映射 deprecated）；空技术标签不触发 R4 |

### 9.3 D02 × D01 × D03 集成契约测试（设计）

| 用例 ID | 场景 | 预期 |
|---|---|---|
| T-D02-I1 | 目录新增 active 用户自建技能后，生成新映射版本并确认；检查 M3 输入清单 | `catalog_snapshot_hash` 变化、`version` 递增、`content_fingerprint` 变化；M3 输入契约含 mapping_set_id/version/content_fingerprint/rule_version/taxonomy_version/catalog_snapshot_hash；旧指纹与新指纹不同 |
| T-D02-I2 | M1 修订 `content_fingerprint` 不因目录/映射变化而改变；M3 `input_fingerprint` 因映射版本变化而改变 | M1 指纹不变（D01 §9.1 不纳入目录/映射）；同一 M1+JD 分析换映射版本后 M3 输入指纹必不同（D03 落地验证） |
| T-D02-I3 | 未映射 Requirement 在 active 映射版本中保留并进入 M3 输入快照 | D03 snapshot 含该 requirement 的 `unmapped` 状态；M3 不把它计为已匹配技能，也不得删掉该 Requirement |

---

## 10. 假设、未决与设计决策提案

### 10.1 假设

- H-01：P1 `jd_analyses.status='confirmed'` 的分析内容（`requirements`）在创建后不被修改（P1 历史不可覆盖原则），因此映射可基于 `analysis_id` 稳定复现。
- H-02：P3.0 `skill_catalog.taxonomy_version` 固定 `"1.0"`，与 P1 taxonomy v1 对齐；未来词表升级独立设计。
- H-03：目录体量/映射体量在单用户工作区下较小，目录写事务使用 advisory lock 串行化可接受。
- H-04：D05 实施 M2 时复用既有 `idempotency_records` 表与幂等/错误响应约定（`{code,message,request_id}`），不新建幂等表。
- H-05：D03/M3 会按 §5.4 契约将映射版本标识纳入 `input_fingerprint`，并按 active 过滤消费。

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

## 11. 自检结果

- [x] 读取并对齐 D01-R2.3（§5.6、§5.7–5.9、§9）、D04-R2.3（错误码/目录约束）、P1_DESIGN（taxonomy v1、requirements、jd_analyses 状态机）、ADR-P3-001、Task Registry v1.3。
- [x] D02-A 完成：种子规范（`skill_key`/分类/别名/`taxonomy_version`）、`user_created` 治理、创建/编辑/废弃/恢复权限与流程、同键/同名/别名冲突矩阵、审核未通过隔离、未 active 全链路排除；严格不新增 `owner_id`/`created_by`、不引入目录 `pending_review` 状态。
- [x] D02 完成：P1 Requirement ↔ Skill 映射、精确键/名称/别名/规范化/技术候选规则矩阵、多候选冲突与低置信度人工审核流程、未映射保留、确定性算法、版本与 `taxonomy_version`/`catalog_snapshot_hash`/`input_fingerprint`/`content_fingerprint`、M3 输入指纹契约。
- [x] 新增 2 张 M2 表设计（领域模型、约束、索引、状态流转图），不修改 D01 九表、不重建 P1 实体、不修改 P1/P2 冻结契约。
- [x] 全程无 LLM/嵌入/数值置信度分数；不自动评定用户能力等级；不调用外部 provider。
- [x] 错误处理、API 契约草案、正向/反向/边界测试矩阵、D01/P1/P2/ADR 兼容性检查、假设/未决/决策提案齐全。
- [x] 本轮仅新增 `docs/p3/P3_M2_JD_SKILL_MAPPING_DESIGN.md` 与 `docs/p3/P3_0_D02_REVIEW_SUBMISSION.md`；未创建 ORM/Migration 0007/HTTP API/前端代码，未修改 P1/P2 代码/冻结契约/迁移/ADR/任务登记，未执行 Git Add/Commit/Push 或数据库操作，未启动 D03/D05/P3.1。

> 本文件为 D02（含 D02-A）首轮设计交付，等待架构师复审；不构成 D03/D05/P3.1 授权，不宣布 P3.0 Design Freeze。