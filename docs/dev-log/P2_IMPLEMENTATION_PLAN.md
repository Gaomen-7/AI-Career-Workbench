# AI Career Workbench V3.0

# P2 实施计划 V1.0

-   对应功能：F04 --- Engineering Practice Dossier
-   设计基线：P2_DESIGN.md V1.0
-   计划状态：Proposed / 待 PO 接受
-   编码状态：未授权
-   计划原则：按任务顺序推进；允许连续实施已授权范围；最终集中审查；安全边界失败立即停止。

> 本计划是实施规划，不表示任何 P2 任务已经开始或完成。所有阶段仍需
> Product Owner 对设计基线和编码范围作出明确授权。

------------------------------------------------------------------------

## 0. 授权与执行纪律

### 0.1 前置条件

开始任何 P2 编码前必须满足：

1.  PO 接受 P2_DESIGN V1.0。
2.  ADR-P2-001..008 获得 Accepted。
3.  DATABASE_SCHEMA P2 变更提案获批。
4.  API Contract P2 变更提案获批。
5.  P2_T1 实施任务范围获批。
6.  P1 最终工程审查及 T1.6b 交接状态已记录。
7.  Coding Agent 完成仓库基线核验，确认实际 HEAD、工作区和数据库状态。

### 0.2 禁止事项

未经单独授权： - 不执行任何 P2 业务代码。 - 不创建 P2 ORM 或
Migration。 - 不修改 P1 七表模型。 - 不执行仓库代码。 - 不连接远端 Git
服务。 - 不接入真实 LLM。 - 不 Git Commit / Push。 - 不自动进入 P3。

### 0.3 任务报告

每个阶段记录： - 实际修改文件。 - 设计/ADR 对应关系。 -
真实命令、退出码和测试结果。 - Git Diff 与工作区状态。 -
数据库目标和迁移结果（若适用）。 - 安全风险、未完成事项。 -
未执行项目明确标记 NOT RUN。

------------------------------------------------------------------------

## 1. 阶段总览

  ------------------------------------------------------------------------------------------------------
  阶段              名称              主要交付                                退出条件
  ----------------- ----------------- --------------------------------------- --------------------------
  P2-T0             Design Freeze     设计、ADR、Schema/API 修订、威胁模型    PO 接受完整设计基线

  P2-T1             Project           Project CRUD、Repository                多 Project/Repository
                    Foundation        Registry、共享关联                      模型与 API 测试通过

  P2-T2             Secure Local Git  固定根目录、只读 Git Adapter、Commit    安全测试通过，未修改仓库
                    Import            校验                                    

  P2-T3             Metadata Snapshot Commit/Tree/File metadata、Snapshot     Snapshot 稳定、metadata
                                      幂等                                    drift 为零

  P2-T4             Evidence Registry Evidence 类型、来源、定位和验证状态     来源追溯及跨 Project
                                                                              隔离通过

  P2-T5             Audit &           Fixture                                 Audit 确定性和版本历史通过
                    Contribution      Audit、不可变版本、人工确认、贡献声明   

  P2-T6             Dossier UI &      Workspace UI、端到端流程、发布门        F04 完整验收通过
                    Acceptance                                                
  ------------------------------------------------------------------------------------------------------

P2-T0 是设计冻结阶段，不包含业务编码。

------------------------------------------------------------------------

## 2. P2-T0 --- Design Freeze

### 目标

形成经 PO 批准的完整设计契约。

### 交付

-   `docs/p2/P2_DESIGN.md`
-   `docs/adr/ADR-P2-001..008`
-   `docs/DATABASE_SCHEMA_P2_PROPOSAL.md`
-   `docs/API_CONTRACT_P2_PROPOSAL.md`
-   `docs/P2_SECURITY_THREAT_MODEL.md`
-   `docs/dev-log/P2_IMPLEMENTATION_PLAN.md`
-   `docs/dev-log/P2_LOG.md`

### 必须解决

-   固定工作区根目录部署配置及失效策略。
-   Git 读取适配器及依赖选择。
-   Git Tree 路径字节与非 UTF-8 路径表示。
-   Snapshot 元数据 schema。
-   10 MiB 单文件读取策略。
-   Repository 共享与 Project 隔离。
-   Evidence 来源/验证状态模型。
-   Audit 状态机、版本和并发控制。
-   Fixture Provider 输入输出 Schema。
-   P2 Migration 的数据库目标保护。
-   P1 兼容性与回归要求。

### 退出条件

PO 接受设计文件和 ADR。未接受前不得进入 P2-T1。

------------------------------------------------------------------------

## 3. P2-T1 --- Project Foundation

### 目标

建立多 Project 和共享 Repository 的基础领域模型。

### 主要工作

-   Project Domain Enums / Schemas / ORM。
-   Project Repository association model。
-   Repository Registry metadata model。
-   Project CRUD Repository。
-   Repository Registry Repository。
-   Project Service/API。
-   Project/Repository ownership validation。
-   幂等及并发约束。

### 不包含

-   Git 对象读取。
-   Snapshot 导入。
-   Evidence Audit。
-   真实 LLM。

### 测试

-   多 Project CRUD。
-   一个 Project 多 Repository。
-   一个 Repository 多 Project。
-   重复关联幂等。
-   解除关联不删除 Repository。
-   跨 Project 数据隔离。
-   并发关联与唯一约束。

### 退出条件

Project 与 Repository 关联行为符合 ADR-P2-008；P1 全量回归通过。

------------------------------------------------------------------------

## 4. P2-T2 --- Secure Local Git Import

### 目标

在固定工作区根目录内安全、只读地识别 Git Repository 并解析指定 Commit。

### 主要工作

-   固定工作区配置与启动检查。
-   Canonical path / path-component boundary validator。
-   Symlink escape rejection。
-   Git worktree gitdir/common-dir boundary check。
-   受控 Git Read Adapter。
-   完整 Commit SHA 校验。
-   Commit/Tree/Parent metadata 读取。
-   Git 配置隔离与命令 allowlist。
-   超时、输出、对象数量限制。
-   仓库不可用与对象损坏错误分类。

### 安全不变量

-   只读。
-   无 shell 拼接。
-   不执行 hooks/filter/textconv/external diff/fsmonitor。
-   不初始化 submodule。
-   不下载 LFS。
-   不执行仓库脚本。
-   不允许根目录覆盖。
-   无法确认安全边界时失败关闭。

### 测试

必须使用测试临时仓库，不使用用户真实开发仓库作为破坏性测试对象。验证合法仓库、非
Git 目录、路径穿越、symlink、worktree 外部 gitdir、恶意配置、非法
Commit、超时和超限。

### 退出条件

所有安全阻断测试通过；确认导入前后 Git refs/index/working tree/object
database 未被修改。

------------------------------------------------------------------------

## 5. P2-T3 --- Metadata Snapshot

### 目标

为指定 Commit 建立稳定、可复用的 Metadata Snapshot。

### 主要工作

-   Snapshot ORM / Migration。
-   Snapshot Repository。
-   Commit/Tree metadata persistence。
-   Git Tree recursive metadata indexing。
-   File mode/object type/object SHA/size。
-   symlink/gitlink 标记。
-   非 UTF-8 路径可逆表示。
-   Snapshot status/integrity status。
-   `(repository_id, commit_sha)` 唯一和并发复用。
-   Snapshot File 分页查询。

### 文件大小策略

-   所有 Tree 条目可记录元数据。
-   单文件内容读取上限 10 MiB。
-   超限文件不读取内容。
-   不持久化完整 Blob。
-   总条目数、元数据量和处理时长另设配置上限。

### 测试

-   同 Commit 重复导入。
-   HEAD 前进后旧 Snapshot 不变。
-   Tree 多层目录。
-   symlink/gitlink 不跟随/不初始化。
-   大文件元数据保留。
-   Snapshot 原子写入。
-   仓库丢失后历史保留并标记 unavailable。

### 退出条件

Snapshot 与指定 Commit 一致、可复用、不可静默变化；ORM/Migration
metadata diff 为零。

------------------------------------------------------------------------

## 6. P2-T4 --- Evidence Registry

### 目标

建立统一、可追溯的工程证据管理。

### 主要工作

-   Evidence ORM / Migration。
-   Evidence Type / Source Type / Verification Status。
-   Evidence Repository。
-   Evidence Service/API。
-   Git Snapshot/Commit/File locator。
-   User upload/report reference。
-   Agent report import。
-   System verification record。
-   Evidence hash（仅对实际持久化材料）。
-   Project ownership enforcement。

### 核心规则

-   agent_reported 不等于 system_verified。
-   user_declared 不自动成为 system_verified。
-   Evidence Type 和 Source Type 独立。
-   Evidence 跨 Project 引用必须拒绝。
-   历史来源失效保留记录并标 stale/unavailable。

### 测试

-   五种 Source Type。
-   多种 Evidence Type。
-   Evidence locator。
-   Hash 完整性。
-   跨 Project 引用拒绝。
-   Agent report 不自动升级。
-   用户声明不自动升级。
-   上传文件大小和类型限制。

### 退出条件

所有 Evidence 可追溯到来源；来源等级不被混淆；项目隔离测试通过。

------------------------------------------------------------------------

## 7. P2-T5 --- Audit & Contribution

### 目标

建立确定性 Audit 草稿、用户确认和贡献声明版本历史。

### 主要工作

-   Audit ORM / Migration。
-   Audit State Transition Table。
-   Fixture/Rule Provider。
-   Audit input manifest/fingerprint。
-   Audit structured output schema。
-   Audit-Evidence links。
-   Audit version allocation。
-   Confirm/revise/supersede primitives。
-   Contribution Declaration model/repository/service。
-   用户确认与审计版本不可变策略。

### Fixture Provider 约束

-   无网络。
-   无真实 LLM。
-   确定性。
-   Provider/template version 固定。
-   证据不足时返回缺失信息。
-   不生成虚假指标。
-   不将 Fixture 示例标记为真实用户事实。

### Audit 流程

`draft → generating → review_required → confirmed`

失败进入
`failed`；重新生成创建新版本；确认版本不可覆盖。最终状态转换须按
P2_DESIGN 和 T0 批准结果实现。

### Contribution

记录用户声明及关联 Evidence。不得根据 Git Author、Commit
数量或行数自动计算贡献百分比。

### 测试

-   相同输入 Fixture 输出确定性。
-   Evidence manifest fingerprint。
-   无证据结论标记。
-   Audit 版本不可变。
-   用户确认产生可追溯记录。
-   Contribution 声明与 Evidence 分离。
-   并发 Audit version 分配。
-   跨 Project 证据链接拒绝。

### 退出条件

Audit 可审阅、修订、确认；历史不可覆盖；Contribution 归属语义正确。

------------------------------------------------------------------------

## 8. P2-T6 --- Dossier UI & Acceptance

### 目标

完成 F04 用户可用闭环。

### UI 页面

-   Project List / Detail。
-   Repository Management。
-   Commit Import。
-   Snapshot Detail / File Metadata。
-   Evidence Registry。
-   Project Audit Review。
-   Contribution Declaration。
-   Engineering Practice Dossier。

### UI 要求

-   显示 Commit SHA 和 Snapshot 时间。
-   区分 Git 元数据、Agent 报告、用户声明和系统验证。
-   显示 Audit Provider 为 Fixture/Rule。
-   未确认 Audit 不得显示为最终确认档案。
-   大文件内容不展示或读取。
-   不提供执行仓库代码的按钮。

### 端到端验收

1.  创建多个 Project。
2.  一个 Project 关联多个 Repository。
3.  一个 Repository 关联多个 Project。
4.  导入指定 Commit。
5.  建立 Snapshot。
6.  记录 Evidence。
7.  生成 Fixture Audit。
8.  用户修改并确认。
9.  创建 Contribution Declaration。
10. 查看完整 Dossier。
11. 更新 Git HEAD 后旧 Snapshot 保持不变。
12. 删除/解除关联不破坏共享历史。

### 退出条件

F04 端到端通过；安全测试通过；P0/P1 回归通过；README
配置和限制更新；无阻断缺陷。

------------------------------------------------------------------------

## 9. 数据库 Migration 与测试安全

-   P2 Migration 必须增量创建，禁止修改已应用的 P0/P1 migration。
-   开发数据库迁移必须有独立授权。
-   P2 Migration 测试使用独立测试数据库。
-   实际执行迁移的同一连接必须执行 `SELECT current_database()`
    并断言目标测试库名称。
-   默认迁移入口失败关闭。
-   不允许用另一个连接预检查代替同连接保护。
-   不允许测试 fixture 清空开发数据库。
-   不允许 downgrade 开发数据库。
-   每次 Migration 后执行 ORM metadata/schema introspection。
-   P1 七表和既有测试必须保持兼容。

------------------------------------------------------------------------

## 10. 全局质量门

每个阶段按适用范围执行：

-   ruff
-   mypy strict
-   pytest unit
-   PostgreSQL integration
-   migration repeatability
-   schema introspection
-   Git read-only integrity tests
-   security tests
-   frontend lint/typecheck/build（UI 阶段）
-   P0/P1 regression

测试报告必须提供真实命令、退出码、通过/失败/跳过数量。未执行必须标 NOT
RUN。CI 中 PostgreSQL 不可用不得静默跳过。

------------------------------------------------------------------------

## 11. 建议交付顺序与审查方式

允许 Coding Agent
连续实施已明确授权的任务，减少不必要的逐文件等待。以下情况必须立即停止相关工作并报告：

-   设计文件之间存在冲突。
-   固定工作区边界无法证明。
-   任何路径或 Git 操作可能越界/写入。
-   需要修改 P1 冻结模型。
-   需要新增依赖或改变技术栈。
-   需要真实 LLM 或外部网络。
-   数据库目标守卫失败。
-   需要执行导入仓库代码。

每个阶段仍须记录实际 Diff 和测试证据。ChatGPT 进行架构审查；Product
Owner 负责阶段验收和下一阶段授权。

------------------------------------------------------------------------

## 12. 当前授权状态

  项目                       状态
  -------------------------- ------------
  P2 Design Freeze V1.0      待 PO 接受
  ADR-P2-001..008            Proposed
  P2 Implementation Plan     待 PO 接受
  P2-T1 Project Foundation   未授权
  P2-T2 Git Import           未授权
  P2-T3 Snapshot             未授权
  P2-T4 Evidence             未授权
  P2-T5 Audit                未授权
  P2-T6 UI/Acceptance        未授权
  Git Commit / Push          未授权

**最终原则：设计冻结不等于编码授权。只有 Product Owner
明确批准后，Coding Agent 才能开始 P2 工程实施。**
