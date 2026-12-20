# P3.0 — M4 后续延期治理事项清单（ADR-P3-011）

- 文档版本：v1.0
- 日期：2026-12-19
- 依据：`P3.0-GOV-FINAL-01 v1.1` §2.2 / §2.4 / §14；PO-02 正式决定；S5 `P3_0_ADR_P3_011_ARCHITECTURE_SCOPE_CLASSIFICATION.md`
- 状态：**DEFERRED / FUTURE M4 GOVERNANCE**；本清单不授权 M4 编码、不修改 ADR-P3-011 实质决策

## 1. 延期对象

- ADR-P3-011 — Published Blueprints and Task Packages Are Not Silently Overwritten
- 仓库状态：**Proposed / DEFERRED / NON-BLOCKING / Mandatory P3.0 Accepted Scope: Excluded**
- 原件（未改）：`docs/adr/ADR-P3-011-published-blueprints-task-packages-immutable.md`（`D060337CD1DEF32BC873AFA95CD12B58D23CEA0F462166ECC20C6618B041D557`）

## 2. 延期至未来 M4 治理的具体边界（待定义）

1. 已发布 Blueprint 与任务包的长期保留策略；
2. 受控删除（controlled deletion）的适用条件、审批与范围；
3. 个人数据清除（personal-data erasure）与已发布版本不可变/历史保留之间的边界；
4. 历史版本（lineage、superseded/archived）的保留与可追溯要求；
5. 导出副本、审计副本的生命周期；
6. 备份及其恢复流程中的残留与清除处理；
7. 与 D01/D04 引用关系的复核结果登记（外部 Impact Review v1.2 指出 D01 头部引用为上下文性、非规范性；正式治理复核见 S5 归档）；
8. 未来 M4 Blueprint/任务包表结构与 API 必须落实版本化、不可变与显式发布规则——但须在 M4 阶段另行设计与授权。

## 3. 当前效力与限制

- ADR-P3-011 不阻塞 P3.0 Design Freeze 的 ADR-P3-007～011 集成条件（F04）——其正式处置为 PO DEFER + 架构 NON-BLOCKING + P3.0 范围排除，而非 Accepted。
- 不删除 ADR-P3-011，不改其为 Accepted，不改变其原始决策正文。
- 本清单不授权 M4 编码、不授权 AO/DAO/表结构/API 变更、不授权任何 P3.1/P4 工作。
- 未来若要解除 DEFERRED，须按治理流程另行提出 ADR/设计变更并取得 PO 与 Architecture Owner 的正式决定。

## 4. 关联文件

- `docs/p3/P3_0_ADR_P3_011_ARCHITECTURE_SCOPE_CLASSIFICATION.md`
- `docs/p3/P3_0_PO_GOVERNANCE_DECISION_RECORD.md`
- `docs/p3/P3_0_ADR_ACCEPTANCE_REGISTER_v1.1.md`
- `docs/p3/P3_ADR_INDEX_v1.4.md`