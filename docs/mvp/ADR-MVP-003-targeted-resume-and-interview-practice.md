# ADR-MVP-003：定向简历（对外投递）与私有面试练习的持久化、导出与打印

- 状态：已采纳（2026-12-21，MVP Application Ready AR-02/AR-04/AR-05）
- 关联：ADR-MVP-002（Career Pack 快照与导出）、迁移 `0011_mvp_resume` / `0012_mvp_interview_practice`

## 背景

Career Pack 是包含缺口诊断、编辑痕迹与来源标注的内部求职准备材料，不能直接投递。用户需要一份来源可追溯、可编辑、可确认、可刷新校验的对外中文简历，以及可打印的 A4 PDF；同时需要记录私有面试练习回答，但不得混入外发材料或进入 localStorage。

## 决策

1. **独立 `resumes` 表与版本化内容快照**：`content_json` 使用显式 `schema_version="mvp.resume_content.v1"`；同时保存 `input_fingerprint` 与来源快照（CP/Gap/Profile/JD/Job 版本与 id），用于 owner 作用域内的 freshness 计算。草稿可 PATCH（`expected_updated_at` 乐观锁），确认后只读；同 pack 再确认会替代旧 confirmed 版本（旧快照不删除）。
2. **来源二选一且不可伪造**：每条 skill/experience/education 必须且只能满足 `source_ref != null`（服务端按候选重新校验 ref 是否存在、类型正确、属于当前用户）或 `user_declared=true`（本人自述）；自述经历必须 `kind="self_declared"`。编辑过的 CP block 不视为已验证事实（`user_edited_unverified`）。
3. **候选与阻断分离**：只有 CP 中 `no_gap` 且来源可追溯的技能才进入候选；Gap 其余各类（技能差距/证据不足/信息未知/未映射）进入只读 `blocked` 列表，不提供选入动作。简历生成与确认都要求 CP 已确认、未被更新版本替代且 fresh。
4. **导出与打印共用服务端裁剪后的外发文档**：
   - `GET /api/v1/resumes/{id}/export?format=markdown` 返回 `text/markdown; charset=utf-8` 与安全文件名 `resume-v{version}-{id8}.md`，只包含用户选入的对外内容；
   - `GET /api/v1/resumes/{id}/print` 只返回外发打印 DTO（不含 source_ref、user_declared、candidates、freshness、内部 id）；
   - `/resume-print` 页面无工作台导航，CSS `@page A4`；页面聚焦/可见时重新拉取，stale 时拒绝渲染。
   - 对已确认简历的 PATCH/重复确认返回 409；stale 时 export/print 返回 409 `resume_stale`（附 `changed_inputs`）。
5. **私有面试练习独立持久化**：`interview_practices` 以 `(career_pack_id, question_key)` 唯一约束保存 STAR/自由回答/笔记与最小状态（`practiced` / `needs_improvement`）；`question_key` 必须是该 CP `interview_prep` 区块中的稳定 block id，回答至少包含一项 STAR 或自由回答（只写 notes 拒绝）。不引入评分、AI 打分或模拟面试 Agent；不写入 localStorage；不修改 confirmed CP 快照；上游变化后历史记录只读并标 stale。

## 后果

- 新增两个仅向后兼容的路由组与两张表，迁移 `0011`/`0012` 可在 `workbench_test` 与受控 `workbench` 入口前向升级。
- 旧 schema 精确集合/迁移 head 断言需同步扩展（已更新为 0012 / 33 业务表），原 exact-equality 语义不弱化。
- 已下载的 Markdown/PDF 文件无法撤回；系统只保证生成时基于当时已确认且 fresh 的快照。