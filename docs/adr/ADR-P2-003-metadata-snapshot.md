# ADR-P2-003 --- Metadata-only Git Snapshot

-   状态：Proposed
-   日期：2026-12-16
-   决策者：Product Owner（待最终接受）

## 背景

PO 选择 Metadata Snapshot，不保存完整仓库文件副本。需要在 Commit
不可变追溯与存储成本之间取得平衡。

## 决策

Snapshot 以 `(repository_id, full_commit_sha)` 唯一标识。持久化 Commit
SHA、Tree SHA、父 Commit、作者/提交者元数据、时间、Message 和 Git Tree
条目元数据。Snapshot File 保存相对路径、mode、object type、object
SHA、可得的 size、symlink/submodule 标记。

不持久化完整 Blob 内容。Snapshot 创建后不随 HEAD
前进而改变。重复导入同一 Repository+Commit 复用既有 Snapshot。

单文件内容读取/检查上限为 10
MiB。超限文件仍可登记元数据，但不得读取内容。符合限制且经用户明确选择的文本文件可以短暂读取用于证据整理；不作为
Blob 快照持久化。

## 可用性

Repository 或 Git Object 后续不可用时，保留 Snapshot 元数据，更新
availability/integrity 状态，不静默删除。

## 后果

Metadata Snapshot 不是完整仓库备份。若原仓库对象被删除或
GC，文件内容可能不可恢复；系统必须准确展示可用性。

## 验收

同一 Commit 的 Snapshot 稳定、幂等；HEAD 前进不改变旧 Snapshot；无完整
Blob 持久化；10 MiB 限制有效。"
