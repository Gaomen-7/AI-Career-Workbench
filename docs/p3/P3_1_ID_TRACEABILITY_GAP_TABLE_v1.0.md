# P3.1 逐 ID 审阅差异与覆盖缺口表 v1.0

- 依据：P3.1 验收候选证据整改任务书 v1.0 §3（上游逐断言可追溯性）。
- 说明：本表只登记本轮复核发现/审阅指出的差异点和处置；不改变 v1.0 历史台账原字节。所有细分定位见 `P3_1_UPSTREAM_ACCEPTANCE_MATRIX_v1.1.md` 和 `P3_1_D03_94_TEST_LEDGER_v1.1.md` 的尾列。

| # | 来源 | 涉及 ID | 审阅质疑 | 本轮复核 | 处置/状态 |
|---|---|---|---|---|---|
| G-01 | D01 | T-F01 的 15 行 | 15 行共用两节点；N4/N8 要求异常注入、两维资格及充分性断言 | 两节点（test_m1_05_create_revision_full_detail_assessments_and_evidence / test_m1_05_revision_validation_matrix）的 assert 行号已逐条列入矩阵 v1.1 尾列；N4/N8 对应的断言行可见 | 已定位，可追溯；以实际节点状态（全量 run）为准 |
| G-02 | D02 | T-D02-I1～I8 | v1.0 引用 test_p3_gap_api.py / test_d05_g02.py，但 phaseD D02 命令只跑了 test_p3_skills_api.py（11 passed） | 已改引全量 run P3.1-v1.4-FULL-20261221-01（768 passed），该 run 实际收集并执行 test_p3_gap_api.py 与 test_d05_g02.py；逐节点状态见 remediation_upstream_node_results.jsonl | 已改引正确 run；不再把其他文件节点说成 phaseD D02 run 已执行 |
| G-03 | D03 | 94 行 | D03 定向 run 仅 14 passed，但 94 行映射含多组引用（含其他文件节点），需核对各 P/N/B/C/I 场景/参数化子例/实际运行 ID | v1.1 尾列逐行给断言行号+源文件 sha；全量 run 覆盖所有被引节点；定向 run 14 passed 仅作为复核旁证 | 已逐行定位；全量 run_id 为准 |
| G-04 | D04 | T-D04-F01-P1、B3 | 含 UI 中文、折叠技术信息/敏感数据不泄露等预期；组级 node --test/build 成功不能独立证实 UI 行为 | 复用 v1.3 真实浏览器 E2E：phaseE_ui_e2e.log 97 PASS/0 FAIL（104 API requests）、phaseE_ui_e2e.mjs；本轮未重跑 E2E | 复用既有 E2E；本轮未重跑（未改 Web 应用），已如实标注 |
| G-05 | G07-N01 | ck_career_goals_sort_order | 原表称 Service 可拒绝负值；sort_order_negative 实际改 education_records.0.sort_order，不是 career_goals.0.sort_order | 该行 Service 对应标注为“未证实（OPEN）”，不以组级结果分发；详见 N01 118 行证据 v2.0 §5 | OPEN；不得计 PASS |
| G-06 | G07-N01 | career_goals month/precision 相关约束 | 引用组级结果，而负例变更 education_records | 同上，逐行复核列为 OPEN，需补测 | OPEN |
| G-07 | G07-N01 | Service/生成器 34+10 组 其余行 | 组级测试不能自动分配每行 Service 对应 | 本轮未完成 118 行逐行 Service 证明；全部未证实行记 OPEN | OPEN（未闭环） |

- 状态口径：`已定位`=有具体源文件行号与文件 hash；`已改引`=改引实际执行过该节点的 run_id；`OPEN`=未证实、不得作为 PASS 依据。
- 四态统计：本轮 D01 63 / D02 69 / D04 53 = 185 PASS（可定位）；D03 94 PASS（可定位）；全上游 279 PASS。**这些 PASS 依据是“逐断言可定位”，不等于 Service/N01 的覆盖缺口已闭环**。
- 缺口余项：G-05～G-07 的 N01 Service 逐行对应仍 OPEN；D04 的 UI 行为本轮只复用 v1.3 E2E（未重跑）；Web E2E 未重跑。
