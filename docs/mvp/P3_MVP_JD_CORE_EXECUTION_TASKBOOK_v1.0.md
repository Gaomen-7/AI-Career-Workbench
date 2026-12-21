# AI Career Workbench — MVP-JD-CORE 开发任务书 v1.0
日期：2026-12-21  
执行端：DeepSeek v4.1-1214（仓库本地开发代理）  
目标仓库：D:/Project/AI Career Workbench（以执行端 git 根目录为准）  
任务编号：MVP-JD-CORE-01～06  
交付目标：**一个普通求职者从浏览器录入自己的画像与一份岗位 JD，完成要求整理、技能映射确认、差距分析确认，获得可读且可追溯的结果和下一步建议。**

## 1. 执行决策

这不是 P3.1 历史验收候选的又一轮修订；是直接进入产品可用性开发。本轮覆盖此前 MVP SRS 的 FR-01～FR-06（其中 FR-06 仅现有 Gap 建议），不含 FR-07/08 Career Pack 与导出。用户已经要求加快推进，并授权每轮任务书完成后 commit 和 push。执行端按本任务书连续执行，无需为常规开发、测试、适配、提交与推送反复等待确认。

### 1.1 现有基线（审阅材料，不将它冒充当前仓库状态）

- v1.5 回执的已知 HEAD：`fc9658be543a212922c4d563d5cc201a580f8dd5`，main；当时工作树有未提交变更。当前远端/HEAD 必须实查。
- v1.5 报告：全量 API 775 passed，3 warnings，exit 0；Node 18/18；真实 E2E 主流程 97、D04 30、空 owner 6 PASS。D05 134 PASS / 3 BLOCKED，四份上游 279 中 157 BLOCKED（逐场景证据不足）。它们是历史运行数据，不是本轮结果。
- v1.5 交付的 `apps/api/app/main.py` 仅注册 P3 Profile、Skills、Mapping、Gap 等 router，**未见 JD/Job 输入与分析独立 router**；代码身份清单有 `app/domain/jd/{entities,enums,schemas,validators}.py` 与 `app/repositories/jobs.py`。优先复用 P1 的 Job → JobRevision → JdAnalysis → Requirement 模型与仓储，若当前分支已经补齐 API 则复用它们。
- v1.5 E2E 对既有合成 JD/Gap、手工输入 UUID、部分原始 JSON 表示进行了验证。不能据此认定从用户新录一份 JD 到 Gap 的完整路径已经贯通。
- 本轮真正缺口：JD 写入与确认链、Profile 可填写并确认技能及证据、依业务对象选择而非 UUID、跨模块导航和普通用户视角的差距结果。

### 1.2 优先阅读（仅与本轮有关，禁止重开全历史审计）

仓库 `AGENTS.md`（本轮替换为优化版）、现行产品文档（此前 MVP 的 FSR/SRS/GDD/HLD）、`docs/p1/P1_DESIGN.md`、`docs/p1/P1_T1_DESIGN_CHANGE_PROPOSAL.md`、`docs/adr/ADR-P1-006-requirement-type-provenance.md`、`docs/p3/P3_M1_CAREER_PROFILE_DESIGN_R2.3.md`、`P3_M2_JD_SKILL_MAPPING_DESIGN_R1.4.md`、`P3_M3_GAP_ANALYSIS_DESIGN.md`、`P3_FRONTEND_ZH_CN_I18N_R2.3.md`、`P3_IMPLEMENTATION_PLAN_R1.4.md` 与状态 v8.0。P2 证据引用仅需查所用字段与既有契约。

上述 HLD/GDD 的示意路径及泛化分类不是新 API 契约；**实际 P1/P3 冻结契约及兼容实现优先**。例如 Gap 采用实际五种 `item_kind`，并非新增 matched/partial/missing DTO 枚举。规范与实际不符先查代码、测试和 ADR，记录可兼容决定；不为不相关历史缺口暂停。

## 2. 范围和真实业务流程

### 2.1 本轮目标体验
1. 工作台入口「JD 匹配分析」：选择或新建画像（名字/简介、技能、理论和实践等级、用户自身声明/证据），保存新修订并确认。
2. 新建岗位目标：岗位名、已有数据模型支持的公司/地点/来源、粘贴 JD 原文；保存不可变 JobRevision。
3. 整理岗位要求：从 JD 原文复制/选取关键要求，形成可编辑结构化行；最低可用实现为人工添加/编辑/删除草稿行，允许已有确定性提取或轻量候选辅助（不是硬依赖）。每行用户确认 requirement type、importance 等已有枚举；保留来源、未知信息，不捏造 JD 没说的内容。确认 JdAnalysis。
4. 使用已确认 JD 分析生成 skill mapping draft；看要求与候选名称、置信度和依据，人工审核、补映射或保留未映射；确认 active。
5. 选择同一工作台中的已确认画像修订与 JD 分析；生成 Gap draft；读五类差距、证据、原因、建议并确认；返回后或刷新仍可重开相同结果。
6. 当画像修订、JD、映射、目录、证据状态等上游发生变化时，按现有 freshness/错误契约提示旧结果和重新生成路径；不悄悄覆盖历史。

用户不需要 SQL、DevTools、终端、复制 UUID、读 JSON 或提供 LLM key。空态指向下一步。后端真实持久化。测试使用合成数据，真实简历由用户运行时私下填写，不能进入 Git。

### 2.2 非目标（不阻断）
自动投递、招聘站抓取、职业推荐/路径规划、全功能简历编辑器、PDF/DOCX、Career Pack/export、模型自动分析质量竞赛、多租户/公网部署、复杂 Agent 与队列、全量补证 N01/上游 157 行、修改既有归档证据。不删除现有功能，不更改历史结论。发现与本轮主流程实际相关的正确性缺陷则修复。

## 3. 任务 DAG、工作量及开发顺序

```mermaid
flowchart LR
  A["01 基线与实际契约"] --> B["02 Profile"]
  A --> C["03 JD 输入与确认"]
  C --> D["04 Skill Mapping"]
  B --> E["05 Gap Analysis"]
  D --> E
  E --> F["06 真浏览器闭环、回归、Git交付"]
```

| 任务 | 需求 | 优先级 | 依赖 | 估计开发净工时* | 可验收输出 |
|---|---|---|---|---:|---|
| 01 基线、安全 Git 收口、接口盘点 | NFR | P0 | 无 | 1–2h | 确认有效基线、缺口清单、启动成功 |
| 02 Profile 选择/创建/修订/确认 | FR-01 | P0 | 01 | 2–4h | 可填写技能与证据、确认并刷新读取 |
| 03 JD 原文/要求录入与分析确认 | FR-02/03 | P0 | 01 | 4–8h | Job/Revision/JdAnalysis/Requirement 真持久化 |
| 04 技能映射审核 | FR-04 | P0 | 03 | 2–4h | 无 UUID 输入，从 confirmed JD 到 active mapping |
| 05 Gap 结果与行动建议 | FR-05/06 | P0 | 02,04 | 2–4h | 五类结果与证据、确认、freshness |
| 06 串联、回归、交付 | NFR | P0 | 05 | 2–4h | 从 UI 零业务对象闭环、测试、文档、push |
| 合计 | | | | 13–26h | 一轮任务书交付 |

*仅规划估算，非实测或承诺，优先复用现成组件与服务；若已有实现满足直接验收、不为工时重新开发。单执行端建议 01→02→03→04→05→06；02 与 03 理论可并行，本轮不要求多 agent。03 为风险/工作量最大项，优先消除其接口缺口。每任务独立 commit 或有理由合并；可提前推送已完成切片，最终 06 必须 push。

## 4. 任务详情（按顺序执行）

### 01 — 基线与启动（MVP-JD-CORE-01）
- 核对实际 repo、branch/upstream/远端 HEAD、dirty files、现有 task/CI。预审上一轮有效 v1.5 源码、测试与必要文档；若未提交则先用单独 commit 收口已确认归属于该项目的有效变更；不盲目暂存所有旧归档、临时输出/用户业务数据。不改历史包；不重复已提交的修改。若本地远端分叉不能安全快进，报告并保留现场。
- 安装/启动使用仓库已有命令和 lockfile，不无故升级。检查 health 与 PostgreSQL 连接；自动化只指向 `workbench_test`，不读真实数据作为夹具。记录起点 SHA、测试环境、现有路由（实际 OpenAPI/代码）、现有 UI、各任务 REUSE/FIX/NEW。
- 更新根 `AGENTS.md`，将任务书及本轮简短设计/回执放 `docs/mvp/`（如果项目已有对应目录，沿用）。可将四份 MVP 文档和 DAG 纳入 docs/mvp 供后续引用，不重写冻结设计。
- 对 JD 先做明确契约小表：实际 P1 schema/路由/仓储、写入事务、版本/状态、幂等、错误，未有接口时执行 03 建议。最小基线验证：现有 Profile/Skill/Gap 定向测试 + health；全量回归留到 06，避免每步重跑。
- 验收：真实 repo 基线与当前差异可复查；已识别保留项/需新增项；当前分支可启动；如需基线提交，完成并保留 SHA。

### 02 — Profile 可编辑与确认（MVP-JD-CORE-02）
**优先位置（以实仓为准）：** `apps/web/src/components/ProfileTab.tsx`、`lib/api.ts`、`i18n/messages/zh-CN.json`；必要 API 修复 `apps/api/app/api/career_profiles.py`、`services/career_profiles.py`。复用 `test_p3_profiles_api.py`、`test_p3_m1_pure.py`。
- 列表/选择、创建 title；新 draft revision 表单至少 headline/summary、技能目录搜索/选择、理论与实践自评（0..4 或未填写，null≠0）、用户自述证据 note/support_role，拓展既有经历/教育/目标字段若现成组件可复用；不把完成完整履历当硬前置。
- 技能用 `GET /skills` active 条目选择，保存实际 skill_id，由 UI 持有；允许回读完整修订、保存新版修订（沿用后端状态机，不原地修改 confirmed）及 confirm。已有 profile 内容保真，不因新简化表单清空未编辑的其它子行。
- 证据说明明确是用户声明，不显示「系统验证用户能力」。保留已有 evidence 引用及两轴语义；可先仅用户自述以降低依赖。
- 接口（base=/api/v1）：`POST/GET /career-profiles`；`GET /career-profiles/{profile_id}`；`POST/GET /career-profiles/{profile_id}/revisions`；`GET /career-profile-revisions/{revision_id}`；`POST /career-profile-revisions/{revision_id}/confirm`。以 M1-01～08 实际 DTO 为准（创建修订是完整版本）。
- 验收：UI 新建画像→选择技能→录入等级与自述→保存 draft→确认→刷新仍读取；空 title/非法等级/重复点击和跨 owner 的现有校验保持；可通过选择器获得已确认 revision_id 供 05 使用，非复制手填。

### 03 — JD 输入与要求确认（MVP-JD-CORE-03）
**重点开发项。** 实仓已存在 JD router 则复用；如 v1.5 状态确无接口，新增最小 P1 API/Service/UI 纵切片。拟新增 `api/jobs.py`、必要的 `api/jd_analyses.py` / services、Web JobTargetTab 或同等组件；复用 `domain/jd`、`repositories/jobs.py`、既有错误/幂等 helpers、事务和主 app router，文件名按实际约定。无理由不改 DB schema、不加 LLM。

**建议端点**（仅在冻结 P1 无既定对应端点时采用；如已有端点则记录实际路径，不另建平行接口；统一 /api/v1）：

| 用途 | 建议 method/path | 最小行为 |
|---|---|---|
| 岗位创建与选择 | POST /jobs；GET /jobs；GET /jobs/{job_id} | title 必填，持久化已有模型支持的元数据；详情/列表以可安全显示的字段为主 |
| JD 正文与版本 | POST /jobs/{job_id}/revisions；GET /jobs/{job_id}/revisions；GET /job-revisions/{revision_id} | 持久化 raw_jd、已有 content_hash/metadata，读取已保存正文仅详情；不改旧版本 |
| 要求分析草稿 | POST /job-revisions/{revision_id}/analyses；GET /job-revisions/{revision_id}/analyses；GET /jd-analyses/{analysis_id} | 创建 manual draft + requirements，同一事务；版本列表/详情 |
| 分析确认 | POST /jd-analyses/{analysis_id}/confirm | 按 P1 生命周期确认，满足条件方可供 M2 生成；已有 confirmed 不变更正文 |

- 用户最小表单：Title、原文（非空、现行大小约束），公司/地点/来源按现行字段或合法 metadata；可在一个 UI 步骤顺次调用现有端点，不需合并 API。原文保留不自动改写、不抓取链接；允许复用已存在 JD。
- Requirements 编辑区（保存前本地草稿可任意修改）：用现有 schema 的 `name, capability_key, category, description, technologies, requirement_type, requirement_type_source, importance, source_type, sort_order` 等字段与实际校验/来源语义。用户可添加/删除/改行；从原 JD 选取/复制要点，来源若为推断必须按 P1 标记，未注明必需/优先用合法 unspecified/unknown；不能无依据把 requirement 写成 required、把字符串冒充技能 ID。使用现有枚举和验证器。不要要求用户填内部 key；采用服务端既有稳定 key 生成逻辑或受控归一化/冲突校验，并保留用户可识别名称。未知项按契约记录，不以凭空默认填满。
- 如无现有提取能力，人工结构化输入即 MVP 硬要求；可用确定性的按行候选作为便捷项（不自动确认），其准确度不阻塞交付。不把无 API key 当 BLOCKED；不新增外部调用。
- 写入与确认：遵循现有 Job/JobRevision/JdAnalysis 状态/版本/唯一约束、来源字段与锁顺序；创建草稿一并存 requirements、非法行全回滚，分析确认必须有有效要求。对同一版本草稿修改，以 P1 实际允许方式（既有 draft update 或新 draft）实现；confirmed 不可原地覆盖；JD 更新后提供新 revision/分析途径，M2、M3 现有 freshness 机制能正确识别。注意 M2 与 M3 的并发事务使用 jd_analyses 行锁和现有 advisory 约定；JD 新写路径不能形成逆序或绕过一致性。
- 所有 mutation 分配合法 `Idempotency-Key`，复用现有 operation scope/请求哈希/成功摘要、相同 key 相同请求重放、变更 body 使用新 key，失败不写 ledger；必要时最小扩展白名单。写响应只概要；详情 GET 才返回 JD/requirement 正文，错误固定 code/message/request_id，不泄露请求体。P1 工作区共享，无 owner 字段/身份注入，不宣称多租户认证。不要改 P3 冻结操作。
- 真实 API 集成测试 `test_mvp_jd_api.py` 或实仓命名：从 POST Job 到 confirmed Analysis，全链通过 HTTP；GET 断言原文、版本、requirements、字段来源；confirmed analysis 能走现有 M2 generate。负向覆盖空白原文、非法/重复 requirements、失败事务回滚、同 key 重放/冲突、不存在 ID、无合法状态的 confirm、draft analysis 进入 M2 被拒、新版本不覆盖旧数据。可以额外测单元，**不能只用 ORM 插入构造本轮 JD 主链测试**。
- 验收：用户直接粘贴合成 JD，手动整理至少五个要求，保存并确认后可刷新选择该分析进入 04。无 DB seed/UUID 复制/模型 key。

### 04 — 映射审核与确认（MVP-JD-CORE-04）
**复用位置：** `MappingTab.tsx`、`SkillsTab.tsx`、`lib/api.ts`；`api/skill_mappings.py`、`services/skill_mappings.py`；既有 `test_p3_skills_api.py`。
- 从已确认 JD 分析选择/进入（显示岗位名、分析版本、状态）；调用 generate、版本列表、详情；以 `GET /skills` 构建可搜索 active skill selector，禁止要求手输入技能 UUID。
- 使用现有规则展示 Requirement 名称、技能、置信度、映射依据、review status。适用动作 `approve/reject/select` 严格按行合法状态；可选多个 active 技能，未选择的候选按 R21 既有历史规则保留。无候选 `unmapped/not_required` 可 select 也可保留，不伪造匹配。
- `needs_review` 未清空不得确认；异常目录冲突必须修复后重新 generate，不能假装审核成功；按真实接口错误码/expected_updated_at 处理 stale/conflict。确认后 active，只读历史；旧 active 由现有服务替换为 superseded。显示 Requirement 级统计与行级统计各自口径。
- 既有端点：`POST/GET /jd-analyses/{analysis_id}/skill-mappings`；`GET /skill-mapping-sets/{set_id}`；`POST /skill-mapping-sets/{set_id}/rows/{row_id}/review`（返回受影响要求全部 rows+summary）；`POST /skill-mapping-sets/{set_id}/confirm`。
- 验收：从 03 已确认结果出发可生成，至少实际审核/人工 select 一项，保留一项未映射；列表可追溯到 JD，同一需求未被静默丢弃。未处理审核、过期目录拒绝且可重新生成；不重复产生请求。

### 05 — Gap Analysis、可读结论与动作（MVP-JD-CORE-05）
**复用位置：** `GapTab.tsx`、`Workspace.tsx`，`api/gap_analyses.py`、`services/gap_analyses.py`、`test_p3_gap_api.py`、`test_p3_gap_pure.py`。
- 已确认 Profile revision 和 confirmed JD analysis + active mapping 为本轮主流程前置。已有 draft preview 保留，但不得在此主路径与 confirmed 混淆。调用 `POST /gap-analyses`（body: `career_profile_revision_id, jd_analysis_id`）；服务端选 active mapping，不接受前端冒充结果。使用 `GET /gap-analyses/{id}?include_freshness=true` 的 freshness 字段，按实际 response/pagination 读取 items 和 recommendations； `POST /gap-analyses/{id}/confirm` 按冻结状态机。支持历史列表与只读快照诊断。
- 不改冻结 M3 的五类分类/阈值/证据充分性规则，仅把它们展示为面向用户的列表/卡片：

| item_kind | 页面中文 | 推荐下一步 |
|---|---|---|
| no_gap | 满足当前要求（非系统验证） | 无，按既有规则 |
| skill_gap | 技能等级不足 | 提升对应能力并补充证据 |
| evidence_gap | 证据不足 | 补充相关、可归属的支持材料 |
| info_unknown | 能力信息待补充 | 声明/评估理论或实践水平 |
| requirement_unresolved | 岗位要求尚未映射 | 返回映射审核，非技能缺失 |

- 每项显示 Requirement 原名/类型/重要性、目标技能（未映射为空）、理论与实践的当前值/阈值、reason 与证据来源/角色；**分别显示事实有效性及用户归属两轴、support_limit_reason**，不使用合并布尔冒充验证。显示后端已有四类 recommendation，按源行对应展示，优先重要岗位要求；不生成综合百分比、虚构经历、成功率或新 LLM 评分。分页结果与全量 summary 不混口径。
- 确认后持久化，重新打开/刷新可读，旧分析过期不静默改历史、明确提示重新选择/生成。错误详情可折叠，普通用户可理解。
- 验收：来自 02/03/04 的真实对象生成并确认分析；五类结论在合成场景有真实断言，未知等级不折算为 0；未映射不生成技能级结论、非本人证据不算能力支撑。上游发生实际变化后 UI 显示 stale 并提供可走通的恢复路径（重选/重生成）。跨 owner Profile/Gap 404 保持。

### 06 — 主流程串联、最终验证、Git 交付（MVP-JD-CORE-06）
- 将四个阶段串成最小工作台入口（可重用 Tab，不强求重做路由/设计系统）：选画像→选岗位/JD→映射→分析；各步显示业务对象名+状态，前一步输出作为下一步真实输入，刷新从 API 恢复，而不仅依赖内存/本地伪状态。
- 真实浏览器自空业务对象或新的合成数据开始：通过 UI 创建画像、修订、确认；录入 JD、整理要求、保存并确认；生成映射、处理审核、确认 active；生成 Gap、查看理由与建议、确认、刷新。允许技能目录 seed 及测试实例启动，但不得 DB seed 一份已确认 JD / Gap 当成操作结果。保存可重放脚本/CI 与少量合成截图（只做必要证据）。
- 完成 §5 验收测试/§6 最终门；只修本轮相关缺陷，历史问题保留已知风险。同步最小用户使用说明（实际启动命令、入口、示例、遇到未映射/stale 怎么做）；如已确认的核心场景失败必须修复或如实 PARTIAL。
- 将源代码、测试、必要文档与 AGENTS、回执显式暂存，commit + push，远端 SHA 核实。回执中附完整 SHA 与实际远端检查并区分仓内回执的代码 SHA、最终文档提交 SHA（避免自引用）。

## 5. 验收矩阵：用户任务真实可完成

### 5.1 合成端到端场景（固定可重现，按种子技能现实名/别名选择）

岗位名：合成后端开发工程师（演示）。JD 原文：

> 必须熟练使用 Python 开发；具备 PostgreSQL 数据库实践；熟悉 FastAPI 框架；掌握 Redis 缓存；了解特殊内部流程「ZXQ-内部规则-演示」。以上内容仅为合成测试岗位。

创建 5 个独立 Requirement，前四项映射到对应种子技能；设置现有合法的 `required + high`（为 3/3 阈值，明确用户在整理页选择；原文不直接给等级，级别是用户确定的分析参数，记录合法来源）。第五项采用不会匹配 seed 的合成名字/key，保留为 unmapped。画像与预期：

| 要求 | 合成画像声明 | 预期 item_kind | 建议 |
|---|---|---|---|
| Python | 理论 4、实践 4，加本人自述 primary（按冻结有效性及归属规则可支持） | no_gap | 无 |
| PostgreSQL | 理论 1、实践 1 | skill_gap | develop_skill_and_evidence |
| FastAPI | 理论 4、实践 4，无支持证据 | evidence_gap | provide_supporting_evidence |
| Redis | 画像没有该技能声明 | info_unknown | declare_or_assess_skill |
| ZXQ-内部规则-演示 | 不强行匹配 | requirement_unresolved | complete_skill_mapping |

合成样本使用真实合法 seed 目录；若实际别名匹配不同，UI 人工 select 对应目录技能，至少一项用 UI 实际审核（例如对未映射但明确属于 PostgreSQL 的表述进行 select），保留第五项未映射。预期 summary：requirement_count=5、matched_requirement_count=4、unresolved_requirement_count=1、item_total=5、五种 item_kind 各 1、recommendation_total=4；若样本使用一对多映射，请另列期望，不混淆 Requirement 和 item 数。冻结 M3 支持条件若要求另一合法证据，则 UI 录入该证据并解释来源，不能修改规则以得到 no_gap。

### 5.2 本轮最小验收用例（全部实测，不重抄历史 279 行）

| ID | 层级 | 硬性验收 |
|---|---|---|
| MVP-A01 | 真浏览器 | 全新合成 Profile 创建、编辑技能/自述、保存 draft、confirm；刷新读取，状态与等级正确（FR-01） |
| MVP-A02 | API + 真浏览器 | UI 创建新岗位、录入原文、添加/编辑结构化 requirement、confirm；API GET 证明真实持久且来源正确（FR-02/03） |
| MVP-A03 | API | 空白 JD、非法 requirement 或重复唯一键、无有效要求的确认等拒绝/回滚；同 key 同请求重放，同 key 异请求冲突（FR-02/03） |
| MVP-A04 | 真浏览器 | 从已确认 JD 选择进入 Mapping，处理一项真实审核/人工 select，保留未知项、active 确认，不手工填 UUID（FR-04） |
| MVP-A05 | API/组件 | draft JD 不能生成映射、needs_review 未完不能确认、目录/version stale 失败不损坏状态且可重新生成（FR-04） |
| MVP-A06 | API + 真浏览器 | 上述 5 个结论和 4 建议有精确断言；源 Requirement、技能、理论/实践比较、证据两轴、建议可见；confirm 成功，刷新重开结果（FR-05/06） |
| MVP-A07 | API/浏览器 | 新确认画像修订或合法替换 active mapping 后旧 Gap 详情派生 freshness=false/对应 changed_inputs；尝试确认过期 draft 得正确 409，UI 可重新生成（FR-05） |
| MVP-A08 | API | 用另一合法 owner 配置访问 Profile/Gap 404/列表隔离，P1/M2 工作区共享语义不被改变；伪造 owner 请求被拒，错误无正文 |
| MVP-A09 | 真浏览器/组件 | 空态、加载、表单错误、重试、重复点击、状态跳转中文且可操作；主流程无未捕获异常，无默认暴露 UUID/原始技术 JSON 为操作表单；同一个明确操作不因连点生成多版本 |
| MVP-A10 | 真浏览器 | 从入口开始 1→4 串联，不依赖 DevTools/SQL/手抄 UUID/LLM key；已有项目其它 Tab 可正常切换；记录实际用时（目标熟悉用户 10 分钟以内，不将估计写成实测） |
| MVP-A11 | 回归/Git | 现有自动化测试/质量门通过，实际日志/退出码；本任务书变更完成 commit、push、远端 SHA 验证 |

允许每项同时由可靠自动化 + 浏览器步骤证明；不要求给每 ID 单独造日志。必须说明何种证据实际证明何种验收；非实测填 NOT RUN / BLOCKED，真正失败填 FAIL，不能把 pytest PASS 代表所有浏览器检查。A01–A11 全实测通过且 push 完成时报告 MVP-JD-CORE DONE；否则报告 PARTIAL/BLOCKED、具体未完成与恢复条件。历史 D05/上游状态不作为本轮 A01–A11 的数量或替代项。

## 6. 最终质量门（以仓库真实脚本/环境为准）

执行端实际检查 pyproject/package.json 和项目运行文档；以下是 v1.5 已用或本轮所需门槛，不能凭空声明运行。命令必须从相应目录、现有虚拟环境/DB guard 中运行；Windows PowerShell 可采用仓内现有方式。

- API 定向（02–05 各自）：`python -m pytest <modified/new test files>`，既有 `tests/test_p3_profiles_api.py`、`tests/test_p3_skills_api.py`、`tests/test_p3_gap_api.py`、`tests/test_p3_gap_pure.py` 和 JD 新测试；必要时加现有 D05 相关测试节点。守住已有任务特性与 pytest fixture 的测试 DB guard。
- 最终 API：`python -m pytest` 全量一次，`ruff check app tests`、`ruff check .`、`ruff format --check app`、`mypy app`；实仓若用 module/venv 路径，按现有命令执行；有迁移则验证 upgrade 与受影响约束（测试 DB）。
- Web：沿用真实包管理器和 scripts，执行 i18n 生成/检查、typecheck、lint、Next build、现有 Node tests（如 v1.5 的 `node --test`）。增加关键交互/请求构造/状态恢复回归，复用真实测试设施，不仅对 mock 页面截屏。
- 真 E2E：现有 Chrome CDP/真实 API+Web+workbench_test 或现成等价自动化，A01/A02/A04/A06/A07/A09/A10。确保新建 JD 来自真实 UI；记录对应实际 HTTP 状态、服务端对象与刷新结果；数据库只用于断言或参考数据初始化，不用来绕过业务步骤。
- 验证敏感数据未写入 Git：显式暂存清单、`git diff --cached --check`、审查 staged diff。历史 warnings 可保留并记录，新的重要 warning 按影响处理。不得为追零警告任意升级依赖。

## 7. 本轮提交与回执

按优化 `AGENTS.md` 进行。建议 commit 切片（不要求恰好六个、不得空提交）：
- 如果上一轮有效工作尚未提交：`chore(p3): checkpoint verified v1.5 changes`（独立基线）
- `docs(mvp): establish JD core execution baseline`（01）
- `feat(mvp): complete profile editor and revision confirmation`（02）
- `feat(mvp): enable JD input and requirement analysis confirmation`（03）
- `feat(mvp): connect JD skill mapping review`（04）
- `feat(mvp): present actionable gap analysis`（05）
- `test(mvp): verify browser JD core workflow` / `docs(mvp): record delivery`（06）

每项通过定向验证再提交；可以按 01→03→05 等已完成切片提前 push 方便审阅，但必须最终 push 到配置好的跟踪分支。禁止提交真实业务内容/密钥/DB dump；勿盲目 `git add -A`；不 force push、不重写历史、不丢掉未提交用户文件。当前分支为 main 且 origin/main 为既有流程时推 main；保护规则或网络冲突需报告，不能伪称成功或绕过策略。

### 7.1 唯一必要回执

建议文件 `docs/mvp/MVP_JD_CORE_EXECUTION_RECEIPT_v1.0.md`（如仓库已有相应目录沿用）。精简但足够复核：

1. 任务书名称/版本；repo、branch、开始/结束时间、执行端、起始 HEAD 和 baseline checkpoint commit。
2. 任务 01–06 实际状态与文件/需求 ID；JD 端点实际路径、关键契约差异/ADR（若有）、实际用户入口和启动/使用步骤。
3. A01–A11 测试状态，实测命令/退出码/统计、browser trace 或脚本位置、故障→修复→复测（仅实际发生），未跑及原因。
4. 已知局限（包括人工整理 JD；尚无材料生成/导出；历史 N01/B01/B02 与证据缺口仍独立存在），MVP 本轮与正式生产的边界，不反复复制授权历史。
5. Git commit 列表（完整 SHA）、业务代码最终 SHA、剩余工作树状态及下一步建议。仓内回执先提交；最终消息另附 `git rev-parse HEAD`、`git push` 实际 exit、`git ls-remote origin refs/heads/<branch>` 的远端 SHA、是否相同或可证明包含该提交。
6. 若曾失败、无法推送或主链未通过，报告真实 PARTIAL/BLOCKED 与具体恢复方案；能独立安全交付的通过切片先 push，不能标 DONE 即使历史测试已通过。

用户只需查看一份回执、实仓 commit diff、可复现浏览器流程；不再强制全量旧验收材料 zip 或逐行重建矩阵。

## 8. 停止点与下一目标

完成 A01–A11 并 push 后结束本轮，汇报可用入口与分支/SHA，便于架构审阅者直接检视仓库。下一轮优先从确定的 Profile/JD/Mapping/Gap 快照生成可编辑、事实有来源的 Career Pack（简历针对性要点、面试准备、Markdown 导出），不是本任务书的隐含工作；如剩余时间，用于修复本轮主链问题而非扩张范围。
