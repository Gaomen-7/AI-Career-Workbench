# MVP-JD-CORE 交接记录 v1.1（新会话入口）

- 最近更新：2026-12-21（本轮完成《P3_MVP_JD_CORE_EXECUTION_TASKBOOK_v1.0.md》MVP-JD-CORE-01～06；本文件接替 `DEEPSEEK_MVP_JD_CORE_HANDOFF_v1.0.md` 作为下一会话入口，历史 P3.1 交接状态与冻结文档保持不变，详见 `docs/p3/P3_1_HANDOFF_UPDATE_v5.0.md`）。
- 仓库：`D:\Project\AI Career Workbench`，分支 `main`；远端 `origin` = `https://github.com/Gaomen-7/AI-Career-Workbench.git`。
- 当前 HEAD / 远端 `origin/main`：以本轮交接文档提交后的最终推送为准（提交前 HEAD 为 `9f29fa222823919e41c314032f8618a591e76941`，已与远端一致；本文件单独提交后的完整 SHA 见最终交付消息与 `git ls-remote origin refs/heads/main`）。
- 工作树：已跟踪文件无未提交改动；仍有既有未跟踪文件（历史 P2/P3 zip、patch、`.scratch/`、根 `.env`、`apps/web/.env.local`、`apps/api/pytest-of-admin/` 与随机 tmp 目录），均未暂存、未提交，后续不要盲目 `git add -A`。

## 本轮结论：MVP-JD-CORE DONE（本地 MVP 主链闭环已交付并 push）

- 任务书：`docs/mvp/P3_MVP_JD_CORE_EXECUTION_TASKBOOK_v1.0.md`；执行回执：`docs/mvp/MVP_JD_CORE_EXECUTION_RECEIPT_v1.0.md`；最小用户说明：`docs/mvp/MVP_JD_CORE_USER_GUIDE_v1.0.md`。
- 架构决策：`docs/adr/ADR-MVP-001-manual-jd-core-slice.md`（人工结构化 JD 要求，无 LLM、不抓取链接、不改 DB schema）。
- 本轮提交（从旧到新）：
  - `85a68ad1b63307763c8dd4356e06e9ef6a28418e` feat(mvp): add jobs, JD revisions and manual analysis API（后端 JD 纵切片 + `apps/api/tests/test_mvp_jd_core_api.py`）
  - `22a0dc4f80e72f20b0600bb3cfc729951d7cffed` feat(mvp): complete profile, JD, mapping and gap analysis UI（Profile/Job/Mapping/Gap 四个 Tab、`lib/workbench.ts` 选择状态、i18n）
  - `4771dd7bdfd1d69e8d17a1e66b2ecb03e76a3016` test(mvp): add browser JD core E2E and update P3 route matrix（`apps/web/scripts/e2e_jd_core.mjs`、`test_d05_g04.py` n09 矩阵兼容 MVP confirm 路由）
  - `9f29fa222823919e41c314032f8618a591e76941` docs(mvp): record JD core execution receipt and evidence（回执、使用说明、`docs/mvp/evidence/` 日志与 8 张合成截图）
  - 早期基线：`3b18c9d`（v1.5 checkpoint）→ `a3b90ba`（MVP 基线与 AGENTS/ADR）→ `85a68ad`（后端）。

## 启动与入口

- 数据库容器 `acw-db`（PostgreSQL 17，127.0.0.1:5432）；详细步骤见 `docs/mvp/MVP_JD_CORE_USER_GUIDE_v1.0.md`。
- API：`cd apps\api; .\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000`（健康检查 `/api/v1/health`、`/api/v1/health/db`）。
- Web：仓库根 `npm run dev:web`，浏览器入口 `http://127.0.0.1:3000/`；使用「岗位 / 画像 / 技能映射 / 差距分析」Tab，主链不依赖项目选择器。
- **数据库现状**：开发库 `workbench` 仍停留在旧迁移（17 张表、缺 `skill_catalog` 等，alembic 0002，`migrations/t1_6b_upgrade_head.py` 有 guard 不允许再次迁移开发库）。本轮真实 API/浏览器验收使用以 `TEST_DATABASE_URL` 覆盖 `DATABASE_URL` 启动的本地测试库实例（`workbench_test`，31 张表 + 种子技能目录）。后续若要用默认开发库演示，需先按受控迁移流程升级 `workbench`。

## 已完成功能与关键文件

- **02 Profile**：`apps/web/src/components/ProfileTab.tsx` 可视化画像编辑器（画像列表/创建、草稿修订、技能搜索选择、理论/实践 0–4 且 null≠0、用户自述证据 note/support_role、确认、刷新回读、保留既有子表/高级 JSON 折叠）。
- **03 JD 输入与分析确认**：后端 `apps/api/app/api/jobs.py`、`app/api/jd_analyses.py`、`app/services/jobs.py`、`app/domain/jd/http_schemas.py`、`app/repositories/idempotency.py`、`app/main.py`；前端 `apps/web/src/components/JobTab.tsx`。
  - 实际路由（前缀 `/api/v1`）：`POST/GET /jobs`、`GET /jobs/{job_id}`；`POST/GET /jobs/{job_id}/revisions`、`GET /job-revisions/{revision_id}`；`POST/GET /job-revisions/{revision_id}/analyses`、`GET /jd-analyses/{analysis_id}`、`POST /jd-analyses/{analysis_id}/confirm`。
  - 契约点：`category` 使用合法枚举；写请求 `Idempotency-Key`；确认路由位于既有 `/jd-analyses` 前缀，`test_d05_g04.py` 的 P3 冻结 13 条写路由矩阵显式排除并单独断言其存在。
- **04 技能映射审核**：`apps/web/src/components/MappingTab.tsx`（从已确认分析 generate、needs_review 行人工 select/搜索指定、保留未映射、未清空阻断确认、`expected_updated_at` 冲突处理、active 确认）；`unmapped` 行 reject 返回 `409 invalid_state_transition`，UI 不给其错误动作。
- **05 Gap Analysis**：`apps/web/src/components/GapTab.tsx`（五类分组、要求/技能/理论实践对比/证据两轴/限制原因/四条建议、确认、刷新回读、`freshness=false` 中文过期提示与「重新生成」、折叠 JSON）；`409 analysis_input_stale` 且 `changed_inputs=["mapping_version"]`。
- **06 串联与防护**：`Workspace.tsx` 贯通四个 Tab 与共享选择；`ProfileTab/JobTab/MappingTab/GapTab` 均用 `useRef` 同步在途锁修复「快速连点创建两个画像」缺陷。

## 验证现状（实测）

- 真实浏览器 E2E（`node apps\web\scripts\e2e_jd_core.mjs`，需 Web :3000 + 指向 `workbench_test` 的 API :8000 + Chrome CDP 9222 有 page target）：**134 PASS / 0 FAIL**，28.4s；日志 `docs/mvp/evidence/mvp_jd_core_e2e.log`、`mvp_jd_core_e2e_api_trail.log`；截图 `docs/mvp/evidence/01_profile_confirmed.png`～`08_gap_regenerated.png`。覆盖 A01/A02/A04/A06/A07/A09/A10，含合成五类结论各 1、建议 4、映射替换后 Gap 过期与重新生成、双击只产生 1 个版本。
- API 全量 pytest：**761 passed, 13 failed, 4 skipped, 1 warning**（240.49s，exit 1；日志 `docs/mvp/evidence/mvp_jd_core_pytest.log`）。13 个失败均为本机环境级问题（venv Python 的 `os.remove()/Path.unlink()` 返回成功但同进程内文件仍存在，导致上传回收/git 临时文件清理断言失败：`test_uploads.py` 4、`test_remediation_uploads.py` 5、`test_remediation_r2.py` 2、`test_git_import_integration.py::test_parent_chain_and_given_tree_not_head`、`test_git_security_remediation.py::test_nested_directory_tree_manifest`），非本轮代码回归，需在正常文件系统/CI 复核。
- 本轮修复的真实回归：`test_d05_g04.py::test_d05_g04_n09_a12_unique_exception_matrix` 因 MVP confirm 路由枚举 14 条失败 → 排除并单独断言，已通过。A03/A05/A08 由 `test_mvp_jd_core_api.py` 与既有 `test_p3_profiles_api.py` / `test_p3_skills_api.py` / `test_p3_gap_api.py` 回归覆盖。
- 静态与 Web 质量门全绿（exit 0）：`ruff check app tests`、`ruff check .`、`ruff format --check app`、`mypy app`（100 files）；`npm run gen:i18n`、`check:i18n`（18 files 0 violations）、`typecheck`、`lint`、`build`（3/3 静态页）；`node --test` 18 pass。

## 已知局限与风险

- JD 要求为人工结构化整理（原文切段便捷引用），未接 LLM 抽取/改写、不抓取链接；无 Career Pack、简历要点、面试准备材料生成与 Markdown 导出。
- 本地开发库 `workbench` 未迁移最新 schema；演示/验收暂用 `workbench_test` API 实例。
- 13 个历史上传/git 测试在本机环境失败，按已知风险保留；E2E 28.4s 为自动化合成数据用时，不是真人 10 分钟目标实测。
- 历史 P3.1 的 N01/B01/B02 与证据缺口仍按冻结文档独立存在；本轮不宣称 P3.1 全量验收通过，也不将本地 MVP 等同于公网生产可用。

## 下一步（任务书 §8）

1. **首选：Career Pack 纵切片**——从已确认的 Profile revision、confirmed JD analysis、active mapping、confirmed Gap 快照生成可编辑、事实有来源的求职材料（针对性简历要点、面试准备、Markdown 导出），复用现有冻结状态/幂等/快照/owner 隔离契约，不虚构经历或证据。
2. 在正常文件系统环境/CI 复核 13 个历史测试；按受控迁移流程升级本地开发库 `workbench`。
3. 新会话开始先读 `AGENTS.md`、`docs/mvp/MVP_JD_CORE_EXECUTION_RECEIPT_v1.0.md`、`MVP_JD_CORE_USER_GUIDE_v1.0.md`、`ADR-MVP-001` 与实际代码，确认 `git status --short --branch` 与 `git log -5 --oneline` 后再继续。