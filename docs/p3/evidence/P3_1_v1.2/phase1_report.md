# P3.1 D05 剩余验收 阶段一报告（v1.2 证据，含 4 项 FAIL 修复复测）

- 日期：2026-12-21；范围：任务书阶段一（G01–G06 逐 ID 验收，共 105 个 ID 级节点）；阶段二 G07-N01 见 phase2_report.md。
- 基线：交接提交 4bf83a8，实际 HEAD ba6703f（未执行 Git 写操作；v1.1 报告/台账保留）。
- 环境：PostgreSQL 17.12，current_database()=workbench_test（env.txt）；Python 3.13.16；pytest 8.4.2。只连接 workbench_test，未读取 .env/密钥。

## 1. 终态统计（G01–G06）

| 组 | 总数 | PASS | FAIL | BLOCKED | NOT RUN |
|---|---:|---:|---:|---:|---:|
| G01 | 15 | 15 | 0 | 0 | 0 |
| G02 | 23 | 23 | 0 | 0 | 0 |
| G03 | 25 | 25 | 0 | 0 | 0 |
| G04 | 16 | 16 | 0 | 0 | 0 |
| G05 | 15 | 15 | 0 | 0 | 0 |
| G06 | 16 | 16 | 0 | 0 | 0 |

- 阶段一 105 个独立节点（v1.1 中 G01–G06 的 NOT RUN 项）全部 PASS；G06 既有 5 项（N01/N02/B01/B04/B05）沿用 v1.1 节点映射，故 G01–G06 合计 110 项全部 PASS。
- 每个 ID 一个独立 pytest 节点 test_d05_gNN_[pnbci]NN_*；执行时由 apps/api/tests/d05_support.py 写入 id_logs/gNN.jsonl（字段：d05_id、node、test_file、result、exit_code、started_at/finished_at、environment{current_database,server_version,python,pytest}、error、data）。
- 映射表：docs/p3/evidence/P3_1_v1.2/id_mapping_v1.2.md（106 行，含 G07-N01）。

## 2. 执行命令与退出码

```
cd apps/api
.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider \
  tests/test_d05_g01.py tests/test_d05_g02.py tests/test_d05_g03.py \
  tests/test_d05_g04.py tests/test_d05_g05.py tests/test_d05_g06.py
```

- 阶段一最终运行：退出码 0；105 passed, 2 warnings（phase1_pytest.txt）。
- 全量后端回归（含本轮新增测试）：pytest -q tests → 退出码 0；758 passed（full_backend_pytest.txt）。
- 环境探测：.scratch/probe_db.py → test_db_name=workbench_test、connected_db=workbench_test、PostgreSQL 17.12（env.txt）。

## 3. 阶段一初轮 4 个真实 FAIL 与授权修复（当前 0 FAIL）

初轮运行（101 passed / 4 failed，exit 1）发现 4 个实现缺口；经用户明确授权修复实现代码后逐项复测通过（phase1_fix_rerun.txt：4 passed，退出码 0）：

### 3.1 T-D05-G01-N07 — M1 脏数据跨修订引用读取未 fail-closed
- 现象：公开请求不可构造跨修订引用（extra 字段 422 validation_error；未知 client_ref 422 cross_revision_reference）；但 DB 夹具把 rev1 的 career_skill_evidence.education_record_id 指向另一修订的 education 行后，GET /api/v1/career-profile-revisions/{rev1} 仍 200 并返回脏引用。
- 修复：apps/api/app/services/career_profiles.py 的 get_revision_detail 增加读路径完整性校验——educations/works/assessments 的 id 集合与 evidence/assessment 的 profile_skill_id 归属；跨修订或跨子行引用即 internal_error(500) fail-closed。
- 复测：PASS（脏夹具请求返回 500 internal_error，不再暴露脏引用）。

### 3.2 T-D05-G02-N07 — M3 确认未检出快照 jd.requirements 字段篡改
- 现象：extra_key、数组逆序、catalog_skills_consumed 字段篡改均 422 analysis_integrity_error；篡改 input_snapshot_json.jd.requirements[0].name 后 confirm 仍 200 并置 confirmed。
- 修复：apps/api/app/services/gap_analyses.py 的 _validate_analysis_integrity 增加参数 jd_analysis（生成与确认两处调用传入）；按 digest_jd_analysis_content 用快照 jd.requirements + 持久化 analysis 的 schema/taxonomy/summary_json/unknowns_json 重算 jd_analysis_content_digest 并与快照值比对，不一致 → 422 analysis_integrity_error。
- 复测：PASS（jd_requirement_field 篡改 → 422，状态保持 draft，无 ledger）。

### 3.3 T-D05-G03-N10 — DB 提交失败未映射 503 database_unavailable
- 现象：SQLAlchemy Session.before_commit 注入 OperationalError 时，回滚/同 key 重试恰一次/重放均正确，但失败响应为 500 internal_error。
- 修复：apps/api/app/main.py 注册 OperationalError / InterfaceError / sqlalchemy.exc.TimeoutError 异常处理器 → 503 database_unavailable（事务仍由 run_in_transaction 回滚；无成功 DTO、无 ledger）。
- 复测：PASS（注入请求 503 database_unavailable；业务行与 ledger 未落库；同 key 重试 201 恰一次并重放一致）。

### 3.4 T-D05-G05-N04 — M3 读取重复 origin 评价未 fail-closed
- 现象：DB 唯一约束 uq_skill_assessments_skill_origin 正确拒绝重复行；公开输入 422 duplicate_skill_declaration；但 monkeypatch 注入同 profile_skill 同 origin 重复评价后 M3 generate 返回 201。
- 修复：apps/api/app/services/gap_analyses.py 的 _assessment_dicts 增加 (profile_skill_id, assessment_origin) 重复检测，重复即 _integrity() → 422 analysis_integrity_error（不落库、不写 ledger）。
- 复测：PASS。

修复涉及实现文件（git diff --stat）：apps/api/app/main.py、apps/api/app/services/career_profiles.py、apps/api/app/services/gap_analyses.py、apps/api/tests/conftest.py（仅新增 pytest_runtest_makereport 钩子用于准确记录 PASS/FAIL）。

## 4. 口径与解释说明（未弱化断言）

- T-D05-G01-N01：请求体/路径 owner_id、created_by → 422 validation_error；查询参数与 HTTP 头按 D05 §7.2 冻结口径「未声明查询参数忽略（FastAPI 默认）」验证为被忽略、owner 取自服务端配置且不写库（§4.4 与 §7.2 措辞差异已记录）。
- 依赖状态说明：节点在既有 workbench_test 数据上运行（随机 owner + 独立夹具；G01-P03 共享技能校验改为分页读取全部技能目录，避免 limit=200 截断误判；G03-N03/N06 ledger 断言改为按子用例即时采集；G03-N08 恢复项按记录原值还原；G03-C05 使用 referenced_fact_validity 字段；G03-N12 取 §6.1 M1-05 段落内 token 顺序检查）。
- 隐私/错误/枚举/日期/版本断言保持 v1.1 的严格矩阵未删除、未跳过、未弱化。

## 5. 证据文件（docs/p3/evidence/P3_1_v1.2/）

- env.txt：数据库/版本探测 + python/pytest 版本
- phase1_pytest.txt：阶段一最终输出（exit 0；105 passed）
- phase1_fix_rerun.txt：4 个 FAIL 节点修复后复测（exit 0；4 passed）
- full_backend_pytest.txt：全量后端回归（exit 0；758 passed）
- id_logs/g01.jsonl … g06.jsonl：105 条逐 ID 结构化记录
- id_mapping_v1.2.md：ID→节点→结果→证据映射表（含 G07-N01）
- file_sha256.txt：全部新增/修改文件与证据的 SHA-256

## 6. 未修改与未执行

- 未修改：P3.0 冻结设计、Registry v1.18、Freeze Manifest、GOV06/07、D01–D05 正文、ADR、既有迁移 0001–0009、v1.1 报告与台账、P3 前端代码。
- 未执行：Git 写操作；M4/生产迁移/发布；阶段三～五（B01/B02 审批、B03 运行期观察、I01 演练）。
