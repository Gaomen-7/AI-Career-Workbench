# Phase C G07-B03 / G07-I01 定向复核 v1.3

- 对象：G07-B03（§10.8/§10.9）与 G07-I01（§10.9）的合成测试；复核时间 2026-12-21。
- 复核依据：v1.2 原报告 phase4_report.md/phase5_report.md + v1.3 最新记录 `P3.1-v1.3-D05-20261221-01`（id_logs/g07.jsonl）。v1.3 重跑 108 节点全 PASS，B03/I01 各自 PASS。

## 1. G07-B03（数据生命周期矩阵）复核

| 任务书要求 | 实现/证据 | 复核 |
|---|---|---|
| 最低重复现有 3 秒观察 | `id_logs/g07.jsonl#T-D05-G07-B03` data: `runtime_observation_seconds=3`；phase4_report §覆盖断言 3：新 TestClient 应用内等 3 秒（每秒健康/画像/分析读请求）指纹保持不变 | 存在，重复运行 1 passed；记录值 3 秒 |
| 启动前后逐表/作用域哈希计数 | 同一 record data: `m2_review_response_keys`, `m2_review_ledger_full_match`, `m2_review_replay_identical`, `m3_snapshot_review_note_copy`, `scope_allowed_paths_clean`, `multi_owner_clear_matrix`, `m2_shared_rows_and_ledger_survive_clear`, `p1_p2_m2_hashes_unchanged`, `export_copy_invariant`, `clear_drill_rolled_back` = true | 启动前后 18 张非个人表 count+md5、4 owner 计数、idempotency 总数一致（phase4_report §3） |
| 路由/调度器/定时任务/TTL/数据库触发器 静态核验 | phase4_report §3 + 本阶段独立复扫 `phaseC_b03_static_scan.txt`：app 源码 0 match；pg_trigger 非自带 0、pg_event_trigger 0；无 P3 清除 DELETE 路由（唯一 delete 是 P1/P2 project repository 关联） | 无定时/自动清理机制；不存在需按周期触发的测试 |
| M2-09 完整 ledger 和 `review_note` | record: `m2_review_response_keys`=`[rows,summary]`、`m2_review_ledger_full_match=true`、`m2_review_replay_identical=true`、`m3_snapshot_review_note_copy=true`、`m2_shared_rows_and_ledger_survive_clear=true` | 已确认：M2-09 完整 `{rows,summary}` 入 `idempotency_records.response_json`；`review_note` 在 M2 行、ledger、M3 快照副本三处；M3 快照副本随 owner 清除，M2 源行与 ledger 保留 |
| M3 清除范围及保留的共享数据 | record: `clear_drill_rolled_back=true`, `p1_p2_m2_hashes_unchanged=true`, `export_copy_invariant=true`；phase4_report §4 多 owner 清除（owner A 全清、B/C/D 不动） | 确认 M1 图+ M3 gap 图及指向 P3 幂等被删；M2 共享(skill_catalog,jd 映射行含 review_note, M2-09 ledger)与 P1/P2 哈希计数不变；全部事务内回滚 |
| 3 秒的证据边界 | phase4_report §说明“不构成生产长时间观察”；v1.3 维持 | 仅证明 3 秒窗口，不能扩展为长期运行实证（且静态无机制、启动对账同向支持） |

**B03 结论：PASS 维持（v1.3 latest record，data 全 true）；无发现缺失，无补测。**

## 2. G07-I01（合成数据全量迁移升级 + 种子导入 + 导出/清除设计演练）复核

| 任务书要求的分段 | 证据（id_logs/g07.jsonl#T-D05-G07-I01 / phase5_report） | 复核 |
|---|---|---|
| 逐级迁移实测 + head 0009 检查 | record `migration_head_version=0009`、`migration_workbench_test_only=true`；phase5_report 1：ensure_test_database+upgrade_head_guarded 同一连接 assert workbench_test；alembic_version=0009 | 有；可引用同最终 run 的迁移回归（`phaseC_inherited_rerun.txt` 含 test_migration_0002–0006 + test_p3_migrations，189 passed）补足逐级升级链 |
| 种子导入与幂等 | record `seed_import_idempotent=true`；phase5_report 2：SeedCatalogService.import_seed 两次，skill_catalog count+md5 一致 | 有 |
| 合成导出/审批/审计 | record `export_manifest_hash_counts_consistent=true`、`export_repeat_deterministic=true`、`export_digest=62ed95...`、`approval_chain_complete=true`、`audit_events=[clear_requested,approval_verified,pre_clear_verified,cleared,post_clear_verified,archived]`、`audit_no_personal_body=true` | 有；导出 manifest 哈希/计数一致、重复确定；6 事件审计无哨兵；合成档案仅内存/证据 |
| SAVEPOINT 恢复与重放 | record `restore_via_savepoint_rollback=true`、`replay_from_archive_counts_equal=true`、`replay_cleared_state_equal=true`、`outer_transaction_rolled_back=true`、`synthetic_only=true` | 有；事务内 SAVEPOINT 回滚+内存快照模拟，不构成数据库外备份（B01/B02 仍 BLOCKED） |
| 授权/模拟层级 | phase5_approval.md 四项授权（合成数据范围/备份恢复责任/审批人/演练窗口）；授权时间证据限制见 phaseC_review_corrections_v1.3.md C-05 | 参考；不补造时间；未改边界（不新增公开导出/清除端点、不建生产备份/审计） |

**I01 结论：PASS 维持（v1.3 latest record，data 全 true）；未缺失必要证据，无补测；B01/B02 保持 phase3_approval 的 BLOCKED。**

## 3. 复核边界

- B03 的 `runtime_observation_seconds=3` 只是窗口证据，不扩展为生产长期；静态核验与启动对账为同向辅助。
- I01 为事务内合成设计演练（SAVEPOINT 回滚 + 内存逻辑快照），不是数据库外备份/生产级导出/清除能力；不改变 B01/B02 BLOCKED。
- 本轮未重置已有共享测试库、未执行持久清除。