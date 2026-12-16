# DATABASE_SCHEMA_P2_PROPOSAL_R2 — P2-T1 Project Foundation（三表正式契约）

- 文档版本：R2（依据 ChatGPT R1 架构审查报告修订）
- 日期：2026-12-16
- 状态：**R1 有条件通过（CONDITIONAL APPROVAL）→ R2 已落实全部裁决与工程细节，提交最终契约确认。确认前不创建 ORM / Migration / 业务代码。**
- 修订依据：
  - ChatGPT《P2-T1 — DATABASE_SCHEMA_P2_PROPOSAL R1 架构审查报告》（2026-12-16，PO 转达；Q1–Q10 全部批准 + 七项工程细节要求）。
  - DATABASE_SCHEMA_P2_PROPOSAL.md R1（三表原始结构保留）。
  - P2 Design Freeze V1.0 Package（P2_DESIGN.md、ADR-P2-001..008、API_CONTRACT_P2_PROPOSAL.md、P2_SECURITY_THREAT_MODEL.md、P2_IMPLEMENTATION_PLAN.md）。
- 范围：仅 P2-T1 三表 `projects` / `git_repositories` / `project_repositories`。Snapshot/Evidence/Audit/Contribution 表属 T3–T5，不在本契约。
- 标注约定：〔冻结〕= 设计包/PO 已决定；〔裁决〕= 本次审查正式架构决定（对实施具有约束力）；〔实现约束〕= 审查规定的工程实施规则；〔澄清〕= 与既有代码事实的对照说明，随最终契约确认一并复核。

## 0. 冻结约束（继承 R1，不变）

1. 〔冻结〕Multi-project / Shared Repository：Project N:M Repository（BR-P2-006、ADR-P2-008）。
2. 〔冻结〕同一 Project+Repository 关联不得重复（P2_DESIGN §9.3）。
3. 〔冻结〕解除关联不删除底层本地仓库、不删除历史 Snapshot 及后续 Evidence/Audit/Contribution（ADR-P2-008、§11.8）。
4. 〔冻结〕Project 删除/归档采用历史保留策略；级联删除须单独 ADR 批准。
5. 〔冻结〕FK 默认 RESTRICT（P2_DESIGN §9.3）。
6. 〔冻结〕Repository 路径必须位于部署级固定工作区根目录内，canonical/real path + 组件级边界校验，失败关闭（BR-P2-001、ADR-P2-002/004）；Registry 仅保存已通过授权边界校验的仓库元数据。
7. 〔冻结〕Repository 不可访问时保留记录并标记 unavailable，不静默删除（BR-P2-012）。
8. 〔冻结〕不修改 P1 七张业务表字段与语义；不重用 P1 runs 作为 P2 状态机（P2_DESIGN §9.4）。
9. 〔冻结〕增量 Migration；禁止修改已应用的 P0/P1 migration；迁移测试仅用独立测试数据库，实际迁移同一连接断言 current_database()。

**三条贯穿 P2 全程的边界原则〔裁决，审查报告最终判断〕：**
- 路径存在 ≠ Git 仓库有效。
- Git Commit 存在 ≠ 个人贡献真实。
- Project 解除 Repository 关联 ≠ 删除 Repository 历史。

## 1. Q1–Q10 正式架构裁决（全部批准，写入契约）

| # | 问题 | 架构决定 | 结果 |
|---|---|---|---|
| Q1 | projects.name 唯一性 | 不唯一（允许同名，身份以 UUID 为准） | 批准 |
| Q2 | 字段必填性 | name 必填；goal、description 可空；tech_stack 默认 [] | 批准 |
| Q3 | T1 是否验证 Git 有效性 | 不验证，T2 负责（边界详见 §4.2） | 批准 |
| Q4 | unlink 语义 | 物理删除关联行，不删除仓库及任何历史 | 批准 |
| Q5 | Archived Project 写入 | 归档后只读（规则详见 §5） | 批准 |
| Q6 | Workspace Root 配置 | 新增 P2_WORKSPACE_ROOT（契约详见 §4.1） | 批准 |
| Q7 | Migration 测试库 | 沿用 workbench_test（详见 §8） | 批准 |
| Q8 | Repository PATCH | T1 不开放公开 PATCH（详见 §3.2） | 批准 |
| Q9 | Idempotency | 扩展 P1 现有操作白名单（契约详见 §6） | 批准 |
| Q10 | Project Status | active / archived，StrEnum + VARCHAR CHECK | 批准 |

## 2. P1 工程约定与默认值实现位置〔裁决/实现约束，工程细节 2〕

沿用 P1 已验证约定：UUID 主键；枚举 VARCHAR + 命名 CHECK（不用 PG 原生 ENUM）；TIMESTAMPTZ；CHECK/UNIQUE 显式命名（ck_/uq_），PK/FK 用 PG 默认名；JSONB 存结构化列表；Pydantic v2 strict + extra=forbid；列表稳定排序 (created_at DESC, id)。

**默认值一律为应用层（Python/ORM）默认，明确禁止在没有设计依据时混用数据库 server_default：**
- tech_stack：Pydantic `default_factory=list` + ORM Python 默认。
- status：ORM Python 默认 `'active'`。
- UUID：Python `uuid.uuid4` 默认。
- created_at/updated_at：Python `datetime.now(UTC)` 默认；updated_at 带 onupdate。
- 数据库职责：NOT NULL 与 CHECK 约束兜底；不承载业务默认值。

## 3. 三表最终契约（保留 R1 原始结构）

### 3.1 projects — 项目档案容器〔设计通过，按 R2 补充〕

| 字段 | 类型 | 规则 |
|---|---|---|
| id | UUID | PK，Python uuid4 默认 |
| name | VARCHAR(200) | NOT NULL；**不唯一**〔裁决 Q1〕 |
| goal | TEXT | nullable〔裁决 Q2〕 |
| description | TEXT | nullable〔裁决 Q2〕 |
| tech_stack | JSONB | NOT NULL；应用层默认 `[]`；内容 list[str] 由 Pydantic 校验〔裁决 Q2〕 |
| status | VARCHAR(20) | NOT NULL；应用层默认 'active'；CHECK IN ('active','archived')〔裁决 Q10〕 |
| created_at | TIMESTAMPTZ | NOT NULL，Python UTC 默认 |
| updated_at | TIMESTAMPTZ | NOT NULL，onupdate 刷新；乐观并发版本（§7.1） |

约束与索引：
- `ck_projects_status` CHECK (status IN ('active','archived'))。
- **`ix_projects_created_id` (created_at DESC, id)** — 主列表索引〔裁决，工程细节 1：修正 R1 的 (status, created_at DESC, id)，因其不能很好支持不按 status 过滤的全量列表排序〕。
- `ix_projects_status_created_id` (status, created_at DESC, id)：**0003 不创建**；仅当后续确认经常按 status 筛选时经增量 migration 另行添加。不得为减少索引数量牺牲主列表查询路径。

生命周期与删除策略：
- 无物理 DELETE；归档/重新激活规则见 §5〔裁决 Q5〕。
- 元数据 PATCH 携带 expected_updated_at，乐观并发见 §7.1。
- `ProjectStatus(StrEnum)`：ACTIVE="active"、ARCHIVED="archived"〔裁决 Q10〕。

### 3.2 git_repositories — 本地仓库登记（共享 Registry）〔设计通过，按 R2 补充〕

| 字段 | 类型 | 规则 |
|---|---|---|
| id | UUID | PK，Python uuid4 默认 |
| name | VARCHAR(200) | NOT NULL；展示名；登记时可提供，未提供取目录 basename〔裁决 Q8〕 |
| path_normalized | TEXT | NOT NULL，UNIQUE；**Repository Identity = path_normalized**〔裁决冻结，工程细节 4〕；服务端计算，见下 |
| availability_status | VARCHAR(20) | NOT NULL；应用层默认 'available'；CHECK IN ('available','unavailable')；语义见下〔裁决 Q3〕 |
| created_at | TIMESTAMPTZ | NOT NULL，Python UTC 默认 |
| updated_at | TIMESTAMPTZ | NOT NULL，onupdate 刷新 |

约束与索引：
- `uq_git_repositories_path_normalized` UNIQUE (path_normalized) — 同一规范化位置全库仅一条登记，供多 Project 共享。
- `ck_git_repositories_availability_status` CHECK。
- `ix_git_repositories_created_id` (created_at DESC, id)。

路径身份规则〔裁决冻结，工程细节 4〕：
- 路径由**服务端**计算（canonical/real path 解析 + §4 边界校验）；**不接受客户端直接提交已规范化的 path_normalized**。
- 不做额外 trim、大小写转换或 Unicode 归一化。
- 本地仓库迁移到新路径：原记录保留并按实际可用性标记；新路径作为**新的登记记录**；**不自动合并**两个 Repository。

availability_status 语义〔裁决 Q3，特别规定〕：
- `available` **仅代表本地路径存在且可访问，不代表已验证为有效 Git 仓库**。
- 首次登记必须要求路径存在且为目录（T1 路径校验，§4.2）；登记后路径消失，才通过后续检查标记 `unavailable`。
- 普通目录可通过 T1 路径校验；T2 导入时若识别为非 Git Repository，必须返回**明确的 Git 验证错误**，不得错误标记为文件系统不可用。

API 与删除策略〔裁决 Q8〕：
- T1 仅开放：Repository 登记、Repository 查询、Project↔Repository 关联/解除关联。
- **T1 不提供公开修改 name 或 availability_status 的 PATCH 接口**。
- availability_status 保留**内部状态更新原语**（Repository 层），供 T2 使用。
- 无物理 DELETE；解除 Project 关联绝不删除本表记录〔冻结〕。

### 3.3 project_repositories — Project↔Repository 多对多关联〔设计通过〕

| 字段 | 类型 | 规则 |
|---|---|---|
| id | UUID | PK，Python uuid4 默认 |
| project_id | UUID | NOT NULL，FK projects.id ON DELETE RESTRICT |
| repository_id | UUID | NOT NULL，FK git_repositories.id ON DELETE RESTRICT |
| created_at | TIMESTAMPTZ | NOT NULL（关联建立时间；关联行不可变，无 updated_at） |

约束与索引：
- `uq_project_repositories_project_repository` UNIQUE (project_id, repository_id)〔冻结〕；并发重复由该约束兜底。
- `ix_project_repositories_repository` (repository_id) — 反向共享查询。
- FK 均 RESTRICT〔冻结〕。

关联/解除语义〔裁决 Q4/Q5，工程细节 5〕：
- **link 前置条件（同时满足）**：Project 存在；Repository 存在；Project 为 active；不存在重复关联。
- link 幂等：已存在相同关联时返回既有行；**并发唯一冲突时返回已有关联记录**（捕获唯一违规后读取返回，§7.2）。
- **unlink = 物理删除关联行本身**〔裁决 Q4〕；绝不删除 projects、git_repositories 及未来的 git_snapshots / engineering_evidence / project_audits / project_contributions。关联记录不承担审计历史职责。
- 解除后重新关联：创建**新的关联记录**（新 id/created_at）。
- Archived Project 不允许 link/unlink〔裁决 Q5，§5〕。
- link/unlink **不改变 Project 元数据版本**（不触碰 projects.updated_at，§7.1）。

## 4. Workspace Path 安全契约〔裁决 Q6/Q3，七项细节之 Workspace Path 安全契约〕

### 4.1 P2_WORKSPACE_ROOT 部署配置
- 新增部署配置项 `P2_WORKSPACE_ROOT`；**不修改 P1 已有配置字段的语义**（P1 Settings 字段不动，以新增字段方式扩展）。
- 配置必须是有效的绝对目录；启动或使用仓库登记功能时进行安全解析。
- 配置缺失、无效或无法安全解析：**失败关闭**（登记/发现功能不可用）。
- **不能通过 API 参数改变允许访问的根目录**。
- 路径边界必须使用**真正的路径组件比较**，禁止字符串前缀比较。反例：`/workspace/project-a` 与 `/workspace-evil/project-b` —— 后者不得因前缀相似而被判定位于前者之内。

### 4.2 T1 / T2 职责边界〔裁决 Q3〕
P2-T1 负责（纯路径/文件系统元数据级，不读 Git 对象）：
1. 路径是否存在；2. 是否为目录；3. 是否可安全解析 canonical path；4. 是否位于固定工作区根目录内（组件级）；5. 是否存在符号链接逃逸；6. 是否可安全登记元数据。

P2-T1 不负责（全部属 T2）：
检查 .git；检查 gitdir/common-dir；解析 Commit SHA；读取 Git Tree；读取 Git Blob；验证 Git 对象完整性。

- **T2 每次实际访问仓库时仍须重新验证路径**；T1 登记时的检查不构成永久安全保证。
- 三条边界原则之首在此落地：路径存在 ≠ Git 仓库有效（§3.2 availability 语义）。

## 5. Archived 只读规则〔裁决 Q5，七项细节之 Archived 只读规则〕

状态机：
- active → archived：允许（显式归档）。
- archived → active：允许**显式重新激活**。
- 归档与重新激活**必须刷新 updated_at**（经元数据 PATCH 通道，携带 expected_updated_at）。

Archived 状态下：
- 不允许修改项目元数据（唯一例外：显式重新激活本身）。
- 不允许新增 Repository 关联。
- 不允许解除 Repository 关联。
- 读取操作不受限制。
- 如需解除关联：**先重新激活，再执行 unlink**。

目的：避免归档项目的组成关系被意外修改。历史全量保留，无物理删除。

## 6. Idempotency 扩展契约〔裁决 Q9，七项细节之 Idempotency 扩展方式〕

**不建立第二套 P2 Idempotency 系统。** 继续复用 P1 已有：idempotency_records 表、Idempotency Repository、Request Hash、Operation Normalization、唯一约束与并发冲突处理。

在现有固定 operation 白名单中**仅追加**以下 P2 操作常量〔裁决命名，逐字采用〕：

| Operation | Resource ID |
|---|---|
| projects:create | None |
| projects:update | project_id |
| projects:link_repository | project_id |
| projects:unlink_repository | project_id |
| repositories:register | None |

- **资源 ID 单独传递，不拼入 operation 字符串**（调用方传 operation 常量 + resource_id 两个参数，不自行拼接）。
- 不变量：不改变 P1 原有 operation；不改变 P1 资源作用域规则；不修改 P1 幂等记录表结构；不改变 Request Hash 规则；P1 原有测试全部保留；新增 P2 operation 专项测试。
- 定性：**P1 共享基础设施的增量扩展，不是重新设计 P1**。

〔澄清，随最终契约确认复核〕P1 现行代码事实（app/repositories/idempotency.py）：`normalize_operation(operation, resource_id)` 对 scoped 操作在**存储键**上按既有规则生成 `<operation>:{resource_id}` 后缀，resource_id 同时单独传入并存于记录列。本契约按审查要求执行"调用方接口层 operation 常量与 resource_id 分离、不预拼接"，并**原样保留 P1 既有规范化/作用域/哈希规则**（含存储键后缀），以满足"不改变 P1 资源作用域规则"。若审查意图为 P2 存储键亦不含资源后缀，则与"不改变 P1 规则"存在冲突，请在最终契约确认时明示；R2 默认沿用 P1 现行规范化。

实施触点说明：白名单扩展（追加常量 + normalize_operation 对新增 collection-level/scoped 操作的识别）是契约批准后实施阶段**唯一获准的 P1 代码增量触点是 idempotency.py 的追加式扩展**；本轮 R2 修订不触碰任何 P1 文件。

## 7. 并发语义〔裁决，工程细节 3/5〕

### 7.1 Project 元数据乐观并发
- projects.updated_at 为 Project 元数据乐观并发版本。
- Project metadata PATCH **必须携带 expected_updated_at**；不匹配抛 **VersionConflictError**（复用 P1 领域异常，Service 映射 409）。
- **Repository link/unlink 不改变 Project 元数据版本**：关联操作不得触碰 projects.updated_at，不得意外触发 Project 元数据版本冲突。
- 归档与重新激活必须刷新 updated_at（§5）。

### 7.2 并发关联/登记写入安全
- link 必须同时满足 §3.3 四项前置条件；并发唯一冲突时返回已有关联记录。
- 并发重复仓库登记由 uq_git_repositories_path_normalized 兜底，冲突后读取返回既有记录。
- 〔实现约束，P1 已验证教训〕**session.add() 与 flush() 必须处于正确的 nested transaction（begin_nested/SAVEPOINT）范围内**，避免 autoflush 使 INSERT 落在保存点之外、唯一冲突导致外层 Session 失活（PendingRollbackError）。
- 〔实现约束〕必须提供**两个独立 Session** 的 PostgreSQL 并发测试（并发重复关联、并发重复登记）。

## 8. Migration 与数据库安全〔裁决 Q7 + 审查报告 §五〕

迁移链（0001/0002 绝不修改）：
```
0001_baseline.py → 0002_jd_intelligence.py → 0003_p2_project_foundation.py
```
- 0003 仅创建：projects、git_repositories、project_repositories（创建序 projects → git_repositories → project_repositories；downgrade 逆序 drop）。
- 禁止修改：0001_baseline.py、0002_jd_intelligence.py、P1 七张业务表、P1 已有字段及语义。

数据库目标〔裁决 Q7〕：
- P2-T1 Migration 使用 **workbench_test**（已有 P1 0001/0002 完整迁移链与冻结守卫，可直接验证 P1/P2 Schema 兼容，无需第二套测试库配置）。
- 必须在**与实际迁移相同的连接**上执行 `SELECT current_database()`，结果必须为 `workbench_test`；不匹配立即停止。
- **严禁连接或迁移 workbench 开发库**；**不得使用 T1.6b 开发库专用入口执行 P2 Migration**。
- 沿用 env.py 统一在线守卫 + 连接注入；默认路径目标不变。

Migration 完成后必须验证（全部仅在 workbench_test 执行）：
1. ORM 与数据库 Schema 对照（compare_metadata + pg_catalog 内省）。
2. 三张新表字段、类型、可空性。
3. CHECK、UNIQUE、FK 存在性与定义。
4. 全部索引。
5. FK RESTRICT 实际行为。
6. 并发重复登记。
7. 并发重复关联。
8. Migration upgrade 重复执行（repeatability）。
9. Migration downgrade / upgrade 往返。
10. P0/P1 回归测试。
11. 测试 fixture 绝不清空开发库；集成测试仅测试库。

## 9. 实现约束清单（契约批准后实施阶段执行）

1. 三表 ORM/枚举/strict schemas 按 §3 逐字段实现；默认值全部应用层（§2）。
2. projects 主索引 ix_projects_created_id；status 复合索引不在 0003 创建（§3.1）。
3. T1 登记仅执行 §4.2 六项路径校验；不读取任何 Git 对象；不实现 /repositories/discover、Snapshot、Evidence、Audit（T2–T5）。
4. Archived 只读规则在 Service 层强制（§5）；link/unlink 不触碰 projects.updated_at（§7.1）。
5. 幂等按 §6 追加式扩展；P1 测试全保留 + P2 operation 专项测试。
6. begin_nested 封装约束冲突（§7.2）；两个独立 Session 并发测试。
7. 0003 手写增量迁移；同连接 current_database() 断言；§8 验证矩阵全项执行。
8. 测试覆盖（PO 授权 §8）：Project CRUD、多 Project、多 Repository、Shared Repository、重复关联、解除关联、Repository 历史保留、Project 隔离、非法关联、并发唯一约束、Migration repeatability、P0/P1 regression；全部提供真实命令与结果。
9. 技术栈沿用 FastAPI / SQLAlchemy 2.0 / Pydantic v2 strict / PostgreSQL 17 / Alembic / strict typing / Ruff / Mypy / Pytest；不升级依赖；不引入 Redis/Celery/RAG/向量库/真实 LLM。
10. Git 纪律：不 commit/push/reset/clean/stash/rebase；P2 文档与代码保持未提交，等待审查与独立 Commit 授权。

## 10. R1 → R2 变更清单

| 项 | R1 | R2 |
|---|---|---|
| Q1–Q10 | 开放问题待裁决 | 全部裁决写入正式契约（§1） |
| projects 主索引 | ix_projects_status_created_id | **ix_projects_created_id**；status 复合索引延后（§3.1） |
| availability 语义 | 未细化 | available 仅代表路径存在可访问，非 Git 有效性；首次登记须路径存在且为目录；T2 非 Git 返回 Git 验证错误而非 unavailable（§3.2） |
| 路径身份 | 提案 | **冻结 Identity=path_normalized**；服务端计算、拒收客户端预规范化值、不 trim/大小写/归一化；迁址不合并（§3.2） |
| Archived 规则 | 提案拒绝写入 | 正式状态机：显式归档/重新激活、归档只读、先激活再 unlink（§5） |
| 幂等命名 | projects.update:{id} 等拼接提案 | 审查命名常量 + resource_id 单独传递；P1 机制原样复用（§6，含澄清） |
| 默认值 | 沿用 P1 约定 | 明确全部应用层默认，禁混用 server_default（§2） |
| 乐观并发 | 沿用 P1 模式 | 明确 link/unlink 不改元数据版本、归档/激活刷新 updated_at（§7.1） |
| 并发安全 | 唯一约束兜底 | 增加 begin_nested/autoflush 实现约束 + 双 Session 并发测试（§7.2） |
| Workspace 配置 | 待决 Q6 | P2_WORKSPACE_ROOT 完整安全契约 + 组件级比较 + T2 重验证（§4） |
| 迁移验证 | 对照+守卫 | 扩展为 §8 十一项验证矩阵（含 downgrade/upgrade 往返、FK RESTRICT 行为、并发登记/关联） |
| Repository PATCH | 待决 Q8 | T1 不开放公开 PATCH；保留内部 availability 原语（§3.2） |

## 11. 不在本契约内 / 当前仍然禁止

- git_snapshots / git_snapshot_files / engineering_evidence / project_audits / project_contributions / audit_evidence_links（T3–T5 另行提案）。
- Git Tree 遍历、Commit Snapshot、文件内容读取、/repositories/discover（T2/T3）。
- 任何 P1 表结构/语义变更；任何级联删除；真实 LLM/远端连接。
- **当前禁止（最终契约确认前）**：创建 ORM；创建 0003 Migration；创建 Service/API 业务代码；执行 Alembic；连接 workbench；Git Commit/Push；进入 P2-T2。

**状态：R2 修订完成，Q1–Q10 裁决与七项工程细节全部落实，提交 ChatGPT 最终契约审查。通过并经 PO 确认后，方开始 P2-T1 ORM、Migration、Repository、Service、API 连续实施。**
