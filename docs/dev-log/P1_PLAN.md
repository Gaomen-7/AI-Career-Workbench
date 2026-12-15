# P1 实施计划（JD Intelligence Engine）

- 日期：2026-12-15
- 阶段：P1-T0b — Architecture Decision & Design Freeze（文档同步）
- 设计基线：docs/p1/P1_DESIGN.md（1.2 Final Design Baseline (Review Revision R1)，PO 五项决策已批准）
- 决策记录：docs/adr/ADR-P1-001 至 ADR-P1-005
- 基线提交：b5c0604b0d110abd150b2998f61489e4ece6ff3d（P1-T0 只读核验，本轮复核仍为该 HEAD）
- 授权状态：**仅 P1-T0b 文档同步已授权；P1-T1 及后续业务编码全部未授权**

本文件是实施计划，不是实施记录。实际执行事实以 docs/dev-log/P1_LOG.md 与 Git 为准。
所有任务须逐项获得 Product Owner 明确授权后执行；每任务先报告计划、涉及文件、测试与风险，完成后报告真实结果。

## 任务拆分与授权状态

| 任务 | 内容 | 授权状态 |
|---|---|---|
| P1-T0 | 只读基线核验 | 已完成（未重跑测试） |
| P1-T0b | ADR 与设计文档定稿、文档同步 | 已授权，本轮执行 |
| P1-T1 | Domain、0002 迁移、Repository、数据库测试 | 未授权 |
| P1-T2 | JD CRUD API、统一 422、幂等机制 | 未授权 |
| P1-T3 | Workflow、Fixture Provider、Evidence、Run API、Worker | 未授权 |
| P1-T4 | Analysis 修订、确认、版本 lineage | 未授权 |
| P1-T5 | JD Workspace 前端与联调 | 未授权 |
| P1-T6 | 评估、全量回归、审查和验收（Gate A） | 未授权 |

## 各任务范围、预计文件与测试（以最终设计为准，实施前按真实仓库复核）

### P1-T1 — Domain / 迁移 / Repository
- 范围：领域实体与枚举、Pydantic schemas、确定性校验规则；0002_jd_intelligence 增量迁移（jobs、job_revisions、runs、jd_analyses、requirements、requirement_evidence、idempotency_records）；Repository 层；migrations/env.py 接入 ORM metadata。
- 预计文件：app/domain/jd/、app/repositories/、migrations/versions/0002_jd_intelligence.py、migrations/env.py（修改）、tests/ 迁移与约束测试。
- 测试：空库 0001→0002、downgrade/upgrade、FK/唯一/部分唯一索引、CHECK 约束、workbench_test 隔离。
- 风险：不得修改 0001_baseline.py；部分唯一索引与并发版本分配需真实 PG 验证；目录布局须遵循仓库 AGENTS.md，最小化新增，不重构 P0。

### P1-T2 — JD CRUD API / 统一 422 / 幂等
- 范围：POST/GET/PATCH /jobs、GET /jobs/{id}/revisions；两层并发控制——JD 正文修改使用 expected_revision_id（保护 JD Revision 创建并发），元数据及归档更新使用 expected_updated_at 乐观并发，两者同时修改时必须分别携带并校验；RequestValidationError 统一 422 处理器；idempotency_records 读写与重放/冲突。
- 预计文件：app/api/jobs.py、app/services/job_service.py、app/core/errors.py（扩展）、app/main.py（注册路由与处理器）、tests/。
- 测试：输入边界（20–30000 code points、空白、CRLF）、元数据与正文修订区分、归档、幂等同 key 同/异 hash、并发版本冲突（含元数据 expected_updated_at 不匹配返回 409 version_conflict）、统一错误结构。
- 风险：幂等记录与业务写入必须同事务；不得保存原始请求正文与 JD 原文于幂等表。

### P1-T3 — Workflow / Fixture Provider / Evidence / Run API / Worker
- 范围：单一逻辑 JD Analyst 工作流，默认使用 JDFixtureProvider（LLM_PROVIDER=jd_fixture，确定性 JD 业务分析结果）；原 MockProvider（mock）只用于通用 Provider 接口测试，保留 echo 行为及全部既有测试不动；分段与逐字证据校验（code point offset）；POST /jobs/{id}/analyses、GET /runs/{id}、retry、cancel；lifespan 单进程有界 Worker、原子 claim、启动恢复、取消协作；LLM 预算/超时 Settings 化（含 statement_timeout 配置化）。
- 预计文件：app/workflows/jd_intelligence/、app/providers/jd_fixture.py、app/providers/registry.py、app/api/{analyses,runs}.py、app/services/{analysis_service,run_service}.py、app/core/config.py（扩展）、app/providers/base.py（可选 usage 字段）、app/prompts/jd_analysis/v1.md、tests/。
- 测试：状态机转换、重试预算（≤3 次调用共享预算）、取消竞态与迟到结果丢弃、Worker 中断恢复、证据精确匹配与消歧、注入输入、错误脱敏、Mock 确定性。
- 风险：LLM 调用期间不得持有事务/行锁；不得使用真实 LLM、网络调用或付费 API，真实 Provider/SDK/HTTP 依赖未批准；超预算明确失败不静默截断。

### P1-T4 — Analysis 修订 / 确认 / lineage
- 范围：GET /analyses/{id}、POST /analyses/{id}/revisions（完整替换 draft、expected_latest_analysis_id）、POST /analyses/{id}/confirm（幂等、事务内 superseded 流转）。
- 预计文件：app/api/analyses.py（扩展）、app/services/analysis_service.py（扩展）、tests/。
- 测试：仅最新 draft 可确认、旧 confirmed 事务内 superseded、人工修订 origin=manual/run_id=NULL/parent 追溯、版本冲突 409。
- 风险：报告内容不可变，人工修改必须走新版本；同 Revision 唯一 draft/confirmed 约束。

### P1-T5 — 前端 JD Workspace
- 范围：/jobs、/jobs/new、/jobs/[id]、/jobs/[id]/analyses/[analysisId]；证据高亮（code point→UTF-16 转换）、2s 轮询离页停止、全状态 UI、Mock 来源标记；保留 P0 健康首页。
- 预计文件：apps/web/src/app/jobs/ 各页面、API 客户端与组件。
- 测试：tsc strict、ESLint、next build、浏览器端到端（创建→分析→证据→修订→确认→历史；失败/重试/取消/刷新）。
- 风险：编码前必须读 apps/web/AGENTS.md 及 Next.js 16 本地文档；不得关闭 lint 规则绕过问题；emoji/非 BMP offset 转换必须实测。

### P1-T6 — 评估 / 回归 / 验收（Gate A）
- 范围：≥20 条合成 JD 人工金标准；确定性质量评估；P0 全量回归；CI PG 不可达即 fail 策略落地；审查与收尾档案。
- 预计文件：tests/ 金标准数据与评估、（经批准的）CI 配置调整、docs/dev-log/ 收尾记录。
- 门槛：证据精确有效率 100%、无证据明确要求率 0%、明确要求分类准确率 ≥90%、核心能力召回率 ≥85%（目标值，非已测结果；报告须含样本数、分母、错误案例、版本）。
- 风险：Gate A（Mock 工程验收）通过不等于真实模型质量达标；Gate B（Real-LLM）须 PO 另行选定并批准供应商后进行。

## 全局纪律

- 不修改 0001_baseline.py、原 MockProvider 及其既有测试断言；P0 测试全部保留回归。
- 不安装/升级依赖、不引入真实 LLM SDK；真实 Provider、依赖变更、真实 JD 外发须另行批准。
- 每阶段结束生成短交接（HEAD、任务状态、已验证命令、风险、下一步与授权边界）；未经授权不得转载提交或推送。
- 开发档案区分已实现/已验证/未验证/验证失败；禁止伪造测试与结果。