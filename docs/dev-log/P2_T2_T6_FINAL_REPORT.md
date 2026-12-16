# AI Career Workbench V3.0 — P2 T2–T6 实施报告与最终交付

- 日期：2026-12-16
- 授权：PO《P2-T2–T6 Official Execution Authorization》（架构门禁已解除）
- 基线 HEAD：\`cebe8d48dd5447a88b91a57680e25bf2ea3307b2\`（main，全程未做任何 git 写操作）
- 数据库：仅 \`workbench_test\`；最终 alembic revision \`0006\`；16 张业务表；未连接/未迁移 \`workbench\`
- 交付状态：P2-T2..T6 全部实现并通过真实质量门；已停止于最终产品验收与 Git 提交授权之前

## 1. 交付摘要

| 阶段 | 交付 | 关键结果 |
|---|---|---|
| P2-T2 | \`POST /repositories/discover\`（无请求体/无幂等键/只读固定根） | 7 项新测试通过；全量 376 passed |
| P2-T3 | git_snapshots / git_snapshot_files ORM + 迁移 0004 + 快照导入/读取/文件元数据端点 | 36 项新测试；412 passed |
| P2-T4 | engineering_evidence ORM + 迁移 0005 + 声明/上传/读取 + 受控存储 + Agent Intake | 48 项新测试；460 passed |
| P2-T5 | project_audits / audit_evidence_links / project_contributions ORM + 迁移 0006 + Fixture 审计/确认 + 贡献声明 + Dossier | 37 项新测试；497 passed |
| P2-T6 | Workspace UI（Next.js 16/React 19/TS strict）+ 真实 API E2E + 浏览器 DOM/交互验证 + 截图 | eslint/tsc/build exit 0；E2E 全部 PASS |

最终质量门：后端 ruff/mypy exit 0；**pytest 497 passed / 0 failed / 0 skipped**；前端 eslint/tsc/next build exit 0；真实 API E2E 10 组 PASS；Chrome headless DOM 检查 7/7 PASS；CDP 交互 7/7 PASS；8 张真实页面截图。

## 2. ORM / Migration / Schema 对照

Schema 依据：\`docs/DATABASE_SCHEMA_P2_T3_T5_PROPOSAL_R2.2.md\`（§2/§3/§4/§5，R1/R2 未修订条款继续有效）；ORM 全部位于 \`apps/api/app/domain/p2/entities.py\`，枚举位于 \`apps/api/app/domain/p2/enums.py\`。所有表：UUID 主键（Python 侧 uuid4 默认）、TIMESTAMPTZ 应用侧默认、**无 server_default**、VARCHAR + 命名 CHECK、FK 一律 RESTRICT、JSONB 整列赋值；nullable JSONB 使用 \`none_as_null=True\` 以写入 SQL NULL。

### 2.1 最终业务表集合（16 张）

| 分组 | 表 | ORM 类 | Migration | Schema |
|---|---|---|---|---|
| P1（保留） | jobs, job_revisions, runs, jd_analyses, requirements, requirement_evidence, idempotency_records | P1 entities（未改） | 0001/0002 | 未改 |
| P2-T1（保留） | projects, git_repositories, project_repositories | Project / GitRepository / ProjectRepository | 0003 | R2（未改） |
| P2-T3 | git_snapshots | GitSnapshot | 0004_p2_git_snapshots.py | R2.2 §2.1–§2.4 |
| P2-T3 | git_snapshot_files | GitSnapshotFile | 0004_p2_git_snapshots.py | R2.2 §2.5（含 mode↔object_type↔size 与 mode↔flags 交叉 CHECK） |
| P2-T4 | engineering_evidence | EngineeringEvidence | 0005_p2_engineering_evidence.py | R2.2 §3（三重来源×验证状态策略 CHECK） |
| P2-T5 | project_audits | ProjectAudit | 0006_p2_audit_contribution.py | R2.2 §4.1/§4.2 |
| P2-T5 | audit_evidence_links | AuditEvidenceLink | 0006_p2_audit_contribution.py | R2.2 §4.3（claim_key NOT NULL+格式 CHECK+新唯一键） |
| P2-T5 | project_contributions | ProjectContribution | 0006_p2_audit_contribution.py | R2.2 §5（JSONB array CHECK） |

### 2.2 关键约束/索引对照

- git_snapshots：ck_git_snapshots_snapshot_status / integrity_status / commit_sha / tree_sha / parent_commit_shas_array / status_combination / file_count / metadata_bytes；uq_git_snapshots_repository_commit；(repository_id, created_at DESC, id) 索引。
- git_snapshot_files：ck_git_snapshot_files_mode / object_type / object_sha / size_bytes / content_inspection_status / mode_object_type / mode_flags；uq_git_snapshot_files_snapshot_path(snapshot_id, path_raw_b64)。文件输出按 \`decode(path_raw_b64,'base64')\` 原始字节序（禁止 base64 文本序），应用层再排序。
- engineering_evidence：source_type / evidence_type / commit_sha / locator_object / content_hash / verification_status / verification_json_object / system_verified_policy / source_checked_policy / user_source_status_policy；ix_engineering_evidence_project_created / snapshot / repository。
- project_audits：status / version_number>0 / provider_name='fixture' / input_fingerprint 正则 / manifest object / output object / status-output_required / confirmed_at_required；uq_project_audits_project_version；ix_project_audits_project_created / parent。
- audit_evidence_links：link_role / claim_key_format（^[A-Za-z_][A-Za-z0-9_]*\[[0-9]+\]$ 且 ≤200）；uq_audit_evidence_links_audit_claim_evidence(audit_id, claim_key, evidence_id)（旧 uq(audit_id,evidence_id) 不存在）；ix_audit_evidence_links_evidence。
- project_contributions：version_number>0 / ai_assistance_level / self_assessed_proficiency / related_array / 5 个 claimed_* array CHECK；uq_project_contributions_project_version；ix_project_contributions_project_created / parent。

### 2.3 ORM↔DDL 对齐证据

- alembic \`env.py\` 追加 \`from app.domain.p2 import entities as p2_entities\`（仅注册，未改守卫/未改 0001–0003/未改 T1.6b 入口）。
- 迁移测试（tests/test_migration_0004.py / 0005 / 0006）在每个阶段执行 \`compare_metadata\` 零差异断言、列类型/非空/无 server default/约束集合/唯一键/FK RESTRICT/索引断言、增量 upgrade/repeatable/downgrade 往返，以及 standalone \`python -m alembic check\` exit 0。
- 最终 16 张业务表由 test_migration_0006.py 精确集合断言验证，并通过 FINAL_db_check.txt 的 pg_tables 查询复核。

## 3. API 契约一致性报告

冻结基线：\`docs/p2/API_CONTRACT_P2_V1_R2.3.md\`（rc5）+ Schema R2.2。全局约定沿用 T1：\`/api/v1\`、统一错误体 \`{code,message,request_id}\`、有状态写请求必须 Idempotency-Key、请求哈希 canonical JSON、列表信封、事务边界。

### 3.1 已实现端点

| 方法/路径 | 阶段 | 状态码/幂等 | 说明 |
|---|---|---|---|
| POST /repositories/discover | T2 | 200；无 Idempotency-Key | extra=forbid 无参数；只读固定 workspace root；响应四键；503 workspace_root_unavailable / git_unavailable |
| POST /repositories/{id}/snapshots | T3 | 201 新建 / 200 既有重验证 / 同键重放存储状态；operation repositories:import_snapshot(scope=repository_id) | 事务外受控 Git 读取 → 单事务 Snapshot+Files；身份元数据永不覆盖；manifest 差异 integrity_failed 保留原始；错误码按 R2.3 §4/§7 映射 |
| GET /repositories/{id}/snapshots | T3 | 200 | created_at DESC, id 分页 |
| GET /snapshots/{id} | T3 | 200 / 404 snapshot_not_found | 完整 Snapshot 字段 |
| GET /snapshots/{id}/files | T3 | 200 / 404 snapshot_not_found | 原始路径字节序分页；仅元数据 |
| POST /projects/{id}/evidence | T4 | 201；projects:create_evidence(scope=project_id) | public extra=forbid；服务端固定 user_declared/unverified；保留键拒绝；跨项目引用 422 先于归档 409；行锁 |
| POST /projects/{id}/evidence/uploads | T4 | 201；projects:create_evidence(scope=project_id) | multipart 单 file part；≤10 MiB；文件名清洗+扩展名拒绝；受控存储；同键重放不落盘不占容量；DB 三态补偿；503 upload_commit_uncertain / upload_storage_unavailable / upload_integrity_failed；422 upload_too_large / upload_storage_full / rejected_binary / rejected_sensitive / validation_error |
| GET /projects/{id}/evidence | T4 | 200 / 404 project_not_found | source_type/evidence_type 过滤分页 |
| GET /evidence/{id} | T4 | 200 / 404 evidence_not_found | Evidence 无 DELETE |
| POST /projects/{id}/audits | T5 | 201；projects:create_audit(scope=project_id) | Fixture/Rule 确定性 Provider；失败持久化 failed 版本仍 201；manifest+指纹+版本号 Project 行锁；links 同事务；parent supersede 规则 |
| POST /audits/{id}/confirm | T5 | 200；audits:confirm(scope=audit_id) | 仅 review_required→confirmed；不修改 output_json；409 audit_not_confirmable / audit_already_confirmed；归档 409 |
| GET /projects/{id}/audits, GET /audits/{id} | T5 | 200 / 404 | 列表/详情 |
| POST /projects/{id}/contributions | T5 | 201；projects:create_contribution(scope=project_id) | related_evidence_ids ≤200、禁重复（duplicate_evidence_reference）、存在性/同项目校验、同事务版本分配；不计算百分比、不产生 system_verified |
| GET /projects/{id}/contributions | T5 | 200 / 404 project_not_found | 历史分页 |
| GET /projects/{id}/dossier | T5 | 200 / 404 project_not_found / 500 internal_error | 7 分区有界查询；确定性截断 P1–P7；2 MiB 预算；policy=p2-dossier-truncation-v1；响应字节即度量字节 |

### 3.2 契约专项确认

- **Archived 门控**：公开写端点（证据声明/上传、审计创建/确认、贡献创建、项目关联/解除）均在项目行锁下判定 409 project_archived；跨项目引用 422 cross_project_reference 先于归档判定；幂等重放存储响应不受后续归档影响；GET 允许。
- **Evidence 来源隔离**：公开只创建 user_declared（声明）与 user_uploaded（上传）；agent_reported 仅进程内 AgentReportIntakeService（无公开 HTTP 端点，测试确认真实路由 404/405）；git_metadata/system_verified 由内部服务创建并校验 verification_json 字段完整性；DB CHECK 兜底 agent_reported/user_declared 状态集合；initial unverified 永不自动升级。
- **上传子系统**：双向根隔离 fail-closed；上传根内业务路径 reparse 检查；OS 整文件锁 + 进程内守卫；派生存量配额（无累加账本）；预留/转换/释放；append-only journal；启动对账（活跃 reservation 保护 final/tmp、DB 引用裁决、DB 不可达 fail-closed）；单缓冲校验读取（size/hash 相同缓冲返回，不重读磁盘）。multipart 解析使用 stdlib 实现，**未新增依赖**。
- **Audit**：12 字段严格输出；link_role supports/contradicts/context 与 claim_key 规则；links 与 Audit 同事务；逐结论一致性校验；Provider 常量 persistence；状态机与 parent supersede；confirm 不改 output_json。
- **Dossier**：所有分区有界 SQL（LIMIT/COUNT/GROUP BY）；排序与平局 id 规则；固定 P1–P7 单步截断；total_count/来源计数不受截断影响；同 DB 状态逐字节一致（测试验证）。
- **资源限额**：git 限额沿用既有配置校验；新增 p2_upload_max_file_bytes（≤10 MiB）、p2_upload_max_total_bytes（≤1 GiB）、p2_dossier_max_bytes（≤2 MiB）越界在 Settings 加载期失败关闭。
- **未实现/明确不在公开范围**：上传内容读取仅内部 read_verified_content（V1.0 未冻结公开内容端点）；无公开 agent-reports 端点；无真实 LLM；无仓库代码执行入口。

## 4. 真实质量门（最终执行）

| 检查 | 命令（cwd） | 结果 | 日志 |
|---|---|---|---|
| ruff | \`.venv\\Scripts\\ruff.exe check .\`（apps/api） | All checks passed! exit 0 | docs/dev-log/P2_T2_T6_GATE/FINAL_ruff.log |
| mypy strict | \`.venv\\Scripts\\mypy.exe\`（apps/api） | Success: no issues found in 59 source files, exit 0 | FINAL_mypy.log |
| pytest 全量 | \`.venv\\Scripts\\pytest.exe -q --tb=line --basetemp .pytest_cache\\tmp\`（apps/api） | **497 passed, 1 warning in 75.64s, exit 0; 0 failed / 0 skipped** | FINAL_pytest.log |
| eslint | \`node .../eslint/bin/eslint.js .\`（apps/web） | exit 0 | FINAL_eslint.log |
| tsc | \`node .../typescript/bin/tsc --noEmit\`（apps/web） | exit 0 | FINAL_tsc.log |
| next build | \`node .../next/dist/bin/next build\`（apps/web） | Compiled successfully；Route / 静态生成；exit 0 | FINAL_web_build.log |

测试分层：既有 369 项全部保留 + T2 7 + T3 36 + T4 48 + T5 37 = 497。既有测试仅按授权/合同做必要期望更新（T2 后旧 discover=405 断言改为 200+四键；head/表集合断言随 0004–0006 更新），未删除或弱化断言。

## 5. E2E / 浏览器 / 截图证据

- **API E2E**：\`docs/dev-log/P2_T2_T6_GATE/e2e_seed.py\` 对真实 FastAPI 服务（workbench_test）执行全部 10 组验收步骤，全部 PASS，日志 \`e2e_acceptance.log\`，关键 ID 在 \`e2e_ids.json\`。覆盖：多项目、多仓库共享、discover、commit 导入/快照/文件元数据、HEAD 前进旧快照不变、公开声明+真实 multipart 上传+内部三类来源、Fixture 审计 v1/v2/v3 与确认/supersede、贡献 v1/v2、Dossier 分区、unlink 保留共享历史、归档门控/无公开 agent 路由/二进制拒绝/缺幂等键。
- **浏览器 DOM 检查**：Chrome headless 对 7 个页签渲染内容断言 7/7 PASS（\`ui_e2e_checks.log\`）。
- **CDP 交互 E2E**：\`ui_e2e_interactions.mjs\` 真实点击页签并断言 7/7 PASS（\`ui_e2e_interactions.log\`）。
- **截图**：docs/dev-log/P2_T2_T6_GATE/screenshots/ projects.png、repositories.png、snapshots.png、evidence.png、audits.png、contributions.png、dossier.png、dossier_full.png。
- **运行时说明**：E2E 使用合成 git 仓库位于 \`apps/api/.pytest_cache/e2e/workspace\`、上传根位于 \`apps/api/.pytest_cache/e2e/uploads\`（均被 gitignore，非用户仓库）；uvicorn/Next/Chrome 进程已停止。

## 6. 数据库安全与 Git 状态

- docs/dev-log/P2_T2_T6_GATE/FINAL_db_check.txt：acw-db healthy；\`workbench_test|0006\`；业务表 16 张（audit_evidence_links, engineering_evidence, git_repositories, git_snapshot_files, git_snapshots, idempotency_records, jd_analyses, job_revisions, jobs, project_audits, project_contributions, project_repositories, projects, requirement_evidence, requirements, runs）；pg_stat_activity 经 workbench_test 查询仅 \`workbench_test|1\`（核验自身），无 workbench 连接。
- docs/dev-log/P2_T2_T6_GATE/FINAL_git_status.txt：HEAD 仍为 \`cebe8d48dd5447a88b91a57680e25bf2ea3307b2\`，branch=main；未执行 git add/commit/push/reset/clean/stash/rebase；未配置 remote；既有工作区修改与未跟踪文件保留；迁移目录 0001–0006（0001–0003 未修改）。
- workbench_test 留有少量合成测试/E2E 数据（仅测试库合成数据）；未写入真实简历/面试记录/密钥。

## 7. 未执行项与剩余风险

1. 未连接/迁移 \`workbench\` 开发库（授权禁止）；未执行任何 Git 提交/推送/远端配置；未部署生产环境。
2. 未接入真实 LLM（冻结设计为 Fixture/Rule 确定性 Provider）；未实现公开的上传内容读取端点（契约范围外）。
3. 浏览器自动化使用 Chrome headless + 自写 CDP Node 脚本（未引入 Playwright 等依赖）；覆盖真实渲染与页签交互，但未对每个表单写操作做浏览器级自动化（写路径由真实 HTTP API E2E 脚本覆盖）。
4. 上传子系统跨进程锁由 OS byte-range 锁 + 进程内守卫实现，未做多进程压力测试；Dossier 截断测试覆盖 P1 优先与全清空骨架场景，未逐一枚举所有中间预算点。
5. 前端构建依赖既有 \`node_modules\` 与 bundled Node 24 路径（PATH 未设置 npm）；本次使用 node 直接调用 eslint/tsc/next，未新增 npm 依赖。

## 8. 交付文件

- 报告：docs/dev-log/P2_T2_T6_FINAL_REPORT.md
- 完整 P2_LOG：docs/dev-log/P2_LOG.md（§16 T2、§17 T3、§18 T4、§19 T5、§20 T6）
- 增量 Diff：P2_T2_T6_incremental_diff.patch（根目录）
- 提交归档：P2_T2_T6_Submission_2026-12-16.zip（根目录，含报告、diff、契约、P2_LOG、质量门日志、E2E 日志/脚本、DB/Git 核验、截图）
- 冻结契约：docs/p2/API_CONTRACT_P2_V1_R2.3.md、docs/DATABASE_SCHEMA_P2_T3_T5_PROPOSAL_R2.2.md（未修改）
