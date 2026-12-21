# ADR-MVP-001 手动 JD 核心纵切片：HTTP 契约与最小推导规则

- 状态：Accepted
- 日期：2026-12-21
- 范围：`apps/api/app/api/jobs.py`、`apps/api/app/api/jd_analyses.py`、`apps/api/app/services/jobs.py`、`apps/api/app/domain/jd/http_schemas.py`、Web 工作台 `JobTab`/`ProfileTab`/`MappingTab`/`GapTab`
- 关联：`docs/P3_MVP_JD_CORE_EXECUTION_TASKBOOK_v1.0.md`、`docs/p1/P1_DESIGN.md` §5/§6/§7、`docs/adr/ADR-P1-006`、`ADR-P1-007`

## 背景

P1 领域层（`app/domain/jd/*`）与仓储层（`app/repositories/{jobs,revisions,analyses}.py`）已存在并通过 D05 证据，但仓库**没有**任何 Job / JobRevision / JdAnalysis 的 HTTP 路由或 Service（`app/api` 下无 `jobs.py`）。Web 工作台只有直接粘贴 UUID 的调试式表单。M2 (`skill_mappings.generate`) 需要已确认的 `jd_analysis_id`，M3 (`gap_analyses.generate`) 需要已确认的画像修订与已确认 JD 分析，因此 JD 入口缺失使产品主流程不可用。

冻结的 `P1_DESIGN.md` 以 LLM/Run 驱动的异步分析为中心（`POST /jobs/{id}/analyses` 返回 202 Run），而本轮 MVP 不引入模型调用与队列，改为人工录入结构化要求并由服务端确定性校验。

## 决策

1. **新增最小 REST 端点（不改既有 39 条路由，不改 DB schema）**
   - `POST /api/v1/jobs`（201，`Idempotency-Key`，操作 `jobs:create`）创建岗位；请求可带 `raw_jd`，若带则同一事务内写入 `JobRevision v1`。
   - `GET /api/v1/jobs`、`GET /api/v1/jobs/{job_id}` 返回岗位元数据与最新修订摘要（不含 `raw_jd` 正文）。
   - `POST /api/v1/jobs/{job_id}/revisions`（201，`Idempotency-Key`，操作 `jobs.revisions.create:{job_id}`）写入不可变 JD 修订；`metadata` 省略时取岗位当前 `title/company/source_url` 作为快照；复用 `repositories.revisions.create_revision` 的 dual-dedup（同 hash 且同 metadata 复用最新版本）。
   - `GET /api/v1/jobs/{job_id}/revisions` 返回修订摘要（无正文）；`GET /api/v1/job-revisions/{revision_id}` 返回正文与元数据（唯一读取 `raw_jd` 的接口）。
   - `POST /api/v1/job-revisions/{revision_id}/analyses`（201，`Idempotency-Key`，操作 `job_revisions.analyses.create:{revision_id}`）人工录入要求，写入 `JdAnalysis(origin=manual, status=draft)` + `Requirement` + `RequirementEvidence`，复用 `repositories.analyses.create_analysis_bundle` 的全部确定性校验（BR-05、证据切片、capability_key 唯一）。
   - `GET /api/v1/job-revisions/{revision_id}/analyses` 返回该修订下分析摘要列表；`GET /api/v1/jd-analyses/{analysis_id}` 返回分析详情与全部要求/证据。
   - `POST /api/v1/jd-analyses/{analysis_id}/confirm`（200，`Idempotency-Key`，操作 `jd_analyses.confirm:{analysis_id}`）将 draft 确认为 confirmed；同修订已有 confirmed 时将其置为 superseded（沿用 P1_DESIGN §6.2 转移表，经 `repositories.analyses` 的状态原语）。
2. **字段映射（HTTP → 冻结领域模型）**
   - `POST /jobs`：`title` 必填、去空白非空、≤200；`company` ≤200、`source_url` 可选；`raw_jd` 可选（strip 后 1–30000 码点，原样存储，不裁剪）。
   - `RequirementInRequest`：`name` 必填、strip 非空、≤200；`category` 取 P1 taxonomy v1 十二类之一，默认 `other`；`description` 默认空串；`technologies` 去重保序的短字符串列表；`requirement_type` ∈ `required|preferred|unspecified`，默认 `unspecified`；`importance` ∈ `critical|high|medium|low|unknown`，默认 `unknown`；`source_type` 默认 `explicit`；`requirement_type_source` 可省略，省略时按 `explicit`（当 `requirement_type` 为 `required/preferred` 时 BR-05 仍强制要求至少一条有效证据）。
   - `EvidenceInRequest`：`segment_id` 默认 `manual`（1–30 字符）；`source_quote` 去空白非空；`start_offset`/`end_offset` 可同时省略 —— 服务端用 `raw_jd.find(source_quote)` 取首个精确匹配定位（Python 码点偏移），找不到即 `422 validation_error`（`violations: ["invalid_evidence"]`）；若两者都提供则原样交给 `verify_evidence` 校验（半对偏移 422）。
   - `capability_key`：可省略。省略时由服务端按 `name` 受控生成：NFKC → casefold → 连续非字母数字（Unicode `isalnum`）折叠为 `_` → 去首尾 `_` → 截断 150；若结果为空或重复则由仓储层 `duplicate_capability_key` / `invalid_capability_key` 拒绝（422）。显式传入时只做非空与 ≤150 校验，不做改写。
   - `sort_order`：服务端按请求数组顺序赋 `0..n-1`（客户端不传）。
   - `summary` / `unknowns` / `provenance`：`summary` 省略时为 `{"entry_mode": "manual", "requirement_count": n}`；`unknowns` 默认 `[]`；`provenance` 固定 `{"entry_mode": "manual", "schema_version": "1.1", "taxonomy_version": "1.0", "source": "user_entered"}`。
3. **幂等与错误**
   - 写端点统一 `Idempotency-Key`（缺失/空白 422 `validation_error`，>128 422 `idempotency_key_invalid`），复用 `services.p3_idempotency` 的 `request_hash/lookup/replay/record_success`，账本 `resource_type` 取既有字面量 `job` / `analysis`。
   - 领域校验失败：`DomainValidationError.codes` → 422 `{"code": "validation_error", "message": "Request validation failed", "details": {"violations": [...]}}`；404 使用 `job_not_found` / `job_revision_not_found` / `analysis_not_found`；状态非法（如对已 superseded 分析确认）409 `invalid_state_transition`。
4. **幂等操作白名单追加**：`repositories/idempotency.py` 追加 `jobs.revisions.create`、`job_revisions.analyses.create`、`jd_analyses.confirm` 到作用域操作集合（仅追加，不改 P1/P2/P3 既有集合）。
5. **前端入口**：新增 `JobTab`（岗位列表/新建、JD 正文与版本、人工结构化要求录入与证据引用、分析确认），`ProfileTab` 增加可视化技能声明/证据/自述编辑并保留既有 JSON 高级编辑，`MappingTab` 去除 UUID 粘贴式主入口、按当前已确认 JD 分析驱动，`GapTab` 按当前已确认画像修订 + 当前已确认 JD 分析驱动并展示五类结论、两轴证据与建议。工作台 URL 通过模块间共享选择（`?job=&revision=&analysis=`）在刷新后恢复。

## 后果

- 不引入模型/队列/新依赖；M2/M3 既有 Service 不改，仅消费本轮产生的 confirmed 分析记录。
- 与 P1_DESIGN 中 LLM/Run 驱动的 `POST /jobs/{id}/analyses` 并非平行实现：其预留的幂等常量保留未用，未来接入 LLM 工作流时可在本契约上追加，不冲突。
- 真实能力支撑仍需 P2 工程证据或用户声明证据，`origin=manual` 的 JD 分析只代表用户录入的要求，不代表任何语义级"已验证"。