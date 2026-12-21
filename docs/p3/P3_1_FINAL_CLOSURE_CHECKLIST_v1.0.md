# P3.1 最后定点闭环 — 最终验收 Checklist v1.0

- 生成时间：2026-12-21（Asia/Shanghai）；依据 `D:/Download/P3_1_FINAL_CLOSURE_TASKBOOK_v1.0.md` §B–§E。
- 四态定义：PASS=实测满足；FAIL=实测不符；BLOCKED=证据不足/受既有批准或治理限制约束、不可在本轮闭环；NOT RUN=未执行。
- 本 checklist 不是签收、M4 或生产授权。

## 1. §B — G07-N01 118 行证据

| 验收条件 | 状态 | 证据路径 | 未闭环原因 / 责任 / 恢复条件 |
|---|---|---|---|
| 以原 118 个 DB 约束名为固定全集，生成正好 118 行新表 + 机器可读 JSON（101 CHECK、17 UNIQUE） | PASS | `docs/p3/P3_1_G07_N01_118_ROW_EVIDENCE_v3.1.md`（118 数据行 × 16 列）、`.json`（118 行，counts: check 101 / unique 17） | — |
| 逐行保留 DB case、非法值/边界、直接/蕴含依据、Service 入口/路径、共享校验器、case/断言位置、输入与结果、run_id、source SHA、判定、证据 | PASS（字段齐备） | 同上；run_id `P3.1-v1.5-FINAL-20261221-05`；source SHA `ff25518d…b7eef` | 字段存在但 Service 证据仅 6 行证实 |
| 针对已证实映射错误补测（career_goals.sort_order、target_date/target_date_precision、month 首日；不用 education_records 代替） | PASS | `apps/api/tests/test_d05_g07_n01.py`（SHA `ff25518d…b7eef`）；`id_logs_final5/g07.jsonl#T-D05-G07-N01` | — |
| 内部构造/生成器路径按设计验证（合法构造、不可外部覆盖、非法生成 fail-closed、事务/ledger 边界） | BLOCKED | N01 v3.1 JSON `service_unverified_rows=112` | 112 行 Service/生成器/适用路径证据未证实；责任=项目负责人/维护者；恢复=逐行补证并复测 |
| 118 行 ID 精确、每行 DB 与 Service/适用路径证据可复核、无未批准 OPEN；或明确反映 BLOCKED 并停止签收 | BLOCKED | `P3_1_D05_137_TEST_LEDGER_v1.5.md`（N01 行 BLOCKED）；本文件 | N01 验收结论 BLOCKED（非功能 FAIL）；技术节点 PASS 单列；已停止签收 |
| D05 当前候选四态为 134 PASS / 0 FAIL / 3 BLOCKED / 0 NOT RUN；B01/B02 仍既有批准延期；历史 135/2 原件不改 | PASS（台账口径） | `P3_1_D05_137_TEST_LEDGER_v1.5.md`（137 行，汇总 134/0/3/0；G07 24/3）；v1.4 原件未改 | — |

## 2. §C — 上游 279 行实际运行与断言映射

| 验收条件 | 状态 | 证据路径 | 未闭环原因 / 责任 / 恢复条件 |
|---|---|---|---|
| 逐行更新真正的 run_id、尝试标识、原始/参数化节点、判定证据 | PASS | `P3_1_UPSTREAM_ACCEPTANCE_MATRIX_v1.2.md`（185 行）、`P3_1_D03_94_TEST_LEDGER_v1.2.md`（94 行）；run_id `P3.1-v1.5-FINAL-20261221-05` / attempt 1 | — |
| 历史 run 有效且代码相同者标注复用依据；不用本轮名称覆盖历史运行时间 | PASS | 两表头部说明与逐行判定依据；历史 v1.1 原件保留 | — |
| D02-I1～I8 改引真实执行相关 gap/d05 节点的运行，不虚构 D02 单文件 run | PASS | 矩阵 v1.2 D02 行指向最终全量 JUnit 节点；`final_closure_junit.xml` | — |
| 每条逐场景关联实际输入/夹具、预期对应 assert 行/case、完整源码 SHA、真实结果 | BLOCKED（部分） | 两表逐行；尾列完整 64 位 SHA | 矩阵 185 中 118 行、D03 94 中 39 行：节点实际 PASS 但预期字段/取值未能在引用节点源码（含辅助闭包）中证实 → BLOCKED；责任=项目负责人/维护者；恢复=逐场景补断言或补映射证据后复评 |
| 提供冻结设计与被引旧测试源码（或固定 commit/path + 完整 SHA），不凭 16 位前缀 | PASS | 被引文件当前存在可读；尾列完整 SHA；v1.1 尾列 1018 处 SHA 前缀全部匹配 | — |
| D04 F01-P1/B3 真实 UI 中文、折叠技术信息、合成邮箱/手机号不得进入展示层/日志/页面 | PASS | `final_closure_e2e_d04.log`（30 PASS / 0 FAIL）；`v15_ui_console.json`、`v15_ui_d04_b3_request.json`、`v15_ui_d04_archived_error.png` | — |
| 279 项分别四态；证据不足标 BLOCKED，不按整函数 assert 列表分发 PASS | PASS（方法） | 矩阵 v1.2 统计 PASS 67 / BLOCKED 118；D03 v1.2 统计 PASS 55 / BLOCKED 39 | 157 行仍 BLOCKED |
| 逐 ID 核对源、场景、断言、实际运行一致，不再以文档声称改引替代表格改引 | PASS（表格已实际改引）；BLOCKED（157 行场景映射） | 矩阵/D03 v1.2 每行 run_id/节点/证据列均为本轮实际值 | 157 行需逐场景补证 |

## 3. §D — 记录器边界（最小修复）

| 验收条件 | 状态 | 证据路径 | 未闭环原因 / 责任 / 恢复条件 |
|---|---|---|---|
| 节点 engine 生命周期绑定：reset 清 `_LAST_ENGINE`；setup 失败与离线节点不继承；开始 setup 前登记节点 | PASS | `apps/api/tests/d05_support.py`（SHA `9a91c877…6d7fc`）；`test_d05_evidence_recorder.py`（15 节点） | — |
| skip + teardown failed：记录实际失败、保留各 phase 原始状态，不被 skip/DB 探测失效掩盖 | PASS | 同上；最终 JUnit 775 节点无失败 | — |
| `resolve_evidence_target` 保护 v1.1–v1.4；已有目录拒绝；新执行独占新目录 + 唯一 run_id/attempt_id；同进程同 run 追加允许；不清空历史 | PASS | 同上；`id_logs_final5/_session.json`（run_id -05 / attempt 1） | — |
| code identity canonical 集合摘要（含 untracked apps 源码与锁文件），执行前后一致、manifest 可复算；禁止文件名列表或 git status hash 视作内容 hash | PASS | `P3_1_CODE_IDENTITY_MANIFEST_v1.5.json`（551 文件，SHA `c5b2ca61…fe908`）；`id_logs_final5/_session.json` `code_identity_consistent=true` | 运行当时 553 文件含 2 个 0 字节临时文件（已消失）；其余 551 内容一致，已说明 |
| 真正 hook/边界最小测试：DB→离线跨节点、前置 setup 失败、skip+teardown 失败、旧目录复用拒绝、同 session 多节点追加、新源码变更改变内容摘要 | PASS | `test_d05_evidence_recorder.py` 15 节点，最终 JUnit 全 PASS | — |
| 纠正 warning 摘要（按真实源头），不擅改依赖 | PASS（按实测源头记录）；未闭环（风险未消除） | `final_closure_full_pytest.txt` warnings summary；报告 §3 | 3 warnings 仍存在：Starlette httpx 弃用、pydantic alias `profile_id`（test_d05_g03）与 `limit`（test_p3_skills_api）；未证明风险消失 |

## 4. §E — 最终回归、范围批准与交付

| 验收条件 | 状态 | 证据路径 | 未闭环原因 / 责任 / 恢复条件 |
|---|---|---|---|
| 最终全量 API 回归（按最终内容摘要） | PASS | 775 passed, 3 warnings, 205.97s, exit 0；`final_closure_full_pytest.txt`、`final_closure_junit.xml` | — |
| 前后端质量门、node tests | PASS | `final_closure_quality_gate.txt`、`final_closure_web_gate.txt`、`final_closure_node_test.txt`（18/18） | — |
| 真实 Web 主流程/空 owner E2E + 补足 D04 实测 | PASS | seed exit 0；main 97 PASS；d04 30 PASS；empty 6 PASS；均 0 FAIL | — |
| 记录真实收集数、PASS/FAIL/skip、各 phase、日志、退出码；历史失败保留 | PASS | `final_closure_runs.json`、`final_closure_e2e_runs.json`、`id_logs_final5/`（108 条）；失败尝试日志保留 | — |
| 固化候选代码身份：完整目标源码清单、patch、完整 SHA、依赖锁或固定版本 | PASS | `P3_1_CODE_IDENTITY_MANIFEST_v1.5.json/.md`、`P3_1_FINAL_CLOSURE_CODE_DIFF_v1.5.patch`、依赖锁 4 项 | 未 commit（未获 git 授权） |
| 未授权 git 写时仅提交只读材料；不擅自写 git | PASS | HEAD 未变；11 modified + 100 untracked；未执行 git 写操作 | — |
| 新增 v1.5 证据，不覆盖 v1.4；历史版本不改 | PASS | 归档 196 项 0 drift（`stageA_archive_verify_v1.1_v1.4.txt`） | — |
| 交付 D05 ledger v1.5、上游/D03 矩阵 v1.2、N01 118 行 MD+JSON、记录器修复源码与测试、原始运行证据、授权记录/限制、归档前后哈希、候选代码身份、报告/回执/状态/交接新版本、完整包 + 外置 SHA-256 | PASS（见交付记录） | `P3_1_FINAL_CLOSURE_DELIVERY_RECORD_v1.0.md`；`P3_1_FINAL_CLOSURE_DELIVERABLES_v1.5_2026-12-21.zip` | — |
| MANIFEST 只列载荷、SHA256SUMS 覆盖载荷 + MANIFEST、不含自身；实际检查包内每项宣称交付物存在且 hash 通过 | PASS | 包内 MANIFEST.md / SHA256SUMS.txt；`P3_1_FINAL_CLOSURE_DELIVERABLES_v1.5_2026-12-21.verify.txt` | — |
| 最后提交简明 checklist：B/C/D/E 每条件四态、证据路径、未闭环原因/责任/恢复条件；D05 与上游四态独立统计 | PASS（本文件） | 本文件；各表独立统计 | — |
| B01/B02 既有批准继续延期，不再重复申请 | PASS（不重复申请）；BLOCKED（既有延期） | `P3_1_AUTHORIZATION_RECORD_v1.1.md`；`phase3_approval.md` | 责任=项目负责人；P3.2 或 M4 前 |
| I01 技术演练与历史授权治理分列；历史时点 unknown 交有权 PO/Architecture Owner 书面决策，不补造 | PASS（分列与登记）；BLOCKED（治理限制） | `P3_1_AUTHORIZATION_RECORD_v1.1.md` §2 | 责任=PO/Architecture Owner；恢复=书面决策 |
| 仅当适用范围真正闭环、B01/B02 按原延期、I01 治理限制获确认、身份与证据可追溯后提交正式签收决策 | BLOCKED（停止签收） | 本文件 §1–§4；N01 与 157 行 BLOCKED | 主体长期无法补证时由有权主体作范围/风险决策；不反复宣布整改完成 |

## 5. 四态统计（独立口径，不累加）

| 口径 | 总数 | PASS | FAIL | BLOCKED | NOT RUN |
|---|---:|---:|---:|---:|---:|
| D05 137（v1.5 实测） | 137 | 134 | 0 | 3 | 0 |
| 上游 D01/D02/D04 185（矩阵 v1.2） | 185 | 67 | 0 | 118 | 0 |
| D03 94（台账 v1.2） | 94 | 55 | 0 | 39 | 0 |
| 全上游 279 | 279 | 122 | 0 | 157 | 0 |

- D05 BLOCKED 3 = G07-N01（证据不足）+ G07-B01/B02（既有批准延期）。
- 上游 BLOCKED 157 = 节点实际 PASS 但逐场景断言/预期取值未能从引用节点源码证实（118 + 39），非产品 FAIL。
- N01 技术节点 pytest PASS 单列，不改变 N01 验收结论 BLOCKED。

## 6. 停止点

提交 PO / Architecture Owner 作范围与风险决策。本 checklist 不是签收、M4 或生产授权。
