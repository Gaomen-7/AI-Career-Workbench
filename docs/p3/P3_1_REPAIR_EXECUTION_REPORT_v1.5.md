# P3.1 验收候选最后定点闭环 — 执行报告 v1.5

- 完成时间：2026-12-21（Asia/Shanghai）
- 任务书：`D:/Download/P3_1_FINAL_CLOSURE_TASKBOOK_v1.0.md`（10,254 bytes，SHA-256 `2085c370ea2061f9a69ad80cefc24ee3385be9a0350efb332a7cd9b5c1df6f08`）
- 执行起点：`fc9658be543a212922c4d563d5cc201a580f8dd5`（main）+ v1.4 未提交工作树；本轮未执行任何 git 写操作，HEAD 未变。
- 数据库：PostgreSQL 17.12，只连 `workbench_test`；仅合成数据；未读取或输出 `.env`/密钥。
- 结论：本轮完成 §B（N01 118 行证据）、§C（上游 279 行实际运行与断言映射）、§D（记录器边界修复与测试）、§E（最终回归、E2E、交付）。**N01 证据不足记 BLOCKED；不宣布验收通过、不授权 M4 或生产。**

## 0. 数字口径（各自独立，不累加）

| 口径 | 总数 | PASS | FAIL | BLOCKED | NOT RUN |
|---|---:|---:|---:|---:|---:|
| D05 137（v1.5 实测） | 137 | 134 | 0 | 3 | 0 |
| 上游 D01/D02/D04 185（矩阵 v1.2） | 185 | 67 | 0 | 118 | 0 |
| D03 94（台账 v1.2） | 94 | 55 | 0 | 39 | 0 |
| 全上游 279 | 279 | 122 | 0 | 157 | 0 |

- D05 BLOCKED 3 = G07-N01（证据不足）+ G07-B01/B02（既有批准延期）。G07 = PASS 24 / BLOCKED 3。
- 上游 BLOCKED 118 全部为「节点实际 PASS 但逐场景断言/预期取值未能从引用节点源码证实」的映射证据不足，不是产品 FAIL。

## 1. §B — G07-N01 118 行证据（保留 v3.0 原样，新增 v3.1）

- 产物：`docs/p3/P3_1_G07_N01_118_ROW_EVIDENCE_v3.1.md`（63,977 bytes，恰好 118 数据行 × 16 列）与同名 `.json`（118 行）。SHA-256：MD `7ac46306…d66d7`，JSON `18ccc689…e10fd`。
- 固定全集：迁移 0007–0009 的 118 个约束名 = 101 CHECK + 17 UNIQUE；逐行保留表/约束名/定义、合法边界、非法值、DB case 标识、DB 结果（112 直接命中 + 6 蕴含）、覆盖依据、Service 入口/适用路径、共享校验器、case/断言位置、输入与结果、run_id、source SHA、判定、证据。
- 本轮针对已证实映射错误的补测（`apps/api/tests/test_d05_g07_n01.py`，SHA-256 `ff25518d…b7eef`）：career_goals.sort_order、target_date/target_date_precision、month 首日等，已不再用 education_records 的非法输入代替 career_goals 的输入。
- run_id：`P3.1-v1.5-FINAL-20261221-05`；证据：`docs/p3/evidence/P3_1_v1.5/id_logs_final5/g07.jsonl#T-D05-G07-N01`；source SHA 为上述测试文件完整 SHA；validator_source_sha 为当前 validators/date_rules/schemas 完整 SHA。
- 判定：**verdict 全 BLOCKED**。118 行中仅 6 行（career_goals 约束）有 Service 侧证实，112 行未证实（`service_verified_rows=6` / `service_unverified_rows=112`）。N01 技术节点 pytest PASS 单列，验收结论保持 BLOCKED（非功能 FAIL）。
- 责任与恢复条件：责任=项目负责人/维护者；恢复条件=按冻结设计补齐 112 行 Service/生成器/适用路径逐行证据并复测，才可恢复 PASS；拒绝以整函数 assert 列表或全量测试数掩盖缺口。

## 2. §C — 上游 279 行实际运行与断言映射（v1.2）

- 产物：`P3_1_UPSTREAM_ACCEPTANCE_MATRIX_v1.2.md`（185 行）与 `P3_1_D03_94_TEST_LEDGER_v1.2.md`（94 行）；v1.1 原件未改。
- 逐行更新：run_id = `P3.1-v1.5-FINAL-20261221-05` / attempt 1；节点解析为 JUnit 实际节点或参数化实例；证据指向 `final_closure_junit.xml` 与 `final_closure_full_pytest.txt`；尾列 SHA 由 16 位前缀替换为完整 64 位 SHA-256（`docs/p3/evidence/P3_1_v1.5/stageA_archive_verify_v1.1_v1.4.txt` 证明 v1.1–v1.4 归档 196 项 0 drift）。
- 场景核对规则：预期列反引号内的关键字段/取值必须出现在引用节点源码（含同文件辅助函数、`tests/d05_web.py` 等共享测试辅助、`conftest.py`）中；节点未解析、未 PASS 或关键字段缺失 → BLOCKED。不以整函数 assert 列表批量分发 PASS。
- 关键事实：旧矩阵 919 个引用节点中 API 节点多数因 `apps/api/` 前缀在 JUnit classname 中失效；去掉前缀后全部可解析（`.scratch/v15_analyze_rows.py`）。v1.1 尾列 1018 处 SHA 前缀与当前文件全部匹配。
- 四态：矩阵 185 = PASS 67 / BLOCKED 118 / FAIL 0 / NOT RUN 0（F01 1/14、F02 8/1、F03 10/6、F04 4/4、F05 6/9、D02 36/33、D04 2/51）；D03 94 = PASS 55 / BLOCKED 39 / FAIL 0 / NOT RUN 0。
- D04 F01-P1 与 F01-B3 以 v1.5 真实浏览器 E2E 实测补为 PASS（`final_closure_e2e_d04.log`，30 PASS / 0 FAIL）：UI 归档 project2 → PATCH 200；Evidence POST 409 `project_archived`；中文文案「项目已归档，不能执行此操作。」；无英文 `Project is archived`；`details.error-tech` 默认 `open=false`；summary「原始技术信息（未翻译）」；request_id 仅展开后可见且与响应体一致；折叠前后不泄露；B3 合成邮箱 `synthetic.user@example.invalid` / 手机 `13800138000` 经 Gap POST 422 `validation_error`，页面/DOM/响应体/存储/控制台均不出现。
- 冻结设计与被引旧测试源码（test_p3_profiles_api.py、test_p3_m1_pure.py、test_p3_skills_api.py、test_p3_gap_api.py、test_p3_gap_pure.py、i18n-runtime.test.mjs、check-i18n.test.mjs 等）当前存在且可读，完整 SHA 已进尾列。
- D02-I1～I8：改引真实执行相关 gap/d05 节点的运行（最终全量 JUnit），未虚构 D02 单文件 run。

## 3. §D — 记录器边界（最小修复）

- 源码：`apps/api/tests/d05_support.py`（SHA-256 `9a91c877…6d7fc`）、`apps/api/tests/conftest.py`（`3066842d…3066f`）、`apps/api/tests/test_d05_evidence_recorder.py`（`3f591194…fb29`，15 节点）。
- 修复点：
  - 节点 engine 绑定：用 pytest item/fixture 生命周期绑定当前节点 engine；`reset_node_state()` 同时清理 `_LAST_ENGINE`；setup 失败与离线节点不继承上一节点 engine；在 setup 开始前登记节点（`register_node`），不因证据 fixture 未执行而漏记。
  - skip + teardown failed：teardown 失败明确记录实际失败并保留各 phase 原始状态，不被 skip 或 DB 探测失效掩盖。
  - 目录保护：`resolve_evidence_target` 保护 v1.1–v1.4；已有归档目录拒绝写入；全新执行必须独占全新目录并使用唯一 run_id / attempt_id；同一进程同一 run 追加允许；不清空历史日志。
  - code identity：`tracked_snapshot_sha256` 之外新增 canonical 集合摘要（git ls-files + untracked apps/ 源码 + 锁文件，逐文件完整 SHA-256），执行前/后一致，manifest 可复算。
  - 测试：15 节点覆盖 DB→离线跨节点、前置 setup 失败、skip+teardown 失败、旧目录复用拒绝、同 session 多节点追加、新源码变更改变内容摘要。
- 测试结果：最终全量 775 passed（`tests.test_d05_evidence_recorder` 15 节点全部 PASS），0 failed。
- warning 原文（按实际源头，不沿用旧摘要）：3 warnings = 1× StarletteDeprecationWarning（fastapi/testclient.py，httpx 弃用）+ 2× pydantic UnsupportedFieldAttributeWarning（alias `profile_id`，位于 `tests/test_d05_g03.py::test_d05_g03_c03_catalog_write_vs_m2_m3_confirm`；alias `limit`，位于 `tests/test_p3_skills_api.py::test_m2_concurrent_generate_and_review_same_key`）。未擅改依赖，未证明风险消失。

## 4. §E — 最终回归、E2E 与交付

| 检查 | 结果 | 退出码 | 证据 |
|---|---|---:|---|
| 全量 API pytest | 775 passed, 3 warnings, 205.97s（attempt 1） | 0 | `docs/p3/evidence/P3_1_v1.5/final_closure_full_pytest.txt`、`final_closure_junit.xml` |
| API 质量门 | ruff check app tests / ruff check . / ruff format --check app / mypy app 全通过 | 0 | `final_closure_quality_gate.txt` |
| Web 质量门 | gen:i18n / check:i18n（16 files, 0 violations）/ typecheck / lint / next build 全通过 | 0 | `final_closure_web_gate.txt` |
| node --test | 18 tests, 18 pass, 0 fail | 0 | `final_closure_node_test.txt` |
| E2E seed | E2E ALL PASSED | 0 | `final_closure_e2e_seed.log` |
| E2E 主流程 | 97 PASS / 0 FAIL（104 API requests） | 0 | `final_closure_e2e_main.log`、`v15_ui_network.json` |
| E2E D04 | 30 PASS / 0 FAIL（16 API requests） | 0 | `final_closure_e2e_d04.log`、`v15_ui_d04_network.json`、`v15_ui_console.json`、`v15_ui_d04_b3_request.json`、`v15_ui_d04_archived_error.png` |
| E2E 空 owner | 6 PASS / 0 FAIL | 0 | `final_closure_e2e_empty.log` |
| 归档哈希 | 196 项全部 OK，0 drift | 0 | `stageA_archive_snapshot_v1.1_v1.4.sha256`、`stageA_archive_verify_v1.1_v1.4.txt` |
| 记录器自测 | 15 节点 PASS（含在 775 内） | 0 | `final_closure_junit.xml` |

- E2E 真实环境：API 8000 + Web 3000 + Chrome CDP 9222，单一编排脚本 `.scratch/v15_e2e_orchestrate.py`（同进程启停服务，数据库 workbench_test）。
- 失败尝试已保留：`final_closure_e2e_d04_attempt1.log`（request_id 实际为 32 位 hex，非 UUID）、`attempt2.log`（regex `\b` 转义问题）；`final_closure_full_pytest_attempt1/2/4`、`final_closure_node_test_attempt1_eperm.txt` 保留。
- 代码身份：`P3_1_CODE_IDENTITY_MANIFEST_v1.5.json`（当前 canonical 551 文件，SHA-256 `c5b2ca6166a721983442c7eabecd27a468d8e1ada1c0a8657b8c7822f10fe908`；HEAD `fc9658be…`；11 modified tracked；依赖锁 4 项）。运行当时清单为 553 文件（SHA `c75d434f…ea7527`），多出 2 个 0 字节 untracked 临时文件 `apps/api/tmpb491_m79`、`apps/api/tmpdia806e3`（运行后已消失，非源码）；其余 551 文件内容 SHA 完全一致，运行证据 `id_logs_final5/_code_identity_files.json` 原样保留。
- patch：`P3_1_FINAL_CLOSURE_CODE_DIFF_v1.5.patch`（`git diff` 只读生成，8604 行，SHA-256 `3b1d2f07…bada0`；11 modified tracked，+4628 / -926）；untracked 测试源码 `apps/api/tests/test_d05_evidence_recorder.py` 另列完整 SHA。

## 5. 授权、限制与未闭环

- G07-B01/B02：既有批准继续延期，责任=项目负责人，P3.2 或 M4 前；批准原件 `docs/p3/evidence/P3_1_v1.2/phase3_approval.md`（`e1a4915a…e41`），明确排除 P3.1；本轮不重复申请。
- G07-I01：技术 PASS（合成数据、SAVEPOINT 模拟、不建生产备份/审计表/公开端点）；历史授权时间 unknown（首轮日志 22:49+08 与书面 23:05+08 不一致），交有权 PO/Architecture Owner 书面决策；不补造、不回填、不自批。
- N01：证据不足 BLOCKED（见 §1）。
- 上游 279 行中 157 行 BLOCKED（118 + 39）：映射证据不足，需逐场景补齐预期字段/取值与引用节点源码的对应（责任=项目负责人/维护者）。
- 未做 git 提交（未获授权）；未签收、未授权 M4/生产。

## 6. 交付

- 新版本文档：本报告 v1.5、状态 v8.0、回执 v1.3、交接 v5.0、checklist v1.0、归档校验 v1.5、授权记录 v1.1、代码身份 v1.5、patch、台账/矩阵 v1.5/v1.2、N01 v3.1。
- 证据目录：`docs/p3/evidence/P3_1_v1.5/`（含 `id_logs_final5/` 108 条、日志、JUnit、E2E 输出与截图、JSON）。
- 完整包：`P3_1_FINAL_CLOSURE_DELIVERABLES_v1.5_2026-12-21.zip` + 外置 `.zip.sha256`；MANIFEST 只列载荷，SHA256SUMS 覆盖载荷 + MANIFEST（不含自身）。

## 7. 停止点

提交 PO / Architecture Owner 作范围与风险决策：N01 证据不足、上游 157 行映射证据不足需补证；B01/B02 按既有批准延期；I01 历史授权限制需有权主体确认。**本报告不是签收、M4 或生产授权。**
