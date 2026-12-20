# P3_0_D01_D04_R21_REVIEW_SUBMISSION

- 回执日期：2026-12-18
- 阶段：P3.0 Architecture & Design — R2.1 定向整改（仅设计文档）
- 仓库：`D:\Project\AI Career Workbench`，分支 `main`
- 实测 Git HEAD：`7e0a9bc7c82695f4c42f250d9170b1864f54d96c`（`main` = `origin/main`）
- 数据库基线：P2 Migration `0006`（16 张业务表）；本轮未连接数据库
- 整改依据：System Architect《P3.0 Architecture Review — R2 定向复审》§二、§三、§四、§五、§六、§七
- 当前裁决：D01-R2 FAIL、D04-R2 FAIL、ADR-P3-007～011 原则接受（正式接受状态待 PO 记录核验）、D02/D02-A Blocked、D03/D05 Blocked、P3.0 Design Freeze NOT READY、P3.1 LOCKED
- 本轮结果：提交 **D01-R2.1**、**D04-R2.1**、更新 **ADR-P3-007～011 接受依据与状态**、补充并更新 **`docs/p3/P3_ADR_INDEX.md`（v1.1）**、更新 **`docs/p3/P3_0_TASK_REGISTRY.md`（v1.1）**；等待架构师 R2.1 定向复审

## 1. R2.1 文档与历史保留

| 文档 | 路径 | 说明 |
|---|---|---|
| D01-R2.1 | `docs/p3/P3_M1_CAREER_PROFILE_DESIGN_R2.1.md` | 基于 R2 定向修订；保留九表总体结构，无新增表 |
| D04-R2.1 | `docs/p3/P3_FRONTEND_ZH_CN_I18N_R2.1.md` | 基于 R2 定向修订；零新增依赖，未修改前端源码/锁文件 |
| D01-R1（历史，未改） | `docs/p3/P3_M1_CAREER_PROFILE_DESIGN.md` | 原样保留 |
| D01-R2（历史，FAIL 记录，未改） | `docs/p3/P3_M1_CAREER_PROFILE_DESIGN_R2.md` | 原样保留 |
| D04-R1（历史，未改） | `docs/p3/P3_FRONTEND_ZH_CN_I18N.md` | 原样保留 |
| D04-R2（历史，FAIL 记录，未改） | `docs/p3/P3_FRONTEND_ZH_CN_I18N_R2.md` | 原样保留 |
| R2 回执（历史，未改） | `docs/p3/P3_0_D01_D04_R2_REVIEW_SUBMISSION.md` | 原样保留 |

## 2. ADR 归档与索引

### 2.1 ADR-P3-007～011 接受依据与状态更正

- `docs/adr/ADR-P3-007-design-execution-separation-no-coding-runtime.md`
- `docs/adr/ADR-P3-008-file-package-first-agent-handoff.md`
- `docs/adr/ADR-P3-009-blueprint-project-lifecycle-separation.md`
- `docs/adr/ADR-P3-010-replaceable-llm-provider.md`
- `docs/adr/ADR-P3-011-published-blueprints-task-packages-immutable.md`

处理结果：

- 实质决策内容未改；五份 ADR 均新增「接受依据与状态说明（R2.1 治理更正）」。
- 核实结果：在 `docs/p3/`、`docs/adr/`、`docs/dev-log/` 及本轮交接材料中**未检出 PO 对 ADR-P3-007～011 的正式接受记录**；R2 文件自标 `Accepted` 不能代替审批。
- 状态由 `Accepted` 更正为 **`Proposed`（架构师 2026-12-18 R2 复审原则接受；正式 Accepted 待 PO 正式接受记录核验）**；待 PO 正式接受记录归档后由治理流程更新为 `Accepted`。
- ADR-P3-001～006 保持原正式编号、原文件与原 `Accepted` 状态，未丢失已批准历史决策。

### 2.2 `docs/p3/P3_ADR_INDEX.md`（v1.1，实际文件随本轮交付）

- 实际文件路径：`docs/p3/P3_ADR_INDEX.md`（已创建并更新，非仅回执声明）。
- 登记 ADR-P3-001～011 正式编号与提案/来源编号对应关系（一一对应，无改号、无重号）；ADR-P3-001～006 为 `Accepted`，ADR-P3-007～011 为 `Proposed`（原则接受待 PO 核验）。
- §1.2「ADR 接受依据核验」明确区分 001～006 的既有接受依据与 007～011 待 PO 正式接受记录；§2 下一可用编号为 `ADR-P3-012`；§3 增列 R2.1 设计文档引用关系。

## 3. D01-R2.1 整改矩阵（7/7）

| 序号 | 架构整改项 | 级别 | 整改结果 | 对应章节 | 测试设计（预期） |
|---|---|---|---|---|---|
| 1 | **恢复 O-02：允许多个 active 画像** | P0 | 删除 `uq_career_profiles_active_per_owner` 与 `profile_conflict`；改为普通索引 `ix_career_profiles_owner_status`；允许同一 owner 多个 active，创建/纯重激活不因已有 active 冲突 | §5.1、§8.3、§8.4、§17 O-02、§20 U-01 | `T-F03-P4`：同 owner 创建 A、B 均 active，归档 A 后在 B 存在时重激活 A 均成功；无 active 唯一约束/`profile_conflict` |
| 2 | **恢复 O-03：受控种子 + 用户自建** | P0 | `origin IN ('seed','user_created')`；`seed` 内部受控维护，`user_created` 允许用户自建；创建/审核/别名/去重/分类流程由 D02 设计（D02-A 纳入 D02） | §5.6、§17 O-03、§20 A-01；任务登记 §2.1 | 模型层接受两种 origin；`T-F03-*` 目录校验用 `user_created` 条目合法；D02-A 范围复核为种子 + 用户自建治理 |
| 3 | **D01-R2-F06：完整继承 P2 证据来源语义** | P0 | 透传 P2 `source_type` 五值原始语义，不新增/改 P2 验证状态与 Evidence 模型；`agent_reported` 即使关联 `system_verified` 工程事实也不证明用户本人完成工作；`support_role=context` 只提供背景、禁止直接计入能力充分性；定义派生 `counts_as_capability_support` 与 `support_limit_reason`（`context_only`/`agent_reported_not_user_attribution` 等）；M3 强制使用该资格 | §5.9、§6.2–§6.6、§9.2、§18.1 | **`T-F01-N4`（必需）**：注入 `agent_reported + system_verified` → `counts_as_capability_support=false`、`support_limit_reason='agent_reported_not_user_attribution'`、不形成能力证明、不改 P2；**`T-F01-N5`（必需）**：`context + system_verified` → `false`/`context_only`、M3 排除该行；`T-F01-B4`：`user_declared+unverified` 可作用户侧支持但非系统验证，`agent_reported+unverified` 为 false |
| 4 | **D01-R2-F07：父版本默认选择与事务顺序** | P1 | 冻结唯一算法：显式 parent 仅同画像、更早 version、confirmed/superseded，禁 draft；默认有 confirmed→当前 confirmed，无 confirmed 有 superseded→最新 superseded，无历史 confirmed/superseded→NULL（绝不选当前 draft）；事务顺序：选/校验 parent → 分配 version → 旧 draft 置 superseded → 插入新修订（后续写引用/幂等同事务） | §8.1、§8.2、§8.4、§18.3 | **`T-F03-P5`（必需）**：仅 v1 draft 连续建 v2/v3/v4 → v2 parent=NULL（v1→superseded）、v3 parent=v1（v2→superseded）、v4 parent=v2；lineage 完整无跨状态引用；`T-F03-N*` 显式 draft parent 仍拒绝 |
| 5 | **D01-R2-F08：月份精度日期顺序判定** | P1 | month 区间语义明确：`s_max<=e_min` 为 `definite_valid` 接受；`s_min>e_max` 为 `definite_invalid` 拒绝；重叠但无法确定为 `indeterminate`（允许保存，输出 `date_order_status='indeterminate'`，M3 按精度不足处理）；DB CHECK 使用区间边界与 month 月末 `CASE`，不再误用规范化 01 日单点比较 | §5.3/§5.4、§10 第 4 条、§18.5 | **`T-F05-B4`（必需）**：2026-09(month)↔2026-09-15(day) 两向及 month↔month 为 indeterminate 允许保存；**`T-F05-B5`（必需）**：2026-09(month)→2026-10-01(day)、2026-09-01→2026-09(month) definite_valid 接受；2026-09-15→2026-08(month)、2026-10(month)→2026-09-30 definite_invalid 拒绝 |
| 6 | **D01-R2-F09：归档门控与幂等重放顺序** | P1 | 校验顺序明确为：解析+request_hash → **幂等判定（先于领域/归档门控）** → 字段/跨修订 422 → 目录状态 422 → 画像锁/归档 409/版本令牌 409 → 业务写+幂等记录**同事务原子提交/回滚**；已成功且 request_hash 匹配的重放返回原响应（即使画像已归档）；同 key 不同 hash 返回 `idempotency_conflict`；新 key 新写才执行归档门控 | §8.3、§8.4、§12、§18.3/§18.4 | `T-F03-*`/B2 扩展：归档后同 key 重放成功返回原响应、同 key 异 hash 409、新 key 写 409 `profile_archived`；B4 事务回滚/并发同 key 仅一条成功且无半写入；版本令牌冲突不写幂等成功记录 |
| 7 | **D01-R2-F10：收紧 O-01/O-05 CLOSED 范围并衔接 D05** | P1 | O-01 仅标注 D01 数据模型决策 CLOSED（列定义/服务端非空归属/禁客户端传），配置名、默认值与全端点 owner 隔离仍由 D05-G01 OPEN；O-05 仅标注 P3.0 当前不提供物理删除及导出接口 CLOSED，个人数据导出/历史保留/受控清除仍 OPEN；§14 第 5 条要求 **D05-G07** 完整正式设计 | §13、§14 第 5 条、§17 O-01/O-05/O-07、§19/§20；任务登记 §3 D05-G01/G07 | 验收表只将 D01 模型部分标 CLOSED；D05-G01 必须输出配置契约+全端点隔离矩阵；D05-G07 必须输出导出/保留/清除正式设计结论与验收标准（不允许"未来另行设计"） |

补充：D01-R2.1 保留 R1 九表总体结构，未新增表；无 ORM/Migration 0007/HTTP API 变更。

## 4. D04-R2.1 整改矩阵（5/5）

| 序号 | 架构整改项 | 级别 | 整改结果 | 对应章节 | 测试设计（预期） |
|---|---|---|---|---|---|
| 1 | **恢复浏览器本地时区规则（I-05）** | P0 | 移除 `DISPLAY_TIME_ZONE` 与固定 `Asia/Shanghai`；产品展示使用浏览器/运行时本地时区（`Intl` 默认、不传 `timeZone`）；自动化/E2E 通过 `TZ`/Playwright `timezoneId` 固定测试时区保证确定性 | §5、§8.1、§8.3、§15 I-05、§16.4、§18 | `T-D04-F04-P2`：`TZ=Asia/Shanghai` 下 `2026-12-17T15:20:36Z`→`2026/12/17 23:20:36`，`TZ=UTC` 下→`15:20:36`；`T-D04-F04-B3`：DATE/Git 原始值不随 TZ 变，`formatInstant` 按各本地 TZ 输出对应正确时间（非跨 TZ 相等） |
| 2 | **恢复原有字节格式化语义（D04-R2-F09）** | P1 | 恢复 R1：`<1024` 整数 B；`<1024²` 1 位小数 KiB；否则 2 位小数 MiB；1024 进制；单位 `B/KiB/MiB` 不翻译，禁用十进制 `KB/MB/GB`；无 P2 契约依据与产品批准不变更 | §8.5、§15、§16.5、§1.2 | `T-D04-F04-BYTES-P1`：1024→`1.0 KiB`、1536→`1.5 KiB`、1048576→`1.00 MiB`、1536000→`1.46 MiB`；`BYTES-B1`：0/null/NaN/负数/阈值边界；`BYTES-N1`：检出 `KB/MB/GB` 即失败 |
| 3 | **D04-R2-F05：补足 AST 文案检查器绕过路径** | P1 | 升级为 Program + TypeChecker；识别 `t` 的 import alias 与命名空间调用；新增 `AST-TEXT-1`（JSX 可见来源白名单：批准 API/枚举 label/受控 formatter/批准技术数据；未批准调用/拼接/成员报错）、`AST-TEXT-2`（const/变量/跨文件导出字符串/未批准调用进入可见位置报错，fail-closed）、`AST-TEXT-3`（`RAW_ENUM_FIELDS` 必须 `enumLabel`；技术上下文白名单）；禁本地再别名 `const tr=t` | §12.1–§12.4、§16.2 | `T-D04-F02-N7`：`const label="Delete project"; <button>{label}</button>` 与未批准 `foo()` 报 AST-TEXT-2/1；`N8`：跨文件常量、伪 `t`、本地再别名报错；`N9`：直接渲染 `project.status` 等报 AST-TEXT-3；`P1`：import alias/命名空间通过；`B1`：`<pre>{commitMessage}</pre>` 技术上下文允许 |
| 4 | **D04-R2-F06：修正 AST 目录规则边界与悬空规则引用** | P1 | 明确三分区互斥：普通消息命名空间叶子必须非空字符串（AST-CAT-1）、`enums.*` 仅接受规定有序数组（AST-CAT-2）、`errors.codes.*` 仅接受合法错误码对应非空中文字符串（AST-CAT-4）；占位符规则 AST-CAT-3 独立；取消不存在的 AST-JSX-4，`dangerouslySetInnerHTML` 并入 AST-IMP-1 | §6.1、§12.3、§16.2、§16.3 | `T-D04-F02-N6`：合法 enums 数组不触发 CAT-1，对象枚举触发 CAT-2，`errors.codes` 占位符/字面量模式/嵌套触发 CAT-4/3；`N10`：`dangerouslySetInnerHTML`/直接 import JSON/内部 `hasMessage` 命中 AST-IMP-1；`T-D04-F03-N4`：分区越界分别命中不跨报 |
| 5 | **D04-R2-F07/F08：错误码模式、规则引用与严格时间解析** | P1 | `http_{status}` 明确仅为文档模式占位；实际 `^http_(\d{3})$`（100–599）单独映射 `errors.httpStatus`，不写入 `errors.codes`；`formatInstant` 冻结严格正则并手动校验年份 1000–9999、真实日历/闰年、时 00–23、分秒 00–59、偏移 HH 00–14（14 时 MM=00）、小数秒 1–9 位；非法返回 `common.invalidTime` | §6.1、§8.3、§9.1、§12.3、§16.1、§16.4 | `T-D04-F01-B4`：`http_404`/`http_503` 映射、`http_999`/`http_000` 未知回退、字面量 `http_{status}` 走 unknown；`T-D04-F04-N2`：`2026-02-30`、`2026-13-01`、非闰年 2/29、`24:00`、`:60`、`+15:00`/`+14:30`/`+08:60`、无偏移、小写 z、空格分隔全部 `common.invalidTime`；`N2b`：闰日/`+14:00`/1–9 位小数接受 |

## 5. ADR 与任务登记整改矩阵（2/2）

| 序号 | 架构整改项 | 级别 | 整改结果 | 对应位置 |
|---|---|---|---|---|
| 13 | **补充 `P3_ADR_INDEX.md` 及 ADR 接受依据** | P1 | 实际文件 `docs/p3/P3_ADR_INDEX.md` v1.1 已创建并随本轮交付；五份 ADR 增加接受依据说明并将状态由 `Accepted` 更正为 `Proposed`（原则接受，待 PO 正式接受记录核验）；确认下一可用编号 `ADR-P3-012` | ADR-P3-007～011 文件头与「接受依据与状态说明」；`P3_ADR_INDEX.md` §1、§1.2、§2 |
| 14 | **在 G07 中完整纳入个人数据治理要求** | P1 | `D05-G07` 扩展为「迁移计划、受控入口与个人数据治理（导出、历史保留、受控清除）」，正式承接原交接 G04；强制 D05 对导出范围/格式/脱敏/权限/审计、历史保留（不可变修订/归档/审计/幂等/M3 引用）、受控清除（审批、影响分析、RESTRICT 外键与 P2 历史不可改写、失败恢复、幂等、审计证据、禁静默级联）给出正式设计结论与验收标准，不得仅写未来另行设计；即使 P3.1 不实现端点也必须有设计结论 | `P3_0_TASK_REGISTRY.md` §3 D05-G07、§4；D01-R2.1 §14 第 5 条、§17 O-05 |

任务登记同步（v1.1）：D02-A 纳入 D02 且范围更正为受控种子 + 用户自建目录治理；D02 保持 **Blocked 等待 D01-R2.1 复审**；D03、D05 保持 Blocked；D05-G01～G07 均 OPEN；P3.0 Design Freeze NOT READY；P3.1 LOCKED。

## 6. 测试设计及预期结果汇总

本轮仅提交设计规格中的测试设计，**未执行实际代码测试/数据库测试**：

- **D01 必需反向/边界**：`agent_reported + system_verified` 不形成用户能力证明（`T-F01-N4`）；`context + system_verified` 不计入技能充分性支持（`T-F01-N5`）；仅单个 draft 连续创建 v2/v3/v4 的 lineage 完整且无跨状态引用（`T-F03-P5`）；跨精度日期确定合法/确定非法/无法确定三分类（`T-F05-B4/B5`）；归档后同 key 重放原响应、异 hash 幂等冲突、新 key 门控 409（§18.3/§18.4）；并发同 key 与事务回滚无半写入。
- **D04 必需反向/边界/正向**：`const label = "Delete project"; <button>{label}</button>` 及跨文件常量/伪 `t`/本地再别名被 AST 阻断（`T-D04-F02-N7/N8`）；原始枚举直达渲染被 AST-TEXT-3 阻断（`N9`）；`dangerouslySetInnerHTML` 命中 AST-IMP-1（`N10`，无 AST-JSX-4 引用）；目录三分区与 `errors.codes` 字面量/占位符被正确区分（`N6`/`T-D04-F03-N4`）；`http_404`/`http_503` 模式映射与 `errors.codes` 无花括号键（`T-D04-F01-B4`）；严格 ISO 时间解析接受合法边界并拒绝非法日期/时分秒/偏移（`T-D04-F04-N2/N2b`）；固定 `TZ=Asia/Shanghai` 与 `TZ=UTC` 断言本地时区输出、无硬编码时区（`P2`/`B3`）；字节 1024 进制 `B/KiB/MiB` 与 1/2 位小数、边界/NaN/负值、禁 `KB/MB/GB`（§16.5 `BYTES-P1/B1/N1`）。

## 7. 尚未解决的问题

1. **ADR-P3-007～011 的 PO 正式接受记录**：仓库与本轮材料未检出；五份 ADR 与索引已更正为 `Proposed`（原则接受，待 PO 核验），待 PO 正式接受记录归档后更新为 `Accepted`。
2. **D05 缺口保持 OPEN**：D05-G01（`owner_id` 配置名/默认值/全端点隔离实施契约）、D05-G02（M1/M3 指纹契约）、D05-G03（归档/幂等/并发落地，对齐 R2.1 顺序）、D05-G04（错误码总表与端点校验，无 `profile_conflict`）、D05-G05（评价来源权限）、D05-G06（日期 API 序列化与错误码目录来源）、D05-G07（迁移 + 个人数据导出/历史保留/受控清除正式设计）。
3. **D01/D04 复审**：D01-R2.1、D04-R2.1 尚待架构师 R2.1 定向复审；D02/D02-A、D03、D05 继续 Blocked；P3.0 Design Freeze NOT READY、P3.1 LOCKED。
4. **历史文件**：R1/R2 设计文档及 R2 回执原样保留为审查历史，未删除/覆盖。

## 8. 变更文件清单

仅涉及 `docs/p3/` 与 `docs/adr/ADR-P3-*.md`（均为工作区未跟踪文件或本轮新增/修改，**无 tracked 修改、无 staged 变更**）：

新增/更新（本轮 R2.1）：
- `docs/p3/P3_M1_CAREER_PROFILE_DESIGN_R2.1.md`（新建 R2.1 并定向修订）
- `docs/p3/P3_FRONTEND_ZH_CN_I18N_R2.1.md`（新建 R2.1 并定向修订）
- `docs/p3/P3_ADR_INDEX.md`（v1.1 更新，实际文件随交付）
- `docs/p3/P3_0_TASK_REGISTRY.md`（v1.1 更新）
- `docs/p3/P3_0_D01_D04_R21_REVIEW_SUBMISSION.md`（本回执）
- `docs/adr/ADR-P3-007-design-execution-separation-no-coding-runtime.md`（状态/接受依据更正）
- `docs/adr/ADR-P3-008-file-package-first-agent-handoff.md`（状态/接受依据更正）
- `docs/adr/ADR-P3-009-blueprint-project-lifecycle-separation.md`（状态/接受依据更正）
- `docs/adr/ADR-P3-010-replaceable-llm-provider.md`（状态/接受依据更正）
- `docs/adr/ADR-P3-011-published-blueprints-task-packages-immutable.md`（状态/接受依据更正）

既有未跟踪历史文件（未修改、未清理，仅说明 Git 现状）：
- `docs/p3/P3_M1_CAREER_PROFILE_DESIGN.md`、`docs/p3/P3_M1_CAREER_PROFILE_DESIGN_R2.md`、`docs/p3/P3_FRONTEND_ZH_CN_I18N.md`、`docs/p3/P3_FRONTEND_ZH_CN_I18N_R2.md`、`docs/p3/P3_0_D01_D04_R2_REVIEW_SUBMISSION.md`
- `docs/adr/ADR-P3-001`～`006`、`007`～`011`（001～006 未修改）
- 仓库既有 `.scratch/`、根目录历史 patch/zip、`docs/dev-log/P2_*` 未跟踪证据（未触碰）

## 9. 实际 Git 状态（2026-12-18 实测）

- `git rev-parse HEAD`：`7e0a9bc7c82695f4c42f250d9170b1864f54d96c`
- 分支：`main`
- `git diff --stat`：空（**tracked 改动 0**）
- `git diff --cached --stat`：空（**staged 改动 0**）
- `git status --short`：本轮相关条目均以 `??`（未跟踪）出现：`?? docs/p3/`、`?? docs/adr/ADR-P3-001`～`011`；另存在既有未跟踪 `.scratch/`、根目录历史 patch/zip 与 `docs/dev-log/P2_*` 证据文件（非本轮产物，未清理）；**无 modified/staged 条目**。

## 10. 未执行操作声明

本轮严格遵守允许范围与禁止事项：

- 未修改 P1/P2 产品代码；未修改冻结契约（`docs/p2/API_CONTRACT_P2_V1_R2.3.md`、`docs/DATABASE_SCHEMA_P2_T3_T5_PROPOSAL_R2.2.md`、`docs/p1/P1_DESIGN.md`）；未修改 Migration `0001`–`0006`。
- 未创建 ORM、Migration `0007` 或 HTTP API。
- 未修改前端源码、依赖或锁文件；未创建实际 `apps/web/scripts/check-i18n.mjs`。
- 未修改 `docs/dev-log/`；未删除或改写 R1/R2 历史文档。
- 未执行 `git add`、`git commit`、`git push`。
- 未执行数据库操作（未连接数据库/未运行迁移）。
- 未启动 P3.1；未启动 D02、D02-A、D03 或 D05。
- 未执行实际代码测试（本轮仅设计规格与测试设计）；未宣布 P3.0 Design Freeze。

## 11. 停止状态与下一步

本轮交付完成后**停止**，等待架构师对 D01-R2.1、D04-R2.1、ADR-P3-007～011 接受依据/索引及任务登记进行 **R2.1 定向复审**；不自动进入下游任务，不宣布 Design Freeze，不启动 P3.1。