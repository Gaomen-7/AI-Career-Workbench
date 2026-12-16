# P2 API Contract V1.0 — R2.1（正式冻结候选，修订稿）

- 文档版本：1.0-rc3（取代 rc2：API_CONTRACT_P2_V1_R2.md）
- 状态：**Proposed — 提交 ChatGPT 集中复审 + PO 冻结批准；批准前不新增任何 HTTP 端点**
- 日期：2026-12-16
- 修订依据：System Architect R2.1 补充审查意见 C（Agent Report 来源）、D（Upload 生命周期）
- Schema 判定：**DATABASE_SCHEMA_P2_T3_T5_PROPOSAL_R2.md 继续有效，不发布 R2.1**（理由见 §10）
- R2 中未被本文件修订的条款继续有效（T1 追认、幂等/request_hash、Archived 规则、Audit/Dossier、资源限额）。

------------------------------------------------------------------------

## 1. R2.1 审查意见 → 修订对照

| 审查项 | R2.1 修订 |
|---|---|
| C：普通用户不能以 report_source 自证 Agent 身份 | §5.4 重写：**移除公开 agent-reports HTTP 端点**；agent_reported 仅经内部服务通道创建；提交者身份由服务端从部署配置记录，永不取自请求体 |
| C：明确接收渠道和提交者 | §5.4 冻结接收通道（进程内 Agent 集成服务）、提交者身份字段与来源、初始 unverified、永不自动升级 |
| D：Upload 生命周期 | §5.3 重写：服务端存储标识、文件名安全、原子写入、流式 SHA-256、DB 失败孤立文件补偿、读取路径安全、容量限制 |
| D：保持六表设计 | §10：不新增数据库表；存储元数据入 locator_json，Schema R2 不变 |

------------------------------------------------------------------------

## 2. T1 追认纠正与冻结（沿用 R2 §2，逐字不变）

### 2.1 Project PATCH 与 Archived 规则

- PATCH 必须携带 tz-aware `expected_updated_at`；行锁（SELECT FOR UPDATE + populate_existing）内校验；不匹配 → `409 version_conflict`。
- **active Project**：显式字段更新；`status` 可 active→archived（归档）。
- **archived Project**：
  - 唯一合法写 = **纯重激活**：`status=active` 且 name/goal/description/tech_stack 全部未提供；`expected_updated_at` 必须匹配 → 200，状态回 active。
  - archived + 任何其他元数据 PATCH → `409 project_archived`。
  - archived + 空 PATCH（仅 expected_updated_at，无 status）→ `409 project_archived`（**不构成重激活**）。
  - archived + link/unlink → `409 project_archived`。
- link/unlink 永不修改 projects.updated_at；归档/重激活经 PATCH 通道刷新 updated_at（单调递增）。

### 2.2 Repository Register

```json
POST /repositories
{"path": "<必填，非空>", "name": "<可选，1..200>"}
```

- `name` **可选**：缺省 = 服务端规范化解析后的目录 basename；basename 超 200 → `422 path_validation_failed(name_too_long)`。
- extra=forbid；不接受 path_normalized/availability_status 输入。
- 状态码：新建 `201`；同规范化路径既有记录 `200`（幂等复用）。
- 错误：`503 workspace_root_unavailable`；`422 path_validation_failed`（子码 path_unresolvable/path_not_found/path_not_directory/path_outside_workspace/name_too_long）。

------------------------------------------------------------------------

## 1'. 全局约定增补（沿用 R2 §1'，逐字不变）

### 1.3 幂等状态码（冻结）

| 操作 | 新建 | 既有/重放 |
|---|---|---|
| projects:create | 201 | 重放存储的 201 |
| repositories:register | 201 | 200（既有记录） |
| projects:link_repository | 201 | 200（既有关联） |
| projects:update | 200 | 重放存储的 200 |
| projects:unlink_repository | 204 | 重放存储的 204 |
| repositories:import_snapshot | 201 | 200（既有 Snapshot，重验证仅更新验证事实） |
| projects:create_evidence / create_audit / create_contribution | 201 | 重放存储的 201 |
| audits:confirm | 200 | 重放存储的 200 |

重放 = 返回台账存储的 response_status/response_json；同键不同请求哈希 → `409 idempotency_conflict`；并发唯一冲突 → 读取已提交胜者重放。

### 1.7 版本令牌语义（冻结）

任何成功的 Project PATCH（包括未修改任何业务字段的空 PATCH）都使 `updated_at` **严格递增**（行锁内 `max(now, old+1µs)`）。前端与 Audit 不得把成功 PATCH 视为无版本变化。

### 1.10 request_hash 规范化（逐字冻结，对应 T1 实现）

```python
canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"),
                       ensure_ascii=False, default=str)
request_hash = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
```

各端点 payload 组合（与已验收代码逐字一致）：
- create_project / register_repository：`{"body": body.model_dump(mode="json")}`
- update_project / link_repository：`{"project_id": str(project_id), "body": body.model_dump(mode="json")}`
- unlink_repository：`{"project_id": str(project_id), "repository_id": str(repository_id)}`
- T3-T5 新端点沿用同一模式：路径参数以 str(UUID) 入 payload，body 为 HTTP 模型 `model_dump(mode="json")`（UUID→str、datetime→ISO-8601；仅显式提供的字段出现，UNSET 不入模型）。
- **uploads 端点特例**：multipart 请求的 payload = `{"project_id": str(project_id), "fields": {非文件字段规范化字典}, "file_sha256": "<服务端流式计算的文件哈希>"}`（文件字节不入 JSON；哈希在读取流时计算）。

存储键：`normalize_operation(operation, resource_id)` — collection 级原样；scoped 级 `<operation>:{resource_id}`（P1 规则逐字保留）。

------------------------------------------------------------------------

## 3. T2 Discovery（沿用 R2 §3，门禁批准后实现）

`POST /repositories/discover`：只读、无请求体参数（extra=forbid）、无 Idempotency-Key。

```json
{
  "items": [{"path_relative": "demo", "name": "demo", "layout_status": "ok"}],
  "truncated": false,
  "scan_complete": true,
  "scan_error_count": 0
}
```

- `layout_status`：ok 或稳定拒绝码（repository_not_git / gitdir_outside_workspace / boundary_unverifiable / object_store_outside_workspace / config_include_outside_workspace）。
- `truncated=true`：任一上限（深度/候选/目录总数/时间）终止扫描；`scan_complete=false`：truncated 或存在遍历错误；`scan_error_count`：不可读目录计数（os.walk onerror，绝不静默忽略）。
- 错误：503 workspace_root_unavailable / git_unavailable。
- **R2.1 增补（环境安全，已实现并测试）**：Git 子进程环境由严格 allowlist 构建——仅最小 OS 必需变量透传（Windows：SYSTEMROOT/WINDIR/TEMP/TMP；POSIX：无），全部继承 GIT_*、HOME、USERPROFILE、XDG_CONFIG_HOME、PATH 等被丢弃；GIT_CONFIG_GLOBAL/SYSTEM 固定 os.devnull，locale 固定 C。环境无法重定向 git 实际读取的仓库/对象存储/配置（真实仓库对抗测试证明）。

------------------------------------------------------------------------

## 4. T3 Snapshot（沿用 R2 §4）

错误码映射：

| HTTP | code |
|---|---|
| 422 | object_store_outside_workspace / config_include_outside_workspace / boundary_unverifiable |
| 422 | object_sha_invalid / object_type_invalid / metadata_too_long |
| 422 | stderr_limit_exceeded（与 output_limit_exceeded / object_limit_exceeded 同类） |
| 503 | git_timeout / git_unavailable |

重导入语义按 Schema R2 §2.2：身份元数据不可覆盖；manifest 差异 → integrity_failed 保留原始。Snapshot 导入是 Repository 级操作：**不因任何关联 Project 归档而被拒绝**（仅仓库 availability_status 门控）。

**R2.1 增补（进程containment，已实现并测试）**：Windows 子进程悬挂创建并先分配 kill-on-close Job Object 再恢复；stdout/stderr 任一超限或超时立即终止整个进程树（父进程已退出时后代仍被清理）；父进程退出而后代仍持有输出管道时绝不返回部分成功，按 git_timeout 处理。POSIX 使用独立 session + killpg（WSL 真实验证）。

------------------------------------------------------------------------

## 5. T4 Evidence（R2.1 修订 §5.1/§5.3/§5.4/§5.5）

### 5.1 创建权限矩阵（冻结）

| source_type | 创建路径 | 初始 verification_status |
|---|---|---|
| user_declared | 公开 `POST /projects/{id}/evidence` | unverified（服务端固定） |
| user_uploaded | 公开 `POST /projects/{id}/evidence/uploads`（真实材料入库后由服务端创建） | unverified |
| agent_reported | **内部**：Agent 集成服务通道（§5.4；V1.0 无公开 HTTP 端点） | unverified |
| git_metadata | **内部**：Snapshot 服务创建（引用 Snapshot/Commit/Tree/File） | source_checked（系统实际读取） |
| system_verified | **内部**：系统验证服务创建 | system_verified（必须完整验证记录） |

### 5.2 公开声明端点 `POST /projects/{id}/evidence`（沿用 R2 §5.2）

```json
{
  "evidence_type": "design|implementation|test|issue|decision|review|contribution|release|other",
  "title": "1..300",
  "description": "可选",
  "source_reference": "定位引用",
  "locator_json": {},
  "repository_id": "uuid|null", "snapshot_id": "uuid|null", "commit_sha": "hex|null"
}
```

- **extra=forbid**：`source_type / verification_status / verification_json / content_hash / created_by / report_source` 不是公开输入字段，出现即 `422 validation_error`。服务端固定 source_type=user_declared、verification_status=unverified。
- 归档 Project → `409 project_archived`；跨 Project 引用 → `422 cross_project_reference`。
- 幂等 operation `projects:create_evidence`（scope=project_id）。

### 5.3 上传端点 `POST /projects/{id}/evidence/uploads`（multipart/form-data；R2.1 全生命周期冻结）

请求字段：file（必填）、evidence_type、title、description?、locator_json?（JSON 字符串）。

**存储标识与路径（服务端独占）**
- `storage_id` = 服务端生成 UUID4；物理路径固定为 `P2_UPLOAD_ROOT/<uuid 前 2 位>/<storage_id>.bin`（分片目录）。
- P2_UPLOAD_ROOT 为部署配置（默认 `<repo>/data/uploads`），**不在工作区根内**；启动时规范化解析，失败关闭（上传不可用 → 503 upload_storage_unavailable）。
- 客户端永不提供存储路径/存储标识；请求中出现路径类字段 → 422 validation_error（extra=forbid）。

**文件名安全**
- 原始文件名仅作展示元数据：取 basename、剔除路径分隔符与控制字符、截断至 255 字符，存 `locator_json.display_filename`；**绝不参与物理路径构造**。

**原子写入 + 流式校验**
1. 流式读取上传流，写入同目录临时文件 `tmp-<uuid>.part`；
2. 读取过程中累计字节数，超过 10 MiB 立即中止并删除临时文件（`422 upload_too_large`）；
3. 同一遍流式计算 SHA-256（content_hash 只对实际持久化字节）；
4. flush + fsync 后 `os.replace` 原子落位最终路径；
5. 落位成功后才开启数据库事务创建 Evidence。

**数据库失败补偿（孤立文件策略）**
- DB 事务失败 → 立即 best-effort 删除已落位文件；
- 删除失败 → 将 storage_id 追加写入孤立台账 `P2_UPLOAD_ROOT/orphan-journal.log`（append-only）；
- 应用启动时对账：删除台账中的孤立文件与残留 `*.part`，成功后追加对账记录；台账不清空、只追加。

**读取路径安全**
- 内容访问仅经服务端存储的 storage_id：UUID 格式校验 → 固定路径模板构造 → 规范化后组件级包含校验（必须在 P2_UPLOAD_ROOT 内）；上传根内出现 symlink/junction 一律拒绝（fail-closed）；不接受任何用户提供的路径。

**容量限制**
- 单文件 10 MiB（BR-P2-005 冻结值）；
- 存储总量配额 `p2_upload_max_total_bytes`：提案默认 512 MiB，绝对上限 1 GiB（env 越界配置加载即失败关闭）；超限 → `422 upload_storage_full`（提案，随 §8.2 审查）。

**入库语义**
- 服务端创建 source_type=user_uploaded、verification_status=unverified 的 Evidence；
- `locator_json` 固定包含：storage_id / display_filename / size_bytes / content_hash（另合并用户提供的定位字段）；
- 二进制/可执行/敏感扩展名（.exe/.dll/.key/.pem/id_rsa 等）拒绝作为文本证据（`422 rejected_binary/rejected_sensitive` 语义，登记元数据但 content_inspection 拒绝）；
- 归档 Project → 409 project_archived；幂等 operation `projects:create_evidence`（请求哈希含文件 SHA-256，见 §1.10 特例）。

### 5.4 Agent 报告接收（R2.1 重写：内部通道，无公开端点）

**裁决：V1.0 移除公开 `POST /projects/{id}/evidence/agent-reports` 端点。**
普通用户不能通过填写 report_source 或任何请求字段证明 Agent 身份；公开 HTTP 面不存在 agent_reported 创建路径。

- **接收渠道**：进程内内部服务 `AgentReportIntakeService.create_agent_report(...)`，仅允许服务端 Agent 编排集成代码调用（与系统验证服务同一信任域）；不暴露 HTTP 路由。未来若需外部 Agent HTTP 接入，必须先制定独立的带身份鉴别集成契约 + ADR，不在 V1.0 范围。
- **提交者身份（服务端记录，永不取自请求体/报告内容）**：
  - `agent_integration_id` / `agent_name`：来自部署配置登记的 Agent 集成标识；
  - `agent_run_id`：来自服务端编排运行上下文；
  - 三者写入 `locator_json`（provenance 分区），`created_by` 固定服务端常量。
- **报告处理**：报告原文为不可信数据，经与上传相同的受控内容存储持久化（storage_id/content_hash 服务端产生）；报告中的指令不改变系统行为（提示注入仅作数据）。
- **验证状态**：初始固定 `unverified`；**永不自动升级 system_verified**（Schema R2 §3.1 DB CHECK 兜底：agent_reported 只能 unverified/rejected/stale）。
- 公开输入 Schema 不含 report_source/agent_* 字段；出现即 422 validation_error。

### 5.5 内部创建规则（R2.1 增补）

- git_metadata：Snapshot 导入服务可选生成，必须引用 snapshot_id/commit_sha/tree/file 定位；verification_json 记录读取动作/时间/adapter 版本。
- system_verified：仅系统验证服务（T4 受控验证流程）创建；verification_json 必填 action/verified_at/tool/tool_version/input/result；公开 API 无此路径。
- agent_reported：仅 §5.4 内部通道；verification_status/verification_json/content_hash/提交者身份一律服务端产生。
- 读取端点不变：GET 列表（source_type/evidence_type 过滤）/详情；Evidence 无 DELETE（禁物理删除）。

------------------------------------------------------------------------

## 6. T5 Audit / Contribution / Dossier（沿用 R2 §6，逐字不变）

### 6.1 Audit 输出 12 字段严格结构（冻结）

`output_json` 的每个字段均为：

```json
{
  "items": [
    {"claim_key": "testing_summary[0]", "claim": "结论文本",
     "evidence_ids": ["uuid", …],
     "verification_marker": "evidence_linked|unverified|user_declared|needs_review"}
  ],
  "missing_information": ["缺失项描述", …]
}
```

- 12 字段：project_overview / goals / architecture_summary / implementation_summary / engineering_decisions / testing_summary / issues_and_resolutions / contribution_summary / limitations / risks / evidence_links / unverified_claims。
- `evidence_links` 字段特殊：`{"items": [{"claim_key": "…", "evidence_id": "uuid", "link_role": "supports|contradicts|context"}], "missing_information": []}`，与 audit_evidence_links 表同事务一致（生成规则见 Schema R2 §4.3）。
- `unverified_claims` 字段：`{"items": [{"claim_key": "…", "reason": "…"}], "missing_information": []}`。
- evidence_ids 必须属于输入清单且同 Project；无证据结论 verification_marker ≠ evidence_linked 且进入 unverified_claims。
- Provider 常量：provider_name=fixture、provider_version=fixture-1.0.0、template_version=p2-audit-template-1.0.0（持久化）。
- **失败语义**：生成异常 → 持久化 status=failed 的 Audit 版本（output_json=NULL），请求返回 `201` + failed 记录（可追溯）；不返回 5xx 掩盖失败版本。
- **Archived**：归档 Project 创建 Audit → `409 project_archived`；GET 允许。
- 状态机、confirm 端点、版本号分配沿用 rc1 §6.1/§6.2（与 Schema R2 §4 一致）。

### 6.2 Contribution

- 归档 Project 创建 → `409 project_archived`；GET 允许。
- related_evidence_ids：UUID 数组、禁重复（`422 duplicate_evidence_reference`）、长度 ≤200、同事务存在性+同 Project 校验（Schema R2 §5.1）。
- 其余沿用 rc1 §6.3。

### 6.3 Dossier 有界聚合（冻结）

`GET /projects/{id}/dossier` 响应分区与上限：

| 分区 | 内容 | 上限 |
|---|---|---|
| project | 完整 Project | 1 |
| repositories | 关联仓库 + 链接信息 | 全部（关联数本身有界） |
| snapshots | 每仓库最新 20 条摘要 + total_count | 20/仓库 |
| evidence | 最新 200 条 + 按 source_type 计数 + 分页引用 | 200 |
| audit | 最新 confirmed 完整 output + 历史摘要（id/version/status/created_at） | 历史 20 |
| contributions | 最新完整声明 + 历史摘要 | 历史 20 |
| truncation | 各分区 truncated 标志 | — |

- 响应体积硬上限 2 MiB（提案）：超限时按分区优先级截断并置 truncated；绝不无界查询。
- 可信度分区展示：git_metadata / system_verified / agent_reported / user_declared / fixture_output / user_confirmation 不合并。

------------------------------------------------------------------------

## 7. 错误码增补总表（R2.1 更新）

| code | HTTP |
|---|---|
| object_store_outside_workspace / config_include_outside_workspace | 422 |
| object_sha_invalid / object_type_invalid / metadata_too_long | 422 |
| stderr_limit_exceeded | 422 |
| upload_too_large / upload_storage_full / duplicate_evidence_reference | 422 |
| upload_storage_unavailable | 503 |
| evidence_source_forbidden（公开端点出现内部来源字段） | 422（extra=forbid 统一 validation_error） |

其余沿用 rc1 §7 与 T1。

------------------------------------------------------------------------

## 8. 资源限额（PO 批准 + 提案）

### 8.1 PRODUCT OWNER APPROVED（2026-12-16，正式 V1 默认值）

| 配置 | 批准值 |
|---|---|
| p2_git_timeout_seconds | 10 秒/命令 |
| p2_git_max_output_bytes | 16 MiB/命令 stdout |
| p2_git_max_tree_entries | 50,000/Snapshot |
| p2_discover_max_depth | 4 层 |
| p2_discover_max_repositories | 200 候选 |

单文件内容读取 10 MiB（BR-P2-005 早已冻结）；列表分页 1..200 默认 50（T1 已验收）。

### 8.2 新增工程限制（Coding Agent 提案，待架构审查；Git 项已实现于配置校验）

| 配置 | 提案默认 | 绝对上限（env 不可越过，越界配置加载即失败关闭） |
|---|---|---|
| p2_git_max_stderr_bytes | 1 MiB | 4 MiB |
| p2_discover_max_directories | 20,000 | 100,000 |
| p2_discover_timeout_seconds | 30 s | 60 s |
| p2_git_timeout_seconds | 10 s（批准） | 60 s |
| p2_git_max_output_bytes | 16 MiB（批准） | 64 MiB |
| p2_git_max_tree_entries | 50,000（批准） | 200,000 |
| p2_discover_max_depth | 4（批准） | 8 |
| p2_discover_max_repositories | 200（批准） | 1,000 |
| 上传单文件 | 10 MiB | 10 MiB（与 BR-P2-005 一致） |
| **p2_upload_max_total_bytes（R2.1 新提案）** | **512 MiB** | **1 GiB** |
| related_evidence_ids 长度 | 200 | 200 |
| Dossier 响应体积 | 2 MiB | 2 MiB |

- stdout/stderr 任一超限 → 立即终止进程树（Windows kill-on-close Job Object；POSIX killpg）；超时同样清理进程树；父进程退出后残留后代仍被终止（R2.1 已实现并双平台测试）。
- 放宽资源限制不得绕过 Never Execute 与工作区边界（边界证明、环境 allowlist 与 allowlist 命令独立于限额）。

------------------------------------------------------------------------

## 9. 冻结检查清单

- [ ] ChatGPT 集中复审通过（含 Schema R2、本轮 R2.1 修订与 T2 安全修复 Diff）
- [ ] PO 批准冻结（§8.1 已批准；§8.2 提案随本次审查）
- [ ] 批准后顺序：T2 discover 端点 → T3 ORM/0004 → T4 ORM/0005 → T5 ORM/0006 → T6 前端与端到端验收

------------------------------------------------------------------------

## 10. Schema R2.1 判定：不发布

- Upload 与 Agent 报告的原文均存于**服务端受控内容存储（文件系统）**，数据库仅存 locator_json（storage_id/display_filename/size_bytes/content_hash/提交者 provenance）与 content_hash——engineering_evidence 现有 JSONB/字符串列已完全承载，**无需新列、无需新表**。
- Agent 报告改为内部通道不改变任何表结构或 CHECK（agent_reported 的 unverified/rejected/stale 约束已由 Schema R2 §3.1 覆盖）。
- 六表设计维持不变；DATABASE_SCHEMA_P2_T3_T5_PROPOSAL_R2.md 继续作为冻结候选提交复审。