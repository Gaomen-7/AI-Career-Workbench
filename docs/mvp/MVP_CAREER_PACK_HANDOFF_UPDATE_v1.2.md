# MVP Career Pack 交接记录 v1.2（新会话入口）

- 最近更新：2026-12-21（本轮完成《P3_MVP_CAREER_PACK_EXECUTION_TASKBOOK_v1.0.md》MVP-CP-01～06；本文件接替 `docs/mvp/MVP_JD_CORE_HANDOFF_UPDATE_v1.1.md` 作为下一会话入口，历史 JD CORE 与 P3.1 交接状态、冻结文档保持有效）。
- 仓库：`D:\Project\AI Career Workbench`，分支 `main`；远端 `origin` = `https://github.com/Gaomen-7/AI-Career-Workbench.git`。
- 当前 HEAD / 远端 `origin/main`：写入本交接文档前的 HEAD 为 `63e690b998f13140b97f32381eb0cb176becd861`，已推送并与 `origin/main` 一致；本交接文档单独提交并推送后的完整 SHA 见最终交付消息与 `git ls-remote origin refs/heads/main`。
- 工作树：已跟踪文件无未提交改动；仍有既有未跟踪文件（历史 P2/P3 zip、patch、`.scratch/`、根 `.env`、`apps/web/.env.local`、`apps/api/pytest-of-admin/` 与随机 tmp 目录），均未暂存、未提交，后续不要盲目 `git add -A`。

## 本轮结论：MVP-CP 业务闭环 DONE，整体按任务书如实标 PARTIAL

- 任务书：`docs/mvp/P3_MVP_CAREER_PACK_EXECUTION_TASKBOOK_v1.0.md`
- 执行回执：`docs/mvp/MVP_CAREER_PACK_EXECUTION_RECEIPT_v1.0.md`
- 架构决策：`docs/mvp/ADR-MVP-002-career-pack-persistence-and-export.md`
- 最小用户指南：`docs/mvp/MVP_JD_CORE_USER_GUIDE_v1.0.md`（已补充迁移/seed、工作台启动、求职材料流程、合成示例、E2E 与 FAQ）
- **整体状态 PARTIAL 的原因**：业务闭环、真实浏览器双 E2E、迁移、Web 质量门与 Git 推送均通过；后端全量 pytest 仍余 3 个既有 `test_d05_evidence_recorder.py` 子进程探针在 Windows 下收集临时目录触发 `PermissionError: 'C:\Documents and Settings'`（环境级，非本轮 CP 代码回归）；`ruff check .` 因仓内历史未跟踪 `apps/api/pytest-of-admin/**` 报 72 errors。按任务书“所有必测与推送通过才标 DONE”不冒充全量验收。

## 本轮提交（从旧到新）

- `dd27c61847e8983df40aaf77194edb37f48ddd1e` `feat(mvp): generate traceable career pack drafts with persistence and export`（后端域/仓库/服务/API、迁移 0010、幂等/freshness/CORS、CP API/迁移测试与既有契约适配）
- `0e45c0f62f9c873ae11091f2aff6f70cabab96cc` `feat(mvp): add career pack workspace tab with editing, confirmation and export`（`CareerPackTab.tsx`、Gap/Workspace 串联、i18n、`lib/api`、`lib/workbench`）
- `f72f3adb33714c6ce16a961c994479bfa3c6a692` `test(mvp): add browser career pack workflow and synthetic evidence`（`e2e_career_pack.mjs`、14 张合成截图、4 份导出样本与 E2E/回归日志）
- `63e690b998f13140b97f32381eb0cb176becd861` `docs(mvp): record career pack delivery and usage`（任务书副本、ADR-MVP-002、用户指南、执行回执、质量门/CP-01/02 证据日志）
- 上一轮基线：`e5a6d8771163dec971a292b942f068447e9aa19d`（JD CORE 交接）；更早已有 JD CORE 提交 `85a68ad`、`22a0dc4`、`4771dd7`、`9f29fa2`。

## 已完成功能与关键契约

- **驱动数据**：只以已确认、当前服务端 owner 的 Gap Analysis 为权威输入；复用既有 Profile revision、JD analysis、Mapping set、Gap items/recommendations/证据快照及幂等/锁/owner 隔离/freshness 机制。
- **后端路由（前缀 `/api/v1`）**：
  - `POST /career-packs`（body `gap_analysis_id`；幂等键 `career_packs:create`）
  - `PATCH /career-packs/{pack_id}`（仅 draft 结构化编辑；幂等键 `career_packs.update:{id}`）
  - `POST /career-packs/{pack_id}/confirm`（幂等键 `career_packs.confirm:{id}`）
  - `GET /career-packs`（`gap_analysis_id` / `status` / `limit` / `offset`，owner 范围）
  - `GET /career-packs/{pack_id}?include_freshness=true`
  - `GET /career-packs/{pack_id}/export?format=markdown&source_mode=external|internal&include_evidence_notes=true|false`
- **错误码**：`gap_analysis_not_found/not_confirmed/superseded/stale`、`career_pack_not_found/not_confirmed/superseded/stale/integrity_error`、`invalid_state_transition`、`version_conflict`、`validation_error`。导出仅允许 confirmed + fresh；draft 409 `career_pack_not_confirmed`，superseded 409 `career_pack_superseded`，stale 409 `career_pack_stale`（`details.changed_inputs`）。
- **模板与内容**：版本 `mvp.career_pack.template.v1`、规则 `mvp-cp-rules-1.0`、快照 `mvp.career_pack_snapshot.v1`、区段 `mvp.career_pack_sections.v1`。4 区段 `resume_focus`/`jd_keywords`/`interview_prep`/`improvement_plan`（前缀 `rf/kw/ip/pl`），5 类 gap × 4 = 20 blocks；块种类 `existing_claim`(2)/`suggestion`(7)/`pending`(6)/`generic_example`(5)/`user_edited`；provenance ref types 含 `gap_analysis`、`gap_item`、`gap_recommendation`、`requirement`、`skill`、`profile_skill`、`profile_evidence`。用户编辑保留原始 `generated_content`/`origin_kind`/`provenance` 并标为 `user_edited`。
- **导出**：UTF-8 Markdown；默认 external 最小披露（不含 raw JD、证据全文、内部 UUID/owner），可选证据摘要（`> 证据原文（用户自述/材料摘录，未验证）：...`）；internal 内部预览含内部引用 ID 并标注勿外发；文件名 `career-pack-v{version}-{id8}.md`。`apps/api/app/main.py` CORS 暴露 `Content-Disposition` 修复跨源下载文件名缺少 `v1-`。
- **工作台入口**：第五个 Tab「求职材料」（`apps/web/src/components/CareerPackTab.tsx`）。从已确认 Gap 生成、四区段编辑、保存/确认/冲突处理、刷新恢复、已确认历史只读；上游 active Mapping 更新后若无 gap 选择，按当前画像/分析与 `updated_at` 倒序显示历史材料并自动加载最新只读版本，可跳转新 Gap 重新生成。
- **迁移**：`0010_mvp_career_pack`（`down_revision=0009`），仅新增 `career_packs` 表；5 个 FK 均 RESTRICT、唯一 `(gap_analysis_id, version)`、部分唯一索引 active draft/confirmed、普通索引；roundtrip 0009↔0010 通过。

## 启动与数据库现状

- 数据库容器 `acw-db`（PostgreSQL 17，127.0.0.1:5432）。
- **开发库 `workbench` 已安全前向迁移到 `0010_mvp_career_pack`**：32 张表，`skill_catalog` 21 条参考技能，`SeedCatalogService` seed 幂等（second run inserted=0）；未 reset/drop，未迁入测试数据。升级前未单独 dump（本地开发合成数据，迁移仅新增表），更严格环境可在迁移前 `pg_dump`。
- 启动参考命令（PowerShell，详见用户指南）：
  - API：`cd apps\api`，确认默认 `DATABASE_URL` 指向本地 `workbench`（不提交 `.env`），需要时升级 Alembic 到 head 并执行 `python scripts\seed_skill_catalog.py`，再 `python -m uvicorn app.main:app --host 127.0.0.1 --port 8000`。
  - Web：仓库根 `npm run dev:web` 或 `cd apps\web; npm run dev`，打开 `http://localhost:3000/`。
  - 健康检查：`/api/v1/health`、`/api/v1/health/db`。
- 自动化测试仍只使用 `workbench_test` guard；本轮从未放宽 guard，未用测试库冒充开发库。

## 验证现状（实测，证据均在 `docs/mvp/evidence/`）

- 新 Career Pack 真实浏览器 E2E（`apps/web/scripts/e2e_career_pack.mjs`）：**E2E_RESULT PASS，failures=0，254 PASS，41.1s**（`mvp_cp_e2e.log`、`mvp_cp_e2e_console.log`、`mvp_cp_e2e_api_trail.log`）。覆盖从空合成对象走 UI 建画像/JD/映射/Gap、生成 pack、编辑保存、确认、并发冲突、stale 恢复、导出字节校验与最小披露边界，产出 14 张 `cp_*.png` 合成截图与 `career-pack-v1-*.md` 样本。
- 旧 JD CORE E2E 回归：**E2E_RESULT PASS，failures=0，134 PASS，24.3s**（`mvp_cp_jd_core_e2e_regression.log`）；未覆盖提交历史截图/日志（已恢复 tracked 历史证据）。
- 后端定向回归：**154 passed**（`mvp_cp06_targeted_backend_suite.log`）；CP-03 新增 8 项（`test_mvp_cp_api.py` 6 + `test_mvp_cp_migration.py` 2）在定向与全量均通过；3 个既有契约适配测试 3 passed（`mvp_cp06_pytest_targeted_fixes.log`）。
- 后端全量 pytest（shim/work Python，`apps/api`）：**exit 1，783 passed, 3 failed, 1 warning in 202.58s**（`mvp_cp06_pytest_full.log`）。3 failed 均为 `tests/test_d05_evidence_recorder.py::test_hook_boundary_setup_fail_and_skip_teardown`、`::test_hook_boundary_db_to_offline_cross_node`、`::test_hook_boundary_same_session_multinode_append`：子进程 `pytest` 收集临时目录时报 `PermissionError: [WinError 5] 拒绝访问: 'C:\Documents and Settings'`，returncode 2 而非预期 0/1；环境级、非 CP 代码。原 `.venv` 曾通过这 3 项但会触发历史 13 个上传/git 删除环境失败；本轮正常 Python 已复核原 13 失败节点全部通过、原 4 个 symlink skip 不再触发（全量 0 skipped），未弱化原断言。
- 后端静态检查：`ruff check app tests` exit 0；`ruff check .` exit 1（Found 72 errors，全部在未跟踪 `apps/api/pytest-of-admin/**`，非源码）；`ruff check . --exclude pytest-of-admin` exit 0；`ruff format --check app` exit 0（110 files already formatted）；`mypy app` exit 0（Success: no issues found in 110 source files）。
- Web 质量门（cwd `apps/web`）：`check:i18n` exit 0（19 files, 0 violations）、`typecheck` exit 0、`lint` exit 0、`build` exit 0（Next.js 16.5.1，3/3 静态页）、`node --test scripts/check-i18n.test.mjs scripts/i18n-runtime.test.mjs` exit 0（18 pass / 0 fail）。
- 正常开发库 UI 冒烟：真实 Chrome 对 `workbench` 创建合成项目并刷新/API 重读一致，`DEV_UI_SMOKE PASS`（`mvp_cp02_dev_ui_smoke.log`）。

## 已知局限、风险与 PARTIAL 恢复条件

- 恢复 DONE 需：在正常 Windows 权限/CI 环境复跑 `pytest tests/test_d05_evidence_recorder.py -q` 使 3 个 recorder 探针通过，再重跑全量 pytest 达 0 failed；清理/排除未跟踪的 `apps/api/pytest-of-admin/**` 后复跑 `ruff check .` exit 0。两项均非 CP 功能失败，但当前不能宣称质量门全绿。
- `workbench` 升级前未单独备份（仅前向新增表、无破坏性操作）；生产化前补备份流程。
- 当前能力仍为本地 MVP 求职材料闭环，无 LLM key 也可用；不包含公网生产部署、可编辑简历结构、面试交互扩展、通用简历模板导出或自动投递；历史 P3.1 的独立审计缺口不因本轮而自动关闭。

## 下一步建议

1. **优先在干净 CI/正常权限环境收口质量门**：复跑 3 个 recorder 测试、清理测试临时目录后跑全量 pytest + `ruff check .`，将回执状态从 PARTIAL 更新为可验证的全绿结果。
2. **下一轮产品候选**：在 Career Pack 闭环稳定后扩展简历针对性优化（可编辑简历结构）、面试准备交互与通用导出格式；新功能继续复用既有版本/幂等/owner/freshness/快照契约，不虚构经历或数字。
3. 新会话开始先读 `AGENTS.md`、`docs/mvp/MVP_CAREER_PACK_EXECUTION_RECEIPT_v1.0.md`、`docs/mvp/ADR-MVP-002-career-pack-persistence-and-export.md`、`docs/mvp/MVP_JD_CORE_USER_GUIDE_v1.0.md` 与实际代码；先查 `git status --short --branch`、`git log -5 --oneline`、`git ls-remote origin refs/heads/main` 再继续。