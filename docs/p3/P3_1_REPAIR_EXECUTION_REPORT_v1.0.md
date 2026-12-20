# P3.1 修复任务执行报告 v1.0

- 生成时间：2026-12-20T10:18Z（本机工作树，未提交）。
- 任务依据：`D:/Download/P3_1_REPAIR_TASKBOOK_v1.0.md`。
- 工作目录：`D:/Project/AI Career Workbench`。
- 结论口径：**部分完成**。P1 已完成；P2/P3 的真实数据库联调与回归受环境阻塞；137 项台账未达到 137/137，不提出全量验收通过建议。
- 约束遵守：未读取 `.env`；未连接 `workbench` 开发库；未执行任何 Git 写操作；未修改冻结设计文档/Registry/Freeze Manifest；未删弱断言或伪造结果。

## 1. 环境与阻塞事实

- Node：`v26.15.0`；npm：`12.2.3`。
- Python：`3.13.16`；pytest：`8.4.2`（`apps/api/.venv`）。
- PostgreSQL 不可用：`docker ps` 报 Docker Desktop pipe 不存在（Docker daemon 未运行）；TCP `127.0.0.1:5432` 连接返回 `ECONNREFUSED`。
- API 服务与 Next 开发服务在探测时未运行（`http://127.0.0.1:8000/api/v1/health` 无响应，`http://127.0.0.1:3000` 不可达）。
- 影响：所有需要 PostgreSQL `workbench_test` 的 API/迁移/集成测试被 pytest 框架 skip（296 skipped），无法在本轮重新实测 M1/M2/M3 端点、P2 上传 C1～C4、G04 隐私、G01 owner、G03 并发锁顺序、G05 来源权限、G07 生命周期演练及四个 P3 页面真实 API 联调。

## 2. P1 — D04 i18n 检查器与测试（完成）

新增/修改：

- `apps/web/scripts/check-i18n.mjs`：TypeScript Compiler API（Program + TypeChecker）检查器；扫描 `apps/web/src` 的 `.ts/.tsx`，排除 `src/i18n/**`；支持默认文本输出与 `--json`；退出码 0 通过 / 1 违规 / 2 执行错误；覆盖 AST-TEXT-1/2/3、AST-JSX-1/2/3、AST-KEY-1/2、AST-CALL-1、AST-STR-1、AST-IMP-1、AST-CAT-1/2/3/4/5，并附加 `AST-CAT-TYPES` 校验 `zh-CN.types.ts` 与目录一致。
- `apps/web/scripts/gen-i18n-types.mjs`：导出 `renderCatalogTypes` 供检查器复用，保留 CLI。
- `apps/web/scripts/check-i18n.fixtures/`：正反夹具（正向、JSX 文本、技术字符串/别名、动态键与占位符、原始枚举、导入限制、非法目录、目录漂移）。
- `apps/web/scripts/check-i18n.test.mjs`、`scripts/i18n-runtime.test.mjs`：`node:test` 测试（检查器夹具、CLI 退出码、t/enumLabel/enumOptions、formatApiError、日期、UNIX 秒、字节）。
- `apps/web/package.json`：新增 `check:i18n`。
- `apps/web/tsconfig.json`、`apps/web/eslint.config.mjs`：排除夹具目录，避免夹具进入 tsc/ESLint 正式检查。
- `apps/web/src/i18n/formatters.ts`：`formatUnixSeconds(string | number | null | undefined): string | null`（严格十进制/BigInt 范围校验）；`formatBytes` 改为 `Intl.NumberFormat("zh-CN")`，固定 B/KiB/MiB 1024 进制与小数位。
- `apps/web/src/i18n/index.ts`：`formatApiError(error): ApiErrorDisplay {title, detail?, requestId?}`，不展示后端英文 message，requestId 仅在安全正则通过时返回。
- `apps/web/src/i18n/messages/zh-CN.json`：`brandSub` 改为“工程实践档案工作区”；新增 `repositories.optionLabel`、`snapshots.personLine`；重新生成 `zh-CN.types.ts`。
- 组件违规修复：`AuditsTab` 去除动态 t 键；`GapTab` 去除可见文本中的本地 `asText` 调用；`RepositoriesTab`/`SnapshotsTab` 中文分隔与作者行改用目录模板；`Workspace` 标签页改用静态 t 标签；`ui.tsx` ErrorBanner 支持错误对象并展示折叠技术信息；12 个组件错误状态类型适配 `ApiErrorDisplay`。

实测命令与结果（全部通过）：

| 命令 | 结果 |
|---|---|
| `npm run gen:i18n --workspace apps/web` | 生成 `zh-CN.types.ts` 成功 |
| `npm run check:i18n --workspace apps/web` | `scanned 16 files, 0 violations`，退出码 0 |
| `node --test scripts/check-i18n.test.mjs scripts/i18n-runtime.test.mjs` | 18 passed / 0 failed |
| `node --test`（apps/web 默认发现） | 18 passed / 0 failed |
| `npm run typecheck:web` | 通过（无错误输出） |
| `npm run lint:web` | 通过（0 error 0 warning） |
| `npm run build:web` | 成功（Next.js 16.5.1 Turbopack，静态页面 / 与 /_not-found 生成成功） |

夹具覆盖规则：`jsx-text` 命中 AST-JSX-1/2/3 + AST-STR-1；`tech-vars` 命中 AST-TEXT-1/2 + AST-STR-1；`key-params` 命中 AST-KEY-1/2 + AST-CALL-1；`enum-raw` 命中 AST-TEXT-3（≥10 处，含解构/赋值/别名/跨文件）；`import-bad` 命中 AST-IMP-1；`catalog-bad` 命中 AST-CAT-1～5；`catalog-drift` 命中 AST-CAT-TYPES；`positive` 0 违规。

## 3. P2 — 前端联调（未执行 / 阻塞）

- **NOT RUN / BLOCKED**：`workbench_test` 不可用、API/Next 服务未运行，仓库中无 Playwright/E2E 依赖（`apps/web/package.json` 无 E2E 脚本）；未伪造真实 API 请求/响应、展示、错误文案与格式记录。
- 静态范围登记：GapTab 原始 JSON 折叠展示（`<details><pre>{JSON.stringify(...)}</pre>`）登记为接受的实现范围（不做 D03 §9 字段级展开），待真实联调时复核。
- Profile/Skills/Mapping/Gap 四页面与 Snapshots/Evidence/Audits/Contributions/Dossier 五组件的真实 API 回归均未在本轮执行，状态记 BLOCKED。

## 4. P3 — 横切回归与 G07（部分执行，真实 DB 阻塞）

实测：

| 命令 | 结果 |
|---|---|
| `apps/api/.venv/Scripts/ruff.exe check app` | All checks passed（退出码 0） |
| `apps/api/.venv/Scripts/ruff.exe check app tests` | **FAIL**：115 errors（103 E501、7 F401、3 F841、2 I001；集中在 test_p3_skills_api 67、test_p3_profiles_api 23、test_p3_gap_api 22、test_migration_0005 3） |
| `apps/api/.venv/Scripts/ruff.exe format --check app` | **FAIL**：32 files would be reformatted, 64 already formatted |
| `apps/api/.venv/Scripts/mypy.exe app` | Success: no issues found in 96 source files |
| `pytest -q -p no:cacheprovider` | **exit 0：351 passed, 296 skipped, 1 warning in 90.91s** |
| P3 六个测试文件子集（m1_pure/gap_pure/profiles_api/skills_api/gap_api/migrations） | 72 passed, 39 skipped, 1 warning |

- 已修复一处 P2/P3 兼容断言：`tests/test_domain_validators.py` 的精确表集合更新为 P1∪P2∪P3（注册 P3 实体并加入 14 张 P3 表），未删除/弱化断言；其单文件运行 88 passed。该文件 import 排序已用 ruff --fix 修复，单文件 ruff 通过。
- 296 skipped 为 PostgreSQL 不可用导致（conftest 跳过 DB 集成/迁移/API 测试），不能作为 PASS。
- G07 迁移/种子/受限清除：沿用台账已有历史结果（9 PASS、8 BLOCKED、其余 NOT RUN），本轮未重跑数据库演练；无法证明项保持 BLOCKED。未新增公开导出/清除端点或生产运维工具。
- P2-UPLOAD-C1～C4、G04 隐私规则、G02-P07、G01 owner、G03 并发/锁顺序、G05 来源权限：本轮因 DB 不可用及对应真实运行缺失，未完成验证，按未通过/阻塞登记，不冒充通过。

## 5. P4 — 上游矩阵与 137 项台账

- `docs/p3/P3_1_D05_137_TEST_LEDGER_v1.0.md` 保持真实口径：合计 PASS 9 / FAIL 0 / BLOCKED 8 / NOT RUN 120（G07: 9 PASS / 8 BLOCKED / 10 NOT RUN；其余组 120 NOT RUN）。本轮未改变 D05 行状态；台账末尾追加本轮环境复测说明。
- 删除临时文件 `docs/p3/.p3_1_d05_rows.json`。
- 上游矩阵独立登记（不并入 D05 137 项）：

| 上游/质量门 | 状态 | 证据/说明 |
|---|---|---|
| D01/D02/D03 上游验收与 D03 94 项 | NOT RUN / BLOCKED | 本轮未执行上游回归；DB 不可用；冻结设计文档未改 |
| D04 矩阵（检查器/formatter/enum fallback/formatApiError/字节/日期） | PASS（静态与单测层） | 18 node tests passed；check:i18n 16 files 0 violations |
| D04 真实 UI 联调验收 | BLOCKED | 无浏览器/E2E 运行与 DB/API |
| P1/P2 基线回归（历史基线 536 passed, 1 warning） | BLOCKED | 本轮 pytest 351 passed, 296 skipped；无法确认基线全量通过 |
| P2-UPLOAD-C1～C4 | NOT RUN / BLOCKED | DB 不可用；对应测试被 skip |
| 后端 mypy | PASS | 96 source files，0 errors |
| 后端 ruff check app | PASS | All checks passed |
| 后端 ruff check app tests | FAIL | 115 errors（见 §4） |
| 后端 ruff format --check app | FAIL | 32 files would be reformatted |
| 后端 pytest（非 DB 部分） | PASS（有 skip） | 351 passed, 296 skipped, 1 warning |
| 前端 gen:i18n / check:i18n / typecheck / lint / build | PASS | 见 §2 实测表 |
| Web E2E | NOT RUN | 无测试依赖/脚本与运行环境 |

## 6. 未完成与剩余风险

1. PostgreSQL `workbench_test` 容器不可用，所有 DB 迁移、API、并发、G07 演练与 P2 真实联调无法本轮验收。
2. P2 四页面真实 API 请求/响应与五组件回归未执行。
3. 后端 ruff（tests）与 format 检查未通过；未进行全量格式化以避免大规模改动与非目标文件风险。
4. D01/D02/D03 上游矩阵与 D03 94 项、Web E2E 未执行；137 项仍非全量 PASS。
5. 不存在“全量验收通过”依据；最终仅可回传上述实际结果与证据路径。
