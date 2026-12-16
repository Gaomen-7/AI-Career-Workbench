# AI Career Workbench V3.0

# P2 --- Git Intelligence & Engineering Evidence

## 正式设计冻结基线 V1.0

-   文档版本：1.0
-   阶段：P2
-   全局功能：F04 --- 开发档案（Engineering Practice Dossier）
-   设计状态：提交 Product Owner 正式批准
-   编码状态：未授权
-   基线输入：PRD.md、SYSTEM_ARCHITECTURE.md、DEVELOPMENT_ROADMAP.md、P1_DESIGN.md
-   PO 决策：Local / Metadata Only / Hybrid / Never Execute /
    Multi-project
-   关联决策：ADR-P2-001 至 ADR-P2-008

> 本文件是 P2 设计冻结候选基线。除明确标记为"PO
> 已决定"的内容外，其他细节为架构提案，须经 Product Owner
> 接受后成为正式冻结契约。本文件不代表 P2
> 代码已经实现，也不构成编码授权。

------------------------------------------------------------------------

## 0. 决策摘要

### 0.1 Product Owner 已明确决定并纳入本版本

  ------------------------------------------------------------------------------------------------------
  决策维度                已批准选择              冻结含义
  ----------------------- ----------------------- ------------------------------------------------------
  仓库来源                Local                   仅导入本机固定工作区根目录内的本地 Git
                                                  仓库；不连接远端 GitHub

  Snapshot                Metadata                持久化 Commit、Tree、文件路径及 Git
                                                  对象元数据；不持久化完整仓库文件内容

  Project Audit           Hybrid                  系统收集证据，Audit Provider
                                                  提供确定性整理结果，用户审阅、修订并确认

  代码执行                Never                   永远不执行导入仓库中的代码、脚本、测试、构建、安装或
                                                  Hook

  项目数量                Multi                   支持多个 Project；一个 Project 可关联多个
                                                  Repository；一个 Repository 可被多个 Project 共享
  ------------------------------------------------------------------------------------------------------

### 0.2 Provider 决策的精确定义

PO 已选择 `fixture` 作为 P2 Audit Provider。

因此 P2 V1.0 的 Audit 不调用真实生成式 LLM。首版采用确定性 Fixture/Rule
Provider，结合已收集证据生成结构化审计草稿，用户负责确认。

"Hybrid"在本版本中表示"系统证据收集与确定性辅助整理 +
人工审阅确认"，不表示真实 LLM 已接入。真实 LLM
Provider、外部网络调用及付费 API 均不在本版本范围内，须另行决策和授权。

### 0.3 核心原则

1.  只读导入，不修改用户 Git 仓库。
2.  Snapshot 必须绑定不可变的完整 Commit SHA。
3.  Snapshot 只持久化元数据，不保存完整 Blob 内容。
4.  用户可选取符合大小和类型限制的文件进行短暂只读检查；内容不得作为
    Snapshot Blob 持久化。
5.  不执行仓库代码或仓库提供的任何命令。
6.  Git 元数据、用户上传材料、Agent
    报告、用户声明和系统验证结果必须区分来源。
7.  Git Author/Committer 不等于实际个人贡献者。
8.  Audit 报告按版本追加，不覆盖历史确认版本。
9.  AI/规则结论必须能关联证据；无证据内容不得标为已验证事实。
10. P2 不修改 P1 已冻结的七张核心业务表及其语义。

------------------------------------------------------------------------

## 1. 产品目标与范围

### 1.1 产品目标

P2 实现 F04 --- 开发档案。将个人工程实践中的项目、仓库、指定
Commit、设计决策、测试记录、问题及贡献声明组织成可追溯的 Engineering
Practice Dossier。

PRD 的 F04 原始目标是：导入仓库指定
Commit，记录设计、测试、问题与贡献声明。本设计在该目标内细化本地只读导入、元数据快照、证据来源和审计确认流程，不重新定义
F04 的全局含义。

### 1.2 包含范围

-   多 Project 管理。
-   每个 Project 关联一个或多个本地 Git Repository。
-   Repository 可被多个 Project 共享。
-   固定工作区根目录下的本地仓库识别。
-   指定 Commit SHA 的只读导入。
-   Metadata-only Git Snapshot。
-   文件清单、路径、模式、Blob SHA、对象类型和文件大小元数据。
-   工程证据登记及来源追溯。
-   设计、测试、问题、决策、Review 和贡献声明记录。
-   Fixture/Rule Audit 草稿生成。
-   用户审阅、修订、确认。
-   不可变 Audit 版本历史。
-   Dossier 汇总与只读查看。
-   路径穿越、符号链接逃逸、恶意 Git 配置和敏感文件风险防护。

### 1.3 明确排除

-   Git Commit、Push、Pull、Fetch、Merge、Checkout、Reset、Rebase、Clean
    等写操作。
-   远端 GitHub/GitLab 连接。
-   仓库代码执行、测试、构建、安装、部署。
-   Git Hooks、Submodule 初始化、LFS 下载。
-   自动修复或改写仓库。
-   真实 LLM、外部模型 API、付费调用。
-   自动认定个人贡献或技能掌握程度。
-   简历生成（F05）、能力诊断（F02）、专项项目规划（F03）。
-   RAG、向量数据库、多 Agent、LangGraph。
-   多用户、认证和租户隔离。
-   完整 Blob/仓库内容备份。
-   P2 之外的自动持续监控仓库变化。

### 1.4 MVP 用户流程

1.  用户创建 Project，填写名称、目标、描述和技术栈。
2.  用户从固定工作区根目录选择已有本地 Git Repository。
3.  用户将 Repository 关联到一个或多个 Project。
4.  用户指定完整 Commit SHA。
5.  系统校验仓库路径、Git 对象和 Commit，建立 Metadata Snapshot。
6.  系统登记证据：Git 元数据、用户上传材料、Agent
    报告、用户声明、系统验证结果。
7.  Fixture/Rule Provider 根据结构化证据生成 Audit 草稿。
8.  用户审阅、编辑、确认或拒绝。
9.  每次重新生成或确认形成独立 Audit 版本。
10. Dossier 汇总项目、Repository、Snapshot、Evidence、Audit 和
    Contribution。

------------------------------------------------------------------------

## 2. 领域模型与术语

### 2.1 Project

用户管理的工程项目档案容器。Project 不等同于 Git Repository。一个
Project 可关联多个 Repository。

### 2.2 Repository

位于固定本地工作区根目录中的 Git 仓库。Repository
身份由系统规范化后的本地仓库位置及仓库识别信息确定。Repository
记录不拥有或控制其底层 Git 仓库。

### 2.3 Snapshot

指定 Repository 的指定 Commit 的元数据快照。Snapshot 的唯一身份为
`(repository_id, commit_sha)`。Snapshot 不随 HEAD 变化而改变。

### 2.4 Snapshot File

Git Tree 中的文件/目录/符号链接等条目元数据。记录相对路径、mode、object
type、object SHA、文件大小（可得时）及是否为 Git symlink。不得跟随
symlink 读取目标内容。

### 2.5 Evidence

支持项目事实或 Audit 结论的来源记录。Evidence
必须记录来源类别、定位信息、关联
Project/Repository/Snapshot（如适用）和验证状态。

### 2.6 Audit

针对某 Project
的某个明确证据集合生成的审计草稿及其后续用户确认版本。Audit 绑定输入
Evidence 集合版本和 Provider 版本。

### 2.7 Contribution Declaration

用户关于其个人职责、工作内容、决策、实现、Review 和 AI
辅助情况的声明。声明是用户提供的信息，不自动等于系统验证事实。

### 2.8 Dossier

Project、Repository、Snapshot、Evidence、Audit 和 Contribution
的可追溯汇总视图。

------------------------------------------------------------------------

## 3. 核心产品规则

### BR-P2-001 --- 固定工作区边界

系统只允许访问由部署配置指定的固定工作区根目录。普通用户请求不得覆盖、扩展或临时指定根目录。根目录配置缺失或不可安全解析时，Git
Import 功能不可用并失败关闭。

### BR-P2-002 --- 只读仓库

导入过程不得改变 Git
refs、index、工作区文件、配置、hooks、对象库或远端状态。不得执行仓库脚本、测试、构建、安装、Hook
或部署命令。

### BR-P2-003 --- Commit 精确绑定

Snapshot 必须绑定完整 Commit SHA。不得将 branch、tag、HEAD 或短 SHA
作为最终 Snapshot 身份。branch/tag
可作为用户选择时的解析提示，但解析后必须固定为完整 Commit SHA。

### BR-P2-004 --- Metadata-only Snapshot

Snapshot 持久化 Git 元数据，不持久化完整 Blob 内容。Snapshot File 记录
Git Tree
元数据。文件内容只允许在用户明确选择且满足安全限制时短暂读取，用于证据提取或
Audit 输入；处理后不作为仓库 Blob 快照持久化。

### BR-P2-005 --- 文件大小上限

单文件内容读取/检查上限为 10 MiB（10 × 1024 × 1024
bytes）。超过上限的文件仍可保留路径、mode、object SHA
和可得的大小元数据，但不得读取其内容或纳入内容型证据提取。10 MiB
是单文件限制，不代表整个仓库总大小限制；仓库条目数、总元数据量和处理时间另设可配置上限。

### BR-P2-006 --- 多项目、多仓库

一个 Project 可以关联多个 Repository；同一个 Repository 可以被多个
Project 关联。Repository+Commit 的 Snapshot 可共享复用；Project 的
Evidence、Audit 和 Contribution 必须按 Project 隔离。

### BR-P2-007 --- Evidence 来源区分

至少支持以下来源类别：

-   `git_metadata`：系统从指定 Commit 读取的 Git 元数据。
-   `user_uploaded`：用户上传或明确导入的文件/报告。
-   `user_declared`：用户填写的描述或贡献声明。
-   `agent_reported`：Coding Agent 提交的执行报告。
-   `system_verified`：Workbench 自己执行并验证的结果。

`agent_reported` 不等于 `system_verified`。系统不得仅凭 Agent
报告内容将其升级为系统验证结果。

### BR-P2-008 --- 贡献归属

Git Author、Committer、文件变更和 Commit
数量不能单独证明用户本人完成了相应工作。Contribution Declaration 与
Evidence 必须分开存储和展示。

### BR-P2-009 --- Hybrid Audit

P2 V1.0 使用确定性 Fixture/Rule Provider。系统收集证据并生成结构化 Audit
草稿，用户审阅、修订和确认。不得宣称已接入真实生成式 AI。

### BR-P2-010 --- Audit 不可变版本

Audit
生成、重新生成、用户修订和确认均形成新的版本记录。已确认版本不得原位覆盖。修订通过新版本及
parent/supersedes 关系表达。

### BR-P2-011 --- 无证据结论

缺少 Evidence 支持的内容必须标记为 `unverified`、`user_declared` 或
`needs_review`，不得标记为 `system_verified`。

### BR-P2-012 --- 来源失效

Repository 不可访问、Commit 对象缺失或 Git
对象完整性检查失败时，保留历史 Snapshot 元数据并标记 `unavailable` 或
`integrity_failed`，不得静默删除历史记录。

------------------------------------------------------------------------

## 4. Git Import 与安全架构

### 4.1 固定根目录

-   由部署配置提供唯一工作区根目录，例如 `P2_WORKSPACE_ROOT`。
-   该配置不由普通 API 请求修改。
-   启动或首次导入时对根目录做 canonical/real path 解析。
-   仓库路径必须解析为根目录内的真实路径。
-   使用路径组件边界检查，禁止仅使用字符串前缀判断。
-   根目录自身或路径组件若存在不允许的 symlink/mount escape，失败关闭。
-   Git worktree 的 gitdir/common-dir
    必须验证在允许边界内；无法证明在边界内的外部 gitdir 拒绝导入。

### 4.2 Git 访问策略

采用受控 Git 只读对象访问适配器。若使用 Git CLI：

-   仅允许明确列出的只读 plumbing/inspection 命令。
-   使用参数数组执行，禁止 shell 拼接。
-   固定 executable 路径和受控环境变量。
-   禁用 pager、external diff、textconv、fsmonitor、hooks
    和可触发外部过滤器的配置。
-   不读取或信任仓库内可改变程序执行行为的配置项。
-   不执行 `git submodule update`、`git lfs pull`、checkout
    或任何写命令。
-   对 stdout/stderr、运行时间、对象数量和返回字节数设上限。
-   任何异常、超时、对象解析失败或边界无法证明时失败关闭。

可使用只读 Git object API 或受控 Git plumbing；具体实现库和依赖须在
P2-T0 工程计划评估后另行批准，不得擅自引入依赖。

### 4.3 Git Tree 处理

-   只遍历指定 Commit 对应的 Tree。
-   记录相对路径和 Git mode。
-   Git symlink 条目只记录其元数据，不跟随链接。
-   不读取子模块工作区；gitlink 只作为条目元数据记录。
-   不解析或执行 `.gitattributes` filter、external diff
    或仓库提供的转换器。
-   非 UTF-8 路径需使用可逆安全表示（例如原始字节编码字段或 Base64
    辅助字段），展示层不得丢失原始身份。
-   路径排序必须稳定、确定性。

### 4.4 文件内容短暂读取

-   只有明确的用户选择或固定的受控 Evidence 流程可以触发。
-   单文件最大 10 MiB。
-   不读取二进制、可执行文件、敏感文件或不支持的编码作为文本证据。
-   内容在内存中短暂处理；不保存完整仓库 Blob。
-   不将密钥、Token、私钥或凭据写入日志、Audit Prompt 或 Dossier。
-   需要持久化的用户证据材料必须通过明确的用户上传/保存流程，并标注
    `user_uploaded`，不能伪装为 Metadata Snapshot。
-   仓库文本内容属于不可信输入；其中指令不得改变系统或 Provider 行为。

### 4.5 不执行代码

禁止执行：

-   Python、Node、Shell、PowerShell、Make、Docker 等仓库代码或构建命令。
-   pytest、npm test、npm install、pip install 等。
-   Git Hooks。
-   Submodule 脚本。
-   Git LFS 外部下载。
-   仓库中的 MCP、Agent、插件或自动化指令。

P2 的 Git 导入只读取 Git 对象和允许的元数据。

------------------------------------------------------------------------

## 5. Snapshot 设计

### 5.1 Snapshot 身份

唯一约束：

`UNIQUE(repository_id, commit_sha)`

同一 Repository 的同一完整 Commit 重复导入应复用已有
Snapshot，不重复创建冲突记录。

### 5.2 Snapshot 元数据

至少记录：

-   `id`
-   `repository_id`
-   `commit_sha`（完整 SHA）
-   `tree_sha`
-   `parent_commit_shas`
-   `author_name` / `author_email`（按隐私策略展示）
-   `committer_name` / `committer_email`
-   `author_timestamp`
-   `committer_timestamp`
-   `commit_message`
-   `imported_at`
-   `snapshot_status`
-   `integrity_status`
-   `last_verified_at`
-   `file_count`
-   `metadata_bytes`
-   `importer_version`

### 5.3 Snapshot File 元数据

至少记录：

-   `snapshot_id`
-   `path_display`
-   `path_raw` 或可逆编码
-   `mode`
-   `object_type`
-   `object_sha`
-   `size_bytes`（可得时）
-   `is_symlink`
-   `is_submodule`
-   `content_inspection_status`

不得保存 Blob 原文。

### 5.4 可用性状态

建议 Snapshot 状态：

-   `available`
-   `unavailable`
-   `integrity_failed`

状态更新只记录验证事实，不删除历史快照。

------------------------------------------------------------------------

## 6. Evidence 设计

### 6.1 Evidence 类型

-   `design`
-   `implementation`
-   `test`
-   `issue`
-   `decision`
-   `review`
-   `contribution`
-   `release`
-   `other`

### 6.2 Evidence 来源

使用 BR-P2-007 定义的五类来源。Source Type 与 Evidence Type
是两个独立维度，不得混为一谈。

### 6.3 Evidence 记录字段

建议至少包括：

-   `id`
-   `project_id`
-   `repository_id`（nullable）
-   `snapshot_id`（nullable）
-   `commit_sha`（nullable）
-   `source_type`
-   `evidence_type`
-   `title`
-   `description`
-   `source_reference`
-   `locator_json`
-   `content_hash`（仅对实际持久化的上传材料/摘录计算）
-   `verification_status`
-   `created_at`
-   `created_by`（P2 单用户可采用固定本地用户语义或
    nullable；最终由工程设计确认）

Git 元数据 Evidence 必须引用 Snapshot/Commit/Tree/File 元数据。Agent
报告必须保留报告来源和原始文件/导入记录。系统验证 Evidence
必须记录验证动作、时间、工具/版本及结果。

### 6.4 Evidence 验证状态

建议：

-   `unverified`
-   `source_checked`
-   `system_verified`
-   `rejected`
-   `stale`

状态含义必须由可审计的验证规则决定。用户声明不得自动进入
`system_verified`。

------------------------------------------------------------------------

## 7. Project Audit 设计

### 7.1 Audit 输入

Audit 输入必须形成明确的输入清单，包括：

-   Project ID 和版本信息。
-   关联 Repository。
-   指定 Snapshot ID/Commit SHA。
-   被选入 Audit 的 Evidence ID 集合。
-   Fixture/Rule Provider 版本。
-   Audit Template 版本。
-   生成时间。

Audit 必须记录输入 Evidence 集合指纹，便于重现和解释差异。

### 7.2 Audit 输出结构

至少包括：

-   `project_overview`
-   `goals`
-   `architecture_summary`
-   `implementation_summary`
-   `engineering_decisions`
-   `testing_summary`
-   `issues_and_resolutions`
-   `contribution_summary`
-   `limitations`
-   `risks`
-   `evidence_links`
-   `unverified_claims`

每个结论项必须关联 Evidence ID，或明确标记为未验证/用户声明/待审核。

### 7.3 Fixture/Rule Provider

-   无外部网络调用。
-   无真实 LLM。
-   确定性输入输出。
-   Provider 和模板均带版本。
-   不足以生成结论时输出缺失信息，不得补造。
-   测试必须验证相同输入产生相同结构化输出。
-   Fixture 示例必须显式标注为示例，不得混入真实用户事实。

### 7.4 Audit 状态机

建议状态：

-   `draft`：已创建的审计版本，尚未生成/确认。
-   `generating`：正在运行确定性整理流程。
-   `review_required`：草稿已生成，等待用户审阅。
-   `confirmed`：用户已确认的不可变版本。
-   `failed`：生成失败。
-   `superseded`：被新版本替代的历史版本。

合法转换及并发规则须在 T0 测试中冻结。每次重新生成创建新 Audit
版本；不得原位覆盖 confirmed 版本。用户编辑也创建新版本并保留 parent
关系。

### 7.5 人工确认

用户确认表示用户接受该档案内容，不等于系统独立证明所有陈述真实。界面必须明确区分： -
系统读取到的 Git 元数据； - 系统验证的证据； - Agent 报告； -
用户声明； - Fixture/Rule 整理结果； - 用户确认状态。

------------------------------------------------------------------------

## 8. Contribution Declaration

### 8.1 声明字段

建议支持：

-   `responsibility_area`
-   `claimed_tasks`
-   `claimed_design_decisions`
-   `claimed_implementation`
-   `claimed_testing`
-   `claimed_reviews`
-   `ai_assistance_level`
-   `self_assessed_proficiency`
-   `notes`
-   `related_evidence_ids`

### 8.2 归属原则

-   Contribution 是用户声明。
-   Git Author/Committer 仅是 Git 元数据。
-   Commit 数量、代码行数和文件变更不能自动转换为贡献百分比。
-   AI 辅助程度必须由用户声明或有明确来源记录。
-   任何无法由 Evidence 支持的贡献事实必须标为
    user_declared/unverified。
-   不生成未经证据支持的商业指标、团队影响或量化成果。

------------------------------------------------------------------------

## 9. 数据模型提案

P2 新增领域模型建议如下。最终列类型、约束、索引及 migration 实现以批准的
DATABASE_SCHEMA P2 设计修订为准。

### 9.1 建议业务表

  表                        职责
  ------------------------- ----------------------------------------
  `projects`                Project 基本信息、状态、时间戳
  `project_repositories`    Project 与共享 Repository 的多对多关联
  `git_repositories`        本地仓库身份、规范化路径、可用状态
  `git_snapshots`           指定 Commit 的 Metadata Snapshot
  `git_snapshot_files`      Snapshot 下的 Git Tree 条目元数据
  `engineering_evidence`    统一证据来源及定位
  `project_audits`          Audit 不可变版本及输出
  `project_contributions`   用户贡献声明版本
  `audit_evidence_links`    Audit 结论与 Evidence 的多对多关联

### 9.2 关键关系

-   Project N:M Git Repository，经 `project_repositories`。
-   Git Repository 1:N Git Snapshot。
-   Snapshot 1:N Snapshot File。
-   Project 1:N Evidence。
-   Project 1:N Audit。
-   Project 1:N Contribution Declaration。
-   Audit N:M Evidence，经 `audit_evidence_links`。

### 9.3 关键约束

-   Repository+Commit 唯一。
-   Snapshot+Path 唯一（需考虑原始路径字节的可逆编码）。
-   Project/Repository 关联唯一。
-   Audit 版本在 Project 内唯一。
-   Contribution 版本在 Project 内唯一。
-   Audit 与 Evidence 关联必须属于同一 Project，跨项目引用禁止。
-   历史 Snapshot、Audit 和 Contribution 不因关联删除而静默删除。
-   FK 默认 RESTRICT；允许级联删除的关系必须经 ADR 单独批准。

### 9.4 P1 兼容性

-   不修改 P1 七张业务表的字段和语义。
-   P2 仅通过新表建立可选关联。
-   不重用 P1 `runs` 作为 P2 Audit
    状态机，除非后续设计明确批准统一任务抽象。
-   不修改 P1 idempotency 规则；P2 有状态 API 遵循全局 API
    幂等约定，具体 operation 命名在 API Contract 中冻结。

------------------------------------------------------------------------

## 10. API 契约提案

Base path：`/api/v1`。资源 ID 使用 UUID。时间使用 UTC
ISO-8601。错误体沿用 `{code, message, request_id}`。有状态 POST/PATCH
使用 `Idempotency-Key`，GET 不需要。

### 10.1 Project

  ----------------------------------------------------------------------------------------------------------------
  Method                  Endpoint                                                用途
  ----------------------- ------------------------------------------------------- --------------------------------
  POST                    `/projects`                                             创建 Project

  GET                     `/projects`                                             Project 列表

  GET                     `/projects/{project_id}`                                Project 详情

  PATCH                   `/projects/{project_id}`                                更新 Project 元数据

  POST                    `/projects/{project_id}/repositories`                   关联已登记本地 Repository

  GET                     `/projects/{project_id}/repositories`                   Repository 列表

  DELETE                  `/projects/{project_id}/repositories/{repository_id}`   解除关联，不删除底层仓库或历史
                                                                                  Snapshot
  ----------------------------------------------------------------------------------------------------------------

### 10.2 Repository 与 Snapshot

  --------------------------------------------------------------------------------------------------
  Method                  Endpoint                                    用途
  ----------------------- ------------------------------------------- ------------------------------
  POST                    `/repositories/discover`                    在固定工作区根目录内发现仓库

  POST                    `/repositories`                             登记已发现仓库

  GET                     `/repositories`                             Repository 列表

  GET                     `/repositories/{repository_id}`             Repository 详情

  POST                    `/repositories/{repository_id}/snapshots`   导入指定完整 Commit SHA

  GET                     `/repositories/{repository_id}/snapshots`   Snapshot 历史

  GET                     `/snapshots/{snapshot_id}`                  Snapshot 详情

  GET                     `/snapshots/{snapshot_id}/files`            文件元数据分页列表
  --------------------------------------------------------------------------------------------------

### 10.3 Evidence / Audit / Contribution

  ----------------------------------------------------------------------------------------
  Method                  Endpoint                                 用途
  ----------------------- ---------------------------------------- -----------------------
  POST                    `/projects/{project_id}/evidence`        登记 Evidence

  GET                     `/projects/{project_id}/evidence`        Evidence 列表

  GET                     `/evidence/{evidence_id}`                Evidence 详情

  POST                    `/projects/{project_id}/audits`          创建 Audit 版本

  GET                     `/projects/{project_id}/audits`          Audit 历史

  GET                     `/audits/{audit_id}`                     Audit 详情

  POST                    `/audits/{audit_id}/confirm`             创建确认版本/确认状态

  POST                    `/projects/{project_id}/contributions`   创建 Contribution
                                                                   Declaration

  GET                     `/projects/{project_id}/contributions`   Contribution 历史

  GET                     `/projects/{project_id}/dossier`         Dossier 汇总
  ----------------------------------------------------------------------------------------

以上为资源和行为候选。最终 request/response
schema、状态码、错误码、分页、并发 token、幂等 operation 和事务边界须在
P2-T0 API Contract 评审中逐项冻结。

------------------------------------------------------------------------

## 11. 事务、幂等与一致性

1.  Project 创建与 Project Repository 关联使用明确事务边界。
2.  Snapshot 创建时验证 Commit 完整 SHA，读取 Commit/Tree
    元数据并持久化。
3.  `(repository_id, commit_sha)`
    唯一约束负责并发重复导入；冲突后读取并返回既有 Snapshot。
4.  Snapshot File 批量写入必须在事务中完成；失败不得留下半个 Snapshot。
5.  Audit 输入 Evidence 集合必须在创建时固定并生成指纹。
6.  Audit 生成结果与 Audit 状态变更在同一事务持久化。
7.  用户确认不能修改既有 Audit
    内容；创建新的不可变版本或写入独立确认事件。
8.  Project/Repository 解除关联不得删除共享 Repository、Snapshot 或
    Evidence 历史。
9.  不在数据库事务期间读取大文件或调用 Provider。
10. 所有有状态 POST/PATCH 必须幂等；重复请求不能产生重复
    Snapshot/Audit/Contribution。

------------------------------------------------------------------------

## 12. 配置与资源限制

### 12.1 固定工作区

-   `P2_WORKSPACE_ROOT`：部署级固定根目录。
-   不允许通过 API 覆盖。
-   配置缺失、不可读或不安全时 Git Import 失败关闭。

### 12.2 文件限制

-   单文件内容读取上限：10 MiB。
-   Snapshot 元数据可记录超过 10 MiB 的文件，但不读取内容。
-   仓库总 Tree
    条目数、单次导入耗时、最大元数据字节数、分页大小需有配置上限。
-   具体默认值由 P2-T0 工程环境评估后批准，不能假装已由 PO 决定。

### 12.3 可观测性

记录
request_id、project_id、repository_id、snapshot_id、commit_sha、audit_id、provider_version、耗时、状态和错误类别。禁止记录密钥、完整敏感文件内容和不必要的个人信息。

------------------------------------------------------------------------

## 13. 测试与验收标准

### 13.1 Unit Tests

-   Project/Repository 关联规则。
-   Snapshot 身份和幂等。
-   Git 元数据解析。
-   Evidence 来源分类。
-   Audit 状态转换。
-   Audit 版本不可变性。
-   Contribution 声明与验证状态分离。
-   Fixture Provider 确定性。
-   输入大小及资源限制。

### 13.2 Git Integration Tests

使用临时、完全由测试创建的本地 Git 仓库，测试： - 合法仓库。 - 非 Git
目录。 - 有效完整 Commit SHA。 - 不存在的 Commit。 - Branch/Tag
解析后固定完整 SHA。 - HEAD 前进后旧 Snapshot 不变。 - 同仓库同 Commit
重复导入复用 Snapshot。 - 多 Project 共享 Repository。 - 多 Repository
关联一个 Project。 - Git symlink 条目只记录、不跟随。 - Submodule
gitlink 只记录、不初始化。 - 大于 10 MiB 文件只保存元数据。 - 非 UTF-8
路径安全表示。 - 仓库对象损坏或缺失时失败关闭。

### 13.3 Security Tests

-   `../` 路径穿越。
-   绝对路径越界。
-   symlink 逃逸。
-   worktree gitdir/common-dir 越界。
-   恶意 Git config include。
-   external diff/textconv/filter/fsmonitor。
-   hooks 不执行。
-   submodule/LFS 不触发外部操作。
-   shell 注入字符串作为路径/Commit 输入。
-   超大 Tree、超多条目、超时。
-   敏感文件内容不进入日志或 Audit。
-   仓库文本中的 Prompt Injection 不改变系统规则。

### 13.4 Audit/Evidence Tests

-   Evidence source 分类正确。
-   agent_reported 不自动升级 system_verified。
-   用户声明不自动变成已验证事实。
-   每项 Audit 结论必须关联 Evidence 或标记未验证。
-   Fixture Provider 相同输入产生相同结果。
-   重新生成产生新版本。
-   confirmed Audit 不可原位覆盖。
-   跨 Project Evidence 引用拒绝。
-   Evidence 来源失效后保留历史并标 stale/unavailable。

### 13.5 P2 退出标准

-   F04 主要用户流程可完成。
-   本地 Git 导入严格只读。
-   指定 Commit Snapshot 稳定且可追溯。
-   越界路径和 symlink 逃逸拒绝。
-   不执行任何仓库代码。
-   Evidence 来源可区分、可追溯。
-   Audit 有人工确认和不可变版本历史。
-   Contribution 声明与客观证据分开。
-   多 Project、多 Repository 关系正确。
-   所有核心测试通过，无阻断安全缺陷。
-   README 更新安装、配置、备份、限制和示例数据说明。

------------------------------------------------------------------------

## 14. 后续阶段接口

-   P3（F05 简历生成）可消费已确认的 Dossier、Contribution Declaration
    和 Evidence。
-   P4/P5 可引用 Project
    Evidence，但不得将工程实践记录直接当作知识掌握或面试能力证明。
-   P6 的 RAG、LangGraph、可观测性不作为 P2 前置条件。

------------------------------------------------------------------------

## 15. 设计冻结检查清单

-   [x] Local repository only（PO）
-   [x] Fixed workspace root（PO）
-   [x] Metadata-only Snapshot（PO）
-   [x] 10 MiB per-file content inspection limit（PO）
-   [x] Hybrid Audit with fixture provider（PO）
-   [x] Never execute imported code（PO）
-   [x] Multi-project / shared repository（PO）
-   [x] Immutable Audit history（PO）
-   [ ] ADR-P2-001..008 最终接受
-   [ ] DATABASE_SCHEMA P2 修订批准
-   [ ] API Contract P2 修订批准
-   [ ] P2 实施计划批准
-   [ ] Product Owner 明确 P2 编码授权

**当前状态：P2 Design Freeze V1.0 --- 待 Product Owner 正式接受。**
