# P3.0-D04-R2 — Frontend 简体中文与国际化设计（整改稿）

- 任务：P3.0-D04（Frontend 简体中文 UI & i18n Design）— **R2 定向整改稿（DRAFT FOR ARCHITECT R2 REVIEW）**
- 日期：2026-12-18
- 阶段：P3.0 Architecture & Design（仅设计文档；**不新增依赖、不修改实际前端源码**）
- 仓库基线：`7e0a9bc7c82695f4c42f250d9170b1864f54d96c`（`apps/web` 当前 Next.js 16 App Router + React 19 + TypeScript strict + `resolveJsonModule`；无 i18n 库、无前端单测框架）
- 审查轮次：R1（2026-12-17）`CONDITIONAL PASS` → 本文件为 R2 整改稿；R1 文件 `docs/p3/P3_FRONTEND_ZH_CN_I18N.md` **原样保留为审查历史**，不覆盖。
- 整改依据：System Architect《P3.0-REVIEW-R1 — D01 / D04 定向设计整改》§4（D04-F01～F04、I-01～I-07 裁决、统一中文术语、修正 `apps/web/scripts/check-i18n.mjs` 目录定义）
- 架构决策引用：ADR-P3-004（zh-CN 默认）、ADR-P3-007（无 Coding Runtime，前端只做展示与表单校验，不执行外部内容）、ADR-P3-008（文件包优先交接）
- 说明：仓库当前**不存在** `apps/web/scripts/check-i18n.mjs`，该路径是 D04-R2 设计的目标实现位置；本轮禁止改前端代码/新增脚本，故**仅在本设计文档中定义并修正其目录与职责**，实际创建留待后续获授权的前端实施任务。

## 1. 修订记录（R1 → R2）

| 整改项 | R1 问题 | R2 处理 | 对应章节 |
|---|---|---|---|
| D04-F01 | 错误回退可能直出英文后端 `message`；未知枚举回退原值；敏感信息保护缺失 | 建立三级中文回退（已知码→中文；未知码→仅安全 `code` 的中文通用文案；非 ApiError→通用中文）；**界面永不渲染后端原始 `message`、不回显用户输入**；未知枚举经字符白名单清洗后回退"未知状态"；`request_id` 仅可折叠技术信息中显示；动态插值仅允许白名单值 | §9 |
| D04-F02 | R1 设计为"剥离注释后匹配中文"的正则/文本扫描，且脚本目录写混 | 改用**现有 TypeScript Compiler API**（已有 devDependency `typescript`）解析 AST 做文案检查（JsxText、可见属性/子表达式字面量、CJK 字面量、动态 `t()` 键、占位符实参匹配）；脚本位置明确为 **`apps/web/scripts/check-i18n.mjs`**（位于 `src/` 之外，不打包）；不新增依赖 | §5、§12 |
| D04-F03 | 消息目录型态未统一、枚举顺序依赖对象键序/数组二选一、动态键与占位符校验不足 | 统一目录：消息为嵌套对象、枚举统一为**有序数组** `[{value,label}]`；数组顺序即唯一权威；禁止任意动态键，仅 `enumLabel`/错误码内部受限查找；编译期占位符类型推导 + 运行时校验 + 目录/AST 静态校验 | §6、§7、§12 |
| D04-F04 | DATE、TIMESTAMPTZ、Git 原始时间未区分；本地时区不确定 | 三类时间类型严格分离：`DATE` 无时区按日历日期处理；`TIMESTAMPTZ` 按固定展示时区 `Asia/Shanghai` 格式化；Git Unix 秒与记录时区为原始技术元数据，不用 `Instant` 规则换算 | §8 |
| I-01～I-07 | 遗留待裁决 | 7/7 裁决落地：统一术语表、错误码清单策略、metadata 文案、Git 时间策略、固定展示时区、零新增测试策略、枚举统一数组型 | §10、§15 |
| 目录修正 | R1 树状图将 `scripts/` 画在 `src/` 内而正文写 `apps/web/scripts/` | R2 统一：`apps/web/scripts/check-i18n.mjs`；`src/i18n/` 只放配置/类型/格式化/目录 JSON；AST 扫描目录 `apps/web/src/**/*.{ts,tsx}`（排除 `src/i18n/**`） | §5 |

> 保留 R1 已通过部分：零新增依赖、零 i18n 运行时库、TypeScript 类型安全 `t()`、`enumLabel`、`formatApiError`、Intl 格式化、现有 UI 与交互结构不变、351 行盘点基线。

## 2. 交付文件清单（本轮）

| 文件 | 说明 |
|---|---|
| `docs/p3/P3_FRONTEND_ZH_CN_I18N_R2.md` | 本文件（D04-R2） |
| `docs/p3/P3_FRONTEND_ZH_CN_I18N.md` | R1，保留为审查历史，未改动 |
| `docs/p3/P3_ADR_INDEX.md` | ADR 索引（含 ADR-P3-004） |
| `docs/p3/P3_0_TASK_REGISTRY.md` | P3.0 任务登记 |
| `docs/p3/P3_0_D01_D04_R2_REVIEW_SUBMISSION.md` | 本轮交付回执 |

本轮未修改/创建 `apps/web/scripts/check-i18n.mjs` 或任何前端源码、`package.json`、锁文件、依赖。

## 3. 目标、范围与现状基线

### 3.1 目标

1. P3 及后续新增 UI 默认简体中文，保持 P2 已验收的 UI 结构、流程与可访问性不回退（ADR-P3-004）。
2. 不新增 npm 依赖、不引入第三方 i18n 库；利用现有 TypeScript 类型系统与 Compiler API 实现编译期/静态检查。
3. 消除硬编码中文/英文文案散落，建立统一消息目录、固定枚举顺序、占位符校验、错误回退与安全展示、三类时间区分与统一术语。
4. 为后续 M1（D01-R2）与 M2/M3/M4 页面提供可复用的中文规范与检查器。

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
│   │   ├── config.ts                 # LOCALE="zh-CN"、DISPLAY_TIME_ZONE="Asia/Shanghai"、占位符/错误码正则
│   │   ├── messages/zh-CN.json       # 唯一消息目录（messages + errors.codes + enums 有序数组）
│   │   ├── types.ts                  # 由 typeof zhCN 推导 MessageKey / ParamsFor / EnumGroup
│   │   ├── formatters.ts             # formatCalendarDate / formatInstant / formatGitTimestamp / 数字/字节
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

- `config.ts`：常量/正则/展示时区；不含可见文案。
- `types.ts`：纯类型推导 + `zhCN` 引用；不产生运行时逻辑。
- `formatters.ts`：纯函数，无 React 依赖，可被检查器 fixture 测试；所有可见连接词/单位从 `t()` 取（例如"未填写"）。
- `index.ts`：唯一允许进行动态键受限查找的模块；对外暴露 `t`、`enumOptions`、`enumLabel`、`formatApiError`、`hasMessage`（仅内部模块可用）。
- 组件：只能 import `@/i18n` 的公开 API，不得直接 import JSON 或拼接 `t()` 键。

## 6. 统一消息目录、键命名、枚举顺序与占位符校验（D04-F03）

### 6.1 `zh-CN.json` 统一型态（唯一权威）

```json
{
  "common": { "loading": "加载中…", "retry": "重试", "unknownDate": "未填写", "invalidDate": "日期无效", "invalidTime": "时间无效", "present": "至今", "unknownValue": "未知状态" },
  "nav": { "projects": "项目", "repositories": "代码仓库", "snapshots": "仓库快照", "evidence": "工程证据", "audits": "审计", "contributions": "贡献声明", "dossier": "工程档案" },
  "errors": {
    "unknown": "操作失败，请稍后重试。",
    "unknownWithCode": "操作失败（错误码：{code}）。请稍后重试。",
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

1. **消息命名空间**：按页面/域划分（`common`、`app`、`nav`、`projects`、`repositories`、`snapshots`、`evidence`、`audits`、`contributions`、`dossier`、`errors`、`enums`、未来 `profile`、`gap` 等）；叶子键 camelCase；键名描述语义而非英文原句（如 `dossier.emptyTitle`）。
2. **消息叶子必须是字符串**；禁止空串/纯空白；消息中不写 HTML；不写尾随空格；标点用中文全角（代码/URL/版本号占位除外）。
3. **枚举统一为有序数组**（关闭 I-07）：`enums.<group>` 一律为 `[{ "value": string, "label": string }, ...]`，`value` 与后端/契约原始代码逐字一致，`label` 为中文显示名。**数组顺序是下拉框/标签/图例的唯一权威顺序**，禁止依赖 JSON 对象键顺序、禁止 `Object.keys` 排序、禁止在组件内再次声明顺序或 `*_LABELS` 常量。`enumOptions(group)` 返回数组，`enumLabel(group, raw)` 查 Map。
4. **枚举值引用**：下拉选项的提交值必须使用 option.value，不得使用 label 作为 value；新增枚举值必须同时新增目录项（并由检查器保证类型与运行时可用）。
5. **占位符语法**：`{name}`，`name` 正则 `^[a-z][a-zA-Z0-9]{0,31}$`；同一消息内不得重复；左右花括号必须成对，不允许嵌套；消息中字面 `{`/`}` 一律禁止（无转义机制，避免歧义）。
6. **错误码目录**：`errors.codes` 键使用与后端逐字一致的 `code`（正则 `^[a-z][a-z0-9_]{0,63}$`）；只放面向用户的中文安全文案，**不包含** `{message}` 占位符，不引用后端 `message` 或请求字段。
7. **禁止在 JSON 中写前导/尾随空白差异**；目录按固定排序提交（命名空间分组、键字母序、枚举数组按业务顺序），避免无意义 diff。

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
  1. `enumLabel(group: EnumGroup, raw: string | null | undefined): string`：`group` 为编译期类型；`raw` 先按安全码正则（`^[a-z0-9][a-z0-9_.-]{0,39}$`）清洗，有效则查预构建 `Map<EnumGroup, Map<string,string>>`；未命中时用 `enums.unknownValue` 或 `enums.unknownValueWithCode`（`{code}` 仅放已清洗代码）；无效 raw 一律 `enums.unknownValue`（§9.4）。
  2. `errorMessageForCode(code: string)`：仅接受正则 `^[a-z][a-z0-9_]{0,63}$` 的安全 code，使用对象自有属性查找（`Object.prototype.hasOwnProperty`）防止原型链；未知回退（§9）。
- 组件中不得拼接键（如 `t(\`projects.${k}\`)`）、不得直接 import `messages/zh-CN.json`、不得使用 `any`/`as any` 绕过 `MessageKey`。
- `enumOptions(group)` 返回只读数组（`readonly`），由目录数组直接得到，保证顺序唯一。

## 8. 格式化规范：DATE / TIMESTAMPTZ / Git 原始时间（D04-F04）

统一约定：`config.ts` 导出 `LOCALE = "zh-CN"`、`DISPLAY_TIME_ZONE = "Asia/Shanghai"`（固定，不随运行环境变化）；所有 formatter 为纯函数并可被检查器 fixture / 未来 `node:test` 测试；**不把三种时间混用同一 formatter**。

### 8.1 类型与职责划分

| 类型 | 来源字段示例 | 语义 | 允许的 formatter | 禁止 |
|---|---|---|---|---|
| `DATE`（日历日期） | D01-R2 `education_records.start_date/end_date`、`career_goals.target_date`、`git_snapshots` 之外契约中无时区的日期字段（如未来日期类） | 无时间、无时区的日历日期 + 精度 `day/month` | `formatCalendarDate(date, precision)` | `new Date("YYYY-MM-DD")` 后按本地时区格式化（避免 UTC 午夜跨日）；套用 `formatInstant` |
| `TIMESTAMPTZ`（瞬间） | `created_at/updated_at/confirmed_at`、`uploaded_at`、`generated_at` 等 P1/P2 审计时间 | UTC 时刻，API 返回 ISO-8601 带偏移（`Z` 或 `+00:00`） | `formatInstant(iso)` | 当作本地字符串截断显示；按浏览器时区本地化（本设计固定产品展示时区） |
| Git 原始时间 | P2 `git_snapshots.author_timestamp` / `committer_timestamp`（Unix 秒，BigInt 字符串，可为负）与 `author_tz` / `committer_tz`（如 `+0800`） | Git 提交记录自带的原始时间戳与记录时区，属于技术元数据 | `formatGitRawTimestamp(seconds, tz)`（可读补充）+ 原始值直接展示 | 转成 `Date` 后按 `Asia/Shanghai` 或浏览器时区重排；丢失原始秒/时区；把负秒当非法直接吞掉 |

### 8.2 `formatCalendarDate(date: string | null, precision: "day" | "month" | null): string`

- `date == null || precision == null` → `t("common.unknownDate")`（"未填写"）；不得显示占位日期（如 1970/01/01）。
- 输入格式须为 `YYYY-MM-DD` 且为真实日历日期（用 UTC 构造校验 round-trip，不依赖本地时区）；`month` 精度要求日为 `01`（D01-R2 规范），否则判定非法。
- `day`：以 `Date.UTC(y, m-1, d)` 构造后使用 `Intl.DateTimeFormat("zh-CN", { year: "numeric", month: "2-digit", day: "2-digit", timeZone: "UTC" })`（或等价定点格式化）输出如 `2026/09/01`；**显式 `timeZone: "UTC"` 抵消运行时本地时区**。
- `month`：使用 `{ year: "numeric", month: "2-digit", timeZone: "UTC" }` 输出如 `2026/09`；不显示日。
- 非法/无法解析 → `t("common.invalidDate")`；开发环境 `console.warn` 记录字段上下文（不含用户输入正文）。
- 配套 `formatDateRange(start, startPrecision, end, endPrecision, isCurrent)`：拼接连接词从消息目录取，`isCurrent=true` → `… 至今`；`end` 未知且 `isCurrent=false` → 只显示开始，不渲染 `"undefined"`/`"Invalid Date"`。

### 8.3 `formatInstant(iso: string | null | undefined): string`

- 输入必须为带明确偏移的 ISO-8601（`Z` 或 `±hh:mm`）；无偏移或非法 → `t("common.invalidTime")`（开发 warn）；null → `t("common.unknownValue")` 或调用方按场景传入空文案。
- 使用 `Intl.DateTimeFormat("zh-CN", { timeZone: DISPLAY_TIME_ZONE, year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: false, hourCycle: "h23" })`，输出 `2026/12/17 23:20:36`（24 小时制）。
- 该输出固定为北京时间（UTC+8），与 E2E 快照确定性一致；若需在 UI 提示时区，可在表头/字段标签写明"（北京时间）"，不逐条附加时区后缀。
- 不使用浏览器本地时区（关闭 I-05）；不将 `date` 字符串直接裁剪（例如 `slice(0,16)`）代替格式化。

### 8.4 `TIMESTAMPTZ` 与 Git 原始时间在快照页的并存规则（关闭 I-04）

- `git_snapshots` 详情/列表中，作者/提交者时间以 **原始技术信息** 为主显示：
  - 原始值：`author_timestamp`（Unix 秒）与 `author_tz`（如 `+0800`），如 `作者时间（原始）：1734456789 (+0800)`；缺失时显示"未记录"；即使无法解析也不隐藏原始秒。
- 可选的可读补充由 `formatGitRawTimestamp(seconds, tz)` 生成：仅按**记录时区 `tz`** 换算（绝不使用 `Asia/Shanghai` 或浏览器时区），格式如 `2024/12/18 09:33:09（按提交记录时区 +0800）`；`seconds` 允许负值（1970 前）并正确换算；`tz` 非 `±HHMM` 或 `seconds` 非法/超范围（如超过 JS Date 可表示范围）时返回 `null`，UI 仅展示原始值。
- 禁止把 Git 原始时间传给 `formatInstant` 或 `formatCalendarDate`；禁止用浏览器 `new Date(seconds*1000).toLocaleString()` 覆盖原始语义。
- `commit_message` 等原始文本原样展示（`<pre>` 保留换行），不翻译；仅 React 默认转义。

### 8.5 数字、百分比、字节与空值

- 数字：`Intl.NumberFormat("zh-CN")`；百分比沿用 P2 展示口径，不在前端重新四舍五入改变契约值；字节大小使用十进制（与 P2 上传限制命名一致）并加单位 `B/KB/MB/GB`。
- 布尔/缺失：不使用裸 `true/false/null/undefined` 展示；按语义从目录取"是/否/未填写/未知/未关联"；`0` 是有效值，不得与空值混淆。

## 9. 错误文案、未知枚举回退与敏感信息保护（D04-F01）

### 9.1 错误模型与展示原则

- `lib/api.ts` 的 `ApiError` 仅暴露 `{ code, status, requestId }`（可保留内部 `rawMessage` 仅供开发控制台调试，**不得传入任何 UI 组件/JSX**）；`ApiError.message` 不参与展示。
- 所有错误展示入口统一走 `formatApiError(error): { title: string; detail?: string; requestId?: string }`：
  1. 已知错误码：查 `t("errors.codes.<code>")`（通过内部安全查找，不走用户拼接）；返回对应中文安全文案。
  2. 未知/空/非法 `code`：不显示后端英文 `message`；若 `code` 通过安全正则 `^[a-z][a-z0-9_]{0,63}$` → `t("errors.unknownWithCode", { code })`（"操作失败（错误码：xxx）。请稍后重试。"）；否则 → `t("errors.unknown")`（"操作失败，请稍后重试。"）。
  3. 网络错误/超时/响应解析失败（非 `ApiError`）：按类型映射 `errors.network`/`errors.timeout`/`errors.unexpected` 等固定中文；未知异常一律 `errors.unknown`，**不渲染 `error.message` 或堆栈**。
  4. `request_id`：仅当满足 `^[A-Za-z0-9_.:-]{1,128}$` 时，放入可折叠的"技术信息"区域显示（不放入主错误横幅）；否则丢弃。`status` 仅辅助内部日志，不直接面向用户。
- 初始 `errors.codes` 至少覆盖后端已知基线码（`validation_error`、`internal_error`、`http_{status}` 中 4xx/5xx 常见、`project_archived`、`repository_not_found`、`repository_unavailable`、`commit_not_found`、`cross_project_reference`、`git_timeout`、`git_unavailable`、`invalid_patch`、`rejected_binary`、`rejected_sensitive`、`upload_too_large`、`upload_storage_full`、`duplicate_evidence_reference`、`upload_commit_uncertain`、`upload_integrity_failed`、`upload_storage_unavailable`、`version_conflict`、`idempotency_conflict`、`database_unavailable` 等）；**完整清单与最终文案以 D05 错误码总表为准（I-02）**，新增后端码必须同步补充目录，否则自动走未知回退。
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
- `raw` 未命中但符合安全码格式（`^[a-z0-9][a-z0-9_.-]{0,39}$`）→ 返回 `t("enums.unknownValueWithCode", { code: raw })`，如"未知状态（legacy_status）"；开发环境 `console.warn` 提示缺失枚举映射（仅 group/code 技术标识，不含业务数据）。
- `raw` 为空/格式异常/超长 → 返回 `t("enums.unknownValue")`（"未知状态"）；不得把任意后端字符串原样回显到 UI（防注入/版式破坏/敏感透传）。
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

### 12.2 使用的 TypeScript Compiler API

- 源文件解析：`ts.createSourceFile(fileName, text, ts.ScriptTarget.Latest, /*setParentNodes*/ true, scriptKind)`（`.tsx` 用 `ts.ScriptKind.TSX`，`.ts` 用 `TS`）；通过 `ts.forEachChild` 递归遍历 AST；**注释天然不在 AST 中**，无需任何注释剥离/正则；CJK 检测用 Unicode 正则 `/[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]/u` 作用于 AST 字符串值。
- 目录 JSON 解析：用 `ts.parseJsonText("zh-CN.json", text)`（或 `createSourceFile(..., ScriptKind.JSON)`）遍历 `ObjectLiteralExpression` 属性节点，检测**重复键**（`JSON.parse` 会静默覆盖，不使用纯 `JSON.parse` 判重）、空字符串/非字符串叶子、枚举数组结构（每项恰含 `value`/`label` 字符串且 `value` 组内唯一）。格式化/类型检查仍由 `tsc --noEmit` 通过 `resolveJsonModule` 的 `typeof zhCN` 保证。
- 诊断位置：使用 `sourceFile.getLineAndCharacterOfPosition(node.getStart(sourceFile))` 输出 `相对路径:行:列  [规则ID] 说明`；退出码：有错误 `1`，否则 `0`；支持 `--json` 输出机器可读结果（CI 可选）。

### 12.3 AST 规则集（硬性错误）

扫描根：`apps/web/src`，匹配 `**/*.ts`、`**/*.tsx`，排除 `apps/web/src/i18n/**`（实现代码含技术正则/locale 常量；目录 JSON 不在此扫描中，由 12.2 单独校验）、`node_modules`、`.next`、`dist`、`*.d.ts`。

| 规则 ID | 检查对象（AST 节点） | 判定 | 说明 |
|---|---|---|---|
| AST-CAT-1 | JSON 目录 AST | 重复键、空串/纯空白叶子、非字符串叶子、空消息 | 目录结构错误 |
| AST-CAT-2 | JSON `enums.*` AST | 枚举值必须为数组；每项为仅含 `value`、`label` 的对象字面量，均为非空字符串；组内 `value` 唯一、label 非空；禁止对象型枚举 | 统一枚举型态（F03） |
| AST-CAT-3 | 消息字面量字符串 | 占位符 `{name}` 语法合法、无重复、花括号成对无嵌套；`errors.codes.*` 不含 `{message}` 等非安全占位符；错误码 key 满足 `^[a-z][a-z0-9_]{0,63}$` | 占位符/错误码校验（F03） |
| AST-JSX-1 | `ts.JsxText` | `text.trim() !== ""` 即报错（所有可见文本必须经 `t()` 或 `{expression}` 输出） | 关闭 JSX 硬编码文本（含英文/中文） |
| AST-JSX-2 | `ts.JsxAttribute` 字符串初始化或模板表达式初始化 | 属性名属于用户可见属性集合（`placeholder`、`title`、`aria-label`、`aria-description`、`alt`、`label`、`hint`、`summary`、`description`）或本地展示组件（`Panel`/`Field`/`Notice`/`EmptyState`/`ErrorBanner`/`Badge` 等由脚本配置的组件）对应 props，且初始值为含字母/CJK 的字面量/无参模板 → 报错；空串/纯空白/纯标点允许；`{t(...)}`、`{enumLabel(...)}`、变量允许 | 防可见属性硬编码英文/中文；技术属性（`className`、`type`、`value`、`data-*`、`role`、`href`、`id`、`key`、`name`）不检查 |
| AST-JSX-3 | `ts.JsxExpression` 作为子节点 | 表达式直接是字符串字面量/模板字面量（`{"text"}`、`{cond ? "是" : "否"}` 的分支字面量）→ 报错；纯空白 `{" "}` 允许；标识符/调用表达式允许 | 防 `{condition ? "已归档" : "进行中"}` 类硬编码 |
| AST-STR-1 | 任意 `ts.StringLiteral` / `ts.NoSubstitutionTemplateLiteral` / `ts.TemplateExpression` 的文本段 | 含 CJK 字符 → 报错（全 `src` 非 i18n 源码禁止中文字面量） | 替代 R1 正则扫描，且不受注释干扰 |
| AST-KEY-1 | `t(...)` 调用（按导入名 `t` 识别，来自 `@/i18n` 或相对 i18n 模块） | 第一实参不是 `StringLiteral`（非静态键）→ 报错；`t(\`...\`)`、变量、拼接、`as any` 均报错；静态键不在目录叶子中 → 报错 | 禁止动态 `t()` 键 |
| AST-KEY-2 | `enumLabel(...)` / `enumOptions(...)` | 第一实参必须是静态可用 `enumLabel` 的 group 字符串字面量（且存在于目录 `enums`）→ 否则报错 | 受控动态枚举 |
| AST-CALL-1 | 静态键 `t("key", params)` 调用 | 期望占位符集合（由目录解析）非空时第二实参必须是对象字面量且键集合**恰好一致**（缺失/多余报错）；期望为空时不得传第二实参（除未使用参数规则）；第二实参含 spread 或非字面量 → 报错；占位符值为字面量且为空串 → 报错 | 占位符一致性 |
| AST-IMP-1 | `ImportDeclaration` | 组件/页面不得直接 import `src/i18n/messages/*` 或 `zh-CN.json`；不得从 i18n 内部模块导入 `hasMessage` 等内部函数；不得使用 `dangerouslySetInnerHTML` 渲染翻译消息（AST-JSX-4 检测属性名） | 封装边界与安全 |

> 说明：检查器以保守、可判定的 AST 规则为主，不追求 NLP 语义识别；未覆盖的少量英文短标签可通过代码评审与目录治理补足；所有规则均在 `check-i18n.fixtures/` 有正/反夹具（§16）。

### 12.4 输出与退出

- 标准输出按文件分组列出全部违规：`<relativePath>:<line>:<col> [AST-JSX-1] 可见文本必须使用 t()：...`；末尾汇总 `scanned N files, M violations`。
- `--fix` 不提供（不自动改源码，避免破坏语义）；`--json` 输出 `{ filesScanned, violations: [{ file, line, column, rule, message }] }`。
- 退出码：0 = 通过；1 = 有违规或目录读取/解析失败；2 = 用法错误。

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
3. 所有时间显示符合 §8：DATE 无时区偏移、TIMESTAMPTZ 固定北京时间、Git 原始时间保留原始秒/时区且不混用；错误与未知枚举回退符合 §9，无后端英文 `message`/用户输入透传。
4. 术语与页面文案符合 §10（工程档案、工程实践档案工作区、metadata 新描述、中文优先+代码括注）。
5. 不新增依赖/锁文件变更；现有页面结构、流程、可访问性与 P2 行为不回退。

## 15. I-01～I-07 裁决落实台账

| 编号 | R1 待裁决事项 | R2 裁决结果 | 落点 | 状态 |
|---|---|---|---|---|
| I-01 | 术语表措辞（Dossier、页头英文副标题、`created_by` 等字段标签） | 统一 §10.1 术语：Dossier=工程档案；页头中文副标题"工程实践档案工作区"；字段 `中文名（code）`；symlink/submodule 中文主标+代码括注；Fixture/Rule 中文基线译名 | §10 | CLOSED |
| I-02 | `errors.codes` 完整中文清单依赖 D05 | R2 给出已知基线码初始中文文案，并强制未知码安全回退不展示后端 message；完整清单以 D05 错误码总表为准并纳入 D05-G06 登记 | §9.1、任务登记 | CLOSED（清单归属 D05） |
| I-03 | `layout.tsx` metadata 含"（P0 基础骨架）" | 改为"面向目标岗位的 AI 求职竞争力构建工作台"；title 保持 `AI Career Workbench` | §10.2 | CLOSED |
| I-04 | 快照作者/提交者 Unix 秒是否本地化 | 保留 Unix 秒 + 原始时区为权威展示（技术元数据）；可读补充只按记录时区 `±HHMM` 换算并标注，不套用 `Asia/Shanghai`/浏览器时区；非法时仅显示原始值 | §8.4 | CLOSED |
| I-05 | 默认运行时本地时区 vs 固定 Asia/Shanghai | 固定 `DISPLAY_TIME_ZONE = "Asia/Shanghai"`（UTC+8，24 小时制）；`DATE` 无时区；Git 原始时间用记录时区；不随浏览器时区变化 | §8、§8.1 | CLOSED |
| I-06 | 无前端单测框架 | 不新增依赖；类型/静态由 `tsc`/`check-i18n`/`eslint`/`next build` 保障；检查器与 formatter 夹具自测使用 Node 内置 `node:test`（`node --test`）与临时 fixture；交互回归沿用现有 E2E/冒烟；不引入 Vitest/Jest | §5、§12、§16 | CLOSED |
| I-07 | 枚举选项数组型 vs 对象型字典 | 统一为**有序数组** `[{value,label}]`（`enums.*` 全组一致）；数组顺序唯一权威；`enumOptions` 返回有序数组，`enumLabel` 由 Map 查 label；禁止对象枚举与组件内排序/常量 map | §6.1、§7 | CLOSED |

## 16. 测试设计（D04-F01～F04 正向 / 反向 / 边界）

> 本轮不执行测试、不创建测试代码；下表为未来实施验收规格。检查器与 formatter 的自动化用 Node 内置 `node:test` + 合成 fixture（零新增依赖）；类型与构建用现有 `tsc --noEmit` / `eslint` / `next build` / `npm run check:i18n`。

### 16.1 D04-F01 错误回退、未知枚举与敏感信息

| 用例 ID | 类型 | 场景 | 预期结果 |
|---|---|---|---|
| T-D04-F01-P1 | 正向 | 后端返回 `{code:"project_archived", message:"Project is archived", request_id:"req-1"}` | 界面展示目录中文"项目已归档，不能执行此操作。"；不出现英文 `Project is archived`；`request_id` 仅在折叠技术信息可查 |
| T-D04-F01-P2 | 正向 | 未知枚举 raw=`legacy_status`（合法安全码，未在目录） | 显示"未知状态（legacy_status）"；不崩溃；开发环境仅 warn group/code；提交值不被改写 |
| T-D04-F01-N1 | 反向 | 未知错误码 `internal_error` 后端 message 含英文内部细节（如 SQL 片段） | 仅显示通用中文 + 安全 code；**不展示**后端 message/SQL/堆栈；表单失败不回显用户输入值 |
| T-D04-F01-N2 | 反向 | 未知枚举 raw 含 HTML/超长/空格/特殊字符（如 `<img onerror=...>` 或 200 字符） | 清洗不通过 → 仅显示"未知状态"，不原样回显、不产生可执行节点 |
| T-D04-F01-N3 | 反向 | 网络异常/非 JSON 响应（`TypeError: Failed to fetch` 等） | 映射固定中文网络/意外错误文案，不显示异常对象文本 |
| T-D04-F01-B1 | 边界 | `code` 为空串/`__proto__`/`constructor`/超 64 字符；`request_id` 含非法字符 | 错误码按非法→`errors.unknown`；原型键不被当作已知码；非法 request_id 丢弃不显示 |
| T-D04-F01-B2 | 边界 | 已知枚举组中存在 `value` 但目录 `label` 为空串（构造非法目录） | `check-i18n` AST-CAT-2 报错阻止合入；运行时若仍遇到按未知回退 |
| T-D04-F01-B3 | 边界 | `validation_error` 带后端细化字段 `loc/input/msg` 含用户邮箱/手机号样字符串 | UI 仅显示固定中文校验文案，不显示 loc/input/msg 原文（敏感保护） |

### 16.2 D04-F02 TypeScript Compiler API AST 检查器

| 用例 ID | 类型 | 场景（fixture） | 预期结果 |
|---|---|---|---|
| T-D04-F02-P1 | 正向 | 合规组件：全部可见文本经 `t("...")`、属性 `{t("...")}`、枚举经 `enumLabel`、模板占位符实参匹配 | `check-i18n` 退出 0，0 违规，扫描统计包含该文件 |
| T-D04-F02-N1 | 反向 | `JsxText` 直接写中文或英文（如 `<button>保存 Save</button>`） | AST-JSX-1 报错，带文件:行:列；退出码 1 |
| T-D04-F02-N2 | 反向 | 注释中出现中文（`// 中文注释`）但 AST 无字符串/JSX 文本 | **不报错**（证明基于 AST 而非文本正则/注释剥离） |
| T-D04-F02-N3 | 反向 | `placeholder="请输入名称"`、`{"已归档"}`、`{cond ? "是" : "否"}` | 分别命中 AST-JSX-2、AST-JSX-3；退出 1 |
| T-D04-F02-N4 | 反向 | `t(variable)`、`t(\`nav.${key}\`)`、`t("不存在的键")` | AST-KEY-1 报错（动态键/未知键） |
| T-D04-F02-N5 | 反向 | `t("errors.unknownWithCode", {})` 缺 `code`、多余占位符、含 spread 实参、或中文出现在普通字符串常量 `const x = "保存";` | AST-CALL-1 / AST-STR-1 报错 |
| T-D04-F02-N6 | 反向 | 目录 JSON 重复键（两处 `"loading"`）、对象型 `enums`、占位符写成 `{code` 或 `{a}{a}` | AST-CAT-1/2/3 报错；退出 1 |
| T-D04-F02-B1 | 边界 | `JsxText` 仅空白/换行；`{" "}`；`aria-hidden="true"`；技术属性 `className="card"`、`type="submit"`、`data-testid="x"`、`value="active"` | 均不报错（纯空白与合法技术属性白名单） |
| T-D04-F02-B2 | 边界 | `apps/web/src/i18n/formatters.ts` 内含正则/`"zh-CN"`/`"{name}"` 技术字符串；`scripts/check-i18n.mjs` 自身含中文字面量 | 因目录排除规则与 scripts 不被扫描，不报错 |
| T-D04-F02-B3 | 边界 | `.ts` 与 `.tsx` 混合、嵌套三元模板、空目录/无文件 | 正确解析；无文件时明确输出 0 扫描并有确定退出码；不因语法错误崩溃（输出解析诊断并退出 1） |

### 16.3 D04-F03 消息目录、枚举顺序、动态键与占位符

| 用例 ID | 类型 | 场景 | 预期结果 |
|---|---|---|---|
| T-D04-F03-P1 | 正向 | `enumOptions("projectStatus")` 返回目录数组顺序；`enumLabel("projectStatus","archived")` | 顺序与 `zh-CN.json` 数组逐项一致（不随对象键/字母序变化）；返回"已归档" |
| T-D04-F03-P2 | 正向 | `t("errors.unknownWithCode", { code: "x_y" })`（占位符实参类型正确）与无占位符 `t("nav.projects")` | `tsc --noEmit` 通过；运行时正确替换 `{code}`；不传多余参数 |
| T-D04-F03-N1 | 反向 | 组件写 `t(\`projects.${status}\`)` 或 `t(key as any)`；或用对象型枚举 `{"active":"进行中"}` | 分别被 `tsc`/AST-KEY-1/AST-CAT-2 拦截 |
| T-D04-F03-N2 | 反向 | `t("errors.unknownWithCode")` 缺第二参、或 `t("nav.projects", { code: "x" })` 多传参 | 编译期报错；静态检查 AST-CALL-1 报错；运行时缺参 dev error + 保留占位符名，不白屏 |
| T-D04-F03-N3 | 反向 | 目录中枚举数组含重复 `value`、缺 `label`、空数组，或占位符 `{code` 不闭合、`{a}{a}` 重复、嵌套 `{a{b}}` | AST-CAT-2/3 报错（对应具体项），退出 1 |
| T-D04-F03-B1 | 边界 | `errors.codes` 含 `__proto__` 键，或错误码查询 `constructor`/`toString` | 仅自有属性命中；原型属性绝不当作消息；按未知回退 |
| T-D04-F03-B2 | 边界 | 空参数对象 `{}` 对应无占位符消息、单消息多占位符（如 `{a}{b}`）、参数值为数字 0 | 类型/静态校验按期望集合判定；`0` 正常替换为 `"0"`（不当作缺失） |
| T-D04-F03-B3 | 边界 | 枚举 label 含全角标点或 `/`、消息含重复 `{code}` 以外普通花括号 | 标点允许；裸花括号/非法字符按规则报错；不依赖 HTML 转义实现换行 |

### 16.4 D04-F04 DATE / TIMESTAMPTZ / Git 原始时间

| 用例 ID | 类型 | 场景 | 预期结果 |
|---|---|---|---|
| T-D04-F04-P1 | 正向（在非 UTC 浏览器时区如 America/Los_Angeles 运行） | `formatCalendarDate("2026-09-01","day")`、`("2026-09-01","month")` | 输出 `2026/09/01`、`2026/09`，不因本地时区回退成 8 月 31 日 |
| T-D04-F04-P2 | 正向 | `formatInstant("2026-12-17T15:20:36Z")` | 固定输出北京时间 `2026/12/17 23:20:36`；不随运行环境本地时区变化 |
| T-D04-F04-P3 | 正向 | Git 原始时间 `seconds=1734456789`, `tz="+0800"` | 原始秒与时区主展示可见；可读补充按 `+0800` 换算并带"按提交记录时区 +0800"标注；与 `formatInstant` 同一时刻走 `Asia/Shanghai` 的结果可不同但各守规则 |
| T-D04-F04-N1 | 反向 | 日期非法（`2026-02-30`、`2026-9-1`、month 精度但日=15、null 日期却传 precision） | 返回 `common.invalidDate` / `common.unknownDate`，不输出 `Invalid Date`/`NaN` 或裸异常 |
| T-D04-F04-N2 | 反向 | `formatInstant` 输入无偏移（`2026-12-17 15:20:36`）或非法字符串；把 Git Unix 秒直接传给 `formatInstant` | 返回 `common.invalidTime`（开发 warn）；不猜测时区、不产出错误时间 |
| T-D04-F04-N3 | 反向 | Git 原始时间 `tz="UTC"`/`"+8"`/空，或 seconds 非法字符串；`seconds` 为负（如 -86400） | 非法 tz/秒：可读补充返回 `null`，页面仍保留原始值；负秒按有效 Unix 秒正确换算（1969 年） |
| T-D04-F04-B1 | 边界 | `formatCalendarDate("2024-02-29","day")`（闰日）、`"2026-02-01","month"` | 正常输出 `2024/02/29`、`2026/02` |
| T-D04-F04-B2 | 边界 | `is_current=true` 且 end 为空 vs `is_current=false` 且 end 为空 | 前者显示"至今"，后者只显示开始日期/未知结束，不混淆 |
| T-D04-F04-B3 | 边界 | 分别把运行时 `TZ` 设为 `UTC`/`America/New_York`/`Asia/Shanghai` 执行 P1–P3 | 三类 formatter 输出完全一致（Git 亦不随环境变化），验证无隐式本地时区依赖 |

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
- H-04：DATE 精度展示按 D01-R2 §10 的 `day/month` 模型；D05 冻结 API 字段外形后前端 formatter 对接该字段。
- H-05：Git 原始时间字段按 P2 冻结契约只读展示；若字段缺失（旧快照）显示"未记录"。
- H-06：检查器不自动修复源码、不引入 ESLint 插件；可访问性与视觉回归沿用现有验证手段。

剩余未决（供架构师 R2 复审确认，非设计缺口）：

- U-I18N-01：`errors.codes` 全量最终键表与中文文案，待 D05 错误码总表（已登记 D05-G06）。
- U-I18N-02：Git 原始时间可读补充是否在主视图默认显示，或在详情中显示（本设计按"原始值为权威、可读补充可选"冻结；若产品要求默认展示，只需 UI 开关，不改 formatter/语义）。
- U-I18N-03：D01-R2 业务日期 API 序列化外形（对象或平级字段）由 D05 冻结后，前端占位 type 对接即可。
- U-I18N-04：检查器具体 AST 属性/组件白名单可在实施时按实际组件 props 扩充，只能增加不能放宽硬性规则（如需放宽须评审）。

## 19. 自检结果

- [x] 仅新增/修改 `docs/p3/` 与 `docs/adr/ADR-P3-*.md`；R1 文件原样保留；未改前端源码、未创建实际 `check-i18n.mjs`、未改依赖/锁文件、未改 P1/P2 代码与冻结契约、未改 `docs/dev-log/`。
- [x] 未执行 Git Add/Commit/Push，未连接数据库，未启动 P3.1。
- [x] D04-F01～F04 全部整改并给出对应章节与正向/反向/边界测试设计（§16）。
- [x] I-01～I-07 全部裁决落地（§15，7/7 CLOSED）；统一中文术语表（§10）。
- [x] `apps/web/scripts/check-i18n.mjs` 目录定义统一修正为 `src/` 之外，扫描根 `apps/web/src` 排除 `src/i18n/**`；AST 检查使用现有 TypeScript Compiler API；零新增依赖。
- [x] 错误回退/未知枚举/敏感信息保护、统一目录/有序数组/动态键/占位符、DATE/TIMESTAMPTZ/Git 原始时间三分均明确。

> 本文件为 D04-R2 设计交付，等待架构师 R2 定向复审；不构成 P3.1 编码授权，不宣布 P3.0 Design Freeze。