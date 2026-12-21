# ADR-MVP-002：Career Pack 持久化、确定性生成与最小披露导出

- 状态：已接受（2026-12-21）
- 适用范围：MVP Career Pack 纵切片（MVP-CP-03/04/05/06）
- 相关文档：`docs/mvp/P3_MVP_CAREER_PACK_EXECUTION_TASKBOOK_v1.0.md`、`docs/adr/ADR-MVP-001-manual-jd-core-slice.md`

## 背景

JD CORE 已完成「已确认画像修订 + 已确认 JD 分析 + 生效技能映射 → 已确认差距分析」。本轮需要在不再引入平行业务模型的前提下，把已确认 Gap 的结果整理为可按版本编辑、确认、审阅与导出的求职材料（Career Pack），并在上游输入变化时正确派生过期状态，避免把未经证实的能力写成事实。

## 决策

### 1. 持久化：单表 `career_packs`（Alembic 0010，仅新增表）

- 迁移 `0010_mvp_career_pack`（down_revision `0009`）只新增 `career_packs`，不改既有表。
- 关键列：`id`、`gap_analysis_id`、`career_profile_revision_id`、`job_revision_id`、`jd_analysis_id`、`mapping_set_id`、`version`、`status`、`template_version`、`rule_version`、`input_fingerprint`、`source_snapshot_json`、`sections_json`、`created_at`、`updated_at`、`confirmed_at`。
- 五个上游外键均为 `ON DELETE RESTRICT`，不级联删除历史材料；无 server default。
- CHECK 约束覆盖：版本 > 0、状态枚举 `draft/confirmed/superseded`、64 位小写十六进制指纹、非空模板/规则版本、快照与区段 JSONB 顶层结构、`confirmed_at` 与状态一致性。
- 唯一性：`(gap_analysis_id, version)` 唯一；部分唯一索引 `uq_career_packs_active_draft`（每 Gap 至多 1 个 draft）与 `uq_career_packs_active_confirmed`（每 Gap 至多 1 个 confirmed）。
- 查询索引：`(gap_analysis_id, created_at DESC, id)` 与 `status`。

### 2. 状态机、版本与并发

- `draft → confirmed`；确认新版本时同一事务先把旧 confirmed 置为 `superseded` 并 flush，再写入新 confirmed，避免部分唯一索引冲突；已确认版本不可原地修改。
- 新生成始终创建 `version = max(version) + 1` 的 draft，不复制旧用户编辑，旧版本内容保持不变。
- 编辑仅允许 draft，使用 `expected_updated_at` 乐观并发控制；冲突返回 `409 version_conflict`，前端刷新为服务端最新内容，不覆盖他人保存。
- 幂等键复用既有 ledger：`career_packs:create`、`career_packs.update:{pack_id}`、`career_packs.confirm:{pack_id}`；失败不写幂等记录。
- 过期按冻结错误码拒绝：确认/导出过期返回 `409 career_pack_stale`，`details.changed_inputs` 列出原因；draft 导出 `career_pack_not_confirmed`、历史 superseded 导出 `career_pack_superseded`。

### 3. Freshness 派生而非复制 Gap 结论

- 生成时固定源快照：Profile revision 技能与自评/证据、JD 结构化要求、生效映射集与目录技能、Gap items 与 recommendations、Gap 内容摘要/状态以及目标岗位标题。
- `input_fingerprint` 为规范化快照的 SHA-256，用于导出与完整性校验；测试中 snapshot 与 sections 校验不一致映射为 `career_pack_integrity_error`。
- freshness 每次读取/确认/导出时重新计算：比较当前 Gap freshness（复用 `gap_analyses.compute_gap_freshness`）与当前快照指纹/状态，输出 `matches_current_inputs` 与 `changed_inputs`（如 `mapping_version`、`gap_analysis_status`、`gap_content_digest`、`profile_evidence` 等）。上游变化不会自动改写旧快照。

### 4. 确定性生成规则

- 固定语义版本：`template_version=mvp.career_pack.template.v1`、`rule_version=mvp-cp-rules-1.0`、快照 schema `mvp.career_pack_snapshot.v1`、区段 schema `mvp.career_pack_sections.v1`。
- 固定四区段及顺序：`resume_focus`（简历定向建议，前缀 `rf`）、`jd_keywords`（JD 关键词与覆盖情况，`kw`）、`interview_prep`（面试准备，`ip`）、`improvement_plan`（技能与证据提升计划，`pl`）。每个 Gap item 在每区段各生成 1 个 block，稳定 block_id 为 `{prefix}-{序号:03d}`。
- 五类 gap 区分处理：`no_gap` 仅引用已声明技能/证据并标注「用户自评/规则评估，非系统验证」；`skill_gap` 暂缓主张并给提升建议；`evidence_gap` 要求补可归属证据；`info_unknown` 标为待补充信息、明确未知不等同于不具备；`requirement_unresolved` 指回技能映射，不猜测技能。
- block kind：`existing_claim`（已有声明/引用）、`suggestion`（建议）、`pending`（待补充）、`generic_example`（通用示例，必须替换为本人真实经历）、`user_edited`（用户编辑，未经验证）。面试准备全部为 `generic_example`；提升计划全部为 `suggestion`。
- 用户编辑：仅改 `content` 与 `edited/edited_at/kind=user_edited`，保留 `origin_kind`、`generated_content` 与原始 provenance；不改写引用、不把编辑内容标成已验证。block 不写入数字、收益、年限或商业成果等未提供事实。
- provenance 引用类型：`gap_analysis`、`gap_item`、`gap_recommendation`、`requirement`、`skill`、`profile_skill`、`profile_evidence`；可读 label 用于 UI/导出，证据 detail 仅用于内部预览或显式勾选。

### 5. Markdown 导出与最小披露

- 只从已保存的 confirmed 快照渲染 UTF-8 Markdown，不读取实时正文或执行任何外部内容；文件名固定为 `career-pack-v{version}-{pack_id 前 8 位}.md`（不拼接用户/JD 输入）。
- 默认 `source_mode=external`：岗位名称 + 四区段材料 + 可读来源摘要 + 显式待核实/待补充提示；不包含 UUID/内部引用 ID、owner、原始 JD 全文、证据原文或诊断信息。
- 可选 `include_evidence_notes=true` 以「证据原文（用户自述/材料摘录，未验证）」显式追加原文摘录；`source_mode=internal` 为内部预览，追加 `block_id=` 与 `gap_analysis=` / `profile_evidence=` 等内部引用编号，仍不含 owner/密钥。
- 渲染器清理控制字符并转义标题/岗位中的 Markdown 特殊字符；导出响应设置 `Access-Control-Expose-Headers: Content-Disposition`，使浏览器下载使用服务端安全文件名。
- UI 导出前展示预览，预览文本与 API 响应、下载字节一致（E2E 实测 UTF-8 字节相等）；默认不自动发送给招聘方。

### 6. 中文工作台与恢复路径

- 新增顶层 Tab「求职材料」（`careerPack`）；在已确认且未过期的 Gap 详情页提供「前往求职材料」入口；无合法 Gap 时提示回前置流程。
- 工作台支持：上下文（岗位名、画像修订/岗位分析/差距分析版本与状态、Gap freshness）、生成（同步在途锁 + 幂等键防双击重复）、四区段结构化展示、草稿编辑/放弃/保存/确认、未保存离开提示、刷新后从服务端恢复、确认后只读、冲突提示并刷新最新内容。
- 过期恢复：上游（如映射 v2 生效）变化后，旧 draft 禁止确认、旧 confirmed 隐藏导出并显示中文过期原因；用户从 Gap 页重新生成并确认新 Gap 后，再在「求职材料」生成新材料。没有有效 Gap 选择时，Tab 依据当前画像修订 + 岗位分析筛选并展示历史材料列表，供只读审阅旧快照；不把旧内容伪装为当前。

## 影响与限制

- 无 LLM/外部服务依赖；全部规则确定性可离线复现。
- 生成内容仅为求职准备草稿，不构成能力认证；用户编辑内容默认标注「未经验证」。
- 仍在既有单工作区 owner 作用域内（跨 owner 访问返回 404），不新增多租户认证或公网生产语义。
- 与冻结 P3 个人数据清空/导出边界保持一致：唯一新增导出路由仅导出已确认且新鲜的 Career Pack，不提供删除/清空个人数据端点。