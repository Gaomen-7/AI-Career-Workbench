# AI Career Workbench 基础求职 JD 闭环
## GDD 功能设计文档 v1.0

### 1. 主流程
进入工作台 → 选择画像 → 创建岗位目标 → 录入 JD → 提取要求 → 审核技能映射 → 生成差距分析 → 查看建议 → 生成求职材料 → 导出。

### 2. 页面
- Dashboard。显示当前画像、活跃岗位、最近分析和待处理建议。
- Profile。展示基本信息、技能、经历、教育、目标和证据，支持 draft/confirmed。
- Job Target。维护公司、岗位、地点、来源、JD 原文和状态。
- Mapping Review。左侧显示 JD requirement，右侧显示技能候选，支持确认、拒绝和待复核。
- Gap Analysis。按 matched、partial、missing、unresolved 分组展示证据、原因和建议。
- Career Pack。提供 Resume bullets、JD keywords、Interview prep、30/60/90 plan。

### 3. 交互规则
未确认画像不得显示“能力已验证”。目录变化后旧分析标记 stale。失败提示使用固定中文文案，技术信息默认折叠。生成文本显示来源标签：confirmed evidence、user declared、system inference、missing evidence。生成内容允许用户编辑，不覆盖原始证据。

### 4. 核心对象
CareerProfile、CareerProfileRevision、JDAnalysis、SkillCatalog、JDRequirementSkillMapping、GapAnalysis、GapAnalysisItem、CareerPack、EvidenceReference。

### 5. MVP 顺序
Profile → Job Target → Mapping Review → Gap Analysis → Career Pack → Export。
