# MVP Career Pack 执行回执 v1.0

- 任务书：`docs/mvp/P3_MVP_CAREER_PACK_EXECUTION_TASKBOOK_v1.0.md`（从 `D:\Download\P3_MVP_CAREER_PACK_EXECUTION_TASKBOOK_v1.0.md` 复制入仓）
- 执行环境：Windows 11 / PowerShell 7.6.4 / Node.js / Next.js 16.5.1 / Python 3.13.16 / PostgreSQL（本地 `workbench` 与 `workbench_test`）
- 分支：`main`，远端 `origin` = `https://github.com/Gaomen-7/AI-Career-Workbench.git`
- 上轮基线 HEAD：`e5a6d8771163dec971a292b942f068447e9aa19d`（`docs(mvp): update target dependency DAG status and Career Pack path`）
- fetch 时 `origin/main`：`55bc3ef3d9b6d32dcc4e9a6309b7964101495124`（本地 ahead 1，未分叉）
- 本轮代码最终 SHA（写入本回执前的代码/测试提交）：`f72f3adb33714c6ce16a961c994479bfa3c6a692`
- 最终整体状态：**PARTIAL** — 业务闭环、浏览器 E2E、迁移、构建与 Git 交付均通过；后端全量 pytest 仍余 3 个既有 `test_d05_evidence_recorder.py` 子进程探针环境失败，且 `ruff check .` 因仓内历史未跟踪 `apps/api/pytest-of-admin/**` 临时目录报 72 errors。两项均非本轮 CP 代码引入，按任务书“所有必测通过才标 DONE”如实标 PARTIAL，恢复条件见第 4 节。

---

## 1. 基线、最终状态、远端验证与工作树

| 项目 | 实际值 |
| --- | --- |
| 上轮基线 | `e5a6d8771163dec971a292b942f068447e9aa19d` |
| 起点 origin/main | `55bc3ef3d9b6d32dcc4e9a6309b7964101495124`（fetch 后仍为 baseline 祖先，可安全落地） |
| 本轮代码/测试提交 | `dd27c61847e8983df40aaf77194edb37f48ddd1e` → `0e45c0f62f9c873ae11091f2aff6f70cabab96cc` → `f72f3adb33714c6ce16a961c994479bfa3c6a692` |
| 文档提交（本回执等） | `docs(mvp): record career pack delivery and usage`（提交后 SHA 见最终交付消息与 `git log`） |
| 远端分支/实际 SHA | `refs/heads/main`；push 后以 `git ls-remote origin refs/heads/main` 结果为准，最终交付消息附实际 SHA |
| 工作树 | 仅保留仓库历史未跟踪文件（`.scratch`、历史 zip/patch、临时目录等），本轮源码、测试、文档、证据均已显式按路径提交；无敏感文件、无 `.env`、无真实个人材料、无临时服务日志提交 |

说明：仓内回执不写入文档提交自身 SHA，避免自引用；最终实际 push/远端 SHA 在交付消息中补充。

---

## 2. MVP-CP-01～06 状态、契约与入口

| 任务 | 状态 | 实际结果 |
| --- | --- | --- |
| MVP-CP-01 基线/旧失败复核 | 完成（范围内） | 已核对起点/远端/dirty state；旧 13 失败节点经正常 Python（shim venv + 真实文件系统）复测全部通过；旧 4 个 symlink/junction skip 在当前环境不再触发（全量 0 skipped）；未改弱原断言。当前全量另余 3 个既有 recorder 子进程探针环境失败，见第 3 节。 |
| MVP-CP-02 正常开发库启动 | 完成 | `workbench` 只读预检后向前迁移至 `0010_mvp_career_pack`，未 reset/drop；32 张表，21 条技能参考目录，seed 幂等（第二次 inserted=0）；真实浏览器对 `workbench` 创建合成项目并刷新/API 重读一致；`workbench_test` guard 未放松。 |
| MVP-CP-03 域模型/生成器/持久化 | 完成 | 新增单表 `career_packs`、确定性规则生成、幂等/锁/状态机、owner 隔离、freshness 动态派生、导出；新增 `test_mvp_cp_api.py` 6 项 + `test_mvp_cp_migration.py` 2 项测试，并适配 6 个既有契约测试。 |
| MVP-CP-04 中文工作台与编辑确认 | 完成 | 新增第五个 Tab「求职材料」：选择已确认 Gap 生成、四区段编辑、保存/确认/冲突处理、刷新恢复、已确认历史只读；无合法 Gap 时指向前置流程；上游映射更新后无 gap 选择时可按当前画像/分析过滤查看历史材料并自动加载最新只读版本。 |
| MVP-CP-05 Markdown 导出/freshness/恢复 | 完成 | UTF-8 `.md` 导出；默认 external 最小披露、可选证据摘要、internal 内部预览；支持预览与下载字节一致；草稿/过期/超版本按契约拒绝；上游变化传播 stale、展示 changed inputs，并可从新 Gap 重新生成。修复跨源下载读取 `Content-Disposition` 的 CORS 暴露头。 |
| MVP-CP-06 真实闭环/回归/交付 | PARTIAL | 新旧 E2E、Web 全部质量门、迁移往返、定向/全量回归、文档与 Git 提交推送完成；仅余第 4 节 3 个环境级 recorder 子进程测试与 `ruff check .` 历史临时目录例外。 |

### 实际数据契约、端点与迁移

- 路由前缀 `/api/v1`：
  - `POST /career-packs`（body `gap_analysis_id`，返回摘要；幂等键 `career_packs:create`）
  - `PATCH /career-packs/{pack_id}`（仅 draft 结构化编辑；幂等键 `career_packs.update:{id}`）
  - `POST /career-packs/{pack_id}/confirm`（幂等键 `career_packs.confirm:{id}`）
  - `GET /career-packs`（`gap_analysis_id` / `status` / `limit` / `offset`，owner 范围）
  - `GET /career-packs/{pack_id}?include_freshness=true`（内容、provenance、freshness）
  - `GET /career-packs/{pack_id}/export?format=markdown&source_mode=external|internal&include_evidence_notes=true|false`
- 错误码：`gap_analysis_not_found` / `not_confirmed` / `superseded` / `stale`，`career_pack_not_found` / `not_confirmed` / `superseded` / `stale` / `integrity_error`，`invalid_state_transition`，`version_conflict`，`validation_error`。导出仅允许 confirmed 且 fresh；draft 409 `career_pack_not_confirmed`，superseded 409 `career_pack_superseded`，stale 409 `career_pack_stale`（`details.changed_inputs`）。
- 模板/规则/快照版本：`mvp.career_pack.template.v1`、`mvp-cp-rules-1.0`、`mvp.career_pack_snapshot.v1`、`mvp.career_pack_sections.v1`。
- 内容结构：4 区段 `resume_focus`（简历定向建议，前缀 `rf`）、`jd_keywords`（JD 关键词与覆盖情况，`kw`）、`interview_prep`（面试准备，`ip`）、`improvement_plan`（技能与证据提升计划，`pl`）；`block_id` 如 `rf-001`。5 类 gap × 4 区段 = 20 blocks；块种类 `existing_claim`(2) / `suggestion`(7) / `pending`(6) / `generic_example`(5) / `user_edited`；provenance ref types：`gap_analysis`、`gap_item`、`gap_recommendation`、`requirement`、`skill`、`profile_skill`、`profile_evidence`。用户编辑保留 `generated_content` / `origin_kind` / `provenance`，块种类改为 `user_edited`。
- 迁移：`0010_mvp_career_pack`（`down_revision=0009`），仅新增 `career_packs`；5 个 FK 均 `RESTRICT`，唯一约束 `(gap_analysis_id, version)`，部分唯一索引 `uq_career_packs_active_draft` / `uq_career_packs_active_confirmed`，普通索引 `ix_career_packs_gap_created` / `ix_career_packs_status`；roundtrip 0009↔0010 通过。
- Markdown：首行 `# 求职材料包（Career Pack） v{n}`、`> 目标岗位：...`；external 模式带「外发版（最小披露）」与「证据原文：不包含/包含」标识，不输出内部 UUID/raw JD/证据全文；internal 模式带「内部预览（含内部引用 ID，请勿直接外发）」以及 `block_id=...`、`gap_analysis=...`、`profile_evidence=...` 引用；启用证据摘要时输出 `> 证据原文（用户自述/材料摘录，未验证）：...`；下载文件名 `career-pack-v{version}-{id8}.md`。
- 架构决策记录：`docs/mvp/ADR-MVP-002-career-pack-persistence-and-export.md`。

### 入口与使用步骤（普通用户）

```powershell
# 1. 进入 API，确认 .env / DATABASE_URL 指向本地 workbench（不要把 .env 提交）
cd 'D:\Project\AI Career Workbench\apps\api'
# 2. 若数据库尚未迁移到 0010：
#    使用项目既有 Alembic 命令升级到 head（例如 .\.venv\Scripts\alembic.exe upgrade head）
# 3. 初始化/幂等刷新技能参考目录：
python scripts\seed_skill_catalog.py
# 4. 启动 API（示例，按实际 Python 环境替换）
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# 5. 另开终端启动 Web
cd 'D:\Project\AI Career Workbench\apps\web'
npm run dev
```

浏览器打开 `http://localhost:3000`，在「岗位 / 画像 / 技能映射 / 差距分析 / 求职材料」中先确认至少一份 Gap Analysis，再进入「求职材料」生成、编辑、保存、确认并导出 Markdown。完整步骤与常见问题见 `docs/mvp/MVP_JD_CORE_USER_GUIDE_v1.0.md`。

说明：当前机器 `workbench` 已迁移至 0010 并完成 21 条技能 seed；本地 8000 端口的常态 API 已切回默认 `workbench`，Web 3000 运行中；测试曾临时使用 `workbench_test`，未将测试数据写入开发库。升级仅做新增表的前向迁移，未做破坏性操作，也未额外 dump（本地开发合成数据）。

---

## 3. CP-A01～A10 实测、命令与证据

### 验收矩阵实测

| ID | 实测结果 | 证据 |
| --- | --- | --- |
| CP-A01 | 旧 13 失败逐项复测通过；旧 4 skip 在正常文件系统不再跳过；当前全量另余 3 个 recorder 子进程失败（环境级，见第 4 节） | `docs/mvp/evidence/mvp_cp01_pytest_full_basepython.log`、`mvp_cp01_pytest_full_shim.log`、`mvp_cp06_pytest_full.log` |
| CP-A02 | `workbench` 0010 / 32 表 / 21 技能，seed 幂等；真实浏览器 UI 创建合成项目、清空表单、刷新后仍可见，API 重读一致；`workbench_test` guard 保持 | `mvp_cp02_upgrade_workbench.log`、`mvp_cp02_seed_skill_catalog.log`、`mvp_cp02_dev_ui_smoke.log` |
| CP-A03 | 已确认有效 Gap 生成 draft；不存在/draft/过期输入拒绝；幂等创建、并发创建/更新冲突、失败回滚由 API 与迁移测试覆盖 | `mvp_cp_e2e_api_trail.log`、`apps/api/tests/test_mvp_cp_api.py`、`test_mvp_cp_migration.py` |
| CP-A04 | 五类 gap（no_gap / skill_gap / evidence_gap / info_unknown / requirement_unresolved）映射断言；四区段 20 blocks；块种类分布 existing_claim 2 / suggestion 7 / pending 6 / generic_example 5；无事实来源项为待补充/建议/通用示例，无虚构数字、年限、认证或成果 | `mvp_cp_e2e.log`、`test_mvp_cp_api.py` |
| CP-A05 | 真实 Chrome 从新合成 Profile/JD 开始，经 UI 完成映射、确认 Gap、进入求职材料、编辑保存、刷新恢复、确认、历史只读；无需 UUID/JSON 或模型 key | `apps/web/scripts/e2e_career_pack.mjs`、`mvp_cp_e2e_console.log`、`cp_01.png`–`cp_16.png`（除 `cp_07`/`cp_08` 未产出，共 14 张） |
| CP-A06 | 跨 owner CP/Gap 404、忽略/拒绝伪造 owner；日志只记录请求/操作/资源 ID/状态/耗时，不打印正文 | `test_mvp_cp_api.py`、`mvp_cp_e2e_api_trail.log` |
| CP-A07 | 下载 `career-pack-v1-03c9c45a.md` 等 UTF-8 文件，验证下载字节与预期一致；默认 external 无 raw JD/证据全文/内部 UUID；internal 预览单独保存并不覆盖最终外发文件；草稿不可导出、过期/历史标识正确；跨源文件名通过 CORS `expose_headers=["X-Request-ID", "Content-Disposition"]` 修复 | `docs/mvp/evidence/career-pack-v1-03c9c45a.md`、`.external-with-notes.md`、`.internal-preview.md`、`career-pack-v1-e274da18.md`、`mvp_cp_e2e.log` |
| CP-A08 | 上游映射 v2 active 后 CP 动态派生 stale、旧快照内容保真、确认过期按契约拒绝并展示 changed inputs；UI 从新确认 Gap 重新生成新 pack，不覆写旧版 | `mvp_cp_e2e.log`、`mvp_cp_e2e_api_trail.log`、`cp_*.png` |
| CP-A09 | 空态、错误、重试、并发冲突、旧 JD CORE 主链无回归（新 E2E 254 PASS；旧 `e2e_jd_core.mjs` 回归 134 PASS） | `mvp_cp_e2e.log`、`mvp_cp_jd_core_e2e_regression.log`、`mvp_cp_e2e_console.log` |
| CP-A10 | 全量/定向后端测试、Web 质量门、迁移往返、真实浏览器双 E2E、文档与 Git 提交推送完成；但全量 pytest 余 3 个环境级 recorder 失败、`ruff check .` 因未跟踪临时目录失败，整体标 PARTIAL | 本节命令表、第 4 节恢复条件 |

### 旧 13 个失败节点复核（原日志保留，不改历史结论）

原 `.venv` 环境 13 个失败节点（文件/用例）：`test_git_import_integration.py::test_parent_chain_and_given_tree_not_head`；`test_git_security_remediation.py::test_nested_directory_tree_manifest`；`test_remediation_r2.py` 2 项（`test_reconcile_deletes_after_original_transaction_rolls_back`、`test_failed_rollback_keeps_final_as_uncertain_then_reconcile_recovers`）；`test_remediation_uploads.py` 5 项（`test_definite_commit_server_error_deletes_final_and_records_aborted`、`test_commit_session_error_before_send_is_definite`、`test_reconcile_is_deterministic_and_retries_orphan`、`test_reconcile_fails_closed_on_unreadable_active_reservation`、`test_orphan_temp_file_counts_against_quota`）；`test_uploads.py` 4 项（`test_reconcile_pending_no_db_row_deletes_and_records`、`test_reconcile_active_upload_protected_and_tmp_cleanup`、`test_reconcile_commit_uncertain_and_db_unreachable`、`test_definite_db_failure_deletes_final_and_records_aborted`）。
原 4 个 skip：symlink/junction 条件跳过的 `test_discover_api.py::test_symlink_directory_not_followed`、`test_project_domain.py::test_symlink_escape_rejected`、`test_uploads.py::test_upload_state_link_rejected`、`test_project_api.py::test_symlink_escape_rejected`。

复核方式：用基础 Python 3.13.16 创建正常 shim venv（指向既有 `.venv\Lib\site-packages` 与 API 路径），真实文件系统运行全量 pytest，不弱化断言、不加 xfail/skip。结果：原 13 失败全部不再失败，原 4 skip 不再触发（全量 0 skipped）；总计数与释放一致（旧 761 passed + 旧 13 failed + 旧 4 skip + 本轮 8 新测试 = 786；当前 783 passed + 3 failed = 786）。当前 3 个失败为 `tests/test_d05_evidence_recorder.py` 的子进程探针环境问题，不是旧 13 项。

### 最终命令、退出码、计数与日志

| 命令/检查 | 退出码 | 实测结果 | 日志/证据 |
| --- | --- | --- | --- |
| 后端全量 pytest（shim venv，cwd `apps/api`，任务书最终一次） | 1 | **3 failed, 783 passed, 1 warning in 202.58s**；失败均为 `test_d05_evidence_recorder.py::test_hook_boundary_setup_fail_and_skip_teardown`、`test_hook_boundary_db_to_offline_cross_node`、`test_hook_boundary_same_session_multinode_append`，子进程收集时报 `PermissionError: [WinError 5] 拒绝访问: 'C:\Documents and Settings'`（returncode 2 而非预期），环境级 | `docs/mvp/evidence/mvp_cp06_pytest_full.log` |
| 同上首次 run1（修复 3 个既有契约断言前） | 1 | 6 failed, 780 passed（3 recorder 环境 + 3 真实契约适配：metadata 未含 `career_packs`、lifecycle 禁止所有 `/export` 且 manifest 硬编码 0009、其复用测试） | `mvp_cp06_pytest_full_run1.log` |
| 定向后端回归（CP API/迁移 + 迁移链/约束/validators 等） | 0 | 154 passed, 1 warning in 24.27s | `mvp_cp06_targeted_backend_suite.log` |
| 上述 3 个契约适配定向测试 | 0 | 3 passed | `mvp_cp06_pytest_targeted_fixes.log` |
| `ruff check app tests` | 0 | All checks passed! | `mvp_cp06_ruff_check_app_tests.log` |
| `ruff check .` | 1 | Found 72 errors，全部来自未跟踪临时目录 `apps/api/pytest-of-admin/**`，非源码 | `mvp_cp06_ruff_check_dot.log` |
| `ruff check . --exclude pytest-of-admin` | 0 | All checks passed! | `mvp_cp06_ruff_check_dot_excluding_pytest_tmp.log` |
| `ruff format --check app` | 0 | 110 files already formatted | `mvp_cp06_ruff_format_check_app.log` |
| `mypy app` | 0 | Success: no issues found in 110 source files | `mvp_cp06_mypy_app.log` |
| Web `npm run check:i18n` | 0 | scanned 19 files, 0 violations | `mvp_cp06_web_check_i18n.log` |
| Web `npm run typecheck` | 0 | `tsc --noEmit` 通过 | `mvp_cp06_web_typecheck.log` |
| Web `npm run lint` | 0 | `eslint .` 通过 | `mvp_cp06_web_lint.log` |
| Web `npm run build` | 0 | Next.js 16.5.1 构建成功，3/3 静态页面 | `mvp_cp06_web_build.log` |
| Web Node 测试（`node --test scripts/check-i18n.test.mjs scripts/i18n-runtime.test.mjs`） | 0 | 18 tests / 18 pass / 0 fail | `mvp_cp06_web_node_tests.log` |
| 新 CP 真实浏览器 E2E（`node apps/web/scripts/e2e_career_pack.mjs`，`workbench_test` 重置并 seed 21 技能后） | 0 | **E2E_RESULT PASS failures=0，254 PASS，41.1s**；最终参与对象：profile `dafa3130-3985-4bc2-b998-2fa3b0613746`，job `2172435b-c288-438f-a93b-ac7415446ea6`，gapV1 `e1eac210-f71e-49ce-9f36-e20d9ecf5775`，gapV2 `8f01cc1b-3e6b-4b0a-8bba-36649dc8924a`，packV1 `03c9c45a-6da6-4510-8a7d-d1f05912da22`，packV2 `b2e48c51-db6d-43d1-a171-2b45cfe91672`，newPack `e274da18-c805-4c09-ba98-79678be56a00` | `docs/mvp/evidence/mvp_cp_e2e.log`、`mvp_cp_e2e_console.log`、`mvp_cp_e2e_api_trail.log` |
| 旧 JD CORE E2E 回归（`node apps/web/scripts/e2e_jd_core.mjs`） | 0 | **E2E_RESULT PASS failures=0，134 PASS，24.3s**；未覆盖提交历史截图/日志（已 `git restore` 还原 tracked 历史证据） | `docs/mvp/evidence/mvp_cp_jd_core_e2e_regression.log` |
| 迁移 0009↔0010 roundtrip 与约束测试 | 0 | `test_mvp_cp_migration.py` 2 项在定向/全量中通过；`workbench` 实际迁移至 0010 | `test_mvp_cp_migration.py`、`mvp_cp02_upgrade_workbench.log` |
| 正常开发库 dev UI 冒烟（headless Chrome CDP，真实 `workbench`） | 0 | `DEV_UI_SMOKE PASS`：UI 创建合成项目 `51a656eb…`，API 查到；清空表单后刷新仍显示 project-card 并可 API 重读 | `docs/mvp/evidence/mvp_cp02_dev_ui_smoke.log` |

未跑项：暂无本轮业务验收未跑项；真实验证未跑生产环境/公网部署（不在任务书范围）。另，`mvp_cp_test_api_server.log`、`mvp_cp_web_dev.log`、`mvp_cp_api_server.log` 为体积较大的临时服务日志，未提交。

### 本轮发现并修复的缺陷

1. 跨源下载读不到 `Content-Disposition`，前端 fallback 文件名缺少 `v1-` → `apps/api/app/main.py` CORS 增加 `expose_headers=["X-Request-ID", "Content-Disposition"]`，重跑下载文件名为 `career-pack-v1-{id8}.md`。
2. 上游 active Mapping 更新后，既有 `MappingTab` 清空 `gapAnalysisId`，Career Pack Tab 只显示空态，无法审阅旧 stale 材料 → `CareerPackTab.tsx` 无 gap 时按当前画像/分析与 `updated_at` 倒序展示历史材料、自动加载最新只读版本，新增 i18n `careerPack.allPacksTitle` / `allPacksHint` 与 `data-pack-id` / `data-gap-id`，并增加 `career-pack-goto-gap-button`。
3. 3 个既有测试契约需适配新表/新合法导出路由：`test_domain_validators.py` 元数据期望加入 `career_packs`；`test_p3_g07_lifecycle_drill.py` 与 `test_d05_g07_i01.py` 使用 `P3_HEAD_VERSION`（0010）并为 `n05` 显式白名单 `GET /api/v1/career-packs/{pack_id}/export`、断言 career-packs 路径无 delete；未删除既有路由要求。

---

## 4. 剩余问题、恢复条件、Git 与范围

### 剩余问题与恢复条件（PARTIAL 原因）

1. **后端全量 pytest 3 个环境级失败**：
   - 节点：`tests/test_d05_evidence_recorder.py::test_hook_boundary_setup_fail_and_skip_teardown`、`::test_hook_boundary_db_to_offline_cross_node`、`::test_hook_boundary_same_session_multinode_append`。
   - 现象：测试内启动子进程 `sys.executable -m pytest -q ... <tmp_path>`，在 shim/base Python 下子进程收集阶段报 `PermissionError: [WinError 5] 拒绝访问。: 'C:\\Documents and Settings'`，returncode=2，导致断言期望 returncode 0/1 失败。业务代码未参与。
   - 原因归因：Windows 环境下 pytest 对临时目录/根目录解析触发的环境级文件系统权限问题；既有 `.venv` 解释器曾使该 3 项通过，但该 `.venv` 会触发旧 13 项环境失败，无法同时满足全部。本轮未修改这 3 项断言，未用 skip/xfail 隐藏。
   - 恢复条件：在正常 Windows 权限环境/CI（或修复测试子进程 `cwd`/`PYTHONPATH`/临时根目录解析）复跑 `pytest tests/test_d05_evidence_recorder.py -q` 3 项通过，再跑全量 pytest 得 0 failed；届时可升级为 DONE。
2. **`ruff check .` 72 errors**：全部位于未跟踪临时目录 `apps/api/pytest-of-admin/**`，不是仓内源码；`ruff check app tests` 与排除该目录后的 `ruff check .` 均 exit 0。恢复条件：清理/排除该测试临时目录后复跑 `ruff check .` exit 0（不删除用户文件，本轮未处理未跟踪目录）。
3. **升级前未单独备份 `workbench`**：仅执行新增表的前向迁移、未 reset/drop；本库为本地开发合成数据。若需更严格生产流程，可在迁移前增加 `pg_dump` 备份步骤。

### Git 提交、推送与可用范围

- 已提交：
  1. `dd27c61847e8983df40aaf77194edb37f48ddd1e` `feat(mvp): generate traceable career pack drafts with persistence and export`
  2. `0e45c0f62f9c873ae11091f2aff6f70cabab96cc` `feat(mvp): add career pack workspace tab with editing, confirmation and export`
  3. `f72f3adb33714c6ce16a961c994479bfa3c6a692` `test(mvp): add browser career pack workflow and synthetic evidence`
  4. 本文档/ADR/指南/任务书/质量门日志提交：`docs(mvp): record career pack delivery and usage`（提交后由最终交付消息补充 SHA）
- 推送：最终执行 `git push -u origin "HEAD:refs/heads/main"`，并以 `git ls-remote origin refs/heads/main` 核对远端 SHA；实际结果见最终交付消息（本回执不伪造未发生结果）。不使用 force push、不 reset 用户文件。
- 可用范围：本地完整 MVP 求职材料闭环（生成/编辑/确认/导出/过期恢复），无 LLM key 可用；不包含公网生产部署、简历正文编辑器、面试交互扩展或自动化网上投递（任务书列为下一轮候选）。
- 下一开发目标（建议）：在前述材料闭环稳定后，优先扩展简历针对性优化（可编辑简历结构）、面试准备交互与通用导出格式；同时在全绿 CI 环境关闭上述 3 个 recorder 环境例外并复跑全量质量门。

### 相关文档与证据路径

- 任务书：`docs/mvp/P3_MVP_CAREER_PACK_EXECUTION_TASKBOOK_v1.0.md`
- ADR：`docs/mvp/ADR-MVP-002-career-pack-persistence-and-export.md`
- 用户指南：`docs/mvp/MVP_JD_CORE_USER_GUIDE_v1.0.md`
- E2E 脚本：`apps/web/scripts/e2e_career_pack.mjs`、`apps/web/scripts/e2e_jd_core.mjs`
- 合成导出：`docs/mvp/evidence/career-pack-v1-03c9c45a.md`（最终最小披露外发版）、`.external-with-notes.md`、`.internal-preview.md`、`career-pack-v1-e274da18.md`
- 截图：`docs/mvp/evidence/cp_01.png`、`cp_02.png`、`cp_03.png`、`cp_04.png`、`cp_05.png`、`cp_06.png`、`cp_09.png`–`cp_16.png`（14 张，全部为合成数据）
- 质量门与 E2E 日志：`docs/mvp/evidence/mvp_cp01_*.log`、`mvp_cp02_*.log`、`mvp_cp06_*.log`、`mvp_cp_e2e*.log`、`mvp_cp_jd_core_e2e_regression.log`