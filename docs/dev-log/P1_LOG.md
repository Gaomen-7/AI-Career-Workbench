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