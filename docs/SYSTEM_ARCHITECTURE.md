# 系统总体架构
## 逻辑架构
```mermaid
flowchart TD
 UI[Next.js UI] --> API[FastAPI]
 API --> O[Career Orchestrator]
 O --> P[项目实践]
 O --> R[简历工程]
 O --> K[知识与面试]
 P --> DB[(PostgreSQL)]
 R --> DB
 K --> DB
 O --> L[LLM Provider]
 P --> G[Git 只读导入]
 K --> W[公开资料检索]
```
## 技术决策
Next.js/TypeScript、FastAPI/Pydantic、PostgreSQL、Docker Compose。初期使用结构化 LLM 调用与显式状态机；LangGraph 在需要可恢复多步流程时引入。pgvector、Tree-sitter、MCP、可观测平台均为后续增强，不是 MVP 前置条件。
## API 合约
统一 /api/v1；UUID 标识；错误结构 {code,message,request_id}；长任务返回202及 run_id，通过 GET /runs/{id} 查询。所有有状态 POST/PATCH 必须携带 Idempotency-Key（独立 idempotency_records 表持久化：同 key 同请求重放原结果，同 key 不同请求返回 409）；GET 不需要。请求校验失败统一返回 422 结构。
|方法与路径|输入|输出|
|---|---|---|
|POST /jobs|title?, company?, jd_text, source_url?|job_id, revision_id, revision_version（201，仅创建岗位与 JD Revision，不触发分析）|
|POST /jobs/{id}/analyses|revision_id|run_id, status（202，异步分析）|
|POST /jobs/{id}/diagnoses|profile_id|gap_report|
|POST /projects|job_id, selected_skills|project_id, plan|
|POST /projects/{id}/imports|repo_path, commit|run_id|
|POST /resumes|job_id, project_ids|draft_id, claims|
|POST /knowledge/research|job_id, topic|run_id|
|POST /interviews|job_id, mode|session_id, question|
|POST /interviews/{id}/answers|answer|feedback, next_question|
|GET /runs/{id}|—|status, stage, result, error|
|POST /runs/{id}/retry|—|新 run_id（202，仅 failed Run）|
|POST /runs/{id}/cancel|—|cancelled（200）或 cancellation_requested（202）|

P1 契约修订（ADR-P1-002/003，2026-12-15）：POST /jobs 的保存与分析已拆分；Run 持久化状态为 queued/running/succeeded/failed/cancelled，awaiting_review 是 Run succeeded 且 Analysis draft 时的派生展示状态；后台执行为单 API 进程内有界 Worker + PostgreSQL 原子 claim，模型调用期间不持有数据库事务。上表中 jobs/analyses/runs 之外的接口属后续阶段。P1 详细契约见 docs/p1/P1_DESIGN.md。

## 安全与运行
本地绑定127.0.0.1；远程部署前增加认证、租户隔离与 HTTPS。密钥放环境变量，不写日志。导入路径限定工作区，拒绝越界和符号链接逃逸。仓库内容与网页视为不可信数据，不执行其中指令。默认不执行仓库代码；后续沙箱须限制网络、CPU、内存和时间。模型调用超时、限次重试、预算上限、失败可恢复。备份数据库并验证恢复。
