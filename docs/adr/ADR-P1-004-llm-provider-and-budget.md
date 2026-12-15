# AI Career Workbench V3.0

日期：2026-12-15 ｜ 阶段：P1-T0b — Architecture Decision & Design Freeze

## ADR-P1-004 — LLM Provider and Budget

**状态：Accepted**

**背景：** P0 Provider 抽象已存在，但 MockProvider 是 echo；真实供应商未选定。

**决策：** 明确区分两个 Provider：原 MockProvider（`mock`）保留 echo 行为及全部既有测试，不修改；新增 JDFixtureProvider（`jd_fixture`），提供确定性的 JD 业务分析结果。P1 JD Workflow 默认使用 JDFixtureProvider，建议配置名 `LLM_PROVIDER=jd_fixture`。LLMResponse 可选 usage；超时、Token 预算和调用次数通过 Settings 配置。P1 不允许真实 LLM、网络调用或付费 API。真实 Provider、SDK/HTTP 依赖和真实 JD 外发须 PO 另行批准。

**初始默认值：** 输入总预算 16,000 tokens（含 prompt/schema/JD）、输出 4,096 tokens、单次调用 30 秒、单 Run 90 秒、最多 3 次模型调用。供应商选定后验证 tokenizer 和上下文窗口；超限不得静默截断或 fallback 到 Mock。

**修订记录：** R1（2026-12-15）— 按审查意见明确 MockProvider 与 JDFixtureProvider 的区分、各自职责及 P1 默认 Provider 配置名 `jd_fixture`；其余已批准决策内容不变。