# P2 API Contract V1.0 — 正式冻结候选（Freeze Candidate）

- 文档版本：1.0-rc1
- 状态：**Proposed — 提交 ChatGPT 架构审查 + Product Owner 冻结批准**
- 日期：2026-12-16
- 依据：P2_DESIGN V1.0 §10/§11、API_CONTRACT_P2_PROPOSAL V1.0、ADR-P2-001..008、T1 已验收实现
- 门禁含义：本契约获批冻结前，不新增任何 HTTP 端点（T2 discover 亦在门禁内）。T1 已实现端点按 §2 现状追认冻结。

------------------------------------------------------------------------

## 1. 全局约定（沿用 T1 已验收行为，正式化）

1. Base path `/api/v1`；资源 ID 一律 UUID；时间一律 UTC ISO-8601（`Z` 或 `+00:00`）。
2. 错误体统一 `{code, message, request_id}`；`message` 不含本地绝对路径、密钥、堆栈、仓库原文。
3. 有状态 POST/PATCH 必须携带 `Idempotency-Key`（非空字符串，≤128 字符）：
   - 缺失/空 → `400 idempotency_key_required`；
   - 超长/非法 → `422 idempotency_key_invalid`；
   - 同键同规范化请求 → 重放首次结果（不重复产生副作用）；
   - 同键不同请求哈希 → `409 idempotency_conflict`。
   - 请求哈希 = SHA-256(canonical JSON{路径参数 + 请求体})，sort_keys、compact、ensure_ascii=False。
4. **只读 POST 例外**：`POST /repositories/discover` 不改变任何状态，不需要 Idempotency-Key（本契约明确冻结该例外）。GET/DELETE 不需要幂等键（DELETE unlink 为有状态例外见 §2.1）。
5. 列表响应统一 `{"items": [...], "limit": int, "offset": int}`；`limit` 1..200 默认 50，`offset` ≥0 默认 0；越界 → `422`（FastAPI 校验统一 `422 validation_error`）。
6. PATCH 语义：仅处理请求体显式出现的字段（`model_fields_set`）；可空字段显式 `null` 表示清空；不可空字段 `null` → `422 invalid_patch`。
7. 乐观并发：Project PATCH 必须携带 tz-aware `expected_updated_at`；不匹配 → `409 version_conflict`。`updated_at` 单调递增（行锁内 `max(now, old+1µs)`）。
8. 事务边界：每请求一个显式事务（`run_in_transaction`）；204 响应无 body。
9. 幂等 operation 注册表（冻结命名；scope 决定存储键）：

| operation | scope | 端点 |
|---|---|---|
| `projects:create` | collection（resource_id=None） | POST /projects |
| `projects:update` | project_id | PATCH /projects/{id} |
| `projects:link_repository` | project_id | POST /projects/{id}/repositories |
| `projects:unlink_repository` | project_id | DELETE /projects/{id}/repositories/{rid} |
| `repositories:register` | collection | POST /repositories |
| `repositories:import_snapshot` | repository_id | POST /repositories/{id}/snapshots |
| `projects:create_evidence` | project_id | POST /projects/{id}/evidence |
| `projects:create_audit` | project_id | POST /projects/{id}/audits |
| `audits:confirm` | audit_id | POST /audits/{id}/confirm |
| `projects:create_contribution` | project_id | POST /projects/{id}/contributions |

------------------------------------------------------------------------

## 2. T1 已实现端点（追认冻结，行为以已验收代码为准）

### 2.1 Project / 关联

- `POST /projects` body `{name(1..200), goal?, description?, tech_stack?: [str]}` → `201` Project。
- `GET /projects` → 列表（created_at DESC, id 稳定排序）。
- `GET /projects/{project_id}` → Project；不存在 `404 project_not_found`。
- `PATCH /projects/{project_id}` body 含 `expected_updated_at`（必填 tz-aware）+ 可选 name/goal/description/tech_stack/status → Project；归档项目写 → `409 project_archived`；`status` 仅 `active|archived`。
- `POST /projects/{project_id}/repositories` body `{repository_id}` → `201` 关联；重复关联幂等返回既有；归档 → `409 project_archived`；仓库不存在 `404 repository_not_found`。
- `GET /projects/{project_id}/repositories` → 关联列表。
- `DELETE /projects/{project_id}/repositories/{repository_id}` → `204`；仅解除关联，保留仓库/Snapshot/历史；不存在 `404 association_not_found`；归档 → `409 project_archived`。**有状态 DELETE，沿用 T1 幂等约定（需 Idempotency-Key）。**
- Project 响应字段：`id, name, goal, description, tech_stack, status, created_at, updated_at`。

### 2.2 Repository 登记

- `POST /repositories` body `{name(1..200), path}` → `201` Repository；路径经固定根 fail-closed 校验；同规范化路径重复登记幂等返回既有。
- `GET /repositories`、`GET /repositories/{repository_id}`。
- Repository 响应字段：`id, name, path_normalized, availability_status, created_at, updated_at`。
- 错误：`503 workspace_root_unavailable`；`422 path_validation_failed`（message 仅含稳定子码：`path_unresolvable / path_not_found / path_not_directory / path_outside_workspace / name_too_long`）。

------------------------------------------------------------------------

## 3. T2 — Discovery（门禁批准后实现）

### 3.1 `POST /repositories/discover`

- 只读扫描固定根；**无请求体参数**（空 body 或 `{}`；任何试图指定根/路径的字段 → `422 validation_error`，extra=forbid）。
- 不需要 Idempotency-Key（§1.4 例外）。
- `200` 响应：

```json
{
  "items": [
    {"path_relative": "demo", "name": "demo", "layout_status": "ok"}
  ],
  "truncated": false
}
```

- `layout_status`：`ok` 或稳定拒绝码（`repository_not_git / gitdir_outside_workspace / boundary_unverifiable`）。拒绝候选仅报告，不登记。
- 错误：`503 workspace_root_unavailable`；`503 git_unavailable`。
- 限额（§8 提案值）：深度、候选数上限；达到候选上限 `truncated=true`。
- 安全不变量：不跟随 symlink/junction；不登记、不写 Git、不执行代码。

------------------------------------------------------------------------

## 4. T3 — Snapshot（门禁批准后实现）

### 4.1 `POST /repositories/{repository_id}/snapshots`

- 幂等 operation `repositories:import_snapshot`（scope=repository_id）。
- body：`{"commit_sha": "<40 或 64 位小写 hex>"}`；extra=forbid。**不接受任意路径**；仓库必须已登记。
- 自然唯一键 `(repository_id, commit_sha)`：并发/重复导入复用既有 Snapshot（唯一冲突 → 读取既有返回 `200`；首次创建 `201`）。
- 重导入同一 Commit 时重新执行完整性验证并更新 `integrity_status / last_verified_at / snapshot_status`（仅验证事实，不改元数据身份）。
- 流程：事务外受控 Git 读取（Commit/Tree 元数据）→ 单事务原子写入 Snapshot + 全部 File 条目（失败不留半个 Snapshot）。
- 错误：

| HTTP | code | 触发 |
|---|---|---|
| 404 | repository_not_found | 仓库不存在 |
| 409 | repository_unavailable | availability_status ≠ available |
| 422 | commit_invalid | 非完整小写 hex / 对象不是 commit |
| 404 | commit_not_found | 对象不存在 |
| 422 | object_corrupt | 对象解析/完整性失败 |
| 422 | path_validation_failed | 登记路径再校验失败（子码同 §2.2） |
| 422 | gitdir_outside_workspace / boundary_unverifiable / repository_not_git | 布局边界失败 |
| 503 | git_timeout | 受控命令超时 |
| 503 | git_unavailable | git 不可用 |
| 422 | output_limit_exceeded / object_limit_exceeded | 输出/条目超限 |
| 503 | workspace_root_unavailable | 根 fail-closed |

### 4.2 Snapshot 响应（detail/list 同构）

```json
{
  "id": "uuid", "repository_id": "uuid",
  "commit_sha": "…", "tree_sha": "…", "parent_commit_shas": ["…"],
  "author_name": "…", "author_email": "…", "author_timestamp": 1700000000, "author_tz": "+0800",
  "committer_name": "…", "committer_email": "…", "committer_timestamp": 1700000000, "committer_tz": "+0000",
  "commit_message": "…", "commit_message_raw_b64": "…", "commit_encoding": null,
  "imported_at": "…", "snapshot_status": "available",
  "integrity_status": "verified", "last_verified_at": "…",
  "file_count": 2, "metadata_bytes": 1234, "importer_version": "p2-t3-1.0",
  "created_at": "…", "updated_at": "…"
}
```

- `snapshot_status ∈ {available, unavailable, integrity_failed}`；`integrity_status ∈ {pending, verified, failed}`。
- `GET /repositories/{repository_id}/snapshots`：分页列表（created_at DESC, id）。
- `GET /snapshots/{snapshot_id}`：详情；不存在 `404 snapshot_not_found`。

### 4.3 `GET /snapshots/{snapshot_id}/files`

- 分页；稳定排序按 `path_raw_b64` 升序（原始字节身份确定性）。
- File 响应：

```json
{
  "id": "uuid", "snapshot_id": "uuid",
  "path_display": "src/main.py", "path_raw_b64": "…",
  "mode": "100644", "object_type": "blob", "object_sha": "…",
  "size_bytes": 15, "is_symlink": false, "is_submodule": false,
  "content_inspection_status": "not_inspected",
  "created_at": "…", "updated_at": "…"
}
```

- `content_inspection_status ∈ {not_inspected, inspected, too_large, rejected_binary, rejected_sensitive, rejected_encoding}`。
- **文件内容读取端点不在 V1.0 冻结范围**（BR-P2-004 短暂读取经 T4 Evidence 受控流程；独立内容端点留待后续契约修订）。

------------------------------------------------------------------------

## 5. T4 — Evidence（门禁批准后实现）

### 5.1 `POST /projects/{project_id}/evidence`

- 幂等 operation `projects:create_evidence`（scope=project_id）。
- body（extra=forbid）：

```json
{
  "source_type": "git_metadata|user_uploaded|user_declared|agent_reported|system_verified",
  "evidence_type": "design|implementation|test|issue|decision|review|contribution|release|other",
  "title": "1..300",
  "description": "可选文本",
  "source_reference": "定位引用（文件相对路径/上传标识/报告标识）",
  "locator_json": {"…": "结构化定位"},
  "repository_id": "uuid|null", "snapshot_id": "uuid|null", "commit_sha": "hex|null",
  "content_hash": "64位hex|null（仅实际持久化上传材料/摘录）",
  "verification_status": "unverified|source_checked|system_verified|rejected|stale",
  "verification_json": {"action": "…", "verified_at": "…", "tool": "…", "tool_version": "…", "input": "…", "result": "…"}
}
```

- 来源×验证状态规则（服务端强制，违反 `422 invalid_verification_status`）：
  - `git_metadata` → 初始 `source_checked`（系统实际读取）；
  - `user_uploaded / user_declared / agent_reported` → 初始只能 `unverified`（**不得**直接 `system_verified`）；
  - `system_verified` → 必须 `source_type=system_verified` 且 `verification_json` 完整（action/verified_at/tool/tool_version/result 必填），否则 `422 verification_record_required`。
- 引用完整性（违反 `422 cross_project_reference`）：
  - `snapshot_id` 必须属于已关联到本 Project 的 Repository；
  - `repository_id` 必须已关联本 Project；`commit_sha` 与 snapshot 一致（若同时提供）。
- 归档项目写 → `409 project_archived`。
- `201` Evidence 响应 = 上述字段 + `id, project_id, created_by, created_at, updated_at`（`created_by` 固定 `"local_user"`，单用户语义）。
- `GET /projects/{project_id}/evidence`（分页，可按 source_type/evidence_type 过滤）、`GET /evidence/{evidence_id}`（`404 evidence_not_found`）。
- Evidence 不可原位改写验证状态；状态变化（如 stale）由后续受控验证流程产生新记录/事件（V1.0 仅创建+读取；stale 标记经重验证流程，留待契约修订）。

------------------------------------------------------------------------

## 6. T5 — Audit / Contribution / Dossier（门禁批准后实现）

### 6.1 `POST /projects/{project_id}/audits`

- 幂等 operation `projects:create_audit`（scope=project_id）。
- body：`{"evidence_ids": ["uuid", …], "parent_audit_id": "uuid|null"}`（extra=forbid）。
- 服务端：校验 evidence 全部属于本 Project（`422 cross_project_reference`）；固定输入清单（project id+updated_at、关联 repositories、snapshots、evidence ids+content hashes、provider/template 版本、generated_at）；`input_fingerprint = SHA-256(canonical JSON(输入清单))`。
- Provider：`fixture`，`provider_version` / `template_version` 服务端常量持久化；**确定性、离线、无 LLM**；生成在 DB 事务外执行，结果与状态同事务持久化。
- 版本号：Project 行锁内分配 `version_number = max+1`（唯一约束兜底）；`parent_audit_id` 必须同 Project（`422 cross_project_reference`）。
- 输出 `output_json` 12 字段（design §7.2）；每项结论关联 Evidence ID 或标记 `unverified/user_declared/needs_review`；证据不足输出缺失项，不补造。
- 状态机（冻结）：

```
draft → generating → review_required | failed
review_required → confirmed（confirm 端点）
review_required → superseded（以其为 parent 的新版本创建时）
confirmed → superseded（以其为 parent 的新版本被 confirmed 时）
failed 终态；confirmed 内容不可变
```

  V1.0 同步生成：创建请求直接落 `review_required`（成功）或 `failed`（生成异常）；`draft/generating` 为未来异步预留。
- `201` Audit 响应：`id, project_id, version_number, parent_audit_id, status, provider_name, provider_version, template_version, input_manifest_json, input_fingerprint, output_json, generated_at, confirmed_at, created_at, updated_at`。
- `GET /projects/{project_id}/audits`（分页）、`GET /audits/{audit_id}`（`404 audit_not_found`）。

### 6.2 `POST /audits/{audit_id}/confirm`

- 幂等 operation `audits:confirm`（scope=audit_id）；body `{}`（extra=forbid）。
- 仅 `review_required → confirmed`；写 `confirmed_at`；**不修改 output_json 任何内容**。
- 错误：`409 audit_not_confirmable`（状态非法）；`409 audit_already_confirmed`（已确认重复确认，幂等键重放除外）；`404 audit_not_found`。
- 确认语义 = 用户接受档案内容，≠ 系统独立证明全部陈述为真（响应与 UI 必须展示该区分）。

### 6.3 `POST /projects/{project_id}/contributions`

- 幂等 operation `projects:create_contribution`（scope=project_id）。
- body（extra=forbid）：

```json
{
  "responsibility_area": "1..200",
  "claimed_tasks": ["…"], "claimed_design_decisions": ["…"],
  "claimed_implementation": ["…"], "claimed_testing": ["…"], "claimed_reviews": ["…"],
  "ai_assistance_level": "none|limited|substantial|dominant",
  "self_assessed_proficiency": "novice|advanced_beginner|competent|proficient|expert|null",
  "notes": "可选文本",
  "related_evidence_ids": ["uuid", …],
  "parent_contribution_id": "uuid|null"
}
```

- `related_evidence_ids` 必须全部属于本 Project（`422 cross_project_reference`）；声明内容一律 `user_declared` 语义，**不产生任何 system_verified 标记，不计算贡献百分比**。
- 版本号 Project 行锁内分配，`UNIQUE(project_id, version_number)`。
- `201` 响应 = 上述字段 + `id, project_id, version_number, created_at, updated_at`。
- `GET /projects/{project_id}/contributions`（分页历史）。

### 6.4 `GET /projects/{project_id}/dossier`

- 只读聚合：project、linked repositories、snapshots（按仓库分组）、evidence（按 source_type 分组）、audits（最新 confirmed + 版本历史摘要）、contributions（最新 + 历史）。
- 响应显式分区：`git_metadata / system_verified / agent_reported / user_declared / fixture_output / user_confirmation`，不合并可信度。
- `404 project_not_found`；无写副作用。

------------------------------------------------------------------------

## 7. 错误码总表（新增部分）

| code | HTTP | 说明 |
|---|---|---|
| snapshot_not_found / evidence_not_found / audit_not_found | 404 | 资源不存在 |
| repository_unavailable | 409 | 仓库不可用 |
| audit_not_confirmable / audit_already_confirmed | 409 | 状态机拒绝 |
| commit_invalid / object_corrupt | 422 | Git 对象拒绝 |
| commit_not_found | 404 | 对象缺失 |
| gitdir_outside_workspace / boundary_unverifiable / repository_not_git | 422 | 布局边界 |
| output_limit_exceeded / object_limit_exceeded | 422 | 资源限额 |
| git_timeout / git_unavailable | 503 | 受控 Git 依赖失败 |
| invalid_verification_status / verification_record_required | 422 | 来源×验证规则 |
| cross_project_reference | 422 | 跨 Project 引用拒绝 |

沿用 T1：`project_not_found / repository_not_found / association_not_found`(404)、`project_archived / version_conflict / idempotency_conflict`(409)、`workspace_root_unavailable`(503)、`path_validation_failed / invalid_patch / idempotency_key_invalid / validation_error`(422)、`idempotency_key_required`(400)。

------------------------------------------------------------------------

## 8. 资源限额默认值提案（design §12.2：须 PO 批准，非既成决定）

| 配置 | 提案默认值 | 依据 |
|---|---|---|
| p2_git_timeout_seconds | 10.0 s/命令 | 本地 plumbing 命令实测 <1s；10s 容忍冷启动 |
| p2_git_max_output_bytes | 16 MiB/命令 stdout | 覆盖 5 万条目 ls-tree 典型量级 |
| p2_git_max_tree_entries | 50,000 条/Snapshot | 个人项目规模上限提案 |
| p2_discover_max_depth | 4 层 | 工作区典型布局 |
| p2_discover_max_repositories | 200 候选 | 单用户工作区上限提案 |
| 单文件内容读取 | 10 MiB（**PO 已冻结**，非提案） | BR-P2-005 |
| 列表分页 | limit 1..200 默认 50（T1 已实现） | 追认 |

T2 已按上述提案值实现配置字段（可经环境变量调整）；**默认值本身待 PO 批准**。

------------------------------------------------------------------------

## 9. 冻结检查清单

- [ ] ChatGPT 架构审查通过
- [ ] Product Owner 批准冻结（含 §8 限额默认值）
- [ ] 批准后：T2 discover 端点实现 → T3 Schema 契约（见 DATABASE_SCHEMA_P2_T3_T5_PROPOSAL）→ T3-T5 实施