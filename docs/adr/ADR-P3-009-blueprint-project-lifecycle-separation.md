# ADR-P3-009 — Blueprint 与 P2 Project 生命周期分离

- 状态：**Accepted**（PO 2026-12-18 正式 ACCEPT；架构师 R2 复审原则接受；证据：`docs/p3/governance_evidence/external_package_v1.14/extracted/docs/p3/P3_0_ADR_PO_DECISION_RECORD_v1.0.md`；2026-12-19 治理集成）
- 日期：2026-12-18
- 阶段：P3.0 Architecture & Design
- 仓库基线：`7e0a9bc7c82695f4c42f250d9170b1864f54d96c`；数据库基线：P2 Migration `0006`
- 来源：System Architect《P3.0-REVIEW-R1 — D01 / D04 定向设计整改》§2；新增 ADR-P3-009
- 状态修订（R2.1 治理更正）：实质方向经架构师 R2 复审原则接受；R2 文件曾标为 Accepted，现更正为 Proposed（待 PO 正式接受记录核验），详见下方「接受依据与状态说明」。

## 接受依据与状态说明（R2.1 治理更正）

- 本 ADR 为 P3.0-REVIEW-R1 §2 要求补齐的归档项，实质决策（Blueprint 与 P2 Project 生命周期分离）经架构师 2026-12-18 R2 定向复审**原则接受**。
- 截至本修订，未检出 PO 对 ADR-P3-007～011 的正式接受记录；按架构师复审意见，不能仅凭文件状态完成审批，故正式状态由 `Accepted` 更正为 `Proposed`（原则接受，待 PO 正式接受核验）。
- 待 PO 正式接受记录归档后由治理流程更新为 `Accepted`；实质内容不变。

## 背景

后续 M4 Blueprint（专项项目蓝图/设计方案与任务包）面向"应该做什么项目来补齐能力差距"，而 P2 `projects` 记录的是"已经发生并被跟踪的工程实践项目"（仓库关联、快照、工程证据、审计、贡献声明）。两者生命周期与语义不同：Blueprint 是规划/设计产物，P2 Project 是实践与证据容器。若混为一体，会导致未执行的设计污染真实工程档案，或规划文档被错误计入已验证证据。

## 决策

1. **概念分离**：Blueprint（及其任务包）与 P2 `projects` 是两个独立实体/聚合，不共享生命周期状态机，不混用同一张表。
2. **P2 生命周期保持权威**：P2 `projects` 的 `active / archived`、仓库 link/unlink、快照、证据、审计、贡献声明规则保持冻结不变；`projects` 不因 Blueprint 的创建、确认、发布或废弃而自动改变状态。
3. **不自动落地为 Project**：Blueprint 及其任务包不自动创建 P2 Project；是否/何时创建对应的 P2 实践项目必须由用户显式操作（未来任务另行定义授权接口），创建后仅可通过引用/关联追溯对应 Blueprint 版本，不复制 Blueprint 内容作为工程证据。
4. **不互为证据**：Blueprint 与任务包不构成 P2 `engineering_evidence`；外部实现完成后的事实证据仍按 P2 来源与验证语义登记（ADR-P3-006）。
5. **版本与复用**：Blueprint 引用能力差距分析（M3）与画像修订/岗位修订的版本标识；M3 不直接创建 Blueprint（ADR-P3-003）。

## 后果

- M3 `gap_analyses` 与未来 M4 Blueprint 之间只保留追溯引用，不产生级联生命周期联动。
- P2 已验收的 Project/Dossier/Archived 门控不受 P3/P4 规划实体影响。
- 若未来需要"从 Blueprint 一键创建 Project"，属于新增显式动作，需定义幂等、关联与归档门控，并经架构师审查，不改变本 ADR 的分离原则。

## PO 正式接受登记（2026-12-18）

- PO 决策：**ACCEPT**。
- 证据：`docs/p3/governance_evidence/external_package_v1.14/extracted/docs/p3/P3_0_ADR_PO_DECISION_RECORD_v1.0.md`。
- 接受范围：Blueprint 与 P2 Project 的实体、生命周期、证据及显式关联边界；无附加条件。
- 决策语义未改变；本次仅更新治理状态与接受依据。
- 本登记取代上方 R2.1 历史状态说明中待 PO 正式接受核验的临时状态；原 R2.1 说明保留为历史记录，原始决策正文未改。