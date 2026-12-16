# ADR-P2-008 --- Multi-project & Shared Repository Model

-   状态：Proposed
-   日期：2026-12-16
-   决策者：Product Owner（待最终接受）

## 背景

PO 决定支持多个 Project。一个真实 Git Repository
可能支撑多个不同项目档案，重复导入相同 Commit 不应重复存储 Snapshot
元数据。

## 决策

-   一个 Project 可关联多个 Repository。
-   一个 Repository 可关联多个 Project。
-   使用 `project_repositories` 多对多关联表。
-   Snapshot 归属于 Repository，而不是单个 Project。
-   `(repository_id, commit_sha)` 唯一，允许多个 Project 复用同一
    Snapshot。
-   Evidence、Audit、Contribution 始终具有 Project 归属，不得因共享
    Repository 而跨 Project 自动共享。
-   解除 Project/Repository 关联不删除底层本地仓库，不删除历史
    Snapshot。
-   删除/归档采用历史保留策略，级联删除需单独批准。

## 后果

Repository 和 Snapshot 可复用，Project
的审计上下文仍相互隔离。需要在所有 Evidence/Audit 关联操作中验证 Project
所有权。

## 验收

支持一个 Project 多 Repository、一个 Repository 多 Project；Snapshot
幂等复用；跨 Project Evidence/Audit 关联拒绝。"
