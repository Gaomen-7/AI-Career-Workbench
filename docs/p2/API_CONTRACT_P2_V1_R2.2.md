# P2 API Contract V1.0 — R2.2（正式冻结候选，最终架构修订稿）

- 文档版本：1.0-rc4（取代 rc3：API_CONTRACT_P2_V1_R2.1.md）
- 状态：**Proposed — 提交 ChatGPT 集中复审 + PO 冻结批准；批准前不新增任何 HTTP 端点**
- 日期：2026-12-16
- 修订依据：System Architect 最终架构审查（Final Architecture Remediation A/B/C/D）；PO 2026-12-16 正式授权与资源限额批准（全部成为 V1.0 基线）
- Schema 判定：**DATABASE_SCHEMA_P2_T3_T5_PROPOSAL_R2.1.md 有效（取代 R2）**——六表结构不变，仅 git_snapshot_files 增 mode/object_type/size_bytes 交叉 CHECK
- R2.1 中未被本文件修订的条款继续有效（T1 追认、幂等/request_hash、Archived 规则、Audit/Contribution、资源限额默认值）。

------------------------------------------------------------------------

## 1. R2.1 审查意见 → 修订对照

| 审查项 | R2.1 修订 |
|---|---|
| C：普通用户不能以 report_source 自证 Agent 身份 | §5.4 重写：**移除公开 agent-reports HTTP 端点**；agent_reported 仅经内部服务通道创建；提交者身份由服务端从部署配置记录，永不取自请求体 |
| C：明确接收渠道和提交者 | §5.4 冻结接收通道（进程内 Agent 集成服务）、提交者身份字段与来源、初始 unverified、永不自动升级 |
| D：Upload 生命周期 | §5.3 重写：服务端存储标识、文件名安全、原子写入、流式 SHA-256、DB 失败孤立文件补偿、读取路径安全、容量限制 |
| D：保持六表设计 | §10：不新增数据库表；存储元数据入 locator_json，六表结构不变 |

### 1'. R2.2 最终架构修订 → 修订对照

| 审查项 | R2.2 修订 |
|---|---|
| A：POSIX 进程组 PermissionError | killpg 的 PermissionError 不再视为已清理：killpg 成功或 ProcessLookupError（组已不存在）= containment 确认；PermissionError = containment 未确认 → 仅 best-effort 杀 leader 并失败关闭（503 git_unavailable）；同一进程树只信号一次（§4） |
| A：stdout/stderr Reader 异常传播 | 读者线程异常被记录并确定性传播：杀进程树 + 503 git_unavailable；不得表现为 EOF/部分成功（§4） |
| A：失败不得返回部分输出 | 成功返回的充要条件：returncode==0 且两读者线程正常读完且无超限/超时/异常；否则一律抛错，绝不返回已读部分（§4） |
| B：Snapshot File Mode/Object Type | Schema R2.1 §2.5：git_snapshot_files 增 mode↔object_type↔size_bytes 交叉字段 CHECK（六表总体结构不变） |
| C：Upload 根隔离/恢复/互斥/容量/保留字段/完整性 | §5.3 重写：Workspace Root 与 Upload Root 双向隔离；写入意图台账 + 启动对账 + 孤立文件回收；多进程维护互斥；总容量原子预留/转换/释放；locator_json 系统保留字段保护；读取 SHA-256 与大小完整性校验 |
| D：Dossier 确定性截断顺序 | §6.3 重写：固定优先级单步截断算法 + 固定度量方式 + 策略版本，响应逐字节确定 |
| D：上传文件名与幂等请求身份 | §5.3 冻结 display_filename 清洗算法（不入路径、不入 request_hash）；§1.10 冻结 multipart request_hash 字段构成、幂等判定时点（读取哈希之后）、同名/异名文件与同键并发语义 |
| D：失败恢复及并发行为契约 | §5.3：每阶段失败/崩溃/并发语义表；DB 唯一约束决胜后失败者补偿并重放胜者 |
| 资源限额正式批准 | §8 全部成为 V1.0 基线（非提案）；env 越界失败关闭 |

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
- **uploads 端点特例（R2.2 冻结）**：multipart 请求的 payload =
  `{"project_id": str(project_id), "fields": {非文件字段校验后字典}, "file_sha256": "<64位小写十六进制>"}`。
  - `fields` 只含非文件表单字段 `evidence_type` / `title` / `description` / `locator_json`（已校验；仅显式提供的字段出现；locator_json 为客户端提交、未合并服务端保留键的原始 JSON 对象）；未提供可选字段不出现。
  - `file_sha256` = 实际文件字节 SHA-256（与分块/流式读取方式无关）。
  - **原始文件名、multipart boundary、Content-Type 头不进入 request_hash**：同键 + 同字节 + 同 fields + 不同文件名 → 同一请求身份（重放存储响应，display_filename 以首次创建为准）；同键 + 不同字节 → 409 idempotency_conflict。
  - 幂等判定在文件流读取与哈希计算**之后**执行；读取上限 10 MiB 等请求校验优先于幂等判定（超限仍为 422 upload_too_large）。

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

**R2.2-A 失败语义（已实现并测试）**：
- `_run` 成功返回的充要条件：进程 returncode==0，stdout/stderr 两个读者线程均正常读完，且无超限/超时/读取异常。任一失败 → 抛 GitAdapterError，**绝不返回已读部分输出**。
- stdout/stderr 读者线程异常（OSError/ValueError 等）→ 记录、终止进程树、确定性传播为 `git_unavailable`（503）；不得表现为 EOF 或空输出成功。
- POSIX killpg 语义：killpg 成功或 ProcessLookupError（进程组已不存在）= containment 确认；**PermissionError = containment 未确认**（至少一个组成员未被终止）→ 仅 best-effort 直接杀 leader，随后按 `git_unavailable` 失败关闭，不按 timeout/limit 码报成功清理。
- 超时/超限/父进程退出但后代持管：杀树；若杀树后 leader 无法回收或读者线程未在宽限期结束 → `git_unavailable`（而非 git_timeout / limit 码）：绝不假定进程树已清理，也不返回部分输出。
- 同一进程树只信号一次（kill 幂等状态由锁保护）：leader 已回收后不再二次 killpg，避免 PID 复用误杀无关进程。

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
- locator_json 必须是 JSON object；不得出现系统保留键 `storage_id / display_filename / size_bytes / content_hash / agent_integration_id / agent_name / agent_run_id`（出现即 `422 validation_error`；不静默覆盖）。
- 归档 Project → `409 project_archived`；跨 Project 引用 → `422 cross_project_reference`。
- 幂等 operation `projects:create_evidence`（scope=project_id）。

### 5.3 上传端点 `POST /projects/{id}/evidence/uploads`（multipart/form-data；R2.2 最终修订，取代 R2.1 §5.3）

请求字段：file（必填，恰一个 part，name="file"）、evidence_type、title、description?、locator_json?（JSON 字符串）。
- 未知 form 字段 / 0 个或多个 file part / 非法 locator_json（非 JSON object）→ `422 validation_error`。
- 请求中出现存储/路径字段（storage_id、storage_path、display_filename、size_bytes、content_hash 等）→ `422 validation_error`。
- 保留键判定对 `locator_json` 内层键同样生效（见下文「locator_json 保留字段」）。

**根目录双向隔离（R2.2-C，fail-closed）**
- 两个部署配置根：`p2_workspace_root`（既有工作区根）与 `p2_upload_root`（默认 `<repo>/data/uploads`）。
- 启动/初始化时两者各自规范化解析（realpath，解析全部 symlink/junction）；任一解析失败、不存在或不是目录 → 上传子系统不可用（`503 upload_storage_unavailable`）。
- 规范化后**双向不相交**：`upload_root` 不得位于 `workspace_root` 内（含相等），`workspace_root` 也不得位于 `upload_root` 内（含相等）。违反 → 上传子系统不可用（`503 upload_storage_unavailable`）；工作区登记/discover 不受影响。
- 上传根内任何业务路径（分片目录、最终文件、临时文件、state 目录、台账）出现 symlink/junction/reparse point → 一律 fail-closed `503 upload_storage_unavailable`（读与写都不跟随）。
- 上传根内主体结构：`<upload_root>/<uuid 前 2 位>/<storage_id>.bin`（最终文件，分片目录由服务端创建）、`<upload_root>/state/`、以及同分片临时文件 `tmp-<upload_id>.part`。

**存储标识与路径（服务端独占）**
- `storage_id` = 服务端 UUID4；最终路径 = `<upload_root>/<storage_id 前 2 字符>/<storage_id>.bin`。
- 客户端永不提供存储路径/存储标识；原始文件名绝不参与物理路径构造。

**文件名安全（R2.2-D 冻结算法；产出 `locator_json.display_filename`）**
1. 取 multipart 原始 filename；缺失或空 → `unnamed`。
2. 按 `/` 与 `\` 两种分隔符切分，取最后一段（basename）。
3. 删除 Unicode 类别 Cc 的字符（含 U+0000–U+001F、U+007F–U+009F）与双向覆盖控制字符（U+202A–U+202E、U+2066–U+2069）。
4. 去除首尾 ASCII 空白；去除末端 `.`；结果为空、`.` 或 `..` → `unnamed`。
5. NFC 规范化；按 Unicode code point 截断到 255 个（不按字节）。
6. 原样写入 `locator_json.display_filename`（仅展示元数据）。
- `display_filename` 不参与物理路径，**也不进入 request_hash**（§1.10）。
- 扩展名拒绝表（对 display_filename 小写后匹配；命中即 `422`，不落盘、不占容量）：
  - `rejected_binary`：`.exe .dll .sys .com .bat .cmd .ps1 .msi .so .dylib .class .jar .bin .o .obj .a .lib`
  - `rejected_sensitive`：`.key .pem .p12 .pfx .jks .keystore .kdbx .gpg .asc .env` 以及 basename `id_rsa / id_ed25519 / id_ecdsa / id_dsa`

**请求身份与幂等（R2.2-D 冻结）**
- request_hash payload 见 §1.10 uploads 特例：`project_id` + `fields`（校验后的非文件字段，仅显式提供项）+ `file_sha256`（文件实际字节 SHA-256）。
- 同键语义：无记录 → 正常创建；哈希一致 → 重放存储响应（**不重新落盘、不新建 Evidence、不占容量**，即使存储已满）；哈希不同 → `409 idempotency_conflict`。
- 幂等判定在文件流读取与哈希计算之后执行；请求校验（含 10 MiB 上限 → `422 upload_too_large`）优先于幂等判定。
- 同键并发：两请求均可进入写入流程；DB 幂等唯一约束（uq_idempotency_operation_key）决出胜者；失败者必须删除自己刚创建的最终文件（补偿），再读取已提交胜者记录重放其存储响应；失败者的文件绝不保留为孤立文件。

**入库流程（R2.2 重排；任一步失败即中止并执行补偿）**
1. 校验字段集合、保留键、文件名与扩展名；流式读取上传流到有界缓冲区（≤ 10 MiB，同遍计算 SHA-256）；超限 → `422 upload_too_large`（内存占用以 10 MiB 为界，不无界缓冲）。
2. 计算 request_hash；查幂等记录：命中一致 → 重放；命中不一致 → 409。
3. 容量预留（见下文「容量」）；不满足 → `422 upload_storage_full`。
4. 在最终分片目录写同目录临时文件 `tmp-<upload_id>.part`（O_CREAT|O_EXCL；逐组件校验非 reparse point、位于 upload_root 内）；写入缓冲字节；flush + fsync。
5. 追加并 fsync 孤立台账 `pending <storage_id>`（先记意图，再 rename）。
6. `os.replace(tmp, final)` 原子落位（同卷）；POSIX 对父目录 fsync（Windows 无对应语义，best-effort）。
7. 同一数据库事务创建 Evidence：source_type=user_uploaded、verification_status=unverified（服务端固定）、content_hash=文件 SHA-256、locator_json 见下；提交成功 → 201（重放/唯一冲突按 1.3 与幂等规则）。
8. 提交成功后追加台账 `committed <storage_id>`（best-effort，append-only）；并完成容量转换（计入 committed_bytes，释放预留）。
9. 数据库失败补偿：立即删除已落位 final 文件；删除成功 → 容量释放 + 追加 `aborted <storage_id>`；删除失败 → 追加 `orphan <storage_id>`（容量不减，留待启动对账）。其他任一步失败：删除临时文件、释放预留、不写 Evidence。

**locator_json 保留字段（R2.2-C）**
- 服务端独占键（公开上传）：`storage_id`、`display_filename`、`size_bytes`、`content_hash`。
- 内部 Agent 通道（§5.4）另由服务端独占：`agent_integration_id`、`agent_name`、`agent_run_id`。
- 客户端 locator_json 出现任一独占键 → `422 validation_error`（拒绝，不静默覆盖）；服务端在事务内写入 locator_json = 客户端其余键 ∪ 服务端独占键。
- 尺寸与哈希必须在同一个已提交数据库事务内与 Evidence 行一致；`content_hash` 只对实际持久化字节计算。

**容量：多进程原子预留 / 转换 / 释放（R2.2-C）**
- 配置：`p2_upload_max_total_bytes`（默认 512 MiB，绝对上限 1 GiB；越界/非法 env → 配置加载失败关闭）；单文件 10 MiB 固定（不可配置放宽）。
- `<upload_root>/state/` 状态文件：`quota.lock`（容量短临界区）、`usage.json`（{"committed_bytes": N}）、`reservations/<upload_id>.lock`（每活跃上传一个，持有者保持排他锁）、`maintenance.lock`（维护互斥）、`orphan-journal.log`（append-only）。
- 跨进程互斥一律使用 OS 级整文件锁（POSIX fcntl.flock / Windows msvcrt.locking 或等价 LockFileEx）；进程退出/崩溃由 OS 自动释放；锁等待超时 → `503 upload_storage_unavailable`。
- 预留（admission，单个 quota.lock 临界区内完成读-判-写）：
  1. 读 `usage.json.committed_bytes`；扫描 `reservations/`：对每个 reservation 尝试非阻塞获取其文件锁——获得则持有者已死（陈旧预留）→ 删除该文件；未获得则计入活跃预留 `reserved_bytes`（每条预留额 = 单文件上限 10 MiB）。
  2. 判定 `committed_bytes + reserved_bytes + 10 MiB <= p2_upload_max_total_bytes`；不满足 → `422 upload_storage_full`（不做任何磁盘写入）。
  3. 创建 `reservations/<upload_id>.lock` 并由本进程保持排他锁 + 写入 `{"reserved_bytes": 10485760, "storage_id": "..."}`（整个上传期间不释放锁）。
- 转换（finalize，quota.lock 内）：按实际 size 执行 `committed_bytes += size`，删除 reservation 文件并释放其锁。
- 释放（abort，quota.lock 内）：只删除 reservation 文件，不改 committed_bytes。
- 崩溃一致性：reservation 锁随进程退出自动释放；后续 admission/对账清理无主 reservation，容量不永久泄漏；`usage.json` 由启动对账按文件系统重算（下文）。

**启动对账、孤立文件回收与多进程清理互斥（R2.2-C）**
- 应用启动 lifespan 内执行一次对账（失败不影响应用启动，记录日志）；入口先**非阻塞**获取 `state/maintenance.lock`：失败 → 已有进程在对账，直接跳过（不等待）。
- 持锁期间：
  (a) 获取 quota.lock，重算 `committed_bytes` = Σ `<upload_root>/<2hex>/<uuid>.bin` 常规文件大小（不跟随链接；非 UUID 命名或非常规文件忽略并计数）；删除全部无主 reservation；写回 `usage.json`。
  (b) 删除所有无活跃 reservation 的 `tmp-*.part`；删除失败仅记录日志，不抛错。
  (c) 重放 `orphan-journal.log`：对 `pending` 无后续终态、或 `orphan`/`orphan_retry` 的 storage_id：若数据库可达，查询 engineering_evidence 是否存在 `locator_json->>'storage_id' = <storage_id>` 的行——存在 → 追加 `committed <storage_id> recovered`（保留文件；覆盖“已提交但台账未写 committed”的崩溃窗口）；不存在 → 删除 final 文件（已不存在视为已删）并追加 `reconciled <storage_id>`；删除失败 → 追加 `orphan_retry <storage_id>` 留待下次。若数据库不可达 → fail-closed：不删除、不追加 reconciled。
  (d) 台账永不截断/清空（append-only，追加后 fsync）。
- 锁顺序恒为 maintenance.lock → quota.lock（从不反向），上传/释放只持 quota.lock 短临界区，避免死锁。
- 恢复语义表（冻结）：

| 崩溃点 | 恢复动作 |
|---|---|
| 预留后、写临时文件前或中途 | OS 释放 reservation 锁 → 无主 reservation 清理，临时文件删除，容量归还 |
| 临时文件已 fsync、rename 前 | 同上；final 不存在，无 DB 行 |
| rename 后、DB 提交前（含已写 `pending`） | `pending` 无 committed → DB 无引用 → 删除 final + `reconciled`；容量账重算 |
| DB 已提交、`committed` 台账行写入前 | DB 有引用 → 追加 `committed <id> recovered`，保留文件 |
| DB 失败、删 final 失败（`orphan` 已记） | 对账时 DB 无引用 → 重试删除 + `reconciled`/`orphan_retry` |

**读取完整性（R2.2-C）**
- 内容访问仅经服务端存储的 storage_id：UUID4 格式校验 → 固定路径模板 → 规范化后组件级包含校验（必须在 upload_root 内）；任何组件为 symlink/junction → 拒绝。
- 打开后 stat：必须是常规文件且大小等于 `locator_json.size_bytes` 且 ≤ 10 MiB。
- 完整性校验：对文件字节重算 SHA-256，必须等于 `locator_json.content_hash`；不等、字段缺失或类型错误 → `503 upload_integrity_failed`。
- **校验完成前不得向调用方返回任何字节**（不允许边读边流的半完整响应）。
- 上层 Evidence 响应仍保持既有 JSON 契约；错误统一 `{code, message, request_id}`。

**错误码（R2.2 增量）**
- `upload_too_large` / `upload_storage_full` / `rejected_binary` / `rejected_sensitive` / `duplicate_evidence_reference` → 422
- `upload_integrity_failed` → 503（存储内容与记录不一致，fail-closed，不返回字节）
- `upload_storage_unavailable` → 503（根不可用/隔离违反/链接/锁超时/损坏路径）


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

### 6.3 Dossier 有界聚合（R2.2 重写：确定性截断顺序冻结）

`GET /projects/{id}/dossier` 响应分区、内部上限与确定性排序：

| 分区 | 内容 | 上限 / 排序 |
|---|---|---|
| project | 完整 Project | 1（永不截断） |
| repositories | 关联仓库 + 链接信息 | 全部；展示顺序 `(link.created_at ASC, repository_id ASC)` |
| snapshots | 每仓库最新 20 条摘要 + total_count | 20/仓库；`(created_at DESC, id DESC)` |
| evidence | 最新 200 条 + 按 source_type 计数 + 分页引用 | 200；`(created_at DESC, id DESC)` |
| audit | 最新 confirmed 完整 output + 历史摘要（id/version/status/created_at） | 历史 20；`(created_at DESC, id DESC)` |
| contributions | 最新完整声明 + 历史摘要 | 历史 20；`(created_at DESC, id DESC)` |
| truncation | 各分区 truncated 标志 + 策略版本 | — |

**体积预算与测量（冻结）**
- `P2_DOSSIER_MAX_BYTES = 2,097,152`（2 MiB，PO 批准；不可通过 env 放宽）。
- 度量 = 完整响应体按 UTF-8 编码后的字节长度，序列化固定为 `json.dumps(body, ensure_ascii=False, separators=(",", ":"), allow_nan=False)`；分区键顺序按上表，列表顺序按上表排序键构造（平局一律以 id ASC 打破）。

**确定性截断算法（单步删除；每步后重新度量）**
依次按以下固定优先级**每次删除 1 项**，直到实测字节数 ≤ 预算或无可删项：
- P1 删除 snapshots 中全局最旧 1 条摘要（按 `(created_at ASC, id ASC)` 跨仓库取最旧；删空后 total_count 仍为真实值），置 `truncation.snapshots=true`；
- P2 删除 contributions 历史摘要中最旧 1 条，置 `truncation.contributions=true`；
- P3 删除 audit 历史摘要中最旧 1 条，置 `truncation.audit=true`；
- P4 删除 evidence 列表中最旧 1 条，置 `truncation.evidence=true`；
- P5 将 contributions 最新完整声明置为 null，置 `truncation.contributions=true`；
- P6 将 audit 最新完整输出置为 null（audit 分区保留历史摘要；被置 null 依据 truncation.audit=true 识别，不得推断为无审计），置 `truncation.audit=true`；
- P7 从 repositories 列表尾部删除 1 条，置 `truncation.repositories=true`。
- project 永不截断。仅剩 project 仍超预算（字段长度上限下不可能）→ `500 internal_error`。
- 截断为纯函数：相同数据库状态 → 逐字节相同响应；不依赖字典遍历顺序、时间、Locale 或随机性。
- `truncation` 结构冻结：`{"snapshots": bool, "evidence": bool, "audit": bool, "contributions": bool, "repositories": bool, "policy": "p2-dossier-truncation-v1"}`。
- `total_count` / 按 source_type 计数 / 分页引用始终反映全量数据，不因截断变化。
- 可信度分区展示：git_metadata / system_verified / agent_reported / user_declared / fixture_output / user_confirmation 不合并（沿用）。
- 本端点不新增/修改任何数据库表或列；读取全部走既有 Indexed 查询（no unbounded query）。


------------------------------------------------------------------------

## 7. 错误码增补总表（R2.2 更新）

| code | HTTP |
|---|---|
| object_store_outside_workspace / config_include_outside_workspace | 422 |
| object_sha_invalid / object_type_invalid / metadata_too_long | 422 |
| stderr_limit_exceeded | 422 |
| upload_too_large / upload_storage_full / duplicate_evidence_reference | 422 |
| rejected_binary / rejected_sensitive | 422 |
| upload_integrity_failed（R2.2：读取哈希/大小与记录不一致） | 503 |
| upload_storage_unavailable（R2.2：根不可用/双向隔离违反/链接/锁超时/损坏路径） | 503 |
| evidence_source_forbidden（公开端点出现内部来源字段） | 422（extra=forbid 统一 validation_error） |
| git_unavailable（R2.2 追加语义：进程树终止无法确认 / 输出流读取异常或未完整） | 503 |

其余沿用 rc1 §7 与 T1。`git_timeout` / `output_limit_exceeded` / `stderr_limit_exceeded` / `object_limit_exceeded` 语义不变（仅当进程树清理已确认时使用）。


## 8. 资源限额（R2.2：PO 2026-12-16 正式批准，全部为 V1.0 基线）

下表全部为正式基线（非提案）；环境配置可调低/调高但不得突破绝对上限，非法配置必须在配置加载期失败关闭（Pydantic ValidationError；Git/discover 细节已实现于 `app/core/config.py`，Upload 项在 T4 实施时按同规则落地）：

| 配置 | V1.0 默认（正式） | 绝对上限（env 不可越过） |
|---|---|---|
| p2_git_timeout_seconds | 10 s | 60 s |
| p2_git_max_output_bytes（stdout） | 16 MiB | 64 MiB |
| p2_git_max_stderr_bytes | 1 MiB | 4 MiB |
| p2_git_max_tree_entries | 50,000 | 200,000 |
| p2_discover_max_depth | 4 | 8 |
| p2_discover_max_repositories | 200 | 1,000 |
| p2_discover_max_directories | 20,000 | 100,000 |
| p2_discover_timeout_seconds | 30 s | 60 s |
| p2_upload_max_file_bytes | 10 MiB | 10 MiB（固定，不可放宽） |
| p2_upload_max_total_bytes | 512 MiB | 1 GiB |
| related_evidence_ids 长度 | 200 | 200 |
| Dossier 响应体积（p2_dossier_max_bytes） | 2 MiB | 2 MiB（固定） |

单文件内容读取 10 MiB（BR-P2-005）；列表分页 1..200 默认 50（T1 已验收）。
- stdout/stderr 任一超限 → 立即终止进程树（Windows kill-on-close Job Object；POSIX killpg）；超时同样清理进程树；父进程退出后残留后代仍被终止。杀树无法确认/读者流异常 → git_unavailable（R2.2-A）。
- 放宽资源限制不得绕过 Never Execute 与工作区边界（边界证明、环境 allowlist 与 allowlist 命令独立于限额）。


## 9. 冻结检查清单

- [ ] ChatGPT 集中复审通过（R2.2 A/B/C/D 修订 + Schema R2.1 + R2.2 修复 Diff）
- [ ] PO 批准冻结（§8 已全部批准）
- [ ] 批准后顺序：T2 discover 端点 → T3 ORM/0004 → T4 ORM/0005 → T5 ORM/0006 → T6 前端与端到端验收
- [ ] 本次修复完成前门禁保持：不建 0004-0006、不建六表 ORM、不上 discover 端点、不进入 T3-T5 业务编码、不连 workbench


## 10. Schema 判定：六表结构不变，DATABASE_SCHEMA_P2_T3_T5_PROPOSAL_R2.1.md 有效

- Upload 与 Agent 报告的原文均存于服务端受控内容存储（文件系统），数据库仅存 locator_json（storage_id/display_filename/size_bytes/content_hash/提交者 provenance）与 content_hash；engineering_evidence 现有 JSONB/字符串列已完全承载，**无新增列或表**。
- R2.2-C 的容量/预留/对账状态保存在 `<upload_root>/state/` 的受控文件（usage.json / reservations / orphan-journal.log），不进入数据库、不新增表。
- R2.1 对 Agent 报告的裁决保持不变（内部通道、无公开 HTTP 端点）。
- Schema R2.1 相对 R2 的唯一变更：git_snapshot_files 增 mode↔object_type↔size_bytes 交叉字段 CHECK（§2.5）；六表总体结构不变。

