# ADR-P2-007 --- Contribution Declaration Is Not Verified Authorship

-   状态：Proposed
-   日期：2026-12-16
-   决策者：Product Owner（待最终接受）

## 背景

PRD 明确指出 Git 作者不等于实际个人贡献，AI
生成代码不自动证明用户掌握。F04 需要记录贡献声明，但必须避免将 Git
元数据误作个人归属证明。

## 决策

Contribution Declaration 独立于 Evidence
存储。用户声明可记录责任范围、完成任务、设计决策、实现、测试、Review 和
AI 辅助程度，并可关联 Evidence。

Git Author/Committer、Commit 数量、代码行数、文件变更只能作为 Git
元数据，不自动推导个人贡献比例、工作量或掌握等级。

未被 Evidence 支持的内容标记
user_declared/unverified。不得生成虚假量化指标。

## 后果

Dossier
明确区分"用户声明了什么"与"系统观察/验证了什么"。后续简历流程只能使用经适当确认且符合证据策略的事实。

## 验收

贡献声明和 Git 元数据分开展示；没有证据的贡献不标记为
system_verified；不自动计算贡献百分比。"
