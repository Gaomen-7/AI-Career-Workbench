# P3.0-D04-R2.3 — Frontend 简体中文与国际化设计（R2.3 定向修订稿）

- 任务：P3.0-D04（Frontend 简体中文 UI & i18n Design）— **R2.3 定向修订稿（DRAFT FOR ARCHITECT R2.3 REVIEW）**
- 日期：2026-12-18
- 阶段：P3.0 Architecture & Design（仅设计文档；**不新增依赖、不修改实际前端源码**）
- 仓库基线：`7e0a9bc7c82695f4c42f250d9170b1864f54d96c`（`apps/web` 当前 Next.js 16 App Router + React 19 + TypeScript strict + `resolveJsonModule`；无 i18n 库、无前端单测框架）
- 审查轮次：R1（CONDITIONAL PASS）→ R2（FAIL）→ R2.1（FAIL）→ R2.2（FAIL，架构师 2026-12-18 R2.2 定向复审）→ 本文件为 **R2.3 定向修订稿**。R1、R2、R2.1、R2.2 文件均**原样保留为审查历史**，不覆盖。
  - 历史文件：`docs/p3/P3_FRONTEND_ZH_CN_I18N.md`（R1）、`..._R2.md`（R2）、`..._R2.1.md`（R2.1）、`..._R2.2.md`（R2.2）。
- 修订依据：System Architect《P3.0 Architecture Review — R2.2 定向复审》§二、§四、§七：关闭 D04-R2.2-F15（P1，`end_unknown` 结束日期未知的 UI 展示不完整）、D04-R2.2-F16（P2，解构赋值形式的 AST 枚举来源追踪未覆盖）。R2.2 已通过的 F10～F14 结论保持不变，不重新开启既定 i18n 架构。
- 架构决策引用：ADR-P3-004（zh-CN 默认）、ADR-P3-007（无 Coding Runtime）、ADR-P3-008（文件包优先交接）
- 说明：仓库当前**不存在** `apps/web/scripts/check-i18n.mjs`，该路径是设计的目标实现位置；本轮禁止改前端代码/新增脚本，故仅在本设计文档中定义并修正其目录与职责。

## 1. 修订记录

### 1.1 R1 → R2（保留）

| 整改项 | R1 问题 | R2 处理 | 对应章节 |
|---|---|---|---|
| D04-F01 | 错误回退可能直出英文后端 `message`；未知枚举回退原值；敏感信息保护缺失 | 建立三级中文回退（已知码→中文；未知码→仅安全 `code` 的中文通用文案；非 ApiError→通用中文）；**界面永不渲染后端原始 `message`、不回显用户输入**；未知枚举经字符白名单清洗后回退"未知状态"；`request_id` 仅可折叠技术信息中显示；动态插值仅允许白名单值 | §9 |
| D04-F02 | R1 设计为"剥离注释后匹配中文"的正则/文本扫描，且脚本目录写混 | 改用**现有 TypeScript Compiler API**（已有 devDependency `typescript`）解析 AST 做文案检查（JsxText、可见属性/子表达式字面量、CJK 字面量、动态 `t()` 键、占位符实参匹配）；脚本位置明确为 **`apps/web/scripts/check-i18n.mjs`**（位于 `src/` 之外，不打包）；不新增依赖 | §5、§12 |
| D04-F03 | 消息目录型态未统一、枚举顺序依赖对象键序/数组二选一、动态键与占位符校验不足 | 统一目录：消息为嵌套对象、枚举统一为**有序数组** `[{value,label}]`；数组顺序即唯一权威；禁止任意动态键，仅 `enumLabel`/错误码内部受限查找；编译期占位符类型推导 + 运行时校验 + 目录/AST 静态校验 | §6、§7、§12 |
| D04-F04 | DATE、TIMESTAMPTZ、Git 原始时间未区分；本地时区不确定 | R2 曾改为固定 `Asia/Shanghai`（**R2.1 已恢复为浏览器本地时区**）；三类时间类型分离并保留 | §8 |
| I-01～I-07 | 遗留待裁决 | 原有处理；**R2.1 修订见 §1.2**（恢复 I-05 浏览器本地时区、恢复 KiB/MiB、I-04 保持原始值） | §10、§15 |
| 目录修正 | R1 树状图将 `scripts/` 画在 `src/` 内而正文写 `apps/web/scripts/` | 统一：`apps/web/scripts/check-i18n.mjs`；`src/i18n/` 只放配置/类型/格式化/目录 JSON；AST 扫描目录 `apps/web/src/**/*.{ts,tsx}`（排除 `src/i18n/**`） | §5 |

### 1.2 R2 → R2.1 定向修订（本次，逐项回应架构师 R2 复审）

| 复审项 | 严重度 | R2 问题 | R2.1 修正 | 对应章节 |
|---|---|---|---|---|
| 时区裁决冲突（I-05） | P0 | R2 将浏览器本地时区改为固定 `Asia/Shanghai`，违反 R1 既定裁决 | **恢复：产品展示使用浏览器/运行时本地时区（`Intl` 默认，不硬编码 `Asia/Shanghai`）；自动化/E2E 测试通过固定运行环境时区（如 `TZ=Asia/Shanghai` / Playwright `timezoneId`）保证确定性**；移除 `DISPLAY_TIME_ZONE` 固定常量 | §5、§8.1、§8.3、§15、§16.4、§18 |
| 字节格式化行为（D04-R2-F09） | P1 | 擅自将 R1 的 `B/KiB/MiB` 1024 进制改为十进制 `KB/MB/GB` | **恢复 R1 行为**：`<1024` → B；`<1024²` → KiB（1 位小数）；否则 MiB（2 位小数）；数值 `Intl.NumberFormat("zh-CN")`，单位不翻译；无 P2 契约依据不改变 | §8.5、§15、§16.5 |
| D04-R2-F05 | P1 | AST 检查器可被 `const label="Delete project"; <button>{label}</button>` 等英文字符串变量绕过；`t` import alias 未识别 | 增补可见文本来源检查：AST-TEXT-1/2/3；使用 TypeScript `Program` + `TypeChecker` 解析导入别名/命名空间/本地变量/跨文件常量来源；可见文本仅允许 `t()`/`enumLabel()`/批准 formatter/批准技术数据或技术展示上下文；未批准字符串变量进入可见区域报错；新增绕过夹具测试 | §12.1–§12.4、§16.2 |
| D04-R2-F06 | P1 | AST-CAT-1 与 AST-CAT-2 对 `enums.*` 边界矛盾；引用了不存在的 AST-JSX-4 | 明确目录分区：普通消息命名空间叶子必须非空字符串；`enums.*` 只由 AST-CAT-2 校验有序数组；`errors.codes.*` 由独立规则校验错误码键+中文非空串；删除悬空引用（`dangerouslySetInnerHTML` 并入已存在的 AST-IMP-1） | §12.2–§12.3、§6.1 |
| D04-R2-F07 | P1 | `http_{status}` 写进已知错误码清单但不符合错误码正则 | 明确 `http_{status}` 仅是**文档模式占位**，不是 `errors.codes` 字面量键；实际为 `^http_(\d{3})$`（100–599）模式映射到独立消息 `errors.httpStatus`（`{status}`）；`errors.codes` 只含符合 `^[a-z][a-z0-9_]{0,63}$` 的具体码 | §6.1、§9.1、§12.3、§16.1 |
| D04-R2-F08 | P1 | `formatInstant` 未冻结严格 ISO-8601 语法/字段有效性，可能依赖 `Date.parse` 接受 `2026-02-30` | 冻结严格语法与手动分量校验：仅 `YYYY-MM-DDTHH:mm:ss[.f{1,9}](Z|±HH:MM)`；校验真实日历、时/分/秒、偏移范围（±14:00 上限等）；非法返回固定中文错误；新增非法日期/偏移测试 | §8.3、§16.4 |

### 1.3 R2.1 → R2.2 定向修订（本次，逐项回应架构师 R2.1 复审）

| 复审项 | 严重度 | R2.1 问题 | R2.2 修正 | 对应章节 |
|---|---|---|---|---|
| **D04-R2.1-F14** | P0 | `enums.*` 被冻结为纯 `[{value,label}]` 有序数组且 `MessageKey` 排除 `enums`，但 §7/§9.3 仍用 `t("enums.unknownValue")`、`t("enums.unknownValueWithCode", { code })`，产生实现级类型与目录冲突 | 枚举未知值回退文案**移入普通消息命名空间**：改为 `t("common.unknownValue")`、`t("common.unknownValueWithCode", { code: raw })`，并在 `common` 中登记 `unknownValueWithCode`；`enums.*` 保持纯粹枚举数组；`MessageKey` 保持 `Omit<Catalog, "enums">`；修正 §7、§9.3 全部引用；新增 `tsc --noEmit` 与 AST-CAT-2 正向测试 | §6.1、§7、§9.3、§16.1、§16.3 |
| **D04-R2.1-F10** | P1 | AST-CAT-1 未定义顶层命名空间白名单，`randomNamespace` 等未登记顶层分区可通过目录校验，与 T-D04-F03-N4"顶层误加未登记分区必须报错"不一致 | 冻结 `TOP_LEVEL_NAMESPACES` 白名单（`common`、`app`、`nav`、`projects`、`repositories`、`snapshots`、`evidence`、`audits`、`contributions`、`dossier`、`profile`、`gap`、`errors`、`enums`、`units`）；新增目录规则 **AST-CAT-5**：顶层键不在白名单 → 报错；`units` 正式登记为普通消息命名空间（技术单位符号，不翻译），消除 §8.5 与 §6.1 不一致；新增未知顶层命名空间反向测试 | §6.1、§6.1 示例、§8.5、§12.3、§16.3 |
| **D04-R2.1-F11** | P1 | AST-TEXT-3 只覆盖直接属性访问 `{project.status}`，未覆盖解构 `const { status } = project`、字符串索引 `project["status"]`、本地/跨文件别名变量 | AST-TEXT-3 升级为**来源追踪**：①解构 `BindingElement` 按源属性名映射到 `RAW_ENUM_FIELDS`；②字符串字面量/无插值模板索引 `obj["status"]` 等价属性访问，动态计算索引对含原始枚举字段的对象 fail-closed；③`const s = project.status` 等本地别名链与跨文件导出的别名经 TypeChecker 追踪（最多 5 层）；④别名/解构/索引得到的原始枚举值**只有作为 `enumLabel(...)` 参数或被 `enumLabel` 调用结果覆盖时才允许进入普通可见文本**；新增三类反向 fixture（解构、索引、别名链）与正向 `enumLabel` 用例 | §12.2、§12.3、§16.2 |
| **D04-R2.1-F12** | P1 | §8.1 把 Git 原始 Unix 秒称"BigInt 字符串"，§8.4 `formatUnixSeconds(seconds)` 未冻结输入类型、字符串转换、精度丢失、负秒与超安全整数处理 | 冻结签名 `formatUnixSeconds(seconds: string | number | null | undefined): string | null` 与转换算法：仅接受十进制整数字符串 `^-?(0|[1-9][0-9]*)$`（无空白/正号/前导零/小数点/指数）或安全整数 `number`；统一转为十进制字符串后用 **BigInt** 校验 Date 秒范围 `[-8640000000000, 8640000000000]`；通过后才 `Number(BigInt)`（范围内整数均 ≤ 2^53−1，精确无精度丢失）并 `×1000` 构造 `Date`；负秒按 1970 前正常换算；超范围/不安全整数/非法格式返回 `null`；原始 Unix 秒与原始 `tz` 始终原样展示、不因可读格式化失败而丢弃 | §8.1、§8.4、§16.4 |
| **D04-R2.1-F13** | P2 | `formatCalendarDate` 使用 `Date.UTC(y, m-1, d)`，JS 对 0–99 年特判为 1900–1999，合法低年份会显示错误年份 | 二选一并同时冻结：**业务 DATE 仅接受四位年份 1000–9999**（`0000`–`0999` → `common.invalidDate`，与 `formatInstant` 年份范围一致）；构造改用 `setUTCFullYear(y, m-1, d)`（不经 `Date.UTC(y,...)` 低年份特判）；新增低年份边界测试 | §8.2、§16.4 |

### 1.4 R2.2 → R2.3 定向修订（本次，逐项回应架构师 R2.2 复审）

| 复审项 | 严重度 | R2.2 问题 | R2.3 修正 | 对应章节 |
|---|---|---|---|---|
| **D04-R2.2-F15** | P1 | `start_date != NULL, end_date = NULL, is_current = false`（`not_comparable`/`end_unknown`）仅"只显示开始日期"，未明确表达结束日期未知，用户无法区分"省略结束"与"只有开始" | 冻结 `end_unknown` 展示口径：**`{起始} 至 结束日期未填写`**；全部日期范围模板文案来自消息目录（`common.dateRange*`），禁止硬编码；同时保持 `open_ended` → "至今"、`missing_start` → "开始日期未填写"且不生成虚假开始日期、`indeterminate` 按原精度展示且不宣称确定顺序；补充展示矩阵、目录键与测试 `T-D04-F04-B2` 扩展 | §6.1、§8.2、§16.2 |
| **D04-R2.2-F16** | P2 | AST-TEXT-3 来源追踪覆盖 `const { status } = project`（`VariableDeclaration`/`BindingElement`），但未覆盖解构赋值 `let status; ({ status } = project); return <span>{status}</span>;`（`BinaryExpression` 赋值 + `ObjectLiteralExpression` 左值，AST 路径不同） | 来源追踪新增**赋值形式**：①赋值解构 `({ status } = project)` / `({ status: s } = project)` 将左侧绑定符号映射到源属性名并纳入 `RAW_ENUM_FIELDS` 追踪；②普通赋值别名 `s = project.status` 同样纳入别名链；③追踪结果未作为 `enumLabel(...)` 参数/结果使用时进入可见文本 → AST-TEXT-3 报错；新增反向 fixture `T-D04-F02-N14`（含重命名与普通赋值别名），保持 `enumLabel()` 正向用例通过；若实现无法可靠追踪，则明确**禁止**该形式用于原始枚举字段（fail-closed 报错） | §12.2、§12.3、§16.2 |

> 保留 R1/R2/R2.1/R2.2 已通过部分：零新增依赖与零 i18n 运行时库、TypeScript 类型安全 `t()`、统一目录与枚举有序数组、三级错误回退与敏感信息保护、DATE / TIMESTAMPTZ / Git 原始时间三分、浏览器本地时区、`B/KiB/MiB` 1024 进制、AST 检查方向与脚本目录、术语表与 metadata 文案、严格 ISO 时间校验、`enums.*` 与 `MessageKey` 分离、顶层命名空间白名单与 `units` 登记、`http_<三位>` 模式、`formatUnixSeconds` 与 `formatCalendarDate` 边界。**本轮不重新开启上述设计。**

## 2. 交付文件清单（R2.3）

| 文件 | 说明 |
|---|---|
| `docs/p3/P3_FRONTEND_ZH_CN_I18N_R2.3.md` | 本文件（D04-R2.3） |
| `docs/p3/P3_FRONTEND_ZH_CN_I18N_R2.2.md` | R2.2，保留为审查历史，未改动 |
| `docs/p3/P3_FRONTEND_ZH_CN_I18N_R2.1.md` | R2.1，保留为审查历史，未改动 |
| `docs/p3/P3_FRONTEND_ZH_CN_I18N_R2.md` | R2，保留为审查历史，未改动 |
| `docs/p3/P3_FRONTEND_ZH_CN_I18N.md` | R1，保留为审查历史，未改动 |
| `docs/p3/P3_M1_CAREER_PROFILE_DESIGN_R2.3.md` | D01-R2.3（本轮另交付；业务 DATE 年份 1000–9999 与 `end_unknown` 语义对齐） |
| `docs/p3/P3_M1_CAREER_PROFILE_DESIGN_R2.2.md`、`..._R2.1.md`、`..._R2.md`、`...md` | D01 R2.2/R2.1/R2/R1，保留为审查历史，未改动 |
| `docs/p3/P3_ADR_INDEX.md` | ADR 索引（v1.3：补充 R2.3 文档引用关系，ADR 状态不变） |
| `docs/p3/P3_0_TASK_REGISTRY.md` | P3.0 任务登记（v1.3：D01/D04 R2.3 待复审、D02-A 恢复权限与待审核隔离验收项、D05-G01/G06 同步日期范围与展示契约） |
| `docs/p3/P3_0_D01_D04_R23_REVIEW_SUBMISSION.md` | 本轮 R2.3 交付回执 |

本轮未修改/创建 `apps/web/scripts/check-i18n.mjs` 或任何前端源码、`package.json`、锁文件、依赖。

## 3. 目标、范围与现状基线

### 3.1 目标

1. P3 及后续新增 UI 默认简体中文，保持 P2 已验收的 UI 结构、流程与可访问性不回退（ADR-P3-004）。
2. 不新增 npm 依赖、不引入第三方 i18n 库；利用现有 TypeScript 类型系统与 Compiler API 实现编译期/静态检查。
3. 消除硬编码中文/英文文案散落，建立统一消息目录、固定枚举顺序、占位符校验、错误回退与安全展示、三类时间区分与统一术语。
4. 为后续 M1（D01-R2.2）与 M2/M3/M4 页面提供可复用的中文规范与检查器。

### 3.2 现状基线（commit `7e0a9bc`，R1 盘点结论保留）

- 前端为单页 `/` + `?project=&tab=`；组件：`Workspace`、`ui.tsx`、`ProjectsTab`、`RepositoriesTab`、`SnapshotsTab`、`EvidenceTab`、`AuditsTab`、`ContributionsTab`、`DossierTab`、`lib/api.ts`、`layout.tsx`、`page.tsx`、`globals.css`。
- 300+ 行中文硬编码分布于 13 个文件（其中 10 个文件含中文，合计 351 行：DossierTab 82、EvidenceTab 44、AuditsTab 43、SnapshotsTab 40、ContributionsTab 36、RepositoriesTab 34、api.ts 34、ProjectsTab 20、Workspace 17、layout.tsx 1；`ui.tsx/page.tsx/globals.css` 为 0）；另有散落英文标签/状态/徽章（Fixture/Rule、symlink/submodule 等）。详细逐文件清单见 R1 §2。
- `apps/web/package.json` 已有 `typescript` devDependency 与 `tsc --noEmit`/`eslint`/`next build` 脚本；无 `check:i18n` 脚本、无 `apps/web/scripts/` 目录、无单测框架（Vitest/Jest 等）。
- 后端错误响应统一 `{code, message, request_id}`；`message` 为英文/内部信息；前端 `ApiError` 当前直接展示 `message`，需按 §9 改造。

### 3.3 非目标

- 不做多语言切换器/其他语言目录（目录结构预留多 locale，但只交付 `zh-CN`）；不做 SSR 多语言路由（`/zh-CN` 前缀）；不引入服务端 i18n 框架；不改变现有 API 契约与界面信息架构；不改 P2 已验收交互。

## 4. 现有页面与组件文案迁移范围（保留 R1 盘点结论摘要）

| 文件 | 中文行（基线） | 迁移内容类型 |
|---|---|---|
| `components/DossierTab.tsx` | 82 | 标题/区块/标签/空态/错误/说明 |
| `components/EvidenceTab.tsx` | 44 | 表单选项/状态/证据类型/验证状态/提示 |
| `components/AuditsTab.tsx` | 43 | 配置表单/结果/状态/空态/错误 |
| `components/SnapshotsTab.tsx` | 40 | 文件表/类型徽章/时间/空态 |
| `components/ContributionsTab.tsx` | 36 | 表单/状态/提示 |
| `components/RepositoriesTab.tsx` | 34 | 关联/取消表单/状态/确认 |
| `lib/api.ts` | 34 | 错误文案（迁移为错误码/错误处理器） |
| `components/ProjectsTab.tsx` | 20 | 创建/列表/状态/归档相关文案 |
| `components/Workspace.tsx` | 17 | 页头/导航/全局动作 |
| `app/layout.tsx` | 1 | metadata description（见 §10 I-03） |
| `app/page.tsx` / `components/ui.tsx` / `app/globals.css` | 0 | 不预期有硬编码中文；组件 props 文案由调用方迁移 |

> 实施时以 `check-i18n` AST 扫描结果为准（包含英文可见文案，见 §12），R1 的 351 行为中文基线而非最终违规总数。

## 5. 目标目录、模块职责与脚本位置（D04-F02 目录修正）

```
apps/web/
├── scripts/                          # ← Node-only 脚本目录，在 src 之外，不进入 Next 打包/tsc include
│   ├── check-i18n.mjs                # 静态检查器（ESM，使用已有 typescript；本轮仅设计）
│   └── check-i18n.fixtures/          # 检查器自测夹具（未来实施；node --test 驱动）
├── src/
│   ├── i18n/
│   │   ├── config.ts                 # LOCALE="zh-CN"、占位符/错误码/安全码正则；不硬编码展示时区（运行时本地时区）
│   │   ├── messages/zh-CN.json       # 唯一消息目录（messages + errors.codes + enums 有序数组）
│   │   ├── types.ts                  # 由 typeof zhCN 推导 MessageKey / ParamsFor / EnumGroup
│   │   ├── formatters.ts             # formatCalendarDate / formatInstant / formatUnixSeconds（可选）/ 数字 / formatBytes
│   │   └── index.ts                  # t / enumOptions / enumLabel / formatApiError / hasOwn
│   ├── lib/api.ts                    # ApiError 仅携带 code/status/requestId；不再拼接用户可见中文
│   └── components/、app/             # 所有可见文案改用 t()/enumLabel()/formatters
└── package.json                      # 未来新增 scripts: "check:i18n": "node scripts/check-i18n.mjs"
```

目录修正要点（关闭 R1 不一致）：

- 检查脚本位于 **`apps/web/scripts/check-i18n.mjs`**，不在 `apps/web/src/` 下，不被 Next 浏览器包打包、不进入 tsconfig 的 TS 编译范围；由 `package.json` 的 `check:i18n` 脚本用 Node 直接执行。
- 扫描根目录为 `apps/web/src`（即 `path.join(webRoot, "src")`），扫描扩展名 `.ts`、`.tsx`，排除 `apps/web/src/i18n/**`、`node_modules`、`.next`、`dist`；`apps/web/scripts/**` 不被自身扫描。
- 消息目录 JSON 位于 `apps/web/src/i18n/messages/zh-CN.json`（可静态 import）；校验器读取路径为 `src/i18n/messages/zh-CN.json`。
- 检查脚本依赖解析：`createRequire(import.meta.url)("typescript")` 从 `apps/web` 解析已有 devDependency（根/工作区 hoisted 时同样可解析）；不安装新包。Node 版本沿用项目当前 Node ≥ 22 要求（利用内置 `node:test`）。

模块职责：

- `config.ts`：常量/正则（`LOCALE`、占位符与安全码正则、AST 检查器批准函数/技术字段配置等）；**不含固定展示时区**、不含可见文案。
- `types.ts`：纯类型推导 + `zhCN` 引用；不产生运行时逻辑。
- `formatters.ts`：纯函数，无 React 依赖，可被检查器 fixture 测试；所有可见连接词/单位从 `t()` 取（例如"未填写"）。
- `index.ts`：唯一允许进行动态键受限查找的模块；对外暴露 `t`、`enumOptions`、`enumLabel`、`formatApiError`、`hasMessage`（仅内部模块可用）。
- 组件：只能 import `@/i18n` 的公开 API，不得直接 import JSON 或拼接 `t()` 键。

## 6. 统一消息目录、键命名、枚举顺序与占位符校验（D04-F03）

### 6.1 `zh-CN.json` 统一型态（唯一权威）

```json
{
  "common": { "loading": "加载中…", "retry": "重试", "unknownDate": "未填写", "invalidDate": "日期无效", "invalidTime": "时间无效", "present": "至今", "unknownValue": "未知状态", "unknownValueWithCode": "未知状态（{code}）", "dateRange": "{start} 至 {end}", "dateRangeOpen": "{start} 至今", "dateRangeEndUnknown": "{start} 至 结束日期未填写", "dateRangeStartUnknown": "开始日期未填写 至 {end}", "dateRangeStartUnknownOpen": "开始日期未填写 至今", "dateRangeBothUnknown": "开始日期未填写 至 结束日期未填写" },
  "nav": { "projects": "项目", "repositories": "代码仓库", "snapshots": "仓库快照", "evidence": "工程证据", "audits": "审计", "contributions": "贡献声明", "dossier": "工程档案" },
  "units": { "byte": "B", "kib": "KiB", "mib": "MiB" },
  "errors": {
    "unknown": "操作失败，请稍后重试。",
    "unknownWithCode": "操作失败（错误码：{code}）。请稍后重试。",
    "httpStatus": "请求失败（HTTP {status}），请稍后重试。",
    "network": "无法连接服务，请检查服务是否已启动后重试。",
    "codes": { "validation_error": "提交内容未通过校验，请检查输入后重试。", "project_archived": "项目已归档，不能执行此操作。" }
  },
  "enums": {
    "projectStatus": [ { "value": "active", "label": "进行中" }, { "value": "archived", "label": "已归档" } ],
    "evidenceSourceType": [ { "value": "fixture", "label": "确定性基线（Fixture）" } ]
  }
}
```

规则（统一，无二选一）：

1. **消息命名空间与顶层白名单（R2.2，F10）**：顶层键**只允许** `TOP_LEVEL_NAMESPACES` 白名单中的名称：`common`、`app`、`nav`、`projects`、`repositories`、`snapshots`、`evidence`、`audits`、`contributions`、`dossier`、`profile`、`gap`、`errors`、`enums`、`units`（新增顶层命名空间必须提交设计变更并同步更新白名单与 AST-CAT-5 测试）。白名单成员的形态分区：`enums` 为枚举数组分区；`errors` 为错误模板 + `codes` 子分区；`units` 为普通消息命名空间（B/KiB/MiB 技术单位符号，中文界面同样不翻译，作为目录常量而非散落字面量）；其余为普通消息命名空间。叶子键 camelCase；键名描述语义而非英文原句（如 `dossier.emptyTitle`）。`unknownValue`/`unknownValueWithCode` 属 `common`，**不放在 `enums` 下**。
2. **消息叶子必须是字符串**；禁止空串/纯空白；消息中不写 HTML；不写尾随空格；标点用中文全角（代码/URL/版本号占位除外）。
3. **枚举统一为有序数组**（关闭 I-07）：`enums.<group>` 一律为 `[{ "value": string, "label": string }, ...]`，`value` 与后端/契约原始代码逐字一致，`label` 为中文显示名。**数组顺序是下拉框/标签/图例的唯一权威顺序**，禁止依赖 JSON 对象键顺序、禁止 `Object.keys` 排序、禁止在组件内再次声明顺序或 `*_LABELS` 常量。`enumOptions(group)` 返回数组，`enumLabel(group, raw)` 查 Map。
4. **枚举值引用**：下拉选项的提交值必须使用 option.value，不得使用 label 作为 value；新增枚举值必须同时新增目录项（并由检查器保证类型与运行时可用）。
5. **占位符语法**：`{name}`，`name` 正则 `^[a-z][a-zA-Z0-9]{0,31}$`；同一消息内不得重复；左右花括号必须成对，不允许嵌套；消息中字面 `{`/`}` 一律禁止（无转义机制，避免歧义）。
6. **错误码目录**：`errors.codes` 键使用与后端逐字一致的**具体** `code`（正则 `^[a-z][a-z0-9_]{0,63}$`）；只放面向用户的中文安全文案，**不包含** `{message}` 占位符，不引用后端 `message` 或请求字段。`http_{status}` 仅为文档中的模式占位写法，**不是** `errors.codes` 的字面量键；实际 `http_<三位数字>`（如 `http_404`）由前端错误处理器按模式 `^http_(\d{3})$` 单独映射到顶层模板消息 `errors.httpStatus`（`{status}` 仅接受 100–599 的整数），不得写入 `errors.codes`。
7. **目录分区（关闭 D04-R2-F06 规则矛盾；R2.2 补顶层白名单）**：顶层键必须先通过 `TOP_LEVEL_NAMESPACES` 白名单校验（AST-CAT-5，未登记顶层分区如 `randomNamespace` 直接报错）；白名单内除 `enums` 与 `errors.codes` 外的消息对象为普通消息命名空间（含 `units`），其叶子必须为非空字符串，禁止数组/对象混入叶子；`errors.codes` 是独立对象分区，仅含合法错误码键 → 非空中文字符串（禁止嵌套对象/数组）；`enums` 是独立分区，各组必须为有序数组 `[{value,label}]`，任何其他分区不得出现数组。四类校验（CAT-5 白名单、CAT-1 普通消息、CAT-2 枚举、CAT-4 错误码）由 §12.3 分别执行，互不重叠。
8. **禁止在 JSON 中写前导/尾随空白差异**；目录按固定排序提交（命名空间分组、键字母序、枚举数组按业务顺序），避免无意义 diff。

### 6.2 占位符三层校验

1. **编译期（TypeScript 类型）**：从消息字面量推导占位符键集合 `ParamsFor<K>`；`t` 的签名要求：
   - 无占位符键：`t("nav.projects")`（第二参不允许传）；
   - 有占位符键：`t("errors.unknownWithCode", { code })`，参数对象必须恰好包含全部占位符键（缺失/多余均编译错误）。
2. **静态检查（`check-i18n`）**：
   - 校验目录内每条消息占位符语法合法、无重复、花括号平衡；
   - 对源码中静态键调用 `t("key", { ... })` 的对象字面量实参，比对目录期望占位符集合，缺失/多余/非静态对象（spread）报错；
   - 校验多 locale 时（未来）同名键占位符集合一致。
3. **运行时（`t` 内）**：缺少参数或传入多余参数时，开发环境 `console.error` 并在返回文本中把缺失占位符替换为占位符原名（不抛出导致白屏）；生产环境静默返回替换后的消息，不输出用户输入；`params` 仅接受 `string | number`，拒绝对象/数组（防注入 `[object Object]`/原型污染）。

## 7. 类型安全与动态键限制（D04-F03）

```ts
// src/i18n/types.ts（设计示意）
import zhCN from "./messages/zh-CN.json";
type Catalog = typeof zhCN;
type NonEnum = Omit<Catalog, "enums">;
type LeafPaths<T, P extends string = ""> = { [K in keyof T]: K extends string ? T[K] extends string ? (P extends "" ? K : `${P}.${K}`) : LeafPaths<T[K], P extends "" ? K : `${P}.${K}`> : never }[keyof T];
export type MessageKey = LeafPaths<NonEnum>;
type ValueAt<T, P extends string> = P extends `${infer H}.${infer R}` ? (H extends keyof T ? ValueAt<T[H], R> : never) : (P extends keyof T ? T[P] : never);
export type MessageValue<K extends MessageKey> = Extract<ValueAt<Catalog, K>, string>;
type ParamsOf<S extends string> = S extends `${string}{${infer P}}${infer R}` ? P | ParamsOf<R> : never;
export type ParamsFor<K extends MessageKey> = Record<ParamsOf<MessageValue<K>>, string | number>;
export type EnumGroup = keyof Catalog["enums"];
export type EnumValue<G extends EnumGroup> = Catalog["enums"][G][number]["value"];
// t 签名：
export function t<K extends MessageKey>(key: K, ...args: ParamsOf<MessageValue<K>> extends never ? [] : [params: ParamsFor<K>]): string;
```

动态键规则（关闭 F03）：

- `t()` 第一参数必须是静态字面量键（编译期类型已约束；AST 检查器再防止 `t(\`...\`)`/`t(variable)` 绕过）。
- 仅允许两处受控动态查找，且**封装在 `src/i18n/index.ts` 内部**：
  1. `enumLabel(group: EnumGroup, raw: string | null | undefined): string`：`group` 为编译期类型；`raw` 先按安全码正则（`^[a-z0-9][a-z0-9_.-]{0,39}$`）清洗，有效则查预构建 `Map<EnumGroup, Map<string,string>>`；未命中时用普通消息命名空间下的 `t("common.unknownValueWithCode", { code: raw })`（`{code}` 仅放已清洗代码）；无效 raw 一律 `t("common.unknownValue")`（§9.4/§9.3）。**`enums.*` 只承载枚举数组，不承载任何字符串消息**；`MessageKey = LeafPaths<Omit<Catalog, "enums">>` 天然包含 `common.unknownValue` 与 `common.unknownValueWithCode`，类型与目录一致（R2.2，F14）。
  2. `errorMessageForCode(code: string)`：仅接受正则 `^[a-z][a-z0-9_]{0,63}$` 的安全 code，使用对象自有属性查找（`Object.prototype.hasOwnProperty`）防止原型链；未知回退（§9）。
- 组件中不得拼接键（如 `t(\`projects.${k}\`)`）、不得直接 import `messages/zh-CN.json`、不得使用 `any`/`as any` 绕过 `MessageKey`。
- `enumOptions(group)` 返回只读数组（`readonly`），由目录数组直接得到，保证顺序唯一。

## 8. 格式化规范：DATE / TIMESTAMPTZ / Git 原始时间（D04-F04）

统一约定：`config.ts` 导出 `LOCALE = "zh-CN"`；**展示时区采用 R1 既定裁决：浏览器/运行时本地时区（`Intl` 默认，不硬编码 `Asia/Shanghai`）**；自动化/E2E 测试通过固定运行环境时区（如 Node 进程 `TZ=Asia/Shanghai`、Playwright `timezoneId: "Asia/Shanghai"`）保证断言确定性，这是测试装置而非产品行为。所有 formatter 为纯函数并可被检查器 fixture / 未来 `node:test` 测试；**不把三种时间混用同一 formatter**。

### 8.1 类型与职责划分

| 类型 | 来源字段示例 | 语义 | 允许的 formatter | 禁止 |
|---|---|---|---|---|
| `DATE`（日历日期） | D01-R2.2 `education_records.start_date/end_date`、`career_goals.target_date` 等无时区日期字段 | 无时间、无时区的日历日期 + 精度 `day/month`；**年份范围 1000–9999**（R2.2，F13） | `formatCalendarDate(date, precision)` | `new Date("YYYY-MM-DD")` 后按本地时区格式化（避免 UTC 午夜跨日）；套用 `formatInstant`；使用 `Date.UTC(y,...)` 构造低年份 |
| `TIMESTAMPTZ`（瞬间） | `created_at/updated_at/confirmed_at`、`uploaded_at`、`generated_at` 等 P1/P2 审计时间 | UTC 时刻，API 返回 ISO-8601 带偏移（`Z` 或 `+00:00`/`+08:00`） | `formatInstant(iso)`（按运行时本地时区展示） | 当作本地字符串截断显示；硬编码固定展示时区（如 `Asia/Shanghai`）覆盖用户本地时区 |
| Git 原始时间 | P2 `git_snapshots.author_timestamp` / `committer_timestamp`（Unix 秒，**十进制整数字符串**，可为负；若上游类型为 number 亦按 §8.4 规则）与 `author_tz` / `committer_tz`（如 `+0800`） | Git 提交记录自带的原始时间戳与记录时区，属于技术元数据 | 原始 Unix 秒 + `tz` 原样展示；可选可读补充 `formatUnixSeconds`（十进制字符串经 BigInt 范围校验后按 Intl 本地时区展示，且保留原始值标注） | 用可读格式覆盖原始秒/时区；把它当 `DATE` 或 `TIMESTAMPTZ` 字段混用；把负秒当非法直接吞掉 |

### 8.2 `formatCalendarDate(date: string | null, precision: "day" | "month" | null): string`

- `date == null || precision == null` → `t("common.unknownDate")`（"未填写"）；不得显示占位日期（如 1970/01/01）。
- 输入格式须完全匹配 `^(\d{4})-(\d{2})-(\d{2})$`（不接受无前导零、空白、时间部分），**年份限定 1000–9999**（`0000`–`0999` 属非法 → `common.invalidDate`；与 `formatInstant` 年份范围一致，R2.2，F13）；月 `01–12`、日为该年该月真实日期（公历闰年规则手动判定，不依赖 `Date.parse`）；`month` 精度要求日为 `01`（D01-R2.2 规范），否则判定非法。
- **低年份安全构造（R2.2，F13）**：禁止使用 `Date.UTC(y, m-1, d)` / `new Date(Date.UTC(...))`（JS 会将 0–99 年特判为 1900–1999）。统一使用：
  ```ts
  const dt = new Date(0);
  dt.setUTCFullYear(y, m - 1, d);   // 直接设置完整年份，无 0–99 特判
  dt.setUTCHours(0, 0, 0, 0);
  ```
  再使用 `Intl.DateTimeFormat("zh-CN", { year: "numeric", month: "2-digit", day: "2-digit", timeZone: "UTC" })` 输出如 `2026/09/01`（`1000-01-01` → `1000/01/01`）；**显式 `timeZone: "UTC"` 抵消运行时本地时区**；也可用等价的不经 `Date` 的零填充定点输出（`String(y).padStart(4,"0") + "/" + ...`），但必须对 `1000–9999` 年份与合法日历日期逐项一致且测试覆盖。
- `month`：使用 `{ year: "numeric", month: "2-digit", timeZone: "UTC" }` 输出如 `2026/09`；不显示日。
- 非法/无法解析 → `t("common.invalidDate")`；开发环境 `console.warn` 记录字段上下文（不含用户输入正文）。
- **配套 `formatDateRange(start, startPrecision, end, endPrecision, isCurrent)`（R2.3，F15 冻结展示契约，对应 D01-R2.3 §10 第 3/4 条）**：先分别用 `formatCalendarDate` 格式化非空日期；**所有连接模板只能来自消息目录 `common.dateRange*`（禁止在组件/格式化函数中硬编码"至""至今""结束日期未填写""开始日期未填写"等文案）**；绝不补全缺失日期、不生成占位日期（1970/01/01、当前日期等）、不渲染 `"undefined"`/`"Invalid Date"`。按以下顺序判定（"开始/结束存在"以 `start != null && startPrecision != null` / `end != null && endPrecision != null` 为准）：

| 条件 | D01 语义 | 展示（消息键） | 示例 |
|---|---|---|---|
| 开始存在，`isCurrent=true` | `open_ended` / `current_no_end` | `t("common.dateRangeOpen", { start })` | `2024/06 至今` |
| 开始存在，结束存在，`isCurrent=false` | `definite_valid` 或 `indeterminate`（精度不足） | `t("common.dateRange", { start, end })`；**两种状态均按原始精度并列展示，不调换起止顺序，不追加"不早于/晚于"等确定顺序断言；`indeterminate` 不得据此排序或推断先后** | `2024/06 至 2026/09`；`2024/06 至 2024/06`（indeterminate） |
| 开始存在，结束为空，`isCurrent=false` | `not_comparable` / **`end_unknown`**（结束日期未知/未填写） | **`t("common.dateRangeEndUnknown", { start })`** —— **不得只显示开始日期**，必须显式表达结束未知 | **`2024/06 至 结束日期未填写`** |
| 开始为空，`isCurrent=true` | `not_comparable` / `missing_start` | `t("common.dateRangeStartUnknownOpen")`；不生成虚假开始日期 | `开始日期未填写 至今` |
| 开始为空，结束存在，`isCurrent=false` | `not_comparable` / `missing_start` | `t("common.dateRangeStartUnknown", { end })`；不生成虚假开始日期 | `开始日期未填写 至 2026/09` |
| 开始为空，结束为空，`isCurrent=false` | `not_comparable` / `missing_start` | `t("common.dateRangeBothUnknown")` | `开始日期未填写 至 结束日期未填写` |

  - 组件层不得自行拼接日期范围；`formatDateRange` 是唯一日期范围展示入口（AST-TEXT-3/批准 formatter 白名单）。`t("common.dateRangeEndUnknown", …)` 等模板占位符受 `MessageKey` 编译期类型与 AST-CAT-3 校验。
  - 说明：本项为前端展示契约，不改变数据库结构；`end_unknown` 与 `open_ended`（至今）、`missing_start`（开始缺失）、`indeterminate`（不确定顺序）语义严格区分，互不替代。

### 8.3 `formatInstant(iso: string | null | undefined): string`（R2.1：严格输入 + 本地时区）

- **严格 ISO-8601 语法（冻结，D04-R2-F08）**：`iso` 必须完全匹配
  `^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.(\d{1,9}))?(Z|[+-]\d{2}:\d{2})$`
  仅接受公历扩展格式 `YYYY-MM-DDTHH:mm:ss` + 可选小数秒（1–9 位）+ 强制偏移（大写 `Z` 或 `±HH:MM`，偏移必须带冒号）；拒绝空格分隔、小写 `t/z`、无偏移本地时间、`±HHMM`、仅日期等。
- **手动分量校验（不得仅依赖 `Date.parse`/`new Date(string)` 接受非法日期）**：
  1. 年 `1000–9999`；月 `01–12`；日必须为该年该月的真实日期（`01–28/29/30/31`，按公历闰年规则：能被 4 整除且不能被 100 整除，或能被 400 整除）；例如 `2026-02-30`、`2026-13-01`、非闰年 `2025-02-29` 拒绝。
  2. 时 `00–23`（拒绝 `24:00`）；分 `00–59`；秒 `00–59`（不接受闰秒 `60`）。
  3. 偏移：`±HH:MM` 中 `HH 00–14`、`MM 00–59`，且 `HH=14` 时 `MM` 必须为 `00`（拒绝 `+15:00`、`+14:30`、`-25:00`、`+08:60`）。
  4. 小数秒仅接受 1–9 位数字；展示到秒，不四舍五入；分量为合法后按 UTC 计算 epoch 毫秒（取小数前 3 位按毫秒补零），再用 `Date` 承载。
- 任一分量/语法/偏移非法，或非字符串、空串 → 返回固定的 `t("common.invalidTime")`（开发环境 `console.warn` 仅记录字段上下文，不回显原始输入）；`null/undefined` → `t("common.unknownValue")`。
- **展示时区（恢复 R1 I-05 既定裁决）**：使用 `Intl.DateTimeFormat("zh-CN", { year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: false, hourCycle: "h23" })`，**不传 `timeZone` 选项、不硬编码 `Asia/Shanghai`**，按浏览器/运行时本地时区输出 `YYYY/MM/DD HH:mm:ss`（24 小时制）。例：`2026-12-17T15:20:36Z` 在 `TZ=Asia/Shanghai` 环境显示 `2026/12/17 23:20:36`，在 `TZ=UTC` 环境显示 `2026/12/17 15:20:36`；测试固定时区环境做确定性断言（§16.4）。
- 不将 `date` 字符串直接裁剪（如 `slice(0,16)`）代替格式化；若 UI 需显示时区说明，按本地时区标签由文案目录决定，不逐条写死"北京时间"。

### 8.4 `TIMESTAMPTZ` 与 Git 原始时间在快照页的并存规则（恢复 I-04 既定裁决）

- `git_snapshots` 详情/列表中，作者/提交者时间默认**保持现状**：以原始技术元数据展示 `author_timestamp` / `committer_timestamp`（Unix 秒，字符串可含负值）与 `author_tz` / `committer_tz`（原始偏移串，如 `+0800`），如 `作者时间（原始）：1734456789 (+0800)`；缺失时显示"未记录"；即使无法解析也不隐藏原始秒/时区。
- 如未来 UI 需要可读补充（须产品/架构确认后再启用；默认不替代原始值），使用 **`formatUnixSeconds(seconds: string | number | null | undefined): string | null`**（R2.2，F12 冻结签名与算法）：
  1. **输入类型**：`null`/`undefined` → 返回 `null`；`string`：必须是规范十进制整数字符串，完全匹配 `^-?(0|[1-9][0-9]*)$`（拒绝空白、`+` 号、前导零如 `00123`、小数点、指数 `1e9`、千分位逗号、空串、非数字）；`number`：必须是 `Number.isSafeInteger(seconds)`（拒绝小数、`NaN`、`±Infinity`、超出安全整数的 number）；其他类型（对象/布尔/数组）不在类型签名内，运行时防御性返回 `null`。
  2. **规范化**：`string` 直接作为十进制字符串；`number` 仅在其为安全整数时 `String(seconds)` 转为十进制字符串（不经浮点再解析）。
  3. **BigInt 范围校验（在转 Number 之前）**：`const sec = BigInt(secondsStr)`；合法范围 `SEC_MIN = -8640000000000n` 至 `SEC_MAX = 8640000000000n`（即 JavaScript `Date` 可表示范围 `±8.64×10^15 ms` 对应的 Unix 秒，含端点，含 1970 年前负值）；越界 → 返回 `null`。**禁止**先把任意字符串 `Number(...)` 再判断范围，避免超安全整数字符串（如 `"9007199254740993"`）静默丢精度。
  4. **安全转换**：仅在 `sec` 通过范围校验后才 `const ms = Number(sec) * 1000`（范围内整数绝对值 ≤ 8.64×10^12 < 2^53−1，`Number(sec)` 精确无精度丢失；`ms` 亦在 ±8.64×10^15 内精确）并 `new Date(ms)`；负 `sec` 正常换算为 1970 年之前时间（如 `-86400` → UTC `1969-12-31T00:00:00Z`）。
  5. **格式化**：用 `Intl.DateTimeFormat("zh-CN", { year:"numeric", month:"2-digit", day:"2-digit", hour:"2-digit", minute:"2-digit", second:"2-digit", hour12:false, hourCycle:"h23" })` **按运行时本地时区**格式化（不传 `timeZone`，与 `formatInstant` 同一时区规则）；呈现中保留原始 `tz` 值标注（如"本地时间；原始时区 +0800"）。
  6. **失败与原始值保留**：输入非法/越界返回 `null`；调用方仅展示原始 Unix 秒与原始 `tz`，不得因可读格式化返回 `null` 而隐藏、替换、截断或丢弃原始值（原始秒/时区串始终原样显示）。
- 禁止把 Git 原始时间传给 `formatCalendarDate`，也不得用可读补充**覆盖**原始 Unix 秒/时区；`formatInstant` 仅用于 TIMESTAMPTZ 字段（API 返回的带偏移 ISO 字符串），不得接收 Unix 秒。
- `commit_message` 等原始文本原样展示（`<pre>` 保留换行），不翻译；仅 React 默认转义。

### 8.5 数字、百分比、字节与空值

- 数字：`Intl.NumberFormat("zh-CN")`；百分比沿用 P2 展示口径，不在前端重新四舍五入改变契约值。
- **字节格式化（R2.1 恢复 R1 既定行为，D04-R2-F09）**：`formatBytes(bytes: number | null): string` —— `null` → `common.unknownValue`（或调用方指定空值文案）；`< 1024` → `{n} B`（整数）；`< 1024²` → `{x} KiB`（1 位小数）；否则 → `{x} MiB`（2 位小数）；数值用 `Intl.NumberFormat("zh-CN", { minimumFractionDigits, maximumFractionDigits })`；单位符号从目录 `units` 命名空间取 `t("units.byte")` / `t("units.kib")` / `t("units.mib")`（`units` 已在 §6.1 `TOP_LEVEL_NAMESPACES` 白名单正式登记，值为 `B`/`KiB`/`MiB` 技术符号，**不翻译、不使用 KB/MB/GB 十进制单位**；R2.2 补登记）；示例 `21.7 KiB`、`1.42 MiB`。无 P2 正式契约依据与产品批准不得改变阈值/单位/小数位。`NaN`/负数/非有限数视为非法 → 固定中文错误或 `null` 处理（不输出 `NaN`）。
- 布尔/缺失：不使用裸 `true/false/null/undefined` 展示；按语义从目录取"是/否/未填写/未知/未关联"；`0` 是有效值，不得与空值混淆。

## 9. 错误文案、未知枚举回退与敏感信息保护（D04-F01）

### 9.1 错误模型与展示原则

- `lib/api.ts` 的 `ApiError` 仅暴露 `{ code, status, requestId }`（可保留内部 `rawMessage` 仅供开发控制台调试，**不得传入任何 UI 组件/JSX**）；`ApiError.message` 不参与展示。
- 所有错误展示入口统一走 `formatApiError(error): { title: string; detail?: string; requestId?: string }`：
  1. 已知错误码：查 `t("errors.codes.<code>")`（通过内部安全查找，不走用户拼接）；返回对应中文安全文案。
  2. 未知/空/非法 `code`：不显示后端英文 `message`；若 `code` 通过安全正则 `^[a-z][a-z0-9_]{0,63}$` → `t("errors.unknownWithCode", { code })`（"操作失败（错误码：xxx）。请稍后重试。"）；否则 → `t("errors.unknown")`（"操作失败，请稍后重试。"）。
  3. 网络错误/超时/响应解析失败（非 `ApiError`）：按类型映射 `errors.network`/`errors.timeout`/`errors.unexpected` 等固定中文；未知异常一律 `errors.unknown`，**不渲染 `error.message` 或堆栈**。
  4. `request_id`：仅当满足 `^[A-Za-z0-9_.:-]{1,128}$` 时，放入可折叠的"技术信息"区域显示（不放入主错误横幅）；否则丢弃。`status` 仅辅助内部日志，不直接面向用户。
- 初始 `errors.codes` 至少覆盖后端已知基线**具体**错误码（`validation_error`、`internal_error`、`project_archived`、`repository_not_found`、`repository_unavailable`、`commit_not_found`、`cross_project_reference`、`git_timeout`、`git_unavailable`、`invalid_patch`、`rejected_binary`、`rejected_sensitive`、`upload_too_large`、`upload_storage_full`、`duplicate_evidence_reference`、`upload_commit_uncertain`、`upload_integrity_failed`、`upload_storage_unavailable`、`version_conflict`、`idempotency_conflict`、`database_unavailable` 等）；**完整清单与最终文案以 D05 错误码总表为准（I-02）**，新增后端码必须同步补充目录，否则自动走未知回退。
- **HTTP 状态回退模式（R2.1，D04-R2-F07）**：`http_{status}` 只是文档模式占位，不是 `errors.codes` 的字面量键。`formatApiError` 对符合 `^http_(\d{3})$` 且状态数字在 `100–599` 的未知 code，映射到顶层模板 `t("errors.httpStatus", { status })`（"请求失败（HTTP {status}），请稍后重试。"）；`http_{status}` 字面量、越界数字（如 `http_999`/`http_000`）或非三位形式不匹配该模式，按未知码回退 `errors.unknownWithCode`（若 code 符合安全正则）或 `errors.unknown`。`errors.codes` 永不包含带花括号的键。
- 表单校验优先级：前端可做基础必填/长度校验（文案来自目录，且不拼接用户输入值）；后端返回 `validation_error` 时展示固定中文"提交内容未通过校验，请检查输入后重试。"，**不解析、不回显后端字段错误里的 `input`/`msg`/`loc` 原文**，也不把用户输入嵌入错误中。

### 9.2 敏感信息保护清单（硬性）

1. 错误横幅/提示/toast/空态/标题中禁止输出：后端原始 `message`、异常对象字符串、堆栈、SQL/数据库错误、请求体、文件名/路径、用户填写的文本内容、token/密钥/URL 查询参数。
2. 动态插值仅允许：来自目录枚举的 label、经安全正则校验的技术码（如 `code`）、`request_id`（仅技术详情区）、由 `Intl` 格式化的数字/日期/时间或经 formatter 校验/转义的业务 ID（UUID）。任何情况下不把原始自由文本用户输入插入消息模板。
3. 开发调试辅助（`console.warn/error`）只允许记录：错误码、HTTP 状态、操作名、页面阶段，不整段打印请求体/响应体/用户文本；生产构建不输出堆栈到页面。
4. 原型/样本：测试与示例仅使用合成数据；不提交真实简历、真实工作/面试记录、真实个人联系信息。
5. 技术元数据区块（原始 JSON、Git 原始时间、`locator_json`、`verification_json`）默认折叠、由用户主动展开，标注"原始技术信息（未翻译）"；仅展示契约已提供的字段，不渲染额外调试对象；React 默认转义始终开启（禁止 `dangerouslySetInnerHTML`）。

### 9.3 未知枚举回退

`enumLabel(group, raw)` 行为（§7 实现）：
- `raw` 命中该 group 的目录数组 → 返回中文 label。
- `raw` 未命中但符合安全码格式（`^[a-z0-9][a-z0-9_.-]{0,39}$`）→ 返回 `t("common.unknownValueWithCode", { code: raw })`，如"未知状态（legacy_status）"（R2.2，F14：回退文案位于普通消息命名空间 `common`，**不是** `enums.*`）；开发环境 `console.warn` 提示缺失枚举映射（仅 group/code 技术标识，不含业务数据）。
- `raw` 为空/格式异常/超长 → 返回 `t("common.unknownValue")`（"未知状态"）；不得把任意后端字符串原样回显到 UI（防注入/版式破坏/敏感透传）。
- 未知枚举只影响展示，不改变原始 `value` 的读取/提交语义；不得用中文 label 回写 API。
- 若未知枚举出现在关键流程（如状态驱动按钮），组件按"非已知状态 → 仅展示、隐藏操作按钮"处理，并保持不崩溃。

## 10. 中文术语表与中英混排统一（I-01 裁决落实）

### 10.1 统一术语表（P3 起全前端遵循）

| 英文/原术语 | 统一中文 | 允许保留英文的情形 |
|---|---|---|
| Career Workbench | 职业工作台（产品名 `AI Career Workbench` 保留） | 产品名、`<title>` |
| Career Profile | 职业画像 | 字段名 `owner_id` 等代码标识 |
| Profile Revision | 画像修订 | 版本号 `v1` |
| Education Record | 教育经历 | API 字段名 |
| Work Experience Record | 工作经历 | API 字段名 |
| Career Goal | 职业目标 | — |
| Skill Catalog | 技能目录 | `skill_key` 代码 |
| Profile Skill | 画像技能 | — |
| Skill Assessment | 技能评价 | — |
| Career Skill Evidence | 职业技能证据 | — |
| Engineering Evidence | 工程证据 | — |
| Requirement | 岗位要求 | `requirement_id` |
| JD Analysis | 岗位分析 | `jd_analysis_id` |
| Gap Analysis | 能力差距分析 | — |
| Blueprint | 蓝图 | 任务包文件名 |
| Task Package | 任务包 | — |
| Dossier | **工程档案** | 路由/字段名 `dossier` |
| Snapshot | 快照 | `snapshot_id` |
| Contribution | 贡献声明 | `contribution_id` |
| Audit | 审计 | — |
| Evidence | 证据 | `evidence_id` |
| Project / Repository | 项目 / 代码仓库 | Git 术语 Commit / Tree / SHA-256 / HEAD 保留 |
| LLM Provider | 模型提供方（Provider） | 技术文档中可写 Provider |
| Fixture / Rule（Audit provider） | 确定性基线（Fixture）/ 规则基线（Rule） | 枚举 `value` |

### 10.2 具体裁决（关闭 I-01、I-03）

- 页头英文副标题 `P2 · Engineering Practice Dossier · Workspace UI` 改为中文副标题：`工程实践档案工作区`（可保留产品名 `AI Career Workbench` 为主标题）；Dossier 页签/面板标题统一为"工程档案"；不再出现 "P2"、"Dossier Tab"、"Workspace UI" 等旧英文副标题。
- `app/layout.tsx` metadata `description`（I-03）更新为：`面向目标岗位的 AI 求职竞争力构建工作台`（删除"（P0 基础骨架）"过期表述）；`<title>` 为 `AI Career Workbench`。
- 字段标签：中文在前、契约代码放括号（小号/等宽样式），例如 `创建者（created_by）`、`来源引用（source_reference）`、`定位元数据（locator_json）`、`验证信息（verification_json）`、`提交（commit_sha）`；纯技术标识（commit SHA、URL、JSON 键、命令、原文 commit message）保留原文并用等宽展示。
- 文件类型/模式徽章：`符号链接（symlink）`、`子模块（submodule）`、`普通文件`；状态徽章统一用 `enums.*` 的中文 label；不出现 `symlink/submodule` 裸英文作为主标签（可保留为括号技术标识）。
- 审计提供方：`确定性基线（Fixture）`、`规则基线（Rule）`；`provider_version` / `rule_version` 标签为 `提供方版本（provider_version）` / `规则版本（rule_version）`。
- 验证状态/证据来源类型/贡献状态等全部走 `enumLabel`，不在组件中保留英文 map 常量。
- 标点与空格：中文语句使用全角标点；中英文/数字之间视觉上可留半角空格（如 `JSON 对象`）；按钮文案不加句号；提示句末尾加句号；避免感叹号。

## 11. 可访问性要求

- 错误摘要容器设置 `role="alert"`/`aria-live="assertive"`（表单提交失败时聚焦到摘要），加载中 `aria-busy="true"`；纯装饰性分隔符 `aria-hidden="true"`。
- 表单控件保持 label 关联（`htmlFor`/`id` 或包裹），错误说明通过 `aria-describedby` 关联；禁用按钮提供原因提示（中文，来自目录）。
- 技术详情折叠 `<details>/<summary>` 使用中文摘要（"技术信息"），键盘可操作；不因错误清空用户已填内容（除非用户主动重置）。
- 颜色对比与焦点样式沿用现有 CSS，迁移文案不改布局结构。

## 12. AST 文案检查器设计（D04-F02，使用现有 TypeScript Compiler API）

### 12.1 脚本位置与运行方式

- 路径：**`apps/web/scripts/check-i18n.mjs`**（ESM，位于 `src/` 外；不被 Next 构建打包；不进 tsconfig 的 `**/*.ts(x)` 编译集合）。
- 调用：未来在前端实施任务中于 `apps/web/package.json` 增加 `"check:i18n": "node scripts/check-i18n.mjs"`；在 CI 中与 `tsc --noEmit`、`eslint`、`next build` 并列执行。
- 依赖：仅使用已存在的 devDependency `typescript`（通过 `createRequire(import.meta.url)("typescript")` 解析）与 Node 内置模块（`node:fs`、`node:path`、`node:url`、`node:test` 用于夹具自测）；**不新增任何 npm 依赖**，不改锁文件。
- 入口隔离：脚本不 import 应用源码/React/Next，只读文件并用 TypeScript API 解析，确保可独立运行。

### 12.2 使用的 TypeScript Compiler API（R2.1：Program + TypeChecker）

- 源文件解析：`ts.createSourceFile(fileName, text, ts.ScriptTarget.Latest, /*setParentNodes*/ true, scriptKind)`（`.tsx` 用 `ts.ScriptKind.TSX`，`.ts` 用 `TS`）；通过 `ts.forEachChild` 递归遍历 AST；**注释天然不在 AST 中**，无需任何注释剥离/正则；CJK 检测用 Unicode 正则 `/[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]/u` 作用于 AST 字符串值。
- **类型与符号解析（R2.1 新增，支撑 import alias 与来源追踪）**：基于已有 `apps/web/tsconfig.json` 用 `ts.readConfigFile`/`ts.parseJsonConfigFileContent` 读取编译选项，再以扫描到的 `src/**/*.{ts,tsx}` 为 `rootNames` 调用 `ts.createProgram({ rootNames, options: { ...parsed.options, noEmit: true } })`，取得 `program.getTypeChecker()` 与各文件 `SourceFile`。脚本只分析不 emit、不执行应用代码。
  - **识别 i18n API 符号而非本地名字**：加载/解析 `src/i18n/index.ts`、`src/i18n/formatters.ts` 的导出符号；`checker.getSymbolAtLocation(expr)` + `checker.getAliasedSymbol` 判定调用/标识符是否指向批准的导出 API（`t`、`enumLabel`、`enumOptions`、`formatApiError`、`formatCalendarDate`、`formatDateRange`、`formatInstant`、`formatUnixSeconds`、`formatBytes`）。因此 `import { t as translate } from "@/i18n"; translate("nav.projects")`、`import * as i18n from "@/i18n"; i18n.t("nav.projects")` 均被识别；不再仅按本地标识符名 `t` 判断。禁止本地再别名（如 `const tr = t`，符号不指向批准导出）绕过；模块默认导入不算批准 API。
  - **来源追踪（R2.2，F11 扩展；R2.3，F16 补赋值形式）**：对可见位置的标识符，用 `checker.getSymbolAtLocation` / 符号声明（`VariableDeclaration`、`BindingElement`、`BinaryExpression`、`ImportSpecifier`、`ExportSpecifier`、`PropertyDeclaration`）追踪其来源（本地变量、赋值、import、跨文件 `export const`；沿别名链最多 5 层）。追踪覆盖四类别名：
    1. **属性别名**：`const s = project.status; const t2 = s;` —— 沿初始化器链回溯到成员访问 `project.status`，记录来源属性名 `status`；
    2. **解构别名**：`const { status } = project;` / `const { status: s } = project;` / 函数参数解构 `({ status }) => ...` —— `BindingElement` 的 `propertyName ?? name` 即来源属性名，`name` 是本地别名；
    3. **字符串索引访问**：`project["status"]`、`` project[`status`] ``（无插值模板）—— `ElementAccessExpression` 的静态字符串实参等价于 `PropertyAccessExpression`；实参非静态（变量/拼接）且对象类型（含联合/交叉/展开类型）存在 `RAW_ENUM_FIELDS` 成员时 fail-closed 报 AST-TEXT-3；
    4. **赋值形式（R2.3，F16：解构赋值与普通赋值别名）**：
       - **解构赋值**：`let status; ({ status } = project);` 与重命名 `let s; ({ status: s } = project);` —— AST 为 `BinaryExpression`（`operatorToken.kind === ts.SyntaxKind.EqualsToken`），左值为 `ObjectLiteralExpression`（含 `ParenthesizedExpression` 包裹），其中 `ShorthandPropertyAssignment`（`name` 即属性名）或 `PropertyAssignment`（`name` 为源属性名、`initializer` 为目标标识符）给出"目标绑定符号 ← 源属性名"映射；通过 `checker.getSymbolAtLocation(目标标识符)` 定位该 `let/var` 声明符号并记录来源属性名，后续对该符号的任何可见使用按原始枚举字段追踪；
       - **普通赋值别名**：`let s; s = project.status;`、`s = project["status"];`（及链式 `t2 = s`）—— `BinaryExpression` `=` 右侧按属性访问/索引/别名链解析来源，左侧绑定符号记录来源；
       - **赋值形式与声明形式同等约束**：来源为 `RAW_ENUM_FIELDS` 且未被 `enumLabel(...)` 调用结果覆盖即报 AST-TEXT-3；无法静态解析左值绑定符号（如解构赋值目标非本地标识符、`eval`/解构 `...rest` 等）时 **fail-closed 报 AST-TEXT-3**。若实现阶段无法可靠追踪任一赋值形式，则**明确禁止**该形式直接用于原始枚举字段（按 AST-TEXT-3 报错），不得静默放行。
  - 初始化器是字符串/模板字面量、字符串拼接、或非批准函数调用 → 判为"未批准字符串来源"（AST-TEXT-2）；初始化器（含别名链/解构/索引结果）指向 `RAW_ENUM_FIELDS` 原始枚举字段且未被 `enumLabel(...)` 覆盖 → 判为原始枚举来源（AST-TEXT-3）；初始化器来自 API/props/参数/state/成员数据或批准 formatter → 按技术数据/受控文本处理（受 AST-TEXT-2/3 约束）。
- 目录 JSON 解析：用 `ts.parseJsonText("zh-CN.json", text)`（或 `createSourceFile(..., ScriptKind.JSON)`）遍历 `ObjectLiteralExpression` 属性节点，做**人工 AST 遍历的重复键检测**（`JSON.parse` 会静默覆盖，不使用纯 `JSON.parse` 判重），并按 §12.3 分区规则校验：顶层白名单（AST-CAT-5）、普通消息命名空间（含 `units`）、`enums.*` 有序数组、`errors.codes.*` 错误码对象。格式化/类型检查仍由 `tsc --noEmit` 通过 `resolveJsonModule` 的 `typeof zhCN` 保证。
- 诊断位置：使用 `sourceFile.getLineAndCharacterOfPosition(node.getStart(sourceFile))` 输出 `相对路径:行:列  [规则ID] 说明`；退出码：有错误 `1`，否则 `0`；支持 `--json` 输出机器可读结果（CI 可选）。

### 12.3 AST 规则集（硬性错误）

扫描根：`apps/web/src`，匹配 `**/*.ts`、`**/*.tsx`，排除 `apps/web/src/i18n/**`（实现代码含技术正则/locale 常量；目录 JSON 不在此扫描中，由 12.2 单独校验）、`node_modules`、`.next`、`dist`、`*.d.ts`。

**目录规则（分区互不重叠，关闭 D04-R2-F06）**：

| 规则 ID | 检查对象（AST 节点） | 判定 | 说明 |
|---|---|---|---|
| AST-CAT-1 | JSON 目录 AST：**白名单内的普通消息命名空间**（顶层白名单内除 `enums` 与 `errors.codes` 外的对象，含 `units`） | 全树重复键报错；对象仅用于命名空间嵌套；叶子必须为非空、非纯空白字符串；禁止数组混入普通命名空间；`errors` 下除 `codes` 外的叶子按普通消息字符串校验；仅对白名单内命名空间执行（顶层白名单本身由 AST-CAT-5 判定，二者不重复报） | 普通消息结构错误 |
| AST-CAT-2 | JSON 目录 AST：**`enums.*` 分区（独立校验，不适用 AST-CAT-1 的字符串叶子规则）** | 顶层 `enums` 必须为对象，其每个 group 必须为非空数组；每项必须是仅含 `value`、`label` 的对象字面量，两者均为非空字符串；组内 `value` 唯一；禁止对象型枚举；**禁止字符串/模板等非数组值（含任何 `unknownValue` 类回退文案）**；除该数组结构外不接受其他形态 | 统一枚举型态（F03/F06/F14） |
| AST-CAT-3 | 所有消息字符串模板（普通消息、`errors` 模板） | 占位符 `{name}` 语法合法（`^[a-z][a-zA-Z0-9]{0,31}$`）、无重复、花括号成对无嵌套；按键白名单校验可用占位符（`errors.unknownWithCode` 与 `common.unknownValueWithCode` 只允许 `{code}`、`errors.httpStatus` 只允许 `{status}`、`common.dateRange` 只允许 `{start}`+`{end}`、`common.dateRangeOpen`/`common.dateRangeEndUnknown` 只允许 `{start}`、`common.dateRangeStartUnknown` 只允许 `{end}`、`common.dateRangeStartUnknownOpen`/`common.dateRangeBothUnknown` 不允许占位符、其他错误码/普通消息按目录配置白名单）；`errors.codes.*` 值禁止任何花括号占位符 | 占位符一致性（F03/F14；R2.3 增补日期范围模板白名单） |
| AST-CAT-4 | JSON 目录 AST：**`errors.codes.*` 分区（独立校验，不适用 AST-CAT-1）** | 必须为对象；键必须逐字符合具体错误码正则 `^[a-z][a-z0-9_]{0,63}$`（不得含 `{`/`}`/大写/空格）；禁止 `http_<三位数字>` 键（该模式由 `errors.httpStatus` 处理）；值必须为非空（建议含中文字符）字符串且无占位符；禁止嵌套对象/数组；重复键报错 | 错误码语法与中文安全文案（F07/F06） |
| **AST-CAT-5（R2.2，F10）** | JSON 目录 AST：`zh-CN.json` 顶层属性 | 每个顶层键必须逐字属于 `TOP_LEVEL_NAMESPACES` 白名单（`common`、`app`、`nav`、`projects`、`repositories`、`snapshots`、`evidence`、`audits`、`contributions`、`dossier`、`profile`、`gap`、`errors`、`enums`、`units`）；未登记顶层键（如 `randomNamespace`）→ 报错；白名单配置由 `config.ts` 导出、只能随设计变更增删 | 顶层未知分区拦截，保证白名单与测试预期一致 |

**源码规则**：

| 规则 ID | 检查对象（AST 节点） | 判定 | 说明 |
|---|---|---|---|
| AST-JSX-1 | `ts.JsxText` | `text.trim() !== ""` 即报错（所有可见文本必须经 `t()` 或批准的 `{expression}` 输出） | 关闭 JSX 硬编码文本（含英文/中文） |
| AST-JSX-2 | `ts.JsxAttribute` 字符串/模板初始化及组件 props 初始化 | 用户可见属性（`placeholder`、`title`、`aria-label`、`aria-description`、`alt`、`label`、`hint`、`summary`、`description`）或配置的展示组件 props 初始值为字面量/模板/未批准来源 → 报错；空串/纯空白/纯标点允许；`{t(...)}`/`{enumLabel(...)}`/批准 formatter/批准技术数据允许；**非批准字符串变量（如 `label`）不允许**（由 AST-TEXT-1/2 判定） | 防可见属性硬编码或变量绕过；技术属性（`className`、`type`、`value`、`data-*`、`role`、`href`、`id`、`key`、`name`）不按文案检查 |
| AST-JSX-3 | `ts.JsxExpression` 作为可见子节点 | 字符串/模板字面量直接出现（`{"text"}`、三元的分支字面量）→ 报错；纯空白 `{" "}` 允许；标识符/调用/成员表达式**仅当通过 AST-TEXT-1/2 来源检查**才允许 | 防 `{condition ? "已归档" : "进行中"}` 与变量绕过 |
| **AST-TEXT-1（R2.1）** | 所有可见位置的表达式（`JsxExpression` 子节点、可见属性/组件 props 的表达式） | 表达式求值来源必须是以下之一：① 经 TypeChecker 解析到批准 API 的调用（`t`、`enumLabel`、`formatApiError`、formatter；含 import alias/命名空间调用）；② `enumOptions(...)` 返回项的 `.label` 属性；③ 经 AST-TEXT-2/3 判定为批准的技术数据（API 字段/props/参数/state/数值/布尔等，且不属于未包装的原始枚举字段）；④ 纯空白/标点技术分隔。三元/逻辑/括号需递归各分支均满足；**未批准调用（如 `getLabel()`、`project.name.toUpperCase()`）、字符串拼接、未批准标识符/成员访问 → 报错** | 补齐 `const label="Delete project"; <button>{label}</button>` 绕过路径 |
| **AST-TEXT-2（R2.1；R2.3 补赋值来源）** | 可见位置引用的标识符/成员表达式的符号声明链（TypeChecker 跨文件/跨 import 追踪） | 符号声明为 `VariableDeclaration`/`BindingElement`/`PropertyDeclaration`/导出的常量，或符号被 `BinaryExpression` `=` 赋值（含解构赋值 `({ status } = project)` 与普通赋值 `s = project.status`，R2.3 F16）且其来源/初始化器（含 alias 链，最多 5 层）为字符串/无参模板/含文本的模板/字符串拼接/非批准函数调用 → **报错"未批准字符串变量/常量进入可见文本"**（同时给出使用位置与声明/赋值位置）；来自 API/props/参数/state 的数据或批准 API 调用 → 允许为技术数据/受控文本；超过追踪深度或无法解析的声明/赋值一律按未批准报错（保守拒绝） | 防本地变量、赋值变量、跨文件常量、`enumOptions` 包装变量等绕过；`const label = "Delete project"` 必报错 |
| **AST-TEXT-3（R2.1；R2.2 扩展 F11：解构/索引/别名；R2.3 扩展 F16：赋值解构/赋值别名）** | 原始枚举字段直接渲染（含其别名/解构/赋值/索引派生值）；技术展示上下文 | ① 配置的原始枚举字段名（`status`、`source_type`、`verification_status`、`provider_name`、`employment_type`、`evidence_kind`、`support_role`、`assessment_origin`、`direction`、`error_kind` 等，`RAW_ENUM_FIELDS` 可增加不可删）在以下任一形式下进入**普通可见文本**且未被 `enumLabel(...)` 调用结果覆盖 → 报错：a) 直接属性访问 `project.status`；b) 解构得到的本地绑定 `const { status } = project` / `const { status: s } = project` / 参数解构（按源属性名追踪，使用别名位置报错）；c) 字符串字面量或无插值模板索引 `project["status"]`、`` project[`status`] ``（等价属性访问）；d) 本地/跨文件别名链 `const s = project.status; const t2 = s;` 或 `export const status = project.status` 被引用（TypeChecker 沿声明链最多 5 层追踪）；e) 对含 `RAW_ENUM_FIELDS` 成员的对象使用动态计算索引 `project[key]` → fail-closed 报错；**f)（R2.3，F16）赋值解构 `let status; ({ status } = project);` / `let s; ({ status: s } = project);` 与普通赋值别名 `let s; s = project.status;` / `s = project["status"];`（含链式赋值）** —— 按 §12.2 第 4 类追踪赋值左侧绑定符号到源属性名；未以 `enumLabel(...)` 包裹/覆盖即报错，左值无法静态解析时 fail-closed 报错。允许的形式：`enumLabel("group", project.status)`、`enumLabel("group", s)`（s 为别名/解构/赋值/索引所得）以及 `const label = enumLabel("group", project.status); <span>{label}</span>`（`label` 初始化器或赋值右侧为批准 `enumLabel` 调用）；② 仅列出的技术展示上下文（`<pre>` 子节点、`RawJsonBlock`/`TechnicalDetails` 组件及配置白名单）允许直接显示原始技术数据字符串变量（如 commit message、原始 JSON、Git 原始秒），其中仍禁止 JSX 硬编码文案（AST-JSX-1）与未批准本地常量文案；非白名单上下文不享受技术数据豁免 | 枚举必须走 `enumLabel`（含别名、解构、赋值、索引路径）；原始技术数据只在显式折叠技术区展示 |
| AST-STR-1 | 任意 `ts.StringLiteral` / `ts.NoSubstitutionTemplateLiteral` / `ts.TemplateExpression` 的文本段 | 含 CJK 字符 → 报错（全 `src` 非 i18n 源码禁止中文字面量） | 替代 R1 正则扫描，且不受注释干扰 |
| AST-KEY-1 | 调用表达式（经 TypeChecker 解析为批准导出 `t`，含 import alias/命名空间形式） | 第一实参不是静态 `StringLiteral`（非动态键）→ 报错；`t(\`...\`)`、变量、拼接、`as any` 均报错；静态键不在目录叶子中 → 报错；**只按本地标识符名为 `t` 的伪调用不享受豁免，若属未批准调用由 AST-TEXT-1 拦截** | 禁止动态 `t()` 键；识别 import alias |
| AST-KEY-2 | 调用表达式（经 TypeChecker 解析为批准导出 `enumLabel`/`enumOptions`） | 第一实参必须是静态可用 group 字符串字面量（且存在于目录 `enums`）→ 否则报错 | 受控动态枚举 |
| AST-CALL-1 | 静态键 `t("key", params)` 调用（含 alias 形式） | 期望占位符集合（由目录解析）非空时第二实参必须是对象字面量且键集合**恰好一致**（缺失/多余报错）；期望为空时不得传第二实参；第二实参含 spread 或非字面量 → 报错；占位符值为字面量且为空串 → 报错 | 占位符一致性 |
| AST-IMP-1 | `ImportDeclaration` 与 JSX 属性 | 组件/页面不得直接 import `src/i18n/messages/*` 或 `zh-CN.json`；不得从 i18n 内部模块导入 `hasMessage` 等内部函数；JSX 中不得出现 `dangerouslySetInnerHTML`（原 R2 悬空引用 AST-JSX-4 已并入本规则，不再存在未定义规则 ID） | 封装边界与安全 |

> 说明：检查器以保守、可判定的 AST + TypeChecker 规则为主，不追求 NLP 语义识别；所有规则均在 `check-i18n.fixtures/` 有正/反夹具（§16）。技术数据范围由 `config.ts` 的 `APPROVED_TECHNICAL_FIELDS` / `TECHNICAL_RAW_CONTEXTS` / `RAW_ENUM_FIELDS` 显式配置，变更配置须代码评审；`RISK`：未知来源默认拒绝（fail-closed）。

### 12.4 输出与退出

- 标准输出按文件分组列出全部违规：`<relativePath>:<line>:<col> [AST-TEXT-1] 可见文本来源未批准：...`；末尾汇总 `scanned N files, M violations`。
- `--fix` 不提供（不自动改源码，避免破坏语义）；`--json` 输出 `{ filesScanned, violations: [{ file, line, column, rule, message }] }`。
- 退出码：0 = 通过；1 = 有违规或目录/Program 解析失败；2 = 用法错误。

## 13. 实施步骤建议（未来获授权的前端任务，非本轮执行）

1. 建立 `src/i18n/` 基础文件与 `zh-CN.json`（迁移现有 351 行中文 + 英文标签、错误码、枚举有序数组）。
2. 改造 `lib/api.ts` 的 `ApiError` 与错误处理，接入 `formatApiError`（不展示后端 `message`）。
3. 逐文件迁移组件文案（Workspace → ProjectsTab → RepositoriesTab → SnapshotsTab → EvidenceTab → AuditsTab → ContributionsTab → DossierTab → layout.tsx），保持 UI 结构/交互不变；时间展示按 §8 切换 formatter。
4. 新增 `apps/web/scripts/check-i18n.mjs` 与夹具测试，接入 `check:i18n` 脚本与 CI。
5. 更新 metadata description、术语与 `layout.tsx`；清理所有零散 `*_LABELS` 与硬编码英文。
6. 验证：`npm run check:i18n`、`tsc --noEmit`、`eslint`、`next build`、既有 E2E/冒烟回归。

## 14. 前端验收标准

1. `apps/web/src/**`（除 `src/i18n/**`）中不存在可见硬编码文本/中文字面量；`check-i18n` 退出码 0；目录无重复键/空消息/非法占位符；枚举全部为有序数组且与组件选项一致。
2. `tsc --noEmit` 通过：`t()` 键与占位符参数类型安全，无 `any` 绕过；无组件直接 import 消息 JSON。
3. 所有时间显示符合 §8：DATE 无时区偏移；TIMESTAMPTZ 按浏览器/运行时本地时区展示（严格 ISO 校验；测试固定时区环境验证）；Git 原始时间以原始 Unix 秒+时区为主且不混用；错误与未知枚举回退符合 §9，无后端英文 `message`/用户输入透传；字节格式为 `B/KiB/MiB` 1024 进制（R2.1 恢复）。
4. 术语与页面文案符合 §10（工程档案、工程实践档案工作区、metadata 新描述、中文优先+代码括注）。
5. 不新增依赖/锁文件变更；现有页面结构、流程、可访问性与 P2 行为不回退。
6. R2.2 补充：`enums.*` 仅含枚举数组且 `t()` 类型不接受 `enums.*` 键，未知枚举回退文案位于 `common.unknownValue`/`common.unknownValueWithCode`；目录顶层键全部在 `TOP_LEVEL_NAMESPACES` 白名单内（AST-CAT-5）；AST-TEXT-3 实际拦截解构、字符串索引、本地/跨文件别名的原始枚举渲染；DATE 仅接受 1000–9999 年份且不出现低年份错显；`formatUnixSeconds` 按冻结签名与 BigInt 算法处理字符串/数字/负秒/越界。
7. **R2.3 补充（F15/F16）**：日期范围全部经 `formatDateRange` 与消息目录 `common.dateRange*` 展示，`end_unknown` 必显示"`{start} 至 结束日期未填写`"，`open_ended` 显示"至今"，`missing_start` 不生成虚假开始日期，`indeterminate` 不展示确定顺序；AST-TEXT-3 同时拦截赋值解构 `({ status } = project)` 与赋值别名 `s = project.status` 的原始枚举渲染（`enumLabel` 包裹的正向路径保持通过）。

## 15. I-01～I-07 裁决落实台账

| 编号 | R1 待裁决事项 | R2 裁决结果 | 落点 | 状态 |
|---|---|---|---|---|
| I-01 | 术语表措辞（Dossier、页头英文副标题、`created_by` 等字段标签） | 统一 §10.1 术语：Dossier=工程档案；页头中文副标题"工程实践档案工作区"；字段 `中文名（code）`；symlink/submodule 中文主标+代码括注；Fixture/Rule 中文基线译名 | §10 | CLOSED |
| I-02 | `errors.codes` 完整中文清单依赖 D05 | R2 给出已知基线码初始中文文案，并强制未知码安全回退不展示后端 message；完整清单以 D05 错误码总表为准并纳入 D05-G06 登记 | §9.1、任务登记 | CLOSED（清单归属 D05） |
| I-03 | `layout.tsx` metadata 含"（P0 基础骨架）" | 改为"面向目标岗位的 AI 求职竞争力构建工作台"；title 保持 `AI Career Workbench` | §10.2 | CLOSED |
| I-04 | 快照作者/提交者 Unix 秒是否本地化 | **既定裁决：默认保持现状**——原始 Unix 秒 + 原始时区偏移展示，不强制改为 Intl 本地时间；若未来产品确认启用可读补充，按运行时本地时区 Intl 展示且保留原始 `tz` 标注，不得覆盖原始值 | §8.4 | CLOSED（恢复既定裁决） |
| I-05 | 默认运行时本地时区 vs 固定 Asia/Shanghai | **既定裁决：沿用浏览器/运行时本地时区（Intl 默认），不硬编码 `Asia/Shanghai`；自动化测试固定时区环境（如 `TZ=Asia/Shanghai` / Playwright `timezoneId`）**；`DATE` 无时区；Git 原始时间保留原始值 | §8、§8.1、§8.3、§16.4 | CLOSED（恢复既定裁决） |
| I-06 | 无前端单测框架 | 不新增依赖；类型/静态由 `tsc`/`check-i18n`/`eslint`/`next build` 保障；检查器与 formatter 夹具自测使用 Node 内置 `node:test`（`node --test`）与临时 fixture；交互回归沿用现有 E2E/冒烟；不引入 Vitest/Jest | §5、§12、§16 | CLOSED |
| I-07 | 枚举选项数组型 vs 对象型字典 | 统一为**有序数组** `[{value,label}]`（`enums.*` 全组一致）；数组顺序唯一权威；`enumOptions` 返回有序数组，`enumLabel` 由 Map 查 label；禁止对象枚举与组件内排序/常量 map | §6.1、§7 | CLOSED |

**R2.1 额外整改（不改变 I-01～I-07 既有裁决）**：D04-R2-F05（AST 绕过与 import alias）见 §12.2/§12.3；D04-R2-F06（AST-CAT 分区与悬空规则引用清理）见 §6.1/§12.3；D04-R2-F07（`http_{status}` 模式 vs 字面量键）见 §6.1/§9.1；D04-R2-F08（`formatInstant` 严格语法与分量校验）见 §8.3；D04-R2-F09（字节 `B/KiB/MiB` 恢复）见 §8.5。

**R2.2 额外整改（不改变 I-01～I-07 既有裁决）**：D04-R2.1-F14（`enums.*` 与 `MessageKey` 冲突：回退文案移至 `common.unknownValue`/`common.unknownValueWithCode`）见 §6.1/§7/§9.3；F10（目录顶层白名单 `TOP_LEVEL_NAMESPACES` + AST-CAT-5，`units` 正式登记）见 §6.1/§8.5/§12.3；F11（AST-TEXT-3 解构、字符串索引、本地/跨文件别名追踪）见 §12.2/§12.3；F12（`formatUnixSeconds` 签名与 BigInt 转换契约）见 §8.1/§8.4；F13（业务 DATE 年份 1000–9999 + `setUTCFullYear` 构造）见 §8.1/§8.2。

**R2.3 额外整改（不改变 I-01～I-07 及 R2.2 既有裁决）**：D04-R2.2-F15（`end_unknown` 展示口径与消息目录模板 `common.dateRange*`）见 §6.1/§8.2/§16.4；F16（AST 来源追踪补赋值解构与赋值别名，新增 N14）见 §12.2/§12.3/§16.2。

## 16. 测试设计（D04-F01～F04 正向 / 反向 / 边界）

> 本轮不执行测试、不创建测试代码；下表为未来实施验收规格。检查器与 formatter 的自动化用 Node 内置 `node:test` + 合成 fixture（零新增依赖）；类型与构建用现有 `tsc --noEmit` / `eslint` / `next build` / `npm run check:i18n`。

### 16.1 D04-F01 错误回退、未知枚举与敏感信息

| 用例 ID | 类型 | 场景 | 预期结果 |
|---|---|---|---|
| T-D04-F01-P1 | 正向 | 后端返回 `{code:"project_archived", message:"Project is archived", request_id:"req-1"}` | 界面展示目录中文"项目已归档，不能执行此操作。"；不出现英文 `Project is archived`；`request_id` 仅在折叠技术信息可查 |
| T-D04-F01-P2（R2.2 修订） | 正向 | 未知枚举 raw=`legacy_status`（合法安全码，未在目录） | 显示"未知状态（legacy_status）"，由 `t("common.unknownValueWithCode", { code: "legacy_status" })` 产生；不崩溃；开发环境仅 warn group/code；提交值不被改写；`enums.*` 下不存在该字符串消息 |
| T-D04-F01-N1 | 反向 | 未知错误码 `internal_error` 后端 message 含英文内部细节（如 SQL 片段） | 仅显示通用中文 + 安全 code；**不展示**后端 message/SQL/堆栈；表单失败不回显用户输入值 |
| T-D04-F01-N2 | 反向 | 未知枚举 raw 含 HTML/超长/空格/特殊字符（如 `<img onerror=...>` 或 200 字符） | 清洗不通过 → 仅显示"未知状态"，不原样回显、不产生可执行节点 |
| T-D04-F01-N3 | 反向 | 网络异常/非 JSON 响应（`TypeError: Failed to fetch` 等） | 映射固定中文网络/意外错误文案，不显示异常对象文本 |
| T-D04-F01-B1 | 边界 | `code` 为空串/`__proto__`/`constructor`/超 64 字符；`request_id` 含非法字符 | 错误码按非法→`errors.unknown`；原型键不被当作已知码；非法 request_id 丢弃不显示 |
| T-D04-F01-B2 | 边界 | 已知枚举组中存在 `value` 但目录 `label` 为空串（构造非法目录） | `check-i18n` AST-CAT-2 报错阻止合入；运行时若仍遇到按未知回退 |
| T-D04-F01-B3 | 边界 | `validation_error` 带后端细化字段 `loc/input/msg` 含用户邮箱/手机号样字符串 | UI 仅显示固定中文校验文案，不显示 loc/input/msg 原文（敏感保护） |
| **T-D04-F01-B4（R2.1，F07）** | 边界 | code 为 `http_404`、`http_503`、`http_999`、`http_000`、字面量 `http_{status}` | `http_404`/`http_503`（100–599）通过模式映射 `errors.httpStatus` → "请求失败（HTTP 404），请稍后重试。"；`http_999`/`http_000` 不匹配模式，走未知码回退；字面量 `http_{status}` 不符合安全码正则 → `errors.unknown`；`errors.codes` 不含任何带花括号键 |
| **T-D04-F01-B5（R2.2 必需，F14）** | 正向/类型 | `enumLabel` 回退路径使用 `t("common.unknownValue")` 与 `t("common.unknownValueWithCode", { code: raw })`；写出 `t("enums.unknownValue")`、`t("enums.unknownValueWithCode", { code })` 作为反向编译夹具 | 正向：`tsc --noEmit` 通过（`common.unknownValue`/`common.unknownValueWithCode` 在 `MessageKey` 中，占位符实参类型匹配）；反向：`t("enums.unknownValue")` 编译报错（`enums` 被 `Omit<Catalog,"enums">` 排除，不是 `MessageKey`）；目录中 `enums` 无字符串值，AST-CAT-2 通过 |

### 16.2 D04-F02 TypeScript Compiler API AST 检查器

| 用例 ID | 类型 | 场景（fixture） | 预期结果 |
|---|---|---|---|
| T-D04-F02-P1 | 正向 | 合规组件：全部可见文本经 `t("...")`、属性 `{t("...")}`、枚举经 `enumLabel`、批准 formatter、模板占位符实参匹配；以及 `import { t as translate } from "@/i18n"` 使用 `translate("nav.projects")`、`import * as i18n from "@/i18n"` 使用 `i18n.t(...)` | `check-i18n` 退出 0，0 违规；import alias/命名空间调用被 TypeChecker 正确识别为批准 API |
| T-D04-F02-N1 | 反向 | `JsxText` 直接写中文或英文（如 `<button>保存 Save</button>`） | AST-JSX-1 报错，带文件:行:列；退出码 1 |
| T-D04-F02-N2 | 反向 | 注释中出现中文（`// 中文注释`）但 AST 无字符串/JSX 文本 | **不报错**（证明基于 AST 而非文本正则/注释剥离） |
| T-D04-F02-N3 | 反向 | `placeholder="请输入名称"`、`{"已归档"}`、`{cond ? "是" : "否"}` | 分别命中 AST-JSX-2、AST-JSX-3；退出 1 |
| T-D04-F02-N4 | 反向 | `t(variable)`、`t(\`nav.${key}\`)`、`t("不存在的键")`；import alias 版本 `translate(variable)` | AST-KEY-1 报错（动态键/未知键；经符号解析对 alias 同样生效） |
| T-D04-F02-N5 | 反向 | `t("errors.unknownWithCode", {})` 缺 `code`、多余占位符、含 spread 实参、或中文出现在普通字符串常量 `const x = "保存";` | AST-CALL-1 / AST-STR-1 报错 |
| T-D04-F02-N6 | 反向 | 目录 JSON 重复键（两处 `"loading"`）；对象型 `enums`；合法 `enums` 数组被 AST-CAT-1 误扫；`errors.codes` 含 `{message}` 占位符、`http_404` 键、`http_{status}` 键或嵌套对象；占位符写成 `{code` 或 `{a}{a}` | 重复键 AST-CAT-1 报错；对象型枚举 AST-CAT-2 报错且**合法数组不触发 AST-CAT-1**（分区互斥）；`errors.codes` 违规由 AST-CAT-4 报错、占位符违规由 AST-CAT-3 报错；退出 1 |
| **T-D04-F02-N7（R2.1 必需，F05）** | 反向 | **英文变量绕过**：`const label = "Delete project"; return <button>{label}</button>;`；以及 `const title = foo(); <Panel title={title} />`（`foo` 未批准） | AST-TEXT-2（及/或 AST-TEXT-1）报错"未批准字符串变量/常量进入可见文本"，给出使用与声明位置；退出 1 |
| **T-D04-F02-N8（R2.1 必需，F05）** | 反向 | 跨文件常量绕过 `export const BTN = "Delete";` 在组件 import 后 `{BTN}`；本地伪 `const t = (s: string) => s; <button>{t("删除")}</button>`；本地再别名 `const tr = t;` 用于可见文本 | 跨文件常量命中 AST-TEXT-2（TypeChecker 追踪）；伪 `t` 与本地再别名不解析为批准导出符号，命中 AST-TEXT-1/AST-KEY-1；均报错 |
| **T-D04-F02-N9（R2.1，F05）** | 反向 | 直接渲染原始枚举字段 `{project.status}`、`{ev.source_type}`、`{ev.verification_status}`（未用 `enumLabel`）；可见位置调用未批准 `project.name.toUpperCase()` | AST-TEXT-3（原始枚举字段）/AST-TEXT-1（未批准调用）报错 |
| **T-D04-F02-N10（R2.1，F06）** | 反向 | 使用 `dangerouslySetInnerHTML={{ __html: t("...") }}`；组件直接 `import zhCN from "@/i18n/messages/zh-CN.json"` 或导入内部 `hasMessage` | AST-IMP-1 报错（不再引用不存在的 AST-JSX-4）；退出 1 |
| **T-D04-F02-N11（R2.2 必需，F11 解构 fixture）** | 反向 | `const { status } = project; return <span>{status}</span>;`；重命名解构 `const { status: s } = project; return <span>{s}</span>;`；参数解构 `function Row({ status }: Project) { return <span>{status}</span>; }`；以及 `const { status } = project; return <span>{enumLabel("projectStatus", status)}</span>;` 正向对照 | 前三种：AST-TEXT-3 报错（追踪 `BindingElement` 源属性名 `status ∈ RAW_ENUM_FIELDS`，给出使用位置与解构声明位置），退出 1；正向对照：`enumLabel` 包裹后不报错，退出 0 |
| **T-D04-F02-N12（R2.2 必需，F11 字符串索引 fixture）** | 反向 | `return <span>{project["status"]}</span>;`；`` return <span>{project[`status`]}</span>; ``；对含 `status` 字段的对象动态索引 `return <span>{project[key]}</span>;`；以及 `return <span>{enumLabel("projectStatus", project["status"])}</span>;` 正向对照 | 前三种：AST-TEXT-3 报错（字符串字面量/无插值模板索引等价属性访问；动态索引 fail-closed），退出 1；正向对照不报错，退出 0 |
| **T-D04-F02-N13（R2.2 必需，F11 本地/跨文件别名链 fixture）** | 反向 | 本地链：`const s = project.status; const t2 = s; return <span>{t2}</span>;`；跨文件链：`enums.ts` 中 `export const projectStatus = project.status;`（或导出别名函数返回该字段的包装常量），组件 import 后 `return <span>{projectStatus}</span>;`；以及 `const label = enumLabel("projectStatus", project.status); return <span>{label}</span>;` 正向对照 | 前两者：AST-TEXT-3 报错（TypeChecker 沿声明链追踪到原始枚举字段，最多 5 层，超出深度 fail-closed），退出 1；正向对照：`label` 初始化器为批准 `enumLabel` 调用，不报 AST-TEXT-2/3，退出 0 |
| **T-D04-F02-N14（R2.3 必需，F16 解构赋值/赋值别名 fixture）** | 反向 | **解构赋值**：`let status; ({ status } = project); return <span>{status}</span>;`；重命名解构赋值 `let s; ({ status: s } = project); return <span>{s}</span>;`；括号/变量右值 `let a; (a = project.status); return <span>{a}</span>;`；普通赋值别名与链 `let s: string; s = project.status; let t2: string; t2 = s; return <span>{t2}</span>;`；索引赋值 `let q; q = project["status"]; return <span>{q}</span>;`；正向对照：`let status; ({ status } = project); return <span>{enumLabel("projectStatus", status)}</span>;` 与 `let s; s = project.status; const label = enumLabel("projectStatus", s); return <span>{label}</span>;` | 五个反向例：均命中 AST-TEXT-3（追踪 `BinaryExpression` `=` 左侧绑定符号到 `RAW_ENUM_FIELDS` 源属性名，位置指向使用处与赋值处），退出 1；无法静态解析左值时同样 fail-closed 报 AST-TEXT-3；两个正向对照：`enumLabel` 包裹后不报 AST-TEXT-2/3，退出 0 |
| T-D04-F02-B1 | 边界 | `JsxText` 仅空白/换行；`{" "}`；`aria-hidden="true"`；技术属性 `className="card"`、`type="submit"`、`data-testid="x"`、`value="active"`；技术展示区 `<pre>{commitMessage}</pre>` 引用 API 字段 | 均不报错（纯空白、技术属性白名单；技术上下文允许原始 API 数据变量，仍受 AST-JSX-1 约束） |
| T-D04-F02-B2 | 边界 | `apps/web/src/i18n/formatters.ts` 内含正则/`"zh-CN"`/`"{name}"` 技术字符串；`scripts/check-i18n.mjs` 自身含中文字面量 | 因目录排除规则与 scripts 不被扫描，不报错 |
| T-D04-F02-B3 | 边界 | `.ts` 与 `.tsx` 混合、嵌套三元模板、空目录/无文件、`tsconfig` include 多个文件 | Program/TypeChecker 正确解析；无文件时明确输出 0 扫描并有确定退出码；不因语法错误崩溃（输出解析诊断并退出 1） |

### 16.3 D04-F03 消息目录、枚举顺序、动态键与占位符

| 用例 ID | 类型 | 场景 | 预期结果 |
|---|---|---|---|
| T-D04-F03-P1 | 正向 | `enumOptions("projectStatus")` 返回目录数组顺序；`enumLabel("projectStatus","archived")` | 顺序与 `zh-CN.json` 数组逐项一致（不随对象键/字母序变化）；返回"已归档" |
| T-D04-F03-P2 | 正向 | `t("errors.unknownWithCode", { code: "x_y" })`（占位符实参类型正确）与无占位符 `t("nav.projects")` | `tsc --noEmit` 通过；运行时正确替换 `{code}`；不传多余参数 |
| T-D04-F03-N1 | 反向 | 组件写 `t(\`projects.${status}\`)` 或 `t(key as any)`；或用对象型枚举 `{"active":"进行中"}` | 分别被 `tsc`/AST-KEY-1/AST-CAT-2 拦截 |
| T-D04-F03-N2 | 反向 | `t("errors.unknownWithCode")` 缺第二参、或 `t("nav.projects", { code: "x" })` 多传参 | 编译期报错；静态检查 AST-CALL-1 报错；运行时缺参 dev error + 保留占位符名，不白屏 |
| T-D04-F03-N3 | 反向 | 目录中枚举数组含重复 `value`、缺 `label`、空数组，或占位符 `{code` 不闭合、`{a}{a}` 重复、嵌套 `{a{b}}` | AST-CAT-2/3 报错（对应具体项），退出 1 |
| **T-D04-F03-N4（R2.1，F06/F07；R2.2 补 F10）** | 反向 | `enums` 合法数组混入普通消息命名空间、`errors.codes` 为数组/嵌套对象/含占位符/含 `http_404` 或 `http_{status}` 键；顶层误加未登记分区（如 `"randomNamespace": { "message": "未登记的消息分区" }`） | 分区规则分别命中：普通命名空间数组由 AST-CAT-1 拒绝；`enums` 结构由 AST-CAT-2 校验；`errors.codes` 由 AST-CAT-4 拒绝；顶层未登记命名空间由 **AST-CAT-5** 拒绝（不落入 AST-CAT-1 通过）；无跨规则误报；退出 1 |
| **T-D04-F03-P3（R2.2 必需，F10）** | 正向 | 目录含全部白名单命名空间（`common`、`app`、`nav`、`projects`、`repositories`、`snapshots`、`evidence`、`audits`、`contributions`、`dossier`、`profile`、`gap`、`errors`、`enums`、`units`，其中 `units.byte="B"`、`units.kib="KiB"`、`units.mib="MiB"`） | AST-CAT-5 通过；`units.*` 按普通消息叶子通过 AST-CAT-1；AST-CAT-2/3/4 无误报；退出 0；`t("units.kib")` 通过 `tsc --noEmit` |
| **T-D04-F03-P4（R2.2 必需，F14）** | 正向 | 目录中 `common.unknownValue="未知状态"`、`common.unknownValueWithCode="未知状态（{code}）"`；`enums.projectStatus` 为数组 | `tsc --noEmit` 通过；AST-CAT-2 对 `enums` 通过且不触发 CAT-1；AST-CAT-3 仅允许 `common.unknownValueWithCode` 使用 `{code}`；`t("enums.unknownValue")` 编译失败（反向类型夹具） |
| T-D04-F03-B1 | 边界 | `errors.codes` 含 `__proto__` 键，或错误码查询 `constructor`/`toString` | 仅自有属性命中；原型属性绝不当作消息；按未知回退 |
| T-D04-F03-B2 | 边界 | 空参数对象 `{}` 对应无占位符消息、单消息多占位符（如 `{a}{b}`）、参数值为数字 0 | 类型/静态校验按期望集合判定；`0` 正常替换为 `"0"`（不当作缺失） |
| T-D04-F03-B3 | 边界 | 枚举 label 含全角标点或 `/`、消息含重复 `{code}` 以外普通花括号 | 标点允许；裸花括号/非法字符按规则报错；不依赖 HTML 转义实现换行 |

### 16.4 D04-F04 DATE / TIMESTAMPTZ / Git 原始时间

| 用例 ID | 类型 | 场景 | 预期结果 |
|---|---|---|---|
| T-D04-F04-P1 | 正向（在非 UTC 浏览器时区如 America/Los_Angeles 运行） | `formatCalendarDate("2026-09-01","day")`、`("2026-09-01","month")` | 输出 `2026/09/01`、`2026/09`，不因本地时区回退成 8 月 31 日 |
| T-D04-F04-P2 | 正向 | 测试运行环境固定 `TZ=Asia/Shanghai` 时调用 `formatInstant("2026-12-17T15:20:36Z")`；另在 `TZ=UTC` 环境调用同一输入 | 前者输出 `2026/12/17 23:20:36`；后者输出 `2026/12/17 15:20:36`——证明产品按运行时本地时区展示（非硬编码 Asia/Shanghai），且固定测试 TZ 可确定性断言 |
| T-D04-F04-P3 | 正向 | Git 原始时间 `seconds=1734456789`, `tz="+0800"`（默认展示）；若启用可选 `formatUnixSeconds` 在固定测试 `TZ=Asia/Shanghai` 下调用 | 默认展示保留原始 Unix 秒 + `tz` 原文（主信息不被替换）；可读补充仅作附加信息展示且仍标注原始 `tz`；原始值始终可见 |
| T-D04-F04-N1 | 反向 | 日期非法（`2026-02-30`、`2026-9-1`、month 精度但日=15、null 日期却传 precision） | 返回 `common.invalidDate` / `common.unknownDate`，不输出 `Invalid Date`/`NaN` 或裸异常 |
| **T-D04-F04-N2（R2.1 扩展，F08）** | 反向 | `formatInstant` 非法输入全集：无偏移（`2026-12-17 15:20:36`）、空格分隔、小写 `z`、无冒号偏移 `+0800`、`2026-02-30T15:20:36Z`、`2026-13-01T00:00:00Z`、非闰年 `2025-02-29T00:00:00Z`、`2026-12-17T24:00:00Z`、`2026-12-17T15:60:00Z`、`2026-12-17T15:20:60Z`、偏移 `+15:00`/`+14:30`/`+08:60`/`-25:00`；把 Git Unix 秒直接传给 `formatInstant` | 全部返回 `common.invalidTime`（开发 warn）；不依赖 `Date.parse` 宽松解析、不猜测时区、不产出错误时间 |
| **T-D04-F04-N2b（R2.1 边界）** | 边界 | 合法边界 ISO：`2024-02-29T23:59:59Z`（闰日）、`2026-12-17T15:20:36.1Z`（1 位小数）、`.123456789Z`（9 位小数）、`+14:00` 偏移、`-00:00` | 全部接受并正确换算；展示到秒不四舍五入；10 位小数/无小数分隔符等拒绝为 `common.invalidTime` |
| T-D04-F04-N3（R2.2 扩展 F12） | 反向 | Git 原始时间 `tz="UTC"`/`"+8"`/空；`formatUnixSeconds` 输入非法/越界全集：`"1734456789abc"`、`" 1734456789 "`、`"+1734456789"`、`"00173"`、`"173.0"`、`"1e9"`、`""`、`"8640000000001"`、`"-8640000000001"`、`"9007199254740993"`（超安全整数且超 Date 范围）、`NaN`、`Infinity`、`1734456789.5`、`Number.MAX_SAFE_INTEGER + 1`（非安全整数）、`{}`/`true`（运行时防御）；合法对照：`"1734456789"`、`1734456789`、`"-86400"`、`"-8640000000000"`、`"8640000000000"`、`"0"`、`0` | 非法/越界一律返回 `null`，**不得**先转 Number 导致 `"9007199254740993"` 静默丢精度；合法值：范围内经 BigInt 校验后精确转换（负秒 -86400 在 `TZ=UTC` 下输出 `1969/12/31 00:00:00`），`"1734456789"` 与 `1734456789` 结果一致；可读补充为 `null` 或 `tz` 异常时原始 Unix 秒与原始 `tz` 仍原样展示、不被隐藏/替换 |
| **T-D04-F04-B4（R2.2 必需，F13 低年份）** | 边界 | `formatCalendarDate` 输入：`"0050-01-01"`、`"0044-03-15"`、`"0099-12-31"`、`"0000-01-01"`（低年份）；`"1000-01-01"`（下界）、`"9999-12-31"`（上界）；`"2026-09-01"`（常规对照） | `0000`–`0999` 一律返回 `common.invalidDate`（不显示 1950/1944 等错误年份）；`1000-01-01` → `1000/01/01`、`9999-12-31` → `9999/12/31`（month 精度下界 `1000-01-01` → `1000/01`）；实现代码不含 `Date.UTC(` 调用（或经等价断言证明未使用低年份特判构造） |
| T-D04-F04-B1 | 边界 | `formatCalendarDate("2024-02-29","day")`（闰日）、`"2026-02-01","month"` | 正常输出 `2024/02/29`、`2026/02` |
| **T-D04-F04-B2（R2.3 扩展，F15 日期范围展示矩阵）** | 边界 | 按 §8.2 展示矩阵逐项调用 `formatDateRange`：① `("2024-06-01","month",null,null,true)` → `open_ended`；② `("2024-06-01","month","2026-09-01","month",false)` → `definite_valid`；③ `("2024-06-01","month","2024-06-01","month",false)` → `indeterminate`；④ **`("2024-06-01","month",null,null,false)` → `not_comparable`/`end_unknown`**；⑤ `(null,null,null,null,true)`、`(null,null,"2026-09-01","month",false)`、`(null,null,null,null,false)` → `missing_start` 变体；并检查消息目录与组件源码 | ① `open_ended` → **`2024/06 至今`**（`t("common.dateRangeOpen")`）；② `2024/06 至 2026/09`（`t("common.dateRange")`）；③ `2024/06 至 2024/06`，按原精度并列、不调换、不输出"不早于/晚于"等确定顺序文案；④ **`end_unknown` → 必须为 `2024/06 至 结束日期未填写`**（`t("common.dateRangeEndUnknown")`），**不得只显示 `2024/06`**，且不得出现 `2024/06 至今` 或补全结束日期；⑤ `missing_start` → `开始日期未填写 至今` / `开始日期未填写 至 2026/09` / `开始日期未填写 至 结束日期未填写`，不生成 1970/2024 等虚假开始日期；所有文案经消息目录键渲染，源码中不存在硬编码"至/至今/结束日期未填写/开始日期未填写"；组件未自行拼接日期范围 |
| **T-D04-F04-B3（R2.1 修订）** | 边界 | 分别在 `TZ=UTC` / `TZ=America/New_York` / `TZ=Asia/Shanghai` 执行：DATE 格式化、TIMESTAMPTZ 格式化、Git 原始展示 | `formatCalendarDate` 与 Git 原始展示对所有 TZ 完全一致（无隐式本地时区依赖）；`formatInstant` 按各自本地时区输出对应的正确本地时间（断言各 TZ 期望值而非跨 TZ 相等）；恢复既定本地时区行为 |

### 16.5 R2.1 专项测试：字节格式化（D04-R2-F09 恢复）

| 用例 ID | 类型 | 场景 | 预期结果 |
|---|---|---|---|
| T-D04-F04-BYTES-P1 | 正向 | `formatBytes(1024)`、`formatBytes(1536)`、`formatBytes(1048576)`、`formatBytes(1536000)`（固定 `zh-CN`） | `1.0 KiB`、`1.5 KiB`、`1.00 MiB`、`1.46 MiB`（1024 进制、1/2 位小数、单位 B/KiB/MiB） |
| T-D04-F04-BYTES-B1 | 边界 | `formatBytes(0)`、`formatBytes(1023)`、`formatBytes(1024*1024 - 1)`、`formatBytes(null)`、`formatBytes(Number.NaN)`/负数 | `0 B`、`1023 B`（或 Intl zh-CN 千分位 `1,023 B`，实施时冻结一种并与测试一致）、`1024.0 KiB` 阈值下方仍 KiB 1 位小数、`null` 返回空值文案、NaN/负数返回固定非法值/空值且不出现 `NaN` |
| T-D04-F04-BYTES-N1 | 反向 | 回归断言源码/输出不含十进制 `KB`/`MB`/`GB` 单位（无 P2 契约依据与产品批准） | 检出 `KB/MB/GB` 即测试失败；锁定恢复后的 R1 行为 |

## 17. 与现有 P1/P2 的兼容性

- 除 `apps/web/src/i18n` 新目录、`apps/web/scripts` 检查脚本与组件文案/格式化调用外，不改 P2 页面结构、路由（`/?project=&tab=`）、API 客户端路径/请求契约、CSS 布局与交互；`ApiError` 改造保持 `code`/HTTP 状态/`request_id` 语义不变，仅停止展示原始 `message`。
- 不修改 P1/P2 冻结契约与后端响应结构；`errors.codes` 完整性由 D05 错误码总表兜底（未知码安全回退确保向后兼容）。
- 现有 `lib/api.ts` 内的中文字符串迁移到消息目录或 `formatApiError` 后，行为与错误可见性仅更安全（不泄露内部细节），不破坏既有成功路径。
- 后端时间字段格式（P2 审计/上传 TIMESTAMPTZ、D01 DATE/precision、Git 原始字段）保持不变，仅前端按类型选择 formatter。

## 18. 假设、依赖与剩余未决

假设：

- H-01：`apps/web` 的 TypeScript 版本支持 `createSourceFile` / `parseJsonText` 与 `ScriptKind.TSX/JSON`（现有 TS 5.6 满足）。
- H-02：Node 版本支持 `node:test`（项目当前 Node ≥ 22）；检查脚本仅 ESM。
- H-03：D05 会提供错误码总表；`errors.codes` 与后端 code 对齐由 D05 冻结，D04 只冻结格式、回退与安全策略。
- H-04：DATE 精度展示按 D01-R2.3 §10 的 `day/month` 模型、年份 1000–9999 边界与 `date_order_status`（`definite_valid`/`indeterminate`/`open_ended`/`not_comparable`）；`not_comparable/end_unknown` 按 §8.2 展示矩阵经消息目录呈现；D05 冻结 API 字段外形后前端 formatter 对接该字段。
- H-05：Git 原始时间字段按 P2 冻结契约只读展示；若字段缺失（旧快照）显示"未记录"。
- H-06：检查器不自动修复源码、不引入 ESLint 插件；可访问性与视觉回归沿用现有验证手段。
- H-07：运行环境（浏览器/Node）提供完整 `Intl` 与 `zh-CN` locale 数据；测试固定运行时 `TZ` 仅为断言确定性，不改变产品本地时区行为。
- H-08：`formatUnixSeconds` 以 `BigInt` 做范围校验（Node ≥ 22 与现代浏览器均支持）；若未来环境不支持 BigInt，须以十进制字符串长度/字典序比较等价实现并保持同一契约，不得退回 `Number` 先转换。

剩余未决（供架构师 R2.3 复审确认，非设计缺口）：

- U-I18N-01：`errors.codes` 全量最终键表与中文文案，待 D05 错误码总表（已登记 D05-G06；含年份越界错误码 `date_year_out_of_range` 的中文文案）。
- U-I18N-02：Git 原始时间可读补充是否启用（I-04 既定默认保持原始 Unix 秒 + 时区偏移，R2.1 已恢复、R2.2 冻结其输入/转换契约；若未来产品确认启用，仅作可读附加且不覆盖原始值，不改 formatter 本地时区语义）。
- U-I18N-03：D01-R2.3 业务日期 API 序列化外形（对象或平级字段）及 `date_order_status`/`date_order_reason` 是否输出，由 D05-G06 冻结后前端占位 type 对接（年份 1000–9999 已由 D01 与 D04 双侧冻结，不再是未决项）。
- U-I18N-04：检查器 `TOP_LEVEL_NAMESPACES`/`APPROVED_TECHNICAL_FIELDS`/`TECHNICAL_RAW_CONTEXTS`/`RAW_ENUM_FIELDS` 配置可在实施时按实际组件/字段扩充，只能增加不能放宽硬性规则（新增顶层命名空间或放宽须评审并同步设计变更）。
- U-I18N-05：`formatBytes` 千分位是否保留 `Intl.NumberFormat("zh-CN")` 默认分组符号由实施时与测试一起冻结（不改变 R1 的 B/KiB/MiB 单位与阈值小数位）。

## 19. 自检结果

- [x] 仅新增/修改 `docs/p3/`；R1/R2/R2.1/R2.2 文件原样保留；未改前端源码、未创建实际 `check-i18n.mjs`、未改依赖/锁文件、未改 P1/P2 代码与冻结契约、未改 `docs/dev-log/`。
- [x] 未执行 Git Add/Commit/Push，未连接数据库，未启动 P3.1、D02、D03、D05。
- [x] D04-F01～F04 原有整改与 R2.1 D04-R2-F05～F09 保持有效；R2.2 D04-R2.1-F10～F14 全部给出对应章节与正向/反向/边界测试设计（§16）。
- [x] F14（P0）：`enums.*` 仅保留枚举数组、`MessageKey` 仍排除 `enums`；未知枚举回退改为 `common.unknownValue` / `common.unknownValueWithCode`（§6.1 示例、§7、§9.3 全部引用已更正，无残留 `enums.unknownValue*` 引用）；新增 `tsc --noEmit` 与 AST-CAT-2 正向测试。
- [x] F10：`TOP_LEVEL_NAMESPACES` 白名单 + AST-CAT-5 落地（§6.1、§12.3）；`units` 正式登记为普通消息命名空间（§6.1 示例、§8.5）；`randomNamespace` 反向测试已列（§16.3 T-D04-F03-N4/P3）。
- [x] F11：AST-TEXT-3 覆盖解构 `BindingElement`、字符串/无插值模板索引、动态索引 fail-closed、本地与跨文件别名链（最多 5 层）；新增 N11/N12/N13 三类反向 fixture 与 `enumLabel` 正向对照（§12.2、§12.3、§16.2）。
- [x] F12：`formatUnixSeconds(seconds: string | number | null | undefined): string | null` 签名与转换算法冻结（十进制字符串正则、安全整数、BigInt 范围校验后转 Number、负秒、越界/超安全整数返回 null、原始值始终保留）；N3 用例覆盖（§8.1、§8.4、§16.4）。
- [x] F13：业务 DATE 年份限定 1000–9999，构造改用 `setUTCFullYear` 避开 `Date.UTC` 低年份特判；B4 低年份边界测试已列（§8.1、§8.2、§16.4）。
- [x] **R2.3 F15**：`formatDateRange` 展示矩阵冻结（§8.2），`end_unknown` 显示"`2024/06 至 结束日期未填写`"，模板来自 `common.dateRange*`（§6.1、AST-CAT-3 白名单）；`open_ended`/`missing_start`/`indeterminate` 语义保持；B2 扩展覆盖。
- [x] **R2.3 F16**：AST 来源追踪覆盖赋值解构 `({ status } = project)` 与赋值别名 `s = project.status`（§12.2 第 4 类、§12.3 AST-TEXT-2/3），新增 N14 反向 fixture 与 `enumLabel` 正向对照；无法追踪时 fail-closed。
- [x] I-01～I-07 裁决保持落实（§15）；R2.1 已恢复的浏览器本地时区、字节 B/KiB/MiB 1024 进制、I-04 原始值默认展示未被改动。

> 本文件为 D04-R2.3 定向修订交付，等待架构师 R2.3 复审；不构成 P3.1 编码授权，不宣布 P3.0 Design Freeze。