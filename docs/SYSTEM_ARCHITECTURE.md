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
统一 /api/v1；UUID 标识；错误结构 {code,message,request_id}；长任务返回202及 run_id，通过 GET /runs/{id} 查询。POST 支持 Idempotency-Key。
|方法与路径|输入|输出|
|---|---|---|
|POST /jobs|jd_text|job_id, requirements|
|POST /jobs/{id}/diagnoses|profile_id|gap_report|
|POST /projects|job_id, selected_skills|project_id, plan|
|POST /projects/{id}/imports|repo_path, commit|run_id|
|POST /resumes|job_id, project_ids|draft_id, claims|
|POST /knowledge/research|job_id, topic|run_id|
|POST /interviews|job_id, mode|session_id, question|
|POST /interviews/{id}/answers|answer|feedback, next_question|
|GET /runs/{id}|—|status, result, error|
## 安全与运行
本地绑定127.0.0.1；远程部署前增加认证、租户隔离与 HTTPS。密钥放环境变量，不写日志。导入路径限定工作区，拒绝越界和符号链接逃逸。仓库内容与网页视为不可信数据，不执行其中指令。默认不执行仓库代码；后续沙箱须限制网络、CPU、内存和时间。模型调用超时、限次重试、预算上限、失败可恢复。备份数据库并验证恢复。
