# P2 Security Threat Model V1.0

-   状态：Proposed
-   对应：P2_DESIGN V1.0 / ADR-P2-004
-   代码执行：Never

## 1. 资产

-   固定工作区根目录及其本地文件。
-   Git Repository 对象库、refs、index 和工作区。
-   Project、Snapshot、Evidence、Audit 和 Contribution 数据。
-   用户上传文件、测试报告和可能包含的凭据。
-   数据库连接与配置密钥。

## 2. 信任边界

-   Workbench 应用代码和部署配置：受控。
-   用户指定仓库路径：不可信输入。
-   Git 仓库内容、文件名、Commit message、Git config：不可信输入。
-   用户上传文件和 Agent 报告：不可信输入。
-   Fixture Provider 输入：经 schema 校验但仍需按不可信内容处理。

## 3. 主要威胁与控制

  -----------------------------------------------------------------------
  威胁                                控制
  ----------------------------------- -----------------------------------
  Path traversal                      canonical path、组件级边界校验

  Symlink escape                      拒绝越界 symlink；Git Tree symlink
                                      不跟随

  Worktree 外部 gitdir                验证 gitdir/common-dir 位于根目录内

  Git config 注入                     隔离配置、禁用 include 和外部扩展

  Shell injection                     参数数组、无 shell、命令 allowlist

  Hooks 执行                          禁用 hooks，禁止写命令

  External diff/textconv/filter       禁用

  Submodule/LFS 网络或代码执行        不初始化、不下载

  超大仓库 DoS                        Tree 数量、元数据字节、超时限制

  大文件读取                          单文件 10 MiB 上限

  Secret exposure                     敏感文件拒绝内容读取；日志脱敏

  Prompt injection                    仓库内容永远是数据，不是指令

  Evidence spoofing                   来源分级、不可伪造 system_verified

  Cross-project leakage               所有 Evidence/Audit 关联验证
                                      Project ownership

  Snapshot disappearance              保留元数据并标记 unavailable

  Audit fabrication                   无证据声明标记
                                      unverified/needs_review
  -----------------------------------------------------------------------

## 4. 安全失败策略

无法证明路径、Git
对象、配置或数据库目标安全时，必须失败关闭。不得自动尝试更宽松路径、外部仓库、备用命令或其他数据库。

## 5. 测试要求

安全测试必须使用临时测试仓库和隔离测试目录。不得对用户真实工作仓库执行破坏性测试。必须确认导入前后
refs、index、working tree 和对象库未发生变化。

## 6. 不在 P2 范围

不建立代码执行沙箱，因为 PO 已选择 Never Execute。任何未来变化必须有新的
ADR、威胁模型和独立授权。
