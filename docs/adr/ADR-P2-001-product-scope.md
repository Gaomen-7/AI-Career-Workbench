# ADR-P2-001 --- Product Scope: F04 Engineering Practice Dossier

-   状态：Proposed
-   日期：2026-12-16
-   决策者：Product Owner（待最终接受）

## 背景

PRD 定义 F04 为开发档案：导入仓库指定
Commit，记录设计、测试、问题与贡献声明。P2 路线图目标为 Git
只读导入、证据、项目审计，并以 F04 通过和拒绝越界路径作为退出标准。

## 决策

P2 只交付全局功能 F04 --- Engineering Practice Dossier。P2
负责工程项目、Git 元数据快照、工程证据、Project Audit、Contribution
Declaration 和 Dossier 汇总。

F02、F03、F05--F08 不纳入 P2 交付，不改变全局功能编号。

## 范围内

-   多 Project / 多 Repository 管理。
-   本地只读 Git 导入和指定 Commit Snapshot。
-   Evidence 来源管理及追溯。
-   Fixture/Rule Audit + 用户确认。
-   Contribution Declaration。
-   Dossier 汇总。

## 范围外

Git 写操作、远端 GitHub、执行仓库代码、真实
LLM、自动部署、简历生成、能力诊断、专项项目生成、RAG、向量数据库和多
Agent。

## 后果

P2 以可信工程证据管理为核心，而非代码执行平台或自主 Coding
Agent。后续阶段只能通过单独设计与授权扩展范围。

## 验收

P2 退出标准以 P2_DESIGN §13.5 为准。"
