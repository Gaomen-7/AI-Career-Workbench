# AI Career Workbench V3.0

日期：2026-12-15 ｜ 阶段：P1-T0b — Architecture Decision & Design Freeze

## ADR-P1-005 — Testing and Acceptance

**状态：Accepted**

**背景：** P1 需要验证确定性工程可靠性与真实模型质量，二者不能混为一谈。

**决策：** CI PostgreSQL 不可达即失败；本地测试可按既有策略 skip。至少 20 条合成 JD 人工金标准。目标：证据精确有效率 100%、无证据明确要求率 0%、明确要求分类准确率至少 90%、核心能力召回率至少 85%。P1 分为 Mock Engineering Gate 与 Real-LLM Product Gate；后者须先选定并批准供应商。

**后果：** Mock 测试通过不等于真实模型质量通过；所有质量指标必须报告样本数、分母、模型版本和错误案例。