# Agent 与工作流设计
## 职责划分
|角色|输入|输出|
|---|---|---|
|Orchestrator|用户目标、运行状态|任务路由、审批点|
|JD Analyst|JD 原文|能力要求及引用|
|Skill Gap Analyst|要求、画像|差距与置信说明|
|Project Planner|差距、时间预算|项目方案与任务|
|Coding Assistant|任务、仓库上下文|外部 IDE 开发指令|
|Code Reviewer / Auditor|commit、测试、贡献声明|审计报告、证据|
|Project Tutor|代码、设计|讲解与理解测试|
|Resume Architect / Fact Checker|证据、JD|事实声明与简历草稿|
|Project Researcher / Architecture Analyst|主题、公开来源|案例、架构与引用|
|Knowledge Tutor|知识卡、学习记录|课程、实验、测验|
|Interviewer / Reviewer|JD、知识卡、回答|追问、评分、复盘|
## 状态机
queued → running → awaiting_review → succeeded；异常进入 failed，可重试；用户取消进入 cancelled。持久化每步输入摘要、输出、模型版本、费用、错误及 checkpoint。审批点：能力画像、项目范围、简历事实、掌握等级更新。
## 调度规则
确定性校验优先于模型判断。项目和学习分支并行；简历生成依赖项目证据；面试可独立开始。最多两次结构修复重试，失败转人工。禁止 Agent 自行扩大工具权限。MVP 角色是逻辑模块，不独立部署。
## 评估
固定 JD 样本测试提取准确性；注入虚假指标验证拦截；测试中断恢复与重复提交；面试评分按事实正确性、架构理解、权衡、表达四维分别0–4分，附原回答依据，不把模型评分视为客观能力证明。
