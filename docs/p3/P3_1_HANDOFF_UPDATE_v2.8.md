# P3.1 当前交接记录 v2.8（新会话入口）

- 最近更新：2026-12-21（内部 v2.8：P3.1 最终验收任务书 v1.0 的**阶段 D 独立上游验收（D01/D02/D03/D04 独立矩阵）**已完成。阶段 A/B/C 见本文件 v2.7 全文 §7；阶段 E 最终回归尚未开始。）
- 阶段 D 结论：D03 94 项独立台账 + D01/D02/D04 上游验收矩阵 + P1/P2 非回归已出具；独立统计 185/185 PASS（D01 63、D02 69、D04 53），**不累加** D05 137。D05 137 终态不变（PASS 135 / FAIL 0 / BLOCKED 2 / NOT RUN 0）。
- 当前 HEAD 仍 `fc9658b`；未提交工作树：10 个 modified tracked（阶段 B/C 改动）+ 59 个 untracked（阶段 A/B/C/D 文档与证据）；阶段 D 未执行 git 写操作。

> 阅读提示：本文件 v2.8 = v2.7 全文（含 v2.6 快照）原文 §0–§7 + 文末 §8 的 v2.8 阶段 D 增补。凡旧数与 §8 冲突，以 §8 为准。

---
# P3.1 当前交接记录 v2.7（新会话入口）

- 最近更新：2026-12-21（内部 v2.7：P3.1 最终验收任务书 v1.0 的**阶段 A（起点/环境/证据保全）、阶段 B（ruff 质量门 792→0）、阶段 C（D05 证据收尾与定向复核）**已完成。**阶段 D 独立上游验收、阶段 E 最终回归尚未开始。** 详见文末 §7；§0–§6 保留 v2.6 原文（快照，冲突以 §7 为准）。）
- 仓库：`https://github.com/Gaomen-7/AI-Career-Workbench.git`；分支 `main`；本轮起点 HEAD：`fc9658b`（同 v2.6）；当前 HEAD 仍 `fc9658b`，**未提交**：10 个已修改 tracked 文件（+4160/-898）+ 54 个 untracked（`docs/p3/evidence/P3_1_v1.3/` 等）。
- 任务依据：`D:/Download/P3_1_FINAL_ACCEPTANCE_TASKBOOK_v1.0.md`（15,545 bytes，SHA-256 `e49f34fdeaa31cea3204c17c14e29c906829d96bc8735c1df458d73345c88fdb`）；上一版交接 v2.6（其原依据 D05 剩余任务书 v1.1 见 §2）；本轮阶段 A/B/C 证据在 `docs/p3/evidence/P3_1_v1.3/`。
- 本轮结论：**阶段 A/B/C 已完成；阶段 D/E 未开始**。D05 137 终态不变（v1.3 台账：PASS 135 / FAIL 0 / BLOCKED 2 / NOT RUN 0）；质量门现为全绿（`ruff check app tests` exit 0、`ruff check .` exit 0、`ruff format --check app` exit 0、`mypy app` exit 0，阶段 B 后）；10 个实现/测试文件 modified 未提交（无 git 写操作）。


> 阅读提示：本文件 v2.7 = v2.6 全文（§0–§6，保留为 v2.6 时点快照）+ 文末 §7 的 v2.7 最新增补。凡旧数与 §7 冲突，以 §7 为准。

## 0. 硬约束（新会话必须遵守）

- 数据库只允许 `workbench_test`（PG 17.12，`127.0.0.1:5432`）；不得连接 `workbench`/生产库；不要读取或提交 `.env`、`.env.local` 等密钥文件。**手动脚本连接必须用 `Settings().test_database_url` 并先 assert `current_database() == workbench_test`（不要用 `get_settings().database_url`，它指向非测试库）。**
- Git 写操作需用户明确授权；阶段一/二 v1.2 变更提交 `4227afd`；阶段四验收矩阵与证据提交 `6e6b0b6`；阶段三批准记录与阶段四复测文档提交 `12c42eb`；阶段五提交 `dc80d54`（`test_d05_g07_i01.py`、`phase5_approval.md`、`phase5_pytest.txt`、`phase5_report.md`、id_logs/g07.jsonl 追加、台账/报告/状态/交接、`file_sha256.txt`）；回执/反馈两文档提交 `fc9658b`；另有大量未跟踪本地产物（`.scratch/`、根目录 zip/patch/`.sha256` 等）。不要用 `git add .` 或 `git add -A` 盲提；排除 `.scratch/`、根目录 zip/patch/`.sha256`、本地产物。
- 冻结文档、Registry v1.18、Freeze Manifest、GOV06/07、D01–D05 设计正文、ADR、迁移 0001–0009 不得修改。
- 不得删除或弱化断言、伪造结果或声称未验证项 PASS；PASS 必须对应真实通过的必需断言；无法取得证据登记 BLOCKED/NOT RUN，真实缺陷登记 FAIL。
- 不得新增公开导出/清除端点或 Repository 删除原语；G07 清除/导出演练只在事务内执行并回滚。

## 1. 最新环境与运行状态（2026-12-21 探测）

- PostgreSQL 17.12 可用，`current_database()=workbench_test`（本轮实测，见 `docs/p3/evidence/P3_1_v1.2/env.txt`）。
- 本会话未常驻 API/Web 进程：验收全部通过 pytest TestClient 直连应用工厂与 `workbench_test` 完成；如需 API/Web 见 §5 启动方式（v2.0 记录，未在本轮复测）。
- 工具链：Python 3.13.16（`apps/api/.venv`）；pytest 8.4.2；Node v26.15.0 / npm 12.2.3；ruff 0.17.7；mypy 2.4.1。本会话（v2.6 轮）DSH 为 danger-full-access、approval 已启用（工具操作可能请求批准）。
- 测试数据库注意：`workbench_test` 保留大量历史测试数据（技能目录已有数百条 user_created 技能）；本轮 D05 节点全部使用随机 owner 与独立夹具；G01-P03 共享技能校验改为分页读取全部目录（避免 limit=200 截断）。数据库直写矩阵测试必须在单事务内执行并 finally 强制 rollback；克隆技能字典必须把 `aliases_json` 置 `[]`，避免污染目录匹配（本轮曾因首版测试事务提交克隆技能导致 M2 生成完整性异常，已清理）。

## 2. 已完成（v1.2：阶段一 + 阶段二 + 阶段四 + 4 项 FAIL 修复；v2.3：阶段三 B01/B02 排除登记 + 阶段四复测；v2.4：阶段五 G07-I01 全链路设计演练；v2.5：交接文档重命名 + 阶段五提交 dc80d54 补记；v2.6：任务收口——执行回执 + 任务书执行端反馈 + 离线证据包）

### 2.1 交付文档（阶段一/二提交 4227afd；阶段四提交 6e6b0b6；阶段三/四文档提交 12c42eb；阶段五提交 dc80d54；回执/反馈提交 fc9658b；v1.1 保留）
- `docs/p3/P3_1_D05_137_TEST_LEDGER_v1.2.md`：137 行固定 ID 终态台账（PASS 135 / FAIL 0 / BLOCKED 2 / NOT RUN 0）；G01–G06、G07-N01、阶段四 G07-B03 与阶段五 G07-I01 已回填节点与证据路径。
- `docs/p3/P3_1_REPAIR_EXECUTION_REPORT_v1.2.md`：阶段一/二/四/五命令与退出码、数据库与环境、4 个 FAIL 修复记录、G07 剩余 BLOCKED 原因、代码/测试/文档变更、未授权事项与剩余风险。
- `docs/p3/P3_1_IMPLEMENTATION_STATUS_v5.0.md`：最新实施状态与后续建议。
- `docs/p3/P3_1_D05_EXECUTION_RECEIPT_v1.0.md`：D05 剩余验收任务执行回执（回执号 P3.1-D05-RCPT-v1.0；任务书/基线/HEAD、137 项终态与分组、各阶段命令与退出码、提交记录、质量门、未授权事项与声明）。
- `docs/p3/P3_1_D05_TASKBOOK_EXECUTOR_FEEDBACK_v1.0.md`：任务书 v1.1 执行端反馈（12 条改进建议：授权模板、基线与执行起点分离、数量口径、观察窗判据、演练模拟层级、JSONL schema、矩阵可枚举、质量门前置、ID 映射、BLOCKED 必填字段、版次命名、停止条件作用域；另列值得保留的做法）。
- `docs/p3/evidence/P3_1_v1.2/`：`env.txt`、`phase1_pytest.txt`、`phase1_fix_rerun.txt`、`phase2_pytest.txt`、`phase4_pytest.txt`、`phase5_pytest.txt`、`full_backend_pytest.txt`、`phase1_report.md`、`phase2_report.md`、`phase4_report.md`、`phase5_report.md`、`phase3_approval.md`、`phase5_approval.md`、`id_mapping_v1.2.md`、`id_logs/g01..g07.jsonl`（108 个唯一 ID 记录）、`file_sha256.txt`（45 项）、`full_backend_pytest_after_phase5.txt`、`ruff_check_app_tests.txt`、`ruff_format_check_app.txt`、`mypy_app.txt`、`phase5_quality_gate_summary.md`。
- 离线证据包（仓库根目录，本地产物未入库）：`P3_1_D05_ACCEPTANCE_EVIDENCE_PACKAGE_v1.2_2026-12-21.zip`（278,298 bytes，52 条目）与 `.zip.sha256` 侧车；ZIP SHA-256 `b5777c48d8dfc206af0e353012fcb080fb0927359af864bd27ab6c8f3053bc68`。

### 2.2 真实结果
- 阶段一（G01–G06，105 个 ID 级节点）：`pytest -q -p no:cacheprovider --basetemp=.../bt_d05 tests/test_d05_g01.py … tests/test_d05_g06.py` → **105 passed, 2 warnings，exit 0**（约 35s）。
- 4 项修复复测：同 4 个原 FAIL 节点 → **4 passed，exit 0**。
- 阶段二（G07-N01）：`pytest -q -p no:cacheprovider tests/test_d05_g07_n01.py` → **1 passed，exit 0**（约 3s）。
- 全量后端回归（含新增 106 个 D05 节点）：`pytest -q -p no:cacheprovider tests` → **758 passed, 4 warnings，exit 0**（约 152s）。
- 阶段五后全量回归与质量门复跑（2026-12-20T23:27+08:00）：`pytest -q -p no:cacheprovider --basetemp=.../bt_full tests` → **760 passed, 2 warnings in 186.38s，exit 0**（`full_backend_pytest_after_phase5.txt`）；`ruff format --check app` 96 files already formatted exit 0（`ruff_format_check_app.txt`）；`mypy app` Success: no issues found in 96 source files exit 0（`mypy_app.txt`）；`ruff check app tests` exit 1，Found 792 errors（既有 lint 欠账，非阶段五引入：阶段五前 12c42eb worktree 同为 792；新文件 test_d05_g07_i01.py 0 报错）（`ruff_check_app_tests.txt`、`phase5_quality_gate_summary.md`）。
- 阶段二矩阵要点：迁移源 0007–0009 约束名集合 = 数据库 CHECK/UNIQUE 集合 = **118**（101 CHECK + 17 唯一约束/索引，含 10 个部分唯一索引）；DB 直写 128 用例（合法基线步 + 违约束步，SAVEPOINT 回滚），**112 个约束直接报出自身名 + 6 个被更宽 CHECK 蕴含**（`ck_career_profile_revisions_status`、`ck_gap_analyses_status`、`ck_gap_recommendations_reason`、`ck_jd_req_skill_map_review`、`ck_jd_req_skill_map_review_consistency`、`ck_jd_req_skill_map_status`）；Service/API 30 个非法输入 422 且无持久化无 ledger + 合法边界 201；M2 review 4 例 4xx 无 ledger 无行变化；M3 生成器 level 自检 10 组拒绝；真实 item 直写 0/5/NULL 被 `ck_gap_analysis_items_required_levels` 拒绝；`requirement_unresolved` (NULL,NULL) 合法路径 confirm 200。
- 阶段三（2026-12-20T22:35+08:00）：用户批准 G07-B01/B02 明确排除 P3.1，保持 BLOCKED；责任主体=项目负责人；后续验收阶段=P3.2 或 M4 之前的运维阶段；批准记录 `docs/p3/evidence/P3_1_v1.2/phase3_approval.md`（无代码/测试断言变更）。
- 阶段四（G07-B03，2026-12-21）：`pytest -q -p no:cacheprovider tests/test_d05_g07_b03.py` → **1 passed, 1 warning，exit 0**（约 6s）；M2-09 review 完整 `{rows, summary}` 响应/ledger 含 `review_note` 且重放一致；M3-07 快照 `rejected_candidates` 含 `review_note` 副本且范围正确；启动 reconcile + 3s 运行期观察零清理；多 owner 事务内清除回滚、M2 共享行/ledger、P1/P2 哈希与导出副本不变。
- 阶段四复测（2026-12-20T22:39+08:00）：同命令 → **1 passed, 1 warning in 6.74s，exit 0**；`phase4_pytest.txt` 已更新；`id_logs/g07.jsonl` 追加一条 `T-D05-G07-B03` PASS（current_database=workbench_test，server_version=17.12）。
- 阶段五（G07-I01，2026-12-20T22:49+08:00，经用户独立授权）：`pytest -q -p no:cacheprovider --basetemp=.../bt_d05 tests/test_d05_g07_i01.py` → **1 passed, 1 warning in 2.29s，exit 0**；`phase5_pytest.txt`、`phase5_report.md`、`phase5_approval.md`、`id_logs/g07.jsonl#T-D05-G07-I01`；guarded 迁移 head 0009 + 种子两次幂等；导出 manifest 哈希/计数一致且重复确定；合成审批/审计/验证链完整（audit 无哨兵）；单事务清除后 owner B 不变、M2 共享行/ledger 与 P1/P2/M2 哈希不变；SAVEPOINT 恢复+按清除档案重放；外层事务回滚。首轮测试脚本缺陷（第二个 ambiguous 行误用 approve → 409）已修正，非产品缺陷。
- 任务收口（本会话，v2.6 轮）：出具执行回执与任务书执行端反馈，提交 `fc9658b`（2 文件，101 行插入）；生成离线证据包 `P3_1_D05_ACCEPTANCE_EVIDENCE_PACKAGE_v1.2_2026-12-21.zip`——52 条目 = `MANIFEST.md` + `SHA256SUMS.txt`（51 项全 OK）+ 任务书副本 `P3_1_D05_REMAINING_ACCEPTANCE_TASKBOOK_v1.1.md` + `git_log.txt` + 6 份 docs 文档（4 主文档 + 回执 + 反馈）+ evidence 27 文件 + `file_sha256.txt` 引用的 15 个实现/测试文件；`zipfile.testzip()` 通过；解包后 `sha256sum -c docs/p3/evidence/P3_1_v1.2/file_sha256.txt` **45/45 OK**、`sha256sum -c SHA256SUMS.txt` **51/51 OK**；`.zip.sha256` 侧车 `sha256sum -c` OK。

### 2.3 本轮代码/测试修复（v1.2 轮；v2.6 轮未改任何实现/测试/迁移/冻结文档）
- `apps/api/app/services/career_profiles.py`：`get_revision_detail` 增加同修订归属校验（evidence 的 education_record_id/work_experience_record_id/assessment_id 及 assessment/evidence 的 profile_skill_id），不一致 fail-closed 500 `internal_error`（T-D05-G01-N07）。
- `apps/api/app/services/gap_analyses.py`：`_validate_analysis_integrity` 增加必填参数 `jd_analysis`（生成与确认两处调用传入），按 `digest_jd_analysis_content` 从快照 `jd.requirements` + 持久化 analysis 的 schema/taxonomy/summary_json/unknowns_json 重算摘要并与快照 `jd_analysis_content_digest` 比对，不一致 422 `analysis_integrity_error`（T-D05-G02-N07）；`_assessment_dicts` 检测 `(profile_skill_id, assessment_origin)` 重复即 `_integrity()` 422（T-D05-G05-N04）。
- `apps/api/app/main.py`：注册 `OperationalError`/`InterfaceError`/`sqlalchemy.exc.TimeoutError` 异常处理器 → 503 `database_unavailable`（T-D05-G03-N10；事务仍由 `run_in_transaction` 回滚）。
- `apps/api/tests/conftest.py`：新增 `pytest_runtest_makereport` 钩子（把 report 挂到 item，供证据夹具准确记录 PASS/FAIL；pytest 不会向 fixture 注入测试异常）。
- 新增测试：`apps/api/tests/d05_support.py`（证据记录器与公共 helper；`note` 仅两参数写键值，否则进 notes 列表）、`d05_web.py`（node + typescript transpile 探测真实前端 i18n 格式器）、`test_d05_g01.py`(15)、`test_d05_g02.py`(23)、`test_d05_g03.py`(25)、`test_d05_g04.py`(16)、`test_d05_g05.py`(15)、`test_d05_g06.py`(11 新节点；5 项沿用 v1.1)、`test_d05_g07_n01.py`(1 全矩阵节点)。
- 阶段四新增 `apps/api/tests/test_d05_g07_b03.py`（1 节点，T-D05-G07-B03）；未改实现代码、前端、迁移或冻结文档。
- 阶段三/四文档更新：新增 `docs/p3/evidence/P3_1_v1.2/phase3_approval.md`，同步台账/报告/状态/交接、复测证据与 `file_sha256.txt`；未改实现代码、测试断言、前端或迁移。
- 阶段五文档更新：新增 `apps/api/tests/test_d05_g07_i01.py`、`docs/p3/evidence/P3_1_v1.2/phase5_approval.md`、`phase5_pytest.txt`、`phase5_report.md`；同步台账/报告/状态/交接、`id_logs/g07.jsonl` 追加与 `file_sha256.txt`（当时 40 项，质量门复跑后 45 项）；未改实现代码、前端、迁移或冻结文档。
- 阶段五后质量门复跑：新增 `docs/p3/evidence/P3_1_v1.2/full_backend_pytest_after_phase5.txt`、`ruff_check_app_tests.txt`、`ruff_format_check_app.txt`、`mypy_app.txt`、`phase5_quality_gate_summary.md`；同步台账/报告/状态/交接与 `file_sha256.txt`（45 项）；未改实现代码或断言。
- v2.6 轮（收口）：新增回执/反馈两文档（提交 `fc9658b`）；生成根目录证据包 zip 与 `.sha256` 侧车（本地产物）；`file_sha256.txt` 保持 45 项（未含回执/反馈两新文档，其哈希见证据包 `MANIFEST.md`/`SHA256SUMS.txt`）；未改前端代码、未改迁移、未改冻结文档、未改任何断言。

## 3. D05 137 项当前状态（台账 v1.2 为准）

- **PASS 135 / FAIL 0 / BLOCKED 2 / NOT RUN 0（合计 137）**。
- PASS：G01 15、G02 23、G03 25、G04 16、G05 15、G06 16（含 v1.1 既有 5 项）、G07 25（含 T-D05-G07-N01、阶段四 T-D05-G07-B03、阶段五 T-D05-G07-I01）。
- BLOCKED（2，均 G07）：
  - `T-D05-G07-B01` / `B02`：缺少数据库外备份与运维审计档案；P3.0/P3.1 不建生产备份系统/审计表；**阶段三用户批准明确排除 P3.1**，登记批准记录、排除依据、责任主体（项目负责人）与后续验收阶段（P3.2 或 M4 之前的运维阶段）；保持 BLOCKED（详见 `docs/p3/evidence/P3_1_v1.2/phase3_approval.md`）。恢复：后续验收阶段运维流程落地后补验。
- 阶段四已执行（2026-12-21，提交 6e6b0b6）并复测（1 passed, 6.74s, exit 0）：`T-D05-G07-B03` PASS；3 秒合成观察+静态扫描+启动对账指纹、M2-09 review 完整 `{rows,summary}`/ledger、M3 快照 `review_note` 副本、多 owner 事务内清除回滚、M2 共享行/ledger、P1/P2 哈希与导出副本不变性（`phase4_report.md`、`id_logs/g07.jsonl#T-D05-G07-B03`）。
- 阶段五已执行（2026-12-20T22:49+08:00，授权 `phase5_approval.md`）：`T-D05-G07-I01` PASS；事务内合成设计演练（迁移 head 0009+种子幂等、导出 manifest 哈希/计数一致且重复确定、合成审批/审计/验证链完整、owner A 清除/owner B 不变/M2 共享行/ledger/P1/P2/M2 哈希不变、SAVEPOINT 恢复+按清除档案重放、外层事务回滚）（`phase5_report.md`、`phase5_pytest.txt`、`id_logs/g07.jsonl#T-D05-G07-I01`）。
- NOT RUN（0）：无。
- 初轮 4 个 FAIL（已修复，保留历史记录）：`T-D05-G01-N07`（脏数据跨修订引用读取未 fail-closed）、`T-D05-G02-N07`（快照 jd.requirements 字段篡改未检出）、`T-D05-G03-N10`（提交失败返回 500 internal_error 而非 503 database_unavailable）、`T-D05-G05-N04`（重复 origin 评价未 fail-closed）；修复与复测证据见 `phase1_report.md` 与 `phase1_fix_rerun.txt`。
- 口径说明（G01-N01）：请求体/路径 owner_id、created_by → 422 validation_error；查询参数与 HTTP 头按 D05 §7.2 冻结口径「未声明查询参数忽略（FastAPI 默认）」被忽略，owner 取自服务端配置且不写库。
- 上游矩阵（沿用 v2.0，本轮未重跑）：D01/D02/D03 独立验收与 D03 94 项 NOT RUN；D04 检查器/单测/真实 UI 抽样 PASS；P1/P2 基线与 P2-UPLOAD C1–C4 非回归 PASS；前后端质量门 PASS（v1.1 证据）；Web E2E 主流程 96 PASS / 空 owner 5 PASS（v1.1 证据，本轮未复跑，前端代码未改）。

## 4. 新会话建议起点（按顺序）

1. D05 剩余验收任务已收口：任务书五阶段全部处置完毕（阶段一/二/四/五执行、阶段三批准排除并保持 BLOCKED），执行回执与任务书执行端反馈已提交 `fc9658b`，离线证据包已生成于仓库根目录（本地产物）。
2. Git：基线起提交链 `4227afd`→`6e6b0b6`→`12c42eb`→`dc80d54`→`0fa9bb4`→`5918e28`→`fc9658b`（另有 v1.1 轮次 `94201bc`、`ba6703f`）；本版 v2.6（由 v2.5 重命名）如未入库需授权提交；之后提交仍只 add 目标文件，排除 `.scratch/`、根目录 zip/patch/`.sha256` 等本地产物。
3. 复跑命令见 §5；新增 D05 测试命名必须匹配 `test_d05_(g\d\d)_([pnbci])(\d\d)_`（否则证据夹具断言失败），证据写入 `docs/p3/evidence/P3_1_v1.2/id_logs/gNN.jsonl`（追加；重复运行会追加同 ID 行，最终交付前如需干净全量运行再清空目录重跑）。
4. 停止点：任务书执行完毕、回执已出具；不宣布 137/137，不授权 M4/生产迁移/发布/公开导出清除端点；B01/B02 保持 BLOCKED 待 P3.2 或 M4 之前运维阶段补验（责任主体=项目负责人）；阶段五仅限已授权的合成设计演练，不新增生产级能力。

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
# 阶段四（G07-B03 数据生命周期矩阵）
.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider --basetemp="D:/Project/AI Career Workbench/.scratch/bt_d05" tests/test_d05_g07_b03.py
# 阶段五（G07-I01 全链路合成设计演练，需 phase5_approval.md 授权）
.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider --basetemp="D:/Project/AI Career Workbench/.scratch/bt_d05" tests/test_d05_g07_i01.py
# 全量后端回归（复跑：760 passed, 2 warnings, 186.38s, exit 0）
.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider --basetemp="D:/Project/AI Career Workbench/.scratch/bt_full" tests
# 质量门（复跑：ruff format / mypy 通过；ruff check 792 errors 既有欠账）
.venv/Scripts/ruff.exe check app tests
.venv/Scripts/ruff.exe format --check app
.venv/Scripts/mypy.exe app
cd ../..
# 前端质量门（受限沙箱下 node/next 子进程会 EPERM；需完全权限运行）
npm run gen:i18n --workspace apps/web && npm run check:i18n --workspace apps/web
npm run typecheck:web && npm run lint:web && npm run build:web
```

- 本会话沙箱为 danger-full-access，pytest 直接写工作区 `--basetemp` 即可，无需 v2.0 所述 `TEMP/TMP`/`pyhook` 兼容；若回到受限沙箱再按 v2.0 方式（§5 历史备注见 git 历史 `4bf83a8`/`ba6703f` 的旧版交接）。
- `.scratch/` 本地产物（未跟踪，不提交）：`probe_db.py`；`gen_v12_phase1.py`/`gen_v12_final.py`（台账/映射/环境生成脚本，读 v1.1 台账 + id_logs 写 v1.2）；`n01_constraints.json`（约束导出）；`bt_d05/bt_d07/bt_full`（pytest basetemp）；`build_p5_package.py`（v2.6 轮证据包构建脚本）与 `zipcheck/`（解包校验目录）；v2.0 的 `p31_api_server.py`、`p31_seed.py`、`p31_ui_e2e.mjs`、`pyhook/sitecustomize.py`、`tmproot/`、`chrome-profile-*`、`*.log` 等仍保留。
- 服务启动方式（v2.0 记录，未在本轮复测）：API `cd apps/api && .venv/Scripts/python.exe ../../.scratch/p31_api_server.py`（后台）；Web `npm run start --workspace apps/web`（后台，须先最新 build）；Chrome E2E 需完全权限启动 `--remote-debugging-port=9222`。
- 本轮证据引用：`docs/p3/evidence/P3_1_v1.2/file_sha256.txt`（45 项文件哈希：实现/测试/文档/证据，含 `phase3_approval.md`、`phase5_approval.md`、`phase5_pytest.txt`、`phase5_report.md`、`test_d05_g07_i01.py`、`full_backend_pytest_after_phase5.txt`、`ruff_check_app_tests.txt`、`ruff_format_check_app.txt`、`mypy_app.txt`、`phase5_quality_gate_summary.md`；每次文档更新后重新生成）。v2.6 新增的回执/反馈两文档与根目录证据包 zip 不在该 45 项内，其哈希见证据包内 `MANIFEST.md` 与 `SHA256SUMS.txt`。

## 6. 交接问答（新会话/复核者常见问题）

- **Q1：D05 验收最终状态？** A：137 项 = PASS 135 / FAIL 0 / BLOCKED 2 / NOT RUN 0（台账 `docs/p3/P3_1_D05_137_TEST_LEDGER_v1.2.md` 为准；回执 `P3_1_D05_EXECUTION_RECEIPT_v1.0.md`）。不宣布 137/137 全量验收。
- **Q2：为什么有 2 项 BLOCKED？** A：`T-D05-G07-B01`/`B02` 需要数据库外备份与运维审计档案；P3.0/P3.1 不建生产备份系统/审计表。用户已批准明确排除 P3.1，责任主体=项目负责人，后续在 P3.2 或 M4 之前运维阶段补验（批准记录 `docs/p3/evidence/P3_1_v1.2/phase3_approval.md`）。
- **Q3：质量门是否全绿？** A：否。全量后端 pytest 760 passed / exit 0；`ruff format --check app` 与 `mypy app` exit 0；`ruff check app tests` exit 1，Found 792 errors——为既有 lint 欠账（阶段五前 `12c42eb` 复测同为 792，非本轮引入），尚未授权清理。
- **Q4：最终证据在哪里？** A：`docs/p3/evidence/P3_1_v1.2/`（27 文件）+ 4 份主文档（台账/执行报告/实施状态/交接）+ 回执与反馈两文档；离线包：仓库根目录 `P3_1_D05_ACCEPTANCE_EVIDENCE_PACKAGE_v1.2_2026-12-21.zip`（52 条目，含 MANIFEST/SHA256SUMS/任务书副本/git log；解包校验 45/45 与 51/51 全 OK；`.zip.sha256` 侧车）。
- **Q5：本轮改了哪些实现代码？** A：3 个文件——`career_profiles.py`（修订详情同修订归属 fail-closed）、`gap_analyses.py`（jd 内容摘要校验 + 重复 origin 评价检测）、`main.py`（DB 不可用 503 映射）；对应初轮 4 个 FAIL，均已复测 PASS；未弱化任何断言。
- **Q6：下一步该做什么？** A：由用户决定并另行授权，候选：B01/B02 运维阶段补验（P3.2 或 M4 前）、P3.2 规划、792 条 ruff 既有欠账清理。任务书 v1.1 已执行完毕并出具回执。
- **Q7：Git 提交规则？** A：任何 git 写操作需用户明确授权；只 add 指定目标文件；`.scratch/`、根目录 zip/patch/`.sha256` 等本地产物不入库。
- **Q8：数据库规则？** A：只连 `workbench_test`；手动脚本用 `Settings().test_database_url` 并先 assert `current_database() == workbench_test`；不得读写生产库或 `.env`。
- **Q9：哪份交接文档为准？** A：本文件 v2.6；v2.5 及更早版本见 git 历史（`0fa9bb4` 及之前）。
- **Q10：前端与 E2E 状态？** A：v1.1 证据（Web E2E 主流程 96 PASS / 空 owner 5 PASS；前端质量门 PASS）；本轮未改前端代码、未复跑前端门，结论沿用。

（本节问答由执行端整理；如有与台账/回执不一致处，以台账 v1.2 与回执 v1.0 原文为准。）


## 7. v2.7 增补 —— P3.1 最终验收任务书 v1.0：阶段 A/B/C（2026-12-21）

### 7.1 阶段 A — 起点、环境、证据保全（完成）
- 任务书：`D:/Download/P3_1_FINAL_ACCEPTANCE_TASKBOOK_v1.0.md`（15,545 bytes，SHA-256 `e49f34fdeaa31cea3204c17c14e29c906829d96bc8735c1df458d73345c88fdb`）。记录 `docs/p3/evidence/P3_1_v1.3/phaseA_start_environment.md`。
- 实际起点 HEAD `fc9658be543a212922c4d563d5cc201a580f8dd5`（main）；参考提交 `5918e28` 之后仅 `fc9658b` 1 个提交（回执/反馈两文档，+101 行）。起点工作树 53 行全部 `??` 未跟踪、0 modified。
- 环境：workbench_test @127.0.0.1:5432，PG 17.12，`current_database()=workbench_test`；8000/3000 无监听；Python 3.13.16 / pytest 8.4.2 / Node v26.15.0 / npm 12.2.3 / ruff 0.17.7 / mypy 2.4.1。
- v1.2 证据基线：`docs/p3/evidence/P3_1_v1.2/file_sha256.txt` 45/45 OK；zip SHA-256 `b5777c48d8dfc206af0e353012fcb080fb0927359af864bd27ab6c8f3053bc68`；27 文件 baseline hash 记录 `phaseA_v12_evidence_hashes_before.txt`。

### 7.2 阶段 B — 恢复 ruff 质量门（完成）
- 初始 `ruff check app tests` 792 errors（E501 733、F401 17、B007 11、E702 10、F841 10、I001 5、B023 3、B905 2、UP042 1）；`ruff check .` 936 = 792 + 144 from 未跟踪 `apps/api/pytest-of-admin/`（已原样移 `.scratch/pytest-of-admin_phaseB_archive`）。最终：`ruff check app tests` / `ruff check .` / `ruff format --check app` / `mypy app` 全部 exit 0。`phaseB_report.md`。
- 改动 10 个 tracked 文件，+4155/-897（阶段B时）：`apps/api/app/main.py`（仅 I001 import 排序）、`apps/api/tests/d05_support.py`（EVIDENCE_DIR env 可配，缺省 v1.3/id_logs）、`d05_web.py`、`test_d05_g01..g06.py`、`test_d05_g07_n01.py`。未删测试节点/未弱化断言；AST 对比 test_ 函数 106、Assert 945 相同。**未提交**。
- D05 复跑：首轮因字符串拆分 bug 16 failed/92 passed（`phaseB_d05_rerun.txt`，保留失败历史）→ 修后 108 passed（`phaseB_d05_rerun_after_fix.txt`）。v1.3 id_logs 216 行（16 FAIL 历史 +108 PASS）。
- 证据：`phaseB_ruff_apptests_initial.json`、`phaseB_ruff_dot_initial.json`、`phaseB_ruff_after_format_autofix.json`、`phaseB_ruff_after_unsafe_autofix.json`、`phaseB_quality_gate_final.txt`、`phaseB_ast_compare.txt`、`phaseB_diff_stat.txt`、`phaseB_file_sha256_before.txt`/`after.txt`。

### 7.3 阶段 C — D05 证据收尾与定向复核（完成）
- 新文件（均在 `docs/p3/evidence/P3_1_v1.3/`）：
  - `d05_137_comprehensive_mapping_v1.3.md`：137 行综合映射（含 I01；108 新 ID→`P3.1-v1.3-D05-20261221-01`，27 沿用→`P3.1-v1.3-INHERITED-20261221-01`，2 BLOCKED 五列）。每行有冻结 R1.4 场景/预期、节点、run_id、结果、证据行级 sha256、判定理由。
  - `d05_g07_n01_118_constraint_coverage_v1.3.md` + .json：118 行 = 101 CHECK + 17 UNIQUE，逐行合法边界/非法子域/DB 用例/Service-生成器/内部字段边界；112 直接 + 6 蕴含（逐项表达式与逻辑依据）。
  - `phaseC_review_corrections_v1.3.md`：107→108、MANIFEST 自覆盖（SHA256SUMS 51=50 payload+MANIFEST）、HEAD/起点（ba6703f=4227afd^）、I01 授权时间证据限制、4 历史 FAIL 原始输出不可得。
  - `phaseC_result_comparison.md`、`phaseC_g07_b03_i01_review_v1.3.md`、`phaseC_b03_static_scan.txt`、`phaseC_d05_rerun.txt`、`phaseC_inherited_rerun.txt`、`phaseC_quality_gate.txt`、`phaseC_report.md`、`phaseC_evidence_list_v1.3.md`、`phaseC_sha256_v1.3.txt`、`phaseC_selfcheck.txt`。
  - 新台账 `docs/p3/P3_1_D05_137_TEST_LEDGER_v1.3.md`（v1.3 头 + v1.2 全文保留）。
- 数字：v1.3 id_logs 324 条、108 唯一 ID、最新 run 108/108 PASS；137 对照 0 changed（PASS 135/FAIL0/BLOCKED2/NOTRUN0）。`phaseC_d05_rerun.txt` 108 passed 51.54s exit0；`phaseC_inherited_rerun.txt` 189 passed 37.39s exit0。
- 代码改动（阶段 C 唯一）：`apps/api/tests/d05_support.py` 记录器增补 `schema_version`、`run_id`、`code_identity`、`evidence_paths`、`exit_code=null`（节点结果在 `result`）；改后 quality gate 全绿；`git diff --stat` 10 files +4160/-898。
- 关键复核：G07-N01 118/118 无覆盖缺失；G07-B03 3 秒只是窗口（静态无自动清理，pg_trigger 0）；I01 四段齐全；B01/B02 保持 BLOCKED。阶段 C 自检 `phaseC_selfcheck.txt`。
- 阶段 C 未改 v1.2 原件、未改冻结文档、未删/弱化断言、未执行 git 写操作。

### 7.4 下一步（待用户确认）
- **阶段 D — 独立上游验收（D01/D02/D03/D04 独立矩阵）**：尚未开始；D03 94 项台账 + D01/D02/D04 验收矩阵待做。
- **阶段 E — 最终回归及验收候选**：尚未开始；全量 pytest/质量门/i18n/Web 门/E2E 与最终报告/状态/回执/证据包待做。
- 当前未提交工作树：10 modified + 54 untracked；提交需用户明确授权，且只 add 目标文件，排除 `.scratch/`、根 zip/patch/.sha256 等。

---

## 8. v2.8 增补 —— P3.1 最终验收任务书 v1.0：阶段 D 独立上游验收（2026-12-21）

### 8.1 交付物
- `docs/p3/P3_1_D03_94_TEST_LEDGER_v1.0.md`：D03 94 项独立验收台账（94 行，含冻结章节/预期、节点、run_id、结果、证据引用、判定依据；分组统计）。
- `docs/p3/P3_1_UPSTREAM_ACCEPTANCE_MATRIX_v1.0.md`：D01 R2.3 / D02 R1.4 / D04 R2.3 上游验收矩阵（185 行逐 ID）+ D01 §19 / D04 §14 对照 + P1/P2 非回归矩阵。
- `docs/p3/evidence/P3_1_v1.3/phaseD_report.md`、`phaseD_start_environment.md`、`phaseD_runs.json`、`phaseD_evidence_list_v1.3.md`、`phaseD_sha256_v1.3.txt`（phaseD 新文件共 16 个：3 个 docs/p3 文档 + 13 个 evidence 文件；SHA 见 phaseD_sha256_v1.3.txt）。
- 证据：`phaseD_d01_rerun.txt`(76 passed,1w,2.84s)、`phaseD_d02_rerun.txt`(11 passed,1w,4.49s)、`phaseD_d03_rerun.txt`(14 passed,2w,8.13s)、`phaseD_d04_node_test.txt`(18 pass/0 fail)、`phaseD_d04_web_gate.txt`(gen-i18n/check-i18n/typecheck/lint/build 全 exit 0)、`phaseD_p1p2_rerun.txt`(652 passed,1w,114.90s)、`phaseD_d0{1,2,3}_id_log.jsonl`+`phaseD_d04_id_log.jsonl`(279 条逐 ID JSONL)。

### 8.2 数字
- D01 R2.3 §18.1–18.5：63 个设计 ID（15+9+16+8+15）→ PASS 63。
- D02 R1.4 §9.1–9.3：69 个设计 ID（22+39+8）→ PASS 69。
- D03 v1.0 §11.1–11.5：94 个设计 ID（P15/N29/B23/C12/I15）→ PASS 94。
- D04 R2.3 §16.1–16.5：53 个设计 ID（10+18+11+11+3）→ PASS 53。
- 上游合计 185 = PASS 185 / FAIL 0 / BLOCKED 0 / NOT RUN 0，**不累加 D05 137**。P1/P2 非 D05 旧基线全量 652 passed（1 warning，114.90s，exit 0）；P2-UPLOAD-C1～C4 PASS。
- run_id：D01 `P3.1-v1.3-D01-20261221-01`、D02 `P3.1-v1.3-D02-20261221-01`、D03 `P3.1-v1.3-D03-20261221-01`、D04 `P3.1-v1.3-D04-20261221-01`。

### 8.3 方法 / 限制
- 每个设计 ID 逐行映射「既有测试节点」（一个节点可覆盖多个明确场景）；判定=该节点在本轮对应 run 真实通过；未新增独立用例、未改断言、未改实现、未改冻结文档。
- D04 §14 的 7 条、D01 §19 的 16 条验收标准在矩阵逐条对照。
- Web 真实 E2E 仍引用 v1.1 证据（阶段 D 未复跑，属阶段 E）；阶段 E（最终回归及验收候选）尚未开始。
- 本阶段未执行 git 写操作。新增/更新仅 docs 与 evidence（phaseD_*）。

### 8.4 下一步
- **阶段 E — 最终回归及验收候选**：尚未开始（全量 pytest / 质量门 / i18n / Web 门 / E2E / 最终报告/状态/回执/证据包待做）。
- 未提交工作树新增 phaseD 文档；提交需用户明确授权，且只 add 目标文件（排除 .scratch/、根 zip/patch/.sha256 等）。
