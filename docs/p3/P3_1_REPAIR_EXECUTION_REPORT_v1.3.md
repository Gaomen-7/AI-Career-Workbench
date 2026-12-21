# P3.1 最终验收执行报告 v1.3

- 生成时间：2026-12-21（Asia/Shanghai）
- 依据：`D:/Download/P3_1_FINAL_ACCEPTANCE_TASKBOOK_v1.0.md`（15,545 bytes，SHA-256 `e49f34fdeaa31cea3204c17c14e29c906829d96bc8735c1df458d73345c88fdb`）§6 阶段 E（第 70–83 行）及 §8。
- 审阅参考提交：`5918e2886bb240ed3030ebeb11a0f74815e4b5e7`；执行起点完整 SHA：`fc9658be543a212922c4d563d5cc201a580f8dd5`（main）；本轮未做 git 写操作，HEAD 仍 `fc9658b`。
- 前置：阶段 A/B/C 见 `docs/p3/P3_1_HANDOFF_UPDATE_v2.7.md` §7；阶段 D 见 `P3_1_HANDOFF_UPDATE_v2.8.md` §8。本文件只报告阶段 E 及最终验收候选汇总。
- 本轮新增：`docs/p3/P3_1_REPAIR_EXECUTION_REPORT_v1.3.md`（本文件）、`P3_1_IMPLEMENTATION_STATUS_v6.0.md`、`P3_1_D05_EXECUTION_RECEIPT_v1.1.md`、`P3_1_HANDOFF_UPDATE_v2.9.md`；证据 `docs/p3/evidence/P3_1_v1.3/phaseE_*`。

## 1. 总体结论

- 阶段 E（最终回归及验收候选）完成：最终同一代码身份下全量回归 760 passed / 0 failed / 0 skipped（2 warnings，已分析），前后端与 i18n 质量门全部 exit 0，Web 真实 E2E 主流程与空 owner 流程复跑通过。
- D05 137 项终态不变：**PASS 135 / FAIL 0 / BLOCKED 2 / NOT RUN 0**（B01/B02 按已批准排除保持 BLOCKED）。
- 上游独立验收（不累加）：D01 63 + D02 69 + D03 94 + D04 53 = **185 / 185 PASS**（FAIL 0 / BLOCKED 0 / NOT RUN 0）。
- 不宣布 P3.1 验收通过；仅提交验收候选供 Architecture Owner 与 PO 另行审阅；不改变 Design Freeze、M4 或生产发布授权。

## 2. 阶段 E 最终回归检查表

| 检查 | 命令 | 实测结果 | exit | 证据（docs/p3/evidence/P3_1_v1.3/） |
|---|---|---|---:|---|
| 全量 API pytest | `cd apps/api && .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider --basetemp=.../bt_phaseE_full tests` | 760 passed, 2 warnings, 160.33s (0:02:40) | 0 | phaseE_full_pytest.txt |
| ruff check app tests | `cd apps/api && .venv/Scripts/ruff.exe check app tests` | All checks passed! | 0 | phaseE_quality_gate.txt |
| ruff check . | `cd apps/api && .venv/Scripts/ruff.exe check .` | All checks passed! | 0 | phaseE_quality_gate.txt |
| ruff format --check app | `cd apps/api && .venv/Scripts/ruff.exe format --check app` | 96 files already formatted | 0 | phaseE_quality_gate.txt |
| mypy app | `cd apps/api && .venv/Scripts/mypy.exe app` | Success: no issues found in 96 source files | 0 | phaseE_quality_gate.txt |
| gen:i18n | `npm run gen:i18n --workspace apps/web` | wrote zh-CN.types.ts（无漂移） | 0 | phaseE_web_gate.txt |
| check:i18n | `npm run check:i18n --workspace apps/web` | scanned 16 files, 0 violations | 0 | phaseE_web_gate.txt |
| Web node --test | `cd apps/web && node --test scripts/check-i18n.test.mjs scripts/i18n-runtime.test.mjs` | tests 18 / pass 18 / fail 0（7136.9ms） | 0 | phaseE_web_node_test.txt |
| typecheck:web | `npm run typecheck:web` | exit 0 | 0 | phaseE_web_gate.txt |
| lint:web | `npm run lint:web` | exit 0 | 0 | phaseE_web_gate.txt |
| build:web | `npm run build:web` | exit 0（Next.js 16.5.1 build 成功） | 0 | phaseE_web_gate.txt |
| Web 真实 E2E 主流程 | `node .scratch/phaseE_ui_e2e.mjs main`（CDP 9222，4 个 P3 页面 + 5 个旧组件） | 97 PASS / 0 FAIL，104 条 API 请求 | 0 | phaseE_ui_e2e.log、phaseE_ui_network.json、phaseE_ui_*.png |
| Web 真实 E2E 空 owner | `node .scratch/phaseE_ui_e2e.mjs empty`（新 ACW_P3_OWNER_ID） | 6 PASS / 0 FAIL，5 条 API 请求 | 0 | phaseE_ui_empty.log、phaseE_ui_empty_network.json |
| 后端三处语义修复复核 | `phaseE_semantic_fix_probe.py`（真实 HTTP 8000，workbench_test） | 10 PASS / 0 FAIL | 0 | phaseE_semantic_fix_probe.txt |

- `pytest` 全量收集 760 项（与 v1.2 回归参照 760 相同；阶段 E 未新增/删除测试节点）。0 skipped。退出的 2 条 warning 见 §4。
- 全量 pytest 的 D05 逐 ID 证据另存 `phaseE_id_logs/g01..g07.jsonl` 共 108 条（15/23/25/16/15/11/3），全部 PASS、run_id `P3.1-v1.3-FINAL-20261221-01`、code_identity `fc9658be543a212922c4d563d5cc201a580f8dd5+worktree-p3.1-v1.3`。

## 3. 数据库、环境与命令身份

- 数据库：`workbench_test` @ 127.0.0.1:5432，`current_database()=workbench_test`，PostgreSQL 17.12（phaseE_start_environment.md；每次 pytest 的 id_logs environment 同）。
- 工具链：Python 3.13.16 / pytest 8.4.2 / ruff 0.17.7 / mypy 2.4.1 / Node v26.15.0 / npm 12.2.3。
- 代码身份：HEAD `fc9658be543a212922c4d563d5cc201a580f8dd5` + 未提交工作树（10 modified tracked，`git diff --stat` 10 files changed, 4160 insertions(+), 898 deletions(-)；58 untracked）；阶段 E 未改任何实现/测试代码，未改冻结文档，未改 v1.2 原件。
- 运行环境：阶段 E 期间 DSH 文件策略先为 workspace-write（受限）后按用户授权切换 danger-full-access；前期的 1 次超时尝试（`phaseE_full_pytest` 初稿）已丢弃并重跑，不列入结果。

## 4. 2 条历史 warning 的来源与影响（无功能影响，登记风险）

| warning | 文本（节选） | 来源 | 影响 | 结论 |
|---|---|---|---|---|
| StarletteDeprecationWarning | Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead. | `.venv/Lib/site-packages/fastapi/testclient.py:1`（Starlette TestClient 导入时，第三方依赖） | 仅测试客户端依赖的告警；不影响运行时代码与 760 项断言 | 非本仓库引入；无功能影响；登记为依赖升级风险（后续升级 httpx2） |
| UnsupportedFieldAttributeWarning | The 'alias' attribute with value 'limit' was provided to the `Field()` function, which has no effect… | pydantic `_internal/_generate_schema.py:2422`（pydantic 生成 FastAPI Query 参数模型时的告警）；pytest 把位置归到当次触发的测试 | 告警的 alias 无效、但 `limit` 查询参数实测正常工作（760 项中所有 `?limit=` 用例通过）；无功能影响 | 非本仓库业务逻辑缺陷；登记为 pydantic/FastAPI 依赖告警风险；本轮不改 |

- 两次历史 warning 与 v1.2 时（760 passed, 2 warnings）同源：Warning 2 的测试归属随首个触发测试变化（v1.2 记为 test_d05_g03_c02，本轮记为 test_p3_profiles_api::test_m1_concurrent_same_key_create_and_confirm），说明是 pytest 归因位置不稳定，不是行为差异。用 `-W error::pydantic.warnings.UnsupportedFieldAttributeWarning` 重跑全量 760 passed、仅剩 1 条 warning（phaseE_warnings_trace.txt），进一步说明它不影响通过。完整分析见 `phaseE_warnings_analysis.md`。

## 5. Web 真实 E2E 复跑

### 5.1 主流程（4 个 P3 页面 + 5 个旧组件）

- v1.1 主流程脚本已固定为 `docs/p3/evidence/P3_1_v1.3/phaseE_ui_e2e.mjs`（原 `.scratch/p31_ui_e2e.mjs` 复制，仅改输出目录/前缀为 phaseE）。调用：`node .scratch/phaseE_ui_e2e.mjs main`（真实 Chrome 159 headless，CDP 9222；API 8000 + Next 3000）。
- 结果：**97 PASS / 0 FAIL，104 条 /api/v1 请求**（phaseE_ui_e2e.log、phaseE_ui_network.json；截图 9 张 phaseE_ui_profile/skills/mapping/gap/snapshots/evidence/audits/contributions/dossier.png）。覆盖 ProfileTab、SkillsTab、MappingTab、GapTab 与 SnapshotsTab、EvidenceTab、AuditsTab、ContributionsTab、DossierTab 及刷新一致性。
- 空 owner：重启 API 换新 ACW_P3_OWNER_ID 后 `node .scratch/phaseE_ui_e2e.mjs empty` → **6 PASS / 0 FAIL，5 条 API 请求**（phaseE_ui_empty.log、phaseE_ui_empty_network.json、phaseE_ui_empty_profile_gap.png）。
- 种子：`p31_seed.py` 在 workbench_test 新建合成数据（E2E ALL PASSED，15 个 PASS 行；phaseE_seed.txt、phaseE_seed_acceptance.log、phaseE_e2e_ids.json）。

### 5.2 首轮尝试的失败与纠正（保留失败历史）

- 首轮（`phaseE_ui_e2e_attempt1.log`/`phaseE_ui_network_attempt1.json`）：95 PASS / 1 FAIL — `Reload: gap statuses persist (confirmed + draft)`。原因：全新 owner 第一次跑完流程后，`confirm` 把 scope 内旧 confirmed 置 superseded、`generate` 把旧 draft 置 superseded，列表只剩已确认（无草稿）；v1.1 断言假设列表仍有草稿，属数据状态假设，不是产品回退。
- 纠正：在阶段 E 的 phaseE 脚本副本中，`GapTab invalid UUID` 之后、进旧组件前**追加一个合法交互**：恢复有效输入再点一次「生成差距分析」→ 产生一份新的 v4 草稿（不确认）。重跑（新 owner、新 seed）：**97 PASS / 0 FAIL**（新增 1 个 PASS：`PhaseE: generate another draft after confirm (legal interaction)`）。未删改 v1.1 断言，失败历史原样保留。

### 5.3 最新后端三处语义修复相关错误与合法交互的覆盖

三处语义修复（v1.2 阶段一 4 个 FAIL 修复，涉及 3 个实现文件）：
1. `apps/api/app/services/career_profiles.py` — `get_revision_detail` 同修订归属 fail-closed（T-D05-G01-N07）：合法 GET 200；脏跨修订引用 GET → 500 `internal_error`。
2. `apps/api/app/services/gap_analyses.py` — `_validate_analysis_integrity` 的 jd_analysis_content_digest 重算校验（T-D05-G02-N07）：合法 confirm 200；篡改 snapshot.jd.requirements[0].name → 422 `analysis_integrity_error`。
3. `apps/api/app/services/gap_analyses.py` — `_assessment_dicts` 重复 (profile_skill_id, assessment_origin) → 422 `analysis_integrity_error`（T-D05-G05-N04）；`apps/api/app/main.py` — DB 不可用 → 503 `database_unavailable`（T-D05-G03-N10）。

- 本轮 `phaseE_semantic_fix_probe.py`（真实 HTTP 8000 + workbench_test）**10 PASS / 0 FAIL**：G01-N07 合法 GET 200 → 脏数据后 500 internal_error → 恢复后 200；G02-N07 generate 201 → 篡改后 422 analysis_integrity_error → 恢复后 confirm 200。
- D05 的 4 个修复节点在阶段 E 全量 pytest 中再次真实通过（`phaseE_full_pytest.txt` 760 passed 含 108 个 D05 节点；`phaseE_id_logs` 中对应 T-D05-G01-N07、T-D05-G02-N07、T-D05-G03-N10、T-D05-G05-N04 均 PASS）。
- 前端错误文案映射存在（zh-CN）：`errors.analysis_integrity_error`「能力差距分析数据完整性校验失败，请重新生成。」、`errors.internal_error`「操作失败，请稍后重试。」、`errors.database_unavailable`「数据库暂时不可用，请稍后重试。」；node --test 18/18 覆盖 formatApiError。
- 说明：G01-N07 的 500 与 G02-N07 的 422 须先经数据库/快照注入才可达，故用探针脚本做错误路径，主流程只走合法路径；G03-N10 的 503 由 D05 节点的 commit 失败注入复验，不进入 Web 主流程。

## 6. 统计（不累加）

| 矩阵 | 总数 | PASS | FAIL | BLOCKED | NOT RUN | 依据 |
|---|---:|---:|---:|---:|---:|---|
| D05 137 项 | 137 | 135 | 0 | 2 | 0 | P3_1_D05_137_TEST_LEDGER_v1.3.md |
| D01 R2.3 | 63 | 63 | 0 | 0 | 0 | P3_1_UPSTREAM_ACCEPTANCE_MATRIX_v1.0.md |
| D02 R1.4 | 69 | 69 | 0 | 0 | 0 | P3_1_UPSTREAM_ACCEPTANCE_MATRIX_v1.0.md |
| D03 v1.0 | 94 | 94 | 0 | 0 | 0 | P3_1_D03_94_TEST_LEDGER_v1.0.md |
| D04 R2.3 | 53 | 53 | 0 | 0 | 0 | P3_1_UPSTREAM_ACCEPTANCE_MATRIX_v1.0.md |

- 上游独立合计 185/185 PASS，**不与 D05 137 相加**。P1/P2 非回归 652 passed（阶段 D phaseD_p1p2_rerun.txt）。
- BLOCKED：T-D05-G07-B01/B02（责任主体 项目负责人；后续 P3.2 或 M4 前运维阶段补验；批准 `docs/p3/evidence/P3_1_v1.2/phase3_approval.md`）；I01 授权 `phase5_approval.md`。

## 7. 变更与边界

- 阶段 E 未改实现代码、未改测试断言、未改冻结文档、未改 v1.2 原件；只新增 docs/evidence。工作树相对阶段 E 起点不变（10 modified tracked + 58 untracked）。
- 未执行 git 写操作（无提交）。未读取/提交 .env、凭据。只连 workbench_test。
- 不宣布 P3.1 验收通过；不授权 M4/生产迁移/生产发布/公开导出或清除端点。
- 证据清单：`docs/p3/evidence/P3_1_v1.3/phaseE_evidence_list_v1.3.md`；哈希：`phaseE_sha256_v1.3.txt`。
