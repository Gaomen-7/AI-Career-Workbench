# P3.1 当前交接记录 v2.0（新会话入口）

- 最近更新：2026-12-20T19:45+08:00（上一版 v1.0 快照见 git 历史 `4bf83a8`）。
- 仓库：`https://github.com/Gaomen-7/AI-Career-Workbench.git`
- 分支：`main`；本记录生成时 HEAD：`4bf83a845018ef8871174fcfbf76e9f89da3f21d`（短 SHA `4bf83a8`，工作树含本轮未提交修改）。
- 任务依据：`D:/Download/P3_1_NEXT_EXECUTION_TASKBOOK_v1.0.md`（P3.1 下一阶段执行任务书 v1.0）；上一轮交接 v1.0。
- 本轮结论：**部分完成（D05 137 = 27 PASS / 0 FAIL / 4 BLOCKED / 106 NOT RUN）**；阶段 A/B/C 已真实执行并取得证据，未达到全量验收；不改变 P3.0 Freeze，不授权 M4。

## 0. 硬约束（新会话必须遵守）

- 数据库只允许 `workbench_test`（PG 17.12，当前容器 `acw-db`，`127.0.0.1:5432`）；不得连接 `workbench`/生产库；不要读取或提交 `.env`、`.env.local` 等密钥文件。
- Git 写操作需用户明确授权；当前工作树有 43 个已跟踪修改 + 新增测试/文档/证据 + 大量未跟踪本地产物；不要用 `git add .` 或 `git add -A` 盲提（排除 `.scratch/`、根目录 zip/patch/`.sha256`、`apps/api/pytest-of-admin/`、`docs/dev-log` 历史证据等）。
- 冻结文档、Registry v1.18、Freeze Manifest、GOV06/07、D01–D05 设计正文不得修改。
- 不得删除或弱化断言、伪造结果或声称未验证项 PASS；PASS 必须对应真实通过的必需断言。
- 不得新增公开导出/清除端点或 Repository 删除原语；G07 清除/导出演练只在事务内执行并回滚。

## 1. 最新环境与运行状态（2026-12-20T19:31+08:00 探测）

- PostgreSQL 17.12 可用，`current_database()=workbench_test`。
- 本轮结束时 API `127.0.0.1:8000`（`/api/v1/health`、`/api/v1/health/db` 均 200）与 Web `127.0.0.1:3000`（`next start`，HTTP 200）在运行；**后台任务可能随会话结束而终止，新会话请按 §5 重启**。
- 工具链：Node v26.15.0 / npm 12.2.3；Python 3.13.16（`apps/api/.venv`）；pytest 8.4.2；ruff 0.17.7；mypy 2.4.1。无头 Chrome 159（CDP 9222）本轮用于 E2E，非必需常驻。
- 环境证据：`docs/p3/evidence/P3_1_v1.1/p31_env.txt`。

## 2. 本轮已完成（阶段 A～E）

### 2.1 交付文档（已写入，未提交）
- `docs/p3/P3_1_D05_137_TEST_LEDGER_v1.1.md`：137 行固定 ID 终态台账（27 PASS / 0 FAIL / 4 BLOCKED / 106 NOT RUN）。
- `docs/p3/P3_1_REPAIR_EXECUTION_REPORT_v1.1.md`：阶段 A–E、命令退出码、上游矩阵、文件清单与 SHA-256、剩余风险。
- `docs/p3/P3_1_IMPLEMENTATION_STATUS_v4.0.md`：最新实施状态。
- `docs/p3/evidence/P3_1_v1.1/`：原始日志、E2E 网络抓取（95 条 API 请求）、10 张截图、种子日志、环境探测、`file_sha256.txt`（全部修改/新增文件 SHA-256）。

### 2.2 真实结果
- 后端全量：`pytest -q -p no:cacheprovider`（`workbench_test`）→ **652 passed, 1 warning, 0 failed, 0 skipped**，exit 0（约 114s，2026-12-20T19:27+08:00）。
- G07 定向：`pytest -q tests/test_p3_migrations.py tests/test_p3_g07_lifecycle_drill.py` → **15 passed**，exit 0。
- 质量门：`ruff check app tests` exit 0；`ruff format --check app` 96 files formatted exit 0；`mypy app` 96 files 0 errors exit 0。
- 前端：`gen:i18n` / `check:i18n`（16 files, 0 violations）/ `typecheck:web` / `lint:web` / `build:web` 全 exit 0；`node --test scripts/check-i18n.test.mjs scripts/i18n-runtime.test.mjs` → 18 passed（日志来自修复前同版本测试脚本运行；测试脚本未改）。
- 真实 Web/API 联调（无头 Chrome CDP，无新增仓库依赖）：主流程 **96 PASS / 0 FAIL**（`p31_ui_e2e.log`），空 owner **5 PASS / 0 FAIL**（`p31_ui_empty.log`）；覆盖 Profile/Skills/Mapping/Gap + Snapshots/Evidence/Audits/Contributions/Dossier，含成功/空态/过滤/错误中文化/时间字节枚举格式/刷新一致性。
- 合成种子脚本 `.scratch/p31_seed.py`：`E2E ALL PASSED`。

### 2.3 本轮代码/测试修复（详见报告 §6 与 manifest）
- `apps/api/app/services/gap_analyses.py`：补齐生成期 required level 1..4 / unresolved (NULL,NULL) 服务端自检（G07 C1/R1.2；非法输出 422 `analysis_integrity_error`，不落库不写 ledger）。
- 新增 `apps/api/tests/test_p3_g07_lifecycle_drill.py`（5 节点）：P07 种子/空目录边界；P08/P09/N08–N12 Service 拒绝矩阵；N04 事务内只读导出范围/清单哈希；N05 无公开导出/清除端点；N06/N07/B01–B03 部分受控清除演练；N13 静态交叉引用。
- `apps/web/src/lib/api.ts` + `apps/web/src/components/GapTab.tsx`：修复真实联调发现的 Gap 详情信封未解包（`GET /gap-analyses/{id}` 返回 `{analysis, summary, items, recommendations, limit, offset, freshness?}`），原表现：详情标题/状态/ID/规则版本占位符或“未知状态”，确认/快照请求 `undefined`。
- `apps/web/src/components/SkillsTab.tsx`：M2-02～05 冻结最小写响应为 `SkillMutationSummary`（id/skill_key/origin/status/updated_at），原代码读取 `created.name`/`updated.name` 致提示占位符；现用本地输入名/列表行名称，不改后端契约。
- 修正过期/隔离测试（未弱化断言）：`test_db_integration.py` head 期望改 `P3_HEAD_VERSION`（0009）；`test_schema_constraints.py` 精确表集合扩为 P1∪P2∪P3（含 14 张 P3 表）；`test_repositories.py` 两处全局计数断言按本测试 revision 的 analysis 范围化。
- 质量门修复：`ruff check app tests` 115 errors→0；`ruff format --check app` 32 files→0（31 个 app 文件纯格式 + `gap_analyses.py` 兼功能修复）；`test_p3_skills_api.py`/`test_p3_profiles_api.py`/`test_p3_gap_api.py` 格式化与未使用导入/变量清理；`test_migration_0005.py` 超长行拆行。

## 3. D05 137 项当前状态（台账 v1.1 为准）

- **PASS 27 / FAIL 0 / BLOCKED 4 / NOT RUN 106（合计 137）**。
- PASS：G06 5 项（N01、N02、B01、B04、B05）；G07 22 项（P01–P09、N02–N13、I02）。
- BLOCKED（4，均 G07）：
  - `T-D05-G07-N01`：DB 代表性 CHECK 通过；服务层同集合一致性全矩阵未建。恢复：补齐 N01 全表 CHECK 与 Service 同集合拒绝测试。
  - `T-D05-G07-B01` / `B02`：清除范围/计数/哈希演练通过；备份与数据库外运维审计档案未实现，无法验证“备份/审计记录生成、审计不含个人正文”。
  - `T-D05-G07-B03`：部分演练通过；缺 M2-09 review 完整 `{rows,summary}`（含 `review_note`）与 M3 快照 `review_note` 副本夹具，未做运行期无自动清理时域观察。
- NOT RUN（106）：G01 全部 15、G02 全部 23、G03 全部 25、G04 全部 16、G05 全部 15、G06 的 `P01/P02/P03/N03/N04/N05/B02/B03/B06/I01/I02`（11）、G07 `I01`（未来事项，不在 P3.1 授权范围）。原因：未建立/执行逐 ID 验收节点；实现测试 `test_p3_*_api.py`/`*_pure.py` 本轮全通过，但不计 PASS。
- 上游矩阵：D01/D02/D03 独立验收与 D03 94 项 NOT RUN；D04 检查器/单测/真实 UI 抽样 PASS；P1/P2 基线与 P2-UPLOAD C1–C4 非回归 PASS；前后端质量门 PASS；Web E2E PASS（范围见报告 §5）。

## 4. 新会话建议起点（按顺序）

1. 如继续推进 D05：逐 ID 为 G01–G06 建/跑验收测试，并为 G07 N01/B01/B02/B03 补实现或夹具；不得用实现测试冒名 ID 级 PASS。
2. 先确认是否获得 Git 写授权，再整理工作树（源改/格式改/新增测试/新证据/文档）并只 add 目标文件；检查忽略规则与密钥。
3. 如需复跑全量：按 §5 命令；注意 DSH Windows 沙箱对 pytest 临时目录与子进程的限制（不要在沙箱下直接跑 `node --test`/`next build`，会 EPERM）。
4. 下一停止点：G01–G06 验收节点、G07 BLOCKED 项、I01 未来演练授权；未获授权前不宣布 137/137，不授权 M4/生产迁移/发布。

## 5. 常用命令与沙箱注意事项

```bash
cd "D:/Project/AI Career Workbench"
# 后端全量（沙箱内需工作区 TEMP/TMP + os.mkdir 钩子，或经批准完全权限）
cd apps/api && TEMP="D:/Project/AI Career Workbench/.scratch/tmproot" TMP="$TEMP" \
  PYTHONPATH="D:/Project/AI Career Workbench/.scratch/pyhook" \
  .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider \
  --basetemp="D:/Project/AI Career Workbench/.scratch/bt_full"
.venv/Scripts/ruff.exe check app tests
.venv/Scripts/ruff.exe format --check app
.venv/Scripts/mypy.exe app
cd ../..
# 前端（node --test / next build 在受限沙箱下 spawn EPERM，需在批准下完全权限运行）
npm run gen:i18n --workspace apps/web
npm run check:i18n --workspace apps/web
npm run typecheck:web
npm run lint:web
npm run build:web
cd apps/web && node --test scripts/check-i18n.test.mjs scripts/i18n-runtime.test.mjs
```

- `.scratch/` 下本地产物（未跟踪，不提交）：
  - `p31_api_server.py`：API 启动器（断言只连 `workbench_test`；E2E 根目录 `.scratch/e2e_ws3`、`.scratch/e2e_uploads3`；`ACW_P3_OWNER_ID` 可切换 owner）。
  - `p31_seed.py`：合成数据种子（需 `ACW_E2E_WS`/`ACW_E2E_UPLOADS` 指向上述目录 + `PYTHONPATH=.scratch/pyhook`）。
  - `p31_ui_e2e.mjs`：CDP 浏览器 E2E（main / empty 模式；需 Chrome 以 `--remote-debugging-port=9222` 启动且 Web/API 在运行；Web `next start` 必须基于最新 build）。
  - `pyhook/sitecustomize.py`：测试运行期让 Windows 上 `os.mkdir(..., 0o700)` 不设受限 ACL（仅绕过 DSH 沙箱临时目录只读问题，不是产品代码）。
  - `tmproot/`、`bt_*`、`chrome-profile-*`、`*.log` 等。
- 当前服务启动方式：
  - API：`cd apps/api && PYTHONPATH="D:/Project/AI Career Workbench/.scratch/pyhook" .venv/Scripts/python.exe ../../.scratch/p31_api_server.py`（后台）。
  - Web：`npm run start --workspace apps/web`（后台；须先有最新 `npm run build:web` 产物）。
  - 若用 Chrome E2E：需经批准在完全权限下启动 `chrome.exe --headless=new --remote-debugging-port=9222 ...`（受限沙箱下 mojo 通道被拒绝）。
- 验证数据库只连 `workbench_test`：`cd apps/api && .venv/Scripts/python.exe ../../.scratch/probe_db.py`（输出 `test_db_name=workbench_test`、`connected_db=workbench_test`、PG 版本）。
- 本轮证据引用：`docs/p3/evidence/P3_1_v1.1/file_sha256.txt`（76 项文件哈希清单，含本轮所有修改/新增/证据；本交接文档更新后会重新生成)。
