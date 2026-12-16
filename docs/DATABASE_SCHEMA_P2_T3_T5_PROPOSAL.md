# DATABASE_SCHEMA P2 — T3-T5 契约提案（六张新表）

- 文档版本：1.0-rc1
- 状态：**Proposed — 提交 ChatGPT 架构审查；批准前不创建任何 ORM/Migration**
- 日期：2026-12-16
- 依据：P2_DESIGN V1.0 §5-§9/§11、ADR-P2-003/005/006/007、DATABASE_SCHEMA_P2_PROPOSAL_R2（T1 已验收约定）
- 范围：T3 `git_snapshots` / `git_snapshot_files`；T4 `engineering_evidence`；T5 `project_audits` / `audit_evidence_links` / `project_contributions`
- 不变量：不修改 0001/0002/0003；不修改 P1 七表与 T1 三表；FK 一律 RESTRICT；迁移仅 workbench_test（同连接 `SELECT current_database()` 守卫，沿用 env.py 现有机制，不改守卫）。

------------------------------------------------------------------------

## 0. 沿用 T1 约定

- PK：`Uuid`（Python uuid4 应用侧生成）；时间戳 `DateTime(timezone=True)` 应用侧赋值，**无 server_default**。
- 命名：`ck_<table>_<rule>`、`uq_<table>_<cols>`、`ix_<table>_<cols>`。
- JSONB 列应用侧默认空 list/dict；字符串枚举用 CHECK 约束固化。
- Repository 显式 Session、调用方拥有事务；唯一冲突 `begin_nested` 内按约束名识别 → 复用既有记录。
- 业务表总数：P1 七表 + T1 三表 + 本提案六表 = **十六张**（alembic_version 除外）。

------------------------------------------------------------------------

## 1. T3 — git_snapshots（Migration 0004）

| 列 | 类型 | 约束 |
|---|---|---|
| id | Uuid | PK |
| repository_id | Uuid | FK git_repositories.id RESTRICT, NOT NULL |
| commit_sha | String(64) | NOT NULL, ck 正则 `^[0-9a-f]{40}$|^[0-9a-f]{64}$` |
| tree_sha | String(64) | NOT NULL, 同上正则 |
| parent_commit_shas | JSONB | NOT NULL, 默认 []（元素为完整 SHA，应用校验） |
| author_name | String(500) | NOT NULL |
| author_email | String(320) | NOT NULL |
| committer_name | String(500) | NOT NULL |
| committer_email | String(320) | NOT NULL |
| author_timestamp | BigInteger | NOT NULL（unix 秒，允许负值/异常值原样记录） |
| committer_timestamp | BigInteger | NOT NULL |
| author_tz | String(6) | NOT NULL（如 +0800） |
| committer_tz | String(6) | NOT NULL |
| commit_message | Text | NOT NULL（UTF-8 replace 展示文本） |
| commit_message_raw_b64 | Text | NOT NULL（原始字节可逆表示） |
| commit_encoding | String(50) | NULL（commit encoding 头） |
| imported_at | DateTime(tz) | NOT NULL |
| snapshot_status | String(20) | NOT NULL, 默认 available, ck IN (available, unavailable, integrity_failed) |
| integrity_status | String(20) | NOT NULL, 默认 pending, ck IN (pending, verified, failed) |
| last_verified_at | DateTime(tz) | NULL |
| file_count | Integer | NOT NULL, ck >= 0 |
| metadata_bytes | BigInteger | NOT NULL, ck >= 0 |
| importer_version | String(50) | NOT NULL |
| created_at / updated_at | DateTime(tz) | NOT NULL |

- `uq_git_snapshots_repository_commit UNIQUE(repository_id, commit_sha)` — BR-P2-003/§5.1 幂等身份。
- `ix_git_snapshots_repository_created (repository_id, created_at DESC, id)` — 历史列表。
- 重导入同 Commit：复用行，仅更新 snapshot_status/integrity_status/last_verified_at/updated_at（验证事实）；身份与元数据不变。
- **不持久化任何 Blob 内容**（BR-P2-004）。

## 2. T3 — git_snapshot_files（Migration 0004）

| 列 | 类型 | 约束 |
|---|---|---|
| id | Uuid | PK |
| snapshot_id | Uuid | FK git_snapshots.id RESTRICT, NOT NULL |
| path_raw_b64 | Text | NOT NULL（原始路径字节 Base64，可逆身份） |
| path_display | Text | NOT NULL（UTF-8 replace 展示） |
| mode | String(6) | NOT NULL（100644/100755/120000/160000/040000） |
| object_type | String(10) | NOT NULL, ck IN (blob, tree, commit) |
| object_sha | String(64) | NOT NULL, 同 SHA 正则 |
| size_bytes | BigInteger | NULL, ck >= 0（gitlink/tree 无尺寸） |
| is_symlink | Boolean | NOT NULL, 默认 false |
| is_submodule | Boolean | NOT NULL, 默认 false |
| content_inspection_status | String(30) | NOT NULL, 默认 not_inspected, ck IN (not_inspected, inspected, too_large, rejected_binary, rejected_sensitive, rejected_encoding) |
| created_at / updated_at | DateTime(tz) | NOT NULL |

- `uq_git_snapshot_files_snapshot_path UNIQUE(snapshot_id, path_raw_b64)` — §9.3 Snapshot+Path 唯一（以可逆原始字节为键，非展示文本）。
- 唯一约束前缀已覆盖 snapshot_id 查询，不另建重复索引。
- 批量写入与 Snapshot 同事务原子完成（§11.4）；失败整体回滚。
- symlink/gitlink 仅元数据；不跟随、不初始化（BR-P2-002/§4.3）。

## 3. T4 — engineering_evidence（Migration 0005）

| 列 | 类型 | 约束 |
|---|---|---|
| id | Uuid | PK |
| project_id | Uuid | FK projects.id RESTRICT, NOT NULL |
| repository_id | Uuid | FK git_repositories.id RESTRICT, NULL |
| snapshot_id | Uuid | FK git_snapshots.id RESTRICT, NULL |
| commit_sha | String(64) | NULL, SHA 正则（非空时） |
| source_type | String(20) | NOT NULL, ck IN (git_metadata, user_uploaded, user_declared, agent_reported, system_verified) |
| evidence_type | String(20) | NOT NULL, ck IN (design, implementation, test, issue, decision, review, contribution, release, other) |
| title | String(300) | NOT NULL |
| description | Text | NULL |
| source_reference | Text | NOT NULL（定位引用） |
| locator_json | JSONB | NOT NULL, 默认 {} |
| content_hash | String(64) | NULL, ck 非空时 `^[0-9a-f]{64}$`（仅实际持久化材料） |
| verification_status | String(20) | NOT NULL, 默认 unverified, ck IN (unverified, source_checked, system_verified, rejected, stale) |
| verification_json | JSONB | NULL；**ck：verification_status <> 'system_verified' OR verification_json IS NOT NULL** |
| created_by | String(100) | NULL（单用户固定 "local_user"，应用赋值） |
| created_at / updated_at | DateTime(tz) | NOT NULL |

- `ix_engineering_evidence_project_created (project_id, created_at DESC, id)`。
- `ix_engineering_evidence_snapshot (snapshot_id)` 非唯一。
- 来源×验证状态规则、跨 Project 引用拒绝在 Service 层强制（API 契约 §5.1），配套集成测试。
- `agent_reported`/`user_declared` 永不自动升级 system_verified（BR-P2-007/011）。

## 4. T5 — project_audits（Migration 0006）

| 列 | 类型 | 约束 |
|---|---|---|
| id | Uuid | PK |
| project_id | Uuid | FK projects.id RESTRICT, NOT NULL |
| version_number | Integer | NOT NULL, ck > 0 |
| parent_audit_id | Uuid | FK project_audits.id RESTRICT, NULL（自引用；同 Project 应用强制） |
| status | String(20) | NOT NULL, 默认 draft, ck IN (draft, generating, review_required, confirmed, failed, superseded) |
| provider_name | String(50) | NOT NULL（V1.0 固定 fixture） |
| provider_version | String(50) | NOT NULL |
| template_version | String(50) | NOT NULL |
| input_manifest_json | JSONB | NOT NULL（输入清单：project 版本、repositories、snapshots、evidence ids+hashes、provider/template 版本、generated_at） |
| input_fingerprint | String(64) | NOT NULL, SHA-256 hex |
| output_json | JSONB | NULL（12 字段结构；review_required/confirmed/superseded 必须非空，应用强制） |
| generated_at | DateTime(tz) | NULL |
| confirmed_at | DateTime(tz) | NULL；**ck：status <> 'confirmed' OR confirmed_at IS NOT NULL** |
| created_at / updated_at | DateTime(tz) | NOT NULL |

- `uq_project_audits_project_version UNIQUE(project_id, version_number)` — 版本 Project 内唯一；行锁内分配。
- `ix_project_audits_project_created (project_id, created_at DESC, id)`。
- confirmed 内容不可原位覆盖（BR-P2-010）；修订=新版本+parent；状态机按 API 契约 §6.1 冻结。
- 不重用 P1 runs（design §9.4）。

## 5. T5 — audit_evidence_links（Migration 0006）

| 列 | 类型 | 约束 |
|---|---|---|
| id | Uuid | PK |
| audit_id | Uuid | FK project_audits.id RESTRICT, NOT NULL |
| evidence_id | Uuid | FK engineering_evidence.id RESTRICT, NOT NULL |
| link_role | String(30) | NOT NULL, 默认 supports, ck IN (supports, contradicts, context) |
| claim_key | String(200) | NULL（对应 output_json 结论项键） |
| created_at | DateTime(tz) | NOT NULL（仅创建，关联不可变） |

- `uq_audit_evidence_links_audit_evidence UNIQUE(audit_id, evidence_id)`。
- `ix_audit_evidence_links_evidence (evidence_id)` 非唯一。
- **同 Project 规则**：audit.project_id == evidence.project_id，Service 强制 + 集成测试（跨 Project 拒绝 422）；DB 层以 FK RESTRICT 保证引用存在。

## 6. T5 — project_contributions（Migration 0006）

| 列 | 类型 | 约束 |
|---|---|---|
| id | Uuid | PK |
| project_id | Uuid | FK projects.id RESTRICT, NOT NULL |
| version_number | Integer | NOT NULL, ck > 0 |
| parent_contribution_id | Uuid | FK project_contributions.id RESTRICT, NULL |
| responsibility_area | String(200) | NOT NULL |
| claimed_tasks | JSONB | NOT NULL, 默认 [] |
| claimed_design_decisions | JSONB | NOT NULL, 默认 [] |
| claimed_implementation | JSONB | NOT NULL, 默认 [] |
| claimed_testing | JSONB | NOT NULL, 默认 [] |
| claimed_reviews | JSONB | NOT NULL, 默认 [] |
| ai_assistance_level | String(20) | NOT NULL, ck IN (none, limited, substantial, dominant) |
| self_assessed_proficiency | String(20) | NULL, ck IN (novice, advanced_beginner, competent, proficient, expert) |
| notes | Text | NULL |
| related_evidence_ids | JSONB | NOT NULL, 默认 []（元素 UUID 字符串；同 Project+存在性应用强制） |
| created_at / updated_at | DateTime(tz) | NOT NULL |

- `uq_project_contributions_project_version UNIQUE(project_id, version_number)`。
- `ix_project_contributions_project_created (project_id, created_at DESC, id)`。
- **设计取舍说明**：related_evidence_ids 采用 JSONB 列而非第七张关联表——design §9.1 仅列六张新表；声明侧引用为轻量列表，同 Project 校验在 Service 层（与 audit_evidence_links 的 DB 级 N:M 区分）。若审查席要求独立关联表，须修订 design §9.1 后另行提案。
- 声明与 Verified Evidence 分表存储（BR-P2-008）；不推导贡献百分比。

------------------------------------------------------------------------

## 7. Migration 计划

| Migration | 阶段 | 内容 | downgrade |
|---|---|---|---|
| 0004_p2_git_snapshots | T3 | git_snapshots → git_snapshot_files | 逆序 drop |
| 0005_p2_engineering_evidence | T4 | engineering_evidence | drop |
| 0006_p2_audit_contribution | T5 | project_audits → audit_evidence_links → project_contributions | 逆序 drop |

- 每个迁移沿用 env.py 现有 workbench_test 守卫与 connection injection 机制，**不改守卫、不改 T1.6b 入口、不改 workbench 目标常量**。
- env.py 按阶段追加新 entities 显式导入（仅注册，不改其他逻辑）；独立 `python -m alembic check` 验证无非预期漂移。
- 每阶段配套：迁移可重复性测试、精确表集合断言更新（P1∪P2 全量十六表）、Schema 约束测试、ORM↔DDL 对照。
- 0001/0002/0003 永不修改；不执行开发数据库迁移。

## 8. 审查检查清单

- [ ] ChatGPT 审查：列类型/约束/索引/唯一键/状态机/同 Project 规则/JSONB 取舍
- [ ] ChatGPT 审查：Migration 分段与守卫沿用
- [ ] 批准后按 T3→T4→T5 顺序创建 ORM/Migration（每阶段先 ORM 对照再迁移）