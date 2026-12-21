# AI Career Workbench 基础求职 JD 闭环
## HLD 概要设计文档 v1.0

### 1. 总体架构
采用 Next.js + FastAPI + PostgreSQL 的分层架构。Web 层负责工作台和中文 i18n。API 层负责 REST、Pydantic、统一错误和幂等。Service 层负责画像、JD、技能、映射、差距和材料生成。Repository 层负责 SQLAlchemy 事务。数据库使用 PostgreSQL 和 Alembic。

### 2. 服务边界
Profile Service 负责画像和证据引用。JD Service 负责 JD 原文与结构化要求。Skill Mapping Service 负责目录、候选映射、审核和确认。Gap Analysis Service 负责生成、快照、摘要、推荐和 freshness。Career Pack Service 只读取已确认对象和用户声明，生成可编辑材料草稿。

### 3. 推荐 API
POST /career-profiles
POST /career-profiles/{id}/revisions
POST /jd-analyses
POST /jd-analyses/{id}/skill-mappings
POST /jd-analyses/{id}/skill-mappings/review
POST /gap-analyses
POST /gap-analyses/{id}/confirm
POST /career-packs
GET /career-packs/{id}
GET /exports/{id}

### 4. 一致性
写接口使用 Idempotency-Key。确认操作校验 fingerprint 和 freshness。画像、JD、映射变化会使下游分析进入 stale。生成结果保存 input snapshot。材料生成只引用已确认对象和显式用户声明。

### 5. 材料生成
第一版使用模板化生成和规则拼装。事实字段来自 confirmed profile，JD 关键词来自 confirmed mapping，差距建议来自 GapAnalysis，缺失证据生成待补充提示。后续可以接入 LLM，但 LLM 只能生成草稿，不能成为事实来源。

### 6. 部署
MVP 使用单体部署。后续按负载拆分 Career Pack 和异步任务队列，当前保持单体以缩短交付路径。
