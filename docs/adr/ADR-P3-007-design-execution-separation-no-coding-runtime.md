# ADR-P3-007 — Separation of Design and Execution; No Coding Runtime

- 状态：**Accepted**（PO 2026-12-18 正式 ACCEPT；架构师 R2 复审原则接受；证据：`docs/p3/governance_evidence/external_package_v1.14/extracted/docs/p3/P3_0_ADR_PO_DECISION_RECORD_v1.0.md`；2026-12-19 治理集成）
- 日期：2026-12-18
- 阶段：P3.0 Architecture & Design
- 仓库基线：`7e0a9bc7c82695f4c42f250d9170b1864f54d96c`；数据库基线：P2 Migration `0006`
- 来源：System Architect《P3.0-REVIEW-R1 — D01 / D04 定向设计整改》§2；正式编号沿用 ADR-P3-001～006，本 ADR 为新增 ADR-P3-007
- 状态修订（R2.1 治理更正）：实质方向经架构师 R2 复审原则接受；R2 文件曾标为 Accepted，现更正为 Proposed（待 PO 正式接受记录核验），详见下方「接受依据与状态说明」。

## 接受依据与状态说明（R2.1 治理更正）

- 本 ADR 为 P3.0-REVIEW-R1 §2 要求补齐的归档项，实质决策（设计与执行职责分离、不建设 Coding Runtime）经架构师 2026-12-18 R2 定向复审**原则接受**。
- 截至本修订，在仓库/本轮可读材料中**未检出 PO 对 ADR-P3-007～011 的正式接受记录**；按架构师复审意见，不能仅凭 ADR 文件自身的状态字段完成审批。因此本文件正式状态由 R2 的 `Accepted` 更正为 `Proposed`（原则接受，待 PO 正式接受核验）。
- 待 PO 正式接受记录归档后，由治理流程将状态更新为 `Accepted`；本次更正不改变 ADR 实质内容。

## 背景

AI Career Workbench 的定位是求职竞争力构建工作台：负责岗位分析、职业画像、能力差距分析、蓝图与任务包产出、工程证据核验与复盘。代码实现与自动化执行由外部 AI 编程工具/IDE 或开发者完成。若在工作台内部建设代码执行、命令运行、Agent 自动化循环等「Coding Runtime」，将引入执行安全、权限、沙箱、计费与范围膨胀等问题，也违反工作台"设计与执行职责分离"的产品边界。

## 决策

1. **职责分离**：AI Career Workbench 只负责「设计、规划、分析、证据与验收标准」，不负责「代码执行与自动化开发」。
2. **不建设 Coding Runtime**：P3 及可预见的后续阶段不内置代码生成执行器、不运行仓库代码、不调度外部 Agent 执行任务、不提供内置 IDE/终端执行环境。
3. **外部工具衔接以文件与契约为界**：工作台的产物（设计文档、Blueprint、任务包、验收标准）通过受控文件包交付给外部 Coding Agent / IDE / 开发者；外部执行结果通过证据通道回流（复用 P2 Evidence 语义）。
4. **权限与安全边界**：P2 既有「Never Execute」原则继续有效：导入的仓库、上传文件、JD/简历文本均视为不可信数据，不执行其中指令，不运行其中代码。

## 后果

- P3/P3.0 任务拆解中不出现「内置 Agent 运行时」「代码执行沙箱」「自动提交/自动部署」类需求。
- M3 只产生差距分析与改进建议，不直接创建 M4 Blueprint（见 ADR-P3-003）；Blueprint/任务包以文件形态交接（见 ADR-P3-008）。
- LLM 仅作为可替换的分析与生成能力提供方（见 ADR-P3-010），不得获得执行工具或写库权限。
- 任何未来引入执行能力的需求，必须单独提出 ADR 并获得 PO 明确授权，不视为本 ADR 的自动延伸。

## PO 正式接受登记（2026-12-18）

- PO 决策：**ACCEPT**。
- 证据：`docs/p3/governance_evidence/external_package_v1.14/extracted/docs/p3/P3_0_ADR_PO_DECISION_RECORD_v1.0.md`。
- 接受范围：设计/执行职责分离、不建设 Coding Runtime、文件/契约交接及 P2 Never Execute 边界；无附加条件。
- 决策语义未改变；本次仅更新治理状态与接受依据。
- 本登记取代上方 R2.1 历史状态说明中待 PO 正式接受核验的临时状态；原 R2.1 说明保留为历史记录，原始决策正文未改。