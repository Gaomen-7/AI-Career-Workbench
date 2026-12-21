# P3.1 阶段 C 报告 — D05 证据收尾与定向复核 v1.3

- 完成时间：2026-12-21（Asia/Shanghai）
- 依据：`D:/Download/P3_1_FINAL_ACCEPTANCE_TASKBOOK_v1.0.md` §4 阶段 C（第 45–52 行）。
- 结论：阶段 C 全部 6 项完成；D05 终态不变（PASS 135 / FAIL 0 / BLOCKED 2 / NOT RUN 0）；无新增 FAIL、无删断言、未改冻结文档。

## 1. 137 行 D05 综合映射（任务 1）

- 文件：`docs/p3/evidence/P3_1_v1.3/d05_137_comprehensive_mapping_v1.3.md`（137 条数据行 + 口径段）。
- 每行：`D05 ID | 冻结章节/预期（R1.4 原文场景→预期）| 节点及子场景 | run_id | 结果 | 证据引用（含该记录行级 sha256）| 判定依据 | 原因 | 责任主体 | 可恢复条件 | 后续阶段 | 批准引用`。
- 108 个新 ID → 最新有效记录 `P3.1-v1.3-D05-20261221-01`（108/108 PASS）；27 个沿用 PASS → v1.1 原节点 + `phaseC_inherited_rerun.txt`；2 个 BLOCKED（B01、B02）→ phase3_approval 的 5 列补齐。
- G07-I01 描述沿用 R1.4 原文；授权/模拟层级单列：phase5_approval.md 四项授权 + 事务内 SAVEPOINT 回滚/内存快照模拟，非生产备份；授权时间证据限制见 C-05。

## 2. v1.2 审阅文字问题更正（任务 2）

- 文件：`docs/p3/evidence/P3_1_v1.3/phaseC_review_corrections_v1.3.md`。所有更正只在新 v1.3 文档，v1.2 历史原件保留不改。
- 已覆盖：I01 映射缺失（v1.2 id_mapping 107 行 → 137 综合映射含 I01）；107/108（含 phase5_quality_gate_summary:22 还误写 result 均 PASS：实为 218P/1F）；MANIFEST 自覆盖（SHA256SUMS 51=50 载荷+MANIFEST，builder 67 行；v1.2 MANIFEST:65 后半错）；HEAD/授权/起点（实际起点 ba6703f=4227afd^；不是 4227afd；回执 5918e28 是阶段五证据时点、回执提交 fc9658b；授权不只 4227afd）；I01 授权时间（首轮 22:49:37+08 vs 记录 23:05+08/mtime 22:49，无法证前；不补造）；4 个历史 FAIL 原输出不可得。

## 3. 四个历史 FAIL 与修复（任务 3）

- 原始运行输出不可取得（全工作区只 3 处叙述性提及，无日志文件/id_logs 无 FAIL 行/.scratch 无）；已在 `phaseC_review_corrections_v1.3.md` C-06 明示，保留原报告叙述与真实复测证据 `phase1_fix_rerun.txt`（4 passed, 2.01s, exit0, sha eef0f2e3…）。
- 四节点：T-D05-G01-N07 / G02-N07 / G03-N10 / G05-N04；四文件 before→after 完整 SHA-256 见 C-06 表（如 career_profiles e243…→d9f…；gap_analyses e089…→c42…；main 1a8c…→a870…；conftest 仅钩子 a079…→9b70…）。

## 4. G07-N01 118 项约束覆盖对照（任务 4）

- 文件：`docs/p3/evidence/P3_1_v1.3/d05_g07_n01_118_constraint_coverage_v1.3.md` + `.json`。118 行 = 101 CHECK + 17 UNIQUE，逐行：表/约束名/类型/pg 定义原文/合法边界/非法子域/DB 用例/Service-生成器对应测试/内部字段合法构造-禁止外部覆盖/覆盖判据。
- 数量核对：db_inventory_total 118 = migration_inventory_total 118；db_check_count 101；db_unique_count 17；db_cases_executed 128；db_direct_constraints_reported 112；db_subsumed 6；service_cases 34；generator_level_rejections 10；db_item_level_direct_rejections 3；legal_unresolved_null_null_confirmed true。
- 6 个蕴含项逐项给表达式+逻辑依据（`ck_career_profile_revisions_status←…confirmed_at`、`ck_gap_analyses_status←…confirmed_at`、`ck_gap_recommendations_reason←…kind_reason_tuple`、`ck_jd_req_skill_map_review←…mapped_shape`、`ck_jd_req_skill_map_review_consistency←…rule_tuple`、`ck_jd_req_skill_map_status←…rule_tuple`）。
- 内部字段/派生状态/唯一性走适用路径说明，不硬设同一 HTTP 状态。未发现覆盖缺失 → 无需补测，N01 维持 PASS。

## 5. G07-B03 / I01 定向复核（任务 5）

- 文件：`docs/p3/evidence/P3_1_v1.3/phaseC_g07_b03_i01_review_v1.3.md`；扫描原始记录 `phaseC_b03_static_scan.txt`。
- B03：runtime_observation_seconds=3 仅该窗口（不扩为长期）；启动前后逐表/作用域哈希计数一致；独立静态扫描 app 0 命中、pg_trigger(非内部)0、pg_event_trigger 0、无 P3 DELETE 路由；无定时机制。M2-09 完整 ledger、review_note 三处、M3 快照副本随 owner 清、M2 源行/ledger 保留，全部确认。
- I01：四段（迁移 head 0009 / 种子幂等 / 合成导出审批审计 / SAVEPOINT 恢复重放）逐段有证据；同最终 run 的迁移回归 189 passed 补足逐级链；B01/B02 保持 BLOCKED；未做持久清除。

## 6. 全量重跑与结果对照（任务 6）

- `phaseC_d05_rerun.txt`：108 passed, 1 warning in 51.54s, exit0（108 新节点，`D05_RUN_ID=P3.1-v1.3-D05-20261221-01`）。
- `phaseC_inherited_rerun.txt`：189 passed, 1 warning in 37.39s, exit0（27 沿用 ID 所覆盖实际测试：test_p3_m1_pure/test_p3_migrations/test_p3_g07_lifecycle_drill/test_migration_0002–0006）。
- `phaseC_result_comparison.md`：v1.2→v1.3 137/137 同状态、0 changed；v1.3 id_logs 324 条 = 108 唯一 ID（3 块：阶段B修前 92P/16F、修后 108P、阶段C 108P）；最新 run 每 ID PASS；失败历史保留未覆盖。
- JSONL schema 增补（`apps/api/tests/d05_support.py` 唯一代码改动）：`schema_version=1.0`、`run_id`、`code_identity=fc9658b…+worktree-p3.1-v1.3`、`evidence_paths`、`exit_code=null`（节点结果另列 `result`）；108 条新记录全带。改后 quality gate：ruff check app tests exit0；ruff format --check app exit0；mypy app exit0（`phaseC_quality_gate.txt`）。

## 7. 统计与结论

| 指标 | v1.2 | v1.3 |
|---|---:|---:|
| D05 137 终态 PASS/FAIL/BLOCKED/NOT RUN | 135/0/2/0 | 135/0/2/0 |
| 唯一 ID | 107（文误，实为 108） | 108 |
| id_logs 记录 | 219 | 324（累计含历史 FAIL，未删） |
| 新节点最新 PASS | — | 108/108 |
| 沿用 PASS 复跑 | — | 189 passed |
| G07-N01 DB 覆盖 | 118/118 | 118/118（新增 118 行对照） |

- 未改冻结文档、未改 v1.2 原件、未删/弱化断言、未授权 M4、未新增公开导出/清除端点。
- 下一步（阶段 D）未开始；按用户确认后再做。

## 8. 交接文档更新（用户指令，2026-12-21）

- 已生成 `docs/p3/P3_1_HANDOFF_UPDATE_v2.7.md`：29446 bytes / 160 行 / SHA-256 f876efadb4e7df6d364ab765b2b8d5e1998ace394df1b9549e687b091092065d；基于 v2.6 全文（§0–§6 快照）+ 文末 §7 阶段 A/B/C 增补（文首摘要已改 v2.7）。v2.6 原件未改；未执行 git 写操作。
