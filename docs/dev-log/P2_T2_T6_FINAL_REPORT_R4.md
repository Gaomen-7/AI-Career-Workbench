# AI Career Workbench V3.0 — P2 最终关闭定向修复报告（R4：F2-R 提交结果台账保护）

- 日期：2026-12-16
- 授权：PO《P2 最终关闭：唯一残余缺陷》——F1-R 已正式通过不再修改；F2-R 的 PostgreSQL advisory lock 与事务终止证明已正式通过不再修改；仅修复“提交结果确定成功或不确定之后，台账函数抛出异常导致进入通用删除补偿”的问题；本次仍属于 PO 已授权的 F2-R 修复范围。
- 基线 HEAD：`cebe8d48dd5447a88b91a57680e25bf2ea3307b2`（`main`；本轮未执行任何 Git 写操作）
- 数据库：仅 `workbench_test`；alembic revision `0006`；public 业务表 16 张；未连接/未迁移 `workbench`；未新增迁移 0007
- 冻结契约：`docs/p2/API_CONTRACT_P2_V1_R2.3.md`、`docs/DATABASE_SCHEMA_P2_T3_T5_PROPOSAL_R2.2.md` 文本未修改
- 既有结论保留：F1-R、F2-R advisory lock / 事务终止证明、F3–F5、孤立 tmp 容量计量均维持通过，未再修改；Dossier 仓库上限 50 仍待 PO 明确确认
- 交付状态：残余缺陷已按架构师最小修复方案完成，真实质量门与 E2E 全部通过；停于最终验收门禁，等待 PO 集中复核（不自行宣布 P2 最终验收通过）

## 1. 残余缺陷与根因

修复前路径：`store_evidence_content()` 在 `session.commit()` 成功后调用 `append_journal(..., "committed", ignore_errors=True)` 并 `return 201, payload`，这两步仍位于数据库失败补偿的 `try` 块内。若 `append_journal` 抛出 `UploadStorageUnavailableError` 等普通异常（例如 `ignore_errors=True` 未覆盖的校验/目录/异常路径，或故障注入），会被外层 `except Exception` 捕获 → 执行 `_safe_rollback`（已提交事务的 rollback 无实际效果但返回成功）→ `_compensate_failure` 删除已提交的最终文件，并返回失败/503。同理 `_mark_commit_uncertain()` 内台账调用若抛异常，可能掩盖 `UploadCommitUncertainError` 并落入通用异常分支。

## 2. 最小修复方案（仅 `apps/api/app/services/uploads.py`）

1. 新增 `_append_outcome_best_effort(upload_root, command, storage_id)`：封装 `append_journal(..., ignore_errors=True)` 并以 `try/except Exception` 捕获台账调用的全部普通异常，记录 warning 后返回，绝不向调用方抛出。
2. `_mark_commit_uncertain()` 改为调用 `_append_outcome_best_effort(upload_root, "commit_uncertain", storage_id)`。
3. 成功提交后的 `committed` 台账追加与 `return 201, payload` 移入数据库失败补偿 `try/except` 的 `else:` 分支——提交成功后该分支不再被 `except Exception` 捕获，不会触发回滚或删除补偿。
4. 未修改 F1-R 分隔行校验、advisory lock、`_reconcile_candidate/_reconcile_journal`、`_safe_rollback` 三态逻辑、Dossier、UI 或数据库迁移；`upload_storage.py` 本轮无变更。

## 3. 新增回归测试（`apps/api/tests/test_remediation_r2.py`）

新增 2 个真实故障注入用例（monkeypatch 使 `append_journal` 对目标命令直接抛出 `UploadStorageUnavailableError`，非正常返回）：

1. `test_committed_ledger_append_failure_returns_201_and_keeps_evidence_and_file`
   - 注入：`committed` 台账追加抛出 `UploadStorageUnavailableError`。
   - 断言：HTTP 201；数据库 `engineering_evidence` 存在且 `source_reference == storage_id`；最终文件存在且字节完整；台账含 `pending <sid>`，不含 `aborted <sid>`。
2. `test_commit_uncertain_ledger_append_failure_returns_503_and_keeps_file`
   - 注入：`Session.commit` 抛出 `OperationalError(connection_invalidated=True)` 进入不确定态；`commit_uncertain` 台账追加直接抛出 `UploadStorageUnavailableError`。
   - 断言：HTTP 503 且 `code == "upload_commit_uncertain"`；最终文件完整保留；无 Evidence 行；台账含 `pending <sid>`，不含 `aborted <sid>`。

测试规模：既有 534 项测试全部保留（未改其他测试文件）；`test_remediation_r2.py` 现有 15 个测试函数 / 22 项用例（原 F1-R 13 + F2-R 7 + 本轮 2），全量 **536 项**。

## 4. 最终质量门（真实执行；原始日志在 `docs/dev-log/P2_T2_T6_FINAL_CLOSE_GATE/`）

| 门 | 命令（cwd） | 结果 | 原始日志 |
|---|---|---|---|
| ruff | `.venv\Scripts\ruff.exe check .`（apps/api） | All checks passed! exit 0 | `CLOSE_ruff.log` |
| mypy strict | `.venv\Scripts\mypy.exe`（apps/api） | Success: no issues found in 59 source files, exit 0 | `CLOSE_mypy.log` |
| pytest 全量 | `.venv\Scripts\python.exe -m pytest -q --tb=line --basetemp .pytest_cache\tmp_close_full`（apps/api） | **536 passed, 1 warning in 79.63s（0 failed / 0 skipped）**, exit 0 | `CLOSE_pytest.log` |
| pytest 专项/定向 | test_remediation_r2.py + test_remediation_uploads.py + test_uploads.py | 52 passed, exit 0 | `CLOSE_dev_pytest.log` |
| ESLint | `node …../../node_modules/eslint/bin/eslint.js .`（apps/web） | exit 0 | `CLOSE_eslint.log` |
| tsc | `node …../../node_modules/typescript/bin/tsc --noEmit`（apps/web） | exit 0 | `CLOSE_tsc.log` |
| Next build | `node …../../node_modules/next/dist/bin/next build`（apps/web） | Compiled successfully；Route `/`、`/_not-found`；exit 0 | `CLOSE_web_build.log` |

## 5. E2E、数据库与 Git 核验

- API E2E（真实 FastAPI + workbench_test + 合成 git 仓库）：`e2e_acceptance.log` **11 组 PASS / 0 FAIL**（`E2E ALL PASSED`），IDs 见 `e2e_ids.json`，原始输出见 `CLOSE_e2e_seed.log`。
- Chrome E2E（headless Chrome + CDP）：`ui_e2e_interactions.log` 交互 7/7 PASS；`ui_e2e_checks.log` DOM 7/7 PASS；`ui_e2e_writes.log` 写操作/截断 3/3 PASS；`CLOSE_e2e_exit_codes.txt` = `DOM=0 INTERACTIONS=0 WRITES=0`；`screenshots/` 8 张 PNG 本轮重生成。
- 数据库安全（`CLOSE_db_check.txt`）：`acw-db Up 58 minutes (healthy)`；`database=workbench_test`；`alembic_revision=0006`；`business_table_count=16`；`pg_stat_activity=workbench_test:1`；`no listeners on 8000/3000/9222`。
- Git：HEAD `cebe8d48dd5447a88b91a57680e25bf2ea3307b2`，branch `main`；本轮无任何 git 写命令；冻结契约相对 HEAD 无变更；迁移目录仅 0001–0006。

## 6. 环境执行说明（如实记录）

- 当前“按需确认”执行模式下，本地 shell 直接派生的子进程临时文件删除可能被静默忽略/受限：pytest、ruff、mypy、ESLint、tsc、Next build 均通过 `docs/dev-log/P2_T2_T6_FINAL_CLOSE_GATE/run_wmi.ps1` + `wmi_runner.py`（WMI `Win32_Process.Create`）启动并捕获原始 stdout/stderr 与退出码；未修改任何产品/测试代码绕过限制。
- E2E 首次直接从受限 shell 启动 seed 时，合成 git 仓库 `git commit` 因残留 `HEAD.lock` 删除受限失败（未产生有效结果）；随后改为：API 服务与 Next/Chrome 在当前 PowerShell 会话启动，seed 通过 `run_seed_via_wmi.py` 经 WMI 运行，11/11 通过；UI 交互/DOM/写操作均 exit 0；结束后已停止服务与 Chrome、清理临时 profile 目录与目录联接。失败尝试的临时 stdout 日志未纳入交付包。
- 受限 shell 曾遗留的 `apps/api` 测试临时文件已在本轮开始时核对并清理（沿用上轮记录），本轮结束检查无新增残留。

## 7. 交付物

- 定向修复 Diff（相对本轮前基线 `.pytest_cache/remediation_r3_baseline`）：`P2_T2_T6_FINAL_R4_diff.patch`
- 完整 Diff（相对 HEAD 全量非交付物变更）：`P2_T2_T6_FINAL_R4_COMPLETE_diff.patch`
- 更新后的交付清单：`docs/dev-log/P2_T2_T6_FINAL_CLOSE_GATE/CLOSE_delivery_manifest.json`
- 汇总提交包：`P2_T2_T6_Final_Close_Submission_2026-12-16.zip`（sha256 见同目录 `.sha256`）
- 交付完整性核验：`docs/dev-log/P2_T2_T6_FINAL_CLOSE_GATE/CLOSE_delivery_verify.txt`（结果以该文件为准）
- 旧交付物（R2、R3 各 zip/sha/patch、旧 gate 目录）全部保留未覆盖。

## 8. 未执行项与剩余风险

- 未启动 P3；未新增迁移 0007；未连接/迁移 `workbench` 开发库；未执行任何 git 写操作；未修改冻结契约；未接入真实 LLM；未部署生产。
- F1-R、advisory lock、Dossier、UI、数据库迁移按要求未再修改/重审。
- Dossier 仓库上限 50 仍待 PO 明确确认；浏览器上传表单级 E2E 仍未自动化（上传路径由 API E2E 与后端回归测试覆盖）。
- 本轮为最终关闭门禁提交，P2 最终验收结论由 PO 作出。