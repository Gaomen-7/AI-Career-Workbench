# P3.1 D05 R1.4 — 137 项测试 ID 台账 v1.4（验收候选证据整改复核，终态沿用）

- v1.4 生成：2026-12-21（验收候选证据整改复核；依据 P3.1 验收候选证据整改任务书 v1.0）。
- v1.4 结论：137 行逐行终态沿用 v1.3 不变：PASS 135 / FAIL 0 / BLOCKED 2 / NOT RUN 0（G01 15、G02 23、G03 25、G04 16、G05 15、G06 16、G07 27=PASS25/BLOCKED2）。
- v1.4 新运行：P3.1-v1.4-FULL-20261221-01（768 passed, 3 warnings, exit 0；108 条 v1.4 id_logs = 108 PASS）→ docs/p3/evidence/P3_1_v1.4/id_logs/。
- v1.4 说明：本版只做终态沿用复核与 v1.4 新运行记录；逐行内容以 v1.3 原表为准（原字节未改）；不改 137 行任何判定。

- v1.3 生成时间：2026-12-21（阶段 C：D05 证据收尾与定向复核）。
- v1.3 基础：逐项终态与行内容沿用 `P3_1_D05_137_TEST_LEDGER_v1.2.md`（保留原样，未改 v1.2）；v1.3 增补：137 行综合映射（含 G07-I01）、108 唯一 ID 口径、重跑结果对照与 118 约束覆盖见 `docs/p3/evidence/P3_1_v1.3/`。
- v1.3 统计：137 = PASS 135 / FAIL 0 / BLOCKED 2 / NOT RUN 0（G01 15、G02 23、G03 25、G04 16、G05 15、G06 16、G07 27=PASS25/BLOCKED2）。
- v1.3 run：`P3.1-v1.3-D05-20261221-01`（108 新节点 108 passed，exit 0）；`P3.1-v1.3-INHERITED-20261221-01`（27 沿用 ID 相关测试 189 passed，exit 0）；`phaseC_d05_rerun.txt` / `phaseC_inherited_rerun.txt`。
- v1.3 更正（只在新文件）：`phaseC_review_corrections_v1.3.md`（107→108、MANIFEST 自覆盖、HEAD/授权、I01 授权时间、4 历史 FAIL 原始输出不可得）。

---

## v1.2 原文（逐字保留，仅作 v1.3 的附录）

# P3.1 D05 R1.4 — 137 项测试 ID 台账 v1.2

- v1.2 生成时间：2026-12-21（阶段一 G01–G06 逐 ID 验收、阶段二 G07-N01 补齐全矩阵、阶段四 G07-B03 数据生命周期矩阵已完成；阶段三 G07-B01/B02 经用户本会话批准明确排除 P3.1 并登记批准记录、保持 BLOCKED；阶段五 G07-I01 经用户本会话授权执行并通过）。
- 依据：docs/p3/P3_1_HANDOFF_UPDATE_v2.5.md（内部 v2.5）、D:/Download/P3_1_D05_REMAINING_ACCEPTANCE_TASKBOOK_v1.1 (1).md；基线交接提交 4bf83a8；阶段一/二变更提交 4227afd（用户授权）；阶段四变更提交 6e6b0b6；阶段三/四文档提交 12c42eb；阶段三排除批准记录见 docs/p3/evidence/P3_1_v1.2/phase3_approval.md；阶段五执行授权见 docs/p3/evidence/P3_1_v1.2/phase5_approval.md。
- 环境：PostgreSQL 17.12，current_database()=workbench_test（docs/p3/evidence/P3_1_v1.2/env.txt）；Python 3.13.16；pytest 8.4.2。
- 阶段一命令：cd apps/api && .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_d05_g01.py … tests/test_d05_g06.py → 退出码 0；105 passed（105 个 ID 级节点，对应 G01–G06 中 v1.1 为 NOT RUN 的 105 项；G06 既有 5 项 PASS 维持 v1.1 节点映射）；原始输出 phase1_pytest.txt。
- 阶段一初轮发现 4 项真实 FAIL（T-D05-G01-N07 / G02-N07 / G03-N10 / G05-N04），经用户授权修复实现后复测通过（phase1_fix_rerun.txt：4 passed，退出码 0；105 项全绿）；修复内容与证据见 phase1_report.md。
- 阶段二命令：cd apps/api && .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_d05_g07_n01.py → 退出码 0；1 passed；原始输出 phase2_pytest.txt；矩阵细节见 phase2_report.md。
- 全量后端回归（含新增测试）：pytest -q tests → 758 passed，退出码 0（full_backend_pytest.txt）。
- 当前统计：G01–G06 共 110 项 = PASS 110 / FAIL 0；G07 共 27 项 = PASS 25 / BLOCKED 2 / NOT RUN 0（BLOCKED：B01、B02）；全量 137 项 = PASS 135 / FAIL 0 / BLOCKED 2 / NOT RUN 0。
- G07-N01 全集合：迁移源 0007–0009 约束名 118 = 数据库约束/唯一索引 118（101 CHECK + 17 UNIQUE）；DB 直写矩阵 128 用例（112 个约束直接报错 + 6 个被报错约束蕴含/子集，名单见 phase2_report.md）；Service/API 30 例 422 且无持久化、无 ledger；M2 review 4 例 422 无 ledger 无行变化；M3 生成器 level 自检 10 组拒绝；DB 直写 item level 0/5/NULL 均被 ck_gap_analysis_items_required_levels 拒绝；requirement_unresolved (NULL,NULL) 合法路径确认 200。
- 口径说明（阶段一 T-D05-G01-N01）：请求体/路径 owner_id、created_by 注入 → 422 validation_error；查询参数与 HTTP 头按 D05 §7.2 冻结口径「未声明查询参数忽略（FastAPI 默认）」验证为被忽略、owner 取自服务端配置且不写库。
- 阶段三/四/五：阶段三 G07-B01/B02 经用户本会话明确批准：不在 P3.1 范围，保持 BLOCKED；责任主体=项目负责人；后续验收阶段=P3.2 或 M4 之前的运维阶段；排除依据与批准记录见 docs/p3/evidence/P3_1_v1.2/phase3_approval.md。B03 阶段四已执行并通过（phase4_pytest.txt、id_logs/g07.jsonl#T-D05-G07-B03；提交 6e6b0b6）。阶段五 I01 经用户本会话独立授权执行并通过（phase5_pytest.txt、id_logs/g07.jsonl#T-D05-G07-I01、phase5_approval.md、phase5_report.md）。

- 依据：`docs/p3/P3_IMPLEMENTATION_PLAN_R1.4.md` §12.1 / §15.1 与附录 A（137 个唯一 ID）。
- 任务书：`D:/Download/P3_1_CODING_D05_137_EXECUTION_TASKBOOK_v1.0.md` §3。
- 状态口径：仅当该 ID 的必需断言全部在真实环境通过才登记 PASS；SKIPPED/预期失败/未执行不计 PASS。
- 初始状态（任务签发）：全部 NOT RUN。v1.1 于 2026-12-20 在 PostgreSQL 17.12 `workbench_test` 上重跑并更新；每个 ID 仅记真实终态。
- v1.1 结论：**27 PASS / 0 FAIL / 4 BLOCKED / 106 NOT RUN（合计 137）**；未达到全量验收。
- 环境：Node v26.15.0 / npm 12.2.3 / Python 3.13.16 / pytest 8.4.2 / ruff 0.17.7 / mypy 2.4.1；全量命令 `pytest -q -p no:cacheprovider`（`workbench_test`），结果 `652 passed, 1 warning` 退出码 0（2026-12-20T19:27+08:00）。
- 测试节点命名占位：待测试文件落地后回填；未执行行保持 `—`。

## 汇总

| 组 | 规范章节 | 数量 | PASS | FAIL | BLOCKED | NOT RUN |
|---|---|---:|---:|---:|---:|---:|
| G01 | §4.4 | 15 | 15 | 0 | 0 | 0 |
| G02 | §5.6 | 23 | 23 | 0 | 0 | 0 |
| G03 | §6.8 | 25 | 25 | 0 | 0 | 0 |
| G04 | §7.7 | 16 | 16 | 0 | 0 | 0 |
| G05 | §8.6 | 15 | 15 | 0 | 0 | 0 |
| G06 | §9.6 | 16 | 16 | 0 | 0 | 0 |
| G07 | §10.9 | 27 | 23 | 0 | 3 | 1 |
| 合计 | §12.1 | 137 | 133 | 0 | 3 | 1 |

## 明细

| D05 ID | 组 | 规范章节 | 类型 | 测试层级 | 测试文件::测试节点 | 参数/场景 | 结果 | 证据路径 |
|---|---|---|---|---|---|---|---|---|
| T-D05-G01-P01 | G01 | §4.4 | 正向 | ID 级验收 | apps/api/tests/test_d05_g01.py::test_d05_g01_p01_owner_config_written_on_create | 默认/显式 `P3_OWNER_ID` 创建画像 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g01.jsonl#T-D05-G01-P01 |
| T-D05-G01-P02 | G01 | §4.4 | 正向 | ID 级验收 | apps/api/tests/test_d05_g01.py::test_d05_g01_p02_multiple_active_profiles_same_owner | 同 owner 多个 active 画像 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g01.jsonl#T-D05-G01-P02 |
| T-D05-G01-P03 | G01 | §4.4 | 正向 | ID 级验收 | apps/api/tests/test_d05_g01.py::test_d05_g01_p03_two_owners_scope_and_shared_catalog | 两个 owner 配置分别创建画像/修订/分析，切换配置读取 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g01.jsonl#T-D05-G01-P03 |
| T-D05-G01-N01 | G01 | §4.4 | 反向 | ID 级验收 | apps/api/tests/test_d05_g01.py::test_d05_g01_n01_owner_fields_never_accepted_as_scope | 请求体/查询/头/路径含 `owner_id`/`created_by` 任意 P3 端点 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g01.jsonl#T-D05-G01-N01 |
| T-D05-G01-N02 | G01 | §4.4 | 反向 | ID 级验收 | apps/api/tests/test_d05_g01.py::test_d05_g01_n02_cross_owner_m1_m3_uniform_404 | 用 owner A 配置按 ID 读取/修改/确认 owner B 的 M1 画像、修订、M3 分析（GET/PATCH/confirm/items/snapshot） | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g01.jsonl#T-D05-G01-N02 |
| T-D05-G01-N03 | G01 | §4.4 | 反向 | ID 级验收 | apps/api/tests/test_d05_g01.py::test_d05_g01_n03_lists_only_return_current_owner | 列表查询时数据库中混有多 owner 记录 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g01.jsonl#T-D05-G01-N03 |
| T-D05-G01-N04 | G01 | §4.4 | 反向 | ID 级验收 | apps/api/tests/test_d05_g01.py::test_d05_g01_n04_no_owner_or_foreign_data_leak | P3 响应全文/错误 details/日志捕获检查 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g01.jsonl#T-D05-G01-N04 |
| T-D05-G01-N05 | G01 | §4.4 | 反向 | ID 级验收 | apps/api/tests/test_d05_g01.py::test_d05_g01_n05_invalid_owner_config_fails_settings_load | `P3_OWNER_ID` 为空/纯空白/首尾空白/超 100/含控制字符 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g01.jsonl#T-D05-G01-N05 |
| T-D05-G01-N06 | G01 | §4.4 | 反向 | ID 级验收 | apps/api/tests/test_d05_g01.py::test_d05_g01_n06_gap_with_foreign_owner_revision_rejected | M3 请求引用另一 owner 的 `career_profile_revision_id` | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g01.jsonl#T-D05-G01-N06 |
| T-D05-G01-N07 | G01 | §4.4 | 反向 | ID 级验收 | apps/api/tests/test_d05_g01.py::test_d05_g01_n07_cross_revision_and_cross_owner_m1_references | M1 子行引用跨修订/跨 owner（构造内部绕过请求或旧数据夹具） | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g01.jsonl#T-D05-G01-N07 |
| T-D05-G01-N08 | G01 | §4.4 | 反向 | ID 级验收 | apps/api/tests/test_d05_g01.py::test_d05_g01_n08_owner_change_hides_old_data_until_restored | 变更 `P3_OWNER_ID` 后读取旧 owner M1/M3 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g01.jsonl#T-D05-G01-N08 |
| T-D05-G01-B01 | G01 | §4.4 | 边界 | ID 级验收 | apps/api/tests/test_d05_g01.py::test_d05_g01_b01_owner_length_and_unicode_boundaries | owner_id 长度 1、100、Unicode 字符（非控制） | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g01.jsonl#T-D05-G01-B01 |
| T-D05-G01-B02 | G01 | §4.4 | 边界 | ID 级验收 | apps/api/tests/test_d05_g01.py::test_d05_g01_b02_default_owner_value_and_no_backfill | 默认值 `local-workspace` 与显式相同/不同值 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g01.jsonl#T-D05-G01-B02 |
| T-D05-G01-C01 | G01 | §4.4 | 并发 | ID 级验收 | apps/api/tests/test_d05_g01.py::test_d05_g01_c01_concurrent_owners_isolated_without_blocking | 不同 owner 同时读取/写各自 M1/M3 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g01.jsonl#T-D05-G01-C01 |
| T-D05-G01-C02 | G01 | §4.4 | 并发 | ID 级验收 | apps/api/tests/test_d05_g01.py::test_d05_g01_c02_runtime_config_fixed_restart_switches_scope | 配置变更在运行中不发生（启动加载固定）；测试重启切换配置 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g01.jsonl#T-D05-G01-C02 |
| T-D05-G02-P01 | G02 | §5.6 | 正向 | ID 级验收 | apps/api/tests/test_d05_g02.py::test_d05_g02_p01_m1_projection_recompute_is_stable | 相同落库内容的 M1 修订内存投影重复计算 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g02.jsonl#T-D05-G02-P01 |
| T-D05-G02-P02 | G02 | §5.6 | 正向 | ID 级验收 | apps/api/tests/test_d05_g02.py::test_d05_g02_p02_m2_repeat_generate_same_snapshot_and_input_hash | M2 同 confirmed 分析/同 active 目录重复生成（两次版本） | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g02.jsonl#T-D05-G02-P02 |
| T-D05-G02-P03 | G02 | §5.6 | 正向 | ID 级验收 | apps/api/tests/test_d05_g02.py::test_d05_g02_p03_m3_same_input_twice_same_fp_and_items | M3 同输入两次生成（不同 scope 版本） | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g02.jsonl#T-D05-G02-P03 |
| T-D05-G02-P04 | G02 | §5.6 | 正向 | ID 级验收 | apps/api/tests/test_d05_g02.py::test_d05_g02_p04_m3_confirm_recompute_matches_stored | M3 快照确认重算 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g02.jsonl#T-D05-G02-P04 |
| T-D05-G02-P05 | G02 | §5.6 | 正向 | ID 级验收 | apps/api/tests/test_d05_g02.py::test_d05_g02_p05_m1_fp_includes_rule_and_evidence_rows | M1 创建包含 rule_based/self_declared/various evidence | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g02.jsonl#T-D05-G02-P05 |
| T-D05-G02-P06 | G02 | §5.6 | 正向 | ID 级验收 | apps/api/tests/test_d05_g02.py::test_d05_g02_p06_explicit_projections_and_cross_process_stability | 允许的显式投影（UUID→小写串、业务 DATE→YYYY-MM-DD、JSONB→JSON 值、null/Unicode/emoji）经 `canonical_json_strict` 计算 M1/M2/M3 指纹与子摘要 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g02.jsonl#T-D05-G02-P06 |
| T-D05-G02-P07 | G02 | §5.6 | 正向 | ID 级验收 | apps/api/tests/test_d05_g02.py::test_d05_g02_p07_callsite_consistency_and_seed_hash | 调用点一致性静态/单元检查（R1.2 / R12-02）：M1 `content_fingerprint`、M2 `catalog_snapshot_hash`/`input_fingerprint`/`content_fingerprint`、M3 `input_fingerprint` 与 5 个子摘要、所有公开写端点 `request_hash`、内部种子导入 `skills.seed_import` `request_hash` | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g02.jsonl#T-D05-G02-P07 |
| T-D05-G02-N01 | G02 | §5.6 | 反向 | ID 级验收 | apps/api/tests/test_d05_g02.py::test_d05_g02_n01_m1_fp_changes_on_every_content_field | 分别改动 M1 headline/summary/子行任一字段/排序键/日期精度 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g02.jsonl#T-D05-G02-N01 |
| T-D05-G02-N02 | G02 | §5.6 | 反向 | ID 级验收 | apps/api/tests/test_d05_g02.py::test_d05_g02_n02_m1_fp_excludes_change_summary_time_owner_catalog_p2 | 改动 `change_summary`/时间戳/owner_id/catalog 名称/P2 当前状态 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g02.jsonl#T-D05-G02-N02 |
| T-D05-G02-N03 | G02 | §5.6 | 反向 | ID 级验收 | apps/api/tests/test_d05_g02.py::test_d05_g02_n03_catalog_description_change_keeps_m2_hashes | 修改 M2 目录 description（name/category/aliases/status 不变） | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g02.jsonl#T-D05-G02-N03 |
| T-D05-G02-N04 | G02 | §5.6 | 反向 | ID 级验收 | apps/api/tests/test_d05_g02.py::test_d05_g02_n04_m2_row_fields_change_content_fingerprint | 分别改 M2 行 `review_note`、`candidates_json`、`match_basis_json`、`reviewed_at` | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g02.jsonl#T-D05-G02-N04 |
| T-D05-G02-N05 | G02 | §5.6 | 反向 | ID 级验收 | apps/api/tests/test_d05_g02.py::test_d05_g02_n05_m3_snapshot_field_change_changes_input_fingerprint | 构造 M3 快照字段变化（profile 指纹、JD 内容摘要、mapping 内容指纹、catalog hash、P2 状态任一轴、日期状态、需求/有效映射、rejected 历史、rule_version） | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g02.jsonl#T-D05-G02-N05 |
| T-D05-G02-N06 | G02 | §5.6 | 反向 | ID 级验收 | apps/api/tests/test_d05_g02.py::test_d05_g02_n06_m3_fp_independent_of_m1_and_rejects_filling_m1 | 尝试用 M1 `content_fingerprint` 填 M3 `input_fingerprint` | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g02.jsonl#T-D05-G02-N06 |
| T-D05-G02-N07 | G02 | §5.6 | 反向 | ID 级验收 | apps/api/tests/test_d05_g02.py::test_d05_g02_n07_m3_snapshot_tamper_variants_rejected | M3 快照 JSONB 被篡改任一字段/删除多余键/改数组顺序 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g02.jsonl#T-D05-G02-N07 |
| T-D05-G02-N08 | G02 | §5.6 | 反向 | ID 级验收 | apps/api/tests/test_d05_g02.py::test_d05_g02_n08_m2_confirm_tampered_row_or_fp_returns_version_conflict | M2 confirm 前篡改存储行或 `content_fingerprint` | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g02.jsonl#T-D05-G02-N08 |
| T-D05-G02-N09 | G02 | §5.6 | 反向 | ID 级验收 | apps/api/tests/test_d05_g02.py::test_d05_g02_n09_unprojected_runtime_types_fail_closed | 未投影的 `datetime`/`date`/`UUID` 实例或自定义对象直接进入 M1/M2/M3 指纹对象/子摘要或 `request_hash` 输入 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g02.jsonl#T-D05-G02-N09 |
| T-D05-G02-N10 | G02 | §5.6 | 反向 | ID 级验收 | apps/api/tests/test_d05_g02.py::test_d05_g02_n10_decimal_bytes_set_tuple_float_rejected | `Decimal`/`bytes`/`set`/`tuple`/未知对象/有限浮点进入业务指纹或 `request_hash`（防御性夹具） | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g02.jsonl#T-D05-G02-N10 |
| T-D05-G02-B01 | G02 | §5.6 | 边界 | ID 级验收 | apps/api/tests/test_d05_g02.py::test_d05_g02_b01_unicode_null_empty_long_text_canonical_boundaries | 空列表/全 null/显式 null/Unicode/emoji/长文本（≤字段上限）进入 M1/M3 指纹 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g02.jsonl#T-D05-G02-B01 |
| T-D05-G02-B02 | G02 | §5.6 | 边界 | ID 级验收 | apps/api/tests/test_d05_g02.py::test_d05_g02_b02_null_skill_rows_sort_first_and_unique | `skill_id IS NULL` 的 M2 行排序在 `content_fingerprint` 中 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g02.jsonl#T-D05-G02-B02 |
| T-D05-G02-B03 | G02 | §5.6 | 边界 | ID 级验收 | apps/api/tests/test_d05_g02.py::test_d05_g02_b03_float_nan_infinity_rejected | 浮点/NaN/Infinity 进入哈希对象（防御性夹具） | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g02.jsonl#T-D05-G02-B03 |
| T-D05-G02-B04 | G02 | §5.6 | 边界 | ID 级验收 | apps/api/tests/test_d05_g02.py::test_d05_g02_b04_request_hash_json_boundaries_and_p1p2_unchanged | `request_hash` JSON 输入边界：合法请求经 `model_dump(mode="json")`（UUID/枚举/datetime 显式转换、无浮点）计算 hash；注入非 JSON 类型（未投影 UUID/datetime/Decimal/自定义对象） | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g02.jsonl#T-D05-G02-B04 |
| T-D05-G02-C01 | G02 | §5.6 | 并发 | ID 级验收 | apps/api/tests/test_d05_g02.py::test_d05_g02_c01_concurrent_generate_and_confirm_no_half_products | 同 key/不同 key 并发生成/确认 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g02.jsonl#T-D05-G02-C01 |
| T-D05-G02-I01 | G02 | §5.6 | 集成 | ID 级验收 | apps/api/tests/test_d05_g02.py::test_d05_g02_i01_full_chain_replay_and_history_isolation | M1→M2→M3 全链路用同一合成数据多次重放 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g02.jsonl#T-D05-G02-I01 |
| T-D05-G03-P01 | G03 | §6.8 | 正向 | ID 级验收 | apps/api/tests/test_d05_g03.py::test_d05_g03_p01_every_write_endpoint_first_request_ledger | 每个 P3 写端点首次请求带 key | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g03.jsonl#T-D05-G03-P01 |
| T-D05-G03-P02 | G03 | §6.8 | 正向 | ID 级验收 | apps/api/tests/test_d05_g03.py::test_d05_g03_p02_same_key_replay_after_state_changes | 同 key 同 body 重试（在状态/归档/目录/P2 变化后） | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g03.jsonl#T-D05-G03-P02 |
| T-D05-G03-P03 | G03 | §6.8 | 正向 | ID 级验收 | apps/api/tests/test_d05_g03.py::test_d05_g03_p03_same_key_different_body_conflict | 同 key 不同 body/hash（含 skill_ids 顺序不同） | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g03.jsonl#T-D05-G03-P03 |
| T-D05-G03-P04 | G03 | §6.8 | 正向 | ID 级验收 | apps/api/tests/test_d05_g03.py::test_d05_g03_p04_archived_replay_old_success_and_new_key_gate | M1 归档后重放旧成功 PATCH/确认 key | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g03.jsonl#T-D05-G03-P04 |
| T-D05-G03-N01 | G03 | §6.8 | 反向 | ID 级验收 | apps/api/tests/test_d05_g03.py::test_d05_g03_n01_missing_blank_long_key_rejected | 缺失/空白 Idempotency-Key；超 128 字符 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g03.jsonl#T-D05-G03-N01 |
| T-D05-G03-N02 | G03 | §6.8 | 反向 | ID 级验收 | apps/api/tests/test_d05_g03.py::test_d05_g03_n02_business_failure_then_same_key_corrected | 业务校验失败后同 key 重试修正请求 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g03.jsonl#T-D05-G03-N02 |
| T-D05-G03-N03 | G03 | §6.8 | 反向 | ID 级验收 | apps/api/tests/test_d05_g03.py::test_d05_g03_n03_archived_profile_new_key_write_gate | M1 对 archived 画像新 key 改 title/创建修订/确认 draft；空 PATCH | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g03.jsonl#T-D05-G03-N03 |
| T-D05-G03-N04 | G03 | §6.8 | 反向 | ID 级验收 | apps/api/tests/test_d05_g03.py::test_d05_g03_n04_archived_pure_reactivation_boundaries | archived 画像纯重激活带 title 或空 body | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g03.jsonl#T-D05-G03-N04 |
| T-D05-G03-N05 | G03 | §6.8 | 反向 | ID 级验收 | apps/api/tests/test_d05_g03.py::test_d05_g03_n05_lock_order_static_and_mixed_load | 锁定顺序回归：在持有 jd_analyses/mapping/gap 锁后尝试申请 advisory/profile/revision 的注入实现检查 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g03.jsonl#T-D05-G03-N05 |
| T-D05-G03-N06 | G03 | §6.8 | 反向 | ID 级验收 | apps/api/tests/test_d05_g03.py::test_d05_g03_n06_m2_confirm_gate_error_matrix | M2 integrity anomaly / needs_review / snapshot stale / content fingerprint mismatch 各触发条件 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g03.jsonl#T-D05-G03-N06 |
| T-D05-G03-N07 | G03 | §6.8 | 反向 | ID 级验收 | apps/api/tests/test_d05_g03.py::test_d05_g03_n07_m3_confirm_stale_input_matrix | M3 confirm 各 stale 输入（profile/JD/mapping/P2/rule/catalog） | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g03.jsonl#T-D05-G03-N07 |
| T-D05-G03-N08 | G03 | §6.8 | 反向 | ID 级验收 | apps/api/tests/test_d05_g03.py::test_d05_g03_n08_m3_confirm_integrity_errors | M3 confirm 快照篡改或 items 覆盖/summary 恒等式破坏 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g03.jsonl#T-D05-G03-N08 |
| T-D05-G03-N09 | G03 | §6.8 | 反向 | ID 级验收 | apps/api/tests/test_d05_g03.py::test_d05_g03_n09_concurrent_confirm_generate_archive | 两个不同 key 并发 confirm 同 draft、generate vs confirm、confirm vs archive | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g03.jsonl#T-D05-G03-N09 |
| T-D05-G03-N10 | G03 | §6.8 | 反向 | ID 级验收 | apps/api/tests/test_d05_g03.py::test_d05_g03_n10_commit_failure_injection | 依赖数据库提交失败/连接中断模拟（注入） | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g03.jsonl#T-D05-G03-N10 |
| T-D05-G03-N11 | G03 | §6.8 | 反向 | ID 级验收 | apps/api/tests/test_d05_g03.py::test_d05_g03_n11_skill_lock_contract_and_deprecated_rejection | 实现契约检查：M1-05 未按 §6.1/§6.5.2 对引用技能行取 `FOR SHARE`（或锁序非 `id ASC`、仅用普通 SELECT）的注入变体 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g03.jsonl#T-D05-G03-N11 |
| T-D05-G03-N12 | G03 | §6.8 | 反向 | ID 级验收 | apps/api/tests/test_d05_g03.py::test_d05_g03_n12_m1_05_validation_order_matrix_and_doc | M1-05 校验顺序/错误优先级矩阵（R1.2 / R12-03；断言 §6.1/§6.5.2/§7.2 顺序文本逐字一致）：(a) 引用 deprecated 技能 + 非法 parent_revision_id；(b) 引用不存在技能 + 非法 parent_revision_id；(c) 引用 deprecated 技能 + 合法父版本 + archived 画像；(d) 引用 active 技能 + 非法 parent_revision_id；(e) 合法 payload/父版本/deprecated 技能且非归档 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g03.jsonl#T-D05-G03-N12 |
| T-D05-G03-B01 | G03 | §6.8 | 边界 | ID 级验收 | apps/api/tests/test_d05_g03.py::test_d05_g03_b01_concurrent_same_key_profile_create | 同 key 并发创建画像（无行锁） | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g03.jsonl#T-D05-G03-B01 |
| T-D05-G03-B02 | G03 | §6.8 | 边界 | ID 级验收 | apps/api/tests/test_d05_g03.py::test_d05_g03_b02_updated_at_strictly_increasing | updated_at 恰好等于 now 的情况 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g03.jsonl#T-D05-G03-B02 |
| T-D05-G03-B03 | G03 | §6.8 | 边界 | ID 级验收 | apps/api/tests/test_d05_g03.py::test_d05_g03_b03_gap_generate_without_active_mapping | M3 无 active 映射（draft JD Analysis）生成 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g03.jsonl#T-D05-G03-B03 |
| T-D05-G03-C01 | G03 | §6.8 | 并发 | ID 级验收 | apps/api/tests/test_d05_g03.py::test_d05_g03_c01_mixed_concurrency_repeated | 全模块混合并发（M1/M2/M3/目录/seed 写 + 读）重复运行 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g03.jsonl#T-D05-G03-C01 |
| T-D05-G03-C02 | G03 | §6.8 | 并发 | ID 级验收 | apps/api/tests/test_d05_g03.py::test_d05_g03_c02_concurrent_generate_and_confirm_same_scope | 同作用域/同 key 多请求并发 generate/confirm | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g03.jsonl#T-D05-G03-C02 |
| T-D05-G03-C03 | G03 | §6.8 | 并发 | ID 级验收 | apps/api/tests/test_d05_g03.py::test_d05_g03_c03_catalog_write_vs_m2_m3_confirm | 目录写与 M2/M3 confirm 竞争 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g03.jsonl#T-D05-G03-C03 |
| T-D05-G03-C04 | G03 | §6.8 | 并发 | ID 级验收 | apps/api/tests/test_d05_g03.py::test_d05_g03_c04_m1_revision_vs_m2_catalog_write_race | M1-05 创建修订（引用 Skill A，可含多技能按 id ASC）与 M2 废弃/恢复/更新 Skill A 并发（两种提交顺序 + 多轮重复） | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g03.jsonl#T-D05-G03-C04 |
| T-D05-G03-C05 | G03 | §6.8 | 并发 | ID 级验收 | apps/api/tests/test_d05_g03.py::test_d05_g03_c05_p2_update_linearization_points | P2 更新落在 M3 P2 状态读取线性化时点之后、M3 提交之前（注入屏障：M3 generate 的 L_gen / confirm 的 L_conf 后暂停，提交 P2 状态更新，再提交 M3；覆盖两类 M3 操作；另测更新在 L_conf 之前提交） | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g03.jsonl#T-D05-G03-C05 |
| T-D05-G03-I01 | G03 | §6.8 | 集成 | ID 级验收 | apps/api/tests/test_d05_g03.py::test_d05_g03_i01_p1p2_idempotency_unaffected | 验证 P1/P2 既有幂等操作未受影响 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g03.jsonl#T-D05-G03-I01 |
| T-D05-G04-P01 | G04 | §7.7 | 正向 | ID 级验收 | apps/api/tests/test_d05_g04.py::test_d05_g04_p01_success_and_error_response_structures | 每个 P3 成功响应/错误响应结构 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g04.jsonl#T-D05-G04-P01 |
| T-D05-G04-P02 | G04 | §7.7 | 正向 | ID 级验收 | apps/api/tests/test_d05_g04.py::test_d05_g04_p02_d04_registry_and_frontend_safe_text | 所有 P3 新 code 在 D04 登记表有中文文案且键符合正则 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g04.jsonl#T-D05-G04-P02 |
| T-D05-G04-P03 | G04 | §7.7 | 正向 | ID 级验收 | apps/api/tests/test_d05_g04.py::test_d05_g04_p03_a12_write_response_matrix | A12 写响应矩阵：逐一调用 P3 写端点检查成功响应与幂等 `response_json` 形状 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g04.jsonl#T-D05-G04-P03 |
| T-D05-G04-P04 | G04 | §7.7 | 正向 | ID 级验收 | apps/api/tests/test_d05_g04.py::test_d05_g04_p04_skill_mutation_summary_contract | M2-02～M2-05 写响应契约（R1.3 / R13-01）：四个端点成功响应与 `idempotency_records.response_json` 结构 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g04.jsonl#T-D05-G04-P04 |
| T-D05-G04-N01 | G04 | §7.7 | 反向 | ID 级验收 | apps/api/tests/test_d05_g04.py::test_d05_g04_n01_idempotency_key_errors_all_write_endpoints | 各写端点缺 key/空白 key/超长 key | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g04.jsonl#T-D05-G04-N01 |
| T-D05-G04-N02 | G04 | §7.7 | 反向 | ID 级验收 | apps/api/tests/test_d05_g04.py::test_d05_g04_n02_extra_fields_rejected_on_all_write_endpoints | 请求体附加 owner_id/created_by/assessment_origin/rule_version/id/version/指纹/skill_key（PATCH）等 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g04.jsonl#T-D05-G04-N02 |
| T-D05-G04-N03 | G04 | §7.7 | 反向 | ID 级验收 | apps/api/tests/test_d05_g04.py::test_d05_g04_n03_type_missing_enum_uuid_limit_errors_unified | Pydantic/FastAPI 类型错误/缺字段/枚举非法/UUID 非法/limit 越界 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g04.jsonl#T-D05-G04-N03 |
| T-D05-G04-N04 | G04 | §7.7 | 反向 | ID 级验收 | apps/api/tests/test_d05_g04.py::test_d05_g04_n04_validation_priority_matrix | 各端点校验优先级（§7.2）：如 archived + 非法字段、M2 anomaly + needs_review、M3 non-draft + archived | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g04.jsonl#T-D05-G04-N04 |
| T-D05-G04-N05 | G04 | §7.7 | 反向 | ID 级验收 | apps/api/tests/test_d05_g04.py::test_d05_g04_n05_shared_error_codes_in_direct_and_m1_reference_context | 同一 `skill_not_found`/`evidence_not_found` 在直接资源与 M1 引用上下文 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g04.jsonl#T-D05-G04-N05 |
| T-D05-G04-N06 | G04 | §7.7 | 反向 | ID 级验收 | apps/api/tests/test_d05_g04.py::test_d05_g04_n06_error_details_whitelist_no_user_text_leak | 错误 details 注入含用户文本的触发场景 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g04.jsonl#T-D05-G04-N06 |
| T-D05-G04-N07 | G04 | §7.7 | 反向 | ID 级验收 | apps/api/tests/test_d05_g04.py::test_d05_g04_n07_m2_review_response_ledger_and_privacy | M2-09 review 响应/ledger/隐私边界：响应含 `review_note`；同 key 重放；检查应用日志、错误 details、D04 文案及其他写端点响应/ledger | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g04.jsonl#T-D05-G04-N07 |
| T-D05-G04-N08 | G04 | §7.7 | 反向 | ID 级验收 | apps/api/tests/test_d05_g04.py::test_d05_g04_n08_review_note_allowed_paths_and_retention_matrix | A12/`review_note` 允许路径与保留边界矩阵（R1.2 / R12-04、R12-05）：M2-09 review 写入含哨兵文本的 `note`，生成 M3 分析；枚举 M2-08 GET、M2-09 响应及同 key 重放、M3-07 GET `/snapshot`、M3-05 GET `/items?include_rejected_history=true`、M3-04/列表、M1/M3 写响应与 ledger、应用日志、错误 details、`message`、D04 文案；再按 §10.8 检查 owner 清除范围 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g04.jsonl#T-D05-G04-N08 |
| T-D05-G04-N09 | G04 | §7.7 | 反向 | ID 级验收 | apps/api/tests/test_d05_g04.py::test_d05_g04_n09_a12_unique_exception_matrix | P3 全部写端点 A12 唯一例外矩阵（R1.3 / R13-01）：逐一枚举 M1/M2/M3 写端点，比对成功响应与 ledger `response_json` | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g04.jsonl#T-D05-G04-N09 |
| T-D05-G04-B01 | G04 | §7.7 | 边界 | ID 级验收 | apps/api/tests/test_d05_g04.py::test_d05_g04_b01_length_range_boundaries | 长度/范围边界（title 1/200、skill_key 正则、note 500、aliases 20、版本号、limit 200/201、offset 0） | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g04.jsonl#T-D05-G04-B01 |
| T-D05-G04-I01 | G04 | §7.7 | 集成 | ID 级验收 | apps/api/tests/test_d05_g04.py::test_d05_g04_i01_frontend_consumes_p3_error_codes | 前端 API 客户端消费 P3 错误码（D04 设计实现后） | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g04.jsonl#T-D05-G04-I01 |
| T-D05-G04-I02 | G04 | §7.7 | 集成 | ID 级验收 | apps/api/tests/test_d05_g04.py::test_d05_g04_i02_p1_p2_error_contract_regression | P1/P2 既有端点错误契约回归 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g04.jsonl#T-D05-G04-I02 |
| T-D05-G05-P01 | G05 | §8.6 | 正向 | ID 级验收 | apps/api/tests/test_d05_g05.py::test_d05_g05_p01_self_assessed_generates_self_declared | 创建修订含自评两维非空 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g05.jsonl#T-D05-G05-P01 |
| T-D05-G05-P02 | G05 | §8.6 | 正向 | ID 级验收 | apps/api/tests/test_d05_g05.py::test_d05_g05_p02_manual_review_variants_generate_one_row | 创建修订含 manual_review 对象（含两个维度/单个维度/两维 NULL） | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g05.jsonl#T-D05-G05-P02 |
| T-D05-G05-P03 | G05 | §8.6 | 正向 | ID 级验收 | apps/api/tests/test_d05_g05.py::test_d05_g05_p03_self_assessment_triggers_rule_assessment_service | 自评非空触发 RuleAssessmentService | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g05.jsonl#T-D05-G05-P03 |
| T-D05-G05-P04 | G05 | §8.6 | 正向 | ID 级验收 | apps/api/tests/test_d05_g05.py::test_d05_g05_p04_both_null_self_assessment_generates_no_rows | 两维均 NULL 的技能声明 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g05.jsonl#T-D05-G05-P04 |
| T-D05-G05-P05 | G05 | §8.6 | 正向 | ID 级验收 | apps/api/tests/test_d05_g05.py::test_d05_g05_p05_four_sources_preserved_and_m3_priority | 同技能同时有 manual_review/rule_based/self_declared/self_assessed | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g05.jsonl#T-D05-G05-P05 |
| T-D05-G05-N01 | G05 | §8.6 | 反向 | ID 级验收 | apps/api/tests/test_d05_g05.py::test_d05_g05_n01_public_request_cannot_forge_assessment_origin | 公开请求体/嵌套 manual_review 出现 `assessment_origin`/`rule_version`/`system_verified` | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g05.jsonl#T-D05-G05-N01 |
| T-D05-G05-N02 | G05 | §8.6 | 反向 | ID 级验收 | apps/api/tests/test_d05_g05.py::test_d05_g05_n02_no_public_rule_assessment_route_or_creation | 直接 HTTP 猜测 `/rule-assessments` 等端点/调用任何公开端点创建 rule_based | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g05.jsonl#T-D05-G05-N02 |
| T-D05-G05-N03 | G05 | §8.6 | 反向 | ID 级验收 | apps/api/tests/test_d05_g05.py::test_d05_g05_n03_db_check_rejects_system_verified_origin | 篡改/构造 DB 插入 `assessment_origin='system_verified'` | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g05.jsonl#T-D05-G05-N03 |
| T-D05-G05-N04 | G05 | §8.6 | 反向 | ID 级验收 | apps/api/tests/test_d05_g05.py::test_d05_g05_n04_duplicate_origin_unique_and_m3_fail_closed | 构造同一 profile_skill 同 origin 两行（违反唯一约束） | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g05.jsonl#T-D05-G05-N04 |
| T-D05-G05-N05 | G05 | §8.6 | 反向 | ID 级验收 | apps/api/tests/test_d05_g05.py::test_d05_g05_n05_duplicate_skill_id_rejected_without_writes | 请求 `profile_skills[]` 重复 skill_id | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g05.jsonl#T-D05-G05-N05 |
| T-D05-G05-N06 | G05 | §8.6 | 反向 | ID 级验收 | apps/api/tests/test_d05_g05.py::test_d05_g05_n06_public_input_cannot_override_server_generated_levels | 公开请求替用户设置 self_declared 高分/伪造 manual_review 以外来源 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g05.jsonl#T-D05-G05-N06 |
| T-D05-G05-B01 | G05 | §8.6 | 边界 | ID 级验收 | apps/api/tests/test_d05_g05.py::test_d05_g05_b01_zero_four_null_boundaries | 自评 0、4、NULL 各自组合；manual_review 两维 NULL/0/4 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g05.jsonl#T-D05-G05-B01 |
| T-D05-G05-B02 | G05 | §8.6 | 边界 | ID 级验收 | apps/api/tests/test_d05_g05.py::test_d05_g05_b02_rule_output_independent_of_other_inputs | 修改 `m1-assessments-1.0` 规则输入外的任何证据/P2/时间/目录 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g05.jsonl#T-D05-G05-B02 |
| T-D05-G05-I01 | G05 | §8.6 | 集成 | ID 级验收 | apps/api/tests/test_d05_g05.py::test_d05_g05_i01_m3_reads_four_source_candidates_and_thresholds | 新修订确认后 M3 读取 `level_evaluation_json.candidates[]` | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g05.jsonl#T-D05-G05-I01 |
| T-D05-G05-I02 | G05 | §8.6 | 集成 | ID 级验收 | apps/api/tests/test_d05_g05.py::test_d05_g05_i02_non_user_evidence_does_not_promote_levels | 仅 `git_metadata`/`system_verified`/`agent_reported`/`context` 证据的技能 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g05.jsonl#T-D05-G05-I02 |
| T-D05-G06-P01 | G06 | §9.6 | 正向 | ID 级验收 | apps/api/tests/test_d05_g06.py::test_d05_g06_p01_legal_date_shapes_and_derived_fields | 合法日期对/月份精度/至今/结束未知/开始未知/目标日期分别创建修订 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g06.jsonl#T-D05-G06-P01 |
| T-D05-G06-P02 | G06 | §9.6 | 正向 | ID 级验收 | apps/api/tests/test_d05_g06.py::test_d05_g06_p02_year_1000_and_9999_boundaries | 年份 1000-01-01 与 9999-12-31（day/month） | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g06.jsonl#T-D05-G06-P02 |
| T-D05-G06-P03 | G06 | §9.6 | 正向 | ID 级验收 | apps/api/tests/test_d05_g06.py::test_d05_g06_p03_four_state_case_set_matches_d01 | 四状态用例集（D01 §10 示例） | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g06.jsonl#T-D05-G06-P03 |
| T-D05-G06-N01 | G06 | §9.6 | 反向 | — | tests/test_p3_m1_pure.py::test_parse_date_year_out_of_range_first | 年份 0999/0000/小于 1000 | PASS | docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G06-N02 | G06 | §9.6 | 反向 | — | tests/test_p3_m1_pure.py::test_parse_date_format_or_calendar_rejected_without_strip; test_date_precision_pair_and_month_first_day | 日期格式非法/不存在日期（2026-02-30、非闰年 2/29、月份 13）/month 非 01 日/带时间/`YYYY-MM` | PASS | docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G06-N03 | G06 | §9.6 | 反向 | ID 级验收 | apps/api/tests/test_d05_g06.py::test_d05_g06_n03_date_precision_and_current_pairs_rejected | date/precision 不成对；is_current=true 带 end_date/precision | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g06.jsonl#T-D05-G06-N03 |
| T-D05-G06-N04 | G06 | §9.6 | 反向 | ID 级验收 | apps/api/tests/test_d05_g06.py::test_d05_g06_n04_definite_invalid_matrix_api_and_db_check | 确定非法（start_min > end_max）多种精度组合 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g06.jsonl#T-D05-G06-N04 |
| T-D05-G06-N05 | G06 | §9.6 | 反向 | ID 级验收 | apps/api/tests/test_d05_g06.py::test_d05_g06_n05_m3_snapshot_date_context_tamper_rejected | 任意 M3 入口篡改 date_context 顺序/状态/补日期 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g06.jsonl#T-D05-G06-N05 |
| T-D05-G06-B01 | G06 | §9.6 | 边界 | — | tests/test_p3_m1_pure.py::test_derive_date_order_states | 跨精度重叠（month-month 同月、day-month 同月、month-day 同月） | PASS | docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G06-B02 | G06 | §9.6 | 边界 | ID 级验收 | apps/api/tests/test_d05_g06.py::test_d05_g06_b02_leap_year_and_month_end_interval | 闰年 2024-02-29 / 非闰 2025-02-29；月末区间 2026-09-month [09-01,09-30] | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g06.jsonl#T-D05-G06-B02 |
| T-D05-G06-B03 | G06 | §9.6 | 边界 | ID 级验收 | apps/api/tests/test_d05_g06.py::test_d05_g06_b03_missing_start_priority_and_no_inference | `start_date=NULL` + is_current=true/end 存在各组合 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g06.jsonl#T-D05-G06-B03 |
| T-D05-G06-B04 | G06 | §9.6 | 边界 | — | tests/test_p3_m1_pure.py::test_parse_date_valid; test_parse_date_year_out_of_range_first; test_parse_date_format_or_calendar_rejected_without_strip | 年份优先校验顺序矩阵：`0000-01-01`、`0999-12-31`、`1000-01-01`、`9999-12-31`、`2026-02-30`、`0000-13-01` | PASS | docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G06-B05 | G06 | §9.6 | 边界 | — | tests/test_p3_m1_pure.py::test_parse_date_format_or_calendar_rejected_without_strip; test_parse_date_valid | ASCII 与年份上界格式矩阵（R1.2 / R12-06）：`10000-01-01`、`10000-13-01`、全角数字 `２０２６-０１-０１`、阿拉伯-印度数字 `٢٠٢٦-٠١-٠١`、`+2026-01-01`、`2026-1-1`、`026-01-01`、正常 ASCII `2026-01-01`（含 `0000-01-01`、`0999-12-31` 对照） | PASS | docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G06-B06 | G06 | §9.6 | 边界 | ID 级验收 | apps/api/tests/test_d05_g06.py::test_d05_g06_b06_full_string_match_matrix_api_and_service | 日期完整字符串匹配矩阵（R1.3 / R13-03）：`2026-01-01`、`2026-01-01\n`、`2026-01-01\r\n`、`\n2026-01-01`、` 2026-01-01`、`2026-01-01 `（经 API JSON 字符串与 Service 直接调用两条路径） | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g06.jsonl#T-D05-G06-B06 |
| T-D05-G06-I01 | G06 | §9.6 | 集成 | ID 级验收 | apps/api/tests/test_d05_g06.py::test_d05_g06_i01_four_state_m1_to_m3_confirm_snapshot_reproducible | 创建含全四状态的 M1 修订→M3 生成→确认→快照读取 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g06.jsonl#T-D05-G06-I01 |
| T-D05-G06-I02 | G06 | §9.6 | 集成 | ID 级验收 | apps/api/tests/test_d05_g06.py::test_d05_g06_i02_d04_web_formatting_for_dates_and_four_states | D04 格式化（实现后）对 P3 日期字段/四状态展示 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g06.jsonl#T-D05-G06-I02 |
| T-D05-G07-P01 | G07 | §10.9 | 正向 | DB 集成/静态 | tests/test_p3_migrations.py::test_p01_stepwise_upgrade_exact_tables | 从 0006 逐级升级 0007→0008→0009 | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G07-P02 | G07 | §10.9 | 正向 | DB 集成/静态 | tests/test_p3_migrations.py::test_p02_upgrade_head_twice_idempotent | `upgrade head` 连续执行两次 | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G07-P03 | G07 | §10.9 | 正向 | DB 集成/静态 | tests/test_p3_migrations.py::test_p03_stepwise_downgrade_roundtrip_keeps_p1_p2 | 逐级 downgrade 0009→0008→0007→0006 再 upgrade | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G07-P04 | G07 | §10.9 | 正向 | DB 集成/静态 | tests/test_p3_migrations.py::test_p04_compare_metadata_zero_diff | `compare_metadata` head 对比 `Base.metadata` | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G07-P05 | G07 | §10.9 | 正向 | DB 集成/静态 | tests/test_p3_migrations.py::test_p05_exact_introspection | 精确 introspection：30 表列类型/可空/无 server_default/FK RESTRICT/约束与索引名/部分唯一索引 | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G07-P06 | G07 | §10.9 | 正向 | DB 集成/静态 | tests/test_p3_migrations.py::test_p06_guard_rejects_other_database | 迁移只使用 `workbench_test`/统一守卫；尝试指向 workbench_other 或注入 t1_6b 路径 | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G07-P07 | G07 | §10.9 | 正向 | — | tests/test_p3_g07_lifecycle_drill.py::test_g07_p07_seed_import_and_empty_catalog_boundary | 种子导入（内部）与空表迁移边界 | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G07-P08 | G07 | §10.9 | 正向 | DB 集成/静态 | tests/test_p3_migrations.py::test_p08_p09_and_n08_n12_required_levels_matrix; tests/test_p3_g07_lifecycle_drill.py::test_g07_p08_p09_n08_n12_service_level_matrix | 非 `requirement_unresolved` 项 `required_theory_level`/`required_practice_level` 取 1..4 边界值（1/4）；`requirement_unresolved` 两项 NULL | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G07-P09 | G07 | §10.9 | 正向 | DB 集成/静态 | tests/test_p3_migrations.py::test_p08_p09_and_n08_n12_required_levels_matrix; tests/test_p3_g07_lifecycle_drill.py::test_g07_p08_p09_n08_n12_service_level_matrix | DB 直接 INSERT（绕过 Service）`requirement_unresolved` 项 `required_theory_level=NULL` 且 `required_practice_level=NULL`；同构造经 Service/生成器生成 `requirement_unresolved`；对照组 `requirement_unresolved` 理论=3 实践=NULL、理论=NULL 实践=3、理论=3 实践=3 | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G07-N01 | G07 | §10.9 | 反向 | DB+Service 全矩阵 | apps/api/tests/test_d05_g07_n01.py::test_d05_g07_n01_service_and_db_check_consistency_matrix | 修改 0007–0009 任何 CHECK 允许/禁止值（系统日期越界/年份/rule tuple/kind target/重复唯一等） | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g07.jsonl#T-D05-G07-N01; docs/p3/evidence/P3_1_v1.2/phase2_pytest.txt |
| T-D05-G07-N02 | G07 | §10.9 | 反向 | DB 集成/静态 | tests/test_p3_migrations.py::test_n02_p3_migrations_scope_static | 尝试在 P3 迁移中创建额外表/列/触发器或修改 P1/P2 表 | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G07-N03 | G07 | §10.9 | 反向 | DB 集成/静态 | tests/test_p3_migrations.py::test_n03_fk_restrict_blocks_parent_deletes | 绕过公开输入直接构造 P2/P1/M3 FK 引用或删除父行 | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G07-N04 | G07 | §10.9 | 反向 | — | tests/test_p3_g07_lifecycle_drill.py::test_g07_n06_n07_b01_b02_b03_export_and_clear_drill | 导出范围测试：多 owner 合成数据 | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt；事务内只读导出范围/清单哈希演练（未新增公开端点） |
| T-D05-G07-N05 | G07 | §10.9 | 反向 | — | tests/test_p3_g07_lifecycle_drill.py::test_g07_n05_no_public_export_or_clear_endpoints | 导出期间尝试调用公开导出端点 | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G07-N06 | G07 | §10.9 | 反向 | — | tests/test_p3_g07_lifecycle_drill.py::test_g07_n06_n07_b01_b02_b03_export_and_clear_drill | 受控清除顺序测试：先删父行/乱序/直接尝试 P2 删除 | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt；§10.8 顺序删除与乱序 FK RESTRICT 探针（事务回滚，无持久删除） |
| T-D05-G07-N07 | G07 | §10.9 | 反向 | — | tests/test_p3_g07_lifecycle_drill.py::test_g07_n06_n07_b01_b02_b03_export_and_clear_drill | 清除事务中人为注入失败（中途 SQL 错/校验失败） | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt；嵌套事务注入失败后计数不变、可重试 |
| T-D05-G07-N08 | G07 | §10.9 | 反向 | DB 集成/静态 | tests/test_p3_migrations.py::test_p08_p09_and_n08_n12_required_levels_matrix; tests/test_p3_g07_lifecycle_drill.py::test_g07_p08_p09_n08_n12_service_level_matrix | 直接 INSERT/UPDATE 非 `requirement_unresolved` 项等级为 0 / 5 / NULL；Service/生成器尝试输出 0 值 | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G07-N09 | G07 | §10.9 | 反向 | DB 集成/静态 | tests/test_p3_migrations.py::test_p08_p09_and_n08_n12_required_levels_matrix; tests/test_p3_g07_lifecycle_drill.py::test_g07_p08_p09_n08_n12_service_level_matrix | DB 直接 INSERT/UPDATE（绕过 Service）非 `requirement_unresolved` 项：`required_theory_level=NULL`、`required_practice_level=3`（其余字段合法） | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G07-N10 | G07 | §10.9 | 反向 | DB 集成/静态 | tests/test_p3_migrations.py::test_p08_p09_and_n08_n12_required_levels_matrix; tests/test_p3_g07_lifecycle_drill.py::test_g07_p08_p09_n08_n12_service_level_matrix | 直接 INSERT/UPDATE 非 `requirement_unresolved` 项：`required_theory_level=3`、`required_practice_level=NULL` | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G07-N11 | G07 | §10.9 | 反向 | DB 集成/静态 | tests/test_p3_migrations.py::test_p08_p09_and_n08_n12_required_levels_matrix; tests/test_p3_g07_lifecycle_drill.py::test_g07_p08_p09_n08_n12_service_level_matrix | 直接 INSERT/UPDATE 非 `requirement_unresolved` 项：`required_theory_level=NULL`、`required_practice_level=NULL` | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G07-N12 | G07 | §10.9 | 反向 | DB 集成/静态 | tests/test_p3_migrations.py::test_p08_p09_and_n08_n12_required_levels_matrix; tests/test_p3_g07_lifecycle_drill.py::test_g07_p08_p09_n08_n12_service_level_matrix | 0/5 数据库拒绝矩阵（R1.2 / R12-01）：非 `requirement_unresolved` 项 (theory,practice) ∈ {(0,3),(3,0),(5,3),(3,5),(0,0),(5,5)} 直接 INSERT/UPDATE（绕过 Service） | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G07-B01 | G07 | §10.9 | 边界 | — | tests/test_p3_g07_lifecycle_drill.py::test_g07_n06_n07_b01_b02_b03_export_and_clear_drill（范围/计数/空/仅 M1/混合/多 active 演练） | 30 表精确集合；空表/仅 M1/仅 M3/混合数据清除；多 active 画像 owner | BLOCKED | 阻塞：清除范围与计数演练通过；备份与数据库外运维审计档案未实现（P3.0/P3.1 不建备份系统/审计表）。可恢复条件：独立审批的备份/审计运维流程落地后补验。阶段三批准（本会话，2026-12-20T22:35+08:00）：用户明确排除 P3.1，保持 BLOCKED；责任主体=项目负责人；后续验收阶段=P3.2 或 M4 之前的运维阶段；证据 docs/p3/evidence/P3_1_v1.2/phase3_approval.md。 |
| T-D05-G07-B02 | G07 | §10.9 | 边界 | — | tests/test_p3_g07_lifecycle_drill.py::test_g07_n06_n07_b01_b02_b03_export_and_clear_drill（哈希/个人数据清除断言） | 清除后 P1/P2/M2/目录内容哈希对比 | BLOCKED | 阻塞：P1/P2/M2/目录哈希一致与个人数据清除断言通过；运维审计档案未实现，无法验证“审计不含个人正文”。可恢复条件：同 B01。阶段三批准（本会话，2026-12-20T22:35+08:00）：用户明确排除 P3.1，保持 BLOCKED；责任主体=项目负责人；后续验收阶段=P3.2 或 M4 之前的运维阶段；证据 docs/p3/evidence/P3_1_v1.2/phase3_approval.md。 |
| T-D05-G07-B03 | G07 | §10.9 | 边界 | — | apps/api/tests/test_d05_g07_b03.py::test_d05_g07_b03_data_lifecycle_matrix | 数据生命周期矩阵（R1.3 / R13-02、R13-04）：正常运行观察自动清理；经 PO 与架构师批准清除 owner 后检查 M1/M3 个人数据图与对应 P3 幂等记录；再检查 M2 共享数据与 M2-09 ledger；检查 M3 快照 `review_note` 副本；比对 P1/P2/M2 源数据哈希与计数；检查导出副本 | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g07.jsonl#T-D05-G07-B03; docs/p3/evidence/P3_1_v1.2/phase4_pytest.txt；阶段四合成夹具：M2-09 review 完整 {rows,summary} 含 review_note 与 ledger 一致/重放一致；M3-07 快照 rejected_candidates review_note 副本；3s 运行期观察+启动 reconcile 不改 DB；多 owner 事务内清除回滚、M2 共享行/ledger、P1/P2 哈希与导出副本不变 |
| T-D05-G07-N13 | G07 | §10.9 | 反向（静态交叉引用） | — | tests/test_p3_g07_lifecycle_drill.py::test_g07_n13_static_cross_reference | 静态交叉引用测试（R1.4 / R14-01～R14-03）：扫描 §2.1 I-01、§10.7、§10.8、§10.9 及 P3.1 静态交付物（路由表/Repository 接口/迁移 DDL 中的 DELETE/级联） | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G07-I01 | G07 | §10.9 | 集成 | — | apps/api/tests/test_d05_g07_i01.py::test_d05_g07_i01_full_chain_drill | 合成数据全量迁移升级+种子导入+导出/清除设计演练（用户本会话独立授权） | PASS | docs/p3/evidence/P3_1_v1.2/id_logs/g07.jsonl#T-D05-G07-I01; phase5_pytest.txt; phase5_approval.md; phase5_report.md；guarded migration head 0009 + seed 幂等导入；导出 manifest 哈希/计数一致且重复确定；合成审批/审计/验证链完整（audit 无哨兵）；单事务清除后 owner B 不变、M2 共享行/ledger 与 P1/P2/M2 哈希不变；SAVEPOINT 恢复后按清除档案重放删除计数与清后状态一致；外层事务回滚 |
| T-D05-G07-I02 | G07 | §10.9 | 集成 | DB 集成/静态 | tests/test_migration_0002..0006.py（全部通过）+ tests/test_p3_migrations.py（10 passed） | 现有 P2 迁移测试在 0007–0009 加入后运行（P3.1 兼容重构后） | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt |

## 本轮复测说明（修复任务 v1.0，2026-12-20）

- 本轮环境探测：Docker daemon 未运行，`127.0.0.1:5432` 连接拒绝，PostgreSQL `workbench_test` 不可用；未连接任何数据库。
- 实测后端全量 pytest：351 passed, 296 skipped, 1 warning（skip 为 DB 不可用跳过）；P3 六文件子集：72 passed, 39 skipped。
- 本轮未重跑 G07 数据库迁移/清除演练，台账中 G07 结果保持历史登记；其余 D05 项保持 NOT RUN/BLOCKED，未达到 137/137 PASS。
- 详细执行记录见 `docs/p3/P3_1_REPAIR_EXECUTION_REPORT_v1.0.md`。


## 本轮复测说明（v1.1，2026-12-20）

- 基线 commit：`4bf83a845018ef8871174fcfbf76e9f89da3f21d`（工作树含本轮未提交修改；未执行任何 Git 写操作）。
- 环境：PostgreSQL 17.12，只连接 `workbench_test`；Node v26.15.0 / npm 12.2.3；Python 3.13.16 / pytest 8.4.2 / ruff 0.17.7 / mypy 2.4.1。
- 命令与真实结果：
  - `apps/api/.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider` → **652 passed, 1 warning, 0 failed, 0 skipped**，退出码 0（日志 `docs/p3/evidence/P3_1_v1.1/full_pytest.txt`）。
  - `pytest -q tests/test_p3_migrations.py tests/test_p3_g07_lifecycle_drill.py` → **15 passed, 1 warning**，退出码 0（`docs/p3/evidence/P3_1_v1.1/g07_pytest.txt`）。
  - ruff check app tests / ruff format --check app / mypy app → 退出码 0（`ruff_check_app_tests.txt`、`ruff_format_check_app.txt`、`mypy_app.txt`）。
- 本轮新增 G07 覆盖（真实测试节点见各行）：
  - 新增 `tests/test_p3_g07_lifecycle_drill.py`（5 个节点）：P07 种子/空目录边界；P08/P09/N08–N12 的 Service 1..4 自检与 422 不落库/不写 ledger；N04 事务内只读导出范围/清单哈希；N05 无公开导出/清除端点；N06/N07/B01/B02 受控清除顺序、乱序 FK RESTRICT、失败回滚、空/仅 M1/混合/多 active 范围与 P1/P2/M2 哈希不变；N13 静态交叉引用；B03 部分演练。
  - `app/services/gap_analyses.py` 增加生成期 required level 1..4 自检（C1/R1.2 Service 侧缺失修复），否则 P08/P09/N08–N12 的 Service 断言无法通过。
- 明确未做 ID 级验收的组：G01–G06 共 110 项中 105 项保持 `NOT RUN`；其功能由 `test_p3_profiles_api.py` / `test_p3_skills_api.py` / `test_p3_gap_api.py` / `test_p3_gap_pure.py` / `test_p3_m1_pure.py` 等实现测试覆盖并全部通过，但这些节点并非逐 ID 设计的验收断言，故不登记 PASS。
- G07 剩余 BLOCKED：N01（仅 DB 代表性 CHECK，服务层同集合全矩阵未建）、B01/B02（备份与数据库外运维审计档案未实现）、B03（缺 M2-09 review_note ledger 与 M3 快照 review_note 副本合成夹具及运行期观察）；I01 保持 NOT RUN（未来事项，不在 P3.1 授权范围）。
- 未修改冻结设计、Registry v1.18、Freeze Manifest、GOV06/07、D01–D05 正文；未新增公开导出/清除端点或 Repository 删除原语；未读取/提交 `.env`/密钥。

## 阶段四补执行说明（2026-12-21）

- 执行命令：`cd apps/api && .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider --basetemp="D:/Project/AI Career Workbench/.scratch/bt_d05" tests/test_d05_g07_b03.py` → **1 passed, 1 warning，退出码 0**（约 6s；原始输出 `docs/p3/evidence/P3_1_v1.2/phase4_pytest.txt`；结构化证据 `id_logs/g07.jsonl#T-D05-G07-B03`）。
- 新增 `apps/api/tests/test_d05_g07_b03.py::test_d05_g07_b03_data_lifecycle_matrix`：M2-09 review 完整 `{rows, summary}` 响应/ledger 含 `review_note` 与重放一致；M3 快照 `review_note` 副本保留与范围；启动 reconcile + 3s 运行期观察无自动清理；多 owner 事务内清除回滚、M2 共享行/ledger、P1/P2/M2 哈希与导出副本不变。
- 统计更新：全量 137 项 = **PASS 134 / FAIL 0 / BLOCKED 2 / NOT RUN 1**（G07 27 项 = PASS 24 / BLOCKED 2（B01、B02）/ NOT RUN 1（I01））。
- 提交状态：阶段一/二 v1.2 变更提交 `4227afd`；阶段四变更（测试与证据）提交 `6e6b0b6`。证据索引见 `docs/p3/evidence/P3_1_v1.2/phase4_report.md`。

## 阶段三排除登记说明（本会话，2026-12-20T22:35+08:00）

- 用户在本会话批准：G07-B01/B02 相关能力「明确排除 P3.1，保持 BLOCKED」；责任主体=项目负责人；后续验收阶段=P3.2 或 M4 之前的运维阶段。
- 排除依据：P3.0/P3.1 不建生产备份系统/审计表/清除运维功能；不得用事务内回滚日志替代数据库外备份或运维审计档案；现有清除范围/哈希断言通过但不满足 B01/B02 PASS 条件。
- 批准记录：`docs/p3/evidence/P3_1_v1.2/phase3_approval.md`。统计保持 PASS 134 / FAIL 0 / BLOCKED 2 / NOT RUN 1。

## 阶段四复测说明（本会话，2026-12-20T22:39+08:00）

- 命令：`cd apps/api && .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider --basetemp="D:/Project/AI Career Workbench/.scratch/bt_d05" tests/test_d05_g07_b03.py` → **1 passed, 1 warning in 6.74s，退出码 0**；原始输出 `phase4_pytest.txt`（已更新）；结构化证据 `id_logs/g07.jsonl` 追加一条 `T-D05-G07-B03` PASS（current_database=workbench_test，server_version=17.12）。
- 统计不变：PASS 134 / FAIL 0 / BLOCKED 2 / NOT RUN 1；未改实现代码、前端、迁移或断言。

## 阶段五执行说明（本会话，2026-12-20T22:49+08:00）

- 授权记录：`docs/p3/evidence/P3_1_v1.2/phase5_approval.md`（合成数据范围=workbench_test 内新随机 owner 合成夹具，不重置 public schema；备份/恢复责任=项目负责人，以事务内 SAVEPOINT 回滚+内存逻辑快照模拟；审批人=本会话用户（项目负责人）；演练窗口=本会话一次性演练）。
- 命令：`cd apps/api && .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider --basetemp="D:/Project/AI Career Workbench/.scratch/bt_d05" tests/test_d05_g07_i01.py` → **1 passed, 1 warning in 2.29s，退出码 0**（`phase5_pytest.txt`；结构化证据 `id_logs/g07.jsonl#T-D05-G07-I01`）。
- 覆盖：guarded 迁移到 head 0009（workbench_test）；种子导入两次幂等；M2 映射评审含 review_note 哨兵与 M3 快照副本；导出 manifest 哈希/计数一致且重复确定；合成审批/审计/验证链完整且审计无哨兵；owner A 单事务清除（按 §10.8 顺序）、owner B 不变、M2 共享行/ledger 与 18 张非个人表哈希不变；SAVEPOINT 恢复（逻辑快照一致）后按清除档案重放，删除计数与清后状态一致；外层事务回滚后数据恢复。
- 过程：首轮测试脚本把第二个 ambiguous 行误用 approve 触发 409 invalid_state_transition（测试脚本缺陷，非产品缺陷）；修正为所有 ambiguous 行 reject（仅首行带 note）后通过；未改实现/断言。
- 统计更新：全量 137 项 = **PASS 135 / FAIL 0 / BLOCKED 2 / NOT RUN 0**（G07 27 项 = PASS 25 / BLOCKED 2（B01、B02）/ NOT RUN 0）。
- 边界：本演练为事务内合成设计演练，不新增生产导出/清除/备份/审计能力；不构成 B01/B02 补验（B01/B02 仍按阶段三批准保持 BLOCKED）；不宣布全量验收，不授权 M4。
- 提交状态：阶段五新增/更新已提交 `dc80d54`；交接文档 v2.5 重命名提交 `0fa9bb4`。

## 阶段五后全量回归与质量门复跑（本会话，2026-12-20T23:27+08:00）

- 全量后端 pytest：`cd apps/api && .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider --basetemp="D:/Project/AI Career Workbench/.scratch/bt_full" tests` → **760 passed, 2 warnings in 186.38s，退出码 0**（`full_backend_pytest_after_phase5.txt`）；较阶段一后 758 passed 增加 2（阶段四 B03 + 阶段五 I01），0 failed，无回归。
- `ruff format --check app` → 96 files already formatted，退出码 0（`ruff_format_check_app.txt`）；`mypy app` → Success: no issues found in 96 source files，退出码 0（`mypy_app.txt`）。
- `ruff check app tests` → **退出码 1，Found 792 errors**（E501 733、F401 17、B007 11、E702 10、F841 10、I001 5、B023 3、B905 2、UP042 1）；`apps/api/tests/test_d05_g07_i01.py` 0 报错；同命令在阶段五前提交 12c42eb 的临时 worktree 复测同为 792 errors，非阶段五引入；属阶段一至四测试的既有 lint 欠账（v1.1 后未重跑）。质量门未全绿，按实测登记，未改代码/断言（`ruff_check_app_tests.txt`；汇总 `phase5_quality_gate_summary.md`）。
