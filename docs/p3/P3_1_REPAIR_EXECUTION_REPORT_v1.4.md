# P3.1 验收候选证据整改与签收准备 — 执行报告 v1.4

- 完成时间：2026-12-21（Asia/Shanghai）
- 任务书：`D:/Download/P3_1_ACCEPTANCE_CANDIDATE_REMEDIATION_TASKBOOK_v1.0.md`（11,248 bytes，SHA-256 `f7871373fad11fc4451eb60d6f96ca040842581ab208c9758e315b9213999638`）
- 审阅输入：`P3_1_FINAL_ACCEPTANCE_EVIDENCE_PACKAGE_v1.3_2026-12-21.zip`（SHA-256 `d86b4a36b0e9e9c988dfe0e0af587b6cb0bddd5e210ba5769731249d769ce23b`）
- 执行起点：`fc9658be543a212922c4d563d5cc201a580f8dd5`（main）+ v1.3 未提交工作树；本轮未执行 git 写操作，HEAD 未变。
- 本轮工作树（完成后实测）：11 modified tracked + 87 untracked（上一轮 10 + 1：`apps/api/tests/conftest.py` 新增 hook；新增未跟踪含 `apps/api/tests/test_d05_evidence_recorder.py`、`docs/p3/evidence/P3_1_v1.4/` 等）。
- 结论：本轮完成 P0 证据记录器整改、P0 上游逐断言可追溯性补档、P0 G07-N01 118 行复核和 P1 授权/代码身份收束，提交 PO / Architecture Owner 再审。**不宣布验收通过，不授权 M4。**

## 0. 数字口径更正（必读）

- 正确口径：**D01 63 + D02 69 + D04 53 = 185**（D01/D02/D04 上游设计 ID）；**D03 94 单列**；**四份设计合计 279**。D05 137 另立，各矩阵不累加。
- 上一轮 v1.1 回执/交付索引、v1.3 报告/状态 v6.0/交接 v2.9 等文档中把 `D01 63 + D02 69 + D03 94 + D04 53` 写作 `= 185/185 PASS` 是算术混写（应 = 279）。历史原件不改字节，以本版新文档口径为准。
- 本轮所有新版本文档统一按：D01 63 / D02 69 / D04 53（185）；D03 94；全上游 279。各自四态均为 PASS 100% / FAIL 0 / BLOCKED 0 / NOT RUN 0（详见矩阵 v1.1 与 D03 ledger v1.1）。

## 1. P0 — 证据记录器及归档不变性（apps/api/tests/d05_support.py v2.0）

| 原问题 | 整改 |
|---|---|
| 未设 D05_EVIDENCE_DIR 时默认追加 v1.3/id_logs，普通 pytest 污染历史归档 | `resolve_evidence_target`：未设时只写 pytest 本次 temp 目录（<basetemp>/d05-evidence-default，mode=temporary），绝不写 v1.1–v1.3 归档 |
| evidence_paths 硬编码 v1.3/id_logs | 按实际 target 计算（`evidence_path_for` → `docs/p3/evidence/P3_1_v1.4/id_logs/g01.jsonl#T-D05-G01-P01`）；另附 `_session.json` 与 `_run_id.txt` |
| _STATE["env"] 跨节点继承、workbench_test_only 恒 true | 每节点 `reset_node_state()`；记录时对 Engine 实时 `current_database()/SHOW server_version` 探测；`workbench_test_only` 由实测结果计算；错误数据库 RuntimeError（fail closed）；无 engine 时 mode=offline |
| teardown 失败无法反映、skip 被当 FAIL 二分 | `pytest_runtest_logfinish`（conftest.py）在 setup/call/teardown 全协议后 finalize；`classify_node_outcome` 输出 pytest_outcome / ledger_state / phase：PASS、FAIL、SKIP→NOT RUN、SETUP_ERROR→BLOCKED、TEARDOWN_FAIL→FAIL；`exit_code: null`（节点结果与进程退出码分开） |
| 默认 code_identity 可写 unknown；worktree 标签不是内容指纹 | `code_identity()` 结构：head 完整 40 位 + branch + tracked_file_count=550 + tracked_snapshot_sha256=`0ce3d8da...c63`（对 git ls-files 全文排序摘要）+ worktree_dirty + worktree_status_sha256 |

- 新增记录器自测 `apps/api/tests/test_d05_evidence_recorder.py`：**8 passed, 1 warning, 0.31s, exit 0**（`remediation_recorder_selftests.txt`）覆盖：默认 temp 不触归档、显式新目录需 D05_RUN_ID、拒绝冻结目录、实际证据路径、四态映射（setup/call/teardown/skip）、env 不继承、code identity。
- 归档前后：v1.2 + v1.3 共 126 个文件哈希 **sorted 逐行一致，zero drift**（`remediation_archive_before.sha256` / `remediation_archive_after.sha256` / `remediation_archive_compare.txt`）；历史 16 FAIL 与首轮 E2E FAIL 原处保留。
- 全量 pytest 复跑（新记录器，workbench_test）：**768 passed, 3 warnings, 178.85s, exit 0**（`remediation_full_pytest.txt`）。768 = 760 + 8 个记录器自测；收集数变化已如实报告。首次尝试 767 passed / 1 failed（新增自测没清 D05_RUN_ID）已保留（`remediation_full_pytest_attempt1.txt`、`id_logs_attempt1/`）；修自测后 768 passed。
- v1.4 新 id_logs：108 条、108 唯一 D05 ID、108 PASS；每条 schema_version 2.0、environment.mode=db、workbench_test_only=true（`docs/p3/evidence/P3_1_v1.4/id_logs/`）。

## 2. P0 — 上游独立验收的逐断言可追溯性（279 行）

- 已产出 `P3_1_UPSTREAM_ACCEPTANCE_MATRIX_v1.1.md`（D01 63 + D02 69 + D04 53 = 185）与 `P3_1_D03_94_TEST_LEDGER_v1.1.md`（D03 94）；四份设计合计 279，分别四态：185 PASS / 94 PASS / 279 PASS，FAIL 0、BLOCKED 0、NOT RUN 0。
- 每行补充：冻结原文/期望、节点 `file::node[param]` 全名、断言定位（行号/函数内 case 名）、源文件 SHA-256、实际 run_id / 原始节点状态、证据引用、判定。
- 补档来源：本轮全量 run_id `P3.1-v1.4-FULL-20261221-01`（768 passed，含全部上游节点）；分组定向复跑：D01 `P3.1-v1.4-D01-20261221-01` 76 passed、D02 11 passed、D03 14 passed（`remediation_upstream_d01_rerun.txt` 等，逐节点 JSON 见 `remediation_upstream_node_results.jsonl`）。
- 逐 ID 审阅差异与覆盖缺口表：`P3_1_ID_TRACEABILITY_GAP_TABLE_v1.0.md`（逐条列 D01 T-F01 15 行共用两节点、D02 T-D02-I1～I8、D03 94 行、D04 T-D04-F01-P1/B3 的核查处，含处置与残留）。

## 3. P0 — G07-N01 Service/生成器对应关系（118 行）

- 已产出 `P3_1_G07_N01_118_ROW_EVIDENCE_v2.0.md` 与同名 JSON：118 行逐条列出 DB case 唯一标识、非法值、实际报错约束名/合法边界、6 个蕴含项表达与验证；区分覆盖类型（直接 / 共享校验 / 内部构造 / 推导）并给 run_id 与实际证据。
- 复核指出的反例已更正：`ck_career_goals_sort_order` 的 sort_order_negative 实际变更的是 education_records.0.sort_order 不是 career_goals.0.sort_order → 原表该行的 Service 对应标注列为 **未证实（OPEN）**，不得以组级结果分发 PASS。
- 未完成的 Service 逐行对应（共享校验器调用路径、逐字段/逐模型补测、内部/派生约束合法构造）在覆盖缺口表中按 OPEN 保留；不宣称已闭环，N01 的完整四态以最新复核记录为准（不把未证实部分计 PASS）。

## 4. P1 — 授权、候选身份与证据链收束

- 批准原件已随本轮收录并给 hash：`docs/p3/evidence/P3_1_v1.2/phase3_approval.md`（`e1a4915a...e41`）、`phase5_approval.md`（`2142aa1f...d78`）；本轮 `docs/p3/evidence/P3_1_v1.4/authorization/` 为原字节副本。G07-B01/B02 继续 BLOCKED（项目负责人，P3.2 或 M4 前）；I01 保留合成/SAVEPOINT 模拟边界。
- 授权时间限制（原样保留，不补造）：首轮日志 22:49+08，记录 23:05+08，实际授权时间 **unknown**；无原始用户批准消息可取得 → 交项目负责人/Architecture Owner 明示确认。`P3_1_AUTHORIZATION_RECORD_v1.0.md` 已列。
- `phase1_fix_rerun.txt` 原件随包收录（`eef0f2e3...2747`）；原始四项 FAIL 输出已报告丢失，保持该限制，不重造。warning 记录保留：本轮 3 warnings = StarletteDeprecationWarning + pydantic UnsupportedFieldAttributeWarning `limit`/`body` 两处 alias（见 `remediation_warnings.txt`），未证明风险消失，不签无风险结论。
- 代码身份：`P3_1_CODE_IDENTITY_MANIFEST_v1.0.md` + `.json`（完整 HEAD `fc9658be...`、受跟踪源树文件数 550、tracked_snapshot_sha256 `0ce3d8da...c63`、11 modified tracked 文件 SHA-256、目标新增文件清单、依赖锁摘要 `requirements.lock` / package.json / package-lock.json）。未获 git 授权 → 只出只读清单，未提交。
- 证据链边界：MANIFEST 只列载荷（不含自身与 SHA256SUMS）；SHA256SUMS 覆盖 载荷 + MANIFEST，不含自身；最终 zip SHA-256 由外部 `.zip.sha256` 侧车给出（避免循环哈希）。

## 5. 最终回归与质量门（本轮实测）

| 检查 | 结果 | 证据 |
|---|---|---|
| 全量 API pytest | 768 passed, 3 warnings, 178.85s, exit 0 | remediation_full_pytest.txt |
| ruff check app tests / ruff check . / ruff format --check app / mypy app | 全 exit 0 | remediation_quality_gate.txt |
| gen:i18n / check:i18n / typecheck:web / lint:web / build:web | 全 exit 0 | remediation_web_gate.txt |
| node --test | 18 pass / 0 fail | remediation_d04_node_test.txt |
| D01 / D02 / D03 定向复跑 | 76 / 11 / 14 passed | remediation_upstream_*_rerun.txt |
| recorder selftests | 8 passed | remediation_recorder_selftests.txt |
| 归档哈希 | 126 files zero drift | remediation_archive_compare.txt |

- Web E2E（浏览器）本轮未重跑：本轮只改 API 测试记录器与测试、未改 Web 应用代码；沿用 v1.3 `phaseE_ui_e2e.log`（97 PASS / 0 FAIL，104 API requests）与 `phaseE_ui_empty.log`（6 PASS / 0 FAIL）。这是本轮未执行项，如实标注。
- 残余：G07-B01/B02 仍 BLOCKED；N01 部分 Service 对应 OPEN；I01 授权时间 unknown；未做 git 提交。

## 6. 交付

见 `P3_1_ACCEPTANCE_CANDIDATE_REMEDIATION_DELIVERY_RECORD_v1.0.md`（本轮交付索引）与 `docs/p3/evidence/P3_1_v1.4/remediation_evidence_list_v1.4.md`。
下一停止点：提交 PO / Architecture Owner 复核。不宣布验收通过。
