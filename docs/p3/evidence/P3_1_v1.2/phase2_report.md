# P3.1 D05 阶段二报告：G07-N01 服务层/DB CHECK 一致性全矩阵

- 日期：2026-12-21；执行对象：T-D05-G07-N01（原 v1.1 为 BLOCKED）。
- 环境：PostgreSQL 17.12，current_database()=workbench_test（env.txt）；Python 3.13.16；pytest 8.4.2。
- 依据：任务书 §4「补齐服务层与数据库 CHECK 集合的一致性矩阵，覆盖所有 0007–0009 约束涉及的非法值和组合……证据必须同时包含数据库直接写入结果和 Service/生成器结果」。

## 1. 命令与结果

```
cd apps/api
.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_d05_g07_n01.py
```

- 退出码 0；1 passed（phase2_pytest.txt）；证据记录 docs/p3/evidence/P3_1_v1.2/id_logs/g07.jsonl#T-D05-G07-N01。
- 新节点：apps/api/tests/test_d05_g07_n01.py::test_d05_g07_n01_service_and_db_check_consistency_matrix。
- 台账更新：T-D05-G07-N01 → PASS（证据路径 id_logs/g07.jsonl#T-D05-G07-N01; phase2_pytest.txt）。

## 2. 约束全集合清单（迁移源 vs 数据库）

- 覆盖表（14 张，来自 0007–0009）：career_profiles、career_profile_revisions、education_records、work_experience_records、career_goals、skill_catalog、profile_skills、skill_assessments、career_skill_evidence、jd_skill_mapping_sets、jd_requirement_skill_mappings、gap_analyses、gap_analysis_items、gap_recommendations。
- 迁移源 0007–0009 源码约束名集合 = 118；数据库 pg_constraint(contype in c/u) + 非主键 UNIQUE 索引集合 = 118；两者集合相等（assert db_names == mig_names，diff 为空）。
- 构成：101 个 CHECK 约束 + 17 个 UNIQUE（含 7 个表级 UNIQUE 约束与 10 个部分唯一索引，如 uq_career_profile_revisions_active_confirmed/active_draft、uq_jd_req_skill_map_set_req_skill/unresolved、uq_gap_analysis_items_analysis_req_skill/unresolved、uq_gap_analyses_active_confirmed/active_draft、uq_jd_skill_mapping_sets_active_per_analysis/draft_per_analysis）。

## 3. 数据库直写矩阵（DB 层）

- 在单个事务内执行（结束 finally 强制 rollback，不遗留数据）；每个用例在 SAVEPOINT 内运行：先插入合法基线（1 或 2 步）必须成功，最后一步违反目标约束必须抛出 IntegrityError 且错误信息包含目标约束/索引名。
- 共执行 128 个用例；覆盖 118 个约束/索引中的全部：112 个约束由本约束直接报错；6 个约束因被另一 CHECK 逻辑蕴含（同一非法值集合被更宽的 CHECK 先报出）而记录为被其蕴含（implication），均逐条验证报错约束在直接覆盖集合内：
  - ck_career_profile_revisions_status ← ck_career_profile_revisions_confirmed_at（后者条件枚举同 3 个 status 取值）
  - ck_gap_analyses_status ← ck_gap_analyses_confirmed_at（同上）
  - ck_gap_recommendations_reason ← ck_gap_recommendations_kind_reason_tuple（reason 枚举包含在 tuple 表达式中）
  - ck_jd_req_skill_map_review ← ck_jd_req_skill_map_mapped_shape（mapped 分支内 review_status 枚举与表级枚举同集）
  - ck_jd_req_skill_map_review_consistency ← ck_jd_req_skill_map_rule_tuple（一致性约束违反时必在 rule_tuple 合法元组之外）
  - ck_jd_req_skill_map_status ← ck_jd_req_skill_map_rule_tuple（mapping_status 枚举包含在 rule tuple 表达式中）
- 按任务书要求的分组覆盖（DB 直写均实测）：
  - 日期越界/年份范围：education/work 的 dates_order、date_year_range（0999/0001 年拒绝）、precision pair/values、month_first_day、current 与 end_date 组合；career_goals 的 target precision pair/values/month_first_day/year_range。
  - 规则元组（rule tuple）：skill_assessments 的 origin 枚举、rule_version_required（rule_based 为 NULL 或空白）、rule_version_forbidden（非 rule_based 携带 rule_version）；jd_requirement_skill_mappings 的 rule_tuple、mapped/unmapped/ambiguous shape、medium_review、review_consistency、reviewed_at 成对检查、method/confidence/status/review 枚举、skill_id_by_status、candidates_array、nonempty_versions。
  - kind/target：career_skill_evidence 的 target（self_declaration + education_record_id）、external_reference、self_declaration_note、kind、support_role；gap_analysis_items 的 kind、target_by_kind（unresolved 带 target；非 unresolved 缺 target）、resolution、resolution_by_kind、importance、requirement_type、json_objects、rule_version_nonempty；gap_recommendations 的 kind_reason_tuple、kind、reason、priority、rule_version_nonempty。
  - 重复唯一键：8 个 uq_* 唯一约束/索引与全部 17 个 UNIQUE（含部分唯一索引）均验证重复写入被拒绝且报告对应约束/索引名。
  - required level：0、5、NULL（theory/practice 各自）、非 unresolved 缺任一 level、requirement_unresolved 带非空 level。
  - requirement_unresolved (NULL,NULL) 合法路径：DB 直写合法基线步（uq_gap_analysis_items_analysis_req_unresolved 用例第 1 步）成功插入 (NULL,NULL)；真实生成 gap 中的 unresolved 项确认 200（见 §4）。
- 另：对真实 gap 的 item 直接 UPDATE required_theory_level 为 0 / 5 / NULL 均被 ck_gap_analysis_items_required_levels 拒绝（db_item_level_direct_rejections）。

## 4. Service / 生成器层矩阵（与 DB 层同一集合）

- API 修订创建（M1-05）非法输入矩阵 30 例：均 422，错误 code 在 {validation_error, date_year_out_of_range, date_order_invalid, cross_revision_reference, duplicate_skill_declaration, skill_not_found} 内；每例断言：响应 422、career_profile_revisions 行数不变、idempotency_records 总数不变且该 Idempotency-Key 无 ledger 行。覆盖：年份 0999/0001（date_year_out_of_range）、日期倒序（date_order_invalid）、月精度非 1 日、precision 对/枚举、current 带 end、highlights 非数组、sort_order<0、空白 institution/org/role/goal title、employment_type 非法、self/manual level 5/-1、manual_review 携带 rule_version（extra 字段）、self_declaration 缺 note、external 缺 reference、education 缺 ref/错配 work ref（cross_revision_reference）、evidence_kind/support_role 非法、self_declaration 带 source_reference、重复 skill（duplicate_skill_declaration）、未知 skill_id（skill_not_found）、根级多余字段。
- 合法边界：education 1000-01-01 至 9999-12-31（day）、goal 9999-12-31（day）、self_theory=0、self_practice=NULL → 201 且 ledger 恰 1 行（service_valid_boundary_201）。
- M2 review 非法输入 4 例（action=bogus、note 超 500、select 空 skill_ids、select 非 UUID）：均 4xx（实际 422 validation_error；断言 409/422），idempotency_records 总数不变、目标行 row_to_json 不变（无持久化、无 ledger）。
- M3 生成器 level 自检（_validate_generated_item_levels）：合法 4 组（requirement_unresolved(None,None)、no_gap(1,1)、skill_gap(4,4)、info_unknown(1,4)）通过；非法 10 组（skill_gap 0/5/NULL/True、practice 5/NULL、evidence_gap(0,None)、no_gap(2,None)、unresolved(1,1)/(None,2)）均抛 AppError 422 analysis_integrity_error。
- M3 确认完整性：把真实 gap 的非 unresolved 项 required_theory_level 改为另一合法 DB 值（1..4 内，DB CHECK 不拦截）后 confirm → 422 analysis_integrity_error，状态保持 draft；按记录原值恢复。
- 合法路径：真实生成的 gap 含 requirement_unresolved 且 required_theory_level/required_practice_level 均 NULL 的项；confirm → 200 且 status=confirmed（legal_unresolved_null_null_confirmed=true）。

## 5. 证据与产物

- docs/p3/evidence/P3_1_v1.2/id_logs/g07.jsonl：1 条记录（d05_id=T-D05-G07-N01、node、test_file、result=PASS、exit_code=0、时间、environment、data 含 db_inventory_total=118、db_check_count=101、db_unique_count=17、db_cases_executed=128、db_direct_constraints_reported=112、db_subsumed_constraints、service_cases 列表、generator_level_rejections、db_item_level_direct_rejections 等）。
- docs/p3/evidence/P3_1_v1.2/phase2_pytest.txt：命令原始输出（exit 0，1 passed）。
- docs/p3/P3_1_D05_137_TEST_LEDGER_v1.2.md：T-D05-G07-N01 行更新为 PASS；G07 统计 23 PASS / 3 BLOCKED / 1 NOT RUN；全量 137 = PASS 133 / FAIL 0 / BLOCKED 3 / NOT RUN 1。

## 6. 未执行与后续

- 阶段三 G07-B01/B02：缺少独立运维流程批准与数据库外备份/审计档案；本轮未取得批准，保持 BLOCKED（未实现任何生产备份/审计/清除运维功能）。
- 阶段四 G07-B03：合成夹具与运行期观察未执行，保持 BLOCKED。
- 阶段五 G07-I01：无独立授权，保持 NOT RUN。
