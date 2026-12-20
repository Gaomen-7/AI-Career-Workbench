# ADR-P3-003 — Versioned and Reproducible Gap Analysis

- 状态：Accepted（Product Owner 已接受本次架构方向）
- 日期：2026-12-17
- 阶段：P3.0 Architecture & Design
- 仓库基线：`7e0a9bc7c82695f4c42f250d9170b1864f54d96c`；数据库基线：P2 Migration `0006`
- 来源：System Architect《AI Career Workbench — P3.0 架构决策与任务拆解》Part I

## 背景

能力差距分析依赖三个主要输入：当前职业画像、目标岗位 JD、JD Analysis 结果。若输入变化后直接覆盖旧分析，将无法解释历史建议为何产生。

## 决策

1. M3 的 Gap Analysis 采用版本化分析快照。
2. 候选实体：`gap_analyses`、`gap_analysis_items`、`gap_recommendations`。
3. 每次分析必须记录：`career_profile_revision_id`、`job_revision_id`、`jd_analysis_id`、`version`、`status`、`input_fingerprint`、`created_at`、`confirmed_at`。
4. 规则：
   - 已确认分析不可原地修改。
   - 输入变化后生成新分析版本。
   - 保留历史分析。
   - 区分技能不足、证据不足和信息未知。
   - 未确认的 JD Analysis 只能用于临时预览，不能作为正式分析依据。
   - 分析结论必须能够追溯至输入和对应证据。

## 后果

Gap Analysis 必须可重复解释、可审查、可追溯。AI 推荐不能替代确定性校验，也不能把未知技能自动认定为零能力。M1 的画像修订必须提供不可变修订与内容指纹，以支撑本 ADR；D03 不得直接创建 M4 Project Blueprint。本 ADR 不构成编码授权。