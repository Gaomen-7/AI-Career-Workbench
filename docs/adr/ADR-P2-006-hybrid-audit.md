# ADR-P2-006 --- Hybrid Project Audit with Fixture Provider

-   状态：Proposed
-   日期：2026-12-16
-   决策者：Product Owner（待最终接受）

## 背景

PO 选择 Hybrid Project Audit，但明确选择 Fixture
Provider。必须准确界定首版能力，避免将确定性整理描述为真实 LLM 审计。

## 决策

P2 V1.0 的 Hybrid 是： 1. 系统收集和关联工程证据； 2. Fixture/Rule
Provider 根据结构化输入确定性生成 Audit 草稿； 3. 用户审阅、修订、确认。

不调用真实 LLM，不访问外部模型 API，不发生付费调用。Provider
与模板带版本。相同规范化输入和 Provider
版本必须产生确定性输出。证据不足时输出缺失项，不得补造事实。

## 后果

P2 首版具备可测试、可审计的规则化 Audit 流程，但不具备真实生成式 AI
总结能力。未来真实 LLM 接入必须另行决策、风险评估和授权。

## 验收

Fixture Provider 离线、确定性、无网络；每项结论关联 Evidence
或明确标记未验证；用户确认与系统验证含义分离。"
