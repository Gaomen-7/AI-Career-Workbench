# P1-T1 实施计划 — Domain / 0002 迁移 / Repository / 数据库测试

- 日期：2026-12-15
- 版本：R3（按 PO 正式批准的设计修订落实）
- 状态：**计划 R3 待 ChatGPT 架构复审与 PO 的 P1-T1 编码授权；编码未授权，本文件不是实施记录**
- 依据：docs/p1/P1_DESIGN.md 1.3（Design Amendment — ADR-P1-006/007）§5/§6/§12、ADR-P1-002/003/006/007、AGENTS.md、docs/dev-log/P1_PLAN.md、docs/p1/P1_T1_DESIGN_CHANGE_PROPOSAL.md（已批准归档）
- 代码基线：HEAD `cebe8d48dd5447a88b91a57680e25bf2ea3307b2`（main，设计修订独立提交 `docs(P1): amend JD intelligence schema and revision ADRs`，7 文件 +263/-21；ahead origin/main 2，未推送；本轮实测。前基线 `a19d8da` 为 T0b 文档提交）
- 修订记录：R1 — 基线更新为 T0b 提交；明确既有测试唯一例外（head 断言 0001→0002，PO 已批准，仅正式 T1 编码开始后生效）；补充 BR-05 确定性/语义校验责任边界与 idempotency operation 命名规范；统一五组 Repository；T1.6 拆分为 T1.6a/T1.6b
- 修订记录：R2 — BR-05 必要性分类规则改为待 PO 方案 A/B 决策（影响分析见变更说明，不自行选择、不改冻结表结构）；create_revision 去重改为 content_hash+规范化 metadata_json 双重一致才复用；新增数据库目标保护（每次迁移前实际连接断言 current_database()=workbench_test）；补充对应单元/集成测试计划
- 修订记录：R3 — PO 正式批准 ADR-P1-006（方案 A，requirement_type_source）、ADR-P1-007（Revision 双重去重）、Analysis schema_version 1.1；双来源字段、结构校验规则与测试按批准落实，移除全部待决标记；设计依据升级 P1_DESIGN 1.3；代码基线仍 a19d8da
- 修订记录：R3a — ChatGPT 最终文档一致性修订：数据库目标守卫须在实际执行迁移的同一连接上断言 current_database()（不得仅用另一连接预检查），§3/§6/§8 同步；设计 §13/§5.8 同步见 P1_DESIGN 修订记录 R3
- 修订记录：R3b — PO 批准设计修订独立 Commit（`cebe8d4`）完成后，代码基线由 a19d8da 更新为 cebe8d4；计划文件保持独立未跟踪，不纳入该 Commit、不自动提交
- 环境：apps/api/.venv 存在（Python 3.13）；acw-db（postgres:17-alpine）运行中；app/domain 仅空占位，app/repositories 不存在（本轮实测）

## 0. 前置条件

1. **已完成**：P1-T0b 文档已独立提交（`a19d8da`，13 文件）；设计修订文档已独立提交（`cebe8d4`，7 文件，PO 批准，仅文档，无源码/测试/迁移/依赖）。T1 以设计修订提交 `cebe8d4` 为代码基线；本计划文件不纳入上述提交，保持未跟踪。
2. PO 对本计划明确授权后方可编码。授权范围建议：本计划 §7 文件清单内的新增/修改 + 在 workbench_test 上执行迁移与测试。
3. 开发库 workbench 的 `alembic upgrade head`（将建立业务表）为步骤 **T1.6b，须单独授权**，执行前再次确认；downgrade 演练只在 workbench_test 进行，绝不对开发库执行 downgrade。
4. **设计修订已批准**（PO 2026-12-15）：ADR-P1-006（BR-05 方案 A，requirements.requirement_type_source）、ADR-P1-007（Revision 双重去重）、Analysis schema_version 1.1；设计文档已修订为 P1_DESIGN 1.3。T1 按批准后的设计实施，无待决事项。

## 1. 范围

**范围内（T1）：**
- Domain：枚举、SQLAlchemy 2.0 ORM 实体（7 张表）、Pydantic v2 strict schemas、确定性校验规则（纯函数）。
- 迁移：手写 `0002_jd_intelligence.py`（upgrade + downgrade）；`migrations/env.py` 接入 ORM metadata。
- Repository：jobs、revisions、analyses（含 requirements/evidence）、runs、idempotency **五组独立模块**的持久化原语与行锁/版本分配辅助。
- 测试：离线单元 + 真实 PG 集成（仅 workbench_test）；P0 全部 13 个测试回归。

**范围外（明确不做）：**
- API 路由、Service 业务编排、422 处理器、幂等重放逻辑（T2）；Workflow、JDFixtureProvider、Worker、Run API（T3）；修订/确认 API（T4）；前端（T5）；金标准评估与 CI fail 策略落地（T6）。
- 不修改 0001_baseline.py、MockProvider、config.py（LLM/statement_timeout 配置化属 T3）、main.py（T1 不注册路由）。既有测试**仅一处已批准例外**：`test_alembic_upgrade_repeatable` 的 head 断言 0001→0002（见 §3；PO 已批准，仅在正式 P1-T1 编码开始后生效）；其余既有测试文件与断言一律不动。
- 不安装/升级任何依赖（SQLAlchemy/psycopg/Alembic/Pydantic 均已在 requirements.lock）。

## 2. 实体模型

### 2.1 ORM 约定

- SQLAlchemy 2.0 `DeclarativeBase` + `Mapped`/`mapped_column` 全类型标注（mypy strict 通过）。
- Base 置于 `app/domain/base.py`；实体集中于 `app/domain/jd/entities.py`。
- UUID 主键：`Uuid(as_uuid=True)`（PG 原生 uuid），Python 侧 `default=uuid4`（不依赖服务端扩展）。
- 时间：`TIMESTAMPTZ`，Python 侧 UTC aware datetime 默认值；可变实体（jobs、jd_analyses、runs）含 created_at/updated_at（updated_at 用 `onupdate`）；不可变表（job_revisions、requirements、requirement_evidence、idempotency_records）仅 created_at（ADR 审查确认的总则）。
- 枚举一律 `VARCHAR + CHECK 约束`（不用 PG 原生 ENUM，便于后续扩展）；Python 侧对应 `str Enum`。
- JSONB：`postgresql.JSONB`；写入采用整体赋值（不依赖 MutableDict 原地变更追踪）。
- 所有 FK `ON DELETE RESTRICT`；FK 建索引或被唯一索引覆盖。
- 内容不可变语义由 Repository 只暴露 insert/状态更新方法保证，不提供内容 UPDATE 原语。

### 2.2 枚举（app/domain/jd/enums.py）

| 枚举 | 值 |
|---|---|
| JobStatus | active / archived |
| RunStatus | queued / running / succeeded / failed / cancelled |
| AnalysisStatus | draft / confirmed / superseded |
| AnalysisOrigin | llm / manual |
| RequirementType | required / preferred / unspecified |
| Importance | critical / high / medium / low / unknown |
| SourceType | explicit / inferred（能力识别来源） |
| RequirementTypeSource | explicit / inferred（必要性分类来源，ADR-P1-006） |
| CapabilityCategory | taxonomy v1 十二类：programming / llm_application / agent_engineering / retrieval / backend / data_engineering / infrastructure / quality_assurance / observability / system_design / professional / other |

`awaiting_review` 不进入 RunStatus（派生展示态，ADR-P1-003）。

### 2.3 七张表（字段与设计 §5 逐一对应）

**jobs**（可变）
| 字段 | 类型 | 约束 |
|---|---|---|
| id | UUID | PK |
| title / company | VARCHAR(200) | nullable |
| source_url | TEXT | nullable，仅存储不抓取 |
| status | VARCHAR(20) | NOT NULL，CHECK in JobStatus，默认 active |
| created_at / updated_at | TIMESTAMPTZ | NOT NULL |

**job_revisions**（不可变快照）
| 字段 | 类型 | 约束 |
|---|---|---|
| id | UUID | PK |
| job_id | UUID | FK jobs.id RESTRICT，NOT NULL |
| version | INTEGER | NOT NULL，CHECK > 0 |
| raw_jd | TEXT | NOT NULL，不可变 |
| content_hash | CHAR(64) | NOT NULL，原文 UTF-8 字节 SHA-256 |
| metadata_json | JSONB | NOT NULL，创建时 title/company/source_url 快照 |
| created_at | TIMESTAMPTZ | NOT NULL |

UNIQUE(job_id, version)。

**runs**（可变）
| 字段 | 类型 | 约束 |
|---|---|---|
| id | UUID | PK |
| job_revision_id | UUID | FK job_revisions.id RESTRICT，NOT NULL |
| workflow | VARCHAR(100) | NOT NULL（P1 固定 jd_intelligence） |
| status | VARCHAR(20) | NOT NULL，CHECK in RunStatus，默认 queued |
| provider / model | VARCHAR(100)/VARCHAR(150) | nullable，调用后写入 |
| prompt_version | VARCHAR(30) | nullable |
| attempt_count | INTEGER | NOT NULL，CHECK >= 0，默认 0 |
| checkpoint_json / error_json / usage_json | JSONB | nullable（usage 不可用为 NULL，不伪造） |
| retry_of_run_id | UUID | nullable FK runs.id RESTRICT |
| cancel_requested_at | TIMESTAMPTZ | nullable |
| started_at / finished_at | TIMESTAMPTZ | nullable |
| created_at / updated_at | TIMESTAMPTZ | NOT NULL |

幂等键不存 runs（统一 idempotency_records，ADR-P1-003）。

**jd_analyses**（内容不可变，生命周期可变）
| 字段 | 类型 | 约束 |
|---|---|---|
| id | UUID | PK |
| job_revision_id | UUID | FK job_revisions.id RESTRICT，NOT NULL |
| run_id | UUID | nullable，UNIQUE（排除 NULL），FK runs.id RESTRICT |
| parent_analysis_id | UUID | nullable self-FK RESTRICT |
| version | INTEGER | NOT NULL，CHECK > 0 |
| status | VARCHAR(20) | NOT NULL，CHECK in AnalysisStatus，默认 draft |
| origin | VARCHAR(20) | NOT NULL，CHECK in AnalysisOrigin |
| schema_version / taxonomy_version | VARCHAR(30) | NOT NULL；schema_version P1 固定 1.1（ADR-P1-006 修订），taxonomy_version 1.0 |
| summary_json / unknowns_json / provenance_json | JSONB | NOT NULL（unknowns 允许空数组） |
| created_at / updated_at | TIMESTAMPTZ | NOT NULL |
| confirmed_at | TIMESTAMPTZ | nullable |

UNIQUE(job_revision_id, version)。

**requirements**（不可变）
| 字段 | 类型 | 约束 |
|---|---|---|
| id | UUID | PK |
| analysis_id | UUID | FK jd_analyses.id RESTRICT，NOT NULL |
| capability_key | VARCHAR(150) | NOT NULL |
| name | VARCHAR(200) | NOT NULL |
| category | VARCHAR(50) | NOT NULL，CHECK in CapabilityCategory |
| description | TEXT | NOT NULL |
| technologies | JSONB | NOT NULL，字符串数组 |
| requirement_type | VARCHAR(30) | NOT NULL，CHECK in RequirementType |
| requirement_type_source | VARCHAR(20) | NOT NULL，CHECK in RequirementTypeSource（必要性分类来源，ADR-P1-006） |
| importance | VARCHAR(20) | NOT NULL，CHECK in Importance |
| source_type | VARCHAR(20) | NOT NULL，CHECK in SourceType（能力识别来源） |
| reasoning_summary | TEXT | nullable（inferred 必填由 domain 校验器强制） |
| sort_order | INTEGER | NOT NULL，CHECK >= 0 |
| created_at | TIMESTAMPTZ | NOT NULL |

UNIQUE(analysis_id, capability_key)。unknown 项不入本表（存 unknowns_json）。

> requirement_type_source 已按 ADR-P1-006（PO 批准方案 A）加入本表，并入尚未创建的 0002；与 P1_DESIGN 1.3 §5.6 一致。source_type 与 requirement_type_source 语义独立，不得混淆。

**requirement_evidence**（不可变）
| 字段 | 类型 | 约束 |
|---|---|---|
| id | UUID | PK |
| requirement_id | UUID | FK requirements.id RESTRICT，NOT NULL |
| segment_id | VARCHAR(30) | NOT NULL |
| source_quote | TEXT | NOT NULL，非空（domain 校验） |
| start_offset / end_offset | INTEGER | NOT NULL，CHECK start >= 0 且 end > start |
| created_at | TIMESTAMPTZ | NOT NULL |

切片一致性 `raw_jd[start:end] == quote` 由 domain 校验器在写入前强制（DB CHECK 无法跨表校验）。

**idempotency_records**（不可变）
| 字段 | 类型 | 约束 |
|---|---|---|
| id | UUID | PK |
| operation | VARCHAR(200) | NOT NULL（规范化操作名，命名约定见 §4；创建类不含预置资源 ID） |
| idempotency_key | VARCHAR(128) | NOT NULL |
| request_hash | CHAR(64) | NOT NULL |
| resource_type | VARCHAR(50) | NOT NULL（job/run/analysis） |
| resource_id | UUID | NOT NULL |
| response_status | SMALLINT | NOT NULL，CHECK 100–599 |
| response_json | JSONB | NOT NULL，不含 JD 原文与密钥 |
| created_at | TIMESTAMPTZ | NOT NULL |

UNIQUE(operation, idempotency_key)。P1 不做自动清理。

### 2.4 索引清单（设计 §5.9）

1. `ix_jobs_status_created_id`：jobs(status, created_at DESC, id)
2. `uq_job_revisions_job_version`：UNIQUE(job_id, version)（覆盖 job_id FK）
3. `ix_runs_revision_status_created`：runs(job_revision_id, status, created_at)
4. `uq_runs_active_per_revision`：部分唯一 UNIQUE(job_revision_id) WHERE status IN ('queued','running')
5. `uq_jd_analyses_revision_version`：UNIQUE(job_revision_id, version)
6. `uq_jd_analyses_run_id`：部分唯一 UNIQUE(run_id) WHERE run_id IS NOT NULL
7. `uq_jd_analyses_draft_per_revision`：部分唯一 UNIQUE(job_revision_id) WHERE status='draft'
8. `uq_jd_analyses_confirmed_per_revision`：部分唯一 UNIQUE(job_revision_id) WHERE status='confirmed'
9. `uq_requirements_analysis_capability`：UNIQUE(analysis_id, capability_key)（覆盖 analysis_id FK）
10. `ix_requirement_evidence_requirement`：requirement_evidence(requirement_id)
11. `uq_idempotency_operation_key`：UNIQUE(operation, idempotency_key)
12. 其余 FK 索引：runs.retry_of_run_id、jd_analyses.parent_analysis_id（run_id/job_revision_id 已被上述索引覆盖）

跨表同 revision 一致性（analysis↔run↔revision）由 Service 在事务中校验（T2+），T1 在 Repository 提供锁定原语。

## 3. 迁移方案

- 新增 `migrations/versions/0002_jd_intelligence.py`：`revision="0002"`，`down_revision="0001"`；**手写** upgrade/downgrade（不用 autogenerate 产物直接入库，避免漂移；可用 autogenerate 作对照检查）。
- upgrade：按依赖顺序建表 jobs → job_revisions → runs → jd_analyses → requirements → requirement_evidence → idempotency_records，随后建 §2.4 全部索引与 CHECK。
- downgrade：逆序 drop 索引与表（仅供测试库演练；开发库不执行）。
- `migrations/env.py`：`target_metadata` 从 None 改为 `app.domain.base.Base.metadata`（导入 entities 确保注册）；URL 解析顺序保持 P0 现状（测试可编程覆盖）。
- **0001_baseline.py 一个字节都不改**。修改既有测试的**唯一例外**：`test_alembic_upgrade_repeatable` 断言 `version == "0001"` 更新为 `"0002"`。PO 已批准该例外，**仅在正式 P1-T1 编码开始后生效**；属契约演进而非删除断言，实施时在 P1_LOG 单独记录。除此之外不修改任何既有测试文件与断言（test_providers.py、test_health.py、conftest.py 全部不动）。
- 测试库隔离沿用 P0 机制：集成 fixture 经 postgres 管理库按需建 workbench_test，断言 ≠ 开发库。

**数据库目标保护（T1.3–T1.6a 强制）：**

- 全部 Alembic 操作（upgrade/downgrade/current 等）只能以 **workbench_test** 为目标。
- 每次执行迁移前，必须在**实际执行迁移的同一数据库连接**上执行 `SELECT current_database()`，确认结果等于 `workbench_test` 后才能执行 Alembic 操作；**不得仅通过另一个连接进行预检查**；不匹配**立即停止**（fail-fast），不得继续、不得回退默认配置。
- 不允许依靠默认 DATABASE_URL 推测目标数据库：Alembic Config 的 URL 必须编程显式设置为 TEST_DATABASE_URL（沿用 P0 fixture 方式），并以上述同一连接断言验证。
- 目标守卫实现为可复用函数（连接检查 + 纯函数判定），拒绝逻辑离线可单测（fake connection）。
- T1.6b 开发库升级须单独 PO 授权；执行前同样在迁移同一连接上断言 `current_database() = workbench`，不匹配立即停止。

## 4. Repository 层（app/repositories/）

只提供持久化原语与锁，不做 HTTP/业务编排（错误码映射、幂等重放、状态机编排属 T2–T4 Service）。全部方法接收显式 Session，事务边界由调用方控制。**五组独立模块**：jobs、revisions、analyses、runs、idempotency。

- `jobs.py`：create_job；get_job；list_jobs(status?, limit, offset)（created_at DESC, id 稳定排序）；lock_job_for_update；update_job_metadata（携带 expected_updated_at 比对，不匹配抛领域冲突异常）；set_job_status。
- `revisions.py`（独立模块）：create_revision（锁 job 行→取 max(version)+1；**仅当 content_hash 与规范化 metadata_json 同时一致于最新 Revision 时才复用该 Revision**；JD 原文相同但 title/company/source_url 任一变化必须创建新 Revision，保留历史元数据快照。content_hash 定义不变：仅 raw_jd UTF-8 字节 SHA-256。元数据规范化比较口径：固定键集 {title, company, source_url}、键排序、紧凑分隔符、ensure_ascii=False、缺失显式 null，规范化形字节级一致（等价三元组精确比较）；存储快照仍为实际值。ADR-P1-007 已批准，设计 §5.3/§7.4 已同步）；get_revision；get_latest_revision；list_revisions。
- `analyses.py`：lock_revision_for_update；create_analysis_bundle（analysis + requirements + evidence 单事务写入，写入前调用 domain 校验器）；get_analysis；get_latest_analysis；list_analyses；supersede_draft / supersede_confirmed / confirm（状态更新原语，事务内组合由 T4 Service 编排）。
- `runs.py`：create_run；get_run；active_run_exists(revision_id)；update_run_status（含 started_at/finished_at/attempt_count/error_json 等字段更新原语）；set_cancel_requested。原子 claim（SKIP LOCKED）属 T3 Worker，T1 不实现。
- `idempotency.py`：get_record(operation, key)；insert_record（与业务写入同事务，由调用方保证）。
- 冲突以 SQLAlchemy IntegrityError 上浮 + 领域异常封装（如 DuplicateVersionError、ActiveRunExistsError），供 Service 映射 409；T1 测试直接断言异常类型。

**idempotency operation 规范化命名**（T1 定义常量与规范化函数，T2+ Service 使用）：

- 格式：`<resource>.<action>[:{resource_id}]`，全小写，动作与资源名固定枚举。
- 已存在资源的操作用资源 ID 限定作用域：`jobs.update:{job_id}`、`jobs.analyses.create:{job_id}`、`analyses.revisions.create:{analysis_id}`、`analyses.confirm:{analysis_id}`、`runs.retry:{run_id}`、`runs.cancel:{run_id}`。
- **创建类操作在请求时尚无资源 ID，不得依赖预先存在的 ID**：POST /jobs 使用集合级 `jobs:create`（幂等作用域即客户端 key 本身；resource_id 字段记录创建成功后产生的 job_id）。
- 同一 idempotency_key 在不同 operation 下互不冲突；operation 字符串进入 request_hash 规范化口径。

## 5. Domain 校验器与 schemas

- `schemas.py`：Pydantic v2 strict / extra=forbid 的实体级输入模型（JobCreate、RevisionCreate、AnalysisBundle、RequirementIn、EvidenceIn、RunCreate、IdempotencyRecordIn），枚举与长度约束与 DB CHECK 对齐；RequirementIn 含 requirement_type_source（必填、无默认值）；AnalysisBundle schema_version 固定 1.1。
- `validators.py` 纯函数（离线可测）：
  - `verify_evidence(raw_jd, quote, start, end)`：code point 半开区间切片逐字相等；拒绝空引用、负 offset、end<=start；不做 trim/归一化。
  - `validate_requirement_consistency`（BR-05 确定性部分，ADR-P1-006 已批准）：source_type=inferred 时 reasoning_summary 必填；requirement_type 为 required/preferred ⇒ requirement_type_source=explicit 且至少附一条有效 evidence；requirement_type_source=inferred ⇒ requirement_type 必须为 unspecified。source_type 与 requirement_type_source 独立校验、不得混淆（inferred 能力 + explicit 必要性为合法组合）。**责任边界**：T1 只做可由数据结构判定的确定性校验；引用是否在语义上支持该能力及其必要/加分属性，属语义校验，由 T3 工作流（模型输出核验、证据修复预算）与人工审核（P1-07）承担。T1 不做语义判断，结构校验通过不得表述为语义正确。
  - `validate_capability_key`：非空、长度、同报告内去重。
  - `content_hash(raw_jd)`：UTF-8 字节 SHA-256。
  - Run/Analysis 合法状态转换表（纯函数，供 T3/T4 复用；T1 仅实现+单测，不接线）。

## 6. 测试方案

**单元（离线，不依赖 PG）：**
1. evidence 切片：中文/英文/emoji/非 BMP、CRLF、连续空白、重复引用位置、非法 offset、空引用。
2. 枚举与 schema：非法枚举拒绝、extra 字段拒绝、长度边界。
3. BR-05 结构规则（ADR-P1-006）：inferred 缺 reasoning_summary 拒绝；required/preferred 且 requirement_type_source=inferred 拒绝；required/preferred 缺有效 evidence 拒绝；requirement_type_source=inferred 而 requirement_type 非 unspecified 拒绝；source_type=inferred + requirement_type_source=explicit + required 合法（双来源独立组合）。
4. content_hash 确定性与 UTF-8 口径；元数据变化不影响 content_hash。
5. 状态转换表：合法/非法转换全覆盖（含 failed 不回退、终态不可取消）。
6. metadata 规范化与去重判定矩阵：键序/null/Unicode/紧凑序列化确定性；hash 同+meta 同→复用，hash 同+meta 异→新建，hash 异→新建。
7. 数据库目标守卫：current_database() 不等于 workbench_test 时立即停止（fake connection，离线可测拒绝路径）。

**集成（真实 PG，仅 workbench_test；沿用 P0 skip 策略，CI fail 策略 T6 落地）：**
8. 迁移：空库 0001→0002；重复 upgrade 幂等；downgrade 回 0001 再 upgrade；`alembic current` = 0002；0001 文件未被修改（git 断言）；每次迁移执行前经目标守卫断言。
9. Schema 内省：7 表存在、列类型/可空性、FK RESTRICT、§2.4 索引齐全（pg_indexes 核对部分唯一索引谓词）；含 requirement_type_source 列与 CHECK（ADR-P1-006）。
10. 约束行为：重复 (job_id,version) 拒绝；同 revision 第二个 queued/running Run 拒绝、succeeded 后新 queued 允许；同 revision 第二个 draft/confirmed 拒绝、superseded 不受限；run_id 唯一且多个 NULL（manual）允许；(analysis_id,capability_key) 重复拒绝；非法枚举/负 version/非法 offset 被 CHECK 拒绝；response_status 越界拒绝。
11. Repository：create_job+revision 版本递增与行锁（FOR UPDATE 并发冒烟）；**Revision 去重矩阵**——同原文+同元数据→复用最新 Revision 不新增行；同原文+title/company/source_url 任一变化→新 Revision 且旧 metadata_json 快照原样保留；不同原文→新 Revision；analysis bundle 原子写入（中途失败整体回滚，无孤儿 requirements/evidence）；幂等记录唯一冲突抛 IntegrityError；metadata expected_updated_at 不匹配抛领域冲突。
12. 目标保护：本套件全部迁移操作经守卫在迁移同一连接上断言 current_database()=workbench_test。
13. 隔离回归：测试库 ≠ 开发库断言沿用；**P0 全部 13 测试回归通过**（含 §3 所述 head 断言更新）。

预计新增测试约 38–48 个（以实际实现为准，不预设通过率）。

**质量门（T1 完成定义）：** ruff check、mypy strict（files=app）、pytest 全绿且可重复；迁移可重复 upgrade；P0 回归通过；P1_LOG 记录真实命令与输出；不伪造结果、不关闭规则。

## 7. 文件清单

**新增：**
```
apps/api/app/domain/base.py
apps/api/app/domain/jd/{__init__,enums,entities,schemas,validators}.py
apps/api/app/repositories/{__init__,jobs,revisions,analyses,runs,idempotency}.py
apps/api/migrations/versions/0002_jd_intelligence.py
apps/api/tests/{test_domain_validators,test_migration_0002,test_schema_constraints,test_repositories}.py
```
**修改：**
```
apps/api/migrations/env.py                 # target_metadata 接入
apps/api/tests/test_db_integration.py      # 仅 head 断言 0001→0002（唯一已批准例外，正式 T1 编码开始后生效）
```
**不动：** 0001_baseline.py、MockProvider 及 test_providers.py、test_health.py、conftest.py 既有 fixture、main.py、config.py、requirements.lock、前端全部。

## 8. 实施步骤（授权后按序执行，每步报告真实结果）

| 步骤 | 内容 | 验证 |
|---|---|---|
| T1.1 | enums + base + entities + schemas | ruff/mypy；离线单测 |
| T1.2 | validators + 状态转换表（BR-05 双来源结构规则，ADR-P1-006） | 离线单测全绿 |
| T1.3 | 0002 迁移 + env.py metadata（含 requirement_type_source 列与 CHECK，ADR-P1-006） | workbench_test upgrade/downgrade/重复 upgrade；每次执行前在迁移同一连接上断言 current_database()=workbench_test |
| T1.4 | schema 内省 + 约束行为测试 | 集成测试全绿 |
| T1.5 | 五组 Repository + 集成测试 | 集成测试全绿；P0 回归 |
| T1.6a | workbench_test 全量测试与质量门（ruff/mypy/pytest 全量回归、迁移可重复性）+ P1_LOG 记录 | 全绿且可重复；P0 回归通过 |
| T1.6b | workbench 开发库 upgrade head（**单独授权**，执行前再次确认） | 执行前在迁移同一连接上断言 current_database()=workbench；开发库 alembic current=0002 |

验证命令（apps/api 下，实际 venv）：`.venv/Scripts/ruff check .`、`.venv/Scripts/mypy`、`.venv/Scripts/pytest -v`。Alembic 命令（upgrade/downgrade/current）在 T1.3–T1.6a 一律编程显式指定 TEST_DATABASE_URL 并经目标守卫实际连接断言后执行；`alembic upgrade head` 对开发库仅在 T1.6b 单独授权后使用。

## 9. 风险与对策

| 风险 | 对策 |
|---|---|
| env.py metadata 接入影响 P0 迁移测试 | T1.3 后立即跑 P0 回归；head 断言更新单独记录提请审查 |
| 部分唯一索引/并发版本分配行为与预期不符 | 全部在真实 PG 上用行为测试验证，不依赖内省推断 |
| statement_timeout=5000 硬编码下大 bundle 写入超时 | T1 事务均为短写入；配置化属 T3，若实测超限如实报告不静默放宽 |
| JSONB 原地变更不被追踪 | 约定整体赋值；code review 检查点 |
| downgrade 误用于开发库 | downgrade 仅在测试 fixture 内调用；T1.6b 只 upgrade |
| 迁移误指向开发库 | 每次执行前实际连接 SELECT current_database() 断言，不匹配立即停止；不依赖默认 DATABASE_URL 推测（§3 目标保护） |
| 双来源字段语义混淆 | source_type=能力识别来源、requirement_type_source=必要性分类来源；schemas/validators/测试独立校验；UI 分别显示（T5，设计 §10.2） |
| 未提交 T0b 文档与 T1 代码混叠 | 已解除：T0b 文档已独立提交 `a19d8da`（本轮完成，仅文档） |
| 目录新增 repositories/ 超出 AGENTS 建议布局 | 设计 §4.3 已批准该布局；AGENTS 为建议性布局，按设计执行并在 P1_LOG 记录 |

## 10. 授权边界

本计划经 PO 批准后，授权范围限于 §7 清单与 §8 步骤 T1.1–T1.6a（含 workbench_test 迁移/测试，受 §3 数据库目标保护约束）；**T1.6b 开发库 upgrade 须单独授权**。设计修订 ADR-P1-006/007 与 schema_version 1.1 已获 PO 批准（2026-12-15），按 P1_DESIGN 1.3 实施；**文档授权不构成编码授权，编码须 PO 另行明确批准**。不自动进入 T2；不提交/推送（提交另行授权）；不安装依赖；不触碰真实 LLM。完成后报告真实结果并停止，等待代码审查与 T2 授权。