# P3.1 阶段四（G07-B03）执行报告

- 执行时间：2026-12-21（首次执行）；2026-12-20T22:39+08:00（本会话复测，同节点 PASS，id_logs/g07.jsonl 追加一条记录）
- 环境：PostgreSQL 17.12，current_database()=workbench_test；Python 3.13.16；pytest 8.4.2
- 节点：apps/api/tests/test_d05_g07_b03.py::test_d05_g07_b03_data_lifecycle_matrix（ID T-D05-G07-B03）
- 命令：cd apps/api && .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider --basetemp="D:/Project/AI Career Workbench/.scratch/bt_d05" tests/test_d05_g07_b03.py
- 结果：1 passed, 1 warning，退出码 0（phase4_pytest.txt；结构化日志 id_logs/g07.jsonl#T-D05-G07-B03）；本会话复测：1 passed, 1 warning in 6.74s，exit 0，current_database=workbench_test
- 约束：未改实现代码、前端、迁移或冻结文档；清除演练全部在单事务内执行并回滚；未新增公开端点/删除原语。

## 覆盖断言

1. M2-09 review：合成夹具创建含 ambiguous/rejected 候选的映射集，review `note`=随机哨兵；响应键严格为 `{rows, summary}`，受影响行 `review_note` 等于哨兵，summary 含计数/未解决列表字段；`idempotency_records.response_json` 与响应逐字段相等且含完整 `{rows, summary}`；同 key 重放响应一致；映射确认后共享行继续保留 `review_note`。
2. M3 快照 `review_note` 副本：确认 gap 后 GET `/api/v1/gap-analyses/{id}/snapshot` 的 `input_snapshot_json.mapping.rejected_candidates[].review_note` 含哨兵；范围检查：M2-08 GET、M3-07 快照、M3-05 `include_rejected_history=true` 为允许路径；M3 详情/列表、M3-05 默认、M1 profile/revision 响应与映射确认响应不含哨兵；应用日志（caplog DEBUG）不含哨兵。
3. 运行期无自动清理观察：启动阶段 `reconcile_uploads` 前后 DB 指纹（18 张非个人表 count+md5、4 owner 计数、idempotency 总数）一致；新 TestClient 应用内等待 3 秒（每秒健康/画像/分析读请求）指纹保持不变；静态扫描 apps/api/app 无 BackgroundTasks/create_task/threading.Timer/apscheduler/celery/crontab/scheduler/auto-clean/TTL/purge 清理原语。
4. 多 owner 清除与不变性：owner A（2 画像+1 确认分析）、owner B（1 画像+1 确认分析）、owner C（1 画像）、owner D（空）；单事务内按 §10.8 显式顺序清除 owner A：M1 图+对应 P3 幂等记录清零、M3 gap/snapshot/items/recs 删除；owner B/C 计数不变、owner D 保持全零；M2 共享行（含 review_note）与 M2-09 ledger（完整 {rows,summary}）逐行不变；18 张 P1/P2/M2/目录表 count+md5 不变；个人导出副本深拷贝前后相等且含哨兵；清除 owner C 后同样成立；事务回滚后全部 owner 计数与 M3 快照恢复（读取快照仍含哨兵）。

## 说明

- 运行期观察窗口为 3 秒合成观察（无后台调度/定时清理能力，代码静态扫描与启动对账前后指纹同时验证），不构成生产长时间观察。
- 阶段三（2026-12-20 本会话）：用户批准明确排除 P3.1，B01/B02 保持 BLOCKED 并登记 phase3_approval.md；阶段五（I01 缺独立授权）保持 NOT RUN。
- 阶段四变更已提交 Git 6e6b0b6（阶段一/二提交 4227afd）；阶段三批准记录与本轮复测文档更新待授权提交。
