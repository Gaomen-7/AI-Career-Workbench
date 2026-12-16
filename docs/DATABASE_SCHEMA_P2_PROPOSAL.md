# DATABASE_SCHEMA P2 提案 — P2-T1 Project Foundation（三表）

- 文档版本：R1（提案，供 ChatGPT 架构审查）
- 日期：2026-12-16
- 状态：**Proposed — 未批准；批准前不创建 ORM / Migration**
- 设计依据：P2 Design Freeze V1.0 Package（P2_DESIGN.md V1.0 §2/§3/§9/§11、ADR-P2-001/002/004/008、API_CONTRACT_P2_PROPOSAL.md §1/§2/§6、P2_SECURITY_THREAT_MODEL.md、P2_IMPLEMENTATION_PLAN.md §3/§9）
- 授权依据：PO P2-T1 正式编码授权（2026-12-16），第二步明令先提交本契约
- 范围：**仅 P2-T1 所需三张表** `projects` / `git_repositories` / `project_repositories`。Snapshot/Evidence/Audit/Contribution 等表属 P2-T3..T5，不在本提案内。
- 标注约定：〔冻结〕= 设计/ADR/PO 已决定，不可变更；〔提案〕= 架构提案细节，须审查接受后成为契约；〔待决〕= 需 ChatGPT/PO 明确裁决的开放问题。

## 0. 不可变更的冻结约束（继承自设计包）

1. 〔冻结〕Multi-project / Shared Repository：一个 Project 关联多个 Repository；一个 Repository 被多个 Project 共享（BR-P2-006、ADR-P2-008）。
2. 〔冻结〕同一 Project+Repository 关联不得重复（P2_DESIGN §9.3）。
3. 〔冻结〕解除关联不删除底层本地仓库、不删除历史 Snapshot（ADR-P2-008、API 契约 §1 DELETE 语义、P2_DESIGN §11.8）。
4. 〔冻结〕Project 删除/归档采用历史保留策略；级联删除须单独 ADR 批准（ADR-P2-008、P2_DESIGN §9.3）。
5. 〔冻结〕FK 默认 RESTRICT（P2_DESIGN §9.3）。
6. 〔冻结〕Repository 路径必须位于部署级固定工作区根目录内，canonical/real path + 路径组件边界校验，失败关闭（BR-P2-001、ADR-P2-002/004）；Registry 仅保存已通过授权边界校验的仓库元数据（PO 授权 §5）。
7. 〔冻结〕Repository 不可访问时保留记录并标记 unavailable，不静默删除（BR-P2-012）。
8. 〔冻结〕不修改 P1 七张业务表的字段与语义；不重用 P1 runs 作为 P2 状态机（P2_DESIGN §9.4）。
9. 〔冻结〕P2 Migration 增量创建，禁止修改已应用的 P0/P1 migration；迁移测试仅用独立测试数据库，实际迁移同一连接断言 current_database()（实施计划 §9、PO 授权 §7）。

## 1. 沿用 P1 已验证的工程约定〔提案〕

以下沿用 P1 T1 已通过审查的实现约定（P1_DESIGN §5、P1_T1_PLAN R3b），保持全库一致：

- UUID 主键，Python 侧 `uuid.uuid4` 默认（无 server_default）。
- 枚举一律 VARCHAR + 命名 CHECK（不使用 PostgreSQL 原生 ENUM）；Python 侧 StrEnum 为唯一事实来源。
- 时间一律 TIMESTAMPTZ；created_at/updated_at Python 侧 `datetime.now(UTC)` 默认，updated_at 带 onupdate。
- CHECK/UNIQUE 显式命名（ck_/uq_ 前缀）；PK/FK 不命名，使用 PG 默认名（与 ORM 内省一致）。
- JSONB 存结构化列表/对象；输入模型 Pydantic v2 strict + extra=forbid。
- 列表稳定排序索引 (created_at DESC, id)。
- 元数据 PATCH 采用 expected_updated_at 乐观并发（P1_DESIGN §7.4 模式；API 契约 §7 并发 token 待 T0 冻结，本提案沿用 P1 模式）。

## 2. 表定义

### 2.1 projects — 项目档案容器

| 字段 | 类型 | 规则 |
|---|---|---|
| id | UUID | PK |
| name | VARCHAR(200) | NOT NULL〔提案：创建必填，长度沿用 P1 title 上限〕 |
| goal | TEXT | nullable〔提案：§1.4 目标字段，允许留空〕 |
| description | TEXT | nullable〔提案〕 |
| tech_stack | JSONB | NOT NULL，默认 `[]`；内容为 list[str]，由 Pydantic 校验〔提案〕 |
| status | VARCHAR(20) | NOT NULL，默认 'active'；CHECK IN ('active','archived')〔提案：沿用 P1 jobs 生命周期〕 |
| created_at | TIMESTAMPTZ | NOT NULL |
| updated_at | TIMESTAMPTZ | NOT NULL，onupdate 刷新 |

约束与索引：
- `ck_projects_status` CHECK (status IN ('active','archived'))。
- `ix_projects_status_created_id` (status, created_at DESC, id) — 列表稳定排序。
- 〔待决 Q1〕name 是否唯一：设计未要求，提案**不加**唯一约束（允许多项目同名，身份以 UUID 为准）。

删除策略〔提案，依据冻结约束 4〕：
- **不提供物理 DELETE**。P2-T1 API 契约无 DELETE /projects；归档经 PATCH status='archived'，历史全量保留。
- 归档 Project 的既有关联行保留；〔待决 Q5〕归档 Project 是否允许新增关联：提案**拒绝**（仅 active 可关联/更新），读取不受限。
- 元数据更新携带 expected_updated_at，不匹配抛领域冲突（Service 映射 409）。

### 2.2 git_repositories — 本地仓库登记（共享 Registry）

| 字段 | 类型 | 规则 |
|---|---|---|
| id | UUID | PK |
| name | VARCHAR(200) | NOT NULL；展示名〔提案：登记时默认取目录 basename，可经 PATCH 修改——T1 是否开放 PATCH 见 Q8〕 |
| path_normalized | TEXT | NOT NULL，UNIQUE；系统 canonical/real path 规范化后的绝对路径，必须已通过固定根目录组件级边界校验；**原样存储，不 trim、不改写大小写**〔冻结约束 6〕 |
| availability_status | VARCHAR(20) | NOT NULL，默认 'available'；CHECK IN ('available','unavailable')〔提案：BR-P2-012 仓库级可用性；integrity_failed 属 Snapshot 级（T3），不入本表〕 |
| created_at | TIMESTAMPTZ | NOT NULL |
| updated_at | TIMESTAMPTZ | NOT NULL，onupdate 刷新 |

约束与索引：
- `uq_git_repositories_path_normalized` UNIQUE (path_normalized) — 同一规范化位置全库仅一条登记，供多 Project 共享〔冻结约束 1/2 的仓库侧基础〕。
- `ck_git_repositories_availability_status` CHECK。
- `ix_git_repositories_created_id` (created_at DESC, id) — 列表稳定排序。

身份与边界说明：
- 〔冻结〕Repository 身份 = 系统规范化后的本地位置（§2.2）；本表以 path_normalized 唯一承载该身份。登记记录不拥有/控制底层 Git 仓库。
- 〔提案〕T1 阶段边界校验为**纯路径规则**（canonical 解析 + 组件级边界 + symlink 逃逸拒绝，对照部署配置 P2_WORKSPACE_ROOT）；Git 对象级验证（.git 存在性、gitdir/common-dir、Commit 校验）属 T2 受控适配器，T1 不读取 Git 对象（实施计划 §3"不包含 Git 对象读取"）。〔待决 Q3〕T1 登记是否仅凭路径边界校验即接受元数据（Git 有效性留待 T2 discover 确认）——提案为是，并以此划清 T1/T2 边界。
- 〔待决 Q6〕P2_WORKSPACE_ROOT 需新增部署配置项（P1 config.py 冻结不动，P2 以新增字段方式扩展 Settings，不改 P1 既有字段）；配置缺失/不可安全解析时登记与发现功能失败关闭（BR-P2-001）。
- 〔提案〕T1 不增加 git common-dir 指纹等额外识别字段；如 T2/T3 需要，经后续增量 migration 与审查添加。

删除策略〔冻结约束 3/7〕：
- **解除 Project 关联绝不删除本表记录**；API 契约无 DELETE /repositories。
- 仓库不可访问时更新 availability_status='unavailable'，记录保留（状态更新原语，验证动作属 T2+）。
- 不提供物理删除原语；未来清理机制须单独设计批准。

### 2.3 project_repositories — Project↔Repository 多对多关联

| 字段 | 类型 | 规则 |
|---|---|---|
| id | UUID | PK |
| project_id | UUID | NOT NULL，FK projects.id ON DELETE RESTRICT |
| repository_id | UUID | NOT NULL，FK git_repositories.id ON DELETE RESTRICT |
| created_at | TIMESTAMPTZ | NOT NULL（关联建立时间；关联行不可变，无 updated_at）〔提案〕 |

约束与索引：
- `uq_project_repositories_project_repository` UNIQUE (project_id, repository_id) — 同一关联不重复〔冻结约束 2〕；并发重复关联由该约束兜底。
- `ix_project_repositories_repository` (repository_id) — 反向查询"哪些 Project 共享此仓库"（UNIQUE 已覆盖 project_id 前缀查询）。
- FK 均 RESTRICT〔冻结约束 5〕：存在关联时 projects/git_repositories 行不可物理删除。

关联/解除语义〔提案，依据冻结约束 3 与实施计划 §3 测试矩阵〕：
- **关联（link）**：幂等——已存在相同 (project_id, repository_id) 时返回既有关联行，不新建、不报错；并发冲突捕获唯一违规后读取返回既有行（与 P2_DESIGN §11.3 Snapshot 复用同模式）。
- **解除（unlink）**：**仅物理删除关联行本身**。关联行不是证据历史；ADR-P2-008/§9.3 要求保留的是 Repository、Snapshot、Evidence、Audit、Contribution，均不受影响。〔待决 Q4〕若审查认为关联历史也须保留，则改为 unlinked_at 软删除 + 部分唯一索引（WHERE unlinked_at IS NULL），本提案默认硬删除关联行。
- 解除幂等：关联不存在时返回"未关联"事实（HTTP 语义待 API 契约冻结，Repository 层返回布尔/None）。
- 重新关联：创建新行（新 id/created_at），不复活旧行。
- 所有权校验（Service 层）：link/unlink 前验证 project 与 repository 均存在；〔提案〕project 须 active（Q5）；跨 Project 数据隔离由"关联行仅表达链接、Evidence/Audit 归属各自 Project"保证（T4/T5 强制）。

## 3. 关系图（文本）

```
projects 1 ──── N project_repositories N ──── 1 git_repositories
   │ RESTRICT                │ RESTRICT              │
   └─ 归档保留历史            └─ UNIQUE(project,repo)  └─ UNIQUE(path_normalized)
                                                     └─ 1:N git_snapshots（T3，不在本提案）
```

- Project N:M Repository〔冻结〕；Snapshot 归属 Repository 而非 Project（ADR-P2-008，T3 实现）。
- 本提案三表不引用任何 P1 表；P1 七表零改动〔冻结约束 8〕。

## 4. Migration 与数据库安全计划（契约批准后执行）

- 增量 revision `0003`（down_revision='0002'），仅创建上述三表；创建序 projects → git_repositories → project_repositories；downgrade 逆序 drop。**0001/0002 绝不修改**。
- 〔提案/待决 Q7〕测试数据库：**建议沿用 workbench_test**（已隔离、已含 P1 schema 供回归、env.py 默认守卫已冻结该目标，无需开放新目标）。PO 授权 §7"本次专用测试数据库"如指 P2 独立新库（如 workbench_p2_test），则需受控扩展守卫并复制 P1 迁移链——请裁决。开发库 workbench 绝不连接/迁移（P1 T1.6b 授权不延续）。
- 每次迁移在实际执行连接上 SELECT current_database() 断言（沿用 env.py 统一在线守卫 + 连接注入）；不匹配立即停止。
- 迁移后执行 ORM metadata ↔ schema introspection 对照（compare_metadata + pg_catalog），P1 七表与既有测试保持兼容。
- 测试 fixture 绝不清空开发库；集成测试仅测试库。

## 5. 幂等与并发（T1 适用部分）

- 有状态 POST/PATCH 遵循全局 Idempotency-Key 约定，复用 P1 idempotency_records 机制〔冻结 §9.4〕。〔待决 Q9〕operation 命名提案（沿用 P1 规范化模式，最终以 API Contract 冻结为准）：`projects:create`、`projects.update:{project_id}`、`projects.repositories.link:{project_id}`、`projects.repositories.unlink:{project_id}`、`repositories:register`。P1 normalize_operation 为固定枚举——P2 扩展方式（扩展该枚举 vs P2 独立操作注册表）请审查裁决；不修改 P1 幂等规则本身。
- 并发唯一约束：关联重复由 uq_project_repositories_project_repository 兜底；仓库重复登记由 uq_git_repositories_path_normalized 兜底（冲突后读取返回既有行）。
- Project 元数据并发：expected_updated_at 乐观锁（沿用 P1 两层并发模型中的元数据层）。

## 6. 开放问题清单（请 ChatGPT 裁决）

| # | 问题 | 提案默认 |
|---|---|---|
| Q1 | projects.name 唯一性 | 不唯一（设计未要求） |
| Q2 | goal/description/tech_stack 必填性 | name 必填，其余可选（tech_stack 默认 []） |
| Q3 | T1 登记仅凭路径边界校验接受元数据，Git 有效性留待 T2 | 是 |
| Q4 | unlink 语义 | 物理删除关联行（保留选项：软删除+部分唯一索引） |
| Q5 | 归档 Project 新增关联/更新 | 拒绝（仅 active 可写，读取不限） |
| Q6 | P2_WORKSPACE_ROOT 以新增 Settings 字段扩展（P1 字段不动） | 是；缺失/不安全失败关闭 |
| Q7 | P2 迁移测试库 | 沿用 workbench_test（如须 P2 独立新库请明示） |
| Q8 | git_repositories 是否开放 PATCH（name/availability） | T1 仅登记+读取+availability 状态原语；name PATCH 待 API 冻结 |
| Q9 | 幂等 operation 命名与 P1 枚举扩展方式 | §5 提案命名；扩展方式待裁决 |
| Q10 | projects.status 枚举 active/archived | 沿用 P1 jobs 模式 |

## 7. 明确不在本提案内

- git_snapshots / git_snapshot_files / engineering_evidence / project_audits / project_contributions / audit_evidence_links（T3–T5 另行提案）。
- Git Tree 遍历、Commit Snapshot、文件内容读取（T2/T3）。
- 任何 P1 表结构/语义变更；任何级联删除；任何真实 LLM/远端连接。

**状态：R1 提案完成，提交 ChatGPT 架构审查。审查通过并经 PO 确认后，方开始 ORM / Migration / Service / API 实施。**
