# ADR-P3-006 — Preserve P2 Evidence Trust Model

- 状态：Accepted（Product Owner 已接受本次架构方向）
- 日期：2026-12-17
- 阶段：P3.0 Architecture & Design
- 仓库基线：`7e0a9bc7c82695f4c42f250d9170b1864f54d96c`；数据库基线：P2 Migration `0006`
- 来源：System Architect《AI Career Workbench — P3.0 架构决策与任务拆解》Part I

## 背景

P2 已建立工程证据来源、验证状态、Audit 和 Contribution 声明体系。其核心原则是：用户声明、Agent 报告、Git 元数据和系统验证结果必须保持语义区分。

## 决策

1. P3 不改变 P2 Engineering Evidence 的来源定义。
2. P3 不改变 P2 Verification Status 的含义。
3. 不将用户声明自动升级为系统验证。
4. 不修改既有 Audit 和 Contribution 的历史语义。
5. P3 新增实体通过关联关系复用 P2 证据。
6. P1/P2 历史迁移不得修改。

## 后果

P3 扩展职业能力分析，但不削弱 P2 的工程证据可信度。M1 的 Career Skill Evidence 只保存对 P2 实体（如 `engineering_evidence`、`project_contributions`）的引用与自身说明，不复制内容、不缓存或改写验证状态；可信度在读取与分析时按引用对象的当前状态派生。本 ADR 不构成编码授权。