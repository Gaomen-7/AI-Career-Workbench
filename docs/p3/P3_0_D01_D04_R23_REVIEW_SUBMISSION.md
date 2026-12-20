# P3.0-D01/D04 — R2.3 定向修订交付回执

- 回执：P3.0-D01/D04-R2.3 定向修订交付（DRAFT FOR ARCHITECT R2.3 REVIEW）
- 日期：2026-12-18
- 提交依据：System Architect《P3.0 Architecture Review — R2.2 定向复审》（2026-12-18）§二、§四、§六、§七：R2.2 裁决 **D01 FAIL / D04 FAIL**，退回 R2.3 定向整改；ADR Index v1.2 PASS、Task Registry v1.2 PASS；P3.0 Design Freeze NOT READY；P3.1 LOCKED。
- 执行角色：Coding Agent（仅按复审清单实施定向修订，不重新设计九表结构，不推翻 R2.2 已通过决定）
- 仓库基线：`D:\Project\AI Career Workbench`，分支 `main`，HEAD `7e0a9bc7c82695f4c42f250d9170b1864f54d96c`（与 `origin/main` 一致）；tracked 改动 0、staged 改动 0；新增/更新文件均未跟踪
- 阶段：P3.0 Architecture & Design（仅设计文档；未进入 P3.1）

## 1. 交付物清单（R2.3）

| 文件 | 类型 | 字节数 | SHA256 | 说明 |
|---|---|---|---|---|
| `docs/p3/P3_M1_CAREER_PROFILE_DESIGN_R2.3.md` | D01-R2.3 | 129284 | `1BFB1B208AD2751283D882EBE26FE77F12A250508068E8FFFC3F5BBAA1C91E8E` | 关闭 D01-R2.2-F15、F16；保留 R2.2 已通过的 F11～F14 |
| `docs/p3/P3_FRONTEND_ZH_CN_I18N_R2.3.md` | D04-R2.3 | 102043 | `541BE905C844F40086BBA11A49B2EC57FA82EF6B986EDB13585C479273173E7C` | 关闭 D04-R2.2-F15、F16；保留 R2.2 已通过的 F10～F14 |
| `docs/p3/P3_0_TASK_REGISTRY.md` | 任务登记 v1.3 | 21173 | `8363EB6C348F625510DAE8DFCC5F563725DFFF3E53EAEC6F1934A43945250373` | §1 说明改"以最新架构师复审裁决为准"；D01/D04 R2.3 待复审；D02-A 恢复权限与待审核隔离验收项；D05-G01/G06 同步日期范围与展示契约 |
| `docs/p3/P3_ADR_INDEX.md` | ADR 索引 v1.3 | 8288 | `DD4870DFD208C6E082C32213A8C9BACE6D520CAEFF254EC7BCCB7CED1E57A00E` | 仅补充 R2.3 审查稿引用关系；ADR 编号/状态（001～006 Accepted，007～011 Proposed，下一可用 012）未改 |
| `docs/p3/P3_0_D01_D04_R23_REVIEW_SUBMISSION.md` | 本回执 | — | — | R2.3 交付回执 |

**历史文件原样保留（未改动）**：D01 R1/R2/R2.1/R2.2；D04 R1/R2/R2.1/R2.2；回执 R2/R2.1/R2.2；`docs/adr/ADR-P3-001`～`011`；P1/P2 冻结契约、Migration `0001`–`0006`、`docs/dev-log/`、前端源码/依赖/锁文件、根目录历史 patch/zip 与 `.scratch/` 均未触碰。

## 2. R2.3 整改矩阵（逐项对应架构师 R2.2 复审）

| 编号 | 级别 | R2.2 复审问题 | R2.3 实际修改 | 落点 | 状态 |
|---|---|---|---|---|---|
| D01-R2.2-F15 | P1 | `referenced_fact_validity='unknown'` → `fact_valid_for_support=false`，但 `support_limit_reason` 优先级未覆盖，可能出现 `user_attribution_qualified=true` + `counts_as_capability_support=false` + `support_limit_reason=NULL` | ① `support_limit_reason` 新增 **`unknown_fact_validity`**；② 冻结优先级：`context_only` → 归属限制（`agent_reported_not_user_attribution` / `git_metadata_no_user_attribution` / `system_verified_fact_only` / `unknown_source_not_attributed`）→ `evidence_rejected` → `evidence_stale` → `unknown_fact_validity` → `NULL`；③ 新增全量不变量：`counts_as_capability_support=false` 时 `support_limit_reason` 不得为 NULL，`=true` 时必为 NULL；④ §6.5.3 第 5 条冻结 M3/D03 分别消费"事实未知"与"用户归属成立"；⑤ 矩阵新增 `user_uploaded + unknown + primary` 行；⑥ 新增 `T-F01-N8`（含 `context`、`user_declared` 变体及全量不变量断言）；⑦ §6.4 `unknown` 行与 §6.6 第 5 条同步 | D01-R2.3 §6.4、§6.5.2、§6.5.3、§6.6、§18.1、§19 | 已修订（待复审） |
| D01-R2.2-F16 | P1 | D04-R2.2 冻结业务 DATE 年份 1000–9999，但 D01-R2.2 §5.3/§5.4/§5.5/§10 未定义年份上下界，后端可能保存前端判非法的日期 | ① 统一 **1000–9999**，覆盖全部业务 DATE 字段（教育 `start_date`/`end_date`、工作 `start_date`/`end_date`、职业目标 `target_date`）；② DB CHECK：`ck_education_records_date_year_range`、`ck_work_experience_records_date_year_range`、`ck_career_goals_target_year_range`（`EXTRACT(YEAR FROM ...) BETWEEN 1000 AND 9999`，沿用 A-06 等价 Service+测试兜底，不得放宽）；③ §10 第 1 条明确服务端写入校验为强制层，422 **`date_year_out_of_range`**（先 month→01 规范化再校验），前端 formatter 仅展示层防御；④ §10 第 7 条 & §20 U-01 将年份边界与错误码纳入 D05-G06 契约；⑤ 新增跨层测试 `T-F05-B8`：`0999-12-31`/`0999-12` 拒绝（API/Service 422、DB CHECK 拒绝、D04 `common.invalidDate`），`1000-01-01`、`9999-12-31`/`9999-12` 接受且三层一致；⑥ §6.6 第 7 条同步；⑦ 任务登记 D05-G01/G04/G06 同步 | D01-R2.3 §5.3、§5.4、§5.5、§6.6、§10 第 1/7 条、§18.5、§20 U-01、§19；Task Registry §3 | 已修订（待复审） |
| D04-R2.2-F15 | P1 | `end_unknown`（`start != NULL, end = NULL, is_current=false`）仅"只显示开始日期"，未表达结束日期未知 | ① 冻结 `formatDateRange` 六行展示矩阵；② `end_unknown` 必显示 **`{起始} 至 结束日期未填写`**（示例 `2024/06 至 结束日期未填写`），**不得只显示开始日期**；③ 消息目录新增 `common.dateRange` / `dateRangeOpen` / `dateRangeEndUnknown` / `dateRangeStartUnknown` / `dateRangeStartUnknownOpen` / `dateRangeBothUnknown`，禁止硬编码，AST-CAT-3 占位符白名单同步；④ 保持 `open_ended` → `2024/06 至今`、`missing_start` 不生成虚假开始日期、`indeterminate` 按原精度并列且不宣称确定顺序；⑤ `T-D04-F04-B2` 扩展为完整矩阵断言（含源码无硬编码与组件不自行拼接）；⑥ D01 §10 第 3 条同步展示契约 | D04-R2.3 §6.1、§8.2、§12.3 AST-CAT-3、§16.4、§19；D01-R2.3 §10 第 3 条 | 已修订（待复审） |
| D04-R2.2-F16 | P2 | AST 来源追踪未覆盖解构赋值 `let status; ({ status } = project); return <span>{status}</span>;` | ① §12.2 来源追踪新增第 4 类**赋值形式**：解构赋值（`BinaryExpression` `=` + `ObjectLiteralExpression` 左值，含重命名 `({ status: s } = project)`）与普通赋值别名（`s = project.status`、索引赋值、链式），通过 TypeChecker 绑定符号映射源属性名；② 无法静态解析左值时 fail-closed；若实施无法可靠追踪则明确禁止该形式用于原始枚举字段；③ AST-TEXT-2/AST-TEXT-3 规则同步（新增 f 类及赋值来源）；④ 新增反向 fixture `T-D04-F02-N14`（5 个反向例 + 2 个 `enumLabel` 正向对照）；⑤ 既有 `enumLabel()` 正向用例（N11/N12/N13 等）保持通过 | D04-R2.3 §12.2、§12.3、§16.2、§19 | 已修订（待复审） |
| Task Registry §1 | P2（治理文字） | §1 当前状态表说明仍写"以架构师 R2 复审裁决为准" | 改为 **"以最新架构师复审裁决为准"**；并同步 D01/D04 历史状态链至 R2.2 FAIL → R2.3 待复审 | Task Registry §1 | 已修订 |
| Task Registry D02-A | P2（治理文字） | 权限检查项只列创建/编辑/废弃，未列 D01 §5.6 提到的"恢复"；待审核条目隔离需列为验收项 | ① 范围/作用域原则/复核清单均加入**恢复权限（`deprecated → active`，含前置条件与允许/禁止场景）**；② §2.1 新增第 5 条 **R2.3 验收项（待审核/未 `active` 条目隔离）**：未审核/非 `active` 不得被 M2 映射/M3 消费/出现在可选列表，若流程性审核不改持久化状态须明确消费门控与失败用例；③ D01 §5.6 第 2/6 条与 §17 O-03、§20 A-01 同步补"恢复"表述 | Task Registry §2.1；D01-R2.3 §5.6、§17、§20 | 已修订 |
| Task Registry G01/G06 | P2 | G01/G06 未同步日期范围及展示契约要求 | ① **D05-G06** 标题/内容扩展：业务 DATE 年份 1000–9999 纳入 API 输入校验与错误码契约（422 `date_year_out_of_range`；`0999` 拒绝、`1000`/`9999` 接受，不得仅靠前端）；`end_unknown` 展示口径"`{起始} 至 结束日期未填写`"；关闭判据加入 `T-F05-B8` 跨层测试与展示无冲突；② **D05-G01** 增加同步条款：年份边界 API 校验与错误码按 G06 统一执行，不因 owner 配置/隔离策略放宽；③ D05-G02/G04 同步引用 R2.3 与 `date_year_out_of_range`；④ D05-G05/G07 保持原样 OPEN | Task Registry §3 | 已修订 |

## 3. R2.2 已通过项保留声明（未重新开启）

以下内容本轮未改动或仅作引用版本号同步，继续按 R2.2 复审结论执行：

- D01：九表总体结构、多个 active 画像（O-02）、受控种子 + 用户自建（O-03）、P2 五种 `source_type` 原始语义继承、工程事实有效性与用户能力归属资格双维度模型（F11）、父版本选择算法与 R2.2 唯一事务/行锁顺序（F12）、日期精度区间比较与四种正常输出状态（F13）、用户自建目录作用域原则（F14）。
- D04：`enums.*` 与 `MessageKey` 分离（F14）、`TOP_LEVEL_NAMESPACES` 与 AST-CAT-5（F10）、AST Program + TypeChecker 检查方向、解构/索引/别名追踪（F11）、`formatUnixSeconds` BigInt 契约（F12）、`formatCalendarDate` 1000–9999 与 `setUTCFullYear`（F13）、`http_{status}` 模式与 `errors.codes` 键规则、零新增依赖、浏览器/运行时本地时区、B/KiB/MiB 1024 进制。
- 治理：ADR-P3-001～006 `Accepted`、ADR-P3-007～011 `Proposed`、下一可用 `ADR-P3-012`；ADR 状态未改。

## 4. 验证与未验证范围（如实声明）

| 项目 | 本轮实际执行？ | 说明 |
|---|---|---|
| 文档编辑与一致性自查（人工/Grep） | 是 | 已核对 R2.3 副本中 F15/F16 落点、引用与历史文件未改写；R2.3 文件均为新建，R2.2 及更早文件未覆盖 |
| 只读 Git 状态采集 | 是 | `git rev-parse HEAD` = `7e0a9bc7c82695f4c42f250d9170b1864f54d96c`；分支 `main`；`git diff --stat` 与 `git diff --cached --stat` 均为空（tracked/staged 改动 0）；新增 `docs/p3/` 文件为未跟踪 |
| `check-i18n.mjs` 实际运行 | **否** | 仓库中不存在该脚本；本轮禁止创建/改前端源码，检查器仅完成设计（含 R2.3 N14 与目录模板规则） |
| `tsc --noEmit` / `eslint` / `next build` | **否** | 未改前端源码；无代码验证对象 |
| 单元测试/集成测试/数据库测试 | **否** | 本轮仅设计文档；`T-F01-N8`、`T-F05-B8`、`T-D04-F04-B2`、`T-D04-F02-N14` 均为**待实施测试设计**，未执行、未声称通过 |
| 数据库连接/迁移/ORM 创建 | **否** | 未连接数据库，未创建 Migration `0007` 或 ORM |
| Git Add / Commit / Push | **否** | 未执行任何写 Git 操作，工作区保持 tracked/staged 干净 |
| 架构复审 | 待进行 | 本回执等待架构师 R2.3 复审裁决 |

## 5. 执行边界核对

- 仅新增/修改 `docs/p3/` 下 5 个文件（D01-R2.3、D04-R2.3、Task Registry v1.3、ADR Index v1.3、本回执）；未修改任何 P1/P2 源码、冻结契约（`docs/p2/API_CONTRACT_P2_V1_R2.3.md`、`docs/DATABASE_SCHEMA_P2_T3_T5_PROPOSAL_R2.2.md`、`docs/p1/P1_DESIGN.md`、`docs/p2/P2_DESIGN.md`）、Migration `0001`–`0006`、前端源码/依赖/锁文件、`docs/adr/ADR-P3-*`、`docs/dev-log/`。
- 未启动 D02/D03/D05/P3.1；未创建 ORM、Migration 0007、HTTP API；未宣布 P3.0 Design Freeze。
- 所有新增设计约束（`unknown_fact_validity`、`date_year_out_of_range`、`common.dateRange*`、AST 赋值追踪）均为**设计契约**，须在后续授权阶段实现与测试；本回执不声称已实现。

## 6. 等待架构师 R2.3 裁决

- 请求复审对象：`P3_M1_CAREER_PROFILE_DESIGN_R2.3.md`、`P3_FRONTEND_ZH_CN_I18N_R2.3.md`、`P3_0_TASK_REGISTRY.md`（v1.3）、`P3_ADR_INDEX.md`（v1.3）、本回执。
- 当前状态维持：D01/D04 待 R2.3 复审；D02/D02-A、D03、D05 Blocked；D05-G01～G07 全部 OPEN；ADR-P3-007～011 Proposed；P3.0 Design Freeze NOT READY；P3.1 LOCKED。