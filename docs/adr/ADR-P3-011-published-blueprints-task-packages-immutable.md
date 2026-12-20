# ADR-P3-011 — Published Blueprints and Task Packages Are Not Silently Overwritten

- 状态：**Proposed**（PO Disposition: **DEFERRED**；Architecture Classification: **NON-BLOCKING**；Mandatory P3.0 Accepted Scope: **Excluded**；Follow-up: **Future M4 Governance**；PO 2026-12-18 DEFER + PO-02 2026-12-19 CLOSED；证据：`docs/p3/P3_0_PO_GOVERNANCE_DECISION_RECORD.md`、`docs/p3/P3_0_ADR_P3_011_ARCHITECTURE_SCOPE_CLASSIFICATION.md`）
- 日期：2026-12-18
- 阶段：P3.0 Architecture & Design
- 仓库基线：`7e0a9bc7c82695f4c42f250d9170b1864f54d96c`；数据库基线：P2 Migration `0006`
- 来源：System Architect《P3.0-REVIEW-R1 — D01 / D04 定向设计整改》§2；新增 ADR-P3-011
- 状态修订（R2.1 治理更正）：实质方向经架构师 R2 复审原则接受；R2 文件曾标为 Accepted，现更正为 Proposed（待 PO 正式接受记录核验），详见下方「接受依据与状态说明」。

## 接受依据与状态说明（R2.1 治理更正）

- 本 ADR 为 P3.0-REVIEW-R1 §2 要求补齐的归档项，实质决策（已发布 Blueprint 和任务包不可静默覆盖）经架构师 2026-12-18 R2 定向复审**原则接受**。
- 截至本修订，未检出 PO 对 ADR-P3-007～011 的正式接受记录；按架构师复审意见，不能仅凭文件状态完成审批，故正式状态由 `Accepted` 更正为 `Proposed`（原则接受，待 PO 正式接受核验）。
- 待 PO 正式接受记录归档后由治理流程更新为 `Accepted`；实质内容不变。

## 背景

Blueprint 与任务包一旦发布并交给外部 Agent/开发者执行（ADR-P3-008），就成为外部工作的输入依据。如果已发布内容被静默覆盖，将导致执行结果无法追溯、验收标准漂移、历史交付包与当前版本不一致。

## 决策

1. **发布即冻结**：已发布（published）的 Blueprint 及其任务包内容不可原地修改、不可静默覆盖、不可物理删除。
2. **变更即新版本**：任何修改（范围、任务、验收标准、引用快照、措辞）必须生成新版本，记录版本号、父版本（lineage）、变更摘要、创建/发布时间与内容指纹（或 SHA-256），并保留所有历史版本。
3. **显式发布动作**：草稿可编辑但每次保存/导出按新草稿版本处理（与 P1/P2 版本化原则一致）；从草稿到已发布须由用户显式确认，确认后不可回退覆盖。
4. **历史可追溯**：引用已发布 Blueprint/任务包的分析、交付包与验收记录必须固定到具体版本 ID（与内容指纹），后续新版本不改变旧引用指向。
5. **外部复用与校验**：导出文件包必须携带版本标识、来源 commit/基线、内容 SHA-256 与生成时间（ADR-P3-008）；系统不得在未生成新版本的情况下改写已发布导出物。
6. **状态与保留**：版本状态至少区分 draft / published / superseded（或 archived），旧版本保留供审计与复盘，不静默清理。

## 后果

- 已发布内容与外部执行结果之间的映射永久可查；验收与复盘不会因文档被改写而失真。
- 存储成本与版本数量增长可接受；不采用"覆盖式编辑"的简化方案。
- 后续 M4 Blueprint/任务包的表结构与 API 设计必须落实本 ADR 的版本化、不可变与显式发布规则；本 ADR 不构成 M4 编码授权。

## 治理状态登记（2026-12-19）

- Status：**Proposed**（不变，不改为 Accepted，不删除）。
- PO Disposition：**DEFERRED**（PO Decision Record v1.0，2026-12-18；PO-02 CLOSED，2026-12-19）。
- Architecture Classification：**NON-BLOCKING / FUTURE M4**（S5 正式分类）。
- Mandatory P3.0 Accepted Scope：**Excluded**（PO-02 正式决定）。
- Follow-up：Future M4 Governance；延期边界见 `docs/p3/P3_0_M4_DEFERRED_GOVERNANCE_ITEMS.md`。
- 证据：`docs/p3/P3_0_PO_GOVERNANCE_DECISION_RECORD.md`；`docs/p3/P3_0_ADR_P3_011_ARCHITECTURE_SCOPE_CLASSIFICATION.md`；外部归档原 PO 决定 `docs/p3/governance_evidence/external_package_v1.14/extracted/docs/p3/P3_0_ADR_PO_DECISION_RECORD_v1.0.md`。
- 上述登记取代 R2.1 历史状态说明中待 PO 核验的临时状态；原说明保留为历史记录，原始实质决策内容未改。不授权 M4 编码。