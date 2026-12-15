# AI Career Workbench V3.0

日期：2026-12-15 ｜ 阶段：P1-T0b — Architecture Decision & Design Freeze

## ADR-P1-003 — Idempotency, Worker and State Machines

**状态：Accepted**

**背景：** 仅在 runs 表保存幂等键无法覆盖岗位创建、修改、确认等 mutation；原 Run/Analysis 状态语义容易耦合。

**决策：** 使用独立 idempotency_records，唯一约束 operation + idempotency_key；有状态 POST/PATCH 必须提供 Idempotency-Key。采用单进程、有界后台 Worker，PostgreSQL 原子 claim；模型调用期间不持有事务。Run 状态 queued/running/succeeded/failed/cancelled；Analysis 状态 draft/confirmed/superseded。awaiting_review 是 Run 成功且 Analysis 为 draft 时的派生展示状态，不是 Run 持久化状态。

**后果：** 重复请求安全重放；失败重试创建新 Run；用户审核不延长 Worker 任务生命周期；P1 只支持单 API 进程 MVP。