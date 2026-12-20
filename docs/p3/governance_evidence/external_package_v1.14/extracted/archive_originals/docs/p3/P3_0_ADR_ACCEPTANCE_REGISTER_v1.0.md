# P3.0 — ADR-P3-007～011 接受核验登记（GOV-01）

- 文档版本：v1.0
- 日期：2026-12-19（任务书 P3.0-GOV-01 v1.0 日期为 2026-12-18）
- 治理任务：P3.0-GOV-01 / GOV-01（执行角色：Governance Agent）
- 状态：**核验完成；五份 ADR 均待 PO 逐项正式决策（NEEDS_PO_RATIFICATION）**；本登记不构成接受、不构成 Freeze
- 仓库基线：`7e0a9bc7c82695f4c42f250d9170b1864f54d96c`（main）；数据库基线：P2 Migration `0006`

## 1. 核验依据与范围

- 依据：P3.0-GOV-01 任务书 v1.0 §6（GOV-01）与 §6.4（PO 接受证据判定规则）。
- 读取文件：`docs/p3/P3_ADR_INDEX.md`（v1.3）、`docs/adr/ADR-P3-007`～`011` 五份原文、`docs/p3/P3_M3_GAP_ANALYSIS_DESIGN.md`（D03 v1.0）、`docs/p3/P3_M2_JD_SKILL_MAPPING_DESIGN_R1.4.md`（D02-R1.4）、D01-R2.3、D04-R2.3、D05-R1.4 中引用章节、D03 回执、D05 各轮回执、Registry v1.3～v1.9、`.scratch/handoff/`。
- 路径说明：任务书 §6.2 所列 `docs/p3/ADR-P3-*.md` 在仓库中实际位于 `docs/adr/`；按实际路径读取，未重命名/移动任何文件。
- 检索范围：`docs/p3/`、`docs/adr/`、`docs/dev-log/`、`.scratch/` 及本会话输入；检索关键词：`PO`、`ACCEPT`、`正式接受`、`ADR-P3-007`～`011`。
- 判定口径：仅当同时满足任务书 §6.4 六项条件（决策主体=PO、明确指向具体 ADR ID、对应具体版本、明确 ACCEPT 或等效正式批准语义、无未满足批准条件、可追溯时间/记录依据）才认定正式接受。以下情形不认定：Registry 写 Proposed；原则同意但无针对 ADR 的批准；架构师技术认可；对其他 ADR/政策的 ACCEPT；仅由 Coding Agent 回执声称。

## 2. 输入文件与 SHA-256（本轮实测）

| 文件 | 规模 | SHA-256 |
|---|---|---|
| `docs/p3/P3_ADR_INDEX.md`（v1.3） | 8288 bytes / 68 行 | `DD4870DFD208C6E082C32213A8C9BACE6DCA520EFF254EC7BCCB7CED1E57A00E` |
| `docs/adr/ADR-P3-007-design-execution-separation-no-coding-runtime.md` | 3343 bytes / 31 行 | `B162AF6FC036CFA303145172D77C5D330DE6019BE39EFE46DDC9F14E55A2CFBE` |
| `docs/adr/ADR-P3-008-file-package-first-agent-handoff.md` | 3191 bytes / 31 行 | `A089605C2D05256EB44C4BE88AAD29342C28D113B593BDF22127142EDFE99776` |
| `docs/adr/ADR-P3-009-blueprint-project-lifecycle-separation.md` | 3231 bytes / 31 行 | `9824DE5146398246DF00462E4635CCDC7A51BCBC0D543410E091BD06CF26DA8B` |
| `docs/adr/ADR-P3-010-replaceable-llm-provider.md` | 3455 bytes / 31 行 | `946D245065879DCA9805E6705333B0AA2AB9F645999066064A03D1A8DDF01073` |
| `docs/adr/ADR-P3-011-published-blueprints-task-packages-immutable.md` | 3147 bytes / 32 行 | `D060337CD1DEF32BC873AFA95CD12B58D23CEA0F462166ECC20C6618B041D557` |
| `docs/p3/P3_M3_GAP_ANALYSIS_DESIGN.md`（D03 v1.0） | — | `9BC47688498A0ED7E2AA0E6B790CCAC2F627514728511B3F40B0F4389E3F6CF7` |

其他上游基线（未修改）：D01-R2.3 `1BFB1B208AD2751283D882EBE26FE77F12A250508068E8FFFC3F5BBAA1C91E8E`；D02-R1.4 `1EBAC38896D50B621E9D436AC4250DE4455167F5C3A750026371E2F6EDD4745F`；D04-R2.3 `541BE905C844F40086BBA11A49B2EC57FA82EF6B986EDB13585C479273173E7C`；D05-R1.4 `218FCA5F67680D4AE18B045859A5999AE3E666DBEB0A945675FB62855C4D593E`。

## 3. 逐项核验矩阵（任务书 §6.5）

| ADR | 文件版本（实际） | PO 证据 | 架构师核验 | 建议状态 |
|---|---|---|---|---|
| ADR-P3-007 | 2026-12-18 归档版（R2.1 状态治理更正；文件无单独版本号） | 未检出针对该 ADR 的正式 PO 接受记录 | 2026-12-18 R2 复审「原则接受」（记载于 ADR 文件与 Index v1.3 §1.2） | **NEEDS_PO_RATIFICATION**；正式状态维持 `Proposed` |
| ADR-P3-008 | 同上 | 未检出 | 同上 | **NEEDS_PO_RATIFICATION**；`Proposed` 不变 |
| ADR-P3-009 | 同上 | 未检出 | 同上 | **NEEDS_PO_RATIFICATION**；`Proposed` 不变 |
| ADR-P3-010 | 同上 | 未检出 | 同上 | **NEEDS_PO_RATIFICATION**；`Proposed` 不变 |
| ADR-P3-011 | 同上 | 未检出 | 同上 | **NEEDS_PO_RATIFICATION**；`Proposed` 不变 |

### 3.1 通用核验结论（五份 ADR 共同）

| 核验维度 | 结论 |
|---|---|
| ADR 身份（ID/标题） | 五份文件首行 ID 与标题均与 Index v1.3 一致；编号 007～011 连续、唯一、无重号 |
| 内容完整性 | 五份均含「背景（Context）」「决策（Decision）」「后果（Consequences）」；**均未设独立「替代方案 / Alternatives」章节**（与仓库既有 ADR-P3-001～006 模板一致，已核对 ADR-P3-001：仅 背景/决策/后果）；替代取舍部分隐含于背景/后果（逐项见 §3.2）。是否满足 GOV-01 §6.3「替代方案」维度，提请架构师与 PO 在 GOV-02 核验时确认；本登记不擅自改动 ADR 正文 |
| 决策状态 | 五份文件状态字段均为 `Proposed（架构师 2026-12-18 R2 复审原则接受；正式 Accepted 待 PO 正式接受记录核验）`，与 Index v1.3 一致 |
| 决策依据 | 五份文件的「背景」与「决策」均写明原始问题及技术/业务理由（逐项见 §3.2） |
| 上游影响 | Index v1.3 §3 的引用关系经本轮复核成立：007/008/009/011 被 D01-R2.3、D04-R2.3 引用；010 不直接改变 D01/D04 数据结构与文案，适用于 D02/D03/D05 及未来 LLM 能力；D03 §14 引用 007/009/010/011；D05-R1.4 §11.2 E-06 记录 ADR-P3-012 待决 |
| PO 接受证据 | **均未检出**（见 §4）；核验结果 `NEEDS_PO_RATIFICATION` |
| 架构师意见 | 五份均记载 2026-12-18 架构师 R2 复审「原则接受」；仓库内未检索到独立架构师 R2 复审原文文件（仅有 ADR 文件与 Index 记载）；最终一致性审查（GOV-05）尚未进行。技术原则接受 ≠ PO 正式接受 ≠ Design Freeze 确认 |
| 未决事项 | 五份均待 PO 逐项正式决策；替代方案维度待架构师/PO 确认；ADR Index 同步（GOV-04）待 GOV-02/GOV-03 完成后进行 |
| 文件完整性 | 实测 SHA-256 已登记于 §2；本轮未修改任何 ADR 文件 |

### 3.2 逐项决策要点与可见取舍

| ADR | 决策要点 | 已考虑的取舍（文件中可见内容） | PO 证据 | 未决/条件 |
|---|---|---|---|---|
| ADR-P3-007 | 设计与执行职责分离；不建设 Coding Runtime（不内置代码执行器/不运行仓库代码/不调度外部 Agent 执行/不提供内置 IDE 或终端执行环境）；外部工具以文件与契约为界；沿用 P2「Never Execute」安全边界 | 背景明确「若建设 Coding Runtime 将引入执行安全、权限、沙箱、计费与范围膨胀并违反产品边界」；后果明确未来引入执行能力须单独 ADR+PO 授权。未列明其他备选方案 | 无正式 PO 接受记录 | PO 逐项决策；替代方案章节问题待架构师/PO 确认 |
| ADR-P3-008 | 外部 Agent 交接以自包含、可校验文件包（Markdown/结构化清单/zip+SHA-256）为主要载体；包最小充分；仓库外生成、不污染工作区；单向交接、证据回流；P3.0 不新增在线 Agent 集成/远端调度端点 | 背景指出外部工具接口/上下文/权限差异大，难以也不应通过在线 API 深度耦合；未列明其他备选方案 | 无正式 PO 接受记录 | 同上 |
| ADR-P3-009 | Blueprint 与 P2 `projects` 概念/生命周期分离；不共享状态机、不混用表；不自动落地为 Project；不互为证据；版本与复用保留追溯引用 | 背景指出混合会导致未执行设计污染真实工程档案或规划文档被误计为已验证证据；后果提到「从 Blueprint 一键创建 Project」属新增显式动作、须另行审查。未列明其他备选方案 | 无正式 PO 接受记录 | 同上 |
| ADR-P3-010 | LLM Provider 抽象隔离；可替换与可关闭；保留确定性离线基线（Mock/Fixture）；不锁定供应方（不硬编码厂商名称/模型 ID）；密钥与安全；确定性优先；P3.0 不接入真实 LLM（后续接入须阶段授权与安全/隐私评审）；不解除 P2 `project_audits.provider_name='fixture'` 约束 | 决策第 5 条明确优先确定性规则、LLM 仅作建议/辅助；决策第 2 条保留确定性离线基线。未列明其他备选方案 | 无正式 PO 接受记录 | 同上 |
| ADR-P3-011 | 已发布 Blueprint 与任务包含义：发布即冻结、不可原地修改/静默覆盖/物理删除；变更即新版本（lineage、摘要、时间、指纹/SHA-256、保留全部历史）；显式发布动作；历史可追溯；导出包携带校验；状态区分 draft/published/superseded（或 archived） | 后果明确「不采用『覆盖式编辑』的简化方案」；背景说明静默覆盖导致执行结果不可追溯、验收标准漂移。未列明其他备选方案 | 无正式 PO 接受记录 | 同上 |

## 4. PO 接受证据核验结论（关键）

- ADR-P3-007～011 文件自身「接受依据与状态说明（R2.1 治理更正）」均明确记载：截至 R2.1「未检出 PO 对 ADR-P3-007～011 的正式接受记录」，因此由 R2 的 `Accepted` 更正为 `Proposed`（原则接受，待 PO 正式接受核验）。
- Index v1.3 §1.2 记载「**未检出 PO 对 007～011 的正式接受记录**」；本轮复检 `docs/p3/`、`docs/adr/`、`docs/dev-log/`、`.scratch/` 及本会话输入，仍未发现针对 ADR-P3-007～011 的独立 PO 正式接受语句/记录。
- 边界一：PO 于 2026-12-18 对 R13-04 数据治理政策的 ACCEPT 仅覆盖明确列出的 7 项数据治理政策（D05 计划 §10.7 第 5 条、§14.1.2、R1.3 回执 §5），**不构成对 ADR-P3-007～011 的整体接受，不得推定**。
- 边界二：PO 签发本任务书（P3.0-GOV-01 v1.0）是治理授权，不是对五份 ADR 的接受决定；任务书本身要求 PO 在 GOV-02 逐项决策。
- 边界三：Coding/Governance Agent 在历史回执或本登记中的任何记录均不得替代 PO 决策。

## 5. 结论与后续

- 五份 ADR 当前正式状态维持 `Proposed`；核验结果为 `NEEDS_PO_RATIFICATION`。本轮未检出 `VERIFIED_ACCEPTED`、`ACCEPTED_WITH_CONDITIONS`、`REJECTED` 或 `DEFERRED`。
- GOV-01 核验工作已完成（证据已固定、哈希已登记）；进入 GOV-02：请 PO 对每份 ADR 在 `ACCEPT` / `ACCEPT WITH CONDITIONS` / `REJECT` / `DEFER` 中择一并记录（任务书 §7.3 模板：ID、标题、版本（以本登记 §2 实际文件哈希为准）、Decision、Conditions、Rationale、Decision Date、Decision Authority、Evidence）。
- PO 决策归档且条件全部满足前：GOV-04 不更新 ADR Index 状态；GOV-03（ADR-P3-012）与 GOV-05～GOV-07 保持待决/未推进；P3.0 Design Freeze 保持 CONDITIONAL / NOT READY；P3.1 保持 LOCKED。

## 6. 本轮未修改

- 未修改 ADR 原文、`P3_ADR_INDEX.md`、D01～D05 任何版本、P1/P2 文档、Registry v1.9 及更早版本；未创建 ADR-P3-012。
- 未执行 Git 写操作、数据库操作、编译/Lint/测试或 P3.1 工作。
