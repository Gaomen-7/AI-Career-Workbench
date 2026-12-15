# AI Career Workbench V3.0
# P1 — JD Intelligence Engine 最终详细设计

- 文档版本：1.3 Final Design Baseline（Design Amendment — ADR-P1-006/007）
- 日期：2026-12-15
- 修订记录：R1（2026-12-15）— 按 PO/架构审查意见更新 §13/§15 文档同步状态；§0.1/§8.2 明确 MockProvider 与 JDFixtureProvider 区分及默认 `jd_fixture`；§7.4 补充元数据并发策略；§7.7/§7.10 同步命名。详见 docs/dev-log/P1_LOG.md。
- 修订记录：R2（2026-12-15）— PO 正式批准设计修订：ADR-P1-006（BR-05 方案 A，requirements 新增 requirement_type_source）、ADR-P1-007（Revision 双重去重）、Analysis schema_version 1.0→1.1；修订 §0/§2.4/§3.2/§5.3/§5.5/§5.6/§5.9/§7.4/§7.7/§10.2/§11/§12.2。详见 docs/dev-log/P1_LOG.md §9。
- 修订记录：R3（2026-12-15）— ChatGPT 最终文档一致性修订：§13 P1-T0b 状态更新为 CLOSED — Architecture & Design Freeze（历史记录保留）；§5.8 补充 idempotency operation 规范化命名（集合级 jobs:create，ADR-P1-003 决策不变）。详见 docs/dev-log/P1_LOG.md §10。
- 对应阶段：P1-T0b — Architecture Decision & Design Freeze（含 2026-12-15 设计修订）
- 设计状态：Product Owner 五项决策全部批准；设计修订 ADR-P1-006/007 与 schema_version 1.1 已批准
- 编码状态：**未授权；本文件不是业务编码授权**
- 基线提交：`b5c0604b0d110abd150b2998f61489e4ece6ff3d`（来自 P1-T0 豆包只读核验报告）；文档修订基线 `a19d8dabd02cbabd04c77c3a98af220edbdc6c9d`（T0b 文档独立提交）
- 仓库：<https://github.com/Gaomen-7/AI-Career-Workbench>

> 本文是 P1 的设计基线。凡标记为“设计要求”的内容，是后续实施必须遵循的契约；凡标记为“默认参数”的数值，是初始配置建议，真实模型供应商选定后仍须验证。本文不表示任何功能已经实现或测试通过。

---

## 0. 决策摘要与适用原则

Product Owner 已明确批准以下五项架构决策：

1. 产品范围与功能编号：批准。
2. API 与数据库设计：批准。
3. 可靠性架构：批准。
4. LLM 工程策略：批准。
5. 测试与验收策略：批准。

补充意见：无。

2026-12-15 设计修订（PO 正式批准）：ADR-P1-006 — BR-05 采用方案 A，requirements 新增 `requirement_type_source`；ADR-P1-007 — Revision 复用须 content_hash 与规范化 metadata_json 双重一致；Analysis `schema_version` 升级为 1.1。

### 0.1 已冻结的核心原则

- P1 仅实施全局功能 `F01 — JD Intelligence`，只分析岗位侧信息。
- 全局 `F01–F08` 编号保持原样；P1 内部使用 `P1-01–P1-07`；工程任务使用 `P1-T0b`、`P1-T1` 等编号。
- 个人能力诊断 `F02`、专项项目规划 `F03` 不属于当前 P1 交付范围；后续另行排期，不重编号 P2–P6。
- 岗位原文、JD Revision、Analysis 报告、Workflow Run 分别管理，均可追溯。
- API 将“创建/保存岗位”与“启动分析”分离。
- 数据库采用独立 `idempotency_records`；后台执行采用单进程、有界 Worker 和 PostgreSQL 原子任务认领。
- Run 与 Analysis 具有独立状态机；用户审核不延长后台任务运行生命周期。
- P1 JD Workflow 默认使用 JD Fixture Provider（建议配置名 `jd_fixture`），无网络、无付费 API；保留现有 echo MockProvider 及其全部既有测试。不允许真实 LLM、网络调用或付费 API。真实 LLM 供应商、SDK/HTTP 依赖及发送真实 JD 的能力，必须另行批准。
- 证据引用必须逐字可定位到 JD 原文；后端 offset 采用 Python Unicode code point 半开区间，前端负责 UTF-16 转换。
- requirements 区分能力识别来源（`source_type`）与必要性分类来源（`requirement_type_source`），两者独立，不得混淆（ADR-P1-006）。
- Revision 复用须 `content_hash` 与规范化 `metadata_json` 同时一致于最新 Revision（ADR-P1-007）。
- CI 中 PostgreSQL 不可用必须失败；本地开发测试可按既有策略 skip。
- 只能通过新增 Alembic migration 扩展数据库，绝不修改已应用的 `0001_baseline.py`。

### 0.2 权威性与冲突处理

设计优先级：

1. Product Owner 已批准的本文件及 ADR；
2. 仓库 `AGENTS.md` 与实际工程约束；
3. 经批准修订的 `PRD.md`、`SYSTEM_ARCHITECTURE.md`、`DATABASE_SCHEMA.md`、`DEVELOPMENT_ROADMAP.md`；
4. 原始交接材料及历史会话记录。

如果实际仓库与本文不一致，Coding Agent 必须先报告差异，不得自行覆盖既有实现或扩大范围。

---

## 1. 基线事实与核验边界

P1-T0 豆包只读核验报告记录：

- 本地分支 `main`，与 `origin/main` 同步；
- HEAD 为 `b5c0604b0d110abd150b2998f61489e4ece6ff3d`；
- 工作区干净；
- 本地 HEAD 与只读 `git ls-remote origin refs/heads/main` 返回值一致；
- 提交链为 `017562e → db43882 → 683d9b5 → b5c0604`；
- P0 `LLMProvider.complete_json(LLMRequest) -> LLMResponse` 已存在；
- 现有 MockProvider 是确定性 echo，不是 JD 业务分析；
- Alembic `0001_baseline.py` 是空 baseline；
- 现有集成测试连接独立 `workbench_test`；
- `RequestValidationError` 当前未注册统一错误处理器；
- `statement_timeout=5000` 当前硬编码；
- `LLMResponse` 当前没有 usage 字段；
- 前端为 Next.js 16 / React 19 / TypeScript strict。

**核验限制：** P1-T0 未运行 pytest、ruff、mypy、tsc、ESLint、Next build 或 Alembic 命令；未重新检查数据库实际 schema；未调用真实 LLM。P0 历史测试结果仅来自既有 P0_LOG，不应表述为本轮重跑结果。

---

## 2. 产品范围与功能编号

### 2.1 全局编号与 P1 内部编号

| 全局功能 | 含义 | 当前安排 |
|---|---|---|
| F01 | JD Intelligence / 岗位智能分析 | 当前 P1 实施 |
| F02 | Skill Gap Analysis / 个人能力诊断 | 后续阶段，不在当前 P1 |
| F03 | Job-Oriented Project Builder / 专项项目规划 | 后续阶段，不在当前 P1 |
| F04–F08 | 沿用原 PRD 定义 | 不在本次重编号或重定义范围 |

P1 内部模块全部属于 F01：

| P1 内部编号 | 模块 | 主要职责 |
|---|---|---|
| P1-01 | JD Importer | 粘贴、编辑、保存 JD 与岗位元数据 |
| P1-02 | JD Parser | 提取岗位概要、职责、任职要求、技术栈、非技能条件 |
| P1-03 | Skill Extractor | 从技术名词提炼实际工程能力，归一化能力标签 |
| P1-04 | Requirement Classifier | 分类必要条件、加分项、未明确要求及来源类型 |
| P1-05 | JD Analyzer | 形成岗位能力结构、重要程度及未知项 |
| P1-06 | Analysis Repository | 保存报告、版本、证据、历史与来源信息 |
| P1-07 | Analysis Review | 人工审核、修订、确认报告 |

**路线图修订要求：** 原 DEVELOPMENT_ROADMAP 中 P1 退出标准“F01–F03 通过”与当前范围冲突，必须改为“F01 / P1-01–P1-07 通过”。F02、F03 保留原全局编号并从当前 P1 退出标准中移出。P2–P6 阶段编号和定义不变。不得把“P1-B”作为新的全局阶段编号；如需临时排期名称，只能作为内部规划标签。

### 2.2 P1 实施范围

**包含：**

- JD 文本粘贴、编辑、保存和历史版本；
- 岗位元数据（岗位名称、公司、来源 URL）；
- JD 结构化解析；
- 技术名词与工程能力区分；
- 能力归一化、分类、必要条件/加分项分类；
- 重要程度判断；
- 明确要求、合理推断、未知的来源区分；
- 原文证据定位；
- 分析报告持久化、版本管理、人工修订与确认；
- Mock 工作流、运行状态、失败、重试、取消和恢复；
- 岗位列表、详情和分析报告前端工作区。

**明确不包含：**

- 个人画像、个人技能录入、岗位匹配率、能力差距诊断；
- 专项项目生成、Vibe Coding、项目代码审查与部署；
- 简历生成、简历改写、面试训练；
- 招聘网站爬虫或自动抓取来源 URL；
- RAG、pgvector、MCP、LangGraph、多 Agent 编排；
- Redis、Celery、分布式任务队列；
- 认证、多租户和跨用户数据隔离；
- 未经另行批准的真实 LLM Provider、外部模型 API 或付费调用。

### 2.3 用户流程

1. 创建岗位并粘贴 JD；可选填写岗位名称、公司和来源 URL。
2. 保存岗位与不可变 JD Revision，返回岗位 ID 和 Revision ID。
3. 用户显式启动指定 Revision 的分析任务。
4. 后台 Worker 执行分析；前端查询 Run 状态。
5. 分析成功后形成 draft Analysis，用户查看岗位概要、职责、技术栈、能力要求、证据及未知项。
6. 用户可以确认，或创建一个人工修订版本。
7. 确认后的报告成为该 JD Revision 当前确认报告；旧版本保留。

### 2.4 业务规则

**BR-01 技术名词不等于工程能力。** 例如 LangGraph 是技术名词；Agent 工作流设计、状态管理、工具调用治理是能力维度。模型必须根据 JD 证据判断，不得机械映射或过度推断。

**BR-02 来源类型：** `explicit`（原文明确）、`inferred`（合理推断），指能力识别来源；必要性分类来源另由 `requirement_type_source` 表达（BR-05、ADR-P1-006）。`unknown` 信息统一放入 `unknowns`，不作为已识别能力写入 requirements，不计入能力统计。

**BR-03 要求类型：** `required`、`preferred`、`unspecified`。必要/加分分类与重要程度相互独立。

**BR-04 重要程度：** `critical`、`high`、`medium`、`low`、`unknown`。这是基于 JD 职责关系的定性分析，不是企业披露的招聘权重。

**BR-05 推断保守与双来源：** inferred 能力默认 `requirement_type=unspecified`。能力识别来源由 `source_type` 表达，必要性分类来源由 `requirement_type_source`（`explicit`/`inferred`）表达，两者独立、不得混淆（ADR-P1-006）。只有当原文明确支持该能力的必要/加分属性（`requirement_type_source=explicit` 且存在有效 evidence）时，才允许赋予 `required` 或 `preferred`；`requirement_type_source=inferred` 时 `requirement_type` 必须为 `unspecified`。不得从某技术名词的 required 属性自动继承其推断能力的 required 属性。`source_type=inferred` 必填 `reasoning_summary`。

**BR-06 非技能条件：** 学历、工作年限、地点、语言、签证、出差等条件单独结构化，保留原文、否定、AND/OR、范围及任选关系，不得转换为工程能力。

**BR-07 未知项：** JD 没有提供的信息应列为 unknown，例如具体模型供应商、部署规模或状态持久化要求；不得通过常识补写为招聘要求。

**BR-08 不生成虚假指标：** 不生成候选人匹配率、录取概率、商业价值、企业招聘权重百分比或无法证实的精确分数。

**BR-09 历史不可覆盖：** JD 修改产生新 Revision；重新分析产生新 Run 和新 Analysis；人工修订产生新 Analysis；旧原文、旧报告和证据保留。

---

## 3. 能力模型与分析输出

### 3.1 能力分类 taxonomy v1

`programming`、`llm_application`、`agent_engineering`、`retrieval`、`backend`、`data_engineering`、`infrastructure`、`quality_assurance`、`observability`、`system_design`、`professional`、`other`。

taxonomy 需要带版本号，当前为 `taxonomy_version=1.0`。扩展类别不应改变历史报告的分类含义。

### 3.2 Requirement 对象

```json
{
  "capability_key": "agent.workflow_design",
  "name": "Agent 工作流设计",
  "category": "agent_engineering",
  "description": "设计和构建具备明确状态与控制流的 Agent 工作流",
  "technologies": ["LangGraph"],
  "requirement_type": "unspecified",
  "requirement_type_source": "inferred",
  "importance": "high",
  "source_type": "inferred",
  "reasoning_summary": "JD 要求构建 Agent 应用并提到 LangGraph；工作流设计是相关能力推断，但原文未明确说明其为硬性条件。",
  "evidence": [
    {"segment_id": "S003", "quote": "熟悉 LangGraph，能够构建 Agent 应用"}
  ]
}
```

模型只输出 `segment_id` 和逐字 `quote`，不得生成数据库 ID、字符 offset、Run 状态或用户确认状态。offset 由后端计算。`source_type` 为能力识别来源，`requirement_type_source` 为必要性分类来源；推断能力在原文对其必要性有明确表述时可标 `required`（`source_type=inferred`、`requirement_type_source=explicit`），见 ADR-P1-006。

### 3.3 报告结构

`summary_json` 至少包括：

- `role_summary`：岗位概要及证据；
- `responsibilities`：职责列表，每项附 evidence；
- `technologies`：技术名词及关联证据；
- `non_skill_requirements`：非技能条件，保留原文和逻辑关系；
- 可选的岗位上下文信息，但不得加入无证据的推断事实。

`requirements` 保存已识别能力；`unknowns_json` 保存无法确定的信息。概要、职责、技术栈和非技能条件的 evidence 与能力 evidence 使用相同的原文引用规则。

---

## 4. 系统架构

### 4.1 分层

- Presentation：Next.js 16 / React 19 / TypeScript strict。
- API：FastAPI 路由、Pydantic 请求响应校验、统一错误处理。
- Application：Job Service、Analysis Service、Run Service、事务协调。
- Workflow：单一逻辑 JD Analyst 工作流，不拆分成多个独立 LLM Agent。
- Domain：岗位、Revision、Analysis、Requirement、Evidence、Run 领域模型及确定性规则。
- Repository：SQLAlchemy 2.0 同步 Session 与 PostgreSQL。
- Provider：供应商无关 `LLMProvider` 接口；Mock echo 保留；JD Fixture Provider 独立实现。

### 4.2 模块边界

API 不直接执行模型调用或编写 SQL 业务逻辑。Service 负责事务与业务流程。Workflow 负责模型调用和阶段编排。Domain 负责校验规则。Provider 负责模型协议适配。日志不得记录原始 JD、密钥或完整模型输入。

### 4.3 P1 建议目录

```text
apps/api/app/
├── api/{jobs,analyses,runs}.py
├── core/{config,db,errors}.py
├── domain/jd/{entities,schemas,enums,validators}.py
├── repositories/{jobs,analyses,runs,idempotency}.py
├── services/{job_service,analysis_service,run_service}.py
├── workflows/jd_intelligence/{workflow,parser,normalizer,evidence_validator,worker}.py
├── providers/{base,mock,jd_fixture,registry}.py
├── prompts/jd_analysis/v1.md
└── main.py
```

以上是建议布局。Coding Agent 必须先阅读真实仓库 `AGENTS.md`，并按既有工程风格最小化新增文件，不得为追求目录一致而大规模重构 P0。

---

## 5. 数据库详细设计

### 5.1 通用规则

- 主键使用 UUID；时间使用 `TIMESTAMPTZ`，应用层以 UTC 处理。
- 所有外键建立索引或由唯一索引覆盖。
- P1 通过 `0002_jd_intelligence.py` 新增业务表；不修改 `0001_baseline.py`。
- P1 不创建 `profiles`、`user_skills` 或 `skill_gap_reports`。
- 岗位与报告不提供物理删除 API；归档保留历史。历史外键采用 RESTRICT，避免误删。
- JD 原文、Analysis 内容、Requirement 和 Evidence 创建后不原位编辑；人工修改通过新版本完成。允许更新的字段仅限生命周期状态、更新时间、运行状态等。

### 5.2 `jobs`

| 字段 | 类型 | 规则 |
|---|---|---|
| id | UUID | PK |
| title | VARCHAR(200) | nullable |
| company | VARCHAR(200) | nullable |
| source_url | TEXT | nullable，仅保存 URL，不抓取 |
| status | VARCHAR(20) | active / archived |
| created_at / updated_at | TIMESTAMPTZ | NOT NULL |

不包含 `profile_id`，不直接存储可变 `raw_jd`。

### 5.3 `job_revisions`

| 字段 | 类型 | 规则 |
|---|---|---|
| id | UUID | PK |
| job_id | UUID | FK jobs.id, RESTRICT |
| version | INTEGER | 正整数 |
| raw_jd | TEXT | 原始完整文本，不可变 |
| content_hash | CHAR(64) | 原文 UTF-8 字节 SHA-256 |
| metadata_json | JSONB | Revision 创建时 title/company/source_url 快照 |
| created_at | TIMESTAMPTZ | NOT NULL |

唯一约束 `(job_id, version)`。Revision 版本按 job 行锁定后递增。不带 jd_text 的纯元数据更新不创建新 JD Revision。Revision 复用须 `content_hash` 与规范化 `metadata_json` 同时一致于最新 Revision（ADR-P1-007）；正文相同但元数据快照不同则创建新 Revision，保留历史元数据快照。规范化元数据：固定键 title/company/source_url、键排序、紧凑 JSON、`ensure_ascii=False`、缺失显式 null；不静默 trim 或改写元数据。`content_hash` 只计算 raw_jd UTF-8 字节 SHA-256。

### 5.4 `runs`

| 字段 | 类型 | 规则 |
|---|---|---|
| id | UUID | PK |
| job_revision_id | UUID | FK job_revisions.id, RESTRICT |
| workflow | VARCHAR(100) | `jd_intelligence` |
| status | VARCHAR(20) | queued/running/succeeded/failed/cancelled |
| provider | VARCHAR(100) | 可空，调用后写入实际 provider |
| model | VARCHAR(150) | 可空，调用后写入实际 model |
| prompt_version | VARCHAR(30) | 可空或实际版本 |
| attempt_count | INTEGER | 本 Run 实际 LLM 调用次数 |
| checkpoint_json | JSONB | 当前 stage 与非敏感执行摘要 |
| error_json | JSONB | 稳定错误码、脱敏摘要、retryable |
| usage_json | JSONB | 实际供应商 usage；不可用则 NULL |
| retry_of_run_id | UUID | nullable FK runs.id，重试来源 |
| cancel_requested_at | TIMESTAMPTZ | nullable |
| started_at / finished_at | TIMESTAMPTZ | nullable |
| created_at / updated_at | TIMESTAMPTZ | NOT NULL |

幂等信息统一保存在 `idempotency_records`，不在 runs 内重复维护另一套幂等表。Run `attempt_count` 统计当前 Run 的模型调用次数；`retry_of_run_id` 表示一次新的重试 Run 与前次失败 Run 的关系。

### 5.5 `jd_analyses`

| 字段 | 类型 | 规则 |
|---|---|---|
| id | UUID | PK |
| job_revision_id | UUID | FK job_revisions.id, RESTRICT |
| run_id | UUID | nullable UNIQUE FK runs.id；LLM 生成时非空，人工派生时可空 |
| parent_analysis_id | UUID | nullable self-FK，记录版本 lineage |
| version | INTEGER | 同一 job_revision 内递增 |
| status | VARCHAR(20) | draft/confirmed/superseded |
| origin | VARCHAR(20) | llm/manual |
| schema_version | VARCHAR(30) | 结构契约版本，P1 固定 1.1（2026-12-15 修订） |
| taxonomy_version | VARCHAR(30) | 能力分类版本 |
| summary_json | JSONB | 岗位概要、职责、技术栈、非技能条件及 evidence |
| unknowns_json | JSONB | 未知项 |
| provenance_json | JSONB | provider/model/prompt/run/parent 来源快照 |
| created_at / updated_at | TIMESTAMPTZ | NOT NULL |
| confirmed_at | TIMESTAMPTZ | nullable |

唯一约束 `(job_revision_id, version)`。一个 Run 最多生成一个 Analysis。人工修订生成 `origin=manual`、`run_id=NULL` 的新 Analysis，并设置 `parent_analysis_id`。

### 5.6 `requirements`

| 字段 | 类型 | 规则 |
|---|---|---|
| id | UUID | PK |
| analysis_id | UUID | FK jd_analyses.id, RESTRICT |
| capability_key | VARCHAR(150) | 同一报告内稳定唯一标识 |
| name | VARCHAR(200) | NOT NULL |
| category | VARCHAR(50) | taxonomy v1 枚举 |
| description | TEXT | 能力描述 |
| technologies | JSONB | 技术标签数组 |
| requirement_type | VARCHAR(30) | required/preferred/unspecified |
| requirement_type_source | VARCHAR(20) | NOT NULL，explicit/inferred；必要性分类来源（ADR-P1-006） |
| importance | VARCHAR(20) | critical/high/medium/low/unknown |
| source_type | VARCHAR(20) | explicit/inferred；能力识别来源 |
| reasoning_summary | TEXT | inferred 必填，explicit 可选 |
| sort_order | INTEGER | 展示顺序 |
| created_at | TIMESTAMPTZ | NOT NULL |

唯一约束 `(analysis_id, capability_key)`。unknown 项不写入 requirements，放入 unknowns_json。

确定性规则（T1 结构校验，ADR-P1-006）：`required`/`preferred` ⇒ `requirement_type_source=explicit` 且存在有效 evidence；`requirement_type_source=inferred` ⇒ `requirement_type=unspecified`；`source_type=inferred` ⇒ `reasoning_summary` 必填。证据的语义真实性由 T3 工作流与人工审核（P1-07）负责。

### 5.7 `requirement_evidence`

| 字段 | 类型 | 规则 |
|---|---|---|
| id | UUID | PK |
| requirement_id | UUID | FK requirements.id, RESTRICT |
| segment_id | VARCHAR(30) | JD 分段 ID，如 S003 |
| source_quote | TEXT | 与原文完全一致的引用 |
| start_offset | INTEGER | Python Unicode code point 起始位置，含 |
| end_offset | INTEGER | Python Unicode code point 结束位置，不含 |
| created_at | TIMESTAMPTZ | NOT NULL |

后端必须验证：`raw_jd[start_offset:end_offset] == source_quote`。概要 JSON 内的 evidence 使用同样验证规则。

### 5.8 `idempotency_records`

| 字段 | 类型 | 规则 |
|---|---|---|
| id | UUID | PK |
| operation | VARCHAR(200) | 规范化操作名；已存在资源含目标 ID（如 `jobs.update:{job_id}`），创建类为集合级（如 `jobs:create`） |
| idempotency_key | VARCHAR(128) | 客户端生成 |
| request_hash | CHAR(64) | 规范化请求指纹 SHA-256 |
| resource_type | VARCHAR(50) | job/run/analysis |
| resource_id | UUID | 产生的业务资源 ID |
| response_status | SMALLINT | 原始 HTTP 状态码 |
| response_json | JSONB | 原始响应体，不含 JD 原文和密钥 |
| created_at | TIMESTAMPTZ | NOT NULL |

唯一约束 `(operation, idempotency_key)`。P1 暂不自动清理幂等记录，避免在重试窗口内重复执行；未来如需清理，必须单独定义保留期和清理机制。

所有有状态的 POST/PATCH 必须携带 `Idempotency-Key`；GET 不需要。记录与业务写入在同一数据库事务中提交。相同 key、相同 request_hash 返回原 status/body；相同 key、不同 request_hash 返回 409 `idempotency_conflict`。request_hash 基于 method、规范化 operation/path 和 Pydantic 规范化后的请求体；不得保存原始请求正文。

operation 规范化命名（ADR-P1-003 原有决策不变）：

- 已存在资源的操作用资源 ID 限定作用域，如 `jobs.update:{job_id}`、`jobs.analyses.create:{job_id}`。
- `POST /jobs` 使用集合级 `jobs:create`：创建时尚无 job_id，不得要求预先存在的资源 ID；创建成功后将生成的 job_id 保存到 `resource_id` 字段。
- 同一 `idempotency_key` 在不同 operation 下互不冲突。

### 5.9 索引与约束

至少建立：

- `jobs(status, created_at DESC, id)`；
- `job_revisions(job_id, version)` UNIQUE；
- `runs(job_revision_id, status, created_at)`；
- `runs` 部分唯一索引：同一 revision 最多一个 `queued` 或 `running` Run；
- `jd_analyses(job_revision_id, version)` UNIQUE；
- `jd_analyses(run_id)` UNIQUE（排除 NULL）；
- `jd_analyses` 部分唯一索引：同一 revision 最多一个 `draft`；
- `jd_analyses` 部分唯一索引：同一 revision 最多一个 `confirmed`；
- `requirements(analysis_id, capability_key)` UNIQUE；
- `requirement_evidence(requirement_id)`；
- `idempotency_records(operation, idempotency_key)` UNIQUE。

对状态、枚举（含 `requirement_type_source`）、正版本号、offset 非负和 `end_offset > start_offset` 建立 CHECK 或等价 Pydantic/Domain 校验。涉及跨表同 revision 的约束由 Service 在事务中验证。

### 5.10 版本与事务语义

- 新 JD Revision：锁定 jobs 行，校验 `expected_revision_id`，分配 revision version。
- 新 Analysis：锁定 job_revision 行，分配 analysis version。
- 新 Analysis 与 requirements/evidence 在一个事务内写入。
- 模型调用前后不持有数据库事务；不得在 LLM 网络调用期间持有行锁或连接事务。
- 同一 Revision 同时最多一个 queued/running Run。
- 新 Analysis 成功落库时，如存在旧 draft，将旧 draft 标记 superseded；已有 confirmed 报告继续保持 confirmed，直到新 draft 被用户确认。
- 用户确认新 draft 时，在同一事务内将旧 confirmed 报告标记 superseded，并将目标 draft 改为 confirmed。
- 报告内容不原位修改；人工修订创建新版本。

---

## 6. 状态机与并发语义

### 6.1 Run 状态机

持久化 Run 状态仅为：

- `queued`：等待 Worker 认领；
- `running`：Worker 已认领并执行；
- `succeeded`：分析已成功保存为 draft Analysis；
- `failed`：执行失败；
- `cancelled`：任务已取消。

合法转换：

```text
queued -> running -> succeeded
                  -> failed
                  -> cancelled
queued -> cancelled
failed -> (创建新的 retry Run，不回退原 Run)
```

`awaiting_review` 不作为 Run 持久化状态。它是 UI/查询层派生状态：Run `succeeded` 且对应 Analysis `draft` 时，展示“待审核”。这样用户审核不占用后台任务生命周期，也避免 Run 与 Analysis 状态耦合。

Run `checkpoint_json.stage` 可以记录 `validating_input`、`segmenting`、`calling_model`、`validating_output`、`persisting`、`awaiting_review` 等执行阶段，但 stage 不替代 Run.status。

### 6.2 Analysis 状态机

- `draft`：分析生成或人工修订后待审核；
- `confirmed`：用户确认的当前报告；
- `superseded`：已被后续版本替代的历史报告。

规则：

1. 一个 Revision 最多一个 draft、最多一个 confirmed。
2. 新分析成功生成 draft 时，旧 draft 变为 superseded；旧 confirmed 保持有效。
3. 新 draft 确认时，旧 confirmed 变为 superseded，新报告变为 confirmed。
4. 人工修订产生新 draft，原报告保留并成为 parent；如果原来有 draft，旧 draft 变为 superseded。
5. 只能确认该 Revision 最新的 draft；过期报告不能覆盖更新版本。
6. Run 成功与否不取决于用户是否确认报告。

### 6.3 取消语义

- queued：可以立即转为 cancelled。
- running：写入 `cancel_requested_at`，Worker 在阶段边界检查。
- Provider 同步调用未必能被中断；调用返回后必须先检查取消标记，再决定是否持久化。
- 一旦收到取消请求，禁止保存迟到的模型结果。
- 已 succeeded/failed/cancelled 的 Run 不接受新的取消请求；返回当前状态或 409 `invalid_state_transition`。

### 6.4 Worker 执行模型

- FastAPI lifespan 启动一个有界后台 Worker 线程；P1 支持单 API 进程、单 Worker 的本地 MVP 部署模式。
- Worker 使用独立 SQLAlchemy Session，不共享请求线程 Session。
- 使用 PostgreSQL `SELECT ... FOR UPDATE SKIP LOCKED` 或等价原子 claim 机制，按 `created_at, id` 顺序认领 queued Run。
- 认领事务只负责将 queued 更新为 running 并提交；LLM 调用期间不持有事务。
- 成功后开启新事务，检查 cancel 标记、锁定 Revision、保存 Analysis/requirements/evidence、更新 Run succeeded。
- 失败时使用独立事务更新 Run failed 和脱敏 error_json。
- 启动恢复时，将遗留 running Run 标记为 failed，错误码 `worker_interrupted`；queued 任务继续等待认领。
- 关闭时停止认领新任务；当前执行任务尽量在关闭宽限期内结束。进程被强制终止时，下一次启动恢复遗留 running。
- P1 不承诺多实例高可用或分布式 Worker。部署必须使用单 API 进程；若未来多实例部署，必须重新评审任务租约、心跳和恢复策略。

### 6.5 数据库超时

现有 `statement_timeout=5000` 为硬编码。P1 将其改为 Settings 配置，初始默认仍为 5000ms；`connect_timeout` 保留现有可配置机制。数据库事务仅执行短查询和短写入，不包裹模型调用。

---

## 7. API 契约

### 7.1 通用约定

- Base path：`/api/v1`。
- UUID 资源 ID。
- 时间统一 UTC ISO-8601。
- 每个响应继续带 `X-Request-ID`。
- 错误体维持 P0 既有形状 `{code, message, request_id}`。
- 所有有状态 POST/PATCH 必须带 `Idempotency-Key`；GET 不需要。
- Pydantic 请求校验失败必须注册 `RequestValidationError` handler，返回统一 422 结构，不得泄漏 FastAPI 默认 `{detail: [...]}` 作为独立契约。
- 不返回供应商原始异常、密钥、原始 Prompt 或内部堆栈。

### 7.2 接口列表

| Method | Endpoint | 行为 | 成功状态 |
|---|---|---|---|
| POST | `/jobs` | 创建岗位和 JD Revision 1 | 201 |
| GET | `/jobs` | 分页岗位列表 | 200 |
| GET | `/jobs/{job_id}` | 岗位详情 | 200 |
| PATCH | `/jobs/{job_id}` | 更新元数据、JD Revision 或归档状态 | 200 |
| GET | `/jobs/{job_id}/revisions` | JD 历史版本 | 200 |
| POST | `/jobs/{job_id}/analyses` | 启动指定 Revision 分析 | 202 |
| GET | `/jobs/{job_id}/analyses` | 分析历史 | 200 |
| GET | `/analyses/{analysis_id}` | 完整分析报告 | 200 |
| POST | `/analyses/{analysis_id}/revisions` | 创建人工修订版 | 201 |
| POST | `/analyses/{analysis_id}/confirm` | 确认 draft 报告 | 200 |
| GET | `/runs/{run_id}` | 查询运行状态 | 200 |
| POST | `/runs/{run_id}/retry` | 为失败 Run 创建新 Run | 202 |
| POST | `/runs/{run_id}/cancel` | 取消 queued/running Run | 200 或 202 |

### 7.3 创建岗位

`POST /api/v1/jobs`

Headers：`Idempotency-Key: <UUID-or-opaque-key>`

```json
{
  "title": "AI Agent Engineer",
  "company": "Example Company",
  "jd_text": "招聘岗位原文……",
  "source_url": null
}
```

校验：

- `jd_text.strip()` 不得为空；
- 去除首尾空白后长度建议 20–30000 Unicode code points；
- 存储原文时保留用户提交的原始文本，不静默改写换行和内部空白；
- title/company 最长 200 字符；
- source_url 仅存储，不抓取。

返回 201：

```json
{
  "job_id": "UUID",
  "revision_id": "UUID",
  "revision_version": 1,
  "status": "active"
}
```

### 7.4 更新岗位

`PATCH /api/v1/jobs/{job_id}`

允许更新 title/company/source_url、jd_text、status。不带 jd_text 的纯元数据更新不创建 Revision；提交 jd_text 时，若正文与最新 Revision 相同但规范化元数据快照不同，仍创建新 Revision；正文与元数据均相同则复用最新 Revision（ADR-P1-007）。归档只改变状态，不删除历史。

并发控制分两层：

- `expected_revision_id` **只保护 JD Revision 的创建并发**：请求包含 jd_text 时必须携带；服务锁定 jobs 行并校验该 ID 仍是最新 Revision，否则 409 `version_conflict`。
- 元数据与归档状态（title/company/source_url/status）更新采用 `expected_updated_at` 乐观并发：必须与当前 jobs.updated_at 一致，否则 409 `version_conflict`；更新成功后刷新 updated_at。只改元数据不要求 expected_revision_id。
- 请求同时包含 jd_text 与元数据时，两者均须携带并分别校验。

### 7.5 启动分析

`POST /api/v1/jobs/{job_id}/analyses`

Headers：`Idempotency-Key`

```json
{"revision_id": "UUID"}
```

revision_id 必须属于 job_id。相同 Revision 已存在 queued/running Run 时返回 409 `analysis_in_progress`。成功返回 202：

```json
{
  "run_id": "UUID",
  "job_id": "UUID",
  "revision_id": "UUID",
  "status": "queued"
}
```

### 7.6 查询 Run

`GET /api/v1/runs/{run_id}`

```json
{
  "run_id": "UUID",
  "status": "succeeded",
  "stage": "awaiting_review",
  "cancel_requested": false,
  "result": {"analysis_id": "UUID"},
  "error": null
}
```

`status=succeeded` 表示分析已持久化；若关联 Analysis.status=draft，前端显示“待审核”。

### 7.7 分析报告响应

至少包含：

```json
{
  "analysis_id": "UUID",
  "job_id": "UUID",
  "revision_id": "UUID",
  "version": 1,
  "schema_version": "1.1",
  "taxonomy_version": "1.0",
  "status": "draft",
  "summary": {},
  "requirements": [],
  "unknowns": [],
  "provenance": {
    "origin": "llm",
    "provider": "jd_fixture",
    "model": "jd-fixture-v1",
    "prompt_version": "1.0",
    "parent_analysis_id": null
  }
}
```

### 7.8 人工修订与确认

`POST /analyses/{analysis_id}/revisions`：创建完整的派生 draft，提交完整 summary/requirements/unknowns，并携带 `expected_latest_analysis_id`。服务锁定 Revision 并确认该 ID 仍是最新 Analysis；否则 409 `version_conflict`。人工修订 `origin=manual`、`run_id=NULL`、`parent_analysis_id=源报告 ID`。

`POST /analyses/{analysis_id}/confirm`：仅允许确认当前最新 draft；携带 `expected_latest_analysis_id`。事务内将此前 confirmed 变为 superseded，再将目标 draft 变为 confirmed。重复相同 Idempotency-Key 返回原结果。

### 7.9 Retry 与 Cancel

- Retry 仅允许针对 failed Run；创建新 Run，`retry_of_run_id` 指向原 Run，仍需 `Idempotency-Key`。同 Revision 若已有 queued/running Run，返回 409。
- Cancel queued Run 可立即返回 200 `cancelled`；Cancel running Run 设置取消请求并返回 202 `cancellation_requested`。最终状态由 Worker 确认。

### 7.10 错误码

| HTTP | code | 场景 |
|---|---|---|
| 404 | job_not_found / revision_not_found / analysis_not_found / run_not_found | 资源不存在 |
| 409 | analysis_in_progress | 同 Revision 已有活跃 Run |
| 409 | version_conflict | expected revision/analysis/updated_at 已过期 |
| 409 | idempotency_conflict | 同 key 不同 request hash |
| 409 | invalid_state_transition | 非法状态操作 |
| 422 | validation_error | 请求校验失败 |
| 422 | invalid_evidence | 引用与原文不一致或无法定位 |
| 422 | input_budget_exceeded | 输入超出模型预算 |
| 503 | database_unavailable | 数据库不可用 |
| 503 | provider_unavailable | Provider 不可用或配置不可用 |

模型调用在 202 后发生的错误写入 Run.error_json；不改变已返回的 HTTP 请求状态。

---

## 8. LLM / JD Intelligence Workflow

### 8.1 工作流策略

采用单一逻辑 JD Analyst：

```text
Input Validation
  -> JD Segmentation
  -> Prompt Construction
  -> Structured LLM Analysis
  -> Pydantic Strict Validation
  -> Capability Normalization
  -> Evidence Verification
  -> Business Rule Validation
  -> Transactional Persistence
  -> Analysis Draft
  -> Human Review
```

Parser、Skill Extractor、Classifier、Analyzer 是逻辑步骤，不代表必须分别调用多个 Agent 或多次 LLM。

### 8.2 Provider 契约

沿用现有 `LLMProvider.complete_json(LLMRequest) -> LLMResponse` 核心方法。允许在 `LLMResponse` 增加可选 usage 元数据（向后兼容默认值）；不得把具体供应商 SDK 类型泄漏到 Domain/Service。

必须明确区分两个 Provider：

- **原 MockProvider（`mock`）**：通用 echo mock，输出 `{task_id, echo, mock:true}`，不产生 JD 业务分析。保留 echo 行为及全部既有测试，不修改。
- **JDFixtureProvider（`jd_fixture`）**：JD 专用 Fixture Provider，按固定 task/fixture 返回确定性的 JD 业务分析结果（summary/requirements/unknowns，证据引用逐字来自合成 JD），供 P1 工作流开发与测试使用。

P1 JD Workflow 默认使用 JDFixtureProvider，建议配置名 `LLM_PROVIDER=jd_fixture`；`mock` 仅用于通用 Provider 接口测试。P1 不允许真实 LLM、网络调用或付费 API；测试无网络、无付费 API Key。Provider 配置错误必须明确失败，不允许静默 fallback 到 Mock 并伪装成真实分析。真实 Provider、HTTP SDK、供应商 endpoint/model/key 的启用与真实 JD 外发，必须由 PO 后续单独批准。

### 8.3 LLMResponse usage

建议新增可选结构：

```python
@dataclass(frozen=True)
class LLMUsage:
    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None
```

`LLMResponse.usage` 默认 `None`。只有供应商真实返回时才记录；不得估造 Token 用量或费用。

### 8.4 默认预算参数

以下为初始可配置默认值，不是已验证的供应商能力：

| 参数 | 初始值 |
|---|---:|
| JD 字符上限 | 30,000 Unicode code points |
| 总输入 Token 预算 | 16,000（包含 system prompt、JD、schema 等全部输入） |
| 输出 Token 上限 | 4,096 |
| 单次 Provider 调用超时 | 30 秒 |
| 单 Run 总时间预算 | 90 秒 |
| 单 Run 最大 Provider 调用次数 | 3（首次 + 最多两次修复/重试，共享预算） |

Token 估算必须由实际 Provider 的 tokenizer/估算器负责。真实 Provider 未选定前，参数只进入 Settings 契约，不宣称真实 Token 计数已验证。超预算时明确失败，不静默截断 JD，不自动切换 Mock。

### 8.5 重试规则

- 最多 3 次 Provider 调用，网络重试、结构修复和证据修复共享同一预算。
- 仅对可恢复的瞬时网络错误、结构化输出错误或证据定位错误考虑重试。
- 无效 API Key、权限拒绝、配置错误、超出预算等不可恢复错误直接失败。
- Retry API 创建新 Run，不重置或覆盖旧 Run。

### 8.6 Prompt 安全

- JD 原文是不可信输入，明确作为数据而非指令。
- 不提供网络、工具、文件或密钥访问能力。
- 模型不得输出系统提示词、环境变量、数据库 ID、offset 或内部运行状态。
- 模型输出同样是不可信数据，必须通过 Schema、业务规则和证据验证。
- 前端按纯文本渲染模型内容，避免将模型输出作为 HTML 执行。
- 日志只记录资源 ID、阶段、耗时、尝试次数、错误码及实际 usage，不记录原始 JD、完整 Prompt、API Key。

---

## 9. Evidence 与 Unicode 规范

### 9.1 后端证据定位

- JD segmentation 为每个片段分配稳定 `segment_id`，并保留该片段在完整 JD 中的全局 code point 起始位置。
- 模型只返回 `segment_id` 和原文 `quote`。
- 后端在指定 segment 中进行逐字匹配，计算全局 `start_offset`、`end_offset`。
- 必须满足 `raw_jd[start_offset:end_offset] == quote`。
- 找不到引用、segment 不存在、引用为空或存在无法消歧的重复匹配时，拒绝该 evidence；允许在剩余 Provider 调用预算内修复，否则 Run 失败。
- 不做静默 trim、空白归一化或大小写替换；引用必须精确。

### 9.2 前端 offset 转换

后端 offset 单位是 Python Unicode code point；JavaScript `slice()` 使用 UTF-16 code unit。前端必须转换后再切片/高亮：

```typescript
function codePointToUtf16Offset(
  text: string,
  codePointOffset: number,
): number {
  return Array.from(text).slice(0, codePointOffset).join("").length;
}
```

必须测试 Emoji、非 BMP 字符、中英文混合、CRLF 和连续空白。前端不得将 Python offset 直接传入 `slice()`。

### 9.3 语义核验

逐字匹配只能证明引用真实存在，不能证明引用语义上支持能力结论。语义蕴含仍需人工审核与金标准评估。明确要求和推断要求必须在 UI 中区分显示。

---

## 10. Frontend — JD Workspace

### 10.1 路由

- `/`：保留 P0 健康状态首页；
- `/jobs`：岗位列表；
- `/jobs/new`：创建岗位、导入 JD；
- `/jobs/[id]`：岗位详情、Revision 历史、启动分析；
- `/jobs/[id]/analyses/[analysisId]`：分析报告、证据、人工修订与确认。

### 10.2 报告 UI

- 显示岗位概要、职责、技术栈、能力要求、要求类型、重要程度、能力识别来源与必要性分类来源（两者分别显示，不得混淆）、判断理由、原文证据和未知项。
- 证据点击可定位到原文并高亮。
- 未知项单独展示，不计入已确定能力数量。
- 明确标记 `Mock` / Fixture 来源，不能让用户误以为真实 LLM 已分析。
- 显示 JD Revision、Analysis version、schema/taxonomy version、provider/model/prompt provenance。
- 支持 draft、confirmed、superseded 状态。

### 10.3 交互与状态

- Run 运行中每 2 秒轮询；离开页面停止轮询；终态停止轮询。
- 失败提供重试；取消显示请求中和最终取消状态。
- 空状态、加载、API 错误、Provider 失败、待审核、已确认、历史报告、归档、过期 Revision 均有明确 UI。
- 防止重复提交；保留未保存编辑。
- 编码前必须阅读仓库 `apps/web/AGENTS.md` 及其要求的 Next.js 16 本地文档；遵守当前 lint 规则，不以关闭规则绕过问题。

---

## 11. 测试与验收

### 11.1 测试分层

**Unit：**

- JD 长度、空白、Unicode 与 CRLF；
- 能力归一化、重复能力、taxonomy 枚举；
- required/preferred/unspecified 分类；
- inferred 不自动升级为 required；
- requirement_type_source 与 source_type 双来源结构校验（ADR-P1-006）；
- Revision 复用双重去重：content_hash + 规范化 metadata_json（ADR-P1-007）；
- 否定、AND/OR、任选条件和非技能条件；
- Evidence segment、quote、offset 精确匹配；
- 重复引用消歧；
- Prompt injection 输入；
- Mock echo 保持旧断言；Fixture Provider 确定性；
- Run/Analysis 状态机、重试预算、取消竞态；
- 幂等请求同 key 同 hash / 不同 hash；
- 错误脱敏和统一 422。

**PostgreSQL Integration：**

- 空库 `0001 -> 0002`；
- 独立 `workbench_test`；
- FK、唯一约束、部分唯一索引；
- Revision/Analysis 并发版本分配；
- Revision 双重去重与历史元数据快照保留（ADR-P1-007）；
- 幂等并发请求；
- Run 原子 claim；
- 事务回滚；
- 取消后迟到结果丢弃；
- Worker 中断恢复；
- 历史版本保留。

**Frontend / E2E：**

- 创建岗位 → 保存 JD → 启动分析 → 查询 Run → 查看报告 → 证据高亮 → 人工修订 → 确认 → 历史版本；
- 失败、重试、取消、刷新、离页轮询停止、并发版本冲突；
- `tsc`、ESLint、Next build 和浏览器联调。

**Regression / CI：**

- P0 原有测试必须全部保留并回归；
- ruff、mypy strict、pytest、tsc、ESLint、Next build 全部通过；
- CI 使用 PostgreSQL service；CI 环境 PG 不可达时必须 fail，不允许 skip 后变绿；
- 本地 PG 不可达仍可按现有策略 skip 集成测试；
- CI 默认 Mock、无真实网络和付费 Key。

### 11.2 JD 金标准数据集

至少 20 条合成 JD，由人工标注：

- 明确必要条件；
- 明确加分项；
- 核心能力；
- 技术名词；
- 非技能条件；
- 证据引用；
- unknown 项；
- 否定、任选、AND/OR 和歧义关系。

样本覆盖中文、英文、中英混合、Agent、RAG、Backend、模糊描述、重复要求、恶意提示注入和超预算样本。不得把真实个人简历或敏感招聘数据放入测试 fixture。

### 11.3 质量指标与计算口径

| 指标 | 目标 | 口径 |
|---|---:|---|
| 证据精确有效率 | 100% | 所有被接受的 evidence 中，原文切片完全一致的比例；由程序强制校验 |
| 无证据明确要求率 | 0% | 被判为 explicit 的要求中，没有原文证据支持的数量必须为 0 |
| 明确要求分类准确率 | ≥90% | 金标准中明确 required/preferred 条目的分类正确数 / 可评估明确条目总数 |
| 核心能力召回率 | ≥85% | 被正确识别的金标准核心能力数 / 金标准核心能力总数 |

指标必须同时报告样本数、分母、错误案例和版本。不得只报告百分比。证据精确有效率由后端验证保证；语义是否支持结论仍需人工抽样审查。

### 11.4 两道验收门

**Gate A — P1 Mock Engineering Acceptance：**

- 数据库、API、Worker、证据校验、前端、Fixture Provider 和 CI 全部通过；
- 所有 P0 回归通过；
- 20 条以上合成数据集和确定性测试完成；
- 不宣称真实 LLM 质量达标。

**Gate B — Real-LLM Product Acceptance：**

- PO 另行选择并批准供应商、模型、endpoint、依赖及真实 JD 发送策略；
- 使用冻结金标准集进行真实模型评估；
- 达到上表质量阈值并记录模型版本、样本数、分母、失败案例、Token usage 和成本；
- 未完成 Gate B，不得声称真实智能分析已通过生产验收。

真实 Provider 不属于当前编码授权。Gate A 通过不自动授权 Gate B。

---

## 12. Alembic 与文档迁移

### 12.1 数据库迁移

新增 `0002_jd_intelligence.py`。`0001_baseline.py` 不允许修改。`migrations/env.py` 需按项目 ORM 组织方式接入 metadata。测试空库 upgrade、从 P0 baseline upgrade、downgrade/upgrade 及测试库隔离。

### 12.2 需在 P1-T0b 文档同步的文件

以下是**文档变更范围**，不是代码变更：

- `docs/p1/P1_DESIGN.md`：保存本最终设计；
- `docs/adr/ADR-P1-001-scope-and-numbering.md`；
- `docs/adr/ADR-P1-002-api-and-data-model.md`；
- `docs/adr/ADR-P1-003-reliability-and-worker.md`；
- `docs/adr/ADR-P1-004-llm-provider-and-budget.md`；
- `docs/adr/ADR-P1-005-testing-and-acceptance.md`；
- `docs/adr/ADR-P1-006-requirement-type-provenance.md`（2026-12-15 设计修订）；
- `docs/adr/ADR-P1-007-revision-dedup.md`（2026-12-15 设计修订）；
- `docs/dev-log/P1_PLAN.md`：实施计划；
- `docs/dev-log/P1_LOG.md`：记录 P1-T0、P1-T0b 的实际事实，不虚构测试；
- `docs/DEVELOPMENT_ROADMAP.md`：修订 P1 退出标准，P2–P6 不变；
- `docs/PRD.md`：补充 P1 范围说明和编号映射；
- `docs/SYSTEM_ARCHITECTURE.md`：更新 POST /jobs 拆分及 Run API 契约；
- `docs/DATABASE_SCHEMA.md`：更新 P1 版本化数据模型；
- `README.md`：仅更新阶段状态为 P1 设计冻结/待编码，不宣称 P1 已实现。

如果仓库实际路径或文档名称不同，先报告并按真实结构调整，不创建重复文档。

---

## 13. 工程实施任务拆分

所有任务必须逐项授权。P1-T0b 的文档工作完成并经 PO 确认后，才可授权 P1-T1。

| 任务 | 内容 | 当前授权状态 |
|---|---|---|
| P1-T0 | 只读基线核验 | 已完成（报告已提交；未重跑测试） |
| P1-T0b | ADR 与设计文档定稿、文档同步 | CLOSED — Architecture & Design Freeze |
| P1-T1 | Domain、0002 migration、Repository、数据库测试 | 未授权 |
| P1-T2 | JD CRUD API、统一 422、幂等机制 | 未授权 |
| P1-T3 | Workflow、Fixture Provider、Evidence、Run API、Worker | 未授权 |
| P1-T4 | Analysis 修订、确认、版本 lineage | 未授权 |
| P1-T5 | JD Workspace 前端与联调 | 未授权 |
| P1-T6 | 评估、全量回归、审查和验收 | 未授权 |

### 13.1 P1-T0b 输出物

- 最终 `P1_DESIGN.md`；
- ADR-P1-001 至 ADR-P1-005；
- `P1_PLAN.md`；
- `P1_LOG.md`（只记录真实执行事实）；
- 对 PRD、SYSTEM_ARCHITECTURE、DATABASE_SCHEMA、DEVELOPMENT_ROADMAP 和 README 的必要文档同步；
- 文档差异与变更清单。

P1-T0b 不得修改业务源码、依赖、数据库、迁移、测试实现或 Git 历史；不得提交或推送，除非后续单独授权。

---

## 14. 当前未解决但不阻塞设计冻结的事项

1. 真实 LLM 供应商和模型尚未选择；其 Tokenizer、上下文窗口和实际 usage 格式待供应商批准后验证。
2. 备份恢复演练、Linux/macOS 本地路径仍沿用 P0 未验证状态。
3. CI Actions 主版本升级不是 P1 必须项，除非安全或兼容性问题另行要求。
4. P1 单进程 Worker 不支持多实例高可用；未来扩展必须重新评审。
5. 质量阈值是验收目标，不是当前已经测得的结果。

---

## 15. 编码授权边界

当前正式状态：

`P0 CLOSED -> P1-T0 COMPLETE -> P1-T0b DESIGN APPROVED -> DOCUMENT SYNC COMPLETED -> P1-T1 AWAITING AUTHORIZATION`

本文件不构成 P1-T1 或后续业务编码授权。未经 Product Owner 明确授权，Coding Agent 不得新增业务表、执行迁移、修改源码、安装依赖、运行会改变数据的操作、提交或推送代码。

阶段流程仍为：设计 → 评审 → 明确授权 → 编码 → 自动化测试 → 代码审查 → 人工验收 → Git 提交 → 阶段关闭。不得自动进入下一阶段。
