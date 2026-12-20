# P3.1 阶段五（G07-I01）执行报告

- 执行时间：2026-12-20T22:49+08:00（本会话，系统时钟）。
- 授权：用户本会话批准执行阶段五（`docs/p3/evidence/P3_1_v1.2/phase5_approval.md`），四项授权：合成数据范围 / 备份恢复责任 / 审批人 / 演练窗口。
- 环境：PostgreSQL 17.12，current_database()=workbench_test；Python 3.13.16；pytest 8.4.2。
- 节点：`apps/api/tests/test_d05_g07_i01.py::test_d05_g07_i01_full_chain_drill`（ID `T-D05-G07-I01`）。
- 命令：`cd apps/api && .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider --basetemp="D:/Project/AI Career Workbench/.scratch/bt_d05" tests/test_d05_g07_i01.py` → **1 passed, 1 warning in 2.29s，退出码 0**（`phase5_pytest.txt`；结构化日志 `id_logs/g07.jsonl#T-D05-G07-I01`）。
- 约束：仅 workbench_test；仅现有服务与测试 helper；不新增公开导出/清除端点、Repository 删除原语、生产备份系统或审计表；清除/导出/恢复/重放演练在单事务内执行并强制回滚；未改实现代码、前端、迁移或冻结文档。

## 覆盖断言

1. 迁移升级（guarded）：`ensure_test_database` + `upgrade_head_guarded`（同一连接 assert workbench_test）；`alembic_version=0009`；`current_database()=workbench_test`。
2. 种子导入：`SeedCatalogService.import_seed` 连续两次导入，`skill_catalog` 表状态（count+md5）一致、数量 > 0（幂等）。
3. 合成夹具：M2 映射批量评审（ambiguous 行 reject 且首行 `review_note`=随机哨兵，其余 approve）→ confirm；owner A/B 各确认画像并生成确认 M3 分析；M3 快照 `rejected_candidates` 含哨兵。
4. 导出设计演练（只读 `_build_personal_export`）：manifest `format_version=p3.personal_export.v1`、`source_schema_revision=0009`、owner_id 匹配、table_counts=各表行数、每表 row_count/sha256 与导出内容重算一致；两次构建 table manifest/table_counts 一致；导出摘要 digest=`916501ea14c7487e85b6957fbfef007fb287f7ea48b42e7c6bb018dcececde52`；导出表含哨兵且 manifest 不含哨兵；idempotency 记录仅保留 key 的 sha256。
5. 清除审批/审计/验证链（合成档案，仅内存/证据）：approval 字段完整校验；audit 6 事件（clear_requested → approval_verified → pre_clear_verified → cleared → post_clear_verified → archived）序号、审批 ID、owner 一致；审计 JSON 不含哨兵；pre_clear 记录 owner 计数、非个人表摘要、导出摘要；cleared 记录实际删除计数。
6. 事务内清除：按 §10.8 显式顺序删除 owner A（实测删除 career_profiles 1、career_profile_revisions 1、profile_skills 3、skill_assessments 6、career_skill_evidence 2、education_records 3、work_experience_records 1、career_goals 1、gap_analyses 1、gap_analysis_items 9、gap_recommendations 5、P3 幂等 5）；owner A 全清；owner B 不变；M2 共享行（含哨兵 `review_note`）与 M2-09 ledger 不变；18 张 P1/P2/M2/目录表 count+md5 不变。
7. 恢复+按档案重放：回滚到清除前 SAVEPOINT 模拟恢复 → owner 计数、owner A 导出表（与清除前内存逻辑快照规范化序列化一致）、非个人表哈希、M2 行/ledger 均恢复；按档案 `owner_id` 重放 `_clear_owner_p3` → 删除计数与档案 `cleared` 记录相等、清后状态一致；再回滚 SAVEPOINT 与最外层事务；API 读取 M3 快照恢复并含哨兵。

## 过程说明与边界

- 首轮测试脚本缺陷：对第二个 ambiguous 行误用 approve 导致服务端 409 `invalid_state_transition`；修正为所有 ambiguous 行 reject（仅首行带 note）后通过；非产品缺陷，未改实现或削弱断言。
- 恢复/重放为事务内 SAVEPOINT 回滚 + 内存逻辑快照的演练模拟，不是数据库外备份系统，不构成 B01/B02 补验；B01/B02 仍 BLOCKED（阶段三已批准排除 P3.1）。
- 阶段五演练不新增生产导出/清除工具；I01 仅登记本次经独立授权的合成数据设计演练结果。
- 统计：D05 137 = **PASS 135 / FAIL 0 / BLOCKED 2 / NOT RUN 0**（G07 = PASS 25 / BLOCKED 2 / NOT RUN 0）。仍不宣布全量验收：BLOCKED 2 项仍存在；不改变 P3.0 Freeze，不授权 M4。
- 提交状态：待用户授权提交（本轮新增 test_d05_g07_i01.py、phase5_approval.md、phase5_pytest.txt、phase5_report.md，更新台账/报告/状态/交接/g07.jsonl/file_sha256.txt）。
