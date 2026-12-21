# AI Career Workbench — MVP Application Ready 执行任务书 v1.0

日期：2026-12-21  
执行端：DeepSeek v4.1-1214（实仓开发代理）  
仓库：https://github.com/Gaomen-7/AI-Career-Workbench  
任务编号：MVP-AR-01～06  
目标：**从一份新 JD 的已确认 Career Pack，形成可直接投递的、用户确认的定向简历（Markdown + 可打印 PDF），并进行基础面试问答准备；完成正常开发环境的回归收口。**

## 1. 当前基线与边界

依据执行端回传的 MVP_CAREER_PACK_EXECUTION_RECEIPT_v1.0.md、ADR-MVP-002-career-pack-persistence-and-export.md 及 MVP_JD_CORE_USER_GUIDE_v1.0.md：
- 本轮报告远端 main / HEAD：`63e690b998f13140b97f32381eb0cb176becd861`，push exit 0；代码/测试提交为 dd27c61、0e45c0f、f72f3ad。
- 本地 workbench 已前向迁移至 0010_mvp_career_pack（32 表，21 条技能 reference seed，seed 幂等）；workbench_test 独立。
- 真浏览器 CP E2E 254 PASS / 0 FAIL（41.1s），旧 JD CORE E2E 134 PASS / 0 FAIL（24.3s）；后端 targeted 154 PASS；全量 783 PASS / 3 FAIL / 0 SKIP；旧 13 FAIL 和 4 SKIP 已报告通过；全量 ruff 因历史未跟踪 pytest 临时目录报错。
- CP 已有四区段、来源引用、确认/编辑/导出、owner、锁和 freshness。CP 使用单表 career_packs、版本状态 draft/confirmed/superseded、只允许 confirmed fresh 导出。每个 Gap item 对应四个 block；20 blocks 是 5 个 item 的合成样本，不是任意 JD 的固定数量。
- 当前仅基于附件与交付消息审阅，不冒充独立源代码/远端/测试核验。执行端必须读取当前仓库、确认真实起点与所有被冻结的 P1/P2/P3/M4 相关契约。以下建议路径是候选，不擅自另建平行模块。

阶段决策：上轮业务闭环已报告完成，工程仍 PARTIAL。本轮按 AGENTS.md 正常推进，不再等待历史验收大包。旧 3 个失败和 ruff 应在本轮收口；若确实无法复现或修复，保留 PARTIAL 与证据，但不阻断互不依赖的产品工作。

## 2. 产品范围与最小用户流程

用户在正常工作台：选择岗位和已确认画像 → JD 结构化 → 映射 → Gap → CP → 点击「制作定向简历」→ 选择可引用真实经历/技能、填写缺失个人联系信息、编辑与确认 → 预览、导出正式简历 Markdown 或浏览器打印为 PDF → 返回内部的「面试准备」逐题练习并记录本人回答。

核心区分：
- Career Pack 是**个人准备材料**（可能包括未映射要求、缺口、学习计划等）；即便 existing external 模式最小披露，依然不是正式简历。现有 CP 导出不改其冻结含义，UI 文案可明确「求职准备材料，非投递简历」。
- Resume 是**用户选择后对外投递的个人履历**：仅显示本人选择要公开的基本信息、求职意向、真实技能、教育/工作/项目经历等；不得自动带入 Gap 分类、证据原文、内部 ID、隐藏诊断、面试问题、学习计划、待填提示及未经选择的资料。
- Interview 是私有准备记录，从 CP 的通用问题/回答框架出发；用户自行录入真实回答、练习状态及待补充内容。不将回答自动加入简历。
- 不强制引入 LLM；未提供的信息明确待填写/省略，禁止虚构经历、成果、年限、规模、证书或技能熟练度。用户自述不是系统验证。
- 本轮仅最简洁单列 A4 可打印模板、Markdown、一种内部问答练习流程；暂不做 DOCX、完整 ATS 自动评分、自动投递、自动抓取招聘站、语音模拟、外部模型调用、多租户或生产发布。已有架构如已实现相关能力，优先复用，不额外扩张。

## 3. DAG 与工时

```mermaid
flowchart TD
  A["AR-01 回归环境收口/实仓盘点"] --> B["AR-02 定向简历内容与版本"]
  B --> C["AR-03 简历编辑、预览与确认"]
  C --> D["AR-04 Markdown 与打印 PDF"]
  A --> E["AR-05 内部面试练习"]
  D --> F["AR-06 真实闭环验收与 Git"]
  E --> F
```

| ID | 任务 | 依赖 | 估算净工时 |
|---|---|---|---:|
| AR-01 | 正常 Python/pytest 文件系统及质量门、现行设计盘点 | — | 1–3h |
| AR-02 | 定向简历结构、来源选择、持久化与版本 | 01 | 3–6h |
| AR-03 | 中文简历编辑、内容检查、确认/刷新 | 02 | 3–5h |
| AR-04 | 独立简历 Markdown 与 A4 打印 PDF | 03 | 2–4h |
| AR-05 | 内部面试问答练习与记录 | 01 | 2–4h |
| AR-06 | 从新 JD 到可投递简历的真实 E2E、文档、push | 04,05 | 2–4h |
| 合计 | | | 13–26h |

估算不是实测。单执行端依序 01→02→03→04→05→06；05 的实施尽可能复用 CP 页面/版本机制，不引入评分器或复杂模拟面试 Agent。每个安全切片可独立提交推送，最终必须 push。

## 4. 执行任务

### AR-01 — 基线、回归环境收口及产品契约复查

1. 按 AGENTS 确认实际 repo、branch/upstream、HEAD、fetch 后远端、dirty state、上轮最终提交包含关系；保留用户未跟踪历史文件。不修改之前的原始证据。
2. 读取现行冻结设计与代码，尤其 Profile 的教育/工作/项目/技能实际 DTO 与证据字段、Gap 五类结果、Career Pack 及 ADR-MVP-002 的 JSONB 快照、状态机、锁与幂等。查是否已有简历/档案/面试相关域、端点、导出政策；先 REUSE，再 FIX/NEW。不重复建通用画像产品或复制 CP。
3. 在同一正常解释器/文件系统及隔离的 workbench_test 下解决三个失败：
   - tests/test_d05_evidence_recorder.py::test_hook_boundary_setup_fail_and_skip_teardown
   - tests/test_d05_evidence_recorder.py::test_hook_boundary_db_to_offline_cross_node
   - tests/test_d05_evidence_recorder.py::test_hook_boundary_same_session_multinode_append
   优先将子进程 cwd、PYTHONPATH、明确 pytest rootdir/临时根目录限定为合法项目/隔离测试目录，核对不会遍历 Windows C:\Documents and Settings junction。若 CI 正常可证明环境差异，先用 CI 定向复测。只有真实原因确认后做最小 fixture/运行器修复；不得弱化四态、DB 隔离、归档保护、节点证据等断言，不加无依据 skip/xfail。复测旧 13 节点与 4 symlink/junction 用例，不把一个解释器通过和另一解释器通过简单相加冒充单环境全绿。
4. pytest 临时根使用明确临时工作路径（仓外/已忽略专用测试目录）；对历史未跟踪 apps/api/pytest-of-admin/** 审查后可仅清理本轮确认为可再建的测试生成物，不能删用户其他文件。或只对明确生成目录采用最小 ignore/exclude（不隐藏源码/测试）。确认原样命令 ruff check . exit 0。
5. 若失败可独立修复则先 commit；若不能解决，记录运行命令/实际失败节点、stdout 摘要、恢复条件，保持 PARTIAL，不耽误后续安全功能。
6. 纠正用户指南中固定 20 blocks 的歧义，并检查迁移/launch 命令可执行。后续如需 0011 等迁移，对有真实数据的开发库安全备份后前向升级；自动化仅 workbench_test，绝不重置 workbench。

### AR-02 — Resume 最小数据契约与可追溯生成

先复用已有简历/档案模型及冻结契约。如果无适用持久化能力，最小新增 Resume artifact（与 career_packs 区分），按真实架构确定表/DTO/API；必要时 Alembic 新增表，禁止无理由修改 CP 0010 或新建平行 Profile。

- 基于当前 owner 的 confirmed + fresh Career Pack（再核对其 Gap/Profile/JD/Mapping），保存稳定来源引用、输入指纹与快照版本。创建为 draft；引用合法、输入状态由服务端验证；不能仅信任前端提交的任意 source id 或 no_gap 判定。
- 最小简历结构：姓名（用户填写/明确选入）、联系方式（自愿填写并明确可对外披露）、目标岗位/个人简介、技能、工作/项目、教育（按实际 Profile 字段支持情况）；至少支持姓名/联系方式、摘要、技能和一段经历，其余可选。无数据时可省略，不生成假公司/学校/时间；用户也可手动录入真实经历，标注为本人自述。
- 候选区内部展示与 JD 匹配的已声明技能、已有实际经历/证据，并明确来源；将 CP 中可用于履历的 supported/已有声明候选单独筛选。不得自动将 required JD 知识、skill_gap、evidence_gap、info_unknown、requirement_unresolved、generic_example、suggestion 改写成「已掌握/已完成」。CP user_edited 内容只作为编辑过的未经验证候选，不能依据旧 provenance 把新主张变成验证事实。
- 明确用户选择每个拟公开项；内部来源/提醒与对外简历正文分离。生成的语句只能重组已存在事实或待填写模板，禁止创造数字、年限、认证、项目成果。人工新增/编辑保存原始建议来源和 user-declared 状态；后端验证数据形状、归属、长度、并发字段。
- 复用 draft/confirmed/superseded、版本、owner、lock order、幂等键、expected_updated_at、事务回滚、错误码与 freshness 设计。确认历史不可原地改写；新版本按现行状态机。上游变化后持久快照不覆写；过期 draft 不得当作当前材料确认/导出，历史可读但不能伪装为最新。默认遵循现有 CP confirmed+fresh 导出政策。
- 候选路由，仅在无等价冻结 API 时采用：POST/GET /api/v1/resumes（create body 指定 confirmed CP id；list owner 范围）；GET/PATCH /resumes/{id}（草稿编辑、freshness）；POST /resumes/{id}/confirm；GET /resumes/{id}/export?format=markdown；打印视图访问已确认且新鲜版本的已过滤外发 DTO。实际路由依实仓。写请求幂等、权限和状态验证同既有契约，禁止绕过 P3 原有个人数据导出禁令；新增合法端点按明确白名单和 ADR 登记。
- 存储/日志最小披露：不重复保存无需留存的 raw JD 或联系方式到快照/日志；确需保存简历原文仅在 owner 范围受控查询，日志不输出正文、个人信息或证据。所有 API 输入按现行 Pydantic/TS strict 校验。所有个人数据只在本地，不自动外传。

验收：API 真实生成、持久化、读回、幂等/冲突/回滚、owner 404、上游不合法拒绝；可证明来自哪些合法来源，缺失/未映射没有被伪装为事实。

### AR-03 — 简历编辑、选择与确认界面

- 从「求职材料」confirmed + fresh 详情直接进入「制作定向简历」；新增 Tab/子视图以实际工作台结构为准。无前置对象时展示可操作导航；目标岗位、简历版本及 freshness 清晰可见。
- 左侧/上部为内部素材选择（真实技能、经历、源摘要与待核实提醒），右侧/下部为可编辑简历及外发预览；移动布局不要求左右并列。字段允许添加/移除/排序，选入的正文与源引用关联，来源诊断不出现在外发预览。
- 中文表单支持姓名、自愿联系方式、个人摘要、技能、经历/项目与教育（可选），合理空态；未填项可明确留空，不强行编造。不要求复制 UUID、原始 JSON；使用所选当前业务对象。确认前显示待核对的用户声明提示，不让此提示混进正式简历。
- 按既有幂等、加载/错误/重试、双击防重复、乐观并发与保存/刷新恢复。已确认只读；重新编辑通过新版本；离开未保存有提示。既有 Profile/JD/Mapping/Gap/CP 不受影响。
- 若目前技能目录 21 条不足以覆盖新 JD，先核查现有 SkillsTab 自建/审核能力是否可用；若已有可用则提供导航。否则将目录扩展登记为后续小任务，本轮保留未映射语义，不强行匹配、漫无目标扩大词库。

验收：从新确认 CP 创建简历，选择真实素材、补充一条本人声明、删除一个不希望公开项目、保存刷新、确认；确认前后外发预览与持久数据一致，历史不可被静默修改。

### AR-04 — 正式简历 Markdown 与 A4 打印 PDF

- 提供独立于 CP 的外发简历渲染器：只有明确选择且已保存确认的简历字段。默认不含 raw JD、Gap 分析/五类标签、CP/面试/学习计划、证据原文、来源内部 IDs、owner、未填提示或系统生成说明；正文中由用户主动写入的信息须在预览中明确可见。
- UTF-8 Markdown 可下载；文件名安全、固定或受控用户名称，不使用任意路径、原始 JD 或内部 ID 作为标题；安全转义，禁止 Markdown/HTML/脚本注入执行、远程资源自动请求、任意文件访问。无网络外传。
- A4 PDF：优先复用已有导出基础设施；否则实现专用无导航打印视图与 CSS @media print/@page，让用户在浏览器「打印 / 另存为 PDF」。用户手动确认保存，不引入服务端 PDF 引擎或复杂依赖。浏览器自动化真正生成并检查合成 PDF（页数、文本、无截断或工作台导航），允许复用 Chrome CDP printToPDF；若受环境限制，具体记录手动打印检查与未执行自动化原因。
- 采用简洁单列、可选空段省略、黑白可读、适当分页，中英文正常，链接/联系方式可读；避免两栏或插图导致溢出。超过一页内容自然分页，不为一页硬缩小到难读。
- 预览与实际 Markdown/PDF 来源相同，经服务端重新确认其权限、版本和 freshness；用户打印操作之前明确可审阅。若已打开打印页后上游变化，页面复查/重新打开按契约拒绝 stale；不承诺能撤回已主动下载的文件。
- 不增加自动投递/发送。CP 的 Markdown 仍可作为内部准备材料；UI 提醒「投递请使用定向简历」。

验收：从已确认简历下载真实 .md 并生成实际 PDF；中文、长内容分页、链接及空段正确；外发内容精确匹配用户选择；负向验证无默认泄露内部数据、非法状态/跨 owner 不可导出。

### AR-05 — 私有面试问答练习

- 在现有 CP interview_prep 中为每个关联的可读岗位问题展示通用回答框架、对应需求/Gap 及来源；选择一题开始练习，允许用户填写本人的 STAR（情境/任务/行动/结果）或自由文本回答、私人待补充笔记。
- 最小状态：未练习 / 已练习 / 待完善（不引入系统对用户的主观等级、成功概率或 AI 打分）。空白回答不可假装为已完成；用户确认保存后可刷新重开；通用示例与本人回答明确区分。
- 优先复用 CP 已有结构版本/另有面试记录模块（若适用），但不要将回答混进外发简历，不得修改 confirmed CP 的已有内容。若需新持久记录，采用最小独立记录并关联 CP/问题稳定 ID/owner；只保存相关状态和回答，使用既有并发/隔离契约。不要用 localStorage 存放私人面试原文。若上游 CP stale，历史练习仍作为历史可读，并标识旧岗位版本；不把旧题/回答自动迁入新版本。
- 对照未映射、skill_gap、证据不足项可提供内部改善建议，但禁止建议用户虚构答案。明确「待自行核实、无法回答可留空」，不伪造经验。采访练习不生成自动投递材料。
- 验收：真实浏览器选择一道岗位题、填写合成回答、保存练习/状态、刷新重开；另一个 owner 不可访问，未填写状态保持正确，回答不出现在正式简历文件中。无模型密钥或语音依赖。

### AR-06 — 真实端到端、最小回归、文档与 Git

- 从空业务对象/新的合成对象开始实际浏览器创建 Profile、JD、映射、Gap、CP，并生成定向简历，在 UI 选择/编辑/保存/确认后下载 .md 和实际确认 PDF 可打印。再进行一道内部面试练习并重开；不要预先 seed 已确认的业务对象替代用户操作，允许目录 seed。复用现有 e2e_jd_core.mjs/e2e_career_pack.mjs。
- 合成样本沿用五类 gap，额外提供一项本人自述练习项目及姓名等全部合成数据；选入 Python 已声明事实，不将 PostgreSQL 等低等级/未知能力写成已熟练，明确排除至少一项材料。编辑后的本人声明与旧来源不混淆。增加第二种 JD 或长经历打印样本，验证任意 item 数量而非硬编码五项/20 blocks。
- 测试至少包括下列验收矩阵；跑现有全量 pytest、ruff check app tests、ruff check .、ruff format --check app、mypy app；Web check:i18n/typecheck/lint/build/Node；旧 JD CORE、CP E2E 和新 Application Ready E2E。实际命令以 repository 为准。若迁移验证 upgrade/约束以及测试库回滚（不对真实开发库破坏式回滚）。本轮旧 recorder 三节点与旧 13/4 在同一环境复测。
- 安全前向迁移正式本地 workbench（存在真实数据时先安全备份、验证恢复路径；禁止提交备份、真实数据）；更新真实启动命令与用户指南、打印操作和「CP 内部分析 vs 对外简历」边界。正常 API 仅 loopback；测试库 guard 不变。
- 最终使用合成数据运行（不得提交真实简历、真实 JD、面试回答、.env、密钥、raw logs）。文档与证据精简，一个执行回执，一个可重放脚本、少量合成截图和 Markdown/PDF 示例。若 Git 远端不支持 push 按既有流程如实说明，不得假称已推。

## 5. 验收矩阵

| ID | 场景与实测要求 |
|---|---|
| AR-A01 | 旧三 recorder 节点 + 旧 13 fail/4 skip 同一正常环境复测；ruff check . 原命令成功；真实剩余项逐条标明 |
| AR-A02 | confirmed fresh CP → Resume：服务端 owner/来源校验、幂等、合法状态、回滚、持久化，防伪造 source refs |
| AR-A03 | 五类 Gap 场景：只选已有真实事实；未知/不足/未映射等不写成技能已掌握；用户编辑为未经验证的本人声明 |
| AR-A04 | 真实浏览器创建、筛选、编辑、保存在服务端、刷新恢复、确认只读、冲突、空态与重试 |
| AR-A05 | Markdown 下载内容与预览一致、UTF-8、可读文件名；区别内部 CP 与正式投递文档 |
| AR-A06 | A4 打印/PDF 实际生成验证中文、长段分页、无导航/变形/截断；外发文本无未选材料、内部诊断及问答；安全输入与导出权限 |
| AR-A07 | 真实上游变化后旧简历显示 stale，拒绝不合法确认/导出，生成新版本不覆写旧快照 |
| AR-A08 | 内部问答真实录入、保存/刷新、练习状态、历史版本与 owner 隔离；不加入外发材料 |
| AR-A09 | 原 JD CORE / CP 真浏览器 E2E 通过，新 JD→正式简历→面试练习真浏览器 E2E 通过；实际代码/API 数据状态、无 SQL 业务预置或 UUID 手填 |
| AR-A10 | 正常开发库可运行、测试 guard 保持、迁移/seed 验证、最终全量质量门/回归、commit+push 与远端 SHA 核对 |

所有必测通过且推送完成才标 DONE；环境、权限、访问或关键缺口未执行则 PARTIAL/BLOCKED。避免重新开历史 P3.1 全量审计。只有确实发现影响产品主链/数据/安全的问题才修本轮相关实现。

## 6. 提交、回执与执行端交接

按现行 AGENTS：显式路径暂存、审查 staged diff/--check、无敏感数据；每个独立可验收切片可单独 commit。建议 feat(mvp): add traceable resume documents；feat(mvp): render application-ready resume export；feat(mvp): persist private interview practice；test(mvp): verify application ready workflow；docs(mvp): record delivery。正常 main/tracking branch 执行 git push，并 git ls-remote 确认最终远端 SHA 与 HEAD 相同或包含最终提交。禁止 force push、reset/clean、盲目 git add -A。

回执建议 docs/mvp/MVP_APPLICATION_READY_EXECUTION_RECEIPT_v1.0.md：基线/远端/HEAD/dirty state，01～06 与 A01～A10 状态；实际新增/复用契约、迁移/打印策略、启动入口/用户步骤；命令、exit、实际计数、3 个 recorder 与 ruff 剩余项及恢复条件；证据、commit 本轮列表、最终实际 push/远端 SHA（仓内回执避免自引用，最终消息补充）。无需大量历史证据 ZIP。

**给 DeepSeek v4.1-1214：** 将任务书放入实际仓 docs/mvp/，直接按依赖顺序执行，常规功能、测试、commit/push 不重复请求许可。以实仓设计与代码为权威；不重做已完成的 Career Pack，重点为真正的对外简历与少量内部面试练习。若已有等价模型则复用；严格保留 source provenance、owner、版本、freshness、用户自述非验证、工作库隔离。能安全通过的成果及时推送，在回执中明确独立未完成与恢复条件，不以环境归因为由宣称全绿。

本轮结束后优先进入真实 JD 使用反馈与产品收尾：补齐确实卡住求职的画像/技能录入、必要文档格式和使用体验；不默认开启复杂 Agent、自动投递或公网部署。
