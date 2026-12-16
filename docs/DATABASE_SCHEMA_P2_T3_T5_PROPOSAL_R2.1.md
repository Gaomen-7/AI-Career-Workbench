# DATABASE_SCHEMA P2 — T3-T5 契约 R2.1（最终架构修订：Snapshot File 交叉 CHECK）

- 文档版本：2.1-rc1（取代 R2：DATABASE_SCHEMA_P2_T3_T5_PROPOSAL_R2.md）
- 状态：**Proposed — 提交 ChatGPT 集中复审；批准前不创建 ORM/Migration**
- 日期：2026-12-16
- 修订依据：System Architect 最终架构审查意见 B（Snapshot File Mode/Object Type 交叉字段 CHECK）+ PO 2026-12-16 正式授权
- 本修订仅改 §2.5（增 git_snapshot_files 交叉字段 CHECK），六表总体结构与其余条款不变
- 不变量：不修改 0001/0002/0003；不修改 P1 七表与 T1 三表；FK 一律 RESTRICT；迁移仅 workbench_test（同连接 `SELECT current_database()` 守卫沿用 env.py 现有机制，不改守卫、不改 T1.6b 入口）。
- R1 中未被本文件修订的条款继续有效（列基础定义、命名约定、Repository 事务约定、Migration 分段计划）。

------------------------------------------------------------------------

## 1. 审查意见 → 修订对照

| 审查项 | R2 修订 |
|---|---|
| §3.1 Tree Manifest 与 Adapter 不一致（阻断） | Adapter 已改 `ls-tree -r -t`（含目录 Tree 节点）；本文件冻结 manifest 语义、file_count、metadata_bytes 公式、排序与唯一性 |
| §3.2 Snapshot 状态语义 | 冻结状态组合 CHECK + 重导入/重验证规则（元数据不可覆盖） |
| §3.3 Evidence 可信度 | DB 级来源×验证状态 CHECK 加强；verification_json 服务端结构校验；公开创建权限分离（见 API R2 §5） |
| §3.4 Contribution JSONB | 接受六表设计；冻结引用规则（禁物理删除、同事务校验、UUID 去重、长度上限） |
| §3.5 Audit 工程约束 | fingerprint/output_json/provider_name CHECK；input_manifest 完整字段与规范化哈希；link_role/claim_key 生成规则 |
| §3.6 索引与字段细节 | 三个 parent/repository 索引；JSONB 类型 CHECK；长度与 Adapter 常量一致 |
| §3.7 Migration | 方向已认可；0004/0005/0006 仍待本 R2 批准后创建 |
| R2.2-B：Snapshot File Mode/Object Type | §2.5：git_snapshot_files 增 mode ↔ object_type ↔ size_bytes 三字段交叉 CHECK（blob↔三文件模式且 size 非空；tree↔040000 且 size 为 NULL；commit↔160000 且 size 为 NULL）；六表结构不变 |

------------------------------------------------------------------------

## 2. git_snapshots / git_snapshot_files（T3，Migration 0004）

### 2.1 Manifest 语义（冻结，回应 §3.1）

- Adapter 使用 `git ls-tree -r -t -z -l --full-tree <tree_sha>`：**manifest 同时包含文件条目与目录 Tree 节点**（mode 040000 / object_type tree）。Schema 保留 040000/tree 支持，与实现一致。
- `file_count` = manifest 条目总数（blob + tree + gitlink），含目录节点；命名沿用设计 §5.2，语义以本条为准。
- 排序：按**原始路径字节升序**（不是 base64 文本序）；确定性、可复现。
- 唯一性：`UNIQUE(snapshot_id, path_raw_b64)`；同一 Tree 内路径天然唯一，目录节点与文件路径不冲突。
- `metadata_bytes` 确定性公式（导入时计算并持久化）：

```
metadata_bytes = len(commit_raw_object_bytes)
               + Σ_entries ( len(path_raw_bytes) + len(mode_ascii)
                           + len(object_type_ascii) + len(object_sha_ascii) + 9 )
```

  其中 9 = 8 字节 size 字段 + 1 字节 flags（symlink/submodule）。commit_raw_object_bytes 为 `cat-file commit` 原始输出字节。重导入不得改变该值（身份元数据不可覆盖）。

### 2.2 Snapshot 状态组合（冻结，回应 §3.2）

原则：
1. Repository 不可访问 ≠ Snapshot 历史损坏；unavailable 与 integrity_failed 严格区分。
2. 已保存的 Snapshot 身份与元数据（commit/tree/parents/identities/message/manifest/file_count/metadata_bytes）**永不被重导入覆盖**。
3. 重导入/重验证只更新验证事实：`snapshot_status / integrity_status / last_verified_at / updated_at`。
4. 重验证发现重新读取的 manifest 与已存 manifest 不一致：保留原始 manifest，置 `integrity_failed`（不得替换原始记录）。

合法状态组合（DB CHECK `ck_git_snapshots_status_combination`）：

| snapshot_status | 允许 integrity_status |
|---|---|
| available | pending, verified |
| unavailable | pending, verified（保留此前 verified 事实与 last_verified_at） |
| integrity_failed | failed（且仅 failed） |

```sql
CHECK (
  (snapshot_status = 'integrity_failed' AND integrity_status = 'failed')
  OR (snapshot_status <> 'integrity_failed' AND integrity_status <> 'failed')
)
```

### 2.3 字段长度与 Adapter 一致性（回应 §3.6）

author_name/committer_name String(500)、author_email/committer_email String(320)、commit_encoding String(50)、author_tz/committer_tz String(6)。Adapter 常量 MAX_GIT_NAME_LENGTH=500 / MAX_GIT_EMAIL_LENGTH=320 / MAX_ENCODING_LENGTH=50 / MAX_TZ_LENGTH=6 已在解析时强制（超限 `metadata_too_long` 拒绝，先于入库）。author_timestamp/committer_timestamp BigInteger 允许负值；Adapter 正则已改 `-?\d+`（一致）。

### 2.4 JSONB 类型 CHECK

`ck_git_snapshots_parent_commit_shas_array CHECK (jsonb_typeof(parent_commit_shas) = 'array')`。

### 2.5 git_snapshot_files 增补（R2.1：mode ↔ object_type ↔ size_bytes 交叉 CHECK）

- `ck_git_snapshot_files_mode CHECK (mode IN ('100644','100755','120000','160000','040000'))`。
- `ck_git_snapshot_files_object_type CHECK (object_type IN ('blob','tree','commit'))`（保留 R2）。
- **R2.1 新增交叉字段 CHECK** `ck_git_snapshot_files_mode_object_type`：

```sql
CHECK (
    (mode IN ('100644','100755','120000') AND object_type = 'blob' AND size_bytes IS NOT NULL)
    OR (mode = '040000' AND object_type = 'tree' AND size_bytes IS NULL)
    OR (mode = '160000' AND object_type = 'commit' AND size_bytes IS NULL)
)
```

- 语义：100644/100755 普通文件与 120000 symlink 均为 blob 且 `git ls-tree -r -t -z -l` 提供 size_bytes；目录 Tree 节点（040000/tree）与 gitlink（160000/commit）的 size 恒为 NULL（ls-tree -l 输出 `-`）。
- 每条 mode 在两组 CHECK 组合下只允许唯一 object_type 与确定的 size 空值性；未知 mode 或不匹配组合（如 100644 + tree、040000 + blob、120000 + commit）在数据库层拒绝（应用层适配器/服务写入前同样校验，DB 为兜底）。
- 其余按 R2 §2.5 / R1 §2 保留。


------------------------------------------------------------------------

## 3. engineering_evidence（T4，Migration 0005）

### 3.1 可信度 DB 约束（加强，回应 §3.3）

```sql
-- system_verified 只能来自 system_verified 来源，且必须有验证记录
CHECK (verification_status <> 'system_verified'
       OR (source_type = 'system_verified' AND verification_json IS NOT NULL))
-- source_checked 必须有实际来源检查依据，且来源限于系统可检查类别
CHECK (verification_status <> 'source_checked'
       OR (source_type IN ('git_metadata','user_uploaded','system_verified')
           AND verification_json IS NOT NULL))
-- 用户声明 / Agent 报告 / 用户上传初始不得携带系统级验证标记
CHECK (source_type NOT IN ('user_declared','agent_reported')
       OR verification_status IN ('unverified','rejected','stale'))
```

- `verification_json` 结构由服务端校验（system_verified 必填 action/verified_at/tool/tool_version/input/result；source_checked 必填 check_action/checked_at/tool/result）；DB 仅做存在性 CHECK。
- **公开 API 创建权限分离**（API R2 §5 冻结）：普通请求只能创建 user_declared（声明）、user_uploaded（经真实上传流程）、agent_reported（经 Agent 报告接入流程）；git_metadata 由 Snapshot 服务创建、system_verified 由系统验证服务创建；verification_status/verification_json/content_hash 一律服务端产生，公开输入 Schema 不含这些字段。
- `ck_engineering_evidence_locator_object CHECK (jsonb_typeof(locator_json) = 'object')`；verification_json 非空时 `jsonb_typeof = 'object'`（应用层保证非空即对象，DB 以 CHECK 表达：`verification_json IS NULL OR jsonb_typeof(verification_json)='object'`）。

### 3.2 索引增补（回应 §3.6）

- `ix_engineering_evidence_repository (repository_id)` 非唯一。
- 保留 R1：ix_engineering_evidence_project_created、ix_engineering_evidence_snapshot。

### 3.3 删除策略（回应 §3.4 前置规则）

**Evidence 不允许物理删除**：V1.0 不提供 DELETE 端点，Repository 层不实现 delete 原语；来源失效以 verification_status=stale 表达（保留历史）。FK RESTRICT 兜底。

------------------------------------------------------------------------

## 4. project_audits / audit_evidence_links（T5，Migration 0006）

### 4.1 工程约束增补（回应 §3.5）

```sql
CHECK (input_fingerprint ~ '^[0-9a-f]{64}$')
CHECK (status NOT IN ('review_required','confirmed','superseded') OR output_json IS NOT NULL)
CHECK (provider_name = 'fixture')          -- V1.0 固定；真实 LLM 须另行 ADR
CHECK (version_number > 0)
CHECK (jsonb_typeof(input_manifest_json) = 'object')
CHECK (output_json IS NULL OR jsonb_typeof(output_json) = 'object')
```

- `parent_audit_id` 同 Project 校验：Service 层强制 + 集成测试（跨 Project → 422 cross_project_reference）；自引用 FK RESTRICT。
- `ix_project_audits_parent (parent_audit_id)` 非唯一。
- 状态机与 API R2 §6.1 逐项一致（draft/generating/review_required/confirmed/failed/superseded；V1.0 同步生成落 review_required 或 failed）。

### 4.2 input_manifest_json 完整字段与指纹算法（冻结）

```json
{
  "project_id": "uuid", "project_updated_at": "ISO-8601",
  "repository_ids": ["uuid", …],
  "snapshot_refs": [{"snapshot_id": "uuid", "commit_sha": "…"}],
  "evidence_ids": ["uuid", …],
  "evidence_content_hashes": {"<evidence_id>": "<sha256|null>"},
  "provider_name": "fixture", "provider_version": "fixture-1.0.0",
  "template_version": "p2-audit-template-1.0.0",
  "generated_at": "ISO-8601"
}
```

- 规范化：`json.dumps(manifest, sort_keys=True, separators=(",",":"), ensure_ascii=False, default=str)`（与 T1 request_hash 同一规范化原语）；`input_fingerprint = SHA-256(canonical.encode("utf-8")).hexdigest()`。
- evidence_ids 入清单前排序去重；相同规范化输入 + Provider 版本 ⇒ 相同指纹与相同输出（确定性测试强制）。

### 4.3 link_role / claim_key 生成规则（冻结，回应 §3.5）

- output_json 每个结论项有确定性 `claim_key = "<section>[<index>]"`（如 `testing_summary[0]`）。
- Fixture Provider 按规则生成 audit_evidence_links：
  - `supports`：结论项 evidence_ids 中的每个 Evidence（结论由该证据支持）；
  - `contradicts`：verification_status=rejected 且被规则关联到该结论的 Evidence；
  - `context`：列入输入清单但未被任何结论直接引用的背景 Evidence（挂到 project_overview[0]）。
- 无证据结论：不产生 supports 链接，verification_marker 标 unverified/user_declared/needs_review，并进入 unverified_claims。
- 链接与 Audit 同事务写入；confirmed 后链接不可变。

------------------------------------------------------------------------

## 5. project_contributions（T5，Migration 0006）

### 5.1 JSONB 引用冻结规则（回应 §3.4 裁决）

接受六表设计（不新增第七张表）；代价以以下规则闭合：
1. Evidence 禁物理删除（§3.3）→ 孤立 UUID 只能来自历史 stale，不会来自删除。
2. 创建时在**同一事务**内校验 related_evidence_ids 全部存在且全部属于本 Project（违反 → 422 cross_project_reference / evidence_not_found）。
3. 元素必须为 UUID 字符串；**禁止重复**（重复 → 422 duplicate_evidence_reference）；服务端排序去重校验。
4. 数组长度上限 **200**（提案值，随 API R2 §8 提交审查）。
5. `ck_project_contributions_related_array CHECK (jsonb_typeof(related_evidence_ids) = 'array')`；claimed_* 五列同型 array CHECK。
6. 未来若需 DB 级引用完整性：先修订 P2 Design §9.1，再单独提案关联表；本次不扩表。

### 5.2 索引增补

- `ix_project_contributions_parent (parent_contribution_id)` 非唯一。
- 保留 R1：uq_project_contributions_project_version、ix_project_contributions_project_created。

------------------------------------------------------------------------

## 6. Migration 计划（不变，待批准）

0004_p2_git_snapshots（git_snapshots → git_snapshot_files）；0005_p2_engineering_evidence；0006_p2_audit_contribution（project_audits → audit_evidence_links → project_contributions）。downgrade 逆序；守卫沿用；每阶段精确表集合断言更新（最终十六张业务表）+ 独立 `python -m alembic check` 无漂移验证 + ORM↔DDL 对照。

## 7. 复审检查清单

- [ ] ChatGPT 复审：R2.1 §2.5 mode/object_type/size_bytes 交叉 CHECK；R2 其余条款（manifest/状态组合/公式、§3 可信度 CHECK、§4 指纹与链接规则、§5 JSONB 规则、索引与 CHECK 完备性）
- [ ] 批准后按 T3→T4→T5 创建 ORM/Migration（门禁未放行前不动工）