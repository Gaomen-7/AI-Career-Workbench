# 数据模型
## 关系与字段
所有实体使用 UUID 主键；时间字段统一使用 UTC。可变实体（jobs、jd_analyses、runs）使用 created_at/updated_at；不可变快照、证据及幂等记录（job_revisions、requirements、requirement_evidence、idempotency_records）只要求 created_at。外键建立索引。下表为逻辑模型，迁移脚本待实现。

P1 修订（ADR-P1-002，2026-12-15）：标注（P1）的表为 P1 版本化数据模型，经 0002_jd_intelligence 增量迁移实现，0001 baseline 不修改；P1 不创建 profiles 及其余未标注表。字段、索引与约束细则以 docs/p1/P1_DESIGN.md §5 为准。

P1 设计修订（ADR-P1-006/007，2026-12-15，PO 批准）：requirements 新增 requirement_type_source（必要性分类来源，与 source_type 能力识别来源独立）；Revision 复用须 content_hash 与规范化 metadata_json 双重一致（固定键 title/company/source_url、键排序、紧凑 JSON、ensure_ascii=False、缺失显式 null）；Analysis schema_version 升级为 1.1。细则以 docs/p1/P1_DESIGN.md 1.3 为准。
|表|关键字段|
|---|---|
|profiles（后续阶段，P1 不创建）|id, name, preferences_json|
|jobs（P1）|id, title, company, source_url, status(active/archived), created_at, updated_at；不含 profile_id，原文不存本表|
|job_revisions（P1）|id, job_id FK, version, raw_jd(不可变), content_hash(SHA-256，仅 raw_jd UTF-8 字节), metadata_json, created_at；unique(job_id, version)；复用须 content_hash+规范化 metadata_json 双重一致（ADR-P1-007）|
|jd_analyses（P1）|id, job_revision_id FK, run_id nullable unique FK, parent_analysis_id FK, version, status(draft/confirmed/superseded), origin(llm/manual), schema_version, taxonomy_version, summary_json, unknowns_json, provenance_json, confirmed_at；unique(job_revision_id, version)|
|requirements（P1）|id, analysis_id FK, capability_key, name, category, description, technologies, requirement_type(required/preferred/unspecified), requirement_type_source(explicit/inferred，必要性分类来源，ADR-P1-006), importance, source_type(explicit/inferred，能力识别来源), reasoning_summary, sort_order；unique(analysis_id, capability_key)；挂接分析报告而非直接挂接 job|
|requirement_evidence（P1）|id, requirement_id FK, segment_id, source_quote, start_offset, end_offset；Python Unicode code point 半开区间，原文切片必须等于引用|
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
|runs（P1）|id, job_revision_id FK, workflow, status(queued/running/succeeded/failed/cancelled), provider, model, prompt_version, attempt_count, checkpoint_json, error_json, usage_json, retry_of_run_id, cancel_requested_at, started_at, finished_at；幂等信息统一存 idempotency_records|
|idempotency_records（P1）|id, operation, idempotency_key, request_hash, resource_type, resource_id, response_status, response_json；unique(operation, idempotency_key)；与业务写入同事务提交|
## 约束
简历发布事务检查所有事实声明为 verified 且至少关联一条有效证据；用户贡献需单独确认。知识卡不得直接作为项目经历证据。项目类型 personal/practice/employment；学习等级与实践类型独立。版本发布后不可原地修改，生成新版本。删除来源或证据时标记依赖项待复核。迁移采用 Alembic；导出与删除个人数据需支持关联清理。P1 补充：JD Revision、Analysis、Requirement、Evidence 内容不可变，人工修改走新版本；同一 Revision 最多一个 queued/running Run、一个 draft、一个 confirmed；历史外键 RESTRICT，归档不删除；unknown 项存 unknowns_json，不写入 requirements。P1 设计修订（ADR-P1-006）：required/preferred 必须 requirement_type_source=explicit 且存在有效 evidence；requirement_type_source=inferred 时 requirement_type 只能 unspecified；source_type=inferred 必填 reasoning_summary；T1 做结构确定性校验，证据语义真实性由 T3 与人工审核负责。
