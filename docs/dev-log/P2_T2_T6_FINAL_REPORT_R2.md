# AI Career Workbench V3.0 — P2 T2–T6 实施报告（R2 定向修复修订版）

- 日期：2026-12-16
- 授权：PO《P2 Final Acceptance Remediation》（五项定向修复 + 最小浏览器写操作 E2E）
- 基线 HEAD：`cebe8d48dd5447a88b91a57680e25bf2ea3307b2`（main；本轮未执行任何 git 写操作）
- 数据库：仅 `workbench_test`；最终 alembic revision `0006`；public 业务表 16 张；未连接/未迁移 `workbench`；未新增迁移 0007
- 冻结契约：`docs/p2/API_CONTRACT_P2_V1_R2.3.md`、`docs/DATABASE_SCHEMA_P2_T3_T5_PROPOSAL_R2.2.md` 文本未修改
- 交付状态：五项修复与最小浏览器写操作 E2E 完成，真实质量门/E2E/数据库/Git 核验通过；停于最终验收门禁，等待集中复核与 Git 提交授权
- 历史报告：`docs/dev-log/P2_T2_T6_FINAL_REPORT.md`（首轮实施报告，保留未改）；本文件为对最终验收整改的修订报告

## 1. 本轮五项定向修复

| 项 | 问题 | 修复 | 回归测试 |
|---|---|---|---|
| F1 | multipart 按 `split(delimiter)` 解析，正文内 boundary 样字节可能被切分、结尾换行被误剥、头/part 数无界 | `uploads.py` 改为按行界扫描真实分隔行并仅剥离分隔行前导行结束符，正文逐字节保真；新增头块 ≤16KiB、头行 ≤64、part ≤32、transport padding ≤64 硬界；重复/畸形头、缺失结束分隔符、非 exact `multipart/form-data` 拒绝为 422 | `tests/test_remediation_uploads.py::TestMultipartFidelity` 5 项（含真实 API raw multipart 落盘字节/SHA-256 一致与同键重放不重复落盘） |
| F2 | commit 异常一律判为 `upload_commit_uncertain`；台账写入/读取无校验、无界内存；恢复对损坏 reservation 可能误删 | `_commit_outcome_is_uncertain` 三态隔离：服务端 SQL 错误/会话错误=明确失败（回滚+删 final+aborted/orphan），连接类/未知异常=不确定（保留 final+pending+commit_uncertain）；提交前显式 flush；`_safe_rollback`；`append_journal` 命令/storage_id/suffix 白名单校验+撕裂尾保护；`_read_journal_states` 流式 + 512B 行上界 + 异常行跳过；活跃 reservation 元数据不可读时对账 fail-closed | `tests/test_remediation_uploads.py::TestCommitIsolationAndRecovery` 6 项 |
| F3 | 孤立 `tmp-*.part` 未计入派生存量；跨进程锁无真实多进程测试 | `_derive_usage_locked` 收集活跃 reservation upload_id；无活跃持有者的 tmp 文件字节计入 `committed_bytes`，活跃 tmp 由预留 10 MiB 覆盖不重复计量；新增真实跨进程并发与 kill 残余 reservation 测试 | `tests/test_remediation_uploads.py::TestOrphanTempQuotaAndCrossProcess` 4 项 |
| F4 | Dossier 关联仓库聚合无硬上限（仓库数→查询数无界）；截断测试仅覆盖 P1 与骨架；UI 将截断与空状态混同 | `dossier.py` 新增 `REPOSITORY_LIMIT=50`，仓库查询 `LIMIT 51` 探测截断，超限截为 50 并置 `truncation.repositories=true`；快照查询数随上限有界；`DossierTab.tsx` 分区分示截断，审计/贡献 latest 为 null 且对应 truncation=true 时提示“被截断、不代表没有”，不再用空状态；仓库/证据/快照分区独立提示 | `tests/test_remediation_dossier.py` 2 项（55 仓库上限+排序+SQL 语句数恰 2×50；P1→P7 逐级删除单调+逐字节确定+骨架 500 边界） |
| F5 | 旧增量 Diff 未覆盖完整变更集（依赖历史基线 patch，缺 P1_LOG.md 等） | 生成 `P2_T2_T6_COMPLETE_diff.patch`（相对 HEAD 全量非交付物变更）与 `P2_T2_T6_REMEDIATION_R1_diff.patch`（相对修复前基线）；交付清单与 patch 路径集合比对、zip 内部文件 sha256 及外层 `.sha256` 核验写入 `RE_delivery_verify.txt` | 交付核验脚本/日志 |

本轮同时新增最小浏览器写操作/截断 UI E2E：`docs/dev-log/P2_T2_T6_REMEDIATION_GATE/ui_e2e_writes.mjs`（CDP，无新依赖）：真实表单创建项目、真实表单登记用户声明证据并经 API 复核 `user_declared/unverified`，以及注入全截断 Dossier 响应验证各分区截断提示不推断为空（3/3 PASS）。

## 2. 变更文件清单（源码/测试/文档）

- 修改：`apps/api/app/services/uploads.py`、`apps/api/app/services/upload_storage.py`、`apps/api/app/services/dossier.py`、`apps/web/src/components/DossierTab.tsx`。
- 新增测试：`apps/api/tests/test_remediation_uploads.py`（15 项）、`apps/api/tests/test_remediation_dossier.py`（2 项）。
- 文档：`docs/dev-log/P2_LOG.md` 追加 §21（§1–§20 未修改，append-only）；新增本报告 `docs/dev-log/P2_T2_T6_FINAL_REPORT_R2.md`；新增 `docs/dev-log/P2_T2_T6_REMEDIATION_GATE/`（E2E 脚本、db 核验脚本、原始日志、截图）。
- 冻结契约与迁移目录：未修改（迁移仍仅 0001–0006）；未改既有测试文件（既有 497 项断言全部原样保留）。

## 3. 契约与语义说明（需 PO 最终验收确认的定向解释）

1. **Dossier 仓库上限**：冻结契约 §6.3 写 repositories 为全量关联集合；本轮按 PO 修复指令加入 `REPOSITORY_LIMIT=50` 硬上限，超限置 `truncation.repositories=true` 并沿用原响应键/截断结构。属于对契约字面的定向偏离，待 PO 确认。
2. **孤立临时文件计量**：契约 §5.3 派生存量定义为 final 对象之和；本轮将“无活跃 reservation 持有者的 `tmp-<upload_id>.part`”计入 `committed_bytes`，活跃上传 tmp 仍只由 10 MiB 预留覆盖，保持不超售不变式。需 PO 确认该解释。
3. **multipart 帧**：支持标准 CRLF 与 LF 两种行结束；分隔符仅在行首且后随 CRLF/LF 或 `--` 时识别；合法 CRLF 帧下正文逐字节保留（含 NUL、CRLF/LF、结尾换行、行内 boundary 文本）。LF-only 帧下若正文以 CR 结尾存在帧歧义，标准客户端应使用 CRLF。
4. **commit 三态**：服务端 SQL 错误（IntegrityError/DataError/ProgrammingError/InternalError）与会话错误（COMMIT 未发出）按明确失败补偿；OperationalError/InterfaceError/OSError/TimeoutError/`connection_invalidated` 及未知异常按不确定保留并返回 503 `upload_commit_uncertain`；保留既有测试的 OperationalError→uncertain 语义。

## 4. 真实质量门（原始日志：docs/dev-log/P2_T2_T6_REMEDIATION_GATE/）

| 门 | 命令（cwd） | 结果 | 日志 |
|---|---|---|---|
| ruff | `.venv/Scripts/ruff.exe check .`（apps/api） | All checks passed!，exit 0 | RE_ruff.log |
| mypy strict | `.venv/Scripts/mypy.exe`（apps/api） | Success: no issues found in 59 source files，exit 0 | RE_mypy.log |
| pytest 全量 | `.venv/Scripts/pytest.exe -q --tb=line --basetemp .pytest_cache/tmp_re`（apps/api） | **514 passed, 1 warning in 83.33s（0 failed / 0 skipped）**，exit 0 | RE_pytest.log |
| ESLint | `node ../../node_modules/eslint/bin/eslint.js .`（apps/web） | exit 0 | RE_eslint.log |
| tsc | `node ../../node_modules/typescript/bin/tsc --noEmit`（apps/web） | exit 0 | RE_tsc.log |
| Next build | `node ../../node_modules/next/dist/bin/next build`（apps/web） | Compiled successfully；Route `/`、`/_not-found`，exit 0 | RE_web_build.log |

测试计数：既有 497 项（断言未删除/未弱化）+ 本轮 17 项（uploads 15 + dossier 2）= 514。
环境说明：本会话受限沙箱下 pytest 访问自身临时目录/本机数据库、next build 子进程（spawn EPERM）被拒绝，以上结果是在同一台机器上以完整文件/进程访问执行的真实命令结果；`.pytest_cache/tmp` 在本机存在既有的访问拒绝，本轮未删除它，未修改测试/工具配置。

## 5. 真实 API E2E / 浏览器 E2E

- API E2E：`e2e_seed.py` + `e2e_server.py`（断言 `database=workbench_test`，真实 FastAPI + 真实合成 git 仓库）10 组 PASS；日志 `e2e_acceptance.log`，本次 ID 在 `e2e_ids.json`。覆盖 discover、多项目共享仓库、commit 导入/快照/文件元数据、HEAD 前进、公开声明+真实 multipart 上传、来源计数、Fixture 审计/确认、贡献版本、Dossier 分区、解除关联保留历史、安全负向用例。
- 浏览器 E2E（headless Chrome + CDP，Node 内置 fetch/WebSocket，无新增依赖）：
  - 交互回归（`ui_e2e_interactions.mjs`）：7/7 PASS（点击 7 个页签并验证关键 DOM 文本）。
  - DOM 检查+截图（`ui_e2e_dom_screens.mjs`）：7/7 PASS；生成 `screenshots/{projects,repositories,snapshots,evidence,audits,contributions,dossier,dossier_full}.png`。
  - 最小写操作+截断 UI（`ui_e2e_writes.mjs`）：3/3 PASS（表单创建项目、表单登记证据、截断分区提示区分）。
  - 退出码记录：`RE_e2e_exit_codes.txt`（DOM=0 INTERACTIONS=0 WRITES=0）；编排日志 `RE_e2e_run.log`（E2E_OK seed=0 dom=0 interactions=0 writes=0）；服务日志 `RE_api_server.*.log`、`RE_next_server.*.log`。
- 运行后进程清理：E2E API、Next start、headless Chrome 均已停止；8000/3000/9222 无监听（RE_db_check.txt）。

## 6. 数据库安全与 Git 核验

- `RE_db_check.txt`：acw-db `Up 2 hours (healthy)`；database=`workbench_test`；alembic_revision=`0006`；public 业务表 16 张（`audit_evidence_links, engineering_evidence, git_repositories, git_snapshot_files, git_snapshots, idempotency_records, jd_analyses, job_revisions, jobs, project_audits, project_contributions, project_repositories, projects, requirement_evidence, requirements, runs`）；`pg_stat_activity` 仅 `workbench_test:1`。未连接/未迁移 `workbench`。
- `RE_git_status.txt`：HEAD=`cebe8d48dd5447a88b91a57680e25bf2ea3307b2`，branch=`main`；本轮无 git add/commit/push/reset/clean/stash/rebase；工作区包含既有未跟踪 P2 文件/旧交付物与本轮新增；迁移目录 0001–0006（含 `__pycache__`，无 0007）；`origin` 为既有 remote 配置（本轮未改动）。

## 7. 交付物与完整性核验

- 完整 Diff（相对 HEAD，补齐全部非交付物变更）：`P2_T2_T6_COMPLETE_diff.patch`。
- 定向修复 Diff（相对修复前基线）：`P2_T2_T6_REMEDIATION_R1_diff.patch`。
- 新归档：`P2_T2_T6_Remediation_Submission_2026-12-16.zip` + `.sha256`；结构 `P2_T2_T6_Remediation_Submission/{README,01_diff,02_contracts,03_report,04_p2_log,05_quality_gates,06_e2e,07_ui_screenshots,08_database_safety,09_git_status,10_delivery_verification}`；旧归档与旧 patch 保留未覆盖。
- 核验输出：`docs/dev-log/P2_T2_T6_REMEDIATION_GATE/RE_delivery_verify.txt`（变更集与 patch 路径集合比对、patch 可解析性、zip 内部文件 sha256 与工作区比对、外层 `.sha256` 比对）。
- 完整实施日志：`docs/dev-log/P2_LOG.md` §21（及 §16–§20 历史）。

## 8. 未执行项与剩余风险

1. 未连接/迁移 `workbench` 开发库（授权禁止）；未执行 Git 提交/推送（停在提交授权前）；未启动 P3；未新增迁移 0007；未修改冻结契约文本。
2. 未接入真实 LLM（冻结设计为 Fixture/Rule 离线确定性 Provider）；未实现公开上传内容读取端点（契约范围外）。
3. 跨进程并发测试在本机 Windows（LockFileEx）真实执行；POSIX flock 多进程分支未在 POSIX 主机真实执行（仅有既有单测/路径覆盖）。
4. 浏览器写操作 E2E 仅覆盖最小两处写路径（创建项目、登记用户声明证据）及截断 UI 桩验证；上传表单的浏览器级自动化未覆盖（由真实 API E2E 与上传回归测试覆盖）。
5. 截断 UI 的“全截断”状态通过临时替换浏览器 fetch 注入离线响应验证，未以极小预算参数重启整套 E2E 服务重复跑全部页签；后端截断顺序/预算由 `test_remediation_dossier.py` 真实数据库调用覆盖。
6. 前端仍依赖既有 `node_modules` 与 bundled Node 路径，未新增 npm 依赖；真实写路径仅对新建项目/声明证据验证，未对归档、上传、审计确认等每个表单做浏览器自动化。
7. `workbench_test` 现存小量合成测试/E2E 数据（含本轮两次 E2E 运行遗留的合成项目），仅测试库合成数据，无真实简历/面试记录/密钥。
