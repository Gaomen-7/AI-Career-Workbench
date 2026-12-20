# P3.0-D04 — 简体中文国际化（zh-CN）前端设计

- 任务：P3.0-D04（Simplified Chinese Internationalization Design），优先级 P1，无依赖（可与 D01 并行）→ **Draft for Architect Review**
- 日期：2026-12-17
- 阶段：P3.0 Architecture & Design（仅设计文档；编码授权未授予）
- 仓库基线：`7e0a9bc7c82695f4c42f250d9170b1864f54d96c`
- 编写角色：Coding Agent（依据 System Architect《P3.0 架构决策与任务拆解》与现有 `apps/web/src` 实际代码）
- 架构决策引用：ADR-P3-004（Simplified Chinese as Default UI Language）；关联：ADR-P3-005（单用户本地模式，不改页面行为）

## 0. 交付文件清单

| 文件 | 说明 |
|---|---|
| `docs/p3/P3_FRONTEND_ZH_CN_I18N.md` | 本文件，D04 交付物 |
| `docs/adr/ADR-P3-004-simplified-chinese-default.md` | ADR-P3-004 Accepted 归档（同批） |

本次仅新增文档；未修改 `apps/web` 源码或配置、未新增依赖、未执行 Git 写操作。

## 1. 目标与边界

### 1.1 目标

落实 ADR-P3-004：**简体中文（zh-CN）成为整个产品统一的默认前端语言**，而不是某个新模块的局部功能。将现有分散在 React 组件与 `lib/api.ts` 中的用户可见文案收敛到统一消息资源，建立键命名规范、TypeScript 类型安全、Locale 格式化、错误与空态文案机制、翻译完整性检查与验收口径，为后续 P3 模块（M1 职业画像、M2 映射、M3 差距分析）与未来英文切换提供统一底座。

### 1.2 现状基线（commit `7e0a9bc` 实测）

- 前端：Next.js 16（App Router）+ React 19 + TypeScript strict；`jsx: react-jsx`、`resolveJsonModule: true`、路径别名 `@/* → ./src/*`（`apps/web/tsconfig.json`）。
- 依赖（`apps/web/package.json`）：仅 `next`、`react`、`react-dom` 及 TypeScript/ESLint 开发依赖；**无任何 i18n 库、无前端单测框架**。
- 入口：`src/app/layout.tsx`（`<html lang="zh-CN">`、metadata 文案）、`src/app/page.tsx`（渲染 `Workspace`）；无多路由，仅 `/` 单页 + 查询参数 `?project=<uuid>&tab=<tabId>` 同步项目选择与标签页状态。
- 组件：`Workspace.tsx` 承载 7 个标签页（项目 / 仓库 / 快照 / 证据 / 审计 / 贡献声明 / Dossier）；其余 7 个 Tab 组件各自包含表单、列表、提示、错误与空态文案。
- 已存在零散的简体中文常量字典：`lib/api.ts` 中的 `SOURCE_TYPE_LABELS`、`VERIFICATION_LABELS`、`EVIDENCE_TYPE_LABELS`、`AUDIT_STATUS_LABELS`、`SNAPSHOT_STATUS_LABELS`、`INTEGRITY_LABELS`、`ROLE_LABELS`，以及 `formatTime`/`shortSha`/`errorMessage`。
- 已知问题（本次设计需要解决）：
  1. 大量中文文案硬编码在 JSX 与逻辑字符串中（如校验错误、提示、按钮态、空态、`aria-label`、`placeholder`、`<option>`）。
  2. 多处以**原始英文枚举/代码值**直接展示：`layout_status`、`availability_status`、`object_type`、`content_inspection_status`、`verification_marker`、`ai_assistance_level`、`self_assessed_proficiency`、`project.status`、`truncation.policy`、`verification_status` 等。
  3. 中英混排无统一规范：如 "ID {id}"、"created_by：…"、"source_reference"、"Dossier"、"Engineering Practice Dossier"、"P2 · Engineering Practice Dossier · Workspace UI" 等。
  4. 后端 `{code, message, request_id}` 的 `message` 为英文（如 `Database connection failed`），当前 `errorMessage()` 直接拼接展示。
  5. 日期时间格式化散落在 `lib/api.ts::formatTime`（`toLocaleString("zh-CN", { hour12: false })`）与 `ui.tsx::formatBytes`。
  6. `layout.tsx` 的 metadata 描述仍写"（P0 基础骨架）"，为过期表述。

### 1.3 不做（Non-goals）

- 不实现英文切换、语言选择器、多语言路由（`/en/...`）或 Locale Cookie（ADR-P3-004 明确 P3.0 不要求）。
- 不引入 `next-intl` / `react-intl` / `i18next` 等任何新依赖；只用浏览器/Node 内置 `Intl` 与 TypeScript。
- 不改变任何页面路由、`?project=&tab=` URL 同步逻辑、`data-testid`、API 客户端语义。
- 不借 i18n 改造修改业务行为、接口调用或组件结构；不新增业务功能。
- 不修改后端错误结构 `{code, message, request_id}` 与 API 契约；不要求后端返回中文 `message`（前端按 `code` 映射，见 §6.3）。
- 不新增前端单测框架（新增框架属于新依赖，须另行批准）；完整性检查用零依赖 Node 脚本 + 现有 `tsc`/ESLint/build。

## 2. 现有页面与组件清单（含文案现状）

> 含中文源码行数由 commit `7e0a9bc` 实测统计（`Select-String '[\u4e00-\u9fff]'`），用于衡量迁移范围，不等于文案条数。

| 文件（`apps/web/src/`） | 角色 / 渲染内容 | 含中文行数 | 现有可见文案类别（实例） | 目标命名空间 |
|---|---|---:|---|---|
| `app/layout.tsx` | 根布局、`<html lang="zh-CN">`、metadata | 1 | `title`、`description`（含过期"P0 基础骨架"） | `meta` |
| `app/page.tsx` | 渲染 `Workspace` | 0 | 无文案 | — |
| `app/globals.css` | 样式（徽章 tone、布局） | 0 | 无文案（CSS `content` 未使用中文） | — |
| `components/Workspace.tsx` | 页头、健康状态、项目选择、标签导航、空选择提示 | 17 | 产品名/副标题（英文混排）、标签名（项目/仓库/快照/证据/审计/贡献声明/Dossier）、API/数据库健康徽章（检查中/正常/异常）、当前项目、未选择项目、（已归档）、进行中/已归档（只读）、刷新中/刷新项目、`aria-label="P2 工作区导航"`、引导提示 | `workspace`, `health`, `nav`, `enums.projectStatus`, `common` |
| `components/ui.tsx` | `Panel`/`Badge`/`ErrorBanner`/`Notice`/`EmptyState`/`Field`/`formatBytes`/tone 映射 | 0 | 无硬编码中文；`formatBytes` 单位 `B/KiB/MiB`；`—` 占位符 | `units`, `common` |
| `components/ProjectsTab.tsx` | 新建项目表单、项目列表、归档/重激活 | 20 | 面板标题/描述/字段标签/`placeholder`/提示、校验"项目名称不能为空"、按钮 提交中…/创建项目/选择/当前项目/归档/重新激活、状态徽章、空态、`创建 {time}`、`更新 {time}`、`技术栈：`、`项目列表 ({n})` | `projects`, `common`, `enums.projectStatus` |
| `components/RepositoriesTab.tsx` | 扫描工作区、登记仓库、关联/解除关联、全量列表 | 34 | 面板与字段标签/描述、按钮 处理中…/扫描工作区/登记仓库/登记/关联到当前项目/解除关联、成功提示 3 条、校验"请选择要关联的已登记仓库"、空态 3 条、表头、`layout_status` 原始值、`availability_status` 原始值（全量表）、`本地可用/不可用` 徽章、`候选 {n} 个`、`截断：是/否` 等 | `repositories`, `common`, `enums.layoutStatus`, `enums.availabilityStatus` |
| `components/SnapshotsTab.tsx` | 导入 Commit 快照、快照历史、快照详情与文件元数据 | 40 | 面板标题/描述/字段标签/placeholder、按钮 导入中…/导入快照/查看、校验 2 条、导入成功提示、空态 2 条、表头（Commit SHA/状态/完整性/条目数/元数据大小/导入时间/创建时间/操作等）、详情 `<dt>`（作者/提交者/编码/导入器版本等）、`（根提交）`、`symlink`/`submodule` 徽章、`object_type` 与 `content_inspection_status` 原始值、`commit_message` 标签 | `snapshots`, `common`, `enums.snapshotStatus`, `enums.integrityStatus`, `enums.objectType`, `enums.contentInspectionStatus` |
| `components/EvidenceTab.tsx` | 声明证据表单、上传证据表单、证据列表与过滤 | 44 | 分区说明 Notice、面板标题/描述/字段标签/hint/placeholder、按钮 提交中…/登记声明证据/上传中…/上传并登记证据/刷新、校验与解析错误 4 条、提示 2 条（含枚举代码 `source_type=user_declared, verification_status=unverified`）、空态、徽章文案、`来源引用：`、`created_by：`、`创建：`、`locator_json（{n} 键，仅元数据）`、`（空）`、`文件：`、`存储标识：`、`内容 SHA-256：`、过滤选项 全部来源/全部类型、表头/详情标签 | `evidence`, `common`, `enums.sourceType`, `enums.verificationStatus`, `enums.evidenceType` |
| `components/AuditsTab.tsx` | 生成审计版本、审计历史、审计详情与 `AuditOutputView` | 43 | 12 个输出分区中文标签（项目概览/目标/架构摘要/…/风险）、面板标题/描述/字段标签、按钮 生成中…/生成审计版本/查看/确认、提示 2 条、警告 未确认…、成功 已确认（confirmed）…、空态 2 条、`（无结论项）`、`关联证据：`、`缺失信息：`、`未验证/待审阅结论（{n}）`、`无`、表头、`Fixture/Rule`、`Provider` 等；`verification_marker` 原始值直接渲染 | `audits`, `auditOutput`, `common`, `enums.auditStatus`, `enums.verificationMarker`, `enums.linkRole`, `enums.sourceType`, `enums.evidenceType` |
| `components/ContributionsTab.tsx` | 新建贡献声明版本、历史列表 | 36 | 分区说明 Notice、面板标题/描述/字段标签/placeholder、按钮 提交中…/创建贡献声明、校验"责任领域不能为空"、成功提示（含枚举语义说明）、空态 2 条、`ai_assistance_level` 与 `self_assessed_proficiency` 下拉原始英文值、徽章 用户声明/AI 辅助：/熟练度：、`（未声明）`、`无（v1 起点）`、`关联证据（≤200…）`、字段分组标题（任务/设计决策/实现/测试/评审）、`声明 ID`、`父版本：`、`创建：`、`关联证据：` | `contributions`, `common`, `enums.aiAssistanceLevel`, `enums.proficiencyLevel`, `enums.sourceType` |
| `components/DossierTab.tsx` | Dossier 聚合视图（项目/仓库/快照/证据/审计/贡献分区与截断提示） | 82 | 分区说明 2 条、截断警告 4 条（含 `truncation.policy` 原始值）、面板标题/描述、按钮 刷新/重试、加载空态 `正在加载 Dossier…`、空态 6 条、表头、详情标签（项目 ID/目标/描述/技术栈/创建时间/更新时间）、`状态：{dossier.project.status}` 原始值、`availability_status`/`verification_status` 原始值、`total_count：`/`本页显示：`/`分页引用：`、`审计分区…`、`fixture_output`/`user_confirmation` 术语、`Provider … / 模板 … / 指纹 …`、`贡献声明分区…` 等 | `dossier`, `common`, `enums.projectStatus`, `enums.availabilityStatus`, `enums.verificationStatus`, `enums.sourceType`, `enums.evidenceType`, `enums.auditStatus`, `enums.snapshotStatus`, `enums.integrityStatus` |
| `lib/api.ts` | API 客户端、类型、标签字典、格式化与错误处理 | 34 | 7 个 `*_LABELS` 字典、`formatTime`（`zh-CN` locale）、`shortSha`（`—`/`…`）、`errorMessage`（`[{code}] {message}（HTTP {status}）`）、`ApiError` 默认 `HTTP {status}` | `enums.*`, `errors.*`, `common` |

合计：13 个文件，基线含中文源码行 **351** 行（文案条目数在实施阶段逐键登记）。

## 3. 目标目录与模块职责

```
apps/web/src/
├── i18n/
│   ├── config.ts            # DEFAULT_LOCALE、SUPPORTED_LOCALES、Locale 类型、消息目录映射
│   ├── formatters.ts        # 日期/时间、数字、字节、短哈希等 Locale 格式化（Intl）
│   ├── messages/
│   │   └── zh-CN.json       # 唯一 zh-CN 消息资源（用户可见文案单一事实来源）
│   ├── types.ts             # MessageCatalog / MessageKey 递归类型、占位符类型
│   └── index.ts             # t()、hasMessage()、enumLabel()、getMessages() 等公开 API
└── scripts/check-i18n.mjs   # （实施阶段）零依赖完整性检查脚本
```

> ADR-P3-004 建议的核心目录为 `i18n/config.ts`、`i18n/formatters.ts`、`i18n/messages/zh-CN.json`。`types.ts`/`index.ts` 为支撑类型安全与统一入口的轻量文件，建议随实现一并落地（若架构师要求严格限定三文件，可将类型与 `t()` 合并入 `config.ts`，不影响本设计的键与行为约定）。实施阶段同步在 `apps/web/package.json` 增加脚本 `"check:i18n": "node scripts/check-i18n.mjs"`（不新增依赖）。

### 3.1 `config.ts`

```ts
export const DEFAULT_LOCALE = "zh-CN" as const;
export const SUPPORTED_LOCALES = ["zh-CN"] as const;
export type Locale = (typeof SUPPORTED_LOCALES)[number];

// 消息目录：静态 import（Next 可打包、无运行时 fs 读取、无网络请求）
export const MESSAGE_CATALOGS = { "zh-CN": zhCN } as const;
export function getMessages(locale: Locale = DEFAULT_LOCALE) { return MESSAGE_CATALOGS[locale]; }
```

- 单一默认 locale；未来增加 `en-US` 时只扩展 `SUPPORTED_LOCALES`、新增 `messages/en-US.json` 并满足 `MessageCatalog` 形状约束（`satisfies`），无需改造页面。
- 不提供运行时切换 API；`<html lang>` 始终取 `DEFAULT_LOCALE`。

### 3.2 `types.ts` 与类型安全（无依赖方案）

`tsconfig.json` 已启用 `strict` 与 `resolveJsonModule`，据此从 `zh-CN.json` 推导所有叶子键的联合类型：

```ts
import zhCN from "./messages/zh-CN.json";

type LeafPaths<T, P extends string = ""> = {
  [K in keyof T & string]: T[K] extends string
    ? `${P}${K}`
    : LeafPaths<T[K], `${P}${K}.`>;
}[keyof T & string];

export type MessageCatalog = typeof zhCN;
export type MessageKey = LeafPaths<MessageCatalog>;   // e.g. "projects.create.title"
export type PlaceholderName<K extends MessageKey> = string; // 运行时校验占位符，见 §4.3
```

约束：

- `t(key: MessageKey, params?: Record<string, string | number>): string`：键名不是 `MessageKey` 时 `tsc` 直接报错（编译期安全）；禁止字符串拼接键名（枚举查找使用受控 helper，见 §4.4）。
- 未来第二语言资源以 `const enUS = {...} satisfies MessageCatalog` 约束形状；并在完整性脚本中做叶子键集合相等检查。
- 所有消息值为**纯文本字符串**，由 React 默认转义渲染；不使用 `dangerouslySetInnerHTML`，不在消息资源中嵌 HTML。

### 3.3 `index.ts` 公开 API

| API | 签名（示意） | 行为 |
|---|---|---|
| `t` | `t(key: MessageKey, params?) => string` | 取 `zh-CN` 消息；用 `params` 替换 `{name}` 占位符；缺少参数时保留占位符原样并在 `NODE_ENV !== "production"` 下 `console.warn`；永不返回 `undefined` |
| `hasMessage` | `hasMessage(key: string) => key is MessageKey` | 运行期判断键存在（用于后端错误码等动态键） |
| `enumLabel` | `enumLabel(prefix, raw: string) => string` | 内部用 `hasMessage`；命中 `enums.<group>.<raw>` 返回译文，否则原样返回 `raw`（保留未知枚举可见性，见 §4.4） |
| `formatApiError` | 见 §6.3 | 统一错误展示 |
| `getMessages` | `getMessages(locale?)` | 返回目录对象（供需要遍历标签数组的旧字典迁移场景，如类型下拉） |

## 4. 消息资源目录与键命名规范

### 4.1 `zh-CN.json` 顶层命名空间

```jsonc
{
  "meta":         { /* 页面 title、description */ },
  "common":       { /* 通用按钮/状态/占位符：emptyValue、refresh、retry、loading、submit… */ },
  "units":        { /* 字节单位与格式化模板：byte、kib、mib、seconds、count… */ },
  "health":       { /* API / 数据库健康徽章 */ },
  "nav":          { /* 标签导航名称与 aria-label */ },
  "workspace":    { /* 页头标题/副标题、项目选择器、状态徽章、空选择提示 */ },
  "projects":     { /* ProjectsTab 全部文案 */ },
  "repositories": { /* RepositoriesTab 全部文案 */ },
  "snapshots":    { /* SnapshotsTab 全部文案 */ },
  "evidence":     { /* EvidenceTab 全部文案 */ },
  "audits":       { /* AuditsTab 全部文案 */ },
  "auditOutput":  { /* AuditOutputView 分区标题、占位、链接表头 */ },
  "contributions":{ /* ContributionsTab 全部文案 */ },
  "dossier":      { /* DossierTab 全部文案 */ },
  "enums": {
    "projectStatus":            { "active": "进行中", "archived": "已归档" },
    "sourceType":               { "git_metadata": "Git 元数据", "user_uploaded": "用户上传", "user_declared": "用户声明", "agent_reported": "Agent 报告", "system_verified": "系统验证" },
    "verificationStatus":       { "unverified": "未验证", "source_checked": "来源已核对", "system_verified": "系统验证", "rejected": "已拒绝", "stale": "已过期" },
    "evidenceType":             { "design": "设计", "implementation": "实现", "test": "测试", "issue": "问题", "decision": "决策", "review": "评审", "contribution": "贡献", "release": "发布", "other": "其他" },
    "auditStatus":              { "draft": "草稿", "generating": "生成中", "review_required": "待审阅（未确认）", "confirmed": "已确认", "failed": "生成失败", "superseded": "已被替代" },
    "snapshotStatus":           { "available": "可用", "unavailable": "不可用", "integrity_failed": "完整性失败" },
    "integrityStatus":          { "pending": "待验证", "verified": "已验证", "failed": "验证失败" },
    "linkRole":                 { "supports": "支持", "contradicts": "反证", "context": "背景" },
    "aiAssistanceLevel":        { "none": "无", "limited": "有限", "substantial": "较多", "dominant": "主要" },
    "proficiencyLevel":         { "novice": "入门", "advanced_beginner": "进阶入门", "competent": "可胜任", "proficient": "熟练", "expert": "专家" },
    "layoutStatus":             { "ok": "正常" /* 其余取值按 API 实际枚举补全 */ },
    "availabilityStatus":       { "available": "本地可用", "unavailable": "不可用" },
    "objectType":               { "blob": "文件（blob）", "tree": "目录（tree）", "commit": "子模块（gitlink）" },
    "contentInspectionStatus":  { "not_inspected": "未检查", "inspected": "已检查", "too_large": "文件过大", "rejected_binary": "二进制已拒绝", "rejected_sensitive": "敏感文件已拒绝", "rejected_encoding": "编码不受支持" /* 以实际枚举为准 */ },
    "verificationMarker":       { "evidence_linked": "已关联证据", "user_declared": "用户声明", "unverified": "未验证", "needs_review": "待审阅" /* 以 API 实际枚举为准 */ },
    "truncationPolicy":         { "p2-dossier-truncation-v1": "P2 档案确定性截断策略 v1" },
    "employmentType":           { "full_time": "全职", "part_time": "兼职", "internship": "实习", "contract": "合同制", "freelance": "自由职业", "volunteer": "志愿经历", "other": "其他" },
    "skillLevel":               { "0": "未接触", "1": "理论了解", "2": "指导实践", "3": "独立实践", "4": "熟练/可指导他人" },
    "assessmentOrigin":         { "self_declared": "用户自评", "rule_based": "规则评价", "manual_review": "人工复核" },
    "evidenceKind":             { /* M1 职业证据 kind 中文名 */ },
    "profileStatus":            { "active": "使用中", "archived": "已归档" },
    "revisionStatus":           { "draft": "草稿", "confirmed": "已确认", "superseded": "已被替代" }
  },
  "errors": {
    "withCode": "[{code}] {message}（HTTP {status}）",
    "codes": { /* 后端错误码 → 简体中文提示，见 §6.3 */ }
  }
}
```

说明：

- 现有 7 个 `*_LABELS` 字典从 `lib/api.ts` 移入 `enums.*`（**原键值原样保留**，中文措辞不变，避免改变现有 UI 文案与既有验收脚本预期）。
- P3 相关枚举分组（`employmentType`/`skillLevel`/`assessmentOrigin`/`evidenceKind`/`profileStatus`/`revisionStatus`）在 D04 中**预留分组名与键规范**，具体键值随 D01/D05 冻结后加入；D04 实施阶段不提前加入未上线文案。
- 数组型选项（如证据类型下拉）通过 `Object.entries(getMessages().enums.evidenceType)` 生成；若需保持固定顺序，在消息资源中改为有序数组结构 `[{ "value": "design", "label": "设计" }, …]`（推荐实现时优先有序数组，避免依赖对象键顺序的隐含假设；两种形式二选一并在实现评审确认）。

### 4.2 键命名规范（冻结）

1. 结构：`<namespace>.<section>.<element>[.<variant>]`，全小写 lowerCamel 段，点号分隔，例如：
   - `workspace.header.title`、`workspace.toolbar.selectProject`、`workspace.tabs.dossier`
   - `projects.create.title`、`projects.create.nameRequired`、`projects.list.count`
   - `repositories.discover.meta.truncatedYes`、`repositories.list.empty`
   - `snapshots.detail.flag.symlink`、`snapshots.detail.label.author`
   - `evidence.declare.noticeCreated`、`evidence.locator.storageId`
   - `audits.output.sections.testingSummary`（**禁止**把任意 ID 拼进键；动态值只能作为 `{param}`）
2. 枚举：`enums.<enumGroup>.<raw_value>`；`<raw_value>` 必须与后端代码值逐字一致（snake_case 原样用于键名）。
3. 占位符：消息内使用 `{name}`（如 `{count}`、`{name}`、`{code}`、`{status}`、`{message}`）；占位符名在同一键内不可重复；不允许嵌套或格式化表达式（数字格式由调用方先经 `formatters` 处理，或使用 `Intl.NumberFormat` 后作为参数传入）。
4. 动态计数：中文无单复数变化，统一模板如 `"项目列表 ({count})"`；不引入 ICU MessageFormat / plural 语法（无依赖原则）。
5. 变体命名：`Yes`/`No`/`Empty`/`Loading`/`Error`/`Success` 后缀；按钮态用 `submit`/`submitting`（如 `projects.create.submit`、`common.submitting`）。
6. 禁止：
   - 组件内拼接用户可见字符串（如 `` `[${type}] ${title}` `` 必须改为模板消息 `audits.evidenceOption` 或拆分为独立文本节点）；
   - 在消息值中嵌入 HTML 或 JSX；
   - 复用同一键表达不同语义（同文案不同语境分别建键，便于将来英文时按语境翻译）；
   - 用原始枚举代码作为可见标签（必须经 `enumLabel`）。

### 4.3 占位符与缺失值规则

- 替换：`message.replace(/\{([a-zA-Z0-9_]+)\}/g, (m, k) => (k in params ? String(params[k]) : m))`；仅匹配已知简单标识符。
- 缺失参数：返回保留占位符的字符串（避免崩溃），开发环境告警到 `console.warn`（生产静默）。
- 空值展示统一使用 `common.emptyValue`（`"—"`）或各上下文显式空态键（如 `common.notProvided`），不再在组件内散落 `"—"`。
- 文本拼接禁止：当前如 `当前状态为 {status}，仅用于审阅…` 改为整句模板 `audits.detail.unconfirmedNotice`，参数 `{status}` 传已翻译的状态标签。

## 5. 文案迁移范围与页面影响

### 5.1 必迁范围（全部用户可见文本）

1. JSX 文本节点、按钮文字、标题、面板描述、`<option>` 文本、`<th>`/`<dt>`/`<summary>`、`<legend>`、字段标签与 hint、`placeholder`、`title`。
2. 前端校验错误与逻辑提示（如"项目名称不能为空""locator_json 必须是 JSON 对象"→ 后者可保留技术键名并以中文说明 `evidence.validation.locatorNotObject`）。
3. 成功/警告/信息 Notice 文案（含动态值参数化）。
4. 无障碍文本：`aria-label`（如 `nav`、仓库选择、仓库过滤、来源过滤、类型过滤）、`aria-label="选择要关联的仓库"` 等。
5. 枚举展示：所有 `*_LABELS` 字典与当前直接渲染的原始代码值（见 §5.3）。
6. 页面 metadata：`meta.title`、`meta.description`（同时修正过期"P0 基础骨架"表述，见 §8 未决 I-03）。
7. 格式化：`formatTime`、`formatBytes`、`shortSha` 迁移/重构至 `formatters.ts`（`shortSha` 属于显示工具，可保留为非 locale 工具，但其 `—`/`…` 符号统一经常量或消息）。

### 5.2 不翻译（技术标识保留原样，且需以中文标签/说明呈现）

| 类别 | 示例 | 规则 |
|---|---|---|
| 数据标识 | UUID、`project.id`、`commit_sha`/`tree_sha`/`object_sha`、`claim_key`、`evidence_id`、`input_fingerprint`、`content_hash` | 原样显示于等宽字体；外加中文标签（如 `审计详情 → 指纹`）；不翻译、不截断逻辑（`shortSha` 仍截断展示） |
| 技术字段名 | `locator_json`、`verification_json`、`input_manifest_json`、`source_reference`、`created_by`、`content_hash`、`verification_status`、`source_type` | 作为 API 字段名原样显示（等宽字体），必须与中文标签同现，如 `来源引用` + `source_reference`；不得让未加解释的英文字段名单独充当标题/正文 |
| JSON/代码/路径 | `locator_json` 内容、manifest JSON、`commit_message`、仓库 `path_normalized`、文件名 `display_filename` | 原样显示，不翻译不改写 |
| 协议/产品名 | `API`、`ID`、`Git`、`SHA-256`、`Commit`、`Tree`、`JSON`、`Provider`、`Fixture/Rule`、`AI Career Workbench`、`Dossier` | 见 §5.4 术语表；专有名词与品牌名保留，首次出现或独立标题需中文释义，不以纯英文句子充当界面说明 |
| 单位 | `B`、`KiB`、`MiB`、`v{n}`、`HTTP {status}` | 单位符号保留；数字使用 `Intl.NumberFormat("zh-CN")` 格式化；`HTTP` 保留 |

### 5.3 当前直接暴露的原始枚举 → 必须接入 `enums.*`

| 位置（基线） | 当前渲染 | 迁移后 |
|---|---|---|
| `RepositoriesTab` 发现结果布局状态、候选表 | `item.layout_status`、`item.layout_status === "ok"` 判断 | `enumLabel("enums.layoutStatus", item.layout_status)`；判断仍用原始值 |
| `RepositoriesTab` 全部已登记仓库表 | `repo.availability_status` 原始值 | 统一用 `enums.availabilityStatus`（与关联卡片"本地可用/不可用"一致） |
| `SnapshotsTab` 文件元数据表 | `file.object_type`、`file.content_inspection_status`、徽章 `symlink`/`submodule` | `enums.objectType`、`enums.contentInspectionStatus`；徽章文案 `snapshots.detail.flag.symlink`（如"符号链接（symlink）"）/`submodule`（"子模块（submodule）"） |
| `SnapshotsTab` 文件标志/模式 | `mode` 原样（`100644` 等） | 保留代码原值（技术标识） |
| `EvidenceTab` 过滤/选项/徽章 | 已用字典；`created_by` 字段名裸用 | 字典迁移至 `enums.*`；`created_by` 加中文标签（"创建者 created_by"） |
| `AuditsTab` 结论徽章 | `item.verification_marker` 原始值 | `enumLabel("enums.verificationMarker", …)`；未识别值原样回退 |
| `AuditsTab` Provider 列 | 固定字面量 `Fixture/Rule` | `audits.provider.fixtureRule`（"Fixture/Rule"保留专名，中文描述在面板说明） |
| `ContributionsTab` 下拉 | `AI_LEVELS`、`PROFICIENCY_LEVELS` 原始值（`none/limited/...`、`novice/...`） | `enums.aiAssistanceLevel` / `enums.proficiencyLevel`；`<option value>` 保持原始值 |
| `ContributionsTab` 徽章 | `AI 辅助：{item.ai_assistance_level}`、`熟练度：{...}` | 模板消息 + 已翻译标签 |
| `DossierTab` | `项目状态：{dossier.project.status}`、`repo.availability_status`、`item.verification_status`、`truncation.policy`、`source_type` 回退值、贡献/AI 等级原值 | 分别用 `enums.projectStatus` / `enums.availabilityStatus` / `enums.verificationStatus` / `enums.truncationPolicy`（未登记 policy 原样回退）等 |
| `Workspace` 项目状态下拉 | 已用中文；`（已归档）` 等 | 迁入消息模板 |

新增枚举值策略：后端新增枚举值时，前端在 `enumLabel` 中自动原样回退展示（不崩溃、不空串），同时在完整性检查/评审流程中要求同步补充 `enums.*`（见 §7）。

### 5.4 中英混排与术语表（建议，待 PO/架构师确认后实施）

原则：**界面正文与解释性文字一律简体中文**；技术专名/字段名/标识符可作为等宽 token 嵌入中文句子，但不得整句英文、不得出现无中文说明的英文标签。建议统一术语（括号内为保留的英文原词）：

| 现表述（基线） | 建议 zh-CN 文案键 | 建议值 |
|---|---|---|
| 页头 `P2 · Engineering Practice Dossier · Workspace UI` | `workspace.header.subtitle` | `工程实践档案工作区`（去掉与当前阶段无关的 "P2" 与纯英文串；若 PO 要求保留版本标识，可改为"工程实践档案工作区 · P2"） |
| 标签 `Dossier` | `nav.tabs.dossier` | `工程档案`（首次标题可写 `工程档案（Dossier）`；`dossier.page.title`） |
| 面板 `Engineering Practice Dossier` | `dossier.page.title` | `工程实践档案（Dossier）` |
| `locator_json（…）`、`verification_json` | 保留字段名 | 中文标签 + 字段名：`定位元数据 locator_json`、`验证信息 verification_json`；`details` summary 可保留字段名（技术查看区） |
| `created_by：{value}` | `common.fields.createdBy` | `创建者（created_by）：{value}` |
| `来源引用：…` | `evidence.card.sourceReference` | `来源引用（source_reference）：{value}` |
| `symlink` / `submodule` | `snapshots.detail.flag.*` | `符号链接（symlink）` / `子模块（submodule）` |
| `Fixture/Rule` | `audits.provider.fixtureRule` | `Fixture/Rule`（产品专名保留；旁边已有中文"Provider/模板"标签） |
| `P2 · …` 中 `API：{url}` | `workspace.header.apiBase` | `API 地址：{url}` |
| `HTTP {status}`、`SHA-256`、`Git`、`Commit`、`JSON`、`ID` | 保留 | 作为中文句子中的技术 token |

> 除上表外，迁移实施采用**纯提取、不改写**原则：现有中文文案逐字进入 `zh-CN.json`（保持验收脚本与用户认知稳定）。上表涉及措辞调整的项需 PO/架构师确认后单独落地（见 §11 未决 I-01）。

## 6. Locale 格式化与错误文案规范

### 6.1 `formatters.ts`（仅使用 `Intl`）

| 函数 | 规则 | 示例输出（zh-CN，运行时本地时区） |
|---|---|---|
| `formatDateTime(value: string \| null \| undefined): string` | `null/undefined` → `common.emptyValue`；非法日期 → 原样返回 `value`；否则 `Intl.DateTimeFormat("zh-CN", { year:"numeric", month:"numeric", day:"numeric", hour:"2-digit", minute:"2-digit", second:"2-digit", hour12:false }).format(date)`（与原 `toLocaleString("zh-CN", { hour12:false })` 语义一致） | `2026/12/17 23:20:36` |
| `formatDate(value)` | 日期展示（教育/工作经历起止、目标日期），`Intl.DateTimeFormat("zh-CN", { year:"numeric", month:"2-digit", day:"2-digit" })`；`null` → `至今` 或空值调用方决定（`common.present`/`common.emptyValue`） | `2026/09/01` |
| `formatNumber(value: number, options?: Intl.NumberFormatOptions): string` | `Intl.NumberFormat("zh-CN", options).format(value)`；计数默认无小数 | `1,234` |
| `formatBytes(bytes: number \| null): string` | `null` → `common.emptyValue`；`<1024` → `{n} B`；`<1024²` → `{x} KiB`（1 位小数）；否则 `{x} MiB`（2 位小数）；数值部分用 `Intl.NumberFormat("zh-CN", { minimumFractionDigits, maximumFractionDigits })` 生成；单位符号取自 `units.*`，保持 `B/KiB/MiB` 不翻译 | `21.7 KiB`、`1.42 MiB` |
| `formatShortSha(value: string \| null \| undefined): string` | 保持现有行为：空 → `common.emptyValue`；长度 >16 → 前 12 位 + `…`（非 locale 逻辑，归入显示工具） | `7e0a9bc7c826…` |
| `formatUnixSeconds(seconds, tz)`（可选） | 快照作者/提交者时间当前以原始 Unix 秒 + 时区偏移展示；如需本地化，使用 `Intl.DateTimeFormat("zh-CN", { timeZoneName:"short", hour12:false, … })` 并保留原始 `tz` 值标注。P3.0 建议保持现状（技术元数据），不强制更改 | — |

约束：

- 不在组件内直接写 `toLocaleString("zh-CN")` / `toFixed`；统一调用 `formatters.ts`。
- 时区策略：沿用浏览器/运行时本地时区（`Intl` 默认），不硬编码 `Asia/Shanghai`；后端时间一律 UTC ISO-8601 字符串，由前端格式化。若产品要求固定时区展示，需单独裁决（未决 I-05）。
- 不提供"进度百分比"类虚构指标格式化（遵循 `docs/UI_DESIGN.md`「禁止使用虚构进度百分比」）。
- 不在消息资源中存储已格式化数字；数字先格式化或作为参数传入模板。

### 6.2 `lib/api.ts` 瘦身

- 移除 7 个 `*_LABELS` 与 `formatTime`/`errorMessage`（迁移至 `i18n/`）；`lib/api.ts` 只保留 `API_BASE`、`ApiError`、`apiRequest`、响应类型与 `api` 方法（数据层与展示层解耦）。
- `ApiError` 保持 `status/code/requestId` 与 `message`（后端英文 message 保留为 fallback 原始信息，便于排障），不再自行拼接展示字符串。

### 6.3 错误与提示文案

- 统一入口：`formatApiError(error: unknown): { text: string; code: string | null; requestId: string | null }`（或直接返回展示字符串；推荐返回结构体供 UI 将 `requestId` 以 `title` 提供排障信息）。
- 映射规则：
  1. 若 `error instanceof ApiError`：查 `errors.codes.<error.code>` 命中 → 展示 `errors.withCode` 模板 `{code, message(译文), status}`；未命中 → 使用 `errors.withCode` 并把 `message` 设为后端原始 `error.message`（不隐藏技术信息，但外层模板中文）。
  2. 非 `ApiError`（网络错误、超时、`AbortSignal.timeout`、`JSON.parse` 等浏览器原生错误）：映射常见类型到 `errors.network` / `errors.timeout` / `errors.unexpected`；未知错误用 `errors.unknown` + 原始 message（仅开发可读）。
  3. `request_id` 不在主行展示，放入 `title` / 详情 `requestId` 参数，供上报排障。
- `errors.codes` 初始清单（实施时从 API 实际抛出的 `code` 与 D05 契约补齐，禁止凭空发明）：已确认存在于基线的代码包括 `database_unavailable`、`validation_error`、`internal_error`、`commit_not_found`、`repository_not_found`、`repository_unavailable`、`cross_project_reference`、`git_timeout`、`git_unavailable`、`invalid_patch`、`rejected_binary`、`rejected_sensitive`、`upload_too_large` 等；P2 契约还列出 `upload_storage_full`、`duplicate_evidence_reference`、`upload_commit_uncertain`、`upload_integrity_failed`、`upload_storage_unavailable`、`project_archived`、`version_conflict`、`idempotency_conflict`、`git_unavailable` 等。未登记代码走回退，不阻塞展示。
- 空状态：每个列表/面板的空态独立键（如 `projects.list.empty`、`dossier.audit.empty`），带操作引导（如"请先在'项目'页创建或选择一个项目"），与错误态、加载态分离；加载态 `common.loading` / 具体 `*.loading`。
- 成功提示 Notice 保持 `tone="ok"`，文案参数化枚举值时先翻译再传入（如 `{status}` 传 `enums.snapshotStatus.*`），避免在消息中出现原始代码。

## 7. 翻译完整性与代码约束检查

### 7.1 `apps/web/scripts/check-i18n.mjs`（零依赖 Node ≥ 22 脚本）

检查项：

1. **JSON 可解析**：读取 `src/i18n/messages/*.json`，解析失败即失败。
2. **叶子检查**：所有叶子必须为非空字符串（`trim().length > 0`）；禁止嵌套空对象；值为空 → 列出键并失败。
3. **占位符检查**：每个值中的 `{name}` 花括号成对、名称符合 `^[a-zA-Z0-9_]+$`、同键内不重复；报错定位到键。
4. **多语言形状检查**（当前仅 zh-CN 时自动通过；新增 `en-US.json` 时生效）：各 locale 叶子键集合完全相等；同键占位符集合完全相等。
5. **组件中文残留扫描**：扫描 `src/**/*.tsx`、`src/**/*.ts`（排除 `src/i18n/**` 与生成的 `.next`），先剥离 `//` 与 `/* */` 注释，再匹配 `[\u4e00-\u9fff]`；任何命中输出 `file:line` 并退出码非 0。目标：迁移完成后命中数 = 0。
6. **原始枚举直出扫描（可选增强）**：对组件源码检测 `verification_marker}`、`layout_status}`、`availability_status}` 等已知原始值渲染模式并提示改用 `enumLabel`（提示级，避免误报）。

接入：`apps/web/package.json` 增加 `"check:i18n": "node scripts/check-i18n.mjs"`；根目录可加 `"check:i18n:web": "npm run check:i18n --workspace apps/web"`。该脚本不引入任何 npm 依赖。

### 7.2 TypeScript 与 ESLint

- `tsc --noEmit`（strict）保证所有 `t()` 键在 `MessageKey` 联合内；删除未使用旧字典时无类型悬空。
- ESLint 保持 `eslint-config-next/core-web-vitals` + `typescript`；不新增插件（如需禁止 JSX 中文字面量，可由 §7.1 脚本承担，不引入新依赖）。

## 8. 可访问性（a11y）要求

1. **文档语言**：`<html lang={`${DEFAULT_LOCALE}`}>`（值为 `zh-CN`），不因文案迁移改变。
2. **语义结构保持**：现有 `main`/`header`/`nav`/`section`/`table`/`dl`/`label` 结构不破坏；`Field` 继续使用 `<label>` 包裹控件；不能仅靠 `placeholder` 作为字段标签。
3. **无障碍名称来自消息资源**：`aria-label`（导航 `nav.ariaLabel`、仓库选择 `repositories.link.ariaLabel`、过滤下拉 `evidence.filters.ariaSource`/`ariaType`、证据文件输入等）全部迁入消息键，不得硬编码。
4. **状态播报**：`ErrorBanner` 保持 `role="alert"`；成功/警告 `Notice` 增加 `role="status"`（ok/info）或 `role="alert"`（warn 视紧急程度）；异步加载文本（"正在加载 Dossier…"）通过可读文本展示，不依赖颜色（现有 Badge 颜色始终配文字，迁移后保持）。
5. **键盘与焦点**：不改变原生控件交互与现有焦点样式；导航标签使用 `<button type="button">` 保持可键盘聚焦；面板折叠 `<details>/<summary>` 保持原生可访问（summary 文本中文化）。
6. **混合语言可访问性**：中文标签后保留的英文技术 token 用等宽样式呈现；如需要可加 `lang="en"`（非强制），但中文标签必须承担语义。
7. **空态与错误可读**：空态文本完整句子；错误提示包含"发生了什么 + 代码（排障）+ 何时重试"（如"数据库暂不可用，请确认本地数据库已启动后重试"）。
8. **数字/日期可读**：统一 Locale 格式，不用 `toFixed` 生成千分位或本地化格式。

## 9. 实施步骤建议（供 P3.1 授权后执行；当前不实施）

1. **基础层**：新增 `i18n/config.ts`、`types.ts`、`index.ts`、`formatters.ts`、`messages/zh-CN.json`（先放入现有 7 个枚举字典 + 通用 common/units/errors 基础键）；新增 `check-i18n.mjs` 与 npm script。
2. **共享层迁移**：`lib/api.ts` 移除标签字典与展示函数；`ui.tsx` 的 `formatBytes` 改调 `formatters.ts`；更新所有引用。
3. **组件迁移（保持文案逐字不变、`data-testid` 不变）**：`app/layout.tsx` → `Workspace.tsx` → `ui.tsx` → `ProjectsTab` → `RepositoriesTab` → `SnapshotsTab` → `EvidenceTab` → `AuditsTab` → `ContributionsTab` → `DossierTab`。每迁一个组件运行 `tsc --noEmit` 与该组件手工/现有 E2E 冒烟。
4. **原始枚举接入**：按 §5.3 表逐项替换为 `enumLabel`；补齐缺失分组（以实际后端枚举源码为准，不臆造）。
5. **门禁**：`npm run lint:web`、`npm run typecheck:web`、`npm run build:web`、`npm run check:i18n:web` 全部 exit 0；既有 Chrome E2E 的 DOM/交互/写操作断言（基于 `data-testid` 与现有中文文案）保持通过。
6. **内容调整项**：§5.4 术语表与 §8 I-01/I-03 的措辞变化在 PO/架构师确认后单独提交，不与纯提取改动混在一个变更中。

## 10. 前端验收标准（D04）

| 验收项 | 可检验标准 |
|---|---|
| 默认页面为简体中文 | `/` 页面 `<html lang="zh-CN">`；默认进入"项目"标签；页面 title/description、导航、按钮、表单标签、表头、提示、空态、错误提示全部来自 `zh-CN.json`；无任何整句英文界面文案 |
| 不存在未经说明的混合语言界面 | 现有直接渲染的原始枚举（§5.3）全部通过 `enums.*` 输出中文；技术标识按 §5.2 规则只作为等宽 token 与中文标签同现；术语表 §5.4 经确认并落地（未确认项保留原文并登记） |
| 用户可见文案不再随意散落在组件中 | `check:i18n` 通过：`src/**/*.tsx` 与排除 `i18n/` 后的 `src/**/*.ts` 中文残留 = 0；`lib/api.ts` 不再含 `*_LABELS` 与展示文案；同一文案语义只在一个键定义 |
| 类型安全与完整性 | 传入非法键名时 `tsc --noEmit` 报错；`check:i18n` 报告 0 空值、0 占位符错误、0 键缺失 |
| 不破坏现有页面功能 | 路由 `/`、URL 查询同步 `?project=&tab=`、7 个标签页交互、`data-testid` 清单与 `api.ts` 请求行为（含 `Idempotency-Key`、30s 超时）全部不变；`lint:web`、`typecheck:web`、`build:web` exit 0；既有 E2E DOM 7/7、交互 7/7、写操作+截断 3/3 保持通过（继承 R4 基线，实施后需在授权范围内重新验证） |
| 不引入没有必要的依赖 | `apps/web/package.json` 与根 `package-lock.json` 无新增依赖；只使用 `Intl`、React、TypeScript |
| 格式化统一 | 日期时间/数字/字节全部经 `i18n/formatters.ts`；`zh-CN` 输出示例符合 §6.1；组件内无 `toLocaleString`/`toFixed` 直接调用 |
| 可访问性 | `<html lang>`、`aria-label` 来自消息资源、`ErrorBanner` `role="alert"`、Notice 状态语义、键盘可操作、状态不只靠颜色 |

## 11. 假设与未决问题

假设（Assumption）：

- A-01：保持现有 7 个标签页结构与单页 `/` 布局，不新增路由；i18n 只作用于文案、格式与错误展示层。
- A-02：现有中文措辞默认逐字保留（纯提取），仅原始英文枚举与已确认的术语表项改变展示文本。
- A-03：前端运行环境为现代浏览器（支持 `Intl` 与 `crypto.randomUUID`），Node ≥ 22 运行检查脚本，无需 polyfill。
- A-04：后端错误 `message` 保持英文原样作为排障 fallback；不要求后端改造（不修改 P1/P2 API 契约）。
- A-05：P3 新增模块的文案命名空间（`profile`/`skills`/`gap` 等）在各自实现任务中按本规范扩展，D04 只预留规则。

未决问题（Open Issues）：

- I-01：§5.4 术语表（`Dossier` → "工程档案"、页头英文副标题改为中文、`created_by`/`source_reference` 等字段名的中文前缀）属于措辞变更，需 PO/架构师确认；未确认前实施仅做纯提取并保留现有中英混排，但须在验收说明中标注为已登记待确认项。
- I-02：`errors.codes` 的完整中文提示清单依赖 D05 冻结的错误码总表；D04 先建立映射机制与已知代码，遗漏代码走回退并在实施时补齐。
- I-03：`layout.tsx` metadata 描述中的"（P0 基础骨架）"为过期表述，建议改为产品中性描述（如"面向目标岗位的 AI 求职竞争力构建工作台"），需 PO 确认。
- I-04：快照作者/提交者时间当前以原始 Unix 秒 + 时区偏移展示；是否改为 `Intl` 本地时间格式需产品确认（D04 默认保持现状）。
- I-05：日期时间格式化默认使用运行时本地时区，未固定为 `Asia/Shanghai`；如需固定时区（例如为了跨时区截图与 E2E 确定性），需产品/测试裁决。
- I-06：仓库当前无前端单测框架；D04 不引入新依赖，仅依赖 `tsc`/ESLint/`check-i18n` 脚本/既有 Chrome E2E；若架构师要求组件单测，须另行批准依赖。
- I-07：消息资源中数组型选项（有序下拉）与对象型字典二选一的最终形态，留待实施评审确认（推荐有序数组以固定顺序）。

## 12. 与现有 P1/P2 的兼容性说明

- 仅涉及 `apps/web` 展示层；不改 `apps/web/src/lib/api.ts` 的请求/响应类型、鉴权（无）、幂等头、超时与端点路径。
- 不改 `docs/p2/API_CONTRACT_P2_V1_R2.3.md`、不改后端任何代码/契约/数据库；所有后端枚举字典以现有代码实际取值映射，未知值原样回退。
- 保持 `data-testid`、`id`、`aria-*` 语义与 URL 查询参数行为，确保 R4 已验收的 Chrome E2E（DOM/交互/写操作）在 P3.1 实施后可直接回归。
- 不修改 `docs/dev-log/`、不新增依赖、不触及 P2 冻结文档与迁移。

## 13. 自检结果（对照 Part IV 守卫与交付要求）

- [x] 已盘点现有页面/组件与文案分布（13 个文件，含实测中文行数 351），并给出逐组件命名空间与重点迁移项。
- [x] 已给出消息资源目录（`zh-CN.json` 顶层命名空间与枚举分组）、键命名规范、占位符规则、类型安全方案（无新依赖）。
- [x] 已给出 Locale 格式化规范（日期/时间/数字/字节，Intl）、错误与空态文案机制。
- [x] 已给出翻译完整性检查（零依赖 Node 脚本 + tsc + ESLint）与可访问性要求。
- [x] 已给出可检验的前端验收标准与实施步骤建议。
- [x] 未修改任何源码/依赖/迁移/dev-log，未执行 Git 写操作；ADR-P3-004 已归档。
- [x] 未决问题与假设均已列明（术语表确认、错误码清单、metadata 过期表述、时区策略、无单测框架等）。

> 本文件为 D04 设计交付，等待架构师审查与 P3.0 设计冻结；不构成 P3.1 编码授权。