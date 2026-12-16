# P1 开发档案（P1_LOG）

- 日期：2026-12-15（UTC+8）
- 阶段：P1 — JD Intelligence Engine
- 状态标记约定：【已实现且已验证】【已实现未验证】【未验证】【验证失败】
- 本档案只记录实际执行的操作与真实输出。P1 业务编码尚未授权；本阶段未运行任何测试、迁移或业务代码。

## 1. P1-T0 — 只读基线核验（已完成）

执行者：豆包 Agent（Coding Agent / QA）。模式：只读，未写入任何文件。

实际执行的命令与结果：
- `git status --short --branch` → `## main...origin/main`，工作区干净。
- `git log -8 --oneline` / `git rev-parse HEAD` → HEAD `b5c0604b0d110abd150b2998f61489e4ece6ff3d`；提交链 017562e → db43882 → 683d9b5 → b5c0604，共 4 个提交。
- `git remote -v` → origin = https://github.com/Gaomen-7/AI-Career-Workbench.git。
- `git ls-remote origin refs/heads/main`（只读）→ `b5c0604…`，与本地 HEAD 一致；据此撤销此前"GitHub 页面仅两次提交"的疑虑。
- `git ls-files` → 53 个跟踪文件；`git check-ignore` 确认 .env、apps/web/.env.local、*.log、.venv、node_modules 均被忽略，无敏感文件入库。
- `docker ps -a --filter name=acw-db` → postgres:17-alpine，Up (healthy)，仅 127.0.0.1:5432。
- 完整读取仓库 AGENTS.md、README、docs 全部 11 份文档、P0 后端源码（main/config/db/errors/health/providers/migrations/tests）、前端配置与首页、CI、compose、依赖锁定文件。

结论：本地与远端一致、P0 工程基础与交接记录相符；识别出编号冲突、POST /jobs 契约拆分、幂等存储遗漏、RequestValidationError 未统一处理等待决项。完整报告已提交 PO（P1_BASELINE_VERIFICATION_REPORT）。

【未验证】P1-T0 未运行 pytest/ruff/mypy/tsc/ESLint/next build/Alembic；P0 历史测试结果引自 P0_LOG，未复跑。

## 2. P1-T0b — 架构决策与设计冻结：文档同步（本轮）

授权范围：仅文档。PO 已批准五项决策（ADR-P1-001 至 005）。输入为 P1_T0B_Final_Package.zip（含 P1_DESIGN_FINAL.md、ADR 合集与单行本、source/HANDOVER.md、source/P1_BASELINE_VERIFICATION_REPORT.txt），已全部读取。

### 2.1 执行前核验（实测）
- `git status --short --branch` / `git rev-parse HEAD` / `git log -5 --oneline` → HEAD 仍为 `b5c0604b0d110abd150b2998f61489e4ece6ff3d`，main 与 origin/main 同步，工作区干净（与 P1-T0 基线一致，未假设沿用）。
- 确认 docs/p1、docs/adr、docs/dev-log/P1_PLAN.md、P1_LOG.md 均不存在，无覆盖风险。
- AGENTS.md 冲突检查：本轮范围/契约变更均有 PO 批准与 ADR 记录，符合 AGENTS"冲突时记录 ADR 并请求确认"要求，无冲突。

### 2.2 实际写入（全部为文档）
新增：
- docs/p1/P1_DESIGN.md：逐字节复制包内 P1_DESIGN_FINAL.md（941 行）；SHA-256 校验一致：`942087C1886A6ABC0A25DE9C65A35EE72C1961F0EE810FE67373291C630514BA`。
- docs/adr/ADR-P1-001-scope-and-numbering.md、ADR-P1-002-api-and-data-model.md、ADR-P1-003-reliability-and-worker.md、ADR-P1-004-llm-provider-and-budget.md、ADR-P1-005-testing-and-acceptance.md（各 13 行）：内容取自包内 adr/ 单行本，仅追加日期/阶段行。命名采用最终设计 §12.2 的长文件名（包内短文件名与之不一致，以已批准设计为准，未创建重复文档）。
- docs/dev-log/P1_PLAN.md（69 行）：T1–T6 实施计划，逐项标注未授权。
- 本文件 docs/dev-log/P1_LOG.md。

修改（最小必要编辑，保留原文结构与无关章节）：
- docs/PRD.md：F01 更名为 JD Intelligence 并注明 P1-01–P1-07 归属；F02/F03 标注后移；表后新增 ADR-P1-001 编号说明。
- docs/SYSTEM_ARCHITECTURE.md：POST /jobs 拆分为创建（201）+ 启动分析（202）；新增 retry/cancel 行；Idempotency-Key 约定改为有状态 POST/PATCH 必须携带；新增 P1 契约修订说明（Run 状态机、单进程 Worker）。
- docs/DATABASE_SCHEMA.md：jobs/requirements/runs 行按 P1 模型改写；新增 job_revisions、jd_analyses、requirement_evidence、idempotency_records 行；profiles 标注后续阶段；约束节补充 P1 版本不可变/唯一 draft/confirmed/RESTRICT 等规则。
- docs/DEVELOPMENT_ROADMAP.md：P1 行退出标准改为"F01 / P1-01–P1-07 通过"；表后注明 F02/F03 后移、P2–P6 不变。
- README.md：阶段状态改为"P1 设计冻结（业务编码尚未开始）"；补充 docs/p1 与 docs/adr 指引。

### 2.3 实际执行的检查命令与结果
- `git diff --check` → exit 0，无空白错误；输出 5 条 LF→CRLF 提示（Windows autocrlf 常规行为，非错误，未修改任何 Git 配置）。
- `git diff --stat` → 5 files changed, 32 insertions(+), 14 deletions(-)：README.md +2/-2、docs/DATABASE_SCHEMA.md +11/-5、docs/DEVELOPMENT_ROADMAP.md +4/-1、docs/PRD.md +6/-3、docs/SYSTEM_ARCHITECTURE.md +9/-3。
- `git status --short --branch` → main 与 origin/main 同步；5 个已跟踪文档修改，docs/adr/、docs/p1/、docs/dev-log/P1_PLAN.md（及本文件）为未跟踪新增；无源码、迁移、测试、依赖变更。

### 2.4 明确未执行的事项
- 未运行任何测试（pytest/ruff/mypy/tsc/ESLint/next build）；本档案不含任何"测试通过"表述。
- 未创建/修改任何迁移文件，未执行 Alembic；未触碰数据库与业务数据。
- 未写/改任何业务源码；未修改 0001_baseline.py、MockProvider 及其既有测试。
- 未安装/升级依赖；未选择真实 LLM 供应商、未调用模型 API、未发送真实 JD。
- 未提交、未推送、未修改 Git 历史；变更全部留在工作区待 PO 审查。

## 3. 遗留与未验证项（沿袭 P0/P1-T0，如实记录）

- 【未验证】数据库备份/恢复演练、Linux/macOS 本地启动路径。
- 【未验证】CI Actions Node20 弃用警告仍在（checkout@v4/setup-node@v4/setup-python@v5）；升级非 P1 必须项，须另行批准并实测。
- 【未验证】真实 LLM tokenizer/上下文窗口/usage 格式（供应商未选定）。
- 质量阈值（证据精确有效率 100%、无证据明确要求率 0%、分类准确率 ≥90%、核心能力召回 ≥85%）为验收目标，非已测结果。

## 4. AI 辅助范围

本轮文档同步全部由豆包 Agent 在 PO 批准的 P1-T0b 范围内执行；决策内容来自 PO 批准的最终设计包，未自行新增设计决策。所有命令输出均为真实执行结果。

## 5. 状态与下一步（第一轮文档同步后）

`P0 CLOSED -> P1-T0 COMPLETE -> P1-T0b DESIGN APPROVED -> DOCUMENT SYNC DONE (本轮) -> P1-T1 AWAITING AUTHORIZATION`

下一步：PO 审查文档变更并授权提交；P1-T1（Domain/0002 迁移/Repository）须 PO 明确授权后方可开始。

## 6. P1-T0b 审查修订 R1（同日第二轮）

依据：PO 转达 ChatGPT 对 P1_T0B_Review_Package.zip 的审查意见——整体架构与文档同步方向通过，须完成指定修订后重新提交 Review Package。本轮仅授权文档修改。

### 6.1 实际修改（4 份文档；无源码/迁移/测试/依赖变更）

- docs/p1/P1_DESIGN.md（941→949 行；版本 1.1→1.2 Final Design Baseline (Review Revision R1)，头部新增修订记录行）：
  - §13：P1-T0b 状态改为"文档同步已完成，待最终审查"；
  - §15：状态行 DOCUMENT SYNC PENDING → DOCUMENT SYNC COMPLETED，保留 P1-T1 AWAITING AUTHORIZATION；
  - §0.1/§8.2：明确区分原 MockProvider（`mock`，echo，保留全部既有测试，不修改）与 JDFixtureProvider（`jd_fixture`，确定性 JD 业务分析结果）；P1 JD Workflow 默认使用 JDFixtureProvider，建议配置名 `LLM_PROVIDER=jd_fixture`；明确不允许真实 LLM、网络调用或付费 API；
  - §7.4：补充两层并发控制——`expected_revision_id` 只保护 JD Revision 创建并发；元数据与归档状态更新采用 `expected_updated_at` 乐观并发（不匹配返回 409 version_conflict）。策略在审查建议的两个选项中采纳 expected_updated_at，与既有乐观并发模式一致；
  - §7.7 示例 provider `mock_fixture`→`jd_fixture`、§7.10 version_conflict 场景补充 updated_at（命名一致性同步，非新决策）。
- docs/adr/ADR-P1-004-llm-provider-and-budget.md（13→15 行）：决策段按审查意见重写，新增修订记录 R1；初始默认值及其余已批准决策不变。
- docs/DATABASE_SCHEMA.md：时间字段总则改为"可变实体（jobs、jd_analyses、runs）使用 created_at/updated_at；不可变快照、证据及幂等记录（job_revisions、requirements、requirement_evidence、idempotency_records）只要求 created_at"。
- 本文件：追加本节。

### 6.2 实际执行的检查与结果

- `git diff --check` → exit 0，无空白错误；仅 5 条 LF→CRLF autocrlf 提示（Windows 常规行为，非错误，未修改 Git 配置）。
- `git diff --numstat` → 5 files changed, 33 insertions(+), 15 deletions(-)：README +2/-2、DATABASE_SCHEMA +12/-6、DEVELOPMENT_ROADMAP +4/-1、PRD +6/-3、SYSTEM_ARCHITECTURE +9/-3。
- `git status --short --branch` → main 与 origin/main 同步；HEAD 仍 `b5c0604b0d110abd150b2998f61489e4ece6ff3d`；5 个已跟踪文档修改 + docs/adr/、docs/p1/、P1_PLAN.md、P1_LOG.md 未跟踪新增；无源码、迁移、测试、依赖变更。
- 修订后 P1_DESIGN.md SHA-256：`2FEF65CCF58C68BBA2B11A5BC2C2247390420BF3460BDD4D436C4D45A3E96860`（与批准包 1.1 不再逐字节一致，差异即上述审查修订）。

### 6.3 明确未执行

未运行任何测试、迁移或数据库操作；未修改任何源码；0001_baseline.py 与 MockProvider 未动；未提交、未推送、未修改 Git 历史；未修改其他已批准架构决策。

### 6.4 当前状态与交付

`P0 CLOSED -> P1-T0 COMPLETE -> P1-T0b DESIGN APPROVED -> DOCUMENT SYNC COMPLETED (R1) -> FINAL REVIEW PENDING -> P1-T1 AWAITING AUTHORIZATION`

本轮交付：P1_T0B_Review_Package_R2.zip（修订后 13 份文档、HEAD 基线、完整 Git diff、R1→R2 增量 diff、git_info），供 PO 与 ChatGPT 最终审查。P1-T1 及任何业务编码仍未授权。

## 7. P1-T0b R2 最终审查修订（同日第三轮）

依据：ChatGPT 对 R2 包实际文件审查——P1_DESIGN.md、ADR-P1-004、DATABASE_SCHEMA.md 均通过；仅 P1_PLAN.md 存在跨文档一致性问题。本轮仅授权修改 P1_PLAN.md 及追加本记录。

实际修改（docs/dev-log/P1_PLAN.md，三处，行数 69 不变）：
- 设计基线版本 1.1 → 1.2 Final Design Baseline (Review Revision R1)；
- P1-T2：明确两层并发控制（JD 正文用 expected_revision_id；元数据及归档用 expected_updated_at；同时修改分别校验），测试补充"元数据 expected_updated_at 不匹配返回 409 version_conflict"；
- P1-T3：明确默认 JDFixtureProvider（LLM_PROVIDER=jd_fixture），原 MockProvider（mock）只用于通用 Provider 接口测试并保留 echo 及全部既有测试；风险行明确不得使用真实 LLM、网络调用或付费 API。

实际检查：`git diff --check` → exit 0，无空白错误（仅 5 条 LF→CRLF autocrlf 常规提示）；`git status` → main 与 origin/main 同步，HEAD 仍 `b5c0604b0d110abd150b2998f61489e4ece6ff3d`，变更集合与 R2 时一致（本轮仅 P1_PLAN.md 内容更新）。交付：P1_PLAN_R3.diff（完整补丁）、P1_PLAN_R2_to_R3.diff（增量对照）。

未执行：未运行测试、迁移或数据库操作；未修改 P1_DESIGN、ADR、源码、迁移、测试及依赖；未提交、未推送；历史记录未改写。

状态：等待 PO 最终关闭确认；P1-T1 及任何业务编码仍未授权。

## 8. P1-T1 计划 R1 修订与独立提交后复审轮（同日第五轮）

依据：PO 授权 A（T0b 文档独立 Commit）+ B（P1_T1_PLAN R1 修订）；随后 ChatGPT 对 R1 提出三点补充意见（BR-05 表达缺口、Revision 去重、数据库目标保护），本轮按意见产出 R2。

A 执行事实（已完成）：
- 提交前核验：HEAD `b5c0604`，工作区仅 P1_T1_PLAN.md 未跟踪；显式路径暂存 13 个 T0b 文档文件，`git diff --cached` 核验无源码/测试/迁移/依赖/P1_T1_PLAN。
- Commit：`docs(P1): freeze design baseline and ADR-001..005` → **`a19d8dabd02cbabd04c77c3a98af220edbdc6c9d`**（13 文件，+1241/-15）；提交后 main ahead origin/main 1，未推送；未改 Git 配置。
- P1_T1_PLAN.md 修订为 R1（282 行）：基线 a19d8da；既有测试唯一例外（head 断言 0001→0002）矛盾消除；BR-05 责任边界；operation 命名（jobs:create 不依赖预置 ID）；五组 Repository；T1.6a/T1.6b 拆分。

B 复审修订执行事实（本轮，仅文档）：
- 新增 docs/p1/P1_T1_DESIGN_CHANGE_PROPOSAL.md：BR-05 方案 A（requirement_type_source 字段）/B（保守规则）影响分析与推荐（推荐 A，**待 PO 最终确认，未自行选择**）；Revision 去重与冻结文字（P1_DESIGN §5.3/§7.4）冲突点及最小修订建议（待批准）。
- docs/dev-log/P1_T1_PLAN.md 修订为 R2：BR-05 必要性分类校验改为待 PO A/B 决策（共同规则先行）；create_revision 去重改为 content_hash+规范化 metadata_json 双重一致才复用（content_hash 定义不变），补单元/集成测试计划；新增数据库目标保护（T1.3–T1.6a 每次迁移前实际连接 SELECT current_database() 断言 = workbench_test，不匹配立即停止，不依赖默认 DATABASE_URL；T1.6b 单独授权并断言 = workbench）。
- 本记录为追加，历史未改写。

实际检查：`git diff --check` exit 0（仅 autocrlf 常规提示）；`git status`：HEAD `a19d8da`，main ahead 1 未推送；变更集合 = M docs/dev-log/P1_LOG.md + ?? docs/dev-log/P1_T1_PLAN.md + ?? docs/p1/P1_T1_DESIGN_CHANGE_PROPOSAL.md。

未执行：未修改任何冻结设计文档（P1_DESIGN/ADR/DATABASE_SCHEMA）、源码、迁移、测试、依赖；未执行 Alembic；未连接或修改任何数据库；未安装依赖；本轮（R2 修订）未 Commit、未 Push；未开始 T1.1。

状态：等待 PO 对方案 A/B 与去重文字修订的决策，及 PO/ChatGPT 对 P1_T1_PLAN R2 的最终审批；P1-T1 编码仍未授权。

## 9. P1-T1 设计修订正式执行（同日第六轮，仅文档）

依据：PO 正式批准三项设计决策并授权文档修订——ADR-P1-006（BR-05 方案 A，requirements.requirement_type_source）、ADR-P1-007（Revision 双重去重）、Analysis schema_version 升级 1.1。本轮仅文档修改，不构成编码授权。

实际修改（8 个文件）：
- docs/p1/P1_DESIGN.md：1.2→**1.3 Final Design Baseline（Design Amendment — ADR-P1-006/007）**。修订 §0 决策摘要/§0.1 冻结原则、§2.4 BR-02/BR-05（双来源语义与确定性规则）、§3.2 Requirement 示例（+requirement_type_source）、§5.3 Revision 双重去重与规范化口径、§5.5 schema_version 固定 1.1、§5.6 requirements 表（+requirement_type_source 列及确定性规则）、§5.9 CHECK 范围、§7.4 更新岗位去重边界、§7.7 响应示例 schema_version 1.1、§10.2 UI 双来源分别显示、§11.1 单元/集成测试项、§12.2 ADR 清单（+006/007）；头部补修订基线 a19d8da。
- docs/DATABASE_SCHEMA.md：补设计修订注记；requirements 行 +requirement_type_source（并补齐 description 字段与设计一致）；job_revisions 行补双重去重注记；约束节补 ADR-P1-006 结构规则。
- docs/adr/ADR-P1-002-api-and-data-model.md：追加修订记录（原决策继续有效）。
- 新建 docs/adr/ADR-P1-006-requirement-type-provenance.md（Accepted，字段定义/三字段职责/确定性规则/T1-T3 责任边界/schema_version 1.1/后果）。
- 新建 docs/adr/ADR-P1-007-revision-dedup.md（Accepted，双重去重/规范化口径/纯元数据 PATCH 不建 Revision/content_hash 定义不变/后果）。
- docs/dev-log/P1_T1_PLAN.md：R2→**R3**。落实方案 A（enums+RequirementTypeSource、requirements 表列、schemas、validators 结构规则、测试项 3/9）；schema_version 1.1；移除全部待决标记；设计依据升级 1.3；基线仍 a19d8da；T1.6a 仅 workbench_test、T1.6b 单独授权不变；预计新增测试 38–48。
- docs/p1/P1_T1_DESIGN_CHANGE_PROPOSAL.md：标记已批准归档，新增审批结果节（含如实记录：schema_version PO 决定升 1.1，与提案建议保持 1.0 不同）。
- docs/dev-log/P1_LOG.md：追加本记录，历史未改写。

一致性交叉检查（详见本轮交付报告）：P1_DESIGN↔DATABASE_SCHEMA 字段一致；ORM 计划↔CHECK 约束一致；Pydantic Schema↔API 示例一致（schema_version 1.1）；双来源语义独立无混淆；去重规则在设计/Repository 计划/测试矩阵一致；基线 a19d8da；T1.6a/T1.6b 授权边界不变。

实际检查：`git diff --check` exit 0，无空白错误（仅 4 条 LF→CRLF autocrlf 常规提示）；4 个未跟踪文件以 `--no-index --check` 补查无空白错误；`git status`：HEAD `a19d8da`，main ahead origin/main 1 未推送；变更集合 = 4 个已跟踪修改（P1_DESIGN、DATABASE_SCHEMA、ADR-P1-002、P1_LOG）+ 4 个未跟踪（ADR-P1-006、ADR-P1-007、P1_T1_PLAN、设计变更提案）。行数：P1_DESIGN 963、P1_T1_PLAN 302。grep 交叉核验：requirement_type_source 在设计/数据库文档/ADR/计划共 39 处语义一致；schema_version 1.0 无活契约残留（仅历史修订记录引用）；计划正文无待决标记。

未执行：未编写业务源码、未创建 ORM 实体、未创建 0002 迁移、未修改 migrations/env.py、未修改测试代码、未执行 Alembic、未连接或修改 workbench/workbench_test、未安装依赖、未 Git Commit、未 Git Push、未开始 T1.1。

状态：等待 ChatGPT 架构复审及 PO 的 P1-T1 编码授权。

## 10. P1-T1 最终文档一致性修订（同日第七轮，仅文档）

依据：ChatGPT 最终审查——主体设计全部通过，仅需三项文档一致性修订；本轮未授权第二次 Git Commit。

实际修改（3 个文件）：
- docs/p1/P1_DESIGN.md：§13 P1-T0b 状态 "文档同步已完成，待最终审查" → "CLOSED — Architecture & Design Freeze"（历史执行记录保留，§13.1/P1_LOG 历史未删除）；§5.8 operation 字段说明更新并补充规范化命名段（已存在资源用 ID 限定；POST /jobs 集合级 jobs:create，创建时尚无 job_id、不得要求预置资源 ID，创建成功后 job_id 存入 resource_id；同 key 不同 operation 互不冲突；ADR-P1-003 原有决策不变）；头部追加修订记录 R3。
- docs/dev-log/P1_T1_PLAN.md：数据库目标守卫改为"在实际执行迁移的同一数据库连接上执行 SELECT current_database()，确认 workbench_test 后才能执行 Alembic；不得仅通过另一连接预检查；不匹配立即停止"，§3/§6.12/§8 T1.3 与 T1.6b 验证列同步；头部追加修订记录 R3a。基线仍 a19d8da，待设计 Commit 完成后再更新。
- docs/dev-log/P1_LOG.md：追加本记录，历史未改写。

实际检查：`git diff --check` exit 0，无空白错误（仅 4 条 LF→CRLF autocrlf 常规提示）；P1_T1_PLAN（未跟踪）以 `--no-index --check` 补查无空白错误；`git status`：HEAD `a19d8da`，main ahead origin/main 1 未推送，变更集合与上一轮一致（4 修改 + 4 未跟踪，本轮仅其中 3 个文件内容更新）。行数：P1_DESIGN 970、P1_T1_PLAN 303。

未执行：未编写业务源码、未创建 ORM/0002 迁移、未修改测试、未执行 Alembic、未连接数据库、未变更依赖、未 Git Commit、未 Git Push；ADR-P1-003 未改动；P1_T1_PLAN.md 保持独立未跟踪。

状态：等待最终审批；设计修订文档的独立 Commit 须 PO 明确批准后执行。

## 11. 设计修订文档独立 Commit（同日第八轮）

依据：PO 正式批准第二次 P1 设计修订文档独立 Git Commit。

提交前核验：HEAD `a19d8da`、main、ahead 1；行数 P1_DESIGN 970 / P1_T1_PLAN 303 / P1_LOG 180 与最终审查版一致；重新生成的最终轮三文件 diff 与已交付 P1_FINAL_ALIGNMENT.diff SHA-256 逐字节一致；DATABASE_SCHEMA、ADR-002、ADR-006、ADR-007、提案五份文档当前 diff 与已交付审查版逐段一致（首次比对 False 系分段匹配误取正文提及段，改按 diff 头部行匹配后全部 True）。未混入任何未审查修改。

暂存：显式路径暂存 7 个文件（未用 git add . / -A）；`git diff --cached --name-only` 恰好 7 个；`--stat` 7 files +263/-21；`--check` exit 0；无源码/测试/迁移/依赖/P1_T1_PLAN。

Commit：`docs(P1): amend JD intelligence schema and revision ADRs` → **`cebe8d48dd5447a88b91a57680e25bf2ea3307b2`**（7 文件，+263/-21；新增 ADR-P1-006、ADR-P1-007、设计变更提案）。提交后 main ahead origin/main 2，未推送；工作区仅 `?? docs/dev-log/P1_T1_PLAN.md`。

提交后更新：P1_T1_PLAN.md 代码基线 a19d8da → cebe8d4（修订记录 R3b），§0.1 同步；计划保持独立未跟踪，不纳入 Commit、不自动提交。

未执行：未 Git Push；未修改业务源码/ORM/迁移/测试；未执行 Alembic；未连接或修改数据库；未安装依赖；未开始 T1.1。

状态：等待 ChatGPT 核验及 PO 下一步授权；P1-T1 编码授权仍未下达。

## 12. 新会话交接接收与只读核验（同日第九轮）

依据：PO 提供交接文档 HANDOVER_P1_T1_2026-12-15.md，新会话接续 P1 阶段门禁推进；按交接 §8 开场建议仅做只读核验。

实际检查（仅只读命令与 Read）：
- `git status --short --branch`：main ahead origin/main 2，未推送；工作区仅 `M docs/dev-log/P1_LOG.md` + `?? docs/dev-log/P1_T1_PLAN.md`，与交接一致。
- `git rev-parse HEAD`：`cebe8d48dd5447a88b91a57680e25bf2ea3307b2`，与交接一致；`git log --oneline -6` 提交链 `017562e→db43882→683d9b5→b5c0604→a19d8da→cebe8d4` 一致。
- Read P1_T1_PLAN.md 全文（R3b，304 行，代码基线 cebe8d4，计划保持独立未跟踪）与 P1_LOG.md §8–11 尾部；内容与交接描述一致，无未记录变更。

未执行：未编写/修改任何源码、ORM、迁移、测试、依赖；未执行 Alembic；未连接或修改任何数据库；未 Git Commit、未 Git Push；未开始 T1.1。本轮文件变更仅本记录追加。

状态：等待 ChatGPT 对 Commit cebe8d4 的核验结论及 PO 的 P1-T1 编码授权；T1.6b 开发库升级、P1_LOG/P1_T1_PLAN 的提交均须另行授权。

## 13. 交接重复接收与只读复核（同日第十轮）

依据：PO 在新会话再次提供同一交接文档 HANDOVER_P1_T1_2026-12-15.md；§12 已完成过一次交接接收核验，本轮按交接 §8 仅做只读复核，不启动任何编码/数据库动作。

实际检查（仅只读命令与 Read）：
- `git status --short --branch`：main ahead origin/main 2，未推送；工作区仍仅 `M docs/dev-log/P1_LOG.md` + `?? docs/dev-log/P1_T1_PLAN.md`，与交接及 §12 一致。
- `git rev-parse HEAD`：`cebe8d48dd5447a88b91a57680e25bf2ea3307b2`；`git log --oneline -6` 提交链 `017562e→db43882→683d9b5→b5c0604→a19d8da→cebe8d4`，与交接一致。
- Read P1_T1_PLAN.md 全文（R3b，代码基线 cebe8d4，计划保持独立未跟踪）与 P1_LOG.md §10–12 尾部；内容与交接描述一致，未发现未记录变更。
- 核对本会话运行轨迹：本轮之前无任何文件写入操作；§12 为上一会话所留接收记录，非本轮产物。

未执行：未编写/修改任何源码、ORM、迁移、测试、依赖；未执行 Alembic；未连接或修改任何数据库；未 Git Commit、未 Git Push；未开始 T1.1。本轮文件变更仅本记录追加。

状态：继续等待 ChatGPT 对 Commit cebe8d4 的核验结论及 PO 的 P1-T1 编码授权；T1.6b 开发库升级、P1_LOG/P1_T1_PLAN 的提交均须另行授权。

## 14. P1-T1 正式编码启动 — T1.1 Domain Models（同日第十一轮）

依据：PO 正式执行指令（P1-T1 Coding Agent — Official Execution Instructions）：授权 T1.1–T1.6a 整体范围、严格按序执行、每任务完成后停止待审；本轮仅执行 T1.1。T1.6b、Git Commit/Push、T2+、真实 LLM 均未授权。

执行前只读核验：HEAD `cebe8d4`、origin/main `b5c0604`、main ahead 2；工作区仅 M P1_LOG + ?? P1_T1_PLAN，与指令基线一致。完整阅读 AGENTS.md、P1_DESIGN 1.3、ADR-P1-001..007、DATABASE_SCHEMA、P1_T1_PLAN R3b、P1_LOG、PRD、SYSTEM_ARCHITECTURE、DEVELOPMENT_ROADMAP 及既有代码（config/db/providers/conftest/test_db_integration/pyproject/requirements.lock）。

实际新增（6 文件，均在计划 §7 清单内；未修改任何既有已跟踪源码/测试文件）：
- apps/api/app/domain/base.py：SQLAlchemy 2.0 DeclarativeBase。
- apps/api/app/domain/jd/__init__.py：包说明（docstring）。
- apps/api/app/domain/jd/enums.py：9 个 StrEnum（JobStatus/RunStatus/AnalysisStatus/AnalysisOrigin/RequirementType/Importance/SourceType/RequirementTypeSource/CapabilityCategory）+ ANALYSIS_SCHEMA_VERSION="1.1"、TAXONOMY_VERSION="1.0"（Final[Literal]）。
- apps/api/app/domain/jd/entities.py：七表 ORM，字段/索引/CHECK 按计划 §2.3/§2.4 与设计 §5；全 FK RESTRICT；枚举 VARCHAR+CHECK（IN 列表由枚举生成，单一事实来源）；TIMESTAMPTZ + UTC aware 默认；JSONB 整体赋值；不可变表仅 created_at；UUID PK Python 侧 uuid4。
- apps/api/app/domain/jd/schemas.py：Pydantic v2 strict + extra=forbid：JobCreate、RevisionCreate（含固定键辅助模型 RevisionMetadata）、AnalysisBundle（schema_version Literal["1.1"]）、RequirementIn（requirement_type_source 必填无默认）、EvidenceIn、RunCreate、IdempotencyRecordIn。
- apps/api/tests/test_domain_validators.py：T1.1 离线单测 33 个（枚举值集 9、版本常量/StrEnum/双来源枚举独立 3、ORM 元数据对齐 10、strict schema 行为 11）；T1.2 将在此文件扩展 validators 测试。

实现细节（非新架构决策，供审查确认）：
- 版本常量置于 enums.py 供 entities/schemas 共用；JobCreate 不含 status（创建默认 active 由 ORM 默认值承担）；AnalysisBundle 仅含报告内容，关联 ID/version 为 Repository 参数（T1.5）；RevisionMetadata 以 extra=forbid 落实 ADR-007 固定键集。
- idempotency_records.resource_type 按计划 §2.3 未设 DB CHECK，schema 层以 Literal["job","run","analysis"] 校验（设计 §5.9“CHECK 或等价 Pydantic/Domain 校验”）。
- app/domain/__init__.py（既有 P0 占位 docstring）未改动，不在计划 §7 修改清单。

实际命令与结果（apps/api，.venv，Python 3.13.16）：
- `.venv/Scripts/ruff check .` → 首跑 exit 1（E501 entities.py:246 行长 102；UP035 schemas.py Annotated 应从 typing 导入）；修复两处后复跑 exit 0“All checks passed!”（测试修复后再跑仍 exit 0）。
- `.venv/Scripts/mypy`（strict，files=app）→ exit 0“Success: no issues found in 19 source files”（两次）。
- `.venv/Scripts/pytest -m "not integration" -v` → 首跑 exit 1：42 passed / 1 failed。失败为本轮新增测试 test_uuid_primary_keys_with_python_uuid4_default 的断言写法缺陷（`is uuid.uuid4` 身份比较；SQLAlchemy 对零参 callable 有包装，身份不成立），非实现缺陷；改为行为断言（is_callable + 调用产生 UUID + server_default is None）后复跑 exit 0：**43 passed, 3 deselected（integration）, 1 warning**（starlette httpx 弃用警告，P0 既有，非本轮引入）。
- 43 个通过 = T1.1 新增 33 + P0 离线回归 10（test_health 7 + test_providers 3）。
- `git diff --check` → exit 0（仅 autocrlf LF→CRLF 常规提示）；6 个未跟踪新文件以 `--no-index --check` 补查（结果见本轮报告）；`git status`：main ahead 2 未推送，变更集合 = M P1_LOG + ?? P1_T1_PLAN（既有）+ 6 个新文件。

NOT RUN（本轮明确未执行）：
- 3 个 integration 测试（test_db_integration.py）：T1.1 禁止连接数据库，未运行；test_alembic_upgrade_repeatable 的 head 断言例外仅 T1.3 起生效，本轮未修改。
- 未创建 validators.py（T1.2）、Repository（T1.5）、0002 迁移（T1.3）；未修改 migrations/env.py；未执行任何 Alembic 命令；未连接或修改任何数据库。
- 未安装/升级依赖；未 git add/commit/push；0001_baseline.py、MockProvider、test_providers.py、test_health.py、conftest.py、main.py、config.py、requirements.lock、前端全部未动。

状态：T1.1 完成，停止等待 ChatGPT 审查与下一步指示；未进入 T1.2。

## 15. P1-T1.2 — Domain Validators & State Transition Tables（2026-12-16，第十二轮）

依据：PO 正式 T1.2 授权（T1.1 架构审查已接受，无阻断问题；T1.1 保持已完成，不重新实施）。本轮仅 T1.2，不进入 T1.3。

执行前只读核验：HEAD `cebe8d4`、main ahead origin/main 2；工作区与 T1.1 完成后一致（M P1_LOG + ?? P1_T1_PLAN + T1.1 六个新文件），基线无漂移。

实际变更：
- 新增 apps/api/app/domain/jd/validators.py（计划 §7 清单内）：
  - verify_evidence：code point 半开区间逐字相等；拒绝空引用/负 start/end<=start/切片不一致；无 trim、无 Unicode 归一化、无 offset 自动修正、不改原文。
  - validate_requirement_consistency(requirement, raw_jd)：ADR-006 三条 BR-05 结构规则，三字段独立校验；返回固定顺序违规码 tuple（空=通过）；“有效 evidence”=通过 verify_evidence；合法组合 inferred 能力+required+explicit 必要性保留。
  - validate_capability_key：非空且 ≤150（对齐 VARCHAR(150)）；未添加任何大小写/空格/字符规范化。
  - find_duplicate_capability_keys：精确字符串比较，重复键按首次出现顺序返回。
  - content_hash：仅 raw_jd UTF-8 字节 SHA-256；无 trim/换行改写/归一化；metadata 不参与。
  - RUN_ALLOWED_TRANSITIONS / ANALYSIS_ALLOWED_TRANSITIONS（MappingProxyType 只读表）+ is_valid_run_transition / is_valid_analysis_transition 纯函数；未接线 Worker/Service/HTTP。
- 扩展 apps/api/tests/test_domain_validators.py：新增 T1.2 离线测试 55 个；T1.1 的 33 个测试函数全部原样保留（仅模块 docstring 更新与新增 imports）。
- 本记录追加。未修改 ORM/schemas/enums/既有 P0 测试/迁移/依赖/前端；未创建 Repository/0002/env.py 改动。

状态转换表推导（全部来自冻结设计，无猜测边）：
- Run（设计 §6.1/§6.3）：queued→running/cancelled；running→succeeded/failed/cancelled；succeeded/failed/cancelled 终态（failed 不回退，重试创建新 Run；终态拒绝取消）；无自转换；awaiting_review 为派生展示态不入表（ADR-003）。
- Analysis（设计 §6.2 规则 2/3/4/5）：draft→confirmed/superseded；confirmed→superseded；superseded 终态（过期报告不覆盖新版本）；无自转换；与 Run 状态机严格独立。

实际命令与结果（apps/api，.venv，Python 3.13.16）：
- `ruff check .` 首跑 exit 1（2× UP012：测试中字符串字面量 .encode("utf-8") 冗余显式参数）；改为 .encode()（默认即 UTF-8）后复跑 exit 0“All checks passed!”。
- `mypy`（strict，files=app）→ exit 0“Success: no issues found in 20 source files”（两次）。
- `pytest -m "not integration" -v` 首跑 exit 0：**98 passed, 3 deselected（integration）, 1 warning**（P0 既有 starlette 弃用警告）；UP012 修复后复跑 `-q` exit 0：98 passed。
- 98 = domain 88（T1.1 33 + T1.2 55）+ P0 离线回归 10（test_health 7 + test_providers 3）。
- 运行前自查修正一处中文样例手工偏移（5,11→7,13，引用前另有“熟悉”二字），在首次 pytest 前修复，不计为测试失败。
- `git diff --check` exit 0（仅 autocrlf 常规提示）；validators.py 与测试文件以 `--no-index --check` 补查无空白错误。

边界观察（提交 ChatGPT 审查，未自行更改设计）：
1. verify_evidence 按冻结字面规则 raw_jd[start:end]==quote 实现：end_offset 超出原文长度时 Python 切片截断后若仍等于 quote 则通过（有测试固化该字面行为）；start 超界因切片为空被拒。设计未另行规定 end≤len；实际 T3 后端由真实匹配计算 offset，不会构造此类输入。如需显式拒绝 end>len，请审查明确。
2. reasoning_summary“必填”实现为非 None 且非空字符串；纯空白字符串不拒（无 trim 规则），语义质量属 T3/人工审核。
3. BR-05“至少一条有效 evidence”为 requirement 级规则；对任何无效 evidence 的持久化拒绝在 T1.5 bundle 写入边界逐条组合 verify_evidence，两层语义均有测试覆盖。
4. capability_key 仅实现非空/长度/同报告去重；设计未冻结字符集/格式规则，未添加规范化。
5. 元数据规范化与去重判定矩阵（计划 §6 项 6）属 T1.5 create_revision 职责，不在 T1.2 授权清单，本轮未实现。

NOT RUN（明确未执行）：3 个 integration 测试（禁止连接数据库）；任何 Alembic 命令；未创建 0002、未修改 migrations/env.py、未创建 Repository；未安装/升级依赖；未 git add/commit/push；0001_baseline、MockProvider、test_providers、test_health、conftest、main.py、config.py、requirements.lock、前端未动。

状态：T1.2 完成，停止等待 ChatGPT 审查与 PO 下一步指示；未进入 T1.3。

## 16. P1-T1.2 审查修订 R2 — verify_evidence 越界拒绝（2026-12-16，第十三轮）

依据：ChatGPT P1-T1.2 Diff 审查结论——五项功能通过，Evidence Validator 一项必须修正（end_offset 越界不得依赖 Python 切片截断）；本轮仅执行指定修正与回归，不进入 T1.3。

实际修改：
- apps/api/app/domain/jd/validators.py：verify_evidence 新增 `if end_offset > len(raw_jd): return False`；合法区间明确为 0 <= start_offset < end_offset <= len(raw_jd)；docstring 同步（越界显式拒绝）。其余函数未动。
- apps/api/tests/test_domain_validators.py：原 test_evidence_end_beyond_length_follows_literal_slice_equality 改为 test_evidence_end_beyond_length_rejected（end>len 必须 False，含 end=len+1 用例）。边界测试保留：end==len 合法（test_evidence_boundary_offsets）、start<0 非法（test_evidence_rejects_negative_start）、end<=start 非法（参数化 3 例）。其他 T1.1/T1.2 测试逻辑零改动。
- EOF newline：修正前实测两文件末字节 93（']'）/41（')'），均缺换行；以 LF 补齐后末字节均为 10。
- §15 执行日期核实：get_current_time（Asia/Shanghai）→ 2026-12-16 星期三 00:11 UTC+8；T1.2 于 2026-12-16 凌晨执行，§15 所记日期正确，历史未改写。
- 修改前已将 R1 版本快照至仓库外 D:\Project\P1_T1_2_R1_snapshots\（供增量 diff 对照）。
- 本记录追加。

实际命令与结果（apps/api，.venv，Python 3.13.16）：
- `ruff check .` → exit 0“All checks passed!”。
- `mypy`（strict，files=app）→ exit 0“Success: no issues found in 20 source files”。
- `pytest -m "not integration" -v` → exit 0：**98 passed, 0 failed, 3 deselected（integration）, 1 warning**（P0 既有 starlette 弃用警告）；test_evidence_end_beyond_length_rejected PASSED。
- `git diff --check` exit 0（仅 autocrlf 常规提示）；两文件 `--no-index --check` 无空白错误。

未执行：未修改 ORM/Schemas/Enums/ADR/冻结设计文档；未创建 0002、未修改 env.py、未创建 Repository；未连接数据库、未执行 Alembic；未 git add/commit/push；未进入 T1.3。

状态：R2 修正完成，提交 ChatGPT 复审；T1.2 最终接受以 ChatGPT 审查确认为准。

## 17. P1-T1.3 — 0002 迁移与数据库目标守卫（2026-12-16，第十四轮）

依据：PO 连续授权 T1.3→T1.4→T1.5→T1.6a，无需逐子任务中间审批；最高优先级数据库安全守卫——全部 Alembic 仅 workbench_test，每次迁移前在实际执行迁移的同一连接上断言 current_database()。

前置：开工前 Docker Desktop 守护进程未运行、5432 不可达；Docker Desktop 实际位于 C:\Users\admin\AppData\Local\Programs\DockerDesktop\Docker Desktop.exe，Start-Process 启动后 acw-db（postgres:17-alpine）自动恢复 Up healthy。未连接开发库 workbench。

实际新增/修改：
- apps/api/migrations/versions/0002_jd_intelligence.py（新增）：revision="0002"、down_revision="0001"；七表按依赖序 jobs→job_revisions→runs→jd_analyses→requirements→requirement_evidence→idempotency_records；CHECK/UNIQUE 内联命名，PK/FK 不命名以与 ORM 的 PG 默认名一致；4 个部分唯一索引（postgresql_where）；downgrade 逆序先 drop 索引再 drop 表；枚举值为冻结字面量。0001_baseline.py 零改动。
- apps/api/migrations/env.py（修改）：target_metadata=Base.metadata（import entities 带 noqa: F401）；新增 config.attributes["connection"] 外部连接注入（标准 Alembic 共享连接模式），使守卫能在实际执行迁移的同一连接上断言；URL 解析顺序保持 P0。
- apps/api/tests/test_db_integration.py（修改，PO 已批准唯一例外）：仅 head 断言 "0001"→"0002"。
- apps/api/tests/test_migration_0002.py（新增）：可复用目标守卫（DatabaseTargetError、纯函数 check_database_target、assert_migration_target 在给定连接上 SELECT current_database()）+ run_guarded_alembic（开连接→同连接断言→注入 cfg→执行→conn.commit()）+ ensure_test_database（断言 TEST URL 库名==workbench_test 且≠dev，经 postgres 管理库按需建库，OperationalError 则 skip）+ _reset_public_schema + 4 个离线 fake-connection 守卫测试 + 6 个 integration 测试（空库 0001→0002、重复 upgrade、downgrade 往返、alembic current=0002、守卫不匹配时操作绝不执行、git diff --quiet HEAD 断言 0001 未改）。

踩坑：alembic current 输出捕获——redirect_stdout 与事后设 cfg.output_buffer 均无效（print_stdout 在 Config 初始化时绑定），单参 lambda 报 TypeError（printf 风格多参），最终 `cfg.print_stdout = lambda text, *args: buffer.write((str(text) % args if args else str(text)) + "\n")` 成功。

实际命令与结果（apps/api，.venv）：
- `pytest tests/test_migration_0002.py tests/test_db_integration.py -q` → exit 0：**13 passed**（迁移/守卫 10 + P0 集成 3）。
- `ruff check .` → exit 0。
- `mypy`（strict，files=app）→ exit 0（20 source files）。

未执行：未修改 0001/ORM/Schemas/Enums/ADR/冻结设计；未对开发库 workbench 执行迁移；未 git add/commit/push。

## 18. P1-T1.4 — Schema 内省与约束行为测试（2026-12-16，第十五轮）

实际新增：apps/api/tests/test_schema_constraints.py（17 个 integration 测试，仅 workbench_test，经守卫迁移）。
- 内省（7 项）：七表存在（除 alembic_version）；列类型/长度/可空性逐列对照 EXPECTED_COLUMNS；FK 全 RESTRICT；UNIQUE 约束名；索引齐全 + unique 标志；部分唯一索引谓词经 pg_indexes indexdef token 核对（queued/running、run_id IS NOT NULL、draft、confirmed、created_at DESC）；CHECK 约束名经 pg_constraint 核对（含 requirement_type_source，ADR-P1-006）。
- 约束行为（10 项，真实插入断言 IntegrityError）：重复 (job_id,version)；同 revision 第二个 queued/running Run 拒绝、succeeded 后新 queued 允许；第二个 draft/confirmed 拒绝、superseded 不受限；run_id 唯一且多 NULL 允许；(analysis_id,capability_key) 重复；非法枚举/负 version/非法 offset/响应码越界/负计数被 CHECK 拒绝。

漂移对照（辅助诊断，仓库外脚本 drift_check.py）：alembic compare_metadata(0002 实际 schema, Base.metadata) → **DIFF COUNT: 0**，手写迁移与 ORM 元数据完全一致。

实际命令与结果：`pytest tests/test_schema_constraints.py -q` → exit 0：**17 passed**；`ruff check .` → exit 0（修正 1 处未用导入 + 1 处超长行后）。

未执行：未修改 ORM/迁移/冻结设计；未连开发库；未 git add/commit/push。

## 19. P1-T1.5 — 五组 Repository 与集成测试（2026-12-16，第十六轮）

实际新增（app/repositories/，计划 §7 清单内）：
- __init__.py：共享领域异常 VersionConflictError / DuplicateVersionError / ActiveRunExistsError / DomainValidationError（携带稳定违规码）；UNSET 哨兵（_UnsetType，区分"未提供"与显式 null）；constraint_name(exc) 从 psycopg diag 取约束名。
- jobs.py：create_job / get_job / list_jobs(status?,limit,offset，created_at DESC,id 稳定排序) / lock_job_for_update / update_job_metadata（expected_updated_at 乐观并发，不匹配抛 VersionConflictError；UNSET 不动、None 显式清空）/ set_job_status。
- revisions.py：normalize_metadata_json（固定键 company/source_url/title 排序、紧凑分隔符、ensure_ascii=False、缺失显式 null、值原样不 trim）；revision_is_duplicate（content_hash 与规范化 metadata 双重一致才复用）；create_revision（锁 job 行→max(version)+1，双重去重，uq_job_revisions_job_version 冲突封装 DuplicateVersionError）；get_revision / get_latest_revision / list_revisions。
- analyses.py：lock_revision_for_update；create_analysis_bundle（写入前确定性校验：capability_key 有效性/同报告去重、BR-05 validate_requirement_consistency、逐条 verify_evidence；任一违规抛 DomainValidationError 且零写入；version 在 revision 行锁下分配；analysis+requirements+evidence 调用方事务内原子写入）；get_analysis / get_latest_analysis / list_analyses；supersede_draft / supersede_confirmed / confirm（无条件状态原语，T4 编排）。
- runs.py：create_run（uq_runs_active_per_revision 冲突封装 ActiveRunExistsError）；get_run / active_run_exists；update_run_status（started_at/finished_at/attempt_count/provider/model/prompt_version/checkpoint/error/usage 字段原语，UNSET/None 语义区分）；set_cancel_requested。不实现 Worker/SKIP LOCKED claim。
- idempotency.py：operation 常量（集合级 jobs:create；作用域 jobs.update / jobs.analyses.create / analyses.revisions.create / analyses.confirm / runs.retry / runs.cancel）+ normalize_operation（确定性命名，未知操作/缺 ID/jobs:create 带 ID 均拒绝）；get_record / insert_record（唯一冲突按设计直接上浮 IntegrityError）。

实际新增测试：apps/api/tests/test_repositories.py（16 个：离线 5 + integration 11）。离线：元数据规范化确定性、双重去重判定矩阵、operation 命名规则、UNSET 哨兵、DomainValidationError 码。集成：job CRUD/排序/归档恢复、元数据乐观并发（陈旧 expected 抛冲突、UNSET 不动、None 清空）、锁助手与缺失目标 LookupError、Revision 去重矩阵 + 历史元数据快照保留、FOR UPDATE 并发冒烟（双线程序列化得 version [2,3]）、bundle 原子写入与读回（含 inferred 能力+required+explicit 合法双来源组合）、校验失败零写入、中途失败整体回滚无孤儿、状态原语、Run 生命周期与单活跃规则、幂等插入/查询/唯一冲突。

关键缺陷与修复（真实调试）：首跑 TestRunsRepository 失败——create_run 在 begin_nested() 之前 session.add()，begin_nested() 触发 autoflush 把 INSERT 放到保存点之外执行，唯一冲突使外层事务整体失活（PendingRollbackError）。经最小复现（savepoint_repro.py/repro2/repro3，echo 观察）确认根因；正确模式为 add+flush 均置于 begin_nested() 块内。已同步修正 runs/revisions/analyses 三处；复现验证冲突后 is_active=True、后续操作正常。修复中一度误删 analyses.py 的 `for req in bundle.requirements:` 循环行，已读取核实并恢复。

实际命令与结果：`ruff check .` → exit 0；`mypy`（strict，files=app）→ exit 0（26 source files）；`pytest tests/test_repositories.py -q` → exit 0：**16 passed**。

未执行：未修改 ORM/Schemas/Enums/ADR/冻结设计/0001；未实现 Service/HTTP/Worker/Repository 之外的编排；未连开发库；未 git add/commit/push。

## 20. P1-T1.6a — 全量质量门与最终交付（2026-12-16，第十七轮）

实际命令与真实结果（apps/api，.venv，Python 3.13.16）：
- `ruff check .` → exit 0“All checks passed!”。
- `mypy`（strict，files=app）→ exit 0“Success: no issues found in 26 source files”。
- `pytest -v`（全量，含 integration，仅 workbench_test）→ exit 0：**144 passed, 0 failed, 1 warning**（P0 既有 starlette 弃用警告）。分文件：test_health 7 + test_providers 3 + test_db_integration 3（P0=13）+ test_domain_validators 88 + test_migration_0002 10 + test_schema_constraints 17 + test_repositories 16 = 144。
- P0 单独回归 `pytest tests/test_health.py tests/test_providers.py tests/test_db_integration.py -q` → exit 0：**13 passed**。
- 迁移可重复性：test_migration_0002 覆盖空库 upgrade、重复 upgrade 幂等、downgrade 往返、current=0002，全绿。
- 七表 Migration↔Schema 对照：compare_metadata DIFF COUNT 0（§18）+ test_schema_constraints 内省/约束行为 17 项全绿。

Git 基线核验：HEAD=cebe8d48dd5447a88b91a57680e25bf2ea3307b2；main ahead origin/main 2（未推送）；0001_baseline.py 未改（test_migration_0002 git 断言通过）。工作区未提交：M env.py / test_db_integration.py / P1_LOG.md；新增 domain/base.py、domain/jd/（5 文件）、repositories/（6 文件）、0002_jd_intelligence.py、test_domain_validators.py、test_migration_0002.py、test_schema_constraints.py、test_repositories.py；P1_T1_PLAN.md 保持未跟踪未修改。

未执行：未 git add/commit/push/reset/clean/stash/rebase；未对开发库 workbench 执行迁移（T1.6b 须单独授权）；未修改冻结设计/ADR/0001/P0 既有测试逻辑（仅已批准 head 断言例外）；未接真实 LLM/网络/新依赖。

状态：T1.3–T1.6a 连续实施完成，全量质量门全绿；一次性最终交付提交 ChatGPT 审查与 PO 验收。T1.6b（开发库 upgrade）未授权、未执行。

## 21. P1-T1.6a 最终审查修订 R2 — 两项阻断定向修复（2026-12-16，第十八轮）

依据：ChatGPT 完整工程 Diff 审查——整体通过、144 测试全绿，两项阻断必须定向修复；本轮仅修这两项，不扩大范围。修改前已将四文件快照至仓库外 D:\Project\P1_T1_6a_R1_snapshots\。

Issue 1 — Alembic 数据库目标守卫（apps/api/migrations/env.py）：
- 将目标检查放入统一在线迁移连接入口 _run_on_connection，注入路径与默认 engine_from_config 路径均在实际执行迁移的同一连接上执行 SELECT current_database()。
- 允许目标为冻结模块常量 ALLOWED_MIGRATION_DATABASE="workbench_test"，不从 config.attributes 或任何调用方 expected 读取——调用方无法将目标改为 workbench；不匹配立即抛 DatabaseTargetError，不执行迁移。保留 connection injection 与 TEST_DATABASE_URL 显式配置；未开放 T1.6b bypass。
- 新增测试（test_migration_0002.py::TestDefaultPathTargetGuard，3 个 integration）：默认路径 upgrade workbench_test 允许；默认路径指向 postgres 管理库被守卫拒绝且该库未被迁移（绝不连开发库）；注入 expected="workbench" 覆盖被忽略仍拒绝。既有 test_db_integration.py::test_alembic_upgrade_repeatable 走默认路径，现受 env.py 守卫保护，逻辑零改动。

Issue 2 — Jobs 乐观并发 / Identity Map（apps/api/app/repositories/jobs.py）：
- lock_job_for_update 的 SELECT FOR UPDATE 增加 .execution_options(populate_existing=True)，强制刷新 Session 已加载 Job，杜绝陈旧 updated_at 绕过 expected_updated_at 校验。保留 FOR UPDATE、expected_updated_at 比较、UNSET/None 语义。
- 新增测试（test_repositories.py::TestJobsRepository::test_optimistic_concurrency_stale_session_rejected，integration）：双独立 Session——A 读旧时间戳，B 修改并提交，A 用旧时间戳更新必抛 VersionConflictError，B 数据保留（终读 title=="T-B"）。

环境事件：本轮复跑时 Docker Desktop 守护进程一度停止、5432 不可达，全量 pytest 出现 40 skipped（集成跳过，未当作通过）；经 Start-Process 重启 Docker Desktop（C:\Users\admin\AppData\Local\Programs\DockerDesktop\Docker Desktop.exe）后 acw-db 恢复 Up healthy，再复跑全绿。

实际命令与真实结果（apps/api，.venv，Python 3.13.16）：
- `ruff check .` → exit 0“All checks passed!”。
- `mypy`（strict，files=app）→ exit 0“Success: no issues found in 26 source files”。
- `pytest -v`（全量含 integration，仅 workbench_test）→ exit 0：**148 passed, 0 failed, 1 warning**（144 + 默认路径守卫 3 + 双 Session 并发 1）。分文件：test_health 7 + test_providers 3 + test_db_integration 3（P0=13）+ test_domain_validators 88 + test_migration_0002 13 + test_schema_constraints 17 + test_repositories 17 = 148。新增 4 测试均 PASSED。
- P0 单独回归 `pytest tests/test_health.py tests/test_providers.py tests/test_db_integration.py -q` → exit 0：**13 passed**。
- 四修改文件 EOF 换行核验：末字节均为 10，无需补齐。

Git 基线核验：HEAD=cebe8d48dd5447a88b91a57680e25bf2ea3307b2；main ahead origin/main 2（未推送）；0001_baseline.py 未改（git diff --quiet exit 0）。工作区未提交：M env.py / test_db_integration.py / P1_LOG.md；新增 domain/、repositories/、0002、四个测试文件；P1_T1_PLAN.md 保持未跟踪未修改。增量 Diff（快照对照，4 文件）D:\Project\P1_T1_6a_R2_incremental.diff；完整 Diff D:\Project\P1_T1_3-6a_full.diff。

未执行：未修改 P1_DESIGN/ADR/0001/MockProvider/依赖；未连接或迁移 workbench 开发库；未 git add/commit/push；未进入 P1-T2。

状态：两项阻断修复完成，全量质量门全绿；提交 ChatGPT 最终复审。

## 22. P1-T1.6b — 开发库 workbench 迁移（PO 独立授权，2026-12-16，第十九轮）

依据：Product Owner 正式独立授权 T1.6b——对开发库 workbench 执行 Alembic upgrade head 至 0002；普通 Alembic 路径仍只允许 workbench_test；专用受控入口才允许 workbench；不开放 downgrade/stamp/reset/schema 重建；不含任何 Git 提交权限；不授权进入 P1-T2。

迁移前置检查（全部实测通过）：
- Git HEAD=cebe8d48dd5447a88b91a57680e25bf2ea3307b2；0001_baseline.py git diff --quiet exit 0（未改，空基线占位）；0002_jd_intelligence.py revision="0002"、down_revision="0001"。
- URL 来源 Settings：DATABASE_URL→workbench，TEST_DATABASE_URL→workbench_test，两库不同。
- 开发库只读连接实测：current_database()=workbench；alembic_version=['0001']（恰一行，符合预期）；public 表仅 ['alembic_version']（与 0001 空基线一致，无结构异常）。acw-db Up healthy。

实际代码变更（修改前快照至仓库外 D:\Project\P1_T1_6b_R0_snapshots\）：
- apps/api/migrations/env.py（修改）：新增冻结常量 T1_6B_TARGET_DATABASE="workbench"；_assert_migration_target/_run_on_connection 改为接收内部 allowed 常量（仅两个冻结值）。注入路径：仅当 config.attributes["t1_6b_upgrade_head"] is True（精确布尔）时目标切换为 workbench，否则仍 workbench_test；标记不携带库名、无法表达其他目标。默认 engine_from_config 路径完全忽略该标记，恒为 workbench_test。守卫仍在实际迁移连接上执行 SELECT current_database()，不匹配立即抛错。
- apps/api/migrations/t1_6b_upgrade_head.py（新增，唯一设置该标记的专用入口）：仅实现 upgrade head，无 CLI 参数、无 downgrade/stamp/reset；前置校验 URL/库名/版本恰为 ['0001']/public 表⊆{alembic_version}，任一不符立即停止；['0002'] 时报告 ALREADY COMPLETE 不重复迁移；注入同一连接执行迁移并 commit；同连接只读后置验证（库名/版本/七表）。
- apps/api/tests/test_migration_0002.py（新增 TestT1_6bGuardControl，3 个 integration，绝不连开发库）：标记+注入 workbench_test 连接被拒（目标已切 workbench）且未执行任何操作；标记在默认路径被忽略（postgres 仍被拒）；标记为字符串 "workbench" 时不生效（精确布尔才启用），普通 workbench_test 目标正常。

实际命令与真实结果（apps/api，.venv）：
- 入口实现后 workbench_test 全量：`ruff check .` exit 0；`mypy` exit 0（26 source files）；`pytest -q` exit 0 **151 passed**（148+3）。
- 正式迁移：`python migrations/t1_6b_upgrade_head.py` → exit 0。真实输出：迁移前 current_database()=workbench、alembic_version=['0001']、public 表=['alembic_version']；执行 alembic upgrade head（target=workbench, guarded）；迁移后 current_database()=workbench、alembic_version=['0002']、public 表=[alembic_version + 七张业务表]。**workbench 实际完成 0001→0002**。
- 幂等复跑 runner → exit 0，输出 ALREADY COMPLETE: workbench is at 0002; no migration executed（未重复迁移）。
- 开发库只读深度验证（仓库外脚本 t1_6b_verify.py，仅 SELECT/内省）→ exit 0：七表列类型/长度/可空性全对；FK 全 RESTRICT；UNIQUE 约束齐全；索引齐全+unique 标志正确；4 个部分唯一索引谓词正确（含 created_at DESC）；CHECK 齐全（含 ck_requirements_requirement_type_source）；requirements.requirement_type_source=varchar(20) NOT NULL；jd_analyses.schema_version=varchar(30) NOT NULL（值约束由 Pydantic Literal "1.1" 承担，与设计一致）；compare_metadata(workbench, ORM) **DIFF COUNT 0**。
- 迁移后最终回归：`pytest -q` exit 0 **151 passed**；P0 单独回归 exit 0 **13 passed**。自动化测试全程仅用 workbench_test，未在开发库运行任何清空 Schema 的 fixture。
- EOF 换行：env.py/test_migration_0002.py 末字节 10；t1_6b_upgrade_head.py 初写末字节 41，已补 LF 至 10。

未执行：未 DROP TABLE/DROP SCHEMA/清空业务数据；未修改 0001/0002 迁移内容；未 git add/commit/push/reset/clean/rebase；未开放 downgrade/stamp/reset；未进入 P1-T2。

遗留风险：T1.6b 专用入口以精确布尔标记+注入连接双条件启用，任何手工设置该标记的调用仍受 env.py 冻结常量与同连接 current_database() 断言约束，只能命中 workbench 且仅 upgrade head 语义由 runner 限定；后续如需收紧可改为一次性令牌（记录为可选加固，不在本轮范围）。

状态：T1.6b 完成，workbench=0002，全部验证通过；等待 ChatGPT 审查与 Product Owner 验收。
