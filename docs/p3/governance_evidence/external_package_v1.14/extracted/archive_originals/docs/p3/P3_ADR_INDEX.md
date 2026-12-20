# P3.0 ADR 索引（正式编号与提案编号对应表）

- 文档版本：1.3（R2.3 更新：补充 R2.3 审查稿引用关系；ADR 编号、状态与接受依据核验结论不变）
- 日期：2026-12-18
- 维护依据：System Architect《P3.0-REVIEW-R1》§2「ADR 归档补齐」；《P3.0 Architecture Review — R2 定向复审》§四、§六（补充 P3_ADR_INDEX 与 ADR 接受依据）
- 仓库基线：`7e0a9bc7c82695f4c42f250d9170b1864f54d96c`；数据库基线：P2 Migration `0006`
- 归档目录：`docs/adr/`
- 约束：保留 ADR-P3-001～006 现有正式编号；新增 ADR-P3-007～011；**不丢失已经批准的历史架构决策**；已归档 ADR 编号与文件不改名、不重排。P1/P2 既有 ADR（ADR-P1-001～007、ADR-P2-001～008）继续有效，不在本表范围。

## 1. 正式编号总表（ADR-P3-001 ～ ADR-P3-011）

| 正式编号 | 提案/来源编号 | 文件 | 标题 | 状态 | 来源 / 备注 |
|---|---|---|---|---|---|
| ADR-P3-001 | ADR-P3-001（原提案编号保持不变） | `docs/adr/ADR-P3-001-reuse-p1-jd-intelligence.md` | Reuse P1 JD Intelligence Domain | Accepted | System Architect《P3.0 架构决策与任务拆解》Part I；PO 2026-12-17 接受方向；R2 归档补齐未改编号 |
| ADR-P3-002 | ADR-P3-002 | `docs/adr/ADR-P3-002-career-skills-vs-engineering-evidence.md` | Separate Career Skills from Engineering Evidence | Accepted | 同上 |
| ADR-P3-003 | ADR-P3-003 | `docs/adr/ADR-P3-003-versioned-gap-analysis.md` | Versioned and Reproducible Gap Analysis | Accepted | 同上 |
| ADR-P3-004 | ADR-P3-004 | `docs/adr/ADR-P3-004-simplified-chinese-default.md` | Simplified Chinese as Default UI Language | Accepted | 同上 |
| ADR-P3-005 | ADR-P3-005 | `docs/adr/ADR-P3-005-single-user-authentication-deferred.md` | Single-user Scope and Authentication Deferred | Accepted | 同上 |
| ADR-P3-006 | ADR-P3-006 | `docs/adr/ADR-P3-006-preserve-p2-evidence-trust-model.md` | Preserve P2 Evidence Trust Model | Accepted | 同上 |
| ADR-P3-007 | 提案「ADR-P3-007：设计与执行职责分离，不建设 Coding Runtime」→ 正式 ADR-P3-007 | `docs/adr/ADR-P3-007-design-execution-separation-no-coding-runtime.md` | Separation of Design and Execution; No Coding Runtime | Proposed（原则接受，待 PO 正式接受核验） | P3.0-REVIEW-R1 §2 新增归档；架构师 2026-12-18 R2 复审原则接受；PO 正式接受记录待核验 |
| ADR-P3-008 | 提案「ADR-P3-008：文件包优先的外部 Agent 交接」→ 正式 ADR-P3-008 | `docs/adr/ADR-P3-008-file-package-first-agent-handoff.md` | File-Package-First Handoff to External Agents | Proposed（原则接受，待 PO 正式接受核验） | 同上 |
| ADR-P3-009 | 提案「ADR-P3-009：Blueprint 与 P2 Project 生命周期分离」→ 正式 ADR-P3-009 | `docs/adr/ADR-P3-009-blueprint-project-lifecycle-separation.md` | Blueprint 与 P2 Project 生命周期分离 | Proposed（原则接受，待 PO 正式接受核验） | 同上 |
| ADR-P3-010 | 提案「ADR-P3-010：可替换 LLM Provider」→ 正式 ADR-P3-010 | `docs/adr/ADR-P3-010-replaceable-llm-provider.md` | Replaceable LLM Provider | Proposed（原则接受，待 PO 正式接受核验） | 同上 |
| ADR-P3-011 | 提案「ADR-P3-011：已发布 Blueprint 和任务包不可静默覆盖」→ 正式 ADR-P3-011 | `docs/adr/ADR-P3-011-published-blueprints-task-packages-immutable.md` | Published Blueprints and Task Packages Are Not Silently Overwritten | Proposed（原则接受，待 PO 正式接受核验） | 同上 |

### 1.2 ADR 接受依据核验（R2.1 补充）

| ADR 范围 | 当前状态 | 接受依据 | 核验结论 / 未决项 |
|---|---|---|---|
| ADR-P3-001～006 | Accepted | System Architect《P3.0 架构决策与任务拆解》Part I；PO 2026-12-17 接受方向；R1 已归档（2026-12-18） | 已有明确接受依据；保留正式编号与内容 |
| ADR-P3-007～011 | Proposed（原则接受） | System Architect R1 指令列为待补充归档；2026-12-18《P3.0 Architecture Review — R2 定向复审》§四对五份 ADR 实质方向「原则接受」 | **未检出 PO 对 007～011 的正式接受记录**；按复审意见不能仅凭文件自身状态字段写 Accepted。R2.1 已将五份 ADR 与索引状态更正为 Proposed（原则接受，待 PO 正式接受核验）；实质决策内容未改。待 PO 正式接受记录归档后由治理流程更新为 Accepted |

- 核验方式：检索 `docs/p3/`、`docs/adr/`、`docs/dev-log/` 及本轮交接材料，未发现 PO 对 ADR-P3-007～011 的独立正式接受语句/记录（R2 文件自标 Accepted 不能作为审批依据）。
- 本索引文件实际路径：`docs/p3/P3_ADR_INDEX.md`，R2.1 交付回执中作为独立交付项提交，供架构师直接核验编号映射、状态、历史提案对应关系及下一个可用编号。

### 1.1 提案编号 → 正式编号对应说明

- **P3 批次（001～011）**：本批次提案在 R1 架构文档与 P3.0-REVIEW-R1 整改指令中均使用 `ADR-P3-NNN` 形式；正式编号与提案编号一一对应且序号一致，未发生重号或改号。
- ADR-P3-001～006：2026-12-17 首次归档（R1）；P3.0-REVIEW-R1（2026-12-18）明确保留现有正式编号，未改动其编号、文件名或内容。
- ADR-P3-007～011：P3.0-REVIEW-R1（2026-12-18）新增，按指示以正式编号 `ADR-P3-007` ～ `ADR-P3-011` 归档；对应提案标题逐字对应，未丢失已批准的 ADR-P3-001～006 任何决策。
- 与提案 A/B/C 等无编号草案的对应：P3 本批次未出现无编号草案入档；后续若架构师文档使用临时/草案编号，一律在本索引补登「草案/提案编号 → 正式编号」映射，**不得修改已归档 ADR 的正式编号或文件名**。
- 历史架构决策保留：ADR-P1-001～007、ADR-P2-001～008 原样保留于 `docs/adr/`，编号连续性与既有文件保持不变。

## 2. 编号治理规则

1. 正式编号格式：`ADR-P3-NNN`（三位零填充、单调递增）；已归档编号永不复用、不重排、不改名。
2. 新增 ADR 必须同步更新本索引；索引中须记录：正式编号、提案/来源编号、文件名、标题、状态、来源依据与日期。
3. 状态取值沿用仓库既有惯例：`Accepted`（已接受并生效）、`Proposed`（提案待裁决/原则接受待正式核验）；当前 ADR-P3-001～006 为 `Accepted`，ADR-P3-007～011 为 `Proposed`（原则接受，待 PO 正式接受记录核验）。
4. ADR 内容修订：不改变原决策语义的文字勘误可原地修订并在修订记录注明；改变决策语义必须以新 ADR 替代，并在旧 ADR 标注 `Superseded by ADR-P3-NNN`（旧文件保留）。
5. 下一个可用编号：`ADR-P3-012`。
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
| `docs/p3/P3_0_TASK_REGISTRY.md` | 001～011（任务登记/依赖/状态） |

> 说明：ADR-P3-010（可替换 LLM Provider）不直接改变 M1/D04 的数据结构与文案设计；适用于后续 M2/M3 及未来 LLM 相关能力（D02/D03/D05 设计必须遵守）。