# P3.1 D05 G07-N01 118 项约束覆盖对照表 v2.0（整改复核：Service 逐行对应）

- 生成时间：2026-12-21；对象 T-D05-G07-N01（G07，§10.9）。
- 基准：v1.3 的 118 项 DB 枚举（101 CHECK + 17 UNIQUE）、112 直接 + 6 蕴含、128 DB 用例（`d05_g07_n01_118_constraint_coverage_v1.3.md` 原字节保留）。
- 本轮整改（依据任务书 §4）：逐条要求 DB case 唯一标识、非法值、实际报错约束名/合法边界、6 个蕴含项表达及验证；Service 输入可达（确切 schema/validator 与断言位置、case 名、正/负请求和实际拒绝/事务与 ledger 断言）；内部/派生或状态/唯一性约束的合法构造；每行记覆盖类型、run_id 与实际证据。

## §5 本轮逐行复核结论（不把组级通过自动分发 PASS）

- v1.3 的「Service/生成器对应测试」列是组级标识 `service_cases 30（API 修订创建）+ service_valid_boundary_201`、`generator_level_rejections 10 组` —— 不能视为该行负例已执行。
- 逐例反证（审阅示例）：`ck_career_goals_sort_order` 行原称 Service 可拒绝负值，但同 N01 测试的 `sort_order_negative` 实际变更的是 `education_records.0.sort_order`（不是 `career_goals.0.sort_order`）；career_goals 的 `target_month_first_day`/`target_precision_pair` 等关系也引组级结果，负例变 education_records。
- 本轮逐行复核：**未完成** 118 行的 Service 输入可达证明。未证实行统一记 **OPEN**（不得计 PASS），不机械新增 118 个一对一测试。
- 覆盖类型字段（本轮）：`DB_ONLY_DIRECT`（112 直接）/ `DB_ONLY_SUBSUMED`（6 蕴含）/ `SERVICE_UNVERIFIED`（本轮全部未证实的 Service 对应 → OPEN）。
- 118 行逐项 DB 字段（case 唯一标识/非法值/报错约束名/合法边界/6 蕴含表达）沿用 v1.3 原文，原表每条均有；不再重复。
- 结论：**T-D05-G07-N01 的数据库枚举部分维持；Service 逐行对应部分 OPEN（未闭环），不以其原 PASS 作全项验收依据**。完整状态以 `P3_1_ID_TRACEABILITY_GAP_TABLE_v1.0.md` G-05～G-07 为准。
