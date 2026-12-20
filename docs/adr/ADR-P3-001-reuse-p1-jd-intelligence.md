# ADR-P3-001 — Reuse P1 JD Intelligence Domain

- 状态：Accepted（Product Owner 已接受本次架构方向）
- 日期：2026-12-17
- 阶段：P3.0 Architecture & Design
- 仓库基线：`7e0a9bc7c82695f4c42f250d9170b1864f54d96c`；数据库基线：P2 Migration `0006`
- 来源：System Architect《AI Career Workbench — P3.0 架构决策与任务拆解》Part I

## 背景

P1 已实现 JD Intelligence 核心领域，包括 `jobs`、`job_revisions`、`runs`、`jd_analyses`、`requirements`、`requirement_evidence`、`idempotency_records`，覆盖 JD 原文版本、岗位要求提取、能力分类、要求重要性、证据引用及分析版本管理。P3 不重新建立岗位解析体系。

## 决策

1. M2 直接复用 P1 JD Intelligence。不重复创建 Job、Requirement、JD Analysis 等实体，不改变 P1 已冻结的领域语义。
2. 新增 JD Requirement 与 Skill Catalog 的关联能力；关联关系优先采用独立映射实体。
3. 候选映射实体：`jd_requirement_skill_mappings`。
4. 映射应支持：一个 Requirement 对应多个 Skill；一个 Skill 对应多个 Requirement；映射来源和依据；映射置信度；Taxonomy Version；人工审核状态。

## 后果

- P1 继续作为 JD 领域的唯一事实来源。
- M2 的主要工作是建立 JD Requirement 与个人技能体系之间的连接，而不是重新解析 JD。
- 映射实体、字段与审核规则由 P3.0-D02 细化并提交架构师审查；本 ADR 不构成编码授权。