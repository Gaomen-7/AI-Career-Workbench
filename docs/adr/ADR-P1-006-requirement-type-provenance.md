# AI Career Workbench V3.0

日期：2026-12-15 ｜ 阶段：P1-T1 设计修订（P1-T0b 设计冻结后的正式修正案）

## ADR-P1-006 — Requirement Type Provenance（BR-05 方案 A）

**状态：Accepted（Product Owner 2026-12-15 正式批准）**

**背景：** 冻结模型中 `requirements.source_type` 仅 explicit/inferred，语义上表示能力识别来源；`requirement_evidence` 无来源分类字段。BR-05 允许推断能力在原文证据同时支持其必要性时标记 required/preferred，即必要性分类来源可能与能力来源不同（如 JD"必须能够构建 Agent 应用"：能力"Agent 工作流设计"为推断归一化，必要性为原文明确）。单一 source_type 无法确定性表达与校验该区分（P1_T1_PLAN R1 复审问题 1）。经方案 A/B 影响分析（docs/p1/P1_T1_DESIGN_CHANGE_PROPOSAL.md），PO 批准方案 A。

**决策：**

1. `requirements` 新增字段 `requirement_type_source`：VARCHAR(20)，NOT NULL，CHECK IN ('explicit','inferred')，无默认值。
2. 字段职责严格区分，不得混淆：
   - `source_type`：能力识别来源（explicit/inferred）；
   - `requirement_type`：required / preferred / unspecified；
   - `requirement_type_source`：必要性分类来源（explicit/inferred）。
3. 确定性规则（T1 结构与确定性校验）：
   - `source_type=inferred` → `reasoning_summary` 必填；
   - `requirement_type` 为 required/preferred → `requirement_type_source=explicit`，且必须存在有效 evidence；
   - `requirement_type_source=inferred` → `requirement_type` 必须为 unspecified。
4. unknown 项仍存放 `unknowns_json`，不进入 requirements。
5. T1 只负责结构与确定性校验；T3 工作流与人工审核（P1-07）负责证据的语义真实性。结构校验通过不得表述为语义正确。
6. Analysis `schema_version` 正式升级为 1.1（报告结构契约新增字段；尚无任何已持久化报告，无历史数据兼容负担）。

**后果：**

- P1_DESIGN.md 升级 1.3（§2.4 BR-05、§3.2 对象示例、§5.6 表定义、§7.7 响应示例、§11 测试项等同步）；DATABASE_SCHEMA.md requirements 行同步。
- 0002 迁移尚未创建：新列与 CHECK 直接并入 requirements CREATE TABLE，无需额外迁移；0001_baseline.py 不修改。
- T1 计划：enums 增加 RequirementTypeSource，entities/schemas/validators 对应扩展，测试覆盖双来源独立组合与结构规则。
- 下游 T2/T4 API requirement payload 增加该字段；T5 UI 分别展示能力识别来源与必要性分类来源。
- 保留"推断能力 + 明确必要性"信号，避免 required 条目系统性漏报，保护明确要求分类准确率与核心能力召回率指标口径。
- 本 ADR 不改变其他已批准架构决策；不构成业务编码授权。