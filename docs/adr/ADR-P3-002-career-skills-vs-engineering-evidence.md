# ADR-P3-002 — Separate Career Skills from Engineering Evidence

- 状态：Accepted（Product Owner 已接受本次架构方向）
- 日期：2026-12-17
- 阶段：P3.0 Architecture & Design
- 仓库基线：`7e0a9bc7c82695f4c42f250d9170b1864f54d96c`；数据库基线：P2 Migration `0006`
- 来源：System Architect《AI Career Workbench — P3.0 架构决策与任务拆解》Part I

## 背景

个人职业能力与工程实践证据不是同一个概念。学历证明教育经历，课程证明学习经历，工作经历证明职业经历，Git Snapshot 证明某个 Commit 的仓库元数据，Project Audit 提供工程审查结果。这些不同性质的数据不能混入同一个 Engineering Evidence 模型。

## 决策

1. 建立独立的 Career Profile Skill 体系。
2. 候选实体：`skill_catalog`、`profile_skills`、`skill_assessments`、`career_skill_evidence`。
3. 语义分工：
   - **Profile Skill**：用户声明掌握的技能。
   - **Skill Assessment**：技能评价及评价依据。
   - **Career Skill Evidence**：支持技能判断的证据。
   - **Engineering Evidence**：继续由 P2 管理。
4. 允许建立 Career Skill 与 P2 Engineering Evidence 的关联，但不得复制工程证据内容或改变原有验证状态。

## 后果

必须区分：用户声明掌握；用户提供了相关材料；有工程实践记录；已经过系统验证。用户声明不等于实际能力证明。M1 的表结构与证据可信度模型由 P3.0-D01 细化；D01 不得新建与 P2 `engineering_evidence` 重叠的工程证据实体。