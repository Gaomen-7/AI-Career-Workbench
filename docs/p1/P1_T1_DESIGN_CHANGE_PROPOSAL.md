# P1-T1 设计变更说明（待 Product Owner 审批）

- 日期：2026-12-15
- 状态：**已批准归档（PO 2026-12-15 正式批准）**。决策记录：ADR-P1-006（方案 A）、ADR-P1-007（Revision 双重去重）、Analysis schema_version 升级为 1.1。设计文档已按批准修订（P1_DESIGN 1.3）；以下分析保留为决策历史，不再作为待决事项。
- 来源：ChatGPT 对 P1_T1_PLAN R1 的架构复审补充意见（问题 1、2）
- 基线：HEAD `a19d8dabd02cbabd04c77c3a98af220edbdc6c9d`；P1_DESIGN.md 1.2 (Review Revision R1)
- 关联：docs/dev-log/P1_T1_PLAN.md R2

## 提案一：BR-05 来源模型表达缺口（须 PO 在 A/B 中最终确认）

### 缺口描述

冻结模型中 `requirements.source_type` 只有 explicit/inferred，语义上表示**能力识别的来源**；`requirement_evidence` 没有来源分类字段。而 BR-05 允许"推断能力在原文证据同时支持该能力及其必要性时"标记 required/preferred——即**必要性分类的来源**可能与能力来源不同。R1 计划中"inferred 条目标 required/preferred 须有 explicit 来源证据支持"的规则在现有字段下无法确定性表达与校验。

典型场景：JD 原文"必须能够构建 Agent 应用"。能力"Agent 工作流设计"是从该句**推断归一化**的能力（source_type=inferred），但"必须"表明其必要性是**原文明确**的。单一 source_type 无法同时表达这两个维度。

### 方案 A：新增 `requirements.requirement_type_source` 字段

**字段定义**：VARCHAR(20) NOT NULL，CHECK IN ('explicit','inferred')，无默认值（必须显式提供）。

**语义**：
- `source_type`：能力识别来源（该能力是原文明确还是推断归一化）。
- `requirement_type_source`：必要性分类来源（required/preferred/unspecified 这一判定是原文明确还是推断）。
- 两者独立，允许四种组合。

**T1 确定性结构校验**：
- requirement_type ∈ {required, preferred} ⇒ requirement_type_source='explicit' 且至少附一条 evidence；
- requirement_type_source='inferred' ⇒ requirement_type='unspecified'；
- source_type='inferred' ⇒ reasoning_summary 必填（两方案共同规则）。

**T3 语义校验**：引用是否在语义上支持该能力及其必要性/加分属性，由工作流证据核验（含修复预算）与人工审核（P1-07）承担；T1 不做语义判断。

**影响分析**：

| 对象 | 影响 |
|---|---|
| P1_DESIGN.md | §2.4 BR-05 措辞、§3.2 Requirement 对象示例、§5.6 requirements 表（+1 列 +CHECK）、§7.7 报告 payload、§11.1 测试项需修订；版本 1.2→1.3。schema_version 建议保持 1.0（尚无任何已持久化报告，无历史兼容负担；如 PO 要求亦可升 1.1） |
| DATABASE_SCHEMA.md | requirements 行补充 requirement_type_source 字段 |
| ADR-P1-002 | 追加修订记录；建议新增 ADR-P1-006（Requirement Type Provenance）正式记录本决策 |
| 0002 迁移 | **0002 尚未创建**：新列直接并入 requirements CREATE TABLE 与 CHECK，无需额外迁移；0001 不变 |
| T1 计划 | enums 增加 RequirementTypeSource；entities/schemas/validators 对应扩展；测试约 +4–6 例 |
| 下游 T2/T4/T5 | API requirement payload +1 字段；UI 需区分展示"能力来源"与"必要性来源"两类标记；金标准标注增加必要性来源维度 |

**优点**：忠实表达 BR-05 原意；保留"推断能力 + 明确必要性"信号，避免 required 条目系统性漏报；分类准确率 ≥90% / 核心能力召回 ≥85% 指标不受模型缺陷拖累；当前是变更成本最低窗口（0002 未建、无历史数据、无已发布 API）。
**缺点**：需一轮冻结设计修订与 ADR 流程；模型与 UI 略复杂；标注与测试面增加一个维度。

### 方案 B：保守规则（不改表结构）

**规则**：source_type='inferred' ⇒ requirement_type 只能为 'unspecified'；required/preferred 仅允许 source_type='explicit'。

**影响分析**：
- 七张表结构、0002 迁移、DATABASE_SCHEMA 表定义：**零改动**。
- 校验器最简单，T1 实施最快，永不夸大推断能力的必要性。
- **并非零设计变更**：P1_DESIGN §2.4 BR-05"只有当原文证据同时支持该能力及其必要/加分属性时，才允许赋予 required 或 preferred"须收窄为"inferred 能力一律 unspecified"，仍需设计文字修订与决策记录（ADR 或修订注记）。
- 上述典型场景中"必须能够构建 Agent 应用"对应的推断能力被迫 unspecified → 明确要求分类准确率与召回指标存在系统性偏差风险；金标准中 inferred 能力的 required 条目将全部判错。
- 人工修订（P1-07）同样无法将 inferred 能力标为 required；若为人工修订开豁免，规则变为 origin 相关，复杂度回升。

**优点**：无表结构变更；校验最简；最保守。
**缺点**：丢失明确必要性信号；质量指标风险；人工纠正受限；BR-05 文字仍需收窄修订。

### 对比与推荐（仅供决策参考，不自行选择）

| 维度 | A | B |
|---|---|---|
| BR-05 忠实度 | 完整 | 收窄 |
| 表结构/迁移 | +1 列（并入未建的 0002） | 不变 |
| 设计文档修订 | 需要（1.3 + ADR） | 仍需要（BR-05 措辞收窄） |
| required 信号质量 | 保留 | 系统性漏报风险 |
| 实施/标注复杂度 | 略增 | 最低 |

**推荐 A**：在 0002 尚未创建、无历史数据的窗口期以最小增量补齐来源维度，忠实 BR-05 并保护验收指标口径；B 可作为 PO 坚持零表结构变更时的退路。**最终选择权在 PO；批准前 T1.2 不实现必要性分类校验器（仅实现 reasoning_summary 共同规则），测试不预设。**

## 提案二：Revision 去重规则的设计文字同步（须 PO 批准）

### 新规则（已按架构师指示纳入 P1_T1_PLAN R2）

- create_revision **只有 content_hash 与规范化 metadata_json 同时相同**于最新 Revision 时才复用该 Revision。
- JD 原文相同但 title/company/source_url 任一变化 ⇒ 创建新 Revision，保留历史元数据快照。
- **content_hash 定义不变**：仅 raw_jd UTF-8 字节 SHA-256。
- 规范化比较口径：固定键集 {title, company, source_url}、键排序、紧凑分隔符、ensure_ascii=False、缺失显式 null；规范化形字节级一致（等价于三元组精确比较）。存储快照仍为实际值。
- 边界：不带 jd_text 的纯元数据/归档 PATCH 仍不创建 Revision（冻结设计该部分不变）；提交 jd_text 且正文 hash 相同但元数据快照不同 ⇒ 创建新 Revision。

### 与冻结文字的冲突点（本轮未改动，仅报告）

1. P1_DESIGN §5.3："内容 hash 相同则不创建重复正文版本"——未含元数据条件。
2. P1_DESIGN §7.4："只有 JD 正文实际变化时才创建新 Revision"——未覆盖"提交 jd_text + 正文相同 + 元数据变化"情形。

### 建议最小修订文字（待 PO 批准后并入 P1_DESIGN 1.3，与提案一合并修订）

- §5.3 该句改为："仅当 content_hash 与规范化元数据快照均与最新 Revision 一致时复用该 Revision；正文相同但元数据快照不同则创建新 Revision，保留历史快照。"
- §7.4 补充："提交 jd_text 时，若正文与最新 Revision 相同但元数据快照不同，仍创建新 Revision；不带 jd_text 的纯元数据更新不创建 Revision。"
- DATABASE_SCHEMA 的 job_revisions 行字段不变，无需改动。

## 审批结果（PO 2026-12-15，正式授权）

1. BR-05 来源模型：**批准方案 A**，记录为 ADR-P1-006（requirements.requirement_type_source，VARCHAR(20) NOT NULL CHECK explicit/inferred）。
2. Revision 去重：**批准**，记录为 ADR-P1-007；P1_DESIGN §5.3/§7.4 文字已同步。
3. schema_version：**PO 决定升级为 1.1**（与本提案"保持 1.0"的建议不同，以 PO 决策为准，如实记录）。
4. 已执行修订：P1_DESIGN 1.3、DATABASE_SCHEMA、ADR-P1-002 修订注记、新建 ADR-P1-006/007、P1_T1_PLAN R3；执行事实见 docs/dev-log/P1_LOG.md §9。
5. 本提案归档为决策历史。原"审批清单"已被上述结果取代。