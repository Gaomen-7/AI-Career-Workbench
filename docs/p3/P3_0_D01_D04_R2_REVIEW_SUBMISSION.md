# P3_0_D01_D04_R2_REVIEW_SUBMISSION

- 阶段：P3.0 Architecture & Design — **R2 定向整改交付回执**
- 日期：2026-12-18
- 触发依据：System Architect《P3.0-REVIEW-R1 — D01 / D04 定向设计整改》
- 仓库：`D:\Project\AI Career Workbench`；分支 `main`；基线 `7e0a9bc7c82695f4c42f250d9170b1864f54d96c`（= `origin/main`）；数据库基线 P2 Migration `0006`
- 当前状态：**等待架构师 R2 定向复审**；未启动 D02/D03/D05，未启动 P3.1，**不宣布 P3.0 Design Freeze**

## 1. R2 文档（已生成，R1 原样保留为审查历史）

| 任务 | R2 文档 | R1 历史文档（未改动） | 核心整改 |
|---|---|---|---|
| D01 | `docs/p3/P3_M1_CAREER_PROFILE_DESIGN_R2.md` | `docs/p3/P3_M1_CAREER_PROFILE_DESIGN.md` | 关闭 D01-F01～F05；落实 O-01～O-07；保留九表结构；每项整改含正向/反向/边界测试设计 |
| D04 | `docs/p3/P3_FRONTEND_ZH_CN_I18N_R2.md` | `docs/p3/P3_FRONTEND_ZH_CN_I18N.md` | 关闭 D04-F01～F04；落实 I-01～I-07 与统一术语；统一 `apps/web/scripts/check-i18n.mjs` 目录定义；零新增依赖、未改前端代码 |

附带新建任务登记：`docs/p3/P3_0_TASK_REGISTRY.md`（D02-A 纳入 D02；登记 D05-G01～G07；D02 继续等待 D01-R2 复审；D03、D05 保持 Blocked）。

## 2. 新增 ADR 与 ADR 索引

保留 ADR-P3-001～006 现有正式编号（文件与内容未改动）；新增 5 份 Accepted ADR：

| 正式编号 | 标题 | 文件 |
|---|---|---|
| ADR-P3-007 | 设计与执行职责分离，不建设 Coding Runtime | `docs/adr/ADR-P3-007-design-execution-separation-no-coding-runtime.md` |
| ADR-P3-008 | 文件包优先的外部 Agent 交接 | `docs/adr/ADR-P3-008-file-package-first-agent-handoff.md` |
| ADR-P3-009 | Blueprint 与 P2 Project 生命周期分离 | `docs/adr/ADR-P3-009-blueprint-project-lifecycle-separation.md` |
| ADR-P3-010 | 可替换 LLM Provider | `docs/adr/ADR-P3-010-replaceable-llm-provider.md` |
| ADR-P3-011 | 已发布 Blueprint 和任务包不可静默覆盖 | `docs/adr/ADR-P3-011-published-blueprints-task-packages-immutable.md` |

- ADR 索引：`docs/p3/P3_ADR_INDEX.md`，登记正式编号 ↔ 提案编号 ↔ 文件 ↔ 状态 ↔ 来源（ADR-P3-001～011 全部登记；说明 001～006 编号保留、007～011 按提案标题一一对应归档、P1/P2 历史 ADR 未动、编号治理规则与下一个可用编号 ADR-P3-012）。

## 3. 整改矩阵（D01-F01～F05 / D04-F01～F04）

### 3.1 D01-R2 整改矩阵

| 整改项 | 整改内容摘要（R1 → R2） | 文档章节 | 测试设计（正向/反向/边界） | 预期结果摘要 |
|---|---|---|---|---|
| D01-F01 证据分级/反升级/事实验证 vs 能力证明 | 废除 E0–E4 序数分级；改为两个正交非序数轴：`evidence_channel`（user_declaration / user_provided_material / user_project_contribution / engineering_record）+ `referenced_fact_verification`（仅工程记录取 P2 `unverified/source_checked/system_verified/rejected/stale`，其他 `not_applicable`）；禁止来源语义升级；`system_verified` 只证工程事实，不证明用户能力；不存在 `system_verified` 评价来源；M1 不产出加权/总分；`rejected`/`stale` 保留但不计当前有效支持 | §6（6.1–6.4）、§5.9、§5.8 | §18.1：T-F01-P1/P2（正向）、T-F01-N1/N2/N3（反向）、T-F01-B1/B2/B3（边界） | 派生仅输出通道+事实验证状态，无能力已验证字段/分数；`system_verified` 工程证据不改变评价来源、不升级用户能力；rejected 不计支持、stale 标过期；非法 origin/kind 目标不匹配被 422/CHECK 拒绝 |
| D01-F02 理论/实践分别定义、允许未知等级声明 | 分别定义理论 0–4 与实践 0–4 语义锚点；两维度独立可空且无大小关系；删除 `profile_skills` 与 `skill_assessments` 的 at-least-one CHECK，允许两项均 NULL（未知等级声明/结论未知）；NULL≠0，禁止 COALESCE 折算 | §7（7.1–7.4）、§5.7、§5.8 | §18.2：T-F02-P1/P2/P3（正向）、T-F02-N1/N2/N3（反向）、T-F02-B1/B2/B3（边界） | 理论=1/实践=3、双 NULL、单维度及 0/4 边界均接受；-1/5/重复技能/折算 NULL→0 被拒绝或断言失败 |
| D01-F03 跨修订引用、父版本归属、归档门控、并发控制 | 新增父版本规则（同画像、`parent.version<version`、非自引用、非当前 draft）及 DB CHECK `parent_revision_id<>id`；CR-01～CR-14 跨修订引用校验矩阵（评估/证据/经历同修订、同技能归属）；完整归档写门控表（archived 仅纯重激活 200、其余写 409 `profile_archived`、重放存储响应）；并发：统一锁顺序（先锁画像行）、`expected_updated_at`+`409 version_conflict`、`updated_at` 严格单调、唯一约束兜底、子行仅随修订事务写入、幂等复用 `idempotency_records` 与 operation 命名 | §8（8.1–8.5）、§12（CR-01～CR-14）、§5.2、§5.1 | §18.3：T-F03-P1/P2/P3（正向）、T-F03-N1～N6（反向）、T-F03-B1～B4（边界） | 同画像早期父版本接受、跨画像/未来/当前 draft 父版本 422；跨修订引用 422；archived 写 409、纯重激活 200；并发创建/确认/归档串行化无 500/无部分更新；同 key 重放、异 hash 409 `idempotency_conflict`；旧令牌 409 `version_conflict` |
| D01-F04 M1 修订指纹 vs M3 输入指纹职责 | 明确 M1 `content_fingerprint` 仅覆盖 M1 修订快照（含新增 precision/is_current 字段，按固定键 canonical JSON+SHA-256，不含时间戳/change_summary/目录字段/P2 状态/JD/映射/规则）；M3 `input_fingerprint` 由 D03/M3 计算，至少显式含 M1 revision_id+指纹、job_revision_id、jd_analysis_id、taxonomy_version、mapping 版本、rule_version、P2 引用对象状态快照；二者禁止互替；给职责边界表 | §9（9.1–9.3）、§8.5 | §18.4：T-F04-P1/P2（正向）、T-F04-N1/N2/N3（反向）、T-F04-B1/B2/B3（边界） | DB 重算 M1 指纹一致；P2 证据状态/目录字段变化不改 M1 指纹；M3 外部输入变化必改其 `input_fingerprint` 且不得复用 M1 指纹；precision day/month 不同则指纹不同；null 与空串不同 |
| D01-F05 评价来源权限与日期精度 | 评价来源权限矩阵：`self_declared`（用户随修订创建、服务端置 origin）、`rule_based`（仅内部 RuleAssessmentService 无公开 HTTP 端点、rule_version 必填）、`manual_review`（用户显式复核动作、rule_version NULL）；公开输入 `extra=forbid` 不含 origin/rule_version；无 `system_verified`；日期精度模型：DATE + `day/month` 精度列、month 规范化当月 01 日并 CHECK、`is_current` 区分至今与未填写、起止顺序 CHECK；`TIMESTAMPTZ` 仅系统时间；Git 原始时间不在 M1 存储 | §11、§10、§5.3–5.5、§5.8 | §18.5：T-F05-P1/P2/P3（正向）、T-F05-N1～N4（反向）、T-F05-B1～B3（边界） | 公开请求伪造 origin/rule_version 422；无公开 rule_based 端点；month 非 01 日/日期精度不成对/`is_current=true` 带 end_date 被拒；end>=start、闰日、同月同日边界正确；未知 end 与至今可区分 |
| O-01～O-07 落实 | 7/7 全部给出裁决并登记：owner_id 冻结列+服务端配置来源（O-01/O-07）；每 owner 至多一个 active 画像部分唯一索引（O-02）；目录受控 `seed`/`curated_import`，不开放用户自建，种子归 D02-A（O-03）；不做第三方核验（O-04）；无导出/删除，未来独立 ADR（O-05）；指纹职责分离（O-06） | §17（台账）、§5.1、§5.6、§6.3、§9、§13、§14、§16 | 覆盖于 §18 各 F 项及 §18.3/§18.4 | 7/7 CLOSED；无遗留 O 项 |

### 3.2 D04-R2 整改矩阵

| 整改项 | 整改内容摘要（R1 → R2） | 文档章节 | 测试设计（正向/反向/边界） | 预期结果摘要 |
|---|---|---|---|---|
| D04-F01 中文错误回退、未知枚举、敏感信息保护 | 三级回退：已知 code 查 `errors.codes` 中文；未知 code 若符合 `^[a-z][a-z0-9_]{0,63}$` 显示通用中文+安全 code，否则通用中文；非 ApiError 映射固定中文网络/意外错误；**界面永不渲染后端原始 `message`/异常对象/堆栈**，不回显用户输入；`request_id` 仅合法时折叠技术信息中展示；未知枚举经 `^[a-z0-9][a-z0-9_.-]{0,39}$` 清洗后才回退"未知状态（code）"，否则仅"未知状态"；原始技术 JSON 默认折叠并标注 | §9（9.1–9.3）、§7 | §16.1：T-D04-F01-P1/P2（正向）、T-D04-F01-N1/N2/N3（反向）、T-D04-F01-B1/B2/B3（边界） | 已知码展示中文；未知码/网络错误不泄露英文 message/SQL/输入；原型键/非法码/非法 request_id 安全回退或丢弃；非法枚举显示"未知状态"且不原样回显；`validation_error` 不回显 loc/input/msg |
| D04-F02 TypeScript Compiler API AST 文案检查 | 改用已有 `typescript` devDependency（`createRequire` 解析）+ `ts.createSourceFile`/`ts.parseJsonText`/`ts.forEachChild` AST 遍历；规则集 AST-CAT-1～3（JSON 重复键/空消息/枚举数组/占位符）、AST-JSX-1（任意非空白 JsxText 报错）、AST-JSX-2（可见属性/组件 props 字面量）、AST-JSX-3（JSX 表达式子字面量）、AST-STR-1（非 i18n 源码 CJK 字面量，注释不进 AST）、AST-KEY-1/2（动态 `t()` 禁止、`enumLabel` group 静态）、AST-CALL-1（占位符实参与目录一致）、AST-IMP-1（禁止直接 import 消息 JSON/`dangerouslySetInnerHTML`）；诊断含文件:行:列，退出码 0/1/2，`--json` 可选；零新增依赖 | §12（12.1–12.4）、§5 | §16.2：T-D04-F02-P1（正向）、T-D04-F02-N1～N6（反向）、T-D04-F02-B1～B3（边界） | 合规组件 0 违规；硬编码 JSX 文本/属性/子表达式/动态键/未知键/占位符不匹配/重复键/对象型枚举均报错退出 1；**注释中中文不报错**（证明 AST 而非正则）；纯空白、技术属性、`src/i18n` 与 `scripts` 排除不误报 |
| D04-F03 统一消息目录、枚举顺序、动态键、占位符校验 | 统一 `zh-CN.json`：消息嵌套对象、枚举全部为有序数组 `[{value,label}]`（数组顺序唯一权威，禁止对象枚举/组件排序/常量 map）；错误码键规则且不含 `{message}`；占位符 `{name}` 语法/三层校验（TS 编译期参数类型 + AST 静态校验目录与调用实参 + 运行时 dev 报错不白屏）；动态键仅允许 i18n 内部封装的 `enumLabel`/`errorMessageForCode`（安全正则+自有属性查找），组件 `t()` 必须静态字面量且不得直接 import JSON | §6（6.1–6.2）、§7 | §16.3：T-D04-F03-P1/P2（正向）、T-D04-F03-N1/N2/N3（反向）、T-D04-F03-B1/B2/B3（边界） | `enumOptions` 严格按目录数组顺序；`tsc` 对键/占位符参数报错；目录重复枚举值/缺 label/占位符非法被 AST 拦截；`__proto__`/`constructor` 不被误命中；数字 0 正常替换、缺失参数不白屏 |
| D04-F04 区分 DATE / TIMESTAMPTZ / Git 原始时间 | 三类类型分离：`formatCalendarDate`（DATE 无时区，按 `YYYY-MM-DD` 拆解 + UTC 显式时区格式化，month 精度输出 `YYYY/MM`，null→未填写，非法→日期无效）；`formatInstant`（带偏移 ISO 瞬间，固定 `DISPLAY_TIME_ZONE="Asia/Shanghai"`、24 小时制，不随浏览器时区）；Git 原始时间以 Unix 秒+记录时区为主展示，可读补充仅按记录 `±HHMM` 换算并标注"按提交记录时区"，负秒有效、非法 tz/秒仅保留原始值，禁止混用前两者；commit message 原样展示；数字/字节 Intl 规则与 0/空值区分 | §8（8.1–8.5）、§10.2、§15 | §16.4：T-D04-F04-P1/P2/P3（正向）、T-D04-F04-N1/N2/N3（反向）、T-D04-F04-B1/B2/B3（边界） | 非 UTC 环境下 DATE 不跨日回退、TIMESTAMPTZ 恒为北京时间；非法日期/无偏移时间返回固定中文错误、不出现 `Invalid Date`；Git 原始秒/时区不被覆盖，非法补充返回 null；闰日/至今 vs 未知/多 `TZ` 环境输出一致 |
| I-01～I-07 落实与统一术语 | I-01 统一术语表（Dossier=工程档案、页头"工程实践档案工作区"、中文字段名+代码括注、symlink/submodule 中文主标+括注、Fixture/Rule 中文基线）；I-02 错误码清单归属 D05（登记 D05-G06）+ 未知回退已闭环；I-03 metadata 改为"面向目标岗位的 AI 求职竞争力构建工作台"；I-04 Git 原始时间保留原始值+记录时区换算；I-05 固定展示时区 `Asia/Shanghai`；I-06 零新增依赖，`node:test` 内置夹具自测；I-07 枚举统一有序数组 | §10（10.1–10.2）、§15、§16 | §16.1–16.4 对应覆盖；I-01/03 以术语与文案清单核验 | 7/7 CLOSED；术语表与具体裁决可直接指导前端实施；无新增依赖；错误码总表归属 D05 已登记 |
| 脚本目录修正 | `apps/web/scripts/check-i18n.mjs` 明确位于 `src/` 之外、不打包；扫描根 `apps/web/src/**/*.{ts,tsx}`，排除 `src/i18n/**`、`node_modules`、`.next`、`dist`、`*.d.ts`；目录 JSON 路径 `src/i18n/messages/zh-CN.json`；`package.json` 未来新增 `check:i18n` 脚本；说明当前仓库无此脚本、本轮不创建 | §5、§12.1 | §16.2 T-B2 目录排除边界 | 目录定义无歧义；检查器不扫描 `src/i18n`/`scripts` 自身；不出现 R1 树状图 `src/scripts` 矛盾 |

## 4. 任务登记落实（§5 后续任务）

- 新建 `docs/p3/P3_0_TASK_REGISTRY.md`：
  - **D02-A 已纳入 D02**：Skill Catalog 初始种子词表、别名规范与 JD Requirement→Skill 确定性初映射规则（子任务，随 D02 交付文档章节/附录，不单独启动）；D02 状态继续 **Blocked：等待 D01-R2 复审**。
  - **D05-G01～G07 已登记**（OPEN，待 D05 关闭）：G01 归属/服务端隔离；G02 M1/M3 指纹契约衔接；G03 归档门控/并发/幂等 operation；G04 跨修订引用校验与错误码契约；G05 评价来源权限与内部规则通道；G06 日期精度 API 序列化与错误码中文目录清单；G07 迁移计划/受控入口/导出清除边界（含禁止复用 `t1_6b_upgrade_head=True` 入口）。
  - **D03、D05 继续保持 Blocked**；P3.1 LOCKED；本轮未提前执行 D02/D03/D05。

## 5. 尚未解决的问题与待确认事项

1. **架构师裁决逐条原文未随 R1 消息列出**：O-01～O-07、I-01～I-07 的逐条裁决原文、以及 D02-A / D05-G01～G07 的原始题面，在本轮消息与 `D:\Project` 可读文件中未检出；R2 已按 R1 列出的问题清单与本轮整改描述给出明确、可审查的裁决落地（D01-R2 §17 全部 CLOSED、D04-R2 §15 全部 CLOSED；D02-A/D05-G01～G07 已按编号登记题面）。若架构师原始裁决措辞/题面与登记不同，请以 R2 复审意见为准更新描述，编号保持不变。
2. **D01-R2 待确认细节**（均已给出推荐并写入 §20，非阻塞）：
   - U-01 建议错误码名（`parent_revision_invalid`、`cross_revision_reference`、`profile_archived`、`profile_conflict`、`skill_deprecated`、`skill_evidence_mismatch`、`assessment_mismatch` 等）最终以 D05-G04 错误码总表冻结为准。
   - U-02 业务日期 API 序列化外形（对象 `{"date","precision"}` 或平级字段）由 D05-G06 冻结。
   - U-03 `self_declared` 评价行由服务端自动由自评生成（推荐）或独立提交，由 D05-G05 二选一并测试。
   - U-04 `skill_catalog` 初始种子条目内容/数量由 D02-A 提案后审查。
3. **D04-R2 待确认细节**（均已给出推荐并写入 §18，非阻塞）：
   - U-I18N-01 `errors.codes` 全量最终键表与文案待 D05-G06 错误码总表。
   - U-I18N-02 Git 原始时间可读补充默认显示位置（主视图或详情）属 UI 开关，不影响 formatter 语义。
   - U-I18N-03 业务日期 API 字段外形待 D05-G06 冻结后对接。
   - U-I18N-04 AST 检查器可见属性/组件白名单实施时可扩充（只增不放宽硬规则）。
4. **本轮没有尚未关闭的设计缺口**（F01～F05、F01～F04 均有整改与测试设计）；上述均为需下游 D05/D02 或 R2 复审确认的接口/题面事项。

## 6. 变更文件清单（本轮新增；均为未跟踪 `??`）

**docs/p3/（新增 5 个，R1 两个保留未改）**

| 文件 | 字节 | 说明 |
|---|---|---|
| `docs/p3/P3_M1_CAREER_PROFILE_DESIGN_R2.md` | 67,189 | D01-R2 整改稿（R2 新增） |
| `docs/p3/P3_FRONTEND_ZH_CN_I18N_R2.md` | 52,381 | D04-R2 整改稿（R2 新增） |
| `docs/p3/P3_ADR_INDEX.md` | 5,782 | ADR 正式编号与提案编号索引（R2 新增） |
| `docs/p3/P3_0_TASK_REGISTRY.md` | 10,147 | P3.0 任务登记（本轮新增） |
| `docs/p3/P3_0_D01_D04_R2_REVIEW_SUBMISSION.md` | 19,971 | 本交付回执（本轮新增） |
| `docs/p3/P3_M1_CAREER_PROFILE_DESIGN.md` | 50,460 | D01-R1 审查历史（未改动） |
| `docs/p3/P3_FRONTEND_ZH_CN_I18N.md` | 45,240 | D04-R1 审查历史（未改动） |

**docs/adr/（R2 新增 5 个；ADR-P3-001～006 共 6 个未改动）**

| 文件 | 字节 |
|---|---|
| `docs/adr/ADR-P3-007-design-execution-separation-no-coding-runtime.md` | 2,387 |
| `docs/adr/ADR-P3-008-file-package-first-agent-handoff.md` | 2,323 |
| `docs/adr/ADR-P3-009-blueprint-project-lifecycle-separation.md` | 2,392 |
| `docs/adr/ADR-P3-010-replaceable-llm-provider.md` | 2,637 |
| `docs/adr/ADR-P3-011-published-blueprints-task-packages-immutable.md` | 2,301 |

- **tracked 修改文件数：0**（`git diff --stat` 为空）；P1/P2 源码、冻结契约、`0001`–`0006`、前端源码、`package.json`/锁文件、`docs/dev-log/` 均无任何改动。
- 未跟踪列表另含既有的 `.scratch/`、历史补丁/zip、`docs/dev-log/` 历史证据目录、R1 已创建的 6 份 ADR 与 2 份 R1 文档，均保留未清理。
- 前端 `apps/web/scripts/` 目录未创建（检查脚本仅存在于设计文档）。

## 7. 实际 Git 状态（2026-12-18 复审前采集）

| 项目 | 实际值 |
|---|---|
| `git rev-parse HEAD` | `7e0a9bc7c82695f4c42f250d9170b1864f54d96c` |
| 分支 / upstream | `main` / `origin/main`（`# branch.oid 7e0a9bc...`，`# branch.head main`） |
| Tracked 改动（工作区 vs HEAD） | **0 文件**（`git diff --stat` 输出为空） |
| Staged 改动（index vs HEAD） | **0 文件**（`git diff --cached --stat` 输出为空） |
| 未跟踪项 | 原有历史证据/补丁/zip + `docs/adr/ADR-P3-001`～`011`（11 份）+ `docs/p3/`（7 份，含本回执）；全部新设计文件均为未跟踪、未 stage |
| 是否执行 Git Add / Commit / Push | **否**（未执行任何 Git 写操作） |

## 8. 未执行操作声明

本轮严格在允许变更范围 `docs/p3/` 与 `docs/adr/ADR-P3-*.md` 内工作，**未执行**以下操作：

- 未修改 P1/P2 产品代码、测试代码、前端源码（`apps/web/src`）、`package.json`、锁文件或任何 npm 依赖；未创建 `apps/web/scripts/check-i18n.mjs`。
- 未修改冻结契约（`docs/p2/API_CONTRACT_P2_V1_R2.3.md`、`docs/DATABASE_SCHEMA_P2_T3_T5_PROPOSAL_R2.2.md`）、P1 设计文档、既有 ADR-P1/P2、Migration `0001`–`0006`。
- 未创建 ORM 模型、Alembic Migration `0007` 或任何迁移文件；未创建/修改 HTTP API 路由。
- 未修改 `docs/dev-log/`；未改动 R1 两份设计文档与 ADR-P3-001～006。
- 未执行 `git add`、`git commit`、`git push` 或任何其他 Git 写操作。
- 未连接数据库、未执行任何数据库查询/迁移/写入操作。
- 未启动 P3.1，未开始 D02（含 D02-A）/D03/D05，未宣布 P3.0 Design Freeze。
- 未删除/清理任何既有未跟踪历史证据文件。

## 9. 交付结论与下一步

- 本轮 R2 定向整改交付物已齐备：D01-R2、D04-R2、ADR-P3-007～011、`P3_ADR_INDEX.md`、`P3_0_TASK_REGISTRY.md` 与本回执。
- **在此停止，等待架构师对 D01-R2、D04-R2 及 ADR 归档补齐的 R2 定向复审**；在收到进一步裁决前不自动进入下游任务，不宣布 P3.0 Design Freeze。