# ADR-P3-010 — Replaceable LLM Provider

- 状态：**Accepted**（PO 2026-12-18 正式 ACCEPT；架构师 R2 复审原则接受；证据：`docs/p3/governance_evidence/external_package_v1.14/extracted/docs/p3/P3_0_ADR_PO_DECISION_RECORD_v1.0.md`；2026-12-19 治理集成）
- 日期：2026-12-18
- 阶段：P3.0 Architecture & Design
- 仓库基线：`7e0a9bc7c82695f4c42f250d9170b1864f54d96c`；数据库基线：P2 Migration `0006`
- 来源：System Architect《P3.0-REVIEW-R1 — D01 / D04 定向设计整改》§2；新增 ADR-P3-010
- 状态修订（R2.1 治理更正）：实质方向经架构师 R2 复审原则接受；R2 文件曾标为 Accepted，现更正为 Proposed（待 PO 正式接受记录核验），详见下方「接受依据与状态说明」。

## 接受依据与状态说明（R2.1 治理更正）

- 本 ADR 为 P3.0-REVIEW-R1 §2 要求补齐的归档项，实质决策（可替换 LLM Provider）经架构师 2026-12-18 R2 定向复审**原则接受**。
- 截至本修订，未检出 PO 对 ADR-P3-007～011 的正式接受记录；按架构师复审意见，不能仅凭文件状态完成审批，故正式状态由 `Accepted` 更正为 `Proposed`（原则接受，待 PO 正式接受核验）。
- 待 PO 正式接受记录归档后由治理流程更新为 `Accepted`；实质内容不变。

## 背景

P3 及后续涉及 LLM 辅助的场景（如 JD 解析的后续扩展、建议生成等）不得绑定单一模型供应商。P1 已建立 Provider 抽象与确定性 Mock/Fixture 基线；P2 的 Audit 在 V1.0 固定 `fixture`，真实 LLM 需另行 ADR。为保证可替换性、可测试性、可审计性与隐私控制，需要冻结 Provider 隔离原则。

## 决策

1. **Provider 抽象隔离**：所有 LLM 调用必须经统一 Provider 接口（`app/providers/` 既有抽象），业务 Service/Workflow 不直接依赖任何厂商 SDK 或 HTTP 细节；模型名、提示词版本、参数、usage 与结果元数据按既有 Run/审计契约记录，输入与输出可追溯。
2. **可替换与可关闭**：供应商、模型、超时、限次、预算与开关均通过配置/环境变量选择；必须保留确定性离线基线（Mock/Fixture），无真实凭据时系统功能可降级但不得崩溃或伪造模型结果；真实 LLM 必须显式配置启用。
3. **不锁定供应方**：禁止在业务逻辑、数据库结构或 API 契约中硬编码厂商名称/模型 ID；提供商特定字段仅存在于 Provider 适配器与运行元数据（`provider/model` 等既有字段）。
4. **密钥与安全**：密钥仅存环境变量/本地未提交配置，不写入代码、数据库、日志或响应；外部模型输入按不可信数据处理，提示注入防护、输出结构校验与限额继续生效。
5. **确定性优先**：能用确定性规则/校验完成的能力不引入 LLM；引入 LLM 的结论属于建议/辅助，不得替代确定性校验，不得自动升级证据验证状态或能力证明（ADR-P3-003、ADR-P3-006）。P3.0 设计阶段不接入真实 LLM；后续接入须按阶段单独授权并做安全/隐私评审。

## 后果

- 更换供应商只需新增/配置 Provider 实现，不改数据模型与业务语义；测试继续以确定性 Provider/Fixture 为基线。
- 任何依赖具体厂商专有能力的优化必须作为可选增强并提供回退，不得成为核心路径前置条件。
- 未来真实 LLM 的引入仍受 P2 已冻结约束（`project_audits.provider_name='fixture'`）限制，需另行 ADR 修订，不在本 ADR 中授权。

## PO 正式接受登记（2026-12-18）

- PO 决策：**ACCEPT**。
- 证据：`docs/p3/governance_evidence/external_package_v1.14/extracted/docs/p3/P3_0_ADR_PO_DECISION_RECORD_v1.0.md`。
- 接受范围：Provider 抽象、可替换/可关闭、确定性 Mock/Fixture 基线、密钥安全及确定性优先；不授权 P3.0 接入真实 LLM，不放宽 M2/M3 确定性约束，不解除 P2 `project_audits.provider_name='fixture'` 约束；无附加条件。
- 决策语义未改变；本次仅更新治理状态与接受依据。
- 本登记取代上方 R2.1 历史状态说明中待 PO 正式接受核验的临时状态；原 R2.1 说明保留为历史记录，原始决策正文未改。