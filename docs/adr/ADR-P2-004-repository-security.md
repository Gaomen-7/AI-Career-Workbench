# ADR-P2-004 --- Repository Boundary & Never Execute Security

-   状态：Proposed
-   日期：2026-12-16
-   决策者：Product Owner（待最终接受）

## 背景

本地 Git 仓库是非可信输入。路径穿越、symlink、worktree gitdir、恶意 Git
config、external diff/filter、hooks 和 Prompt Injection
都可能突破工作区边界或触发非预期行为。

## 决策

1.  使用部署级固定 `P2_WORKSPACE_ROOT`，API 不得覆盖。
2.  对根目录、仓库路径和 gitdir/common-dir 做 canonical path
    与边界校验。
3.  拒绝越界 symlink 和无法验证的外部 gitdir；Git Tree symlink
    仅记录，不跟随。
4.  不执行仓库代码、脚本、测试、构建、安装、Hook 或部署。
5.  不初始化 Submodule，不下载 LFS。
6.  不信任仓库 Git 配置，不执行 external
    diff/textconv/filter/fsmonitor。
7.  Git 命令（如采用）必须 allowlist、无 shell、受控环境、限时限输出。
8.  仓库文本作为不可信数据，不能改变系统/Provider 指令。
9.  敏感文件不进入日志或 Audit 输出。

## 后果

P2
不提供"运行项目"能力。安全边界不允许为方便用户而默认放宽。任何未来代码执行必须另立
ADR 和独立 PO 授权，且不属于本 ADR 的隐含例外。

## 验收

路径穿越、symlink 逃逸、worktree 外部
gitdir、恶意配置和命令注入测试全部拒绝；确认没有仓库代码被执行。"
