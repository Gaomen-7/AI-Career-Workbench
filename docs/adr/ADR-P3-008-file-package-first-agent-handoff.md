# ADR-P3-008 — File-Package-First Handoff to External Agents

- 状态：**Accepted**（PO 2026-12-18 正式 ACCEPT；架构师 R2 复审原则接受；证据：`docs/p3/governance_evidence/external_package_v1.14/extracted/docs/p3/P3_0_ADR_PO_DECISION_RECORD_v1.0.md`；2026-12-19 治理集成）
- 日期：2026-12-18
- 阶段：P3.0 Architecture & Design
- 仓库基线：`7e0a9bc7c82695f4c42f250d9170b1864f54d96c`；数据库基线：P2 Migration `0006`
- 来源：System Architect《P3.0-REVIEW-R1 — D01 / D04 定向设计整改》§2；新增 ADR-P3-008
- 状态修订（R2.1 治理更正）：实质方向经架构师 R2 复审原则接受；R2 文件曾标为 Accepted，现更正为 Proposed（待 PO 正式接受记录核验），详见下方「接受依据与状态说明」。

## 接受依据与状态说明（R2.1 治理更正）

- 本 ADR 为 P3.0-REVIEW-R1 §2 要求补齐的归档项，实质决策（文件包优先的外部 Agent 交接）经架构师 2026-12-18 R2 定向复审**原则接受**。
- 截至本修订，在仓库/本轮可读材料中**未检出 PO 对 ADR-P3-007～011 的正式接受记录**；按架构师复审意见，不能仅凭状态字段完成审批，故正式状态由 `Accepted` 更正为 `Proposed`（原则接受，待 PO 正式接受核验）。
- 待 PO 正式接受记录归档后由治理流程更新为 `Accepted`；实质内容不变。

## 背景

工作台不建设 Coding Runtime（ADR-P3-007）；但产出的设计、蓝图与任务需要交给外部 Coding Agent（如 ChatGPT、Claude、其他 AI IDE/CLI）或开发者执行。不同外部工具的接口、上下文与权限差异大，难以也不应通过在线 API 深度耦合。

## 决策

1. **文件包优先**：面向外部 Agent 的交接一律以自包含、可校验的**文件包**为主要载体（如 Markdown 文档、结构化清单、zip 归档及其 SHA-256 校验文件）。
2. **交接包内容最小充分**：文件包应包含：目标与范围、冻结契约引用与版本、任务清单/验收标准、明确的禁止事项、输入快照标识（如 commit SHA / 修订版本）与校验值（SHA-256）。
3. **仓库之外生成、不污染工作区**：导出包默认输出到仓库工作区之外或在受控导出目录，不修改 Git 历史、不改动已跟踪文件；不包含 `.env`、密钥、数据库备份或个人敏感资料（导出前必须做敏感信息检查）。
4. **单向交接、证据回流**：外部 Agent 的产出通过提交/文件/证据记录回流，由 P2 Evidence 通道按既有 `source_type` 与 `verification_status` 语义登记；工作台不直接信任外部 Agent 的自述为系统验证结果（遵守 ADR-P3-006）。
5. **P3.0 不新增在线 Agent 集成/远端调度端点**；如未来需要，需另行 ADR 与安全评审。

## 后果

- 每个 P3 任务包/Blueprint 交付物应具备版本标识、生成来源（commit/基线）、校验和与不可变历史（见 ADR-P3-011）。
- 交接文档里的用户可见语言按 ADR-P3-004 统一为简体中文；技术标识（commit SHA、路径、字段名、代码）保留原文。
- 导出流程中的敏感信息过滤与人工核验为发布前必做步骤；不得将数据库 dump 等按更高安全等级保管的内容作为公开附件。

## PO 正式接受登记（2026-12-18）

- PO 决策：**ACCEPT**。
- 证据：`docs/p3/governance_evidence/external_package_v1.14/extracted/docs/p3/P3_0_ADR_PO_DECISION_RECORD_v1.0.md`。
- 接受范围：文件包优先、最小充分交接、敏感信息过滤、单向交接及证据回流；无附加条件。
- 决策语义未改变；本次仅更新治理状态与接受依据。
- 本登记取代上方 R2.1 历史状态说明中待 PO 正式接受核验的临时状态；原 R2.1 说明保留为历史记录，原始决策正文未改。