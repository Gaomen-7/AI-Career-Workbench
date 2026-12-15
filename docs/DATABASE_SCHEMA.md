# 数据模型
## 关系与字段
所有实体使用 UUID 主键，created_at/updated_at 使用 UTC；外键建立索引。下表为逻辑模型，迁移脚本待实现。
|表|关键字段|
|---|---|
|profiles|id, name, preferences_json|
|jobs|id, profile_id FK, title, raw_jd, version|
|requirements|id, job_id FK, skill, priority, source_quote|
|skills|id, profile_id FK, name, level 0–4, assessment_status|
|projects|id, profile_id FK, job_id FK, title, kind, status, repo_uri|
|project_requirements|project_id FK, requirement_id FK（联合主键）|
|tasks|id, project_id FK, acceptance_json, status|
|evidence|id, project_id FK, kind, commit_sha, locator, content_hash, verification_status|
|claims|id, project_id FK, text, status, contribution_type|
|claim_evidence|claim_id FK, evidence_id FK（联合主键）|
|resumes|id, job_id FK, version, content_json, status|
|resume_claims|resume_id FK, claim_id FK（联合主键）|
|knowledge_cards|id, profile_id FK, topic, content_json, version|
|sources|id, card_id FK, url, revision, retrieved_at, locator|
|assessments|id, skill_id FK, card_id FK nullable, rubric_json, level, evidence_json|
|interviews|id, job_id FK, mode, status|
|interview_turns|id, interview_id FK, question, answer, rubric_json|
|runs|id, workflow, status, checkpoint_json, error_json, idempotency_key|
## 约束
简历发布事务检查所有事实声明为 verified 且至少关联一条有效证据；用户贡献需单独确认。知识卡不得直接作为项目经历证据。项目类型 personal/practice/employment；学习等级与实践类型独立。版本发布后不可原地修改，生成新版本。删除来源或证据时标记依赖项待复核。迁移采用 Alembic；导出与删除个人数据需支持关联清理。
