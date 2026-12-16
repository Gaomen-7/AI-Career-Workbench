# ADR-P2-005 --- Evidence Provenance & Verification

-   状态：Proposed
-   日期：2026-12-16
-   决策者：Product Owner（待最终接受）

## 背景

F04
需要记录设计、测试、问题与贡献声明。不同来源的证据可信度和可验证能力不同，不能混成一个"已验证"标记。

## 决策

Evidence 至少区分： - `git_metadata` - `user_uploaded` -
`user_declared` - `agent_reported` - `system_verified`

Evidence Type 独立区分
design、implementation、test、issue、decision、review、contribution、release、other。

`agent_reported` 不等于
`system_verified`。用户声明不自动升级为系统验证。System Verified
必须记录实际验证动作、时间、工具/版本、输入和结果。

Evidence 保存 Project 归属、来源引用、定位信息及可选 Snapshot/Commit
关联。审计结论关联 Evidence ID，缺证据的结论标记
unverified/needs_review/user_declared。

## 后果

Dossier 可区分客观 Git 元数据、用户上传资料、Agent
报告、用户声明和系统实测。不能以单份 Agent 报告声称系统独立验证。

## 验收

来源类型可区分、可追溯；跨 Project Evidence 引用拒绝；Agent
报告和用户声明不自动变为 system_verified。"
