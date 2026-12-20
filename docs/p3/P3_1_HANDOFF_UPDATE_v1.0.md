# P3.1 当前交接记录 v2.1（新会话入口）

- 最近更新：2026-12-21（上一版内部 v2.0 已随提交 ba6703f 入库；v1.1 快照在 4bf83a8）。
- 仓库：`https://github.com/Gaomen-7/AI-Career-Workbench.git`；分支 `main`；本记录生成时 HEAD：`ba6703f`（工作树含本轮未提交修改）。
- 任务依据：`D:/Download/P3_1_D05_REMAINING_ACCEPTANCE_TASKBOOK_v1.1 (1).md`（P3.1 D05 剩余验收任务书 v1.1）；上一版交接 v2.0。
- 本轮结论：**阶段一（G01–G06 逐 ID 验收，105 个新节点）与阶段二（G07-N01 服务层/DB CHECK 全矩阵）已完成；初轮 4 个 FAIL 经用户授权修复实现并复测通过**。D05 137 = **PASS 133 / FAIL 0 / BLOCKED 3 / NOT RUN 1**，未达到全量验收；不改变 P3.0 Freeze，不授权 M4。

## 0. 硬约束（新会话必须遵守）

- 数据库只允许 `workbench_test`（PG 17.12，`127.0.0.1:5432`）；不得连接 `workbench`/生产库；不要读取或提交 `.env`、`.env.local` 等密钥文件。**手动脚本连接必须用 `Settings().test_database_url` 并先 assert `current_database() == workbench_test`（不要用 `get_settings().database_url`，它指向非测试库）。**
- Git 写操作需用户明确授权；当前工作树：4 个已跟踪修改（`apps/api/app/main.py`、`app/services/career_profiles.py`、`app/services/gap_analyses.py`、`tests/conftest.py`）+ 新增测试/文档/证据 + 大量未跟踪本地产物（`.scratch/`、根目录 zip/patch/`.sha256` 等）。不要用 `git add .` 或 `git add -A` 盲提；排除 `.scratch/`、根目录 zip/patch/`.sha256`、本地产物。
- 冻结文档、Registry v1.18、Freeze Manifest、GOV06/07、D01–D05 设计正文、ADR、迁移 0001–0009 不得修改。
- 不得删除或弱化断言、伪造结果或声称未验证项 PASS；PASS 必须对应真实通过的必需断言；无法取得证据登记 BLOCKED/NOT RUN，真实缺陷登记 FAIL。
- 不得新增公开导出/清除端点或 Repository 删除原语；G07 清除/导出演练只在事务内执行并回滚。

## 1. 最新环境与运行状态（2026-12-21 探测）

- PostgreSQL 17.12 可用，`current_database()=workbench_test`（本轮实测，见 `docs/p3/evidence/P3_1_v1.2/env.txt`）。
- 本会话未常驻 API/Web 进程：验收全部通过 pytest TestClient 直连应用工厂与 `workbench_test` 完成；如需 API/Web 见 §5 启动方式（v2.0 记录，未在本轮复测）。
- 工具链：Python 3.13.16（`apps/api/.venv`）；pytest 8.4.2；Node v26.15.0 / npm 12.2.3；ruff 0.17.7；mypy 2.4.1。本会话 DSH 为 danger-full-access、approval 已禁用（不得请求 sandbox escalation）。
- 测试数据库注意：`workbench_test` 保留大量历史测试数据（技能目录已有数百条 user_created 技能）；本轮 D05 节点全部使用随机 owner 与独立夹具；G01-P03 共享技能校验改为分页读取全部目录（避免 limit=200 截断）。数据库直写矩阵测试必须在单事务内执行并 finally 强制 rollback；克隆技能字典必须把 `aliases_json` 置 `[]`，避免污染目录匹配（本轮曾因首版测试事务提交克隆技能导致 M2 生成完整性异常，已清理）。

## 2. 本轮已完成（v1.2：阶段一 + 阶段二 + 4 项 FAIL 修复）

### 2.1 交付文档（已写入，未提交；v1.1 保留）
- `docs/p3/P3_1_D05_137_TEST_LEDGER_v1.2.md`：137 行固定 ID 终态台账（PASS 133 / FAIL 0 / BLOCKED 3 / NOT RUN 1）；G01–G06 与 G07-N01 已回填节点与证据路径。
- `docs/p3/P3_1_REPAIR_EXECUTION_REPORT_v1.2.md`：阶段一/二命令与退出码、数据库与环境、4 个 FAIL 修复记录、G07 BLOCKED/NOT RUN 原因、代码/测试/文档变更、未授权事项与剩余风险。
- `docs/p3/P3_1_IMPLEMENTATION_STATUS_v5.0.md`：最新实施状态与后续建议。
- `docs/p3/evidence/P3_1_v1.2/`：`env.txt`、`phase1_pytest.txt`、`phase1_fix_rerun.txt`、`phase2_pytest.txt`、`full_backend_pytest.txt`、`phase1_report.md`、`phase2_report.md`、`id_mapping_v1.2.md`、`id_logs/g01..g07.jsonl`（106 条逐 ID 记录）、`file_sha256.txt`。

### 2.2 真实结果
- 阶段一（G01–G06，105 个 ID 级节点）：`pytest -q -p no:cacheprovider --basetemp=.../bt_d05 tests/test_d05_g01.py … tests/test_d05_g06.py` → **105 passed, 2 warnings，exit 0**（约 35s）。
- 4 项修复复测：同 4 个原 FAIL 节点 → **4 passed，exit 0**。
- 阶段二（G07-N01）：`pytest -q -p no:cacheprovider tests/test_d05_g07_n01.py` → **1 passed，exit 0**（约 3s）。
- 全量后端回归（含新增 106 个 D05 节点）：`pytest -q -p no:cacheprovider tests` → **758 passed, 4 warnings，exit 0**（约 152s）。
- 阶段二矩阵要点：迁移源 0007–0009 约束名集合 = 数据库 CHECK/UNIQUE 集合 = **118**（101 CHECK + 17 唯一约束/索引，含 10 个部分唯一索引）；DB 直写 128 用例（合法基线步 + 违约束步，SAVEPOINT 回滚），**112 个约束直接报出自身名 + 6 个被更宽 CHECK 蕴含**（`ck_career_profile_revisions_status`、`ck_gap_analyses_status`、`ck_gap_recommendations_reason`、`ck_jd_req_skill_map_review`、`ck_jd_req_skill_map_review_consistency`、`ck_jd_req_skill_map_status`）；Service/API 30 个非法输入 422 且无持久化无 ledger + 合法边界 201；M2 review 4 例 4xx 无 ledger 无行变化；M3 生成器 level 自检 10 组拒绝；真实 item 直写 0/5/NULL 被 `ck_gap_analysis_items_required_levels` 拒绝；`requirement_unresolved` (NULL,NULL) 合法路径 confirm 200。

### 2.3 本轮代码/测试修复
- `apps/api/app/services/career_profiles.py`：`get_revision_detail` 增加同修订归属校验（evidence 的 education_record_id/work_experience_record_id/assessment_id 及 assessment/evidence 的 profile_skill_id），不一致 fail-closed 500 `internal_error`（T-D05-G01-N07）。
- `apps/api/app/services/gap_analyses.py`：`_validate_analysis_integrity` 增加必填参数 `jd_analysis`（生成与确认两处调用传入），按 `digest_jd_analysis_content` 从快照 `jd.requirements` + 持久化 analysis 的 schema/taxonomy/summary_json/unknowns_json 重算摘要并与快照 `jd_analysis_content_digest` 比对，不一致 422 `analysis_integrity_error`（T-D05-G02-N07）；`_assessment_dicts` 检测 `(profile_skill_id, assessment_origin)` 重复即 `_integrity()` 422（T-D05-G05-N04）。
- `apps/api/app/main.py`：注册 `OperationalError`/`InterfaceError`/`sqlalchemy.exc.TimeoutError` 异常处理器 → 503 `database_unavailable`（T-D05-G03-N10；事务仍由 `run_in_transaction` 回滚）。
- `apps/api/tests/conftest.py`：新增 `pytest_runtest_makereport` 钩子（把 report 挂到 item，供证据夹具准确记录 PASS/FAIL；pytest 不会向 fixture 注入测试异常）。
- 新增测试：`apps/api/tests/d05_support.py`（证据记录器与公共 helper；`note` 仅两参数写键值，否则进 notes 列表）、`d05_web.py`（node + typescript transpile 探测真实前端 i18n 格式器）、`test_d05_g01.py`(15)、`test_d05_g02.py`(23)、`test_d05_g03.py`(25)、`test_d05_g04.py`(16)、`test_d05_g05.py`(15)、`test_d05_g06.py`(11 新节点；5 项沿用 v1.1)、`test_d05_g07_n01.py`(1 全矩阵节点)。
- 未改前端代码、未改迁移、未改冻结文档。

## 3. D05 137 项当前状态（台账 v1.2 为准）

- **PASS 133 / FAIL 0 / BLOCKED 3 / NOT RUN 1（合计 137）**。
- PASS：G01 15、G02 23、G03 25、G04 16、G05 15、G06 16（含 v1.1 既有 5 项）、G07 23（含本轮 T-D05-G07-N01）。
- BLOCKED（3，均 G07）：
  - `T-D05-G07-B01` / `B02`：缺少数据库外备份与运维审计档案；P3.0/P3.1 不建生产备份系统/审计表；未取得独立运维流程批准。恢复：批准落地后补验，或明确排除 P3.1 并登记批准记录、排除依据、责任主体与后续验收阶段。
  - `T-D05-G07-B03`：阶段四未执行（M2-09 review 完整 `{rows,summary}` 含 `review_note`、M3 快照 `review_note` 副本、多 owner/哈希/导出副本不变性、运行期无自动清理观察）。恢复：执行阶段四合成夹具与运行期观察；若需新调度器/后台服务/生产运维能力则保持 BLOCKED 并记录所需授权。
- NOT RUN（1）：`T-D05-G07-I01`（未来迁移/种子/导出/清除全链路演练，需独立授权明确合成数据范围、备份/恢复责任、审批人、演练窗口）。
- 初轮 4 个 FAIL（已修复，保留历史记录）：`T-D05-G01-N07`（脏数据跨修订引用读取未 fail-closed）、`T-D05-G02-N07`（快照 jd.requirements 字段篡改未检出）、`T-D05-G03-N10`（提交失败返回 500 internal_error 而非 503 database_unavailable）、`T-D05-G05-N04`（重复 origin 评价未 fail-closed）；修复与复测证据见 `phase1_report.md` 与 `phase1_fix_rerun.txt`。
- 口径说明（G01-N01）：请求体/路径 owner_id、created_by → 422 validation_error；查询参数与 HTTP 头按 D05 §7.2 冻结口径「未声明查询参数忽略（FastAPI 默认）」被忽略，owner 取自服务端配置且不写库。
- 上游矩阵（沿用 v2.0，本轮未重跑）：D01/D02/D03 独立验收与 D03 94 项 NOT RUN；D04 检查器/单测/真实 UI 抽样 PASS；P1/P2 基线与 P2-UPLOAD C1–C4 非回归 PASS；前后端质量门 PASS（v1.1 证据）；Web E2E 主流程 96 PASS / 空 owner 5 PASS（v1.1 证据，本轮未复跑，前端代码未改）。

## 4. 新会话建议起点（按顺序）

1. 若继续 D05：阶段四 G07-B03 可先做合成夹具与运行期观察（基于现有服务/夹具，不新增生产运维能力）；阶段三 G07-B01/B02 需先取得独立运维流程批准或明确排除依据并记录责任主体；阶段五 G07-I01 保持 NOT RUN 直到独立授权。
2. 先确认是否获得 Git 写授权，再整理工作树：3 个实现文件 + `tests/conftest.py` 修改，新增 `tests/d05_support.py`/`d05_web.py`/`test_d05_g01..g06.py`/`test_d05_g07_n01.py`，新增 `docs/p3/P3_1_D05_137_TEST_LEDGER_v1.2.md`、`P3_1_REPAIR_EXECUTION_REPORT_v1.2.md`、`P3_1_IMPLEMENTATION_STATUS_v5.0.md`、`docs/p3/evidence/P3_1_v1.2/` 与本交接文档；只 add 目标文件，排除 `.scratch/`、根目录 zip/patch/`.sha256` 等本地产物。
3. 复跑命令见 §5；新增 D05 测试命名必须匹配 `test_d05_(g\d\d)_([pnbci])(\d\d)_`（否则证据夹具断言失败），证据写入 `docs/p3/evidence/P3_1_v1.2/id_logs/gNN.jsonl`（追加；最终交付前清空目录做一次干净全量运行）。
4. 停止点：未获授权前不宣布 137/137，不授权 M4/生产迁移/发布/公开导出清除端点；阶段三/五缺批准保持 BLOCKED/NOT RUN。

## 5. 常用命令与注意事项

```bash
cd "D:/Project/AI Career Workbench"
# 数据库自检（只连 workbench_test）
cd apps/api && .venv/Scripts/python.exe ../../.scratch/probe_db.py
# 阶段一（G01–G06，105 节点）
.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider --basetemp="D:/Project/AI Career Workbench/.scratch/bt_d05" \
  tests/test_d05_g01.py tests/test_d05_g02.py tests/test_d05_g03.py tests/test_d05_g04.py tests/test_d05_g05.py tests/test_d05_g06.py
# 阶段二（G07-N01 全矩阵）
.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider --basetemp="D:/Project/AI Career Workbench/.scratch/bt_d07" tests/test_d05_g07_n01.py
# 全量后端回归（含新增测试，758 项，约 152s；需给足执行超时）
.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider --basetemp="D:/Project/AI Career Workbench/.scratch/bt_full" tests
# 质量门（v1.1 记录，本轮未重跑）
.venv/Scripts/ruff.exe check app tests
.venv/Scripts/ruff.exe format --check app
.venv/Scripts/mypy.exe app
cd ../..
# 前端质量门（受限沙箱下 node/next 子进程会 EPERM；需完全权限运行）
npm run gen:i18n --workspace apps/web && npm run check:i18n --workspace apps/web
npm run typecheck:web && npm run lint:web && npm run build:web
```

- 本会话沙箱为 danger-full-access，pytest 直接写工作区 `--basetemp` 即可，无需 v2.0 所述 `TEMP/TMP`/`pyhook` 兼容；若回到受限沙箱再按 v2.0 方式（§5 历史备注见 git 历史 `4bf83a8`/`ba6703f` 的旧版交接）。
- `.scratch/` 本地产物（未跟踪，不提交）：`probe_db.py`；`gen_v12_phase1.py`/`gen_v12_final.py`（台账/映射/环境生成脚本，读 v1.1 台账 + id_logs 写 v1.2）；`n01_constraints.json`（约束导出）；`bt_d05/bt_d07/bt_full`（pytest basetemp）；v2.0 的 `p31_api_server.py`、`p31_seed.py`、`p31_ui_e2e.mjs`、`pyhook/sitecustomize.py`、`tmproot/`、`chrome-profile-*`、`*.log` 等仍保留。
- 服务启动方式（v2.0 记录，未在本轮复测）：API `cd apps/api && .venv/Scripts/python.exe ../../.scratch/p31_api_server.py`（后台）；Web `npm run start --workspace apps/web`（后台，须先最新 build）；Chrome E2E 需完全权限启动 `--remote-debugging-port=9222`。
- 本轮证据引用：`docs/p3/evidence/P3_1_v1.2/file_sha256.txt`（31 项文件哈希：实现/测试/文档/证据；本交接文档更新后已重新生成并纳入）。
