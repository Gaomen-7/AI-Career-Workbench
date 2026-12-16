# ADR-P2-002 --- Local Read-only Git Import

-   状态：Proposed
-   日期：2026-12-16
-   决策者：Product Owner（待最终接受）

## 背景

F04 要求导入仓库指定 Commit。PO 决定仓库来源为
Local，且不允许代码执行。总体架构要求导入路径限定工作区并拒绝越界及符号链接逃逸。

## 决策

只允许导入部署配置的固定工作区根目录内的本地 Git
仓库。用户请求不能传入或修改根目录。导入必须只读，并绑定完整 Commit
SHA。

系统只允许使用受控 Git 元数据读取能力。若使用 Git
CLI，必须使用参数数组、固定可执行文件和受控环境，禁止 shell 拼接，禁用
hooks、pager、external diff、textconv、fsmonitor、外部 filter、submodule
初始化和 LFS 下载。

Git worktree 的 gitdir/common-dir 必须证明位于允许边界内，否则拒绝导入。

## 后果

-   无远端 GitHub/GitLab 集成。
-   不修改 refs、index、working tree、config 或对象库。
-   不执行仓库提供的命令。
-   路径边界和仓库配置安全测试成为 P2 核心质量门。

## 验收

合法仓库和 Commit 可读取；非 Git 路径、越界路径、恶意配置和无法验证的
worktree 布局失败关闭。"
