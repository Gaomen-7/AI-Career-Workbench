# MVP Application Ready 执行回执 v1.0（AR-01 ~ AR-06）

- 任务书：`docs/mvp/P3_MVP_APPLICATION_READY_EXECUTION_TASKBOOK_v1.0.md`（v1.0）
- 执行环境：Windows 本地；Python 3.13.16（`apps/api/.venv`）；PostgreSQL 容器 `acw-db`；Chrome 159（CDP :9222）；Web Next.js dev :3000；API 仅 127.0.0.1:8000
- 基线：`main` @ `582052d`（origin/main 同 `582052d`）；工作树原有大量未跟踪历史交付文件（P2/P3 zip/patch、`.scratch/`、`docs/dev-log/` 等），全程未删除、未 `git add -A`
- 本轮代码提交（文档提交前）：`2339bad`（AR-01）→ `3e28b9b`（AR-02）→ `a00879f`（AR-05 后端）→ `2b5b80f`（AR-03/04/05 UI）→ `7318f04`（AR-06 类型/格式化/契约测试对齐）
- 文档提交与 push 远端 SHA：见本次最终回复（仓内回执避免自引用）

## 1. 任务状态（01 ~ 06）

| 任务 | 状态 | 摘要 |
|---|---|---|
| AR-01 | DONE | `apps/api/conftest.py` 把 pytest 临时根收容到 `.pytest-tmp/run-<uuid>/`（gitignored）；`.gitignore` 加 `.pytest-tmp/`；`test_d05_evidence_recorder.py::_probe_run` 隔离 rootdir/confcutdir。recorder 3 个旧失败节点修复（`test_d05_evidence_recorder.py` 15 passed）。 |
| AR-02 | DONE | 新增 `app/domain/resume/*`、`repositories/resumes.py`、`services/resumes.py`、`api/resumes.py`、迁移 `0011_mvp_resume`；复用 CP 的 `validated_pack_parts` / `compute_pack_freshness`；新增测试 `test_mvp_resume_api.py`(3) + `test_mvp_resume_migration.py`(2)。 |
| AR-03 | DONE | `ResumeTab.tsx`：生成/素材选择/编辑/本人自述/外部预览/保存/刷新恢复/只读确认/冲突重载/未保存离开提示；`CareerPackTab` 增加边界提示与「制作定向简历」入口；i18n 中文全覆盖（AST checker 0 违规）。 |
| AR-04 | DONE | 服务端 `export?format=markdown`（UTF-8、`resume-v{version}-{id8}.md`）与 `print` DTO；独立无导航 `/resume-print` 页面（A4 `@page`、聚焦复查 freshness）；真实 Chrome `Page.printToPDF` 生成 2 页 A4 PDF 并用 pypdf 校验中文文本完整。 |
| AR-05 | DONE | 新增 `app/domain/interview/*`、`repositories/interview_practices.py`、`services/interview_practices.py`、`api/interview_practices.py`、迁移 `0012_mvp_interview_practice`；CP 确认页嵌入 `InterviewPracticePanel.tsx`；测试 `test_mvp_interview_api.py`(2) + `test_mvp_interview_migration.py`(2)。 |
| AR-06 | DONE | 新增 `apps/web/scripts/e2e_application_ready.mjs`（真实浏览器全链路 269 检查全 PASS，含 .md 下载/PDF/面试/上游 stale）；旧 `e2e_jd_core.mjs`、`e2e_career_pack.mjs` 回归 PASS；全量 pytest/ruff/mypy/web 门；开发库备份后受控前向迁移 0012；文档、ADR、回执、commit/push。 |

## 2. 验收矩阵（AR-A01 ~ AR-A10）

| ID | 结果 | 证据 |
|---|---|---|
| AR-A01 | PASS（有环境遗留项，见 §5） | `mvp_ar_targeted_suite.log`（recorder+新套件 25 passed）；`mvp_ar_pytest_full.log`；`mvp_ar_ruff_*.log` |
| AR-A02 | PASS | `test_mvp_resume_api.py`（owner/来源校验、幂等、合法状态、回滚、防伪造 source refs、freshness）；E2E `PASS` 候选来源/保存/确认/409 拒绝修改与重复确认 |
| AR-A03 | PASS | 五类 gap 场景：仅 no_gap 已声明技能（Python）为候选；PG/FastAPI/Redis/ZXQ 四项 blocked 无选入按钮；编辑过的 CP block 标 `user_edited_unverified`；本人自述技能/项目 `user_declared=true` 与来源分离 |
| AR-A04 | PASS | E2E `ar_02/03/04` 截图：创建/筛选/编辑/服务端保存/刷新恢复/确认只读/未保存禁用确认/冲突与版本测试（API 测试）；空态与加载态渲染 |
| AR-A05 | PASS | E2E：真实浏览器下载 `resume-v1-d4769cb5.md` 字节 == 预览 == API 导出（UTF-8），`Content-Disposition: attachment; filename="resume-v1-d4769cb5.md"`；Markdown 排除 blocked/未选材料/内部 id/UUID/JD 原文/诊断/面试内容 |
| AR-A06 | PASS | `ar_resume_A4.pdf`（147,379 bytes，2 页，MediaBox 594.96×841.92）；DOM 无导航/无横向溢出/长多段经历无截断；pypdf 提取中文姓名/公司/第六段/教育/Python/Pandas 均在，PostgreSQL/FastAPI/Redis/ZXQ/能力差距/画像声明/面试/定向简历均不在；`ar_05_print_view.png` |
| AR-A07 | PASS | API 测试覆盖 stale confirm/export 与 supersede；E2E 真实上游画像 v2 确认后：旧简历显示 stale、隐藏导出/确认、保留 v1 快照、export/print 均 409、打印页显示错误不渲染内容（`ar_08_resume_stale.png`） |
| AR-A08 | PASS | E2E：空白回答被拒且未落库；保存 STAR/自由/笔记+状态 practiced→needs_improvement；刷新重开显示正确；localStorage 无私人原文；回答不出现在简历 Markdown；API 测试覆盖另一 owner 不可访问（404）与 stale 历史只读 |
| AR-A09 | PASS | `mvp_ar_e2e.log`（269 PASS / 0 FAIL，44.1s，全新建合成对象仅经 UI + API 验证/定位 id，无 SQL 预置、无手填 UUID）；`mvp_ar_regression_jd_core.log`（PASS）、`mvp_ar_regression_career_pack.log`（254 PASS） |
| AR-A10 | PASS（历史环境失败项见 §5） | 见 §3/§4；开发库已备份：`D:\Project\_acw_backups\workbench_20261221_pre_0012.dump`（gzip custom，未入仓）；`mvp_ar_upgrade_workbench.py` 将 `workbench` 0010→0012（34 表含 alembic_version），再次运行只读返回 `ALREADY COMPLETE` |

## 3. 新增 / 复用契约

- 新增迁移：`0011_mvp_resume`（`resumes` 表 + 索引/约束）、`0012_mvp_interview_practice`（`interview_practices` 表，`UNIQUE(career_pack_id, question_key)`）。
- Resume API：`POST /api/v1/resumes`（`Idempotency-Key`，op `resumes:create`）、`PATCH /api/v1/resumes/{resume_id}`（draft only，`expected_updated_at`）、`POST /api/v1/resumes/{resume_id}/confirm`、`GET /api/v1/resumes`、`GET /api/v1/resumes/{resume_id}`、`GET /api/v1/resumes/{resume_id}/export?format=markdown`、`GET /api/v1/resumes/{resume_id}/print`。
- Interview API：`POST /api/v1/interview-practices`、`PATCH /api/v1/interview-practices/{practice_id}`、`GET /api/v1/interview-practices`、`GET /api/v1/interview-practices/{practice_id}`。
- 新错误码（中文消息已入 i18n）：`resume_not_found`、`resume_not_confirmed`、`resume_superseded`、`resume_stale`、`resume_integrity_error`、`practice_not_found`、`practice_already_exists`、`practice_integrity_error`。
- 复用：CP 快照/freshness 计算（`services/career_packs.py` 公开包装）、owner 作用域、幂等记录、`run_in_transaction`、统一错误体、`Idempotency-Key` 约定。
- 决策详见 `docs/mvp/ADR-MVP-003-targeted-resume-and-interview-practice.md`。

## 4. 命令、退出码与实际计数

| 命令（目录） | exit | 结果 |
|---|---:|---|
| `.venv\Scripts\python.exe -m pytest -q`（apps/api） | 1 | 778 passed, 13 failed, 4 skipped, 4 warnings（266.92s） |
| `.venv\Scripts\python.exe -m pytest -q tests/test_d05_evidence_recorder.py tests/test_mvp_resume_api.py tests/test_mvp_resume_migration.py tests/test_mvp_interview_api.py tests/test_mvp_interview_migration.py tests/test_migration_0003.py::test_standalone_alembic_metadata_registration` | 0 | 25 passed（recorder 15 + resume 5 + interview 4 + standalone metadata 1） |
| `.venv\Scripts\ruff.exe check app tests` | 0 | All checks passed |
| `.venv\Scripts\ruff.exe check .` | 0 | All checks passed |
| `.venv\Scripts\ruff.exe format --check app` | 0 | 125 files already formatted |
| `.venv\Scripts\python.exe -m mypy app` | 0 | Success: no issues found in 125 source files（本轮修复 `services/resumes.py` 5 处后可用；AR-01 记录的本机 sqlite metadata 报错未复现） |
| `npm run check:i18n`（apps/web） | 0 | 0 violations（先前 29 违规已修：本地 helper 改为组件、删除空消息、补 range 文案） |
| `npm run typecheck` | 0 | 通过 |
| `npm run lint` | 0 | 通过 |
| `npm run build` | 0 | Compiled successfully；`/resume-print` 静态路由生成 |
| `node scripts/e2e_jd_core.mjs` | 0 | `E2E_RESULT PASS failures=0` |
| `node scripts/e2e_career_pack.mjs` | 0 | `E2E_PASS_COUNT 254`，`E2E_RESULT PASS failures=0` |
| `node scripts/e2e_application_ready.mjs` | 0 | `E2E_PASS_COUNT 269`，`E2E_RESULT PASS failures=0`（44.1s；PDF 2 页 A4） |
| `.venv\Scripts\python.exe migrations\mvp_ar_upgrade_workbench.py` | 0 | workbench 0010→0012；复跑 `ALREADY COMPLETE` |
| pypdf 提取 `ar_resume_A4.pdf`（一次性校验，pypdf wheel 位于仓外 `D:\Project\_acw_backups\pypdf.whl`，未加入项目依赖） | 0 | pages=2；中文内容齐全；禁止词均缺失 |

- 说明：`apps/web` 无独立 Node 单元测试脚本，`npm run check:i18n` 为仓库内既有 Node 校验入口；API 使用 venv 正常解释器，PATH 上的 sandbox python 问题不再需要绕过。

## 5. 遗留失败、风险与恢复条件

1. **全量 pytest 13 failed（历史环境项，非本轮代码回归）**：均为依赖 Windows 文件删除语义的上传清理/git 快照删除类测试（`test_uploads.py` 4、`test_remediation_uploads.py` 5、`test_remediation_r2.py` 2、`test_git_import_integration.py` 1、`test_git_security_remediation.py` 1）。与 AR-01 基线 14 fail 同类（本轮其中 `test_discover_api.py::test_read_only_no_repository_mutation` 通过，故 13）。恢复条件：在允许真实 `os.unlink` 的普通 Windows 用户环境运行这些测试；本轮未降低任何断言。
2. **4 skipped**：为既有环境门控跳过项，保持基线不变。
3. **已下载文件不可撤回**：打印页仅保证生成/重开时校验 freshness；已主动保存到磁盘的 Markdown/PDF 不承诺撤回（ADR-MVP-003）。
4. **E2E 对工作簿的写入**：新/旧 E2E 均在 `workbench_test` 上创建新合成对象；开发库 `workbench` 只做备份后的前向迁移，未执行破坏性测试。
5. **未跟踪历史文件**：仓库根历史 zip/patch、`.scratch/`、`docs/dev-log/` 保持原样未提交；本轮证据仅新增 `docs/mvp/evidence/` 下 `ar_*` / `mvp_ar_*` / `resume-v1-d4769cb5.md`。

## 6. 证据文件（均位于 `docs/mvp/evidence/`）

- 浏览器截图：`ar_01_cp_confirmed_make_resume.png`、`ar_02_resume_editing.png`、`ar_03_resume_reloaded.png`、`ar_04_resume_confirmed.png`、`ar_05_print_view.png`、`ar_06_interview_questions.png`、`ar_07_interview_saved.png`、`ar_08_resume_stale.png`
- 合成导出物：`resume-v1-d4769cb5.md`、`ar_resume_A4.pdf`
- 日志：`mvp_ar_e2e.log`、`mvp_ar_e2e_api_trail.log`、`mvp_ar_regression_jd_core.log`、`mvp_ar_regression_career_pack.log`、`mvp_ar_targeted_suite.log`、`mvp_ar_pytest_full.log`、`mvp_ar_ruff_check_app_tests.log`、`mvp_ar_ruff_check_dot.log`、`mvp_ar_ruff_format_app.log`、`mvp_ar_mypy_app.log`、`mvp_ar_web_check_i18n.log`、`mvp_ar_web_typecheck.log`、`mvp_ar_web_lint.log`、`mvp_ar_web_build.log`
- 可重放脚本：`apps/web/scripts/e2e_application_ready.mjs`（前置：API 指向 `workbench_test`、Web :3000、Chrome --remote-debugging-port=9222）
- 文档：`docs/mvp/MVP_APPLICATION_READY_USER_GUIDE_v1.0.md`、`docs/mvp/ADR-MVP-003-targeted-resume-and-interview-practice.md`

## 7. 本轮 commit 列表（实际）

```
2339bad test(mvp): contain pytest temp root inside project to avoid Windows junction scan
3e28b9b feat(mvp): add traceable targeted resume domain, persistence and API (AR-02)
a00879f feat(mvp): persist private interview practice records (AR-05 backend)
2b5b80f feat(mvp): add resume editor, print view and interview practice UI (AR-03/AR-04/AR-05)
7318f04 fix(mvp): align resume/interview typing, formatting and schema contract tests (AR-06)
<docs commit> docs(mvp): record application ready delivery (AR-06)
```

## 8. 下一开发目标

- 在正常桌面环境复跑 13 项历史上传/删除类测试并收口或记录永久环境说明。
- 如需投递工作流：仅基于用户主动操作的导出/打印，不引入自动投递；继续补齐画像/技能录入体验与必要文档格式。
- 已知体验小项：`ResumeTab.tsx` 中 `busy` 联合类型保留未使用的 `"print"` 分支（无害）；后续可随 UI 细调清理。