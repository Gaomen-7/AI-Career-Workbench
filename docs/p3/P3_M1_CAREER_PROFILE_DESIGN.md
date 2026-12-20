# P3.0-D01 — M1 Career Profile 数据模型设计

- 任务：P3.0-D01（M1 Career Profile Data Model），优先级 P0，状态 Ready → **Draft for Architect Review**
- 日期：2026-12-17
- 阶段：P3.0 Architecture & Design（仅设计文档；编码授权未授予）
- 仓库基线：`7e0a9bc7c82695f4c42f250d9170b1864f54d96c`；数据库基线：Migration `0006`（16 张业务表）
- 编写角色：Coding Agent（依据 System Architect《P3.0 架构决策与任务拆解》与已冻结的 P1/P2 契约）
- 架构决策引用：ADR-P3-001、ADR-P3-002、ADR-P3-003、ADR-P3-005、ADR-P3-006（均已 Accepted）

## 0. 交付文件清单

| 文件 | 说明 |
|---|---|
| `docs/p3/P3_M1_CAREER_PROFILE_DESIGN.md` | 本文件，D01 交付物 |
| `docs/adr/ADR-P3-001-reuse-p1-jd-intelligence.md` … `ADR-P3-006-preserve-p2-evidence-trust-model.md` | 6 份 Accepted ADR 归档（与 D01 同批提交审查） |

本次仅新增文档；未修改任何 P1/P2 源码、迁移、ORM、依赖、`docs/dev-log/`，未连接数据库，未执行 Git 写操作。

## 1. 目标、范围与硬约束

### 1.1 目标

完成个人职业画像（M1）的完整逻辑数据模型：Career Profile、Profile Revision、教育经历、工作经历、职业目标、技能目录（Skill Catalog）、画像技能（Profile Skills）、技能评价（Skill Assessments）、职业技能证据（Career Skill Evidence）。

### 1.2 必须满足的验收标准（Architect D01）

1. 职业画像能够独立版本化。
2. 技能声明与技能证据分离。
3. 能够区分理论掌握和实际实践。
4. 能够支持未来 JD Skill Mapping（D02）。
5. 能够支持 M3 的历史输入快照（D03）。
6. 不重复 P2 工程项目和工程证据实体。

### 1.3 明确不做（Non-goals）

- 不修改 P1 七表、P2 六表及 `0001`–`0006` 任何迁移；不创建 `0007`、ORM 或 Alembic 脚本（D05 冻结并获单独授权后实施）。
- 不创建与 P2 `projects`、`project_repositories`、`git_snapshots`、`engineering_evidence`、`project_audits`、`project_contributions` 重叠的工程项目/工程证据/审计实体。工程项目经历一律通过 `career_skill_evidence` 引用 P2 记录（或用户以 `external_material` 说明外部项目，但不得复制 P2 内容）。
- 不建立 JD 解析或 Requirement 实体（复用 P1，见 ADR-P3-001）；不建立 Skill Mapping 表（D02）；不建立 Gap Analysis 表（D03）。
- 不实现身份认证、注册登录、多租户；只预留归属扩展位（ADR-P3-005，最终方案由 D05 冻结）。
- 不引入 LLM、向量检索或自动能力推断；P3.0 的技能等级全部来自用户声明、确定性规则或人工复核标记。
- 不处理真实简历/面试记录；测试仅使用合成数据。
- 不在本文件定义 HTTP 端点、错误码与幂等 operation 名（D05 统一冻结；本文件只给出输入给 D02/D03/D05 的数据模型约束）。

### 1.4 命名与建模约定（沿用 P1/P2 已验收做法）

- 表名：小写复数 snake_case；约束名前缀 `ck_`（CHECK）、`uq_`（UNIQUE）、`ix_`（INDEX）；部分唯一索引用 `uq_` 且与 `postgresql_where` 配套。
- 主键：UUID（`sa.Uuid(as_uuid=True)`，Python 侧 `uuid.uuid4` 默认值），无数据库扩展依赖。
- 时间：`TIMESTAMPTZ`，Python 侧 UTC-aware 默认值（`datetime.now(UTC)`）；**不使用 server_default / 数据库默认值**（P2 冻结约定延续）。
- 枚举：`VARCHAR(n)` + 命名 CHECK（不使用 PostgreSQL 原生 ENUM）；Python `StrEnum` 为单一事实来源。
- JSONB：整体赋值（不使用 MutableDict 原地追踪）；数组列加 `jsonb_typeof(...) = 'array'` CHECK。
- 外键：全部 `ON DELETE RESTRICT`；每个外键列建立索引或由唯一索引前缀覆盖。
- 哈希：SHA-256 存 `CHAR(64)`，CHECK `^[0-9a-f]{64}$`。
- 版本号：`INTEGER`，CHECK `> 0`；同一聚合根内唯一。
- 不变性：内容行创建后不原位修改；只允许生命周期状态字段按状态机转换；人工修改生成新版本（P1/P2 铁律）。

## 2. 领域概览

```
career_profiles (聚合根，可变：title/status)
  └─ career_profile_revisions (不可变内容快照，版本化：draft/confirmed/superseded)
       ├─ education_records
       ├─ work_experience_records
       ├─ career_goals ──(可选引用)──▶ jobs (P1)
       ├─ profile_skills ──▶ skill_catalog
       │    ├─ skill_assessments
       │    └─ career_skill_evidence ──(可选引用)──▶ engineering_evidence (P2)
       │                                      └──▶ project_contributions (P2)
       │                                      └──▶ education_records / work_experience_records (同修订)
       └─ (所有子行均按 revision_id 归属同一不可变快照)
```

设计要点：

1. **容器与内容分离**：`career_profiles` 只保存可变容器元数据（归属、名称、归档状态）；所有个人职业内容都在 `career_profile_revisions` 及其子表中。任何内容的修改都必须生成新的不可变修订版本。
2. **技能声明与证据分离**：`profile_skills` 只存用户自评的理论/实践等级；`skill_assessments` 存评价结论及来源；`career_skill_evidence` 存支持判断的证据引用。三者分表，互不覆盖。
3. **复用 P1/P2**：`career_goals.target_job_id` 引用 P1 `jobs`；`career_skill_evidence` 引用 P2 `engineering_evidence` / `project_contributions`；不复制其内容与状态。
4. 共 **9 张新表**，全部位于未来 P3 迁移（D05 规划的 `0007+`），不改动既有 16 张业务表。

## 3. ER Diagram

```mermaid
erDiagram
    career_profiles ||--o{ career_profile_revisions : "has versions"
    career_profile_revisions ||--o| career_profile_revisions : "parent_revision_id"
    career_profile_revisions ||--o{ education_records : "snapshot contains"
    career_profile_revisions ||--o{ work_experience_records : "snapshot contains"
    career_profile_revisions ||--o{ career_goals : "snapshot contains"
    career_profile_revisions ||--o{ profile_skills : "snapshot contains"
    career_profile_revisions ||--o{ skill_assessments : "snapshot contains"
    career_profile_revisions ||--o{ career_skill_evidence : "snapshot contains"

    skill_catalog ||--o{ profile_skills : "catalog entry"
    profile_skills ||--o{ skill_assessments : "assessed by"
    profile_skills ||--o{ career_skill_evidence : "supported by"
    skill_assessments ||--o{ career_skill_evidence : "optional assessment"

    education_records ||--o{ career_skill_evidence : "education_record_id"
    work_experience_records ||--o{ career_skill_evidence : "work_experience_record_id"
    engineering_evidence ||--o{ career_skill_evidence : "reference only (P2)"
    project_contributions ||--o{ career_skill_evidence : "reference only (P2)"
    jobs ||--o{ career_goals : "target_job_id (P1)"
```

## 4. 表定义（9 张）

> 约定：`NOT NULL`/`NULL` 明确标注；"默认值"均为应用层默认（无 server_default）。所有表 `id UUID PK`、`created_at TIMESTAMPTZ NOT NULL`（应用层 `_utcnow`）。可变/生命周期表另含 `updated_at TIMESTAMPTZ NOT NULL`。

### 4.1 `career_profiles`（职业画像容器，可变）

| 字段 | 类型 | 可空 | 默认/来源 | 说明 |
|---|---|---|---|---|
| id | UUID | PK | uuid4 | 主键 |
| owner_id | VARCHAR(100) | NOT NULL | 服务端归属解析（见 §8；D05 冻结） | 数据归属预留位；**不得**来自客户端请求体 |
| title | VARCHAR(200) | NOT NULL | 创建请求 | 画像显示名称（如"数据分析师求职画像"） |
| status | VARCHAR(20) | NOT NULL | `'active'` | `active` / `archived` |
| created_at | TIMESTAMPTZ | NOT NULL | `_utcnow` | 创建时间 |
| updated_at | TIMESTAMPTZ | NOT NULL | `_utcnow`，变更时刷新 | 仅元数据/状态变更时更新；归档后写门控由 D05 定义（对齐 P2 Archived 规则） |

约束与索引：

- `ck_career_profiles_status`：`status IN ('active','archived')`
- `ck_career_profiles_owner_nonempty`：`length(btrim(owner_id)) > 0`
- `ck_career_profiles_title_nonempty`：`length(btrim(title)) > 0`
- `ix_career_profiles_owner_created`：`(owner_id, created_at DESC, id)`（列表主查询索引）
- 说明：不设 `UNIQUE(owner_id, title)`（允许同名画像，避免无必要的产品限制）；不创建名为 `profiles` 或 `skills` 的表，避免与 `docs/DATABASE_SCHEMA.md` 早期逻辑草案（从未迁移）混淆——该草案中的 `profiles`/`skills` 由本设计正式取代。

### 4.2 `career_profile_revisions`（职业画像修订，版本化不可变内容快照）

| 字段 | 类型 | 可空 | 默认/来源 | 说明 |
|---|---|---|---|---|
| id | UUID | PK | uuid4 | 主键 |
| profile_id | UUID | NOT NULL | FK `career_profiles.id` RESTRICT | 所属画像 |
| version | INTEGER | NOT NULL | 同一画像内 `max+1`（持行锁分配） | 修订版本号，`> 0` |
| parent_revision_id | UUID | NULL | FK 本表 `id` RESTRICT | 上一修订（lineage）；首版为空 |
| status | VARCHAR(20) | NOT NULL | `'draft'` | `draft` / `confirmed` / `superseded` |
| schema_version | VARCHAR(30) | NOT NULL | 常量 `CAREER_PROFILE_SCHEMA_VERSION = "1.0"` | 快照结构契约版本 |
| headline | VARCHAR(300) | NULL | 创建请求 | 职业定位/一句话自我描述（属于版本内容，参与指纹） |
| summary | TEXT | NULL | 创建请求 | 个人简介/概览（属于版本内容，参与指纹） |
| change_summary | TEXT | NULL | 创建请求 | 本版本相对父版本的变更说明（中文自由文本） |
| content_fingerprint | CHAR(64) | NOT NULL | 事务内按 §6.2 规范化算法计算 | 快照内容 SHA-256 |
| created_at | TIMESTAMPTZ | NOT NULL | `_utcnow` | 创建时间 |
| updated_at | TIMESTAMPTZ | NOT NULL | `_utcnow`；仅状态流转时刷新 | 生命周期时间 |
| confirmed_at | TIMESTAMPTZ | NULL | 确认时写入 | 确认时间 |

约束与索引：

- `uq_career_profile_revisions_profile_version`：`UNIQUE(profile_id, version)`
- `ck_career_profile_revisions_version_positive`：`version > 0`
- `ck_career_profile_revisions_status`：`status IN ('draft','confirmed','superseded')`
- `ck_career_profile_revisions_schema_version_nonempty`：`length(btrim(schema_version)) > 0`
- `ck_career_profile_revisions_fingerprint`：`content_fingerprint ~ '^[0-9a-f]{64}$'`
- `ck_career_profile_revisions_parent_not_self`：`parent_revision_id IS NULL OR parent_revision_id <> id`
- `ck_career_profile_revisions_confirmed_at`：
  `(status = 'confirmed' AND confirmed_at IS NOT NULL) OR (status = 'draft' AND confirmed_at IS NULL) OR (status = 'superseded')`
  （`superseded` 可由被替代的 draft 或 confirmed 产生，故不强制 `confirmed_at` 非空；由 Service 保证 was-confirmed 的 superseded 仍保留原 `confirmed_at`，不清理历史事实。）
- `uq_career_profile_revisions_active_draft`：部分唯一索引 `(profile_id) WHERE status = 'draft'`（同一画像最多一个 draft）
- `uq_career_profile_revisions_active_confirmed`：部分唯一索引 `(profile_id) WHERE status = 'confirmed'`（同一画像最多一个 confirmed）
- `ix_career_profile_revisions_profile_created`：`(profile_id, created_at DESC, id)`
- `ix_career_profile_revisions_parent`：`(parent_revision_id)`

### 4.3 `education_records`（教育经历，修订内不可变）

| 字段 | 类型 | 可空 | 默认/来源 | 说明 |
|---|---|---|---|---|
| id | UUID | PK | uuid4 | 主键 |
| revision_id | UUID | NOT NULL | FK `career_profile_revisions.id` RESTRICT | 所属修订快照 |
| institution | VARCHAR(300) | NOT NULL | 创建请求 | 学校/机构名称 |
| degree | VARCHAR(100) | NULL | 创建请求 | 学历/学位（如"本科""硕士"） |
| field_of_study | VARCHAR(200) | NULL | 创建请求 | 专业/领域 |
| start_date | DATE | NULL | 创建请求 | 开始日期（月精度时取当月 01 日，见假设 A-04） |
| end_date | DATE | NULL | 创建请求 | 结束日期；NULL 表示"至今"或未填写 |
| description | TEXT | NULL | 创建请求 | 补充说明（课程、主修方向等） |
| highlights_json | JSONB | NOT NULL | `'[]'` | 字符串数组：成绩、项目、获奖等要点（服务端校验元素与长度上限） |
| sort_order | INTEGER | NOT NULL | `0` | 展示顺序 |
| created_at | TIMESTAMPTZ | NOT NULL | `_utcnow` | 创建时间 |

约束与索引：

- `ck_education_records_institution_nonempty`：`length(btrim(institution)) > 0`
- `ck_education_records_dates`：`end_date IS NULL OR start_date IS NULL OR end_date >= start_date`
- `ck_education_records_highlights_array`：`jsonb_typeof(highlights_json) = 'array'`
- `ck_education_records_sort_order`：`sort_order >= 0`
- `ix_education_records_revision_sort`：`(revision_id, sort_order, id)`

### 4.4 `work_experience_records`（工作/职业经历，修订内不可变）

| 字段 | 类型 | 可空 | 默认/来源 | 说明 |
|---|---|---|---|---|
| id | UUID | PK | uuid4 | 主键 |
| revision_id | UUID | NOT NULL | FK `career_profile_revisions.id` RESTRICT | 所属修订快照 |
| organization | VARCHAR(300) | NOT NULL | 创建请求 | 公司/组织名称 |
| role_title | VARCHAR(200) | NOT NULL | 创建请求 | 职位/角色 |
| employment_type | VARCHAR(30) | NULL | 创建请求 | `full_time` / `part_time` / `internship` / `contract` / `freelance` / `volunteer` / `other`；**不包含 `personal_project`** |
| start_date | DATE | NULL | 创建请求 | 开始日期 |
| end_date | DATE | NULL | 创建请求 | 结束日期；NULL 表示"至今"或未填写 |
| description | TEXT | NULL | 创建请求 | 职责/工作说明 |
| highlights_json | JSONB | NOT NULL | `'[]'` | 字符串数组：成果要点 |
| sort_order | INTEGER | NOT NULL | `0` | 展示顺序 |
| created_at | TIMESTAMPTZ | NOT NULL | `_utcnow` | 创建时间 |

约束与索引：

- `ck_work_experience_records_organization_nonempty`：`length(btrim(organization)) > 0`
- `ck_work_experience_records_role_nonempty`：`length(btrim(role_title)) > 0`
- `ck_work_experience_records_employment_type`：`employment_type IS NULL OR employment_type IN ('full_time','part_time','internship','contract','freelance','volunteer','other')`
- `ck_work_experience_records_dates`：`end_date IS NULL OR start_date IS NULL OR end_date >= start_date`
- `ck_work_experience_records_highlights_array`：`jsonb_typeof(highlights_json) = 'array'`
- `ck_work_experience_records_sort_order`：`sort_order >= 0`
- `ix_work_experience_records_revision_sort`：`(revision_id, sort_order, id)`

产品规则落实：个人项目/课程项目不得登记为商业或工作经历（PRD「个人项目不得标为商业经历」）；个人项目通过 P2 `projects` 记录并通过 `career_skill_evidence` 引用。`employment_type` 的 CHECK 从数据层直接排除 `personal_project`。

### 4.5 `career_goals`（职业目标，修订内不可变）

| 字段 | 类型 | 可空 | 默认/来源 | 说明 |
|---|---|---|---|---|
| id | UUID | PK | uuid4 | 主键 |
| revision_id | UUID | NOT NULL | FK `career_profile_revisions.id` RESTRICT | 所属修订快照 |
| title | VARCHAR(200) | NOT NULL | 创建请求 | 目标名称（如"进入数据分析岗"） |
| target_role | VARCHAR(200) | NULL | 创建请求 | 目标岗位角色 |
| target_industry | VARCHAR(200) | NULL | 创建请求 | 目标行业 |
| description | TEXT | NULL | 创建请求 | 补充说明/动机 |
| target_date | DATE | NULL | 创建请求 | 期望达成日期（可选） |
| target_job_id | UUID | NULL | FK `jobs.id` RESTRICT（P1） | 可选：直接关联 P1 目标岗位记录（仅引用，不复制 JD/元数据） |
| sort_order | INTEGER | NOT NULL | `0` | 展示顺序 |
| created_at | TIMESTAMPTZ | NOT NULL | `_utcnow` | 创建时间 |

约束与索引：

- `ck_career_goals_title_nonempty`：`length(btrim(title)) > 0`
- `ck_career_goals_sort_order`：`sort_order >= 0`
- `ix_career_goals_revision_sort`：`(revision_id, sort_order, id)`
- `ix_career_goals_target_job`：`(target_job_id)`

说明：`target_job_id` 可为空，M3 的目标岗位由分析请求显式给定 `job_revision_id` / `jd_analysis_id`（ADR-P3-003），不依赖目标行存在；引用仅用于 UI 导航与默认值。跨表同修订一致性（目标行与修订匹配）不涉及（`revision_id` 已直接归属）。

### 4.6 `skill_catalog`（技能目录，跨修订共享的受控词表）

| 字段 | 类型 | 可空 | 默认/来源 | 说明 |
|---|---|---|---|---|
| id | UUID | PK | uuid4 | 主键 |
| skill_key | VARCHAR(150) | NOT NULL | 创建请求/种子 | 稳定机器键（如 `python`、`sql`、`pandas`）；创建后不可变更 |
| name | VARCHAR(200) | NOT NULL | 创建请求/种子 | 简体中文显示名称（如"Python 编程"） |
| description | TEXT | NULL | 创建请求/种子 | 技能说明 |
| category | VARCHAR(50) | NOT NULL | 创建请求/种子 | 复用 P1 `CapabilityCategory` taxonomy v1 的 12 个取值（见下），便于 D02 映射与跨模块分组 |
| aliases_json | JSONB | NOT NULL | `'[]'` | 字符串数组：别名/英文写法/常见技术标签（供 D02 确定性匹配，服务端规范化：trim、去空、去重） |
| taxonomy_version | VARCHAR(30) | NOT NULL | 常量 `SKILL_TAXONOMY_VERSION = "1.0"` | 技能词表版本；写入记录后不可在行内改版本（升级词表时按新键/新版本约定由 D02 定义） |
| origin | VARCHAR(20) | NOT NULL | `'seed'` / `'user_created'` | 条目来源 |
| status | VARCHAR(20) | NOT NULL | `'active'` | `active` / `deprecated`；不作物理删除 |
| created_at | TIMESTAMPTZ | NOT NULL | `_utcnow` | 创建时间 |
| updated_at | TIMESTAMPTZ | NOT NULL | `_utcnow`，更新时刷新 | 名称/别名/状态更新 |

约束与索引：

- `uq_skill_catalog_skill_key`：`UNIQUE(skill_key)`
- `ck_skill_catalog_skill_key_format`：`skill_key ~ '^[a-z0-9][a-z0-9_.+-]{0,149}$'`
- `ck_skill_catalog_name_nonempty`：`length(btrim(name)) > 0`
- `ck_skill_catalog_category`：`category IN ('programming','llm_application','agent_engineering','retrieval','backend','data_engineering','infrastructure','quality_assurance','observability','system_design','professional','other')`（与 P1 `CapabilityCategory` 逐字一致）
- `ck_skill_catalog_aliases_array`：`jsonb_typeof(aliases_json) = 'array'`
- `ck_skill_catalog_taxonomy_version_nonempty`：`length(btrim(taxonomy_version)) > 0`
- `ck_skill_catalog_origin`：`origin IN ('seed','user_created')`
- `ck_skill_catalog_status`：`status IN ('active','deprecated')`
- `ix_skill_catalog_category_status`：`(category, status)`

说明：

- `skill_key` 的取值格式比 UUID 更稳定，直接被 M2/D02 用作确定性映射目标标识；`taxonomy_version` 供 D02 写入 `jd_requirement_skill_mappings.taxonomy_version` 时对照，不改变 P1 `requirements` / `jd_analyses` 的 `taxonomy_version` 语义。
- 初始词表种子内容（条目数、别名）由 D02 提案，经架构师审查后随首次 P3 迁移或受控 seed 脚本落地；本设计只冻结结构。

### 4.7 `profile_skills`（画像技能声明，修订内不可变）

| 字段 | 类型 | 可空 | 默认/来源 | 说明 |
|---|---|---|---|---|
| id | UUID | PK | uuid4 | 主键 |
| revision_id | UUID | NOT NULL | FK `career_profile_revisions.id` RESTRICT | 所属修订快照 |
| skill_id | UUID | NOT NULL | FK `skill_catalog.id` RESTRICT | 目录技能 |
| self_assessed_theory_level | SMALLINT | NULL | 创建请求 | 自评理论等级 0–4；NULL = 未知/未声明（**不是 0**） |
| self_assessed_practice_level | SMALLINT | NULL | 创建请求 | 自评实践等级 0–4；NULL = 未知/未声明（**不是 0**） |
| declaration_note | TEXT | NULL | 创建请求 | 用户补充说明（如"课程中学过""实习中用过"） |
| created_at | TIMESTAMPTZ | NOT NULL | `_utcnow` | 创建时间 |

约束与索引：

- `uq_profile_skills_revision_skill`：`UNIQUE(revision_id, skill_id)`（同一修订内一个技能只声明一次）
- `ck_profile_skills_theory_level`：`self_assessed_theory_level IS NULL OR self_assessed_theory_level BETWEEN 0 AND 4`
- `ck_profile_skills_practice_level`：`self_assessed_practice_level IS NULL OR self_assessed_practice_level BETWEEN 0 AND 4`
- `ck_profile_skills_at_least_one_level`：`self_assessed_theory_level IS NOT NULL OR self_assessed_practice_level IS NOT NULL`
- `ix_profile_skills_skill`：`(skill_id)`（反向查询：某技能在哪些画像/修订被声明）
- 说明：`revision_id` 前缀已覆盖 `uq_profile_skills_revision_skill`；不另建 `ix_profile_skills_revision`。

### 4.8 `skill_assessments`（技能评价及评价依据，修订内不可变）

| 字段 | 类型 | 可空 | 默认/来源 | 说明 |
|---|---|---|---|---|
| id | UUID | PK | uuid4 | 主键 |
| revision_id | UUID | NOT NULL | FK `career_profile_revisions.id` RESTRICT | 所属修订快照（与 `profile_skill_id` 必须同修订，Service 同事务校验） |
| profile_skill_id | UUID | NOT NULL | FK `profile_skills.id` RESTRICT | 被评价的技能声明 |
| assessment_origin | VARCHAR(30) | NOT NULL | 创建请求/规则 | `self_declared`（自评）/ `rule_based`（确定性规则）/ `manual_review`（人工复核） |
| rule_version | VARCHAR(30) | NULL | 规则产生时写入 | 确定性规则版本；`assessment_origin='rule_based'` 时必填 |
| assessed_theory_level | SMALLINT | NULL | 评价结果 | 评价理论等级 0–4；NULL = 未评价/未知 |
| assessed_practice_level | SMALLINT | NULL | 评价结果 | 评价实践等级 0–4；NULL = 未评价/未知 |
| summary | TEXT | NULL | 评价说明 | 评价结论说明（不含伪造的验证标记） |
| created_at | TIMESTAMPTZ | NOT NULL | `_utcnow` | 创建时间 |

约束与索引：

- `uq_skill_assessments_skill_origin`：`UNIQUE(profile_skill_id, assessment_origin)`（同一技能声明在同一修订内，每种评价来源最多一条；不同来源并存，例如自评 + 规则评价）
- `ck_skill_assessments_origin`：`assessment_origin IN ('self_declared','rule_based','manual_review')`
- `ck_skill_assessments_rule_version_required`：`assessment_origin <> 'rule_based' OR (rule_version IS NOT NULL AND length(btrim(rule_version)) > 0)`
- `ck_skill_assessments_theory_level`：`assessed_theory_level IS NULL OR assessed_theory_level BETWEEN 0 AND 4`
- `ck_skill_assessments_practice_level`：`assessed_practice_level IS NULL OR assessed_practice_level BETWEEN 0 AND 4`
- `ck_skill_assessments_at_least_one_level`：`assessed_theory_level IS NOT NULL OR assessed_practice_level IS NOT NULL`
- `ix_skill_assessments_revision`：`(revision_id)`
- 不另建 `(profile_skill_id)` 单列索引：`uq_skill_assessments_skill_origin` 以 `profile_skill_id` 为前缀，已覆盖按技能声明的查询。

修订一致性（Service 同事务强制，DB 无法跨表 CHECK）：`skill_assessments.revision_id` 必须等于其 `profile_skill_id` 所属 `profile_skills.revision_id`；违反 → `422 cross_revision_reference`（错误码名称由 D05 统一冻结）。

### 4.9 `career_skill_evidence`（职业技能证据，修订内不可变；引用而非复制）

| 字段 | 类型 | 可空 | 默认/来源 | 说明 |
|---|---|---|---|---|
| id | UUID | PK | uuid4 | 主键 |
| revision_id | UUID | NOT NULL | FK `career_profile_revisions.id` RESTRICT | 所属修订快照 |
| profile_skill_id | UUID | NOT NULL | FK `profile_skills.id` RESTRICT | 支撑的技能声明（必须同修订） |
| assessment_id | UUID | NULL | FK `skill_assessments.id` RESTRICT | 可选：归属哪条评价（必须同修订且属于同一 `profile_skill_id`） |
| evidence_kind | VARCHAR(30) | NOT NULL | 创建请求 | 见下枚举 |
| education_record_id | UUID | NULL | FK `education_records.id` RESTRICT | `evidence_kind='education_record'` 时必填（同修订） |
| work_experience_record_id | UUID | NULL | FK `work_experience_records.id` RESTRICT | `evidence_kind='work_experience_record'` 时必填（同修订） |
| engineering_evidence_id | UUID | NULL | FK `engineering_evidence.id` RESTRICT（P2） | `evidence_kind='engineering_evidence'` 时必填（P2 记录，只读引用） |
| project_contribution_id | UUID | NULL | FK `project_contributions.id` RESTRICT（P2） | `evidence_kind='project_contribution'` 时必填（P2 记录，只读引用） |
| source_reference | VARCHAR(500) | NULL | 创建请求 | `external_material` 必填：证书/课程/文档等外部材料标识；`self_declaration` 可选 |
| note | TEXT | NULL | 创建请求 | 用户说明"为什么该材料能支持此技能" |
| support_role | VARCHAR(20) | NOT NULL | `'supporting'` | `primary` / `supporting` / `context` |
| created_at | TIMESTAMPTZ | NOT NULL | `_utcnow` | 创建时间 |

`evidence_kind` 取值与目标约束：

| evidence_kind | 含义 | 必须非空的引用列 | 其余引用列必须为 NULL |
|---|---|---|---|
| `self_declaration` | 用户口头/文字声明（需有 `note`） | 无 | 四个 FK 列全部 NULL |
| `education_record` | 引用本修订教育经历 | `education_record_id` | 其余三个 NULL |
| `work_experience_record` | 引用本修订工作经历 | `work_experience_record_id` | 其余三个 NULL |
| `external_material` | 引用外部材料标识（需有 `source_reference`） | 无 | 四个 FK 列全部 NULL |
| `engineering_evidence` | 引用 P2 `engineering_evidence`（只读） | `engineering_evidence_id` | 其余三个 NULL |
| `project_contribution` | 引用 P2 `project_contributions`（只读） | `project_contribution_id` | 其余三个 NULL |

约束与索引：

- `ck_career_skill_evidence_kind`：`evidence_kind IN ('self_declaration','education_record','work_experience_record','external_material','engineering_evidence','project_contribution')`
- `ck_career_skill_evidence_target`（互斥且与 kind 一一对应）：
  ```sql
  (evidence_kind = 'education_record'
     AND education_record_id IS NOT NULL AND work_experience_record_id IS NULL
     AND engineering_evidence_id IS NULL AND project_contribution_id IS NULL)
  OR (evidence_kind = 'work_experience_record'
     AND work_experience_record_id IS NOT NULL AND education_record_id IS NULL
     AND engineering_evidence_id IS NULL AND project_contribution_id IS NULL)
  OR (evidence_kind = 'engineering_evidence'
     AND engineering_evidence_id IS NOT NULL AND education_record_id IS NULL
     AND work_experience_record_id IS NULL AND project_contribution_id IS NULL)
  OR (evidence_kind = 'project_contribution'
     AND project_contribution_id IS NOT NULL AND education_record_id IS NULL
     AND work_experience_record_id IS NULL AND engineering_evidence_id IS NULL)
  OR (evidence_kind IN ('self_declaration','external_material')
     AND education_record_id IS NULL AND work_experience_record_id IS NULL
     AND engineering_evidence_id IS NULL AND project_contribution_id IS NULL)
  ```
- `ck_career_skill_evidence_self_declaration_note`：`evidence_kind <> 'self_declaration' OR (note IS NOT NULL AND length(btrim(note)) > 0)`
- `ck_career_skill_evidence_external_reference`：`evidence_kind <> 'external_material' OR (source_reference IS NOT NULL AND length(btrim(source_reference)) > 0)`
- `ck_career_skill_evidence_support_role`：`support_role IN ('primary','supporting','context')`
- `ix_career_skill_evidence_revision`：`(revision_id)`
- `ix_career_skill_evidence_profile_skill`：`(profile_skill_id)`
- `ix_career_skill_evidence_assessment`：`(assessment_id)`
- `ix_career_skill_evidence_education`：`(education_record_id)`
- `ix_career_skill_evidence_work`：`(work_experience_record_id)`
- `ix_career_skill_evidence_engineering`：`(engineering_evidence_id)`
- `ix_career_skill_evidence_contribution`：`(project_contribution_id)`

同修订/跨引用一致性（Service 在同一写事务强制）：

- `education_record_id` / `work_experience_record_id` 必须属于同一 `revision_id`，否则 422 `cross_revision_reference`。
- `assessment_id` 必须属于同一 `revision_id` 且 `assessment.profile_skill_id = career_skill_evidence.profile_skill_id`，否则 422 `cross_revision_reference` / `skill_evidence_mismatch`。
- `engineering_evidence_id` / `project_contribution_id` 必须存在；不存在 → 422 `evidence_not_found` / `contribution_not_found`；不要求与目标岗位或某个 Project 绑定（画像跨项目）。**不复制**其 `title/description/content_hash/verification_status/verification_json` 等任何内容；不建立缓存副本列。
- 不对 `engineering_evidence` / `project_contributions` 写入任何字段。

## 5. 版本管理

### 5.1 聚合根与修订生命周期

```
career_profiles.status: active ⇄ archived（显式重激活；归档后内容写门控由 D05 定义，对齐 P2 §2.3）
career_profile_revisions.status:
  draft ──confirm──▶ confirmed ──(新 confirmed 产生)──▶ superseded
  draft ──(新 draft 产生)──▶ superseded（未确认草稿被新草稿替代）
```

规则（对齐 P1 `jd_analyses` 的已验收语义）：

1. **创建画像**：`POST` 语义创建 `career_profiles`（active）；不自动创建修订。
2. **创建修订**：对 `career_profiles` 行加行锁（`SELECT ... FOR UPDATE`）；若画像为 `archived` → 409 `profile_archived`（由 D05 冻结错误码）；`version = max(version) + 1`；`parent_revision_id` 默认为最近一个 confirmed 修订（可为空）；若存在已存在的 `draft`，在同一事务内将其置 `superseded`；插入新修订（`draft`）与其全部子行；在同一事务内计算 `content_fingerprint` 并写入。独立唯一约束 `(profile_id, version)` 与部分唯一索引兜底并发。
3. **内容不可变**：修订创建后，`headline/summary/schema_version/content_fingerprint` 及所有子行**不可更新、不可删除**（draft 亦然）。用户修改草稿 = 创建下一个 draft 版本（旧 draft 自动 superseded）。Repository 层不提供内容 update/delete 原语（对齐 P1/P2 不变性写法）。
4. **确认**：锁定画像行与目标修订；仅 `draft` 可确认；同一事务内：若存在旧 `confirmed` → 置 `superseded`；目标修订 → `confirmed` 并写 `confirmed_at=now()`；刷新 `updated_at`。确认不修改内容与指纹。
5. **历史保留**：`confirmed` / `superseded` 永久保留；新修订不原地覆盖旧修订。
6. **可用性边界（供 D03）**：M3 正式分析只可引用 `status='confirmed'` 的 `career_profile_revision_id`；`draft` 仅允许"临时预览"（ADR-P3-003），不得生成正式分析结论；`superseded` 仅作历史追溯。D03 必须在分析记录中持久化 `career_profile_revision_id` 与 `input_fingerprint`，使历史分析在画像继续演进后仍可复查。
7. **归档**：`career_profiles.status='archived'` 后只读；历史修订与子行不受影响。

### 5.2 `content_fingerprint` 规范化算法（冻结候选）

定义 `CAREER_PROFILE_SCHEMA_VERSION = "1.0"`。指纹对"修订快照的逻辑内容"计算，不含数据库物理时间戳（`created_at/updated_at`）与随机主键顺序的不确定性；子行按确定性排序。

```python
# 伪代码（与 P1/P2 canonical JSON 原语一致）
def build_snapshot(revision, children) -> dict:
    return {
        "schema_version": revision.schema_version,          # "1.0"
        "profile_id": str(revision.profile_id),
        "version": revision.version,
        "parent_revision_id": str(revision.parent_revision_id) if revision.parent_revision_id else None,
        "headline": revision.headline,                      # 显式 null
        "summary": revision.summary,                        # 显式 null
        "education_records": [ ... 按 (sort_order, str(id)) 升序 ],
        "work_experience_records": [ ... 按 (sort_order, str(id)) 升序 ],
        "career_goals": [ ... 按 (sort_order, str(id)) 升序 ],
        "profile_skills": [ ... 按 str(skill_id) 升序 ],
        "skill_assessments": [ ... 按 (str(profile_skill_id), assessment_origin, str(id)) 升序 ],
        "career_skill_evidence": [ ... 按 (str(profile_skill_id), str(assessment_id or ""), evidence_kind, str(id)) 升序 ],
    }

canonical = json.dumps(snapshot, sort_keys=True, separators=(",", ":"),
                       ensure_ascii=False, default=str)
content_fingerprint = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
```

各子行序列化字段（固定键、缺失显式 `null`）：

- `education_records`：`id, institution, degree, field_of_study, start_date(ISO date|null), end_date, description, highlights_json, sort_order`
- `work_experience_records`：`id, organization, role_title, employment_type, start_date, end_date, description, highlights_json, sort_order`
- `career_goals`：`id, title, target_role, target_industry, description, target_date, target_job_id(str|null), sort_order`
- `profile_skills`：`id, skill_id(str), self_assessed_theory_level, self_assessed_practice_level, declaration_note`
- `skill_assessments`：`id, profile_skill_id(str), assessment_origin, rule_version, assessed_theory_level, assessed_practice_level, summary`
- `career_skill_evidence`：`id, profile_skill_id(str), assessment_id(str|null), evidence_kind, education_record_id(str|null), work_experience_record_id(str|null), engineering_evidence_id(str|null), project_contribution_id(str|null), source_reference, note, support_role`

说明：

- 子行 `id` 在入库前由应用层生成（`uuid4`），因此同内容重复创建会产生不同 `id` 与不同指纹；指纹定义是"内容 + 行身份"的精确快照标识，不是去重键。同一修订内不得产生两个指纹相同的不同修订（不做去重，只做校验：创建后重算必须等于已存值）。
- `skill_catalog` 的 `name/category/taxonomy_version` 不进入指纹（目录是可演进的共享词表）；D03 的 `input_fingerprint` 如需纳入目录版本，由 D03 在设计自己的输入清单时显式包含 `skill_taxonomy_version`（D01 只要求修订自身可复现）。
- P2 引用对象（`engineering_evidence` / `project_contributions`）的状态不进入 M1 指纹；D03 快照输入时应记录所引用 P2 记录的 ID 与当时状态摘要，确保可复现（D03 负责）。
- 校验规则：写入事务提交前，用已分配 ID 与最终值重算并与存储列比对；测试断言 `recompute == content_fingerprint`。

### 5.3 事务与并发（供 D05 冻结 API 使用）

- 每请求一会话一事务（沿用 `apps/api/app/api/helpers.py::run_in_transaction` 模式）。
- 所有有状态写操作必须携带 `Idempotency-Key`，复用 `idempotency_records`（不新增幂等表）；建议 operation 命名（D05 最终确认）：`career_profiles:create`、`career_profiles.update:{profile_id}`、`career_profiles.revisions.create:{profile_id}`、`career_profiles.revisions.confirm:{revision_id}`。
- 版本号分配、draft supersede、confirm 切换均在同一事务与行锁内完成；唯一索引兜底。
- M1 不含 LLM 调用，不写 `runs`，不修改 P1 运行模型。

## 6. 技能等级模型

### 6.1 等级定义（0–4，序数）

| 值 | 名称（zh-CN） | 语义 | 典型依据 |
|---|---|---|---|
| 0 | 未接触 | 明确没有接触过该技能 | 用户明确确认 |
| 1 | 理论了解 | 理解概念/原理，完成课程、阅读或证书学习，但缺少实践 | 课程、书籍、证书 |
| 2 | 指导实践 | 在他人的指导下或教学环境中完成过练习/小任务 | 课程实验、练习项目 |
| 3 | 独立实践 | 能独立完成真实任务并交付结果 | 实习、工作、个人项目、工程证据 |
| 4 | 熟练/可指导他人 | 能设计、评审并指导他人，处理复杂或异常场景 | 多项目实践、系统验证证据 |

### 6.2 两个独立维度

- **理论等级**（`*_theory_level`）与**实践等级**（`*_practice_level`）是**两个独立可空维度**，分别存储；不要求 `practice ≤ theory`，也不互相推导（实践可以高于理论，反之亦然）。
- **NULL 表示"未知/未声明"**，与 `0`（明确未接触）严格不同（落实 ADR-P3-003「不能把未知技能自动认定为零能力」）。
- `profile_skills` 的 `self_assessed_*` 是用户声明；`skill_assessments.assessed_*` 是对应的评价结论；两者分表保存，不互相覆盖。同一技能可同时存在 `self_declared` 与 `rule_based` 评价，由 D03 的确定性规则决定如何比较（D01 不规定差异判定）。
- 没有 `profile_skills` 行的技能 = 画像中未出现（未知），不是等级 0。D03 判定"技能不足"前必须先确认该技能在画像中存在且等级低于要求；不存在则属于"信息未知"或"需补充声明"，不得直接判 0 能力。

## 7. 证据可信度模型（派生，不落库复制）

`career_skill_evidence` 每一行按其 `evidence_kind` 与**所引用对象的当前状态**（只读实时读取）派生可信度分级；**不**在 M1 表中保存 `verification_status` 副本，也不修改 P2 记录（ADR-P3-006）。

### 7.1 分级表

| 级别 | 名称 | 来源与判定 | 对应 ADR-P3-002 语义 |
|---|---|---|---|
| E0 | `self_declared` | `evidence_kind='self_declaration'`；或仅 `profile_skills` 自评而无证据行 | 用户声明掌握 |
| E1 | `material_provided` | `evidence_kind IN ('education_record','work_experience_record','external_material','project_contribution')` | 用户提供了相关材料 |
| E2 | `engineering_recorded` | `evidence_kind='engineering_evidence'` 且引用行 `verification_status='unverified'` | 有工程实践记录（未系统验证） |
| E3 | `engineering_source_checked` | `evidence_kind='engineering_evidence'` 且引用行 `verification_status='source_checked'` | 有工程实践记录且来源已核对 |
| E4 | `system_verified` | `evidence_kind='engineering_evidence'` 且引用行 `verification_status='system_verified'` | 已经过系统验证 |

独立标记（与级别正交，优先于级别语义）：

- `invalid`：引用行 `verification_status='rejected'` → 不得作为支持证据；在 UI/分析中按"反证/已拒绝"展示。
- `stale`：引用行 `verification_status='stale'` → 保留历史引用，但不得计为当前充分支持证据；分析需明确标注过期。

### 7.2 规则

1. 可信度是读取/分析时计算的派生视图，不是存储列；同一 `career_skill_evidence` 行在 P2 引用对象状态变化后可信度随之变化，且历史分析结果由 D03 快照冻结，不回写。
2. 用户声明（E0）不自动升级为 E2/E3/E4；`project_contribution` 永远为 E1（P2 贡献声明语义为 `user_declared`），不因被引用而变成系统验证。
3. E4 仅当 P2 `engineering_evidence.verification_status='system_verified'` 时成立；M1 自身不产生 `system_verified` 技能标记。
4. "证据是否充分"属于 M3 规则（D03），本模型只定义单条证据的可信度分级；D03 可组合多条证据得出充分性，但不得改写上述分级定义。
5. 对 `engineering_evidence`/`project_contribution` 的引用只是外键；UI/输出可实时读取其标题、状态等摘要字段，但 M1 表不复制、不缓存这些内容。

## 8. 数据归属与隐私边界

1. **归属预留位**：`career_profiles.owner_id VARCHAR(100) NOT NULL` 作为归属作用域列（其他 M1 表通过所属画像/修订间接归属）。`owner_id` 由服务端归属解析器产生，**永不**从请求体/查询参数接收（Pydantic `extra=forbid`，公开 Schema 不含该字段）。P3.0 单用户模式下的具体取值来源（部署配置常量或将来 `owners` 表）、最终列名/类型与所有端点的服务端隔离过滤策略，由 **P3.0-D05** 冻结；若 D05 选择不同实现，以 D05 为准并在迁移前同步本文件。
2. **不冒充认证**：`owner_id` 不是用户账号，也不证明身份；P2 既有 `created_by`（如 `local_user`）仅是创建来源审计字段，**不得**当作身份认证或所有权凭证使用（ADR-P3-005）。P3.0 仍只绑定 127.0.0.1 本机，无登录、无多租户。
3. **数据分级**：M1 内容属于个人敏感职业数据（教育经历、工作经历、职业目标、技能自评）。约束：
   - 不写入日志正文、错误信息、事件追踪；日志只允许出现 ID、状态码、操作名与计数。
   - 请求/响应校验错误回显字段名与约束，不回显整段敏感文本。
   - 列表接口返回精简摘要，完整内容只在详情接口（由 D05 定义）。
   - 仓库、测试与示例数据只使用合成数据；不提交真实简历、真实工作经历或真实面试记录。
4. **P2 交叉引用边界**：`engineering_evidence`/`project_contributions` 仅通过 UUID 引用；M1 读取时实时联查状态（只读），不得反向写入或修改 P2 记录；P2 归档门控不影响历史引用读取，但已归档项目的新证据不会被创建。
5. **本地存储**：M1 不新增文件上传/对象存储；`external_material` 只存引用标识 `source_reference` 与说明，不存文件内容。若未来需要上传简历附件，属于新的隐私设计，须另行 ADR。
6. **导出/删除**：P3.0 API 不提供物理删除；导出与删除（含个人数据主体请求）的端点与流程由 D05 提出并经架构师审查；任何清除必须保留历史完整性与 P2 不改写约束（见 §9）。

## 9. 删除与历史保留规则

1. **无物理删除原语**：P3.0 不提供对 `career_profiles`、`career_profile_revisions`、任一修订子表、`skill_catalog` 的 DELETE 端点；Repository 层不实现 delete 方法。所有外键 `ON DELETE RESTRICT` 作为最后防线。
2. **画像归档代替删除**：`career_profiles.status` `active → archived`，归档后内容只读，可显式重激活（具体门控由 D05 对齐 P2 §2.3 冻结）。历史修订与引用永久保留。
3. **技能目录停用代替删除**：`skill_catalog.status` `active → deprecated`；已引用 deprecated 技能的修订仍可读、可追溯；新写入是否允许引用 deprecated 条目由 D05 校验规则冻结（默认拒绝新建引用，历史读取允许）。
4. **修订不被覆盖**：`superseded` 修订永久保留，用于解释历史分析与后续建议；M3 引用确认修订后，即使画像产生新版本，旧分析仍指向旧修订 ID 与旧指纹。
5. **未来个人数据清除**：如产品后续需要"删除我的画像/导出后清除"，必须作为独立 ADR 与受控运维流程设计：须处理被 `gap_analyses`（未来表）引用的修订、RESTRICT 外键与审计可追溯性，不得以静默级联删除破坏历史；本设计预留该决策点是"删除所有带 FOREIGN KEY 的引用/先解引用/或改用受控脱敏"，但不在 P3.0 实施、不在本文件授权。
6. **草稿清理**：不设自动清理任务。被新草稿替代的 `superseded` 草稿同样保留（与 P1 对旧 draft 的处理一致：标记 superseded，不删除）。

## 10. 与 P1/P2 的复用边界与兼容性说明

| 概念 | 复用的既有对象 | 本设计的做法 | 不做什么 |
|---|---|---|---|
| 岗位与 JD | P1 `jobs` / `job_revisions` | `career_goals.target_job_id` 可选引用 `jobs.id`；M3 的输入 `job_revision_id` 来自 P1 | 不建 Job/JD/Revision 副本；不改 `jobs` 表 |
| 岗位要求 | P1 `requirements` / `requirement_evidence` | D02 建映射引用 `requirements.id`；M3 通过 `jd_analysis_id` 读取 | 不重建 Requirement/Analysis |
| JD 分析 | P1 `jd_analyses` | D03 只允许引用 confirmed 分析（ADR-P3-003） | 不改 Analysis 状态机/schema_version |
| 工程项目 | P2 `projects` | 个人项目留在 P2；技能证据通过 `project_contribution_id` 或 `engineering_evidence_id` 间接引用 | 不建重复的项目表；工作经历不得登记个人项目 |
| 工程证据 | P2 `engineering_evidence` | 仅只读外键引用；可信度实时派生 | 不复制内容/哈希/验证状态；不写 P2 表；不产生新的 engineering evidence |
| 贡献声明 | P2 `project_contributions` | 仅只读外键引用（E1） | 不改 P2 贡献语义或百分比规则 |
| 幂等 | P1 `idempotency_records` | D05 为 M1 端点登记 operation 名 | 不新建幂等表 |
| 能力分类 | P1 taxonomy v1（`CapabilityCategory`） | `skill_catalog.category` 复用同一 12 值词表 | 不新建第二套分类枚举 |
| 数据库迁移 | `0001`–`0006` 已冻结 | 未来 P3 迁移（D05 规划的 `0007+`）仅新增 9 张表与索引 | 不改既有迁移/表/约束；不创建 0007 |

兼容性结论：本设计**不触及** P1/P2 任何已验收表结构与不变量；新增 9 张表全部为后置增量迁移可添加；P2 的 Archived 门控、Evidence 不可物理删除、Contribution 语义、Snapshot 不可变等规则均保持不变。已冻结契约 `docs/p2/API_CONTRACT_P2_V1_R2.3.md` 与 `docs/DATABASE_SCHEMA_P2_T3_T5_PROPOSAL_R2.2.md` 不修改。

## 11. 未来迁移提示（仅供 D05，不执行）

- 建议迁移顺序（D05 最终决定，且必须在设计冻结并获单独授权后才创建）：`career_profiles` → `career_profile_revisions` → `education_records` / `work_experience_records` / `career_goals` / `skill_catalog` → `profile_skills` → `skill_assessments` → `career_skill_evidence`；`downgrade()` 逆序。
- 迁移必须经由 `apps/api/migrations/env.py` 统一守卫；不得复用/改写 `t1_6b_upgrade_head=True` 专用入口；不得绕过目标库校验（架构师 P2 关闭审查记录的流程偏差不再重复）。
- 预计迁移后表集合：16 张业务表 + 9 张 = 25 张业务表（另有 `alembic_version`）；具体以 D05 迁移计划为准。
- 测试计划（D05 展开）：迁移升级/降级/精确表集合断言、`compare_metadata` 零漂移、CHECK/唯一/部分唯一约束测试、跨修订引用 Service 校验测试、指纹可复现测试、可信度派生单元测试；仅使用 `workbench_test` 与合成数据。

## 12. 验收标准对照（自检）

| D01 验收标准 | 本设计的落实 | 状态 |
|---|---|---|
| 职业画像能够独立版本化 | `career_profiles` + `career_profile_revisions`；版本唯一、部分唯一 draft/confirmed、状态机、不可变内容与确认事务 | ✅ 已设计 |
| 技能声明与技能证据分离 | `profile_skills`（声明）/`skill_assessments`（评价）/`career_skill_evidence`（证据引用）三表分离 | ✅ 已设计 |
| 能够区分理论掌握和实际实践 | 理论/实践两个独立可空 0–4 等级，NULL≠0 | ✅ 已设计 |
| 能够支持未来 JD Skill Mapping | `skill_catalog.skill_key` 稳定键 + `taxonomy_version` + 复用 P1 `CapabilityCategory` + `aliases_json` | ✅ 已预留（D02 细化映射表） |
| 能够支持 M3 的历史输入快照 | 修订不可变、`content_fingerprint`、仅 confirmed 可作正式分析、历史保留 | ✅ 已预留（D03 定义分析表） |
| 不重复 P2 工程项目和工程证据实体 | 仅外键只读引用 P2 `engineering_evidence` / `project_contributions`；`employment_type` 排除 personal_project；不新建项目/证据表 | ✅ 已核对 |

## 13. 假设与未决问题

假设（Assumption）：

- A-01：技能目录 `skill_catalog` 是全局共享词表（跨画像/修订），修订通过 `profile_skills.skill_id` 引用；目录条目本身的演进不使历史修订失效。
- A-02：`skill_catalog.category` 复用 P1 taxonomy v1 的 12 个分类值；若 D02 认为需要独立技能分类，需在 D02 提出并修订本设计，不擅自另起枚举。
- A-03：每个画像允许多个修订并存（1 draft + 1 confirmed + N superseded），与 P1 `jd_analyses` 相同；是否允许多个画像由产品决定，数据模型允许。
- A-04：日期按"月精度取当月 01 日、日精度取实际日期"存储为 `DATE`；仅作展示与时长计算，不存时区。
- A-05：`skill_assessments` 的 `rule_based` 评价规则与版本由 D03/D05 定义；D01 只预留 `assessment_origin` 与 `rule_version`。
- A-06：P3.0 不提供 M1 文件上传；证书/课程等以 `external_material.source_reference` 文本记录。

未决问题（Open Issues，需架构师/PO 或后续任务裁决）：

- O-01：`owner_id` 的最终列名、类型、取值来源与所有端点的服务端隔离过滤策略 → **P3.0-D05 冻结**（本设计已预留 NOT NULL 列与"禁止客户端传入"规则）。
- O-02：单用户是否限制"仅一个 active 画像"；当前数据模型不限制。若产品要求唯一，可加部分唯一索引 `(owner_id) WHERE status='active'`，需 PO 确认。
- O-03：`skill_catalog` 初始种子条目与命名/别名规范、是否允许用户自建技能及其审核流程 → D02 提案。
- O-04：教育/工作经历的第三方核验不在 P3.0 范围；当前 E1 仅代表"用户提供材料"，不冒充已验证。
- O-05：个人数据导出/清除的合规流程与受控脱敏方案 → D05/未来 ADR（本设计仅记录冲突点与约束）。
- O-06：`career_profile_revisions.content_fingerprint` 是否需要在 M3 `input_fingerprint` 中再叠加 `skill_taxonomy_version` → D03 设计输入清单时决定。
- O-07：D05 若决定不落地 `owner_id` 列而采用其他归属方案，需在 P3.0 冻结前回改本 §4.1/§8 并重新通过架构师审查。

## 14. 自检结果（对照 Part IV 守卫与交付要求）

- [x] 仅新增 `docs/p3/` 与 `docs/adr/ADR-P3-*.md` 文档；未改 P1/P2 业务代码、既有 Migration、ORM、Alembic、依赖、`docs/dev-log/`。
- [x] 未执行数据库升级/降级/Stamp/重建，未连接开发库写操作，未创建 `0007`。
- [x] 未执行 Git commit/push。
- [x] 交付文件清单、设计说明、ADR 引用、假设与未决问题、自检、兼容性说明均已包含。
- [x] 约束/索引均给出命名（`ck_`/`uq_`/`ix_`）；所有外键 `RESTRICT`；软枚举全部 `VARCHAR + CHECK`；无 server default。
- [x] 未重复 P1 JD 实体、P2 项目/证据实体；个人项目不被登记为工作经历。
- [x] P3.0 无新增依赖、无 LLM、无上传附件。

> 本文件为 D01 设计交付，等待架构师审查与 P3.0 设计冻结；不构成 P3.1 编码授权。