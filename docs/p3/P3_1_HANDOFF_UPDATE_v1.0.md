# P3.1 当前交接记录 v1.0（新会话入口）

- 最近更新：2026-12-20T10:33:56Z
- 仓库：`https://github.com/Gaomen-7/AI-Career-Workbench.git`
- 分支：`main`
- 本记录生成时远端 HEAD：`98c5ea7e23a7d731be9a9a1a78b6c956b1b0cbc7`（短 SHA `98c5ea7`）
- 说明：本记录提交后会更新 `main` HEAD；新会话请以 `git log -1` / `git ls-remote origin refs/heads/main` 为准。
- 任务基线：`D:/Download/P3_1_REPAIR_TASKBOOK_v1.0.md`（P3.1 前端质量门、横切回归与 D05 验收修复任务书 v1.0）。

## 0. 硬约束（新会话必须遵守）

- 数据库只允许 `workbench_test`（PG17，当前容器 `acw-db`，`127.0.0.1:5432`）；不得连接 `workbench`/生产库；不要读取或提交 `.env`、`.env.local` 等密钥文件。
- Git 写操作需用户明确授权；当前工作树仍有未跟踪本地产物，不要用 `git add .` 或 `git add -A` 盲提。
- 冻结文档、Registry v1.18、Freeze Manifest、GOV06/07、D01–D05 设计正文不得修改。
- 不得删除或弱化断言、伪造结果或声称未验证项 PASS；PASS 必须对应真实通过的必需断言。
- 本会话历史结论：**部分完成，未达到全量验收**；137 项不是 137/137 PASS。

## 1. 最新环境探测（2026-12-20T10:33Z）

- **PostgreSQL 已恢复**：`docker ps` 退出码 0，容器 `acw-db`（`postgres:17-alpine`）状态 `Up (healthy)`，端口映射 `127.0.0.1:5432->5432/tcp`；TCP 5432 探测为 open。
- **DB 测试已可运行**：`pytest tests/test_p3_migrations.py -q -p no:cacheprovider` → `10 passed, 1 warning in 9.60s`。
- API `127.0.0.1:8000`、Web `127.0.0.1:3000` 当前探测均为 `ECONNREFUSED`（需要新会话启动）。
- 工具链：Node `v26.15.0` / npm `12.2.3`；Python `3.13.16`（`apps/api/.venv`）/ pytest `8.4.2`。
- 注意：先前全量 pytest 的 `351 passed, 296 skipped` 是在数据库不可用时测得的；现在 DB 已恢复，**必须重跑**，不能沿用旧数字。

## 2. 当前完成度与证据

- D05 137 项台账（`docs/p3/P3_1_D05_137_TEST_LEDGER_v1.0.md`）：**PASS 9 / FAIL 0 / BLOCKED 8 / NOT RUN 120**。该统计尚未因 DB 恢复而重新执行/重登记；新会话重跑后按实际更新。
- P1 D04 i18n：已完成。`check:i18n` 扫描 16 files、0 violations；`node --test` 18 passed；`typecheck:web`、`lint:web`、`build:web` 通过。新增 `apps/web/scripts/check-i18n.mjs`、夹具与测试、formatters/API 错误展示修复等。根 `package.json` 没有顶层 `check:i18n`，使用 `npm run check:i18n --workspace apps/web`。
- P2 四页面真实 API 联调与旧组件回归：**未执行**（此前因 DB 不可用；现在 DB 可用，但 API/Web 服务未启动，仓库无 Playwright/E2E 依赖/脚本）。GapTab 原始 JSON 折叠展示登记为接受的实现范围。
- P3：`mypy app` 96 source files 0 errors；`ruff check app` 通过；`ruff check app tests` **115 errors**（E501 103、F401 7、F841 3、I001 2）；`ruff format --check app` **FAIL**（32 files would be reformatted）；此前 DB 不可用时全量 pytest 为 351 passed / 296 skipped / 1 warning。G07 `test_p3_migrations.py` 现已实测 10 passed。
- P3 待验证项（DB 恢复后优先）：P2-UPLOAD-C1～C4、G04 隐私、G02-P07、G01 owner、G03 并发/锁顺序、G05 来源权限唯一性、G07 种子边界/生命周期矩阵/导出清除设计演练。
- 已提交核心文档：`docs/p3/P3_1_IMPLEMENTATION_STATUS.md`、`docs/p3/P3_1_D05_137_TEST_LEDGER_v1.0.md`、`docs/p3/P3_1_REPAIR_EXECUTION_REPORT_v1.0.md`、本记录。
- 历史快照提醒：`P3_1_IMPLEMENTATION_STATUS.md` 与 `P3_1_REPAIR_EXECUTION_REPORT_v1.0.md` 中的旧 HEAD `7e0a9bc`、`175db99` 及“未提交/DB 不可用”描述是当时状态，不是当前状态；以本记录和最新实测为准。
- 密钥与产物：未提交 `.env`、`.env.local`、数据库凭据。以下本地产物仍未跟踪未提交：`.scratch/`、`apps/api/pytest-of-admin/`、根目录临时压缩包/补丁/`.sha256`、`docs/dev-log` 部分历史证据。

## 3. 新会话建议起点（按顺序）

1. 确认只连 `workbench_test`，重跑后端全量 pytest 并保存真实输出/退出码；核对 296 skipped 中有多少可运行。
2. 启动 API 与 Web 服务，执行 P2 四页面真实 API 联调及 Snapshots/Evidence/Audits/Contributions/Dossier 回归；记录请求/响应状态、展示结果、错误文案、日期/枚举格式。仓库无 E2E 框架，若需 Web E2E 先确认依赖与授权。
3. 重跑 P3 横切项与 G07 迁移/种子/静态交叉引用/清除设计演练；仅用合成数据，不交付公开导出/清除端点或 Repository 删除原语。
4. 修复或如实登记 `ruff check app tests` 115 errors 与 `ruff format --check app` 32 files；不要 unsafely 格式化非目标文件。
5. 重跑前端质量门；按真实结果更新 D05 台账与执行报告，只有全部必需断言真实通过才记 PASS。
6. 如需提交，先确认授权，只 add 目标文件并检查密钥/忽略规则。

## 4. 常用命令

```bash
cd "D:/Project/AI Career Workbench"
cd apps/api && .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider
.venv/Scripts/ruff.exe check app
.venv/Scripts/mypy.exe app
cd ../..
npm run gen:i18n --workspace apps/web
npm run check:i18n --workspace apps/web
npm run typecheck:web
npm run lint:web
npm run build:web
cd apps/web && node --test scripts/check-i18n.test.mjs scripts/i18n-runtime.test.mjs
```
