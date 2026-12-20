# P3.0 ADR 索引（正式编号与提案编号对应表）

- 文档版本：1.7（纳入 D01/D04 R2.3 完整源文件；更正其状态为待架构复审；记录 ADR-P3-011 非阻塞技术建议；保留 v1.3～v1.6）
- 日期：2026-12-18
- 维护依据：System Architect《P3.0-REVIEW-R1》§2「ADR 归档补齐」；《P3.0 Architecture Review — R2 定向复审》§四、§六（补充 P3_ADR_INDEX 与 ADR 接受依据）
- 仓库基线：`7e0a9bc7c82695f4c42f250d9170b1864f54d96c`；数据库基线：P2 Migration `0006`
- 归档目录：`docs/adr/`
- 约束：保留 ADR-P3-001～006 现有正式编号；新增 ADR-P3-007～012；**不丢失已经批准的历史架构决策**；已归档 ADR 编号与文件不改名、不重排。P1/P2 既有 ADR（ADR-P1-001～007、ADR-P2-001～008）继续有效，不在本表范围。

## 1. 正式编号总表（ADR-P3-001 ～ ADR-P3-012）

| 正式编号 | 提案/来源编号 | 文件 | 标题 | 状态 | 来源 / 备注 |
|---|---|---|---|---|---|
| ADR-P3-001 | ADR-P3-001（原提案编号保持不变） | `docs/adr/ADR-P3-001-reuse-p1-jd-intelligence.md` | Reuse P1 JD Intelligence Domain | Accepted | System Architect《P3.0 架构决策与任务拆解》Part I；PO 2026-12-17 接受方向；R2 归档补齐未改编号 |
| ADR-P3-002 | ADR-P3-002 | `docs/adr/ADR-P3-002-career-skills-vs-engineering-evidence.md` | Separate Career Skills from Engineering Evidence | Accepted | 同上 |
| ADR-P3-003 | ADR-P3-003 | `docs/adr/ADR-P3-003-versioned-gap-analysis.md` | Versioned and Reproducible Gap Analysis | Accepted | 同上 |
| ADR-P3-004 | ADR-P3-004 | `docs/adr/ADR-P3-004-simplified-chinese-default.md` | Simplified Chinese as Default UI Language | Accepted | 同上 |
| ADR-P3-005 | ADR-P3-005 | `docs/adr/ADR-P3-005-single-user-authentication-deferred.md` | Single-user Scope and Authentication Deferred | Accepted | 同上 |
| ADR-P3-006 | ADR-P3-006 | `docs/adr/ADR-P3-006-preserve-p2-evidence-trust-model.md` | Preserve P2 Evidence Trust Model | Accepted | 同上 |
| ADR-P3-007 | 提案「ADR-P3-007：设计与执行职责分离，不建设 Coding Runtime」→ 正式 ADR-P3-007 | `docs/adr/ADR-P3-007-design-execution-separation-no-coding-runtime.md` | Separation of Design and Execution; No Coding Runtime | **Accepted** | 架构师 R2 原则接受；PO 2026-12-18 正式 ACCEPT；见 `P3_0_ADR_PO_DECISION_RECORD_v1.0.md` |
| ADR-P3-008 | 提案「ADR-P3-008：文件包优先的外部 Agent 交接」→ 正式 ADR-P3-008 | `docs/adr/ADR-P3-008-file-package-first-agent-handoff.md` | File-Package-First Handoff to External Agents | **Accepted** | 架构师 R2 原则接受；PO 2026-12-18 正式 ACCEPT；同上 |
| ADR-P3-009 | 提案「ADR-P3-009：Blueprint 与 P2 Project 生命周期分离」→ 正式 ADR-P3-009 | `docs/adr/ADR-P3-009-blueprint-project-lifecycle-separation.md` | Blueprint 与 P2 Project 生命周期分离 | **Accepted** | 架构师 R2 原则接受；PO 2026-12-18 正式 ACCEPT；同上 |
| ADR-P3-010 | 提案「ADR-P3-010：可替换 LLM Provider」→ 正式 ADR-P3-010 | `docs/adr/ADR-P3-010-replaceable-llm-provider.md` | Replaceable LLM Provider | **Accepted** | 架构师 R2 原则接受；PO 2026-12-18 正式 ACCEPT；M2/M3 专项边界另由 ADR-P3-012 Proposed 记录 |
| ADR-P3-011 | 提案「ADR-P3-011：已发布 Blueprint 和任务包不可静默覆盖」→ 正式 ADR-P3-011 | `docs/adr/ADR-P3-011-published-blueprints-task-packages-immutable.md` | Published Blueprints and Task Packages Are Not Silently Overwritten | **Proposed（PO DEFER：2026-12-18）** | 待明确长期保留、受控清除、历史/导出/审计副本及备份生命周期边界；见 PO Decision Record |
| ADR-P3-012 | D03 U-05：M2/M3 严格确定性、无 LLM/嵌入/数值置信度 | `docs/adr/ADR-P3-012-deterministic-m2-m3-no-llm-embeddings-numeric-confidence.md` | Deterministic M2/M3 Processing; No LLM, Embeddings or Numeric Confidence | **Proposed（PO 已 ACCEPT 精确 v1.1；Architecture Owner 正式审查待完成）** | 技术建议 REQUIRED；PO 2026-12-18 ACCEPT 精确 v1.1 文本；Architecture Owner 正式审查待完成；D02/D03/D05 既有设计不变 |

### 1.2 ADR 接受依据核验（R2.1 补充）

| ADR 范围 | 当前状态 | 接受依据 | 核验结论 / 未决项 |
|---|---|---|---|
| ADR-P3-001～006 | Accepted | System Architect《P3.0 架构决策与任务拆解》Part I；PO 2026-12-17 接受方向；R1 已归档（2026-12-18） | 已有明确接受依据；保留正式编号与内容 |
| ADR-P3-007～010 | **Accepted** | 架构师 R2 原则接受 + PO 2026-12-18 对具体 ADR ID 正式 ACCEPT（见 `P3_0_ADR_PO_DECISION_RECORD_v1.0.md`） | 当前决策内容已接受；原文仅追加治理状态与接受依据，不改变实质语义 |
| ADR-P3-011 | Proposed（PO DEFER） | PO 2026-12-18 正式 DEFER | 未接受；待明确长期保留、受控清除、导出/审计副本与备份生命周期边界 |
| ADR-P3-012 | Proposed（PO ACCEPT v1.1；Architecture Owner 审查待完成） | D03 U-05；技术建议 REQUIRED；PO 2026-12-18 对精确 v1.1 文本正式 ACCEPT | PO 接受已完成；Architecture Owner 仍须审查精确 v1.1 文本；不改变 D02/D03/D05 已通过设计 |

- 历史核验说明：R2.1 阶段曾检索 `docs/p3/`、`docs/adr/`、`docs/dev-log/` 及交接材料，未发现 PO 对 ADR-P3-007～011 的正式接受记录；该历史结论已由本轮 `P3_0_ADR_PO_DECISION_RECORD_v1.0.md` 更新：007～010 已 ACCEPT，011 DEFER。
- 本索引文件实际路径：`docs/p3/P3_ADR_INDEX.md`，R2.1 交付回执中作为独立交付项提交，供架构师直接核验编号映射、状态、历史提案对应关系及下一个可用编号。

### 1.1 提案编号 → 正式编号对应说明

- **P3 批次（001～012）**：本批次提案在 R1 架构文档与 P3.0-REVIEW-R1 整改指令中均使用 `ADR-P3-NNN` 形式；正式编号与提案编号一一对应且序号一致，未发生重号或改号。
- ADR-P3-001～006：2026-12-17 首次归档（R1）；P3.0-REVIEW-R1（2026-12-18）明确保留现有正式编号，未改动其编号、文件名或内容。
- ADR-P3-007～011：P3.0-REVIEW-R1（2026-12-18）新增，按指示以正式编号 `ADR-P3-007` ～ `ADR-P3-011` 归档；对应提案标题逐字对应，未丢失已批准的 ADR-P3-001～006 任何决策。
- ADR-P3-012：由 D03 v1.0 U-05 提出；PO 于 2026-12-18 批准新增并 ACCEPT 精确 v1.1 文本；当前 Proposed，待 Architecture Owner 正式审查。
- 与提案 A/B/C 等无编号草案的对应：P3 本批次未出现无编号草案入档；后续若架构师文档使用临时/草案编号，一律在本索引补登「草案/提案编号 → 正式编号」映射，**不得修改已归档 ADR 的正式编号或文件名**。
- 历史架构决策保留：ADR-P1-001～007、ADR-P2-001～008 原样保留于 `docs/adr/`，编号连续性与既有文件保持不变。

## 2. 编号治理规则

1. 正式编号格式：`ADR-P3-NNN`（三位零填充、单调递增）；已归档编号永不复用、不重排、不改名。
2. 新增 ADR 必须同步更新本索引；索引中须记录：正式编号、提案/来源编号、文件名、标题、状态、来源依据与日期。
3. 状态取值沿用仓库既有惯例：`Accepted`（已接受并生效）、`Proposed`（提案待裁决/原则接受待正式核验）；当前 ADR-P3-001～010 为 `Accepted`；ADR-P3-011 为 `Proposed`（PO DEFER）；ADR-P3-012 为 `Proposed`（PO 已 ACCEPT 精确 v1.1；Architecture Owner 正式审查待完成）。
4. ADR 内容修订：不改变原决策语义的文字勘误可原地修订并在修订记录注明；改变决策语义必须以新 ADR 替代，并在旧 ADR 标注 `Superseded by ADR-P3-NNN`（旧文件保留）。
5. 下一个可用编号：`ADR-P3-013`。
6. 本索引仅登记 ADR 归档，不构成编码授权；P3.1 及以后阶段编码须获 PO 单独授权。

## 3. 与 P3.0 设计文档的引用关系

| 设计文档 | 引用的 ADR-P3 |
|---|---|
| `docs/p3/P3_M1_CAREER_PROFILE_DESIGN.md`（R1 历史） | 001、002、003、005、006 |
| `docs/p3/P3_M1_CAREER_PROFILE_DESIGN_R2.md`（R2 历史，FAIL 保留） | 001、002、003、005、006、007、008、009、011 |
| `docs/p3/P3_M1_CAREER_PROFILE_DESIGN_R2.1.md`（R2.1 历史，FAIL 保留） | 001、002、003、005、006、007、008、009、011 |
| `docs/p3/P3_M1_CAREER_PROFILE_DESIGN_R2.2.md`（R2.2 历史，FAIL 保留） | 001、002、003、005、006、007、008、009、011 |
| `docs/p3/P3_M1_CAREER_PROFILE_DESIGN_R2.3.md`（R2.3 当前审查稿） | 001、002、003、005、006、007、008、009、011 |
| `docs/p3/P3_FRONTEND_ZH_CN_I18N.md`（R1 历史） | 004 |
| `docs/p3/P3_FRONTEND_ZH_CN_I18N_R2.md`（R2 历史，FAIL 保留） | 004、007、008 |
| `docs/p3/P3_FRONTEND_ZH_CN_I18N_R2.1.md`（R2.1 历史，FAIL 保留） | 004、007、008 |
| `docs/p3/P3_FRONTEND_ZH_CN_I18N_R2.2.md`（R2.2 历史，FAIL 保留） | 004、007、008 |
| `docs/p3/P3_FRONTEND_ZH_CN_I18N_R2.3.md`（R2.3 当前审查稿） | 004、007、008 |

> ADR-P3-011 引用范围更正：索引记录 D01-R2.3 引用 011；D04-R2.3 不引用 011。D01 对 011 的精确条款及规范性需 Architecture Owner 依据 D01 原文复核。
| `docs/p3/P3_0_TASK_REGISTRY.md` | 001～011（历史任务登记/依赖/状态） |
| `docs/p3/P3_M2_JD_SKILL_MAPPING_DESIGN_R1.4.md` / `P3_M3_GAP_ANALYSIS_DESIGN.md` / `P3_IMPLEMENTATION_PLAN_R1.4.md` | 012（M2/M3 确定性边界；不改变既有设计契约） |

> 说明：ADR-P3-010（可替换 LLM Provider）不直接改变 M1/D04 的数据结构与文案设计；适用于后续 M2/M3 及未来 LLM 相关能力（D02/D03/D05 设计必须遵守）。

## 4. GOV-02/GOV-03 状态更新（2026-12-18）

- PO 决策记录：`P3_0_ADR_PO_DECISION_RECORD_v1.0.md`。
- ADR-P3-007～010：Accepted。
- ADR-P3-011：Proposed（PO DEFER）；不构成接受。
- ADR-P3-012：Proposed（PO 已 ACCEPT 精确 v1.1；技术建议 REQUIRED；Architecture Owner 正式审查待完成）。
- 本索引状态同步不构成 P3.0 Design Freeze 或 P3.1 编码授权。


## 5. GOV-05 更新（2026-12-18）

- D05 R1.4：PASS；D05-G01～G07：7/7 CLOSED；137 项测试设计仍全部 NOT RUN。
- ADR-P3-007～010：PO ACCEPT；状态 Accepted。
- ADR-P3-011：PO DEFER；保持 Proposed。索引引用核对确认 D01-R2.3 列出 011，D04-R2.3 不列出 011；D01 引用的规范性仍待 Architecture Owner 检查。
- ADR-P3-012：技术建议 REQUIRED；PO 已 ACCEPT 精确 v1.1（2026-12-18）；Architecture Owner 正式审查待完成；ADR 状态暂维持 Proposed。
- 本索引不构成 P3.0 Design Freeze 或 P3.1 解锁。


## 6. GOV-03 PO exact-text acceptance update (2026-12-18)

- PO explicitly accepted the complete ADR-P3-012 v1.1 text in the current conversation.
- Acceptance evidence: `P3_0_ADR_PO_DECISION_RECORD_v1.1.md`.
- The v1.1 decision content is unchanged; no semantic revision was requested.
- Formal ADR status remains Proposed until Architecture Owner approves the exact v1.1 text.
- The next available ADR number remains ADR-P3-013.


## 7. D01/D04 R2.3 full-source and ADR-P3-011 impact update (2026-12-18)

- Complete D01-R2.3 and D04-R2.3 source files have been received and hash-verified against the R2.3 delivery receipt.
- D01-R2.3 header lists ADR-P3-011, but the D01 body does not incorporate the published Blueprint/task-package lifecycle rules as a normative M1 implementation requirement. D01 §14 concerns M1 personal-data/history lifecycle and is distinct from ADR-P3-011's future M4 artifact lifecycle.
- D04-R2.3 does not reference ADR-P3-011; Blueprint/Task Package occur only in its terminology glossary.
- Technical recommendation: classify the D01 citation as reference-level/contextual and ADR-P3-011 as non-blocking for P3.0, retained Proposed/DEFERRED for future M4.
- Architecture Owner formal classification and PO confirmation of the explicit P3.0 scope exclusion remain pending.
- **Status correction:** D01-R2.3 and D04-R2.3 identify themselves as `DRAFT FOR ARCHITECT R2.3 REVIEW`; their delivery receipt says they await review. They must be recorded as SUBMITTED / ARCHITECTURE REVIEW PENDING, not PASS, until formal review decisions are recorded. Earlier v1.13 PASS labels are superseded by this correction.
- ADR-P3-012 remains Proposed — PO ACCEPTED exact v1.1; Architecture Owner review pending.
