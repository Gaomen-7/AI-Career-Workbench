# P3.1 阶段 D 报告 — 独立上游验收 v1.0

- 完成时间：2026-12-21（Asia/Shanghai）
- 依据：`D:/Download/P3_1_FINAL_ACCEPTANCE_TASKBOOK_v1.0.md` §5 阶段 D（第 54–68 行）。
- 结论：阶段 D 完成。已出具 `P3_1_D03_94_TEST_LEDGER_v1.0.md`（D03 94 项独立验收台账）、`P3_1_UPSTREAM_ACCEPTANCE_MATRIX_v1.0.md`（D01/D02/D04 上游验收矩阵 + P1/P2 非回归）与 v1.3 phaseD 证据；独立统计 **185/185 PASS**（D01 63 / D02 69 / D04 53）；**不累加**到 D05 137 项台账。

## 1. 范围与设计 ID 提取

| 来源 | 冻结章节 | 本轮验收 | 设计 ID 数 |
|---|---|---|---:|
| D01 R2.3 | §18.1–18.5、§19 | 证据分类/反升级、理论实践、跨修订、归档并发、指纹、评价权限与日期 | 63 |
| D02 R1.4 | §9.1–9.3 | D02-A 目录治理、映射规则、21 元组、R21 部分选择历史、确认/fingerprint、D01×D02×D03 集成 | 69 |
| D03 v1.0 | §11.1–11.5 | P1–P15(15)、N1–N29(29)、B1–B23(23)、C1–C12(12)、I1–I15(15) | 94 |
| D04 R2.3 | §14、§16.1–16.5 | 目录/i18n、AST 规则、错误/枚举/隐私、日期/时间、字节及真实 UI | 53 |

- D01 分节：§18.1 15 + §18.2 9 + §18.3 16 + §18.4 8 + §18.5 15 = 63；§19 16 条验收标准对照（原文摘录）另列表。
- D02 分节：§9.1 22 + §9.2 39 + §9.3 8 = 69。
- D04 分节：§16.1 10 + §16.2 18 + §16.3 11 + §16.4 11 + §16.5 3 = 53；§14 第 1–7 条验收标准对照见矩阵 §4.2。
- 提取方法：冻结章节原文表逐行 `| T-… |` 抽取，去括号限定语（如 `T-F01-P1（R2.2 修订）`→`T-F01-P1`；`T-F01-P1b` 保留），去重后计数；无重无漏。

## 2. 交付物

| 文件 | 内容 |
|---|---|
| `docs/p3/P3_1_D03_94_TEST_LEDGER_v1.0.md` | 94 行 D03 独立台账（ID、组、冻结章节/预期、节点及子场景、run_id、结果、证据引用、判定依据）；分组统计与口径说明 |
| `docs/p3/P3_1_UPSTREAM_ACCEPTANCE_MATRIX_v1.0.md` | 185 行 D01/D02/D04 逐 ID 验收矩阵；§19/§14 标准对照；P1/P2 非回归矩阵；独立统计 |
| `docs/p3/evidence/P3_1_v1.3/phaseD_d01_rerun.txt` | D01 复跑原始输出 76 passed |
| `docs/p3/evidence/P3_1_v1.3/phaseD_d02_rerun.txt` | D02 复跑原始输出 11 passed |
| `docs/p3/evidence/P3_1_v1.3/phaseD_d03_rerun.txt` | D03 复跑原始输出 14 passed |
| `docs/p3/evidence/P3_1_v1.3/phaseD_d04_node_test.txt` | D04 node --test 18 pass 0 fail |
| `docs/p3/evidence/P3_1_v1.3/phaseD_d04_web_gate.txt` | D04 Web 门 gen:i18n / check:i18n / typecheck / lint / build 全 exit 0 |
| `docs/p3/evidence/P3_1_v1.3/phaseD_p1p2_rerun.txt` | P1/P2 非 D05 旧基线全量 652 passed |
| `docs/p3/evidence/P3_1_v1.3/phaseD_d0{1,2,3}_id_log.jsonl`、`phaseD_d04_id_log.jsonl` | 逐 ID JSONL（279 条 = 63+69+94+53；schema_version/run_id/test_id/node/test_file/result/exit_code/timestamps/environment/code_identity/error/data/evidence_paths） |
| `docs/p3/evidence/P3_1_v1.3/phaseD_start_environment.md` | 阶段 D 起点环境与 git 状态 |
| `docs/p3/evidence/P3_1_v1.3/phaseD_runs.json` | phaseD 各 run 的 run_id / 命令 / 退出码 / 结果摘要 / 证据路径汇总 |
| `docs/p3/evidence/P3_1_v1.3/phaseD_evidence_list_v1.3.md` / `phaseD_sha256_v1.3.txt` | 本轮 phaseD 文件清单与 SHA-256 |

## 3. 独立统计（不累加 D05 137）

| 来源 | 设计 ID 数 | PASS | FAIL | BLOCKED | NOT RUN |
|---|---:|---:|---:|---:|---:|
| D01 R2.3 | 63 | 63 | 0 | 0 | 0 |
| D02 R1.4 | 69 | 69 | 0 | 0 | 0 |
| D04 R2.3 | 53 | 53 | 0 | 0 | 0 |
| 合计 | 185 | 185 | 0 | 0 | 0 |

- 独立统计：PASS 185 / FAIL 0 / BLOCKED 0 / NOT RUN 0。**不与 D05 137 相加**（D05 仍 135 PASS / 0 FAIL / 2 BLOCKED / 0 NOT RUN，不变）。
- P1/P2 非回归：非 D05 旧基线全量 652 passed, 1 warning, exit 0；P2-UPLOAD-C1～C4 由既有 uploads/remediation 测试节点与全量 652 覆盖（详见矩阵 §5）。

## 4. 执行命令、退出码与证据

| # | 命令 | 实测结果 | exit | 证据 |
|---|---|---|---:|---|
| 1 | `cd apps/api && .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_p3_m1_pure.py tests/test_p3_profiles_api.py` | 76 passed, 1 warning, 2.84s | 0 | phaseD_d01_rerun.txt |
| 2 | `cd apps/api && .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_p3_skills_api.py` | 11 passed, 1 warning, 4.49s | 0 | phaseD_d02_rerun.txt |
| 3 | `cd apps/api && .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_p3_gap_api.py tests/test_p3_gap_pure.py` | 14 passed, 2 warnings, 8.13s | 0 | phaseD_d03_rerun.txt |
| 4 | `cd apps/web && node --test scripts/check-i18n.test.mjs scripts/i18n-runtime.test.mjs` | tests 18 / pass 18 / fail 0（7314ms） | 0 | phaseD_d04_node_test.txt |
| 5 | `npm run gen:i18n --workspace apps/web`；`npm run check:i18n --workspace apps/web`；`npm run typecheck:web`；`npm run lint:web`；`npm run build:web` | 全 exit 0；check:i18n scanned 16 files, 0 violations | 0 | phaseD_d04_web_gate.txt |
| 6 | `cd apps/api && .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider --ignore=…9 个 D05 文件… tests` | 652 passed, 1 warning, 114.90s | 0 | phaseD_p1p2_rerun.txt |
| 7 | `.scratch/probe_db.py`（Settings().test_database_url） | connected_db=workbench_test；PostgreSQL 17.12 | 0 | phaseD_start_environment.md |

- run_id：D01=`P3.1-v1.3-D01-20261221-01`；D02=`P3.1-v1.3-D02-20261221-01`；D03=`P3.1-v1.3-D03-20261221-01`；D04=`P3.1-v1.3-D04-20261221-01`。
- code_identity：`fc9658be543a212922c4d563d5cc201a580f8dd5+worktree-p3.1-v1.3`；环境：workbench_test / PG 17.12 / Python 3.13.16 / pytest 8.4.2 / Node v26.15.0 / npm 12.2.3。

## 5. 覆盖方法与判定

- 逐 ID 映射「既有测试节点」：一个节点可证明多个明确覆盖的场景（同一节点可复用于多行）；`节点及子场景` 列给节点全名（文件::节点）。
- 判定依据 = 该行节点在本轮对应 run_id 的真实执行中通过（raw pytest/node output 见上）；未执行或证据不足不得记 PASS（无）。
- 本轮未新增独立用例：逐项检查未发现缺失断言/场景（覆盖列均有既有节点）；未改测试断言、未删节点、未改实现代码、未改冻结文档。
- D04 §14 的 7 条验收标准、D01 §19 的 16 条验收标准在矩阵中逐条给出原文与覆盖落点。

## 6. 未验证 / 限制 / 下一步

- Web 真实 E2E 的非回归引用 v1.1 证据（v1.1 主流程 96 PASS / 空 owner 5 PASS），本轮阶段 D 未复跑（属阶段 E）；D04 本轮门禁为 node --test 18 + Web 门全绿。
- 阶段 E（最终回归及验收候选）尚未开始：未做全量 pytest、未生成最终报告/回执/证据包。
- 未执行 git 写操作；未改冻结文档、未改 v1.2 原件，未新增/弱化断言。
